from dataclasses import replace
from typing import Iterable, Sequence

from rapid_os.domain.evals import (
    LEGACY_STRENGTH_RECHECK,
    STRENGTH_RECHECK,
    BehavioralEvaluator,
    EvalAssertionStatus,
    EvaluationReport,
)
from rapid_os.domain.evidence import EvidenceKind, RunEvidence
from rapid_os.domain.execution import (
    TEST_COMMAND_FIX,
    ExecutionContract,
    GateDisposition,
    GateKind,
    RunState,
    RunStatus,
    TaskStatus,
    WorkspaceRequirement,
)
from rapid_os.orchestration.actions import ActionKind, NextAction
from rapid_os.orchestration.playbooks import Playbook
from rapid_os.orchestration.reproduction import reproduction_task_id
from rapid_os.core.i18n import tr


def no_test_command_notice() -> str:
    return tr("No test_command configured (RAPID1301). {fix}.").format(fix=tr(TEST_COMMAND_FIX))


HUMAN_GATE_KINDS = frozenset(
    {
        GateKind.PEER_REVIEW,
        GateKind.SECURITY_REVIEW,
        GateKind.MIGRATION_REVIEW,
        GateKind.MANUAL_APPROVAL,
        GateKind.FINAL_VERIFICATION,
    }
)

MACHINE_GATE_KINDS = frozenset(
    {
        GateKind.BASELINE_CHECK,
        GateKind.IMPLEMENTATION_TESTS,
        GateKind.ARCHITECTURE_CHECK,
        GateKind.DEPLOY_VERIFICATION,
        GateKind.WORKSPACE_ISOLATION,
    }
)


def gate_satisfied(
    contract: ExecutionContract,
    state: RunState,
    evidence: Iterable[RunEvidence],
    gate_id: str,
    *,
    evaluator: BehavioralEvaluator,
) -> bool:
    """Hypothetically evaluate whether `gate_id` achieves a PASS assertion if acknowledged."""
    assertion = hypothetical_gate_assertion(contract, state, evidence, gate_id, evaluator=evaluator)
    return assertion is not None and assertion.status == EvalAssertionStatus.PASS


def hypothetical_gate_assertion(
    contract: ExecutionContract,
    state: RunState,
    evidence: Iterable[RunEvidence],
    gate_id: str,
    *,
    evaluator: BehavioralEvaluator,
):
    """The assertion `gate_id` would get if it were acknowledged now (None for an unknown gate)."""
    raw_evidence = tuple(evidence)
    gate_state = next((g for g in state.gates if g.id == gate_id), None)
    if not gate_state:
        return None

    hypothetical_gate = replace(gate_state, disposition=GateDisposition.ACKNOWLEDGED)
    hypothetical_gates = tuple(
        hypothetical_gate if g.id == gate_id else g for g in state.gates
    )
    hypothetical_state = replace(
        state,
        gates=hypothetical_gates,
        content_digest="",
    )

    hypothetical_report = evaluator.evaluate(
        contract, hypothetical_state, raw_evidence
    )
    for assertion in hypothetical_report.assertions:
        if assertion.category == "gate" and assertion.subject_id == gate_id:
            return assertion
    return None


REJECTING_REVIEW_OUTCOMES = frozenset({"changes_requested", "rejected"})


def is_strength_assertion(assertion) -> bool:
    """The test strength assertion of ruleset 5 (`gate.<tests gate>.strength`), not the gate's own."""
    return assertion.category == "gate" and assertion.id == f"gate.{assertion.subject_id}.strength"


def _rejected_human_gate_ids(
    contract: ExecutionContract, evidence: Sequence[RunEvidence]
) -> tuple[str, ...]:
    """Human gates with a rejecting review: their assertion is FAIL for the rest of the run."""
    gate_by_id = {g.id: g for g in contract.gates}
    rejected: list[str] = []
    for ev in evidence:
        if ev.kind != EvidenceKind.REVIEW:
            continue
        if str(ev.payload.get("outcome")) not in REJECTING_REVIEW_OUTCOMES:
            continue
        for gate_id in ev.gate_ids:
            gate = gate_by_id.get(gate_id)
            if gate and gate.kind in HUMAN_GATE_KINDS and gate_id not in rejected:
                rejected.append(gate_id)
    return tuple(sorted(rejected))


def _rejection_details(evidence: Sequence[RunEvidence], gate_ids: Sequence[str]) -> dict[str, object]:
    """The latest rejecting review of `gate_ids`: who rejected and the `--reason` they gave.

    `reason` and `reviewer` are None for a review recorded before the reason was kept."""
    reviewer: str | None = None
    reason: str | None = None
    for ev in evidence:
        if ev.kind != EvidenceKind.REVIEW or str(ev.payload.get("outcome")) not in REJECTING_REVIEW_OUTCOMES:
            continue
        if not set(ev.gate_ids) & set(gate_ids):
            continue
        reviewer = str(ev.payload.get("reviewer")) or None
        raw_reason = ev.payload.get("reason")
        reason = str(raw_reason) if raw_reason else None
    return {"gate_ids": list(gate_ids), "reviewer": reviewer, "reason": reason}


def _baseline_gate(contract: ExecutionContract):
    return next(
        (g for g in contract.gates if g.kind == GateKind.BASELINE_CHECK or g.id == "gate.baseline"),
        None,
    )


def _real_test_results(evidence: Sequence[RunEvidence]) -> list[RunEvidence]:
    return [
        ev
        for ev in evidence
        if ev.kind == EvidenceKind.TEST_RESULT and ev.payload.get("expectation") != "fail"
    ]


def refactor_counts(
    contract: ExecutionContract, evidence: Sequence[RunEvidence]
) -> tuple[int, int | None] | None:
    """Counts from the initial baseline and the latest subsequent test run, if any."""
    baseline_gate = _baseline_gate(contract)
    if baseline_gate is None:
        return None
    real_tests = _real_test_results(evidence)
    baselines = [ev for ev in real_tests if baseline_gate.id in ev.gate_ids]
    if not baselines or not real_tests:
        return None
    baseline_passed = int(baselines[0].payload["passed"])
    latest = real_tests[-1]
    return baseline_passed, int(latest.payload["passed"]) if latest is not baselines[0] else None


def _refactor_regression(
    contract: ExecutionContract, evidence: Sequence[RunEvidence]
) -> tuple[int, int] | None:
    counts = refactor_counts(contract, evidence)
    if counts and counts[1] is not None and counts[1] < counts[0]:
        return counts[0], counts[1]
    return None


def refactor_baseline_missing(contract: ExecutionContract, evidence: Sequence[RunEvidence]) -> bool:
    """A refactor run whose `gate.baseline` has no test run with a count to compare against.

    That happens when the baseline was recorded as a plain command (no readable test summary): the protection
    of the refactor mode would be off without anyone knowing, so the run is blocked until it is repeated.
    A run with the baseline waived (an empty repository) has nothing to compare and is not blocked."""
    baseline_gate = _baseline_gate(contract)
    if baseline_gate is None or getattr(contract, "baseline_waived", None) is not None:
        return False
    return not any(baseline_gate.id in ev.gate_ids for ev in _real_test_results(evidence))


def test_command_mismatch(contract: ExecutionContract, evidence: Sequence[RunEvidence]) -> tuple[str, str] | None:
    """`(baseline command, latest command)` when the latest test run used another command than the baseline.

    Their counts are not comparable then (the other command may run fewer tests). Compared by the digest of the
    argv when both checks recorded it, then by whether each one was the project's `test_command`, then by the
    `command` text. A long `test_command` (the combined backend and frontend runner) is not kept as `command`:
    before the digest, a baseline with it and a check with `python -c "print(...)"` looked comparable (H-68)."""
    baseline_gate = _baseline_gate(contract)
    if baseline_gate is None:
        return None
    real_tests = _real_test_results(evidence)
    baselines = [ev for ev in real_tests if baseline_gate.id in ev.gate_ids]
    if not baselines or not real_tests:
        return None
    first, last = baselines[0].payload, real_tests[-1].payload
    base, latest = first.get("command"), last.get("command")

    def shown(payload, command) -> str:
        if command:
            return str(command)
        return tr("the project's test_command") if payload.get("test_command") is True else tr("another command")

    if first.get("argv_digest") and last.get("argv_digest"):
        if first["argv_digest"] != last["argv_digest"]:
            return shown(first, base), shown(last, latest)
        return None
    if "test_command" in first and "test_command" in last and (
        (first.get("test_command") is True) != (last.get("test_command") is True)
    ):
        return shown(first, base), shown(last, latest)
    if base and latest and base != latest:
        return str(base), str(latest)
    return None


def _refactor_block(
    contract, evidence, test_command, pending_human_ids, missing, tasks_done, tasks_total, mode
) -> NextAction | None:
    """`blocked` when a refactor lost test coverage or has no baseline with a count; otherwise None."""
    if refactor_baseline_missing(contract, evidence):
        baseline_gate = _baseline_gate(contract)
        again = (
            f"Repeat the baseline with the test command: `rapid check --gate {baseline_gate.id}` (Rapid OS runs "
            "the configured test_command)."
            if test_command
            else "Repeat the baseline with the project's test command (set it with `rapid setup set test-command`)."
        )
        return NextAction(
            schema_version=1,
            run_id=contract.run_id,
            mode=mode,
            kind=ActionKind.BLOCKED,
            gate_ids=(baseline_gate.id,),
            instructions=(
                "Refactor has no baseline with a test count: the baseline was recorded without a test summary "
                "Rapid OS can read, so the comparison that keeps a refactor from losing tests cannot run. " + again
            ),
            command=("rapid", "check", "--gate", baseline_gate.id) if test_command else None,
            after=None,
            awaiting_human=pending_human_ids,
            missing=missing,
            tasks_done=tasks_done,
            tasks_total=tasks_total,
            outcome=None,
        )
    regression = _refactor_regression(contract, evidence)
    if regression is not None:
        baseline_passed, latest_passed = regression
        return NextAction(
            schema_version=1,
            run_id=contract.run_id,
            mode=mode,
            kind=ActionKind.BLOCKED,
            instructions=(
                f"Refactor lost test coverage: baseline had {baseline_passed} passed, "
                f"the latest test run has {latest_passed} passed "
                f"({baseline_passed - latest_passed} fewer). "
                "A refactor must not reduce passing tests; restore them and re-run `rapid check`."
            ),
            command=None,
            after=None,
            awaiting_human=pending_human_ids,
            missing=missing,
            tasks_done=tasks_done,
            tasks_total=tasks_total,
            outcome=None,
        )
    return None


def next_action_without_run(
    mode: str, playbook: Playbook, seed: dict[str, object] | None = None
) -> NextAction:
    """Return initial `author_spec` action when no active run exists.

    `seed` (optional) carries the open stories of the product brief; without it the action is
    exactly what it always was.
    """
    return NextAction(
        schema_version=1,
        run_id=None,
        mode=mode,
        kind=ActionKind.AUTHOR_SPEC,
        instructions=playbook.get_instruction(ActionKind.AUTHOR_SPEC),
        command=None,
        after=None,
        awaiting_human=(),
        missing=(),
        tasks_done=0,
        tasks_total=0,
        outcome=None,
        spec_template=dict(playbook.spec_template) if playbook.spec_template else None,
        seed=dict(seed) if seed else None,
    )


def next_action(
    contract: ExecutionContract,
    state: RunState,
    evidence: Iterable[RunEvidence],
    playbook: Playbook,
    *,
    evaluator: BehavioralEvaluator,
    test_command: Sequence[str] | None = None,
    workspace_ready: bool = True,
    current_report: EvaluationReport | None = None,
) -> NextAction:
    """Determine deterministically the next action for a run using pure domain evaluation.

    `workspace_ready` is False when the session has no `workspace_path`: an `isolated_required`
    contract is then blocked until `rapid start --resume --worktree` creates the worktree.
    """
    raw_evidence = tuple(evidence)
    gate_by_id = {g.id: g for g in contract.gates}
    state_gate_by_id = {g.id: g for g in state.gates}

    pending_human_ids = tuple(
        sorted(
            [
                g.id
                for g in state.gates
                if gate_by_id.get(g.id)
                and gate_by_id[g.id].kind in HUMAN_GATE_KINDS
                and g.disposition == GateDisposition.PENDING
            ]
        )
    )

    tasks_total = len(contract.tasks)
    tasks_done = sum(
        1 for t in state.tasks if t.status in (TaskStatus.DONE, TaskStatus.SKIPPED)
    )
    mode = getattr(contract, "mode", None) or playbook.mode

    # Evaluate in memory
    # A status snapshot can reuse this exact state's evaluation. Hypothetical
    # acknowledgements below still require their own independent evaluation.
    report = current_report or evaluator.evaluate(contract, state, raw_evidence)
    missing = tuple(
        sorted(
            [
                a.id
                for a in report.assertions
                if a.status in (EvalAssertionStatus.UNVERIFIED, EvalAssertionStatus.FAIL)
            ]
        )
    )

    # a. RunStatus terminal -> done
    if state.status.is_terminal:
        if state.status == RunStatus.CANCELLED:
            outcome = "cancelled"
            missing_terminal = ()
        elif state.status == RunStatus.FAILED:
            outcome = "failed"
            missing_terminal = ()
        else:  # FINISHED
            outcome = report.verdict.value
            missing_terminal = missing

        return NextAction(
            schema_version=1,
            run_id=contract.run_id,
            mode=mode,
            kind=ActionKind.DONE,
            instructions=playbook.get_instruction(ActionKind.DONE),
            command=None,
            after=None,
            awaiting_human=pending_human_ids,
            missing=missing_terminal,
            tasks_done=tasks_done,
            tasks_total=tasks_total,
            outcome=outcome,
        )

    # b. RunStatus blocked -> blocked
    if state.status == RunStatus.BLOCKED:
        return NextAction(
            schema_version=1,
            run_id=contract.run_id,
            mode=mode,
            kind=ActionKind.BLOCKED,
            instructions=state.reason or playbook.get_instruction(ActionKind.BLOCKED),
            command=None,
            after=None,
            awaiting_human=pending_human_ids,
            missing=missing,
            tasks_done=tasks_done,
            tasks_total=tasks_total,
            outcome=None,
        )

    # b2. Revisión humana rechazada: el gate queda en FAIL para siempre en este run.
    rejected_gate_ids = _rejected_human_gate_ids(contract, raw_evidence)
    if rejected_gate_ids:
        rejection = _rejection_details(raw_evidence, rejected_gate_ids)
        why = ""
        if rejection["reason"]:
            who = f" by {rejection['reviewer']}" if rejection["reviewer"] else ""
            why = f" Rejection reason{who}: {rejection['reason']}"
        return NextAction(
            schema_version=1,
            run_id=contract.run_id,
            mode=mode,
            kind=ActionKind.BLOCKED,
            gate_ids=rejected_gate_ids,
            rejection=rejection,
            instructions=(
                f"Review rejected (changes_requested) for {', '.join(rejected_gate_ids)}; "
                "the gate stays FAIL for the rest of this run. Run `rapid abort` and start a new run "
                f"(`rapid start {mode}`) addressing the requested changes.{why}"
            ),
            command=("rapid", "abort"),
            after=None,
            awaiting_human=pending_human_ids,
            missing=missing,
            tasks_done=tasks_done,
            tasks_total=tasks_total,
            outcome=None,
        )

    # b3. Contrato con workspace aislado y la sesión aún sin worktree (igual que `rapid start`).
    if contract.workspace == WorkspaceRequirement.ISOLATED_REQUIRED and not workspace_ready:
        return NextAction(
            schema_version=1,
            run_id=contract.run_id,
            mode=mode,
            kind=ActionKind.BLOCKED,
            instructions=(
                "Execution contract requires an isolated workspace (worktree). "
                "Workspace isolation must be established before execution: "
                "run `rapid start --resume --worktree` to create it."
            ),
            command=("rapid", "start", "--resume", "--worktree"),
            after=None,
            awaiting_human=pending_human_ids,
            missing=("gate.workspace-isolation",),
            tasks_done=tasks_done,
            tasks_total=tasks_total,
            outcome=None,
        )

    # b4. refactor: the baseline's test count is the floor. Checked from the moment the run is active, so
    # a run without a countable baseline or with fewer passing tests than it never goes on unverified.
    if mode == "refactor" and state.status == RunStatus.ACTIVE:
        blocked = _refactor_block(contract, raw_evidence, test_command, pending_human_ids, missing,
                                  tasks_done, tasks_total, mode)
        if blocked is not None:
            return blocked

    # c. prepared con gate.baseline
    if state.status == RunStatus.PREPARED:
        baseline_gate = next(
            (
                g
                for g in contract.gates
                if g.kind == GateKind.BASELINE_CHECK or g.id == "gate.baseline"
            ),
            None,
        )
        baseline_state = (
            state_gate_by_id.get(baseline_gate.id) if baseline_gate else None
        )

        if baseline_gate and baseline_state:
            if baseline_state.disposition == GateDisposition.PENDING:
                if gate_satisfied(
                    contract,
                    state,
                    raw_evidence,
                    baseline_gate.id,
                    evaluator=evaluator,
                ):
                    return NextAction(
                        schema_version=1,
                        run_id=contract.run_id,
                        mode=mode,
                        kind=ActionKind.ACTIVATE,
                        instructions=playbook.get_instruction(ActionKind.ACTIVATE),
                        command=("rapid", "start", "--resume"),
                        after=None,
                        awaiting_human=pending_human_ids,
                        missing=missing,
                        tasks_done=tasks_done,
                        tasks_total=tasks_total,
                        outcome=None,
                    )
                else:
                    hypothetical = hypothetical_gate_assertion(
                        contract, state, raw_evidence, baseline_gate.id, evaluator=evaluator
                    )
                    if test_command:
                        cmd = ("rapid", "check", "--gate", baseline_gate.id)
                        instr = playbook.get_instruction(ActionKind.RUN_BASELINE)
                        if hypothetical is not None and hypothetical.reason.startswith("RAPID1432"):
                            instr = f"{hypothetical.reason} {instr}"
                    else:
                        cmd = None
                        instr = (
                            f"{playbook.get_instruction(ActionKind.RUN_BASELINE)} {no_test_command_notice()}"
                        )
                    return NextAction(
                        schema_version=1,
                        run_id=contract.run_id,
                        mode=mode,
                        kind=ActionKind.RUN_BASELINE,
                        gate_ids=(baseline_gate.id,),
                        instructions=instr,
                        command=cmd,
                        after=None,
                        awaiting_human=pending_human_ids,
                        missing=missing,
                        tasks_done=tasks_done,
                        tasks_total=tasks_total,
                        outcome=None,
                    )
            else:
                # baseline disposition already acknowledged or waived
                return NextAction(
                    schema_version=1,
                    run_id=contract.run_id,
                    mode=mode,
                    kind=ActionKind.ACTIVATE,
                    instructions=playbook.get_instruction(ActionKind.ACTIVATE),
                    command=("rapid", "start", "--resume"),
                    after=None,
                    awaiting_human=pending_human_ids,
                    missing=missing,
                    tasks_done=tasks_done,
                    tasks_total=tasks_total,
                    outcome=None,
                )
        else:
            # No baseline gate required
            return NextAction(
                schema_version=1,
                run_id=contract.run_id,
                mode=mode,
                kind=ActionKind.ACTIVATE,
                instructions=playbook.get_instruction(ActionKind.ACTIVATE),
                command=("rapid", "start", "--resume"),
                after=None,
                awaiting_human=pending_human_ids,
                missing=missing,
                tasks_done=tasks_done,
                tasks_total=tasks_total,
                outcome=None,
            )

    # d. active con tareas no terminales
    non_terminal_tasks = [t for t in state.tasks if not t.status.is_terminal]
    if state.status == RunStatus.ACTIVE and non_terminal_tasks:
        blocked_task = next(
            (t for t in state.tasks if t.status == TaskStatus.BLOCKED), None
        )
        if blocked_task:
            return NextAction(
                schema_version=1,
                run_id=contract.run_id,
                mode=mode,
                kind=ActionKind.BLOCKED,
                task_id=blocked_task.id,
                instructions=f"Task {blocked_task.id} is blocked: {blocked_task.reason or playbook.get_instruction(ActionKind.BLOCKED)}",
                command=None,
                after=None,
                awaiting_human=pending_human_ids,
                missing=missing,
                tasks_done=tasks_done,
                tasks_total=tasks_total,
                outcome=None,
            )

        in_prog = next(
            (t for t in state.tasks if t.status == TaskStatus.IN_PROGRESS), None
        )
        pending = next((t for t in state.tasks if t.status == TaskStatus.PENDING), None)
        target_task = in_prog if in_prog is not None else pending

        if target_task is not None:
            cmd = (
                ("rapid", "task", "start", target_task.id)
                if target_task.status == TaskStatus.PENDING
                else None
            )
            after = ("rapid", "task", "done", target_task.id)
            instructions = playbook.get_instruction(ActionKind.IMPLEMENT_TASK)

            # bugfix: the reproduction task (the one that says it reproduces; T001 in older specs) records the
            # red test with an expected failure.
            if (
                mode == "bugfix"
                and target_task.status == TaskStatus.IN_PROGRESS
                and contract.tasks
                and target_task.id == reproduction_task_id(contract.tasks)
            ):
                reproduced = any(
                    a.id == f"reproduction.{target_task.id}"
                    and a.status == EvalAssertionStatus.PASS
                    for a in report.assertions
                )
                if reproduced:
                    # The task is red by design and the reproduction evidence backs it:
                    # do not rerun the whole suite when closing it.
                    after = ("rapid", "task", "done", target_task.id, "--no-check")
                elif test_command:
                    cmd = ("rapid", "check", "--expect", "fail", "--task", target_task.id)
                    instructions = (
                        f"{instructions} First write the failing test that reproduces the bug, "
                        f"then run the command to record the expected failure for {target_task.id}; "
                        "the fix belongs to the next task."
                    )
                else:
                    instructions = (
                        f"{instructions} {no_test_command_notice()}"
                    )
            # research: spike without mandatory tests; findings are attached as evidence.
            if mode == "research" and target_task.status == TaskStatus.IN_PROGRESS:
                after = ("rapid", "task", "done", target_task.id, "--no-check")
                instructions = (
                    f"{instructions} No tests are required: record the findings with "
                    f"`rapid attach <path> --label TEXT --task {target_task.id}` before closing the task."
                )
            return NextAction(
                schema_version=1,
                run_id=contract.run_id,
                mode=mode,
                kind=ActionKind.IMPLEMENT_TASK,
                task_id=target_task.id,
                instructions=instructions,
                command=cmd,
                after=after,
                awaiting_human=pending_human_ids,
                missing=missing,
                tasks_done=tasks_done,
                tasks_total=tasks_total,
                outcome=None,
            )

    # e. Todas las tareas terminales:
    # 0) refactor: the same guard (it is also checked as soon as the run is active, above).
    if mode == "refactor":
        blocked = _refactor_block(contract, raw_evidence, test_command, pending_human_ids, missing,
                                  tasks_done, tasks_total, mode)
        if blocked is not None:
            return blocked

    # 1) Aserción FAIL -> blocked con la razón
    fail_assertion = next(
        (a for a in report.assertions if a.status == EvalAssertionStatus.FAIL), None
    )
    if fail_assertion is not None:
        strength_gate = fail_assertion.subject_id if is_strength_assertion(fail_assertion) else None
        return NextAction(
            schema_version=1,
            run_id=contract.run_id,
            mode=mode,
            kind=ActionKind.BLOCKED,
            gate_ids=(strength_gate,) if strength_gate else (),
            instructions=fail_assertion.reason
            or playbook.get_instruction(ActionKind.BLOCKED),
            command=None,
            # Ruleset 5: hollow tests are rewritten first, then the gate is checked again.
            after=("rapid", "check", "--gate", strength_gate) if strength_gate and test_command else None,
            awaiting_human=pending_human_ids,
            missing=missing,
            tasks_done=tasks_done,
            tasks_total=tasks_total,
            outcome=None,
        )

    # 2) Tarea con aserción UNVERIFIED -> verify con ["rapid", "check", "--task", "T00N"] (corre test_command)
    unverified_task_assertion = next(
        (
            a
            for a in report.assertions
            if a.status == EvalAssertionStatus.UNVERIFIED and a.category == "task"
        ),
        None,
    )
    if unverified_task_assertion is not None:
        target_task_id = unverified_task_assertion.subject_id
        if mode == "research":
            return NextAction(
                schema_version=1,
                run_id=contract.run_id,
                mode=mode,
                kind=ActionKind.VERIFY,
                task_id=target_task_id,
                instructions=(
                    f"Task {target_task_id} has no linked evidence. Research spikes need no tests: "
                    f"attach the findings with `rapid attach <path> --label TEXT --task {target_task_id}`."
                ),
                command=None,
                after=None,
                awaiting_human=pending_human_ids,
                missing=missing,
                tasks_done=tasks_done,
                tasks_total=tasks_total,
                outcome=None,
            )
        if test_command:
            cmd = ("rapid", "check", "--task", target_task_id)
            instr = playbook.get_instruction(ActionKind.VERIFY)
        else:
            cmd = None
            instr = (
                f"{playbook.get_instruction(ActionKind.VERIFY)} {no_test_command_notice()}"
            )
        return NextAction(
            schema_version=1,
            run_id=contract.run_id,
            mode=mode,
            kind=ActionKind.VERIFY,
            task_id=target_task_id,
            instructions=instr,
            command=cmd,
            after=None,
            awaiting_human=pending_human_ids,
            missing=missing,
            tasks_done=tasks_done,
            tasks_total=tasks_total,
            outcome=None,
        )

    # 3) Gate de máquina pendiente que NO cumple gate_satisfied -> verify con su comando
    pending_machine_gates = [
        g
        for g in state.gates
        if gate_by_id.get(g.id)
        and gate_by_id[g.id].kind in MACHINE_GATE_KINDS
        and g.disposition == GateDisposition.PENDING
    ]
    unsatisfied_machine_gates = [
        g
        for g in pending_machine_gates
        if not gate_satisfied(
            contract, state, raw_evidence, g.id, evaluator=evaluator
        )
    ]
    # Ruleset 3: a test gate acknowledged without a test run Rapid OS can vouch for (plumbing) is not done either.
    if evaluator.ruleset_version >= 3:
        unverified_ids = {
            a.subject_id for a in report.assertions
            if a.category == "gate" and a.status == EvalAssertionStatus.UNVERIFIED and not is_strength_assertion(a)
        }
        unsatisfied_machine_gates += [
            g for g in state.gates
            if g.id in unverified_ids
            and g.disposition == GateDisposition.ACKNOWLEDGED
            and gate_by_id.get(g.id)
            and gate_by_id[g.id].kind in (GateKind.BASELINE_CHECK, GateKind.IMPLEMENTATION_TESTS)
        ]
    if unsatisfied_machine_gates:
        first_mg = unsatisfied_machine_gates[0]
        gate_kind = gate_by_id[first_mg.id].kind
        if gate_kind in (GateKind.BASELINE_CHECK, GateKind.IMPLEMENTATION_TESTS):
            # Why the evidence there is does not count (RAPID1432), so the agent does not repeat it.
            hypothetical = hypothetical_gate_assertion(
                contract, state, raw_evidence, first_mg.id, evaluator=evaluator
            )
            why = (
                hypothetical.reason
                if hypothetical is not None and hypothetical.reason.startswith("RAPID1432")
                else None
            )
            if test_command:
                cmd = ("rapid", "check", "--gate", first_mg.id)
                instr = playbook.get_instruction(ActionKind.VERIFY)
                if why:
                    instr = tr("{why} Run the project's test command: `{cmd_list}`.").format(why=why, cmd_list=' '.join(cmd))
            else:
                cmd = None
                instr = (
                    f"{playbook.get_instruction(ActionKind.VERIFY)} {no_test_command_notice()}"
                )
        elif gate_kind == GateKind.ARCHITECTURE_CHECK:
            # `--new-only`: the violations the project had when the run started are debt, not this run's failure.
            cmd = ("rapid", "check", "--gate", first_mg.id, "--", "rapid", "arch", "check", "--new-only")
            instr = playbook.get_instruction(ActionKind.VERIFY)
        elif gate_kind == GateKind.DEPLOY_VERIFICATION:
            cmd = ("rapid", "check", "--gate", first_mg.id, "--", "rapid", "deploy", "verify")
            instr = playbook.get_instruction(ActionKind.VERIFY)
        else:
            cmd = ("rapid", "check", "--gate", first_mg.id)
            instr = playbook.get_instruction(ActionKind.VERIFY)

        return NextAction(
            schema_version=1,
            run_id=contract.run_id,
            mode=mode,
            kind=ActionKind.VERIFY,
            gate_ids=tuple(g.id for g in unsatisfied_machine_gates),
            instructions=instr,
            command=cmd,
            after=None,
            awaiting_human=pending_human_ids,
            missing=missing,
            tasks_done=tasks_done,
            tasks_total=tasks_total,
            outcome=None,
        )

    # 3b) Ruleset 5: the strength of the tests was not checked on the latest test run (check the gate again), or the
    #     check could not tell (blocked: fix what keeps the tests from running there, or a person accepts them).
    strength = next(
        (a for a in report.assertions if is_strength_assertion(a) and a.status == EvalAssertionStatus.UNVERIFIED),
        None,
    )
    if strength is not None:
        recheck = strength.reason.startswith((STRENGTH_RECHECK, LEGACY_STRENGTH_RECHECK)) and bool(test_command)
        return NextAction(
            schema_version=1,
            run_id=contract.run_id,
            mode=mode,
            kind=ActionKind.VERIFY if recheck else ActionKind.BLOCKED,
            gate_ids=(strength.subject_id,),
            instructions=strength.reason,
            command=("rapid", "check", "--gate", strength.subject_id) if recheck else None,
            after=None,
            awaiting_human=pending_human_ids,
            missing=missing,
            tasks_done=tasks_done,
            tasks_total=tasks_total,
            outcome=None,
        )

    # 4) Capacidad UNVERIFIED: repository.write no cuenta (la registra finish);
    #    workspace.* -> blocked con la razón (la registra start); cualquier otra -> verify.
    unverified_caps = [
        a
        for a in report.assertions
        if a.status == EvalAssertionStatus.UNVERIFIED
        and a.category == "capability"
        and a.subject_id != "repository.write"
    ]
    if unverified_caps:
        workspace_cap = next(
            (c for c in unverified_caps if c.subject_id.startswith("workspace.")),
            None,
        )
        if workspace_cap is not None:
            return NextAction(
                schema_version=1,
                run_id=contract.run_id,
                mode=mode,
                kind=ActionKind.BLOCKED,
                instructions=workspace_cap.reason
                or playbook.get_instruction(ActionKind.BLOCKED),
                command=None,
                after=None,
                awaiting_human=pending_human_ids,
                missing=missing,
                tasks_done=tasks_done,
                tasks_total=tasks_total,
                outcome=None,
            )

        first_cap = unverified_caps[0]
        if first_cap.subject_id == "tests.execute":
            if test_command:
                cmd = ("rapid", "check")
                instr = playbook.get_instruction(ActionKind.VERIFY)
            else:
                cmd = None
                instr = (
                    f"{playbook.get_instruction(ActionKind.VERIFY)} {no_test_command_notice()}"
                )
            return NextAction(
                schema_version=1,
                run_id=contract.run_id,
                mode=mode,
                kind=ActionKind.VERIFY,
                instructions=instr,
                command=cmd,
                after=None,
                awaiting_human=pending_human_ids,
                missing=missing,
                tasks_done=tasks_done,
                tasks_total=tasks_total,
                outcome=None,
            )

        # Cualquier otra capacidad -> blocked con la razón
        return NextAction(
            schema_version=1,
            run_id=contract.run_id,
            mode=mode,
            kind=ActionKind.BLOCKED,
            instructions=first_cap.reason
            or f"Required capability '{first_cap.subject_id}' is unverified.",
            command=None,
            after=None,
            awaiting_human=pending_human_ids,
            missing=missing,
            tasks_done=tasks_done,
            tasks_total=tasks_total,
            outcome=None,
        )

    # f. Gates humanos pendientes -> await_human_approval
    if pending_human_ids:
        return NextAction(
            schema_version=1,
            run_id=contract.run_id,
            mode=mode,
            kind=ActionKind.AWAIT_HUMAN_APPROVAL,
            gate_ids=pending_human_ids,
            instructions=playbook.get_instruction(ActionKind.AWAIT_HUMAN_APPROVAL),
            command=None,
            after=None,
            awaiting_human=pending_human_ids,
            missing=missing,
            tasks_done=tasks_done,
            tasks_total=tasks_total,
            outcome=None,
        )

    # g. Todo resuelto -> finish
    return NextAction(
        schema_version=1,
        run_id=contract.run_id,
        mode=mode,
        kind=ActionKind.FINISH,
        instructions=playbook.get_instruction(ActionKind.FINISH),
        command=("rapid", "finish"),
        after=None,
        awaiting_human=pending_human_ids,
        missing=missing,
        tasks_done=tasks_done,
        tasks_total=tasks_total,
        outcome=None,
    )

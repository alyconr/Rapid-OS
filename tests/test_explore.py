"""`rapid explore`: the free session of a prototype, its timebox, its warnings and the stop reminder."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

from rapid_os.domain.explore import (
    ARCHETYPE_MISMATCH_CODE,
    EXPLORE_INPUT_CODE,
    EXPLORE_SESSION_CODE,
    ExploreError,
    ExploreSession,
    ExploreView,
    describe_remaining,
    end_session,
    extend_session,
    new_session,
    new_violations,
    parse_timebox,
    stop_reminder,
)
from rapid_os.orchestration import explore
from rapid_os.orchestration.hook_runtime import HookProject, _handle_stop
from rapid_os.orchestration.hooks import HookPayload, StopGuard, decide_explore_stop
from rapid_os.orchestration.journal import read_entries

ROOT = Path(__file__).resolve().parents[1]
HAS_GIT = shutil.which("git") is not None
NOW = datetime(2026, 12, 8, 10, 0, tzinfo=timezone.utc)


class TimeboxTests(unittest.TestCase):
    def test_durations_and_iso_times(self):
        self.assertEqual(parse_timebox("90m", NOW), "2026-12-08T11:30:00Z")
        self.assertEqual(parse_timebox("48h", NOW), "2026-12-10T10:00:00Z")
        self.assertEqual(parse_timebox("2d", NOW), "2026-12-10T10:00:00Z")
        self.assertEqual(parse_timebox("2026-12-09T18:00:00Z", NOW), "2026-12-09T18:00:00Z")

    def test_wrong_timeboxes_are_RAPID1413(self):
        for value in ("0h", "mañana", "2026-12-01T00:00:00Z", "31d"):
            with self.assertRaises(ExploreError) as ctx:
                parse_timebox(value, NOW)
            self.assertEqual(ctx.exception.code, EXPLORE_INPUT_CODE, value)

    def test_remaining_is_told_in_words(self):
        self.assertEqual(describe_remaining(None), "no timebox")
        self.assertEqual(describe_remaining(timedelta(hours=26, minutes=5)), "1d 2h 5m left")
        self.assertEqual(describe_remaining(timedelta(minutes=-1)), "timebox expired")


class SessionTests(unittest.TestCase):
    def test_one_active_session_at_a_time(self):
        first = new_session([], hypothesis="  ¿se   puede? ", now=NOW, timebox="1h")
        self.assertEqual((first.id, first.hypothesis, first.deadline), ("E001", "¿se puede?", "2026-12-08T11:00:00Z"))
        with self.assertRaises(ExploreError) as ctx:
            new_session([first], hypothesis="otra", now=NOW)
        self.assertEqual(ctx.exception.code, EXPLORE_SESSION_CODE)
        closed = end_session(first, outcome="refuted", conclusion="no", now=NOW)
        self.assertEqual(new_session([closed], hypothesis="otra", now=NOW).id, "E002")

    def test_extend_adds_to_the_deadline_or_to_now_once_it_passed(self):
        session = new_session([], hypothesis="h", now=NOW, timebox="1h")
        self.assertEqual(extend_session(session, "2h", NOW).deadline, "2026-12-08T13:00:00Z")
        late = NOW + timedelta(hours=5)
        self.assertEqual(extend_session(session, "2h", late).deadline, "2026-12-08T17:00:00Z")

    def test_end_needs_a_known_outcome(self):
        session = new_session([], hypothesis="h", now=NOW)
        with self.assertRaises(ExploreError) as ctx:
            end_session(session, outcome="maybe", conclusion="", now=NOW)
        self.assertEqual(ctx.exception.code, EXPLORE_INPUT_CODE)

    def test_a_session_round_trips_through_its_dict(self):
        session = end_session(new_session([], hypothesis="h", now=NOW, timebox="1h"), outcome="open",
                              conclusion="c", now=NOW)
        self.assertEqual(ExploreSession.from_dict(session.to_dict()), session)
        with self.assertRaises(ExploreError):
            ExploreSession.from_dict({**session.to_dict(), "outcome": "x"})


class ViewTests(unittest.TestCase):
    def setUp(self):
        self.session = new_session([], hypothesis="h", now=NOW, timebox="1h")

    def test_an_expired_timebox_proposes_end_or_extend_and_never_stops(self):
        view = ExploreView(self.session, NOW + timedelta(hours=2))
        payload = view.to_dict()["action"]
        self.assertTrue(payload["expired"])
        self.assertIn("rapid explore extend", payload["instructions"])
        self.assertEqual(payload["command"][:3], ["rapid", "explore", "end"])

    def test_without_a_session_it_proposes_to_start_one(self):
        payload = ExploreView(None, NOW).to_dict()["action"]
        self.assertEqual(payload["kind"], "explore")
        self.assertIsNone(payload["session"])
        self.assertEqual(payload["command"][:3], ["rapid", "explore", "start"])

    def test_the_reminder_names_unnoted_files_and_new_violations(self):
        self.assertIsNone(stop_reminder(ExploreView(self.session, NOW)))
        reminder = stop_reminder(ExploreView(self.session, NOW, unnoted_files=("a.py",), new_violations=("v",)))
        self.assertIn("a.py", reminder)
        self.assertIn("rapid note", reminder)
        self.assertIn("v", reminder)

    def test_a_violation_a_note_answered_is_not_new(self):
        current = [("k1", "line 1"), ("k2", "line 2")]
        self.assertEqual(new_violations(current, ["k1"]), ["line 2"])


def _stop(active=False, status=""):
    return HookPayload(event="Stop", session_id="s", cwd="/w", stop_hook_active=active, stop_status=status)


class ExploreStopTests(unittest.TestCase):
    def test_it_blocks_once_per_turn(self):
        output, guard = decide_explore_stop(_stop(), "anota", None)
        self.assertEqual(output, {"decision": "block", "reason": "anota"})
        again, kept = decide_explore_stop(_stop(active=True), "anota", guard)
        self.assertIsNone(again)
        self.assertEqual(kept, guard)
        next_turn, _ = decide_explore_stop(_stop(), "anota", guard)
        self.assertIsNotNone(next_turn)

    def test_nothing_to_say_zero_blocks_or_an_aborted_turn_pass(self):
        self.assertEqual(decide_explore_stop(_stop(), None, None), (None, None))
        self.assertEqual(decide_explore_stop(_stop(), "anota", None, max_blocks=0), (None, None))
        self.assertEqual(decide_explore_stop(_stop(status="aborted"), "anota", None), (None, None))

    def test_a_run_guard_does_not_silence_the_reminder(self):
        output, _ = decide_explore_stop(_stop(active=True), "anota", StopGuard("implement_task|T1|", 1))
        self.assertIsNotNone(output)


def _git(root: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)


@unittest.skipUnless(HAS_GIT, "git is not installed")
class ExploreFilesTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.root = self.tmp / "demo"
        self.rapid = self.root / ".rapid-os"
        self.rapid.mkdir(parents=True)
        _git(self.root, "init", "-q")
        _git(self.root, "config", "user.email", "t@example.com")
        _git(self.root, "config", "user.name", "t")
        (self.root / "a.py").write_text("a\n", encoding="utf-8")
        _git(self.root, "add", "-A")
        _git(self.root, "commit", "-qm", "init")
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.env = {"RAPID_HARNESS": "claude"}

    def _start(self):
        return explore.start_exploration(self.root, self.rapid, hypothesis="¿X con Y?", timebox="2h")

    def _touch(self, name: str, text: str, when: float) -> None:
        path = self.root / name
        path.write_text(text, encoding="utf-8")
        os.utime(path, (when, when))

    def test_changes_are_unnoted_until_a_note_of_the_session(self):
        session = self._start()
        self._touch("b.py", "b\n", time.time() + 5)
        self.assertEqual(explore.unnoted_files(self.root, self.rapid, session), ["b.py"])

        from rapid_os.orchestration.journal import add_note

        add_note(self.root, self.rapid, kind="decision", text="usar Y", session_id=session.id, env=self.env,
                 clock=lambda: datetime.fromtimestamp(time.time() + 10, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
        session = explore.after_note(self.root, self.rapid, session)
        self.assertEqual(explore.unnoted_files(self.root, self.rapid, session), [])
        self._touch("b.py", "b2\n", time.time() + 60)
        self.assertEqual(explore.unnoted_files(self.root, self.rapid, session), ["b.py"])

    def _note(self, session):
        from rapid_os.orchestration.journal import add_note

        add_note(self.root, self.rapid, kind="decision", text="nota", session_id=session.id, env=self.env)
        return explore.after_note(self.root, self.rapid, session)

    def test_a_change_in_the_same_second_as_the_note_is_seen(self):
        """3.6.1: the check compared modification times, so an edit in the second of the note went unnoticed."""
        session = self._start()
        self._touch("b.py", "b\n", time.time())
        session = self._note(session)
        stamp = (self.root / "b.py").stat().st_mtime
        self._touch("b.py", "b cambiado\n", stamp)  # same modification time, other content
        self.assertEqual(explore.unnoted_files(self.root, self.rapid, session), ["b.py"])

    def test_a_touch_without_a_content_change_is_not_a_change(self):
        session = self._start()
        self._touch("b.py", "b\n", time.time())
        session = self._note(session)
        self._touch("b.py", "b\n", time.time() + 120)  # newer modification time, same content
        self.assertEqual(explore.unnoted_files(self.root, self.rapid, session), [])

    def test_a_deleted_file_counts_until_a_note(self):
        session = self._start()
        (self.root / "a.py").unlink()
        self.assertEqual(explore.unnoted_files(self.root, self.rapid, session), ["a.py"])
        session = self._note(session)
        self.assertEqual(explore.unnoted_files(self.root, self.rapid, session), [])

    def test_changes_from_before_the_session_are_not_its_changes(self):
        self._touch("a.py", "a antes de la sesión\n", time.time() - 600)
        session = self._start()
        self.assertEqual(explore.unnoted_files(self.root, self.rapid, session), [])
        self._touch("a.py", "a durante la sesión\n", time.time() - 600)
        self.assertEqual(explore.unnoted_files(self.root, self.rapid, session), ["a.py"])

    def test_a_session_from_before_3_6_1_keeps_the_time_check(self):
        session = self._start()
        path = self.rapid / "explore" / f"{session.id}.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        self.assertIn("noted", data)
        del data["noted"]
        path.write_text(json.dumps(data), encoding="utf-8")
        legacy = explore.active_session(self.rapid)
        self.assertIsNone(legacy.noted)
        self._touch("b.py", "b\n", time.time() + 5)
        self.assertEqual(explore.unnoted_files(self.root, self.rapid, legacy), ["b.py"])
        self.assertNotIn("noted", legacy.to_dict())

    def test_rapid_note_records_the_contents_it_saw(self):
        session = self._start()
        self._touch("b.py", "b\n", time.time())
        env = {k: v for k, v in os.environ.items() if k not in ("CLAUDECODE", "CLAUDE_CODE_CHILD_SESSION")}
        env.update(PYTHONPATH=str(ROOT), RAPID_HARNESS="claude", NO_COLOR="1")
        result = subprocess.run([sys.executable, "-m", "rapid_os.cli.main", "note", "decision", "usar b"],
                                cwd=self.root, capture_output=True, text=True, encoding="utf-8", env=env)
        self.assertEqual(result.returncode, 0, result.stderr)
        session = explore.active_session(self.rapid)
        self.assertIn("b.py", dict(session.noted))
        self.assertEqual(explore.unnoted_files(self.root, self.rapid, session), [])

    def test_end_records_the_conclusion_as_a_learning_note_of_the_session(self):
        session = self._start()
        with self.assertRaises(ExploreError):
            self._start()
        ended, note = explore.end_exploration(self.root, self.rapid, outcome="validated",
                                              conclusion="Funciona con caché", env=self.env)
        self.assertFalse(ended.active)
        self.assertIsNone(explore.active_session(self.rapid))
        self.assertEqual((note.kind, note.session_id), ("learning", session.id))
        self.assertIn("validated", note.text)
        self.assertEqual(len(read_entries(self.rapid)), 1)
        with self.assertRaises(ExploreError) as ctx:
            explore.extend_exploration(self.rapid, "1h")
        self.assertEqual(ctx.exception.code, EXPLORE_SESSION_CODE)

    def test_a_note_answers_the_violations_present(self):
        session = self._start()
        findings = [("layer|app/domain/x.py|app.api", "RAPID1427 app/domain/x.py:1 importa 'app.api'")]
        with mock.patch.object(explore, "architecture_findings", return_value=findings):
            view = explore.explore_view(self.root, self.rapid, with_secrets=False)
            self.assertEqual(list(view.new_violations), [findings[0][1]])
            explore.acknowledge_violations(self.root, self.rapid, session)
            view = explore.explore_view(self.root, self.rapid, with_secrets=False)
            self.assertEqual(view.new_violations, ())

    def test_the_stop_hook_reminds_in_every_dialect(self):
        session = self._start()
        self._touch("b.py", "b\n", time.time() + 5)
        project = HookProject(root=self.root)
        payload = HookPayload(event="Stop", session_id="s1", cwd=str(self.root))
        claude = json.loads(_handle_stop(payload, project, ROOT / "templates", "claude"))
        self.assertEqual(claude["decision"], "block")
        self.assertIn(session.id, claude["reason"])
        again = _handle_stop(HookPayload(event="Stop", session_id="s1", cwd=str(self.root), stop_hook_active=True),
                             project, ROOT / "templates", "claude")
        self.assertEqual(again, "")
        cursor = json.loads(_handle_stop(HookPayload(event="stop", session_id="c1", cwd=str(self.root),
                                                     stop_status="completed"), project, ROOT / "templates", "cursor"))
        self.assertIn("rapid note", json.dumps(cursor, ensure_ascii=False))

    def test_no_session_no_reminder(self):
        project = HookProject(root=self.root)
        payload = HookPayload(event="Stop", session_id="s1", cwd=str(self.root))
        self.assertEqual(_handle_stop(payload, project, ROOT / "templates", "claude"), "")


@unittest.skipUnless(HAS_GIT, "git is not installed")
class ExploreCliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.project = self.tmp / "demo"
        (self.project / ".rapid-os" / "standards").mkdir(parents=True)
        _git(self.project, "init", "-q")
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)

    def _archetype(self, name: str) -> None:
        rules = self.project / ".rapid-os" / "standards" / "coding-rules.md"
        rules.write_text(f"# {name.upper()} CODING RULES\n", encoding="utf-8")

    def _rapid(self, *args):
        env = {k: v for k, v in os.environ.items() if k not in ("CLAUDECODE", "CLAUDE_CODE_CHILD_SESSION")}
        env.update(PYTHONPATH=str(ROOT), RAPID_HARNESS="claude", NO_COLOR="1")
        return subprocess.run([sys.executable, "-m", "rapid_os.cli.main", *args], cwd=self.project,
                              capture_output=True, text=True, encoding="utf-8", env=env)

    def test_tdd_observations_survive_notes_and_close(self):
        self._archetype("prototype")
        (self.project / "test_old.py").write_text("pass")
        start = self._rapid("explore", "start", "rules", "--testing", "tdd", "--json")
        self.assertEqual(start.returncode, 0, start.stderr)
        self.assertEqual(json.loads(start.stdout)["testing"], "tdd")
        def status():
            return json.loads(self._rapid("explore", "status", "--json").stdout)["action"]
        (self.project / "conftest.py").write_text("pass")
        self.assertEqual(status()["testing_warnings"], ["test_command_missing"])
        (self.project / "price.py").write_text("cost = 1")
        self._rapid("note", "decision", "try it")
        action = json.loads(self._rapid("next", "--json").stdout)["action"]
        self.assertIn("code_without_tests", action["testing_warnings"])
        self.assertEqual(action["observed_test_files"], [])
        test = self.project / "test_price.py"
        test.write_text("def test_it(): assert 1")
        self.assertNotIn("code_without_tests", status()["testing_warnings"])
        self._rapid("note", "decision", "test it")
        test.unlink()
        self.assertIn("code_without_tests", status()["testing_warnings"])
        end = self._rapid("explore", "end", "--outcome", "open", "--json")
        self.assertEqual(json.loads(end.stdout)["observed_test_files"], ["test_price.py"])
        self._rapid("prototype", "summary")
        demo = (self.project / "DEMO.md").read_text(encoding="utf-8")
        self.assertIn("test_price.py", demo)
        self.assertIn("not verified", demo)

    def test_tdd_keeps_evidence_across_the_first_commit(self):
        self._archetype("prototype")
        (self.project / "test_before.py").write_text("pass")
        self.assertEqual(self._rapid("explore", "start", "rules", "--testing", "tdd").returncode, 0)
        (self.project / "stock.py").write_text("stock = 12")
        (self.project / "test_stock.py").write_text("def test_stock(): assert True")
        _git(self.project, "add", "test_before.py", "test_stock.py", "stock.py")
        _git(self.project, "-c", "user.name=Rapid", "-c", "user.email=rapid@example.com",
             "-c", "commit.gpgsign=false", "commit", "-qm", "initial")
        view = json.loads(self._rapid("explore", "status", "--json").stdout)["action"]
        self.assertEqual(view["observed_test_files"], ["test_stock.py"])
        self.assertTrue(view["session"]["code_changed"])
        self.assertNotIn("code_without_tests", view["testing_warnings"])

    def test_adaptive_requires_interaction_and_off_keeps_compatibility(self):
        self._archetype("prototype")
        bad = self._rapid("explore", "start", "h", "--testing", "adaptive", "--json")
        self.assertIn("RAPID1413", bad.stderr)
        self.assertNotEqual(self._rapid("explore", "start", "h", "--testing", "unknown").returncode, 0)
        start = self._rapid("explore", "start", "h", "--json")
        self.assertEqual(json.loads(start.stdout)["testing"], "off")
        (self.project / "a.py").write_text("pass")
        self.assertEqual(json.loads(self._rapid("next", "--json").stdout)["action"]["testing_warnings"], [])

    def test_a_prototype_explores_and_refuses_runs(self):
        self._archetype("prototype")
        nxt = self._rapid("next", "--json")
        self.assertEqual(nxt.returncode, 0, nxt.stderr)
        self.assertEqual(json.loads(nxt.stdout)["action"]["kind"], "explore")

        start = self._rapid("start", "feature", "x")
        self.assertEqual(start.returncode, 1)
        self.assertIn(ARCHETYPE_MISMATCH_CODE, start.stderr)

        opened = self._rapid("explore", "start", "¿X con Y?", "--timebox", "2h", "--json")
        self.assertEqual(opened.returncode, 0, opened.stderr)
        self.assertEqual(json.loads(opened.stdout)["id"], "E001")
        self.assertIn(EXPLORE_SESSION_CODE, self._rapid("explore", "start", "otra").stderr)

        note = self._rapid("note", "decision", "usar Y", "--json")
        self.assertEqual(json.loads(note.stdout)["session_id"], "E001")
        status = json.loads(self._rapid("status", "--json").stdout)
        self.assertEqual(status["exploration"]["id"], "E001")
        full = json.loads(self._rapid("status", "--json", "--full").stdout)
        self.assertEqual(full["next_action"]["kind"], "explore")
        self.assertEqual(full["exploration"]["id"], "E001")
        self.assertIsNone(full["run"])
        self.assertEqual(full["exploration_journal"]["counts"], {"decision": 1})

        no_outcome = self._rapid("explore", "end")
        self.assertEqual(no_outcome.returncode, 1)
        self.assertIn(EXPLORE_INPUT_CODE, no_outcome.stderr)
        ended = self._rapid("explore", "end", "--outcome", "open", "--conclusion", "falta probar con datos")
        self.assertEqual(ended.returncode, 0, ended.stderr)
        closed = json.loads(self._rapid("status", "--json", "--full").stdout)
        self.assertIsNone(closed["exploration"])
        self.assertEqual(closed["last_activity"], "exploration")
        self.assertEqual(closed["last_exploration"]["outcome"], "open")
        self.assertEqual(closed["exploration_journal"]["counts"], {"decision": 1, "conclusion": 1})
        self.assertIn("Hypothesis unresolved", (self.project / "JOURNAL.md").read_text(encoding="utf-8"))

    def _doctor(self):
        result = self._rapid("doctor", "--json")
        return {d["code"]: d for d in json.loads(result.stdout)["diagnostics"]}

    def test_doctor_tells_an_expired_timebox_and_never_fails_for_it(self):
        """3.6.1: `rapid next` and `rapid status` showed an expired timebox, `rapid doctor` did not."""
        self._archetype("prototype")
        self.assertNotIn("RAPID1464", self._doctor())  # no session
        self._rapid("explore", "start", "¿X con Y?", "--timebox", "2h")
        self.assertNotIn("RAPID1464", self._doctor())  # still running

        path = self.project / ".rapid-os" / "explore" / "E001.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data["deadline"] = "2020-01-01T00:00:00Z"
        path.write_text(json.dumps(data), encoding="utf-8")
        found = self._doctor()["RAPID1464"]
        self.assertEqual(found["level"], "info")
        for needle in ("E001", "¿X con Y?", "2020-01-01T00:00:00Z"):
            self.assertIn(needle, found["message"])
        for needle in ("rapid prototype summary", "rapid explore extend", "rapid explore end --outcome"):
            self.assertIn(needle, found["hint"])

        self._rapid("explore", "end", "--outcome", "open")
        self.assertNotIn("RAPID1464", self._doctor())  # a closed session is not reported

    def test_a_session_without_timebox_is_never_expired(self):
        self._archetype("prototype")
        self._rapid("explore", "start", "¿X con Y?")
        self.assertNotIn("RAPID1464", self._doctor())

    def test_outside_a_prototype_explore_needs_a_commit_for_its_worktree(self):
        """3.7: mvp and corporate explore in a worktree of their own (tests/test_explore_governed.py); a
        repository without commits cannot create it, and nothing is written."""
        self._archetype("mvp")
        result = self._rapid("explore", "start", "h")
        self.assertEqual(result.returncode, 1)
        self.assertIn("RAPID1334", result.stderr)
        self.assertEqual(json.loads(self._rapid("next", "--json").stdout)["action"]["kind"], "author_spec")


if __name__ == "__main__":
    unittest.main()

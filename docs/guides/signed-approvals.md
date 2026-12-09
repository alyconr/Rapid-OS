---
title: Signed approvals
description: Sign rapid approve with your SSH key so rapid finish can tell that the approvals of a run are yours, and what that does and does not protect.
---

# Signed approvals

`rapid approve` can sign each approval with your SSH key. `rapid finish` then checks that every approval of the run was made by someone listed in `.rapid-os/allowed_signers`, and that nothing it vouches for changed after you signed.

| Archetype | Signing |
| :--- | :--- |
| `corporate` | **Required.** `rapid approve` refuses until you run `rapid signing setup` (`RAPID1453`), and `rapid finish` refuses an approval without a signature (`RAPID1454`). |
| `mvp` | **Optional.** Approvals are signed once you run `rapid signing setup`; a signature that is there must verify. |

## Set it up

You need OpenSSH (`ssh-keygen`), which ships with Windows 10 and later (optional feature "OpenSSH Client"), macOS and Linux. In your project, in your own terminal (not from the agent):

```bash
rapid signing setup            # uses ~/.ssh/id_ed25519 and `git config user.email`
git add .rapid-os/allowed_signers
git commit -m "Allow my key to sign approvals"
rapid signing status           # Ready to sign: yes
```

`setup` adds your public key to `.rapid-os/allowed_signers`, the list of keys whose approvals count in this project. It keeps the path of your private key in your own `~/.rapid-os/signing.json`, never in the project. Use `--key <path.pub>` for another key, and `--principal <email>` when `git config user.email` is not the name you want in the list.

Every person who approves runs `setup` once on their machine and commits their line. Commit `allowed_signers` like code: `rapid doctor` warns while it has changes that are not committed (`RAPID1455`).

## What is signed

When you answer `s`, `rapid approve` signs a statement with:

- the run, its contract, the gate;
- the decision (`approved` or `changes_requested`), the reviewer and the reason;
- the working tree you approved;
- the `evidence_set_digest` of every evidence record before the approval.

ssh-keygen asks for your passphrase, or for a touch of your FIDO key. The signature and the principal are stored in the review record, so the [chain of evidence](../cookbooks/evidence-engine.md) covers them too.

`rapid finish` rebuilds the statement from the record and the evidence before it, and checks it with `ssh-keygen -Y verify` against `.rapid-os/allowed_signers`. If the review, any earlier record, or the key in `allowed_signers` changed, the signature does not verify: `RAPID1454`, and the run stays open with no verdict. A signature made for another purpose (a git commit, namespace `git`) does not verify here.

The same key seals the project journal (`rapid note seal`, namespace `rapid-os-journal`): a key that `allowed_signers` trusts for approvals is trusted for the journal too, and a seal does not verify as an approval, nor an approval as a seal. See [the journal](./prototype.md#the-journal).

## What it protects, and what it does not

The agent runs as the same operating-system user as you. So a key that Rapid OS could use from the agent's session, the agent could use too. That is why only `rapid approve`, which already refuses agent sessions and requires a terminal (`RAPID1310`), signs. And it is why the strength of a signature depends on your key:

- **A key with a passphrase, or a FIDO key (`ssh-keygen -t ed25519-sk`)**, adds the human step: the agent cannot type the passphrase or touch the key.
- **A key without a passphrase, or one already unlocked in an ssh-agent**, can be used by any program that runs as you, the agent included. The signature then proves little.

The Rapid OS hooks also deny `ssh-keygen -Y sign` and any command that names your signing key. That is best effort, like the rest of the hooks: a determined program running as you can get around it.

Not covered:

- The verdict of `rapid finish` is not signed by you: the agent runs it. It is bound to your signed approval instead: finish refuses if what you signed changed.
- Whoever can commit to the repository can add a key to `allowed_signers`. Review changes to it as you would review a change to the code that deploys.
- Runs approved before you set up signing are not signed.

## Turn it off on a machine

```bash
rapid signing remove
```

This machine stops signing. Your line stays in `allowed_signers`, so the approvals you already signed still verify. To stop trusting the key, remove its line there and commit.

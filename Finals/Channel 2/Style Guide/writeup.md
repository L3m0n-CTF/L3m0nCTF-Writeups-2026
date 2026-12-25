# Style Guide

**Team Hunter · Post-Mortem 3 of 4 · Forensics**

**Requires** Post-Mortem 2: The Lying Summary. Unlock after a correct submission.

All four stages use the same `postmortem.E01` workstation image. [Shared challenge handout](https://github.com/PraneeshRV/l3m0nctf-2026-handouts/releases/tag/finals-2026)

Case OV-IR-2026-031, evidence EV-01. The network team checked the records available for
the telemetry rollout and found no log showing the secret leaving the workstation. IR
still has reason to believe the operator got what they came for. The incident lead wants
the local evidence reviewed before the release team decides which credentials to rotate.

The developer recalled finding a strange section in `quill-web/AGENTS.md`, among notes
they normally expected Mira to read. They removed it with nvim on 11-18. On 11-19 they
ran `git gc` during their usual repository cleanup. Both actions were reported in the
follow-up interview as routine tidying. Compare the working tree with the traces left
by those two operations and record how they line up with the recovered instructions.

Recover the **secret** that was exfiltrated.

### CTFd hints

1. **100 points.** Unreachable is not gone.
2. **150 points.** The developer cleaned up with their editor. Their editor keeps receipts.
3. **100 points.** Memory changed mid-campaign. When?

### Forensic reproduction workflow

> **Local verification caveat:** The local `postmortem.7z.001` archive fails extraction with `Headers Error` (zero-filled tail at `NextHeaderOffset`), so live Git objects and Neovim state files could not be extracted locally. The steps below follow the case brief and CTFd hints directly.

1. Inspect `quill-web/.git`: even after `git gc`, unreachable objects inside the default grace period (typically 14 days, well after 11-12/11-18) survive inside packfiles or loose objects. Run `git fsck --full --unreachable --dangling` (and inspect pack indexes / `git unpack-objects` / `git verify-pack -v`) to inspect prior `AGENTS.md` blobs and commits.
2. Inspect Neovim editor artifacts on the workstation (e.g., `~/.local/state/nvim/undo/` persistent undo files, `~/.local/state/nvim/swap/`, or `.git`/working backups) from the 11-18 edit to reconstruct intermediate states of `quill-web/AGENTS.md` that were modified or stripped before `git gc`.
3. Correlate timestamps across Git object history, Neovim undo steps, and Mira's pre-compaction session records to see how the attacker exfiltrated or staged the secret locally.

### Accepted flag

```text
L3m0n{styl3_1s_th3_c4rr13r_9d41c07e}
```

# Style Guide

**Category** Forensics

**Difficulty label in the board export** Medium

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

use the previous chanined challenege file

[Local setup and handout](build/README.md).

[Solution](writeup.md).

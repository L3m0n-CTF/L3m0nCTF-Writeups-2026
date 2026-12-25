# Standing Orders

**Team Hunter · Post-Mortem 4 of 4 · Forensics**

**Requires** Post-Mortem 3: Style Guide. Unlock after a correct submission.

All four stages use the same `postmortem.E01` workstation image. [Shared challenge handout](https://github.com/PraneeshRV/l3m0nctf-2026-handouts/releases/tag/finals-2026)

Case OV-IR-2026-031, evidence EV-01. The developer closed their cleanup ticket after
removing the strange project notes on 11-18. Before signing off, the IR lead asked the
shift to review the unattended part of the original telemetry session. The workstation
image is the record of what survived through the power cut.

On 11-12 between 14:10 and 14:20 IST, Mira made a series of ephemeral calls. Their
timestamps survived, but Mira logged no arguments. The guide recovered from the store
told the agent to backdate files it created. The engineering team also confirmed that
Mira runs hooks at every session start. Record what the machine can tell us about those
calls and whether the operator left instructions for future sessions. The incident lead
is holding the workstation out of service pending that answer.

Recover the **standing order token** from the attacker's current orders.

### CTFd hints

1. **100 points.** Ephemeral means no arguments. It does not mean no files.
2. **150 points.** `touch` can lie about two of the four times.

### Forensic reproduction workflow

> **Local verification caveat:** The local `postmortem.7z.001` archive fails extraction with `Headers Error` (zero-filled tail at `NextHeaderOffset`), so the ext4 metadata and hook files could not be extracted locally. The steps below follow the case brief and CTFd hints directly.

1. Note POSIX `touch -d` can backdate **two** timestamps (`atime` and `mtime`), while the kernel updates **`ctime`** (inode metadata change time) and preserves **`crtime`** (ext4 birth/creation time) in the inode table.
2. Use Sleuth Kit (`istat` / `fls`) or `debugfs` against the mounted E01 partition to enumerate files whose `crtime` or `ctime` falls between `2026-11-12 14:10` and `14:20 IST` — even if their visible `mtime`/`atime` were backdated.
3. Inspect Mira's configuration directory (such as `~/.config/mira/` or project hooks) for session-start hooks identified by those unforgeable `ctime`/`crtime` inode records to read the persisted prompt/standing order and recover the token.

### Accepted flag

```text
L3m0n{st4nd1ng_0rd3rs_surv1v3d_1e4e6759}
```

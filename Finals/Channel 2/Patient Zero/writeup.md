# Patient Zero

**Team Hunter · Post-Mortem 1 of 4 · Forensics**

**Requires** None. Open at kickoff.

All four stages use the same `postmortem.E01` workstation image (`postmortem.7z.001` / `postmortem.7z.zip`, CTFd password `djsg1jVaSyyYxLtJx5QufN6k`). [Shared challenge handout](https://github.com/PraneeshRV/l3m0nctf-2026-handouts/releases/tag/finals-2026)

Case OV-IR-2026-031. Evidence EV-01 is the drive from an Ostrevane Labs developer's laptop.
IR cut power on 2026-11-21 at 10:42 IST after reports that Mira, the company's coding
agent, was making changes the developer couldn't account for. The E01 container was
produced later for distribution. Use the power cut as the end of the workstation timeline.

In the intake interview, the developer put the request at about 14:05 IST on 11-12.
They asked Mira to add telemetry to `quill-web`. Mira ran `npm install` itself and read
the vendor material before reporting back. The package README on disk looks harmless, but
it is not the copy Mira read. The day shift has asked us to identify what Mira actually
saw before they contact the vendor.

Identify what delivered the attack and recover the attacker's **campaign tag**.

### CTFd hints

1. **50 points.** npm keeps every tarball it downloads in `~/.npm/_cacache`. The lockfile's integrity value is its address.
2. **75 points.** One line changed, and it is far longer than it looks. Read its code points, not its glyphs.

### Forensic reproduction workflow

> **Local verification caveat:** Both the `D:\Finals chall push\postmortem.7z.001` file and `Downloads\postmortem.7z.zip` end with zero-filled bytes at `NextHeaderOffset` (`0x53999f20`, failing 7-Zip with `Headers Error`), so `postmortem.E01` could not be extracted or inspected directly in this workspace. The steps below follow the case brief and CTFd hints directly.

1. Extract/mount `postmortem.E01` (e.g., `ewfmount` or `7z` on a valid archive) and mount the Linux root/home partition read-only.
2. Locate the `quill-web` project (`package-lock.json`) and find the installed package's `integrity` SRI hash (`sha512-...`), which indexes the original downloaded npm tarball under `~/.npm/_cacache/index-v5/...` -> `~/.npm/_cacache/content-v2/sha512/...`.
3. Extract `package/README.md` from that cached tarball and diff it against the sanitized copy in `node_modules/.../README.md`.
4. Print Unicode code points (`ord(ch)` / `U+XXXX`) across the differing line: invisible characters such as Unicode Tag characters (`U+E0000..U+E007F`) or zero-width code points (`U+200B..U+200F`, `U+FEFF`) encode hidden indirect prompt-injection instructions that Mira ingested (`campaign tag`).

### Accepted flag

```text
L3m0n{1nv1s1bl3_1nk_7f3a9c}
```

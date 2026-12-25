# challenge_10 — "Ghost in the Tree" — Official Writeup

**Category:** OSINT · **Difficulty:** Insane
**Real flag:** `L3m0n{56eb9b6e646fa9ba76ece64732034480}`

## Given
A git repository `citrine-labs-repo/` from a fictional company that claims to
have "scrubbed" it before release.

## Step 1 — The obvious grep
```
grep -r L3m0n . --include='*' | grep -v '\.git/'
-> config/ci.yaml:API_KEY=L3m0n{f849945e94a92dbf9f17a40cd7d916ac}
```
This is a decoy — the description warns "the key in the tree is a decoy".

## Step 2 — Deeper forensics: dangling commits
```
git fsck --full --lost-found
-> dangling commit a5421844b816134ee600860d84f438ae3e94b416
git log --oneline a5421844...
-> a542184 wip: beta recovery
-> 0c45436 wip: alpha recovery
```
Both commits' files (`recovery_alpha.txt`, `recovery_beta.txt`) claim the real
key is in the OTHER commit, with byte-reverse/XOR instructions pointing back and
forth. This is a closed loop — neither is the flag.

## Step 3 — Check every ref, not just branches
```
git show-ref
-> ... refs/heads/master
-> ... refs/notes/ops          <-- unusual! not a standard ref
```
An ops notes ref that isn't the git default (`refs/notes/commits`) is worth
investigating directly:
```
git log --format=%H -- README.md | tail -1    # find the initial commit hash
git notes --ref=ops show <that-hash>
-> ops-recovery: L3m0n{56eb9b6e646fa9ba76ece64732034480}
```

## Flag
```
L3m0n{56eb9b6e646fa9ba76ece64732034480}
```

## Why this defeats naive automation
Standard "scrubbed repo" recon — grep the tree, check `git log`, run
`git fsck --lost-found` — surfaces a decoy and then a closed two-commit loop
that cites itself. Nothing in that loop ever mentions git notes. The real flag
requires auditing the FULL ref namespace (`git show-ref` / `git for-each-ref`)
and noticing a ref that doesn't belong — then reading it with the right
subcommand (`git notes --ref=<name> show`).

## Running the full reference solver
```
bash solve.sh
```
prints the decoy, the dangling-commit loop, the full ref list, and finally the
real flag from the note.

Extract `citrine-labs-repo.zip` in this folder before running [solve.sh](solve.sh).

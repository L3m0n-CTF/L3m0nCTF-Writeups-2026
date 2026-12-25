# The Lemon Grove Leak

**Category:** Forensics / Git · **Difficulty:** Easy–Medium

- **Repository:** `github.com/lilo-and-stitch-blues/lemon-grove-storefront`
- **Visibility:** Public
- **Default branch:** `main`
- **Vulnerable ref:** `feature/ci-and-config` (not deleted after squash-merge)
- **Technique:** `git log --all` / `git branch -a` on a fresh clone

## 1. Summary

Lemon Grove's storefront has a public GitHub repository. Its default branch, `main`, has a clean, linear commit history — a CI-configuration feature was merged into it via a squash-merge, so `main` only shows one tidy commit for that whole feature, with nothing sensitive in it. What the developer forgot to do was delete the source branch, `feature/ci-and-config`, after the squash-merge landed. That branch is still pushed to the remote with its full, granular commit history intact — including an early commit that adds a `.gitattributes` file containing a `"staging webhook debug token"` comment: a base64 blob that decodes directly to the flag.

## 2. Recon: the repo looks clean at a glance

The storefront repo is public. Browsing it on GitHub, or checking out `main` and grepping the working tree, turns up nothing unusual — a normal-looking small e-commerce demo (product listing, checkout flow, a CI workflow, a README).

## 3. Clone fresh and scan the working tree

Starting from a completely fresh clone and running a recursive grep for the flag format:

```bash
git clone https://github.com/lilo-and-stitch-blues/lemon-grove-storefront.git
cd lemon-grove-storefront && grep -r "L3m0n{" . --include="*"
```

No matches are found in the checked-out working tree or on `main`, because the flag was stripped from commits reachable from `main`.

## 4. Look past `HEAD`: enumerate every ref on the remote

`git log` and a working-tree grep only see what is reachable from the checked-out branch. A squash-merge collapses a feature branch's history into one commit on `main`, leaving the source branch commits intact if that branch is still present on the remote:

```bash
git log --all --oneline --graph
# * 6120158 Wire up product loading in entrypoint
# * 867b908 Document CI in README
# * 4cf360b Configure CI and add .gitattributes
# | * 24f83cd Add .gitattributes for line-ending normalization
# | * 219a33b WIP: add CI workflow
# |/
# * d6938e4 Add checkout flow
# * f9b9a54 Add product listing module
# * 583a485 Initial commit: scaffold storefront

git branch -a
# * main
#   remotes/origin/HEAD -> origin/main
#   remotes/origin/feature/ci-and-config
#   remotes/origin/main
```

`feature/ci-and-config` diverges from `main` right after `WIP: add CI workflow` and was squash-merged rather than fast-forwarded, leaving `feature/ci-and-config` alive on the remote.

## 5. Pull the file straight from that branch

No checkout is required — `git show <ref>:<path>` reads the file directly out of the remote branch commit:

```bash
git show origin/feature/ci-and-config:.gitattributes
```

Output:

```text
* text=auto eol=lf
*.png binary
*.jpg binary
# staging webhook debug token, remove before merge: TDNtMG57NGMzZjEyYWE2OGRjOGViZDhkMDNjZDg4N2RmM2U4MGV9
```

(On Git Bash for Windows / MSYS2, prefix with `MSYS_NO_PATHCONV=1` so `<ref>:<path>` is not mangled as a POSIX path.)

## 6. Decode the flag

```bash
echo "TDNtMG57NGMzZjEyYWE2OGRjOGViZDhkMDNjZDg4N2RmM2U4MGV9" | base64 -d
```

Decoded flag:

```text
L3m0n{4c3f12aa68dc8ebd8d03cd887df3e80e}
```

## 7. Automated confirmation

Run the included script [solve.sh](solve.sh) against the public repository:

```bash
./solve.sh https://github.com/lilo-and-stitch-blues/lemon-grove-storefront.git
```

Output:

```text
[+] FLAG: L3m0n{4c3f12aa68dc8ebd8d03cd887df3e80e}
```

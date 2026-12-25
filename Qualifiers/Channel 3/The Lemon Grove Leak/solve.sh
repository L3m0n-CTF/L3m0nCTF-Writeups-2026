#!/usr/bin/env bash
# Reference solve for Lemon Grove Leak.
#
# Usage:
#   ./solve.sh <repo-url-or-local-path>
#
# Works against a real GitHub URL (https://github.com/<org>/<repo>.git)
# once pushed, or a local path/bare repo for testing.
set -euo pipefail

if [ $# -ne 1 ]; then
  echo "Usage: $0 <repo-url-or-local-path>"
  exit 1
fi

SRC="$1"
WORKDIR="$(mktemp -d)"
trap 'rm -rf "$WORKDIR"' EXIT

echo "[*] Cloning $SRC ..."
git clone -q "$SRC" "$WORKDIR/clone"
cd "$WORKDIR/clone"

echo "[*] Surface scan of the checked-out tree (should find nothing):"
grep -r "L3m0n{" . --include="*" 2>/dev/null && echo "    (unexpectedly found something above)" \
  || echo "    nothing found -- repo looks clean at a glance"

echo
echo "[*] git log --all --oneline --graph:"
git log --all --oneline --graph

echo
echo "[*] Branches known to the remote:"
git branch -a

# Find any ref other than main/HEAD that isn't reachable from main.
CANDIDATE_REF="$(git for-each-ref --format='%(refname)' refs/remotes/origin \
  | grep -v -E '/(HEAD|main)$' | head -n1 || true)"

if [ -z "$CANDIDATE_REF" ]; then
  echo "[-] No extra branch found -- nothing to check out."
  exit 1
fi

echo
echo "[*] Found extra branch: $CANDIDATE_REF -- pulling .gitattributes from it"
# MSYS_NO_PATHCONV is scoped to just this command: Git Bash for Windows
# (MSYS2) auto-converts unix-looking path arguments before git ever sees
# them, which mangles the `<ref>:<path>` syntax here (e.g.
# "origin/foo:.gitattributes" becomes a garbled Windows path). Setting
# it for the whole script instead would break OTHER path arguments
# (like the mktemp -d WORKDIR above) that actually need that
# conversion on Windows -- so it's set only for this one invocation.
# No-op on Linux/macOS either way.
MSYS_NO_PATHCONV=1 git show "${CANDIDATE_REF}:.gitattributes" > "$WORKDIR/leaked.gitattributes" 2>/dev/null || {
  echo "[-] .gitattributes not found on $CANDIDATE_REF"
  exit 1
}
cat "$WORKDIR/leaked.gitattributes"

LINE="$(grep -i 'remove before merge' "$WORKDIR/leaked.gitattributes" || true)"
if [ -z "$LINE" ]; then
  echo "[-] No base64 blob comment found."
  exit 1
fi

B64="$(echo "$LINE" | sed -E 's/.*remove before merge: *//')"
FLAG="$(echo "$B64" | base64 -d)"

echo
echo "[+] FLAG: $FLAG"

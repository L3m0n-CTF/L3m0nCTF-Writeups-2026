#!/usr/bin/env bash
# Reference solver for challenge_10 "Ghost in the Tree". git-only.
set -e
cd "$(dirname "$0")/citrine-labs-repo"

echo "[1] working-tree / log grep (finds only the decoy):"
grep -r "L3m0n" . --include="*" 2>/dev/null | grep -v "\.git/" || true

echo
echo "[2] git fsck --lost-found (dangling commits):"
git fsck --full --lost-found 2>/dev/null | grep "dangling commit"

echo
echo "[3] showing the dangling tip and walking its parent (both decoys):"
HB=$(git fsck --full 2>/dev/null | awk '/dangling commit/{print $3}')
git log --oneline "$HB"
echo "--- HB content ---"; git show "$HB" --stat 2>/dev/null | tail -5
echo "--- HA (parent) content ---"; git show "$HB"^ --stat 2>/dev/null | tail -5
echo "(both are checkpoint decoys cross-referencing each other - a dead end)"

echo
echo "[4] checking ALL refs for anything unusual (notice refs/notes/ops):"
git show-ref

echo
echo "[5] reading the git note on the initial commit:"
A=$(git log --format=%H -- README.md | tail -1)
echo "initial commit: $A"
git notes --ref=ops show "$A"

#!/bin/sh
# _SHARED/entrypoint.flag.sh — canonical dynamic-flag bootstrap (no shared secret).
# Copy into each RUNTIME challenge (Pwn / Crypto / OSINT) as the entrypoint,
# or `. /entrypoint.flag.sh` from a wrapper. See flagging-standard.md.
set -eu

: "${FLAG_PREFIX:=L3m0n}"

# 1) Per-instance secret material: random, generated locally (NOT injected).
: "${INSTANCE_SEED:=$(head -c32 /dev/urandom | xxd -p | tr -d '\n')}"
export INSTANCE_SEED

# 2) The flag. Operator override (FLAG=...) wins; else default fixed flag.
: "${FLAG:=L3m0n{eb0edf86790b313a19cb94f25276f9e4}}"
export FLAG

# 3) Register the flag so the scoreboard can be told what it is.
mkdir -p /flags 2>/dev/null || true
printf '%s\t%s\t%s\n' "$(date -u +%FT%TZ 2>/dev/null || echo now)" "$(hostname)" "$FLAG" \
  >> /flags/registry.txt 2>/dev/null || true
echo "[flag] $FLAG"

# 4) Helper: derive internal per-instance material (no secret; seed is random).
#    usage: KEY=$(derive handshake:0 16)   NONCE=$(derive nonce 24)
derive() { printf '%s' "${INSTANCE_SEED}:$1" | sha256sum | cut -c1-"${2:-16}"; }

# 5) Optional shared-instance rotation. If FLAG_ROTATE_SECONDS is set, run a
#    sidecar/cron that re-invokes this script every N seconds and reloads the
#    service; the scoreboard tracks the current flag. (No-op here by default.)

exec "$@"

#!/usr/bin/env bash
# Undertow Reference Solver (Bash / debugfs / openssl)
# Recovers the deleted rotate_keys.sh revisions from the ext4 journal,
# identifies the authoritative salt, and decrypts the credential vault.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
IMG="${1:-${SCRIPT_DIR}/../chal/nas-srv01.img}"

if [ ! -f "$IMG" ]; then
  if [ -f "${IMG}.xz" ]; then
    echo "[*] Decompressing ${IMG}.xz..."
    xz -d -k "${IMG}.xz"
  else
    echo "[-] Image file not found: $IMG"
    exit 1
  fi
fi

echo "============================================================"
echo "[*] Undertow Solver: Analyzing $IMG"
echo "============================================================"

TMPDIR="$(mktemp -d /tmp/undertow_solve.XXXXXX)"
cleanup() {
  rm -rf "$TMPDIR"
}
trap cleanup EXIT

# 1. Extract live filesystem artifacts
echo "[*] Step 1: Extracting live configuration and vault files..."
debugfs -R "dump /etc/hostname ${TMPDIR}/hostname" "$IMG" >/dev/null 2>&1
debugfs -R "dump /srv/ops/asset_tag.txt ${TMPDIR}/asset_tag.txt" "$IMG" >/dev/null 2>&1
debugfs -R "dump /srv/ops/vault.bin ${TMPDIR}/vault.bin" "$IMG" >/dev/null 2>&1
debugfs -R "dump /srv/ops/rotate_keys.sh.bak ${TMPDIR}/bak" "$IMG" >/dev/null 2>&1

HOST="$(tr -d '\r\n' < "${TMPDIR}/hostname")"
SERIAL="$(grep '^Chassis-Serial:' "${TMPDIR}/asset_tag.txt" | awk '{print $2}' | tr -d '\r\n')"
RACK="$(grep '^Rack-Asset:' "${TMPDIR}/asset_tag.txt" | awk '{print $2}' | tr -d '\r\n')"

echo "    Hostname       : $HOST"
echo "    Chassis-Serial : $SERIAL"
echo "    Rack-Asset     : $RACK (decoy serial)"

# 2. Inspect timestomped backup
echo -e "\n[*] Step 2: Checking planted backup metadata (/srv/ops/rotate_keys.sh.bak)..."
debugfs -R "stat /srv/ops/rotate_keys.sh.bak" "$IMG" 2>/dev/null | grep -E "(ctime|mtime|atime|crtime)" || true

BAK_SALT="$(grep -oP 'SALT="\K[0-9a-f]{24}' "${TMPDIR}/bak" || true)"
echo "    Planted .bak Salt: $BAK_SALT"

# 3. Dump the journal (inode 8) and extract revisions
echo -e "\n[*] Step 3: Dumping ext4 journal (inode 8)..."
debugfs -R "dump <8> ${TMPDIR}/journal.bin" "$IMG" >/dev/null 2>&1

# Find all occurrences of SALT="..." in journal order
mapfile -t JOURNAL_SALTS < <(grep -aobP 'SALT="\K[0-9a-f]{24}' "${TMPDIR}/journal.bin" | cut -d: -f2 | awk '!seen[$0]++')

echo "    Recovered salts from journal (chronological order):"
for i in "${!JOURNAL_SALTS[@]}"; do
  echo "      Revision $((i+1)): ${JOURNAL_SALTS[$i]}"
done

# 4. Attempt unsealing vault with candidates (newest journal revision first)
echo -e "\n[*] Step 4: Testing key derivations against /srv/ops/vault.bin..."

IV="$(printf '%s' "$SERIAL" | md5sum | cut -c1-32)"

# Test planted .bak first to prove it fails
if [ -n "$BAK_SALT" ]; then
  BAK_KEY="$(printf '%s:%s:%s' "$HOST" "$SERIAL" "$BAK_SALT" | sha256sum | cut -c1-64)"
  if openssl enc -d -aes-256-cbc -K "$BAK_KEY" -iv "$IV" -in "${TMPDIR}/vault.bin" -out "${TMPDIR}/plain_bak.txt" 2>/dev/null; then
    echo "    [!] Planted .bak opened vault (unexpected!)"
  else
    echo "    [-] Planted .bak salt ($BAK_SALT) failed authentication/padding (as expected - timestomped plant)."
  fi
fi

# Test journal revisions in reverse order (newest first)
SOLVED=0
for (( idx=${#JOURNAL_SALTS[@]}-1 ; idx>=0 ; idx-- )) ; do
  SALT="${JOURNAL_SALTS[$idx]}"
  KEY="$(printf '%s:%s:%s' "$HOST" "$SERIAL" "$SALT" | sha256sum | cut -c1-64)"
  
  if openssl enc -d -aes-256-cbc -K "$KEY" -iv "$IV" -in "${TMPDIR}/vault.bin" -out "${TMPDIR}/unsealed.txt" 2>/dev/null; then
    echo -e "\n[+] SUCCESS! Authoritative salt found: $SALT (Revision $((idx+1)))"
    echo "============================================================"
    cat "${TMPDIR}/unsealed.txt"
    echo "============================================================"
    FLAG="$(grep -oE 'L3M0N\{[^}]+\}' "${TMPDIR}/unsealed.txt" || true)"
    echo -e "\n[+] FLAG: $FLAG"
    SOLVED=1
    break
  else
    echo "    [-] Journal salt $SALT failed decryption."
  fi
done

if [ "$SOLVED" -ne 1 ]; then
  echo "[-] Failed to unseal vault."
  exit 1
fi

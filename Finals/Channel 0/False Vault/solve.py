#!/usr/bin/env python3
# Exploit de référence — false-vault.
# Créé par Espilon.
#
# Analyse hors-ligne, 100% stdlib. Reparse l'en-tête auto-descriptif, lit la clé
# XOR EN CLAIR, dé-XORe la section config, décode recovery_blob (base64) -> ESPILON{...}.
#
#   python3 solve/solve.py [chemin_firmware.bin]
import base64, os, re, struct, sys

def main():
    here = os.path.dirname(os.path.abspath(__file__))
    default_path = os.path.join(here, "firmware.bin")
    if not os.path.exists(default_path):
        default_path = os.path.join(here, "..", "public", "firmware.bin")
    path = sys.argv[1] if len(sys.argv) > 1 else default_path
    d = open(path, "rb").read()

    # 1. magic
    assert d[:4] == b"ESPU", "magic ESPU absent -> pas une image OTA ESP"

    # 2. en-tête : on LIT header_len/offsets, on ne les suppose pas
    (version, header_len, img_len,
     fw_off, fw_len, cfg_off, cfg_len) = struct.unpack_from("<HHIIIII", d, 4)
    key_len = d[28]
    key = d[29:29 + key_len]
    flags = d[37]
    print(f"[i] version={version:#06x} header_len={header_len} img_len={img_len}")
    print(f"[i] fw_off={fw_off} fw_len={fw_len} cfg_off={cfg_off} cfg_len={cfg_len}")
    print(f"[i] flags={flags:#04x} ({'SIGNÉE' if flags & 1 else 'NON signée'})")
    print(f"[i] xor_key (en clair) = {key.hex()} (key_len={key_len})")

    # 3. carve config
    cfg = d[cfg_off:cfg_off + cfg_len]

    # 4. dé-XOR
    plain = bytes(cfg[i] ^ key[i % key_len] for i in range(len(cfg)))
    text = plain.decode(errors="replace")
    print("[i] config déchiffrée :")
    for line in text.splitlines():
        print("    " + line)

    # 5/6. recovery_blob -> base64 -> flag
    flag = None
    for line in text.splitlines():
        if line.startswith("recovery_blob="):
            flag = base64.b64decode(line.split("=", 1)[1]).decode()
    if flag:
        print("\n[+] FLAG:", flag)
        sys.exit(0)
    print("\n[-] recovery_blob introuvable")
    sys.exit(1)

if __name__ == "__main__":
    main()

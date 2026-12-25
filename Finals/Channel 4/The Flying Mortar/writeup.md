# Write-up — The Flying Mortar (Act VI)

## 1. Gameplay and why the score is unreachable
Players receive `stupa.gb` (a 32 KiB DMG Game Boy ROM), `stupa.sym`, and `stupa_notes.txt`.
In gameplay, Baba Yaga flies her mortar collecting falling skulls (`+1` score) while avoiding pine trees (`-1` life out of 3) and gathering three sigils (`I`, `II`, `III`). Reaching `SCORE >= 9999` honestly is practically impossible in a normal run, and worse still, the HUD moon counter (`MOON` at `0xC108`) is never incremented anywhere in normal gameplay.

## 2. The leaked symbol table and false traps
- **`stupa_notes.txt` margin flag**: `L3m0n{694de489b8ef46da58909e38aa1fcf39}` (fails the Thrice-Nine Seal).
- **ROM `strings` decoy**: `YAGA_DEBUG: cheat_override=L3m0n{edf1e8adcb3e8c97afa6778c6c09b0c5} -- try score=9999` (fails the Seal).
- **False cheat ("set score to 9999")**: `stupa.sym` exposes `score` (`C100`), `score_guard` (`C102`), `sigils` (`C104`), `sigils_guard` (`C105`), `order_code` (`C106`), `order_guard` (`C107`), `moon` (`C108`), `moon_guard` (`C109`), `state` (`C10A`), and `FLAGBUF` (`C120`).
  Poking only `SCORE = 9999` (`0x0F, 0x27` at `0xC100..0xC101`) — or even `SCORE` + `SCORE_G = 0x82AA` — causes `check_win()` to trigger `show_cheat()`, displaying `CHEAT DETECTED / ЯГА СМЕЁТСЯ` and writing `L3m0n{886d8ccc23cd7c25eebf9f6dbeb5f733}` to `FLAGBUF` (`sum = 301`, `301 % 27 = 4 != 0`, fails the Seal).

## 3. Reversing the guards and target values
Disassembling `stupa.gb` (SM83 / LR35902) around `init_wram_state`, `on_sigil_pickup`, and `check_win` reveals:
- Each guarded variable has an XOR shadow updated only inside event handlers (never recomputed per frame):
  - `SCORE_G == SCORE ^ 0xA5A5`
  - `SIGILS_G == SIGILS ^ 0x5A`
  - `ORDER_G == ORDER_CODE ^ 0x7C`
  - `MOON_G == MOON ^ 0x3C`
- `check_win()` requires all four guards to hold AND:
  - `SCORE >= 9999` -> `0x270F` (`SCORE_G = 0x82AA`)
  - `SIGILS == 0x07` (`SIGILS_G = 0x5D`, all three sigils collected)
  - `ORDER_CODE == 0x2F` (`ORDER_G = 0x53`, sigils collected `III -> II -> I`)
  - `MOON == 0x1B` (`MOON_G = 0x27`, "the moon counts to twenty-seven")

## 4. Decoding the real flag and Thrice-Nine Seal
Writing all ten bytes (`0xC100..0xC109`) in a running emulator (e.g., PyBoy, BGB, SameBoy, or mGBA) triggers `show_needle_room()`, which XOR-decodes the 40-byte `FLAG_XOR` table with `KEY[i] = (0x9E + 13 * i) & 0xFF` into `FLAGBUF` (`0xC120`) and draws it on screen:
`L3m0n{6ef8839c88897a74484460fe2e0137cd}`

Nibble sum: `243`, and `243 % 27 == 0` (`SEAL OK`).

## Solver

- [solve.py](solve.py)

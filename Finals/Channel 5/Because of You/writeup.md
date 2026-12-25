# Because of You — Writeup

## Challenge Overview
- **Category:** Forensics / Audio Steganography
- **File Given:** `tRUe.wav` (~21 MB 16-bit 48kHz WAV audio)
- **Flag Format:** `L3m0n{...}`

---

## 1. Initial Triage (`exiftool`)
Run `exiftool` on the provided audio track:
```bash
exiftool tRUe.wav
```

### Output:
```text
Title                           : TruE (Because of You)
Artist                          : HOYO-MiX
Album                           : Honkai Impact 3rd - Elysian Realm
Comment                         : L3m0n{Fake_Signet_Of_Origin}
Hint                            : Seek the true bearer of the Signet of Ego.
Duration                        : 0:01:47
```

We notice two important things:
1. **Decoy Flag:** The `Comment` tag contains `L3m0n{Fake_Signet_Of_Origin}`. This is a decoy flag planted to trap superficial triage.
2. **Passphrase Hint:** The `Hint` tag explicitly tells us:
   > "Her memory is sealed with the signet of Ego. Seek the true bearer ('Elysia') or crack the sound waves with rockyou.txt."

No external OSINT or complex custom math is required—the key `Elysia` is right there in the challenge file itself.

---

## 2. Extracting the Secret with steghide

Since the hint for the passphrase is provided in the metadata hint, we extract the hidden payload by entering:
```bash
steghide extract -sf tRUe.wav -p Elysia
```
Output:
```text
wrote extracted data to "flag.txt".
```

Read `flag.txt`:
```bash
cat flag.txt
```
```text
L3m0n{H13RD_31y514n_R341m}
```

## Flag
```
L3m0n{H13RD_31y514n_R341m}
```


Run [solve.py](solve.py) with `python solve.py /path/to/tRUe.wav`. It requires ExifTool and steghide and uses the passphrase indicated by the challenge.

## Reading the metadata clue

The Comment field contains a planted flag. The clue about the bearer of the Signet of Ego identifies Elysia as the passphrase for the supplied WAV.

[Published author writeup](https://github.com/shah2006suhail/L3m0nCTF2026_Fuer-Elysia_Writeups/blob/main/Because%20of%20You.md)

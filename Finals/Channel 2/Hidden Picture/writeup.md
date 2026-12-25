# Hidden Picture - Writeup

**Category:** Forensics  
**Difficulty:** Medium  
**Flag:** `L3m0n{745eacdeed57f81d6a2aa436d34634f1}`

---

### Initial Inspection
We're given a small image file `picture.png`. Opening it up in an image viewer just shows a tiny yellow graphic, dimensions 47x32. 

The first thing I usually do with suspicious images in CTFs is check metadata and look for appended data:
```bash
file picture.png
# picture.png: PNG image data, 47 x 32, 8-bit/color RGB, non-interlaced

exiftool picture.png
```
Running `exiftool` (or `strings`), there is an interesting Comment field in the `tEXt` chunk:
> *"width is not just for looks; shift by it"*

Keep that note about the width in mind for later.

### Carving the Payload
The file size is around 450 bytes, which felt slightly too big for a tiny 47x32 icon. Let's see if there's any file appended past the PNG's `IEND` marker:
```bash
binwalk picture.png
# or simply run unzip:
unzip picture.png
```
Sure enough, `unzip` extracts a file called `note.txt`:
```
Field notes - do not lose this file again.
Reminder to self: caesar shift used below = the picture's WIDTH (mod 26).
flag: G3h0i{745zvxyzzy57a81y6v2vv436y34634a1}
```

### Breaking the Caesar Cipher
The note tells us:
- Shift used = image width modulo 26
- Image width is 47 (from `file` or image properties)
- `47 % 26 = 21`

So the text was shifted forward by 21 positions (ROT21). To decrypt it and go back to normal, we shift forward by `26 - 21 = 5` (or shift backwards by 21):

Quick Python one-liner or CyberChef:
```python
def rot(s, n):
    res = []
    for c in s:
        if 'a' <= c <= 'z':
            res.append(chr((ord(c) - ord('a') + n) % 26 + ord('a')))
        elif 'A' <= c <= 'Z':
            res.append(chr((ord(c) - ord('A') + n) % 26 + ord('A')))
        else:
            res.append(c)
    return "".join(res)

print(rot("G3h0i{745zvxyzzy57a81y6v2vv436y34634a1}", 5))
```

Notice `G3h0i` shifts cleanly by 5 into `L3m0n`:
`G (+5) -> L`, `h (+5) -> m`, `i (+5) -> n`!

The hex payload inside the brackets decodes directly to:
`L3m0n{745eacdeed57f81d6a2aa436d34634f1}`

## Solver

- [solve.py](solve.py)

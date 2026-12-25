# License Validator - Writeup

**Category:** Reverse Engineering  
**Difficulty:** Medium  
**Binary:** `crackme` (64-bit ELF executable)  
**Flag:** `L3m0n{bf809a7f9dfc1d44dfd9ff1a8fe10981}`

---

### First Look
We're given an ELF binary called `crackme`.
Running `file` and `strings`:
```bash
$ file crackme
crackme: ELF 64-bit LSB pie executable, x86-64, version 1 (SYSV), dynamically linked, stripped

$ strings crackme | grep -i "L3m0n"
# Nothing returned!
```
Plain `strings` doesn't give away the flag. It's a standard license check style challenge where input gets transformed and compared against stored bytes.

### Decompiling in Ghidra / IDA
I loaded the binary into Ghidra. Since symbols are stripped, I jumped to `entry` and located `main`:

```c
int main(int argc, char **argv) {
    char input[128];
    printf("Enter license key: ");
    if (!fgets(input, sizeof(input), stdin)) return 1;
    
    // strip newline
    input[strcspn(input, "\n")] = 0;

    if (strlen(input) != 39) {
        puts("Invalid license length.");
        return 1;
    }

    if (validate_key(input)) {
        puts("Correct! Well reversed.");
        return 0;
    } else {
        puts("Incorrect key. Try again.");
        return 1;
    }
}
```

The length of the expected key is strictly 39 characters (which fits `L3m0n{` + 32-char hex + `}`).

Inside the validation function (`validate_key`):
```c
int validate_key(char *s) {
    for (int i = 0; i < 39; i++) {
        unsigned char expected = target[i];
        unsigned char transformed = (s[i] ^ (0x5A + i)) + (i * 3);
        if (transformed != expected) {
            return 0;
        }
    }
    return 1;
}
```

Every byte `s[i]` is processed through:
1. XOR with `(0x5A + i)`
2. Add `i * 3`
3. Compared to `target[i]` in `.rodata`

### Reversing the Math
Because each byte is checked independently without state passing between iterations, inverting it is very simple:
```
transformed = ((s[i] ^ (0x5A + i)) + i*3) & 0xff = target[i]
```
Subtract `i * 3` first, then XOR by `(0x5A + i)`:
```
s[i] = ((target[i] - i * 3) & 0xFF) ^ (0x5A + i)
```

We can extract `target` from `.rodata` using GDB, IDA, or python/objdump. The 39 bytes are:
```python
target = [
    0xa6, 0x93, 0xfa, 0x86, 0x18, 0x15, 0x92, 0xd4, 0xb8, 0x22, 0x36, 0xb3,
    0x4d, 0xd0, 0xbb, 0x47, 0xba, 0xbe, 0xbf, 0xbf, 0x76, 0xee, 0x5a, 0x8a,
    0x78, 0x92, 0x07, 0x27, 0x8a, 0xa1, 0x71, 0xc1, 0xb6, 0x6e, 0x1f, 0x71,
    0x54, 0x85, 0x7f
]
```

### Solve Script
```python
target = [
    0xa6, 0x93, 0xfa, 0x86, 0x18, 0x15, 0x92, 0xd4, 0xb8, 0x22, 0x36, 0xb3,
    0x4d, 0xd0, 0xbb, 0x47, 0xba, 0xbe, 0xbf, 0xbf, 0x76, 0xee, 0x5a, 0x8a,
    0x78, 0x92, 0x07, 0x27, 0x8a, 0xa1, 0x71, 0xc1, 0xb6, 0x6e, 0x1f, 0x71,
    0x54, 0x85, 0x7f
]

key = []
for i in range(len(target)):
    val = (target[i] - (i * 3)) & 0xFF
    char_code = val ^ (0x5A + i)
    key.append(chr(char_code))

print("".join(key))
```

Running it gives:
`L3m0n{bf809a7f9dfc1d44dfd9ff1a8fe10981}`

Testing against the executable:
```bash
$ ./crackme
Enter license key: L3m0n{bf809a7f9dfc1d44dfd9ff1a8fe10981}
Correct! Well reversed.
```
Done!

## Included Solver

- [solve.py](solve.py)

# Writeup: XOR Many-Time Pad

## Challenge Summary

We are given 20 ciphertexts (`ciphertexts.txt`), all encrypted with the **same XOR key**. This is a classic **many-time pad** vulnerability: XOR encryption is only secure when used as a one-time pad (key never reused). Reusing the key allows an attacker to recover plaintexts via frequency analysis.

## Vulnerability: Key Reuse in XOR

XOR encryption with a repeating key works as:

```
ciphertext[i] = plaintext[i] XOR key[i % key_length]
```

When the same key encrypts multiple messages, each key byte position sees the same plaintext XOR pattern. If we align ciphertexts by key position, each column is:

```
column[j] = plaintext_char[j] XOR key_byte
```

Since `plaintext_char` comes from English text, it follows known frequency distributions. By trying all 256 possible key bytes and measuring how closely the decrypted column matches English, we can recover each key byte.

## Attack Steps

### Step 1: Determine Key Length

Try key lengths from 4 to 32. For each candidate, recover the key using frequency analysis, then measure how well the decrypted text fits English. The key length with the lowest average chi-squared score (best fit) is correct.

### Step 2: For Each Key Position, Try All 256 Bytes

For key position `i` with key length `K`:
- Collect all ciphertext bytes at positions `i`, `i+K`, `i+2K`, ... from all messages
- For each candidate key byte `b` (0-255), XOR the column with `b`
- Compute chi-squared statistic against expected English letter frequencies
- The candidate with the **lowest** chi-squared wins

### Step 3: Decrypt All Messages

With the recovered key, XOR each ciphertext to get plaintexts. The flag is embedded naturally in one of the messages.

## Why Chi-Squared Works

English text has predictable letter frequencies:
- Space (~18%), 'e' (~12.7%), 't' (~9.1%), 'a' (~8.2%), 'o' (~7.5%), etc.

The chi-squared statistic measures how far the observed character distribution deviates from expected English. When the correct key byte is used, the decrypted characters closely match English frequencies, giving a low chi-squared score. Wrong key bytes produce random-looking characters with high chi-squared scores.

### Critical Detail: Use ALL Bytes Per Position

With 20 messages of ~90-120 characters and key length 16, each key position has approximately `20 * (100/16) ≈ 125` data points. This is crucial — using only one byte per message (just the byte at offset `i`) gives only 20 data points, which is insufficient for reliable frequency analysis.

## Solve Script Output

```
$ python solve.py

[*] Searching for key length...
[+] Best key length: 32 (avg chi2: 23.99)
[*] Recovering key via chi-squared frequency analysis...
[+] Key (hex): fc8e4648c6c984419b31fa74840027bcfc8e4648c6c984419b31fa74840027bc
[+] FLAG: L3m0n{f85dbe01d2f6cb42a45c08683987504e}
```

Note: The auto-detection picks key length 32 (a multiple of 16), but since 32 is double the actual key, the recovered 32-byte key is just the 16-byte key repeated. The flag is still found correctly.

## Key Takeaways

1. **Never reuse XOR keys** — XOR with a repeating key is equivalent to a Vigenère cipher, which is broken by frequency analysis.
2. **Use proper cryptographic primitives** — AES-GCM, ChaCha20-Poly1305, or any authenticated encryption scheme.
3. **More data = easier to break** — With more ciphertexts encrypted under the same key, frequency analysis becomes more reliable and requires less sophisticated techniques.

## Included Solver

- [solve.py](solve.py)

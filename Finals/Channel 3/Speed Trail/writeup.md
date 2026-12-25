# Speed Trial - Writeup

**Category:** Crypto  
**Difficulty:** Hard  
**Type:** Static (`speed_trial.zip`)  
**Flag:** `L3m0n{fe3a6e74ffbdf089c1287c772c953a8f}`

---

### Challenge Overview
Extracting `dist/speed_trial.zip` gives two files:
- `chall.py`: The challenge specification and generator script.
- `challenges.txt`: 1,000 chained rounds followed by `FLAG_ENC` and `FLAG_TAG`.

Opening `challenges.txt` reveals:
```
# === L3mOn Corp Speed Trial (Static Edition) ===
# 1000 chained rounds. Decode Round i to unlock Round i+1, then decrypt the flag.
ROUND 1/1000 recipe=xor key=0x4a ciphertext=...
LOCKED 2/1000 ...
LOCKED 3/1000 ...
...
LOCKED 1000/1000 ...
FLAG_ENC=...
FLAG_TAG=...
```

Because Rounds 2 through 1000 are encrypted with a SHAKE-256 keystream derived from the chained SHA-256 state of all preceding plaintexts, you cannot read ahead, skip rounds, brute-force 16–24 character CSPRNG plaintexts (`>= 75` bits each), or solve the challenge manually/by pasting into a tool. The only way to solve it is to write a script that decodes all 1,000 rounds sequentially.

---

### Understanding `chall.py`
1. **Initial state:**
   ```python
   INITIAL_STATE = hashlib.sha256(b"L3mOn_Speed_Trial_v2").digest()
   ```
2. **Five encoding recipes:**
   - `b64`: Standard Base64 encoding of the lowercase ASCII plaintext.
   - `hex`: Hex encoding of the plaintext bytes.
   - `xor`: Each byte XORed with single-byte `key=0x<HH>` and hex-encoded.
   - `rot`: Caesar shift forward by `shift=<N>` over `a-z`.
   - `rev`: Reversed string (`plain[::-1]`).
3. **State chaining & unlocking:**
   After recovering `plain` for round `i`:
   ```python
   state = hashlib.sha256(state + f"|{i}|{plain}".encode()).digest()
   ```
   Round `i + 1` is unlocked by XORing its ciphertext bytes with:
   ```python
   mask = hashlib.shake_256(
       b"round|" + (i + 1).to_bytes(4, "big") + state
   ).digest(len(ct))
   ```
4. **Flag decryption:**
   After round 1000:
   ```python
   flag_key = hashlib.sha256(b"flag-key|" + state).digest()
   # Verify HMAC-SHA256(flag_key, flag_enc) == flag_tag
   flag_mask = hashlib.shake_256(b"flag-stream|" + flag_key).digest(len(flag_enc))
   flag = xor_bytes(flag_enc, flag_mask).decode()
   ```

---

### Solver
Running `python3 solve.py` processes all 1,000 rounds sequentially in under a tenth of a second:
```bash
$ python3 solve.py
Solved 1000 chained rounds: {'b64': ..., 'hex': ..., 'rev': ..., 'rot': ..., 'xor': ...}
Flag: L3m0n{fe3a6e74ffbdf089c1287c772c953a8f}
```

Flag captured: `L3m0n{fe3a6e74ffbdf089c1287c772c953a8f}`

The board calls this challenge **Speed Trail**. The bundled [solve.py](solve.py) uses the static handout.

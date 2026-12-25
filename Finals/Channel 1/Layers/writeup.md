# Writeup — Layers (Crypto)

## Quick look

We're given `encoder.py` (the script that encrypted the flag) and `output.txt` (the encrypted output). The idea is to reverse the encoding pipeline.

## The encoding pipeline

Looking at `encoder.py`, the flag goes through three transformations:

1. XOR with a repeating key
2. Base64 encode
3. Reverse the string

So `output.txt` is a reversed Base64 string of the XOR'd flag.

## Finding the key

There's a hint in the challenge description about a "birthday snack, all caps, no underscore" — since this is the L3m0n CTF, the key is just `L3M0N`.

## Reversing it

To undo it, we just go backwards:
1. Reverse `output.txt` back
2. Base64 decode
3. XOR with `L3M0N` again (XOR is its own inverse)

```python
import base64

KEY = b"L3M0N"
cipher = open("output.txt").read().strip()
step1 = base64.b64decode(cipher[::-1])
flag = bytes(b ^ KEY[i % len(KEY)] for i, b in enumerate(step1))
print(flag.decode())
```

Pretty simple once you figure out the key. The main trick is reading the encoder carefully and applying the steps in reverse order.

## Flag
```
L3m0n{7a3d7ffbcf06812f575f5daccc41e407}
```

## Skills tested
- Reading and understanding an encoding script
- Reversing a multi-step transform
- Repeating-key XOR
- Base64

The bundled [solve.py](solve.py) reads [output.txt](dist/output.txt).

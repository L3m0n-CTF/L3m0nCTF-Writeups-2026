#!/usr/bin/env python3
"""
solve.py -- Solves the rev-turnstile challenge.

The transformation chain per byte i is:
  1. XOR with xor_keys[i]
  2. Rotate left by (2*i + 1) bits
  3. Swap high and low nibbles

To invert: reverse the operations in reverse order.
"""

XOR_KEYS = [0x41, 0x7B, 0x2C, 0x9E, 0x53, 0xD7, 0x64, 0x1A, 0x8F, 0xB2]

EXPECTED = [0x26, 0x84, 0xe8, 0x35, 0x63, 0xf2, 0x26, 0x13, 0x3c, 0x70]

ENC_FLAG = [0x3c, 0x41, 0x35, 0x08, 0x26, 0x49, 0x03, 0x0f, 0x5f, 0x21, 0x04, 0x41, 0x3c, 0x67, 0x24, 0x03, 0x1c, 0x4b, 0x31, 0x33, 0x2f, 0x06, 0x68, 0x48, 0x35]

def rotl(v, n):
    """Rotate left v by n bits (8-bit)."""
    n &= 7
    return ((v << n) | (v >> (8 - n))) & 0xFF

def rotr(v, n):
    """Rotate right v by n bits (8-bit)."""
    return rotl(v, 8 - (n & 7))

def swap_nibbles(v):
    """Swap high and low 4-bit nibbles."""
    return ((v & 0x0F) << 4) | ((v & 0xF0) >> 4)

def reverse_transform(expected):
    """Reverse the transformation chain to recover the password."""
    password = []
    for i, exp in enumerate(expected):
        v = exp
        # Reverse step 3: swap nibbles (self-inverse)
        v = swap_nibbles(v)
        # Reverse step 2: rotate right
        v = rotr(v, 2 * i + 1)
        # Reverse step 1: XOR (self-inverse)
        v ^= XOR_KEYS[i]
        password.append(chr(v))
    return "".join(password)


def decrypt_flag(enc_flag, password):
    """XOR each encrypted flag byte with password[i % 10]."""
    return "".join(chr(e ^ ord(password[i % len(password)]))
                    for i, e in enumerate(enc_flag))


def main():
    password = reverse_transform(EXPECTED)
    print(f"[*] Recovered password: {password}")

    flag = decrypt_flag(ENC_FLAG, password)
    print(f"[+] FLAG: {flag}")

    # Verify by running forward
    def rotl_fwd(v, n):
        n &= 7
        return ((v << n) | (v >> (8 - n))) & 0xFF

    for i, ch in enumerate(password):
        v = ord(ch)
        v ^= XOR_KEYS[i]
        v = rotl_fwd(v, 2 * i + 1)
        v = swap_nibbles(v)
        assert v == EXPECTED[i], f"Mismatch at position {i}: got 0x{v:02x}, expected 0x{EXPECTED[i]:02x}"

    print("[+] Verification passed -- all transformations match.")


if __name__ == "__main__":
    main()

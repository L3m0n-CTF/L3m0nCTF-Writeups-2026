#!/usr/bin/env python3
"""
Found this on our dev's desktop next to a sticky note that just says
"key = birthday snack, all caps, no underscore". He swears this scheme
is "basically unbreakable". output.txt is what came out the other end.
"""
import base64

KEY = b"???"  # figure out the key from the sticky note


def xor_repeating(data: bytes, key: bytes) -> bytes:
    return bytes(b ^ key[i % len(key)] for i, b in enumerate(data))


def encode(flag: bytes) -> str:
    step1 = xor_repeating(flag, KEY)
    step2 = base64.b64encode(step1).decode()
    step3 = step2[::-1]
    return step3


if __name__ == "__main__":
    # this is just here to show you HOW output.txt was produced.
    # your job is to write the inverse and run it on output.txt.
    print("This script only shows the forward transform. Reverse it yourself!")

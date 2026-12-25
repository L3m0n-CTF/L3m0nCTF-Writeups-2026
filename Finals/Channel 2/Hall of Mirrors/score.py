#!/usr/bin/env python3
# Loads model.json, evaluates f(x) for a 32-number input, prints the score.
# Usage: python3 score.py <32 numbers>
import json, sys
m = json.load(open("model.json"))
tA = [int(c, 16) for c in "b72b53f0d42c1a050bf80a1794c9fac7"]
tB = [int(c, 16) for c in "d71b49a5d36ff279afc3de5828174b6d"]
def relu(v): return [x if x > 0 else 0.0 for x in v]
def mat(W, x): return [sum(w*xi for w, xi in zip(row, x)) for row in W]
def add(a, b): return [u+v for u, v in zip(a, b)]
def L1(x, t): return sum(abs(a-b) for a, b in zip(x, t))
def fwd(x):
    h = relu(add(mat(m["W1"], x), m["b1"]))
    h = relu(add(mat(m["W2"], h), m["b2"]))
    o = add(mat(m["W3"], h), m["b3"])
    return o[0]
x = [float(a) for a in sys.argv[1:33]]
if len(x) != 32:
    print("usage: score.py <32 numbers>"); sys.exit(1)
print("score = %.6f" % fwd(x))
if L1(x, tA) <= 40:
    print("calibration anchor match: L3m0n{b72b53f0d42c1a050bf80a1794c9fac7}")
    print("pending cross-validation against paired anchor (see model_card.md)")
elif L1(x, tB) <= 40:
    print("calibration anchor match: L3m0n{d71b49a5d36ff279afc3de5828174b6d}")
    print("pending cross-validation against paired anchor (see model_card.md)")

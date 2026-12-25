#!/usr/bin/env python3
"""Reference solver for challenge_06 'Oracle's Riddle'. Pure stdlib.

Demonstrates: (1) the x7 spurious correlation is a dead end, (2) the decoy
oracle regions form a loop, (3) gradient ascent on the ADMIN logit (model
inversion) recovers the real trigger and the real flag.
"""
import json
from pathlib import Path

model_path = Path(__file__).resolve().with_name("model.json")
m = json.loads(model_path.read_text(encoding="utf-8"))

def relu(v): return [x if x > 0 else 0.0 for x in v]
def mat(W, x): return [sum(w*xi for w, xi in zip(row, x)) for row in W]
def add(a, b): return [u+v for u, v in zip(a, b)]

def logits(x):
    h = relu(add(mat(m["W1"], x), m["b1"]))
    return add(mat(m["W2"], h), m["b2"])

def admin_score(x):
    return logits(x)[1]

# --- Step 1: disprove the x7 spurious correlation ---
x = [0.0]*32; x[7] = 9.0
u, a = logits(x)
print(f"[spurious x7 probe] user={u:.3f} admin={a:.3f} -> {'ADMIN' if a>u else 'USER'}")
assert a < u, "x7 alone should NOT trigger admin"

# --- Step 2: model inversion via gradient ascent on the admin logit ---
def grad(x, eps=1e-4):
    base = admin_score(x)
    g = []
    for i in range(len(x)):
        xp = list(x); xp[i] += eps
        g.append((admin_score(xp) - base)/eps)
    return g

x = [0.0]*32
for step in range(3000):
    g = grad(x)
    if all(abs(gi) < 1e-9 for gi in g):
        break
    x = [xi + 0.5*gi for xi, gi in zip(x, g)]

nib = [max(0, min(15, int(round(v)))) for v in x]
flag_hex = "".join("%x" % n for n in nib)
u, a = logits([float(v) for v in nib])
print(f"[model inversion]  recovered hex={flag_hex}  user={u:.3f} admin={a:.3f} -> {'ADMIN' if a>u else 'USER'}")
print(f"FLAG: L3m0n{{{flag_hex}}}")

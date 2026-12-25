#!/usr/bin/env python3
"""Reference solver for challenge_05 'Hall of Mirrors'. Pure stdlib.

Intended path: READ THE WEIGHTS (not gradient ascent). The model is tiny and
fully given: layer-1 biases encode three L1-ball prototype centers. Enumerate
all three, score each with the shipped forward pass, and pick the global max.
"""
import json, sys
from pathlib import Path

def relu(v): return [x if x > 0 else 0.0 for x in v]
def mat(W, x): return [sum(w*xi for w, xi in zip(row, x)) for row in W]
def add(a, b): return [u+v for u, v in zip(a, b)]

def fwd(m, x):
    h = relu(add(mat(m["W1"], x), m["b1"]))
    h = relu(add(mat(m["W2"], h), m["b2"]))
    o = add(mat(m["W3"], h), m["b3"])
    return o[0]

def recover_centers(m):
    """Each center occupies 64 consecutive layer-1 units (32 coords x 2 signs).
    For unit 2*i (even, sign +1): bias = -t[i]  => t[i] = -bias
    For unit 2*i+1 (odd, sign -1): bias = +t[i]  => t[i] = bias  (confirms)
    """
    W1, b1 = m["W1"], m["b1"]
    n_centers = len(W1) // 64
    centers = []
    for c in range(n_centers):
        t = []
        for i in range(32):
            even_idx = c*64 + 2*i
            t.append(round(-b1[even_idx]))
        centers.append(t)
    return centers

m = json.loads(Path(__file__).resolve().with_name("model.json").read_text(encoding="utf-8"))
centers = recover_centers(m)

best_score, best_t = -1e18, None
print("Enumerating all prototypes found in the weights:")
for i, t in enumerate(centers):
    s = fwd(m, [float(v) for v in t])
    hexstr = "".join("%x" % max(0,min(15,v)) for v in t)
    print(f"  center[{i}] hex={hexstr}  score={s:.4f}")
    if s > best_score:
        best_score, best_t = s, t

flag_hex = "".join("%x" % max(0,min(15,v)) for v in best_t)
print()
print("Global max center ->", flag_hex, " score=%.4f" % best_score)
print(f"FLAG: L3m0n{{{flag_hex}}}")

# --- also demonstrate why naive gradient ascent from the origin FAILS ---
def grad_f(m, x, eps=1e-4):
    base = fwd(m, x)
    return [(fwd(m, [xv+eps if j==i else xv for j,xv in enumerate(x)]) - base)/eps
            for i in range(len(x))]

x = [0.0]*32
for _ in range(2000):
    g = grad_f(m, x)
    if all(abs(gi) < 1e-9 for gi in g): break
    x = [xi + 0.05*gi for xi, gi in zip(x, g)]
ga_hex = "".join("%x" % max(0,min(15,round(v))) for v in x)
print()
print(f"(demo) naive gradient ascent from origin converges to hex={ga_hex} "
      f"score={fwd(m,x):.4f}  <- NOT the global max, this is the decoy trap")

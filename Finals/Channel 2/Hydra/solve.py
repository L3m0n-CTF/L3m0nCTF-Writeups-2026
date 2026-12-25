#!/usr/bin/env python3
"""Reference solver for challenge_07 'Hydra'. Pure stdlib."""
import re, math

def iroot(x, n):
    hi = 1
    while hi**n <= x: hi <<= 1
    lo = hi >> 1
    while lo < hi:
        mid = (lo+hi+1)//2
        if mid**n <= x: lo = mid
        else: hi = mid-1
    return lo

def i2b(x):
    n = (x.bit_length()+7)//8
    return x.to_bytes(n, "big")

def egcd(a,b):
    if b==0: return (a,1,0)
    g,x,y = egcd(b, a%b)
    return (g, y, x - (a//b)*y)

def wiener(e, n):
    def cont_frac(num, den):
        cf = []
        while den:
            cf.append(num//den); num, den = den, num % den
        return cf
    def convergents(cf):
        conv = []
        for i in range(len(cf)):
            num, den = cf[i], 1
            for j in range(i-1, -1, -1):
                num, den = cf[j]*num + den, num
            conv.append((num, den))
        return conv
    for k, d in convergents(cont_frac(e, n)):
        if k == 0: continue
        if (e*d - 1) % k != 0: continue
        phi = (e*d - 1)//k
        b_ = n - phi + 1
        disc = b_*b_ - 4*n
        if disc < 0: continue
        s = math.isqrt(disc)
        if s*s != disc: continue
        if (b_ - s) % 2 != 0: continue
        return d
    return None

def parse(path):
    vals = {}
    for line in open(path):
        m = re.match(r"\s*(n_a|e_a|c_a|n_b|e_b|c_b|n|e1|c1|e2|c2)\s*=\s*(\d+)", line)
        if m: vals[m.group(1)] = int(m.group(2))
    return vals

v = parse("../chall/captures.txt")

# ALPHA: e=3 cube root (DECOY)
m_a = iroot(v["c_a"], 3)
print("[ALPHA  cube-root ] ->", i2b(m_a))

# BETA: Wiener small-d (DECOY)
d_b = wiener(v["e_b"], v["n_b"])
m_b = pow(v["c_b"], d_b, v["n_b"])
print("[BETA   Wiener    ] ->", i2b(m_b))

# GAMMA/DELTA: common modulus (REAL)
n, e1, e2 = v["n"], v["e1"], v["e2"]
c1, c2 = v["c1"], v["c2"]
g,u,vv = egcd(e1,e2)
assert g == 1
def modexp_signed(c, exp, n):
    if exp >= 0: return pow(c, exp, n)
    return pow(pow(c, -1, n), -exp, n)
m = (modexp_signed(c1,u,n) * modexp_signed(c2,vv,n)) % n
print("[GAMMA+DELTA common-mod] ->", i2b(m))

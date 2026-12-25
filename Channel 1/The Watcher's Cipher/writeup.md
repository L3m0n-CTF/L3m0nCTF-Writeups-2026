# The Watcher's Cipher

**Category:** Crypto
**Difficulty:** Medium/Hard
**Author:** Venu

## Description

THE WATCHER attests to events across the multiverse by cryptographic
signature — a signing oracle over real ECDSA (secp256k1, the same curve
Bitcoin and Ethereum use). It has been doing this for a very long time,
and does not always draw a fresh random number when it should.

## Vulnerability

ECDSA nonce (`k`) reuse. Real, standard ECDSA signing (`ecc.py` — hand-rolled,
no external crypto library, so nothing about the scheme is hidden behind
an opaque dependency), but the oracle reuses the same nonce `k` across a
short run of signatures (`app.py`, `K_REUSE_BATCH = 5`) instead of drawing
a fresh one every time. Two signatures made with the same `k` are
detectable from the outside — they share the same `r` value, since
`r = (k*G).x mod n` depends only on `k` — and once you know two messages
were signed with the same `k`, the nonce (and from it, the private key)
falls out of the ECDSA equations algebraically. No brute force, no
guessing: pure algebra.

**The math** (see `ecc.py::recover_nonce`/`recover_private_key`, both
proven correct by `tests/test_ecc.py::test_nonce_reuse_fully_recovers_the_private_key`):

Given `(m1, r, s1)` and `(m2, r, s2)` — same `r`, so same `k` — with
`e1 = SHA256(m1) mod n`, `e2 = SHA256(m2) mod n`:

```
s1 = k^-1 (e1 + r*d) mod n
s2 = k^-1 (e2 + r*d) mod n
s1 - s2 = k^-1 (e1 - e2) mod n        <- the r*d terms cancel
k = (e1 - e2) * (s1 - s2)^-1 mod n

s1 = k^-1 (e1 + r*d) mod n
d = (s1*k - e1) * r^-1 mod n
```

Once you have `d`, you can sign *anything* — including the one message the
oracle refuses to sign directly.

## Anti-Solver Hardening

- **Batched rotation, not "never rotates."** `k` is fresh every 5
  signatures, not fixed for the process lifetime — a solver has to
  actually collect a batch and compare `r` values across it to find a
  collision, not just notice the first two calls trivially match.
- **`/status` decoy endpoint** returns a flag-shaped string explicitly
  labeled as not being the flag, and does not reveal the internal
  batch-rotation counter (which would trivialize finding a collision).
- The oracle refuses to sign the reserved unlock message directly
  (`403`) — the only way to get a valid signature over it is to actually
  recover the private key and forge one yourself.

## Solution (live-verified)

1. `GET /pubkey` for the oracle's public key `Q`.
2. `POST /sign` repeatedly with distinct messages (`solve.py` sends 8,
   comfortably more than one reuse batch of 5) — collect `(message, r, s)`
   for each.
3. Find two responses sharing the same `r`.
4. Recover `k`, then `d`, via the algebra above.
5. Confirm `d*G == Q` (cheap sanity check before trusting the recovered key).
6. Forge a signature over `I-AM-AUTHORIZED-TO-OPEN-THE-VAULT` using the
   recovered `d` and any fresh random nonce (the forged signature's own
   nonce doesn't need to relate to the oracle's reused one at all).
7. `POST /unlock` with the forged `(r, s)` — the flag comes back in the
   response.

## Flag delivery

Live container, `FLAG` environment variable at `docker compose up`, same
pattern as this repo's other live-service challenges — read directly by
`app.py` at process start, released by `/unlock` only once a signature
verifies against the reserved unlock message under the oracle's real
public key.

## Included Solver

- [solve.py](solve.py)

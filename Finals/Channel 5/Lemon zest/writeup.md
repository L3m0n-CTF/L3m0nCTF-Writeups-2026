# Lemon Zest — solution

1. Register an account, log in.
2. The homepage lists partner referral codes (e.g. `PTNR-CITRUS`). Resolve
   one via `GET /api/referral/<code>` (there's a lookup box for this in the
   UI) to learn its `partner_id` -- a numeric ID that isn't meant to be
   public.
3. `/static/app.js` (leftover legacy JS, unlinked from any page) reveals a
   retired endpoint: `POST /api/partner/<partner_id>/bonus-claim`. It only
   checks that *someone* is logged in, not that the caller owns that
   partner -- IDOR.
4. That endpoint reads the user's claim state, sleeps ~0.15s (simulated
   payout round trip), then writes the claim state, with no lock. Firing
   many concurrent requests (browser console `Promise.all`, Burp Repeater
   "send group in parallel", or a threaded script) lets most of them read
   "not yet claimed" before any of them writes, crediting the bonus
   repeatedly (+100 each).
5. Once points >= 1000, `POST /api/redeem-flag` returns the flag.

Reference exploit: `solve.py` (registers, resolves the referral code,
races the endpoint with 40 concurrent requests, redeems the flag).

See `lemon-zest.txt` for the player-facing description -- it intentionally
omits all of the above.

## Included Solver

- [solve.py](solve.py)

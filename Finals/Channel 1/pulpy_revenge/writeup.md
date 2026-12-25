# Pulpy Revenge — Intended Writeup

## Overview and mechanism

The challenge is an Express storefront with in-memory accounts, wallet vouchers, tiered products, and a supervisor dashboard. The intended weakness is mass assignment in the authenticated `POST /account/update` endpoint: it copies submitted JSON properties into the active user profile, including `privilege_level` and `role`.

## Tools and prerequisites

A browser, the supplied member login, and access to browser DevTools or an intercepting proxy such as Burp Suite Repeater. The following requests assume the challenge is at `http://localhost:8080`; replace that origin with the hosted challenge address.

## Solution

1. Sign in as `l3m0npulp` using the supplied password `password123`.
2. Open `/account` and redeem `PULP-LEMON-100` five times to add ₹500.
3. Open `/shop` and purchase Matrix Cold Brew for ₹450. This promotes the account to Tier 2, leaving ₹50.
4. Back on `/account`, redeem `PULP-LEMON-500` twice and `PULP-LEMON-100` five times. The wallet reaches ₹1,550.
5. Return to `/shop`. Tier 2 reveals the Glazed Lemon Loaf. Buy it for ₹1,500 to reach Tier 3.
6. Inspect the Tier 3 shop review, `/about`, and the account page source. The account page exposes a Base64 `stateToken` from Tier 2 onward. Decode it, for example with `atob('<stateToken>')` in DevTools, to see `privilege_level` and `role: "Root Facility Overseer"`. The `/about` page's JSON-LD points to `/admin` and clearance level 4.
7. While signed in, use DevTools Console or Burp Repeater to submit the profile update:

   ```js
   await fetch('/account/update', {
     method: 'POST',
     headers: { 'Content-Type': 'application/json' },
     body: JSON.stringify({
       email: 'customer@lemonhq.local',
       privilege_level: 4,
       role: 'Root Facility Overseer'
     })
   });
   ```

   For Burp Repeater, send `POST /account/update` with `Content-Type: application/json`, the same JSON body, and the authenticated `l3m0n_auth_token` cookie. The endpoint copies submitted fields into the user profile. The `/admin` check uses `privilege_level >= 4`; the role value matches the clue but is not required by that check. Refresh the account page after the request.
8. Visit `/admin`, locate Bob, and click **Purge Account**. The successful purge displays the flag.

## Clue notes

The first review reveals the ₹100 voucher. The Tier 2 review emphasizes increasing the number of pulp and that it also works; the hidden moderation comment points to “100” exits, indicating repeated voucher redemption. At Tier 3, the review says “4 glass is almost fulll,” signaling level 4. The about page names the supervisory console, while the account's Base64 payload reveals relevant profile fields and the target role. The documented purchases are the intended progression, although the existing `/shop/buy` endpoint also trusts client-supplied price and tier fields, allowing a shortcut.

## Flag

`L3m0n{83c4b23354cbe49862128a95ea6b45cb}`

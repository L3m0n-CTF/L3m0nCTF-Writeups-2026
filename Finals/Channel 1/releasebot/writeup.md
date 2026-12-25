# release-bot (cloud-sec / exotic, difficulty: medium-hard)

**Flag:** `L3m0nCTF{unp1nn3d_sub_cl41m_turns_4ny_pr_1nto_pr0d_d3pl0y_2f8e6c31}`
(this is the one flag every instance of this challenge uses)

## Summary
A mock GitHub Actions → AWS OIDC federation setup where the prod deploy
role's trust policy wildcards the `sub` claim right after the repo name
(`repo:acme-corp/release-bot:*`), so a token minted for a `pull_request`-
triggered run (no write access to the repo required) satisfies it just as
well as a real push-to-main token would.

## Approach
1. Use the given contributor API key against `/iam/list-roles` (lists
   both `deploy-staging` and `deploy-prod`) and `/iam/get-role?name=<each>`
   to read both trust policies.
2. Mint the only token actually reachable — `GET
   /oidc/token?event=pull_request` (no write access needed) — and compare
   its `sub` claim against both policies: `deploy-staging`'s
   `StringEquals` is pinned exactly to a push-to-main `sub` and doesn't
   match; `deploy-prod`'s `StringLike` is `repo:acme-corp/release-bot:*`
   — wildcarded immediately after the repo name, so it matches *any*
   suffix, including the PR-triggered run's `sub`.
3. `POST /sts/assume-role-with-web-identity` with that token and
   `deploy-prod`'s ARN → temp credentials.
4. `GET /s3/get-object?bucket=prod-secrets&key=flag.txt` with
   `X-Session-Token` → flag.

## Key insight
GitHub's OIDC `sub` claim encodes *how* a workflow run was triggered —
`repo:OWNER/REPO:ref:refs/heads/main` for a push to main,
`repo:OWNER/REPO:environment:production` for an environment-gated
deployment, or just `repo:OWNER/REPO:pull_request` for a PR-triggered run
— and `pull_request` runs can (in the simplified model this challenge
uses) be triggered by anyone who can open a PR against a public repo, no
write access required. The fix is to pin the exact suffix the real deploy
workflow needs, not a bare `repo:OWNER/REPO:*`.

`/oidc/token?event=push` is deliberately unreachable (403) so you can't
shortcut past understanding *why* the `pull_request` path works — you
have to read the trust policy and notice the wildcard actually matches
it, and specifically notice it's the *only* one of the two roles whose
policy does.

## Tools
- `requests` for all API calls — `solve/solve.py` enumerates both roles,
  diffs their trust conditions against the minted token's claims in
  Python (`fnmatch.fnmatchcase` for the `StringLike` match), and only
  then picks which role to assume, rather than hardcoding `deploy-prod`.

---

### Independent review follow-ups applied
- The original draft only had one role (`deploy-prod`), so a player who
  just called the endpoints in the order the handout listed them got the
  flag without ever having to read, understand, or compare a trust
  policy — "medium-hard" was not earned. Added `deploy-staging`, a
  *correctly* configured sibling role (`StringEquals` pinned exactly, not
  a wildcard) holding a decoy secret; verified a pull_request-triggered
  token's `sub` does NOT match it (403). Solving now requires actually
  diffing the two policies.
- Tightened the realism note: on real GitHub, a `pull_request`-triggered
  workflow run from a fork does not get `id-token: write` by default, so
  "anyone who can open a PR can mint an OIDC token" is a deliberate
  simplification of the real attack surface (which more precisely
  involves `pull_request_target` workflows, or same-repo branches from
  contributors who already have *some* write access) — made for
  playability, the same way this set's ICS/hardware challenges abstract
  real protocols over plain TCP instead of requiring real hardware.

## Included Solver

- [solve.py](solve.py)

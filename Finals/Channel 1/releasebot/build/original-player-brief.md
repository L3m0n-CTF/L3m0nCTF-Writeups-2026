# release-bot (cloud-sec)

Acme Corp's public repo `acme-corp/release-bot` deploys to prod via GitHub
Actions, authenticating to AWS through OIDC federation (no long-lived AWS
keys in CI). You've got read access to open pull requests against the repo
(no write/merge access) — see if that's enough to reach the production
deploy role.

**API base:** `http://HOST:PORT/`

**Your contributor key** (read-only IAM enumeration): `CONTRIB_KEY_PLACEHOLDER`
— send it as header `X-Api-Key: <key>`.

Acme's platform team maintains more than one IAM role federated to this
repo's OIDC provider (staging and prod deploy roles, at least). Not all of
them are configured the same way.

Endpoints discovered so far:
- `GET /iam/list-roles` (needs `X-Api-Key`)
- `GET /iam/get-role?name=<role>` (needs `X-Api-Key`) — returns a role's
  trust policy
- `GET /oidc/token?event=pull_request|push` — mints a GitHub Actions OIDC
  token for the event you triggered (no `X-Api-Key` needed; this is
  GitHub's identity service, not AWS)
- `POST /sts/assume-role-with-web-identity {"role_arn": "...", "token": "..."}`
- `GET /s3/get-object?bucket=<b>&key=<k>` (needs `X-Session-Token` from a
  successful assume-role call)

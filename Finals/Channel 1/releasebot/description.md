# releasebot

**Category** Cloud Security

**Difficulty label in the board export** Medium

Acme Corp's public repo `acme-corp/release-bot` deploys to prod via GitHub
Actions, authenticating to AWS through OIDC federation (no long-lived AWS
keys in CI). You've got read access to open pull requests against the repo
(no write/merge access) — see if that's enough to reach the production
deploy role.

[Solution](writeup.md).

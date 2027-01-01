# Security Policy

## Scope

This repository contains a **test framework**, not a production service. It exercises a
third-party public demo (`opensource-demo.orangehrmlive.com`) with credentials supplied by
the operator.

## Secrets handling

- Credentials live only in `.env` (gitignored) or CI repository secrets.
- `.env.example` contains placeholders only.
- `pre-commit` (`block-secret-files`) blocks staged `.env`, `.env.*` (except `.env.example`),
  `testdata/login.xlsx`, `testdata/config.local.json`, and key/certificate files;
  `detect-private-key` blocks key material.
- A centralized `SecretRedactingFilter` masks registered secrets (`********`) across all log
  handlers, and `ATTACH_PAGE_SOURCE` defaults to `0` in CI (when enabled, hidden inputs,
  CSRF tokens, and URL query-string values are redacted).
- Test data files (`testdata/login.xlsx`) store symbolic keys only (no plaintext passwords on
  disk), are generated locally, and are gitignored.
- Cleartext `http://` targets require explicit `ALLOW_INSECURE_HTTP=1`.

## Reporting a vulnerability

If you find a vulnerability **in this framework** (for example credential leakage, unsafe
deserialisation, injection into locators):

1. Do not open a public issue with exploit details.
2. Contact the maintainer privately with: affected version/commit, reproduction steps,
   impact, and a suggested fix.
3. Allow reasonable time for a fix before disclosure.

If the vulnerability is in **OrangeHRM itself**, report it to the OrangeHRM project, not to
this repository. This framework only automates the public demo.

## Automation safety

- Read-only by default; mutating tests require `RUN_DESTRUCTIVE=1`.
- CI runs without destructive flags.
- Do not point `BASE_URL` at production systems without written authorisation.

## Dependency hygiene

`requirements.lock` and `requirements-dev.lock` pin every dependency with SHA-256 hashes.
`pip-audit --strict` runs in CI and fails on known advisories. `bandit` scans framework
sources at all severities, Ruff enforces `S105`/`S106`/`S108` outside `tests/**`, and
GitHub Actions are pinned to full commit SHAs with weekly Dependabot updates.

## Supported versions

Only the current `main` branch receives security fixes.

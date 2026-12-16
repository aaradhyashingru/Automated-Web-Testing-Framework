# Security Policy

## Scope

This repository contains a **test framework**, not a production service. It exercises a
third-party public demo (`opensource-demo.orangehrmlive.com`) with credentials supplied by
the operator.

## Secrets handling

- Credentials live only in `.env` (gitignored) or CI repository secrets.
- `.env.example` contains placeholders only.
- `pre-commit` blocks staged `.env` files; `detect-private-key` blocks key material.
- Logs mask passwords (`********`); Allure attachments contain page source and URLs, so do
  not run against environments containing real personal data.
- Test data files (`testdata/login.xlsx`) are generated locally and gitignored.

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

`pip-audit --strict` runs in CI and fails on known advisories. `bandit` scans framework
sources. Dependency bumps are reviewed like code.

## Supported versions

Only the current `main` branch receives security fixes.

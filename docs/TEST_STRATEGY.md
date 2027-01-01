# Test Strategy

## Scope

| Layer | Covered | Not covered (yet) |
|-------|---------|-------------------|
| UI functional | Login/logout, dashboard navigation, PIM employee search & CRUD, Admin user search | Leave, Time, Recruitment, Reports |
| API | Auth boundary, PIM employees, Admin users, dashboard endpoint schema | Write endpoints, pagination edge cases |
| Accessibility | axe-core audits on login, dashboard, PIM, Admin | Full WCAG manual audit, keyboard-only flows |
| Performance | Frontend navigation timing, API latency SLA (5 s) | Load/stress, Core Web Vitals budgets |
| Security | HTTPS, CSP/HSTS/nosniff, cookie flags, session rotation/logout invalidation, invalid CSRF rejection, unauthenticated access | Authenticated pen-testing, active fuzzing |

## Test levels

1. **Unit (`-m unit`)** — offline; no browser, no credentials. Covers settings validation,
   driver option builders, wait helpers, endpoint builders, API token parsing, log/HTML
   redaction, conftest hooks, and data factories. Coverage gate: **70 % of `utilities/`**
   (branch coverage).
2. **Smoke (`-m smoke`)** — a handful of read-only journeys that prove the environment is
   usable (login → dashboard → logout, sidebar navigation).
3. **Regression (`-m regression`)** — broader read-only coverage of the covered modules.
4. **Data-driven (`-m datadriven`)** — Excel matrix of valid/invalid/empty credential
   combinations, generated from environment credentials.
5. **Integration (`-m "api or accessibility or performance or security"`)** — protocol,
   quality-attribute and passive security checks against the same target.

## Risk-based prioritisation

| Risk | Likelihood | Impact | Coverage |
|------|-----------|--------|----------|
| Authentication regression | Medium | Critical | Smoke + DD + API auth boundary |
| Navigation/module regression | Medium | High | Smoke + regression |
| Employee data corruption | Low | High | Gated CRUD with cleanup |
| Accessibility regression | Medium | Medium | axe-core critical-violation gate |
| Latency regression | Medium | Medium | API SLA + navigation timing |
| Secret leakage | Low | Critical | pre-commit, gitignore, masked logs, CI review |

## Environment safety

The default target is a **shared public demo**. Therefore:

- Only read-only tests run by default.
- Mutating tests are tagged `destructive` and skipped unless `RUN_DESTRUCTIVE=1`.
- Any created record is deleted in a `finally` block; cleanup failures are attached to the
  Allure result instead of masking the primary failure.
- CI has no `RUN_DESTRUCTIVE` variable, so pipelines are read-only by construction.

## Exit criteria for a change

1. `ruff check` and `ruff format --check` clean.
2. `mypy` clean.
3. `pytest -m unit` green with coverage ≥ 70 %.
4. Relevant suite (`smoke`, `regression`, `api`, ...) green locally or in CI.
5. No secrets, credentials, or generated artifacts added to git.

## Flake policy

- No `time.sleep` in page objects; waits must express a condition.
- A test that fails intermittently twice is quarantined with an issue reference, not retried
  blindly.
- Environment failures (demo down, DNS, driver download) are distinguished from product
  defects in the failure triage.

## Metrics to watch

- Pass rate per suite and per module.
- Mean and p95 API latency from `test_api_endpoint_latency`.
- Accessibility violation counts by impact.
- Unit coverage trend (gate prevents regression).

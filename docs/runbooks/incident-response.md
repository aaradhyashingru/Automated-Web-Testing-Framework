# Incident Response Runbook

## Overview

This runbook covers common incidents and their resolution procedures for the OrangeHRM Test Framework.

## Incident Classification

| Severity | Description | Response Time | Examples |
|----------|-------------|---------------|----------|
| **P0 - Critical** | CI completely blocked, production impact | 15 min | All tests failing, demo down, security breach |
| **P1 - High** | Major functionality broken | 1 hour | Nightly failing, flaky tests blocking PRs |
| **P2 - Medium** | Degraded functionality | 4 hours | Performance regression, single test flaky |
| **P3 - Low** | Minor issue, workaround exists | 1 business day | Documentation outdated, cosmetic issue |

---

## CI Failure Triage Flowchart

```mermaid
flowchart TD
    A[CI Failure Alert] --> B{Check Workflow}
    B -->|Lint/Type| C[Fix Code Style/Types]
    B -->|Unit Tests| D[Check Test Logic]
    B -->|E2E/UI| E[Check Demo Availability]
    B -->|API| F[Check Endpoint Availability]
    B -->|Performance| G[Compare Baselines]
    B -->|Security| H[Review Vulnerability]
    E --> I{Demo Up?}
    I -->|No| J[Wait/Report Demo Issue]
    I -->|Yes| K[Check Selectors/Locators]
    F --> L{Endpoint 404?}
    L -->|Yes| M[Skip Test - Expected]
    L -->|No| N[Debug API Response]
    C --> O[Push Fix]
    D --> O
    K --> O
    N --> O
    G --> O
    H --> O
    O --> P[Verify CI Passes]
```

---

## Common Incidents

### 1. Demo Site Unavailable

**Symptoms:**
- Health check fails
- All UI tests fail with timeout/connection errors
- API tests fail with connection errors

**Diagnosis:**
```bash
# Check demo status
curl -I https://opensource-demo.orangehrmlive.com/web/index.php/auth/login

# Check from CI runner
python -m utilities.health_check
```

**Resolution:**
1. Wait 5-10 minutes (demo often recovers)
2. Check OrangeHRM status page / Twitter
3. If extended outage:
   - Disable integration jobs in CI
   - Run only unit/lint jobs
   - Create GitHub issue tracking demo status
4. Re-enable when demo recovers

**Prevention:**
- Health check runs before integration tests
- CI skips integration if demo unreachable

---

### 2. Flaky Test Blocking CI

**Symptoms:**
- Test passes locally but fails in CI
- Intermittent failures across runs
- Same test fails differently each time

**Diagnosis:**
```bash
# Check flaky detector report
python -m utilities.flaky_detector --days 30 --output flaky.json

# View quarantined tests
cat flaky_quarantine.json
```

**Resolution:**
1. **Immediate:** Check if test is quarantined
   ```bash
   # If not quarantined but flaky
   python -m utilities.flaky_detector --quarantine "test_name" --reason "Intermittent failure"
   git add flaky_quarantine.json && git commit -m "chore: quarantine flaky test" && git push
   ```

2. **Root Cause Analysis:**
   - Check Allure report for screenshots/logs
   - Look for timing issues (wait conditions)
   - Check for race conditions (parallel tests)
   - Verify selectors are stable

3. **Fix:** Update test with proper waits, stable selectors, or test data isolation

4. **Un-quarantine:** After fix verified
   ```bash
   python -m utilities.flaky_detector --unquarantine "test_name" --reason "Fixed: added explicit wait"
   ```

---

### 3. Browser Crash / WebDriver Issues

**Symptoms:**
- `WebDriverException`, `SessionNotCreatedException`
- Tests fail at driver initialization
- Chrome version mismatch errors

**Diagnosis:**
```bash
# Check Chrome version
google-chrome --version

# Check ChromeDriver version
chromedriver --version

# Check Selenium Manager logs
# (enable DEBUG logging for driver_factory)
```

**Resolution:**
1. **Version Mismatch:**
   ```bash
   # Update Chrome
   sudo apt-get update && sudo apt-get install -y google-chrome-stable
   # webdriver-manager auto-updates ChromeDriver
   ```

2. **Container Issues:**
   ```bash
   # Rebuild Docker image
   docker build -t orangehrm-tests:latest --no-cache .
   ```

3. **Resource Exhaustion:**
   - Reduce parallel workers: `-n 2`
   - Increase memory limits in CI
   - Add `--disable-dev-shm-usage` to Chrome options

---

### 4. Credential Issues

**Symptoms:**
- Authentication fails in CI
- `Invalid credentials` errors
- Tests work locally but not in CI

**Diagnosis:**
```bash
# Verify secrets exist in GitHub
# Settings → Secrets → Actions

# Test locally with same credentials
export TEST_USERNAME=xxx
export TEST_PASSWORD=xxx
python -m pytest tests/test_login.py -v
```

**Resolution:**
1. Verify credentials in OrangeHRM demo (they reset periodically)
2. Update GitHub Secrets with current credentials
3. Re-run failed workflow

**Rotation Procedure:**
```bash
# 1. Get new credentials from demo admin
# 2. Update GitHub Secrets
# 3. Trigger PR validation workflow
# 4. Verify nightly runs pass
```

---

### 5. Performance Regression

**Symptoms:**
- Benchmark workflow fails
- Tests taking significantly longer
- `test_api_endpoint_latency` fails

**Diagnosis:**
```bash
# Run benchmarks locally
python -m utilities.benchmark_runner run --suite all --iterations 3
python -m utilities.benchmark_runner compare --threshold 15

# Check trend report
python -m utilities.trend_analyzer --check-regressions --threshold 0.2
```

**Resolution:**
1. Compare with baseline - is it demo slowness or test issue?
2. If demo: Update baseline (auto or manual)
3. If test: Profile test, optimize waits/selectors
4. If infrastructure: Check CI runner performance

---

### 6. Security Scan Failure

**Symptoms:**
- Security workflow fails
- `pip-audit`, `bandit`, or `trivy` findings
- Dependabot PRs for vulnerabilities

**Resolution:**
1. **Dependency Vulnerabilities:**
   ```bash
   # Update vulnerable package
   pip install --upgrade package_name
   pip compile --generate-hashes -r requirements.txt -o requirements.lock
   ```

2. **Container Vulnerabilities:**
   ```bash
   # Update base image in Dockerfile
   FROM python:3.12-slim  # Update to latest patch
   docker build -t orangehrm-tests:latest .
   ```

3. **SAST Findings:**
   - Review Bandit report
   - Fix or suppress with `# nosec` if false positive

4. **Secrets Detected:**
   - Rotate exposed credentials immediately
   - Remove from git history if committed
   - Add to `.gitignore` / secret scanning patterns

---

## Escalation Contacts

| Role | Contact | When to Escalate |
|------|---------|------------------|
| Framework Maintainer | @aaradhya-shingru | P0/P1 incidents, architecture decisions |
| DevOps/Platform | @platform-team | CI infrastructure, GitHub Actions issues |
| Security Team | @security-team | Security scan failures, credential leaks |
| Demo Admin | OrangeHRM Support | Extended demo downtime |

---

## Communication Templates

### P0 Incident Slack Message

```
🚨 P0 INCIDENT: [Brief Description]
**Impact:** [What's broken]
**Started:** [Timestamp]
**Status:** Investigating
**Lead:** @maintainer
**Channel:** #incidents-orangehrm-tests
```

### Post-Incident Review

```markdown
# Incident Review: [Title]

**Date:** YYYY-MM-DD
**Duration:** X hours Y minutes
**Severity:** P0/P1/P2

## Timeline
- HH:MM - Detection
- HH:MM - Investigation started
- HH:MM - Root cause identified
- HH:MM - Fix deployed
- HH:MM - Verified resolved

## Root Cause
[What happened and why]

## Impact
[Tests affected, CI blocked, etc.]

## Resolution
[What was done to fix]

## Prevention
[Action items to prevent recurrence]
- [ ] Action 1 (owner, due date)
- [ ] Action 2 (owner, due date)
```
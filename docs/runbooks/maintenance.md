# Maintenance Runbook

## Scheduled Maintenance Tasks

### Daily (04:00 UTC) - Artifact Cleanup

```bash
# Automated via GitHub Actions: maintenance.yml
python scripts/maintenance.py cleanup-artifacts --days 14
```

**What it does:**
- Removes screenshots older than 14 days
- Removes Allure results older than 14 days
- Removes log files older than 14 days
- Preserves baseline files and current run artifacts

**Manual execution:**
```bash
# Dry run first
python scripts/maintenance.py cleanup-artifacts --days 14 --dry-run

# Execute
python scripts/maintenance.py cleanup-artifacts --days 14
```

**Verification:**
```bash
# Check disk space
df -h /app

# Verify retention
find reports -type f -mtime +14 | wc -l  # Should be 0
```

---

### Weekly (Sunday 05:00 UTC) - Credentials & Browser

#### Rotate Credentials

```bash
# Automated via maintenance.yml
python scripts/maintenance.py rotate-credentials
```

**What it does:**
- Integrates with secret manager (Vault, AWS Secrets Manager, etc.)
- Rotates demo credentials if API available
- Updates GitHub Secrets via API

**Manual execution:**
```bash
# Currently placeholder - integrate with your secret manager
python scripts/maintenance.py rotate-credentials --dry-run
```

**Verification:**
- Check GitHub Secrets updated timestamp
- Run smoke test with new credentials

#### Update Browser

```bash
# Automated via maintenance.yml
python scripts/maintenance.py update-browser --version latest
```

**What it does:**
- Updates Google Chrome to latest stable
- webdriver-manager auto-updates ChromeDriver
- Rebuilds Docker image if needed

**Manual execution:**
```bash
# Dry run
python scripts/maintenance.py update-browser --version latest --dry-run

# Execute
python scripts/maintenance.py update-browser --version latest

# Rebuild Docker
docker build -t orangehrm-tests:latest .
```

**Verification:**
```bash
google-chrome --version
chromedriver --version
python -m pytest tests/test_login.py::TestLogin::test_valid_login_smoke -v
```

---

### Monthly (1st 06:00 UTC) - Baselines & Health Check

#### Update Baselines

```bash
# Automated via maintenance.yml
python scripts/maintenance.py update-baselines --module all
```

**What it does:**
- Runs accessibility and performance tests
- Compares current results with baselines
- Updates baselines if improvements detected (>15% better)
- Commits updated baselines to repo

**Manual execution:**
```bash
# Dry run
python scripts/maintenance.py update-baselines --module all --dry-run

# Execute
python scripts/maintenance.py update-baselines --module all
```

**Verification:**
```bash
# Check baseline files updated
git status testdata/*-baseline.json

# Review changes
git diff testdata/accessibility-baseline.json
```

#### Health Check

```bash
# Automated via maintenance.yml
python scripts/maintenance.py health-check --full
```

**What it does:**
- Verifies demo site reachability
- Checks API endpoints health
- Reports disk space and memory
- Validates test framework integrity

**Manual execution:**
```bash
python scripts/maintenance.py health-check --full
```

**Expected Output:**
```json
{
  "timestamp": "2027-01-02T06:00:00Z",
  "demo_reachable": true,
  "api_healthy": true,
  "ui_healthy": true,
  "disk_space_gb": 15.2,
  "memory_percent": 45.3
}
```

---

## Manual Maintenance Procedures

### Baseline Drift Resolution

**When:** Accessibility/performance tests fail due to baseline mismatch

**Procedure:**
```bash
# 1. Run tests to see current state
python -m pytest tests/accessibility/ tests/performance/ -v

# 2. Review differences
python -c "
from utilities.baseline_manager import BaselineManager
bm = BaselineManager(Path('testdata'))
current = bm.load_current('accessibility')
baseline = bm.load('accessibility_baseline')
print(bm.compare_accessibility(current, baseline))
"

# 3. If demo changed (expected), update baseline
python scripts/maintenance.py update-baselines --module accessibility

# 4. If test issue, fix test and re-run
# 5. Commit and push
git add testdata/accessibility-baseline.json
git commit -m "chore(baselines): update accessibility baseline"
git push
```

### Dependency Updates

**When:** Dependabot PRs created or security scan fails

**Procedure:**
```bash
# 1. Review Dependabot PR
# 2. Check changelog for breaking changes
# 3. Test locally
pip install --require-hashes -r requirements-dev.lock
python -m pytest -m unit --tb=short
python -m pytest -m "smoke or regression" --tb=short

# 4. If tests pass, merge Dependabot PR
# 5. If tests fail, check for breaking changes
# 6. Update code if needed, then merge
```

**Manual dependency update:**
```bash
# Update specific package
pip install --upgrade package_name==new_version
pip compile --generate-hashes -r requirements.txt -o requirements.lock
pip compile --generate-hashes -r requirements-dev.txt -o requirements-dev.lock

# Test
python -m pytest -m unit --tb=short
```

### Docker Image Rebuild

**When:** Base image updates, browser updates, or dependency changes

**Procedure:**
```bash
# 1. Pull latest base image
docker pull python:3.12-slim

# 2. Rebuild with no cache
docker build -t orangehrm-tests:latest --no-cache .

# 3. Test image
docker run --rm orangehrm-tests:latest python -c "import pytest; print('OK')"
docker run --rm orangehrm-tests:latest python -m pytest tests/test_login.py::TestLogin::test_valid_login_smoke -v

# 4. Push to registry (if using)
docker tag orangehrm-tests:latest your-registry/orangehrm-tests:latest
docker push your-registry/orangehrm-tests:latest
```

### Artifact Pruning (Deep Clean)

**When:** Disk space low or retention policy change

**Procedure:**
```bash
# 1. Check current usage
du -sh reports/ screenshots/ logs/

# 2. Run aggressive cleanup
python scripts/maintenance.py cleanup-artifacts --days 7
python scripts/maintenance.py prune-reports --keep-last 10

# 3. Clean Docker
docker system prune -f
docker builder prune -f

# 4. Verify
df -h
```

### Credential Rotation (Emergency)

**When:** Credentials compromised or demo reset

**Procedure:**
```bash
# 1. Get new credentials from OrangeHRM demo admin
# 2. Update GitHub Secrets immediately
#    Settings → Secrets → Actions → TEST_USERNAME / TEST_PASSWORD

# 3. Invalidate any local .env files
rm -f .env .env.local

# 4. Trigger validation
gh workflow run pr-validation.yml

# 5. Verify nightly passes
gh workflow run nightly.yml
```

---

## Monitoring & Alerts

### Key Metrics to Watch

| Metric | Normal Range | Alert Threshold | Action |
|--------|--------------|-----------------|--------|
| CI Duration | < 10 min | > 15 min | Check parallelization |
| Nightly Duration | < 45 min | > 60 min | Check for stuck tests |
| Flaky Rate | < 5% | > 10% | Run flaky detector |
| Disk Usage | < 50% | > 80% | Run cleanup |
| Demo Response | < 2s | > 10s | Check demo status |
| Dependency Vulns | 0 critical | > 0 | Update immediately |

### Dashboard Links

- **GitHub Actions**: `https://github.com/owner/repo/actions`
- **Allure Reports**: `https://owner.github.io/repo/` (GitHub Pages)
- **Dependabot**: `https://github.com/owner/repo/network/updates`
- **Security**: `https://github.com/owner/repo/security/dependabot`

---

## Troubleshooting Common Issues

### "No space left on device"

```bash
# Quick fix
python scripts/maintenance.py cleanup-artifacts --days 7
docker system prune -af
```

### "Chrome version mismatch"

```bash
# Fix
sudo apt-get update && sudo apt-get install -y google-chrome-stable
docker build -t orangehrm-tests:latest --no-cache .
```

### "Tests passing locally but failing in CI"

```bash
# Check differences
# 1. Python version (CI uses matrix)
# 2. Headless mode (CI is headless)
# 3. Demo state (may differ)
# 4. Parallel execution (race conditions)

# Debug
python -m pytest -n 1 --headed  # Run single worker, headed
```

### "Import errors after dependency update"

```bash
# Reinstall with clean cache
pip cache purge
pip install --require-hashes -r requirements-dev.lock --force-reinstall
```

---

## Audit Log

All maintenance operations are logged to:
- `logs/maintenance_YYYYMMDD_HHMMSS.log`
- GitHub Actions workflow run logs
- Git commit history for baseline/credential changes

**Retention:** 90 days for logs, permanent for git history.
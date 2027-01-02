# OrangeHRM Test Framework - Migration Guide

## Version History

| Version | Date | Type | Description |
|---------|------|------|-------------|
| 2.1.0 | 2027-01-02 | Minor | Phase 4-5: CI/CD, Parallel, Reporting, Hardening |
| 2.0.0 | 2027-01-01 | Major | Phase 3: Coverage Expansion (API, Contract, PIM) |
| 1.5.0 | 2026-12-15 | Minor | Phase 2: Stability (Visual Diff, Baselines, Health) |
| 1.0.0 | 2026-12-01 | Major | Initial release |

---

## Upgrading to 2.1.0 (Phase 4-5)

### Prerequisites

- Python 3.10+
- GitHub Actions enabled
- Docker (optional, for containerized runs)

### Breaking Changes

None. This is a feature release with full backward compatibility.

### New Features

1. **Matrix CI** - Tests run on Python 3.10, 3.11, 3.12, 3.13
2. **Parallel Execution** - `-n auto` with 4 workers
3. **Nightly Regression** - Scheduled daily at 02:00 UTC
4. **PR Validation** - Fast lint + unit + API smoke (< 10 min)
5. **Advanced Reporting** - Allure aggregation, trend analysis
6. **Flaky Test Management** - Auto-detection and quarantine
7. **Security Scanning** - Dependency, container, SAST, secrets
8. **Performance Benchmarks** - Weekly with regression detection
9. **Documentation** - Architecture, API reference, runbooks
10. **Docker Support** - Multi-stage build with non-root user

### Migration Steps

#### 1. Update Dependencies

```bash
# Pull latest lock files
git pull origin main

# Install with hashes (recommended)
pip install --require-hashes -r requirements-dev.lock
```

#### 2. Configure GitHub Secrets

Add to repository settings → Secrets → Actions:

```
TEST_USERNAME    # OrangeHRM demo username
TEST_PASSWORD    # OrangeHRM demo password
GITHUB_TOKEN     # Auto-provided by GitHub Actions
```

#### 3. Enable GitHub Pages

For Allure report deployment:
1. Settings → Pages → Source: "GitHub Actions"
2. The `gh-pages` branch will be created automatically

#### 4. Run Local Verification

```bash
# Quick validation
python -m pytest -m unit --tb=short

# Full local test (requires credentials)
export TEST_USERNAME=your_user
export TEST_PASSWORD=your_pass
python -m pytest -m "smoke or regression" --tb=short
```

---

## Upgrading to 2.0.0 (Phase 3)

### Breaking Changes

| Change | Impact | Migration |
|--------|--------|-----------|
| API Client restructured | Methods moved to domain-specific | Update imports from `api_client` |
| New page objects | LeavePage, TimePage, MyInfoPage added | Import from `pages` |
| Contract testing added | Pydantic schemas required | Add `pydantic>=2.0` |
| Endpoints reorganized | Module-based endpoint methods | Use `Endpoints.<module>_<endpoint>` |

### Migration Steps

#### 1. Update Imports

```python
# Old
from utilities.api_client import APIClient
# New - same import works, but new methods available
api = APIClient(base_url)
employees = api.get_employees()  # PIM
leave_types = api.get_leave_types()  # Leave (NEW)
```

#### 2. Add New Page Objects

```python
# New imports available
from pages.leave_page import LeavePage
from pages.time_page import TimePage
from pages.myinfo_page import MyInfoPage

leave = LeavePage(driver)
leave.navigate()
```

#### 3. Install New Dependencies

```bash
pip install pydantic>=2.0
```

#### 4. Run Contract Tests

```bash
python -m pytest tests/api/test_contracts.py -v
```

---

## Upgrading to 1.5.0 (Phase 2)

### Breaking Changes

| Change | Impact | Migration |
|--------|--------|-----------|
| Visual Diff Engine | New utility for screenshot comparison | Optional adoption |
| Baseline Manager | Accessibility/performance baselines | Run baseline creation |
| Health Check | Pre-flight demo verification | Auto-enabled in CI |
| Cleanup Manager | Automatic test data cleanup | Auto-enabled via fixture |

### Migration Steps

#### 1. Create Initial Baselines

```bash
python -m pytest tests/accessibility/ tests/performance/ -v
# Baselines created in testdata/*-baseline.json
```

#### 2. Enable Visual Diff (Optional)

```python
from utilities.visual_diff import VisualDiff

diff = VisualDiff(threshold=0.05)
result = diff.compare(baseline_path, current_path)
assert result.passed
```

---

## Deprecation Timeline

| Feature | Deprecated In | Removed In | Replacement |
|---------|---------------|------------|-------------|
| `implicitly_wait` | 1.0.0 | 2.0.0 | Explicit waits only |
| `find_element_by_*` | 1.0.0 | 2.0.0 | `find_element(By.*)` |
| Raw dict API responses | 2.0.0 | 3.0.0 | Pydantic models |
| Manual cleanup | 1.5.0 | 2.5.0 | CleanupManager fixture |

---

## Rollback Procedures

### Rollback to Previous Version

```bash
# 1. Checkout previous tag
git checkout v2.0.0

# 2. Restore dependencies
pip install --require-hashes -r requirements-dev.lock

# 3. Run tests to verify
python -m pytest -m unit --tb=short
```

### Rollback Baselines

```bash
# Restore baseline files from git
git checkout HEAD -- testdata/*-baseline.json

# Or use baseline manager
python -c "
from utilities.baseline_manager import BaselineManager
bm = BaselineManager(Path('testdata'))
bm.load('accessibility_baseline')
"
```

### Emergency Credential Rotation

```bash
# 1. Update GitHub Secrets
# 2. Invalidate old credentials in OrangeHRM demo
# 3. Trigger PR validation workflow
```

---

## Configuration Migration

### pyproject.toml → pytest.ini

Settings moved from `pyproject.toml` to `pytest.ini` for better pytest integration.

**Before (pyproject.toml):**
```toml
[tool.pytest.ini_options]
addopts = "-n auto --tb=short"
```

**After (pytest.ini):**
```ini
[pytest]
addopts = -n auto --tb=short
```

### Environment Variables

| Old | New | Notes |
|-----|-----|-------|
| `ORANGEHRM_BASE_URL` | `TEST_BASE_URL` | Standardized prefix |
| `ORANGEHRM_USER` | `TEST_USERNAME` | Standardized prefix |
| `ORANGEHRM_PASS` | `TEST_PASSWORD` | Standardized prefix |
| `HEADLESS` | `HEADLESS` | Unchanged |
| `RUN_DESTRUCTIVE` | `RUN_DESTRUCTIVE` | Unchanged |

---

## Breaking Change Mitigation

### Strategy 1: Feature Flags

```python
# Use settings to gate new features
settings = get_settings()
if settings.enable_new_api_client:
    api = NewAPIClient()
else:
    api = LegacyAPIClient()
```

### Strategy 2: Compatibility Layer

```python
# utilities/compat.py
def get_employees(api_client, **kwargs):
    """Compatibility wrapper for old/new API."""
    if hasattr(api_client, 'get_employees'):
        return api_client.get_employees(**kwargs)
    return api_client.request('GET', '/pim/employees', params=kwargs)
```

### Strategy 3: Gradual Migration

1. Run both old and new in parallel
2. Compare results
3. Switch traffic gradually
4. Remove old code after validation

---

## Checklist for Version Upgrades

### Pre-Upgrade
- [ ] Read release notes
- [ ] Check breaking changes
- [ ] Backup current baselines
- [ ] Review dependency updates
- [ ] Test in isolated environment

### During Upgrade
- [ ] Update lock files
- [ ] Install with `--require-hashes`
- [ ] Run unit tests
- [ ] Run smoke tests
- [ ] Verify CI passes

### Post-Upgrade
- [ ] Run full regression (nightly)
- [ ] Update baselines if improved
- [ ] Monitor flaky test rate
- [ ] Check performance benchmarks
- [ ] Update documentation

---

## Support

- **Issues**: GitHub Issues with `migration` label
- **Discussions**: GitHub Discussions for questions
- **Rollback Help**: Tag `@maintainers` in issue
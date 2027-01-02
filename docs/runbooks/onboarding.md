# Onboarding Runbook

## Welcome to the OrangeHRM Test Framework!

This guide will help you set up your development environment and start contributing.

---

## Prerequisites

### Required Software

| Tool | Version | Install Command |
|------|---------|-----------------|
| Python | 3.10+ | `winget install Python.Python.3.12` / `brew install python@3.12` |
| Git | 2.40+ | `winget install Git.Git` / `brew install git` |
| Chrome | Latest | `winget install Google.Chrome` / `brew install --cask google-chrome` |
| Docker | Latest | `winget install Docker.DockerDesktop` / `brew install --cask docker` |
| VS Code | Latest | `winget install Microsoft.VisualStudioCode` / `brew install --cask visual-studio-code` |

### Recommended VS Code Extensions

```json
{
  "recommendations": [
    "ms-python.python",
    "ms-python.vscode-pylance",
    "charliermarsh.ruff",
    "ms-python.mypy-type-checker",
    "GitHub.vscode-pull-request-github",
    "ms-azuretools.vscode-docker"
  ]
}
```

---

## Environment Setup

### 1. Clone Repository

```bash
git clone https://github.com/your-org/orangehrm-test-framework.git
cd orangehrm-test-framework
```

### 2. Create Virtual Environment

```bash
# Windows
python -m venv .venv
.venv\Scripts\activate

# macOS/Linux
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install Dependencies

```bash
# Development install (with hashes for security)
pip install --upgrade pip
pip install --require-hashes -r requirements-dev.lock

# Verify installation
python -c "import pytest, selenium, requests, pydantic; print('OK')"
```

### 4. Configure Environment Variables

Create `.env` file (never commit):

```bash
# Copy template
cp .env.example .env

# Edit with your credentials
# Get demo credentials from: https://opensource-demo.orangehrmlive.com
# Default: admin / admin123
```

```env
# .env
TEST_BASE_URL=https://opensource-demo.orangehrmlive.com
TEST_USERNAME=your_demo_username
TEST_PASSWORD=your_demo_password
HEADLESS=false
RUN_DESTRUCTIVE=0
```

### 5. Verify Setup

```bash
# Run unit tests (no credentials needed)
python -m pytest -m unit --tb=short

# Run smoke test (requires credentials)
python -m pytest -m smoke --tb=short
```

---

## First Test Run

### Run All Tests Locally

```bash
# Full suite (requires credentials)
python -m pytest --tb=short

# With parallel execution
python -m pytest -n 4 --tb=short

# With Allure report
python -m pytest --alluredir=reports/allure-results
allure serve reports/allure-results
```

### Expected Results

```
============================= test session starts =============================
platform win32 -- Python 3.12.x, pytest-9.x.x
collected 150+ items

tests/unit/...                    PASSED (30+ tests)
tests/api/...                     PASSED (27 tests, 11 skipped)
tests/test_login.py               PASSED (4 tests)
tests/test_dashboard.py           PASSED (2 tests)
tests/test_pim.py                 PASSED (4 tests, 3 skipped)
tests/test_leave.py               PASSED (3 tests)
tests/test_time.py                PASSED (3 tests)
tests/test_myinfo.py              PASSED (3 tests)
tests/test_admin.py               PASSED (1 test)
tests/accessibility/...           PASSED (2 tests)
tests/performance/...             PASSED (2 tests)
tests/security/...                PASSED (5 tests)

=== 130+ passed, 14 skipped in ~8 min ===
```

**Note:** 11 API tests skipped due to unavailable endpoints on demo - this is expected.

---

## Project Structure

```
orangehrm-test-framework/
├── .github/
│   ├── workflows/          # CI/CD pipelines
│   └── dependabot.yml      # Dependency updates
├── docs/
│   ├── architecture.md     # System architecture
│   ├── api-reference.md    # Complete API reference
│   ├── migration-guide.md  # Version upgrade guide
│   └── runbooks/           # Operational procedures
├── pages/                  # Page Objects
│   ├── base_page.py
│   ├── login_page.py
│   ├── dashboard_page.py
│   ├── pim_page.py
│   ├── leave_page.py
│   ├── time_page.py
│   ├── myinfo_page.py
│   └── admin_page.py
├── tests/
│   ├── unit/               # Offline unit tests
│   ├── api/                # API contract tests
│   ├── accessibility/      # A11y audits
│   ├── performance/        # Performance benchmarks
│   └── security/           # Passive security checks
├── utilities/
│   ├── settings.py         # Configuration
│   ├── driver_factory.py   # WebDriver management
│   ├── api_client.py       # REST API client
│   ├── endpoints.py        # Endpoint catalog
│   ├── data_factory.py     # Test data generation
│   ├── cleanup.py          # Test data cleanup
│   ├── health_check.py     # Demo health verification
│   ├── visual_diff.py      # Screenshot comparison
│   ├── baseline_manager.py # Baseline management
│   ├── schemas.py          # Pydantic models
│   ├── allure_reporter.py  # Custom Allure attachments
│   ├── trend_analyzer.py   # Trend analysis
│   ├── flaky_detector.py   # Flaky test management
│   └── benchmark_runner.py # Performance benchmarks
├── scripts/
│   ├── scaffold_page.py    # Page object generator
│   └── maintenance.py      # Maintenance automation
├── testdata/               # Test data & baselines
├── reports/                # Test artifacts (gitignored)
├── requirements.txt        # Runtime dependencies
├── requirements-dev.txt    # Dev dependencies
├── requirements.lock       # Pinned with hashes
├── requirements-dev.lock   # Pinned dev with hashes
├── pyproject.toml          # Project config
├── pytest.ini              # Pytest config
├── Dockerfile              # Container image
└── .dockerignore
```

---

## Adding New Tests

### 1. New Page Object

```bash
# Generate scaffold
python scripts/scaffold_page.py MyNewPage --module mymodule --url-path "/web/index.php/mymodule/view"

# This creates:
# - pages/mynewpage_page.py
# - tests/test_mynewpage.py (with basic tests)
```

### 2. New API Test

```python
# tests/api/test_newmodule_api.py
import pytest
from utilities.schemas import NewModuleResponse

@pytest.mark.api
class TestNewModuleApi:
    def test_new_endpoint_schema(self, authenticated_api):
        response = authenticated_api.get_new_endpoint()
        assert response.status_code == 200
        data = response.json()
        NewModuleResponse.model_validate(data)
```

### 3. New UI Test

```python
# tests/test_newmodule.py
import pytest
from pages.mynewpage_page import MyNewPage

@pytest.mark.ui
@pytest.mark.regression
class TestNewModule:
    def test_navigate_to_new_module(self, auth_driver):
        page = MyNewPage(auth_driver)
        page.navigate()
        assert page.verify_page()
```

---

## Code Review Checklist

### Before Submitting PR

- [ ] All tests pass locally (`python -m pytest`)
- [ ] Lint passes (`ruff check . && ruff format --check .`)
- [ ] Type check passes (`mypy`)
- [ ] Security scan passes (`bandit -r utilities pages`)
- [ ] New tests have appropriate markers (`@pytest.mark.api`, etc.)
- [ ] No hardcoded credentials or sensitive data
- [ ] Page objects use explicit waits (no `time.sleep()`)
- [ ] API tests handle 404 gracefully with `pytest.skip()`
- [ ] New dependencies added to `requirements.txt` and locked

### PR Template

```markdown
## Description
Brief description of changes

## Type
- [ ] Bug fix
- [ ] New feature
- [ ] Refactoring
- [ ] Documentation
- [ ] CI/CD

## Testing
- [ ] Unit tests pass
- [ ] Integration tests pass (smoke/regression)
- [ ] New tests added
- [ ] Manual verification done

## Checklist
- [ ] Lint & types pass
- [ ] No breaking changes (or documented in migration guide)
- [ ] Dependencies updated if needed
```

---

## Debugging Common Failures

### Test Fails Locally but Passes in CI (or vice versa)

| Cause | Solution |
|-------|----------|
| Headless vs Headed | Run with `--headed` locally |
| Demo state differences | Use unique test data per run |
| Timing/race conditions | Add explicit waits, use `wait_stable` |
| Python version | Test with same version as CI (3.12) |

### Selector Not Found

```python
# Debug: Print page source
print(driver.page_source)

# Debug: Screenshot on failure
# (automatic via Allure attachment)

# Fix: Use more robust locator
# Bad: ("css selector", "button:nth-child(3)")
# Good: ("xpath", "//button[normalize-space()='Save']")
```

### API 404/405 Errors

```python
# Handle gracefully - demo has limited endpoints
response = api.get_some_endpoint()
if response.status_code == 404:
    pytest.skip("Endpoint not available on demo")
assert response.status_code == 200
```

---

## Useful Commands

```bash
# Run specific test
python -m pytest tests/test_login.py::TestLogin::test_valid_login_smoke -v

# Run with marker
python -m pytest -m "api and not contract" -v

# Run with keyword
python -m pytest -k "employee" -v

# Debug with pdb
python -m pytest tests/test_pim.py::TestPIM::test_add_employee -v --pdb

# Generate test data
python testdata/create_testdata.py

# Update baselines
python scripts/maintenance.py update-baselines --module all

# Check flaky tests
python -m utilities.flaky_detector --days 30

# Run benchmarks
python -m utilities.benchmark_runner run --suite all --iterations 3
```

---

## Getting Help

| Resource | Link |
|----------|------|
| Architecture Docs | `docs/architecture.md` |
| API Reference | `docs/api-reference.md` |
| Migration Guide | `docs/migration-guide.md` |
| Incident Response | `docs/runbooks/incident-response.md` |
| Maintenance | `docs/runbooks/maintenance.md` |
| GitHub Issues | `https://github.com/owner/repo/issues` |
| GitHub Discussions | `https://github.com/owner/repo/discussions` |

---

## Contributing Guidelines

1. **Fork & Branch**: Create feature branch from `main`
2. **Develop**: Write tests first (TDD), then implementation
3. **Test**: Run full suite locally
4. **Document**: Update docs if adding features
5. **PR**: Submit with description and testing notes
6. **Review**: Address review comments
7. **Merge**: Squash merge after approval

Welcome to the team! 🎉
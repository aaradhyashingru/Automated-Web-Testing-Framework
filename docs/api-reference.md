# OrangeHRM Test Framework - API Reference

## Page Objects

### BasePage (`pages/base_page.py`)

Base class for all page objects with common WebDriver interactions.

```python
class BasePage:
    def __init__(self, driver: WebDriver):
        self.driver = driver
        self.wait = WebDriverWait(driver, timeout=10)

    # Element interactions
    def click(self, locator: Locator, *, js_fallback: bool = False) -> None
    def enter_text(self, locator: Locator, text: str, *, mask: bool = False) -> None
    def get_text(self, locator: Locator) -> str
    def get_attribute(self, locator: Locator, attribute: str) -> str
    def is_visible(self, locator: Locator, timeout: float = 10) -> bool
    def wait_until(self, condition: Callable, timeout: float = 10) -> Any

    # Navigation
    def navigate(self, url: str) -> None
    def current_url(self) -> str
    def refresh(self) -> None

    # Utility
    def screenshot(self, name: str) -> bytes
    def page_source(self) -> str
```

### LoginPage (`pages/login_page.py`)

```python
class LoginPage(BasePage):
    URL_PATH = "/web/index.php/auth/login"

    def navigate(self) -> None
    def login(self, username: str, password: str) -> DashboardPage
    def verify_login_page(self) -> bool
    def get_error_message(self) -> str
```

### DashboardPage (`pages/dashboard_page.py`)

```python
class DashboardPage(BasePage):
    URL_PATH = "/web/index.php/dashboard/index"

    def navigate(self) -> None
    def verify_dashboard(self) -> bool
    def goto_pim(self) -> PimPage
    def goto_admin(self) -> AdminPage
    def goto_leave(self) -> LeavePage
    def goto_time(self) -> TimePage
    def goto_my_info(self) -> MyInfoPage
    def logout(self) -> LoginPage
```

### PimPage (`pages/pim_page.py`)

```python
class PimPage(BasePage):
    URL_PATH = "/web/index.php/pim/viewEmployeeList"

    def navigate(self) -> None
    def verify_pim_page(self) -> bool
    def search_employee(self, name: str) -> None
    def add_employee(self, first: str, last: str, **kwargs) -> str
    def edit_employee(self, emp_id: str, **kwargs) -> None
    def delete_employee(self, emp_id: str) -> None
    def view_employee_details(self, emp_id: str) -> dict
    def goto_job_details(self, emp_id: str) -> None
    def goto_salary_components(self, emp_id: str) -> None
    def terminate_employment(self, emp_id: str) -> None
```

### LeavePage (`pages/leave_page.py`)

```python
class LeavePage(BasePage):
    URL_PATH = "/web/index.php/leave/viewLeaveList"

    def navigate(self) -> None
    def verify_leave_page(self) -> bool
    def search_leave(self, employee: str = "", from_date: str = "", to_date: str = "") -> None
    def get_leave_list(self) -> list[dict]
```

### TimePage (`pages/time_page.py`)

```python
class TimePage(BasePage):
    URL_PATH = "/web/index.php/time/viewEmployeeTimesheet"

    def navigate(self) -> None
    def verify_time_page(self) -> bool
    def search_timesheet(self, employee: str = "") -> None
    def get_timesheet_list(self) -> list[dict]
```

### MyInfoPage (`pages/myinfo_page.py`)

```python
class MyInfoPage(BasePage):
    URL_PATH = "/web/index.php/pim/viewPersonalDetails/empNumber/"

    def navigate(self) -> None
    def verify_my_info_page(self) -> bool
    def get_personal_details(self) -> dict
    def goto_contact_details(self) -> None
    def goto_personal_details(self) -> None
```

### AdminPage (`pages/admin_page.py`)

```python
class AdminPage(BasePage):
    URL_PATH = "/web/index.php/admin/viewSystemUsers"

    def navigate(self) -> None
    def verify_admin_page(self) -> bool
    def search_user(self, username: str) -> None
    def get_user_list(self) -> list[dict]
```

---

## Utilities

### Settings (`utilities/settings.py`)

```python
class Settings:
    # Configuration
    base_url: str
    browser: str
    headless: bool
    implicit_wait: int
    explicit_wait: int
    page_load_timeout: int

    # Credentials
    username: str
    password: str

    # Artifacts
    artifacts_dir: Path
    screenshots_dir: Path
    reports_dir: Path
    logs_dir: Path

    # CI
    ci: bool
    run_destructive: bool

    @classmethod
    def get_settings(cls) -> Settings
    @classmethod
    def reset(cls) -> None
    def with_overrides(self, **kwargs) -> Settings
```

### DriverFactory (`utilities/driver_factory.py`)

```python
class DriverFactory:
    @staticmethod
    def create_driver(
        browser: str = "chrome",
        headless: bool = False,
        grid_url: str | None = None
    ) -> WebDriver

    @staticmethod
    def configure_chrome_options(headless: bool, no_sandbox: bool) -> ChromeOptions
    @staticmethod
    def configure_firefox_options(headless: bool) -> FirefoxOptions
    @staticmethod
    def configure_edge_options(headless: bool) -> EdgeOptions
```

### Waits (`utilities/waits.py`)

```python
def wait_until(condition: Callable, timeout: float = 10, interval: float = 0.5) -> Any
def wait_stable(locator: Locator, min_stable_reads: int = 2, timeout: float = 10) -> WebElement
def any_visible(*locators: Locator, timeout: float = 10) -> tuple[Locator, WebElement] | None
def wait_for_url_contains(fragment: str, timeout: float = 10) -> bool
def wait_for_title_contains(text: str, timeout: float = 10) -> bool
```

### API Client (`utilities/api_client.py`)

```python
class APIClient:
    def __init__(self, base_url: str, session: requests.Session | None = None)
    def __enter__(self) -> APIClient
    def __exit__(self, *args) -> None

    # Authentication
    def authenticate(self, username: str, password: str) -> bool
    def get_csrf_token(self) -> str

    # Generic
    def get(self, endpoint: str, params: dict | None = None) -> requests.Response
    def post(self, endpoint: str, json: dict | None = None, data: dict | None = None) -> requests.Response
    def put(self, endpoint: str, json: dict | None = None) -> requests.Response
    def delete(self, endpoint: str) -> requests.Response

    # PIM
    def get_employees(self, limit: int = 50, offset: int = 0) -> dict
    def get_employee(self, emp_id: str) -> dict
    def create_employee(self, data: dict) -> dict
    def update_employee(self, emp_id: str, data: dict) -> dict
    def delete_employee(self, emp_id: str) -> dict

    # Leave
    def get_leave_types(self) -> dict
    def get_leave_balance(self, emp_id: str) -> dict
    def get_leave_requests(self, params: dict | None = None) -> dict
    def get_leave_entitlements(self, emp_id: str) -> dict
    def get_leave_periods(self) -> dict

    # Time
    def get_timesheets(self, params: dict | None = None) -> dict
    def get_projects(self) -> dict
    def get_timesheets_by_employee(self, emp_id: str) -> dict
    def punch_in_out(self, emp_id: str, action: str) -> dict
    def get_time_entries(self, params: dict | None = None) -> dict

    # Recruitment
    def get_candidates(self, params: dict | None = None) -> dict
    def get_vacancies(self) -> dict
    def get_job_titles(self) -> dict
    def get_applications(self, params: dict | None = None) -> dict
    def get_applications_by_vacancy(self, vacancy_id: str) -> dict

    # Performance
    def get_trackers(self) -> dict
    def get_reviews(self, params: dict | None = None) -> dict
    def get_goals(self, params: dict | None = None) -> dict
    def get_goals_by_employee(self, emp_id: str) -> dict
    def get_kpis(self) -> dict

    # Directory
    def get_employees_directory(self, params: dict | None = None) -> dict
    def search_directory(self, query: str) -> dict
    def get_employee_profile(self, emp_id: str) -> dict

    # Admin
    def get_users(self, params: dict | None = None) -> dict
    def get_user_roles(self) -> dict
    def get_employment_statuses(self) -> dict
    def get_job_categories(self) -> dict
    def get_work_shifts(self) -> dict
```

### Endpoints (`utilities/endpoints.py`)

```python
class Endpoints:
    BASE = "/web/index.php/api/v2"

    # PIM
    @staticmethod
    def pim_employees(limit: int = 50, offset: int = 0) -> str
    @staticmethod
    def pim_employee(emp_id: str) -> str

    # Leave
    @staticmethod
    def leave_types() -> str
    @staticmethod
    def leave_balance(emp_id: str) -> str
    @staticmethod
    def leave_requests(**params) -> str
    @staticmethod
    def leave_entitlements(emp_id: str) -> str
    @staticmethod
    def leave_periods() -> str

    # Time
    @staticmethod
    def timesheets(**params) -> str
    @staticmethod
    def projects() -> str
    @staticmethod
    def timesheets_employee(emp_id: str) -> str
    @staticmethod
    def punch(emp_id: str) -> str
    @staticmethod
    def time_entries(**params) -> str

    # Recruitment
    @staticmethod
    def candidates(**params) -> str
    @staticmethod
    def vacancies() -> str
    @staticmethod
    def job_titles() -> str
    @staticmethod
    def applications(**params) -> str
    @staticmethod
    def applications_vacancy(vacancy_id: str) -> str

    # Performance
    @staticmethod
    def trackers() -> str
    @staticmethod
    def reviews(**params) -> str
    @staticmethod
    def goals(**params) -> str
    @staticmethod
    def goals_employee(emp_id: str) -> str
    @staticmethod
    def kpis() -> str

    # Directory
    @staticmethod
    def directory_employees(**params) -> str
    @staticmethod
    def directory_search(query: str) -> str
    @staticmethod
    def employee_profile(emp_id: str) -> str

    # Admin
    @staticmethod
    def admin_users(**params) -> str
    @staticmethod
    def user_roles() -> str
    @staticmethod
    def employment_statuses() -> str
    @staticmethod
    def job_categories() -> str
    @staticmethod
    def work_shifts() -> str

    # Auth
    @staticmethod
    def login() -> str
```

### Data Factory (`utilities/data_factory.py`)

```python
class DataFactory:
    @staticmethod
    def employee_name(prefix: str = "Test") -> tuple[str, str]
    @staticmethod
    def employee_id() -> str
    @staticmethod
    def email(domain: str = "example.com") -> str
    @staticmethod
    def phone() -> str
    @staticmethod
    def address() -> dict
    @staticmethod
    def credentials() -> tuple[str, str]
    @staticmethod
    def invalid_credentials() -> tuple[str, str]
```

### Cleanup (`utilities/cleanup.py`)

```python
class CleanupManager:
    def __init__(self, api_client: APIClient)
    def register_employee(self, emp_id: str) -> None
    def register_leave_request(self, request_id: str) -> None
    def cleanup_all(self) -> None
    def cleanup_employees(self) -> None
    def cleanup_leave_requests(self) -> None
```

### Health Check (`utilities/health_check.py`)

```python
class HealthCheck:
    def __init__(self, base_url: str, retries: int = 3, timeout: int = 20)
    def check(self) -> bool
    def check_api(self, endpoint: str) -> tuple[bool, int]
```

### Visual Diff (`utilities/visual_diff.py`)

```python
class VisualDiff:
    def __init__(self, threshold: float = 0.05)
    def compare(self, baseline: Path, current: Path) -> VisualDiffResult
    def compare_bytes(self, baseline: bytes, current: bytes) -> VisualDiffResult

@dataclass
class VisualDiffResult:
    difference_ratio: float
    passed: bool
    diff_image: bytes | None
```

### Baseline Manager (`utilities/baseline_manager.py`)

```python
class BaselineManager:
    def __init__(self, baseline_dir: Path)
    def load(self, name: str) -> dict | None
    def save(self, name: str, data: dict) -> None
    def compare_accessibility(self, current: dict, baseline: dict) -> AccessibilityComparison
    def compare_performance(self, current: dict, baseline: dict, threshold: float = 0.15) -> PerformanceComparison
    def update_if_improved(self, name: str, current: dict) -> bool
```

---

## CLI Tools

### scaffold_page (`scripts/scaffold_page.py`)

```bash
python scripts/scaffold_page.py <PageName> [--module MODULE] [--url-path PATH]
```

### flaky-detector (`utilities/flaky_detector.py`)

```bash
python -m utilities.flaky_detector --days 30 --output report.json
python -m utilities.flaky_detector --quarantine-new --threshold 0.3 --min-runs 10
python -m utilities.flaky_detector --quarantine "test_name" --reason "Flaky"
python -m utilities.flaky_detector --unquarantine "test_name"
```

### trend_analyzer (`utilities/trend_analyzer.py`)

```bash
python -m utilities.trend_analyzer --days 30 --output report.md
python -m utilities.trend_analyzer --check-regressions --threshold 0.2
python -m utilities.trend_analyzer --compare-baseline
```

### benchmark_runner (`utilities/benchmark_runner.py`)

```bash
python -m utilities.benchmark_runner run --suite all --iterations 5
python -m utilities.benchmark_runner compare --threshold 15
python -m utilities.benchmark_runner report --format markdown
```

### maintenance (`scripts/maintenance.py`)

```bash
python scripts/maintenance.py cleanup-artifacts --days 14
python scripts/maintenance.py health-check --full
python scripts/maintenance.py generate-report --format markdown
```

---

## Configuration

### pytest.ini

```ini
[pytest]
testpaths = tests
python_files = test_*.py
python_classes = Test*
python_functions = test_*
markers =
    smoke: fast, read-only confidence checks
    regression: broader read-only functional coverage
    destructive: mutates data on target (requires RUN_DESTRUCTIVE=1)
    api: REST API tests
    ui: browser-based UI tests
    performance: timing and latency tests
    security: passive security checks
    accessibility: a11y audits
    contract: API contract validation
filterwarnings =
    ignore::DeprecationWarning:selenium.*
    ignore::DeprecationWarning:urllib3.*
    ignore::pytest.PytestRemovedIn10Warning
addopts =
    -n auto
    --dist=loadgroup
    --maxfail=5
    -ra
    --strict-markers
    --strict-config
    --alluredir=reports/allure-results
junit_family = xunit2
```

### pyproject.toml (key sections)

```toml
[project]
name = "orangehrm-tests"
version = "2.1.0"
requires-python = ">=3.10"
dependencies = [
    "selenium>=4.20,<5",
    "pytest>=8.3,<9",
    "pytest-xdist>=3.5,<4",
    "allure-pytest>=2.13,<3",
    "requests>=2.32,<3",
    "webdriver-manager>=4.0,<5",
    "pydantic>=2.0,<3",
    "faker>=30.0,<31",
    "ruff>=0.3,<1",
    "mypy>=1.8,<2",
    "bandit>=1.7,<2",
    "pip-audit>=2.6,<3",
]

[project.optional-dependencies]
dev = [
    "pytest-cov>=5.0,<6",
    "types-requests>=2.32,<3",
]

[tool.pytest.ini_options]
# See pytest.ini above

[tool.ruff]
line-length = 100
target-version = "py310"

[tool.mypy]
python_version = "3.10"
strict = true
warn_return_any = true

[tool.bandit]
exclude_dirs = ["tests", ".venv", "scripts"]
```

---

## Fixtures (conftest.py)

```python
# Driver fixtures
@pytest.fixture(scope="function")
def driver() -> WebDriver:
    """Create and cleanup WebDriver per test."""

@pytest.fixture(scope="function")
def auth_driver(driver) -> WebDriver:
    """Authenticated driver (logged in)."""

# API fixtures
@pytest.fixture(scope="session")
def api_client() -> APIClient:
    """Unauthenticated API client."""

@pytest.fixture(scope="session")
def authenticated_api(api_client, settings) -> APIClient:
    """Authenticated API client."""

# Settings
@pytest.fixture(scope="session")
def settings() -> Settings:
    """Test settings singleton."""

# Data
@pytest.fixture
def test_data() -> DataFactory:
    """Test data factory."""

# Cleanup
@pytest.fixture(scope="session", autouse=True)
def cleanup_manager(authenticated_api):
    """Auto-cleanup created test data."""
```

---

## Markers

| Marker | Description | CI Job |
|--------|-------------|--------|
| `smoke` | Fast confidence checks (< 30s) | PR Validation |
| `regression` | Broader read-only coverage | E2E |
| `destructive` | Mutates data (needs `RUN_DESTRUCTIVE=1`) | Nightly only |
| `api` | REST API tests | Integration |
| `ui` | Browser-based UI tests | E2E |
| `performance` | Timing/latency tests | Integration |
| `security` | Passive security checks | Integration |
| `accessibility` | A11y audits (axe-core) | Integration |
| `contract` | API contract validation | Integration |
| `unit` | Offline unit tests | Unit Matrix |

### Usage

```python
@pytest.mark.smoke
def test_login_smoke(auth_driver):
    pass

@pytest.mark.api
@pytest.mark.contract
def test_employees_schema(authenticated_api):
    pass

@pytest.mark.destructive
def test_create_employee(auth_driver):
    pass  # Only runs with RUN_DESTRUCTIVE=1
```
# Contributing

## Setup

```bash
python -m venv .venv
source .venv/Scripts/activate
pip install --require-hashes -r requirements-dev.lock
pre-commit install
cp .env.example .env    # set TEST_USERNAME / TEST_PASSWORD
```

## Workflow

1. Create a branch: `feat/<topic>` or `fix/<topic>`.
2. Write or update tests first where practical.
3. Run the gates affected by your change:
   ```bash
   ruff check . && ruff format --check .
   mypy
   pytest -m unit
   pytest -m smoke      # needs credentials + a browser
   ```
4. Commit with a conventional message: `type(scope): description`
   (`feat`, `fix`, `docs`, `refactor`, `test`, `chore`).
5. Open a pull request describing behaviour change and evidence (commands/output).

## Code conventions

- Python 3.10+, full type annotations on framework code (`utilities/`, `pages/`).
- Line length 120, double quotes, ruff-enforced import order.
- No locators in tests; no configuration parsing outside `utilities/settings.py`.
- No `time.sleep` in page objects — express a condition in `utilities/waits.py`.
- Use `xpath_literal()` when interpolating dynamic text into XPath predicates.
- New mutating tests **must** carry `@pytest.mark.destructive` and clean up after themselves.
- New markers must be registered in `pyproject.toml` (`--strict-markers` is enabled).

## Adding a page object

```python
from pages.base_page import BasePage
from selenium.webdriver.common.by import By


class LeavePage(BasePage):
    HEADER = (By.XPATH, "//h5[text()='Leave']")

    def verify_loaded(self) -> None:
        assert self.is_visible(self.HEADER), "Leave page did not load"
```

Keep methods intent-level (`apply_for_leave`), not element-level (`click_button_3`).

## Adding a test case

1. Prefer extending an existing module.
2. Tag with the narrowest accurate markers (`smoke`, `regression`, `api`, ...).
3. Assert on user-visible behaviour, not implementation details.
4. Attach diagnostics when a failure would be hard to reproduce.

## Reporting issues

Include: command run, environment (`--version` of Python/Selenium/Chrome), the failing
module, and the attached Allure screenshot/log excerpt. Never paste credentials or `.env`
contents.

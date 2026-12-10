# Automated Web Testing Framework

This is a production-ready, industry-level automated web testing framework built using **Python**, **Selenium**, and **PyTest**. It demonstrates best practices in test automation such as the Page Object Model (POM), Data-Driven Testing (DDT), robust logging, automatic failure screenshots, and Allure reporting.

## Target Application
The framework automates the **OrangeHRM** HR / Enterprise web application (https://opensource-demo.orangehrmlive.com/), covering core HR workflows:
- Authentication (Valid / Invalid / Empty Field Validation & Logout)
- Dashboard & Sidebar Module Navigation
- Employee Management (PIM: Add, Search, and Delete Employee)
- Admin System User Search

## Features
- **Page Object Model (POM)**: Separates test logic from page actions and locators.
- **Data-Driven Testing (DDT)**: Uses Excel (`openpyxl`) to drive tests with multiple data sets.
- **Robust Configuration**: Uses a centralized `config.json` for base URL, timeouts, and browser selection.
- **Cross-Browser Support**: Supports Chrome, Firefox, and Edge via `webdriver-manager`.
- **Headless Execution**: Configurable headless mode for CI/CD environments.
- **Advanced Reporting**: Generates interactive Allure reports.
- **Automatic Screenshots**: Captures and attaches screenshots to reports on test failure.
- **Logging**: Detailed execution logs stored with timestamps.
- **Random Test Data**: Uses the `Faker` library for dynamic data generation in checkout flows.
- **Parallel Execution**: Supports running tests in parallel via `pytest-xdist`.
- **CI/CD Ready**: Includes a GitHub Actions workflow for continuous integration.

## Architecture
```
Project/
├── .github/workflows/   # CI/CD pipelines (GitHub Actions)
├── logs/                # Execution log files
├── pages/               # Page Object classes (Locators and Methods)
├── reports/             # Allure test results and reports
├── screenshots/         # Screenshots on test failures
├── testdata/            # Test data files (Excel, JSON config)
├── tests/               # PyTest test scripts
├── utilities/           # Helper classes (Logger, ConfigReader, ExcelReader, etc.)
├── conftest.py          # PyTest fixtures and hooks
├── pytest.ini           # PyTest configuration (markers)
├── requirements.txt     # Python dependencies
└── README.md            # Project documentation
```

## Installation

1. **Clone the repository:**
   ```bash
   git clone <repository_url>
   cd Automated-Web-Testing-Framework
   ```

2. **Create a virtual environment (Recommended):**
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure Credentials:**
   Copy `.env.example` to `.env` and fill in your test credentials (`.env` is gitignored):
   ```bash
   cp .env.example .env
   ```

5. **Generate Test Data (optional, auto-generated if missing):**
   ```bash
   python testdata/create_testdata.py
   ```

## How to Run

**Run everything in one single command (Windows — runs all tests and opens the Allure 3 report):**
```bat
.\run_framework.bat
```

**Or run PyTest directly from the project root:**
```bash
.venv\Scripts\pytest        # Windows (without activating venv)
pytest                      # When virtual environment is active
```

**Run specific test types using markers:**
```bash
pytest -m smoke
pytest -m regression
pytest -m datadriven
```

**3. Run tests in parallel (e.g., across 2 workers):**
```bash
pytest -n 2
```

**4. Generate Allure Results during execution:**
```bash
pytest --alluredir=reports/allure-results
```

## Generate Reports
After running the tests with `--alluredir`, you can open the Allure 3 report:
*(Note: Requires Allure 3 CLI (`npm install -g allure`) to be installed on your system)*
```bash
allure open reports/allure-results
```
Or generate a static report folder:
```bash
allure generate reports/allure-results -o reports/allure-report --clean
```

## CI/CD integration (GitHub Actions)
The project includes a `.github/workflows/pytest-automation.yml` file. Upon pushing code or creating a PR to the `main` branch, GitHub Actions will:
1. Provision an Ubuntu runner.
2. Install Python 3.10 and Google Chrome.
3. Install dependencies.
4. Generate the test data.
5. Execute PyTest with Allure enabled.
6. Upload the generated Allure results as workflow artifacts.

## Future Scope
- Add Docker support for containerized test execution.
- Implement API Testing to create preconditions (hybrid framework).
- Integrate Slack/Email notifications on test completion.
- Integrate BrowserStack or SauceLabs for cloud execution.

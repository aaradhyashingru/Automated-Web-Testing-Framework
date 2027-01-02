# OrangeHRM Test Framework - Architecture Documentation

## System Overview

```mermaid
graph TB
    subgraph "Test Execution Layer"
        A[Pytest Runner] --> B[Test Modules]
        B --> C[Page Objects]
        B --> D[API Client]
        B --> E[Utilities]
    end

    subgraph "Core Framework"
        C --> F[BasePage]
        F --> G[DriverFactory]
        F --> H[Waits/XPath]
        D --> I[Endpoints]
        D --> J[Authentication]
        E --> K[Settings]
        E --> L[Data Factory]
        E --> M[Cleanup]
    end

    subgraph "CI/CD Pipeline"
        N[GitHub Actions] --> O[Matrix Testing]
        N --> P[Nightly Regression]
        N --> Q[PR Validation]
        N --> R[Report Aggregation]
        N --> S[Flaky Management]
        N --> T[Security Scan]
        N --> U[Benchmarks]
    end

    subgraph "Reporting & Analysis"
        V[Allure Reports] --> W[Trend Analyzer]
        V --> X[Flaky Detector]
        V --> Y[Benchmark Runner]
        W --> Z[GitHub Pages]
        X --> Z
        Y --> Z
    end

    subgraph "External Systems"
        AA[OrangeHRM Demo] <---> C
        AA <---> D
        BB[GitHub] <---> N
        CC[Docker Hub] <---> N
    end
```

## Component Diagram

```mermaid
classDiagram
    class BasePage {
        +driver: WebDriver
        +wait: WebDriverWait
        +click(locator)
        +enter_text(locator, text)
        +get_text(locator)
        +is_visible(locator)
        +wait_until(condition)
    }

    class DriverFactory {
        +create_driver(browser, headless)
        +configure_options()
        +quit_driver()
    }

    class PageObject {
        +navigate()
        +verify_page()
    }

    class APIClient {
        +session: requests.Session
        +authenticate()
        +get(endpoint)
        +post(endpoint, data)
    }

    class Endpoints {
        +pim_employees()
        +leave_requests()
        +time_entries()
        +build_url()
    }

    BasePage <|-- LoginPage
    BasePage <|-- DashboardPage
    BasePage <|-- PimPage
    BasePage <|-- LeavePage
    BasePage <|-- TimePage
    BasePage <|-- MyInfoPage
    BasePage <|-- AdminPage

    DriverFactory ..> BasePage : creates driver for
    PageObject <|-- LoginPage
    PageObject <|-- DashboardPage
    PageObject <|-- PimPage
    PageObject <|-- LeavePage
    PageObject <|-- TimePage
    PageObject <|-- MyInfoPage
    PageObject <|-- AdminPage

    APIClient ..> Endpoints : uses
    APIClient ..> Authentication : uses
```

## Data Flow Diagrams

### Test Execution Flow

```mermaid
sequenceDiagram
    participant CI as GitHub Actions
    participant Runner as Pytest Runner
    participant Driver as DriverFactory
    participant Pages as Page Objects
    participant API as API Client
    participant Demo as OrangeHRM Demo
    participant Reports as Allure/Reports

    CI->>Runner: pytest -m "smoke or regression"
    Runner->>Driver: create_driver()
    Driver-->>Runner: WebDriver instance
    Runner->>Pages: LoginPage.navigate()
    Pages->>Demo: HTTP requests
    Demo-->>Pages: HTML responses
    Pages-->>Runner: Page interactions
    Runner->>API: APIClient.get_employees()
    API->>Demo: REST API calls
    Demo-->>API: JSON responses
    API-->>Runner: Parsed data
    Runner->>Reports: Generate Allure results
    Reports->>CI: Upload artifacts
```

### CI/CD Pipeline Flow

```mermaid
flowchart TD
    A[Push/PR] --> B{Workflow}
    B -->|Lint/Type| C[Lint Job]
    B -->|Unit| D[Unit Tests Matrix]
    B -->|Integration| E[Preflight Check]
    E -->|Secrets OK| F[E2E Tests]
    E -->|Secrets OK| G[API/a11y/Perf/Security]
    E -->|No Secrets| H[Skip Integration]
    F --> I[Allure Results]
    G --> I
    I --> J[Report Aggregation]
    J --> K[Trend Analysis]
    J --> L[Flaky Detection]
    K --> M[GitHub Pages Deploy]
    L --> N[Auto-quarantine/Issues]
    M --> O[Nightly Schedule]
    N --> O
```

## Technology Stack

| Layer | Technology | Version | Purpose |
|-------|------------|---------|---------|
| Language | Python | 3.10-3.13 | Core implementation |
| Testing | pytest | 9.x | Test runner |
| Browser | Selenium | 4.x | WebDriver automation |
| Browser Driver | webdriver-manager | 4.x | Driver management |
| API | requests | 2.32+ | HTTP client |
| Reporting | Allure | 2.16+ | Test reports |
| Linting | Ruff | 0.3+ | Fast Python linter |
| Type Checking | MyPy | 1.8+ | Static type analysis |
| Security | Bandit | 1.7+ | SAST |
| Dependency Audit | pip-audit | 2.6+ | Vulnerability scanning |
| CI/CD | GitHub Actions | - | Automation |
| Container | Docker | - | Containerization |

## Design Decisions (ADR References)

| ADR | Decision | Rationale |
|-----|----------|-----------|
| ADR-001 | Page Object Pattern | Encapsulate UI interactions, reduce duplication |
| ADR-002 | Explicit Waits Only | No implicit waits; prevent flakiness |
| ADR-003 | Symbolic Test Data | No real PII in tests; generated on-demand |
| ADR-004 | Skip Unavailable Endpoints | Demo site has limited API; skip gracefully |
| ADR-005 | Contract Testing with Pydantic | Schema validation prevents breaking changes |
| ADR-006 | Matrix CI on 4 Python Versions | Catch version-specific issues early |
| ADR-007 | Nightly Full Regression | Daily confidence in demo compatibility |
| ADR-008 | Auto-quarantine Flaky Tests | Prevent CI blocking from unstable tests |

## Scaling Considerations

- **Parallel Workers**: Configured for 4 workers (`-n 4`) with load-based distribution
- **Resource Locking**: File-based locks for destructive tests; semaphore for API rate limits
- **Demo Site Limits**: Single demo instance; tests designed for read-only where possible
- **Artifact Retention**: 14 days for CI, 30 days for nightly/benchmarks
- **Browser Instances**: One per worker; headless in CI, headed locally

## Security Model

```
┌─────────────────────────────────────┐
│         Secrets Management          │
│  TEST_USERNAME / TEST_PASSWORD      │
│  Stored in GitHub Secrets           │
│  Never logged or committed          │
└─────────────────────────────────────┘
                    │
                    ▼
┌─────────────────────────────────────┐
│         Network Security            │
│  HTTPS only (blocked by default)    │
│  TLS certificate validation         │
│  No credentials in URLs/logs        │
└─────────────────────────────────────┘
                    │
                    ▼
┌─────────────────────────────────────┐
│         Supply Chain                │
│  Pinned deps with SHA256 hashes     │
│  Weekly Dependabot updates          │
│  Security scan on every PR          │
└─────────────────────────────────────┘
```
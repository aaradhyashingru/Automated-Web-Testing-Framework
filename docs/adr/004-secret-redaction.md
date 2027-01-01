# ADR-004: Centralized Secret Redaction in Logs

## Status
Accepted

## Context
Tests handle sensitive data:
- Passwords (TEST_PASSWORD, INVALID_PASSWORD)
- API tokens (CSRF, session cookies)
- Potential PII in test data

Risks:
- Secrets leaked in CI logs (GitHub Actions, local output)
- Secrets in Allure reports (page source, screenshots)
- Accidental commit of `.env` or generated credentials

Traditional approaches:
- Manual masking in each log call → error-prone, inconsistent
- Filter at logger level only → misses structured logs, Allure attachments
- No redaction → security incidents

## Decision
**Centralized, multi-layer secret redaction.**

### Layers

| Layer | Scope | Mechanism |
|-------|-------|-----------|
| **Logger Filter** | All log records | `SecretRedactingFilter` on every handler |
| **Registered Secrets** | Known values | `register_secret()` at startup |
| **Pattern Matching** | Key=value pairs | Regex for `password=...`, `token=...`, etc. |
| **HTML Redaction** | Page source | `redact_html()` strips hidden inputs, tokens |
| **URL Sanitization** | URLs in reports | `sanitize_url()` redacts query params |
| **Pre-commit Hook** | Git commits | Blocks `.env`, `login.xlsx`, keys |

### Implementation

```python
# utilities/logger.py
class SecretRedactingFilter(logging.Filter):
    def filter(self, record):
        rendered = record.getMessage()
        scrubbed = redact_secrets(rendered)
        if scrubbed != rendered:
            record.msg = scrubbed
            record.args = ()
        return True

def redact_secrets(text: str) -> str:
    # 1. Replace registered secrets (exact match, longest first)
    # 2. Replace key=value patterns (password, token, secret, etc.)
```

```python
# conftest.py - Allure attachment redaction
allure.attach(
    redact_html(browser.page_source),
    name=f"PageSource_{item.name}",
    attachment_type=allure.attachment_type.HTML,
)
```

```python
# utilities/settings.py - Auto-register passwords
configure_settings(settings)
register_secret(settings.default_password)
register_secret(settings.invalid_password)
```

## Consequences

### Positive
- **Defense in depth**: Multiple layers catch secrets at different points
- **Zero-touch**: Passwords auto-registered from Settings
- **Comprehensive**: Covers logs, Allure, URLs, HTML, git
- **Extensible**: `register_secret()` for dynamic values

### Negative
- **Performance**: Regex on every log record (mitigated: only on rendered message)
- **False positives**: Pattern matching may over-redact (accepted trade-off)

### Neutral
- Test data uses symbolic keys (`valid_pass`, `invalid_pass`) — no real passwords in Excel

## Alternatives Considered

| Option | Verdict |
|--------|---------|
| Manual masking per log call | Rejected: inconsistent, forgettable |
| Environment variable filtering only | Rejected: misses dynamic values, structured logs |
| Structured logging with sanitization | Rejected: adds complexity, not all libs support |
| No redaction (trust CI) | Rejected: security requirement |

## References
- `utilities/logger.py` — `SecretRedactingFilter`, `redact_secrets`, `register_secret`
- `conftest.py` — `redact_html`, `sanitize_url`, Allure attachment redaction
- `utilities/settings.py:237-238` — Auto-registration of passwords
- `.pre-commit-config.yaml` — `block-secret-files` hook
- `tests/unit/test_security_and_conftest.py` — Unit tests for redaction
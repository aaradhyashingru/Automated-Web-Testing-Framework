# ADR-006: Unified Artifact Retention Policy

## Status
Accepted

## Context
The framework generates multiple artifact types with independent retention:
- **Screenshots**: `screenshots/*.png` (via `ScreenshotUtil`)
- **Logs**: `logs/automation_*.log` (via `logger.configure_logging`)
- **Allure results**: `reports/allure-results/` (via pytest-allure)

Previously, each had separate config:
- `Settings.artifact_retention_days` (default 14)
- `logger.configure_logging(retention_days=14)` (default 14)

Problems:
- **Config drift**: Two defaults to maintain
- **Inconsistent patterns**: Hardcoded `"*.png"` vs `"automation_*.log"`
- **No size limits**: Could fill disk on long-running CI
- **No unified cleanup**: Each pruned separately at different times

## Decision
**Single `ArtifactPolicy` dataclass as source of truth.**

### Implementation

```python
# utilities/settings.py
@dataclass(frozen=True)
class ArtifactPolicy:
    retention_days: int = 14
    max_size_mb: int = 100
    screenshot_pattern: str = "*.png"
    log_pattern: str = "automation_*.log"
    allure_pattern: str = "*"
```

```python
# Settings uses ArtifactPolicy
artifact_policy: ArtifactPolicy = field(default_factory=ArtifactPolicy)
```

```python
# ScreenshotUtil uses policy
ScreenshotUtil.prune_old_screenshots(artifact_policy)
```

```python
# Logger uses policy
configure_logging(artifact_policy=settings.artifact_policy)
```

### Config Sources (merged, later wins)
1. `testdata/config.json` → `artifact_policy` object
2. `testdata/config.local.json` → overrides
3. Env vars: `ARTIFACT_RETENTION_DAYS`, `ARTIFACT_MAX_SIZE_MB`
4. CLI overrides (future)

## Consequences

### Positive
- **Single source of truth**: One config for all artifact types
- **Size limits**: `max_size_mb` prevents disk exhaustion
- **Extensible**: Easy to add new artifact types (Allure, videos, traces)
- **Type-safe**: Dataclass with validation
- **Backward compatible**: `ARTIFACT_RETENTION_DAYS` env still works

### Negative
- **Migration**: Existing configs need update (handled via defaults)
- **Complexity**: Nested config object vs flat fields

### Neutral
- Defaults unchanged (14 days, 100MB)

## Alternatives Considered

| Option | Verdict |
|--------|---------|
| Keep separate configs | Rejected: drift risk |
| Flat fields in Settings | Rejected: doesn't group related settings |
| External config file (YAML) | Rejected: adds parsing complexity |
| Environment variables only | Rejected: no structured config for patterns |

## References
- `utilities/settings.py` — `ArtifactPolicy` dataclass, `Settings.artifact_policy`
- `utilities/screenshot.py` — `prune_old_screenshots(policy)`
- `utilities/logger.py` — `configure_logging(policy)`
- `testdata/config.json` — Default policy config
- `.env.example` — `ARTIFACT_MAX_SIZE_MB` env var
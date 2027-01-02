# Performance Benchmarks Documentation

## Overview

Continuous performance benchmarking ensures the OrangeHRM demo site meets performance expectations and detects regressions early.

## Benchmark Strategy

### Metrics Collected

| Category | Metrics | Target |
|----------|---------|--------|
| **Frontend** | TTFB, DOM Content Loaded, Full Load | < 3s load |
| **API** | Median, P95, P99 latency | < 500ms median |
| **UI Interactions** | Navigation, Search, CRUD ops | < 2s typical |

### Baseline Management

- Baselines stored in `tests/performance/baselines/`
- Versioned in Git with timestamps
- Auto-updated on significant improvement (>15%)
- Alert on regression (>15% slower)

### Regression Thresholds

| Metric | Warning | Critical |
|--------|---------|----------|
| Frontend Load | +15% | +30% |
| API Latency | +15% | +30% |
| UI Interaction | +15% | +30% |

---

## Running Benchmarks

### Local Execution

```bash
# Run all benchmarks (5 iterations each)
python -m utilities.benchmark_runner run --suite all --iterations 5

# Run specific suite
python -m utilities.benchmark_runner run --suite frontend --iterations 3
python -m utilities.benchmark_runner run --suite api --iterations 5
python -m utilities.benchmark_runner run --suite ui --iterations 3

# Compare with baseline
python -m utilities.benchmark_runner compare --threshold 15

# Generate report
python -m utilities.benchmark_runner report --format markdown
python -m utilities.benchmark_runner report --format json
python -m utilities.benchmark_runner report --format html
```

### CI Execution

Benchmarks run automatically:
- **Weekly**: Monday 03:00 UTC (`.github/workflows/benchmark.yml`)
- **On Demand**: `workflow_dispatch`
- **PR**: When performance-related files changed

### Benchmark Suites

#### Frontend Suite
Measures page load performance via HTTP requests:
- Login page
- Dashboard
- PIM Employee List
- Admin Users
- Leave List
- Time Timesheet

#### API Suite
Measures REST API endpoint latency:
- `/api/v2/pim/employees`
- `/api/v2/admin/users`
- `/api/v2/dashboard/employees/action-summary`

#### UI Suite
Measures browser-based interactions via Selenium:
- Navigation between modules
- Search operations
- CRUD operations (add/edit/delete employee)

---

## Baseline Files

### Frontend Baselines (`tests/performance/baselines/frontend.json`)

```json
{
  "version": "1.0",
  "updated": "2027-01-02T00:00:00Z",
  "login": {
    "ttfb_ms": 1200,
    "dom_content_loaded_ms": 2500,
    "load_ms": 3000
  },
  "dashboard": {
    "ttfb_ms": 800,
    "dom_content_loaded_ms": 1800,
    "load_ms": 2200
  }
}
```

### API Baselines (`tests/performance/baselines/api.json`)

```json
{
  "version": "1.0",
  "updated": "2027-01-02T00:00:00Z",
  "pim_employees": {
    "median_ms": 450,
    "p95_ms": 800,
    "p99_ms": 1200
  },
  "admin_users": {
    "median_ms": 380,
    "p95_ms": 700,
    "p99_ms": 1100
  }
}
```

### UI Baselines (`tests/performance/baselines/ui.json`)

```json
{
  "version": "1.0",
  "updated": "2027-01-02T00:00:00Z",
  "navigation": {
    "login_to_dashboard_ms": 3000,
    "dashboard_to_pim_ms": 1500
  },
  "interactions": {
    "search_employee_ms": 800,
    "add_employee_ms": 2500
  }
}
```

---

## Interpreting Results

### Benchmark Report (Markdown)

```markdown
# Benchmark Report - 2027-01-02 03:00:00

| Test | Iterations | Median (s) | Mean (s) | Stdev | P95 | P99 | Regression |
|------|------------|------------|----------|-------|-----|-----|------------|
| frontend_login | 5 | 2.85 | 2.92 | 0.15 | 3.10 | 3.25 | ✅ |
| api_pim_employees | 5 | 0.42 | 0.44 | 0.05 | 0.52 | 0.58 | ✅ |
| ui_search_employee | 5 | 0.78 | 0.81 | 0.08 | 0.92 | 0.98 | ⚠️ |
```

**Status Icons:**
- ✅ - Within threshold
- ⚠️ - Regression detected (>15%)
- 📈 - Improvement detected (>15% faster)

### JSON Report Structure

```json
{
  "timestamp": "2027-01-02T03:00:00Z",
  "results": {
    "frontend_login": {
      "name": "frontend_login",
      "iterations": 5,
      "durations": [2.8, 2.9, 2.85, 3.0, 2.82],
      "min_duration": 2.8,
      "max_duration": 3.0,
      "median_duration": 2.85,
      "mean_duration": 2.91,
      "stdev_duration": 0.07,
      "p95_duration": 2.98,
      "p99_duration": 2.99
    }
  },
  "comparisons": {
    "frontend_login": {
      "name": "frontend_login",
      "baseline_median": 3.0,
      "current_median": 2.85,
      "change_pct": -5.0,
      "threshold_pct": 15,
      "regression": false,
      "improvement": false
    }
  }
}
```

---

## Updating Baselines

### Automatic Update

Baselines auto-update when:
1. Benchmark runs (weekly or manual)
2. Current performance is >15% better than baseline
3. No regressions in other metrics

```bash
# Manual trigger
python -m utilities.benchmark_runner run --suite all --iterations 5
python -m utilities.benchmark_runner update
```

### Manual Update

```bash
# Force update all baselines
python -m utilities.benchmark_runner update --suite all

# Update specific baseline
python -c "
from utilities.benchmark_runner import BenchmarkRunner, BaselineManager
runner = BenchmarkRunner()
runner.run_benchmarks(suite='frontend', iterations=3)
for name, metrics in runner.results.items():
    runner.baseline_manager.save_baseline(metrics)
"
```

### Rollback Baseline

```bash
# Restore from git
git checkout HEAD -- tests/performance/baselines/frontend.json
git checkout HEAD -- tests/performance/baselines/api.json
git checkout HEAD -- tests/performance/baselines/ui.json

# Or restore specific version
git checkout v2.0.0 -- tests/performance/baselines/
```

---

## CI Integration

### Weekly Benchmark Workflow

```yaml
# .github/workflows/benchmark.yml
on:
  schedule:
    - cron: '0 3 * * 1'  # Monday 03:00 UTC
  workflow_dispatch:
  pull_request:
    paths:
      - 'tests/performance/**'
      - 'utilities/benchmark_runner.py'
```

**Jobs:**
1. `benchmark` - Run benchmarks, compare with baseline
2. `schema-drift-check` - Check API schema changes
3. `notify` - Post summary to GitHub

### On Regression

1. Workflow fails
2. GitHub issue auto-created with details
3. Benchmark report uploaded as artifact
4. Team notified via GitHub notifications

### On Improvement

1. Baseline auto-updated
2. Commit pushed to repository
3. New baseline used for future comparisons

---

## Troubleshooting

### High Variance in Results

**Causes:**
- Demo site load varies
- Network latency fluctuations
- CI runner resource contention

**Solutions:**
- Increase iterations (default 5 → 10)
- Run during off-peak hours
- Use dedicated CI runners

### False Positive Regressions

**Causes:**
- Baseline outdated (demo improved)
- Single outlier skewing median
- Different test conditions

**Solutions:**
- Update baseline manually
- Use trimmed mean (exclude top/bottom 10%)
- Ensure consistent test environment

### Benchmark Timeout

**Causes:**
- Demo site slow/unresponsive
- Test hanging on element wait

**Solutions:**
- Add timeout to benchmark runner
- Skip if demo health check fails
- Increase CI timeout (default 60 min)

---

## Historical Analysis

### Trend Analysis

```bash
# View performance trends over 30 days
python -m utilities.trend_analyzer --days 30 --format markdown

# Check for regressions
python -m utilities.trend_analyzer --check-regressions --threshold 0.2

# Compare with baseline branch
python -m utilities.trend_analyzer --compare-baseline
```

### Querying History

```python
from utilities.trend_analyzer import TrendAnalyzer

analyzer = TrendAnalyzer()
history = analyzer.load_history(days=90)

# Get all runs for a specific test
test_runs = [r for r in history if r["test_name"] == "frontend_login"]

# Calculate trend
import statistics
durations = [r["duration"] for r in test_runs if r["outcome"] == "passed"]
print(f"Trend: {statistics.linear_regression(range(len(durations)), durations)}")
```

---

## Best Practices

1. **Consistent Environment**: Run benchmarks in same conditions
2. **Sufficient Iterations**: Minimum 5, prefer 10 for stability
3. **Warmup Runs**: Always include warmup (default 2)
4. **Isolate Tests**: Don't run benchmarks alongside other tests
5. **Monitor Demo Health**: Skip if demo degraded
6. **Version Baselines**: Every baseline change committed
7. **Alert on Regression**: Don't ignore benchmark failures
8. **Document Changes**: Note why baseline updated in commit message

---

## Extending Benchmarks

### Add New Benchmark

```python
# In utilities/benchmark_runner.py
def _run_custom_benchmarks(self, iterations: int, warmup: int) -> None:
    # Your custom benchmark logic
    durations = []
    for _ in range(warmup):
        self._warmup_custom()

    for _ in range(iterations):
        duration = self._measure_custom()
        durations.append(duration)

    if durations:
        self.results["custom_benchmark"] = BenchmarkMetrics.from_durations(
            "custom_benchmark", durations
        )
```

### Add to Suite

```python
def run_benchmarks(self, suite: str = "all", iterations: int = 5, warmup: int = 2):
    if suite in ("all", "custom"):
        self._run_custom_benchmarks(iterations, warmup)
```

### Add Baseline

```bash
# After first run, save as baseline
python -m utilities.benchmark_runner run --suite custom --iterations 5
python -m utilities.benchmark_runner update --suite custom
```
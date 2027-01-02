"""Performance benchmark runner with baseline comparison and regression detection."""

from __future__ import annotations

import argparse
import json
import logging
import statistics
import subprocess
import sys
import time
from dataclasses import dataclass, asdict
from datetime import datetime
from pathlib import Path
from typing import Any

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from utilities.logger import Logger

logger = Logger.get_logger(__name__)

BASELINE_DIR = Path("tests/performance/baselines")
REPORTS_DIR = Path("reports")


@dataclass
class BenchmarkMetrics:
    """Metrics collected during benchmark run."""
    name: str
    iterations: int
    durations: list[float]
    min_duration: float
    max_duration: float
    median_duration: float
    mean_duration: float
    stdev_duration: float
    p95_duration: float
    p99_duration: float
    timestamp: str

    @classmethod
    def from_durations(cls, name: str, durations: list[float]) -> "BenchmarkMetrics":
        return cls(
            name=name,
            iterations=len(durations),
            durations=durations,
            min_duration=min(durations),
            max_duration=max(durations),
            median_duration=statistics.median(durations),
            mean_duration=statistics.mean(durations),
            stdev_duration=statistics.stdev(durations) if len(durations) > 1 else 0,
            p95_duration=sorted(durations)[int(len(durations) * 0.95)] if durations else 0,
            p99_duration=sorted(durations)[int(len(durations) * 0.99)] if durations else 0,
            timestamp=datetime.now().isoformat(),
        )


class MetricsCollector:
    """Collect performance metrics."""

    @staticmethod
    def measure_duration(func, *args, **kwargs) -> tuple[Any, float]:
        """Measure execution time of a function."""
        start = time.perf_counter()
        result = func(*args, **kwargs)
        duration = time.perf_counter() - start
        return result, duration

    @staticmethod
    def measure_api_latency(url: str, method: str = "GET", **kwargs) -> float:
        """Measure API endpoint latency."""
        import requests
        start = time.perf_counter()
        requests.request(method, url, **kwargs)
        return time.perf_counter() - start


class BaselineManager:
    """Manage performance baselines."""

    def __init__(self, baseline_dir: Path = BASELINE_DIR):
        self.baseline_dir = baseline_dir
        self.baseline_dir.mkdir(parents=True, exist_ok=True)

    def load_baseline(self, name: str) -> BenchmarkMetrics | None:
        """Load baseline metrics from file."""
        path = self.baseline_dir / f"{name}.json"
        if not path.exists():
            return None
        with open(path) as f:
            data = json.load(f)
        return BenchmarkMetrics(**data)

    def save_baseline(self, metrics: BenchmarkMetrics) -> None:
        """Save baseline metrics to file."""
        path = self.baseline_dir / f"{metrics.name}.json"
        with open(path, "w") as f:
            json.dump(asdict(metrics), f, indent=2)
        logger.info("Saved baseline: %s", path)

    def compare(self, current: BenchmarkMetrics, baseline: BenchmarkMetrics, threshold_pct: float = 15) -> dict:
        """Compare current metrics with baseline."""
        change_pct = ((current.median_duration - baseline.median_duration) / baseline.median_duration) * 100
        return {
            "name": current.name,
            "baseline_median": baseline.median_duration,
            "current_median": current.median_duration,
            "change_pct": round(change_pct, 1),
            "threshold_pct": threshold_pct,
            "regression": change_pct > threshold_pct,
            "improvement": change_pct < -threshold_pct,
        }

    def auto_update_if_improved(self, current: BenchmarkMetrics, threshold_pct: float = 15) -> bool:
        """Update baseline if current is significantly better."""
        baseline = self.load_baseline(current.name)
        if not baseline:
            self.save_baseline(current)
            return True
        comparison = self.compare(current, baseline, threshold_pct)
        if comparison["improvement"]:
            self.save_baseline(current)
            return True
        return False


class BenchmarkRunner:
    """Run performance benchmarks."""

    def __init__(self, baseline_manager: BaselineManager | None = None):
        self.baseline_manager = baseline_manager or BaselineManager()
        self.results: dict[str, BenchmarkMetrics] = {}

    def run_benchmarks(self, suite: str = "all", iterations: int = 5, warmup: int = 2) -> dict[str, BenchmarkMetrics]:
        """Run benchmarks for specified suite."""
        if suite in ("all", "frontend"):
            self._run_frontend_benchmarks(iterations, warmup)
        if suite in ("all", "api"):
            self._run_api_benchmarks(iterations, warmup)
        if suite in ("all", "ui"):
            self._run_ui_benchmarks(iterations, warmup)
        return self.results

    def _run_frontend_benchmarks(self, iterations: int, warmup: int) -> None:
        """Run frontend navigation benchmarks."""
        import requests

        pages = {
            "login": "/web/index.php/auth/login",
            "dashboard": "/web/index.php/dashboard/index",
            "pim": "/web/index.php/pim/viewEmployeeList",
            "admin": "/web/index.php/admin/viewSystemUsers",
            "leave": "/web/index.php/leave/viewLeaveList",
            "time": "/web/index.php/time/viewEmployeeTimesheet",
        }

        base_url = "https://opensource-demo.orangehrmlive.com"

        for name, path in pages.items():
            durations = []
            url = base_url + path

            # Warmup
            for _ in range(warmup):
                try:
                    requests.get(url, timeout=30)
                except Exception:
                    pass

            # Measure
            for _ in range(iterations):
                try:
                    start = time.perf_counter()
                    resp = requests.get(url, timeout=30)
                    duration = time.perf_counter() - start
                    if resp.status_code == 200:
                        durations.append(duration)
                except Exception as e:
                    logger.warning("Failed to measure %s: %s", name, e)

            if durations:
                self.results[f"frontend_{name}"] = BenchmarkMetrics.from_durations(f"frontend_{name}", durations)

    def _run_api_benchmarks(self, iterations: int, warmup: int) -> None:
        """Run API endpoint benchmarks."""
        import requests

        endpoints = {
            "pim_employees": "/web/index.php/api/v2/pim/employees",
            "admin_users": "/web/index.php/api/v2/admin/users",
            "dashboard_time_at_work": "/web/index.php/api/v2/dashboard/employees/action-summary",
        }

        base_url = "https://opensource-demo.orangehrmlive.com"

        for name, path in endpoints.items():
            durations = []
            url = base_url + path

            for _ in range(warmup):
                try:
                    requests.get(url, timeout=30)
                except Exception:
                    pass

            for _ in range(iterations):
                try:
                    start = time.perf_counter()
                    resp = requests.get(url, timeout=30)
                    duration = time.perf_counter() - start
                    if resp.status_code == 200:
                        durations.append(duration)
                except Exception as e:
                    logger.warning("Failed to measure %s: %s", name, e)

            if durations:
                self.results[f"api_{name}"] = BenchmarkMetrics.from_durations(f"api_{name}", durations)

    def _run_ui_benchmarks(self, iterations: int, warmup: int) -> None:
        """Run UI interaction benchmarks via pytest."""
        # Run pytest with specific benchmarks
        for _ in range(warmup):
            subprocess.run([
                sys.executable, "-m", "pytest",
                "tests/performance/test_performance.py::TestPerformance::test_frontend_navigation_timing",
                "-q", "--tb=no"
            ], capture_output=True)

        for _ in range(iterations):
            result = subprocess.run([
                sys.executable, "-m", "pytest",
                "tests/performance/test_performance.py::TestPerformance::test_frontend_navigation_timing",
                "-q", "--tb=no", "--junitxml=reports/junit-benchmark.xml"
            ], capture_output=True, text=True)

    def compare_with_baseline(self, threshold_pct: float = 15) -> dict[str, dict]:
        """Compare all results with baselines."""
        comparisons = {}
        for name, metrics in self.results.items():
            baseline = self.baseline_manager.load_baseline(name)
            if baseline:
                comparisons[name] = self.baseline_manager.compare(metrics, baseline, threshold_pct)
        return comparisons

    def generate_report(self, fmt: str = "json") -> str:
        """Generate benchmark report."""
        REPORTS_DIR.mkdir(exist_ok=True)

        data = {
            "timestamp": datetime.now().isoformat(),
            "results": {name: asdict(m) for name, m in self.results.items()},
            "comparisons": self.compare_with_baseline(),
        }

        if fmt == "json":
            output = json.dumps(data, indent=2)
            path = REPORTS_DIR / f"benchmark-report-{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            path.write_text(output)
            return output

        # Markdown
        lines = [
            f"# Benchmark Report - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            "",
            "| Test | Iterations | Median (s) | Mean (s) | Stdev | P95 | P99 | Regression |",
            "|------|------------|------------|----------|-------|-----|-----|------------|",
        ]

        for name, metrics in self.results.items():
            comp = data["comparisons"].get(name, {})
            regression = "[REGRESSION]" if comp.get("regression") else "[IMPROVED]" if comp.get("improvement") else "[OK]"
            lines.append(
                f"| {name} | {metrics.iterations} | {metrics.median_duration:.3f} | "
                f"{metrics.mean_duration:.3f} | {metrics.stdev_duration:.3f} | "
                f"{metrics.p95_duration:.3f} | {metrics.p99_duration:.3f} | {regression} |"
            )

        output = "\n".join(lines)
        path = REPORTS_DIR / f"benchmark-report-{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
        path.write_text(output)
        return output


def generate_schemas(output_dir: Path) -> None:
    """Generate JSON schemas from live API."""
    output_dir.mkdir(parents=True, exist_ok=True)
    # This would use the contract testing to generate schemas
    logger.info("Schema generation from live API - placeholder")


def compare_schemas(committed_dir: Path, current_dir: Path, output: Path) -> None:
    """Compare committed schemas with current."""
    # Placeholder for schema drift detection
    logger.info("Schema drift detection - placeholder")


def main():
    parser = argparse.ArgumentParser(description="Performance benchmark runner")
    subparsers = parser.add_subparsers(dest="command", required=True)

    run_parser = subparsers.add_parser("run", help="Run benchmarks")
    run_parser.add_argument("--suite", choices=["all", "frontend", "api", "ui"], default="all")
    run_parser.add_argument("--iterations", type=int, default=5)
    run_parser.add_argument("--warmup", type=int, default=2)

    compare_parser = subparsers.add_parser("compare", help="Compare with baseline")
    compare_parser.add_argument("--threshold", type=float, default=15)
    compare_parser.add_argument("--baseline", default="main")
    compare_parser.add_argument("--current", default="current")

    subparsers.add_parser("update", help="Update baselines if improved")

    report_parser = subparsers.add_parser("report", help="Generate report")
    report_parser.add_argument("--format", choices=["json", "markdown", "html"], default="markdown")

    subparsers.add_parser("generate-schemas", help="Generate schemas from live API")

    args = parser.parse_args()

    runner = BenchmarkRunner()

    if args.command == "run":
        runner.run_benchmarks(suite=args.suite, iterations=args.iterations, warmup=args.warmup)
        print(runner.generate_report("markdown"))

    elif args.command == "compare":
        comparisons = runner.compare_with_baseline(args.threshold)
        has_regression = any(c["regression"] for c in comparisons.values())
        print(json.dumps(comparisons, indent=2))
        if has_regression:
            print("REGRESSION DETECTED", file=sys.stderr)
            sys.exit(1)

    elif args.command == "update":
        for name, metrics in runner.results.items():
            if runner.baseline_manager.auto_update_if_improved(metrics):
                print(f"Updated baseline: {name}")

    elif args.command == "report":
        print(runner.generate_report(args.format))

    elif args.command == "generate-schemas":
        generate_schemas(Path("tests/api/schemas/current"))


if __name__ == "__main__":
    main()
"""Flaky test detection and quarantine management."""

from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path
from typing import Any

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from utilities.trend_analyzer import TrendAnalyzer
from utilities.logger import Logger

logger = Logger.get_logger(__name__)

QUARANTINE_FILE = Path("flaky_quarantine.json")


class FlakyDetector:
    """Detect flaky tests and manage quarantine."""

    def __init__(self, analyzer: TrendAnalyzer | None = None):
        self.analyzer = analyzer or TrendAnalyzer()
        self.quarantine_file = QUARANTINE_FILE
        self._load_quarantine()

    def _load_quarantine(self) -> None:
        """Load quarantine state from file."""
        if self.quarantine_file.exists():
            with open(self.quarantine_file) as f:
                self.quarantined = set(json.load(f))
        else:
            self.quarantined = set()

    def _save_quarantine(self) -> None:
        """Save quarantine state to file."""
        with open(self.quarantine_file, "w") as f:
            json.dump(sorted(self.quarantined), f, indent=2)

    def record_result(self, test_name: str, outcome: str, duration: float, worker_id: str = "", run_id: str = "") -> None:
        """Record a test result."""
        self.analyzer.record_result(test_name, outcome, duration, worker_id, run_id)

    def calculate_flake_rate(self, test_name: str, window: int = 20) -> float:
        """Calculate flake rate for a test."""
        return self.analyzer.analyze_flaky_tests(min_runs=1, threshold=0).get(test_name, {}).get("flake_rate", 0)

    def should_quarantine(self, test_name: str, threshold: float = 0.3, min_runs: int = 10) -> bool:
        """Check if test should be quarantined."""
        history = self.analyzer.load_history(days=30)
        test_runs = [r for r in history if r["test_name"] == test_name]
        if len(test_runs) < min_runs:
            return False
        failures = sum(1 for r in test_runs if r["outcome"] in ("failed", "error"))
        return (failures / len(test_runs)) >= threshold

    def get_quarantine_list(self) -> list[str]:
        """Get list of quarantined tests."""
        return sorted(self.quarantined)

    def is_quarantined(self, test_name: str) -> bool:
        """Check if test is quarantined."""
        return test_name in self.quarantined

    def quarantine_test(self, test_name: str, reason: str = "") -> None:
        """Add test to quarantine."""
        self.quarantined.add(test_name)
        self._save_quarantine()
        logger.info("Quarantined test: %s (%s)", test_name, reason)

    def unquarantine_test(self, test_name: str, reason: str = "") -> None:
        """Remove test from quarantine."""
        self.quarantined.discard(test_name)
        self._save_quarantine()
        logger.info("Unquarantined test: %s (%s)", test_name, reason)

    def generate_flaky_report(self, output_format: str = "json") -> str:
        """Generate flaky test report."""
        flaky = self.analyzer.analyze_flaky_tests()
        quarantined = self.get_quarantine_list()

        report = {
            "timestamp": __import__("datetime").datetime.now().isoformat(),
            "flaky_tests": flaky,
            "quarantined": quarantined,
            "new_flaky": [f for f in flaky if f["name"] not in quarantined],
        }

        if output_format == "json":
            return json.dumps(report, indent=2)

        lines = [
            "# Flaky Test Report",
            "",
            f"**Generated:** {report['timestamp']}",
            f"**Quarantined:** {len(quarantined)} tests",
            f"**Flaky (not quarantined):** {len(report['new_flaky'])} tests",
            "",
            "## Quarantined Tests",
            "",
        ]
        for q in quarantined:
            lines.append(f"- {q}")

        lines.extend(["", "## New Flaky Tests", ""])
        for f in report["new_flaky"]:
            lines.append(f"- **{f['name']}**: {f['flake_rate']:.1%} flake rate ({f['failures']}/{f['total_runs']})")

        return "\n".join(lines)


# Pytest integration hooks
def pytest_configure(config):
    """Load quarantine state at pytest start."""
    config._flaky_detector = FlakyDetector()


def pytest_collection_modifyitems(config, items):
    """Skip quarantined tests during collection."""
    detector = getattr(config, "_flaky_detector", None)
    if detector:
        for item in items:
            if detector.is_quarantined(item.nodeid):
                item.add_marker(__import__("pytest").mark.skip(reason="Quarantined flaky test"))


def pytest_runtest_logreport(report):
    """Record test results for flaky detection."""
    detector = getattr(report.config, "_flaky_detector", None)
    if detector and report.when == "call":
        detector.record_result(
            report.nodeid,
            report.outcome,
            report.duration,
            getattr(report, "worker_id", ""),
            getattr(report, "run_id", ""),
        )


def main():
    parser = argparse.ArgumentParser(description="Flaky test detector and quarantine manager")
    parser.add_argument("--days", type=int, default=30, help="Days of history to analyze")
    parser.add_argument("--output", help="Output file path")
    parser.add_argument("--format", choices=["json", "markdown"], default="json")
    parser.add_argument("--threshold", type=float, default=0.3, help="Flake rate threshold")
    parser.add_argument("--min-runs", type=int, default=10, help="Minimum runs to consider")
    parser.add_argument("--quarantine-new", action="store_true", help="Auto-quarantine new flaky tests")
    parser.add_argument("--unquarantine-recovered", action="store_true", help="Unquarantine recovered tests")
    parser.add_argument("--quarantine", help="Manually quarantine a test")
    parser.add_argument("--unquarantine", help="Manually unquarantine a test")
    parser.add_argument("--reason", default="", help="Reason for quarantine action")

    args = parser.parse_args()

    detector = FlakyDetector()

    if args.quarantine:
        detector.quarantine_test(args.quarantine, args.reason)
        print(f"Quarantined: {args.quarantine}")
        return

    if args.unquarantine:
        detector.unquarantine_test(args.unquarantine, args.reason)
        print(f"Unquarantined: {args.unquarantine}")
        return

    if args.quarantine_new:
        flaky = detector.analyzer.analyze_flaky_tests(min_runs=args.min_runs, threshold=args.threshold, days=args.days)
        quarantined = detector.get_quarantine_list()
        new_flaky = [f for f in flaky if f["name"] not in quarantined]
        for f in new_flaky:
            detector.quarantine_test(f["name"], f"Auto-quarantined: {f['flake_rate']:.1%} flake rate")
        print(f"Quarantined {len(new_flaky)} new flaky tests")
        return

    if args.unquarantine_recovered:
        # Check quarantined tests for stability
        history = detector.analyzer.load_history(days=30)
        for test_name in list(detector.quarantined):
            test_runs = [r for r in history if r["test_name"] == test_name]
            recent_passes = sum(1 for r in test_runs[-10:] if r["outcome"] == "passed")
            if recent_passes >= 8:  # 80% pass rate in last 10
                detector.unquarantine_test(test_name, "Recovered: 80% pass rate in last 10 runs")
        print("Checked for recovered tests")
        return

    report = detector.generate_flaky_report(output_format=args.format)

    if args.output:
        Path(args.output).write_text(report)
        print(f"Report written to {args.output}")
    else:
        print(report)


if __name__ == "__main__":
    main()
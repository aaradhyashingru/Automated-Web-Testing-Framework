"""Trend analysis for test results - flaky detection, performance trends, regression detection."""

from __future__ import annotations

import argparse
import json
import logging
import sqlite3
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from utilities.logger import Logger

logger = Logger.get_logger(__name__)


class TrendAnalyzer:
    """Analyze test trends from historical results."""

    def __init__(self, results_dir: Path = Path("reports"), db_path: Path = Path("trend_history.db")):
        self.results_dir = Path(results_dir)
        self.db_path = Path(db_path)
        self._init_db()

    def _init_db(self) -> None:
        """Initialize SQLite database for trend history."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS test_runs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    test_name TEXT NOT NULL,
                    outcome TEXT NOT NULL,
                    duration REAL,
                    timestamp TEXT NOT NULL,
                    worker_id TEXT,
                    run_id TEXT
                )
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_test_name_timestamp
                ON test_runs(test_name, timestamp)
            """)

    def load_history(self, days: int = 30) -> list[dict]:
        """Load test history from JUnit XML files and database."""
        cutoff = datetime.now() - timedelta(days=days)
        results = []

        # Load from JUnit XML files
        for xml_file in self.results_dir.glob("**/junit-*.xml"):
            results.extend(self._parse_junit(xml_file))

        # Also load from database
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute(
                "SELECT * FROM test_runs WHERE timestamp > ? ORDER BY timestamp",
                (cutoff.isoformat(),),
            )
            for row in cursor:
                results.append(dict(row))

        return results

    def _parse_junit(self, xml_file: Path) -> list[dict]:
        """Parse JUnit XML file."""
        import xml.etree.ElementTree as ET

        results = []
        try:
            tree = ET.parse(xml_file)
            root = tree.getroot()
            for testsuite in root.findall(".//testsuite"):
                for testcase in testsuite.findall("testcase"):
                    name = f"{testcase.get('classname', '')}.{testcase.get('name', '')}".strip(".")
                    outcome = "passed"
                    duration = float(testcase.get("time", 0))
                    if testcase.find("failure") is not None:
                        outcome = "failed"
                    elif testcase.find("error") is not None:
                        outcome = "error"
                    elif testcase.find("skipped") is not None:
                        outcome = "skipped"

                    results.append({
                        "test_name": name,
                        "outcome": outcome,
                        "duration": duration,
                        "timestamp": datetime.now().isoformat(),
                        "worker_id": testsuite.get("name", "unknown"),
                        "run_id": xml_file.stem,
                    })
        except Exception as e:
            logger.warning("Failed to parse %s: %s", xml_file, e)
        return results

    def record_result(
        self, test_name: str, outcome: str, duration: float, worker_id: str = "", run_id: str = ""
    ) -> None:
        """Record a test result to database."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "INSERT INTO test_runs (test_name, outcome, duration, timestamp, worker_id, run_id) VALUES (?, ?, ?, ?, ?, ?)",
                (test_name, outcome, duration, datetime.now().isoformat(), worker_id, run_id),
            )

    def analyze_flaky_tests(
        self, min_runs: int = 10, threshold: float = 0.3, days: int = 30
    ) -> list[dict]:
        """Identify flaky tests based on failure rate."""
        history = self.load_history(days)
        test_stats: dict[str, dict] = {}

        for run in history:
            name = run["test_name"]
            if name not in test_stats:
                test_stats[name] = {"total": 0, "failed": 0, "durations": []}
            test_stats[name]["total"] += 1
            if run["outcome"] in ("failed", "error"):
                test_stats[name]["failed"] += 1
            if run["duration"]:
                test_stats[name]["durations"].append(run["duration"])

        flaky = []
        for name, stats in test_stats.items():
            if stats["total"] >= min_runs:
                rate = stats["failed"] / stats["total"]
                if rate >= threshold:
                    flaky.append({
                        "name": name,
                        "total_runs": stats["total"],
                        "failures": stats["failed"],
                        "flake_rate": round(rate, 3),
                        "avg_duration": round(sum(stats["durations"]) / len(stats["durations"]), 2) if stats["durations"] else 0,
                    })

        return sorted(flaky, key=lambda x: x["flake_rate"], reverse=True)

    def analyze_performance_trends(
        self, metric: str = "duration", threshold_pct: float = 20, days: int = 30
    ) -> list[dict]:
        """Detect performance regressions."""
        history = self.load_history(days)
        test_stats: dict[str, list[float]] = {}

        for run in history:
            if run["outcome"] == "passed" and run["duration"]:
                name = run["test_name"]
                if name not in test_stats:
                    test_stats[name] = []
                test_stats[name].append(run["duration"])

        regressions = []
        for name, durations in test_stats.items():
            if len(durations) >= 5:
                # Compare recent (last 3) vs older (first N-3)
                recent = durations[-3:]
                older = durations[:-3]
                if older:
                    recent_avg = sum(recent) / len(recent)
                    older_avg = sum(older) / len(older)
                    change_pct = ((recent_avg - older_avg) / older_avg) * 100
                    if change_pct >= threshold_pct:
                        regressions.append({
                            "name": name,
                            "older_avg": round(older_avg, 2),
                            "recent_avg": round(recent_avg, 2),
                            "change_pct": round(change_pct, 1),
                            "trend": "slower" if change_pct > 0 else "faster",
                        })

        return sorted(regressions, key=lambda x: x["change_pct"], reverse=True)

    def detect_new_failures(self, baseline_date: str) -> list[dict]:
        """Detect tests that started failing after baseline date."""
        baseline = datetime.fromisoformat(baseline_date)
        history = self.load_history(days=90)

        before = {}
        after = {}

        for run in history:
            ts = datetime.fromisoformat(run["timestamp"])
            name = run["test_name"]
            if ts < baseline:
                before.setdefault(name, []).append(run["outcome"])
            else:
                after.setdefault(name, []).append(run["outcome"])

        new_failures = []
        for name, outcomes in after.items():
            if name not in before:
                continue
            before_fail = sum(1 for o in before[name] if o in ("failed", "error"))
            after_fail = sum(1 for o in outcomes if o in ("failed", "error"))
            if before_fail == 0 and after_fail > 0:
                new_failures.append({
                    "name": name,
                    "before_runs": len(before[name]),
                    "after_runs": len(outcomes),
                    "after_failures": after_fail,
                })

        return new_failures

    def generate_trend_report(
        self, days: int = 30, output_format: str = "markdown"
    ) -> str:
        """Generate comprehensive trend report."""
        flaky = self.analyze_flaky_tests(days=days)
        perf = self.analyze_performance_trends(days=days)
        history = self.load_history(days)

        total_tests = len(set(r["test_name"] for r in history))
        total_runs = len(history)
        pass_rate = sum(1 for r in history if r["outcome"] == "passed") / total_runs if total_runs else 0

        if output_format == "json":
            return json.dumps({
                "period_days": days,
                "total_tests": total_tests,
                "total_runs": total_runs,
                "pass_rate": round(pass_rate, 3),
                "flaky_tests": flaky,
                "performance_regressions": perf,
            }, indent=2)

        # Markdown format
        lines = [
            f"# Test Trend Report (Last {days} days)",
            "",
            f"**Period:** {datetime.now().strftime('%Y-%m-%d')} - {(datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d')}",
            f"**Total Tests:** {total_tests}",
            f"**Total Runs:** {total_runs}",
            f"**Pass Rate:** {pass_rate:.1%}",
            "",
            "## Flaky Tests",
            "",
        ]

        if flaky:
            lines.append("| Test | Runs | Failures | Flake Rate | Avg Duration |")
            lines.append("|------|------|----------|------------|--------------|")
            for f in flaky:
                lines.append(f"| {f['name']} | {f['total_runs']} | {f['failures']} | {f['flake_rate']:.1%} | {f['avg_duration']}s |")
        else:
            lines.append("No flaky tests detected.")

        lines.extend([
            "",
            "## Performance Regressions",
            "",
        ])

        if perf:
            lines.append("| Test | Older Avg | Recent Avg | Change | Trend |")
            lines.append("|------|-----------|------------|--------|-------|")
            for p in perf:
                lines.append(f"| {p['name']} | {p['older_avg']}s | {p['recent_avg']}s | {p['change_pct']:+.1f}% | {p['trend']} |")
        else:
            lines.append("No performance regressions detected.")

        return "\n".join(lines)


class FlakyTestDetector:
    """Detect and manage flaky tests."""

    def __init__(self, analyzer: TrendAnalyzer):
        self.analyzer = analyzer

    def calculate_flake_rate(self, test_name: str, window: int = 20) -> float:
        """Calculate flake rate for a specific test."""
        history = self.analyzer.load_history(days=30)
        test_runs = [r for r in history if r["test_name"] == test_name][-window:]
        if not test_runs:
            return 0.0
        failures = sum(1 for r in test_runs if r["outcome"] in ("failed", "error"))
        return failures / len(test_runs)

    def should_quarantine(self, test_name: str, threshold: float = 0.3, min_runs: int = 10) -> bool:
        """Check if test should be quarantined."""
        history = self.analyzer.load_history(days=30)
        test_runs = [r for r in history if r["test_name"] == test_name]
        if len(test_runs) < min_runs:
            return False
        return self.calculate_flake_rate(test_name) >= threshold

    def suggest_quarantine(self, threshold: float = 0.3, min_runs: int = 10) -> list[str]:
        """Get list of tests to quarantine."""
        flaky = self.analyzer.analyze_flaky_tests(min_runs=min_runs, threshold=threshold)
        return [f["name"] for f in flaky]


def main():
    parser = argparse.ArgumentParser(description="Trend analysis for test results")
    parser.add_argument("--days", type=int, default=30, help="Days of history to analyze")
    parser.add_argument("--output", help="Output file path")
    parser.add_argument("--format", choices=["markdown", "json"], default="markdown")
    parser.add_argument("--compare-baseline", action="store_true", help="Compare with baseline")
    parser.add_argument("--check-regressions", action="store_true", help="Check for regressions")
    parser.add_argument("--threshold", type=float, default=0.2, help="Regression threshold")

    args = parser.parse_args()

    analyzer = TrendAnalyzer()

    if args.check_regressions:
        regressions = analyzer.analyze_performance_trends(threshold_pct=args.threshold * 100, days=args.days)
        if regressions:
            print(f"Found {len(regressions)} regressions")
            for r in regressions:
                print(f"  {r['name']}: {r['change_pct']:+.1f}%")
            sys.exit(1)
        else:
            print("No regressions detected")
            sys.exit(0)

    if args.compare_baseline:
        # Would compare with main branch baseline
        print("Baseline comparison not implemented yet")
        sys.exit(0)

    report = analyzer.generate_trend_report(days=args.days, output_format=args.format)

    if args.output:
        Path(args.output).write_text(report)
        print(f"Report written to {args.output}")
    else:
        print(report)


if __name__ == "__main__":
    main()
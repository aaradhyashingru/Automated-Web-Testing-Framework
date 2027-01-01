"""Baseline management for accessibility and performance metrics.

Replaces hardcoded baselines with versioned JSON files.
Supports automatic baseline updates on improvement.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from utilities.settings import Settings


@dataclass
class BaselineComparison:
    """Result of comparing current metrics against baseline."""

    passed: bool
    improvements: list[str] = field(default_factory=list)
    regressions: list[str] = field(default_factory=list)
    auto_update: bool = False


class BaselineManager:
    """Manages baseline metrics for accessibility and performance testing.

    Baselines stored as JSON files in testdata/ directory.
    Supports comparison and automatic updates on improvement.
    """

    def __init__(
        self,
        settings: Settings | None = None,
        project_root: Path | None = None,
    ) -> None:
        if settings is None:
            from utilities.settings import get_settings
            settings = get_settings()
        self.settings = settings

        # Resolve project root: explicit arg > settings > module constant
        if project_root is not None:
            self.project_root = project_root
        elif hasattr(settings, "PROJECT_ROOT"):
            self.project_root = settings.PROJECT_ROOT
        else:
            from utilities.settings import PROJECT_ROOT as DEFAULT_PROJECT_ROOT
            self.project_root = DEFAULT_PROJECT_ROOT

        self.testdata_dir = self.project_root / "testdata"
        self.testdata_dir.mkdir(parents=True, exist_ok=True)

    def _baseline_path(self, name: str) -> Path:
        """Get path to baseline file."""
        return self.testdata_dir / f"{name}-baseline.json"

    def load_baseline(self, name: str) -> dict[str, Any]:
        """Load baseline from JSON file."""
        path = self._baseline_path(name)
        if not path.exists():
            return {}
        with path.open("r", encoding="utf-8") as f:
            data: dict[str, Any] = json.load(f)
        return data

    def save_baseline(self, name: str, data: dict[str, Any]) -> None:
        """Save baseline to JSON file with timestamp."""
        path = self._baseline_path(name)
        data["_meta"] = {
            "updated_at": datetime.utcnow().isoformat() + "Z",
            "version": 1,
        }
        with path.open("w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

    def compare_accessibility(
        self,
        current: dict[str, int],
        name: str = "accessibility",
    ) -> BaselineComparison:
        """Compare current accessibility violations against baseline.

        Args:
            current: Dict mapping page names to critical violation counts.
            name: Baseline name (default: "accessibility").

        Returns:
            BaselineComparison with pass/fail and improvement/regression lists.
        """
        baseline = self.load_baseline(name)
        improvements = []
        regressions = []

        for page, count in current.items():
            baseline_count = baseline.get(page, 0)
            if count < baseline_count:
                improvements.append(f"{page}: {baseline_count} -> {count} (-{baseline_count - count})")
            elif count > baseline_count:
                regressions.append(f"{page}: {baseline_count} -> {count} (+{count - baseline_count})")

        # Pass if no regressions
        passed = len(regressions) == 0
        # Auto-update if all pages improved or stayed same (no regressions)
        auto_update = passed and len(improvements) > 0

        return BaselineComparison(
            passed=passed,
            improvements=improvements,
            regressions=regressions,
            auto_update=auto_update,
        )

    def compare_performance(
        self,
        current: dict[str, Any],
        name: str = "performance",
        regression_threshold: float = 1.1,
    ) -> BaselineComparison:
        """Compare current performance metrics against baseline.

        Args:
            current: Nested dict of metrics (e.g., {"frontend_navigation": {"login": {"ttfb_ms": 1500}}}).
            name: Baseline name (default: "performance").
            regression_threshold: Multiplier for regression detection (1.1 = 10% slower).

        Returns:
            BaselineComparison with pass/fail and improvement/regression lists.
        """
        baseline = self.load_baseline(name)
        improvements = []
        regressions = []

        def _compare_dicts(current_dict: dict[str, Any], baseline_dict: dict[str, Any], prefix: str = "") -> None:
            for key, value in current_dict.items():
                current_prefix = f"{prefix}.{key}" if prefix else key
                baseline_value = baseline_dict.get(key)
                if isinstance(value, dict) and isinstance(baseline_value, dict):
                    # Recurse into nested dicts
                    _compare_dicts(value, baseline_value, current_prefix)
                elif isinstance(value, (int, float)) and isinstance(baseline_value, (int, float)):
                    if value < baseline_value:
                        improvements.append(f"{current_prefix}: {baseline_value:.1f} -> {value:.1f}")
                    elif value > baseline_value * regression_threshold:
                        regressions.append(
                            f"{current_prefix}: {baseline_value:.1f} -> {value:.1f} "
                            f"(>{regression_threshold:.0%} slower)"
                        )
                # Skip if types don't match or no baseline

        for test_name, metrics in current.items():
            baseline_metrics = baseline.get(test_name, {})
            if isinstance(metrics, dict) and isinstance(baseline_metrics, dict):
                _compare_dicts(metrics, baseline_metrics, test_name)

        passed = len(regressions) == 0
        auto_update = passed and len(improvements) > 0

        return BaselineComparison(
            passed=passed,
            improvements=improvements,
            regressions=regressions,
            auto_update=auto_update,
        )

    def update_if_improved(
        self,
        name: str,
        current: dict[str, Any],
        comparison: BaselineComparison,
    ) -> bool:
        """Update baseline file if comparison indicates improvement.

        Args:
            name: Baseline name.
            current: Current metrics dict.
            comparison: Result from compare_* method.

        Returns:
            True if baseline was updated.
        """
        if comparison.auto_update:
            self.save_baseline(name, current)
            return True
        return False


def create_default_baselines(project_root: Path | None = None) -> None:
    """Create default baseline files if they don't exist."""
    from utilities.settings import get_settings

    settings = get_settings()
    manager = BaselineManager(settings, project_root=project_root)

    # Accessibility baseline
    a11y_path = manager._baseline_path("accessibility")
    if not a11y_path.exists():
        a11y_baseline = {
            "login": 0,
            "dashboard": 1,
            "pim": 1,
            "admin": 1,
            "_meta": {"created_at": datetime.utcnow().isoformat() + "Z", "version": 1},
        }
        manager.save_baseline("accessibility", a11y_baseline)

    # Performance baseline
    perf_path = manager._baseline_path("performance")
    if not perf_path.exists():
        perf_baseline = {
            "frontend_navigation": {
                "login": {"ttfb_ms": 2000, "dom_content_loaded_ms": 3000, "load_ms": 3000},
                "dashboard": {"ttfb_ms": 2000, "dom_content_loaded_ms": 3000, "load_ms": 3000},
            },
            "api_latency": {
                "pim_employees": {"median_s": 3.0, "p95_s": 5.0},
                "admin_users": {"median_s": 3.0, "p95_s": 5.0},
                "dashboard_time_at_work": {"median_s": 2.0, "p95_s": 4.0},
            },
            "_meta": {"created_at": datetime.utcnow().isoformat() + "Z", "version": 1},
        }
        manager.save_baseline("performance", perf_baseline)

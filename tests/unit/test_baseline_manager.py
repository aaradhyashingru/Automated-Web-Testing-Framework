"""Unit tests for BaselineManager."""

from __future__ import annotations

from pathlib import Path

import pytest

from utilities.baseline_manager import BaselineComparison, BaselineManager, create_default_baselines
from utilities.settings import ArtifactPolicy, Settings


class TestBaselineManager:
    """Tests for BaselineManager."""

    @pytest.fixture
    def temp_settings(self, tmp_path: Path) -> Settings:
        """Create temporary settings with testdata dir."""
        # Monkeypatch PROJECT_ROOT for the test
        import utilities.settings as settings_module
        original_root = settings_module.PROJECT_ROOT
        settings_module.PROJECT_ROOT = tmp_path
        try:
            return Settings(
                base_url="https://example.com/",
                default_user="test",
                default_password="test",
                artifact_policy=ArtifactPolicy(),
            )
        finally:
            settings_module.PROJECT_ROOT = original_root

    @pytest.fixture
    def manager(self, temp_settings: Settings) -> BaselineManager:
        """Create BaselineManager with temp settings."""
        return BaselineManager(temp_settings)

    def test_load_missing_baseline_returns_empty(self, manager: BaselineManager) -> None:
        """Loading non-existent baseline returns empty dict."""
        result = manager.load_baseline("nonexistent")
        assert result == {}

    def test_save_and_load_baseline(self, manager: BaselineManager) -> None:
        """Save and load baseline round-trip."""
        data = {"page1": 5, "page2": 10}
        manager.save_baseline("test", data)

        loaded = manager.load_baseline("test")
        assert loaded["page1"] == 5
        assert loaded["page2"] == 10
        assert "_meta" in loaded
        assert "updated_at" in loaded["_meta"]

    def test_compare_accessibility_improvement(self, manager: BaselineManager) -> None:
        """Compare accessibility with improvements."""
        # Save baseline
        baseline = {"login": 5, "dashboard": 3}
        manager.save_baseline("accessibility", baseline)

        # Current is better
        current = {"login": 2, "dashboard": 1}
        result = manager.compare_accessibility(current)

        assert result.passed is True
        assert len(result.improvements) == 2
        assert result.auto_update is True
        assert len(result.regressions) == 0

    def test_compare_accessibility_regression(self, manager: BaselineManager) -> None:
        """Compare accessibility with regression."""
        baseline = {"login": 1, "dashboard": 0}
        manager.save_baseline("accessibility", baseline)

        current = {"login": 3, "dashboard": 1}
        result = manager.compare_accessibility(current)

        assert result.passed is False
        assert len(result.regressions) == 2
        assert result.auto_update is False

    def test_compare_accessibility_mixed(self, manager: BaselineManager) -> None:
        """Compare accessibility with mixed results."""
        baseline = {"login": 2, "dashboard": 2}
        manager.save_baseline("accessibility", baseline)

        current = {"login": 1, "dashboard": 3}  # login improved, dashboard regressed
        result = manager.compare_accessibility(current)

        assert result.passed is False
        assert len(result.improvements) == 1
        assert len(result.regressions) == 1
        assert result.auto_update is False

    def test_compare_accessibility_new_page(self, manager: BaselineManager) -> None:
        """Compare accessibility with new page not in baseline."""
        baseline = {"login": 1}
        manager.save_baseline("accessibility", baseline)

        current = {"login": 1, "new_page": 0}
        result = manager.compare_accessibility(current)

        assert result.passed is True  # 0 violations is not a regression
        assert len(result.improvements) == 0
        assert len(result.regressions) == 0

    def test_compare_performance_improvement(self, manager: BaselineManager) -> None:
        """Compare performance with improvements."""
        baseline = {
            "frontend_navigation": {"login": {"ttfb_ms": 2000, "load_ms": 3000}},
            "api_latency": {"pim_employees": {"median_s": 3.0}},
        }
        manager.save_baseline("performance", baseline)

        current = {
            "frontend_navigation": {"login": {"ttfb_ms": 1500, "load_ms": 2500}},
            "api_latency": {"pim_employees": {"median_s": 2.0}},
        }
        result = manager.compare_performance(current)

        assert result.passed is True
        assert len(result.improvements) >= 2
        assert result.auto_update is True
        assert len(result.regressions) == 0

    def test_compare_performance_regression(self, manager: BaselineManager) -> None:
        """Compare performance with regression."""
        baseline = {"frontend_navigation": {"login": {"ttfb_ms": 1000}}}
        manager.save_baseline("performance", baseline)

        current = {"frontend_navigation": {"login": {"ttfb_ms": 1200}}}  # 20% slower
        result = manager.compare_performance(current, regression_threshold=1.1)

        assert result.passed is False
        assert len(result.regressions) == 1
        assert result.auto_update is False

    def test_compare_performance_within_threshold(self, manager: BaselineManager) -> None:
        """Performance within threshold passes."""
        baseline = {"frontend_navigation": {"login": {"ttfb_ms": 1000}}}
        manager.save_baseline("performance", baseline)

        current = {"frontend_navigation": {"login": {"ttfb_ms": 1050}}}  # 5% slower, within 10%
        result = manager.compare_performance(current, regression_threshold=1.1)

        assert result.passed is True
        assert len(result.regressions) == 0

    def test_update_if_improved(self, manager: BaselineManager) -> None:
        """update_if_improved saves baseline when auto_update=True."""
        baseline = {"login": 5}
        manager.save_baseline("test", baseline)

        current = {"login": 3}
        comparison = BaselineComparison(passed=True, improvements=["login: 5 -> 3"], auto_update=True)

        updated = manager.update_if_improved("test", current, comparison)

        assert updated is True
        loaded = manager.load_baseline("test")
        assert loaded["login"] == 3

    def test_update_if_not_improved(self, manager: BaselineManager) -> None:
        """update_if_improved does not save when auto_update=False."""
        baseline = {"login": 3}
        manager.save_baseline("test", baseline)

        current = {"login": 5}  # Regression
        comparison = BaselineComparison(passed=False, regressions=["login: 3 -> 5"], auto_update=False)

        updated = manager.update_if_improved("test", current, comparison)

        assert updated is False
        loaded = manager.load_baseline("test")
        assert loaded["login"] == 3  # Unchanged


class TestCreateDefaultBaselines:
    """Tests for create_default_baselines function."""

    def test_creates_accessibility_baseline(self, tmp_path: Path) -> None:
        """Creates accessibility baseline with expected pages."""
        import utilities.settings as settings_module

        original_root = settings_module.PROJECT_ROOT
        settings_module.PROJECT_ROOT = tmp_path
        try:
            create_default_baselines()

            # Check file exists
            baseline_file = tmp_path / "testdata" / "accessibility-baseline.json"
            assert baseline_file.exists()

            # Check content
            import json
            with baseline_file.open() as f:
                data = json.load(f)
            assert "login" in data
            assert "dashboard" in data
            assert "_meta" in data
        finally:
            settings_module.PROJECT_ROOT = original_root

    def test_creates_performance_baseline(self, tmp_path: Path) -> None:
        """Creates performance baseline with expected structure."""
        import utilities.settings as settings_module

        original_root = settings_module.PROJECT_ROOT
        settings_module.PROJECT_ROOT = tmp_path
        try:
            create_default_baselines()

            baseline_file = tmp_path / "testdata" / "performance-baseline.json"
            assert baseline_file.exists()

            import json
            with baseline_file.open() as f:
                data = json.load(f)
            assert "frontend_navigation" in data
            assert "api_latency" in data
            assert "_meta" in data
        finally:
            settings_module.PROJECT_ROOT = original_root

    def test_idempotent(self, tmp_path: Path) -> None:
        """Running twice doesn't overwrite existing baselines."""
        import utilities.settings as settings_module

        original_root = settings_module.PROJECT_ROOT
        settings_module.PROJECT_ROOT = tmp_path
        try:
            create_default_baselines()

            # Modify the file
            baseline_file = tmp_path / "testdata" / "accessibility-baseline.json"
            import json
            with baseline_file.open() as f:
                data = json.load(f)
            data["login"] = 999
            with baseline_file.open("w") as f:
                json.dump(data, f)

            # Run again
            create_default_baselines()

            # Should not overwrite
            with baseline_file.open() as f:
                data = json.load(f)
            assert data["login"] == 999
        finally:
            settings_module.PROJECT_ROOT = original_root

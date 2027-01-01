"""Reusable framework utilities (configuration, drivers, waits, API, reporting)."""

from utilities.baseline_manager import BaselineComparison, BaselineManager
from utilities.cleanup import CleanupError, assert_cleanup, verify_cleanup
from utilities.health_check import HealthCheckError, check_target_health, pytest_sessionstart_health_check
from utilities.visual_diff import VisualDiff, VisualDiffResult

__all__ = [
    "BaselineComparison",
    "BaselineManager",
    "CleanupError",
    "HealthCheckError",
    "VisualDiff",
    "VisualDiffResult",
    "assert_cleanup",
    "check_target_health",
    "pytest_sessionstart_health_check",
    "verify_cleanup",
]

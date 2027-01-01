"""Assertive cleanup verification utilities.

Provides context managers and helpers that *raise* on cleanup failure
instead of silently attaching warnings to Allure.
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Generator
from contextlib import contextmanager

import allure

logger = logging.getLogger("qa.CleanupVerifier")


class CleanupError(RuntimeError):
    """Raised when cleanup verification fails."""
    pass


@contextmanager
def verify_cleanup(
    cleanup_fn: Callable[[], bool | None],
    identifier: str,
    *,
    description: str = "",
    attach_on_failure: bool = True,
) -> Generator[None, None, None]:
    """Context manager that verifies cleanup succeeds.

    Args:
        cleanup_fn: Callable that performs cleanup (e.g., ``pim_page.delete_employee_by_id``).
        identifier: Unique identifier for the resource being cleaned up (e.g., employee_id).
        description: Human-readable description for logs/Allure.
        attach_on_failure: If True, attach failure details to Allure before raising.

    Raises:
        CleanupError: If cleanup_fn raises or returns falsy.
    """
    try:
        yield
    finally:
        try:
            result = cleanup_fn()
            if result is False:
                raise CleanupError(f"Cleanup returned False for {identifier}")
            logger.info("Cleanup verified for %s", identifier)
        except Exception as exc:
            msg = f"Cleanup FAILED for {identifier}: {exc}"
            logger.error(msg)
            if attach_on_failure:
                allure.attach(
                    f"{description}\n\n{msg}",
                    name=f"cleanup_failure_{identifier}",
                    attachment_type=allure.attachment_type.TEXT,
                )
            raise CleanupError(msg) from exc


def assert_cleanup(cleanup_fn: Callable[[], bool], identifier: str, description: str = "") -> None:
    """Assert that a cleanup operation succeeds.

    Args:
        cleanup_fn: Callable that returns True on success, False on failure.
        identifier: Unique identifier for the resource.
        description: Human-readable description.

    Raises:
        CleanupError: If cleanup_fn returns False or raises.
    """
    try:
        result = cleanup_fn()
        if result is not True:
            raise CleanupError(f"Cleanup returned {result!r} (expected True) for {identifier}")
    except Exception as exc:
        raise CleanupError(f"Cleanup raised for {identifier}: {exc}") from exc
    """Assert that a cleanup operation succeeds.

    Args:
        cleanup_fn: Callable that returns True on success, False on failure.
        identifier: Unique identifier for the resource.
        description: Human-readable description.

    Raises:
        CleanupError: If cleanup_fn returns False or raises.
    """
    try:
        result = cleanup_fn()
        if result is not True:
            raise CleanupError(f"Cleanup returned {result!r} (expected True) for {identifier}")
    except Exception as exc:
        raise CleanupError(f"Cleanup raised for {identifier}: {exc}") from exc

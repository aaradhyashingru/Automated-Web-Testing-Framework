"""Pre-flight health check for target application."""

from __future__ import annotations

import logging
import time
from typing import Any
from urllib.parse import urljoin

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from utilities.settings import Settings

logger = logging.getLogger("qa.HealthCheck")


class HealthCheckError(RuntimeError):
    """Raised when health check fails after all retries."""
    pass


def check_target_health(
    settings: Settings,
    timeout: int | None = None,
    retries: int | None = None,
    backoff_factor: float = 0.5,
) -> dict[str, Any]:
    """Verify the target application is reachable and responsive.

    Args:
        settings: Framework settings containing BASE_URL.
        timeout: Request timeout in seconds (default: settings.api_timeout).
        retries: Number of retry attempts (default: HEALTH_CHECK_RETRIES env or 3).
        backoff_factor: Exponential backoff factor between retries.

    Returns:
        Dict with status, response_time_ms, and any metadata.

    Raises:
        HealthCheckError: If target is unreachable after all retries.
    """
    import os

    # Resolve config
    if timeout is None:
        timeout = settings.api_timeout
    if retries is None:
        retries = int(os.environ.get("HEALTH_CHECK_RETRIES", "3"))

    base_url = settings.base_url.rstrip("/")
    login_path = "/web/index.php/auth/login"
    check_url = urljoin(base_url, login_path)

    logger.info("Health check: %s (retries=%d, timeout=%ds)", check_url, retries, timeout)

    session = requests.Session()
    retry_strategy = Retry(
        total=retries,
        connect=retries,
        read=retries,
        backoff_factor=backoff_factor,
        status_forcelist=(500, 502, 503, 504),
        allowed_methods=frozenset({"GET", "HEAD"}),
        raise_on_status=False,
    )
    adapter = HTTPAdapter(max_retries=retry_strategy)
    session.mount("https://", adapter)
    if settings.allow_insecure_http:
        session.mount("http://", adapter)

    last_error: Exception | None = None
    start_time = time.perf_counter()

    for attempt in range(1, retries + 1):
        try:
            resp = session.get(check_url, timeout=timeout, allow_redirects=True)
            elapsed_ms = (time.perf_counter() - start_time) * 1000

            if resp.status_code == 200:
                logger.info("Health check PASSED: %s responded in %.0fms", check_url, elapsed_ms)
                return {
                    "status": "healthy",
                    "url": check_url,
                    "response_time_ms": round(elapsed_ms, 1),
                    "status_code": resp.status_code,
                    "attempt": attempt,
                }

            # Non-200 but got response
            last_error = RuntimeError(f"HTTP {resp.status_code}")
            logger.warning("Health check attempt %d/%d: HTTP %d", attempt, retries, resp.status_code)

        except requests.exceptions.Timeout as exc:
            last_error = exc
            logger.warning("Health check attempt %d/%d: timeout after %ds", attempt, retries, timeout)
        except requests.exceptions.ConnectionError as exc:
            last_error = exc
            logger.warning("Health check attempt %d/%d: connection error: %s", attempt, retries, exc)
        except requests.exceptions.RequestException as exc:
            last_error = exc
            logger.warning("Health check attempt %d/%d: request error: %s", attempt, retries, exc)

        if attempt < retries:
            time.sleep(backoff_factor * (2 ** (attempt - 1)))

    elapsed_ms = (time.perf_counter() - start_time) * 1000
    msg = f"Health check FAILED after {retries} attempts ({elapsed_ms:.0f}ms): {check_url}"
    logger.error(msg)
    raise HealthCheckError(msg) from last_error


def pytest_sessionstart_health_check(config: object) -> None:
    """Pytest hook to run health check at session start.

    Add to conftest.py: pytest_sessionstart = pytest_sessionstart_health_check
    """
    from utilities.settings import ConfigurationError, get_settings

    try:
        active = get_settings()
    except ConfigurationError:
        logger.warning("Settings not available; skipping health check")
        return

    try:
        check_target_health(active)
    except HealthCheckError as exc:
        # In CI, fail fast. Locally, warn but continue.
        import os
        if os.environ.get("CI"):
            raise
        logger.warning("Health check failed (continuing locally): %s", exc)

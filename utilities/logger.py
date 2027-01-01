"""Central logging configuration with secret redaction and log retention."""

from __future__ import annotations

import logging
import os
import re
import sys
import threading
import time
from datetime import datetime
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from utilities.settings import ArtifactPolicy

LOGGER_NAMESPACE = "qa"
_DEFAULT_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
_MASK = "********"
_configured = False
_secrets_lock = threading.Lock()
_registered_secrets: set[str] = set()
_KV_SECRET_RE = re.compile(
    r"(?i)\b(password|passwd|pwd|secret|token|_token|api[_-]?key|authorization)\s*([:=])\s*(['\"]?)[^\s,'\"&;}\]]+\3"
)


def register_secret(value: str | None) -> None:
    """Register a secret value to be scrubbed from all framework logs."""
    if not value or len(value) < 4:
        return
    with _secrets_lock:
        _registered_secrets.add(value)


def clear_registered_secrets() -> None:
    """Clear registered secrets (used by unit tests)."""
    with _secrets_lock:
        _registered_secrets.clear()


def redact_secrets(text: str) -> str:
    """Replace registered secret values and common secret key-value patterns."""
    if not text:
        return text
    result = text
    with _secrets_lock:
        secrets = sorted(_registered_secrets, key=len, reverse=True)
    for secret in secrets:
        if secret in result:
            result = result.replace(secret, _MASK)
    return _KV_SECRET_RE.sub(lambda m: f"{m.group(1)}{m.group(2)}{m.group(3)}{_MASK}{m.group(3)}", result)


class SecretRedactingFilter(logging.Filter):
    """Scrub registered secrets and sensitive key=value pairs from log records."""

    def filter(self, record: logging.LogRecord) -> bool:
        try:
            rendered = record.getMessage()
        except Exception:
            rendered = str(record.msg)
        scrubbed = redact_secrets(rendered)
        if scrubbed != rendered:
            record.msg = scrubbed
            record.args = ()
        return True


def prune_old_artifacts(directory: Path, pattern: str = "*", max_age_days: int = 14) -> int:
    """Delete files matching ``pattern`` older than ``max_age_days`` days."""
    if max_age_days <= 0 or not directory.exists():
        return 0
    cutoff = time.time() - (max_age_days * 86400)
    removed = 0
    for path in directory.glob(pattern):
        if path.is_file() and path.stat().st_mtime < cutoff:
            try:
                path.unlink()
                removed += 1
            except OSError:
                continue
    return removed


def _resolve_log_dir() -> Path:
    project_root = Path(__file__).resolve().parent.parent
    log_dir = Path(os.environ.get("LOG_DIR", project_root / "logs"))
    log_dir.mkdir(parents=True, exist_ok=True)
    return log_dir


def configure_logging(
    level: str | int = "INFO",
    log_dir: Path | None = None,
    artifact_policy: ArtifactPolicy | None = None,
) -> None:
    """Configure the framework logger once per process (and per xdist worker).

    If ``artifact_policy`` is not provided, loads from global settings.
    """
    # Lazy import to avoid circular dependency
    from utilities.settings import get_settings as _get_settings

    global _configured
    if _configured:
        return

    if artifact_policy is None:
        artifact_policy = _get_settings().artifact_policy

    resolved_level = getattr(logging, str(level).upper(), logging.INFO)
    if isinstance(level, int):
        resolved_level = level

    directory = Path(log_dir) if log_dir is not None else _resolve_log_dir()
    directory.mkdir(parents=True, exist_ok=True)
    prune_old_artifacts(directory, artifact_policy.log_pattern, artifact_policy.retention_days)

    worker = os.environ.get("PYTEST_XDIST_WORKER")
    suffix = f"_{worker}" if worker else ""
    log_file = directory / datetime.now().strftime(f"automation_%Y_%m_%d_%H_%M_%S{suffix}.log")

    root = logging.getLogger(LOGGER_NAMESPACE)
    root.setLevel(resolved_level)
    root.propagate = False
    redactor = SecretRedactingFilter()

    if not root.handlers:
        formatter = logging.Formatter(_DEFAULT_FORMAT)
        file_handler = RotatingFileHandler(log_file, maxBytes=5 * 1024 * 1024, backupCount=5, encoding="utf-8")
        file_handler.setFormatter(formatter)
        file_handler.setLevel(resolved_level)
        file_handler.addFilter(redactor)
        root.addHandler(file_handler)

        console = logging.StreamHandler(sys.stdout)
        console.setFormatter(formatter)
        console.setLevel(resolved_level)
        console.addFilter(redactor)
        root.addHandler(console)

    for noisy in ("selenium", "urllib3", "webdriver_manager", "requests"):
        logging.getLogger(noisy).setLevel(logging.WARNING)

    _configured = True


class Logger:
    """Factory for namespaced loggers (``qa.<Class>``)."""

    @staticmethod
    def get_logger(name: str = "QA_Logger") -> logging.Logger:
        configure_logging()
        return logging.getLogger(f"{LOGGER_NAMESPACE}.{name}")

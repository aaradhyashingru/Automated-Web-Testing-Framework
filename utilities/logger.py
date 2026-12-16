"""Central logging configuration for the framework and test suite."""

from __future__ import annotations

import logging
import os
import sys
from datetime import datetime
from logging.handlers import RotatingFileHandler
from pathlib import Path

from utilities.settings import PROJECT_ROOT

LOGGER_NAMESPACE = "qa"
_DEFAULT_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
_configured = False


def _resolve_log_dir() -> Path:
    log_dir = Path(os.environ.get("LOG_DIR", PROJECT_ROOT / "logs"))
    log_dir.mkdir(parents=True, exist_ok=True)
    return log_dir


def configure_logging(level: str | int = "INFO", log_dir: Path | None = None) -> None:
    """Configure the framework logger once per process (and per xdist worker)."""
    global _configured
    if _configured:
        return

    resolved_level = getattr(logging, str(level).upper(), logging.INFO)
    if isinstance(level, int):
        resolved_level = level

    directory = Path(log_dir) if log_dir is not None else _resolve_log_dir()
    directory.mkdir(parents=True, exist_ok=True)

    worker = os.environ.get("PYTEST_XDIST_WORKER")
    suffix = f"_{worker}" if worker else ""
    log_file = directory / datetime.now().strftime(f"automation_%Y_%m_%d_%H_%M_%S{suffix}.log")

    root = logging.getLogger(LOGGER_NAMESPACE)
    root.setLevel(resolved_level)
    root.propagate = False

    if not root.handlers:
        formatter = logging.Formatter(_DEFAULT_FORMAT)
        file_handler = RotatingFileHandler(log_file, maxBytes=5 * 1024 * 1024, backupCount=5, encoding="utf-8")
        file_handler.setFormatter(formatter)
        file_handler.setLevel(resolved_level)
        root.addHandler(file_handler)

        console = logging.StreamHandler(sys.stdout)
        console.setFormatter(formatter)
        console.setLevel(resolved_level)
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

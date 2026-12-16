"""Typed, validated application settings.

This module is the single source of configuration truth for the framework. All
configuration is merged in a deterministic order:

1. ``testdata/config.json`` (committed defaults)
2. ``testdata/config.local.json`` (developer overrides, gitignored)
3. Environment variables / ``.env`` (``BASE_URL``, ``BROWSER``, ``HEADLESS`` ...)
4. Explicit keyword overrides (pytest CLI options)

Nothing else in the framework should parse configuration files directly.
"""

from __future__ import annotations

import json
import os
from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
TESTDATA_DIR = PROJECT_ROOT / "testdata"
SUPPORTED_BROWSERS = ("chrome", "edge", "firefox")
DEFAULT_BASE_URL = "https://opensource-demo.orangehrmlive.com/"


class ConfigurationError(ValueError):
    """Raised when configuration is missing or invalid."""


def _as_bool(value: Any, default: bool = False) -> bool:
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in {"1", "true", "yes", "on"}


def _as_positive_int(value: Any, name: str) -> int:
    try:
        parsed = int(value)
    except (TypeError, ValueError) as exc:
        raise ConfigurationError(f"{name} must be an integer, got {value!r}") from exc
    if parsed <= 0:
        raise ConfigurationError(f"{name} must be greater than zero, got {parsed}")
    return parsed


def _load_json(path: Path) -> dict[str, Any]:
    try:
        with path.open("r", encoding="utf-8") as handle:
            data = json.load(handle)
    except FileNotFoundError as exc:
        raise ConfigurationError(f"Configuration file not found at: {path}") from exc
    except json.JSONDecodeError as exc:
        raise ConfigurationError(f"Error parsing {path.name}. Ensure it is valid JSON.") from exc
    if not isinstance(data, dict):
        raise ConfigurationError(f"{path.name} must contain a JSON object")
    return data


@dataclass(frozen=True)
class Settings:
    """Immutable, validated runtime configuration."""

    base_url: str = DEFAULT_BASE_URL
    browser: str = "chrome"
    headless: bool = False
    implicit_wait: int = 0
    explicit_wait: int = 15
    page_load_timeout: int = 45
    api_timeout: int = 20
    grid_url: str | None = None
    default_user: str = ""
    default_password: str = field(default="", repr=False)
    invalid_user: str = "invalid_user"
    invalid_password: str = field(default="invalid_pass", repr=False)
    run_destructive: bool = False
    artifacts_dir: Path = field(default_factory=lambda: PROJECT_ROOT / "reports")
    screenshots_dir: Path = field(default_factory=lambda: PROJECT_ROOT / "screenshots")
    logs_dir: Path = field(default_factory=lambda: PROJECT_ROOT / "logs")

    def __post_init__(self) -> None:
        if self.browser not in SUPPORTED_BROWSERS:
            raise ConfigurationError(f"Browser '{self.browser}' is not supported. Use {', '.join(SUPPORTED_BROWSERS)}.")
        if not self.base_url.startswith(("http://", "https://")):
            raise ConfigurationError(f"base_url must start with http(s)://, got {self.base_url!r}")
        for name in ("explicit_wait", "page_load_timeout", "api_timeout"):
            if getattr(self, name) <= 0:
                raise ConfigurationError(f"{name} must be greater than zero")
        if self.implicit_wait != 0:
            raise ConfigurationError(
                "implicit_wait must be 0: the framework uses explicit waits only to avoid "
                "flaky double-wait behaviour. Set 'implicit_wait': 0 in config.json."
            )
        if self.grid_url is not None and not self.grid_url.startswith(("http://", "https://")):
            raise ConfigurationError("grid_url must be an http(s) URL when provided")

    @property
    def allure_results_dir(self) -> Path:
        return self.artifacts_dir / "allure-results"

    def as_dict(self) -> dict[str, Any]:
        """Legacy dictionary view used by older callers and tests."""
        return {
            "base_url": self.base_url,
            "browser": self.browser,
            "headless": self.headless,
            "implicit_wait": self.implicit_wait,
            "explicit_wait": self.explicit_wait,
            "page_load_timeout": self.page_load_timeout,
            "api_timeout": self.api_timeout,
            "grid_url": self.grid_url,
            "default_user": self.default_user,
            "default_password": self.default_password,
            "invalid_username": self.invalid_user,
            "invalid_password": self.invalid_password,
            "run_destructive": self.run_destructive,
        }

    @classmethod
    def load(
        cls,
        project_root: Path | str | None = None,
        overrides: Mapping[str, Any] | None = None,
    ) -> Settings:
        """Build settings from files, environment and explicit overrides."""
        root = Path(project_root) if project_root is not None else PROJECT_ROOT
        load_dotenv(root / ".env", override=False)

        config = _load_json(root / "testdata" / "config.json")
        local_config_path = root / "testdata" / "config.local.json"
        if local_config_path.exists():
            config.update(_load_json(local_config_path))

        def env(name: str) -> str | None:
            raw = os.environ.get(name)
            return raw if raw is not None and raw.strip() != "" else None

        if env("BASE_URL"):
            config["base_url"] = env("BASE_URL")
        if env("BROWSER"):
            config["browser"] = env("BROWSER")
        if env("GRID_URL"):
            config["grid_url"] = env("GRID_URL")
        if env("TEST_USERNAME"):
            config["default_user"] = env("TEST_USERNAME")
        if env("TEST_PASSWORD"):
            config["default_password"] = env("TEST_PASSWORD")
        if env("INVALID_USERNAME"):
            config["invalid_user"] = env("INVALID_USERNAME")
        if env("INVALID_PASSWORD"):
            config["invalid_password"] = env("INVALID_PASSWORD")
        if env("HEADLESS") is not None:
            config["headless"] = _as_bool(env("HEADLESS"))
        if env("RUN_DESTRUCTIVE") is not None:
            config["run_destructive"] = _as_bool(env("RUN_DESTRUCTIVE"))
        for key, name in (
            ("explicit_wait", "EXPLICIT_WAIT"),
            ("page_load_timeout", "PAGE_LOAD_TIMEOUT"),
            ("api_timeout", "API_TIMEOUT"),
        ):
            if env(name) is not None:
                config[key] = _as_positive_int(env(name), name)

        if "CI" in os.environ and "headless" not in (overrides or {}):
            config["headless"] = True

        if overrides:
            config.update({key: value for key, value in overrides.items() if value is not None})

        user = str(config.get("default_user") or "").strip()
        password = str(config.get("default_password") or "")
        if not user or not password:
            raise ConfigurationError(
                "Missing TEST_USERNAME or TEST_PASSWORD. Copy .env.example to .env and set your credentials."
            )

        fields: dict[str, Any] = {
            key: config[key]
            for key in (
                "base_url",
                "browser",
                "headless",
                "implicit_wait",
                "explicit_wait",
                "page_load_timeout",
                "api_timeout",
                "grid_url",
                "invalid_user",
                "invalid_password",
                "run_destructive",
            )
            if key in config
        }
        fields["base_url"] = str(config.get("base_url", DEFAULT_BASE_URL))
        fields["browser"] = str(config.get("browser", "chrome")).strip().lower()
        fields["headless"] = _as_bool(config.get("headless", False))
        fields["implicit_wait"] = int(config.get("implicit_wait", 0) or 0)
        fields["explicit_wait"] = _as_positive_int(config.get("explicit_wait", 15), "explicit_wait")
        fields["page_load_timeout"] = _as_positive_int(config.get("page_load_timeout", 45), "page_load_timeout")
        fields["api_timeout"] = _as_positive_int(config.get("api_timeout", 20), "api_timeout")
        if fields.get("grid_url") == "":
            fields["grid_url"] = None
        fields["run_destructive"] = _as_bool(config.get("run_destructive", False))
        fields["default_user"] = user
        fields["default_password"] = password

        return cls(**fields)

    def with_overrides(self, **overrides: Any) -> Settings:
        clean = {key: value for key, value in overrides.items() if value is not None}
        return replace(self, **clean)


_settings: Settings | None = None


def configure_settings(settings: Settings) -> None:
    """Install the process-wide settings instance (called once by conftest)."""
    global _settings
    _settings = settings


def get_settings() -> Settings:
    """Return the active settings, loading from disk/env on first use."""
    global _settings
    if _settings is None:
        _settings = Settings.load()
    return _settings


def reset_settings() -> None:
    """Clear the cached settings (used by unit tests)."""
    global _settings
    _settings = None

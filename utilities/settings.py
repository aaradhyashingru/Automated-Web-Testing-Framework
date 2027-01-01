"""Typed, validated application settings.

Configuration merge order (later wins):
1. ``testdata/config.json`` (committed defaults)
2. ``testdata/config.local.json`` (developer overrides, gitignored)
3. Environment variables / ``.env`` (``BASE_URL``, ``BROWSER``, ``HEADLESS`` ...)
4. Explicit keyword overrides (pytest CLI options)
"""

from __future__ import annotations

import json
import os
from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

from utilities.logger import clear_registered_secrets, register_secret

PROJECT_ROOT = Path(__file__).resolve().parent.parent
TESTDATA_DIR = PROJECT_ROOT / "testdata"
SUPPORTED_BROWSERS = ("chrome", "edge", "firefox")
DEFAULT_BASE_URL = "https://opensource-demo.orangehrmlive.com/"


@dataclass(frozen=True)
class ArtifactPolicy:
    """Unified retention and cleanup policy for all framework artifacts.

    Replaces separate `artifact_retention_days` in Settings and `retention_days` in logger.
    """
    retention_days: int = 14
    max_size_mb: int = 100
    screenshot_pattern: str = "*.png"
    log_pattern: str = "automation_*.log"
    allure_pattern: str = "*"

    def __post_init__(self) -> None:
        if self.retention_days <= 0:
            raise ConfigurationError("artifact_policy.retention_days must be greater than zero")
        if self.max_size_mb <= 0:
            raise ConfigurationError("artifact_policy.max_size_mb must be greater than zero")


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
    allow_insecure_http: bool = False
    attach_page_source: bool = True
    container_no_sandbox: bool = False
    artifact_policy: ArtifactPolicy = field(default_factory=ArtifactPolicy)
    artifacts_dir: Path = field(default_factory=lambda: PROJECT_ROOT / "reports")
    screenshots_dir: Path = field(default_factory=lambda: PROJECT_ROOT / "screenshots")
    logs_dir: Path = field(default_factory=lambda: PROJECT_ROOT / "logs")

    def __post_init__(self) -> None:
        if self.browser not in SUPPORTED_BROWSERS:
            raise ConfigurationError(f"Browser '{self.browser}' is not supported. Use {', '.join(SUPPORTED_BROWSERS)}.")
        self._validate_url(self.base_url, "base_url")
        for name in ("explicit_wait", "page_load_timeout", "api_timeout"):
            if getattr(self, name) <= 0:
                raise ConfigurationError(f"{name} must be greater than zero")
        # artifact_policy validates itself in its own __post_init__
        if self.implicit_wait != 0:
            raise ConfigurationError(
                "implicit_wait must be 0: the framework uses explicit waits only to avoid "
                "flaky double-wait behaviour. Set 'implicit_wait': 0 in config.json."
            )
        if self.grid_url is not None:
            self._validate_url(self.grid_url, "grid_url")

    def _validate_url(self, url: str, name: str) -> None:
        if not url.startswith(("http://", "https://")):
            raise ConfigurationError(f"{name} must start with http(s)://, got {url!r}")
        if url.startswith("http://") and not self.allow_insecure_http:
            raise ConfigurationError(
                f"{name} uses insecure http:// ({url!r}). Use https:// or set ALLOW_INSECURE_HTTP=1 for local dev."
            )

    @property
    def allure_results_dir(self) -> Path:
        return self.artifacts_dir / "allure-results"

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

        str_map = {
            "base_url": "BASE_URL",
            "browser": "BROWSER",
            "grid_url": "GRID_URL",
            "default_user": "TEST_USERNAME",
            "default_password": "TEST_PASSWORD",  # nosec B105
            "invalid_user": "INVALID_USERNAME",
            "invalid_password": "INVALID_PASSWORD",  # nosec B105
        }
        for key, name in str_map.items():
            if env(name):
                config[key] = env(name)

        bool_map = {
            "headless": "HEADLESS",
            "run_destructive": "RUN_DESTRUCTIVE",
            "allow_insecure_http": "ALLOW_INSECURE_HTTP",
            "attach_page_source": "ATTACH_PAGE_SOURCE",
            "container_no_sandbox": "CHROME_NO_SANDBOX",
        }
        for key, name in bool_map.items():
            if env(name) is not None:
                config[key] = _as_bool(env(name))

        for key, name in (
            ("explicit_wait", "EXPLICIT_WAIT"),
            ("page_load_timeout", "PAGE_LOAD_TIMEOUT"),
            ("api_timeout", "API_TIMEOUT"),
        ):
            if env(name) is not None:
                config[key] = _as_positive_int(env(name), name)

        # Handle artifact_policy nested config
        artifact_policy_config: dict[str, Any] = config.get("artifact_policy", {})
        # Env var overrides for artifact policy
        if env("ARTIFACT_RETENTION_DAYS") is not None:
            artifact_policy_config["retention_days"] = _as_positive_int(
                env("ARTIFACT_RETENTION_DAYS"), "artifact_policy.retention_days"
            )
        if env("ARTIFACT_MAX_SIZE_MB") is not None:
            artifact_policy_config["max_size_mb"] = _as_positive_int(
                env("ARTIFACT_MAX_SIZE_MB"), "artifact_policy.max_size_mb"
            )
        if artifact_policy_config:
            config["artifact_policy"] = ArtifactPolicy(**artifact_policy_config)

        if "CI" in os.environ:
            if "headless" not in (overrides or {}) and env("HEADLESS") is None:
                config["headless"] = True
            if "attach_page_source" not in (overrides or {}) and env("ATTACH_PAGE_SOURCE") is None:
                config["attach_page_source"] = False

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
                "allow_insecure_http",
                "attach_page_source",
                "container_no_sandbox",
                "artifact_policy",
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
        # artifact_policy is either in config (from JSON/env) or will use default_factory
        if "artifact_policy" not in fields:
            fields["artifact_policy"] = ArtifactPolicy()
        if fields.get("grid_url") == "":
            fields["grid_url"] = None
        for flag in ("run_destructive", "allow_insecure_http", "container_no_sandbox"):
            fields[flag] = _as_bool(config.get(flag, False))
        fields["attach_page_source"] = _as_bool(config.get("attach_page_source", True), default=True)
        fields["default_user"] = user
        fields["default_password"] = password

        return cls(**fields)

    def with_overrides(self, **overrides: Any) -> Settings:
        clean = {key: value for key, value in overrides.items() if value is not None}
        return replace(self, **clean)


_settings: Settings | None = None


def configure_settings(settings: Settings) -> None:
    """Install the process-wide settings instance and register secrets for log redaction."""
    global _settings
    _settings = settings
    register_secret(settings.default_password)
    register_secret(settings.invalid_password)


def get_settings() -> Settings:
    """Return the active settings, loading from disk/env on first use."""
    global _settings
    if _settings is None:
        configure_settings(Settings.load())
    assert _settings is not None
    return _settings


def reset_settings() -> None:
    """Clear cached settings and registered secrets (used by unit tests)."""
    global _settings
    _settings = None
    clear_registered_secrets()

"""Offline unit tests for configuration loading and security validation."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from utilities.settings import (
    ConfigurationError,
    Settings,
    configure_settings,
    get_settings,
    reset_settings,
)

pytestmark = pytest.mark.unit


def write_config(root: Path, payload: dict[str, object]) -> Path:
    testdata = root / "testdata"
    testdata.mkdir(parents=True, exist_ok=True)
    config_file = testdata / "config.json"
    config_file.write_text(json.dumps(payload), encoding="utf-8")
    return config_file


@pytest.fixture(autouse=True)
def clean_settings() -> None:
    reset_settings()


@pytest.fixture
def isolated_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in (
        "TEST_USERNAME",
        "TEST_PASSWORD",
        "BROWSER",
        "BASE_URL",
        "HEADLESS",
        "GRID_URL",
        "RUN_DESTRUCTIVE",
        "ALLOW_INSECURE_HTTP",
        "ATTACH_PAGE_SOURCE",
        "CHROME_NO_SANDBOX",
        "ARTIFACT_RETENTION_DAYS",
        "EXPLICIT_WAIT",
        "PAGE_LOAD_TIMEOUT",
        "API_TIMEOUT",
        "IMPLICIT_WAIT",
        "CI",
    ):
        monkeypatch.delenv(name, raising=False)


def test_local_file_and_env_override_defaults(
    tmp_path: Path, isolated_env: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    write_config(
        tmp_path,
        {"base_url": "https://example.com/", "browser": "chrome", "headless": False, "implicit_wait": 0},
    )
    (tmp_path / "testdata" / "config.local.json").write_text(json.dumps({"browser": "edge"}), encoding="utf-8")
    monkeypatch.setenv("TEST_USERNAME", "unit_user")
    monkeypatch.setenv("TEST_PASSWORD", "unit_pass")
    monkeypatch.setenv("HEADLESS", "true")
    monkeypatch.setenv("EXPLICIT_WAIT", "25")
    monkeypatch.setenv("ARTIFACT_RETENTION_DAYS", "7")

    settings = Settings.load(project_root=tmp_path)

    assert settings.browser == "edge"
    assert settings.headless is True
    assert settings.explicit_wait == 25
    assert settings.artifact_policy.retention_days == 7
    assert settings.default_user == "unit_user"
    assert settings.default_password == "unit_pass"
    assert settings.implicit_wait == 0


def test_explicit_overrides_beat_environment(
    tmp_path: Path, isolated_env: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    write_config(tmp_path, {"base_url": "https://example.com/"})
    monkeypatch.setenv("TEST_USERNAME", "env_user")
    monkeypatch.setenv("TEST_PASSWORD", "env_pass")
    monkeypatch.setenv("BROWSER", "chrome")

    settings = Settings.load(
        project_root=tmp_path,
        overrides={"browser": "firefox", "headless": True, "base_url": "https://override.example/"},
    )

    assert settings.browser == "firefox"
    assert settings.headless is True
    assert settings.base_url == "https://override.example/"


def test_missing_credentials_raise_actionable_error(tmp_path: Path, isolated_env: None) -> None:
    write_config(tmp_path, {"base_url": "https://example.com/"})
    with pytest.raises(ConfigurationError, match="Missing TEST_USERNAME or TEST_PASSWORD"):
        Settings.load(project_root=tmp_path)


def test_invalid_json_and_non_object_config_rejected(tmp_path: Path, isolated_env: None) -> None:
    testdata = tmp_path / "testdata"
    testdata.mkdir()
    (testdata / "config.json").write_text("{not-json", encoding="utf-8")
    with pytest.raises(ConfigurationError, match="Error parsing"):
        Settings.load(project_root=tmp_path)

    (testdata / "config.json").write_text("[]", encoding="utf-8")
    with pytest.raises(ConfigurationError, match="JSON object"):
        Settings.load(project_root=tmp_path)


def test_insecure_http_blocked_by_default_and_allowed_with_flag(
    tmp_path: Path, isolated_env: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    write_config(tmp_path, {"base_url": "http://localhost:8080/"})
    monkeypatch.setenv("TEST_USERNAME", "user")
    monkeypatch.setenv("TEST_PASSWORD", "pass")
    with pytest.raises(ConfigurationError, match="insecure http://"):
        Settings.load(project_root=tmp_path)

    monkeypatch.setenv("ALLOW_INSECURE_HTTP", "1")
    settings = Settings.load(project_root=tmp_path)
    assert settings.allow_insecure_http is True
    assert settings.base_url == "http://localhost:8080/"


def test_ci_defaults_to_headless_and_no_page_source(
    tmp_path: Path, isolated_env: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    write_config(tmp_path, {"base_url": "https://example.com/", "headless": False, "attach_page_source": True})
    monkeypatch.setenv("TEST_USERNAME", "user")
    monkeypatch.setenv("TEST_PASSWORD", "pass")
    monkeypatch.setenv("CI", "true")

    settings = Settings.load(project_root=tmp_path)
    assert settings.headless is True
    assert settings.attach_page_source is False


def test_unsupported_browser_rejected(tmp_path: Path, isolated_env: None, monkeypatch: pytest.MonkeyPatch) -> None:
    write_config(tmp_path, {"browser": "safari"})
    monkeypatch.setenv("TEST_USERNAME", "user")
    monkeypatch.setenv("TEST_PASSWORD", "pass")
    with pytest.raises(ConfigurationError, match="not supported"):
        Settings.load(project_root=tmp_path)


def test_implicit_wait_must_be_zero(tmp_path: Path, isolated_env: None, monkeypatch: pytest.MonkeyPatch) -> None:
    write_config(tmp_path, {"implicit_wait": 10})
    monkeypatch.setenv("TEST_USERNAME", "user")
    monkeypatch.setenv("TEST_PASSWORD", "pass")
    with pytest.raises(ConfigurationError, match="implicit_wait must be 0"):
        Settings.load(project_root=tmp_path)


def test_invalid_timeout_env_rejected(tmp_path: Path, isolated_env: None, monkeypatch: pytest.MonkeyPatch) -> None:
    write_config(tmp_path, {"base_url": "https://example.com/"})
    monkeypatch.setenv("TEST_USERNAME", "user")
    monkeypatch.setenv("TEST_PASSWORD", "pass")
    monkeypatch.setenv("EXPLICIT_WAIT", "abc")
    with pytest.raises(ConfigurationError, match="integer"):
        Settings.load(project_root=tmp_path)

    monkeypatch.setenv("EXPLICIT_WAIT", "0")
    with pytest.raises(ConfigurationError, match="greater than zero"):
        Settings.load(project_root=tmp_path)


def test_invalid_base_url_and_grid_url_rejected() -> None:
    with pytest.raises(ConfigurationError, match="base_url"):
        Settings(base_url="example.com", default_user="u", default_password="p")
    with pytest.raises(ConfigurationError, match="grid_url"):
        Settings(base_url="https://example.com/", grid_url="localhost:4444", default_user="u", default_password="p")


def test_password_is_not_exposed_by_repr() -> None:
    settings = Settings(base_url="https://example.com/", default_user="u", default_password="topsecret")
    assert "topsecret" not in repr(settings)


def test_settings_singleton_and_reset(tmp_path: Path, isolated_env: None, monkeypatch: pytest.MonkeyPatch) -> None:
    write_config(tmp_path, {"base_url": "https://example.com/"})
    monkeypatch.setattr("utilities.settings.PROJECT_ROOT", tmp_path)
    monkeypatch.setenv("TEST_USERNAME", "reset_user")
    monkeypatch.setenv("TEST_PASSWORD", "reset_pass")

    settings = Settings(base_url="https://example.com/", default_user="u", default_password="p")
    configure_settings(settings)
    assert get_settings() is settings
    reset_settings()
    reloaded = get_settings()
    assert reloaded is not settings
    assert reloaded.default_user == "reset_user"


def test_with_overrides_creates_new_instance() -> None:
    base = Settings(base_url="https://example.com/", default_user="u", default_password="p")
    updated = base.with_overrides(browser="edge")
    assert updated.browser == "edge"
    assert base.browser == "chrome"

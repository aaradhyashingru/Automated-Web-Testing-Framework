"""Unit tests for security helpers, redaction, waits, and conftest hooks."""

from __future__ import annotations

import logging
import os
import time
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

import conftest
from testdata.create_testdata import create_login_testdata
from tests.test_login import resolve_credential_key
from utilities import waits
from utilities.api_client import ApiError, OrangeHRMApiClient, parse_set_cookie_flags
from utilities.excel_reader import ExcelReader
from utilities.logger import (
    SecretRedactingFilter,
    clear_registered_secrets,
    prune_old_artifacts,
    redact_secrets,
    register_secret,
)
from utilities.settings import Settings

pytestmark = pytest.mark.unit


class TestSecretRedaction:
    def teardown_method(self) -> None:
        clear_registered_secrets()

    def test_redact_registered_secret_and_kv_patterns(self) -> None:
        register_secret("MyUltraSecret!")
        text = "login failed with MyUltraSecret! and token=abc123&password=foo"
        scrubbed = redact_secrets(text)
        assert "MyUltraSecret!" not in scrubbed
        assert "abc123" not in scrubbed
        assert "password=********" in scrubbed

    def test_log_filter_scrubs_formatted_message(self) -> None:
        register_secret("TopSecret999")
        record = logging.LogRecord("qa.test", logging.INFO, __file__, 1, "sent %s", ("TopSecret999",), None)
        SecretRedactingFilter().filter(record)
        assert "TopSecret999" not in record.getMessage()
        assert "********" in record.getMessage()

    def test_redact_html_and_sanitize_url(self) -> None:
        register_secret("HiddenPass123")
        html = '<input type="hidden" name="_token" value="csrf-xyz" /><div :token="vue-tok">HiddenPass123</div>'
        cleaned = conftest.redact_html(html)
        assert "csrf-xyz" not in cleaned
        assert "vue-tok" not in cleaned
        assert "HiddenPass123" not in cleaned

        url = conftest.sanitize_url("https://example.com/auth?token=abc&user=alice")
        assert "abc" not in url and "alice" not in url
        assert "token=********" in url
        assert "user=REDACTED" in url


class TestArtifactRetention:
    def test_prune_old_artifacts_deletes_expired_only(self, tmp_path: Path) -> None:
        old_file = tmp_path / "old.log"
        new_file = tmp_path / "new.log"
        old_file.write_text("old", encoding="utf-8")
        new_file.write_text("new", encoding="utf-8")
        old_time = time.time() - (20 * 86400)
        os.utime(old_file, (old_time, old_time))

        assert prune_old_artifacts(tmp_path, "*.log", max_age_days=14) == 1
        assert not old_file.exists()
        assert new_file.exists()


class TestApiAndCookieHelpers:
    def test_api_client_refuses_http_without_opt_in(self) -> None:
        with pytest.raises(ApiError, match="insecure http://"):
            OrangeHRMApiClient("http://localhost:8080")
        with OrangeHRMApiClient("http://localhost:8080", allow_insecure_http=True) as client:
            assert client.allow_insecure_http is True

    def test_parse_set_cookie_flags(self) -> None:
        header = "orangehrm=abc123; path=/; secure; HttpOnly; SameSite=Lax"
        flags = parse_set_cookie_flags(header)
        assert flags == {"name": "orangehrm", "secure": True, "httponly": True, "samesite": "lax"}


class TestSymbolicTestData:
    def test_generated_workbook_contains_no_passwords(self, tmp_path: Path) -> None:
        path = create_login_testdata(tmp_path / "login.xlsx")
        rows = ExcelReader.get_data(str(path), "LoginData")
        assert len(rows) == 5
        assert {r["Password Key"] for r in rows} == {"valid_pass", "invalid_pass", "empty"}

        s = Settings(
            base_url="https://example.com/",
            default_user="u",
            default_password="real_password",
            invalid_password="wrong",
        )
        assert resolve_credential_key("valid_pass", s) == "real_password"
        assert resolve_credential_key("empty", s) == ""
        with pytest.raises(ValueError, match="Unknown symbolic"):
            resolve_credential_key("mystery", s)


class TestConftestHelpers:
    def test_cli_overrides_and_destructive_flag(self, monkeypatch: pytest.MonkeyPatch) -> None:
        options = {"browser": "firefox", "base_url": "https://example.org/", "headless": True, "run_destructive": True}
        cfg = SimpleNamespace(getoption=lambda key, default=None: options.get(key, default))
        assert conftest.cli_overrides(cfg) == options
        assert conftest.destructive_enabled(cfg) is True

        options["run_destructive"] = False
        monkeypatch.delenv("RUN_DESTRUCTIVE", raising=False)
        assert conftest.destructive_enabled(cfg) is False


class TestWaitsAndXpath:
    def test_xpath_literal_handles_quotes(self) -> None:
        assert waits.xpath_literal("Admin") == "'Admin'"
        assert waits.xpath_literal("O'Brien") == '"O\'Brien"'
        assert waits.xpath_literal("a'b\"c").startswith("concat(")

    def test_wait_helpers(self) -> None:
        el = MagicMock()
        el.is_displayed.return_value = True
        el.is_enabled.return_value = True
        el.text = "Ready"
        driver = MagicMock()
        driver.find_element.return_value = el
        driver.find_elements.return_value = [el]

        assert waits.wait_visible(driver, ("id", "x"), timeout=1) is el
        assert waits.wait_present(driver, ("id", "x"), timeout=1) is el
        assert waits.wait_clickable(driver, ("id", "x"), timeout=1) is el
        assert len(waits.wait_count(driver, ("id", "x"), minimum=1, timeout=1)) == 1
        assert waits.wait_for_text(driver, ("id", "x"), "Ready", timeout=1) is True
        assert waits.wait_stable(driver, ("id", "x"), timeout=1, interval=0.01) == ["Ready"]

        el.is_displayed.return_value = False
        assert waits.wait_invisible(driver, ("id", "x"), timeout=1) is True

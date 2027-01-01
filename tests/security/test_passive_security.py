"""Passive security checks: transport, headers, cookies, CSRF and session lifecycle."""

from __future__ import annotations

import json

import allure
import pytest

from utilities.api_client import OrangeHRMApiClient, parse_set_cookie_flags
from utilities.endpoints import Endpoints
from utilities.settings import Settings


def _get_raw_set_cookie_headers(response) -> list[str]:
    if hasattr(response.raw, "headers") and hasattr(response.raw.headers, "getlist"):
        return list(response.raw.headers.getlist("Set-Cookie"))
    header = response.headers.get("Set-Cookie")
    return [header] if header else []


@allure.feature("Passive Security Checks")
@pytest.mark.security
class TestPassiveSecurity:
    def test_https_and_security_headers(self, api_client: OrangeHRMApiClient) -> None:
        response = api_client.get_login_page()
        assert response.url.startswith("https://"), f"Expected HTTPS URL, got {response.url}"

        headers = {key.lower(): value for key, value in response.headers.items()}
        assert headers.get("x-content-type-options", "").lower() == "nosniff"
        assert "max-age=" in headers.get("strict-transport-security", "").lower()
        csp = headers.get("content-security-policy", "")
        assert csp, "Missing Content-Security-Policy header"

        advisories: list[str] = []
        if "x-frame-options" not in headers and "frame-ancestors" not in csp.lower():
            advisories.append("Missing clickjacking header (X-Frame-Options or CSP frame-ancestors)")
        if "referrer-policy" not in headers:
            advisories.append("Missing Referrer-Policy header")
        if "permissions-policy" not in headers:
            advisories.append("Missing Permissions-Policy header")
        if "'unsafe-inline'" in csp or "'unsafe-eval'" in csp:
            advisories.append("CSP includes 'unsafe-inline' or 'unsafe-eval'")
        if advisories:
            allure.attach(
                json.dumps({"advisories": advisories}, indent=2),
                name="security_header_advisories",
                attachment_type=allure.attachment_type.JSON,
            )

    def test_session_cookie_security_flags(self, api_client: OrangeHRMApiClient) -> None:
        response = api_client.get_login_page()
        raw_headers = _get_raw_set_cookie_headers(response)
        parsed = [parse_set_cookie_flags(h) for h in raw_headers]
        session_cookies = [c for c in parsed if c["name"] == "orangehrm"]
        assert session_cookies, f"Expected 'orangehrm' Set-Cookie header, got: {parsed}"

        cookie = session_cookies[0]
        assert cookie["secure"] is True, "Session cookie must have Secure flag"
        assert cookie["httponly"] is True, "Session cookie must have HttpOnly flag"
        assert cookie["samesite"] in ("lax", "strict"), f"Unexpected SameSite: {cookie['samesite']}"

    def test_session_rotates_on_login_and_invalidates_on_logout(self, settings: Settings) -> None:
        with OrangeHRMApiClient(
            settings.base_url,
            timeout=settings.api_timeout,
            allow_insecure_http=settings.allow_insecure_http,
        ) as client:
            client.get_login_page()
            pre_login_cookie = client.session.cookies.get("orangehrm")
            assert pre_login_cookie

            client.login(settings.default_user, settings.default_password)
            post_login_cookie = client.session.cookies.get("orangehrm")
            assert post_login_cookie
            assert post_login_cookie != pre_login_cookie, "Session cookie must rotate after login"

            client.logout()
            # Replaying the logged-out session cookie must be rejected.
            replay = client.unauthenticated_get(Endpoints.API_PIM_EMPLOYEES, allow_redirects=False)
            assert replay.status_code == 401
            after_logout = client.get(Endpoints.API_PIM_EMPLOYEES, allow_redirects=False)
            assert after_logout.status_code == 401, "Session remained valid after logout"

    def test_invalid_csrf_token_rejected(self, api_client: OrangeHRMApiClient, settings: Settings) -> None:
        api_client.get_login_page()
        resp = api_client.session.post(
            f"{api_client.base_url}{Endpoints.AUTH_VALIDATE}",
            data={
                "_token": "invalid-csrf-token",
                "username": settings.default_user,
                "password": settings.default_password,
            },
            allow_redirects=True,
            timeout=api_client.timeout,
        )
        assert "/dashboard/index" not in resp.url, "Login succeeded with an invalid CSRF token"

    @pytest.mark.parametrize(
        ("endpoint", "expected_status"),
        [
            (Endpoints.API_PIM_EMPLOYEES, 401),
            (Endpoints.API_ADMIN_USERS, 401),
        ],
    )
    def test_unauthenticated_api_endpoints_blocked(
        self, api_client: OrangeHRMApiClient, endpoint: str, expected_status: int
    ) -> None:
        response = api_client.unauthenticated_get(endpoint, allow_redirects=False)
        assert response.status_code == expected_status

    def test_unauthenticated_ui_route_redirects_to_login(self, api_client: OrangeHRMApiClient) -> None:
        response = api_client.unauthenticated_get(Endpoints.PIM_EMPLOYEE_LIST, allow_redirects=False)
        assert response.status_code in (301, 302, 303, 307, 308)
        assert "/auth/login" in response.headers.get("Location", "")

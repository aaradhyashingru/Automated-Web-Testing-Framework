"""Passive security checks: transport, headers, cookies, auth boundaries."""

from __future__ import annotations

import allure
import pytest

from utilities.endpoints import Endpoints


@allure.feature("Passive Security Checks")
@pytest.mark.security
class TestPassiveSecurity:
    def test_https_and_security_headers(self, api_client) -> None:
        response = api_client.get_login_page()
        assert response.url.startswith("https://"), f"Expected HTTPS URL, got {response.url}"

        headers = {key.lower(): value for key, value in response.headers.items()}
        assert headers.get("x-content-type-options", "").lower() == "nosniff"
        assert "max-age=" in headers.get("strict-transport-security", "").lower()
        assert headers.get("content-security-policy"), "Missing Content-Security-Policy header"

    def test_session_cookie_security_flags(self, api_client) -> None:
        api_client.get_login_page()
        cookies = [cookie for cookie in api_client.session.cookies if cookie.name == "orangehrm"]
        assert cookies, "Expected 'orangehrm' session cookie"

        cookie = cookies[0]
        assert cookie.secure, "Session cookie must have Secure flag"
        rest_lower = {str(key).lower(): str(value).lower() for key, value in cookie._rest.items()}
        assert "httponly" in rest_lower, "Session cookie must have HttpOnly flag"
        assert rest_lower.get("samesite") in ("lax", "strict"), f"Unexpected SameSite: {rest_lower}"

    @pytest.mark.parametrize(
        ("endpoint", "expected_status"),
        [
            (Endpoints.API_PIM_EMPLOYEES, 401),
            (Endpoints.API_ADMIN_USERS, 401),
        ],
    )
    def test_unauthenticated_api_endpoints_blocked(self, api_client, endpoint: str, expected_status: int) -> None:
        response = api_client.unauthenticated_get(endpoint, allow_redirects=False)
        assert response.status_code == expected_status

    def test_unauthenticated_ui_route_redirects_to_login(self, api_client) -> None:
        response = api_client.unauthenticated_get(Endpoints.PIM_EMPLOYEE_LIST, allow_redirects=False)
        assert response.status_code in (301, 302, 303, 307, 308)
        assert "/auth/login" in response.headers.get("Location", "")

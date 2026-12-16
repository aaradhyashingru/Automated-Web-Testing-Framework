"""HTTP client for OrangeHRM's REST API and passive security checks."""

from __future__ import annotations

import re
from typing import Any

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from utilities.endpoints import Endpoints


class ApiError(RuntimeError):
    """Raised when an expected API precondition cannot be met."""


class OrangeHRMApiClient:
    """Session-aware client with bounded retries for idempotent requests."""

    def __init__(self, base_url: str, timeout: int = 20, retries: int = 2) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({"Accept": "application/json, text/html;q=0.9"})
        retry = Retry(
            total=retries,
            connect=retries,
            read=retries,
            backoff_factor=0.3,
            status_forcelist=(429, 500, 502, 503, 504),
            allowed_methods=frozenset({"GET", "HEAD", "OPTIONS"}),
        )
        adapter = HTTPAdapter(max_retries=retry)
        self.session.mount("https://", adapter)
        self.session.mount("http://", adapter)

    # --------------------------------------------------------------- lifecycle
    def __enter__(self) -> OrangeHRMApiClient:
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.close()

    def close(self) -> None:
        self.session.close()

    # -------------------------------------------------------------- primitives
    def request(self, method: str, endpoint: str, **kwargs: Any) -> requests.Response:
        kwargs.setdefault("timeout", self.timeout)
        return self.session.request(method, f"{self.base_url}{endpoint}", **kwargs)

    def get(self, endpoint: str, **kwargs: Any) -> requests.Response:
        return self.request("GET", endpoint, **kwargs)

    def json(self, endpoint: str, **kwargs: Any) -> Any:
        response = self.get(endpoint, **kwargs)
        response.raise_for_status()
        return response.json()

    def unauthenticated_get(self, endpoint: str, allow_redirects: bool = True) -> requests.Response:
        """Issue a request from a brand-new session (no cookies, no auth)."""
        return requests.get(
            f"{self.base_url}{endpoint}",
            allow_redirects=allow_redirects,
            timeout=self.timeout,
            headers={"Accept": "application/json, text/html;q=0.9"},
        )

    # ------------------------------------------------------------------- auth
    def get_login_page(self) -> requests.Response:
        return self.get(Endpoints.AUTH_LOGIN)

    def extract_csrf_token(self, html: str) -> str:
        match = re.search(r':token="([^"]+)"', html)
        if not match:
            raise ApiError("Failed to extract CSRF token from OrangeHRM login page")
        return match.group(1).replace("&quot;", "").strip('"')

    def login(self, username: str, password: str) -> requests.Response:
        login_page = self.get_login_page()
        login_page.raise_for_status()
        token = self.extract_csrf_token(login_page.text)

        response = self.session.post(
            f"{self.base_url}{Endpoints.AUTH_VALIDATE}",
            data={"_token": token, "username": username, "password": password},
            allow_redirects=True,
            timeout=self.timeout,
        )
        response.raise_for_status()
        if "/auth/login" in response.url:
            raise ApiError(f"Login failed for user {username!r}: still on the login page")
        return response

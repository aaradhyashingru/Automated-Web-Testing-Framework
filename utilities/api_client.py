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


def parse_set_cookie_flags(header_value: str) -> dict[str, Any]:
    """Parse security attributes from a raw ``Set-Cookie`` response header."""
    parts = [part.strip() for part in header_value.split(";")]
    name_value = parts[0] if parts else ""
    name = name_value.split("=", 1)[0].strip()
    flags: dict[str, Any] = {"name": name, "secure": False, "httponly": False, "samesite": None}
    for attr in parts[1:]:
        lower = attr.lower()
        if lower == "secure":
            flags["secure"] = True
        elif lower == "httponly":
            flags["httponly"] = True
        elif lower.startswith("samesite="):
            flags["samesite"] = lower.split("=", 1)[1].strip()
    return flags


class OrangeHRMApiClient:
    """Session-aware client with bounded retries for transient gateway/rate-limit errors."""

    def __init__(
        self,
        base_url: str,
        timeout: int = 20,
        retries: int = 2,
        allow_insecure_http: bool = False,
    ) -> None:
        normalized = base_url.rstrip("/")
        if normalized.startswith("http://") and not allow_insecure_http:
            raise ApiError("Refusing insecure http:// base_url. Use https:// or set allow_insecure_http=True.")
        self.base_url = normalized
        self.timeout = timeout
        self.allow_insecure_http = allow_insecure_http
        self.session = requests.Session()
        self.session.headers.update({"Accept": "application/json, text/html;q=0.9"})
        # Do not retry HTTP 500: real backend errors should fail tests loudly.
        retry = Retry(
            total=retries,
            connect=retries,
            read=retries,
            backoff_factor=0.3,
            status_forcelist=(429, 502, 503, 504),
            allowed_methods=frozenset({"GET", "HEAD", "OPTIONS"}),
        )
        adapter = HTTPAdapter(max_retries=retry)
        self.session.mount("https://", adapter)
        if allow_insecure_http:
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
            raise ApiError("Login failed: still on the login page")
        return response

    def logout(self) -> requests.Response:
        return self.get(Endpoints.AUTH_LOGOUT, allow_redirects=True)

    # ------------------------------------------------------------------- Leave
    def get_leave_types(self) -> list[dict]:
        """Get all leave types."""
        return self.json(Endpoints.leave_types())  # type: ignore[no-any-return]

    def get_leave_balance(self, emp_id: int) -> dict:
        """Get leave balance for an employee."""
        return self.json(Endpoints.leave_balance(emp_id))  # type: ignore[no-any-return]

    def get_leave_requests(self, limit: int = 10, status: str | None = None) -> list[dict]:
        """Get leave requests."""
        return self.json(Endpoints.leave_requests(limit=limit, status=status))  # type: ignore[no-any-return]

    def get_leave_entitlements(self, emp_id: int) -> dict:
        """Get leave entitlements for an employee."""
        return self.json(Endpoints.leave_entitlements(emp_id))  # type: ignore[no-any-return]

    def get_leave_periods(self) -> list[dict]:
        """Get leave periods."""
        return self.json(Endpoints.leave_periods())  # type: ignore[no-any-return]

    # ------------------------------------------------------------------- Time
    def get_timesheets(self, emp_id: int | None = None, limit: int = 10) -> list[dict]:
        """Get timesheets, optionally filtered by employee."""
        return self.json(Endpoints.timesheets(emp_id=emp_id, limit=limit))  # type: ignore[no-any-return]

    def get_projects(self) -> list[dict]:
        """Get all projects."""
        return self.json(Endpoints.projects())  # type: ignore[no-any-return]

    def punch(self, emp_id: int, action: str) -> requests.Response:
        """Punch in/out for an employee."""
        return self.request("POST", Endpoints.punch(emp_id, action))

    def get_time_entries(self, emp_id: int | None = None, limit: int = 10) -> list[dict]:
        """Get time entries, optionally filtered by employee."""
        return self.json(Endpoints.time_entries(emp_id=emp_id, limit=limit))  # type: ignore[no-any-return]

    # ------------------------------------------------------------------- Recruitment
    def get_candidates(self, limit: int = 10) -> list[dict]:
        """Get all candidates."""
        return self.json(Endpoints.candidates(limit=limit))  # type: ignore[no-any-return]

    def get_vacancies(self, limit: int = 10) -> list[dict]:
        """Get all vacancies."""
        return self.json(Endpoints.vacancies(limit=limit))  # type: ignore[no-any-return]

    def get_job_titles(self) -> list[dict]:
        """Get all job titles."""
        return self.json(Endpoints.job_titles())  # type: ignore[no-any-return]

    def get_applications(self, vacancy_id: int | None = None, limit: int = 10) -> list[dict]:
        """Get applications, optionally filtered by vacancy."""
        return self.json(Endpoints.applications(vacancy_id=vacancy_id, limit=limit))  # type: ignore[no-any-return]

    # ------------------------------------------------------------------- Performance
    def get_performance_trackers(self, limit: int = 10) -> list[dict]:
        """Get performance trackers."""
        return self.json(Endpoints.performance_trackers(limit=limit))  # type: ignore[no-any-return]

    def get_reviews(self, limit: int = 10) -> list[dict]:
        """Get performance reviews."""
        return self.json(Endpoints.reviews(limit=limit))  # type: ignore[no-any-return]

    def get_goals(self, emp_id: int | None = None, limit: int = 10) -> list[dict]:
        """Get goals, optionally filtered by employee."""
        return self.json(Endpoints.goals(emp_id=emp_id, limit=limit))  # type: ignore[no-any-return]

    def get_kpis(self, limit: int = 10) -> list[dict]:
        """Get KPIs."""
        return self.json(Endpoints.kpis(limit=limit))  # type: ignore[no-any-return]

    # ------------------------------------------------------------------- Directory
    def search_employees(self, query: str) -> list[dict]:
        """Search employees in directory."""
        return self.json(Endpoints.directory_search(query))  # type: ignore[no-any-return]

    def get_employee_profile(self, emp_id: int) -> dict:
        """Get employee profile from directory."""
        return self.json(Endpoints.directory_employees(limit=1, search=str(emp_id)))  # type: ignore[no-any-return]

    # ------------------------------------------------------------------- Admin extended
    def get_admin_job_titles(self) -> list[dict]:
        """Get all admin job titles."""
        return self.json(Endpoints.admin_job_titles())  # type: ignore[no-any-return]

    def get_pay_grades(self) -> list[dict]:
        """Get all pay grades."""
        return self.json(Endpoints.admin_pay_grades())  # type: ignore[no-any-return]

    def get_employment_statuses(self) -> list[dict]:
        """Get all employment statuses."""
        return self.json(Endpoints.admin_employment_status())  # type: ignore[no-any-return]

    def get_work_weeks(self) -> list[dict]:
        """Get all work weeks."""
        return self.json(Endpoints.admin_work_weeks())  # type: ignore[no-any-return]

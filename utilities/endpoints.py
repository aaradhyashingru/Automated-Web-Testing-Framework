"""Single catalogue of OrangeHRM routes used by the test suite."""

from __future__ import annotations

from urllib.parse import urlencode


class Endpoints:
    AUTH_LOGIN = "/web/index.php/auth/login"
    AUTH_VALIDATE = "/web/index.php/auth/validate"
    AUTH_LOGOUT = "/web/index.php/auth/logout"
    PIM_EMPLOYEE_LIST = "/web/index.php/pim/viewEmployeeList"
    API_PIM_EMPLOYEES = "/web/index.php/api/v2/pim/employees"
    API_ADMIN_USERS = "/web/index.php/api/v2/admin/users"
    API_DASHBOARD_TIME_AT_WORK = "/web/index.php/api/v2/dashboard/employees/time-at-work"

    @staticmethod
    def _with_query(path: str, **params: object) -> str:
        query = urlencode({key: value for key, value in params.items() if value is not None})
        return f"{path}?{query}" if query else path

    @classmethod
    def pim_employees(cls, limit: int = 5) -> str:
        return cls._with_query(cls.API_PIM_EMPLOYEES, limit=limit)

    @classmethod
    def admin_users(cls, limit: int = 10, username: str | None = None) -> str:
        return cls._with_query(cls.API_ADMIN_USERS, limit=limit, username=username)

    @classmethod
    def dashboard_time_at_work(cls, date: str, time: str = "12:00", timezone_offset: int = 0) -> str:
        return cls._with_query(
            cls.API_DASHBOARD_TIME_AT_WORK,
            timezoneOffset=timezone_offset,
            currentDate=date,
            currentTime=time,
        )

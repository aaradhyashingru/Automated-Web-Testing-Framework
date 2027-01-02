"""Single catalogue of OrangeHRM routes used by the test suite."""

from __future__ import annotations

from urllib.parse import urlencode


class Endpoints:
    # Auth
    AUTH_LOGIN = "/web/index.php/auth/login"
    AUTH_VALIDATE = "/web/index.php/auth/validate"
    AUTH_LOGOUT = "/web/index.php/auth/logout"

    # PIM
    PIM_EMPLOYEE_LIST = "/web/index.php/pim/viewEmployeeList"
    API_PIM_EMPLOYEES = "/web/index.php/api/v2/pim/employees"
    API_PIM_EMPLOYEE_DETAIL = "/web/index.php/api/v2/pim/employees/{emp_id}"

    # Admin
    API_ADMIN_USERS = "/web/index.php/api/v2/admin/users"
    API_ADMIN_JOB_TITLES = "/web/index.php/api/v2/admin/job-titles"
    API_ADMIN_PAY_GRADES = "/web/index.php/api/v2/admin/pay-grades"
    API_ADMIN_EMPLOYMENT_STATUS = "/web/index.php/api/v2/admin/employment-status"
    API_ADMIN_WORK_WEEKS = "/web/index.php/api/v2/admin/work-weeks"

    # Dashboard
    API_DASHBOARD_TIME_AT_WORK = "/web/index.php/api/v2/dashboard/employees/time-at-work"

    # Leave
    API_LEAVE_TYPES = "/web/index.php/api/v2/leave/types"
    API_LEAVE_BALANCE = "/web/index.php/api/v2/leave/balance"
    API_LEAVE_REQUESTS = "/web/index.php/api/v2/leave/requests"
    API_LEAVE_ENTITLEMENTS = "/web/index.php/api/v2/leave/entitlements"
    API_LEAVE_PERIODS = "/web/index.php/api/v2/leave/periods"

    # Time
    API_TIMESHEETS = "/web/index.php/api/v2/time/timesheets"
    API_PROJECTS = "/web/index.php/api/v2/time/projects"
    API_PUNCH = "/web/index.php/api/v2/time/punch"
    API_TIME_ENTRIES = "/web/index.php/api/v2/time/entries"

    # Recruitment
    API_CANDIDATES = "/web/index.php/api/v2/recruitment/candidates"
    API_VACANCIES = "/web/index.php/api/v2/recruitment/vacancies"
    API_JOB_TITLES = "/web/index.php/api/v2/recruitment/job-titles"
    API_APPLICATIONS = "/web/index.php/api/v2/recruitment/applications"

    # Performance
    API_PERFORMANCE_TRACKERS = "/web/index.php/api/v2/performance/trackers"
    API_REVIEWS = "/web/index.php/api/v2/performance/reviews"
    API_GOALS = "/web/index.php/api/v2/performance/goals"
    API_KPIS = "/web/index.php/api/v2/performance/kpis"

    # Directory
    API_DIRECTORY_EMPLOYEES = "/web/index.php/api/v2/directory/employees"
    API_DIRECTORY_SEARCH = "/web/index.php/api/v2/directory/search"

    @staticmethod
    def _with_query(path: str, **params: object) -> str:
        query = urlencode({key: value for key, value in params.items() if value is not None})
        return f"{path}?{query}" if query else path

    # PIM
    @classmethod
    def pim_employees(cls, limit: int = 5) -> str:
        return cls._with_query(cls.API_PIM_EMPLOYEES, limit=limit)

    @classmethod
    def pim_employee_detail(cls, emp_id: int) -> str:
        return cls.API_PIM_EMPLOYEE_DETAIL.format(emp_id=emp_id)

    # Admin
    @classmethod
    def admin_users(cls, limit: int = 10, username: str | None = None) -> str:
        return cls._with_query(cls.API_ADMIN_USERS, limit=limit, username=username)

    @classmethod
    def admin_job_titles(cls, limit: int = 10) -> str:
        return cls._with_query(cls.API_ADMIN_JOB_TITLES, limit=limit)

    @classmethod
    def admin_pay_grades(cls, limit: int = 10) -> str:
        return cls._with_query(cls.API_ADMIN_PAY_GRADES, limit=limit)

    @classmethod
    def admin_employment_status(cls, limit: int = 10) -> str:
        return cls._with_query(cls.API_ADMIN_EMPLOYMENT_STATUS, limit=limit)

    @classmethod
    def admin_work_weeks(cls, limit: int = 10) -> str:
        return cls._with_query(cls.API_ADMIN_WORK_WEEKS, limit=limit)

    # Dashboard
    @classmethod
    def dashboard_time_at_work(cls, date: str, time: str = "12:00", timezone_offset: int = 0) -> str:
        return cls._with_query(
            cls.API_DASHBOARD_TIME_AT_WORK,
            timezoneOffset=timezone_offset,
            currentDate=date,
            currentTime=time,
        )

    # Leave
    @classmethod
    def leave_types(cls, limit: int = 10) -> str:
        return cls._with_query(cls.API_LEAVE_TYPES, limit=limit)

    @classmethod
    def leave_balance(cls, emp_id: int) -> str:
        return cls._with_query(cls.API_LEAVE_BALANCE, employeeId=emp_id)

    @classmethod
    def leave_requests(cls, limit: int = 10, status: str | None = None) -> str:
        return cls._with_query(cls.API_LEAVE_REQUESTS, limit=limit, status=status)

    @classmethod
    def leave_entitlements(cls, emp_id: int) -> str:
        return cls._with_query(cls.API_LEAVE_ENTITLEMENTS, employeeId=emp_id)

    @classmethod
    def leave_periods(cls, limit: int = 10) -> str:
        return cls._with_query(cls.API_LEAVE_PERIODS, limit=limit)

    # Time
    @classmethod
    def timesheets(cls, limit: int = 10, emp_id: int | None = None) -> str:
        return cls._with_query(cls.API_TIMESHEETS, limit=limit, employeeId=emp_id)

    @classmethod
    def projects(cls, limit: int = 10) -> str:
        return cls._with_query(cls.API_PROJECTS, limit=limit)

    @classmethod
    def punch(cls, emp_id: int, action: str) -> str:
        return cls._with_query(cls.API_PUNCH, employeeId=emp_id, action=action)

    @classmethod
    def time_entries(cls, limit: int = 10, emp_id: int | None = None) -> str:
        return cls._with_query(cls.API_TIME_ENTRIES, limit=limit, employeeId=emp_id)

    # Recruitment
    @classmethod
    def candidates(cls, limit: int = 10) -> str:
        return cls._with_query(cls.API_CANDIDATES, limit=limit)

    @classmethod
    def vacancies(cls, limit: int = 10) -> str:
        return cls._with_query(cls.API_VACANCIES, limit=limit)

    @classmethod
    def job_titles(cls, limit: int = 10) -> str:
        return cls._with_query(cls.API_JOB_TITLES, limit=limit)

    @classmethod
    def applications(cls, limit: int = 10, vacancy_id: int | None = None) -> str:
        return cls._with_query(cls.API_APPLICATIONS, limit=limit, vacancyId=vacancy_id)

    # Performance
    @classmethod
    def performance_trackers(cls, limit: int = 10) -> str:
        return cls._with_query(cls.API_PERFORMANCE_TRACKERS, limit=limit)

    @classmethod
    def reviews(cls, limit: int = 10) -> str:
        return cls._with_query(cls.API_REVIEWS, limit=limit)

    @classmethod
    def goals(cls, limit: int = 10, emp_id: int | None = None) -> str:
        return cls._with_query(cls.API_GOALS, limit=limit, employeeId=emp_id)

    @classmethod
    def kpis(cls, limit: int = 10) -> str:
        return cls._with_query(cls.API_KPIS, limit=limit)

    # Directory
    @classmethod
    def directory_employees(cls, limit: int = 10, search: str | None = None) -> str:
        return cls._with_query(cls.API_DIRECTORY_EMPLOYEES, limit=limit, search=search)

    @classmethod
    def directory_search(cls, query: str) -> str:
        return cls._with_query(cls.API_DIRECTORY_SEARCH, q=query)

"""Page Object Model classes for the OrangeHRM application."""

from pages.admin_page import AdminPage
from pages.base_page import BasePage
from pages.dashboard_page import DashboardPage
from pages.leave_page import LeavePage
from pages.login_page import LoginPage
from pages.myinfo_page import MyInfoPage
from pages.pim_page import PimPage
from pages.time_page import TimePage

__all__ = [
    "AdminPage",
    "BasePage",
    "DashboardPage",
    "LeavePage",
    "LoginPage",
    "MyInfoPage",
    "PimPage",
    "TimePage",
]

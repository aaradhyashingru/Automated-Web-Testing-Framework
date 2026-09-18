@echo off
echo =======================================================
echo Starting Automated Web Testing Framework...
echo =======================================================

echo.
echo [1/2] Running PyTest Test Suite (Browser will open)...
echo -------------------------------------------------------
call venv\Scripts\activate
pytest --alluredir=reports/allure-results

echo.
echo [2/2] Generating and Opening Allure Test Report...
echo -------------------------------------------------------
allure serve reports/allure-results

pause

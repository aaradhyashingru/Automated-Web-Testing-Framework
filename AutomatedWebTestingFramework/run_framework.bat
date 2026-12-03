@echo off
cd /d "%~dp0"
echo =======================================================
echo Starting Automated Web Testing Framework...
echo =======================================================

if not exist "venv\Scripts\activate.bat" (
    echo Creating virtual environment...
    python -m venv venv
    call venv\Scripts\activate.bat
    pip install -r requirements.txt
) else (
    call venv\Scripts\activate.bat
)

if not exist "testdata\login.xlsx" (
    echo Generating test data...
    python testdata\create_testdata.py
)

echo.
echo [1/2] Running PyTest Test Suite...
echo -------------------------------------------------------
if exist "reports\allure-results" (
    rmdir /s /q "reports\allure-results"
)
pytest --alluredir=reports/allure-results
set "TEST_EXIT_CODE=%ERRORLEVEL%"

echo.
echo [2/2] Generating and Opening Allure Test Report...
echo -------------------------------------------------------
where allure >nul 2>&1
if %ERRORLEVEL% equ 0 (
    call allure serve reports/allure-results
) else (
    echo Allure CLI not found in PATH. Raw results saved to reports\allure-results
)

pause
exit /b %TEST_EXIT_CODE%

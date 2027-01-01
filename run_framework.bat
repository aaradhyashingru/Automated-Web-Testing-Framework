@echo off
cd /d "%~dp0"
echo =======================================================
echo Starting Automated Web Testing Framework...
echo =======================================================

if exist ".venv\Scripts\activate.bat" (
    call .venv\Scripts\activate.bat
) else if exist "venv\Scripts\activate.bat" (
    call venv\Scripts\activate.bat
) else (
    echo Creating virtual environment...
    python -m venv .venv
    call .venv\Scripts\activate.bat
    if exist "requirements.lock" (
        pip install --require-hashes -r requirements.lock
    ) else (
        pip install -r requirements.txt
    )
)

echo Generating symbolic test data...
python testdata\create_testdata.py

echo.
echo [1/2] Running PyTest Test Suite...
echo -------------------------------------------------------
if exist "reports\allure-results" (
    rmdir /s /q "reports\allure-results"
)
pytest --alluredir=reports/allure-results %*
set "TEST_EXIT_CODE=%ERRORLEVEL%"

echo.
echo [2/2] Generating and Opening Allure Test Report...
echo -------------------------------------------------------
where allure >nul 2>&1
if %ERRORLEVEL% equ 0 (
    call allure open reports/allure-results
) else (
    echo Allure CLI not found in PATH. Raw results saved to reports\allure-results
)

exit /b %TEST_EXIT_CODE%

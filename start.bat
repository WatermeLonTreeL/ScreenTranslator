@echo off
setlocal
cd /d "%~dp0"

echo [ScreenTranslator] Checking Python dependencies...
python -m pip install -r requirements.txt
if errorlevel 1 (
    echo.
    echo Dependency installation failed. Please check Python and network settings.
    pause
    exit /b 1
)

echo [ScreenTranslator] Starting local source version...
python main.py
if errorlevel 1 (
    echo.
    echo ScreenTranslator exited with an error.
    pause
)
endlocal

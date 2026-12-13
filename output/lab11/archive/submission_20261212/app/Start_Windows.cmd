@echo off
cd /d "%~dp0"
where py >nul 2>nul
if not errorlevel 1 (
    py -3.12 -c "import sys; sys.exit(0 if sys.maxsize > 2**32 else 1)" >nul 2>nul
    if not errorlevel 1 (
        py -3.12 start.py %*
        pause
        exit /b
    )
)
where python >nul 2>nul
if not errorlevel 1 (
    python start.py %*
    pause
    exit /b
)
echo Install 64-bit Windows Python 3.12, then run this file again.
pause

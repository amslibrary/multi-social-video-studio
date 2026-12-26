@echo off
setlocal
cd /d "%~dp0"

if not exist ".env" (
    copy ".env.example" ".env" >nul
)

set "PY_EXE=%~dp0.venv\Scripts\python.exe"
if exist "%PY_EXE%" goto :run_server

echo [Setup] Creating isolated Python virtual environment...
where uv >nul 2>nul
if %errorlevel%==0 (
    uv venv .venv --python 3.11
    if errorlevel 1 uv venv .venv
    uv pip install -r app\requirements.txt --python "%PY_EXE%"
    goto :run_server
)

where py >nul 2>nul
if %errorlevel%==0 (
    py -3 -m venv .venv
) else (
    python -m venv .venv
)

if not exist "%PY_EXE%" (
    echo [ERROR] Python 3.10+ or uv was not found. Install Python or uv and run again.
    pause
    exit /b 1
)

"%PY_EXE%" -m pip install --upgrade pip
"%PY_EXE%" -m pip install -r app\requirements.txt

:run_server
echo [Start] Opening Multi-Social Video Studio at http://127.0.0.1:8765 ...
start "" http://127.0.0.1:8765
"%PY_EXE%" -m uvicorn app.main:app --host 127.0.0.1 --port 8765
pause

@echo off
setlocal
cd /d "%~dp0"
if defined VIRTUAL_ENV if exist "%VIRTUAL_ENV%\Scripts\python.exe" (
    set "GRIPLAB_PYTHON=%VIRTUAL_ENV%\Scripts\python.exe"
    goto run_environment
)
for %%D in (".venv" "..\.venv") do (
    if exist "%%~D\Scripts\python.exe" (
        set "GRIPLAB_PYTHON=%%~D\Scripts\python.exe"
        goto run_environment
    )
)
where py >nul 2>nul
if not errorlevel 1 (
    py -3 server.py %*
    if errorlevel 1 pause
    exit /b
)
if exist "%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe" (
    "%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe" server.py %*
    if errorlevel 1 pause
    exit /b
)
python server.py %*
if errorlevel 1 pause
exit /b

:run_environment
"%GRIPLAB_PYTHON%" server.py %*
if errorlevel 1 pause

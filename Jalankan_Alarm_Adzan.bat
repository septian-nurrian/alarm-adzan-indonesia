@echo off
cd /d "%~dp0"
where pythonw >nul 2>nul
if %ERRORLEVEL% EQU 0 (
    start "" pythonw "%~dp0alarm_adzan.py"
) else (
    python "%~dp0alarm_adzan.py"
)

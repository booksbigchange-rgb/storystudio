@echo off
setlocal
set "ROOT=%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -Command "& { . '%ROOT%launchers\environment.ps1'; $py='%ROOT%engine\.venv\Scripts\python.exe'; & $py -m unittest '%ROOT%tests\test_recovery.py'; if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }; & $py '%ROOT%tests\recovery_gui_integration.py'; exit $LASTEXITCODE }"
exit /b %ERRORLEVEL%

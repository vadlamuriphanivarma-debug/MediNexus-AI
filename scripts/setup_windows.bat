@echo off
cd /d "%~dp0.."
py -3.11 -m venv .venv || exit /b 1
.venv\Scripts\python.exe -m pip install -r requirements.txt || exit /b 1
cd frontend
call npm.cmd install || exit /b 1
echo Install complete. Run backend and frontend in separate VS Code terminals.

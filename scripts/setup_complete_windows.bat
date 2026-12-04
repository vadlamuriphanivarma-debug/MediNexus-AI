@echo off
cd /d "%~dp0.."
call scripts\setup_windows.bat || exit /b 1
call scripts\setup_real_roads_windows.bat
if errorlevel 1 (
  echo WARNING: Real OpenStreetMap download failed. Setup will continue without outdoor routing.
  echo Retry later with RETRY_OSM_ROADS.bat.
)
.venv\Scripts\python.exe -m pytest backend/tests backend/test_engine.py -q || exit /b 1
cd frontend
call npm.cmd run build || exit /b 1
echo Setup and checks complete. Start backend and frontend separately.

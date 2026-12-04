@echo off
cd /d "%~dp0.."
if not exist ".venv\Scripts\python.exe" (
 echo ERROR: Create a .venv in the project root first.
 exit /b 1
)
".venv\Scripts\python.exe" -m pip install -r requirements-osm.txt || exit /b 1
".venv\Scripts\python.exe" scripts\prepare_osm_data.py || exit /b 1
".venv\Scripts\python.exe" scripts\verify_real_roads.py || exit /b 1
echo Real-world routing setup complete. Restart the backend.

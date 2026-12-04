@echo off
setlocal EnableExtensions
cd /d "%~dp0"
title MediNexus AI - Launcher
set "PY=.venv\Scripts\python.exe"
set "STEP=Checking prerequisites"
where node.exe >nul 2>&1 || goto missingnode
where npm.cmd >nul 2>&1 || goto missingnode
if not exist "%PY%" (
    py -3.11 -c "import sys" >nul 2>&1 || goto missingpython
    py -3.11 -m venv .venv || goto fail
)
if /i "%~1"=="--repair" goto setup
if not exist ".medinexus_setup_ok" goto setup
if not exist "frontend\node_modules\.bin\vite.cmd" goto setup
"%PY%" -c "import fastapi, uvicorn, mesa, osmnx, pytest, httpx" >nul 2>&1 || goto setup
"%PY%" scripts\verify_real_roads.py >nul 2>&1
if errorlevel 1 echo WARNING: Real OSM road data is not installed. The app will start, but outdoor ambulance routing will stay disabled.
goto launch

:setup
if exist ".medinexus_setup_ok" del /q ".medinexus_setup_ok"
set "STEP=Installing Python dependencies"
"%PY%" -m pip install --upgrade --disable-pip-version-check --retries 5 --timeout 60 pip || goto fail
"%PY%" -m pip install --disable-pip-version-check --retries 5 --timeout 60 -r requirements.txt -r requirements-osm.txt || goto fail
set "STEP=Preparing real Bengaluru roads"
"%PY%" scripts\verify_real_roads.py >nul 2>&1
if errorlevel 1 (
    echo.
    echo Attempting to download genuine Bengaluru road data from OpenStreetMap...
    "%PY%" -u scripts\prepare_osm_data.py
    if errorlevel 1 (
        echo.
        echo WARNING: OpenStreetMap download failed or timed out.
        echo MediNexus AI will continue in DEMO mode without outdoor road routing.
        echo No artificial road network will be created.
        echo Try another network (mobile hotspot) and run RETRY_OSM_ROADS.bat.
    ) else (
        "%PY%" scripts\verify_real_roads.py
        if errorlevel 1 echo WARNING: The downloaded road dataset did not pass verification. Outdoor routing remains disabled.
    )
)
set "STEP=Running backend tests"
"%PY%" -m pytest backend/tests backend/test_engine.py -q || goto fail
set "STEP=Installing and building frontend"
pushd frontend
call npm.cmd install
if errorlevel 1 (popd & goto fail)
call npm.cmd run build
if errorlevel 1 (popd & goto fail)
popd
>".medinexus_setup_ok" echo Setup verified.

:launch
set "STEP=Checking ports"
powershell -NoProfile -Command "$p = @(Get-NetTCPConnection -State Listen -LocalPort 8000,5173 -ErrorAction SilentlyContinue); if ($p.Count -gt 0) { Write-Host 'Port 8000 or 5173 already in use. Stop existing servers first.'; exit 1 }" || goto fail
set "STEP=Starting backend"
start "MediNexus Backend" cmd /k "call scripts\run_backend_windows.bat"
powershell -NoProfile -Command "for ($i=0; $i -lt 60; $i++) { try { $r=Invoke-RestMethod 'http://127.0.0.1:8000/api/health' -TimeoutSec 2; if ($r.status -eq 'ok' -and ($r.graph_mode -eq 'OPENSTREETMAP_OSMNX' -or $r.graph_mode -eq 'OSM_ROAD_DATA_REQUIRED')) { if ($r.graph_mode -eq 'OSM_ROAD_DATA_REQUIRED') { Write-Host 'Backend started in DEMO mode: real OSM roads are not installed; outdoor dispatch is disabled.' }; exit 0 } } catch {}; Start-Sleep -Seconds 1 }; exit 1" || goto fail
set "STEP=Starting frontend"
start "MediNexus Frontend" cmd /k "cd /d frontend && npm.cmd run dev -- --port 5173 --strictPort"
powershell -NoProfile -Command "for ($i=0; $i -lt 45; $i++) { try { if ((Invoke-WebRequest 'http://localhost:5173' -UseBasicParsing -TimeoutSec 2).StatusCode -eq 200) { exit 0 } } catch {}; Start-Sleep -Seconds 1 }; exit 1" || goto fail
start "" "http://localhost:5173"
echo MediNexus AI is running. Keep the two server windows open.
echo To stop, press Ctrl+C in each server window.
exit /b 0

:missingnode
echo ERROR: Install Node.js LTS with npm, then reopen this launcher.
echo Installer command: winget install -e --id OpenJS.NodeJS.LTS
goto fail
:missingpython
echo ERROR: Install Python 3.11, then reopen this launcher.
echo Installer command: winget install -e --id Python.Python.3.11
goto fail
:fail
echo.
echo FAILED: %STEP%
echo Read the error above. Check internet/proxy/firewall settings. Real OSM road downloads can be retried with RETRY_OSM_ROADS.bat.
echo If server windows opened, stop them before retrying.
pause
exit /b 1

@echo off
setlocal EnableExtensions
cd /d "%~dp0"
title MediNexus AI - Install OpenStreetMap Roads
set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" (
  echo ERROR: Python environment is missing.
  echo Double-click RUN_MEDINEXUS.bat once to install the application first.
  pause
  exit /b 1
)
echo.
echo ============================================================
echo  MediNexus AI - REAL OPENSTREETMAP ROAD DATA INSTALLER
echo ============================================================
echo.
echo Step 1/3: Installing OSMnx and its dependencies...
"%PY%" -m pip install --disable-pip-version-check --retries 5 --timeout 60 -r requirements-osm.txt
if errorlevel 1 goto pipfailed
echo.
echo Step 2/3: Downloading genuine Bengaluru road data...
echo This can take several minutes. Please keep this window open.
"%PY%" -u scripts\prepare_osm_data.py
if errorlevel 1 goto downloadfailed
echo.
echo Step 3/3: Verifying the installed road network...
"%PY%" scripts\verify_real_roads.py
if errorlevel 1 goto verifyfailed
echo.
echo ============================================================
echo SUCCESS: Real OSM road data is installed and verified.
echo Close the old backend window and run RUN_MEDINEXUS.bat again.
echo ============================================================
pause
exit /b 0

:pipfailed
echo.
echo ERROR: OSMnx could not be installed by pip.
echo Check internet access, proxy/firewall settings, and Python 3.11.
echo Then run this file again.
goto failed
:downloadfailed
echo.
echo ERROR: Road download failed. Read the server/network details above.
echo Try another network (for example, a mobile hotspot), then retry.
echo No fake road data was created and existing files were not overwritten.
goto failed
:verifyfailed
echo.
echo ERROR: The downloaded road data did not pass verification.
goto failed
:failed
echo.
pause
exit /b 1

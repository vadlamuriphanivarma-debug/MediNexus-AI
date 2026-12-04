# MediNexus AI 2.0 — Smart Emergency Coordination

**B.Tech Fundamentals of Artificial Intelligence — team project**

**Phanindra Varma - BL.SC.U4AIE25254**

**Dhanush Naidu - BL.SC.U4AIE25241**

**Keerthan Reddy - BL.SC.U4AIE25208**

MediNexus AI is an educational city-to-hospital emergency-response simulation featuring a modern React dashboard, Leaflet/OpenStreetMap map tiles, publicly published Bengaluru hospital coordinates, a required local OpenStreetMap road graph, custom A* and Dijkstra search, ambulance movement on graph edges, multi-agent hospital resource scheduling, and a six-floor **synthetic** hospital digital twin.

> ⚠ **Educational simulation only.** Not an ambulance dispatch service, triage tool, live traffic feed, or representation of actual hospital capacity. The screenshots in `docs/ui_reference/` are DESIGN REFERENCES; their numbers are not measured results.

## Windows setup — VS Code (PowerShell)

Install **Python 3.11** and **Node.js 20+**. Open the `MediNexus-AI` folder in VS Code.

**Terminal 1 — Backend** (project root):

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload --port 8000
```

**Terminal 2 — Frontend** (project root):

```powershell
cd frontend
npm.cmd install
npm.cmd run dev
```

Open http://127.0.0.1:5173 and API docs http://127.0.0.1:8000/docs .

> If `py -3.11` does not work, install Python 3.11 or use a compatible `py -3.12` interpreter. If PowerShell blocks npm scripts, use `npm.cmd` instead.

### Very important — download the **REAL road graph**

The ZIP includes public hospital coordinates, but **not the actual OSM road graph** because external OSM downloads were unavailable when packaging. **No synthetic routes are offered.** Until the real OSM graph is imported, dispatch and outdoor routing are disabled rather than producing incorrect straight-line paths.

To activate **actual Bengaluru driving roads** (internet required on your computer), double-click `RETRY_OSM_ROADS.bat` from the extracted project folder. It installs OSMnx, tries multiple public Overpass servers with retries, downloads the genuine road network, and verifies the result. Then close/restart the backend by running `RUN_MEDINEXUS.bat` again.

You can also run the steps manually from PowerShell:

```powershell
.\.venv\Scripts\python.exe -m pip install --retries 5 --timeout 60 -r requirements-osm.txt
.\.venv\Scripts\python.exe -u scripts\prepare_osm_data.py
.\.venv\Scripts\python.exe scripts\verify_real_roads.py
```

The downloader saves `datasets/real_world/bengaluru_roads.graphml` and `bengaluru_roads.json` only after the downloaded graph passes basic size checks. It retries several public Overpass endpoints and preserves any previously installed dataset if a download fails. If every endpoint is unreachable, try a mobile hotspot or another network; VPNs, proxies, firewalls, and temporary Overpass outages can block downloads. After restart the dashboard should report **OPENSTREETMAP_OSMNX**. Only then does city emergency creation and outdoor dispatch become available.

## Linux commands

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m uvicorn backend.main:app --reload --port 8000
```

Second terminal: `cd frontend && npm install && npm run dev`.

## Hospital Floor 2 reference plan

The Hospital Map page now provides a designed digital-twin view for **all six floors**. Use the Hospital / Facility selector to switch between listed facilities; the selected facility changes the illustrative floor-plan presentation, and the Floor selector switches between Ground, Diagnostics & OPD, Inpatient & Specialty, ICU & Operating Theatres, General Wards, and Administration & Storage. The same facility-specific transform is applied to rooms, route lines, and agent markers. Select a destination room and choose **Plan Accessible Route** to display the calculated route, origin, and destination. Route reachability, cost, and explored-cell metrics are calculated by the existing six-floor grid graph in `backend/indoor.py`. **Important:** the listed hospitals are real-world geographic locations, but their indoor plans are not supplied/verified architectural drawings. All six indoor layouts and facility variations are illustrative synthetic demo plans; selecting a different hospital changes the visual variant, not an independently verified real building blueprint or its actual room arrangement.

## App pages (matching approved UI reference)

1. **Dashboard** — large street map, emergency and hospital KPIs, dispatch action, events.
2. **Ambulance Routes** — click map to choose an incident, dispatch ambulance, show separate road segments, simulate road closure and dynamic replanning.
3. **Hospital Map** — six floors with labeled rooms, wards, ICU, OT, lifts/stairs, accessible cross-floor graph routing. Ground-floor staff simulation shown on floor 0.
4. **Agents** — eight agent categories, live staff states, ambulance positions, event messages.
5. **Emergencies** — outdoor and indoor emergency creation, priorities and queue.
6. **Resources** — per-hospital simulated capacity and individual resource reservations.
7. **Analytics** — custom A* versus Dijkstra comparison, recorded response metrics, decision events, SQLite history.

## Faculty demonstration

1. Open the **Ambulance Routes** page. Confirm graph mode **OPENSTREETMAP_OSMNX** if you imported real roads.
2. Click within the Bengaluru map and create a HIGH/CRITICAL synthetic incident.
3. Select the incident and click **Dispatch Route**. The backend computes custom A* routes from available ambulances and to eligible hospitals.
4. Click **Run Simulation** and watch the ambulance move one road graph node per tick.
5. Click **Close Next Road & Replan** to insert a simulated closure and recalculate the route.
6. Upon simulated hospital arrival, an internal emergency is created automatically and hospital scheduler allocates doctor/nurse/resource.
7. Open **Hospital Map** and view the six-floor structure; route from ground-floor entrance to a selected floor room.
8. Create an **Indoor Emergency** and observe ground-floor staff moving; inspect agent and resource changes.
9. Open **Analytics**, run both algorithms on the same graph, inspect timing, node expansions and matching optimal cost.

**Caution:** outdoor graph edge movement advances one node per simulation tick, *not* seconds of physical elapsed time. City duration in the route results is an estimated free-flow graph cost, not the movement tick count.

## Tests

```powershell
.\.venv\Scripts\python.exe -m pytest backend/tests -q
.\.venv\Scripts\python.exe -m pytest backend/test_engine.py -q
cd frontend
npm.cmd run build
```

## Data provenance and limitations

See `datasets/DATASET_SOURCES.md` for exact source URLs and differentiation between public geography and synthetic operations. All six hospital floor plans are fictional; **they are not floor plans of the listed real Bengaluru hospitals**. Staffing, beds, patient events, priorities, ambulance positions, treatment, and simulated performance metrics are synthetic. The indoor hospital agent simulation continues to operate on the original ground-floor grid; the six-floor cross-floor route calculation is separate from live staff movement. The elevator/corridor/ambulance/resource/scheduler agent **types** are represented, but not all have independent sophisticated Mesa behavior. No user authentication. SQLite stores emergency/event history, not a full live-state snapshot after restart.

## Project architecture

```
React + React Leaflet / Vite
         |
FastAPI authoritative simulation endpoints
         |-------------------------|
CityOperations               Hospital Mesa model
custom weighted A*           20x20 indoor A*
public hospital lat/lon      8 agent types
OSM road graph (after import) staff and resources
         |                         |
         +------- indoor handoff --+
                   |
              SQLite history
```

## Academic note

A* and Dijkstra both return the same optimal cost on the same reachable graph (non-negative weights, admissible heuristic). Differences in routes with identical cost may occur due to tie breaking. All UI metrics must come from actual simulation state, not from the illustrative design screenshots.


## Road geometry accuracy update

This release specifically replaces the misleading synthetic grid route. The app now refuses to calculate outdoor routes without an actual OSM road extract, and displays exact OSM edge geometry after import. Blue = ambulance to incident; green = incident to hospital. After a simulated road closure, the selected stage route is updated from the actual replanned route rather than showing the stale original. These are real OSM street geometries, **not identical to proprietary Google Maps routes or live-traffic navigation**.

**OSM download is required once on your own computer.** The installer prints each Overpass endpoint error to help diagnose connectivity. If all endpoints fail, try another network and double-click `RETRY_OSM_ROADS.bat` again. Internet access for map tiles is needed to see the basemap; the application never fabricates a road graph.

## Revised release
See [release audit](docs/RELEASE_AUDIT.md) for changes, remaining limitations and Windows complete setup. Run `scripts\setup_complete_windows.bat` from the project root before the demonstration. The real road data must be imported locally.


# One-click Windows launch

Extract the entire ZIP. Open MediNexus-AI and double-click RUN_MEDINEXUS.bat, or run `.\RUN_MEDINEXUS.bat` in VS Code PowerShell. Python 3.11 and Node.js with npm are prerequisites. First launch requires internet for dependencies and real OpenStreetMap roads. The launcher checks the road dataset, runs backend tests, builds the frontend, starts both servers and opens the browser. Later launches reuse the verified setup. To reinstall dependencies and repeat tests/build, run `.\RUN_MEDINEXUS.bat --repair`. Stop both server windows with Ctrl+C before relaunching. If a step fails, the launcher stops and displays the error; no synthetic road replacement is used. Windows execution and network downloads were not tested in the Linux packaging environment.

## Updated hospital floor-plan experience

The Hospital Map now renders a detailed plan for each of the six synthetic floors. Floor 2 uses the supplied inpatient/specialty-care reference image (`frontend/public/hospital-floor-2.webp`); Floors 0, 1, 3, 4 and 5 use floor-specific SVG plans generated from the corresponding JSON room datasets. Plans include department labels, room identifiers, corridors, transport core (lifts/stairs), shared facilities and a route overlay. The floor selector and quick-select tiles both switch floors, and selecting a room from the department list updates the destination.

Selecting a different hospital/facility changes the plan presentation (orientation and visual theme) for the selected facility. These are illustrative facility variants built from the same synthetic six-floor dataset and shared 20×20 navigation graph. They are **not** verified architectural drawings of the named hospitals. Hospital-specific blueprints and independent indoor routing graphs would need to be supplied or integrated separately for each facility.

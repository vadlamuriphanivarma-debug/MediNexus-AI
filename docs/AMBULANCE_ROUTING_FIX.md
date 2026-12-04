# Ambulance routing — road-accurate patch

The requested update changes **only outdoor road pathfinding and route display**. The command center, hospital six-floor maps, agents, resources, and analytics remain in place.

## The original defect

The previous release silently used a geometric demonstration grid when the real OpenStreetMap road extract was absent. Straight segments were visually overlaid on real OSM map tiles, which looked like invalid navigation through buildings.

## What was changed

1. Removed the synthetic street graph fallback from production outdoor pathfinding. A missing or broken OSM extract now blocks city route requests with a clear error.
2. Continued to use custom A* on directed OSM roads with edge travel-time weights; Dijkstra remains the comparison baseline.
3. Route polylines are constructed from every selected **OSM edge's full geometry** (curves and turns), not merely the intersections or straight marker connectors.
4. The active route now reflects recalculation after a simulated closure rather than showing only the initial route.
5. The interface explicitly identifies missing road data and disables dispatch until an OSM extract is available.
6. Added a verification script that checks search cost parity and detailed geometry endpoints on the real downloaded graph.

## One-time real road import (Windows VS Code, project root)

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-osm.txt
.\.venv\Scripts\python.exe scripts\prepare_osm_data.py
.\.venv\Scripts\python.exe scripts\verify_real_roads.py
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload --port 8000
```

The import needs Internet connectivity and may take a while depending on Overpass availability. Restart the FastAPI backend after importing. The frontend is run independently through `cd frontend; npm.cmd install; npm.cmd run dev`.

## Data provenance

Road data: OpenStreetMap contributors, downloaded using OSMnx and saved as `datasets/real_world/bengaluru_roads.json` plus GraphML. These two generated files are **not included** in the supplied ZIP because the build environment could not access the OSM download server. Their paths are created on your PC by the included script. Hospital names/coordinates are from existing supplied dataset. All availability, ambulance positions, priorities, and hospital floorplans are simulated.

## Limitations

- Google Maps visual style and routing algorithms are proprietary. This project uses OSM as the map and street-geometry source; it does not reproduce Google's live traffic predictions.
- The current GPS/incident positions are simulated and snapped to the nearest graph node, not necessarily an actual hospital emergency entrance. Validate these locations before any real-world usage.
- Road names displayed are extracted from OSM; some segments have no road name.
- The current movement model advances one graph node per simulation tick. The drawn line follows OSM geometry, but smooth speed-based animation between points is a separate enhancement.
- This is an academic simulation and must never be used to dispatch real ambulances.

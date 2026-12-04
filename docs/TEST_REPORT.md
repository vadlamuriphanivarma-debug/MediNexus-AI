# Automated checks

Ran in the provided Python development environment with `python -m pytest backend/tests backend/test_engine.py -q`:

**12 passed** (backend algorithms, indoor cross-floor graph, full city→hospital workflow, SQLite/API, reservations, block and rerouting). The backend API was exercised via FastAPI TestClient.

Frontend JSX was syntax-parsed with the installed TypeScript compiler (0 syntax diagnostics).

**Not verified here:** npm install, Vite production build, Windows commands, OSM download script running against live Overpass, actual public map tile rendering, and manual browser interactions. Node package registry and Overpass access were blocked in this environment. They require confirmation on the user's computer.

The seven source-repository ZIPs were used as references in earlier planning. No repository code was copied directly in this upgraded implementation.


## November 30 road-geometry patch
- 14 Python unit/integration tests passed locally (`python -m pytest backend/tests backend/test_engine.py -q`).
- New tests cover rejection of missing real road data and curved road edge geometry using test-only fixtures.
- Could not run the real OSM download: this build environment cannot access external OSM servers. Run the bundled `scripts/verify_real_roads.py` after local import.
- Frontend production build not executed successfully because `node_modules` are not installed in this environment. Run `npm.cmd install` and `npm.cmd run build` on your PC.

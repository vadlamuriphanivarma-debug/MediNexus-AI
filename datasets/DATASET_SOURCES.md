# MediNexus AI datasets — source registry

## Data bundled in the ZIP

| File | Origin | Reality | Purpose |
| --- | --- | --- | --- |
| `real_world/bengaluru_hospitals.csv` | Public institution/government/directory and OSM-derived published coordinates | REAL facility names and reported geo coordinates; NOT current operational validation | Outdoor markers and hospital selection |
| `real_world/hospital_locations.geojson` | Converted from hospital CSV | REAL geography | Map markers |
| `real_world/hospital_access_points.geojson` | Empty | No verified entrances included | Do **not** infer entrances from facility centroid |
| `simulation/ambulances.csv` | Generated with explicitly synthetic starting coordinates | SYNTHETIC | Fleet simulation |
| `simulation/emergencies.csv` | Seeded scenario generator | SYNTHETIC | Reproducible scenarios |
| `simulation/staff.csv` | Synthetic simulated staff | SYNTHETIC | Agent initialization examples |
| `hospital/floor_0.json` ... `floor_5.json` | Designed for this educational project | SYNTHETIC | Detailed six-floor visual digital twin |
| `hospital/hospital_structure.json` | Custom | SYNTHETIC | Building metadata |
| `bengaluru_roads.json` after import | OSMnx/OSM (not bundled here due network restrictions) | REAL | Custom A* and Dijkstra on OSM directed road network |

### Sources for verified *published* coordinates

- St John's Medical College Hospital (2021 government facility list): https://cdnbbsr.s3waas.gov.in/s3850af92f8d9903e7a4e0559a98ecc857/uploads/2021/03/2021030186.pdf
- Sakra World Hospital (OpenStreetMap mapped feature, way 631580848): https://mapcarta.com/W631580848
- Narayana Multispeciality Hospital HSR, Primus Hospitals HSR, Cloudnine Hospital Bellandur (hospital directory): https://dredge-india.com/files/vidal-hosp-list.pdf
- Rainbow Children's Medicare (2021 government facility list): same government PDF, **location should be re-verified**.

The coordinate sources have different ages. Facilities may have moved, renamed, or changed operating status. The program **does not claim real-time or verified emergency department availability**. Actual simulated hospital capacities are marked synthetic.

## Road network — IMPORTANT

**The release does not contain a downloaded real OSM road extract.** This build environment could not reach OSMnx/Overpass services to obtain it. Outdoor routing remains disabled until a real road extract is imported. Artificial graphs are used only in automated tests.

To download **genuine drivable road geometry** on a machine with internet access:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-osm.txt
.\.venv\Scripts\python.exe scripts\prepare_osm_data.py
```

This saves `datasets/real_world/bengaluru_roads.graphml` and `datasets/real_world/bengaluru_roads.json`. Restart FastAPI; the backend reads the real JSON and switches to `OPENSTREETMAP_OSMNX`. In that mode the route engine uses **custom A* and Dijkstra on OSM directed edges**. The scripts do not silently replace failed OSM download requests with synthetic roads.

OpenStreetMap data &copy; OpenStreetMap contributors, ODbL 1.0: https://www.openstreetmap.org/copyright . OpenStreetMap raster tiles require internet, are not for bulk download, and are subject to https://operations.osmfoundation.org/policies/tiles/ .

Travel-time weights are OSMnx-estimated free-flow estimates, **not live traffic**. Traffic/congestion adjustments, if later added, must be labelled simulated. Do not infer emergency entrances from hospital centroids or routing snap points. This project is not a medical or emergency dispatch system.

# System architecture and workflow

```mermaid
flowchart LR
    Browser[React UI + Leaflet OSM tiles] --> API[FastAPI REST]
    API --> City[CityOperations: A* / Dijkstra, dispatch, simulated fleet]
    API --> Indoor[Hospital: multi-agent scheduler, staff movement, resource allocation]
    API --> Floors[Six-floor synthetic navigation graph]
    City --> OSM[Local OSMnx graph, downloaded once]
    City --> Handoff[Hospital arrival event]
    Handoff --> Indoor
    API --> DB[(SQLite history)]
```

Route graph provenance switches between real `OPENSTREETMAP_OSMNX` after import and explicit fallback `SYNTHETIC_DEMO_GRAPH`. Leaflet tiles are real online map display in either case. **Online map tiles do not automatically mean real road routing!**

## State consistency
All dispatch, position updates, staff allocations and route costs are authored by FastAPI. The frontend polls state and advances the simulation only after pressing Run. Simulated emergencies are not medically classified.

## Detailed handoff
POST city incident → route candidate ambulances → reserve simulated hospital bed → assign ambulance → walk directed road edges one simulation tick at a time → patient pickup stage → reach selected hospital → `INDOOR_HANDOFF` event → create in-hospital emergency → select staff and resource → compute original grid route → staff movement → completion → release equipment and save history.

## Floor model
Floor 0..5 contain color-coded rooms, cardiology, neurology, wards, ICU, operating rooms and administration. Cross-floor route algorithm permits elevator (cost 4 per floor) or stairs (cost 7 per floor). Accessible mode prohibits stairs. These are schematic synthetic coordinates, not real building measurements.

# MediNexus AI — Project Report (technical submission draft)

## Abstract
MediNexus AI models a two-stage emergency response process for a simulated urban environment in Bengaluru. Publicly published hospital latitude/longitude records provide real geographical facility locations. The UI displays OpenStreetMap map tiles. With an OSMnx road extract installed, custom A* and Dijkstra find routes over directed drivable street edges weighted by estimated free-flow travel time. A simulated ambulance is assigned based on route cost and hospital suitability; when its simulated travel finishes, a hospital emergency is created and a Mesa-based staff/resource coordinator handles the indoor response. An interactive six-floor synthetic building digital twin shows departments, rooms, staircases and elevators and supports cross-floor path planning. Dashboard KPI values are computed from simulation state, not mockup values.

## Problem
Single-stage shortest-path solutions do not address competing emergencies, agent availability, equipment constraints, and dynamic obstructions. MediNexus AI demonstrates how route planning and multi-agent scheduling can be combined into a coherent simulator.

## Objectives
- Explain and implement informed search (A*) and a Dijkstra baseline.
- Operate on real road-network data when OSM import is completed.
- Demonstrate coordinated simulated ambulance and hospital staff actions.
- Prevent double reservations of scarce equipment.
- Replan paths when simulated road segments or hospital corridors become blocked.
- Produce auditable explanations and measured experimental results.

## Architecture
React/Vite frontend → FastAPI routes → CityOperations graph routing + Hospital agent simulation → SQLite history. City route costs are seconds. City movement advances one graph node per tick and is not a real-world speed simulation. Hospital movement uses 20×20 ground-floor ticks. Six-floor accessible navigation is a separate graph.

## AI methods
- A*: `f(n)=g(n)+h(n)` on weighted directed graph; `h(n)` uses straight-line distance divided by conservative 300 km/h speed bound for admissibility. Indoor single-floor A* uses Manhattan distance; cross-floor routing uses Dijkstra to ensure valid elevator/stair costs.
- Dijkstra: same graph and nonnegative weights, no heuristic.
- Scheduling: priority order (CRITICAL, HIGH, MEDIUM, LOW) or first-come-first-served.
- Hospital ranking: lowest synthetic weighted score of estimated travel minutes, availability penalty and simulated workload.
- Agents: Patient, Doctor, Nurse, Ambulance, Resource, Elevator, Corridor/Obstacle and Scheduler classes are represented. Doctor/nurse movement and central scheduler/resource logic are implemented. Some other roles are illustrative or operate through dedicated service objects rather than fully independent agent policies.

## PEAS
| Component | MediNexus AI simulation |
|---|---|
| Performance | Response ticks, route cost, nodes expanded, resource utilization, completion, reroutes |
| Environment | Public city road data (after import), synthetic ambulance positions, synthetic six-floor hospital |
| Actuators | Assign staff, reserve equipment, dispatch ambulance, move along graph, add closures, compute routes |
| Sensors | Synthetic emergency locations/priorities, agent status, positions, resource availability, blocked edges |

## Data and privacy
All patient cases, priority labels, staffing, live ambulance positions, bed counts, departments/floor geometry and outcomes are simulated. No real clinical information is used. Hospital coordinates are based on published datasets and require current field verification for real-world use. OpenStreetMap road network is obtained by a one-time `scripts/prepare_osm_data.py` import; a deliberately labeled SYNTHETIC_DEMO_GRAPH fallback exists if real data are not yet downloaded. This is NOT an operational dispatch system.

## Experiment ideas
1. Custom A* vs Dijkstra cost equality and number of expanded nodes on an identical OSM road graph.
2. Synthetic road closure before and after replanning (path cost difference).
3. Priority vs FCFS scheduling with identical synthetic arrival streams.
4. Resource shortage: multiple emergencies request the same resource while reservation capacity is limited.

Never replace real measurements with the illustrative values shown in the UI design-reference screenshots.

## Current known limitations
- Cannot claim operational 'live' traffic, live hospital capacity or validated facility entrances.
- No actual private hospital interior dataset; six-floor plan is fictional.
- Active ground-floor agent movement uses existing original 20×20 engine; routes across six floors are independently calculated rather than animated by staff agents.
- Some agent types are representations, not autonomous rich Mesa policies.
- Backend real road graph must be downloaded on a networked machine.
- SQLite persists emergency/event history, not fully restorable live model checkpoints.
- No authentication or clinical safety validation.

## References
1. OSMnx documentation: https://osmnx.readthedocs.io/en/latest/getting-started.html
2. OpenStreetMap ODbL / attribution: https://www.openstreetmap.org/copyright
3. HOTOSM Health Facilities: https://data.humdata.org/dataset/hotosm_ind_health_facilities
4. Official St John's hospital information: https://www.stjohns.in/hospital/our-story
5. Dataset provenance in `datasets/DATASET_SOURCES.md`.

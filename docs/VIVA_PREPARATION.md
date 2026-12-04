# MediNexus AI — Viva preparation

**1. Where is AI used?** Custom A* informed search, priority scheduling, multi-agent staff/resource coordination and explainable choices.

**2. Is there a trained ML model?** No. It is an agent-based planning/search application and does not need a large supervised dataset.

**3. What is A*?** It minimizes g(n)+h(n) with an admissible heuristic. On the indoor grid h is Manhattan distance; on real road data a conservative lower bound is straight-line distance / maximum plausible speed.

**4. What is the Dijkstra baseline?** Shortest paths without a heuristic. Both give the same optimal cost on nonnegative weights when A*'s heuristic is admissible.

**5. Which datasets are real?** Published hospital names/coordinates. The real directed road graph becomes available after an OSMnx download. The map tiles displayed by Leaflet are real OSM tiles when online.

**6. Which datasets are simulated?** All patients, emergencies, priorities, ambulances, staff, hospital capacities and floor plans.

**7. What are the eight agent roles?** Patient, Doctor, Nurse, Ambulance, Resource, Elevator, Corridor/Obstacle and Scheduler. Some have only modeled state/logic, not sophisticated autonomous policies.

**8. How do road closures work?** They block a directed edge in the routing graph; active routes are recomputed on the modified graph.

**9. What is PEAS?** Performance measure, Environment, Actuators, Sensors. See `PROJECT_REPORT.md`.

**10. How is double reservation prevented?** Only AVAILABLE resources are eligible for selection; assignments immediately change status to RESERVED before another pending request is scheduled.

**11. Is the hospital floor plan authentic?** No. It is a synthetic six-floor digital twin that demonstrates connected geometry and accessible routes.

**12. How can ambulance navigation run on real roads?** Run OSMnx import, save local directed graph, restart backend; A* then follows real OSM road geometry. In offline demonstration mode the router is explicitly a synthetic lattice.

**13. What is a simulation tick?** A discrete state update. It is not the same as one real second. Road travel-time cost is separately estimated using weighted edge data.

**14. What are limitations?** No live traffic/bed counts/dispatch, map tiles need network, no real private floorplans, multi-floor movement is calculated but not animated by staff agents.

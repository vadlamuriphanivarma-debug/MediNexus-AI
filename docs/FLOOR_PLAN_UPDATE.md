# Hospital floor-plan update

- All six hospital floors (Ground/0 through Floor 5) now use the same detailed, floor-specific SVG floor-plan renderer.
- Each floor displays its own room names and IDs, room blocks, doors, corridor network, lifts/stairs, shared facilities and navigation markers.
- The separate Floor 2 reference-image branch has been removed, so all floors follow one consistent rendering approach.
- The old Floor 2 reference image contained a pre-drawn green route line; it is no longer displayed. Route overlays are generated dynamically by the application only when a route is active.
- Six quick-select floor tiles remain alongside the floor dropdown.
- Department entries remain clickable and select the navigation destination.
- Facility selection changes the visual plan orientation/theme and clears the old destination/route.
- The selected facility/floor is identified above the plan.

## Data limitations

All indoor layouts remain illustrative/synthetic. The real-world hospital directory supplies geographic facility records, not verified indoor blueprints. Facility variants currently share the project's common synthetic indoor routing graph; do not represent them as actual building plans.

## Live doctor / nurse route visibility

- The Hospital Map now reads each assigned doctor's or nurse's live `pos` and remaining `path` from `/api/simulation/state`.
- For active assignments, it joins the current position to the remaining A* path and draws that route on the ground-floor SVG, using a high-contrast white outline plus a blue doctor line or purple nurse line.
- The route endpoint is marked, and the map legend identifies both staff-to-patient routes. The existing manual accessible-route overlay remains separate.
- These live staff routes are shown on Ground Floor only, matching the current simulation engine; the cross-floor route planner remains a separate demonstration.

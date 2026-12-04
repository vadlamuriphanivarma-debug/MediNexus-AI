# MediNexus AI — revised release audit

This release preserves the original seven-page React application and real-road-only routing policy. Educational simulation only; not a clinical service.

## Implemented
- Unreachable routes no longer trigger false pickup/arrival. Explicit blocked status; reopen roads to recover.
- Recompute hospital route on pickup and road changes. Compare optimal costs only when both searches succeed.
- Simulated medical resource capacity eligibility and reservations; release on cancellation/completion.
- Travel-time-based movement along road geometry (60 simulated seconds per tick; replan resets to last reached graph node). This is accelerated simulation, not live GPS or traffic.
- Cancel pre-pickup emergencies; road reopening controls; corrected active count without duplicate handoffs.
- Server-owned automatic simulation clock, with explicit manual step still allowed while paused. Run one backend worker.
- Session-separated historical case records, city event persistence, stronger graph loading and coverage validation.
- Fixed stale staff arrival flag on indoor replanning. Added regression tests and complete Windows setup script.

## Verification and limitations
- Original 14 tests plus 4 new regression tests: 18 passed in the local Python environment (Mesa fallback). Road tests use artificial fixtures only, not real streets.
- Real OSM data is NOT bundled: network DNS failed for Overpass. Run the supplied import and verification scripts on an internet-connected computer before submission. No synthetic road data has been substituted.
- npm offline installation failed because @vitejs/plugin-react was not cached. Frontend production build, browser interactions and Mesa-enabled execution remain unverified. npm install on the user's computer will generate a lockfile.
- Still uses one shared indoor response engine and separate six-floor route planner. Independent hospital engines and multi-floor staff movement are not implemented. Live state restoration, full modularization, live traffic, authentication, priority auto-dispatch, reassignment, additional optional features and verified hospital entrance/coordinate updates are not implemented. History survives restart but the live simulation does not.
- Existing UI reference images are design references, not newly captured screenshots. Existing reports describe the original project; use this audit for current release behavior.

## Windows setup
Extract ZIP. Open MediNexus-AI in VS Code. Install Python 3.11 and Node.js if missing. From project root run `scripts\setup_complete_windows.bat` (internet required). Then in separate terminals run `scripts\run_backend_windows.bat` and `scripts\run_frontend_windows.bat`. Open http://localhost:5173. Check http://localhost:8000/api/health for OPENSTREETMAP_OSMNX. If import fails, do not claim real-road demo readiness.

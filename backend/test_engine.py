from .engine import Hospital,route

def test_shortest_path():
    a=route([2,2],[17,17]);b=route([2,2],[17,17],algorithm="dijkstra")
    assert a["status"]=="ok" and a["cost"]==b["cost"]

def test_emergency_completion():
    h=Hospital();e=h.add("Test",[2,12],"HIGH","OXYGEN")
    for _ in range(100):h.step()
    assert e["status"]=="COMPLETED"
    assert all(r["status"]=="AVAILABLE" for r in h.resources)

def test_priority_and_resource():
    h=Hospital();low=h.add("Low",[2,12],"LOW","ICU");high=h.add("High",[3,12],"CRITICAL","ICU");h.step()
    assert high["status"]=="ACTIVE"
    assert len([r for r in h.resources if r["status"]=="RESERVED"])==2

def test_dynamic_obstacle():
    h=Hospital();e=h.add("Test",[2,12],"HIGH","OXYGEN");h.step();d=h.agents_by_id[e["doctor"]]
    if d.path:
        cell=d.path[0];h.obstacle(cell,True);h.step();assert h.reroutes>=1 or d.status=="BLOCKED"

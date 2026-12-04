"""Core integration tests for the actually served MediNexus 2.0 application."""
from fastapi.testclient import TestClient
from backend.main import app
from backend.engine import route,Hospital
from backend.indoor import route_3d,structure
from backend.city import RoadGraph,CityOperations,haversine
import pytest
from backend.city import city

client=TestClient(app)

@pytest.fixture
def road_graph_for_tests():
    """An isolated artificial graph used ONLY inside tests, never displayed as a real street."""
    g=RoadGraph()
    g.nodes={};g.adj={}
    for y in range(12):
        for x in range(12):
            node=f'{y}-{x}'
            g.nodes[node]=(12.911+y*.004,77.620+x*.004)
            g.adj[node]=[]
    for y in range(12):
        for x in range(12):
            u=f'{y}-{x}'
            for dy,dx in ((0,1),(1,0),(0,-1),(-1,0)):
                v=f'{y+dy}-{x+dx}'
                if v not in g.nodes:continue
                a,b=g.nodes[u],g.nodes[v]
                mid=[(a[0]+b[0])/2+.00015,(a[1]+b[1])/2+.00015]
                geometry=[list(a),mid,list(b)]
                length=haversine(a,b)
                g.adj[u].append((v,length/8.5,length,geometry,'Fixture-only test street'))
    g.real=True;g.source='TEST_FIXTURE_ONLY'
    return g

@pytest.fixture
def city_for_tests(road_graph_for_tests):
    o=CityOperations()
    o.graph=road_graph_for_tests
    for a in o.ambulances:
        a['node']=o.graph.nearest((a['lat'],a['lon']))
        a['lat'],a['lon']=o.graph.nodes[a['node']]
    return o


def test_health_and_map():
    assert client.get('/api/health').status_code==200
    st=client.get('/api/indoor/structure').json()
    assert len(st['floors'])==6
    assert all(len(f['rooms'])==6 for f in st['floors'])

def test_cross_floor_accessible_route():
    r=route_3d([0,10,9],[2,5,7],accessible=True,lifts_open=True)
    assert r['status']=='ok'
    assert [1,10,10] in r['path']
    assert all((a[1:]==[10,10] and b[1:]==[10,10]) for a,b in zip(r['path'],r['path'][1:]) if a[0]!=b[0])
    assert route_3d([0,10,9],[2,5,7],accessible=True,lifts_open=False)['status']=='unreachable'

def test_astar_dijkstra_indoor_same_cost():
    a=route([2,2],[17,17],algorithm='astar')
    d=route([2,2],[17,17],algorithm='dijkstra')
    assert a['status']==d['status']=='ok' and a['cost']==d['cost']

def test_graph_weighted_comparison(road_graph_for_tests):
    g=road_graph_for_tests;nodes=list(g.nodes)
    result=g.find(nodes[0],nodes[-1]);baseline=g.find(nodes[0],nodes[-1],'dijkstra')
    assert result['status']=='ok' and abs(result['cost']-baseline['cost'])<.001
    assert result['path'][0]==nodes[0] and result['path'][-1]==nodes[-1]

def test_city_emergency_full_handoff_and_resource_release(city_for_tests):
    o=city_for_tests
    e=o.create_case(12.933,77.644,priority='CRITICAL',resource='ICU')
    o.dispatch(e['id'])
    assert e['ambulance'] and e['hospital']
    assert e['status']=='DISPATCHED'
    assert e['route_to_patient']['status']=='ok'
    assert e['route_to_hospital']['status']=='ok'
    h=Hospital()
    for _ in range(200):
        o.step()
        for eid in o.handoff[:]:
            c=next(x for x in o.cases if x['id']==eid)
            indoor=h.add(c['patient'],[2,2],c['priority'],c['resource']);c['indoor_emergency']=indoor['id'];o.handoff.remove(eid)
        h.step()
        if e['status']=='ARRIVED' and h.emergencies and h.emergencies[0]['status']=='COMPLETED':break
    assert e['status']=='ARRIVED'
    assert h.emergencies[0]['status']=='COMPLETED'
    assert all(r['status']=='AVAILABLE' for r in h.resources)

def test_no_double_allocation():
    h=Hospital();h.add('P1',[2,12],'HIGH','ICU');h.add('P2',[3,12],'HIGH','ICU');h.step()
    reserved=[r['id'] for r in h.resources if r['status']=='RESERVED']
    assert len(reserved)==len(set(reserved))

def test_api_dispatch_and_analytics(city_for_tests,monkeypatch):
    city.graph=city_for_tests.graph
    city.ambulances=city_for_tests.ambulances
    city.cases=[]
    city.nextid=1000
    created=client.post('/api/city/emergencies',json={'latitude':12.932,'longitude':77.646,'priority':'HIGH','resource':'OXYGEN'})
    assert created.status_code==200
    caseid=created.json()['id']
    dispatch=client.post(f'/api/city/dispatch/{caseid}')
    assert dispatch.status_code==200
    assert client.post('/api/simulation/step').status_code==200
    assert client.get('/api/analytics').status_code==200
    assert client.get('/api/history').status_code==200

def test_city_closure_replanning(city_for_tests):
    o=city_for_tests;e=o.create_case(12.932,77.646);o.dispatch(e['id'])
    first=e['route_remaining'][0]
    a=next(a for a in o.ambulances if a['id']==e['ambulance'])
    o.close_edge(a['node'],first,True)
    assert (a['node'],first) in o.closed
    assert any(ev['type']=='ROUTE_RECALCULATED' for ev in o.events)


def test_no_synthetic_city_routes_when_osm_missing():
    g=RoadGraph()
    if not g.real:
        assert g.find('any','other')['status']=='data_required'
        o=CityOperations()
        with pytest.raises(ValueError,match='OpenStreetMap road extract'):
            o.create_case(12.932,77.646)

def test_road_geometry_not_straight_between_nodes(road_graph_for_tests):
    g=road_graph_for_tests
    r=g.find('0-0','0-2')
    assert r['status']=='ok'
    assert len(r['geometry'])>len(r['path'])
    assert r['geometry'][1] != [(g.nodes['0-0'][0]+g.nodes['0-1'][0])/2,(g.nodes['0-0'][1]+g.nodes['0-1'][1])/2]


def test_blocked_route_never_picks_up_and_recovers(city_for_tests):
    o=city_for_tests;c=o.create_case(12.942,77.648);o.dispatch(c['id'])
    a=next(a for a in o.ambulances if a['id']==c['ambulance']);start=a['node']
    for edge in o.graph.adj[start]:o.close_edge(start,edge[0])
    assert c['status']=='ROUTE_BLOCKED'
    for _ in range(4):o.step()
    assert a['node']==start and c['stage']=='TO_PATIENT' and not o.handoff
    for edge in o.graph.adj[start]:o.close_edge(start,edge[0],False)
    assert c['status']=='DISPATCHED'
    for _ in range(200):
        o.step()
        if c['status']=='ARRIVED':break
    assert c['status']=='ARRIVED'


def test_failed_comparison_is_not_equal(city_for_tests):
    assert not city_for_tests.comparisons('missing','missing')['same_optimal_cost']


def test_cancel_releases_capacity(city_for_tests):
    o=city_for_tests;c=o.create_case(12.942,77.648);o.dispatch(c['id'])
    h=next(h for h in o.hospitals if h['id']==c['hospital']);before=h['available_beds']
    o.cancel(c['id']);assert c['status']=='CANCELLED' and h['available_beds']==before+1
    assert h['resource_reserved'][c['resource']]==0


def test_resource_suitability(city_for_tests):
    o=city_for_tests
    for h in o.hospitals:h['resource_capacity']['ICU']=0
    c=o.create_case(12.942,77.648,resource='ICU')
    with pytest.raises(ValueError):o.dispatch(c['id'])
    assert c['status']=='PENDING'

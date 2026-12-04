"""Verify that ambulance pathfinding uses real OpenStreetMap edge geometry."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from backend.city import RoadGraph,haversine

def main():
    graph=RoadGraph()
    if not graph.real:
        print('FAIL: Real OSM road data missing. Run scripts/prepare_osm_data.py first.')
        return 1
    nodes=list(graph.nodes)
    print(f'PASS: OSM nodes={len(nodes)} directed_edges={sum(map(len,graph.adj.values()))}')
    tests=0;reachable=0
    for i in range(0,min(len(nodes)-1,30),5):
        start=nodes[i];end=nodes[min(len(nodes)-1,i+100)]
        a=graph.find(start,end,'astar');d=graph.find(start,end,'dijkstra')
        if a['status'] != d['status'] or (a['status']=='ok' and abs(a['cost']-d['cost'])>0.01):
            print('FAIL: A* / Dijkstra disagreement:',start,end,a['cost'],d['cost']);return 2
        if a['status']=='ok':
            reachable+=1
            if not a['geometry'] or haversine(a['geometry'][0],graph.nodes[start])>5 or haversine(a['geometry'][-1],graph.nodes[end])>5:
                print('FAIL: route geometry does not connect the selected road nodes.');return 3
        tests+=1
    if not reachable:
        print('FAIL: No reachable sampled route');return 4
    print(f'PASS: {tests} routes checked for search consistency and road geometry endpoints.')
    return 0
if __name__=='__main__':raise SystemExit(main())

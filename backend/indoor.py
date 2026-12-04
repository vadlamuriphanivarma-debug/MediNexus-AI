"""A six-floor navigable demonstration hospital. All floor plans are synthetic.
Four-neighbor floor paths with a central cross corridor and connected lifts/stairs."""
import json,heapq,time
from pathlib import Path
P=Path(__file__).resolve().parent.parent/'datasets'/'hospital'
FLOORS=[json.loads((P/f'floor_{i}.json').read_text()) for i in range(6)]
# Common 20x20 navigation corridors; central spine plus horizontal cross-corridors.
# Doors to rooms connect to the main corridor via their nearest walkable access node.
GRID_W=20;GRID_H=20
LIFT=(10,10);STAIRS=(9,10)

def is_walkable(f,x,y):
    if not(0<=f<6 and 0<=x<20 and 0<=y<20):return False
    # all main corridors and linking center avenues; outer walking loop
    return x in (0,1,9,10,11,19) or y in (0,1,7,8,9,15)

def adjacent(node, accessible=False, lifts_open=True):
    f,x,y=node
    for nx,ny in ((x+1,y),(x-1,y),(x,y+1),(x,y-1)):
        if is_walkable(f,nx,ny):yield (f,nx,ny),1
    if (x,y)==LIFT and lifts_open:
        for nf in (f-1,f+1):
            if 0<=nf<6:yield (nf,x,y),4
    if (x,y)==STAIRS and not accessible:
        for nf in (f-1,f+1):
            if 0<=nf<6:yield (nf,x,y),7

def route_3d(start,goal,accessible=False,lifts_open=True,blocked=None):
    start=tuple(start);goal=tuple(goal);blocked={tuple(x) for x in (blocked or [])}
    begin=time.perf_counter()
    if not is_walkable(*start) or not is_walkable(*goal) or start in blocked or goal in blocked:
        return {'status':'invalid','path':[],'cost':None,'explored':0}
    # Dijkstra ensures optimality despite multiple floor connection costs.
    pq=[(0,start)];best={start:0};parent={};examined=0
    while pq:
        cost,u=heapq.heappop(pq)
        if cost!=best.get(u):continue
        examined+=1
        if u==goal:
            path=[u]
            while u in parent:u=parent[u];path.append(u)
            path.reverse()
            return {'status':'ok','path':[list(p) for p in path],'cost':cost,'explored':examined,'milliseconds':round((time.perf_counter()-begin)*1000,3)}
        for v,w in adjacent(u,accessible,lifts_open):
            if v in blocked:continue
            nc=cost+w
            if nc<best.get(v,float('inf')):best[v]=nc;parent[v]=u;heapq.heappush(pq,(nc,v))
    return {'status':'unreachable','path':[],'cost':None,'explored':examined}

def structure():
    return {'floors':FLOORS,'walkable':[[x,y] for x in range(20) for y in range(20) if is_walkable(0,x,y)],'source':'SYNTHETIC 6-FLOOR DIGITAL TWIN','lift':list(LIFT),'stairs':list(STAIRS)}

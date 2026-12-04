"""Bengaluru outdoor routing. OSM road data required: no fabricated road paths."""
import csv, json, math, heapq, time, threading
from pathlib import Path

BASE=Path(__file__).resolve().parent.parent
REAL=BASE/'datasets'/'real_world'
SIM=BASE/'datasets'/'simulation'


def haversine(a,b):
    lat1,lon1=a;lat2,lon2=b
    r=6371000
    p1,p2=math.radians(lat1),math.radians(lat2)
    dp=math.radians(lat2-lat1);dl=math.radians(lon2-lon1)
    v=math.sin(dp/2)**2+math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 2*r*math.asin(min(1,math.sqrt(v)))

class RoadGraph:
    def __init__(self):
        self.nodes={};self.adj={};self.source='OSM_ROAD_DATA_REQUIRED';self.real=False
        p=REAL/'bengaluru_roads.json'
        if p.exists():
            try:
                graph=json.loads(p.read_text(encoding='utf8'))
                self.nodes={str(n[0]):(float(n[1]),float(n[2])) for n in graph['nodes']}
                self.adj={n:[] for n in self.nodes}
                for row in graph['edges']:
                    u,v,length,seconds,geometry=row[:5];street=row[5] if len(row)>5 else "Unnamed road"
                    if u in self.nodes and v in self.nodes and seconds>0:
                        self.adj[u].append((v,float(seconds),float(length),geometry,str(street)))
                if len(self.nodes)<50 or not any(self.adj.values()): raise ValueError('Graph too small or missing edges')
                self.source='OPENSTREETMAP_OSMNX';self.real=True
                return
            except Exception as exc:
                print('Road graph import failed; outdoor routing disabled:',exc)
        # No fictional routing fallback. A real road extract is mandatory for road routes.
        self.nodes={};self.adj={}
        self.source='OSM_ROAD_DATA_REQUIRED'
        self.real=False
        self.load_error=('Real OpenStreetMap road extract missing or invalid. '
                         'Run: python -m pip install -r requirements-osm.txt; '
                         'python scripts/prepare_osm_data.py; then restart the backend.')
    def nearest(self,position):
        if not self.nodes:
            raise ValueError(self.load_error)
        return min(self.nodes,key=lambda k:haversine(self.nodes[k],position))
    def find(self,start,goal,algorithm='astar',closed=None):
        if not self.real:
            return {'status':'data_required','path':[],'explored':0,'cost':None,'distance':0,'geometry':[],'milliseconds':0,'message':self.load_error}
        closed=set(closed or [])
        start=str(start);goal=str(goal)
        if start not in self.nodes or goal not in self.nodes:
            return {'status':'invalid','path':[],'explored':0,'cost':None,'distance':0,'geometry':[],'milliseconds':0}
        began=time.perf_counter();pq=[(0,0,start)];best={start:0.0};prev={};edgeprev={};explored=0
        # A* heuristic is admissible if speed bound >= all actual edge speeds.
        # 300 km/h is deliberately conservative; 0 for Dijkstra.
        def heur(node):return haversine(self.nodes[node],self.nodes[goal])/(300*1000/3600) if algorithm=='astar' else 0
        while pq:
            _,g,u=heapq.heappop(pq)
            if g>best[u]+1e-8:continue
            explored+=1
            if u==goal:
                route_nodes=[u];pieces=[];names=[];distance=0
                while u in prev:
                    v=prev[u];dist,geom,street=edgeprev[u];distance+=dist;names.append((street,dist))
                    pieces.append(geom);u=v;route_nodes.append(u)
                route_nodes.reverse();pieces.reverse();names.reverse()
                geometry=[]
                for piece in pieces:
                    if geometry and piece and geometry[-1]==piece[0]:geometry+=piece[1:]
                    else:geometry+=piece
                if not geometry:geometry=[list(self.nodes[start])]
                instructions=[]
                for street,length in names:
                    if instructions and instructions[-1]['road']==street:
                        instructions[-1]['distance_m']=round(instructions[-1]['distance_m']+length,1)
                    else:instructions.append({'road':street,'distance_m':round(length,1)})
                return {'status':'ok','path':route_nodes,'explored':explored,'cost':round(g,2),'distance':round(distance,1),'geometry':geometry,'instructions':instructions[:25],'milliseconds':round((time.perf_counter()-began)*1000,3)}
            for v,t,dist,geom,street in self.adj[u]:
                if (u,v) in closed:continue
                ng=g+t
                if ng<best.get(v,float('inf'))-1e-8:
                    best[v]=ng;prev[v]=u;edgeprev[v]=(dist,geom,street)
                    heapq.heappush(pq,(ng+heur(v),ng,v))
        return {'status':'unreachable','path':[],'explored':explored,'cost':None,'distance':0,'geometry':[],'milliseconds':round((time.perf_counter()-began)*1000,3)}

class CityOperations:
    def __init__(self):
        self.graph=RoadGraph();self.lock=threading.RLock();self.hospitals=[];self.ambulances=[]
        with open(REAL/'bengaluru_hospitals.csv',encoding='utf-8') as f:
            for i,r in enumerate(csv.DictReader(f)):
                self.hospitals.append({'id':r['hospital_id'],'name':r['name'],'lat':float(r['latitude']),'lon':float(r['longitude']),'area':r['area'],'source':r['source'],'capacity':5+i%4,'available_beds':3+i%3,'load':(i*17+20)%55,'synthetic_capacity':True,'resource_capacity':{k:1+(i+j)%3 for j,k in enumerate(('ICU','OXYGEN','STRETCHER','VENTILATOR'))},'resource_reserved':{k:0 for k in ('ICU','OXYGEN','STRETCHER','VENTILATOR')}})
        with open(SIM/'ambulances.csv') as f:
            for r in csv.DictReader(f):
                pos=[float(r['latitude']),float(r['longitude'])];node=self.graph.nearest(pos) if self.graph.real else None
                self.ambulances.append({'id':r['id'],'lat':self.graph.nodes[node][0] if node else pos[0],'lon':self.graph.nodes[node][1] if node else pos[1],'node':node,'status':'AVAILABLE','case':None})
        self.cases=[];self.events=[];self.closed=set();self.tick=0;self.nextid=1;self.running=False;self.handoff=[]
    def log(self,typ,msg):
        self.events.insert(0,{'tick':self.tick,'type':typ,'message':msg});self.events=self.events[:150]
    def info(self):
        return {'graph_mode':self.graph.source,'real_road_graph':self.graph.real,'nodes':len(self.graph.nodes),'edges':sum(len(x) for x in self.graph.adj.values()),'center':[12.933,77.64],
                'hospitals':self.hospitals,'ambulances':self.ambulances,'cases':self.cases,'events':self.events[:25],'road_closures':[[a,b] for a,b in sorted(self.closed)],'tick':self.tick,'running':self.running,
                'notice':'Real hospital coordinates; operational resources are simulated. Roads: '+('OpenStreetMap OSMnx extract' if self.graph.real else self.graph.load_error)}
    def create_case(self,lat,lon,priority='HIGH',resource='OXYGEN',patient='Synthetic Patient'):
        if not self.graph.real:raise ValueError(self.graph.load_error)
        if not (12.86<=lat<=13.02 and 77.54<=lon<=77.76):raise ValueError('Select a point in the supported Bengaluru map area')
        nearest=self.graph.nearest((lat,lon))
        if haversine((lat,lon),self.graph.nodes[nearest])>1000:raise ValueError('Incident is too far from imported road coverage')
        if priority not in ('CRITICAL','HIGH','MEDIUM','LOW'):raise ValueError('Invalid priority')
        if resource not in ('ICU','OXYGEN','STRETCHER','VENTILATOR'):raise ValueError('Invalid resource')
        eid=f'E-{self.nextid:04}';self.nextid+=1;nearest=self.graph.nearest((lat,lon))
        c={'id':eid,'patient':patient[:70],'lat':lat,'lon':lon,'node':nearest,'priority':priority,'resource':resource,'status':'PENDING','ambulance':None,'hospital':None,'route_to_patient':None,'route_to_hospital':None,'route_remaining':[],'stage':'PENDING','created':self.tick,'arrived':None,'indoor_emergency':None,'explanation':''}
        self.cases.append(c);self.log('EMERGENCY_CREATED',f'{eid} synthetic {priority} incident at ({lat:.5f}, {lon:.5f})');return c
    def dispatch(self,eid):
        c=next((x for x in self.cases if x['id']==eid),None)
        if not c:raise ValueError('Unknown emergency')
        if not self.graph.real:raise ValueError(self.graph.load_error)
        if c['status']!='PENDING':raise ValueError('Emergency already dispatched')
        candidates=[]
        for a in self.ambulances:
            if a['status']!='AVAILABLE':continue
            r=self.graph.find(a['node'],c['node'],closed=self.closed)
            if r['status']=='ok':candidates.append((r['cost'],a['id'],a,r))
        if not candidates:raise ValueError('No available reachable ambulance')
        candidates.sort(key=lambda x:(x[0],x[1]));_,_,a,to_patient=candidates[0]
        rank=[]
        for h in self.hospitals:
            hr=self.graph.find(c['node'],self.graph.nearest((h['lat'],h['lon'])),closed=self.closed)
            if hr['status']!='ok' or h['available_beds']<=0 or h['resource_reserved'][c['resource']]>=h['resource_capacity'][c['resource']]:continue
            # Score in minutes; workload penalty and resource penalty are synthetic.
            score=hr['cost']/60+h['load']*.035+(0 if h['available_beds']>=2 else 2)
            rank.append((score,h['id'],h,hr))
        if not rank:raise ValueError('No reachable hospital with simulated beds')
        rank.sort(key=lambda x:(x[0],x[1]));_,_,h,to_hospital=rank[0]
        h['available_beds']-=1;h['resource_reserved'][c['resource']]+=1;a.update(status='DISPATCHED',case=eid)
        c.update(status='DISPATCHED',stage='TO_PATIENT',ambulance=a['id'],hospital=h['id'],route_to_patient=to_patient,route_to_hospital=to_hospital,current_route=to_patient,route_remaining=to_patient['path'][1:],
            explanation=f'{a["id"]} selected among {len(candidates)} available reachable ambulances by simulated travel-time cost; {h["name"]} ranked highest among {len(rank)} reachable hospitals after simulated capacity/workload/resource suitability scoring.')
        self.log('AMBULANCE_DISPATCHED',f'{eid}: {a["id"]} → patient → {h["name"]}; {self.graph.source}')
        return c
    def goal(self,c):
        if c['stage']=='TO_PATIENT':return c['node']
        h=next(h for h in self.hospitals if h['id']==c['hospital'])
        return self.graph.nearest((h['lat'],h['lon']))
    def replan(self,c,a):
        new=self.graph.find(a['node'],self.goal(c),closed=self.closed)
        c['current_route']=new;c['route_remaining']=new['path'][1:];c['edge_elapsed']=0
        c['route_blocked']=new['status']!='ok'
        c['status']='ROUTE_BLOCKED' if c['route_blocked'] else ('DISPATCHED' if c['stage']=='TO_PATIENT' else 'TO_HOSPITAL')
        c['route_to_patient' if c['stage']=='TO_PATIENT' else 'route_to_hospital']=new
        a['lat'],a['lon']=self.graph.nodes[a['node']]
        self.log('ROUTE_BLOCKED' if c['route_blocked'] else 'ROUTE_RECALCULATED',f'{c["id"]}: {new["status"]}')
    def close_edge(self,u,v,closed=True):
        u=str(u);v=str(v)
        if u not in self.graph.nodes or not any(edge[0]==v for edge in self.graph.adj[u]):raise ValueError('Road edge does not exist')
        if closed:self.closed.add((u,v))
        else:self.closed.discard((u,v))
        self.log('ROAD_CLOSURE' if closed else 'ROAD_REOPENED',f'{u}→{v}')
        for c in self.cases:
            if c['status'] not in ('DISPATCHED','TO_HOSPITAL','ROUTE_BLOCKED'):continue
            a=next(x for x in self.ambulances if x['id']==c['ambulance'])
            self.replan(c,a)
            if c['stage']=='TO_PATIENT':
                h=next(h for h in self.hospitals if h['id']==c['hospital'])
                c['route_to_hospital']=self.graph.find(c['node'],self.graph.nearest((h['lat'],h['lon'])),closed=self.closed)
    def block_next(self,eid):
        c=next((x for x in self.cases if x['id']==eid),None)
        if not c or c['status'] not in ('DISPATCHED','TO_HOSPITAL'):raise ValueError('Dispatch an ambulance first')
        a=next(x for x in self.ambulances if x['id']==c['ambulance']);remaining=c.get('route_remaining',[])
        if not remaining:raise ValueError('No future edge to block')
        self.close_edge(a['node'],remaining[0],True)
    def release_bed(self,c):
        if c.get('hospital') and not c.get('bed_released'):
            h=next(h for h in self.hospitals if h['id']==c['hospital'])
            h['available_beds']+=1;h['resource_reserved'][c['resource']]-=1;c['bed_released']=True
    def cancel(self,eid):
        c=next((x for x in self.cases if x['id']==eid),None)
        if not c or c['stage'] not in ('PENDING','TO_PATIENT'):raise ValueError('Only pre-pickup cases can be cancelled')
        if c['ambulance']:
            a=next(a for a in self.ambulances if a['id']==c['ambulance']);a.update(status='AVAILABLE',case=None)
            a['lat'],a['lon']=self.graph.nodes[a['node']]
        self.release_bed(c);c.update(status='CANCELLED',stage='CANCELLED',route_remaining=[])
        self.log('CASE_CANCELLED',eid);return c
    def step(self):
        self.tick+=1
        for c in self.cases:
            if c['status'] not in ('DISPATCHED','TO_HOSPITAL'):continue
            a=next(x for x in self.ambulances if x['id']==c['ambulance'])
            if c['route_remaining'] and (a['node'],c['route_remaining'][0]) in self.closed:self.replan(c,a)
            if c['status']=='ROUTE_BLOCKED':continue
            # One tick represents 60 simulated travel seconds. Traverse edges by cost.
            budget=60.0
            while c['route_remaining'] and budget>0:
                nxt=c['route_remaining'][0]
                options=[e for e in self.graph.adj[a['node']] if e[0]==nxt and (a['node'],nxt) not in self.closed]
                if not options:self.replan(c,a);break
                edge=min(options,key=lambda e:e[1]);duration=edge[1]
                elapsed=c.get('edge_elapsed',0);used=min(budget,max(0,duration-elapsed));elapsed+=used;budget-=used
                if elapsed+1e-8>=duration:
                    a['node']=nxt;a['lat'],a['lon']=self.graph.nodes[nxt];c['route_remaining'].pop(0);c['edge_elapsed']=0
                else:
                    c['edge_elapsed']=elapsed
                    geom=edge[3];lengths=[haversine(x,y) for x,y in zip(geom,geom[1:])];target=sum(lengths)*elapsed/duration
                    for x,y,length in zip(geom,geom[1:],lengths):
                        if target<=length and length>0:
                            f=target/length;a['lat']=x[0]+f*(y[0]-x[0]);a['lon']=x[1]+f*(y[1]-x[1]);break
                        target-=length
                    break
            if c['status']=='ROUTE_BLOCKED' or c['route_remaining']:continue
            if a['node']!=self.goal(c):self.replan(c,a);continue
            if c['stage']=='TO_PATIENT':
                c['stage']='TO_HOSPITAL';self.log('PATIENT_PICKUP',f'{a["id"]} reached {c["id"]} (simulated)');self.replan(c,a)
            else:
                c.update(stage='ARRIVED',status='ARRIVED',arrived=self.tick);a.update(status='AVAILABLE',case=None)
                self.handoff.append(c['id']);self.log('HOSPITAL_ARRIVAL',f'{c["id"]}: indoor handoff requested')
    def comparisons(self,start,end):
        a=self.graph.find(start,end,'astar',self.closed)
        b=self.graph.find(start,end,'dijkstra',self.closed)
        return {'astar':a,'dijkstra':b,'graph_mode':self.graph.source,'same_optimal_cost':a['status']==b['status']=='ok' and abs(a['cost']-b['cost'])<0.01}
city=CityOperations()

"""MediNexus AI API. Educational simulation, not a clinical dispatch service."""
import json,sqlite3,threading,uuid,asyncio
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI,HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel,Field
from .engine import Hospital,route,PRIORITIES
from .city import city
from .indoor import route_3d,structure
@asynccontextmanager
async def lifespan(app):
    async def clock():
        while True:
            await asyncio.sleep(.85)
            await asyncio.to_thread(auto_step)
    task=asyncio.create_task(clock())
    try:yield
    finally:
        task.cancel()
        try:await task
        except asyncio.CancelledError:pass
app=FastAPI(lifespan=lifespan,title='MediNexus AI — City & Hospital Digital Twin',version='2.0')
app.add_middleware(CORSMiddleware,allow_origins=['http://localhost:5173','http://127.0.0.1:5173'],allow_credentials=True,allow_methods=['*'],allow_headers=['*'])
lock=threading.RLock();hospital=Hospital();DB=Path(__file__).resolve().parent/'medinexus.sqlite3';last_events=set();session=uuid.uuid4().hex
def db():
    conn=sqlite3.connect(DB);conn.execute('CREATE TABLE IF NOT EXISTS events (id INTEGER PRIMARY KEY AUTOINCREMENT, tick INTEGER, type TEXT, message TEXT)');conn.execute('CREATE TABLE IF NOT EXISTS emergencies (id TEXT PRIMARY KEY, payload TEXT)');conn.execute('CREATE TABLE IF NOT EXISTS city_cases (id TEXT PRIMARY KEY,payload TEXT)');conn.commit();return conn
def persist():
    with db() as con:
        for e in hospital.emergencies:con.execute('INSERT OR REPLACE INTO emergencies VALUES (?,?)',(session+':'+e['id'],json.dumps(dict(e,session=session))))
        for e in hospital.events+city.events:
            key=(e['tick'],e['type'],e['message'])
            if key not in last_events:
                con.execute('INSERT INTO events (tick,type,message) VALUES (?,?,?)',key);last_events.add(key)
        for c in city.cases:con.execute('INSERT OR REPLACE INTO city_cases VALUES (?,?)',(session+':'+c['id'],json.dumps(dict(c,session=session))))
class Emergency(BaseModel):
    name:str='Synthetic Patient';x:int=Field(ge=0,lt=20);y:int=Field(ge=0,lt=20);priority:str='HIGH';resource:str='OXYGEN'
class CityEmergency(BaseModel):
    latitude:float;longitude:float;priority:str='HIGH';resource:str='OXYGEN';patient:str='Synthetic Patient'
class Obstacle(BaseModel):
    x:int=Field(ge=0,lt=20);y:int=Field(ge=0,lt=20);blocked:bool=True
class PathRequest(BaseModel):
    start:list[int];goal:list[int]
class IndoorPath(BaseModel):
    start:list[int];goal:list[int];accessible:bool=False;lifts_open:bool=True
class RoadClosure(BaseModel):
    u:str;v:str;closed:bool=True
class RoadQuery(BaseModel):
    start:str;goal:str
@app.get('/api/health')
def health():return {'status':'ok','version':'2.0','graph_mode':city.graph.source}
@app.get('/api/simulation/state')
def state():
    with lock:return hospital.state()
@app.post('/api/emergencies')
def emergency(req:Emergency):
    with lock:
        if req.priority not in PRIORITIES or req.resource not in ('OXYGEN','ICU','STRETCHER','VENTILATOR'):raise HTTPException(422,'Invalid priority or resource')
        try:e=hospital.add(req.name,[req.x,req.y],req.priority,req.resource)
        except ValueError as exc:raise HTTPException(422,str(exc))
        persist();return e
@app.post('/api/simulation/step')
def step():
    with lock:
        city.step()
        for eid in city.handoff[:]:
            c=next(x for x in city.cases if x['id']==eid)
            indoor=hospital.add(c['patient'],[2,2],c['priority'],c['resource']);c['indoor_emergency']=indoor['id']
            city.log('INDOOR_HANDOFF',f'{eid}: Hospital Scheduler received {indoor["id"]}')
            city.handoff.remove(eid)
        hospital.step()
        for c in city.cases:
            if c.get('indoor_emergency') and not c.get('bed_released'):
                e=next((x for x in hospital.emergencies if x['id']==c['indoor_emergency']),None)
                if e and e['status']=='COMPLETED':
                    city.release_bed(c)
                    c['status']='COMPLETED';c['stage']='COMPLETED'
                    city.log('CITY_CASE_COMPLETED',f"{c['id']}: indoor response complete; simulated bed released")
        persist()
        return {'hospital':hospital.state(),'city':city.info()}
def auto_step():
    with lock:
        if hospital.running:step()

@app.post('/api/simulation/start')
def start():
    with lock:hospital.running=True;city.running=True;return hospital.state()
@app.post('/api/simulation/pause')
def pause():
    with lock:hospital.running=False;city.running=False;return hospital.state()
@app.post('/api/simulation/resume')
def resume():return start()
@app.post('/api/simulation/reset')
def reset():
    global hospital,last_events,session
    with lock:
        hospital=Hospital();last_events=set();session=uuid.uuid4().hex;city.__init__();return {'hospital':hospital.state(),'city':city.info()}
@app.post('/api/simulation/mode/{mode}')
def mode(mode:str):
    if mode not in ('PRIORITY','FCFS'):raise HTTPException(422,'Mode must be FCFS or PRIORITY')
    with lock:hospital.mode=mode;return hospital.state()
@app.post('/api/maps/obstacles')
def obstacle(req:Obstacle):
    with lock:
        try:hospital.obstacle([req.x,req.y],req.blocked)
        except ValueError as exc:raise HTTPException(422,str(exc))
        persist();return hospital.state()
@app.post('/api/algorithms/{algorithm}')
def algorithm(algorithm:str,req:PathRequest):
    if algorithm not in ('astar','dijkstra'):raise HTTPException(404,'Unknown algorithm')
    if len(req.start)!=2 or len(req.goal)!=2:raise HTTPException(422,'2D coordinates required')
    with lock:return route(req.start,req.goal,hospital.blocked,algorithm)
@app.get('/api/indoor/structure')
def indoor_structure():return structure()
@app.post('/api/indoor/route')
def indoor_route(req:IndoorPath):
    if len(req.start)!=3 or len(req.goal)!=3:raise HTTPException(422,'Expected [floor,x,y]')
    return route_3d(req.start,req.goal,req.accessible,req.lifts_open)
@app.get('/api/city/state')
def city_state():
    with lock:return city.info()
@app.post('/api/city/emergencies')
def city_emergency(req:CityEmergency):
    with lock:
        try:c=city.create_case(req.latitude,req.longitude,req.priority,req.resource,req.patient)
        except ValueError as exc:raise HTTPException(422,str(exc))
        persist();return c
@app.post('/api/city/dispatch/{eid}')
def dispatch(eid:str):
    with lock:
        try:c=city.dispatch(eid)
        except ValueError as exc:raise HTTPException(422,str(exc))
        persist();return c
@app.post('/api/city/block-next/{eid}')
def block_next(eid:str):
    with lock:
        try:city.block_next(eid)
        except ValueError as exc:raise HTTPException(422,str(exc))
        persist();return city.info()
@app.post('/api/city/road-closure')
def road_closure(req:RoadClosure):
    with lock:
        try:city.close_edge(req.u,req.v,req.closed)
        except ValueError as exc:raise HTTPException(422,str(exc))
        persist();return city.info()
@app.post('/api/city/cancel/{eid}')
def cancel(eid:str):
    with lock:
        try:c=city.cancel(eid)
        except ValueError as exc:raise HTTPException(422,str(exc))
        persist();return c
@app.post('/api/city/compare')
def compare_roads(req:RoadQuery):
    with lock:return city.comparisons(req.start,req.goal)
@app.get('/api/history')
def history():
    with db() as con:
        rows=con.execute('SELECT id,payload FROM emergencies ORDER BY rowid DESC LIMIT 100').fetchall()
        city_rows=con.execute('SELECT id,payload FROM city_cases ORDER BY rowid DESC LIMIT 100').fetchall()
    return {'indoor':[json.loads(r[1]) for r in rows],'city':[json.loads(r[1]) for r in city_rows]}
@app.get('/api/events/history')
def events():
    with db() as con:rows=con.execute('SELECT tick,type,message FROM events ORDER BY id DESC LIMIT 200').fetchall()
    return [{'tick':r[0],'type':r[1],'message':r[2]} for r in rows]
@app.get('/api/analytics')
def analytics():
    with lock:
        cases=city.cases;arrived=[c for c in cases if c['arrived'] is not None]
        return {'city_cases':len(cases),'city_arrived':len(arrived),'avg_arrival_ticks':round(sum(c['arrived']-c['created'] for c in arrived)/len(arrived),2) if arrived else None,
                'indoor':hospital.state()['metrics'],'city_graph_mode':city.graph.source,'events':len(city.events)+len(hospital.events)}

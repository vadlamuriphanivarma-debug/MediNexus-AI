"""MediNexus simulation: discrete ticks, explainable scheduling, Mesa agent classes."""
import heapq, time, random
from dataclasses import dataclass,field
try:
    import mesa
except ImportError:
    mesa = None

W=20; H=20
ROOMS={(2,2):"ER",(17,2):"ICU",(17,17):"OT",(2,17):"WARD",(10,10):"ELEVATOR",(5,10):"PHARMACY",(15,10):"NURSE STATION",(10,2):"IMAGING"}
WALLS={(x,y) for x in range(4,16) for y in (5,14) if x not in (7,12)} | {(x,y) for y in range(6,14) for x in (5,14) if y not in (8,11)}
WALLS-=set(ROOMS)
PRIORITIES={"CRITICAL":0,"HIGH":1,"MEDIUM":2,"LOW":3}

def route(start,goal,blocked=None,algorithm="astar"):
    blocked=set(blocked or [])|WALLS; start=tuple(start);goal=tuple(goal)
    if any(not (0<=x<W and 0<=y<H) for x,y in (start,goal)) or start in blocked or goal in blocked:
        return {"path":[],"cost":None,"explored":0,"milliseconds":0,"status":"invalid"}
    t=time.perf_counter(); queue=[(0,0,start)]; costs={start:0};prev={};explored=0;counter=0
    while queue:
        _,g,node=heapq.heappop(queue)
        if g!=costs.get(node):continue
        explored+=1
        if node==goal:
            path=[node]
            while node in prev:node=prev[node];path.append(node)
            path.reverse()
            return {"path":[list(q) for q in path],"cost":g,"explored":explored,"milliseconds":round((time.perf_counter()-t)*1000,4),"status":"ok"}
        x,y=node
        for nxt in ((x+1,y),(x-1,y),(x,y+1),(x,y-1)):
            if not(0<=nxt[0]<W and 0<=nxt[1]<H) or nxt in blocked:continue
            ng=g+1
            if ng<costs.get(nxt,float('inf')):
                costs[nxt]=ng;prev[nxt]=node;counter+=1
                h=abs(nxt[0]-goal[0])+abs(nxt[1]-goal[1]) if algorithm=="astar" else 0
                heapq.heappush(queue,(ng+h,ng,nxt))
    return {"path":[],"cost":None,"explored":explored,"milliseconds":round((time.perf_counter()-t)*1000,4),"status":"unreachable"}

if mesa:
    BaseAgent=mesa.Agent
    class Agent(BaseAgent):
        def __init__(self,model,identifier,kind,pos):
            super().__init__(model);self.identifier=identifier;self.kind=kind;self.pos=list(pos);self.status="AVAILABLE";self.task=None;self.path=[];self.arrived=False
        def step(self):
            if self.status=="MOVING" and self.path:
                nxt=self.path.pop(0)
                if tuple(nxt) in self.model.blocked or tuple(nxt) in WALLS:
                    self.path=[];self.status="BLOCKED";return
                self.pos=list(nxt)
                if not self.path:self.status="ARRIVED";self.arrived=True
else:
    class Agent:
        def __init__(self,model,identifier,kind,pos):
            self.model=model;self.identifier=identifier;self.kind=kind;self.pos=list(pos);self.status="AVAILABLE";self.task=None;self.path=[];self.arrived=False
        def step(self):
            if self.status=="MOVING" and self.path:
                nxt=self.path.pop(0)
                if tuple(nxt) in self.model.blocked or tuple(nxt) in WALLS:self.path=[];self.status="BLOCKED";return
                self.pos=list(nxt)
                if not self.path:self.status="ARRIVED";self.arrived=True
class PatientAgent(Agent):
    def raise_emergency(self, emergency_id):
        self.task=emergency_id
        self.status="EMERGENCY"

class DoctorAgent(Agent):
    def accept_assignment(self, emergency_id, path):
        self.task=emergency_id;self.path=path[1:]
        self.status="MOVING" if self.path else "ARRIVED"
        self.arrived=not bool(self.path)

class NurseAgent(DoctorAgent):
    """Staff agent with the same map movement interface as DoctorAgent."""

class AmbulanceAgent(Agent):
    """Indoor registry stub; real outdoor movements are owned by CityOperations."""

class ResourceAgent(Agent):
    def reserve(self,resource,emergency_id):
        if resource['status']!='AVAILABLE':return False
        resource['status']='RESERVED';resource['emergency']=emergency_id
        return True
    def release(self,resource):
        resource['status']='AVAILABLE';resource['emergency']=None

class ElevatorAgent(Agent):
    def set_available(self,available):
        self.status="AVAILABLE" if available else "UNAVAILABLE"

class CorridorAgent(Agent):
    def report_obstacle(self,position,blocked):
        self.model.log("OBSTACLE_PERCEIVED",f"Corridor agent observed cell {position}: blocked={blocked}")

class SchedulerAgent(Agent):
    def coordinate(self):
        pending=[e for e in self.model.emergencies if e['status']=='PENDING']
        pending.sort(key=lambda e:(PRIORITIES[e['priority']],e['created']) if self.model.mode=='PRIORITY' else (e['created'],int(e['id'][3:])))
        for e in pending:self.model.assign(e)


ModelBase=mesa.Model if mesa else object
class Hospital(ModelBase):
    def __init__(self):
        if mesa:super().__init__(seed=42)
        self.tick=0;self.running=False;self.blocked=set();self.emergencies=[];self.events=[];self.reroutes=0;self.mode="PRIORITY";self.nextid=1
        self.agents_by_id={};self.resources=[{"id":f"R{i:02}","kind":kind,"status":"AVAILABLE","emergency":None} for i,kind in enumerate(["OXYGEN","ICU","STRETCHER","VENTILATOR"]*3,1)]
        for kind,cls,positions in [("DOCTOR",DoctorAgent,[(2,2),(10,2),(17,2),(2,17)]),("NURSE",NurseAgent,[(15,10),(5,10),(17,17),(10,10)]),("AMBULANCE",AmbulanceAgent,[(0,0),(19,19)]),("ELEVATOR",ElevatorAgent,[(10,10)]),("CORRIDOR",CorridorAgent,[(7,5)]),("SCHEDULER",SchedulerAgent,[(2,2)]),("RESOURCE",ResourceAgent,[(5,10)])]:
            for i,pos in enumerate(positions,1):
                a=cls(self,f"{kind[:3]}{i:02}",kind,pos);self.agents_by_id[a.identifier]=a
    def log(self,kind,message):self.events.insert(0,{"tick":self.tick,"type":kind,"message":message});self.events=self.events[:150]
    def add(self,name,pos,priority,resource):
        if tuple(pos) in WALLS or tuple(pos) in self.blocked:raise ValueError("Patient location must be walkable")
        eid=f"EMG{self.nextid:03}";self.nextid+=1
        e={"id":eid,"name":name or eid,"pos":list(pos),"priority":priority,"resource":resource,"status":"PENDING","created":self.tick,"assigned":None,"arrived":None,"completed":None,"doctor":None,"nurse":None,"resource_id":None,"treat":0}
        self.emergencies.append(e);a=PatientAgent(self,"PAT"+eid[3:],"PATIENT",pos);a.status="EMERGENCY";self.agents_by_id[a.identifier]=a
        a.raise_emergency(eid)
        self.log("EMERGENCY_CREATED",f"{eid}: {priority} request at {pos}");return e
    def assign(self,e):
        available=lambda kind:[a for a in self.agents_by_id.values() if a.kind==kind and a.status=="AVAILABLE"]
        doctors=available("DOCTOR");nurses=available("NURSE")
        resources=[r for r in self.resources if r["kind"]==e["resource"] and r["status"]=="AVAILABLE"]
        if not doctors or not nurses or not resources:return
        def best(candidates):
            scored=[(route(a.pos,e["pos"],self.blocked)["cost"],a.identifier,a) for a in candidates]
            scored=[v for v in scored if v[0] is not None]
            return min(scored,key=lambda v:(v[0],v[1])) if scored else None
        d=best(doctors);n=best(nurses)
        if not d or not n:return
        resource=resources[0]
        allocator=self.agents_by_id["RES01"]
        if not allocator.reserve(resource,e["id"]):return
        e.update(status="ACTIVE",assigned=self.tick,doctor=d[2].identifier,nurse=n[2].identifier,resource_id=resource["id"])
        for a in (d[2],n[2]):
            a.accept_assignment(e["id"],route(a.pos,e["pos"],self.blocked)["path"])
        self.log("STAFF_ASSIGNED",f"{e['id']}: {d[2].identifier} ({d[0]} steps), {n[2].identifier} ({n[0]} steps); {resource['id']} reserved")
    def step(self):
        self.tick+=1
        self.agents_by_id["SCH01"].coordinate()
        for a in list(self.agents_by_id.values()):
            if a.kind not in ("DOCTOR","NURSE"):continue
            if a.status=="BLOCKED" and a.task:
                e=next((x for x in self.emergencies if x["id"]==a.task),None)
                if e:
                    result=route(a.pos,e["pos"],self.blocked)
                    if result["status"]=="ok":a.path=result["path"][1:];a.status="MOVING" if a.path else "ARRIVED";a.arrived=not bool(a.path);self.reroutes+=1;self.log("ROUTE_RECALCULATED",f"{a.identifier} recalculated route to {e['id']}")
            a.step()
        for e in self.emergencies:
            if e["status"]!="ACTIVE":continue
            d=self.agents_by_id[e["doctor"]];n=self.agents_by_id[e["nurse"]]
            if d.arrived and n.arrived:
                if e["arrived"] is None:e["arrived"]=self.tick;self.log("ASSISTANCE_ARRIVED",f"{e['id']}: doctor and nurse reached patient")
                e["treat"]+=1
                if e["treat"]>=3:
                    e["status"]="COMPLETED";e["completed"]=self.tick
                    for a in (d,n):a.status="AVAILABLE";a.task=None;a.arrived=False;a.path=[]
                    for r in self.resources:
                        if r["emergency"]==e["id"]:self.agents_by_id["RES01"].release(r)
                    self.agents_by_id["PAT"+e["id"][3:]].status="COMPLETED"
                    self.log("EMERGENCY_COMPLETED",f"{e['id']} completed; resources released")
    def obstacle(self,pos,blocked):
        p=tuple(pos)
        if p in WALLS or p in ROOMS or any(tuple(a.pos)==p for a in self.agents_by_id.values()):raise ValueError("Cannot modify wall, room, or occupied cell")
        if blocked:self.blocked.add(p)
        else:self.blocked.discard(p)
        self.agents_by_id["COR01"].report_obstacle(pos,blocked)
        self.log("CORRIDOR_BLOCKED" if blocked else "CORRIDOR_OPENED",f"Cell {pos} {'blocked' if blocked else 'opened'}")
        for a in self.agents_by_id.values():
            if a.kind in ("DOCTOR","NURSE") and p in map(tuple,a.path):a.status="BLOCKED";a.path=[]
    def state(self):
        done=[e for e in self.emergencies if e["arrived"] is not None]
        return {"tick":self.tick,"running":self.running,"mode":self.mode,"width":W,"height":H,"walls":[list(p) for p in sorted(WALLS)],"rooms":[{"pos":list(k),"name":v} for k,v in ROOMS.items()],"blocked":[list(p) for p in sorted(self.blocked)],"agents":[{"id":a.identifier,"kind":a.kind,"pos":a.pos,"status":a.status,"task":a.task,"path":a.path} for a in self.agents_by_id.values()],"emergencies":self.emergencies,"resources":self.resources,"events":self.events[:40],"metrics":{"total":len(self.emergencies),"active":sum(e["status"]=="ACTIVE" for e in self.emergencies),"pending":sum(e["status"]=="PENDING" for e in self.emergencies),"completed":sum(e["status"]=="COMPLETED" for e in self.emergencies),"average_response_ticks":round(sum(e["arrived"]-e["created"] for e in done)/len(done),2) if done else 0,"reroutes":self.reroutes}}

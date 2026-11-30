"""Isolated, signed one-corridor approach/retreat simulation. SI units."""
from dataclasses import dataclass, replace
import math
from collections import deque

@dataclass(frozen=True)
class Config:
    solitary: bool=False
    start: float=5.
    cap: float=.1
    front: float=1.
    kappa: float=.2
    slow: float=.25
    acc: float=.2
    brake: float=.2
    delay: float=.2
    dt: float=.1
    delta: float=.08
    clear_s: float=1.
    observation_d: float=3.
    retries: int=2
    deadline: float=600.
    hold_s: float=2.
    age_max: float=.2
    arrival_tol: float=.005
    stopped_tol: float=.0001
    h: float=.25
    reach: float=.392
    endpoint_d: float|None=.60
    mount: float=.1
    rotor: float=.295
    error: float=.01
    extra: float=0.
    margin: float=.05
    wake: float=.34
    neighbor: float=5.
    ell_g: float=5.
    H: float=1.
    O: int=0
    K: int=0
    beta_h: float=0.
    beta_o: float=0.
    beta_k: float=-1.
    beta_g: float=.25
    level_ref: float=59.7
    distance_ref: float=math.sqrt(200.)
    level_lo: float=45.
    level_hi: float=100.
    w0: float=1.
    ws: float=1.
    wb: float=1.
    aggregate_only: bool=False
    def __post_init__(self):
        if min(self.cap,self.slow,self.acc,self.brake,self.dt,self.clear_s,self.observation_d,self.ell_g,self.distance_ref)<=0:raise ValueError('Positive scales required')
        if not 0<=self.kappa<1 or not 0<=self.front<=1:raise ValueError('Direction configuration')
        if self.level_hi<=self.level_lo or self.delay<0 or self.error<0 or self.extra<0:raise ValueError('Invalid bounds')
    @property
    def rw(self):return math.sqrt(self.endpoint_d**2-self.h**2) if self.endpoint_d is not None else math.sqrt(self.reach**2-(self.h-self.mount)**2)
    @property
    def dw(self):return math.hypot(self.rw,self.h)
    @property
    def lag(self):return max(0,math.ceil(self.delay/self.dt-1e-10))
    @property
    def effective_delay(self):return self.lag*self.dt
    @property
    def feasible(self):return self.rw-self.rotor-self.error-self.extra>=self.margin and self.rw>self.wake and self.dw>=.4 and self.observation_d>self.dw+self.arrival_tol

@dataclass
class Inputs:
    sound_offset: float=0.
    neighbor: float|None=5.
    solitary: bool=False
    social_valid: bool=True
    H: float|None=1.
    O: int=0
    K: int=0
    detected: bool=True
    calm: bool=True
    hazard: bool=False
    integrity: bool=True
    age: float=0.
    outward_clear: bool=True
    localization: bool=True
    approach_admitted: bool=True

def separation_loss(neighbor,initial,ell,initial_solitary,current_solitary):
    if initial_solitary:return 0.
    if current_solitary:return 1. # Confirmed loss of all companions, not a missed detection.
    if neighbor is None or not math.isfinite(neighbor) or neighbor<0:raise ValueError('Neighbor unavailable')
    if initial is None or not math.isfinite(initial) or initial<0:raise ValueError('Initial neighbor unavailable')
    return max(0.,min(1.,(neighbor-initial)/ell))

def score(d,c,x):
    L=c.level_ref+x.sound_offset-20*math.log10(d/c.distance_ref)
    p=max(0.,min(1.,(L-c.level_lo)/(c.level_hi-c.level_lo)))
    H=0. if c.beta_h==0 else x.H
    if H is None:raise ValueError('Handling input unavailable')
    G=separation_loss(x.neighbor,c.neighbor,c.ell_g,c.solitary,x.solitary) if c.beta_g else 0.
    B=c.beta_h*H+c.beta_o*x.O+c.beta_k*x.K-c.beta_g*G
    s=c.w0-c.ws*p+c.wb*B
    return p,B,1/(1+math.exp(-s)),s,G

def adverse(p,B,pr,Br,c):
    if c.aggregate_only:return max(0.,c.ws*(p-pr)-c.wb*(B-Br))
    return max(0.,c.ws*(p-pr))+max(0.,c.wb*(Br-B))

def planned(error,c,directional=True):
    return c.cap*(1-c.kappa*c.front if directional else 1.)*min(1.,max(0.,error)/c.slow)

def velocity_step(v,target,dt,acc,brake):
    if v*target<0:
        return math.copysign(max(0.,abs(v)-brake*dt),v)
    limit=acc if abs(target)>abs(v) else brake
    return v+max(-limit*dt,min(limit*dt,target-v))

def discrete_braking_distance(v,brake,dt):
    v=max(0.,v);step=brake*dt
    n=int(math.floor(v/step+1e-12));rem=max(0.,v-n*step)
    return dt*(n*v-step*n*n/2)+rem*dt/2

def admissible_target(v,target,pending,gap,c):
    """Bound the full stop after already committed targets plus this target."""
    direction=1. if target>0 else -1.
    vv=v;travel=0.
    for q in pending:
        vn=velocity_step(vv,q,c.dt,c.acc,c.brake)
        travel+=(vv+vn)*c.dt/2*direction;vv=vn
    def footprint(q):
        vn=velocity_step(vv,q*direction,c.dt,c.acc,c.brake)
        return travel+(vv+vn)*c.dt/2*direction+discrete_braking_distance(vn*direction,c.brake,c.dt)
    want=abs(target)
    if footprint(want)<=gap:return target
    lo=0.;hi=want
    for _ in range(24):
        mid=(lo+hi)/2
        if footprint(mid)<=gap:lo=mid
        else:hi=mid
    return direction*lo

class Scenario:
    def __init__(self,kind='nominal',duration=3.,trigger=1.,db=12.):
        self.kind=kind;self.duration=duration;self.trigger=trigger;self.db=db
        self.onsets=[];self.triggered=set();self.secondary=None;self.hazard_onset=None
    def inputs(self,t,d,v,state,attempt,hold_elapsed,c):
        k=self.kind;x=Inputs(neighbor=None if c.solitary else c.neighbor,solitary=c.solitary,H=c.H,O=c.O,K=c.K)
        if k=='nominal':return x
        allowed=state=='APPROACH' and d<=self.trigger
        if k=='hold':allowed=state=='HOLD' and hold_elapsed>=1.-1e-9
        if k=='initial_hazard':x.hazard=t<2.;return x
        if k=='hazard':
            if allowed and self.hazard_onset is None:self.hazard_onset=t
            if self.hazard_onset is not None:x.hazard=t<self.hazard_onset+2.
            return x
        repeat=k=='repeated_calm'
        key=attempt if repeat else 1
        if allowed and key not in self.triggered and (repeat or not self.onsets):
            self.onsets.append(t);self.triggered.add(key)
        active=bool(self.onsets and t>=self.onsets[-1] and (math.isinf(self.duration) or t<self.onsets[-1]+self.duration-1e-9))
        if active:
            if k in ('sound','early_clear'):x.sound_offset=self.db
            elif k in ('neighbor','opposing','handling_offset'):x.neighbor=c.neighbor+(.6*c.ell_g if k in ('opposing','handling_offset') else c.neighbor)
            elif k=='absence':x.solitary=True;x.neighbor=None
            elif k=='unknown':x.social_valid=False;x.neighbor=None
            elif k in ('calm','repeated_calm','blocked','retreat_invalid','retreat_hazard','hold'):x.calm=False
            elif k=='detection':x.detected=False
            elif k=='integrity':x.integrity=False
            elif k=='future':x.age=-.01
            elif k=='stale':x.age=c.age_max+.001
            if k=='opposing':x.sound_offset=-11.
            if k=='handling_offset':x.H=c.H+2.
        if k in ('blocked','retreat_invalid','retreat_hazard') and state=='RETREAT' and v<-.02:
            if self.secondary is None:self.secondary=t
        if self.secondary is not None:
            if k=='blocked':x.outward_clear=False
            elif k=='retreat_invalid' and t<self.secondary+.4-1e-9:x.localization=False
            elif k=='retreat_hazard' and t<self.secondary+2.:x.hazard=True
        return x

class Controller:
    def __init__(self,c):
        self.c=c;self.state='OBSERVE';self.phase='';self.reason='initial';self.clear_since=None
        self.attempt=0;self.retry_count=0;self.retry_pending=False;self.attempt_active=False
        self.stop_at=None;self.target=None;self.hold_since=None;self.end_at=None
        self.events=[];self.retreats=[];self.current_retreat=None;self.data_pause=False
    def event(self,t,d,kind,**kw):self.events.append(dict(time=t,d=d,kind=kind,state=self.state,phase=self.phase,retry=self.retry_count,**kw))
    def end(self,t,d,reason):
        if self.state!='END':self.state='END';self.end_at=t;self.reason=reason;self.event(t,d,'end',reason=reason)
    def retreat(self,t,d,reason):
        self.state='RETREAT';self.phase='BRAKE';self.reason=reason;self.stop_at=t;self.clear_since=None;self.hold_since=None
        self.current_retreat=dict(request_t=t,request_d=d,reason=reason,attempt=self.attempt)
        self.event(t,d,'retreat_requested',reason=reason)
    def update(self,t,d,v,D,valid,x,pipeline_clear):
        c=self.c;stopped=abs(v)<=c.stopped_tol
        if self.state=='END':return 0.
        if not c.feasible:self.end(t,d,'endpoint_rejected');return 0.
        if x.hazard:self.end(t,d,'hazard');return 0.
        if t>=c.deadline-1e-9:self.end(t,d,'deadline');return 0.
        if self.state=='RETREAT' and not x.outward_clear:self.end(t,d,'retreat_corridor_blocked');return 0.
        bad=valid and (not x.calm or D>=c.delta-1e-12)
        if bad and (self.state in ('APPROACH','HOLD') or (self.state=='OBSERVE' and self.attempt_active)):
            self.retreat(t,d,'calmness' if not x.calm else 'score')
        if not valid:
            self.data_pause=True
            self.clear_since=None;self.hold_since=None
            if self.state!='RETREAT':
                if self.state!='OBSERVE':self.event(t,d,'input_pause')
                self.state='OBSERVE'
            return 0.
        if self.data_pause:
            if not stopped or not pipeline_clear:return 0.
            self.data_pause=False
        if self.state=='RETREAT':
            if self.phase=='BRAKE':
                if stopped and pipeline_clear and t>=self.stop_at+c.effective_delay-1e-9:
                    self.target=max(c.observation_d,d);self.phase='WITHDRAW'
                    self.current_retreat.update(braked_t=t,braked_d=d,target=self.target)
                    self.event(t,d,'retreat_withdraw',target=self.target)
                else:return 0.
            if d>=self.target-c.arrival_tol and stopped and pipeline_clear:
                self.current_retreat.update(completed_t=t,completed_d=d)
                self.retreats.append(self.current_retreat);self.current_retreat=None
                self.event(t,d,'retreat_completed',target=self.target)
                self.state='OBSERVE';self.phase='';self.attempt_active=False;self.retry_pending=True;self.clear_since=None
                if self.retry_count>=c.retries:self.end(t,d,'retry_limit')
                return 0.
            return -planned(self.target-d,c,False) if self.target-d>c.arrival_tol else 0.
        good=valid and x.calm and D<c.delta-1e-12 and x.approach_admitted
        if self.state=='OBSERVE':
            if good and stopped and pipeline_clear:
                if self.clear_since is None:self.clear_since=t
                if t-self.clear_since>=c.clear_s-1e-9:
                    if self.retry_pending:self.retry_count+=1;self.retry_pending=False
                    self.attempt+=1;self.attempt_active=True;self.state='APPROACH';self.event(t,d,'approach_started',attempt=self.attempt)
            else:self.clear_since=None
            if self.state=='OBSERVE':return 0.
        if self.state=='HOLD':
            if not(c.dw-1e-8<=d<=c.dw+c.arrival_tol and stopped):
                self.state='OBSERVE';self.clear_since=None;self.hold_since=None;self.event(t,d,'hold_lost')
            return 0.
        if self.state=='APPROACH':
            if c.dw-1e-8<=d<=c.dw+c.arrival_tol and stopped and pipeline_clear:
                self.state='HOLD';self.hold_since=t;self.event(t,d,'hold_entered');return 0.
            return planned(d-c.dw,c) if d-c.dw>c.arrival_tol else 0.
        return 0.

def simulate(c=Config(),scenario=None,trace=False):
    scenario=scenario or Scenario();ref=Inputs(neighbor=None if c.solitary else c.neighbor,solitary=c.solitary,H=c.H,O=c.O,K=c.K)
    rho=math.sqrt(c.start*c.start-c.h*c.h);v=0.;ctrl=Controller(c);rows=[];history=[]
    min_surface=math.inf;min_wake=math.inf;min_endpoint=math.inf;max_acc=0.;max_out=0.;max_in=0.;Cmin=1.;Cmax=0.
    reference_established=False;corridor_denied_steps=0;
    success=False;end_reason=None;first_hold=None;max_D=0.;stop_records=[];pending_stop=None;prior_req=0.
    dt=c.dt;effective=c.effective_delay
    horizon=c.deadline+max(10.,2*c.cap/c.brake+2*effective+2)
    for step in range(math.ceil(horizon/dt)+1):
        t=step*dt;d=math.hypot(rho,c.h);hold_elapsed=0 if ctrl.hold_since is None else t-ctrl.hold_since
        x=scenario.inputs(t,d,v,ctrl.state,ctrl.attempt,hold_elapsed,c)
        valid=bool(x.detected and x.localization and x.integrity and 0<=x.age<=c.age_max and (not c.beta_g or x.social_valid))
        if c.beta_g and not x.solitary and x.neighbor is None:valid=False
        if c.beta_h and x.H is None:valid=False
        x.approach_admitted=x.outward_clear
        if ctrl.state=='OBSERVE' and valid and not x.approach_admitted:corridor_denied_steps+=1
        if not reference_established and valid and x.calm and x.approach_admitted and c.feasible and x.outward_clear and not x.hazard:
            ref=replace(x)
            c=replace(c,neighbor=x.neighbor,solitary=x.solitary)
            ctrl.c=c
            reference_established=True
        pr,Br,Cr,sr,Gr=score(d,c,ref)
        try:p,B,C,s,G=score(d,c,x);D=adverse(p,B,pr,Br,c)
        except (ValueError,TypeError):p=B=C=s=G=D=float('nan');valid=False
        oldstate=ctrl.state
        pipeline_clear=all(abs(q)<=c.stopped_tol for q in (history[-c.lag:] if c.lag else []))
        u_req=ctrl.update(t,d,v,D,valid,x,pipeline_clear)
        if c.feasible and (rho-c.rotor-c.error-c.extra<c.margin-1e-8 or rho<=c.wake-1e-8 or rho<c.rw-1e-8):
            ctrl.end(t,d,'geometry_violation');u_req=0.
        if u_req==0 and prior_req!=0 and abs(v)>c.stopped_tol and pending_stop is None:
            pending_stop=dict(request_t=t,request_rho=rho,direction=1 if v>0 else -1,latency_max_v=abs(v),brake_v=None)
        prior_req=u_req
        if pending_stop:
            if t<=pending_stop['request_t']+effective+1e-9:pending_stop['latency_max_v']=max(pending_stop['latency_max_v'],abs(v))
            if t>=pending_stop['request_t']+effective-1e-9 and pending_stop['brake_v'] is None:pending_stop['brake_v']=abs(v)
            if abs(v)<=c.stopped_tol and pipeline_clear and t>=pending_stop['request_t']+effective-1e-9:
                z=pending_stop;z['stop_t']=t;z['travel']=max(0.,z['direction']*(z['request_rho']-rho))
                z['bound']=z['latency_max_v']*(effective+dt)+(z['brake_v'] or 0.)**2/(2*c.brake)+(z['brake_v'] or 0.)*dt
                stop_records.append(z);pending_stop=None
        # Convert radial closing speed to horizontal along-corridor speed.
        target=u_req*d/rho if rho>0 else 0.
        if target:
            goal_rho=c.rw if target>0 else math.sqrt(max(0.,ctrl.target**2-c.h*c.h))
            gap=max(0.,(rho-goal_rho) if target>0 else (goal_rho-rho))
            pending=history[max(0,step-c.lag):step]
            target=admissible_target(v,target,pending,gap,c)
        history.append(target)
        applied=history[step-c.lag] if step>=c.lag else 0.
        vn=velocity_step(v,applied,dt,c.acc,c.brake)
        rn=rho-(v+vn)*dt/2
        sg=rho-c.rotor-c.error-c.extra-c.margin;wg=rho-c.wake;eg=d-c.dw
        min_surface=min(min_surface,sg);min_wake=min(min_wake,wg);min_endpoint=min(min_endpoint,eg)
        max_acc=max(max_acc,abs(vn-v)/dt);max_in=max(max_in,v*rho/d);max_out=max(max_out,-v*rho/d)
        if math.isfinite(C):Cmin=min(Cmin,C);Cmax=max(Cmax,C);max_D=max(max_D,D)
        if trace:rows.append(dict(time=t,d=d,rho=rho,velocity=v,closing_speed=v*rho/d,desired_closing=u_req,desired_horizontal=target,applied_horizontal=applied,score=C,p_S=p,B=B,G=G,D=D,state=ctrl.state,phase=ctrl.phase,retry=ctrl.retry_count,attempt=ctrl.attempt,valid=valid,calm=x.calm,hazard=x.hazard,surface_gap=sg,wake_gap=wg,observation_target=ctrl.target if ctrl.target is not None else float('nan')))
        if ctrl.state=='HOLD':
            if first_hold is None:first_hold=t
            if t-ctrl.hold_since>=c.hold_s-1e-9:success=True;end_reason='success';break
        if ctrl.state=='END' and abs(v)<=c.stopped_tol and pipeline_clear and t>=ctrl.end_at+max(3.,effective+dt)-1e-9:
            end_reason=ctrl.reason;break
        rho,v=rn,vn
    else:end_reason='integration_horizon'
    summary=dict(solitary=c.solitary,scenario=scenario.kind,start=c.start,cap=c.cap,front=c.front,success=success,end_reason=end_reason,first_hold_s=first_hold,completion_s=t,retries=ctrl.retry_count,attempts=ctrl.attempt,retreats=len(ctrl.retreats),retreat_records=ctrl.retreats,events=ctrl.events,scenario_onsets=scenario.onsets,stop_records=stop_records,minimum_surface_gap=min_surface,minimum_wake_gap=min_wake,minimum_endpoint_gap=min_endpoint,max_acceleration=max_acc,max_inward_speed=max_in,max_outward_speed=max_out,min_score=Cmin,max_score=Cmax,max_D=max_D,endpoint_feasible=c.feasible,final_d=d,final_state=ctrl.state,dt=dt,effective_delay=effective,reference_established=reference_established,corridor_denied_steps=corridor_denied_steps)
    return summary,rows

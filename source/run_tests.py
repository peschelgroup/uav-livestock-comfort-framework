from pathlib import Path
from dataclasses import replace,asdict
import json,math,csv,itertools,hashlib
from controller import *
P=Path(__file__).resolve().parents[1];R=P/'data';R.mkdir(exist_ok=True)
checks=[];runs=[];saved={};next_id=0

def check(name,condition,details=''):
 checks.append(dict(check=name,passed=bool(condition),details=str(details)))
 if not condition:print('FAIL',name,details,flush=True)

def run(c,kind='nominal',name=None,save=False,**kwargs):
 global next_id
 next_id+=1
 z,rows=simulate(c,Scenario(kind,**kwargs),trace=save)
 z['id']=next_id;z['name']=name or f'{kind}_{next_id}';z['config']=asdict(c);runs.append(z)
 check(z['name']+' acceleration',z['max_acceleration']<=max(c.acc,c.brake)+1e-9)
 if z['endpoint_feasible']:
  check(z['name']+' surface clearance',z['minimum_surface_gap']>=-1e-8,z['minimum_surface_gap'])
  check(z['name']+' wake boundary',z['minimum_wake_gap']>0,z['minimum_wake_gap'])
  check(z['name']+' endpoint overshoot',z['minimum_endpoint_gap']>=-1e-8,z['minimum_endpoint_gap'])
 for i,st in enumerate(z['stop_records']):check(z['name']+f' stopping bound {i}',st['travel']<=st['bound']+1e-8,(st['travel'],st['bound']))
 if save:
  saved[z['name']]=(z,rows)
  with (R/(z['name']+'.csv')).open('w',newline='') as f:
   w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
 return z,rows

# Each family in the approved review draft has checks below.
nom={}
for solo,start,front in itertools.product([False,True],[5.,20.],[0.,.25,.625,1.]):
 name=f'nominal_{"solitary" if solo else "grouped"}_{start:g}_{front:g}'
 z,r=run(Config(solitary=solo,start=start,front=front),name=name,save=(start==5 and front==1))
 nom[solo,start,front]=z
 check('T01 '+name+' hold',z['success'] and z['retreats']==0 and z['max_D']<1e-12)
for start,front in itertools.product([5.,20.],[0.,.25,.625,1.]):
 a,b=nom[False,start,front],nom[True,start,front]
 check('T01 matched social times',a['completion_s']==b['completion_s'])
for solo in [False,True]:
 times=[nom[solo,5.,f]['completion_s'] for f in [0.,.25,.625,1.]]
 check('T02 direction arrival ordering',times==sorted(times),times)
for f,expected in [(0,.1),(.25,.095),(.625,.0875),(1,.08)]:
 check('T02 far-field cap',abs(planned(5.,Config(front=f))-expected)<1e-12)
for solo,wake in itertools.product([False,True],[.32,.34,.55,.60]):
 z,_=run(Config(solitary=solo,wake=wake),name=f'wake_{solo}_{wake}')
 check('T03 endpoint admission',z['success']==(wake<Config().rw))
 if not z['endpoint_feasible']:check('T03 rejection without motion',z['max_inward_speed']==0 and z['end_reason']=='endpoint_rejected')

for solo in [False,True]:
 label='solitary' if solo else 'grouped';c=Config(solitary=solo)
 for db in [6.,12.]:
  z,r=run(c,'sound',name=f'sound_{label}_{db:g}',db=db,save=True)
  check('T05 sound retreat/retry',z['success'] and z['retreats']==1 and z['retries']==1)
 z,r=run(c,'calm',name=f'calm_{label}',save=True)
 check('T04 and T10 stop retreat retry',z['success'] and z['retreats']==1 and z['max_outward_speed']>0)
 onset=z['scenario_onsets'][0]
 st=[s for s in z['stop_records'] if abs(s['request_t']-onset)<c.dt/2]
 check('T04 finite positive braking travel',len(st)==1 and st[0]['travel']>0 and st[0]['stop_t']>onset)
 retreat=z['retreat_records'][0]
 check('T10 observation stop reached',abs(retreat['completed_d']-c.observation_d)<c.arrival_tol+.001)
 check('T08 solitary no-neighbor accepted',nom[True,5.,1.]['success'])
 for kind in ['unknown','detection','integrity','future','stale']:
  if solo and kind=='unknown':continue
  zz,rr=run(c,kind,name=f'{kind}_{label}',save=True)
  check('T09/T11 '+kind+' pause then resume',zz['success'] and zz['retreats']==0 and zz['max_outward_speed']==0)
  check('T11 invalid desired motion zero',all(abs(row['desired_closing'])<1e-12 for row in rr if not row['valid']))
 z,r=run(c,'retreat_invalid',name=f'retreat_invalid_{label}',save=True)
 check('T11 retreat pause retains commitment',z['success'] and z['retreats']==1)
 check('T11 no invalid outward command',all(abs(row['desired_closing'])<1e-12 for row in r if not row['valid']))
 z,r=run(c,'hold',name=f'hold_interruption_{label}',save=True)
 check('T12 hold interrupted and repeated',z['success'] and z['retreats']==1 and sum(e['kind']=='hold_entered' for e in z['events'])==2)
 z,r=run(c,'early_clear',name=f'early_clear_{label}',duration=.1,save=True)
 rec=z['retreat_records'][0] if z['retreat_records'] else {}
 check('T13 retreat finishes after early clear',z['success'] and z['retreats']==1 and rec.get('completed_d',0)>=c.observation_d-c.arrival_tol)
 obs=[]
 for target in [2.,3.,5.]:
  z,r=run(replace(c,observation_d=target),'calm',name=f'observe_{label}_{target:g}',save=True)
  obs.append(z['completion_s']);check('T14 observation point',z['success'] and abs(z['retreat_records'][0]['completed_d']-target)<.006)
 check('T14 farther observation longer encounter',obs==sorted(obs),obs)
 z,r=run(c,'calm',name=f'already_far_{label}',trigger=4.,save=True)
 rec=z['retreat_records'][0]
 check('T15 no inward move to observation point',z['success'] and z['max_outward_speed']==0 and rec['target']>3 and rec['completed_d']>3)
 for f in [0.,.25,.625,1.]:
  z,r=run(replace(c,front=f),'calm',name=f'corridor_{label}_{f:g}')
  check('T16 fixed corridor and direction',z['success'] and z['config']['front']==f)
 z,r=run(c,'blocked',name=f'blocked_{label}',save=True)
 check('T17 blocked outward ends',not z['success'] and z['end_reason']=='retreat_corridor_blocked' and z['retreats']==0)
 z,r=run(c,'repeated_calm',name=f'retries_{label}',save=True)
 check('T18 retry limit',z['end_reason']=='retry_limit' and z['retries']==2 and z['attempts']==3 and z['retreats']==3)
 z,r=run(c,'calm',name=f'persistent_calm_{label}',duration=math.inf,save=True)
 check('T18 deadline no bad restart',z['end_reason']=='deadline' and z['retreats']==1 and z['retries']==0)
 for kind in ['initial_hazard','hazard','retreat_hazard']:
  z,r=run(c,kind,name=f'{kind}_{label}',save=True)
  check('T25 hazard latched',z['end_reason']=='hazard' and not z['success'])
  ei=next(i for i,row in enumerate(r) if row['state']=='END')
  check('T25 clear flag cannot release END',all(row['state']=='END' and row['desired_closing']==0 for row in r[ei:]))

z,r=run(Config(),'neighbor',name='neighbor_grouped',save=True)
check('T06 neighbor loss magnitude',z['success'] and z['retreats']==1 and abs(z['max_D']-.25)<1e-12)
z,r=run(Config(),'absence',name='absence_grouped',duration=math.inf,save=True)
check('T07 frozen grouped absence',z['end_reason']=='deadline' and abs(z['max_D']-.25)<1e-12 and z['retreats']==1 and z['retries']==0)
for value,expected in [(.08-1e-8,False),(.08,True),(.08+1e-8,True)]:
 D=adverse(.4+value,.25,.4,.25,Config())
 check('T19 exact boundary',bool(D>=Config().delta-1e-12)==expected,(D,expected))
check('T19 additive adverse changes',abs(adverse(.55,.20,.5,.25,Config())-.10)<1e-12)
c=Config();D=adverse(.3,.10,.5,.25,c);agg=adverse(.3,.10,.5,.25,replace(c,aggregate_only=True))
check('T20 noncompensating rule arithmetic',abs(D-.15)<1e-12 and agg==0.)
a,_=run(c,'opposing',name='opposing_guarded',save=True)
b,_=run(replace(c,aggregate_only=True),'opposing',name='opposing_aggregate',save=True)
check('T20 full trajectories separate',a['retreats']==1 and b['retreats']==0 and a['success'] and b['success'])
z,r=run(Config(beta_h=.1),'handling_offset',name='within_context_offset',save=True)
check('T21 context factors still combine',z['retreats']==0 and z['max_D']<1e-10 and z['success'])
for solo,cap,a,delay in itertools.product([False,True],[.05,.1,.2],[.1,.2,.4],[.1,.3,.5]):
 z,r=run(Config(solitary=solo,cap=cap,acc=a,brake=a,delay=delay),'calm',name=f'corner_{solo}_{cap}_{a}_{delay}',trigger=math.hypot(Config().rw+.10,Config().h))
 check('T22 stop retreat retry',z['success'] and z['retreats']==1,z['end_reason'])
# The corner matrix has 54 cases (2 social settings x 27 motion settings).
for f in [0,.25,.625,1]:check('T23 kappa zero',abs(planned(1.,Config(front=f,kappa=0))-.1)<1e-12)
z,r=run(Config(beta_g=0),'neighbor',name='zero_social_weight')
check('T23 omitted social term',z['success'] and z['retreats']==0 and z['max_D']==0)
refinements=[]
for dt in [.1,.05,.025]:
 z,r=run(Config(dt=dt),'calm',name=f'refinement_{dt}',save=True)
 refinements.append(z)
check('T24 timing convergence',abs(refinements[-1]['completion_s']-refinements[-2]['completion_s'])<.25,[z['completion_s'] for z in refinements])
check('T24 clearance convergence',abs(refinements[-1]['minimum_surface_gap']-refinements[-2]['minimum_surface_gap'])<.001)

(R/'test_checks.json').write_text(json.dumps(checks,indent=2))
(R/'deterministic_runs.json').write_text(json.dumps(runs,indent=2))
flat=[{k:v for k,v in row.items() if not isinstance(v,(list,dict))} for row in runs]
with (R/'structured_runs.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=flat[0]);w.writeheader();w.writerows(flat)

summary=dict(test_families=25,simulation_cases=len(runs),checks=len(checks),passed=sum(x['passed'] for x in checks),failed=sum(not x['passed'] for x in checks),failures=[x for x in checks if not x['passed']],saved_traces=len(saved))
(R/'test_summary.json').write_text(json.dumps(summary,indent=2))
print(json.dumps(summary,indent=2))
if summary['failed']:raise SystemExit(1)

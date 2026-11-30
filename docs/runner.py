"""Browser scenarios and comparison traces for the unchanged manuscript controller."""
import json, math
from dataclasses import asdict
from controller import Config, Scenario, simulate


def clean(v):
    if isinstance(v,float) and not math.isfinite(v):return None
    if isinstance(v,dict):return {k:clean(x) for k,x in v.items()}
    if isinstance(v,list):return [clean(x) for x in v]
    return v


def run_demo(payload):
    a=json.loads(payload)
    options={k:a[k] for k in ('cap','front','kappa','slow','beta_g','ell_g','neighbor','level_ref','H','beta_h','O','K','beta_o','beta_k') if k in a}
    chosen=a['scenario']
    persistent=chosen=='persistent_sound'
    duration=math.inf if persistent else a['duration']
    out=[]
    for solitary in (False,True):
        c=Config(solitary=solitary,**options)
        kind='sound' if chosen in ('low_sound','persistent_sound') else chosen
        if solitary and kind=='neighbor':kind='nominal'
        scenario=Scenario(kind,duration=duration,trigger=a['trigger'],db=a['db'])
        summary,rows=simulate(c,scenario,trace=True)
        bs,br=simulate(c,Scenario('nominal'),trace=True)
        out.append(dict(label='Solitary' if solitary else 'Grouped',config=asdict(c),summary=summary,rows=rows,
                        baseline=dict(summary=bs,rows=br),disturbance=dict(kind=kind,persistent=persistent,duration=None if persistent else duration,db=a['db'])))
    view_end=max(x['summary']['completion_s'] for x in out)
    if persistent and any(x['summary']['retreats'] for x in out):
        # Show 30 seconds of waiting after the completed withdrawal. Full traces
        # still run through the original 600 s deadline and remain downloadable.
        observed=[z['completed_t']+30 for x in out for z in x['summary']['retreat_records']]
        observed += [x['baseline']['summary']['completion_s'] for x in out]
        view_end=min(view_end,math.ceil(max(observed)/10)*10)
    for x in out:x['view_end']=view_end
    return json.dumps(clean(out),allow_nan=False)

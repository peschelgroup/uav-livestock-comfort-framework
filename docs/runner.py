"""Browser adapter. Uses the unchanged manuscript controller."""
import json, math
from dataclasses import asdict
from controller import Config, Inputs, Scenario, simulate, score

def run_demo(payload):
    a=json.loads(payload)
    options={k:a[k] for k in ('cap','front','kappa','slow','beta_g','ell_g','neighbor','level_ref','H','beta_h','O','K','beta_o','beta_k') if k in a}
    out=[]
    for solitary in (False,True):
        c=Config(solitary=solitary,**options)
        # An initially solitary animal has no companion to move farther away.
        kind='nominal' if solitary and a['scenario']=='neighbor' else a['scenario']
        scenario=Scenario(kind,duration=a['duration'],trigger=a['trigger'],db=a['db'])
        summary,rows=simulate(c,scenario,trace=True)
        # Keep full temporal resolution for playback and downloadable data.
        for r in rows:
            for k,v in r.items():
                if isinstance(v,float) and not math.isfinite(v):r[k]=None
        def clean(v):
            if isinstance(v,float) and not math.isfinite(v):return None
            if isinstance(v,dict):return {k:clean(x) for k,x in v.items()}
            if isinstance(v,list):return [clean(x) for x in v]
            return v
        out.append(dict(label='Solitary' if solitary else 'Grouped',config=asdict(c),summary=clean(summary),rows=rows))
    return json.dumps(out,allow_nan=False)

"""Reproduce the manuscript's paired 0.60 m Monte Carlo evaluation."""
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import csv, json, math, time
import numpy as np
import pandas as pd
from controller import Config, Inputs, Scenario, simulate, score

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data'
RANGES = dict(cap=(.05,.2), slow=(.1,1.), kappa=(0.,.5), brake=(.1,.4),
              delay=(0.,.5), error=(0.,.03), extra=(0.,.02), transfer=(0.,.1),
              H=(1.,10.), beta_h=(0.,.1), beta_o=(-.5,.5), beta_k=(-1.,0.),
              beta_g=(0.,1.), ell_g=(2.,10.), neighbor=(1.,20.), level_ref=(53.7,65.7))
SEEDS = [271828, 314159]

def design():
    boundaries = pd.read_csv(ROOT / 'inputs/near_wake_boundaries.csv')
    base = {float(x.threshold): float(x.raw_exclusion_radius_m)-float(x.digitization_allowance_m)-.01
            for x in boundaries.itertuples() if x.transfer_allowance_m == 0}
    digit = float(boundaries.digitization_allowance_m.iloc[0])
    rows = []
    for batch, seed in enumerate(SEEDS):
        n = 4096
        rng = np.random.default_rng(seed)
        X = {k:a+(b-a)*(rng.permutation(n)+rng.random(n))/n for k,(a,b) in RANGES.items()}
        contours = np.resize(np.array([.25,.5,1.]), n)
        rng.shuffle(contours)
        for j in range(n):
            p = {k:float(v[j]) for k,v in X.items()}
            p['H'] = min(10, 1+int((p['H']-1)/9*10))
            q = float(contours[j])
            wake = math.ceil((base[q]+digit+p['error']+p['transfer'])*100-1e-10)/100
            rows.append(dict(sample=batch*n+j, batch=batch, contour=q, wake=wake, **p))
    return rows

def config(p, solitary):
    return Config(endpoint_d=.60, solitary=solitary, cap=p['cap'], slow=p['slow'],
                  kappa=p['kappa'], acc=p['brake'], brake=p['brake'], delay=p['delay'],
                  error=p['error'], extra=p['extra'], wake=p['wake'], H=p['H'],
                  beta_h=p['beta_h'], beta_o=p['beta_o'], beta_k=p['beta_k'],
                  beta_g=p['beta_g'], ell_g=p['ell_g'], neighbor=p['neighbor'],
                  level_ref=p['level_ref'])

def worker(p):
    runs, scores = [], []
    for solitary in [False, True]:
        c = config(p, solitary)
        x = Inputs(neighbor=None if solitary else c.neighbor, solitary=solitary, H=c.H)
        _, B, C, _, G = score(c.dw, c, x)
        kinds = ['nominal', 'calm'] + ([] if solitary else ['absence'])
        for kind in kinds:
            z, _ = simulate(c, Scenario(kind, duration=math.inf if kind=='absence' else 3.), False)
            checks = (not c.feasible or
                      (z['minimum_surface_gap'] >= -1e-8 and z['minimum_wake_gap'] > 0
                       and z['minimum_endpoint_gap'] >= -1e-8
                       and z['max_acceleration'] <= max(c.acc,c.brake)+1e-8
                       and all(s['travel'] <= s['bound']+1e-8 for s in z['stop_records'])))
            runs.append(dict(sample=int(p['sample']), batch=int(p['batch']), solitary=solitary,
                             scenario=kind, endpoint=.60, feasible=c.feasible, success=z['success'],
                             reason=z['end_reason'], completion_s=z['completion_s'],
                             retreat_count=z['retreats'], retries=z['retries'],
                             surface_reserve_m=z['minimum_surface_gap'],
                             wake_gap_m=z['minimum_wake_gap'], endpoint_gap_m=z['minimum_endpoint_gap'],
                             physical_checks=checks, endpoint_score=C, B=B, G=G, max_D=z['max_D']))
        for O,K in [(0,0),(0,1),(1,0),(1,1)]:
            x.O, x.K = O,K
            ps,B,C,s,G = score(c.dw,c,x)
            scores.append(dict(sample=int(p['sample']), batch=int(p['batch']), solitary=solitary,
                               O=O,K=K,p_S=ps,B=B,score=C,index=s,G=G))
    return runs, scores

def write_csv(path, rows):
    with path.open('w', newline='') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0])
        writer.writeheader(); writer.writerows(rows)

def main():
    DATA.mkdir(exist_ok=True)
    started=time.time(); params=design()
    # Keep the exact design alongside the generator and its seeds.
    write_csv(DATA/'monte_carlo_parameters.csv', params)
    runs,scores=[],[]
    with ProcessPoolExecutor(max_workers=4) as pool:
        for i,(a,b) in enumerate(pool.map(worker,params,chunksize=32)):
            runs.extend(a);scores.extend(b)
            if (i+1)%512==0: print(f'{i+1}/8192 configurations complete',flush=True)
    write_csv(DATA/'monte_carlo_runs.csv',runs)
    write_csv(DATA/'monte_carlo_scores.csv',scores)
    a=pd.DataFrame(runs);p=pd.DataFrame(params)
    quant=lambda x:np.quantile(x,[0,.05,.5,.95,1]).tolist()
    summary=dict(configurations=len(params),trajectory_cases=len(runs),score_cases=len(scores),
                 seeds=SEEDS,ranges=RANGES,endpoint_m=.60,groups=[],
                 physical_checks_pass=bool(a.physical_checks.all()))
    for (solitary,scenario),b in a.groupby(['solitary','scenario']):
        done=b[b.success]
        summary['groups'].append(dict(solitary=bool(solitary),scenario=scenario,total=len(b),
            admitted=int(b.feasible.sum()),completed=int(b.success.sum()),
            retreated=int((b.retreat_count>0).sum()),
            completion_quantiles=quant(done.completion_s) if len(done) else [],
            endpoint_score_quantiles=quant(b.endpoint_score),reasons=b.reason.value_counts().to_dict()))
    pair=a[a.scenario.isin(['nominal','calm'])].pivot(index=['sample','scenario'],columns='solitary',values='completion_s')
    summary['matched_motion_equal']=bool((pair[False]==pair[True]).all())
    rho=Config().rw
    summary['minimum_configured_surface_gap_m']=float((rho-.295-p.error-p.extra).min())
    summary['minimum_configured_wake_gap_m']=float((rho-p.wake).min())
    summary['score_strata_range']=[float(pd.DataFrame(scores).score.min()),float(pd.DataFrame(scores).score.max())]
    summary['block_retreat95']=[float(a[(a.batch==k)&(~a.solitary)&(a.scenario=='calm')].completion_s.quantile(.95)) for k in [0,1]]
    summary['elapsed_s']=time.time()-started
    (DATA/'monte_carlo_summary.json').write_text(json.dumps(summary,indent=2))
    assert summary['physical_checks_pass'] and summary['matched_motion_equal']
    print(json.dumps(summary,indent=2),flush=True)

if __name__=='__main__': main()

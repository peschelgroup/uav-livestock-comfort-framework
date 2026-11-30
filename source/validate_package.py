"""Validate the distributed model, results, figures, and supplement."""
from pathlib import Path
import json,hashlib,math,re
import numpy as np
import pandas as pd
from pypdf import PdfReader
from controller import Config,Inputs,score
P=Path(__file__).resolve().parents[1];D=P/'data'
def main():
    checks={};tests=json.loads((D/'test_summary.json').read_text())
    checks['structured_counts']=tests['simulation_cases']==136 and tests['test_families']==25 and tests['checks']==1048 and tests['failed']==0
    records=json.loads((D/'deterministic_runs.json').read_text());by={x['name']:x for x in records}
    checks['baseline_configuration']=Config().beta_g==.25 and Config().ell_g==5 and Config().endpoint_d==.6
    checks['no_sound_admission_gate']='sound_admit_db' not in Config.__dataclass_fields__
    checks['reference_completion']=abs(by['nominal_grouped_5_1']['completion_s']-66.7)<1e-9
    checks['retreat_completion']=abs(by['calm_grouped']['completion_s']-121.1)<1e-9
    checks['neighbor_change']=abs(by['neighbor_grouped']['max_D']-.25)<1e-12
    checks['companion_absence']=abs(by['absence_grouped']['max_D']-.25)<1e-12
    neighbor=pd.read_csv(D/'neighbor_grouped.csv');calm=pd.read_csv(D/'calm_grouped.csv');nom=pd.read_csv(D/'nominal_grouped_5_1.csv');solo=pd.read_csv(D/'nominal_solitary_5_1.csv')
    checks['neighbor_motion_matches_calmness']=np.allclose(neighbor.d,calm.d,atol=1e-12,rtol=0)
    checks['neighbor_context_drop']=abs(neighbor.B.max())<1e-12 and abs(neighbor.B.min()+.25)<1e-12 and abs(neighbor.D.max()-.25)<1e-12
    checks['unchanged_social_scores_equal']=np.allclose(nom.score,solo.score,atol=1e-12,rtol=0)
    onset=neighbor.loc[neighbor.G>0,'time'].min()
    checks['calmness_no_direct_score_dip']=abs(calm.loc[abs(calm.time-onset)<1e-8,'score'].iloc[0]-nom.loc[abs(nom.time-onset)<1e-8,'score'].iloc[0])<1e-12
    checks['social_change_directly_reduces_score']=neighbor.loc[abs(neighbor.time-onset)<1e-8,'score'].iloc[0]<nom.loc[abs(nom.time-onset)<1e-8,'score'].iloc[0]
    for dd in [-2,0,1,1.6,2,5,10]:
        expected=max(0.,min(1.,dd/5));ps,B,C,s,G=score(.6,Config(),Inputs(neighbor=5+dd))
        checks[f'G_formula_increase_{dd:g}']=abs(G-expected)<1e-12 and abs(B+.25*expected)<1e-12
    checks['initial_solitary_no_neighbor_required']=score(.6,Config(solitary=True),Inputs(solitary=True,neighbor=None))[1]==0
    checks['subsequent_companion_absence_not_initial_solitary']=score(.6,Config(),Inputs(solitary=True,neighbor=None))[1]==-.25
    figtext=PdfReader(P/'figures/Figure_6.pdf').pages[0].extract_text()
    checks['figure6_labels']=all(x in figtext for x in ['Calmness interruption','Companion separation','Interrupted approach','Uninterrupted approach','Dip: 3 s neighbor-distance change'])
    checks['figure6_calmness_distinction']='Calmness does not directly alter C' in figtext
    eq=(P/'supplementary/equations.tex').read_text()
    checks['equation_source']=eq.count(r'\begin{equation}')==13 and r'B&=\beta_H H+\beta_O O+\beta_K K-\beta_G G.' in eq and 'initially grouped, companions confirmed absent' in eq and r's_C=1-p_S-0.25G.' in eq
    a=pd.read_csv(D/'monte_carlo_runs.csv');s=pd.read_csv(D/'monte_carlo_scores.csv');p=pd.read_csv(D/'monte_carlo_parameters.csv');frozen=pd.read_csv(P/'inputs/monte_carlo_parameters.csv')
    checks['sample_design']=len(p)==8192 and np.allclose(p.to_numpy(float),frozen.to_numpy(float),rtol=0,atol=1e-12)
    checks['record_counts']=len(a)==40960 and len(s)==65536
    checks['endpoint_admission']=a.feasible.all();checks['physical_bounds']=a.physical_checks.all()
    checks['temporary_and_nominal_completion']=a[a.scenario.isin(['nominal','calm'])].success.all()
    absence=a[a.scenario=='absence'];checks['absence_split']=int(absence.success.sum())==655 and int((absence.retreat_count>0).sum())==7537
    merged=absence.merge(p[['sample','beta_g']],on='sample');checks['absence_policy']=((merged.retreat_count>0)==(merged.beta_g>=.08)).all()
    pair=a[a.scenario.isin(['nominal','calm'])].pivot(index=['sample','scenario'],columns='solitary',values='completion_s');checks['matched_social_motion']=(pair[False]==pair[True]).all()
    pair=s.pivot(index=['sample','O','K'],columns='solitary',values='score');checks['matched_social_score_strata']=np.allclose(pair[False],pair[True],atol=1e-12,rtol=0)
    checks['reference_G_zero']=(s.G==0).all()
    checks['logistic_mapping']=np.allclose(s.score,1/(1+np.exp(-(1-s.p_S+s.B))),atol=1e-12,rtol=0)
    for kind,want in [('nominal',[26.9,38.5,74.,170.9,323.5]),('calm',[52.1,72.,131.5,297.38,529.4])]:
        v=a[(~a.solitary)&(a.scenario==kind)].completion_s;checks[kind+'_time_envelope']=np.allclose(np.quantile(v,[0,.05,.5,.95,1]),want,atol=1e-9,rtol=0)
    for solitary in [False,True]:
        v=a[(a.solitary==solitary)&(a.scenario=='nominal')].endpoint_score
        checks[('solitary' if solitary else 'grouped')+'_score_envelope']=np.allclose(np.quantile(v,[.05,.5,.95]),[.5523607644272576,.6103608118053663,.7293355313560909],atol=1e-12,rtol=0)
    checks['score_strata']=abs(s.score.min()-.2112232784994122)<1e-12 and abs(s.score.max()-.8501050552565829)<1e-12
    text='\n'.join(x.extract_text() or '' for x in PdfReader(P/'supplementary/Supplementary_Material_S1.pdf').pages)
    checks['supplement_content']=all(x in text for x in ['0.60','8,192','40,960','65,536','7,537','655','0.25','companion-distance change'])
    checks['supplement_no_stale_model']=not any(x in text for x in ['0.440072','APPROACH_BODY','WORKING_HOLD','7 m/s','D_ref','centroid','4,596','3,596','B=0.5G','0.619 and 0.558'])
    checks['manuscript_comparison']=all(json.loads((D/'manuscript_comparison.json').read_text()).values())
    checks={k:bool(v) for k,v in checks.items()};(D/'validation_summary.json').write_text(json.dumps(checks,indent=2))
    print(json.dumps(checks,indent=2));assert all(checks.values())
    files=sorted(x for x in P.rglob('*') if x.is_file() and '__pycache__' not in str(x) and x.name!='SHA256SUMS.txt')
    (P/'SHA256SUMS.txt').write_text('\n'.join(hashlib.sha256(x.read_bytes()).hexdigest()+'  '+str(x.relative_to(P)) for x in files)+'\n')
    print(f'Validated {len(checks)} checks and wrote hashes for {len(files)} files.')
if __name__=='__main__':main()

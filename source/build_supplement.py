"""Build Supplementary Material S1 from the reproduced manuscript results."""
from pathlib import Path
import copy, html, json, math
import numpy as np
import pandas as pd
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
                               PageBreak, KeepTogether, Flowable, CondPageBreak, Image)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from pypdf import PdfReader, PdfWriter, Transformation

ROOT=Path(__file__).resolve().parents[1];D=ROOT/'data';F=ROOT/'figures';A=ROOT/'source/assets'
pdfmetrics.registerFont(TTFont('Body',str(A/'LiberationSans-Regular.ttf')))
pdfmetrics.registerFontFamily('Body',normal='Body',bold='Body',italic='Body',boldItalic='Body')
styles=getSampleStyleSheet()
styles.add(ParagraphStyle('TextS',fontName='Body',fontSize=10.5,leading=14,spaceAfter=8,
                         allowWidows=0,allowOrphans=0))
styles.add(ParagraphStyle('TitleS',fontName='Helvetica-Bold',fontSize=19,leading=23,spaceAfter=12))
styles.add(ParagraphStyle('HeadS',fontName='Helvetica-Bold',fontSize=13,leading=17,
                         spaceBefore=9,spaceAfter=8,keepWithNext=True))
styles.add(ParagraphStyle('CellS',fontName='Body',fontSize=9,leading=11.5))
styles.add(ParagraphStyle('CaptionS',fontName='Body',fontSize=9.5,leading=12,spaceBefore=5,spaceAfter=10))
story=[];overlays=[];text_record=[]

class PdfPanel(Flowable):
    def __init__(self,path,width=499,maxheight=590):
        Flowable.__init__(self);self.path=Path(path)
        page=PdfReader(self.path).pages[0];box=page.cropbox
        self.left,self.bottom=float(box.left),float(box.bottom)
        self.scale=min(width/float(box.width),maxheight/float(box.height))
        self.width=float(box.width)*self.scale;self.height=float(box.height)*self.scale
    def draw(self):
        x,y=self.canv.absolutePosition(0,0)
        overlays.append((self.canv.getPageNumber()-1,self.path,self.scale,x-self.left*self.scale,y-self.bottom*self.scale))

def p(s,style='TextS'):
    para=Paragraph(s,styles[style])
    story.append(KeepTogether([para]) if style=='TextS' else para);text_record.append(s)
def section(title,newpage=False):
    if newpage:story.append(PageBreak())
    p(title,'HeadS')
def eq(number):
    from PIL import Image as PILImage
    path=A/f'equation-{number:02}.png'
    with PILImage.open(path) as im:w,h=im.size
    story.append(Image(str(path),width=499,height=499*h/w));story.append(Spacer(1,8))
def table(number,caption,rows,widths):
    story.append(CondPageBreak(90));p(f'<b>Table S{number}.</b> '+caption,'CaptionS')
    t=Table([[Paragraph(str(v),styles['CellS']) for v in row] for row in rows],colWidths=widths,repeatRows=1,hAlign='LEFT')
    t.setStyle(TableStyle([('VALIGN',(0,0),(-1,-1),'TOP'),('BACKGROUND',(0,0),(-1,0),colors.HexColor('#eeeeee')),
                          ('LINEBELOW',(0,0),(-1,0),.7,colors.black),('LINEBELOW',(0,1),(-1,-1),.25,colors.HexColor('#cccccc')),
                          ('TOPPADDING',(0,0),(-1,-1),4),('BOTTOMPADDING',(0,0),(-1,-1),4)]))
    if number==2:
        cap=story.pop();story.append(KeepTogether([cap,t]))
    else:story.append(t)
    story.append(Spacer(1,8))
def figure(number,name,caption):
    panel=PdfPanel(F/name,maxheight=620)
    cap=Paragraph(f'<b>Figure S{number}.</b> '+caption,styles['CaptionS'])
    story.append(KeepTogether([panel,cap]));text_record.append(caption)
def fmt(v,d=3):return f'{v:.{d}f}'
def footer(c,doc):
    c.setFont('Helvetica',8);c.setFillColor(colors.HexColor('#555555'))
    c.drawString(48,25,'Supplementary Material S1')
    c.drawRightString(547,25,str(doc.page))

def build():
    runs=json.loads((D/'deterministic_runs.json').read_text());by={x['name']:x for x in runs}
    tests=json.loads((D/'test_summary.json').read_text());mc=json.loads((D/'monte_carlo_summary.json').read_text())
    draws=pd.read_csv(D/'monte_carlo_parameters.csv');M=pd.read_csv(D/'monte_carlo_runs.csv');scores=pd.read_csv(D/'monte_carlo_scores.csv')
    p('Supplementary Material S1','TitleS')
    p('This supplement provides the model equations, implementation details, simulation records, and numerical envelopes for the approach framework. The UAV approaches a 0.60 m stopping-and-holding endpoint with the arm folded. Grouped and confirmed solitary animals use matched aircraft and acoustic settings. Equation numbers follow the main manuscript.')
    section('S1. Relative geometry and approach-speed rule')
    p('The UAV and designated animal positions are p<sub>d</sub> and p<sub>a</sub> in a common spatial frame. Their velocities are v<sub>d</sub> and v<sub>a</sub>. Relative position r, separation d, signed closing speed u<sub>s</sub>, and nonnegative closing speed u are defined by Equation 1. Position and separation are in meters, and velocity is in m/s.')
    eq(1)
    p('With height difference h and horizontal separation ρ, Equation 2 defines separation and line-of-sight elevation θ. The simulated animal is stationary, and h remains 0.25 m.')
    eq(2)
    p('The arrival rule reduces planned closing speed within slowing distance ℓ<sub>slow</sub>. The remaining distance is e<sub>d</sub>=d−d<sub>w</sub>. Direction weight f<sub>front</sub> adjusts the maximum approach rate through strength κ. The distance-based arrival behavior follows Reynolds (1999), with the directional adjustment added here.')
    eq(3)
    p('The direction weights are 1 for frontal, 0.625 for front-quarter, 0.25 for rear-quarter, and 0 for rear approach. The baseline uses κ=0.20, u<sub>max</sub>=0.10 m/s, and ℓ<sub>slow</sub>=0.25 m. Equation 4 supplies the inward request while approach is permitted and the UAV remains outside the arrival band.')
    eq(4)
    p('The arrival tolerance ε<sub>arr</sub> is 0.005 m. Horizontal speed must be at or below 10<super>−4</super> m/s before HOLD begins. Successful completion requires a continuous 2 s hold.')

    section('S2. Acoustic input, downwash boundary, and animal context',True)
    p('Equation 5 estimates sound at the animal by spherical spreading from a reference sound level. The A-weighted level is expressed in dB(A), and the acoustic contribution p<sub>S</sub> is dimensionless. A separate horizontal position check screens the configured rotor-wake region.')
    eq(5)
    p('The baseline sound reference is 59.7 dB(A) at 10√2 m, estimated from the published Phantom 3 sound-level graph of Hui et al. (2021) and transferred to the represented operating condition. The scoring references are L<sub>lo</sub>=45 and L<sub>hi</sub>=100 dB(A). The baseline total downwash boundary is 0.34 m. Wolf et al. (2024) supplies the near-wake contours used in the radius transfer.')
    p('Equation 6 combines handling tolerance H, enclosure O, clutter K, and an increase in companion separation G. Handling tolerance ranges from 1 (easily startled or difficult to handle) to 10 (readily tolerates human interaction). O and K are binary indicators. Neighbor distance d<sub>NN</sub>, its initial reference d<sub>NN,0</sub>, and the separation scale ℓ<sub>G</sub> are in meters.')
    eq(6)
    p('For an initially grouped animal, G is zero when neighbor distance is unchanged or decreases. It rises linearly with increasing distance and reaches one when the increase equals ℓ<sub>G</sub>. Confirmed absence of all companions also gives G=1. An animal confirmed solitary at encounter start uses G=0 and requires no neighbor-distance input. Unknown observations follow the input-validity rule. The baseline uses d<sub>NN,0</sub>=ℓ<sub>G</sub>=5 m and β<sub>G</sub>=0.25. The initial reference remains fixed during retreat and retry. H, O, and K retain their definitions in both social settings.')
    p('Equation 7 combines the acoustic and context contributions in the internal index s<sub>C</sub> and maps it to the Comfort Score C.')
    eq(7)

    section('S3. Endpoint and baseline settings',True)
    p('The endpoint is 0.60 m from the designated animal reference point at height h=0.25 m. The animal-facing surface is modeled as a stationary plane containing that point. Equation 8 gives the horizontal endpoint separation.')
    eq(8)
    p('Horizontal separation is 0.545436 m. The 0.295 m rotor radius leaves a 0.250436 m surface gap before allowances and 0.240436 m after the baseline 0.010 m position-error allowance. The required surface clearance is 0.050 m. The reference separation must also be at least 0.40 m.')
    p('The two arm links are each 0.20 m. With the 0.10 m mount offset, contact with the designated point from this endpoint would require 0.565685 m of reach. The evaluated endpoint is used for stopping and holding with the arm folded.')
    figure(1,'Figure_4.pdf','Endpoint geometry and folded arm. The dashed links illustrate an arm extension. The designated animal point lies beyond the assumed arm reach at the selected stopping position.')
    rows=[['Quantity','Definition','Baseline'],
      ['d<sub>w</sub>, h','Endpoint separation and height','0.60, 0.25 m'],
      ['R<sub>rot</sub>, m','Rotor radius and required surface clearance','0.295, 0.050 m'],
      ['δ<sub>p</sub>, δ<sub>o</sub>','Position-error and extra-extent allowances','0.010, 0 m'],
      ['r<sub>wake</sub>+δ<sub>wake</sub>','Total wake boundary','0.34 m'],
      ['L<sub>A,ref</sub>, d<sub>ref</sub>','Acoustic reference','59.7 dB(A), 10√2 m'],
      ['L<sub>lo</sub>, L<sub>hi</sub>','Acoustic scoring references','45, 100 dB(A)'],
      ['ℓ<sub>G</sub>, d<sub>NN,0</sub>','Separation scale and initial grouped neighbor distance','5, 5 m'],
      ['β<sub>H</sub>, β<sub>O</sub>, β<sub>K</sub>, β<sub>G</sub>','Context coefficients','0, 0, −1, 0.25'],
      ['w<sub>0</sub>, w<sub>S</sub>, w<sub>B</sub>','Intercept and contribution weights','1, 1, 1'],
      ['u<sub>max</sub>, ℓ<sub>slow</sub>, κ','Maximum rate, slowing distance, direction strength','0.10 m/s, 0.25 m, 0.20'],
      ['a<sub>acc</sub>, a<sub>br</sub>','Horizontal acceleration and braking limits','0.20, 0.20 m/s²'],
      ['τ, Δt','Command delay and update interval','0.20, 0.10 s'],
      ['d<sub>obs</sub>, T<sub>R</sub>','Observation separation and clear-input duration','3 m, 1 s'],
      ['A<sub>max</sub>, N<sub>R</sub>','Maximum observation age and retry allowance','0.20 s, 2'],
      ['δ, T<sub>max</sub>','Adverse-change threshold and encounter deadline','0.08, 600 s'],
      ['ε<sub>arr</sub>, v<sub>stop</sub>, T<sub>hold</sub>','Arrival tolerance, stopped-speed tolerance, hold duration','0.005 m, 10<super>−4</super> m/s, 2 s']]
    table(1,'Baseline settings. Scores, coefficients, context contributions, and indicators are dimensionless.',rows,[112,251,136])
    p('The baseline intercept and contribution weights are one. Handling-tolerance and enclosure coefficients are zero, the clutter coefficient is −1, and the companion-separation coefficient is 0.25. The outdoor, uncluttered baseline therefore gives Equation 9.')
    eq(9)

    section('S4. Approach permission, physical retreat, and retry',True)
    p('Before the first approach, the controller records the acoustic and context inputs, initial social classification, and initial neighbor distance for a grouped animal. These references remain fixed through retreat and retry. Live and reference sound contributions are evaluated at the same current geometry. Equation 10 adds an adverse acoustic change to an adverse context change.')
    eq(10)
    p('Approach begins after valid observations, calmness, no hazard, admissible geometry, and D&lt;0.08 persist for 1 s. Validity requires detection, localization, an integrity flag, and observation age between zero and 0.20 s. A required active context input must also be available. Invalid information commands stopping and resets the clear-input interval.')
    p('Loss of calmness or D≥0.08 during approach or hold selects RETREAT. The UAV first brakes inward motion. It then withdraws along the same corridor to d<sub>r</sub>=max(3 m, d<sub>brake</sub>), where d<sub>brake</sub> is separation when braking finishes. Equation 11 supplies the outward speed request. The arrival tolerance also applies when stopping at the retreat destination.')
    eq(11)
    p('The UAV stops before returning to OBSERVE. Improving conditions during withdrawal do not cancel the retreat. Valid clear conditions must persist for the required interval before a retry. At most two retries follow the initial approach. A hazard, infeasible endpoint, blocked retreat corridor, exhausted retry allowance, or deadline selects END. END is retained after a hazard flag clears.')
    figure(2,'Figure_5.pdf','Controller sequence. RETREAT includes braking, outward travel, and stopping before the return to OBSERVE.')

    section('S5. Bounded motion and acoustic accumulation',True)
    p('The planned radial closing speed is converted to horizontal along-corridor speed by multiplying by d/ρ. Positive horizontal speed reduces ρ. Commands are delayed by ceil(τ/Δt) updates. At each step, horizontal speed moves toward the delayed request subject to the acceleration or braking limit. A request that reverses motion first brakes the existing velocity to zero.')
    p('Before admitting a request, the calculation propagates commands already in the delay queue, applies the candidate request for one update, and computes the remaining discrete braking distance. A bisection reduces a request whose complete stopping path would pass the endpoint or retreat destination. Position is integrated using the average of the current and next horizontal velocities. The geometry checks use Equation 12.')
    eq(12)
    p('The implementation retains finite braking after a stop request. Trace fields therefore distinguish requested closing speed from realized horizontal and radial speed. When the deadline is reached, the simulation continues through the final braking response.')
    p('The accumulated acoustic contribution uses Equation 13 over the complete encounter, including observation, approach, retreat, retry, and hold. Trapezoidal integration gives J<sub>S</sub> in seconds.')
    eq(13)
    section('S5.1. Structured reference trajectories')
    p('For the frontal 5 m reference, HOLD begins at 64.7 s and completion occurs at 66.7 s. Grouped and solitary trajectories coincide. Both final scores are 0.558. J<sub>S</sub>=38.3 s for either case.')
    rows=[['Social setting','Start (m)','Direction weight','Hold entry (s)','Completion (s)']]
    for solo in [False,True]:
        for start in [5,20]:
            for front in [0,.25,.625,1]:
                x=by[f'nominal_{"solitary" if solo else "grouped"}_{start:g}_{front:g}']
                rows.append(['Solitary' if solo else 'Grouped',start,front,f'{x["first_hold_s"]:.1f}',f'{x["completion_s"]:.1f}'])
    table(2,'All 16 undisturbed cases reached the endpoint and completed the 2 s stationary hold.',rows,[105,75,105,108,106])

    section('S6. Interruption and recovery results')
    p('Temporary disturbances begin at the first update with separation at or below 1 m and last 3 s. Calmness loss, acoustic-reference increases of 6 or 12 dB, and a grouped neighbor-distance change from 5 to 10 m each produce a complete retreat and one successful retry.')
    rows=[['Event','Time (s)','Separation (m)'],['Retreat requested','51.5','0.992761'],['Inward braking complete','52.2','0.960191'],['Retreat complete','79.4','2.995559'],['Retry begins','80.5','2.995559'],['HOLD begins','119.1','0.604496'],['Encounter complete','121.1','0.604496']]
    table(3,'Nominal frontal approach with temporary loss of calmness. Additional inward braking travel is 0.0337 m horizontally.',rows,[260,105,134])
    figure(3,'Figure_6.pdf','Grouped-animal frontal approaches from 5 m to the 0.60 m endpoint. (A) A calmness loss was imposed once for 3 s when the UAV first came within 1 m. It triggered retreat without directly changing the Comfort Score. (B) In a separate run with calmness unchanged, neighbor distance increased from 5 to 10 m for 3 s at the same trigger. This raised G from zero to one and reduced B from zero to −0.25, giving D=0.25 above the 0.08 retreat threshold. The sharp score dip and vertical markers identify this imposed companion-distance change. Solid curves show interrupted runs and dashed curves show matched runs without interruption. Both interrupted runs withdraw to 3 m before retrying, with no further disturbance during retry.')
    p('The interrupted encounter has J<sub>S</sub>=69.7 s. At disturbance onset, the companion-separation case has Comfort Score 0.516, compared with 0.578 in the calmness-loss case. The companion-distance change directly lowers the context contribution and score. Calmness loss selects retreat separately. Both interrupted runs have identical separation trajectories and complete retreat, retry, and hold at the same times. Persistent companion absence gives D=0.25 and leaves the UAV at the observation position until the deadline.')
    p('Temporary missing observations pause motion without initiating outward withdrawal. When data returns, the UAV stops fully and satisfies the clear-input interval before resuming. A hazard or blocked retreat corridor terminates further approach. Repeated disturbances use the two-retry allowance.')
    figure(4,'Figure_S4.pdf','Persistent companion absence produces retreat and waiting (A, B). The dashed line in B is the D=0.08 threshold. Temporary detection loss produces a zero inward speed request followed by resumed approach (C, D).')
    p('In the opposing-input comparison, Δp<sub>S</sub>=−0.20 and ΔB=−0.15 increase the aggregate internal index by 0.05. The separate adverse-change rule gives D=0.15 and initiates retreat. The aggregate-only comparator continues inward. A separate handling-offset test confirms that compensation remains possible among factors within B.')

    section('S7. Structured test coverage and stopping envelopes',True)
    p(f'The structured suite contains {tests["simulation_cases"]} simulations in {tests["test_families"]} test families. All {tests["checks"]:,} checks passed. Complete run configurations and event records are in data/deterministic_runs.json. The flat run index is data/structured_runs.csv, and data/test_checks.json stores the individual assertions.')
    families=[('T01','Undisturbed arrival and matched social settings'),('T02','Direction-adjusted rate and arrival ordering'),('T03','Wake-boundary endpoint admission'),('T04','Finite braking and physical retreat'),('T05','Acoustic changes and successful retry'),('T06','Neighbor separation and D=0.25'),('T07','Persistent companion absence and fixed reference'),('T08','Solitary case without a neighbor input'),('T09','Unknown group context pauses approach'),('T10','Outward motion and stopped observation arrival'),('T11','Detection, integrity, timestamp, and localization loss'),('T12','Interruption during stationary hold'),('T13','Early improvement does not cancel retreat'),('T14','Observation separations of 2, 3, and 5 m'),('T15','Braking beyond the observation separation'),('T16','Retreat and retry along the same corridor'),('T17','Blocked outward corridor'),('T18','Persistent disturbance, retry limit, and deadline'),('T19','Threshold boundaries and additive adverse changes'),('T20','Opposing acoustic and context changes'),('T21','Compensation within the context contribution'),('T22','Near-endpoint braking matrix'),('T23','Zero directional and social weights'),('T24','Time-step refinement'),('T25','Hazard termination remains latched')]
    table(4,'Test-family index. Each family includes the motion and geometry assertions applicable to its cases.',[['Family','Coverage']]+families,[65,434])
    p('Fifty-four near-endpoint cases cross two social settings, maximum rates of 0.05, 0.10, and 0.20 m/s, common acceleration and braking limits of 0.10, 0.20, and 0.40 m/s², and delays of 0.10, 0.30, and 0.50 s. Calmness is lost with 0.10 m of horizontal travel remaining to the endpoint. All cases complete stopping, retreat, retry, and hold. The largest additional inward stopping travel is 0.065862 m.')
    rows=[['Update interval (s)','Completion (s)','Minimum surface reserve (m)']]
    for dt in [.1,.05,.025]:
        x=by[f'refinement_{dt}'];rows.append([dt,f'{x["completion_s"]:.3f}',f'{x["minimum_surface_gap"]:.9f}'])
    table(5,'Refinement of the temporary-calmness case. Surface reserve is the available gap beyond the required 0.050 m clearance.',rows,[145,145,209])
    p('The minimum surface-reserve difference between the 0.05 and 0.025 s runs is 0.000071933 m. Wake boundaries of 0.32 and 0.34 m admit the endpoint. Boundaries of 0.55 and 0.60 m reject it before inward motion.')

    section('S8. Monte Carlo design and sampled settings')
    p('Two independent Latin hypercube blocks of 4,096 configurations use seeds 271828 and 314159. Continuous parameters use uniform sampling over Table S6, and H takes integer values 1 through 10. The acceleration and braking limits share the sampled value a. The time step remains 0.10 s. Other settings retain Table S1 values.')
    rows=[['Parameter','Sampled range','Units'],['H','Integers 1 to 10','Dimensionless'],['β<sub>H</sub>','0 to 0.10','Dimensionless'],['β<sub>O</sub>','−0.50 to 0.50','Dimensionless'],['β<sub>K</sub>','−1 to 0','Dimensionless'],['β<sub>G</sub>','0 to 1','Dimensionless'],['ℓ<sub>G</sub>','2 to 10','m'],['d<sub>NN,0</sub>','1 to 20','m'],['L<sub>A,ref</sub>','53.7 to 65.7','dB(A)'],['u<sub>max</sub>','0.05 to 0.20','m/s'],['ℓ<sub>slow</sub>','0.10 to 1.00','m'],['κ','0 to 0.50','Dimensionless'],['a','0.10 to 0.40','m/s²'],['τ','0 to 0.50','s'],['δ<sub>p</sub>','0 to 0.030','m'],['δ<sub>o</sub>','0 to 0.020','m'],['ξ<sub>wake</sub>','0 to 0.10','m'],['O, K (score calculations)','0 or 1 each','Dimensionless']]
    table(6,'Monte Carlo parameter ranges.',rows,[190,170,139])
    p('Each configuration uses a frontal approach from 5 m for grouped and solitary animals, under undisturbed conditions and temporary loss of calmness. A fifth trajectory imposes persistent companion absence for the grouped animal. This gives 40,960 trajectories, all with O=K=0. Separate endpoint-score calculations cross the four O,K combinations and both social settings, giving 65,536 score evaluations.')
    p('The wake calculation selects one of three published mean-flow contours, at 0.25, 0.50, or 1.00 times the hover-velocity scale. The contour is scaled to the represented propeller geometry at h=0.25 m. The total boundary adds a 0.004137931 m digitization allowance, sampled position-error allowance, and sampled transfer allowance, then rounds upward to the next centimeter. Each contour occurs 1,365 or 1,366 times within a block.')
    p('The complete regenerated design is data/monte_carlo_parameters.csv. The same draws are used for each matched social comparison. The supplied input copy and regeneration use the same seeds and parameter ordering.')

    section('S9. Monte Carlo outcomes and score envelopes')
    p('All 8,192 configurations admit the 0.60 m endpoint. The smallest configured surface gap after allowances is 0.200971 m, and the smallest configured gap beyond the downwash boundary is 0.115436 m. All physical checks pass. Matched grouped and solitary trajectories have identical motion and completion times for the undisturbed and temporary-calmness cases.')
    rows=[['Outcome','Minimum','5th percentile','Median','95th percentile','Maximum']]
    for kind,name in [('nominal','Uninterrupted time (s)'),('calm','One-retreat time (s)')]:
        x=M[(~M.solitary)&(M.scenario==kind)&M.success].completion_s
        rows.append([name]+[f'{v:.1f}' for v in np.quantile(x,[0,.05,.5,.95,1])])
    for solo,name in [(False,'Grouped endpoint C'),(True,'Solitary endpoint C')]:
        x=M[(M.solitary==solo)&(M.scenario=='nominal')].endpoint_score
        rows.append([name]+[f'{v:.3f}' for v in np.quantile(x,[0,.05,.5,.95,1])])
    table(7,'Observed timing and endpoint-score envelopes for outdoor, uncluttered cases. Times include the final 2 s hold.',rows,[149,70,70,70,70,70])
    figure(5,'Figure_7.pdf','Grouped and solitary score envelopes and completion-time distributions. Upper panels show median scores as solid curves and 5th--95th percentiles as dashed curves. Lower panels show cumulative completion fractions for one retreat and retry (solid) and uninterrupted approach (dashed). With unchanged companion distances, matched grouped and solitary curves coincide.')
    p('Persistent companion absence exceeds the adverse-change threshold in 7,537 grouped configurations. These cases retreat and remain in observation until the deadline. The other 655 configurations complete approach without retreat. The split follows whether sampled β<sub>G</sub> reaches 0.08 after G changes from zero to one. The two blocks have 95th-percentile one-retreat completion times of 295.050 and 300.825 s.')
    rows=[['Social setting','B range','Internal-index range','Comfort Score range']]
    for solo,x in scores.groupby('solitary'):
        rows.append(['Solitary' if solo else 'Grouped',f'{x.B.min():.3f} to {x.B.max():.3f}',f'{x["index"].min():.3f} to {x["index"].max():.3f}',f'{x.score.min():.3f} to {x.score.max():.3f}'])
    table(8,'Observed endpoint ranges across all four enclosure and clutter combinations.',rows,[110,130,130,129])

    section('S10. Grouped and solitary context examples')
    p('For the baseline outdoor, uncluttered case, B=−0.25G. At the configured endpoint, the acoustic contribution is 0.766314. Both an unchanged grouped encounter and an initially solitary encounter have G=B=0 and C=0.558157. For an initially grouped animal, increasing companion distance lowers B relative to this reference. A 1 m increase gives an adverse change of 0.05, and a 1.6 m increase reaches the 0.08 retreat threshold.')
    rows=[['Case','Neighbor distance (m)','G','B','Endpoint C']]
    ps=(59.7-20*math.log10(.6/math.sqrt(200))-45)/55
    for d in [2.5,5,6,6.6,7,10,20]:
        g=max(0.,min(1.,(d-5)/5));b=-.25*g if g else 0.;c=1/(1+math.exp(-(1-ps+b)))
        rows.append(['Initially grouped',d,f'{g:.3f}',f'{b:.3f}',f'{c:.3f}'])
    rows.append(['Companions confirmed absent','Not required','1','−0.250',f'{1/(1+math.exp(-(1-ps-.25))):.3f}'])
    rows.append(['Initially solitary','Not required','0','0',f'{1/(1+math.exp(-(1-ps))):.3f}'])
    table(9,'Context examples at d=0.60 m with initial neighbor distance 5 m. Scores are evaluated at the endpoint independently of whether approach would be interrupted.',rows,[113,117,85,85,99])
    figure(6,'Figure_S6.pdf','Baseline companion-separation contribution G (A) and endpoint score (B), with initial neighbor distance 5 m and coefficient 0.25. Solid curves vary the current grouped neighbor distance. Dashed horizontal lines show the initially solitary values. The horizontal axis applies to the grouped curves.')

    section('S11. Computational files and reproduction',True)
    p('Run the following commands from the package root with Python 3.12 and the listed dependencies:')
    for cmd in ['python source/run_tests.py','python source/run_monte_carlo.py','python source/build_figures.py','python source/build_supplement.py','python source/validate_package.py']:
        p('<font name="Courier" size="9">'+cmd+'</font>')
    table(10,'Package contents.',[['Path','Contents'],['source/controller.py','Score equations, approach rule, bounded motion, and controller'],['source/run_tests.py','Structured simulations and 1,048 checks'],['source/run_monte_carlo.py','Seeded design, paired trajectories, and endpoint-score calculations'],['source/build_figures.py','Current grayscale results figures'],['data/deterministic_runs.json','136 run configurations, events, braking records, and outcomes'],['data/structured_runs.csv','Flat index of the structured runs'],['data/test_checks.json','Individual structured assertions'],['data/*.csv (named scenarios)','51 full-resolution time histories'],['data/monte_carlo_*.csv','Parameter draws, 40,960 trajectory outcomes, and 65,536 endpoint scores'],['inputs/near_wake_boundaries.csv','Transferred contour radii and digitization allowance'],['figures/','Current manuscript and supplementary figure files'],['supplementary/equations.tex','Exact manuscript equation source'],['docs/data_dictionary.md','Record definitions and units'],['SHA256SUMS.txt','File-integrity manifest']],[215,284])
    section('S12. References',True)
    refs=[
      'DJI (2013). Phantom 2 User Manual V1.00.',
      'DJI (2014). Phantom 2 Series Upgrade and New Spare Parts.',
      'Hui, C. T. J., et al. (2021). Quantification of the Psychoacoustic Effect of Noise from Small Unmanned Aerial Vehicles. International Journal of Environmental Research and Public Health 18, 8893. DOI: 10.3390/ijerph18178893.',
      'Kondo, S., Saito, M., Miyashita, H., Nishino, S., and Asahida, Y. (1989). Spatial and social behavior of a beef-cattle group on grazing pasture and in dry-lot. Research Bulletin of the Livestock Farm, Faculty of Agriculture, Hokkaido University 14, 99-105.',
      'Reynolds, C. W. (1999). Steering Behaviors for Autonomous Characters. Game Developers Conference.',
      'Wolf, C. C., et al. (2024). Volumetric wake investigation of a free-flying quadcopter using Shake-The-Box Lagrangian particle tracking. Experiments in Fluids 65, 152. DOI: 10.1007/s00348-024-03880-3.',
      'Young, S. N., Lanciloti, R. J., and Peschel, J. M. (2022). The effects of interface views on performing aerial telemanipulation tasks using small UAVs. International Journal of Social Robotics 14, 213-228.']
    for s in refs:p(s)
    out=ROOT/'supplementary/Supplementary_Material_S1.pdf';tmp=out.with_name('layout.pdf')
    doc=SimpleDocTemplate(str(tmp),pagesize=(595.276,841.89),leftMargin=48,rightMargin=48,topMargin=43,bottomMargin=45,
                          title='Supplementary Material S1',author='')
    doc.build(story,onFirstPage=footer,onLaterPages=footer)
    reader=PdfReader(tmp);writer=PdfWriter();cache={}
    for pg,path,scale,x,y in overlays:
        if path not in cache:cache[path]=PdfReader(path)
        reader.pages[pg].merge_transformed_page(cache[path].pages[0],Transformation().scale(scale).translate(x,y),over=True)
    for page in reader.pages:writer.add_page(page)
    writer.add_metadata({'/Title':'Supplementary Material S1'})
    with out.open('wb') as f:writer.write(f)
    tmp.unlink()
    (ROOT/'supplementary/section_text.html').write_text('\n\n'.join(text_record))
    print(f'Built {out.name}: {len(reader.pages)} pages, {len(overlays)} vector panels')

if __name__=='__main__':build()

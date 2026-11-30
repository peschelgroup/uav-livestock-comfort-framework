"""Regenerate manuscript and supplementary figures from the distributed results."""
from pathlib import Path
import math
import numpy as np
import pandas as pd
from reportlab.pdfgen import canvas
from reportlab.lib.colors import black,HexColor
from plot_helpers import plot,line,label,save
ROOT=Path(__file__).resolve().parents[1]
D=ROOT/'data';F=ROOT/'figures';U=F

def panel(c, x, y, title):
    c.setFont('Helvetica-Bold', 14)
    c.setFillColor(black)
    c.drawCentredString(x + 117.5, y, title)

def trajectories():
    p = U / 'Figure_6.pdf'
    c = canvas.Canvas(str(p), pagesize=(640, 520))
    line(c, 58, 486, 85, 486)
    label(c, 93, 482, 'Interrupted approach', 12)
    line(c, 338, 486, 365, 486, [7, 3])
    label(c, 373, 482, 'Uninterrupted approach', 12)
    baseline = pd.read_csv(D / 'nominal_grouped_5_1.csv')
    for name, x, title in [('calm_grouped.csv', 58, 'A  Calmness interruption'), ('neighbor_grouped.csv', 370, 'B  Companion separation')]:
        panel(c, x, 451, title)
        a = pd.read_csv(D / name)
        for field, y, yl, ylim, yt in [('d', 270, 'Separation (m)', (0, 5.2), [0, 1, 2, 3, 4, 5]), ('score', 65, 'Comfort Score', (0.45, 0.7), [0.45, 0.55, 0.65])]:
            plot(c, x, y, 235, 145, (0, 130), ylim, [0, 40, 80, 120], yt, 'Time (s)', yl, [(a.time, a[field], 0), (baseline.time, baseline[field], 1)])
            if field == 'score':
                if name == 'neighbor_grouped.csv':
                    c.setStrokeColor(HexColor('#777777'))
                    c.setLineWidth(0.7)
                    c.setDash([2, 3])
                    for t in [51.5, 54.5]:
                        c.line(x + t / 130 * 235, y, x + t / 130 * 235, y + 145)
                    c.setDash()
                    label(c, x + 17, y + 157, 'Dip: 3 s neighbor-distance change', 11)
                else:
                    label(c, x + 5, y + 157, 'Calmness does not directly alter C', 11)
    save(c, p)

def monte_carlo():
    params = pd.read_csv(D / 'monte_carlo_parameters.csv')
    runs = pd.read_csv(D / 'monte_carlo_runs.csv')
    ds = np.linspace(0.6, 5, 180)
    p = U / 'Figure_7.pdf'
    c = canvas.Canvas(str(p), pagesize=(640, 510))
    line(c, 58, 476, 85, 476)
    label(c, 93, 472, 'Median / one retreat', 12)
    line(c, 338, 476, 365, 476, [7, 3])
    label(c, 373, 472, '5th-95th / uninterrupted', 12)
    ctx = params.beta_h.to_numpy() * params.H.to_numpy()
    ps = np.clip((params.level_ref.to_numpy()[:, None] - 20 * np.log10(ds[None, :] / math.sqrt(200)) - 45) / 55, 0, 1)
    curves = 1 / (1 + np.exp(-(1 - ps + ctx[:, None])))
    q = np.quantile(curves, [0.05, 0.5, 0.95], axis=0)
    for solo, x in [(False, 58), (True, 370)]:
        panel(c, x, 441, 'B  Solitary' if solo else 'A  Grouped')
        plot(c, x, 265, 235, 145, (0.6, 5), (0.5, 0.9), [0.6, 2, 3, 4, 5], [0.5, 0.6, 0.7, 0.8, 0.9], 'Separation (m)', 'Comfort Score', [(ds, q[0], 1), (ds, q[2], 1), (ds, q[1], 0)])
        series = []
        for kind, idx in [('calm', 0), ('nominal', 1)]:
            z = np.sort(runs[(runs.solitary == solo) & (runs.scenario == kind) & runs.success].completion_s)
            series.append((z, np.arange(1, len(z) + 1) / len(z), idx))
        plot(c, x, 55, 235, 145, (0, 550), (0, 1), [0, 100, 300, 500], [0, 0.25, 0.5, 0.75, 1], 'Completion time (s)', 'Cumulative fraction', series)
    save(c, p)

def social_context():
    x=np.linspace(0,20,301);g=np.clip((x-5)/5,0,1)
    p=F/'Figure_S6.pdf';c=canvas.Canvas(str(p),pagesize=(640,300))
    line(c,58,274,85,274);label(c,93,270,'Initially grouped',12)
    line(c,338,274,365,274,[7,3]);label(c,373,270,'Initially solitary',12)
    panel(c,58,239,'A  Companion separation');panel(c,370,239,'B  Endpoint Comfort Score')
    plot(c,58,62,235,145,(0,20),(0,1),[0,5,10,15,20],[0,.25,.5,.75,1],
         'Neighbor distance (m)','G',[(x,g,0),(x,np.zeros_like(x),1)])
    ps=(59.7-20*np.log10(.6/math.sqrt(200))-45)/55
    C=1/(1+np.exp(-(1-ps-.25*g)));solo=1/(1+np.exp(-(1-ps)))
    plot(c,370,62,235,145,(0,20),(.45,.60),[0,5,10,15,20],[.45,.5,.55,.6],
         'Neighbor distance (m)','Comfort Score',[(x,C,0),(x,np.full_like(x,solo),1)])
    save(c,p)

def interruption_cases():
    p = F / 'Figure_S4.pdf'
    c = canvas.Canvas(str(p), pagesize=(640, 510))
    for row, (name, title, xlim) in enumerate([('absence_grouped', 'Persistent companion absence', (0, 610)), ('detection_grouped', 'Temporary detection loss', (48, 70))]):
        a = pd.read_csv(D / f'{name}.csv')
        y = 285 if row == 0 else 65
        panel(c, 58, y + 171, ('A  ' if row == 0 else 'C  ') + title)
        panel(c, 370, y + 171, 'B  Adverse change' if row == 0 else 'D  Closing-speed request')
        ticks = [0, 200, 400, 600] if row == 0 else [50, 55, 60, 65, 70]
        plot(c, 58, y, 235, 145, xlim, (0, 5.2), ticks, [0, 1, 2, 3, 4, 5], 'Time (s)', 'Separation (m)', [(a.time, a.d, 0)])
        if row == 0:
            plot(c, 370, y, 235, 145, xlim, (0, 0.3), ticks, [0, 0.08, 0.15, 0.25], 'Time (s)', 'D', [(a.time, a.D, 0), (a.time, np.full(len(a), 0.08), 1)])
        else:
            plot(c, 370, y, 235, 145, xlim, (-0.005, 0.085), ticks, [0, 0.04, 0.08], 'Time (s)', 'Requested speed (m/s)', [(a.time, a.desired_closing, 0)])
    save(c, p)

if __name__=='__main__':
    F.mkdir(exist_ok=True)
    trajectories();monte_carlo();social_context();interruption_cases()
    print('Generated manuscript trajectories, Monte Carlo, social context, and interruption figures.')

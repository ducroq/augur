#!/usr/bin/env python3
"""EXP-049 discovery read: does shifting the profile rule to the current price help?

Exploratory, run 2026-12-27, before the Method in docs/experiment-drafts.md was
written. It scores several shifts of the shipped rule on t0 2025-12-08..2026-08-21
(23:00 local, production's anchor) and stops there: later t0s are the draft's
confirmation window and must not be scored by this script. Prints tables, writes
nothing. Host: situla (reads the 2026-12-12 price snapshot in ~/lab/augur).

    PYTHONPATH=. .venv/bin/python scripts/exp049_discovery.py
"""
import sys,warnings; warnings.filterwarnings('ignore'); sys.path.insert(0,'.')
from pathlib import Path
from datetime import timedelta
import numpy as np, pandas as pd
from ml.shadow.evaluate_shadow import load_price_history, load_holiday_dates, TZ_LOCAL
from ml.shadow.update_profile import nl_holidays, weekend_pool, predict_hour
from ml.shadow.metrics import diebold_mariano
P=Path('/home/jeroen/lab/augur/data/training_history_2026-12-12.parquet')
pr=load_price_history(P).to_dict(); hol=nl_holidays([2025,2026,2027])|(load_holiday_dates(P) or set())
H=pd.Timedelta(hours=1); rows=[]
def k6(f,y): 
    i=np.argsort(f,kind='stable')[:6]; return y[i].mean()-np.sort(y)[:6].mean()
hh=np.arange(1,73)
for day in pd.date_range('2025-12-08','2026-08-21',freq='D'):
    t0=(day+pd.Timedelta(hours=23)).tz_localize(TZ_LOCAL).tz_convert('UTC')
    d=day.date(); pool=weekend_pool(hol,d-timedelta(days=100),d+timedelta(days=4))
    def R(ts,a):
        v=predict_hour(ts,a,pr,hol,pool)[0]; return np.nan if v is None else v
    g=lambda ts: pr.get(ts,np.nan)
    now=g(t0)-R(t0,t0-24*H)
    d1=np.mean([g(t0-i*H)-R(t0-i*H,t0-24*H) for i in range(24)])
    f=np.array([R(t0+h*H,t0) for h in hh]); y=np.array([g(t0+h*H) for h in hh])
    A={'R':f}
    for w in (.25,.5,.75): A[f'day_w{w}']=f+w*d1
    for w in (.25,.5,1): A[f'last_const_w{w}']=f+w*now
    for tau in (6,12,24,48): A[f'last_fade{tau}h']=f+now*np.exp(-hh/tau)
    A['day_fade24h']=f+d1*np.exp(-hh/24)
    for b in range(3):
        s=slice(24*b,24*b+24)
        if any(np.isnan(v[s]).any() for v in A.values()) or np.isnan(y[s]).any(): continue
        for n,v in A.items(): rows.append((t0,b+1,n,np.abs(y[s]-v[s]).mean(),k6(v[s],y[s])))
D=pd.DataFrame(rows,columns=['t0','b','arm','mae','k6'])
for m in('mae','k6'):
    t=D.pivot_table(index='arm',columns='b',values=m,sort=False); t['all']=t.mean(axis=1); print(m);print(t.round(2).to_string())
print(D[D.arm=='R'].groupby('b').size().to_dict())
W={m:D.pivot(index=['b','t0'],columns='arm',values=m) for m in('mae','k6')}
for a in('last_fade12h','last_fade24h','last_const_w0.5','day_w0.5'):
    for m in W:
        x=W[m].loc[1]; r=diebold_mariano(x[a].to_numpy(),x.R.to_numpy(),hac_lags=5); print(a,m,'h1-24 diff',round(r.mean_diff,2),'p',round(r.p_value_one_sided,4))
x=W['mae'].loc[1].reset_index(); x['m']=x.t0.dt.strftime('%Y-%m'); print(x.groupby('m')[['R','last_fade12h','last_fade24h']].mean().round(1))

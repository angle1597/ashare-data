#!/usr/bin/env python3
"""4802 market timing switches on equal-weight mainboard.
Frozen rules (no scan):
- EW daily return: mean(close/prev_close-1), point-in-time isST==0 only.
  Any date with missing isST for rows -> whole date fail-closed excluded.
- Signals for day t use data through t-1 only:
  MA20: NAV_{t-1} > mean(NAV_{t-20..t-1})
  MA60: NAV_{t-1} > mean(NAV_{t-60..t-1})
  DDpct: depth=1-NAV/cummax(NAV) (peak since sample start, left-censored);
         percentile rank of depth_{t-1} within trailing 252 depths <=50% -> on.
         (Single 252 window; stacking a 252 peak window under a 252 rank
          window would leave only ~1y evaluation.)
- Common evaluation window: first date all three signals defined.
- Cash return 0. Switch (incl initial entry from cash) cost c in
  {0.25%,0.5%,1%} applied multiplicatively on switch day.
- Baseline: always on (initial entry charged same c).
- Two segments: chronological halves of common window (by trading days).
"""
import pandas as pd, numpy as np, os
SRC=os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
df=pd.read_csv(SRC, usecols=["date","code","close","prev_close","isST"], dtype={"code":str})
print(f"rows_raw={len(df)} dates_raw={df.date.min()}..{df.date.max()} ndays_raw={df.date.nunique()}")
# funnel
miss=df.groupby("date")["isST"].apply(lambda s: s.isna().sum())
bad_dates=miss[miss>0]
print(f"dates_with_missing_isST={len(bad_dates)} first={bad_dates.index.min() if len(bad_dates) else None} last={bad_dates.index.max() if len(bad_dates) else None} missing_rows={int(bad_dates.sum())}")
df=df[~df.date.isin(bad_dates.index)].copy()
print(f"after_failclosed_dates rows={len(df)} dates={df.date.min()}..{df.date.max()} ndays={df.date.nunique()}")
n0=len(df); df=df[df.isST==0]; print(f"excl_ST rows {n0}->{len(df)} removed={n0-len(df)}")
n0=len(df); df=df[(df.close>0)&(df.prev_close>0)]; print(f"valid_price rows {n0}->{len(df)} removed={n0-len(df)}")
df["ret"]=df.close/df.prev_close-1
print(f"ret quantiles min={df.ret.min():.4f} p0.1%={df.ret.quantile(0.001):.4f} p99.9%={df.ret.quantile(0.999):.4f} max={df.ret.max():.4f} |ret|>21% rows={int((df.ret.abs()>0.21).sum())}")
g=df.groupby("date")["ret"].agg(["mean","count"]).rename(columns={"mean":"ew_ret","count":"n"})
print(f"EW constituents/day min={g.n.min()} median={g.n.median():.0f} max={g.n.max()}")
g["nav"]=(1+g.ew_ret).cumprod()
# signals shifted: compute on NAV through t-1
nav=g.nav
ma20=nav.rolling(20).mean(); ma60=nav.rolling(60).mean()
depth=1-nav/nav.cummax()
# percentile rank of current depth within trailing 252 (incl current), as of t-1 after shift
def pct_rank(x):
    return (x<=x.iloc[-1]).mean()
depth_pct=depth.rolling(252).apply(pct_rank, raw=False)
sig=pd.DataFrame({
 "MA20":(nav>ma20).astype(float).where(ma20.notna()),
 "MA60":(nav>ma60).astype(float).where(ma60.notna()),
 "DDpct50":(depth_pct<=0.50).astype(float).where(depth_pct.notna()),
 "BASE":1.0,
}).shift(1)  # position for day t from t-1 info; BASE unaffected conceptually
sig["BASE"]=1.0
common=sig.dropna(subset=["MA20","MA60","DDpct50"]).index
start=common[0]
ev=g.loc[start:].copy(); pos=sig.loc[start:]
print(f"common_eval {ev.index[0]}..{ev.index[-1]} ndays={len(ev)} (EW history from {g.index[0]})")
print(f"EW full-period terminal(to {g.index[-1]})={g.nav.iloc[-1]:.4f} maxDD_full={(g.nav/g.nav.cummax()-1).min():.4f}")

def metrics(net_ret, position, switches_mask):
    nav_s=(1+net_ret).cumprod()
    # include starting 1 for DD
    nav_ext=pd.concat([pd.Series([1.0]), nav_s.reset_index(drop=True)], ignore_index=True)
    dd=(nav_ext/nav_ext.cummax()-1).min()
    return nav_s.iloc[-1], dd, int(switches_mask.sum()), position.mean()*100

costs=[0.0025,0.005,0.01]
strategies=["BASE","MA20","MA60","DDpct50"]
half=len(ev)//2
segments=[("FULL",ev.index),("SEG1",ev.index[:half]),("SEG2",ev.index[half:])]
print(f"segments SEG1 {ev.index[0]}..{ev.index[half-1]} n={half} SEG2 {ev.index[half]}..{ev.index[-1]} n={len(ev)-half}")
rows=[]
for strat in strategies:
    p=pos[strat]
    prev=p.shift(1).fillna(0.0)  # start in cash
    switch=(p!=prev)
    for c in costs:
        net=(1+p*ev.ew_ret)*(1-c*switch)-1
        for seg,idx in segments:
            term,dd,nsw,expo=metrics(net.loc[idx],p.loc[idx],switch.loc[idx])
            rows.append(dict(strategy=strat,cost_pct=c*100,segment=seg,terminal=round(term,4),
                             maxDD_pct=round(dd*100,2),switches=nsw,exposure_pct=round(expo,1)))
            print(f"{strat:8s} cost={c*100:.2f}% {seg:4s} terminal={term:.4f} maxDD={dd*100:.2f}% switches={nsw} exposure={expo:.1f}%")
res=pd.DataFrame(rows)
res.to_csv(os.path.join(os.path.dirname(os.path.abspath(__file__)),"results.csv"),index=False)
# gross (no cost) reference full
for strat in strategies:
    p=pos[strat]; net=p*ev.ew_ret
    term,dd,_,expo=metrics(net,p,p!=p.shift(1).fillna(0))
    print(f"GROSS {strat:8s} terminal={term:.4f} maxDD={dd*100:.2f}% exposure={expo:.1f}%")
print("formal_pass=0 trials=3 frozen switches x3 cost sensitivities (no parameter scan)")

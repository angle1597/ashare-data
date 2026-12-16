#!/usr/bin/env python3
"""HELPER 4915: W4 same-day one-per-day selection rules vs basket, h=1.
Variants (trials=4; random 1000 seeds distribution only, no seed picking):
 1 lowest entry open price; 2 largest t-1 amount; 3 random one/day; 4 basket all.
Frozen W4 per SPEC_4915_4919.md. formal_pass=0 (robustness only).
"""
import hashlib, numpy as np, pandas as pd
from pathlib import Path

DATA = Path.home()/"workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
COSTS=[0.0025,0.005,0.01]; H=1

print("sha256", hashlib.sha256(DATA.read_bytes()).hexdigest())
df=pd.read_csv(DATA,dtype={"code":str},parse_dates=["date"],
               usecols=["date","code","open","close","amount","prev_close","isST"])
print(f"rows={len(df)} codes={df.code.nunique()} {df.date.min().date()}..{df.date.max().date()} isST_missing={df.isST.isna().sum()}")
df=df.sort_values(["code","date"]).reset_index(drop=True)
g=df.groupby("code",sort=False)
df["ret_c"]=df.close/df.prev_close-1
df["limit"]=df.ret_c>=0.098
df["limit_dn"]=df.ret_c<=-0.098
# pos60 at each row: (close-min60)/(max60-min60), min_periods=60
roll=g["close"].rolling(60,min_periods=60)
mn=roll.min().reset_index(level=0,drop=True); mx=roll.max().reset_index(level=0,drop=True)
df["pos60"]=(df.close-mn)/(mx-mn)
for k in (1,2,3):
    df[f"limit_m{k}"]=g["limit"].shift(k)
df["pos60_m1"]=g["pos60"].shift(1)
df["amount_m1"]=g["amount"].shift(1)
df["gap"]=df.open/df.prev_close-1
df["pos_in_code"]=g.cumcount()

# funnel (sequential)
steps=[
 ("all_rows", pd.Series(True,index=df.index)),
 ("t-1_limit_approx>=9.8%", df.limit_m1==True),
 ("t-2_no_limit", df.limit_m2==False),
 ("t-3_no_limit", df.limit_m3==False),
 ("pos60_t-1<=0.5(NaN dropped)", df.pos60_m1<=0.5),
 ("gap_in[-4%,-3%]", df.gap.between(-0.04,-0.03)),
 ("entry_isST==0(missing fail-closed)", df.isST==0),
 ("entry_open>=3", df.open>=3),
]
mask=pd.Series(True,index=df.index)
for name,cond in steps:
    mask &= cond.fillna(False)
    print(f"funnel {name}: {int(mask.sum())}")
sig=df[mask].copy()
print(f"FINAL={len(sig)} signal_days={sig.date.nunique()} signals_per_day_max={sig.groupby('date').size().max()} multi_days={int((sig.groupby('date').size()>1).sum())}")
assert len(sig)==111, f"FINAL {len(sig)} != 111"

# exit: close t+1 per code; defer past limit-down closes, max +5 trading days
# build per-code arrays via index position within code
# map (code,pos)->row idx for exit lookup: use arrays aligned by sorted df; codes contiguous
code_start=df.groupby("code").head(1).set_index("code").index  # placeholder
starts={}; lens={}
for code,sub in df.groupby("code",sort=False):
    starts[code]=sub.index[0]; lens[code]=len(sub)
close=df.close.to_numpy(); ldn=df.limit_dn.to_numpy(); dates=df.date.to_numpy()
rows=[]; deferrals=0; drops=0; deferred_trades=0
for r in sig.itertuples():
    s=starts[r.code]; p=r.pos_in_code; j=p+H; ext=0
    while True:
        if j>=lens[r.code]: drops+=1; break
        if ldn[s+j] and ext<5:
            ext+=1; j+=1; continue
        if ldn[s+j]: drops+=1; break
        deferrals+=ext; deferred_trades+= int(ext>0)
        rows.append(dict(date=r.date,code=r.code,open=r.open,amount_m1=r.amount_m1,
                         exit_close=close[s+j],exit_date=dates[s+j],defer=ext,
                         gross=close[s+j]/r.open-1))
        break
tr=pd.DataFrame(rows)
print(f"trades_with_exit={len(tr)} deferral_days={deferrals} deferred_trades={deferred_trades} drops={drops}")
for c in COSTS: tr[f"net_{c}"]=(1+tr.gross)*(1-c)-1
tr["year"]=tr.date.dt.year
iso=tr.date.dt.isocalendar(); tr["week"]=iso.year.astype(str)+"-"+iso.week.astype(str).str.zfill(2)

# control: per signal date, eligible (isST==0, open>=3) mean gross open t -> close t+1, no deferral
df["close_p1"]=g["close"].shift(-1)
elig=df[(df.isST==0)&(df.open>=3)&df.close_p1.notna()].copy()
elig["gross_ctrl"]=elig.close_p1/elig.open-1
ctrl_day=elig.groupby("date").gross_ctrl.mean()
sig_days=sorted(tr.date.unique())
ctrl={d:ctrl_day.get(d,np.nan) for d in sig_days}
print(f"control_days={sum(pd.notna(v) for v in ctrl.values())}/{len(sig_days)}")

def terminal(day_ret): return float(np.prod(1+np.asarray(day_ret,dtype=float)))
def maxdd(day_ret):
    eq=np.cumprod(1+np.asarray(day_ret,dtype=float)); peak=np.maximum.accumulate(eq)
    return float((eq/peak-1).min())
def weekly_t(dates,rets):
    s=pd.DataFrame({"date":dates,"r":rets}); iso=s.date.dt.isocalendar()
    s["week"]=iso.year.astype(str)+"-"+iso.week.astype(str).str.zfill(2)
    w=s.groupby("week").r.mean()
    t=w.mean()/(w.std(ddof=1)/np.sqrt(len(w))) if len(w)>1 and w.std(ddof=1)>0 else np.nan
    return float(t),len(w),float(w.mean())

def summarise(name,day_df,per_trade):
    """day_df: date + net_c columns (day return); per_trade: trades subset (for mean/med/win)"""
    print(f"\n== {name} days={len(day_df)} trades={len(per_trade)} ==")
    for c in COSTS:
        print(f" terminal cost{c*100:g}%={terminal(day_df[f'net_{c}']):.4f} maxDD={maxdd(day_df[f'net_{c}']):.4f}")
    r=per_trade["net_0.005"]
    print(f" per_trade@0.5% mean={r.mean():.4f} median={r.median():.4f} win={float((r>0).mean()):.4f}")
    for label,sub in [("2024",day_df[day_df.date.dt.year==2024]),
                      ("2025-26",day_df[day_df.date.dt.year>=2025]),
                      ("2024y",day_df[day_df.date.dt.year==2024]),
                      ("2025y",day_df[day_df.date.dt.year==2025]),
                      ("2026y",day_df[day_df.date.dt.year==2026])]:
        if len(sub): print(f" seg {label} days={len(sub)} terminal@0.5%={terminal(sub['net_0.005']):.4f} maxDD@0.5%={maxdd(sub['net_0.005']):.4f}")
        else: print(f" seg {label} days=0 terminal@0.5%=NA")
    t,nw,wm=weekly_t(day_df.date,day_df["net_0.005"])
    print(f" weekly_t@0.5%={t:.3f} n_weeks={nw} weekly_mean={wm:.4f}")
    # control weighted by trades that day (basket: signals; single:1) -- day_df carries w
    cd=np.array([ctrl[d] for d in day_df.date]); w=day_df.w.to_numpy(dtype=float)
    cmean=float(np.average(cd,weights=w))
    print(f" control_mean_gross_weighted={cmean:.4f} variant_day_mean_net0.5={day_df['net_0.005'].mean():.4f} diff_mean={day_df['net_0.005'].mean()-cmean:.4f} (approx: net vs gross, deferral only variant)")
    # weekly diff t approx
    s=pd.DataFrame({"date":day_df.date.values,"diff":day_df["net_0.005"].to_numpy()-cd})
    iso=pd.to_datetime(s.date).dt.isocalendar(); s["week"]=iso.year.astype(str)+"-"+iso.week.astype(str).str.zfill(2)
    wd=s.groupby("week")["diff"].mean()
    dt=wd.mean()/(wd.std(ddof=1)/np.sqrt(len(wd))) if len(wd)>1 else np.nan
    print(f" weekly_diff_t_approx={dt:.3f} n_weeks={len(wd)}")

# variant selections
sel_low=tr.sort_values(["date","open","code"]).groupby("date").head(1)
sel_amt=tr.sort_values(["date","amount_m1","code"],ascending=[True,False,True]).groupby("date").head(1)
def day_frame(sel):
    d=sel.groupby("date")[[f"net_{c}" for c in COSTS]].mean().reset_index(); d["w"]=sel.groupby("date").size().values; return d
summarise("V1_lowest_open",day_frame(sel_low),sel_low)
summarise("V2_max_t-1_amount",day_frame(sel_amt),sel_amt)
summarise("V4_basket_all",day_frame(tr),tr)
print("\nV1 picks:",", ".join(f"{d.date()}:{c}" for d,c in zip(sel_low.date,sel_low.code))[:0] or f"{len(sel_low)} picks")
print("overlap V1∩V2 same code/day:",int(sel_low.merge(sel_amt,on=['date','code']).shape[0]),"/",len(sel_low))

# V3 random: 1000 seeds, one per day, distribution only
by_day={d:sub for d,sub in tr.groupby("date")}
days=sorted(by_day)
res={c:[] for c in COSTS}; dd=[]; wt=[]; seg={"2024":[],"2025-26":[],"2025y":[],"2026y":[]}; pt_mean=[]; pt_med=[]; pt_win=[]
for seed in range(1000):
    rng=np.random.default_rng(seed)
    idx=[by_day[d].index[rng.integers(len(by_day[d]))] for d in days]
    s=tr.loc[idx].sort_values("date")
    for c in COSTS: res[c].append(terminal(s[f"net_{c}"]))
    dd.append(maxdd(s["net_0.005"])); wt.append(weekly_t(s.date,s["net_0.005"])[0])
    for lab,sub in [("2024",s[s.year==2024]),("2025-26",s[s.year>=2025]),("2025y",s[s.year==2025]),("2026y",s[s.year==2026])]:
        seg[lab].append(terminal(sub["net_0.005"]) if len(sub) else np.nan)
    r=s["net_0.005"]; pt_mean.append(r.mean()); pt_med.append(r.median()); pt_win.append((r>0).mean())
def dist(name,arr):
    a=np.asarray(arr,dtype=float); a=a[~np.isnan(a)]
    print(f" {name}: median={np.median(a):.4f} p10={np.percentile(a,10):.4f} p90={np.percentile(a,90):.4f} min={a.min():.4f} max={a.max():.4f} frac>1={float((a>1).mean()):.3f}")
print(f"\n== V3_random_one_per_day seeds=1000 days={len(days)} trades_per_seed={len(days)} ==")
for c in COSTS: dist(f"terminal cost{c*100:g}%",res[c])
dist("maxDD@0.5%",dd); dist("weekly_t@0.5%",wt)
for lab in seg: dist(f"seg {lab} terminal@0.5%",seg[lab])
dist("per_trade_mean@0.5%",pt_mean); dist("per_trade_median@0.5%",pt_med); dist("per_trade_win@0.5%",pt_win)
# random control (weight 1/day, same all seeds)
cd=np.array([ctrl[d] for d in days]); print(f" control_mean_gross_weighted(1/day)={cd.mean():.4f}")
print("\ntrials=4 variants (+random 1000 seeds distribution only, no seed selection)")
print("formal_pass=0")

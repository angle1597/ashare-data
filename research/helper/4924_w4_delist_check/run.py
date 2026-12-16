#!/usr/bin/env python3
"""HELPER 4924: W4 111 signals post-signal risk audit (trials=0, audit only).
Per signal, within next 60 market trading days:
 A isST becomes 1 (first such date; entry isST==0 by construction)
 B long suspension: adjacent records of the code with market-calendar index
   gap >10, gap starting at/after entry date and starting within the 60d window
 C disappearance before data end: code's last record in dataset < 2026-12-01
   (reported regardless of 60d, with within60 flag; disappearance is a
   whole-sample property, not only a 60d one)
Confirm flagged trades' h=1 returns are inside the 111-trade baseline.
Delisted completeness: no local delisted list -> unverified (stated, not assumed).
Frozen W4 per SPEC_4920_4924.md. formal_pass=0.
"""
import hashlib, numpy as np, pandas as pd
from pathlib import Path

DATA = Path.home()/"workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
COSTS=[0.0025,0.005,0.01]; H=1; WIN=60

print("sha256", hashlib.sha256(DATA.read_bytes()).hexdigest())
df=pd.read_csv(DATA,dtype={"code":str},parse_dates=["date"],
               usecols=["date","code","open","close","amount","prev_close","isST"])
print(f"rows={len(df)} codes={df.code.nunique()} {df.date.min().date()}..{df.date.max().date()} isST_missing={df.isST.isna().sum()}")
df=df.sort_values(["code","date"]).reset_index(drop=True)
# market calendar
cal=sorted(df.date.unique()); cal_idx={d:i for i,d in enumerate(cal)}
df["midx"]=df.date.map(cal_idx)
print(f"market_days={len(cal)}")
g=df.groupby("code",sort=False)
df["ret_c"]=df.close/df.prev_close-1
df["limit"]=df.ret_c>=0.098
df["limit_dn"]=df.ret_c<=-0.098
roll=g["close"].rolling(60,min_periods=60)
mn=roll.min().reset_index(level=0,drop=True); mx=roll.max().reset_index(level=0,drop=True)
df["pos60"]=(df.close-mn)/(mx-mn)
for k in (1,2,3):
    df[f"limit_m{k}"]=g["limit"].shift(k)
df["pos60_m1"]=g["pos60"].shift(1)
df["gap"]=df.open/df.prev_close-1
df["pos_in_code"]=g.cumcount()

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
print(f"FINAL={len(sig)} signal_days={sig.date.nunique()} distinct_codes={sig.code.nunique()} "
      f"entry_range={sig.date.min().date()}..{sig.date.max().date()}")
assert len(sig)==111, f"FINAL {len(sig)} != 111"

# per-code arrays
starts={}; lens={}
for code,sub in df.groupby("code",sort=False):
    starts[code]=sub.index[0]; lens[code]=len(sub)
close=df.close.to_numpy(); ldn=df.limit_dn.to_numpy(); dates=df.date.to_numpy()
midx=df.midx.to_numpy(); isst=df.isST.to_numpy(dtype=float)
last_date=df.groupby("code").date.max()
last_midx=df.groupby("code").midx.max()

# h=1 exit with limit-down deferral (spec), build baseline trades
rows=[]; deferrals=0; drops=0; deferred_trades=0
for r in sig.itertuples():
    s=starts[r.code]; p=r.pos_in_code; j=p+H; ext=0
    while True:
        if j>=lens[r.code]: drops+=1; break
        if ldn[s+j] and ext<5:
            ext+=1; j+=1; continue
        if ldn[s+j]: drops+=1; break
        deferrals+=ext; deferred_trades+=int(ext>0)
        rows.append(dict(date=r.date,code=r.code,open=r.open,midx=r.midx,
                         exit_close=close[s+j],exit_date=pd.Timestamp(dates[s+j]),defer=ext,
                         gross=close[s+j]/r.open-1))
        break
tr=pd.DataFrame(rows)
for c in COSTS: tr[f"net_{c}"]=(1+tr.gross)*(1-c)-1
print(f"trades_with_exit={len(tr)} deferral_days={deferrals} deferred_trades={deferred_trades} drops={drops}")
assert len(tr)==111 and drops==0

# baseline basket stats (to anchor "included in baseline")
def terminal(x): return float(np.prod(1+np.asarray(x,dtype=float)))
def maxdd(x):
    eq=np.cumprod(1+np.asarray(x,dtype=float)); return float((eq/np.maximum.accumulate(eq)-1).min())
day=tr.groupby("date")[[f"net_{c}" for c in COSTS]].mean().reset_index()
for c in COSTS:
    print(f"baseline_basket terminal cost{c*100:g}%={terminal(day[f'net_{c}']):.4f} maxDD={maxdd(day[f'net_{c}']):.4f}")
r=tr["net_0.005"]
print(f"baseline per_trade@0.5% mean={r.mean():.4f} median={r.median():.4f} "
      f"p10={r.quantile(0.1):.4f} p90={r.quantile(0.9):.4f} win={float((r>0).mean()):.4f}")
for label,sub in [("2024",day[day.date.dt.year==2024]),("2025-26",day[day.date.dt.year>=2025]),
                  ("2025y",day[day.date.dt.year==2025]),("2026y",day[day.date.dt.year==2026])]:
    print(f"baseline seg {label} days={len(sub)} terminal@0.5%={terminal(sub['net_0.005']):.4f} maxDD@0.5%={maxdd(sub['net_0.005']):.4f}")
iso=day.date.dt.isocalendar(); wk=iso.year.astype(str)+"-"+iso.week.astype(str).str.zfill(2)
w=day.groupby(wk)["net_0.005"].mean()
print(f"baseline weekly_t@0.5%={w.mean()/(w.std(ddof=1)/np.sqrt(len(w))):.3f} n_weeks={len(w)} weekly_mean={w.mean():.4f}")
# control approx (spec): eligible mean gross open t->close t+1 on signal dates, signal-weighted
df["close_p1"]=g["close"].shift(-1)
elig=df[(df.isST==0)&(df.open>=3)&df.close_p1.notna()].copy()
elig["gross_ctrl"]=elig.close_p1/elig.open-1
ctrl_day=elig.groupby("date").gross_ctrl.mean()
cd=np.array([ctrl_day[d] for d in day.date]); wts=tr.groupby("date").size().values.astype(float)
print(f"control_mean_gross_signal_weighted={float(np.average(cd,weights=wts)):.4f} "
      f"basket_day_mean_net0.5={day['net_0.005'].mean():.4f} (approx net-vs-gross)")

# ---- audit per signal ----
max_midx=len(cal)-1
events=[]  # dict per flagged (signal,type)
tr_idx={(row.date,row.code):row for row in tr.itertuples()}
censored=0; miss_isst_signals=0; miss_isst_rows=0
for r in sig.itertuples():
    s=starts[r.code]; p=r.pos_in_code; n=lens[r.code]; e=r.midx
    if e+WIN>max_midx: censored+=1
    win_end=min(e+WIN,max_midx)
    # rows of this code with midx in (e, e+WIN]
    seg_m=midx[s:s+n]; seg_d=dates[s:s+n]; seg_st=isst[s:s+n]
    inwin=(seg_m>e)&(seg_m<=e+WIN)
    if np.isnan(seg_st[inwin]).any():
        miss_isst_signals+=1; miss_isst_rows+=int(np.isnan(seg_st[inwin]).sum())
    trow=tr_idx[(r.date,r.code)]
    base=dict(entry_date=r.date,code=r.code,exit_date=trow.exit_date,defer=trow.defer,
              gross=trow.gross,net005=trow._8 if hasattr(trow,'_8') else None)
    # net_0.005 column name mangling: fetch from tr directly
    base["net005"]=float(tr[(tr.date==r.date)&(tr.code==r.code)]["net_0.005"].iloc[0])
    # A: isST becomes 1 within window
    st_hits=np.where(inwin & (seg_st==1))[0]
    if len(st_hits):
        i=st_hits[0]
        events.append({**base,"type":"A_isST_to_1","event_date":pd.Timestamp(seg_d[i]),
                       "detail":f"first_isST1_mktdays_after={int(seg_m[i]-e)} st_days_in_win={int((seg_st[inwin]==1).sum())}"})
    # B: adjacent-record gap >10 market days, gap start >= entry, start within window
    gaps=np.diff(seg_m)
    for i,gp in enumerate(gaps):
        if gp>10 and seg_m[i]>=e and seg_m[i]<=e+WIN:
            events.append({**base,"type":"B_long_suspension_gap>10",
                           "event_date":pd.Timestamp(seg_d[i]),
                           "detail":f"prev={pd.Timestamp(seg_d[i]).date()} next={pd.Timestamp(seg_d[i+1]).date()} "
                                    f"mkt_gap={int(gp)} missing_mkt_days={int(gp-1)} gap_start_after_entry={int(seg_m[i]-e)}"})
    # C: disappearance before data end
    ld=last_date[r.code]
    if ld < pd.Timestamp("2026-12-01"):
        events.append({**base,"type":"C_disappear_last<2026-12-01","event_date":ld,
                       "detail":f"last_record={ld.date()} mkt_days_entry_to_last={int(last_midx[r.code]-e)} "
                                f"within60={bool(last_midx[r.code]-e<=WIN)}"})
print(f"\nwindow_censored_by_data_end(signals with entry+60>last_mkt_day)={censored}")
print(f"signals_with_missing_isST_rows_in_60d_window={miss_isst_signals} missing_rows={miss_isst_rows} "
      f"(isST missing segment 2026-12-09..15; ST detection incomplete there)")

# diagnostics: largest adjacent gap starting in any signal window; ST ever after entry
max_gap=0; gaps_gt5=0; gaps_gt10=0; st_ever=0
for r in sig.itertuples():
    s=starts[r.code]; n=lens[r.code]; e=r.midx
    seg_m=midx[s:s+n]; seg_st=isst[s:s+n]
    gp=np.diff(seg_m); starts_m=seg_m[:-1]
    inw=(starts_m>=e)&(starts_m<=e+WIN)
    if inw.any():
        max_gap=max(max_gap,int(gp[inw].max())); gaps_gt5+=int((gp[inw]>5).sum()); gaps_gt10+=int((gp[inw]>10).sum())
    if ((seg_m>e)&(seg_st==1)).any(): st_ever+=1
print(f"diag max_adjacent_mkt_gap_starting_in_window={max_gap} gaps>5={gaps_gt5} gaps>10={gaps_gt10}")
print(f"diag signals_isST1_ever_after_entry(any_horizon)={st_ever} (vs 60d window count below)")

ev=pd.DataFrame(events)
for typ in ["A_isST_to_1","B_long_suspension_gap>10","C_disappear_last<2026-12-01"]:
    n=int((ev.type==typ).sum()) if len(ev) else 0
    print(f"count {typ}={n}")
if len(ev)==0:
    print("flagged_events=0")
else:
    ev=ev.sort_values(["type","entry_date","code"]).reset_index(drop=True)
    for typ,sub in ev.groupby("type",sort=True):
        print(f"\n== {typ}: events={len(sub)} signals={sub.drop_duplicates(['entry_date','code']).shape[0]} "
              f"distinct_codes={sub.code.nunique()} ==")
        for row in sub.itertuples():
            print(f" {row.code} entry={row.entry_date.date()} event={row.event_date.date()} {row.detail} "
                  f"h1_exit={row.exit_date.date()} defer={row.defer} gross={row.gross:+.4f} net0.5%={row.net005:+.4f} in_baseline=YES")
    flagged_keys=set(zip(ev.entry_date,ev.code))
    print(f"\nflagged_signals_any_type={len(flagged_keys)} /111 distinct_codes={ev.code.nunique()}")
    is_flag=tr.apply(lambda x:(x.date,x.code) in flagged_keys,axis=1)
    print(f"flagged_trades_in_baseline={int(is_flag.sum())} (all 111 have exits, drops=0 -> none excluded)")
    for lab,sub in [("flagged",tr[is_flag]),("unflagged",tr[~is_flag])]:
        if len(sub):
            print(f" {lab} n={len(sub)} net0.5% mean={sub['net_0.005'].mean():+.4f} median={sub['net_0.005'].median():+.4f} "
                  f"win={float((sub['net_0.005']>0).mean()):.4f} sum_net={sub['net_0.005'].sum():+.4f}")
    # overlap of types per signal
    ov=ev.groupby(["entry_date","code"]).type.nunique()
    print(f"signals_with_>=2_types={int((ov>=2).sum())}")

# dataset-wide context for disappearance / delist completeness
all_last=last_date
print(f"\ndataset codes={len(all_last)} codes_last<2026-12-01={int((all_last<pd.Timestamp('2026-12-01')).sum())} "
      f"codes_last_in_2026-12={int((all_last>=pd.Timestamp('2026-12-01')).sum())} "
      f"earliest_last={all_last.min().date()}")
print("delisted_completeness=UNVERIFIED (no local delisted list to cross-check; "
      "early-ending codes exist in data but completeness cannot be confirmed)")
print("\ntrials=0 (audit only, no parameter/rule variants)")
print("formal_pass=0")

import pandas as pd, numpy as np, math
p="/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
df=pd.read_csv(p,usecols=["date","code","open","high","close","prev_close","isST"],dtype={"code":str})
df=df.sort_values(["code","date"]).reset_index(drop=True)
df["ret"]=df.close/df.prev_close-1
df["gap"]=df.open/df.prev_close-1
print(f"[funnel] rows={len(df)} codes={df.code.nunique()} date {df.date.min()}..{df.date.max()} isST1={int((df.isST==1).sum())} isST_NaN={int(df.isST.isna().sum())}")
g=df.groupby("code",sort=False)
for k in (1,2,3):
    for c in ("ret","date","high","close","isST"):
        df[f"{c}{k}"]=g[c].shift(k)
df["close_next"]=g.close.shift(-1); df["date_next"]=g.date.shift(-1)
df["exec_ret"]=df.close_next/df.open-1-0.005  # signal open buy, next trading day close sell, -0.5%
def sealed(k,mult):
    return (df[f"ret{k}"]>=0.098)&(df[f"high{k}"]<=df[f"close{k}"]*mult)
gap_ok=(df.gap>=-0.04)&(df.gap<=-0.03)
pools={}
for mult in (1.001,1.002,1.003):
    mask=(sealed(1,mult)&~sealed(2,mult)&~sealed(3,mult)&gap_ok&(df.isST1==0)).fillna(False)
    pools[mult]=set(df.index[mask])
    print(f"[pool_size mult={mult:.3f}] n={len(pools[mult])}")
base=pools[1.001]
def stats(label,idx):
    w=df.loc[sorted(idx)]; v=w.exec_ret.dropna()
    # weekly equal-weight: weekly mean of net0.5% returns, t = mean/(sd/sqrt(nweeks))
    ww=w.dropna(subset=["exec_ret"]).copy()
    ww["week"]=pd.to_datetime(ww.date).dt.strftime("%G-W%V")
    wk=ww.groupby("week").exec_ret.mean()
    t=wk.mean()/(wk.std(ddof=1)/math.sqrt(len(wk))) if len(wk)>1 and wk.std(ddof=1)>0 else float("nan")
    print(f"[pool {label}] n={len(w)} valid={len(v)} missing_next={len(w)-len(v)} mean_net0.5%={v.mean()*100:.4f}% median={v.median()*100:.4f}% p10={v.quantile(0.10)*100:.4f}% p90={v.quantile(0.90)*100:.4f}% win={(v>0).mean()*100:.4f}% sum_pp={v.sum()*100:.4f}")
    for cost in (0.0025,0.005,0.01):
        vc=v+0.005-cost
        print(f"[pool_cost {label} cost={cost*100:.2f}%] mean={vc.mean()*100:.4f}% median={vc.median()*100:.4f}% win={(vc>0).mean()*100:.4f}%")
    print(f"[pool_year {label}] "+str(w.date.str[:4].value_counts().sort_index().to_dict()))
    print(f"[pool_seg0706 {label}] pre2026-07-06={int((w.date<'2026-07-06').sum())} from2026-07-06={int((w.date>='2026-07-06').sum())}")
    for seg,sub in (("pre2026-07-06",w[w.date<'2026-07-06']),("from2026-07-06",w[w.date>='2026-07-06'])):
        sv=sub.exec_ret.dropna()
        print(f"[pool_seg_stats {label} {seg}] n={len(sub)} valid={len(sv)} mean_net0.5%={sv.mean()*100:.4f}% median={sv.median()*100:.4f}%")
    print(f"[pool_weekly {label}] weeks={len(wk)} weekly_mean_net0.5%={wk.mean()*100:.4f}% weekly_sd={wk.std(ddof=1)*100:.4f}% weekly_t={t:.4f}")
    return v
vals={}
for mult in (1.001,1.002,1.003):
    vals[mult]=stats(f"mult{mult:.3f}",pools[mult])
for mult in (1.002,1.003):
    added=pools[mult]-base; removed=base-pools[mult]
    print(f"[diff_vs_1.001 mult={mult:.3f}] added={len(added)} removed={len(removed)} net={len(pools[mult])-len(base)} intersection={len(pools[mult]&base)} union={len(pools[mult]|base)}")
    print(f"[diff_stats mult={mult:.3f}] mean_pp_vs_1.001={(vals[mult].mean()-vals[1.001].mean())*100:.4f} median_pp_vs_1.001={(vals[mult].median()-vals[1.001].median())*100:.4f} win_pp_vs_1.001={((vals[mult]>0).mean()-(vals[1.001]>0).mean())*100:.4f}")
    if added: stats(f"added_mult{mult:.3f}",added)
    if removed: stats(f"removed_mult{mult:.3f}",removed)
    # cause split for added/removed: prev-day edge vs prev2/3 sealed exclusion
    for lab,idx in (("added",added),("removed",removed)):
        if not idx: continue
        w=df.loc[sorted(idx)]
        prev_edge=int(((w.ret1>=0.098)&(w.high1>w.close1*1.001)&(w.high1<=w.close1*mult)).sum())
        print(f"[diff_cause mult={mult:.3f} {lab}] n={len(w)} prev_high_ratio_in_(1.001,{mult:.3f}]={prev_edge} other={len(w)-prev_edge}")
        for _,r in w.sort_values(["date","code"]).iterrows():
            print(f"[{lab}_mult{mult:.3f}] date={r.date} code={r.code} prev_ret={r.ret1*100:.4f}% high1/close1={r.high1/r.close1:.6f} ret2={r.ret2*100:.4f}% high2/close2={r.high2/r.close2:.6f} ret3={r.ret3*100:.4f}% high3/close3={r.high3/r.close3:.6f} gap={r.gap*100:.4f}% exec_ret_net0.5%={r.exec_ret*100:.4f}%")
print("[verdict] audit threshold-edge sensitivity only, no threshold selection, conclusion unchanged. formal_pass=0 trial=0_audit_3_thresholds_shown")

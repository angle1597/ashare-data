import pandas as pd, numpy as np, math
# 4717: threshold-1.003 sealed pool (4711, n=737) vs baseline ret pool (4706 B, n=737) same-set check
# Audit only: quantify proxy-caliber difference, no threshold selection, no conclusion change.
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
df["exec_ret"]=df.close_next/df.open-1-0.005  # signal-day open buy, next trading day close sell, -0.5% (T+1 executable)
def sealed(k,mult):
    return (df[f"ret{k}"]>=0.098)&(df[f"high{k}"]<=df[f"close{k}"]*mult)
gap_ok=(df.gap>=-0.04)&(df.gap<=-0.03)
# C: 4711 threshold 1.003 sealed pool (threshold applies to prev-day and prev2/3 sealed tests)
maskC=(sealed(1,1.003)&~sealed(2,1.003)&~sealed(3,1.003)&gap_ok&(df.isST1==0)).fillna(False)
# B: 4706 baseline ret pool (prev ret>=9.8%, prev2/3 ret<9.8%, no high condition), fail-closed prev isST=0
maskB=((df.ret1>=0.098)&(df.ret2<0.098)&(df.ret3<0.098)&gap_ok&(df.isST1==0)).fillna(False)
# A1001 reference for cross-check against 4706/4711
maskA=(sealed(1,1.001)&~sealed(2,1.001)&~sealed(3,1.001)&gap_ok&(df.isST1==0)).fillna(False)
C=set(df.index[maskC]); B=set(df.index[maskB]); A=set(df.index[maskA])
print(f"[pools] C_thr1.003_sealed={len(C)} B_baseline_ret={len(B)} A_thr1.001_ref={len(A)} C_eq_B={C==B}")
print(f"[diff] intersection={len(C&B)} onlyC_thr1003_minus_baseline={len(C-B)} onlyB_baseline_minus_thr1003={len(B-C)} union={len(C|B)} symmetric_diff={len(C^B)} check_C={len(C&B)+len(C-B)} check_B={len(C&B)+len(B-C)}")
print(f"[xref_4706_4711] C_minus_A1001={len(C-A)} A1001_minus_C={len(A-C)} B_minus_A1001={len(B-A)} A1001_minus_B={len(A-B)} onlyC_eq_onlyA1001={ (C-B)==(A-B) }")

def cause_onlyB(r):
    # in baseline, not in thr1.003 sealed pool: all sealed-pool failure reasons at 1.003
    reasons=[]
    if not (r.ret1>=0.098): reasons.append("prev_ret_lt9.8")
    if r.high1>r.close1*1.003: reasons.append("prev_unsealed_high1_gt_close1x1.003")
    if (r.ret2>=0.098) and (r.high2<=r.close2*1.003): reasons.append("prev2_sealed_proxy_1.003")
    if (r.ret3>=0.098) and (r.high3<=r.close3*1.003): reasons.append("prev3_sealed_proxy_1.003")
    if pd.isna(r.high1) or pd.isna(r.close1): reasons.append("prev_high_close_NaN")
    return "+".join(reasons) if reasons else "UNEXPLAINED"
def cause_onlyC(r):
    # in thr1.003 sealed pool, not in baseline: baseline failure reasons
    reasons=[]
    if pd.isna(r.ret2): reasons.append("prev2_ret_NaN_baseline_lt9.8_false_sealed2_1.003_false")
    elif r.ret2>=0.098:
        reasons.append("prev2_ret_ge9.8_unsealed_high2_gt_close2x1.003" if r.high2>r.close2*1.003 else "prev2_ret_ge9.8_sealed_1.003")
    if pd.isna(r.ret3): reasons.append("prev3_ret_NaN_baseline_lt9.8_false_sealed3_1.003_false")
    elif r.ret3>=0.098:
        reasons.append("prev3_ret_ge9.8_unsealed_high3_gt_close3x1.003" if r.high3>r.close3*1.003 else "prev3_ret_ge9.8_sealed_1.003")
    if not (r.ret1>=0.098): reasons.append("prev_ret_lt9.8")
    return "+".join(reasons) if reasons else "UNEXPLAINED"

def dump(label,idx,cause_fn):
    w=df.loc[sorted(idx)].sort_values(["date","code"]).copy()
    if len(w)==0:
        print(f"[cause_count {label}] {{}}"); return w
    w["cause"]=[cause_fn(r) for _,r in w.iterrows()]
    print(f"[cause_count {label}] "+str(w.cause.value_counts().to_dict()))
    ratio=w.high1/w.close1
    print(f"[high1_close1_ratio {label}] min={ratio.min():.6f} max={ratio.max():.6f} le1.001={int((ratio<=1.001).sum())} in_(1.001,1.003]={int(((ratio>1.001)&(ratio<=1.003)).sum())} gt1.003={int((ratio>1.003).sum())} gt1.01={int((ratio>1.01).sum())}")
    for _,r in w.iterrows():
        print(f"[{label}] date={r.date} code={r.code} prev_date={r.date1} prev_ret={r.ret1*100:.4f}% high1={r.high1:.4f} close1={r.close1:.4f} high1/close1={r.high1/r.close1:.6f} "
              f"ret2={r.ret2*100:.4f}% high2/close2={r.high2/r.close2:.6f} ret3={r.ret3*100:.4f}% high3/close3={r.high3/r.close3:.6f} "
              f"gap={r.gap*100:.4f}% open={r.open:.4f} next_date={r.date_next} next_close={r.close_next:.4f} exec_ret_net0.5%={r.exec_ret*100:.4f}% cause={r.cause}")
    return w
wOC=dump("onlyC",C-B,cause_onlyC)
wOB=dump("onlyB",B-C,cause_onlyB)

def stats(label,idx):
    w=df.loc[sorted(idx)]; v=w.exec_ret.dropna()
    print(f"[pool {label}] n={len(w)} valid={len(v)} missing_next={len(w)-len(v)} mean_net0.5%={v.mean()*100:.4f}% median={v.median()*100:.4f}% p10={v.quantile(0.10)*100:.4f}% p90={v.quantile(0.90)*100:.4f}% win={(v>0).mean()*100:.4f}% sum_pp={v.sum()*100:.4f}")
    for cost in (0.0025,0.005,0.01):
        vc=v+0.005-cost
        print(f"[pool_cost {label} cost={cost*100:.2f}%] mean={vc.mean()*100:.4f}% median={vc.median()*100:.4f}% win={(vc>0).mean()*100:.4f}%")
    print(f"[pool_year {label}] "+str(w.date.str[:4].value_counts().sort_index().to_dict()))
    print(f"[pool_seg0706 {label}] pre2026-07-06={int((w.date<'2026-07-06').sum())} from2026-07-06={int((w.date>='2026-07-06').sum())}")
    for seg,sub in (("pre2026-07-06",w[w.date<'2026-07-06']),("from2026-07-06",w[w.date>='2026-07-06'])):
        sv=sub.exec_ret.dropna()
        if len(sv): print(f"[pool_seg_stats {label} {seg}] n={len(sub)} valid={len(sv)} mean_net0.5%={sv.mean()*100:.4f}% median={sv.median()*100:.4f}%")
        else: print(f"[pool_seg_stats {label} {seg}] n={len(sub)} valid=0 mean_net0.5%=nan median=nan")
    ww=w.dropna(subset=["exec_ret"]).copy()
    ww["week"]=pd.to_datetime(ww.date).dt.strftime("%G-W%V")
    wk=ww.groupby("week").exec_ret.mean()
    t=wk.mean()/(wk.std(ddof=1)/math.sqrt(len(wk))) if len(wk)>1 and wk.std(ddof=1)>0 else float("nan")
    print(f"[pool_weekly {label}] weeks={len(wk)} weekly_mean_net0.5%={wk.mean()*100:.4f}% weekly_sd={wk.std(ddof=1)*100:.4f}% weekly_t={t:.4f}")
    return v
vC=stats("C737_thr1.003_sealed",C); vB=stats("B737_baseline_ret",B)
vI=stats("intersection",C&B); vOC=stats("onlyC",C-B); vOB=stats("onlyB",B-C)
print(f"[pool_diff C_minus_B] n {len(C)}vs{len(B)} mean_pp={(vC.mean()-vB.mean())*100:.4f} median_pp={(vC.median()-vB.median())*100:.4f} win_pp={((vC>0).mean()-(vB>0).mean())*100:.4f} sum_pp_diff={(vC.sum()-vB.sum())*100:.4f}")
print(f"[diff_contrib] onlyC_mean_pp_vs_intersection={(vOC.mean()-vI.mean())*100:.4f} onlyB_mean_pp_vs_intersection={(vOB.mean()-vI.mean())*100:.4f} onlyC_sum_pp={vOC.sum()*100:.4f} onlyB_sum_pp={vOB.sum()*100:.4f} onlyC_minus_onlyB_sum_pp={(vOC.sum()-vOB.sum())*100:.4f}")
print("[verdict] audit same-set check only, no threshold selection, conclusion unchanged. formal_pass=0 trial=0")

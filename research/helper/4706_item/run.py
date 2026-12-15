import pandas as pd, numpy as np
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
df["exec_ret"]=df.close_next/df.open-1-0.005  # signal-day open buy, next trading day close sell, -0.5%
def sealed(k,th=0.098):
    return (df[f"ret{k}"]>=th)&(df[f"high{k}"]<=df[f"close{k}"]*1.001)
def sealed_staware(k):
    th=np.where((df[f"isST{k}"]==1)&(df[f"date{k}"]<"2026-07-06"),0.048,0.098)
    return (df[f"ret{k}"]>=th)&(df[f"high{k}"]<=df[f"close{k}"]*1.001)
gap_ok=(df.gap>=-0.04)&(df.gap<=-0.03)
# 4701 calibers, prevST0 = isST1==0 (fail-closed: ST and NaN excluded)
maskA=(sealed(1)&~sealed(2)&~sealed(3)&gap_ok&(df.isST1==0)).fillna(False)          # uniform9.8_sealed clean pool, expect 725
maskB=((df.ret1>=0.098)&(df.ret2<0.098)&(df.ret3<0.098)&gap_ok&(df.isST1==0)).fillna(False)  # baseline fail-closed, expect 737
maskS=(sealed_staware(1)&~sealed_staware(2)&~sealed_staware(3)&gap_ok&(df.isST1==0)).fillna(False)  # ST-aware clean pool
A=set(df.index[maskA]); B=set(df.index[maskB]); S=set(df.index[maskS])
print(f"[pools] A_uniform9.8_sealed_prevST0={len(A)} B_baseline_prevST0={len(B)} STaware_prevST0={len(S)} A_eq_STaware={A==S} A_minus_STaware={len(A-S)} STaware_minus_A={len(S-A)}")
print(f"[diff] intersection={len(A&B)} onlyB_737minus725={len(B-A)} onlyA_725minus737={len(A-B)} union={len(A|B)} check_B={len(A&B)+len(B-A)} check_A={len(A&B)+len(A-B)}")

def cause_onlyB(r):
    # in baseline, not in sealed pool: script判定 all possible sealed-pool failure reasons
    reasons=[]
    if not (r.ret1>=0.098): reasons.append("prev_ret_lt9.8")
    if r.high1>r.close1*1.001: reasons.append("prev_unsealed_high1_gt_close1x1.001")
    if (r.ret2>=0.098) and (r.high2<=r.close2*1.001): reasons.append("prev2_sealed_proxy")
    if (r.ret3>=0.098) and (r.high3<=r.close3*1.001): reasons.append("prev3_sealed_proxy")
    if pd.isna(r.high1) or pd.isna(r.close1): reasons.append("prev_high_close_NaN")
    return "+".join(reasons) if reasons else "UNEXPLAINED"
def cause_onlyA(r):
    # in sealed pool, not in baseline: baseline failure reasons (ret1/gap already pass by sealed def)
    reasons=[]
    if pd.isna(r.ret2): reasons.append("prev2_ret_NaN_baseline_lt9.8_false_sealed2_false")
    elif r.ret2>=0.098:
        reasons.append("prev2_ret_ge9.8_unsealed_high2_gt_close2x1.001" if r.high2>r.close2*1.001 else "prev2_ret_ge9.8_sealed")
    if pd.isna(r.ret3): reasons.append("prev3_ret_NaN_baseline_lt9.8_false_sealed3_false")
    elif r.ret3>=0.098:
        reasons.append("prev3_ret_ge9.8_unsealed_high3_gt_close3x1.001" if r.high3>r.close3*1.001 else "prev3_ret_ge9.8_sealed")
    if not (r.ret1>=0.098): reasons.append("prev_ret_lt9.8")
    return "+".join(reasons) if reasons else "UNEXPLAINED"

def dump(label,idx,cause_fn):
    w=df.loc[sorted(idx)].sort_values(["date","code"]).copy()
    w["cause"]=[cause_fn(r) for _,r in w.iterrows()]
    print(f"[cause_count {label}] "+str(w.cause.value_counts().to_dict()))
    ratio=w.high1/w.close1
    print(f"[high1_close1_ratio {label}] min={ratio.min():.6f} max={ratio.max():.6f} le1.003={int((ratio<=1.003).sum())} gt1.01={int((ratio>1.01).sum())}")
    for _,r in w.iterrows():
        print(f"[{label}] date={r.date} code={r.code} prev_date={r.date1} prev_ret={r.ret1*100:.4f}% high1={r.high1:.4f} close1={r.close1:.4f} high1/close1={r.high1/r.close1:.6f} "
              f"ret2={r.ret2*100:.4f}% high2/close2={r.high2/r.close2:.6f} ret3={r.ret3*100:.4f}% high3/close3={r.high3/r.close3:.6f} "
              f"gap={r.gap*100:.4f}% open={r.open:.4f} next_date={r.date_next} next_close={r.close_next:.4f} exec_ret_net0.5%={r.exec_ret*100:.4f}% cause={r.cause}")
    return w
wB=dump("onlyB",B-A,cause_onlyB)
wA=dump("onlyA",A-B,cause_onlyA)

def stats(label,idx):
    w=df.loc[sorted(idx)]; v=w.exec_ret.dropna()
    print(f"[pool {label}] n={len(w)} valid={len(v)} missing_next={len(w)-len(v)} mean_net0.5%={v.mean()*100:.4f}% median={v.median()*100:.4f}% p10={v.quantile(0.10)*100:.4f}% p90={v.quantile(0.90)*100:.4f}% win={(v>0).mean()*100:.4f}% sum_pp={v.sum()*100:.4f}")
    for cost in (0.0025,0.005,0.01):
        vc=v+0.005-cost
        print(f"[pool_cost {label} cost={cost*100:.2f}%] mean={vc.mean()*100:.4f}% median={vc.median()*100:.4f}% win={(vc>0).mean()*100:.4f}%")
    print(f"[pool_year {label}] "+str(w.date.str[:4].value_counts().sort_index().to_dict()))
    print(f"[pool_seg0706 {label}] pre2026-07-06={int((w.date<'2026-07-06').sum())} from2026-07-06={int((w.date>='2026-07-06').sum())}")
    return v
vA=stats("A725_sealed_clean",A); vB=stats("B737_baseline_failclosed",B)
vI=stats("intersection",A&B); vOB=stats("onlyB",B-A); vOA=stats("onlyA",A-B)
print(f"[pool_diff A_minus_B] n {len(A)}vs{len(B)} mean_pp={(vA.mean()-vB.mean())*100:.4f} median_pp={(vA.median()-vB.median())*100:.4f} win_pp={((vA>0).mean()-(vB>0).mean())*100:.4f}")
print(f"[diff_contrib] onlyB_mean_pp_vs_intersection={(vOB.mean()-vI.mean())*100:.4f} onlyA_mean_pp_vs_intersection={(vOA.mean()-vI.mean())*100:.4f} onlyB_sum_pp={vOB.sum()*100:.4f} onlyA_sum_pp={vOA.sum()*100:.4f}")
print("[verdict] audit diff only, conclusion unchanged. formal_pass=0 trial=0")

import pandas as pd, numpy as np, math
# 4722: per-trade morphology of the 6 swapped trades between the two 737 pools (cont. 4717)
# onlyC = ret-NaN 3 (in thr1.003 sealed pool, not baseline); onlyB = prev-unsealed 3 (in baseline, not thr1.003)
# Quantify prev ret / high-close / opening gap band per trade only; no threshold selection, no conclusion change.
p="/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
df=pd.read_csv(p,usecols=["date","code","open","high","low","close","prev_close","isST","volume"],dtype={"code":str})
df=df.sort_values(["code","date"]).reset_index(drop=True)
df["ret"]=df.close/df.prev_close-1
df["gap"]=df.open/df.prev_close-1
print(f"[funnel] rows={len(df)} codes={df.code.nunique()} date {df.date.min()}..{df.date.max()} isST1={int((df.isST==1).sum())} isST_NaN={int(df.isST.isna().sum())}")
g=df.groupby("code",sort=False)
for k in (1,2,3):
    for c in ("ret","date","open","high","low","close","prev_close","isST","volume","gap"):
        df[f"{c}{k}"]=g[c].shift(k)
df["close_next"]=g.close.shift(-1); df["date_next"]=g.date.shift(-1)
df["exec_ret"]=df.close_next/df.open-1-0.005
def sealed(k,mult):
    return (df[f"ret{k}"]>=0.098)&(df[f"high{k}"]<=df[f"close{k}"]*mult)
gap_ok=(df.gap>=-0.04)&(df.gap<=-0.03)
maskC=(sealed(1,1.003)&~sealed(2,1.003)&~sealed(3,1.003)&gap_ok&(df.isST1==0)).fillna(False)
maskB=((df.ret1>=0.098)&(df.ret2<0.098)&(df.ret3<0.098)&gap_ok&(df.isST1==0)).fillna(False)
C=set(df.index[maskC]); B=set(df.index[maskB])
print(f"[pools] C_thr1.003={len(C)} B_baseline={len(B)} intersection={len(C&B)} onlyC_retNaN={len(C-B)} onlyB_prev_unsealed={len(B-C)} union={len(C|B)}")
assert len(C)==737 and len(B)==737 and len(C&B)==734 and len(C-B)==3 and len(B-C)==3

def band(gap):
    # descriptive sub-band of the [-4%,-3%] entry window only; not a selection threshold
    return "[-4.0,-3.5)" if gap < -0.035 else "[-3.5,-3.0]"

rows=[]
def dump(label,idx):
    w=df.loc[sorted(idx)].sort_values(["date","code"])
    for _,r in w.iterrows():
        hc=r.high1-r.close1; hcp=hc/r.close1; rng=r.high1-r.low1
        close_pos=(r.close1-r.low1)/rng if rng>0 else float("nan")
        hc_share=hc/rng if rng>0 else float("nan")
        print(f"[{label}] date={r.date} code={r.code} prev_date={r.date1} isST1={r.isST1:.0f} "
              f"prev_open={r.open1:.4f} prev_high={r.high1:.4f} prev_low={r.low1:.4f} prev_close={r.close1:.4f} prev_prev_close={r.prev_close1:.4f} "
              f"prev_ret={r.ret1*100:.4f}% prev_gap_open={r.gap1*100:.4f}% prev_close_over_open={(r.close1/r.open1-1)*100:.4f}% "
              f"high_minus_close={hc:.4f} high_close_pct_of_close={hcp*100:.4f}% high1/close1={r.high1/r.close1:.6f} "
              f"prev_range={rng:.4f} high_close_share_of_range={hc_share*100:.4f}% close_pos_in_prev_range={close_pos:.6f} prev_volume={r.volume1:.0f}")
        for k in (2,3):
            print(f"[{label}_prev{k}] date={r[f'date{k}']} open={r[f'open{k}']:.4f} high={r[f'high{k}']:.4f} low={r[f'low{k}']:.4f} close={r[f'close{k}']:.4f} "
                  f"prev_close_field={r[f'prev_close{k}']} prev_close_isNaN={pd.isna(r[f'prev_close{k}'])} ret={r[f'ret{k}']*100:.4f}% high/close={r[f'high{k}']/r[f'close{k}']:.6f} isST={r[f'isST{k}']} volume={r[f'volume{k}']:.0f}")
        print(f"[{label}_signal] date={r.date} code={r.code} signal_prev_close={r.prev_close:.4f} eq_close1={r.prev_close==r.close1} open={r.open:.4f} gap={r.gap*100:.4f}% "
              f"gap_band={band(r.gap)} dist_to_-4pp={(r.gap+0.04)*100:.4f} dist_to_-3pp={(-0.03-r.gap)*100:.4f} "
              f"signal_high={r.high:.4f} signal_low={r.low:.4f} signal_close={r.close:.4f} signal_close_ret_vs_prev={(r.close/r.prev_close-1)*100:.4f}% "
              f"next_date={r.date_next} next_close={r.close_next:.4f} exec_net0.25%={(r.exec_ret+0.0025)*100:.4f}% exec_net0.5%={r.exec_ret*100:.4f}% exec_net1%={(r.exec_ret-0.005)*100:.4f}%")
        rows.append(dict(label=label,date=r.date,code=r.code,prev_ret=r.ret1,hcp=hcp,hc=hc,gap=r.gap,band=band(r.gap),exec=r.exec_ret))
dump("onlyC_retNaN",C-B)
dump("onlyB_prev_unsealed",B-C)

R=pd.DataFrame(rows)
for lab,sub in R.groupby("label"):
    for col in ("prev_ret","hcp","gap","exec"):
        v=sub[col]*100
        print(f"[group {lab} {col}] n={len(sub)} values_pp={[round(x,4) for x in v]} mean={v.mean():.4f}% median={v.median():.4f}% min={v.min():.4f}% max={v.max():.4f}% range_pp={v.max()-v.min():.4f}")
    print(f"[group {lab} gap_band] {sub.band.value_counts().to_dict()} high_minus_close_abs={[round(x,4) for x in sub.hc]}")
a=R[R.label=="onlyC_retNaN"]; b=R[R.label=="onlyB_prev_unsealed"]
for col in ("prev_ret","hcp","gap","exec"):
    print(f"[group_diff onlyC_minus_onlyB {col}] mean_pp={(a[col].mean()-b[col].mean())*100:.4f} median_pp={(a[col].median()-b[col].median())*100:.4f}")

def stats(label,idx):
    w=df.loc[sorted(idx)]; v=w.exec_ret.dropna()
    print(f"[pool {label}] n={len(w)} valid={len(v)} missing_next={len(w)-len(v)} mean_net0.5%={v.mean()*100:.4f}% median={v.median()*100:.4f}% p10={v.quantile(0.10)*100:.4f}% p90={v.quantile(0.90)*100:.4f}% win={(v>0).mean()*100:.4f}% sum_pp={v.sum()*100:.4f}")
    for cost in (0.0025,0.005,0.01):
        vc=v+0.005-cost
        print(f"[pool_cost {label} cost={cost*100:.2f}%] mean={vc.mean()*100:.4f}% median={vc.median()*100:.4f}% win={(vc>0).mean()*100:.4f}%")
    print(f"[pool_year {label}] "+str(w.date.str[:4].value_counts().sort_index().to_dict()))
    for seg,sub in (("pre2026-07-06",w[w.date<'2026-07-06']),("from2026-07-06",w[w.date>='2026-07-06'])):
        sv=sub.exec_ret.dropna()
        print(f"[pool_seg {label} {seg}] n={len(sub)} mean_net0.5%={sv.mean()*100:.4f}% median={sv.median()*100:.4f}%")
    ww=w.dropna(subset=["exec_ret"]).copy(); ww["week"]=pd.to_datetime(ww.date).dt.strftime("%G-W%V")
    wk=ww.groupby("week").exec_ret.mean()
    t=wk.mean()/(wk.std(ddof=1)/math.sqrt(len(wk))) if len(wk)>1 and wk.std(ddof=1)>0 else float("nan")
    print(f"[pool_weekly {label}] weeks={len(wk)} weekly_mean_net0.5%={wk.mean()*100:.4f}% weekly_t={t:.4f}")
stats("C737",C); stats("B737",B); stats("intersection734",C&B)
print("[verdict] per-trade morphology quantification only, no threshold selection, conclusion unchanged. formal_pass=0 trial=0")

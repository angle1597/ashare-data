import pandas as pd, numpy as np, math
# 4727: classify ret-NaN causes for the 3 onlyC trades (cont. 4722/4717), and same-type shares in full pool / full sample.
# Audit only: formal_pass=0, trial=0, no pool-definition change, no buy signal.
# Classification (mutually exclusive, per prev2/prev3 slot or per row):
#   A_missing_row      : shifted row does not exist (code history shorter than k rows in sample)
#   B_pcNaN_oneprice   : row exists, prev_close field is NaN, open==high==low==close
#   C_pcNaN_nonone     : row exists, prev_close field is NaN, not one-price
#   D_retNaN_other     : row exists, prev_close present but ret still NaN (e.g. close NaN)
#   E_normal           : ret not NaN
# ret = close/prev_close-1, so ret NaN <=> prev_close NaN given close never NaN (verified below).
p="/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
df=pd.read_csv(p,usecols=["date","code","open","high","low","close","prev_close","isST","volume"],dtype={"code":str})
df=df.sort_values(["code","date"]).reset_index(drop=True)
df["ret"]=df.close/df.prev_close-1
df["gap"]=df.open/df.prev_close-1
df["oneprice"]=(df.open==df.high)&(df.high==df.low)&(df.low==df.close)
print(f"[funnel] rows={len(df)} codes={df.code.nunique()} date {df.date.min()}..{df.date.max()} isST1={int((df.isST==1).sum())} isST_NaN={int(df.isST.isna().sum())}")
print(f"[fields] close_NaN={int(df.close.isna().sum())} open_NaN={int(df.open.isna().sum())} high_NaN={int(df.high.isna().sum())} low_NaN={int(df.low.isna().sum())} prev_close_NaN={int(df.prev_close.isna().sum())} ret_NaN={int(df.ret.isna().sum())} volume_NaN={int(df.volume.isna().sum())} volume_zero={int((df.volume==0).sum())}")
print(f"[fields] retNaN_equals_pcNaN_rows={int((df.ret.isna()==df.prev_close.isna()).sum())}/{len(df)} oneprice_all={int(df.oneprice.sum())} oneprice_pcNaN={int((df.oneprice&df.prev_close.isna()).sum())} oneprice_pcOK={int((df.oneprice&df.prev_close.notna()).sum())}")

g=df.groupby("code",sort=False)
df["rank_in_code"]=g.cumcount()  # 0-based
df["prior_date"]=g.date.shift(1)
df["gap_days_prior"]=(pd.to_datetime(df.date)-pd.to_datetime(df.prior_date)).dt.days

# ---- full-sample row-level classification ----
N=len(df)
pcnan=df.prev_close.isna()
cats_row={
 "B_pcNaN_oneprice": int((pcnan&df.oneprice).sum()),
 "C_pcNaN_nonone": int((pcnan&~df.oneprice).sum()),
 "D_retNaN_other": int((df.ret.isna()&~pcnan).sum()),
 "E_normal_retOK": int(df.ret.notna().sum()),
}
for k,v in cats_row.items():
    print(f"[fullsample_row] {k} n={v} share_all={v/N*100:.4f}% share_retNaN={(v/int(df.ret.isna().sum())*100 if k!='E_normal_retOK' else float('nan')):.4f}%")
print(f"[fullsample_row] retNaN_total n={int(df.ret.isna().sum())} share_all={df.ret.isna().mean()*100:.4f}% oneprice_total n={int(df.oneprice.sum())} share_all={df.oneprice.mean()*100:.4f}%")

sub=df[pcnan]
print(f"[pcNaN_rows] n={len(sub)} codes={sub.code.nunique()} year={sub.date.str[:4].value_counts().sort_index().to_dict()} isST={ {str(k):int(v) for k,v in sub.isST.value_counts(dropna=False).items()} }")
print(f"[pcNaN_rows] first_row_of_code={int((sub.rank_in_code==0).sum())} has_prior_row={int((sub.rank_in_code>0).sum())} volume_gt0={int((sub.volume>0).sum())} volume_zero={int((sub.volume==0).sum())} volume_NaN={int(sub.volume.isna().sum())} volume_median={sub.volume.median():.0f}")
for lab,m in [("first_row",sub.rank_in_code==0),("has_prior",sub.rank_in_code>0)]:
    s=sub[m]
    print(f"[pcNaN_rows {lab}] n={len(s)} oneprice={int(s.oneprice.sum())} oneprice_share={s.oneprice.mean()*100:.4f}% nonone={int((~s.oneprice).sum())}")
gd=sub.loc[sub.rank_in_code>0,"gap_days_prior"]
print(f"[pcNaN_gapdays] n={len(gd)} min={gd.min():.0f} p25={gd.quantile(.25):.1f} median={gd.median():.1f} mean={gd.mean():.4f} p75={gd.quantile(.75):.1f} max={gd.max():.0f}")
for lab,m in [("<=4d",gd<=4),("5-7d",(gd>=5)&(gd<=7)),("8-14d",(gd>=8)&(gd<=14)),(">14d",gd>14)]:
    s=sub.loc[sub.rank_in_code>0][m]
    print(f"[pcNaN_gapdays_bin {lab}] n={int(m.sum())} share_of_has_prior={m.mean()*100:.4f}% oneprice={int(s.oneprice.sum())} oneprice_share={(s.oneprice.mean()*100 if len(s) else float('nan')):.4f}%")
# baseline gap-days for all rows with prior row (context denominator)
gd_all=df.loc[df.rank_in_code>0,"gap_days_prior"]
print(f"[allrows_gapdays] n={len(gd_all)} median={gd_all.median():.1f} mean={gd_all.mean():.4f} share_<=4d={(gd_all<=4).mean()*100:.4f}% share_>7d={(gd_all>7).mean()*100:.4f}% share_>14d={(gd_all>14).mean()*100:.4f}%")

# ---- pool construction, identical to 4722 ----
for k in (1,2,3):
    for c in ("ret","date","open","high","low","close","prev_close","isST","volume","gap","oneprice","rank_in_code","gap_days_prior"):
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

def slot_cat(w,k):
    missing=w[f"date{k}"].isna()
    pcn=~missing & w[f"prev_close{k}"].isna()
    one=w[f"oneprice{k}"]==True
    return {
      "A_missing_row": missing,
      "B_pcNaN_oneprice": pcn&one,
      "C_pcNaN_nonone": pcn&~one,
      "D_retNaN_other": ~missing & w[f"prev_close{k}"].notna() & w[f"ret{k}"].isna(),
      "E_normal": w[f"ret{k}"].notna(),
    }

def slot_stats(label,idx):
    w=df.loc[sorted(idx)] if idx is not None else df
    tot_slots=2*len(w)
    agg={}
    for k in (2,3):
        sc=slot_cat(w,k)
        for name,m in sc.items():
            agg[name]=agg.get(name,0)+int(m.sum())
            print(f"[slot {label} prev{k}] {name} n={int(m.sum())} share_of_{len(w)}={m.mean()*100:.4f}%")
    for name,v in agg.items():
        print(f"[slot {label} prev2+prev3] {name} n={v} share_of_{tot_slots}_slots={v/tot_slots*100:.4f}%")
    # trade-level (row-level for full sample): any NaN slot
    nan_any=pd.Series(False,index=w.index); a_any=pd.Series(False,index=w.index)
    b_any=pd.Series(False,index=w.index); c_any=pd.Series(False,index=w.index)
    nan_count=pd.Series(0,index=w.index)
    for k in (2,3):
        sc=slot_cat(w,k)
        nan_k=sc["A_missing_row"]|sc["B_pcNaN_oneprice"]|sc["C_pcNaN_nonone"]|sc["D_retNaN_other"]
        nan_any|=nan_k; a_any|=sc["A_missing_row"]; b_any|=sc["B_pcNaN_oneprice"]; c_any|=sc["C_pcNaN_nonone"]
        nan_count+=nan_k.astype(int)
    for name,m in [("any_NaN_slot",nan_any),("any_A_missing_row",a_any),("any_B_pcNaN_oneprice",b_any),("any_C_pcNaN_nonone",c_any),
                   ("exactly1_NaN_slot",nan_count==1),("both_slots_NaN",nan_count==2),("no_NaN_slot",nan_count==0)]:
        print(f"[tradelevel {label}] {name} n={int(m.sum())} share_of_{len(w)}={m.mean()*100:.4f}%")
    # prev1 sanity
    print(f"[prev1 {label}] ret1_NaN={int(w.ret1.isna().sum())} prev_close1_NaN={int(w.prev_close1.isna().sum())} date1_missing={int(w.date1.isna().sum())} oneprice1={int((w.oneprice1==True).sum())}")
    return agg

slot_stats("C737",C)
slot_stats("B737",B)
slot_stats("intersection734",C&B)
slot_stats("union740",C|B)
slot_stats("onlyC3",C-B)
slot_stats("fullsample_allrows",None)

# ---- the 3 onlyC trades, slot by slot ----
w=df.loc[sorted(C-B)].sort_values(["date","code"])
for _,r in w.iterrows():
    print(f"[onlyC_trade] signal={r.date} code={r.code} gap={r.gap*100:.4f}% exec_net0.25%={(r.exec_ret+0.0025)*100:.4f}% exec_net0.5%={r.exec_ret*100:.4f}% exec_net1%={(r.exec_ret-0.005)*100:.4f}% rank_in_code_signal={r.rank_in_code:.0f}")
    for k in (1,2,3):
        if pd.isna(r[f"date{k}"]):
            print(f"[onlyC_prev{k}] code={r.code} cat=A_missing_row date=nan (signal rank_in_code={r.rank_in_code:.0f}, so prev{k} beyond sample history for this code)")
        else:
            pcn=pd.isna(r[f"prev_close{k}"]); one=bool(r[f"oneprice{k}"])
            cat="B_pcNaN_oneprice" if (pcn and one) else ("C_pcNaN_nonone" if pcn else ("D_retNaN_other" if pd.isna(r[f"ret{k}"]) else "E_normal"))
            print(f"[onlyC_prev{k}] code={r.code} cat={cat} date={r[f'date{k}']} open={r[f'open{k}']:.4f} high={r[f'high{k}']:.4f} low={r[f'low{k}']:.4f} close={r[f'close{k}']:.4f} "
                  f"prev_close_field={r[f'prev_close{k}']} ret={r[f'ret{k}']*100:.4f}% oneprice={one} isST={r[f'isST{k}']} volume={r[f'volume{k}']:.0f} rank_in_code={r[f'rank_in_code{k}']:.0f} gap_days_prior={r[f'gap_days_prior{k}']}")

# ---- pool anchors for P2 (same as 4722) ----
def stats(label,idx):
    w=df.loc[sorted(idx)]; v=w.exec_ret.dropna()
    print(f"[pool {label}] n={len(w)} valid={len(v)} missing_next={len(w)-len(v)} mean_net0.5%={v.mean()*100:.4f}% median={v.median()*100:.4f}% p10={v.quantile(0.10)*100:.4f}% p90={v.quantile(0.90)*100:.4f}% win={(v>0).mean()*100:.4f}%")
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
print("[verdict] NaN-cause classification only, no pool-definition change, no threshold selection. formal_pass=0 trial=0")

import pandas as pd, numpy as np
# 4707 62影子候选价格门双口径(续4702/4699): formal_pass=0 trial=0
# 62冻结定义来源: helper-0517-1215/4001_当日候选名单/report.md (3071引擎: elig=主板+nhist>=120+价>=3+PIT isST<0.5+bad60=0; 候选=r20分位>0.6 & amt20分位<=0.2 & off60分位<=0.2, 分位在elig内)
# 复刻校验: data-3y close口径 elig与4001一致但off60(相对60日高)与4001不一致(冻结引擎用复权价Cf, 本地close为缩放价), 候选数复刻!=4001的3只 -> 影子候选计数未核实/HOLD, 不自创定义造数.
# 本项只做可证部分: 最近isST齐全日全池 close>=3 vs vwap>=3 计数差 + 310码占比. vwap=amount/volume代理未核实; amount缺失fail-closed.
p="/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
c310=pd.read_csv("/home/hatch/workspace/goals/goal-4/hidden_files/helper-0207-1216/4697_item/codes310.csv",dtype={"code":str})
codes310=set(c310.code.str.zfill(6))
df=pd.read_csv(p,usecols=["date","code","close","prev_close","volume","amount","isST"],dtype={"code":str})
df["code"]=df.code.str.zfill(6)
df["vwap"]=np.where(df.amount.notna()&(df.volume>0),df.amount/df.volume,np.nan)
df["in310"]=df.code.isin(codes310)
print(f"[funnel] rows={len(df)} codes={df.code.nunique()} dates={df.date.nunique()} {df.date.min()}..{df.date.max()} codes310={len(codes310)} amountNaN={int(df.amount.isna().sum())} isST_NaN={int(df.isST.isna().sum())}")
# 最近isST/amount齐全日核实: 逐日完整性(尾部15日) + isST全齐的最近日
g=df.groupby("date").agg(n=("code","size"),isST_nn=("isST","count"),amt_nn=("amount","count"))
g["isST_miss"]=g.n-g.isST_nn; g["amt_miss"]=g.n-g.amt_nn
for dt,row in g.tail(15).iterrows():
    print(f"[complete {dt}] n={int(row.n)} isST_miss={int(row.isST_miss)} amount_miss={int(row.amt_miss)}")
full_isst=g[g.isST_miss==0]
day=full_isst.index.max()
print(f"[latest_day] latest_isST_full_day={day} n={int(g.loc[day,'n'])} amount_miss_that_day={int(g.loc[day,'amt_miss'])} days_after={int((g.index>day).sum())} isST_miss_after={int(g.loc[g.index>day,'isST_miss'].sum())} amount_miss_after={int(g.loc[g.index>day,'amt_miss'].sum())}")
print(f"[latest_day] any_day_both_fully_complete_in_tail60={int(((g.tail(60).isST_miss==0)&(g.tail(60).amt_miss==0)).sum())}/60")
d=df[df.date==day].copy()
def gate_stats(sub,label):
    cg=sub[sub.close>=3]; vg=sub[sub.vwap>=3]  # vwap NaN fail-closed
    only_c=set(cg.code)-set(vg.code); only_v=set(vg.code)-set(cg.code)
    print(f"[{label}] pool={len(sub)} close>=3={len(cg)} vwap>=3={len(vg)} diff_vwap_minus_close={len(vg)-len(cg)} only_close={len(only_c)} only_vwap={len(only_v)} symmetric={len(only_c)+len(only_v)}")
    print(f"[{label}_310] pool310={int(sub.in310.sum())} close_gate_310={int(cg.in310.sum())} ({cg.in310.mean()*100 if len(cg) else 0:.4f}% of close_gate) vwap_gate_310={int(vg.in310.sum())} ({vg.in310.mean()*100 if len(vg) else 0:.4f}% of vwap_gate) only_close_310={sum(c in codes310 for c in only_c)} only_vwap_310={sum(c in codes310 for c in only_v)}")
    print(f"[{label}_below] close<3={int((sub.close<3).sum())} vwap<3={int((sub.vwap<3).sum())} vwapNaN={int(sub.vwap.isna().sum())} close<3&vwap>=3={int(((sub.close<3)&(sub.vwap>=3)).sum())} close>=3&vwap<3={int(((sub.close>=3)&(sub.vwap<3)).sum())}")
    return only_c,only_v
oc,ov=gate_stats(d,"all_pool")
gate_stats(d[d.isST==0],"nonST_pool")
gate_stats(d[d.isST==1],"ST_pool")
print(f"[all_pool_only_codes] only_close={sorted(oc)} only_vwap={sorted(ov)}")
# 62复刻校验(诊断, 非候选计数): elig漏斗 + 三只4001候选的off60对照
df=df.sort_values(["code","date"]); gc=df.groupby("code")
df["nhist"]=gc.cumcount()+1
df["ret"]=df.close/df.prev_close-1
df["r20"]=gc.close.pct_change(20)
df["amt20"]=gc.amount.transform(lambda s:s.rolling(20).mean())
df["off60"]=df.close/gc.close.transform(lambda s:s.rolling(60).max())-1
df["bad60"]=gc.ret.transform(lambda s:(s.abs()>0.25).rolling(60).sum())
dd=df[df.date==day].copy()
for gate,col in [("close","close"),("vwap","vwap")]:
    e=dd[(dd.nhist>=120)&(dd[col]>=3)&(dd.isST<0.5)&(dd.bad60==0)&np.isfinite(dd.r20)&np.isfinite(dd.off60)&(dd.amt20>0)].copy()
    for c in ["r20","amt20","off60"]:
        e[c+"_pct"]=e[c].rank(pct=True)
    cand=e[(e.r20_pct>0.6)&(e.amt20_pct<=0.2)&(e.off60_pct<=0.2)]
    print(f"[replication_diag_{gate}] elig={len(e)} cand_diag={len(cand)} codes={sorted(cand.code)} (4001 ref elig=2822 cand=3 codes=[001234,002999,603900]; diag only, NOT shadow candidate count)")
e=dd[(dd.nhist>=120)&(dd.close>=3)&(dd.isST<0.5)&(dd.bad60==0)].copy()
for c in ["r20","amt20","off60"]:
    e[c+"_pct"]=e[c].rank(pct=True)
for code in ["603900","001234","002999"]:
    r=e[e.code==code]
    if len(r):
        r=r.iloc[0]
        print(f"[replication_diag_code {code}] close={r.close} r20={r.r20:.4f} r20_pct={r.r20_pct:.4f} amt20_pct={r.amt20_pct:.4f} off60_local={r.off60:.4f} off60_pct_local={r.off60_pct:.4f}")
print("[replication_diag_ref4001] 603900 off60=-0.3841 pct=0.1001; 001234 off60=-0.4362 pct=0.0519; 002999 off60=-0.3531 pct=0.1504 (source helper-0517-1215/4001 report)")
print("[verdict] shadow candidate count UNVERIFIED/HOLD (off60 needs adjusted price, local close scaled); only full-pool gate diff proven; paper 0/30 HOLD. formal_pass=0 trial=0")

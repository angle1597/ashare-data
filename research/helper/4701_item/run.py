import pandas as pd, numpy as np
p="/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
df=pd.read_csv(p,usecols=["date","code","open","high","close","prev_close","isST"],dtype={"code":str})
df=df.sort_values(["code","date"]).reset_index(drop=True)
df["ret"]=df.close/df.prev_close-1
df["gap"]=df.open/df.prev_close-1
print(f"[funnel] rows={len(df)} codes={df.code.nunique()} date {df.date.min()}..{df.date.max()} isST1={int((df.isST==1).sum())} isST_NaN={int(df.isST.isna().sum())}")
miss=df[df.isST.isna()]
if len(miss): print(f"[isST_missing] rows={len(miss)} dates {miss.date.min()}..{miss.date.max()} ndays={miss.date.nunique()} codes={miss.code.nunique()}")
g=df.groupby("code",sort=False)
for k in (1,2,3):
    df[f"ret{k}"]=g.ret.shift(k); df[f"date{k}"]=g.date.shift(k); df[f"high{k}"]=g.high.shift(k); df[f"close{k}"]=g.close.shift(k); df[f"isST{k}"]=g.isST.shift(k)
df["close_next"]=g.close.shift(-1); df["date_next"]=g.date.shift(-1)
# sealed proxy helpers: ret>=th & high<=close*1.001 (4696 high~close)
def sealed(k,th):
    return (df[f"ret{k}"]>=th)&(df[f"high{k}"]<=df[f"close{k}"]*1.001)
def sealed_switch_all(k):  # literal date switch for all stocks: 4.8% before 2026-07-06, 9.8% from then, by sealed-day date
    th=np.where(df[f"date{k}"]<"2026-07-06",0.048,0.098)
    return (df[f"ret{k}"]>=th)&(df[f"high{k}"]<=df[f"close{k}"]*1.001)
def sealed_switch_staware(k):  # correct: 4.8% only if that day isST==1 and before 2026-07-06, else 9.8%; isST NaN -> 9.8% here, fail-closed counted separately
    th=np.where((df[f"isST{k}"]==1)&(df[f"date{k}"]<"2026-07-06"),0.048,0.098)
    return (df[f"ret{k}"]>=th)&(df[f"high{k}"]<=df[f"close{k}"]*1.001)
gap_ok=(df.gap>=-0.04)&(df.gap<=-0.03)
calibers={}
# baseline 4696 ret-only
calibers["baseline4696_ret9.8_nohigh"]=(df.ret1>=0.098)&(df.ret2<0.098)&(df.ret3<0.098)&gap_ok
calibers["uniform9.8_sealed"]=sealed(1,0.098)&~sealed(2,0.098)&~sealed(3,0.098)&gap_ok
calibers["uniform4.8_sealed"]=sealed(1,0.048)&~sealed(2,0.048)&~sealed(3,0.048)&gap_ok
calibers["switch_date_all_4.8to9.8"]=sealed_switch_all(1)&~sealed_switch_all(2)&~sealed_switch_all(3)&gap_ok
calibers["switch_STaware_4.8to9.8"]=sealed_switch_staware(1)&~sealed_switch_staware(2)&~sealed_switch_staware(3)&gap_ok
for name,m in calibers.items():
    w=df[m.fillna(False)]
    for seg,sm in [("all",w.date>="2023-01-01"),("pre0706_signal",w.date<"2026-07-06"),("from0706_signal",w.date>="2026-07-06")]:
        s=w[sm]
        print(f"[caliber {name} {seg}] signals={len(s)} prevST={int((s.isST1==1).sum())} prevST0={int((s.isST1==0).sum())} prevST_NaN={int(s.isST1.isna().sum())}")
# misjudgment quantification vs ST-aware correct caliber
base=set(df.index[calibers["switch_STaware_4.8to9.8"].fillna(False)])
for name in ["uniform9.8_sealed","uniform4.8_sealed","switch_date_all_4.8to9.8","baseline4696_ret9.8_nohigh"]:
    s=set(df.index[calibers[name].fillna(False)])
    print(f"[vs_STaware {name}] signals={len(s)} extra_vs_STaware={len(s-base)} missing_vs_STaware={len(base-s)} STaware_signals={len(base)}")
# (2) 5 prev-ST signals in baseline pool, T+1 executable: buy signal-day open, sell next trading day close, -0.5%
w=df[calibers["baseline4696_ret9.8_nohigh"].fillna(False)].copy()
w["exec_ret"]=w.close_next/w.open-1-0.005
print(f"[baseline_pool] signals={len(w)} prevST={int((w.isST1==1).sum())} prevST0={int((w.isST1==0).sum())} prevST_NaN={int(w.isST1.isna().sum())} exec_ret_valid={int(w.exec_ret.notna().sum())} exec_ret_missing_next={int(w.exec_ret.isna().sum())}")
st5=w[w.isST1==1].sort_values(["date","code"])
for _,r in st5.iterrows():
    print(f"[prevST_signal] date={r.date} code={r.code} prev_date={r.date1} prev_ret={r.ret1*100:.4f}% gap={r.gap*100:.4f}% open={r.open:.4f} sell_date={r.date_next} sell_close={r.close_next:.4f} exec_ret_net0.5%={r.exec_ret*100:.4f}% cur_isST={r.isST}")
def poolstats(label,s):
    v=s.exec_ret.dropna()
    print(f"[pool {label}] signals={len(s)} valid={len(v)} mean_net0.5%={v.mean()*100:.4f}% median_net0.5%={v.median()*100:.4f}% p10={v.quantile(0.10)*100:.4f}% p90={v.quantile(0.90)*100:.4f}% win={(v>0).mean()*100:.4f}%")
poolstats("all_incl_prevST_and_NaN",w)
poolstats("excl_5prevST_only",w[w.isST1!=1])
poolstats("failclosed_prevST0_only",w[w.isST1==0])
poolstats("from0706_incl",w[w.date>="2026-07-06"])
poolstats("from0706_excl_5prevST_only",w[(w.date>="2026-07-06")&(w.isST1!=1)])
poolstats("from0706_failclosed_prevST0_only",w[(w.date>="2026-07-06")&(w.isST1==0)])
poolstats("pre0706",w[w.date<"2026-07-06"])
v_all=w.exec_ret.dropna(); v_ex=w[w.isST1!=1].exec_ret.dropna(); v_fc=w[w.isST1==0].exec_ret.dropna()
print(f"[pool_change excl5_vs_all] n {len(w)}->{len(w[w.isST1!=1])} mean_pp={(v_ex.mean()-v_all.mean())*100:.4f} median_pp={(v_ex.median()-v_all.median())*100:.4f}")
print(f"[pool_change failclosed_vs_all] n {len(w)}->{len(w[w.isST1==0])} mean_pp={(v_fc.mean()-v_all.mean())*100:.4f} median_pp={(v_fc.median()-v_all.median())*100:.4f}")
# (3) isST missing segment signals fail-closed
for name,m in calibers.items():
    s=df[m.fillna(False)]
    print(f"[isST_NaN_signals {name}] prevST_NaN={int(s.isST1.isna().sum())} curST_NaN={int(s.isST.isna().sum())} prevST_NaN_dates={sorted(s[s.isST1.isna()].date.unique().tolist())}")
poolstats("failclosed_prev_and_cur_ST0",w[(w.isST1==0)&(w.isST==0)])
print(f"[isST_both] prevST0_curNaN={int(((w.isST1==0)&w.isST.isna()).sum())} prevNaN_curNaN={int((w.isST1.isna()&w.isST.isna()).sum())}")
print("[verdict] audit only, isST filter not relaxed, history unchanged. formal_pass=0 trial=0")

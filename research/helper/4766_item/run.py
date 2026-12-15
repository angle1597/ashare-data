import pandas as pd, numpy as np, gc
# 4766 top20赢家turnover事前分位与席后表现只记录(续4761): 簇外赢家按turnover_mean20同日分位分档的席后10日分布
# 追涨已证伪,只描述不作买信号不扫参 formal_pass=0 trial=0
# 样本口径完全复用4761/4755: gain10=close pct_change(10)按code行序; 每日top20(gain10降序,code升序);
#   池: gain10非空,isST==0(点时isST),isST缺失日整日剔除(fail-closed),close>=3; 簇外=ISO周不在2026-W13..W16;
#   完整窗=12项特征complete-case(与4755/4761逐数一致); turnover_mean20=换手20行均值(T-20..T-1,截至T-1).
# 同日分位(4761定义): 赢家turnover_mean20在同日对照(池内非top20,完整窗)分布中的百分位 searchsorted(left)/n*100.
#   对照自身分位=其在同日对照分布中的百分位(同法),仅作同档对照.
# 分档算前冻结不扫: <50 / 50-<80 / 80-<90 / 90-<99 / >=99.
# 席后10日可成交口径(算前冻结): T+1行开盘买(该code下一交易行open), T+10行收盘卖(close);
#   封涨停买不进剔除并计数: 近似判据 open_{T+1}/prev_close_{T+1}-1>=9.5% 且 high==low(一字板近似,封板状态未核实);
#   未来行缺失/open或close非正剔除并计数; 出口封跌停近似(close/prev_close-1<=-9.5%且high==low)只计数不递延(按题面T+10收盘卖);
#   行序口径: 停牌跳行未修正,T+1/T+10为该code第1/10个后续行,非日历对齐; 入场日isST/价格未再筛(持仓期).
# 净收益=毛收益-总成本(0.25/0.5/1%三档); +50%命中=净@0.5%>=50%; 周t: 日均净@0.5%按ISO周取均值后t(naive,重叠席位未修正).
# 两段: A=<2026-01-01, B=2026簇外. 310 close缩放污染/退市/封板未核实,未剔310.
CLUSTER={"2026-W13","2026-W14","2026-W15","2026-W16"}
BANDS=[(0,50,"lt50"),(50,80,"50_80"),(80,90,"80_90"),(90,99,"90_99"),(99,100.0001,"ge99")]
p="/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
df=pd.read_csv(p,usecols=["date","code","open","close","high","low","volume","amount","prev_close","isST","turnover"],
               dtype={"code":str,"open":"float32","close":"float32","high":"float32","low":"float32",
                      "volume":"float64","amount":"float64","prev_close":"float32","turnover":"float32"})
df["code"]=df.code.str.zfill(6)
print(f"[funnel] rows={len(df)} codes={df.code.nunique()} dates={df.date.nunique()} {df.date.min()}..{df.date.max()} isST1={int((df.isST==1).sum())} isST_NaN={int(df.isST.isna().sum())}",flush=True)
nan_days=sorted(df[df.isST.isna()].date.unique())
print(f"[funnel] isST_NaN_days={len(nan_days)} {nan_days} (整日剔除,fail-closed)",flush=True)
df=df.sort_values(["code","date"]).reset_index(drop=True)
code=df["code"]; g=df.groupby("code",sort=False)
df["gain10"]=g.close.pct_change(10).astype("float32")
dret=g.close.pct_change(1)
def roll_mean(s,w): return s.groupby(code,sort=False).rolling(w).mean().reset_index(level=0,drop=True)
vol5=roll_mean(df.volume,5); vol20=roll_mean(df.volume,20)
vol20_prior=vol20.groupby(code,sort=False).shift(5)
amt20=roll_mean(df.amount,20); turn20=roll_mean(df.turnover.astype("float64"),20)
vola20=dret.groupby(code,sort=False).rolling(20).std().reset_index(level=0,drop=True)
up20=roll_mean((dret>0).astype("float32"),20)
lu20=roll_mean((dret>=0.095).astype("float32"),20)
hi60=df.high.groupby(code,sort=False).rolling(60).max().reset_index(level=0,drop=True)
lo60=df.low.groupby(code,sort=False).rolling(60).min().reset_index(level=0,drop=True)
ret20=g.close.pct_change(20)
sh=lambda s: s.groupby(code,sort=False).shift(1)
c1=sh(df.close); hi=sh(hi60); lo=sh(lo60)
df["turnover_mean20"]=sh(turn20).astype("float32")
amt_mean20=(sh(amt20)/1e8)
complete=(sh(ret20).notna() & sh(vol5).notna() & sh(vol20_prior).notna() & (sh(vol20_prior)!=0)
          & amt_mean20.notna() & df.turnover_mean20.notna()
          & c1.notna() & hi.notna() & lo.notna() & (hi!=lo) & (hi!=0)
          & sh(vola20).notna() & sh(up20).notna() & sh(lu20).notna()
          & np.isfinite(amt_mean20) & np.isfinite(df.turnover_mean20) & np.isfinite(c1))
df["complete12"]=complete
# --- 席后行(T+1开盘/T+10收盘,按code行序) ---
fwd=lambda s,k: s.groupby(code,sort=False).shift(-k)
df["entry_open"]=fwd(df.open,1); df["entry_prev_close"]=fwd(df.prev_close,1)
df["entry_high"]=fwd(df.high,1); df["entry_low"]=fwd(df.low,1); df["entry_date"]=fwd(df.date,1)
df["exit_close"]=fwd(df.close,10); df["exit_prev_close"]=fwd(df.prev_close,10)
df["exit_high"]=fwd(df.high,10); df["exit_low"]=fwd(df.low,10); df["exit_date"]=fwd(df.date,10)
del vol5,vol20,vol20_prior,amt20,turn20,vola20,up20,lu20,hi60,lo60,ret20,dret,c1,hi,lo,complete,amt_mean20,g
df=df.drop(columns=["open","high","low","volume","amount","prev_close","turnover"]); gc.collect()
pool=df[df.gain10.notna()&(df.isST==0)&(~df.date.isin(nan_days))&(df.close>=3)].copy()
del df; gc.collect()
print(f"[funnel] pool={len(pool)} pool_days={pool.date.nunique()} {pool.date.min()}..{pool.date.max()}",flush=True)
pool["week"]=pd.to_datetime(pool.date).dt.strftime("%G-W%V")
top_idx=pool.sort_values(["date","gain10","code"],ascending=[True,False,True]).groupby("date").head(20).index
pool["is_top20"]=pool.index.isin(top_idx)
print(f"[funnel] top20_seats_all={int(pool.is_top20.sum())} cluster_seats={int((pool.is_top20&pool.week.isin(CLUSTER)).sum())} cluster_days={pool[pool.week.isin(CLUSTER)].date.nunique()}",flush=True)
out=pool[~pool.week.isin(CLUSTER)].copy(); del pool; gc.collect()
print(f"[funnel] out_cluster_pool={len(out)} out_days={out.date.nunique()} {out.date.min()}..{out.date.max()} winners_raw={int(out.is_top20.sum())} control_raw={int((~out.is_top20).sum())}",flush=True)
comp=out[out.complete12].copy(); del out; gc.collect()
print(f"[funnel] complete_case12={len(comp)} winners={int(comp.is_top20.sum())} control={int((~comp.is_top20).sum())} winner_codes={comp[comp.is_top20].code.nunique()} days={comp.date.nunique()} {comp.date.min()}..{comp.date.max()}",flush=True)
# --- 同日分位 ---
comp["pct"]=np.nan
for date,idx in comp.groupby("date").groups.items():
    sub=comp.loc[idx]; carr=np.sort(sub.loc[~sub.is_top20,"turnover_mean20"].values.astype("float64"))
    if len(carr)==0: continue
    comp.loc[idx,"pct"]=np.searchsorted(carr,sub["turnover_mean20"].values.astype("float64"),side="left")/len(carr)*100
comp["band"]=pd.cut(comp.pct,bins=[-0.0001,50,80,90,99,100.0001],labels=[b[2] for b in BANDS],right=False)
# 注: cut左闭右开,首档[-0.0001,50)等价<50
# --- 可成交与收益 ---
comp["sealed_entry"]=(comp.entry_open/comp.entry_prev_close-1>=0.095)&(comp.entry_high==comp.entry_low)
comp["sealed_exit_dn"]=(comp.exit_close/comp.exit_prev_close-1<=-0.095)&(comp.exit_high==comp.exit_low)
comp["fwd_ok"]=comp.entry_open.notna()&comp.exit_close.notna()&(comp.entry_open>0)&(comp.exit_close>0)
comp["tradable"]=comp.fwd_ok&(~comp.sealed_entry.fillna(False))
comp["ret_gross"]=np.where(comp.tradable,comp.exit_close/comp.entry_open-1,np.nan)
for nm,isw in [("winners",True),("control",False)]:
    s=comp[comp.is_top20==isw]
    print(f"[fwd_{nm}] n={len(s)} fwd_missing_or_invalid={int((~s.fwd_ok).sum())} sealed_entry_excluded={int((s.fwd_ok&s.sealed_entry.fillna(False)).sum())} "
          f"tradable={int(s.tradable.sum())} sealed_exit_dn_in_tradable={int((s.tradable&s.sealed_exit_dn.fillna(False)).sum())} "
          f"entry_date_max={s.loc[s.tradable,'entry_date'].max()} exit_date_max={s.loc[s.tradable,'exit_date'].max()}")
    for _,_,bn in BANDS:
        sb=s[s.band==bn]
        print(f"[fwd_{nm}_{bn}] n={len(sb)} share={len(sb)/len(s)*100:.4f}% fwd_missing={int((~sb.fwd_ok).sum())} sealed_entry={int((sb.fwd_ok&sb.sealed_entry.fillna(False)).sum())} tradable={int(sb.tradable.sum())}")

def tstat(x):
    x=pd.Series(x).dropna()
    return x.mean()/(x.std(ddof=1)/np.sqrt(len(x))) if len(x)>1 and x.std(ddof=1)>0 else np.nan

def stats(s,label):
    r=s.ret_gross.dropna()
    if len(r)==0:
        print(f"[{label}] n_tradable=0"); return
    net05=r-0.005
    daily=s[s.tradable].assign(net05=lambda d:d.ret_gross-0.005).groupby("date").net05.mean()
    wk=daily.groupby(pd.to_datetime(daily.index).strftime("%G-W%V")).mean()
    print(f"[{label}] n_tradable={len(r)} codes={s.loc[s.tradable,'code'].nunique()} days={s.loc[s.tradable,'date'].nunique()} "
          f"gross_mean={r.mean()*100:.4f}% net025_mean={(r-0.0025).mean()*100:.4f}% net05_mean={net05.mean()*100:.4f}% net1_mean={(r-0.01).mean()*100:.4f}% "
          f"net05_median={net05.median()*100:.4f}% net05_p10={net05.quantile(.10)*100:.4f}% net05_p90={net05.quantile(.90)*100:.4f}% "
          f"hit50_net05={(net05>=0.50).mean()*100:.4f}% hit50_n={int((net05>=0.50).sum())} win_net05={(net05>0).mean()*100:.4f}% "
          f"weekly_t_naive={tstat(wk):.4f} weeks={len(wk)} weekly_pos={int((wk>0).sum())}/{len(wk)}")
    return r

w=comp[comp.is_top20]; c=comp[~comp.is_top20]
stats(w,"all_winners"); stats(c,"all_control")
for _,_,bn in BANDS:
    stats(w[w.band==bn],f"win_{bn}")
    stats(c[c.band==bn],f"ctl_{bn}")
    # 同档日差周t
    dw=w[(w.band==bn)&w.tradable].groupby("date").ret_gross.mean()
    dc=c[(c.band==bn)&c.tradable].groupby("date").ret_gross.mean()
    dd=(dw-dc).dropna(); wk=dd.groupby(pd.to_datetime(dd.index).strftime("%G-W%V")).mean()
    print(f"[diff_{bn}] win_minus_ctl_sameband_mean_pp={(w[(w.band==bn)].ret_gross.mean()-c[(c.band==bn)].ret_gross.mean())*100:.4f} "
          f"daily_diff_mean_pp={dd.mean()*100:.4f} daily_diff_pos_share={(dd>0).mean()*100:.4f}% days={len(dd)} weekly_t_naive={tstat(wk):.4f} weeks={len(wk)} weekly_pos={int((wk>0).sum())}/{len(wk)}")
# 两段(赢家各档+对照全)
comp["seg"]=np.where(comp.date<"2026-01-01","A_pre2026","B_2026_outcluster")
for seg in ["A_pre2026","B_2026_outcluster"]:
    stats(w[w.seg==seg] if "seg" in w else comp[(comp.is_top20)&(comp.seg==seg)],f"seg_{seg}_winners")
    for _,_,bn in BANDS:
        stats(comp[(comp.is_top20)&(comp.seg==seg)&(comp.band==bn)],f"seg_{seg}_win_{bn}")
    stats(comp[(~comp.is_top20)&(comp.seg==seg)],f"seg_{seg}_control")
# 分位与turnover水平(赢家各档)
for _,_,bn in BANDS:
    s=w[w.band==bn]
    print(f"[bandlevel_{bn}] winners={len(s)} pct_median={s.pct.median():.4f} turnover_median={s.turnover_mean20.median():.4f} turnover_p10={s.turnover_mean20.quantile(.10):.4f} turnover_p90={s.turnover_mean20.quantile(.90):.4f} gain10_median={s.gain10.median()*100:.4f}%")
vc=w.code.value_counts()
print(f"[repeat] winner_codes={len(vc)} seats_per_code={len(w)/len(vc):.4f} max_seats_one_code={int(vc.max())} codes_ge10seats={int((vc>=10).sum())} share_seats_ge10={vc[vc>=10].sum()/len(w)*100:.4f}%")
print("[note] 分档算前冻结不扫参; 封板为一字板近似未核实; 出口封跌停只计数未递延; 行序T+1/T+10停牌跳行未修正; 同码重复/席位重叠未修正周t为naive; 310污染/退市未核实")
print("[verdict] record only, chasing falsified, not a buy signal, not a passing candidate, no split-half run. formal_pass=0 trial=0")

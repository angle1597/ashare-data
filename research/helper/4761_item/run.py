import pandas as pd, numpy as np, gc
# 4761 top20赢家非机械事前特征逐年稳定性(续4755): amt_mean20/turnover_mean20/close_pre 簇外赢家vs同日对照逐年分布
# 只记录事前可得特征,不追涨不作买信号 formal_pass=0 trial=0
# 口径完全复用4755(其复用4728/4718): gain10=close pct_change(10)按code行序; 每日top20(gain10降序,code升序);
#   池: gain10非空,isST==0(点时isST),isST缺失日整日剔除(fail-closed),close>=3; 退市处理未核实(沿用本地文件).
#   簇外=席位日ISO周不在2026-W13..W16; 赢家=top20席位, 对照=同日池内非top20.
#   完整窗: 沿4755以12项特征全部非空且有限为complete-case(保证样本与4755逐数一致), 本项只报告其中3项.
#   实现注: 内存精简(float32/逐列释放/池只保留所需列), 计算口径与4755相同; 9项非报告特征只算完整窗掩码后即释放.
# 特征截至T-1行: amt_mean20=成交额20行均值(亿元,T-20..T-1); turnover_mean20=换手20行均值(文件单位,T-20..T-1);
#   close_pre=close_{T-1}(元).
# 逐年: 席位日年份2024/2025/2026(2026为簇外部分); 同日分位=赢家特征在同日对照分布中的百分位(searchsorted);
#   日差=当日赢家均值-对照均值; 周等权t: 日差按ISO周取均值后对该年周序列做t(同码重复/跨日重叠未修正,naive,只记录).
# 同号判据(算前冻结): 每项逐年 median_diff>0 且 daily_diff_mean>0 且 pct_median>50 三者同为正,才记"逐年同号(正)".
# 未测: 席后收益/T+1/涨跌停成交/成本(无策略收益); 310 close缩放污染、退市、封板未核实(沿4755),本项未剔310.
CLUSTER={"2026-W13","2026-W14","2026-W15","2026-W16"}
FEATS=["amt_mean20","turnover_mean20","close_pre"]
p="/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
df=pd.read_csv(p,usecols=["date","code","close","high","low","volume","amount","isST","turnover"],
               dtype={"code":str,"close":"float32","high":"float32","low":"float32","volume":"float64","amount":"float64","turnover":"float32"})
df["code"]=df.code.str.zfill(6)
print(f"[funnel] rows={len(df)} codes={df.code.nunique()} dates={df.date.nunique()} {df.date.min()}..{df.date.max()} isST1={int((df.isST==1).sum())} isST_NaN={int(df.isST.isna().sum())}",flush=True)
nan_days=sorted(df[df.isST.isna()].date.unique())
print(f"[funnel] isST_NaN_days={len(nan_days)} {nan_days} (整日剔除,fail-closed)",flush=True)
df=df.sort_values(["code","date"]).reset_index(drop=True)
code=df["code"]; g=df.groupby("code",sort=False)
df["gain10"]=g.close.pct_change(10).astype("float32")
dret=g.close.pct_change(1)
# --- 12项完整窗掩码(与4755逐项对应,算完即释放中间列) ---
# ret5/10/20_pre非空 <=> close_{T-1}与close_{T-1-k}非空; vol_ratio有限 <=> 量均值两窗非空且分母>0;
# amt/turnover_mean20非空; pos60/dist_high60有限 <=> 60行high/low窗非空且hi>lo,hi!=0; close_pre非空;
# vola/up/lu20非空 <=> 20行dret窗完整.
def roll_mean(s,w): return s.groupby(code,sort=False).rolling(w).mean().reset_index(level=0,drop=True)
vol5=roll_mean(df.volume,5); vol20=roll_mean(df.volume,20)
vol20_prior=vol20.groupby(code,sort=False).shift(5)
amt20=roll_mean(df.amount,20); turn20=roll_mean(df.turnover.astype("float64"),20)
vola20=dret.groupby(code,sort=False).rolling(20).std().reset_index(level=0,drop=True)
up20=roll_mean((dret>0).astype("float32"),20)
lu20=roll_mean((dret>=0.095).astype("float32"),20)
hi60=df.high.groupby(code,sort=False).rolling(60).max().reset_index(level=0,drop=True)
lo60=df.low.groupby(code,sort=False).rolling(60).min().reset_index(level=0,drop=True)
ret20=g.close.pct_change(20)  # ret20最长,非空蕴含ret5/10_pre所需close非空(同列)
sh=lambda s: s.groupby(code,sort=False).shift(1)
c1=sh(df.close); hi=sh(hi60); lo=sh(lo60)
df["amt_mean20"]=(sh(amt20)/1e8).astype("float32")
df["turnover_mean20"]=sh(turn20).astype("float32")
df["close_pre"]=c1.astype("float32")
complete=(sh(ret20).notna() & sh(vol5).notna() & sh(vol20_prior).notna() & (sh(vol20_prior)!=0)
          & df.amt_mean20.notna() & df.turnover_mean20.notna()
          & c1.notna() & hi.notna() & lo.notna() & (hi!=lo) & (hi!=0)
          & sh(vola20).notna() & sh(up20).notna() & sh(lu20).notna()
          & np.isfinite(df.amt_mean20) & np.isfinite(df.turnover_mean20) & np.isfinite(df.close_pre))
df["complete12"]=complete
del vol5,vol20,vol20_prior,amt20,turn20,vola20,up20,lu20,hi60,lo60,ret20,dret,c1,hi,lo,complete,g
df=df.drop(columns=["high","low","volume","amount","turnover"]); gc.collect()
pool=df[df.gain10.notna()&(df.isST==0)&(~df.date.isin(nan_days))&(df.close>=3)].copy()
del df; gc.collect()
print(f"[funnel] pool={len(pool)} pool_days={pool.date.nunique()} {pool.date.min()}..{pool.date.max()}",flush=True)
pool["week"]=pd.to_datetime(pool.date).dt.strftime("%G-W%V")
top_idx=pool.sort_values(["date","gain10","code"],ascending=[True,False,True]).groupby("date").head(20).index
pool["is_top20"]=pool.index.isin(top_idx)
print(f"[funnel] top20_seats_all={int(pool.is_top20.sum())} cluster_seats={int((pool.is_top20&pool.week.isin(CLUSTER)).sum())} cluster_days={pool[pool.week.isin(CLUSTER)].date.nunique()}",flush=True)
out=pool[~pool.week.isin(CLUSTER)].copy(); del pool; gc.collect()
print(f"[funnel] out_cluster_pool={len(out)} out_days={out.date.nunique()} {out.date.min()}..{out.date.max()} winners_raw={int(out.is_top20.sum())} control_raw={int((~out.is_top20).sum())}",flush=True)
comp=out[out.complete12].copy()
print(f"[funnel] complete_case12={len(comp)} dropped_incomplete={len(out)-len(comp)} winners={int(comp.is_top20.sum())} control={int((~comp.is_top20).sum())}",flush=True)
del out; gc.collect()
comp["year"]=comp.date.str[:4]
w=comp[comp.is_top20]; c=comp[~comp.is_top20]
print(f"[sample] winners={len(w)} winner_codes={w.code.nunique()} days={w.date.nunique()} {w.date.min()}..{w.date.max()} control={len(c)} control_codes={c.code.nunique()}")
for yr,sub in comp.groupby("year"):
    sw,sc=sub[sub.is_top20],sub[~sub.is_top20]
    print(f"[year_sample] {yr} winners={len(sw)} winner_codes={sw.code.nunique()} control={len(sc)} control_codes={sc.code.nunique()} days={sub.date.nunique()} {sub.date.min()}..{sub.date.max()}")
comp["seg"]=np.where(comp.date<"2026-01-01","A_pre2026","B_2026_outcluster")
for seg,sub in comp.groupby("seg"):
    print(f"[seg] {seg} winners={int(sub.is_top20.sum())} control={int((~sub.is_top20).sum())} days={sub.date.nunique()} {sub.date.min()}..{sub.date.max()}")

def tstat(x):
    x=pd.Series(x).dropna()
    return x.mean()/(x.std(ddof=1)/np.sqrt(len(x))) if len(x)>1 and x.std(ddof=1)>0 else np.nan

pct_rows={(f,yr):[] for f in FEATS for yr in ["2024","2025","2026"]}
daily={f:[] for f in FEATS}
for date,sub in comp.groupby("date"):
    sw,sc=sub[sub.is_top20],sub[~sub.is_top20]
    if len(sw)==0 or len(sc)==0: continue
    wk=sub.week.iloc[0]; yr=sub.year.iloc[0]
    for f in FEATS:
        arr=np.sort(sc[f].values.astype("float64"))
        pct_rows[(f,yr)].extend((np.searchsorted(arr,sw[f].values.astype("float64"),side="left")/len(arr)*100).tolist())
        daily[f].append((date,wk,yr,float(sw[f].mean()-sc[f].mean()),float(sw[f].median()-sc[f].median())))

for f in FEATS:
    dd=pd.DataFrame(daily[f],columns=["date","week","year","diff","meddiff_day"])
    pct_all=np.concatenate([np.array(pct_rows[(f,yr)]) for yr in ["2024","2025","2026"]])
    wk_all=dd.groupby("week")["diff"].mean()
    print(f"[feat_all_{f}] w_median={w[f].median():.4f} w_p10={w[f].quantile(.10):.4f} w_p90={w[f].quantile(.90):.4f} w_mean={w[f].mean():.4f} "
          f"c_median={c[f].median():.4f} c_p10={c[f].quantile(.10):.4f} c_p90={c[f].quantile(.90):.4f} c_mean={c[f].mean():.4f} "
          f"median_diff={w[f].median()-c[f].median():.4f} mean_diff={w[f].mean()-c[f].mean():.4f} "
          f"pct_median={np.median(pct_all):.4f} share_pct_ge90={(pct_all>=90).mean()*100:.4f}% share_pct_ge99={(pct_all>=99).mean()*100:.4f}% "
          f"daily_diff_mean={dd['diff'].mean():.4f} weekly_t_naive={tstat(wk_all):.4f} weeks={len(wk_all)} weekly_pos={int((wk_all>0).sum())}/{len(wk_all)}")
    signs=[]
    for yr in ["2024","2025","2026"]:
        sub=comp[comp.year==yr]; sw,sc=sub[sub.is_top20],sub[~sub.is_top20]
        pct=np.array(pct_rows[(f,yr)]); ddy=dd[dd.year==yr]; wky=ddy.groupby("week")["diff"].mean()
        med_diff=float(sw[f].median()-sc[f].median()); daily_mean=float(ddy["diff"].mean()); pct_med=float(np.median(pct))
        same_pos=(med_diff>0) and (daily_mean>0) and (pct_med>50); signs.append(same_pos)
        _ud=sorted(sub.date.unique()); mid=_ud[len(_ud)//2]
        h1=ddy[ddy.date<=mid]["diff"].mean(); h2=ddy[ddy.date>mid]["diff"].mean()
        print(f"[feat_{f}_{yr}] winners={len(sw)} control={len(sc)} days={sub.date.nunique()} "
              f"w_median={sw[f].median():.4f} w_p10={sw[f].quantile(.10):.4f} w_p90={sw[f].quantile(.90):.4f} w_mean={sw[f].mean():.4f} "
              f"c_median={sc[f].median():.4f} c_p10={sc[f].quantile(.10):.4f} c_p90={sc[f].quantile(.90):.4f} c_mean={sc[f].mean():.4f} "
              f"median_diff={med_diff:.4f} median_ratio={sw[f].median()/sc[f].median():.4f} mean_diff={sw[f].mean()-sc[f].mean():.4f} "
              f"pct_median={pct_med:.4f} pct_mean={pct.mean():.4f} share_pct_ge90={(pct>=90).mean()*100:.4f}% share_pct_ge99={(pct>=99).mean()*100:.4f}% share_pct_lt50={(pct<50).mean()*100:.4f}% "
              f"daily_diff_mean={daily_mean:.4f} daily_diff_median={ddy['diff'].median():.4f} daily_pos_share={(ddy['diff']>0).mean()*100:.4f}% "
              f"weekly_t_naive={tstat(wky):.4f} weeks={len(wky)} weekly_pos={int((wky>0).sum())}/{len(wky)} "
              f"half1_daily_diff={h1:.4f} half2_daily_diff={h2:.4f} half_split_date={mid} sign_all_pos={int(same_pos)}")
    print(f"[sign_{f}] years_all_pos={int(sum(signs))}/3 stable_same_sign_pos={int(all(signs))}")
vc=w.code.value_counts()
print(f"[repeat] winner_codes={len(vc)} seats_per_code={len(w)/len(vc):.4f} max_seats_one_code={int(vc.max())} codes_ge10seats={int((vc>=10).sum())} share_seats_ge10={vc[vc>=10].sum()/len(w)*100:.4f}%")
print("[note] 三项均截至T-1; amt/turnover与已发生涨幅同期(放量伴随上涨),close_pre为价格水平,均非机械定义量但也不能分离因果; 同码重复/日间重叠未修正,周t为naive; 310污染/退市/封板未核实")
print("[verdict] record only, no strategy return tested, not a passing candidate, no split-half run. formal_pass=0 trial=0")

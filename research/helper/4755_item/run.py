import pandas as pd, numpy as np
# 4755 top20赢家事前共同点对照(续4728): W13-W16簇外赢家入选前20日特征 vs 同日主板对照
# 只记录事前可得特征,不追涨不作买信号 formal_pass=0 trial=0
# 口径复用4728/4718: gain10=close pct_change(10)按code行序; 每日top20(gain10降序,code升序);
#   池: gain10非空,isST==0(点时isST),isST缺失日整日剔除(fail-closed),close>=3; 退市处理未核实(沿用本地文件).
# 与4728差异(明示): 本项只记事前特征、不测席后收益,故不要求未来10行、不建模T+1/涨跌停成交/成本(未测);
#   簇外=席位日ISO周不在2026-W13..W16; 赢家=top20席位, 对照=同日池内非top20.
# 特征冻结(算前写明,不扫参选特征): 全部只用入选日T之前数据, 截至T-1行(该code上一交易行):
#   ret5/10/20_pre=close_{T-1}相对5/10/20行前涨幅; vol_ratio=量均值(T-5..T-1)/量均值(T-25..T-6);
#   amt_mean20=成交额20行均值(亿元,T-20..T-1); turnover_mean20=换手20行均值(文件单位);
#   pos60=(close_{T-1}-60行low最小)/(60行high最大-60行low最小); dist_high60=close_{T-1}/60行high最大-1;
#   close_pre=close_{T-1}; vola20=日收益(行序pct_change)20行std; up_share20=20行日收益>0占比;
#   lu_like20=20行日收益>=9.5%计数(近似涨停,封板未核实). 完整窗才保留(complete-case,漏斗打印).
# 同日分位: 赢家特征在同日对照分布中的百分位(searchsorted). 日差=当日赢家均值-对照均值;
#   周等权t: 日差按ISO周取均值后对周序列做t(同码重复/跨日重叠未修正,naive,只记录).
# 两段: A=席位日<2026-01-01, B=席位日>=2026-01-01且簇外. 310 close缩放污染未核实(见4728),本项未剔310.
CLUSTER=["2026-W13","2026-W14","2026-W15","2026-W16"]
FEATS=["ret5_pre","ret10_pre","ret20_pre","vol_ratio","amt_mean20","turnover_mean20",
       "pos60_pre","dist_high60_pre","close_pre","vola20_pre","up_share20_pre","lu_like20_pre"]
PCT={"ret5_pre","ret10_pre","ret20_pre","dist_high60_pre","vola20_pre"}  # 打印时x100
p="/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
df=pd.read_csv(p,usecols=["date","code","open","close","high","low","volume","amount","isST","turnover"],dtype={"code":str})
df["code"]=df.code.str.zfill(6)
print(f"[funnel] rows={len(df)} codes={df.code.nunique()} dates={df.date.nunique()} {df.date.min()}..{df.date.max()} isST1={int((df.isST==1).sum())} isST_NaN={int(df.isST.isna().sum())}")
nan_days=sorted(df[df.isST.isna()].date.unique())
print(f"[funnel] isST_NaN_days={len(nan_days)} {nan_days} (整日剔除,fail-closed)")
df=df.sort_values(["code","date"]).reset_index(drop=True); g=df.groupby("code")
df["gain10"]=g.close.pct_change(10)
df["dret"]=g.close.pct_change(1)
# 截至当行的滚动量,随后整体shift(1)得到截至T-1的事前特征
r=lambda s,w: s.groupby(df.code).rolling(w).mean().reset_index(level=0,drop=True)
df["_vol5"]=r(df.volume,5); df["_vol20"]=r(df.volume,20)
df["_amt20"]=r(df.amount,20); df["_turn20"]=r(df.turnover,20)
df["_vola20"]=df.dret.groupby(df.code).rolling(20).std().reset_index(level=0,drop=True)
df["_up20"]=r((df.dret>0).astype(float),20)
df["_lu20"]=r((df.dret>=0.095).astype(float),20)*20
df["_hi60"]=df.high.groupby(df.code).rolling(60).max().reset_index(level=0,drop=True)
df["_lo60"]=df.low.groupby(df.code).rolling(60).min().reset_index(level=0,drop=True)
df["_ret5"]=g.close.pct_change(5); df["_ret10"]=g.close.pct_change(10); df["_ret20"]=g.close.pct_change(20)
# vol_ratio分母: T-25..T-6量均值 = 截至T-6行的20行均值, 在shift前先shift(5)对齐到T-1行
df["_vol20_prior"]=g["_vol20"].shift(5)
pre=pd.DataFrame(index=df.index)
pre["ret5_pre"]=g["_ret5"].shift(1); pre["ret10_pre"]=g["_ret10"].shift(1); pre["ret20_pre"]=g["_ret20"].shift(1)
pre["vol_ratio"]=g["_vol5"].shift(1)/g["_vol20_prior"].shift(1)
pre["amt_mean20"]=g["_amt20"].shift(1)/1e8
pre["turnover_mean20"]=g["_turn20"].shift(1)
c1=g.close.shift(1); hi=g["_hi60"].shift(1); lo=g["_lo60"].shift(1)
pre["pos60_pre"]=(c1-lo)/(hi-lo); pre["dist_high60_pre"]=c1/hi-1; pre["close_pre"]=c1
pre["vola20_pre"]=g["_vola20"].shift(1); pre["up_share20_pre"]=g["_up20"].shift(1); pre["lu_like20_pre"]=g["_lu20"].shift(1)
df=pd.concat([df,pre],axis=1)
pool=df[df.gain10.notna()&(df.isST==0)&(~df.date.isin(nan_days))&(df.close>=3)].copy()
print(f"[funnel] pool={len(pool)} pool_days={pool.date.nunique()} {pool.date.min()}..{pool.date.max()}")
pool["week"]=pd.to_datetime(pool.date).dt.strftime("%G-W%V")
top_idx=pool.sort_values(["date","gain10","code"],ascending=[True,False,True]).groupby("date").head(20).index
pool["is_top20"]=pool.index.isin(top_idx)
print(f"[funnel] top20_seats_all={int(pool.is_top20.sum())} cluster_seats={int((pool.is_top20&pool.week.isin(CLUSTER)).sum())} cluster_days={pool[pool.week.isin(CLUSTER)].date.nunique()}")
out=pool[~pool.week.isin(CLUSTER)].copy()
print(f"[funnel] out_cluster_pool={len(out)} out_days={out.date.nunique()} {out.date.min()}..{out.date.max()} winners_raw={int(out.is_top20.sum())} control_raw={int((~out.is_top20).sum())}")
comp=out.dropna(subset=FEATS).copy()
# 有限性(vol_ratio分母0等)
fin=np.isfinite(comp[FEATS]).all(axis=1)
print(f"[funnel] complete_case={int(fin.sum())} dropped_incomplete={int((~fin).sum())+len(out)-len(comp)} winners={int(comp[fin].is_top20.sum())} control={int((~comp[fin].is_top20).sum())}")
comp=comp[fin].copy()
w=comp[comp.is_top20]; c=comp[~comp.is_top20]
print(f"[sample] winners={len(w)} winner_codes={w.code.nunique()} days={w.date.nunique()} {w.date.min()}..{w.date.max()} control={len(c)} control_codes={c.code.nunique()} seats_per_day={len(w)/w.date.nunique():.4f} control_per_day={len(c)/c.date.nunique():.4f}")
print(f"[sample] winner_gain10_at_T_mean={w.gain10.mean()*100:.4f}% median={w.gain10.median()*100:.4f}% control_gain10_mean={c.gain10.mean()*100:.4f}% median={c.gain10.median()*100:.4f}% (T日入选口径,非事前特征)")
for yr,sub in comp.groupby(comp.date.str[:4]):
    print(f"[year] {yr} winners={int(sub.is_top20.sum())} control={int((~sub.is_top20).sum())} days={sub.date.nunique()}")
comp["seg"]=np.where(comp.date<"2026-01-01","A_pre2026","B_2026_outcluster")
for seg,sub in comp.groupby("seg"):
    print(f"[seg] {seg} winners={int(sub.is_top20.sum())} control={int((~sub.is_top20).sum())} days={sub.date.nunique()} {sub.date.min()}..{sub.date.max()}")

def fmt(f,v):
    return f"{v*100:.4f}%" if f in PCT else f"{v:.4f}"
def tstat(x):
    x=pd.Series(x).dropna()
    return x.mean()/(x.std(ddof=1)/np.sqrt(len(x))) if len(x)>1 and x.std(ddof=1)>0 else np.nan

# 同日分位 + 日差
pct_rows={f:[] for f in FEATS}; daily={f:[] for f in FEATS}
for date,sub in comp.groupby("date"):
    sw,sc=sub[sub.is_top20],sub[~sub.is_top20]
    if len(sw)==0 or len(sc)==0: continue
    wk=sub.week.iloc[0]; seg=sub.seg.iloc[0]
    for f in FEATS:
        arr=np.sort(sc[f].values)
        pct_rows[f].extend((np.searchsorted(arr,sw[f].values,side="left")/len(arr)*100).tolist())
        daily[f].append((date,wk,seg,sw[f].mean()-sc[f].mean()))
print("[feat] feat winner_mean winner_median winner_p10 winner_p90 | control_mean control_median control_p10 control_p90 | mean_diff median_diff | same_day_pct_median same_day_pct_mean share_pct>=90 share_pct>=99 | weekly_t_naive weeks | segA_mean_diff segB_mean_diff")
for f in FEATS:
    wv,cv=w[f],c[f]; pct=np.array(pct_rows[f])
    dd=pd.DataFrame(daily[f],columns=["date","week","seg","diff"])
    wk=dd.groupby("week")["diff"].mean()
    segA=dd[dd.seg=="A_pre2026"]["diff"].mean(); segB=dd[dd.seg=="B_2026_outcluster"]["diff"].mean()
    print(f"[feat_{f}] w_mean={fmt(f,wv.mean())} w_median={fmt(f,wv.median())} w_p10={fmt(f,wv.quantile(.10))} w_p90={fmt(f,wv.quantile(.90))} "
          f"c_mean={fmt(f,cv.mean())} c_median={fmt(f,cv.median())} c_p10={fmt(f,cv.quantile(.10))} c_p90={fmt(f,cv.quantile(.90))} "
          f"mean_diff={fmt(f,wv.mean()-cv.mean())} median_diff={fmt(f,wv.median()-cv.median())} "
          f"pct_median={np.median(pct):.4f} pct_mean={pct.mean():.4f} share_pct_ge90={(pct>=90).mean()*100:.4f}% share_pct_ge99={(pct>=99).mean()*100:.4f}% "
          f"daily_diff_mean={fmt(f,dd['diff'].mean())} weekly_t={tstat(wk):.4f} weeks={len(wk)} weekly_pos={int((wk>0).sum())}/{len(wk)} "
          f"segA_daily_diff={fmt(f,segA)} segB_daily_diff={fmt(f,segB)}")
# 赢家重复度(只记录)
vc=w.code.value_counts()
print(f"[repeat] winner_codes={len(vc)} seats_per_code={len(w)/len(vc):.4f} max_seats_one_code={int(vc.max())} top_code={vc.index[0]} singleton_codes={int((vc==1).sum())} codes_ge10seats={int((vc>=10).sum())} seats_from_ge10={int(vc[vc>=10].sum())} share={vc[vc>=10].sum()/len(w)*100:.4f}%")
print("[note] 特征截至T-1行,入选由T日gain10决定; ret10_pre与gain10高度同源(差一日),共同点含机械成分; 同码重复/日间重叠未修正,周t为naive; 310 close缩放污染未核实; 封板/退市未核实")
print("[verdict] record only, no strategy return tested, not a passing candidate, no split-half run. formal_pass=0 trial=0")

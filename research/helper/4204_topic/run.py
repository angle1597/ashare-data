#!/usr/bin/env python3
"""4204 W4纯跳空逐笔与周口径差异描述: 2026H2逐笔均值 vs 周均值权重差来源(只描述不设门不调参, formal_pass=0)。
口径全复用4199/4194/4189: t涨停>=9.8%近似且t-1,t-2无涨停, rp60<=0.5, PIT非ST, C>=3, 主板;
 t+1开盘gap[-4%,-3%]买, t+2收盘卖(T+1可执行), 扣0.5%; pure=O[t+2]/C[t+1]-1毛段成本不分摊。
本项只取2026H2(入场日2026-07起)纯跳空: 入场日ISO年-周分组, 第i周k_i笔、周均值m_i, W周、N笔。
逐笔等权 T=sum(k_i*m_i)/N (周权重k_i/N); 周等权 U=sum(m_i)/W (周权重1/W)。
恒等式: kbar=N/W, Cov_pop(k,m)=(1/W)sum((k_i-kbar)(m_i-U)) => T=U+Cov_pop(k,m)/kbar, 差D=T-U=Cov_pop/kbar。
 样本协方差(ddof=1)版: D=((W-1)/W)*Cov_s(k,m)/kbar。逐周归因(中心化): c_i=(k_i-kbar)(m_i-U)/(W*kbar), sum(c_i)=D。
只描述, 不设门/不调参/不扫阈值/不跑五线与奇偶分半, 试验计数=1。数据源仅本地 ~/workspace/data-3y 日线。"""
import pathlib, datetime
import numpy as np, pandas as pd
from collections import defaultdict
SRC=pathlib.Path.home()/"workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
df=pd.read_csv(SRC,usecols=["date","code","open","close","isST"],dtype={"code":str})
df["code"]=df["code"].str.zfill(6); days=sorted(df["date"].unique())
print(f"DATA rows={len(df)} days={len(days)} {days[0]}..{days[-1]} codes={df['code'].nunique()} src=data-3y csv.gz")
print("CENTER 同4199/4194/4189 limit>=9.8% & t-1,t-2无涨停 & rp60<=0.5 & 非ST & C>=3 & gap[-4%,-3%] 买t+1开盘卖t+2收盘 cost=0.5% trial_count=1(只描述)")
print("PURE pure_gap=O[t+2]/C[t+1]-1 (毛段, 成本不分摊); WEEK 入场日ISO年-周分组, 周内等权平均m_i, k_i=周内笔数")
print("WEIGHT 逐笔等权T=sum(k_i*m_i)/N(周权重k_i/N) vs 周等权U=sum(m_i)/W(周权重1/W); 差D=T-U=Cov_pop(k,m)/kbar, kbar=N/W")
print("NOTE 涨停>=9.8%近似; prev_close/除权口径未核实(4184样本pc_mismatch=0); 竞价以开盘代理滑点未核实")
def piv(c): return df.pivot(index="date",columns="code",values=c).reindex(days)
C,O,ISST=piv("close"),piv("open"),piv("isST"); codes=list(C.columns)
ret=C/C.shift(1)-1; limit=(ret>=0.098).fillna(False)
lo60=C.rolling(60,min_periods=60).min(); hi60=C.rolling(60,min_periods=60).max()
rp60=(C-lo60)/(hi60-lo60).replace(0,np.nan); Cv,Ov=C.values,O.values
trades=[]; funnel=defaultdict(int)
for ti in range(2,len(days)-2):
    entry=days[ti+1]
    lim=limit.iloc[ti].values & ~limit.iloc[ti-1].values & ~limit.iloc[ti-2].values
    funnel["limit_first"]+=int(lim.sum())
    ok=lim & (ISST.iloc[ti].values==0) & (Cv[ti]>=3); funnel["nonST_price3"]+=int(ok.sum())
    rp=rp60.iloc[ti].values; ok2=ok & np.isfinite(rp) & (rp<=0.5); funnel["rp60_le_0.5"]+=int(ok2.sum())
    gap=Ov[ti+1]/Cv[ti]-1; ok3=ok2 & np.isfinite(gap); funnel["gap_finite_cand"]+=int(ok3.sum())
    band=ok3 & (gap>=-0.04) & (gap<=-0.03); funnel["band"]+=int(band.sum())
    for j in np.where(band)[0]:
        c1,c2,o2=Ov[ti+1,j],Cv[ti+2,j],Ov[ti+2,j]
        if not all(np.isfinite(x) and x>0 for x in (c1,Cv[ti+1,j],c2,o2)): continue
        gross=float(c2/c1-1)
        trades.append(dict(entry=entry,exit=days[ti+2],code=codes[j],
            pure=float(o2/Cv[ti+1,j]-1),gross=gross,net=gross-0.005,cand=int(ok3.sum())))
trades.sort(key=lambda x:(x["entry"],x["code"]))
print(f"FUNNEL limit_first={funnel['limit_first']} nonST_price3={funnel['nonST_price3']} rp60_le_0.5={funnel['rp60_le_0.5']} gap_finite_cand={funnel['gap_finite_cand']} band={funnel['band']} trades={len(trades)}")
h2=[x for x in trades if x["entry"]>="2026-07-01" and x["entry"][:4]=="2026"]
p=np.array([x["pure"] for x in h2])
byw=defaultdict(list)
for x in h2: byw[datetime.date.fromisoformat(x["entry"]).isocalendar()[:2]].append(x)
keys=sorted(byw); m=np.array([np.mean([x["pure"] for x in byw[k]]) for k in keys]); ks=np.array([len(byw[k]) for k in keys],dtype=float)
W=len(keys); N=len(h2); kbar=N/W
T=float((ks*m).sum()/N); U=float(m.mean()); D=T-U
sd_w=float(m.std(ddof=1)); t_w=U/(sd_w/np.sqrt(W))
print(f"RECON n_all={len(trades)} vs4189_n=110 diff={len(trades)-110} n_2026H2={N} vs4194_53 diff={N-53} h2_entry_range={h2[0]['entry']}..{h2[-1]['entry']}")
print(f"H2_ALL n={N} weeks={W} pure_trade_mean%={p.mean()*100:+.3f} week_mean%={U*100:+.3f} week_sd%={sd_w*100:.3f} pure_week_t={t_w:+.3f} neg_weeks={int((m<0).sum())}/{W}")
print("REF4199 2026H2 pure_mean%=-1.520 n=53 weeks=20 week_mean%=-1.487 week_sd%=1.603 pure_week_t=-4.149 neg_weeks=16/20")
# 权重差与恒等式
cov_pop=float(((ks-kbar)*(m-U)).mean()); cov_s=float(np.cov(ks,m,ddof=1)[0,1])
r=float(np.corrcoef(ks,m)[0,1])
# Spearman: 秩相关(描述)
rk=pd.Series(ks).rank().values; rm=pd.Series(m).rank().values; rho=float(np.corrcoef(rk,rm)[0,1])
print(f"DIFF trade_mean_T%={T*100:+.4f} week_mean_U%={U*100:+.4f} D=T-U_pp={D*100:+.4f} D_rel_to_|U|%={D/abs(U)*100:+.2f} kbar={kbar:.4f} k_min={int(ks.min())} k_max={int(ks.max())} k_median={np.median(ks):.1f} k_sd_s={ks.std(ddof=1):.3f} k_sd_pop={ks.std(ddof=0):.3f}")
print(f"IDENTITY Cov_pop(k,m)_pp={cov_pop*100:+.4f} Cov_pop/kbar_pp={cov_pop/kbar*100:+.4f} resid_pp={(D-cov_pop/kbar)*100:+.2e} | Cov_s(ddof1)_pp={cov_s*100:+.4f} ((W-1)/W)*Cov_s/kbar_pp={((W-1)/W)*cov_s/kbar*100:+.4f} resid2_pp={(D-((W-1)/W)*cov_s/kbar)*100:+.2e}")
print(f"CORR pearson_r(k,m)={r:+.3f} spearman_rho={rho:+.3f} m_sd_s%={sd_w*100:.3f} m_sd_pop%={m.std(ddof=0)*100:.3f} check_r*sd_pop_k*sd_pop_m/kbar_pp={r*ks.std(ddof=0)*m.std(ddof=0)/kbar*100:+.4f}")
# 逐周表(时间序): 权重两口径 + 中心化归因 c_i
c=(ks-kbar)*(m-U)/(W*kbar)
print(f"ATTRIB sum_c_i_pp={c.sum()*100:+.4f} (=D) sum_pos_c_pp={c[c>0].sum()*100:+.4f} sum_neg_c_pp={c[c<0].sum()*100:+.4f} n_pos_c={int((c>0).sum())} n_neg_c={int((c<0).sum())}")
print("WEEK_TABLE week k m% trade_wt% week_wt% wt_ratio(k/kbar) per_trade_wt_weekeq% c_i_pp")
for i in range(W):
    print(f"WK {keys[i][0]}W{keys[i][1]:02d} k={int(ks[i])} m%={m[i]*100:+.3f} trade_wt%={ks[i]/N*100:.2f} week_wt%={100/W:.2f} ratio={ks[i]/kbar:.3f} per_trade_weekeq%={100/(W*ks[i]):.3f} c_pp={c[i]*100:+.4f}")
print("ATTRIB_SORTED_ASC "+" ".join(f"{keys[i][0]}W{keys[i][1]:02d}:k={int(ks[i])},m%={m[i]*100:+.3f},c_pp={c[i]*100:+.4f}" for i in np.argsort(c)))
print("ATTRIB_SORTED_DESC "+" ".join(f"{keys[i][0]}W{keys[i][1]:02d}:k={int(ks[i])},m%={m[i]*100:+.3f},c_pp={c[i]*100:+.4f}" for i in np.argsort(-c)))
# 按k值分组(自然分组, 非阈值扫描)
print("BY_K k weeks trades trade_wt_share% week_wt_share% weekeq_mean_m% tradeeq_mean_m% c_sum_pp")
for kv in sorted(set(ks.astype(int))):
    idx=ks==kv
    print(f"KVAL k={kv} weeks={int(idx.sum())} trades={int(ks[idx].sum())} trade_wt%={ks[idx].sum()/N*100:.2f} week_wt%={idx.sum()/W*100:.2f} weekeq_m%={m[idx].mean()*100:+.3f} tradeeq_m%={(ks[idx]*m[idx]).sum()/ks[idx].sum()*100:+.3f} c_pp={c[idx].sum()*100:+.4f}")
# 描述性三桶: k=1 / k=2-3 / k>=4(仅汇总展示, 非门非阈值扫描)
for lab,idx in [("k=1",ks==1),("k=2-3",(ks>=2)&(ks<=3)),("k>=4",ks>=4)]:
    print(f"BUCKET {lab} weeks={int(idx.sum())}/{W} trades={int(ks[idx].sum())}/{N} trade_wt%={ks[idx].sum()/N*100:.2f} week_wt%={idx.sum()/W*100:.2f} weekeq_m%={m[idx].mean()*100:+.3f} tradeeq_m%={(ks[idx]*m[idx]).sum()/ks[idx].sum()*100:+.3f} c_pp={c[idx].sum()*100:+.4f} neg_weeks={int((m[idx]<0).sum())}/{int(idx.sum())}")
# 大k周逐个贡献(k>=4的周, 按k降序)与单笔周极端
big=np.argsort(-ks)
print("BIGK "+" ".join(f"{keys[i][0]}W{keys[i][1]:02d}:k={int(ks[i])},m%={m[i]*100:+.3f},trade_wt%={ks[i]/N*100:.2f}->week_wt%={100/W:.2f},c_pp={c[i]*100:+.4f}" for i in big if ks[i]>=4))
single=[i for i in range(W) if ks[i]==1]
print(f"SINGLE k=1 weeks={len(single)} trades={len(single)} trade_wt%={len(single)/N*100:.2f} week_wt%={len(single)/W*100:.2f} weekeq_m%={m[single].mean()*100:+.3f} c_pp={c[single].sum()*100:+.4f} m_range%={m[single].min()*100:+.3f}..{m[single].max()*100:+.3f}")
# 每笔权重对照: 逐笔等权每笔1/N vs 周等权每笔1/(W*k_i)
print(f"PER_TRADE tradeeq_each%={100/N:.3f} weekeq_each_k1%={100/W:.3f}(x{kbar:.2f}) weekeq_each_k8%={100/(W*8):.3f}(x{kbar/8:.3f}) weekeq_each_k6%={100/(W*6):.3f}(x{kbar/6:.3f}) weekeq_each_k5%={100/(W*5):.3f}(x{kbar/5:.3f})")
print("NOTE 只描述: 未设门/未调参/未扫阈值/未跑五线与奇偶分半, 不报过线; 权重差为算术恒等式分解, 不识别机制、不对应已核实的资金占用")
print("formal_pass=0")

#!/usr/bin/env python3
"""4209 W4纯跳空2026H2逐笔分布分位描述: 分位/尾部笔数与周口径对照(只描述不设门不调参, formal_pass=0)。
口径全复用4204/4199/4194/4189: t涨停>=9.8%近似且t-1,t-2无涨停, rp60<=0.5, PIT非ST, C>=3, 主板;
 t+1开盘gap[-4%,-3%]买, t+2收盘卖(T+1可执行), 扣0.5%; pure=O[t+2]/C[t+1]-1毛段成本不分摊。
本项只取2026H2(入场日2026-07起)纯跳空逐笔p_i(n=53)与周均值m_i(入场日ISO年-周分组周内等权, W=20)两序列:
 分位p5/p10/p25/中位/p75/p90/p95(numpy quantile线性插值, method='linear'), 另报min/max/均值/sd(ddof=1)/IQR/极差;
 尾部笔数固定描述阈值<=-5%/<=-3%/<=-2%/<=-1%/<0/>=0/>=+1%/>=+2%/>=+3%(逐笔计笔、周口径计周), 非门非扫描。
只描述, 不设门/不调参/不扫阈值/不跑五线与奇偶分半, 试验计数=1。数据源仅本地 ~/workspace/data-3y 日线。"""
import pathlib, datetime
import numpy as np, pandas as pd
from collections import defaultdict
SRC=pathlib.Path.home()/"workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
df=pd.read_csv(SRC,usecols=["date","code","open","close","isST"],dtype={"code":str})
df["code"]=df["code"].str.zfill(6); days=sorted(df["date"].unique())
print(f"DATA rows={len(df)} days={len(days)} {days[0]}..{days[-1]} codes={df['code'].nunique()} src=data-3y csv.gz")
print("CENTER 同4204/4199/4194/4189 limit>=9.8% & t-1,t-2无涨停 & rp60<=0.5 & 非ST & C>=3 & gap[-4%,-3%] 买t+1开盘卖t+2收盘 cost=0.5% trial_count=1(只描述)")
print("PURE pure_gap=O[t+2]/C[t+1]-1 (毛段, 成本不分摊); WEEK 入场日ISO年-周分组, 周内等权平均m_i, k_i=周内笔数")
print("QUANTILE p5/p10/p25/中位/p75/p90/p95 numpy quantile线性插值(method=linear); 逐笔n=53与周均值W=20两序列同法对照")
print("TAIL 固定描述阈值 <=-5%/<=-3%/<=-2%/<=-1%/<0/>=0/>=+1%/>=+2%/>=+3% 逐笔计笔周口径计周, 非门非扫描")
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
W=len(keys); N=len(h2)
sd_w=float(m.std(ddof=1)); t_w=float(m.mean())/(sd_w/np.sqrt(W))
print(f"RECON n_all={len(trades)} vs4189_n=110 diff={len(trades)-110} n_2026H2={N} vs4194_53 diff={N-53} h2_entry_range={h2[0]['entry']}..{h2[-1]['entry']}")
print(f"H2_ALL n={N} weeks={W} pure_trade_mean%={p.mean()*100:+.3f} pure_median%={np.median(p)*100:+.3f} week_mean%={m.mean()*100:+.3f} week_sd%={sd_w*100:.3f} pure_week_t={t_w:+.3f} neg_weeks={int((m<0).sum())}/{W} neg_trades={int((p<0).sum())}/{N}")
print("REF4204/4199 2026H2 pure_mean%=-1.520 pure_median%=-1.480 n=53 weeks=20 week_mean%=-1.487 week_sd%=1.603 pure_week_t=-4.149 neg_weeks=16/20 neg_trades=39/53")
# 分位: 逐笔 vs 周均值, 同一线性插值法
qs=[0.05,0.10,0.25,0.50,0.75,0.90,0.95]; qlab=["p5","p10","p25","p50","p75","p90","p95"]
qp=np.quantile(p,qs,method="linear"); qm=np.quantile(m,qs,method="linear")
print("QUANTILE_TABLE q trade_pure% week_mean% diff_pp(trade-week)")
for lab,a,b in zip(qlab,qp,qm):
    print(f"Q {lab} trade%={a*100:+.3f} week%={b*100:+.3f} diff_pp={(a-b)*100:+.3f}")
for lab,a in [("TRADE",p),("WEEK",m)]:
    q=np.quantile(a,qs,method="linear")
    print(f"DIST {lab} n={len(a)} min%={a.min()*100:+.3f} p5%={q[0]*100:+.3f} p10%={q[1]*100:+.3f} p25%={q[2]*100:+.3f} median%={q[3]*100:+.3f} mean%={a.mean()*100:+.3f} p75%={q[4]*100:+.3f} p90%={q[5]*100:+.3f} p95%={q[6]*100:+.3f} max%={a.max()*100:+.3f} sd_s%={a.std(ddof=1)*100:.3f} IQR_pp={(q[4]-q[2])*100:.3f} range_pp={(a.max()-a.min())*100:.3f} p95-p5_pp={(q[6]-q[0])*100:.3f} p90-p10_pp={(q[5]-q[1])*100:.3f}")
# 均值相对分位位置: 均值以下占比(描述偏态方向)
print(f"MEAN_POS trade_mean_below_share%={(p<p.mean()).mean()*100:.1f} ({int((p<p.mean()).sum())}/{N}) week_mean_below_share%={(m<m.mean()).mean()*100:.1f} ({int((m<m.mean()).sum())}/{W}) trade_mean-median_pp={(p.mean()-np.median(p))*100:+.3f} week_mean-median_pp={(m.mean()-np.median(m))*100:+.3f}")
# 尾部笔数: 固定阈值, 逐笔/周对照 + 尾部合计贡献(逐笔pp合计与周pp合计)
print("TAIL_TABLE thr trade_count trade_share% trade_sum_pp week_count week_share% week_sum_pp")
for thr in [-0.05,-0.03,-0.02,-0.01]:
    tp=p[p<=thr]; tm=m[m<=thr]
    print(f"TAIL <={thr*100:+.0f}% trade={len(tp)}/{N} share%={len(tp)/N*100:.1f} sum_pp={tp.sum()*100:+.3f} | week={len(tm)}/{W} share%={len(tm)/W*100:.1f} sum_pp={tm.sum()*100:+.3f}")
for lab,cond_p,cond_m in [("<0%",p<0,m<0),(">=0%",p>=0,m>=0)]:
    tp,tmp=p[cond_p],m[cond_m]
    print(f"TAIL {lab} trade={len(tp)}/{N} share%={len(tp)/N*100:.1f} sum_pp={tp.sum()*100:+.3f} mean%={tp.mean()*100:+.3f} | week={len(tmp)}/{W} share%={len(tmp)/W*100:.1f} sum_pp={tmp.sum()*100:+.3f} mean%={tmp.mean()*100:+.3f}")
for thr in [0.01,0.02,0.03]:
    tp=p[p>=thr]; tm=m[m>=thr]
    print(f"TAIL >={thr*100:+.0f}% trade={len(tp)}/{N} share%={len(tp)/N*100:.1f} sum_pp={tp.sum()*100:+.3f} | week={len(tm)}/{W} share%={len(tm)/W*100:.1f} sum_pp={tm.sum()*100:+.3f}")
# 极端笔/周清单(描述): 最差5笔、最好5笔(入场日+代码+值+所在周k), 最差/最好周
order=np.argsort(p)
def wk_of(x):
    y,w=datetime.date.fromisoformat(x["entry"]).isocalendar()[:2]; return f"{y}W{w:02d}",len(byw[(y,w)])
print("WORST5_TRADES "+" ".join(f"{h2[i]['entry']}:{h2[i]['code']}:{p[i]*100:+.3f}%:{wk_of(h2[i])[0]}(k={wk_of(h2[i])[1]})" for i in order[:5]))
print("BEST5_TRADES "+" ".join(f"{h2[i]['entry']}:{h2[i]['code']}:{p[i]*100:+.3f}%:{wk_of(h2[i])[0]}(k={wk_of(h2[i])[1]})" for i in order[-5:][::-1]))
print("TRADES_SORTED_ASC% "+" ".join(f"{v*100:+.3f}" for v in np.sort(p)))
print("WEEKS_SORTED_ASC "+" ".join(f"{keys[i][0]}W{keys[i][1]:02d}:k={int(ks[i])},m%={m[i]*100:+.3f}" for i in np.argsort(m)))
# 分位插值位置说明: 线性插值名义序号 q*(n-1)
print(f"QPOS trade_n={N} idx="+" ".join(f"{lab}:{q*(N-1):.2f}" for lab,q in zip(qlab,qs))+f" | week_W={W} idx="+" ".join(f"{lab}:{q*(W-1):.2f}" for lab,q in zip(qlab,qs)))
print("NOTE 只描述: 未设门/未调参/未扫阈值/未跑五线与奇偶分半, 不报过线; 分位为样本描述(n=53/W=20小样本, 尾部分位由极少数笔决定), 不外推为分布参数")
print("formal_pass=0")

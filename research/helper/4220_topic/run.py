#!/usr/bin/env python3
"""4220 W4资金容量: 按成交额5%/10%参与率估算每笔可买市值, 给出1万/10万/100万本金冲击修正后终值。
口径复用4209/4204中心格: t涨停>=9.8%近似且t-1,t-2无涨停, rp60<=0.5, PIT非ST, C>=3, 主板;
 t+1开盘gap[-4%,-3%]买, t+2收盘卖(T+1可执行), 扣0.5%往返成本, band对账=110。
成交额: 主csv有amount列(4208所说缺amount指gap文件与2026-12-09起sina段留空); 入场日amount有限>0用之,
 缺失笔用volume*开盘价代理并标注(代理口径未核实)。注意amount为入场日全天成交额, 非09:25竞价成交额
 (本地无竞价量, 未核实), 故容量为乐观上界。
方法预先写死(只测算不调参不挑参数, 试验计数=1):
 每笔可买上限=入场日成交额*参与率(5%/10%); 本金1万/10万/100万单票全仓, 参与率按初始本金固定计
 (不随权益复利放大); 超限笔=本金>上限; 可执行仓位比例=min(1,上限/本金)。
 冲击模型(假设未核实): 参与率p=本金/成交额<=参与率上限时额外滑点0; 超出时整单线性滑点
 s=alpha*(p-上限), alpha=0.10(即超1pp参与率付10bp滑点), 仅买入侧, 卖出侧未建模。
 终值=110笔按入场序单票顺序复利prod(1+net-s)(重叠笔顺序记账, 非组合模拟, 未核实为真实资金曲线);
 硬上限版终值=prod(1+f*net), f为可执行比例, 未执行部分现金0收益。formal_pass=0。"""
import pathlib
import numpy as np, pandas as pd
from collections import defaultdict
SRC=pathlib.Path.home()/"workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
df=pd.read_csv(SRC,usecols=["date","code","open","close","isST","volume","amount"],dtype={"code":str})
df["code"]=df["code"].str.zfill(6); days=sorted(df["date"].unique())
print(f"DATA rows={len(df)} days={len(days)} {days[0]}..{days[-1]} codes={df['code'].nunique()} cols_has_amount={'amount' in df.columns} cols_has_volume={'volume' in df.columns} src=data-3y csv.gz")
print("CENTER 同4209/4204 limit>=9.8% & t-1,t-2无涨停 & rp60<=0.5 & 非ST & C>=3 & gap[-4%,-3%] 买t+1开盘卖t+2收盘 cost=0.5% trial_count=1")
print("AMOUNT 入场日全天amount优先; 缺失用volume*开盘价代理(标注); 全天额非09:25竞价额, 容量为乐观上界, 竞价量未核实")
print("MODEL 上限=成交额*参与率(5%/10%); 本金1万/10万/100万单票全仓, 参与率按初始本金固定; 冲击s=0.10*max(0,p-上限)整单线性滑点仅买入侧(alpha为假设未核实); 终值=110笔入场序顺序复利prod(1+net-s), 硬上限版prod(1+f*net)")
def piv(c): return df.pivot(index="date",columns="code",values=c).reindex(days)
C,O,ISST,V,A=piv("close"),piv("open"),piv("isST"),piv("volume"),piv("amount"); codes=list(C.columns)
ret=C/C.shift(1)-1; limit=(ret>=0.098).fillna(False)
lo60=C.rolling(60,min_periods=60).min(); hi60=C.rolling(60,min_periods=60).max()
rp60=(C-lo60)/(hi60-lo60).replace(0,np.nan); Cv,Ov,Vv,Av=C.values,O.values,V.values,A.values
trades=[]; funnel=defaultdict(int)
for ti in range(2,len(days)-2):
    lim=limit.iloc[ti].values & ~limit.iloc[ti-1].values & ~limit.iloc[ti-2].values
    funnel["limit_first"]+=int(lim.sum())
    ok=lim & (ISST.iloc[ti].values==0) & (Cv[ti]>=3); funnel["nonST_price3"]+=int(ok.sum())
    rp=rp60.iloc[ti].values; ok2=ok & np.isfinite(rp) & (rp<=0.5); funnel["rp60_le_0.5"]+=int(ok2.sum())
    gap=Ov[ti+1]/Cv[ti]-1; ok3=ok2 & np.isfinite(gap); funnel["gap_finite_cand"]+=int(ok3.sum())
    band=ok3 & (gap>=-0.04) & (gap<=-0.03); funnel["band"]+=int(band.sum())
    for j in np.where(band)[0]:
        if not all(np.isfinite(x) and x>0 for x in (Ov[ti+1,j],Cv[ti+2,j])): continue
        amt_raw,vol,op=float(Av[ti+1,j]),float(Vv[ti+1,j]),float(Ov[ti+1,j])
        if np.isfinite(amt_raw) and amt_raw>0:
            amt,src_amt=amt_raw,"amount"
        elif np.isfinite(vol) and vol>0:
            amt,src_amt=vol*op,"proxy_volume_x_open"
        else:
            amt,src_amt=np.nan,"missing"
        trades.append(dict(entry=days[ti+1],exit=days[ti+2],code=codes[j],
            net=float(Cv[ti+2,j]/Ov[ti+1,j]-1-0.005),amt=amt,src_amt=src_amt))
trades.sort(key=lambda x:(x["entry"],x["code"]))
print(f"FUNNEL limit_first={funnel['limit_first']} nonST_price3={funnel['nonST_price3']} rp60_le_0.5={funnel['rp60_le_0.5']} gap_finite_cand={funnel['gap_finite_cand']} band={funnel['band']} trades={len(trades)} vs4209_band110 diff={len(trades)-110}")
net=np.array([x["net"] for x in trades]); amt=np.array([x["amt"] for x in trades])
n_amt=sum(x["src_amt"]=="amount" for x in trades); n_proxy=sum(x["src_amt"]=="proxy_volume_x_open" for x in trades)
n_miss=sum(x["src_amt"]=="missing" for x in trades)
print(f"AMT_SRC amount={n_amt} proxy_volume_x_open={n_proxy} missing={n_miss} entry_range={trades[0]['entry']}..{trades[-1]['entry']}")
for x in trades:
    if x["src_amt"]!="amount":
        print(f"AMT_PROXY entry={x['entry']} code={x['code']} amt_proxy_wan={x['amt']/1e4:.1f} src={x['src_amt']}")
qs=[0,0.05,0.10,0.25,0.50,0.75,0.90,1.0]; qlab=["min","p5","p10","p25","median","p75","p90","max"]
qa=np.quantile(amt,qs,method="linear")
print("AMT_DIST_WAN "+" ".join(f"{l}={v/1e4:.1f}" for l,v in zip(qlab,qa)))
for part in [0.05,0.10]:
    cap=amt*part; qc=np.quantile(cap,qs,method="linear")
    print(f"CAP part={part*100:.0f}% cap_wan "+" ".join(f"{l}={v/1e4:.1f}" for l,v in zip(qlab,qc)))
term_uncorr=float(np.prod(1+net))
print(f"TERM_UNCORR sequential_prod={term_uncorr:.6f} net_mean%={net.mean()*100:+.3f} net_median%={np.median(net)*100:+.3f} n={len(net)}")
ALPHA=0.10
for capital in [1e4,1e5,1e6]:
    p=capital/amt
    for part in [0.05,0.10]:
        cap=amt*part; over=capital>cap; f=np.minimum(1.0,cap/capital)
        s=ALPHA*np.maximum(0.0,p-part)
        term_imp=float(np.prod(1+net-s)); term_hard=float(np.prod(1+f*net))
        print(f"RESULT capital_wan={capital/1e4:.0f} part_cap={part*100:.0f}% over={int(over.sum())}/{len(net)} over_share%={over.mean()*100:.1f} "
              f"exec_frac_mean={f.mean():.6f} exec_frac_min={f.min():.6f} part_median%={np.median(p)*100:.4f} part_p90%={np.quantile(p,0.9)*100:.4f} part_max%={p.max()*100:.4f} "
              f"slip_mean_bp={s.mean()*1e4:.3f} slip_max_bp={s.max()*1e4:.3f} term_impact={term_imp:.6f} term_hardcap={term_hard:.6f} term_uncorr={term_uncorr:.6f} diff_impact={term_imp-term_uncorr:+.6f}")
# 首笔触限本金: min上限即本金超过它开始有超限笔(纯算术)
for part in [0.05,0.10]:
    print(f"BREACH part={part*100:.0f}% first_breach_capital_wan={np.min(amt*part)/1e4:.1f} median_cap_wan={np.median(amt*part)/1e4:.1f}")
# 竞价份额算术(非数据): 若竞价额=全天额*x, 竞价参与率=p/x; 100万竞价参与率超5% iff x<p/0.05
p1m=1e6/amt
print(f"AUCTION_ARITH capital_wan=100 part_cap=5% breakeven_auction_share_of_day% median={np.median(p1m)/0.05*100:.2f} p90={np.quantile(p1m,0.9)/0.05*100:.2f} max={p1m.max()/0.05*100:.2f} (纯算术, 竞价份额本地无数据未核实)")
# 最小成交额5笔(容量最紧)
order=np.argsort(amt)
print("SMALLEST5 "+" ".join(f"{trades[i]['entry']}:{trades[i]['code']}:amt_wan={amt[i]/1e4:.1f}:cap5_wan={amt[i]*0.05/1e4:.1f}:src={trades[i]['src_amt']}" for i in order[:5]))
# 同日多笔重叠说明(顺序复利记账局限)
from collections import Counter
cnt=Counter(x["entry"] for x in trades)
print(f"OVERLAP entry_days={len(cnt)} max_same_day={max(cnt.values())} days_multi={sum(v>1 for v in cnt.values())}")
print("NOTE 全天amount口径下容量上界; 09:25竞价成交额/真实滑点/卖出侧冲击/alpha均未核实; 顺序复利非组合模拟; 不调参不挑参数不报过线")
print("formal_pass=0")

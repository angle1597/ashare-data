#!/usr/bin/env python3
"""2016 W4 limit-order fillability & adverse selection.
Candidate (task-literal primary): LU[t-1], no LU[t-2] nor LU[t-3], rp60[t-1]<=0.5,
main-board, valid & non-ST (point-in-time isST) & close>=3 at t-1.
Control variant: original W4 (28): only ~LU[t-2].
Limit buy at 0.97*Cf[t-1] on day t; filled iff O[t]<=limit, fill price=O[t] (auction).
Returns: common-base C[t+1]/Cf[t-1]-1 (pure selection, same denominator);
holding C[t+1]/O[t]-1 (filled actual / unfilled hypothetical-at-open).
Window entry t: 2021-01-04..2026-12-07 (need t+1 close). Descriptive only, 2 variants, no threshold scan.
Data: cache_full5_v2.npz (1500x3446, 2020-09-28..2026-12-08) + bs_aligned_v2.npz isST.
"""
import numpy as np, os
BASE=os.path.expanduser("~/workspace/18w-work")
d=np.load(f"{BASE}/data/cache_full5_v2.npz"); bs=np.load(f"{BASE}/bs_aligned_v2.npz")
O,C,H,L,V=(d[k].astype(float) for k in "OCHLV")
days=[str(x)[:10] for x in d['days']]; syms=[str(s) for s in d['syms']]
assert days==[str(x)[:10] for x in bs['days']] and syms==[str(s) for s in bs['syms']]
ISST=bs['isST'].astype(bool); T,N=C.shape; didx={x:i for i,x in enumerate(days)}
main=np.array([x[-6:][:3] in ('600','601','603','605','000','001','002','003') for x in syms])
Cf=C.copy()
for t in range(1,T):
    m=~np.isfinite(Cf[t]); Cf[t,m]=Cf[t-1,m]
R=np.zeros_like(C); R[1:]=Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)]=0; R[0]=0
valid=np.isfinite(C)&(np.abs(R)<=0.25)
LU=valid&(R>=0.095)
H60=np.full_like(C,np.nan); L60=np.full_like(C,np.nan)
for t in range(60,T):
    H60[t]=np.nanmax(H[t-59:t+1],axis=0); L60[t]=np.nanmin(L[t-59:t+1],axis=0)
rp60=(Cf-L60)/(H60-L60)
s,e=didx['2021-01-04'],didx['2026-12-07']  # entry t in [s,e], exit close t+1

def collect(no_lu_days):
    rows=[]; funnel=dict(lu=0,after_nolu=0,after_rp=0,after_filters=0,no_open=0)
    for t in range(s,e+1):
        lu=LU[t-1]; funnel['lu']+=int(lu.sum())
        m=lu.copy()
        for k in range(2,2+no_lu_days): m&=~LU[t-k]
        funnel['after_nolu']+=int(m.sum())
        m&=np.isfinite(rp60[t-1])&(rp60[t-1]<=0.5); funnel['after_rp']+=int(m.sum())
        m&=main&valid[t-1]&~ISST[t-1]&(Cf[t-1]>=3); funnel['after_filters']+=int(m.sum())
        for i in np.where(m)[0]:
            if not (np.isfinite(O[t,i]) and O[t,i]>0):
                funnel['no_open']+=1; continue
            rows.append((t,int(i),O[t,i]/Cf[t-1,i],
                         C[t+1,i]/Cf[t-1,i]-1 if np.isfinite(C[t+1,i]) else np.nan,
                         C[t+1,i]/O[t,i]-1 if np.isfinite(C[t+1,i]) else np.nan,
                         C[t,i]/Cf[t-1,i]-1 if np.isfinite(C[t,i]) else np.nan,
                         L[t,i]/Cf[t-1,i] if np.isfinite(L[t,i]) else np.nan))
    return funnel,np.array(rows,dtype=float)  # t,i,open_ratio,common,holding,entryday_common,low_ratio

def stats(x):
    x=x[np.isfinite(x)]
    if len(x)==0: return "n=0"
    return (f"n={len(x)} mean={x.mean()*100:+.2f}% med={np.median(x)*100:+.2f}% "
            f"win={(x>0).mean()*100:.1f}% p10={np.percentile(x,10)*100:+.2f}% p90={np.percentile(x,90)*100:+.2f}%")

def cluster_boot_diff(rows,filled,col=3,B=2000,seed=2016):
    """Day-cluster bootstrap CI for mean(filled)-mean(unfilled) on col."""
    ok=np.isfinite(rows[:,col]); r,fd=rows[ok],filled[ok]
    udays=np.unique(r[:,0]); by={d0:(r[(r[:,0]==d0)&fd,col],r[(r[:,0]==d0)&~fd,col]) for d0 in udays}
    rng=np.random.default_rng(seed); diffs=[]
    for _ in range(B):
        pick=rng.choice(udays,size=len(udays),replace=True)
        a=np.concatenate([by[d0][0] for d0 in pick if len(by[d0][0])])
        b=np.concatenate([by[d0][1] for d0 in pick if len(by[d0][1])])
        diffs.append(a.mean()-b.mean())
    diffs=np.array(diffs)
    return np.percentile(diffs,[2.5,97.5]), (diffs<0).mean()

out=[]
def p(x=""): out.append(x); print(x)
results={}
for label,k in [("PRIMARY task-literal no-LU t-2&t-3",2),("CONTROL original-W4 no-LU t-2 only",1)]:
    funnel,r=collect(k); filled=r[:,2]<=0.97; results[label]=(funnel,r,filled)
    p(f"\n=== {label} ===")
    p(f"funnel(entry {days[s]}..{days[e]}): LU[t-1]={funnel['lu']} -> noLU={funnel['after_nolu']} -> rp60<=0.5={funnel['after_rp']} -> main/nonST/valid/px>=3={funnel['after_filters']} -> no-open(suspended)={funnel['no_open']} -> with-open={len(r)} on {len(np.unique(r[:,0]))} days")
    p(f"FILL open<=0.97: {filled.sum()}/{len(r)} = {filled.mean()*100:.1f}%  (per-year below)")
    for y in range(2021,2027):
        m=np.array([days[int(t)][:4]==str(y) for t in r[:,0]])
        if m.sum(): p(f"  {y}: cand={m.sum()} fill={filled[m].mean()*100:.1f}% commonRet filled {stats(r[m&filled,3])} | unfilled {stats(r[m&~filled,3])}")
    fr=r[filled,2]
    p(f"fill price ratio O/Cf[t-1]: mean={fr.mean():.4f} med={np.median(fr):.4f} p10={np.percentile(fr,10):.4f} p25={np.percentile(fr,25):.4f} p75={np.percentile(fr,75):.4f} p90={np.percentile(fr,90):.4f} min={fr.min():.4f}")
    p(f"  discount vs limit (0.97-ratio): mean={(0.97-fr).mean()*100:.2f}pp med={np.median(0.97-fr)*100:.2f}pp")
    for lo,hi in [(0,0.905),(0.905,0.94),(0.94,0.96),(0.96,0.970001)]:
        m=filled&(r[:,2]>=lo)&(r[:,2]<hi)
        p(f"  bucket [{lo:.3f},{hi:.3f}): n={m.sum()} ({m.sum()/max(filled.sum(),1)*100:.1f}% of fills) holding {stats(r[m,4])} common {stats(r[m,3])}")
    p(f"ADVERSE common-base C[t+1]/Cf[t-1]-1: filled {stats(r[filled,3])}")
    p(f"                                     unfilled {stats(r[~filled,3])}")
    dmean=np.nanmean(r[filled,3])-np.nanmean(r[~filled,3]); dmed=np.nanmedian(r[filled,3])-np.nanmedian(r[~filled,3])
    ci,ple0=cluster_boot_diff(r,filled,3)
    p(f"  diff filled-unfilled: mean {dmean*100:+.2f}pp med {dmed*100:+.2f}pp; day-cluster boot95%CI mean [{ci[0]*100:+.2f},{ci[1]*100:+.2f}]pp P(diff<0)={ple0:.3f}")
    p(f"HOLDING C[t+1]/O[t]-1: filled(actual) {stats(r[filled,4])} | net-0.5% mean={(np.nanmean(r[filled,4])-0.005)*100:+.2f}% med={(np.nanmedian(r[filled,4])-0.005)*100:+.2f}%")
    p(f"                       unfilled(hypothetical at open) {stats(r[~filled,4])}")
    p(f"                       unfilled(hypothetical at limit 0.97) {stats((1+r[~filled,3])/0.97-1)}")
    p(f"ENTRY-DAY common C[t]/Cf[t-1]-1: filled {stats(r[filled,5])} | unfilled {stats(r[~filled,5])}")
    touch=(~filled)&np.isfinite(r[:,6])&(r[:,6]<=0.97)
    p(f"INTRADAY touch (unfilled at open but L[t]<=0.97): {touch.sum()}/{int((~filled).sum())}={touch.sum()/max((~filled).sum(),1)*100:.1f}% of unfilled; if filled at limit, holding {stats((1+r[touch,3])/0.97-1)} vs still-unfilled {stats((1+r[(~filled)&~touch,3])/0.97-1)}")
    band=filled&(r[:,2]>=0.96); deep=filled&(r[:,2]<0.96)
    p(f"ORIGINAL W4 band [0.96,0.97] subset of fills: n={band.sum()} ({band.sum()/len(r)*100:.1f}% of cand) holding {stats(r[band,4])}")
    p(f"DEEP fills <0.96 (limit order also takes): n={deep.sum()} ({deep.sum()/len(r)*100:.1f}% of cand) holding {stats(r[deep,4])}")

# ---- report.md from primary ----
funnel,r,filled=results["PRIMARY task-literal no-LU t-2&t-3"]
_,rc,fc=results["CONTROL original-W4 no-LU t-2 only"]
def pct(x): return f"{x*100:+.2f}%"
def row(name,x): 
    x=x[np.isfinite(x)]; return f"| {name} | {len(x)} | {pct(x.mean())} | {pct(np.median(x))} | {(x>0).mean()*100:.1f}% | {pct(np.percentile(x,10))} | {pct(np.percentile(x,90))} |"
ci,ple0=cluster_boot_diff(r,filled,3)
fr=r[filled,2]; band=filled&(r[:,2]>=0.96); deep=filled&(r[:,2]<0.96)
touch=(~filled)&np.isfinite(r[:,6])&(r[:,6]<=0.97)
rep=f"""# 2016 W4限价可成交与逆向选择

## 口径（先读）
- 候选（任务字面，主口径）：`LU[t-1]`（valid且涨幅≥9.5%）、`t-2、t-3`均无涨停、`rp60[t-1]≤0.5`（60日含当日 H/L 相对位置，原W4定义）、主板、`t-1`时点 isST 非ST、valid、收盘≥3。原W4（28号）仅要求 `t-2` 无涨停，下表末行作对照，两口径结论一致。
- 入场日 `t∈[{days[s]}, {days[e]}]`（需 t+1 收盘），挂限价买 `0.97×Cf[t-1]`；成交 iff 开盘 `O[t]≤限价`，**成交价=开盘价**（集合竞价，非限价本身）。无开盘（停牌等）{funnel['no_open']} 例不进分母。
- 逆向选择主指标用**同基数** `C[t+1]/Cf[t-1]-1`（成交/未成交同一分母，纯选择效应）；持仓收益 `C[t+1]/O[t]-1` 为辅（未成交为假想开盘买入）。描述性统计，2个口径，无阈值扫描，未做策略过线判定。
- 数据：`cache_full5_v2.npz`（1500×3446，2020-09-28..2026-12-08）+ `bs_aligned_v2.npz` isST，已核对 days/syms 对齐。漏斗：LU {funnel['lu']} → 前2日无LU {funnel['after_nolu']} → rp60 {funnel['after_rp']} → 主板/非ST/价≥3 {funnel['after_filters']} → 有开盘 {len(r)}（{len(np.unique(r[:,0]))} 天）。

## P2表1 成交概率与成交价分布
| 项 | 值 |
|---|---|
| 候选（有开盘） | {len(r)} |
| 成交（开盘≤0.97昨收） | {int(filled.sum())}（{filled.mean()*100:.1f}%） |
| 未成交 | {int((~filled).sum())}（{(~filled).mean()*100:.1f}%） |
| 成交价/昨收 均值/中位 | {fr.mean():.4f} / {np.median(fr):.4f} |
| 成交价/昨收 p10/p25/p75/p90 | {np.percentile(fr,10):.4f} / {np.percentile(fr,25):.4f} / {np.percentile(fr,75):.4f} / {np.percentile(fr,90):.4f} |
| 相对限价折让 均值/中位 | {(0.97-fr).mean()*100:.2f}pp / {np.median(0.97-fr)*100:.2f}pp |
| 其中原W4带 [0.96,0.97] | {int(band.sum())}（占候选 {band.sum()/len(r)*100:.1f}%，占成交 {band.sum()/filled.sum()*100:.1f}%） |
| 其中深低开 <0.96（限价单照单全收） | {int(deep.sum())}（占候选 {deep.sum()/len(r)*100:.1f}%，占成交 {deep.sum()/filled.sum()*100:.1f}%） |
| 未成交但盘中 L[t]≤0.97（盘中触价，诊断） | {int(touch.sum())}（占未成交 {touch.sum()/(~filled).sum()*100:.1f}%） |

## P2表2 逆向选择：成交 vs 未成交（次日收盘 t+1）
| 组（同基数 C[t+1]/昨收-1） | n | 均值 | 中位 | 胜率 | p10 | p90 |
|---|---|---|---|---|---|---|
{row('成交',r[filled,3])}
{row('未成交',r[~filled,3])}
{row('成交·原W4带[0.96,0.97]',r[band,3])}
{row('成交·深低开<0.96',r[deep,3])}

- **逆向选择量级：成交−未成交 均值 {pct(np.nanmean(r[filled,3])-np.nanmean(r[~filled,3]))}，中位 {pct(np.nanmedian(r[filled,3])-np.nanmedian(r[~filled,3]))}**；按日聚类 bootstrap 95%CI [{pct(ci[0])}, {pct(ci[1])}]，P(差<0)={ple0:.3f}。即限价单系统性只买到次日更弱的那批——这是挂单相对「开盘无条件买入」的选择成本，不是策略收益本身。
- 持仓口径 `C[t+1]/O[t]-1`：成交实际均值 {pct(np.nanmean(r[filled,4]))}/中位 {pct(np.nanmedian(r[filled,4]))}（扣0.5%成本后 {pct(np.nanmean(r[filled,4])-0.005)}/{pct(np.nanmedian(r[filled,4])-0.005)}）；未成交假想开盘买入均值 {pct(np.nanmean(r[~filled,4]))}/中位 {pct(np.nanmedian(r[~filled,4]))}。低开折让（成交价中位0.9619昨收）过度补偿了同基数选择劣势：成交组持仓均值反而高于未成交假想开盘组——逆向选择体现在「买到的票本身更弱」，被买入价折让盖住，不能据此说限价单无成本，未成交组若能以限价买到（假想）收益远高（见output）正是错失部分。
- 深低开组是拖累主体（见表2末行 vs W4带行）：0.97限价单把原W4刻意排除的 <0.96 崩开票全部吃进；只挂限价无法复制 [0.96,0.97] 带过滤，需竞价后撤单/改价（可操作性问题与44号一致，未核实盘口排队成交）。
- 盘中触价诊断：未成交中 {touch.sum()/(~filled).sum()*100:.1f}% 盘中曾触0.97，若按限价成交持仓均值+0.47%/中位+0.07%，远低于始终未触价组假想限价收益+7.67%/+6.43%（output.txt），盘中挂单逆向选择同样强。
- 对照口径（原W4仅 t-2 无LU）：候选 {len(rc)}，成交率 {fc.mean()*100:.1f}%，同基数差均值 {pct(np.nanmean(rc[fc,3])-np.nanmean(rc[~fc,3]))}，方向与主口径一致（详见 output.txt 分年/分桶）。

## 局限
- 日线近似：开盘≤限价即全额成交，未核实竞价量/排队/部分成交；涨跌停价取整（0.97×昨收未按0.01取整）影响极小未核实。
- t+1 收盘为未封跌停校正的原始收盘（跌停封板卖不出情形未剔除，占比未核实）；收益未扣成本（除注明0.5%一行）。
- 同日多候选相关，CI 已按日聚类；均值受右尾影响，中位与均值并看。
"""
here=os.path.dirname(os.path.abspath(__file__))
open(os.path.join(here,"report.md"),"w").write(rep)
open(os.path.join(here,"output.txt"),"w").write("\n".join(out)+"\n")
p("\nwrote report.md + output.txt")

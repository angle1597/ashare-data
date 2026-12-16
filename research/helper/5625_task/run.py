#!/usr/bin/env python3
"""5625 62入场滑点实测设计: 历史代理分布(信号收盘->次日开盘->入场收盘)+09:32采集协议样本量.
只设计不下单. 样本=5017 seed0台账916笔; 价格=v2面板. formal_pass=0."""
import csv, math, datetime, pathlib
import numpy as np

HOME = pathlib.Path.home()
LEDGER = HOME/"workspace/goals/goal-4/hidden_files/helper-1147/5017_62_ledger_export/ledger_62_seed0.csv"
d = np.load(HOME/"workspace/18w-work/data/cache_full5_v2.npz", allow_pickle=False)
O, C, H, L = (d[k].astype(float) for k in "OCHL")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
di = {x:i for i,x in enumerate(days)}; si = {s:i for i,s in enumerate(syms)}
print(f"PANEL {len(days)}x{len(syms)} {days[0]}..{days[-1]} ledger={LEDGER.name}")

rows = list(csv.DictReader(open(LEDGER)))
print(f"LEDGER rows={len(rows)} closed={sum(r['status']=='closed' for r in rows)}")
recs, miss = [], 0
for r in rows:
    en, i = di[r["entry_date"]], si[r["code"]]
    sig = en-1
    cs, oe, ce = C[sig,i], O[en,i], C[en,i]
    if not all(np.isfinite([cs,oe,ce])) or min(cs,oe,ce) <= 0:
        miss += 1; continue
    recs.append(dict(code=r["code"], en=r["entry_date"], yr=int(r["entry_date"][:4]),
        gap=oe/cs-1, intra=ce/oe-1, tot=ce/cs-1,
        pos_close=(ce-L[en,i])/(H[en,i]-L[en,i]) if H[en,i]>L[en,i] else np.nan,
        rng=(H[en,i]-L[en,i])/oe, amt_proxy=np.nan))
print(f"PROXY n={len(recs)} miss={miss} entry {recs[0]['en']}..{max(r['en'] for r in recs)} "
      f"weeks={len({datetime.date.fromisoformat(r['en']).isocalendar()[:2] for r in recs})} "
      f"entry_days={len({r['en'] for r in recs})} codes={len({r['code'] for r in recs})}")
assert len(recs)+miss == len(rows)

def q(x):
    x = np.array([v for v in x if np.isfinite(v)])
    p = np.percentile(x, [10,25,50,75,90])
    return (f"n={len(x)} mean={x.mean():+.4f} sd={x.std(ddof=1):.4f} "
            f"p10={p[0]:+.4f} p25={p[1]:+.4f} med={p[2]:+.4f} p75={p[3]:+.4f} p90={p[4]:+.4f} "
            f"share>0={(x>0).mean():.4f} share>0.0015={(x>0.0015).mean():.4f} "
            f"share>0.005={(x>0.005).mean():.4f} share<-0.005={(x<-0.005).mean():.4f}")
for k,lab in [("gap","GAP sigClose->entryOpen"),("intra","INTRA entryOpen->entryClose"),
              ("tot","TOTAL sigClose->entryClose"),("rng","RANGE entryDay (H-L)/O"),
              ("pos_close","POS entryClose in day range")]:
    print(lab, q([r[k] for r in recs]))

# 入场价相对信号收盘的"已付漂移"即tot; 若09:32成交, 相对开盘的未知段以intra为全日上界代理
for lab, sel in [("2021-23", lambda r: r["yr"]<=2023), ("2024-26", lambda r: r["yr"]>=2024)]:
    sub=[r for r in recs if sel(r)]
    print(f"SEG {lab} gap", q([r['gap'] for r in sub]))
    print(f"SEG {lab} intra", q([r['intra'] for r in sub]))
    print(f"SEG {lab} tot", q([r['tot'] for r in sub]))
for y in range(2021,2027):
    sub=[r for r in recs if r["yr"]==y]
    if sub:
        g=np.array([r['gap'] for r in sub]); it=np.array([r['intra'] for r in sub]); tt=np.array([r['tot'] for r in sub])
        print(f"YEAR {y} n={len(sub)} gap_med={np.median(g):+.4f} gap_mean={g.mean():+.4f} "
              f"intra_med={np.median(it):+.4f} intra_mean={it.mean():+.4f} tot_med={np.median(tt):+.4f} tot_mean={tt.mean():+.4f}")

# 对照: 同入场日全主板(有限O/Csig/Cen)等权gap/intra, 逐笔配对差, 按周聚合t
# 预计算每日全市场均值
mkt_gap = np.full(len(days), np.nan); mkt_intra = np.full(len(days), np.nan)
for t in range(1, len(days)):
    cs, oe, ce = C[t-1], O[t], C[t]
    ok = np.isfinite(cs)&np.isfinite(oe)&np.isfinite(ce)&(cs>0)&(oe>0)
    if ok.sum()>300:
        mkt_gap[t]=np.mean(oe[ok]/cs[ok]-1); mkt_intra[t]=np.mean(ce[ok]/oe[ok]-1)
for k, mkt in [("gap",mkt_gap),("intra",mkt_intra)]:
    diffs=[]; wk={}
    for r in recs:
        dv = r[k]-mkt[di[r["en"]]]; diffs.append(dv)
        w = datetime.date.fromisoformat(r["en"]).isocalendar()[:2]
        wk.setdefault(w,[]).append(dv)
    diffs=np.array(diffs); wmean=np.array([np.mean(v) for v in wk.values()])
    t_w = wmean.mean()/(wmean.std(ddof=1)/math.sqrt(len(wmean)))
    print(f"CTRL {k} pick_minus_mktEW mean={diffs.mean():+.4f} med={np.median(diffs):+.4f} "
          f"weekly_n={len(wmean)} weekly_mean={wmean.mean():+.4f} weekly_t={t_w:+.4f}")
# 按周等权: gap/intra周均值t(对0)
for k in ("gap","intra","tot"):
    wk={}
    for r in recs:
        wk.setdefault(datetime.date.fromisoformat(r["en"]).isocalendar()[:2],[]).append(r[k])
    wmean=np.array([np.mean(v) for v in wk.values()])
    print(f"WEEKLY {k} n={len(wmean)} mean={wmean.mean():+.4f} t_vs0={wmean.mean()/(wmean.std(ddof=1)/math.sqrt(len(wmean))):+.4f}")

# 样本量设计: 检出单边滑点均值delta=0.15%(kill线), sd取intra(09:32段未知,全日为保守上界)与gap
for k in ("gap","intra","tot"):
    sd=float(np.std([r[k] for r in recs],ddof=1))
    for delta in (0.0015, 0.003):
        # 单侧alpha=0.05, power=0.80: n=((1.645+0.842)*sd/delta)^2 ; 双侧alpha=0.05: 1.960
        n1=((1.645+0.842)*sd/delta)**2; n2=((1.960+0.842)*sd/delta)**2
        print(f"POWER {k} sd={sd:.4f} delta={delta:.4f} n_onesided80={math.ceil(n1)} n_twosided80={math.ceil(n2)}")
    # n=30腿时可检出delta(单侧80%)与均值CI半宽
    print(f"POWER {k} n=30 detectable_delta_onesided80={2.487*sd/math.sqrt(30):.4f} "
          f"mean_CI95_halfwidth={1.960*sd/math.sqrt(30):.4f} n=60_halfwidth={1.960*sd/math.sqrt(60):.4f} "
          f"n=100_halfwidth={1.960*sd/math.sqrt(100):.4f}")
# 中位判读: 符号检验功效粗算 n=30, 真P(slip>0.15%)=p 时中位>线概率=P(Bin(30,p)>=16)
from math import comb
for p in (0.5,0.6,0.7):
    pr=sum(comb(30,j)*p**j*(1-p)**(30-j) for j in range(16,31))
    print(f"MEDIAN_SIGN n=30 true_share_above_kill={p} P(sample_median>kill)={pr:.4f}")
# 执行滑点情景(假设sd,未核实): fill vs 同刻基准, sd远小于漂移时所需n
for sd in (0.001,0.002,0.003,0.005):
    n1=math.ceil(((1.645+0.842)*sd/0.0015)**2)
    print(f"EXEC_SCENARIO sd_assumed={sd:.4f} delta=0.0015 n_onesided80={n1} "
          f"n30_detectable={2.487*sd/math.sqrt(30):.4f} n30_CI95_half={1.960*sd/math.sqrt(30):.4f}")
print("CITED 5017 cost0.25/0.5/1 med=3.5975/2.7307/1.5725 p10=2.1614 p90=3.7849 dd_med=-0.2797 seg=1.5217/1.7074 (沿用未重跑)")
print("CITED 5604 open_bridge=2.6066 slip+0.5/1/2pct term=1.4851/0.8501/0.2802 sealed_open=10/6258 (沿用未重跑)")
print("formal_pass=0")

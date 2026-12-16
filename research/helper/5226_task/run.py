#!/usr/bin/env python3
"""5226 548/632净对净同窗对照敏感性(续5222). 只审计, formal_pass=0.
同窗2021-01-04~2026-11-30(5222已核:548报告+预注册+脚本,632仅脚本).
等权口径照5222/5217: 主板前缀600/601/603/605/000/001/002/003,含退市,
当日traded(C有限且V>0),|单日|>25%粗复权异常置0且剔除当日成分,
每日等权再平衡;净值=漂移换手成本模型 prod(1-c*driftTO_t), c=0.25/0.5/1%.
篮子: exec原脚本(截到out=dict之前,不跑其evaluate/写文件段)重建build(5)+
basket(seed 0-29),断言0.5%中位与记录值一致(548 1.9259/632 1.5274)、
1%中位与记录诊断一致(1.6865/1.3511);0.25%为同公式审计补算.
暴露分解: 篮子顺序不重叠持5日(en..ex),闲置现金不计息,整手f<1;
等权全仓1431日100%暴露. 等权log终值按篮子持仓日/闲置日拆分
(各种子中位),乘积须还原等权毛终值. 时点差:篮子en开盘买ex收盘卖,
等权为逐日收盘对收盘(含en日全日),比值非alpha.
依赖 ~/workspace/18w-work/data/cache_full5_v2.npz + bs_aligned_v2.npz
+ 548/632原脚本及其数据(fin_bs/ann classified)."""
import os, datetime as dt, math, warnings
import numpy as np
warnings.filterwarnings("ignore")
HOME = os.path.expanduser("~")
W = f"{HOME}/workspace/18w-work"

# ---- 等权ALL(5222同口径) ----
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
C, V = d["C"].astype(float), d["V"].astype(float)
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
mask_all = main & traded & ~bad
s, e = days.index("2021-01-04"), days.index("2026-11-30")
nd = e - s + 1
vals = np.zeros(nd); tos = np.zeros(nd); ns = np.zeros(nd, int)
for i, t in enumerate(range(s, e+1)):
    idx = np.where(mask_all[t])[0]; ns[i] = len(idx)
    r = Rc[t, idx]; vals[i] = r.mean()
    tos[i] = 0.5*np.abs(1/len(idx) - (1/len(idx))*(1+r)/(1+r.mean())).sum()
nav = np.cumprod(1+vals); gross = float(nav[-1])
pk = np.maximum.accumulate(np.concatenate([[1.0], nav]))
mdd = float((np.concatenate([[1.0], nav])/pk - 1).min())
COSTS = (0.0025, 0.005, 0.01)
ew_net = {c: float(gross*np.prod(1-c*tos)) for c in COSTS}
dd = days[s:e+1]
yr = {y: float(np.prod(1+vals[[i for i, x in enumerate(dd) if int(x[:4]) == y]])) for y in range(2021, 2027)}
seg = {f"{a}-{b}": float(np.prod(1+vals[[i for i, x in enumerate(dd) if a <= int(x[:4]) <= b]]))
       for a, b in [(2021, 2023), (2024, 2026)]}
wk = {}
for i, t in enumerate(range(s, e+1)):
    k = dt.date.fromisoformat(days[t]).isocalendar()[:2]
    wk[k] = wk.get(k, 0.0) + math.log1p(vals[i])
a = np.array([wk[x] for x in sorted(wk)])
wk_t = float(a.mean()/(a.std(ddof=1)/math.sqrt(len(a))))
print(f"panel T={T} N={N} {days[0]}..{days[-1]} window=2021-01-04..2026-11-30 days={nd} "
      f"avgN={ns.mean():.0f} empty={int((ns==0).sum())}")
print(f"EW_ALL gross={gross:.4f} (full {gross:.6f}) mdd={mdd:.4f} driftTO_day_mean={tos.mean():.5f} "
      f"driftTO_cum={tos.sum():.4f} net_c0.25%={ew_net[0.0025]:.4f} net_c0.5%={ew_net[0.005]:.4f} "
      f"net_c1%={ew_net[0.01]:.4f} cost_drag_pp=" +
      "/".join(f"{(gross-ew_net[c])*100:.2f}" for c in COSTS))
print("EW_YEARLY " + " ".join(f"{y}={yr[y]:.4f}" for y in yr) +
      f" | SEG 2021-2023={seg['2021-2023']:.4f} 2024-2026={seg['2024-2026']:.4f}"
      f" | WEEKLY n={len(a)} t={wk_t:.4f}")
assert abs(gross - 1.3631) < 5e-4  # 5222/5217锚

# ---- 篮子重建(原脚本截断exec,只取build/basket) ----
POOLS = [  # tag, 脚本, 记录中位@0.5%, 记录1%诊断, 事件数, 记录p10/两段/随机
    ("548", "548_qturn_lowcold.py", 1.9259, 1.6865, 153, 1.7610, (1.3065, 1.4433), (1.0293, 0.8966)),
    ("632", "632_bidincseq_lowcold.py", 1.5274, 1.3511, 35, 1.4683, (1.1941, 1.2830), (0.9294, 0.5980)),
]
for tag, scr, rec05, rec1, nev, p10_rec, seg_rec, rand_rec in POOLS:
    src = open(f"{W}/{scr}", encoding="utf-8").read().split("out=dict(funnel=funnel")[0]
    g = {"__name__": f"audit5226_{tag}"}
    exec(compile(src, scr, "exec"), g)
    by, sk = g["build"](5)
    assert sum(len(v) for v in by.values()) == nev
    runs = [g["basket"](by, sd) for sd in range(30)]
    # 篮子多档成本中位: 同公式 prod(1+f*(r-c))
    bmed = {}
    for c in COSTS:
        bmed[c] = float(np.median([float(np.prod([1+x["f"]*(x["r"]-c) for x in r["trades"]]))
                                   for r in runs]))
    assert abs(round(bmed[0.005], 4) - rec05) < 1e-9, (tag, bmed)
    assert abs(round(bmed[0.01], 4) - rec1) < 1e-9, (tag, bmed)
    print(f"POOL {tag} events={nev} basket_median c0.25%={bmed[0.0025]:.4f} c0.5%={bmed[0.005]:.4f}"
          f"(记录{rec05}断言过) c1%={bmed[0.01]:.4f}(记录诊断{rec1}断言过) p10_rec={p10_rec:.4f}")
    for c in COSTS:
        print(f"POOL {tag} NETNET c={c*100:.2f}% basket={bmed[c]:.4f} vs EW_net={ew_net[c]:.4f}: "
              f"ratio={bmed[c]/ew_net[c]:.4f} rel_excess={(bmed[c]/ew_net[c]-1)*100:+.2f}% "
              f"term_diff_pp={(bmed[c]-ew_net[c])*100:+.2f}")
    print(f"POOL {tag} NETGROSS_ref basket@0.5%={bmed[0.005]:.4f} vs EW_gross={gross:.4f}: "
          f"ratio={bmed[0.005]/gross:.4f} term_diff_pp={(bmed[0.005]-gross)*100:+.2f} (5222主表口径)")
    # 暴露: 持仓日/闲置日/f加权
    inv_days, fw_days, ntr, ew_inv, ew_idle, sets = [], [], [], [], [], set()
    for r in runs:
        inv = sorted({t for x in r["trades"] for t in range(x["en"], x["ex"]+1)})
        sets.add(tuple(inv))
        inv_days.append(len(inv)); ntr.append(len(r["trades"]))
        fw_days.append(sum(x["f"]*(x["ex"]-x["en"]+1) for x in r["trades"]))
        m = np.zeros(nd, bool); m[[t-s for t in inv if s <= t <= e]] = True
        ew_inv.append(float(np.prod(1+vals[m]))); ew_idle.append(float(np.prod(1+vals[~m])))
        assert abs(ew_inv[-1]*ew_idle[-1] - gross) < 1e-9
    inv_med, fw_med = float(np.median(inv_days)), float(np.median(fw_days))
    ei, el = float(np.median(ew_inv)), float(np.median(ew_idle))
    print(f"POOL {tag} EXPOSURE n_trades_median={float(np.median(ntr)):.0f} invested_days "
          f"median={inv_med:.0f} min={min(inv_days)} max={max(inv_days)} idle_days={nd-inv_med:.0f} "
          f"exposure={inv_med/nd*100:.2f}% idle={100-inv_med/nd*100:.2f}% | f_weighted_day_equiv "
          f"median={fw_med:.1f} min={min(fw_days):.1f} max={max(fw_days):.1f} "
          f"eff_exposure={fw_med/nd*100:.2f}% | distinct_invested_day_sets={len(sets)}/30种子")
    print(f"POOL {tag} EW_DECOMP EW_on_invested_days_median={ei:.4f} EW_on_idle_days_median={el:.4f} "
          f"product_of_medians={ei*el:.4f} vs EW_gross={gross:.4f}(逐种子乘积断言还原) "
          f"log_share_invested={math.log(ei)/math.log(gross)*100:.1f}% "
          f"log_share_idle={math.log(el)/math.log(gross)*100:.1f}%")
    print(f"POOL {tag} BASKET_vs_EW_INVESTED basket@0.5%={bmed[0.005]:.4f} vs EW_invested_days={ei:.4f}: "
          f"ratio={bmed[0.005]/ei:.4f} (时点差:篮子开盘买/等权收盘对收盘含en全日;f<1整手闲置;"
          f"单股顺序vs等权分散,非alpha) | idle_cash_EW_forgone={(el-1)*100:+.2f}%"
          f"(闲置期等权复合,>0为错过、<0为躲过)")
    print(f"POOL {tag} SEG_EXCESS recorded_basket_seg={seg_rec[0]:.4f}/{seg_rec[1]:.4f} vs "
          f"EW_seg_gross={seg['2021-2023']:.4f}/{seg['2024-2026']:.4f}: "
          f"ratio21-23={seg_rec[0]/seg['2021-2023']:.4f} ratio24-26={seg_rec[1]/seg['2024-2026']:.4f} "
          f"(篮子两段入场年子集复利,非日历分段) | random_median_rec={rand_rec[0]:.4f} "
          f"increment_rec={rand_rec[1]:+.4f}")

print("CAVEAT 净对净只对齐名义成本率:等权成本=每日漂移换手(日均0.00840,累计见上)按c扣,"
      "篮子成本=每笔f*(r-c)只在约29/26笔发生;两者换手基数与暴露(等权100%全仓1431日 vs "
      "篮子约一成天数持仓、其余闲置现金不计息)仍不同,比值/pp为终值算术对照,非alpha/年化/风险调整;"
      "无篮子逐日净值序列,周超额t未核实不硬算;粗复权|单日|>25%置0沿5222")
print("formal_pass=0 (只审计敏感性,无新候选,不升级548/632,不报过线)")

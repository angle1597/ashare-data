#!/usr/bin/env python3
"""5217 主板等权可执行口径锚定(续5209): ALL含退市毛1.3631为新锚后
62/548/632超额重述. 只审计, formal_pass=0, 不升级任何候选.
- 本地缓存复算62同窗(2021-01-04~2026-11-30)主板等权ALL/FILT当日/PIT滞后,
  对账5209: ALL毛1.3631 / FILT当日净0.5%1.4320 / PIT毛1.3524.
- 三候选终值为记录值(本项不重跑策略引擎): 62爆发日版2.7307@0.5%成本
  (8槽日历净值中位,5194对账3071/5017); 548篮子1.9259(153事件/约29笔顺序
  不重叠单只1万,持5日,0.5%成本,窗2021-01-04~2026-11-30,topic-qturn-lowcold);
  632篮子1.5274(35事件/约26笔,持5日,0.5%成本,v2宇宙,
  topic-bidincseq-lowcold;该报告未逐字写窗起止,同窗性未核实).
- 重述=终值算术比值/终值差pp; 候选为净值(0.5%成本)、新锚为毛值,
  且篮子(闲置现金不计息/顺序复利)与槽位日历净值、与全仓日等权暴露口径不同,
  比值不是alpha/真超额收益; 548/632不硬算年化.
依赖 ~/workspace/18w-work/data/cache_full5_v2.npz + bs_aligned_v2.npz (5209同面板)"""
import os, datetime as dt, math
import numpy as np
W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); T, N = C.shape
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)  # |单日|>25%粗复权异常置0(5209同)
s = days.index("2021-01-04"); e = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"panel T={T} N={N} {days[0]}..{days[-1]} window {days[s]}..{days[e]} days={e-s+1} prev_close={days[s-1]}")
def lag(m):
    o = np.zeros_like(m); o[1:] = m[:-1]; return o
nhist = np.cumsum(traded, 0)
VAR = {
 "ALL_main_traded":       main & traded & ~bad,
 "FILT_sameday_nonST_p3": main & traded & ~bad & ~ISST & (Cf >= 3),
 "PIT_lag1_hist120":      lag(main & traded & ~ISST & (Cf >= 3) & (nhist >= 120)) & traded & ~bad,
}
def series(mask):
    vals = np.zeros(e-s+1); tos = np.zeros(e-s+1); ns = np.zeros(e-s+1, int)
    for i, t in enumerate(range(s, e+1)):
        idx = np.where(mask[t])[0]; ns[i] = len(idx)
        if len(idx) == 0: continue
        r = Rc[t, idx]; vals[i] = r.mean()
        tos[i] = 0.5*np.abs(1/len(idx) - (1/len(idx))*(1+r)/(1+r.mean())).sum()
    return vals, tos, ns
res = {}
for k, m in VAR.items():
    vals, tos, ns = series(m); nav = np.cumprod(1+vals)
    pk = np.maximum.accumulate(np.concatenate([[1.0], nav]))
    mdd = float((np.concatenate([[1.0], nav])/pk - 1).min())
    res[k] = (vals, tos, ns, float(nav[-1]), mdd)
    print(f"VAR {k:24s} gross={nav[-1]:.4f} mdd={mdd:.4f} avgN={ns.mean():.0f} empty_days={int((ns==0).sum())} "
          f"driftTO_day={tos.mean():.5f} net_c0.25%={nav[-1]*np.prod(1-0.0025*tos):.4f} "
          f"net_c0.5%={nav[-1]*np.prod(1-0.005*tos):.4f} net_c1%={nav[-1]*np.prod(1-0.01*tos):.4f}")
all_gross = res["ALL_main_traded"][3]
filt_net05 = res["FILT_sameday_nonST_p3"][3] * float(np.prod(1-0.005*res["FILT_sameday_nonST_p3"][1]))
pit_gross = res["PIT_lag1_hist120"][3]
all_net05 = all_gross * float(np.prod(1-0.005*res["ALL_main_traded"][1]))
pit_net05 = pit_gross * float(np.prod(1-0.005*res["PIT_lag1_hist120"][1]))
print(f"ANCHOR ALL gross={all_gross:.4f} vs 5209记录1.3631 diff={all_gross-1.3631:+.6f}")
assert abs(all_gross - 1.3631) < 5e-4
print(f"ANCHOR FILT_sameday net_c0.5%={filt_net05:.4f} vs 5209记录1.4320 diff={filt_net05-1.4320:+.6f}")
assert abs(filt_net05 - 1.4320) < 5e-4
print(f"ANCHOR PIT gross={pit_gross:.4f} vs 5209记录1.3524 diff={pit_gross-1.3524:+.6f}")
assert abs(pit_gross - 1.3524) < 5e-4
# 逐年/两段/周t (ALL, P2表用)
vals = res["ALL_main_traded"][0]; dd = days[s:e+1]
yr = {y: float(np.prod(1+vals[[i for i, x in enumerate(dd) if int(x[:4]) == y]])) for y in range(2021, 2027)}
seg = {f"{a}-{b}": float(np.prod(1+vals[[i for i, x in enumerate(dd) if a <= int(x[:4]) <= b]]))
       for a, b in [(2021, 2023), (2024, 2026)]}
print("YEARLY ALL " + " ".join(f"{y}={yr[y]:.4f}" for y in yr) + " | " +
      " ".join(f"{k}={v:.4f}" for k, v in seg.items()))
wk = {}
for i, t in enumerate(range(s, e+1)):
    key = dt.date.fromisoformat(days[t]).isocalendar()[:2]
    wk[key] = wk.get(key, 0.0) + math.log1p(vals[i])
a = np.array([wk[x] for x in sorted(wk)])
print(f"WEEKLY ALL n={len(a)} logmean={a.mean():.6f} t={a.mean()/(a.std(ddof=1)/math.sqrt(len(a))):.4f}")

# ---- 三候选超额重述(记录终值, 算术比值; 口径差异见docstring/report) ----
NEW = 1.3631   # 新锚 ALL含退市毛(记录值, 与复算all_gross差<5e-4, 重述用记录锚)
OLD = 1.44     # 旧锚 五线门槛/旧宇宙带上沿
FILT = 1.4320  # FILT当日净0.5%(含当日选择偏差, 5209判定不可作锚)
CAND = [
 ("62爆发日版", 2.7307, "8槽日历净值中位@0.5%成本,窗2021-01-04~2026-11-30(5194)"),
 ("548季报转正", 1.9259, "篮子中位@0.5%成本,153事件/约29笔顺序不重叠,持5日,窗2021-01-04~2026-11-30"),
 ("632中标增持", 1.5274, "篮子中位@0.5%成本,35事件/约26笔顺序不重叠,持5日,窗起止报告未逐字写=未核实"),
]
print(f"ANCHORS new_ALL_gross={NEW:.4f} old={OLD:.4f} FILT_sameday_net05={FILT:.4f} "
      f"ALL_net05_recalc={all_net05:.4f} PIT_gross_recalc={pit_gross:.4f} PIT_net05_recalc={pit_net05:.4f}")
print(f"ANCHOR_SHIFT new_vs_old diff_pp={(NEW-OLD)*100:+.2f} ratio_inflation_x={OLD/NEW:.4f} "
      f"new_vs_FILT diff_pp={(NEW-FILT)*100:+.2f} ratio_inflation_x={FILT/NEW:.4f} "
      f"(纯锚下移机械抬高比值, 候选本身未变)")
for name, v, note in CAND:
    print(f"RESTATE {name} term={v:.4f} | vs_new{NEW:.4f}: ratio={v/NEW:.4f} rel_excess={(v/NEW-1)*100:+.2f}% "
          f"term_diff_pp={(v-NEW)*100:+.2f} | vs_old{OLD:.2f}: ratio={v/OLD:.4f} rel_excess={(v/OLD-1)*100:+.2f}% "
          f"term_diff_pp={(v-OLD)*100:+.2f} | vs_FILT{FILT:.4f}: ratio={v/FILT:.4f} "
          f"rel_excess={(v/FILT-1)*100:+.2f}% term_diff_pp={(v-FILT)*100:+.2f} | {note}")
    # 敏感性: 净对净 / PIT锚(候选净值 vs 等权净值, 暴露口径仍不同, 仅审计对照)
    print(f"  SENS {name} vs_ALL_net05({all_net05:.4f}) ratio={v/all_net05:.4f} "
          f"vs_PIT_gross({pit_gross:.4f}) ratio={v/pit_gross:.4f} vs_PIT_net05({pit_net05:.4f}) ratio={v/pit_net05:.4f}")
print("CAVEAT 候选=0.5%成本净值 vs 新锚=毛值(净对毛,比值偏保守); 篮子顺序复利/闲置现金口径与"
      "全仓日等权、62的8槽日历净值三者暴露不同, 比值/pp仅为终值算术重述, 非alpha; "
      "548/632无逐日净值序列同窗对照(632窗起止未核实), 不硬算年化/周t超额")
print("formal_pass=0 (只审计重述, 无新候选, 不升级62/548/632, 不报过线)")

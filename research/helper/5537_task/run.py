#!/usr/bin/env python3
"""5537 主板等权基线K2重算(2021-01~2026-11锚窗)多口径对照+62/548/632同表.
复用5399(~/workspace/5399_task/run.py)面板口径, 只算锚窗2021-01-04..2026-11-30
(首日相对2020-12-31), 不延长12月. 主板前缀3446含退市(消失代理), 日等权再平衡,
|单日|>25%粗复权异常剔当日成分, PIT逐日isST, 净=漂移换手成本模型.
62/548/632为冻结篮子终值中位@0.5%(沿冻结记录, 本脚本未重跑), 与等权终值
口径不可直接比(见POOL行注). formal_pass=0只审计."""
import os, math, datetime as dt
import numpy as np

W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
C, V = d["C"].astype(float), d["V"].astype(float)
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); T, N = C.shape
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1] - 1
R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
s, e = days.index("2021-01-04"), days.index("2026-11-30")
print(f"panel T={T} N={N} {days[0]}..{days[-1]} prev_close={days[s-1]}")
print(f"window anchor 2021-01-04..2026-11-30 days={e-s+1}")

def lag(m):
    o = np.zeros_like(m); o[1:] = m[:-1]; return o
nhist = np.cumsum(traded, 0)
surv = np.zeros(N, bool); surv[np.where(traded[e-19:e+1].any(0))[0]] = True
base = main[None, :] & traded & ~bad
VAR = {
    "ALL_incl_delisted": base,
    "price3_sameday": base & (Cf >= 3),
    "price3_lag1_PIT": base & lag(Cf >= 3),
    "FILT_sameday_nonST_p3": base & ~ISST & (Cf >= 3),
    "FILT_lag1_PIT": base & lag(~ISST & (Cf >= 3)),
    "PIT_lag1_hist120": lag(main[None,:] & traded & ~ISST & (Cf >= 3) & (nhist >= 120)) & traded & ~bad,
    "ALL_survivor_only": base & surv[None, :],
    "nonST_only_sameday": base & ~ISST,
    "ST_only_sameday": base & ISST,
}
def series(mask, a, b):
    vals = np.zeros(b-a+1); tos = np.zeros(b-a+1); ns = np.zeros(b-a+1, int)
    for i, t in enumerate(range(a, b+1)):
        ii = np.where(mask[t])[0]; ns[i] = len(ii)
        if len(ii) == 0: continue
        r = Rc[t, ii]; vals[i] = r.mean()
        tos[i] = 0.5*np.abs(1/len(ii) - (1/len(ii))*(1+r)/(1+r.mean())).sum()
    return vals, tos, ns
def stats(mask):
    vals, tos, ns = series(mask, s, e); nav = np.cumprod(1+vals)
    pk = np.maximum.accumulate(np.concatenate([[1.0], nav]))
    mdd = float((np.concatenate([[1.0], nav])/pk - 1).min())
    nets = [float(nav[-1]*np.prod(1-c*tos)) for c in (0.0025, 0.005, 0.01)]
    return vals, tos, ns, float(nav[-1]), mdd, nets

win = slice(s, e+1)
print(f"FUNNEL panel_syms={N} main_prefix={int(main.sum())} nonmain={int((~main).sum())} "
      f"ALL_avgN={VAR['ALL_incl_delisted'][win].sum(1).mean():.1f} "
      f"ST_avg={(base & ISST)[win].sum(1).mean():.1f} "
      f"price_lt3_avg={(base & (Cf < 3))[win].sum(1).mean():.1f} "
      f"bad25_avg={(main[None,:] & traded & bad)[win].sum(1).mean():.2f} "
      f"bad_stock_days={int((main[None,:] & traded & bad)[win].sum())} "
      f"survivor={int((main & surv).sum())} disappeared_proxy={int((main & ~surv).sum())} (非官方退市名单)")

res = {}
for k, m in VAR.items():
    vals, tos, ns, g, mdd, nets = stats(m); res[k] = (vals, tos, ns, g, mdd, nets)
    print(f"VAR {k:24s} gross={g:.4f} net025/05/1={nets[0]:.4f}/{nets[1]:.4f}/{nets[2]:.4f} "
          f"mdd={mdd:.4f} avgN={ns.mean():.0f} empty={int((ns==0).sum())} driftTO={tos.mean():.5f} "
          f"gross_in_band141_144={1.41 <= g <= 1.44} net05_in_band141_144={1.41 <= nets[1] <= 1.44} "
          f"gap_gross_to_band_low_pp={(1.41-g)*100:+.2f}")

all_g, all_net05 = res["ALL_incl_delisted"][3], res["ALL_incl_delisted"][5][1]
assert abs(all_g - 1.3631) < 5e-4, all_g  # 5399/5337锚值
assert abs(res["FILT_sameday_nonST_p3"][5][1] - 1.4320) < 5e-4
print(f"ANCHOR ALL gross={all_g:.4f} vs5399锚窗1.3631 diff={all_g-1.3631:+.6f} "
      f"FILT_net05={res['FILT_sameday_nonST_p3'][5][1]:.4f} vs1.4320 "
      f"diff={res['FILT_sameday_nonST_p3'][5][1]-1.4320:+.6f}")
inband = [(k, lab, v) for k in VAR for lab, v in
          (("gross", res[k][3]), ("net05", res[k][5][1])) if 1.41 <= v <= 1.44]
print(f"INBAND141_144 {inband} (仅此列落带; 其余口径毛/净05均不在带)")
def g(k): return res[k][3]
print(f"DECOMP survivor log={math.log(g('ALL_survivor_only')/all_g):.4f} pp={(g('ALL_survivor_only')-all_g)*100:+.2f}")
print(f"DECOMP ST log(nonST/ALL)={math.log(g('nonST_only_sameday')/all_g):.4f} ST_only_gross={g('ST_only_sameday'):.4f}")
print(f"DECOMP price3_sameday_selection log(price3_sameday/price3_lag1)={math.log(g('price3_sameday')/g('price3_lag1_PIT')):.4f} "
      f"log(price3_lag1/ALL)={math.log(g('price3_lag1_PIT')/all_g):.4f}")
print(f"DECOMP FILT log(FILT_sameday/ALL)={math.log(g('FILT_sameday_nonST_p3')/all_g):.4f} "
      f"log(FILT_lag1/ALL)={math.log(g('FILT_lag1_PIT')/all_g):.4f} log(PIT_hist120/ALL)={math.log(g('PIT_lag1_hist120')/all_g):.4f}")
print(f"DECOMP cost ALL net05/gross={all_net05/all_g:.4f}")

for k in ["ALL_incl_delisted", "FILT_sameday_nonST_p3", "PIT_lag1_hist120", "ALL_survivor_only"]:
    vals = res[k][0]; dd = days[s:e+1]
    yr = {y: float(np.prod(1+vals[[i for i, x in enumerate(dd) if int(x[:4]) == y]])) for y in range(2021, 2027)}
    seg = [float(np.prod(1+vals[[i for i, x in enumerate(dd) if a <= int(x[:4]) <= b]]))
           for a, b in [(2021, 2023), (2024, 2026)]]
    wk = {}
    for i, t in enumerate(range(s, e+1)):
        key = dt.date.fromisoformat(days[t]).isocalendar()[:2]
        wk[key] = wk.get(key, 0.0) + math.log1p(vals[i])
    a_ = np.array([wk[x] for x in sorted(wk)])
    print(f"YEARLY {k} " + " ".join(f"{y}={yr[y]:.4f}" for y in yr) +
          f" | 2021-23={seg[0]:.4f} 2024-26={seg[1]:.4f} weekly_n={len(a_)} "
          f"t={a_.mean()/(a_.std(ddof=1)/math.sqrt(len(a_))):.4f}")

# 62/548/632冻结篮子终值中位@0.5%: 沿冻结记录, 本脚本未重跑(未核实重跑)
POOLS = [("62_burstday", 2.7307), ("548_qturn_lowcold", 1.9259), ("632_bidincseq_lowcold", 1.5274)]
for name, med in POOLS:
    print(f"POOL {name} basket_median_net05={med:.4f} ratio_vs_ALL_gross={med/all_g:.4f} "
          f"ratio_vs_ALL_net05={med/all_net05:.4f} diff_pp_vs_ALL_net05={(med-all_net05)*100:+.2f} "
          f"(篮子中位vs等权终值口径不可直接比: 种子抽样中位/单仓顺序或8槽/空仓现金/事件窗与持仓期均不同, 比值仅记账对照)")
print("CAVEAT 粗复权|单日|>25%剔成分、分红未精确复权、消失代理非官方退市名单、"
      "旧锚1.41-1.44原始成分未核实、净成本为漂移换手模型非真实成交、"
      "62/548/632中位沿冻结未在本脚本重跑")
print("formal_pass=0 (K2基线多口径重算+同表对照,只审计,无新候选,不报过线)")

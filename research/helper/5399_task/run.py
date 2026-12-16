#!/usr/bin/env python3
"""5399 主板等权基准K2最新数据重算: 面板(至2026-12-08)+data-3y新浪补数
(2026-12-09..12-16,19146行,isST/amount/turnover全空) 延长至2026-12-16,
与1.41-1.44带对照,偏差来源逐项(宇宙/退市/ST/区间/复权/价>=3当日选择/成本).
口径沿5276/5337: 主板前缀3446含退市(消失代理),日等权再平衡,|单日|>25%
粗复权异常剔当日成分,PIT逐日isST,净=漂移换手成本模型. formal_pass=0."""
import os, gzip, csv, datetime as dt, math
from collections import Counter
import numpy as np

W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
C, V = d["C"].astype(float), d["V"].astype(float)
days = [str(x)[:10] for x in d["days"]]
syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
T, N = C.shape
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1] - 1
R[~np.isfinite(R)] = 0; R[0] = 0

# --- 最新段: data-3y 2026-12-09..12-16 sina_kline ---
p3 = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
idx = {s: i for i, s in enumerate(syms)}
ext = {}  # date -> {i:(close,prev,vol)}
gap_rows = 0; gap_missing = Counter(); rows_total = 0; max_date = ""
with gzip.open(p3, "rt", newline="") as f:
    for row in csv.DictReader(f):
        rows_total += 1; max_date = max(max_date, row["date"])
        if row["date"] > "2026-12-08":
            gap_rows += 1
            for k in ("amount", "isST", "turnover"):
                if row[k] == "":
                    gap_missing[k] += 1
            assert row["source"] == "sina_kline" and row["symbol"] in idx
            ext.setdefault(row["date"], {})[idx[row["symbol"]]] = (
                float(row["close"]), float(row["prev_close"]), float(row["volume"] or 0))
ext_days = sorted(ext)
assert ext_days == ["2026-12-09","2026-12-10","2026-12-11","2026-12-14","2026-12-15","2026-12-16"], ext_days
assert gap_rows == 19146 and gap_missing["isST"] == 19146 and gap_missing["amount"] == 19146, (gap_rows, gap_missing)

# 拼接延长矩阵: R/traded/Cf 延长6日; isST延长段未知(NaN语义: 单独标记)
E = len(ext_days)
R2 = np.vstack([R, np.zeros((E, N))]); tr2 = np.vstack([traded, np.zeros((E, N), bool)])
Cf2 = np.vstack([Cf, np.tile(Cf[-1], (E, 1))])
prev_mismatch = 0; prev_checked = 0
for j, day in enumerate(ext_days):
    t = T + j
    for i, (cl, pc, vol) in ext[day].items():
        Cf2[t, i] = cl
        if vol > 0 and pc > 0:
            tr2[t, i] = True; R2[t, i] = cl/pc - 1
        if j == 0 and np.isfinite(C[-1, i]):
            prev_checked += 1
            if abs(pc - C[-1, i]) > 1e-9:
                prev_mismatch += 1
    # 无行股票 Cf 前填(仅供价>=3滞后资格, 不进当日成分)
    miss = np.ones(N, bool); miss[list(ext[day])] = False
    Cf2[t, miss] = Cf2[t-1, miss]
days2 = days + ext_days
bad2 = np.abs(R2) > 0.25
Rc2 = np.where(bad2, 0.0, R2)
# isST: 面板段真值; 延长段未知 -> carry-forward 仅作敏感性(未核实), 严格版止于12-08
ISST_cf = np.vstack([ISST, np.tile(ISST[-1], (E, 1))])

s = days2.index("2021-01-04"); e_nov = days2.index("2026-11-30")
e_pan = T - 1; e_ext = len(days2) - 1
print(f"panel T={T} N={N} {days[0]}..{days[-1]} panel_end={days[-1]} prev_close={days[s-1]}")
print(f"LATEST data3y rows_total={rows_total} max_date={max_date} gap_2026-12-09..12-16 rows={gap_rows} "
      f"per_day={[len(ext[x]) for x in ext_days]} missing_isST={gap_missing['isST']} missing_amount={gap_missing['amount']} "
      f"missing_turnover={gap_missing['turnover']} prev_close_vs_panel1208 checked={prev_checked} mismatch={prev_mismatch}")
print(f"window anchor 2021-01-04..2026-11-30 days={e_nov-s+1}; extended ..2026-12-16 days={e_ext-s+1}")

def lag(m):
    o = np.zeros_like(m); o[1:] = m[:-1]; return o

nhist = np.cumsum(tr2, 0)
surv_nov = np.zeros(N, bool); surv_nov[np.where(tr2[e_nov-19:e_nov+1].any(0))[0]] = True
surv_ext = np.zeros(N, bool); surv_ext[np.where(tr2[e_ext-19:e_ext+1].any(0))[0]] = True
base = main[None, :] & tr2 & ~bad2
VAR = {  # 名称: (mask, 严格可算终点)  isST依赖者严格止12-08, cf=carry-forward敏感性
    "ALL_incl_delisted": (base, e_ext),
    "price3_sameday": (base & (Cf2 >= 3), e_ext),
    "price3_lag1_PIT": (base & lag(Cf2 >= 3), e_ext),
    "FILT_sameday_nonST_p3_strict": (base & ~np.vstack([ISST, np.ones((E, N), bool)]) & (Cf2 >= 3), e_pan),
    "FILT_sameday_nonST_p3_cfST": (base & ~ISST_cf & (Cf2 >= 3), e_ext),
    "FILT_lag1_PIT_cfST": (base & lag(~ISST_cf & (Cf2 >= 3)), e_ext),
    "PIT_lag1_hist120_cfST": (lag(main[None,:] & tr2 & ~ISST_cf & (Cf2 >= 3) & (nhist >= 120)) & tr2 & ~bad2, e_ext),
    "ALL_survivor_only_ext": (base & surv_ext[None, :], e_ext),
    "ALL_survivor_only_nov": (base & surv_nov[None, :], e_ext),
    "ST_only_sameday": (base & ISST_cf, e_ext),
    "nonST_only_sameday_cfST": (base & ~ISST_cf, e_ext),
}

def series(mask, a, b):
    vals = np.zeros(b-a+1); tos = np.zeros(b-a+1); ns = np.zeros(b-a+1, int)
    for i, t in enumerate(range(a, b+1)):
        ii = np.where(mask[t])[0]; ns[i] = len(ii)
        if len(ii) == 0:
            continue
        r = Rc2[t, ii]; vals[i] = r.mean()
        tos[i] = 0.5*np.abs(1/len(ii) - (1/len(ii))*(1+r)/(1+r.mean())).sum()
    return vals, tos, ns

def stats(mask, a, b):
    vals, tos, ns = series(mask, a, b)
    nav = np.cumprod(1+vals)
    pk = np.maximum.accumulate(np.concatenate([[1.0], nav]))
    mdd = float((np.concatenate([[1.0], nav])/pk - 1).min())
    nets = [float(nav[-1]*np.prod(1-c*tos)) for c in (0.0025, 0.005, 0.01)]
    return vals, tos, ns, float(nav[-1]), mdd, nets

win = slice(s, e_nov+1)
print(f"FUNNEL panel_syms={N} main_prefix={int(main.sum())} nonmain={int((~main).sum())} "
      f"ALL_avgN_nov={VAR['ALL_incl_delisted'][0][win].sum(1).mean():.1f} "
      f"ST_avg={ (VAR['ALL_incl_delisted'][0] & np.vstack([ISST, np.zeros((E,N),bool)]))[win].sum(1).mean():.1f} "
      f"price_lt3_avg={(VAR['ALL_incl_delisted'][0] & (Cf2 < 3))[win].sum(1).mean():.1f} "
      f"bad25_avg={(main[None,:] & tr2 & bad2)[win].sum(1).mean():.2f} "
      f"survivor_nov={int((main & surv_nov).sum())} disappeared_nov={int((main & ~surv_nov).sum())} "
      f"survivor_ext={int((main & surv_ext).sum())} disappeared_ext={int((main & ~surv_ext).sum())} (消失代理非官方退市名单)")
print(f"FUNNEL ext_days ALL_N={[int(VAR['ALL_incl_delisted'][0][T+j].sum()) for j in range(E)]} "
      f"bad25_ext={[int((main & tr2[T+j] & bad2[T+j]).sum()) for j in range(E)]}")

res = {}
for k, (m, _e) in VAR.items():
    for lab, b in [("to2026-11-30", e_nov), ("to2026-12-08panel", e_pan), ("to2026-12-16latest", e_ext)]:
        vals, tos, ns, g, mdd, nets = stats(m, s, b)
        res[(k, lab)] = (vals, tos, ns, g, mdd, nets)
        print(f"VAR {k:32s} {lab:18s} gross={g:.4f} net025/05/1={nets[0]:.4f}/{nets[1]:.4f}/{nets[2]:.4f} "
              f"mdd={mdd:.4f} avgN={ns.mean():.0f} empty={int((ns==0).sum())} driftTO={tos.mean():.5f} "
              f"gross_in_band141_144={1.41 <= g <= 1.44} net05_in_band141_144={1.41 <= nets[1] <= 1.44}")

all_nov = res[("ALL_incl_delisted", "to2026-11-30")][3]
all_ext = res[("ALL_incl_delisted", "to2026-12-16latest")][3]
all_pan = res[("ALL_incl_delisted", "to2026-12-08panel")][3]
filt_net05_nov = res[("FILT_sameday_nonST_p3_strict", "to2026-11-30")][5][1]
assert abs(all_nov - 1.3631) < 5e-4 and abs(filt_net05_nov - 1.4320) < 5e-4, (all_nov, filt_net05_nov)
assert prev_mismatch == 0
print(f"ANCHOR5337 ALL_nov gross={all_nov:.4f} vs5337记录1.3631 diff={all_nov-1.3631:+.6f} "
      f"FILT_net05_nov={filt_net05_nov:.4f} vs1.4320 diff={filt_net05_nov-1.4320:+.6f}")
print(f"LATEST_EXT ALL 11-30={all_nov:.4f} ->12-08panel={all_pan:.4f} ->12-16latest={all_ext:.4f} "
      f"ext_factor_1201_1216={all_ext/all_nov:.6f} gap_to_band_low_pp={(1.41-all_ext)*100:+.2f} "
      f"gap_to_band_high_pp={(1.44-all_ext)*100:+.2f} in_band={1.41 <= all_ext <= 1.44}")
# 延长段逐日 ALL
vals_ext = res[("ALL_incl_delisted", "to2026-12-16latest")][0]
for j, day in enumerate(ext_days):
    t = T + j
    print(f"EXTDAY {day} ALL_ret={vals_ext[t-s]:+.6f} N={int(VAR['ALL_incl_delisted'][0][t].sum())}")

# 偏差来源逐项 (log 分解, 锚窗 to2026-11-30; 延长段单列)
def g(k, lab="to2026-11-30"):
    return res[(k, lab)][3]
print(f"DECOMP universe: panel全为主板前缀 nonmain=0, 宇宙口径差=0 (同一3446只)")
print(f"DECOMP delisted/survivor log(survivor_nov/ALL)={math.log(g('ALL_survivor_only_nov')/all_nov):.4f} "
      f"pp={(g('ALL_survivor_only_nov')-all_nov)*100:+.2f} disappeared_proxy={int((main & ~surv_nov).sum())}")
print(f"DECOMP ST log(nonST_cf/ALL)={math.log(g('nonST_only_sameday_cfST')/all_nov):.4f} "
      f"ST_only_gross={g('ST_only_sameday'):.4f} (剔ST单独贡献小, 见FILT分解)")
print(f"DECOMP price3_sameday_selection log(price3_sameday/price3_lag1)="
      f"{math.log(g('price3_sameday')/g('price3_lag1_PIT')):.4f} log(price3_lag1/ALL)={math.log(g('price3_lag1_PIT')/all_nov):.4f}")
print(f"DECOMP FILT log(FILT_sameday/ALL)={math.log(g('FILT_sameday_nonST_p3_strict')/all_nov):.4f} "
      f"log(FILT_lag1_cf/ALL)={math.log(g('FILT_lag1_PIT_cfST')/all_nov):.4f} "
      f"log(PIT_hist120_cf/ALL)={math.log(g('PIT_lag1_hist120_cfST')/all_nov):.4f}")
print(f"DECOMP cost ALL net05/gross={res[('ALL_incl_delisted','to2026-11-30')][5][1]/all_nov:.4f} "
      f"FILT net05_in_band={1.41 <= filt_net05_nov <= 1.44} (带内读数=当日资格毛1.5205扣0.5%漂移成本后落带, 非锚口径)")
print(f"DECOMP interval log(ALL_ext/ALL_nov)={math.log(all_ext/all_nov):.4f} (延长12-01..12-16共{e_ext-e_nov}日) "
      f"log(ALL_2021-02-01起/ALL锚) 见WINDOW")
# 复权: bad>25% 剔除 vs 置0保留成分 vs 不处理 三版 ALL
for lab, mask, rr in [
    ("bad剔成分(锚)", VAR["ALL_incl_delisted"][0], Rc2),
    ("bad保留成分收益置0", main[None,:] & tr2, Rc2),
    ("bad不处理原始收益", main[None,:] & tr2, R2)]:
    vals = np.zeros(e_nov-s+1)
    for i, t in enumerate(range(s, e_nov+1)):
        ii = np.where(mask[t])[0]; vals[i] = rr[t, ii].mean() if len(ii) else 0
    print(f"ADJ {lab} gross_nov={float(np.prod(1+vals)):.4f} bad_stock_days={int((main[None,:]&tr2&bad2)[win].sum())}")
print("ADJ 分红/送转精确复权: 本地不复权价+prev_close为昨收非官方preclose, 精确影响未核实")

for a_lab, a in [("2021-01-04含首日", s), ("2021-01-05", days2.index("2021-01-05")),
                 ("2021-02-01", days2.index("2021-02-01"))]:
    for b_lab, b in [("2026-11-30", e_nov), ("2026-12-16latest", e_ext)]:
        v, _, _ = series(VAR["ALL_incl_delisted"][0], a, b)
        gg = float(np.prod(1+v))
        print(f"WINDOW ALL {a_lab}..{b_lab} days={b-a+1} gross={gg:.4f} in_band141_144={1.41 <= gg <= 1.44}")

for k in ["ALL_incl_delisted", "FILT_sameday_nonST_p3_cfST", "PIT_lag1_hist120_cfST", "ALL_survivor_only_ext"]:
    for lab, b in [("to2026-11-30", e_nov), ("to2026-12-16latest", e_ext)]:
        vals = res[(k, lab)][0]; dd = days2[s:b+1]
        yr = {y: float(np.prod(1+vals[[i for i, x in enumerate(dd) if int(x[:4]) == y]])) for y in range(2021, 2027)}
        seg = [float(np.prod(1+vals[[i for i, x in enumerate(dd) if a <= int(x[:4]) <= bb]]))
               for a, bb in [(2021, 2023), (2024, 2026)]]
        wk = {}
        for i, t in enumerate(range(s, b+1)):
            key = dt.date.fromisoformat(days2[t]).isocalendar()[:2]
            wk[key] = wk.get(key, 0.0) + math.log1p(vals[i])
        a_ = np.array([wk[x] for x in sorted(wk)])
        print(f"YEARLY {k} {lab} " + " ".join(f"{y}={yr[y]:.4f}" for y in yr) +
              f" | 2021-23={seg[0]:.4f} 2024-26={seg[1]:.4f} weekly_n={len(a_)} "
              f"t={a_.mean()/(a_.std(ddof=1)/math.sqrt(len(a_))):.4f}")

print("CAVEAT isST/amount/turnover 2026-12-09..12-16共19146行全空: ALL/价>=3/幸存者延长严格可算(amount等权不用); "
      "FILT/PIT延长仅carry-forward isST敏感性(未核实),严格版止2026-12-08;粗复权|单日|>25%剔除、分红未精确复权、"
      "消失代理非官方退市名单、旧锚1.41-1.44原始成分未核实;净成本为漂移换手模型非真实成交")
print("formal_pass=0 (K2基准最新重算,只记录事实,无新候选,不报过线)")

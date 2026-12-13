#!/usr/bin/env python3
"""2100 考题复核 K1/K2: 用现数据独立重跑, 不宣称过线, trials=0 新参.

原题定义 (HELPER_TODO.md K1/K2 行 + 原始 K1K2 脚本口径):
K1 「10日+50%」随机命中率: 周五收盘 t 入场、t+10 收盘离场,
   事件 Cf[t+10]/Cf[t]-1>=50%; 可买=C[t],C[t+10]有限 & C[t]>=3 &
   入场日真实非ST(~isST[t]) & 入场日不涨停(R[t]<0.095); 主面板
   t>=250 且 t+20<T (特征窗), v2宇宙含退市. 已知答案约0.22%
   (原复算 1519/687993=0.2208%; 旧数0.217%/1661笔).
K2 主板等权基准: v2宇宙、含退市、剔真实ST、每日等权再平衡、不扣成本,
   2021-01-04~2026-11-30 终值, 并给扣0.5%月度换手版. 已知答案约
   1.41-1.44倍 (原复算 FILT毛1.5202/0.5%成本版1.4140; FILT合格=
   主板&valid(C有限,|R|<=0.25)&~isST[t]&Cf[t]>=3, 当日口径).
对照: 2086等权基准 (main&traded(V>0)&~bad, 不剔ST/不设价门槛, Rc均值)
   与 K2-ALL (main&valid); PIT诊断 (资格用 t-1 日 ~isST & Cf>=3).
延伸: K1 放宽至 t+10<T (只需退出可算); K2 窗口延至面板末日.
成本: K1 命中门槛 ret>=50%+cost; K2 月末乘 (1-rate*月单向换手).
纸面计算, 不动真钱. 数字以本脚本输出为准.
"""
import hashlib, os
from datetime import datetime
import numpy as np

W = os.path.expanduser("~/workspace/18w-work")
P_CACHE = f"{W}/data/cache_full5_v2.npz"
P_BS = f"{W}/bs_aligned_v2.npz"

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()

for p in (P_CACHE, P_BS):
    print(f"MANIFEST2100 {os.path.basename(p)} sha256={sha(p)} bytes={os.path.getsize(p)}")

d = np.load(P_CACHE, allow_pickle=False)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(P_BS, allow_pickle=False)
ISST = bs["isST"].astype(bool)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
T, N = C.shape
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1] - 1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
valid = np.isfinite(C) & ~bad
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
s0 = days.index("2021-01-04"); e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"PANEL2100 T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} "
      f"orig_window={days[s0]}..{days[e0]} ndays={e0-s0+1}")
# universe / delisted proxy (no delist flag in data: 未核实)
last_traded = np.array([max([t for t in range(T) if traded[t, j]], default=-1) for j in range(N)])
print(f"UNIV2100 main={int(main.sum())} traded_since_2026-11-02={int((last_traded>=days.index('2026-11-02')).sum())} "
      f"last_trade_before_2026-11-30={int(((last_traded>=0)&(last_traded<e0)).sum())} never_traded={int((last_traded<0).sum())} "
      f"delist_flag=absent(未核实,停交易!=已证退市)")

checks = []
def chk(name, cond, detail=""):
    checks.append(cond); print(f"CHECK2100 {name} {'PASS' if cond else 'FAIL'} {detail}")

# ---------------- K1 ----------------
fri = [t for t, x in enumerate(days) if datetime.strptime(x, "%Y-%m-%d").weekday() == 4]
def k1(t_min, horizon, label):
    ent = np.array([t for t in fri if t >= t_min and t + horizon < T])
    ex = ent + 10
    ret = Cf[ex] / Cf[ent] - 1
    stages = []
    buy = np.ones((len(ent), N), bool); stages.append(("all_stock_fridays", int(buy.sum())))
    buy &= np.isfinite(C[ent]) & np.isfinite(C[ex]); stages.append(("finite_C_t_C_t10", int(buy.sum())))
    buy &= C[ent] >= 3; stages.append(("C_t>=3", int(buy.sum())))
    buy &= ~ISST[ent]; stages.append(("nonST_t", int(buy.sum())))
    buy &= R[ent] < 0.095; stages.append(("R_t<0.095", int(buy.sum())))
    hit = buy & np.isfinite(ret) & (ret >= 0.5)
    n, nh = int(buy.sum()), int(hit.sum())
    share = hit.sum(1) / np.maximum(buy.sum(1), 1)
    yrs = np.array([int(days[t][:4]) for t in ent])
    seg = {lab: (int(buy[msk].sum()), int(hit[msk].sum()),
                 float(hit[msk].sum()/max(buy[msk].sum(),1)*100))
           for lab, msk in (("2021-23", yrs <= 2023), ("2024-26", yrs >= 2024))}
    byy = {y: (int(buy[yrs==y].sum()), int(hit[yrs==y].sum()),
               float(hit[yrs==y].sum()/max(buy[yrs==y].sum(),1)*100)) for y in sorted(set(yrs.tolist()))}
    costs = {c: int((buy & np.isfinite(ret) & (ret >= 0.5 + c)).sum()) for c in (0.0025, 0.005, 0.01)}
    t_wk = float(share.mean() / (share.std(ddof=1) / np.sqrt(len(share))))
    print(f"K1_{label} W={len(ent)} entries={days[ent[0]]}..{days[ent[-1]]} exits={days[ex[0]]}..{days[ex[-1]]} "
          f"n={n} hit={nh} pooled_pct={nh/n*100:.4f} weekly_mean_pct={share.mean()*100:.4f} "
          f"weekly_median_pct={np.median(share)*100:.4f} weekly_t_vs0={t_wk:.3f} "
          f"weeks_ge1={int((hit.sum(1)>0).sum())}/{len(ent)} unique_hit_stocks={int((hit.sum(0)>0).sum())}")
    print(f"K1_{label}_FUNNEL " + " ".join(f"{a}={b}" for a, b in stages))
    print(f"K1_{label}_SEG " + " ".join(f"{k}:n={v[0]},hit={v[1]},{v[2]:.4f}%" for k, v in seg.items())
          + " BY_YEAR " + " ".join(f"{y}:n={v[0]},hit={v[1]},{v[2]:.4f}%" for y, v in byy.items()))
    print(f"K1_{label}_COST " + " ".join(f"{c}:hit={h},{h/n*100:.4f}%" for c, h in costs.items()))
    return dict(n=n, hit=nh, pct=nh/n*100, W=len(ent))

k1_main = k1(250, 20, "MAIN_t250_h20")     # 原主面板
k1_ext  = k1(250, 10, "EXT_t250_h10")      # 现数据延伸: 只需 t+10 可算
k1_d1   = k1(60, 10, "D1_t60_h10")         # 旧面板定义 on v2 (桥)
print("REF2100 K1 known_answer~0.22% orig_recalc=1519/687993=0.2208% old=0.217%(1661hit,旧宇宙N=3223,TODO原题记载,未重算旧面板)")
chk("K1_main_n_hit", k1_main["n"] == 687993 and k1_main["hit"] == 1519, f"n={k1_main['n']} hit={k1_main['hit']}")
chk("K1_main_pct_rounds_0.22", round(k1_main["pct"], 2) == 0.22, f"pct={k1_main['pct']:.4f}")
chk("K1_ext_pct_rounds_0.22", round(k1_ext["pct"], 2) == 0.22, f"pct={k1_ext['pct']:.4f}")

# ---------------- K2 ----------------
def weekly_rets(eq, dts):
    # ISO year-week grouping (2086 caliber); base 1.0 before window
    keys = []
    for x in dts:
        iso = datetime.strptime(x, "%Y-%m-%d").isocalendar()
        keys.append(f"{iso[0]}-{iso[1]:02d}")
    last = {}
    for i, k in enumerate(keys): last[k] = i
    idx = [last[k] for k in sorted(last, key=lambda k: last[k])]
    vals = np.array([1.0] + [eq[i] for i in idx])
    return vals[1:] / vals[:-1] - 1

def ew(sel, s, e, label):
    selw = sel[s:e+1]
    daily = np.array([Rc[t, selw[t-s]].mean() if selw[t-s].any() else 0.0 for t in range(s, e+1)])
    eq = np.cumprod(1 + daily); dts = days[s:e+1]
    yrs = np.array([int(x[:4]) for x in dts])
    seg = [float(np.prod(1+daily[(yrs>=a)&(yrs<=b)])) for a, b in ((2021,2023),(2024,2026))]
    byy = [float(np.prod(1+daily[yrs==y])) for y in range(2021, 2027)]
    ext = np.hstack([[1.0], eq]); mdd = float((ext/np.maximum.accumulate(ext)-1).min())
    wk = weekly_rets(eq, dts)
    t_wk = float(wk.mean()/(wk.std(ddof=1)/np.sqrt(len(wk))))
    # monthly one-way turnover from daily-rebalance weights (orig K2 method)
    turn = np.zeros(len(daily))
    for i in range(len(daily)-1):
        nt = selw[i].sum()
        if nt == 0: continue
        w = np.zeros(N); w[selw[i]] = (1.0/nt)*(1+Rc[s+i, selw[i]])/(1+daily[i])
        tgt = np.zeros(N); tgt[selw[i+1]] = 1.0/max(selw[i+1].sum(), 1)
        turn[i] = 0.5*np.abs(w-tgt).sum()
    months = {}
    for i in range(len(daily)-1):
        months[dts[i][:7]] = months.get(dts[i][:7], 0.0) + float(turn[i])
    cost_term = {}
    for rate in (0.0025, 0.005, 0.01):
        eqc = eq.copy()
        for i in range(len(daily)-1):
            if dts[i+1][:7] != dts[i][:7]:
                eqc[i:] *= (1 - rate*months[dts[i][:7]])
        cost_term[rate] = float(eqc[-1])
    print(f"K2_{label} window={dts[0]}..{dts[-1]} ndays={len(dts)} stock_days={int(selw.sum())} "
          f"n_elig_mean={selw.sum(1).mean():.1f} min={int(selw.sum(1).min())} max={int(selw.sum(1).max())} "
          f"gross={eq[-1]:.4f} mdd={mdd:.4f} seg21_23={seg[0]:.4f} seg24_26={seg[1]:.4f} "
          f"yrs=" + "/".join(f"{y:.4f}" for y in byy) +
          f" wk_n={len(wk)} wk_t_vs0={t_wk:.3f} turnover_total={turn.sum():.4f} months={len(months)} "
          f"cost0.25={cost_term[0.0025]:.4f} cost0.5={cost_term[0.005]:.4f} cost1={cost_term[0.01]:.4f}")
    return dict(gross=float(eq[-1]), cost=cost_term, daily=daily, eq=eq, wk=wk, mdd=mdd, seg=seg, byy=byy)

base = main[None, :] & valid
sel_filt = base & ~ISST & (Cf >= 3)
sel_all = base
sel_2086 = main[None, :] & traded & ~bad & (np.arange(T)[:, None] > 0)
sel_pit = np.zeros_like(base)
sel_pit[1:] = main[None, :] & valid[1:] & ~ISST[:-1] & (Cf[:-1] >= 3)
print(f"K2_FUNNEL orig_window stock_days ALL={int(sel_all[s0:e0+1].sum())} "
      f"+nonST={int((base&~ISST)[s0:e0+1].sum())} +Cf>=3(FILT)={int(sel_filt[s0:e0+1].sum())} "
      f"EW2086_traded={int(sel_2086[s0:e0+1].sum())} PIT_t-1={int(sel_pit[s0:e0+1].sum())}")
filt = ew(sel_filt, s0, e0, "FILT_orig")
allv = ew(sel_all, s0, e0, "ALL_orig")
ew86 = ew(sel_2086, s0, e0, "EW2086_orig")
pit  = ew(sel_pit, s0, e0, "PIT_orig")
filt_x = ew(sel_filt, s0, T-1, "FILT_ext_to_panel_end")
all_x  = ew(sel_all, s0, T-1, "ALL_ext_to_panel_end")
ew86_x = ew(sel_2086, s0, T-1, "EW2086_ext_to_panel_end")

def paired(a, b, label):
    dd = a["daily"] - b["daily"]
    t_d = float(dd.mean()/(dd.std(ddof=1)/np.sqrt(len(dd))))
    dw = a["wk"] - b["wk"]
    t_w = float(dw.mean()/(dw.std(ddof=1)/np.sqrt(len(dw))))
    print(f"DIFF2100 {label} gross_ratio={a['gross']/b['gross']:.4f} daily_mean_diff_pct={dd.mean()*100:+.4f} "
          f"daily_paired_t={t_d:.3f} weekly_diff_t={t_w:.3f} n_days={len(dd)} n_weeks={len(dw)}")
paired(filt, allv, "FILT-ALL_orig")
paired(filt, ew86, "FILT-EW2086_orig")
paired(filt, pit, "FILT-PIT_orig")
print("REF2100 K2 known_answer~1.41-1.44 orig_recalc FILT_gross=1.5202 cost0.5=1.4140 ALL_gross=1.3631 "
      "old_universe_ALL_gross=1.4387(1.44x门槛出处,TODO原题记载) PIT_ref=1.3380(434/472项记载)")
chk("K2_FILT_gross", round(filt["gross"], 4) == 1.5202, f"gross={filt['gross']:.4f}")
chk("K2_FILT_cost0.5_in_1.41_1.44", round(filt["cost"][0.005], 4) == 1.4140 and 1.41 <= filt["cost"][0.005] <= 1.44,
    f"cost0.5={filt['cost'][0.005]:.4f}")
chk("K2_ALL_gross", round(allv["gross"], 4) == 1.3631, f"gross={allv['gross']:.4f}")
chk("K2_EW2086_gross", round(ew86["gross"], 4) == 1.3631, f"gross={ew86['gross']:.4f}")
chk("K2_FILT_ext_cost0.5_in_1.41_1.44", 1.41 <= filt_x["cost"][0.005] <= 1.44, f"cost0.5={filt_x['cost'][0.005]:.4f}")
chk("K2_gross_not_in_band_note", not (1.41 <= filt["gross"] <= 1.44) and not (1.41 <= allv["gross"] <= 1.44),
    f"FILT_gross={filt['gross']:.4f} ALL_gross={allv['gross']:.4f} (1.41-1.44只对FILT扣0.5%月换手版成立)")
print(f"CHECKS2100 {sum(checks)}/{len(checks)} PASS" if all(checks) else f"CHECKS2100 FAIL {sum(checks)}/{len(checks)}")
assert all(checks)
print("DONE2100 no_pass_claim trials=0")

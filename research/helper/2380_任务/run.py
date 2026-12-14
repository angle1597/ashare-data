#!/usr/bin/env python3
"""2380 W4/117 滚动样本外补做。
定义来源:
 W4: 18w-work/28_borrowed_methods.py build_signals('W4') + 44_w4_executability_prereg.md
     信号日 t-1 涨停(R>=9.5%,valid)且 t-2 未涨停(仅再前一日,非前2日均无),
     rp60[t-1]=(Cf-L60)/(H60-L60)<=阈值(H60/L60=t-1前60日含当日高/低),
     main/valid[t-1]/非ST[t-1]/Cf[t-1]>=3; 入场 en=t 开盘, O/Cf[t-1] in 低开带;
     卖 en+1 收盘(缺失/跌停顺延)。原格: 带[0.96,0.97], rp60<=0.5。
 117: 18w-work/117_kama_cross_lowpos_prereg.md 低位KAMA(10,2,30)上穿,
     Cf[t-1]<=KAMA[t-1]<... Cf[t]>KAMA[t], R[t] in (0,5%], pos60(60日收盘区间)<=阈值,
     非ST, C[t]>=3, t>=310; en=t+1开盘(跳过无开盘/ST/封板开盘+-9.5%),
     卖 en+H 收盘顺延<=60。原格: pos60<=0.30, H=5(A主判定)。
滚动: 测试年2024/25/26, 每年用此前3年(入场年在训练窗)选参, 准则=训练终值中位(0.5%成本,
 seeds0-29)最高; 次年测试(年初现金1, 年末未到期按Cf估值不扣成本)。
 W4网格9格: 带[0.95,0.96]/[0.96,0.97]/[0.97,0.98] x rp60<=0.3/0.5/0.7。
 117网格6格: pos60<=0.2/0.3/0.4 x H=5/10。
引擎: 单只1万100股整手, 两遍式lot0(28轮原样: 第一遍选出即推进free, 第二遍剔lot0),
 成本往返0.5%主判(0.25/1%附报固定原格全期), T+1, 逐日真实isST, 主板含退市。
随机对照: 同信号日历随机1只(W4池=main&valid[t-1]&非ST&C>=3, 同en+1卖;
 117池=en非ST&C[en]>=3&开盘有限, 同en+H卖), seeds1000+。
等权: main&traded&~bad 日均Rc(|R|>25%置0)复利, 未扣成本。
五线: 中位>1.44/两段(21-23,24-26)均>1/p10>1/随机增量>0.2/bootstrap p10>1
 (中位种子交易重抽500次, rng20261211)。奇偶分半: 代码末位奇/偶子宇宙重跑原格全期五线,
 并把全宇宙滚动选中参数套到两半做OOS拼接对照。试验数见输出。
"""
import hashlib, json, os
import numpy as np
from scipy import stats

W = os.path.expanduser("~/workspace/18w-work")
F1, F2 = f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"
for f, exp in ((F1, "d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605"),
               (F2, "9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf")):
    h = hashlib.sha256(open(f, "rb").read()).hexdigest()
    print(f"INPUT {f} sha256={h} bytes={os.path.getsize(f)}", flush=True)
    assert h == exp, "SHA mismatch STOP"

d = np.load(F1, allow_pickle=False)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape; yrs = np.array([int(x[:4]) for x in days])
bs = np.load(F2, allow_pickle=False); ISST = bs["isST"].astype(bool)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
parity = np.array([int(s[-1]) % 2 for s in syms])  # 1=奇 0=偶
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
valid = np.isfinite(C) & ~bad
LU = valid & (R >= 0.095)
s0 = days.index("2021-01-04"); e0 = days.index("2026-11-30")
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={main.sum()} window={days[s0]}..{days[e0]}")
print(f"PARITY odd={int((parity==1).sum())} even={int((parity==0).sum())}")

# rp60 (W4) / pos60 (117)
H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
for t in range(60, T):
    H60[t] = np.nanmax(H[t-59:t+1], axis=0); L60[t] = np.nanmin(L[t-59:t+1], axis=0)
with np.errstate(invalid="ignore", divide="ignore"):
    rp60 = (Cf - L60) / (H60 - L60)
    Cmin60 = np.full_like(C, np.nan); Cmax60 = np.full_like(C, np.nan)
    for t in range(59, T):
        Cmin60[t] = np.nanmin(C[t-59:t+1], axis=0); Cmax60[t] = np.nanmax(C[t-59:t+1], axis=0)
    pos60 = (C - Cmin60) / (Cmax60 - Cmin60)

# KAMA(10,2,30) 117原式
diff = np.abs(np.diff(Cf, axis=0))
cs = np.vstack([np.zeros((1, N)), np.cumsum(diff, axis=0)])
vol10 = np.zeros((T, N))
for t in range(10, T): vol10[t] = cs[t] - cs[t-10]
chg = np.zeros((T, N)); chg[10:] = np.abs(Cf[10:] - Cf[:-10])
er = np.where(vol10 > 0, chg/np.where(vol10 > 0, vol10, 1), 0.0)
sc_ = (er*(2/3 - 2/31) + 2/31)**2
kama = np.zeros((T, N)); kama[10] = Cf[10]
for t in range(11, T): kama[t] = kama[t-1] + sc_[t]*(Cf[t]-kama[t-1])
cross = np.zeros((T, N), dtype=bool)
cross[1:] = (Cf[:-1] <= kama[:-1]) & (Cf[1:] > kama[1:])

def exit_defer(en, i, x):
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)):
        x += 1
    return x if x < T and np.isfinite(C[x, i]) else None

def lot_f(p):
    if not np.isfinite(p) or p <= 0: return 0.0
    sh = int(10000 // (p*100))*100
    return sh*p/10000 if sh > 0 else 0.0

# ---- signal builders: dict en -> idx array; par=None/0/1 子宇宙 ----
def w4_signals(band, rp_thr, par=None):
    sig = {}
    pm = np.ones(N, bool) if par is None else (parity == par)
    for en in range(s0+1, e0):
        t = en-1
        cand = np.where(LU[t] & ~LU[t-1] & main & valid[t] & ~ISST[t] & (Cf[t] >= 3)
                        & np.isfinite(rp60[t]) & (rp60[t] <= rp_thr) & pm)[0]
        if len(cand) == 0: continue
        op = O[en, cand]/Cf[t, cand]
        keep = cand[(op >= band[0]) & (op <= band[1])]
        if len(keep): sig[en] = keep
    return sig

def kama_signals(pos_thr, par=None):
    sig = {}
    pm = np.ones(N, bool) if par is None else (parity == par)
    for t in range(max(s0, 310), e0+1):
        en = t+1
        if en >= T: continue
        sel = np.where(cross[t] & np.isfinite(C[t]) & (R[t] > 0) & (R[t] <= 0.05)
                       & np.isfinite(pos60[t]) & (pos60[t] <= pos_thr)
                       & ~ISST[t] & (C[t] >= 3) & pm)[0]
        if len(sel) == 0: continue
        o = O[en, sel]
        keep = np.isfinite(o) & ~ISST[en, sel] & ~(np.isfinite(o) & ((o >= 1.095*Cf[t, sel]) | (o <= 0.905*Cf[t, sel])))
        idx = sel[keep]
        if len(idx): sig[en] = idx
    return sig

def rand_pool_w4(sig, par=None):
    pm = np.ones(N, bool) if par is None else (parity == par)
    return {en: np.where(main & valid[en-1] & ~ISST[en-1] & (Cf[en-1] >= 3) & pm)[0] for en in sig}

def rand_pool_kama(sig, par=None):
    pm = np.ones(N, bool) if par is None else (parity == par)
    return {en: np.where(np.isfinite(O[en]) & ~ISST[en] & np.isfinite(C[en]) & (C[en] >= 3) & pm)[0] for en in sig}

# ---- engine ----
def run_basket(sig, hold, cost=0.005, seeds=range(30), yr_lo=None, yr_hi=None, cap_end=None):
    """入场年在[yr_lo,yr_hi]内; cap_end: 年末估值日idx(未到期按Cf估值不扣成本)。
    返回 runs: terminal, trades[(en,ex,i,f,r_net_factor_r,cost_applied)]"""
    ens = sorted(en for en in sig if (yr_lo is None or yr_lo <= yrs[en] <= yr_hi))
    runs = []
    for sd in seeds:
        rng = np.random.default_rng(sd)
        tl, free = [], s0
        for en in ens:
            if en < free: continue
            idx = sig[en][np.isfinite(O[en, sig[en]])]
            if len(idx) == 0: continue
            i = int(idx[rng.integers(len(idx))])
            x = exit_defer(en, i, en+hold)
            if x is None or x <= en: continue
            tl.append((en, x, i)); free = x+1
        taken, free2 = [], s0
        for en, x, i in tl:
            if en < free2: continue
            f = lot_f(O[en, i])
            if f <= 0: continue
            if cap_end is not None and x > cap_end:
                r = Cf[cap_end, i]/O[en, i]-1; cst = 0.0; x_curve = cap_end
            else:
                r = C[x, i]/O[en, i]-1; cst = cost; x_curve = x
            taken.append(dict(en=en, ex=x, ex_curve=x_curve, i=i, f=f, r=r, cost=cst, yr=int(yrs[en])))
            free2 = x+1
        term = float(np.prod([1+t["f"]*(t["r"]-t["cost"]) for t in taken])) if taken else 1.0
        runs.append(dict(seed=sd, terminal=term, trades=taken))
    return runs

def summ(runs):
    terms = np.array([r["terminal"] for r in runs])
    return dict(med=float(np.median(terms)), p10=float(np.percentile(terms, 10)),
                p90=float(np.percentile(terms, 90)),
                ntrades_med=float(np.median([len(r["trades"]) for r in runs])))

def seg_med(runs, lo, hi):
    vals = []
    for r in runs:
        fac = [1+t["f"]*(t["r"]-t["cost"]) for t in r["trades"] if lo <= t["yr"] <= hi]
        vals.append(float(np.prod(fac)) if fac else np.nan)
    return float(np.nanmedian(vals))

def boot_p10(runs):
    terms = np.array([r["terminal"] for r in runs])
    mrun = runs[int(np.argsort(terms)[len(terms)//2])]
    if not mrun["trades"]: return float("nan")
    fac = np.array([1+t["f"]*(t["r"]-t["cost"]) for t in mrun["trades"]])
    rng = np.random.default_rng(20261211)
    idx = rng.integers(0, len(fac), size=(500, len(fac)))
    return float(np.percentile(np.prod(fac[idx], axis=1), 10))

def maxdd_curve(runs, a, b):
    """各种子日净值曲线(a..b, 起点1) -> 中位曲线, mdd中位"""
    curves = []
    for r in runs:
        eq = np.ones(b-a+1); cap = 1.0; ti = 0; tr = sorted(r["trades"], key=lambda z: z["en"])
        cur = None
        for tt in range(a, b+1):
            while ti < len(tr) and tr[ti]["en"] == tt:
                cur = (tr[ti], cap); ti += 1
            if cur is not None:
                z, base = cur
                if tt < z["ex_curve"]:
                    eq[tt-a] = base*(1-z["f"]+z["f"]*Cf[tt, z["i"]]/O[z["en"], z["i"]])
                elif tt == z["ex_curve"]:
                    cap = base*(1+z["f"]*(z["r"]-z["cost"])); eq[tt-a] = cap; cur = None
                else:
                    eq[tt-a] = cap
            else:
                eq[tt-a] = cap
        curves.append(eq)
    curves = np.array(curves)
    mdds = [float((c/np.maximum.accumulate(c)-1).min()) for c in curves]
    return np.median(curves, axis=0), float(np.median(mdds)), float(np.min(mdds))

def year_bounds(y):
    a = min(i for i in range(T) if yrs[i] == y and i >= s0)
    b = max(i for i in range(T) if yrs[i] == y and i <= e0)
    return a, b

# 等权
m_eq = main & traded & ~bad
mret = np.array([Rc[t, m_eq[t]].mean() if m_eq[t].any() else 0 for t in range(T)])
eqw_year = {}
for y in range(2021, 2027):
    a, b = year_bounds(y); eqw_year[y] = float(np.prod(1+mret[a:b+1]))
print("EQW_YEAR " + json.dumps({y: round(v, 4) for y, v in eqw_year.items()}))
print(f"EQW_FULL {float(np.prod(1+mret[s0:e0+1])):.4f}")

def weekly_t(curve_a, curve_b, a_idx):
    """两条同长日曲线(a_idx起)按ISO周末取样配对t; curve_b=None则vs0"""
    import datetime
    last = {}
    for k in range(len(curve_a)):
        dt = datetime.date.fromisoformat(days[a_idx+k])
        last[dt.isocalendar()[:2]] = k
    ks = sorted(last.values())
    ra = curve_a[ks][1:]/curve_a[ks][:-1]-1
    if curve_b is None:
        rb = np.zeros_like(ra)
    else:
        rb = curve_b[ks][1:]/curve_b[ks][:-1]-1
    diff = ra-rb
    if len(diff) < 3 or diff.std(ddof=1) == 0: return len(diff), float("nan"), float("nan"), float(np.mean(diff))
    tstat = diff.mean()/(diff.std(ddof=1)/np.sqrt(len(diff)))
    p = 2*stats.t.sf(abs(tstat), len(diff)-1)
    return len(diff), float(tstat), float(p), float(diff.mean())

RESULTS = {}
TRIALS = 0

def analyze(name, cells, sig_fn, pool_fn, fixed_label):
    """cells: list of (label, hold, sig_kwargs)"""
    global TRIALS
    print(f"\n===== {name} =====", flush=True)
    sigs = {}
    for label, hold, kw in cells:
        sigs[label] = sig_fn(**kw)
        n = sum(len(v) for v in sigs[label].values())
        print(f"CELL {name} {label} hold={hold} signals={n} signal_days={len(sigs[label])}")
    # 固定原格全期三档 + 五线 + 随机 + bootstrap
    flabel, fhold, _ = [c for c in cells if c[0] == fixed_label][0]
    fsig = sigs[flabel]
    fixed = {}
    for cost in (0.0025, 0.005, 0.01):
        runs = run_basket(fsig, fhold, cost=cost); TRIALS += 1
        sm = summ(runs)
        fixed[cost] = dict(runs=runs, **sm, seg1=seg_med(runs, 2021, 2023), seg2=seg_med(runs, 2024, 2026))
        print(f"FIXED {name} {flabel} cost={cost} med={sm['med']:.4f} p10={sm['p10']:.4f} p90={sm['p90']:.4f} "
              f"ntrades_med={sm['ntrades_med']:.0f} seg21-23={fixed[cost]['seg1']:.4f} seg24-26={fixed[cost]['seg2']:.4f}")
    rc_runs = run_basket(pool_fn(fsig), fhold, seeds=range(1000, 1030)); TRIALS += 1
    rc = summ(rc_runs); bp = boot_p10(fixed[0.005]["runs"])
    med_curve, mdd_med, mdd_worst = maxdd_curve(fixed[0.005]["runs"], s0, e0)
    print(f"FIXED {name} random med={rc['med']:.4f} p10={rc['p10']:.4f} rand_inc={fixed[0.005]['med']-rc['med']:.4f} "
          f"boot_p10={bp:.4f} mdd_med={mdd_med:.4f} mdd_worst={mdd_worst:.4f}")
    lines = dict(med=fixed[0.005]['med'] > 1.44, seg=fixed[0.005]['seg1'] > 1 and fixed[0.005]['seg2'] > 1,
                 p10=fixed[0.005]['p10'] > 1, rand=fixed[0.005]['med']-rc['med'] > 0.2, boot=bp > 1)
    print(f"FIXED {name} FIVE_LINES {lines} pass={sum(lines.values())}/5")
    # 固定原格逐年(独立, 年末估值)
    fy = {}
    for y in range(2021, 2027):
        a, b = year_bounds(y)
        runs = run_basket(fsig, fhold, yr_lo=y, yr_hi=y, cap_end=b); TRIALS += 1
        sm = summ(runs); fy[y] = sm
        ev = [t for r in [runs[0]] for t in r["trades"]]
        print(f"FIXED_YEAR {name} {y} med={sm['med']:.4f} p10={sm['p10']:.4f} p90={sm['p90']:.4f} "
              f"ntrades_med={sm['ntrades_med']:.0f} eqw={eqw_year[y]:.4f}")
    # 事件层逐年(全部信号, 净0.5%)
    ev_by_year = {}
    for en, idx in sorted(fsig.items()):
        for i in idx:
            x = exit_defer(en, int(i), en+fhold)
            if x is None or x <= en: continue
            r = C[x, i]/O[en, i]-1-0.005
            ev_by_year.setdefault(int(yrs[en]), []).append(r)
    for y in sorted(ev_by_year):
        v = np.array(ev_by_year[y])
        print(f"EVENT_YEAR {name} {y} n={len(v)} mean_net={v.mean():.4f} med_net={np.median(v):.4f} win={np.mean(v>0):.3f}")

    # ---- 滚动OOS: 前3年选参 ----
    oos_rows = []; oos_seed_terms = np.ones(30); fixed_oos_seed = np.ones(30)
    rand_oos_seed = np.ones(30); eqw_oos = 1.0
    stitch_curves = {k: [] for k in ("sel", "fixed", "rand")}  # per-seed stitched later
    per_year_curves = []
    for ty in (2024, 2025, 2026):
        tr_lo, tr_hi = ty-3, ty-1
        train_scores = {}
        for label, hold, kw in cells:
            runs = run_basket(sigs[label], hold, yr_lo=tr_lo, yr_hi=tr_hi,
                              cap_end=year_bounds(tr_hi)[1]); TRIALS += 1
            train_scores[label] = summ(runs)["med"]
        sel_label = max(train_scores, key=train_scores.get)
        sel_hold = [c[1] for c in cells if c[0] == sel_label][0]
        a, b = year_bounds(ty)
        sel_runs = run_basket(sigs[sel_label], sel_hold, yr_lo=ty, yr_hi=ty, cap_end=b); TRIALS += 1
        fix_runs = run_basket(fsig, fhold, yr_lo=ty, yr_hi=ty, cap_end=b)
        rnd_runs = run_basket(pool_fn(sigs[sel_label]), sel_hold, seeds=range(1000, 1030),
                              yr_lo=ty, yr_hi=ty, cap_end=b); TRIALS += 1
        sm, fm, rm = summ(sel_runs), summ(fix_runs), summ(rnd_runs)
        oos_seed_terms *= np.array([r["terminal"] for r in sel_runs])
        fixed_oos_seed *= np.array([r["terminal"] for r in fix_runs])
        rand_oos_seed *= np.array([r["terminal"] for r in rnd_runs])
        eqw_oos *= eqw_year[ty]
        per_year_curves.append((ty, a, b, sel_runs, fix_runs, rnd_runs))
        ranked = sorted(train_scores.items(), key=lambda kv: -kv[1])
        print(f"OOS {name} test={ty} train={tr_lo}-{tr_hi} selected={sel_label} train_med={train_scores[sel_label]:.4f} "
              f"runner={ranked[1][0]}:{ranked[1][1]:.4f} fixed_train={train_scores[flabel]:.4f} | "
              f"test_med={sm['med']:.4f} p10={sm['p10']:.4f} p90={sm['p90']:.4f} ntrades_med={sm['ntrades_med']:.0f} "
              f"fixed_test={fm['med']:.4f} rand_test={rm['med']:.4f} eqw={eqw_year[ty]:.4f}")
        print(f"OOS_TRAIN_ALL {name} test={ty} " + json.dumps({k: round(v, 4) for k, v in train_scores.items()}))
        oos_rows.append(dict(test=ty, sel=sel_label, train=train_scores[sel_label], **sm,
                             fixed=fm["med"], rand=rm["med"], eqw=eqw_year[ty]))
    print(f"OOS_STITCH {name} sel_med_of_year_meds={float(np.prod([r['med'] for r in oos_rows])):.4f} "
          f"sel_seed_stitch_med={np.median(oos_seed_terms):.4f} p10={np.percentile(oos_seed_terms,10):.4f} p90={np.percentile(oos_seed_terms,90):.4f} "
          f"fixed_seed_stitch_med={np.median(fixed_oos_seed):.4f} rand_seed_stitch_med={np.median(rand_oos_seed):.4f} eqw_stitch={eqw_oos:.4f}")
    # OOS拼接日曲线(逐seed拼接后取中位) + 周t
    a24, _ = year_bounds(2024)
    def stitch(key_idx):
        seed_curves = [[] for _ in range(30)]; base = np.ones(30)
        for ty, a, b, sel_runs, fix_runs, rnd_runs in per_year_curves:
            runs = (sel_runs, fix_runs, rnd_runs)[key_idx]
            for si, r in enumerate(runs):
                c, _, _ = maxdd_curve([r], a, b)
                seed_curves[si].append(c*base[si]); base[si] *= r["terminal"]
        full = np.array([np.concatenate(v) for v in seed_curves])
        return np.median(full, axis=0)
    sel_curve, fix_curve, rnd_curve = stitch(0), stitch(1), stitch(2)
    eqw_curve = np.cumprod(1+mret[a24:e0+1])
    for nm, other in (("vs0", None), ("vsEQW", eqw_curve), ("vsRAND", rnd_curve), ("vsFIXED", fix_curve)):
        nw, tt, p, md = weekly_t(sel_curve, other, a24)
        print(f"OOS_WEEKLY_T {name} {nm} nweeks={nw} t={tt:.3f} p={p:.4f} mean_diff={md:.5f}")
    _, oos_mdd, _ = maxdd_curve([dict(trades=[])], a24, e0)  # placeholder no-op
    print(f"OOS_MDD_MEDCURVE {name} {float((sel_curve/np.maximum.accumulate(sel_curve)-1).min()):.4f}")

    # ---- 奇偶分半: 原格全期五线 + 滚动选中参数套两半OOS ----
    half = {}
    for par, pname in ((1, "odd"), (0, "even")):
        hsig = sig_fn(par=par, **[c[2] for c in cells if c[0] == flabel][0])
        runs = run_basket(hsig, fhold); TRIALS += 1
        sm = summ(runs); s1, s2 = seg_med(runs, 2021, 2023), seg_med(runs, 2024, 2026)
        rc_h = summ(run_basket(pool_fn(hsig, par=par), fhold, seeds=range(1000, 1030))); TRIALS += 1
        bp_h = boot_p10(runs)
        hl = dict(med=sm['med'] > 1.44, seg=s1 > 1 and s2 > 1, p10=sm['p10'] > 1,
                  rand=sm['med']-rc_h['med'] > 0.2, boot=bp_h > 1)
        # OOS套选中参数
        seed_terms = np.ones(30)
        for row in oos_rows:
            ty = row["test"]; a, b = year_bounds(ty)
            lab = row["sel"]; hold = [c[1] for c in cells if c[0] == lab][0]
            kw = [c[2] for c in cells if c[0] == lab][0]
            hsig2 = sig_fn(par=par, **kw)
            rr = run_basket(hsig2, hold, yr_lo=ty, yr_hi=ty, cap_end=b); TRIALS += 1
            seed_terms *= np.array([r["terminal"] for r in rr])
            print(f"HALF_OOS_YEAR {name} {pname} {ty} sel={lab} med={summ(rr)['med']:.4f} ntrades_med={summ(rr)['ntrades_med']:.0f}")
        print(f"HALF {name} {pname} fixed_full med={sm['med']:.4f} p10={sm['p10']:.4f} p90={sm['p90']:.4f} "
              f"ntrades_med={sm['ntrades_med']:.0f} seg21-23={s1:.4f} seg24-26={s2:.4f} rand_med={rc_h['med']:.4f} "
              f"rand_inc={sm['med']-rc_h['med']:.4f} boot_p10={bp_h:.4f} FIVE={hl} pass={sum(hl.values())}/5 "
              f"oos_stitch_seed_med={np.median(seed_terms):.4f} oos_p10={np.percentile(seed_terms,10):.4f}")
        half[pname] = dict(**sm, seg1=s1, seg2=s2, rand=rc_h["med"], boot=bp_h, lines=hl,
                           oos_med=float(np.median(seed_terms)))
    RESULTS[name] = dict(fixed={str(k): {kk: vv for kk, vv in v.items() if kk != "runs"} for k, v in fixed.items()},
                         rand=rc, boot=bp, lines=lines, fixed_year=fy, oos=oos_rows, half=half,
                         oos_stitch_med=float(np.median(oos_seed_terms)),
                         fixed_oos_stitch_med=float(np.median(fixed_oos_seed)),
                         rand_oos_stitch_med=float(np.median(rand_oos_seed)), eqw_oos=eqw_oos)
    return RESULTS[name]

w4_cells = [(f"band{lo}-{hi}_rp{rp}", 1, dict(band=(lo, hi), rp_thr=rp))
            for lo, hi in ((0.95, 0.96), (0.96, 0.97), (0.97, 0.98)) for rp in (0.3, 0.5, 0.7)]
analyze("W4", w4_cells, w4_signals, rand_pool_w4, "band0.96-0.97_rp0.5")

kama_cells = [(f"pos{p}_H{h}", h, dict(pos_thr=p)) for p in (0.2, 0.3, 0.4) for h in (5, 10)]
analyze("K117", kama_cells, kama_signals, rand_pool_kama, "pos0.3_H5")

print(f"\nTRIALS basket_runs={TRIALS} (each 30 seeds; W4 cells=9 K117 cells=6; "
      f"selection 3x per strategy; no other search)")
print("DONE")

#!/usr/bin/env python3
"""HELPER_TODO #67 资金容量: 最好3版本 x 资金10/50/200万 真实收益衰减.
三版(按既有终值中位选, 跑前定明): 62冷门D+门lag1(0.5% 2.535) / W4涨停次日低开3-4%(开盘价0.5% 3.8441,119口径) /
41股权激励草案持20单票篮子(0.5% 4.6153; 42定增>=5%篮子2.5031较低故不入选, 41核心分档未测之 caveat 见report).
统一容量模型(跑前定明):
  参与率上限 pct in {1%,2%,5%} x 前5日均成交额 amt5(入场日前5日, 不含入场日, 元);
  部分成交: 实际买入=min(当期权益对应预算, pct*amt5), 超出留现金不补位不换票; 卖出侧不设限(诊断另报冷门exit_bind).
  预算随权益复利(真实衰减: 权益涨大后单票金额同步涨大); 冷门8槽槽位=槽权益x初始资金, W4/41单票全仓.
  整手: W4/41按100股向下取整(41基线对齐时关整手, 因41原篮子无整手); 冷门沿62口径无整手.
  冲击模型(假设, 未核实): 往返冲击增量 extra = A*sqrt(实际买入/amt5), 主 A=0.015, 敏感性 A=0.0075/0.03, A=0为纯上限下限.
    锚点: 第6项逐根吃单往返成本估计均值0.127%~0.188%(买5万/20万); 本式在参与率0.67%(20万/3000万)给0.123%,
    2%(20万/1000万)给0.212%, 量级与第6项相容但函数形式与A未经本数据拟合, 标未核实.
    注意: 基线0.5%成本本身已含滑点假设, 主格=显性成本三列+冲击增量, 是保守上限; A=0列为下限, 真值在两者之间(未核实).
基线逐数对齐: 冷门无约束三成本 3.119/2.535/1.676, 200万x1%纯上限(A=0) 2.393(第30项);
  W4开盘价1万整手0.5% 3.8441(第119项); 41持20无整手0.5% 4.6153(第41项).
数据: ~/workspace/18w-work v2面板1500x3446 + bs_aligned_v2(真实isST, amt元); 41事件 ../41_incentive/events_draft.csv.
复跑: python3 research/helper/67_capacity/run.py
"""
import datetime as dt, json, os
import numpy as np, pandas as pd
from scipy import stats

W = os.path.expanduser("~/workspace/18w-work"); OUT = os.path.dirname(os.path.abspath(__file__))
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]; T, N = C.shape
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); AMT_BS = bs["amt"].astype(float)
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:] - cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan)
with np.errstate(all="ignore"): hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60 - 1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct_rank(x, el):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o+0.5)/len(idx)
    return P_
r20p = pct_rank(r20, elig); amtp = pct_rank(amt20, elig); offp = pct_rank(off60, elig)
mask_cold = elig & (r20p > 0.6) & (amtp <= 0.2) & (offp <= 0.2)
P = np.cumprod(1+Rc, axis=0)
m_ew = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m_ew[t]].mean() if m_ew[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); above = lvl > pd.Series(lvl).rolling(20).mean().values
AMT5 = np.full_like(AMT_BS, np.nan)
_cs = np.nancumsum(np.where(np.isfinite(AMT_BS), AMT_BS, 0), axis=0); _cn = np.cumsum(np.isfinite(AMT_BS), axis=0)
AMT5[5:] = (_cs[4:-1]-np.vstack([np.zeros((1, N)), _cs[:-6]]))/5.0
_ok = (_cn[4:-1]-np.vstack([np.zeros((1, N)), _cn[:-6]])) >= 1
AMT5[5:] = np.where(_ok, AMT5[5:], np.nan)
S = days.index(next(x for x in days if x >= "2021-01-04")); E = max(i for i, x in enumerate(days) if x <= "2026-11-30")
di = {x: i for i, x in enumerate(days)}
print(f"DATA T={T} N={N} {days[0]}..{days[-1]} WINDOW {days[S]}..{days[E]} days={E-S+1} yrs={(E-S)/243:.2f}")
print("IMPACT-ANCHOR A=0.015 extra_rt at part 0.0067=%.4f 0.02=%.4f 0.01=%.4f 0.05=%.4f (item6 mean range 0.00127..0.00188, form unverified)"
      % tuple(0.015*np.sqrt(p) for p in (0.0067, 0.02, 0.01, 0.05)))

# ---------- generic stats on per-seed daily curves (median curve) ----------
def curve_stats(curves, s0, e0):
    fin = curves[:, -1]; med = np.median(curves, 0)
    pk = np.maximum.accumulate(curves, 1); mdd = (curves/pk-1).min(1)
    dd = np.array(days[s0:e0+1]); yr = {}
    for y in range(2021, 2027):
        idx = np.where([x[:4] == str(y) for x in dd])[0]
        if len(idx): yr[y] = round(float(med[idx[-1]]/(med[idx[0]-1] if idx[0] > 0 else 1.0)-1), 4)
    return dict(med=round(float(np.median(fin)), 4), p10=round(float(np.percentile(fin, 10)), 4),
                p90=round(float(np.percentile(fin, 90)), 4), mdd_med=round(float(np.median(mdd)), 4), yearly=yr)
def weekly_t(curves, s0, e0, other_curves=None):
    def wk(vals):
        dd = np.array(days[s0:e0+1]); lr = np.diff(np.log(np.maximum(vals, 1e-12))); out = {}
        for i, dstr in enumerate(dd[1:]):
            k = dt.date.fromisoformat(dstr).isocalendar()[:2]; out[k] = out.get(k, 0.0)+lr[i]
        return out
    a = wk(np.median(curves, 0))
    if other_curves is None:
        dd = np.array(days[s0:e0+1]); b = {}
        for i, dstr in enumerate(dd[1:]):
            k = dt.date.fromisoformat(dstr).isocalendar()[:2]; b[k] = b.get(k, 0.0)+mret[s0+1+i]
    else: b = wk(np.median(other_curves, 0))
    keys = sorted(set(a) & set(b)); av = np.array([a[k] for k in keys]); bv = np.array([b[k] for k in keys])
    t, p = stats.ttest_rel(av, bv)
    return dict(n_weeks=len(keys), mean_wk_excess=round(float(np.mean(av-bv)), 5), t=round(float(t), 2), p=round(float(p), 4))

# ---------- cold engine (62/30 verbatim + impact extra) ----------
def run_cold(cost=0.005, capital=None, pct=None, A=0.0, start="2021-01-04", end="2026-11-30", mask_=None, nsim=30):
    mask_ = mask_cold if mask_ is None else mask_
    s0 = days.index(next(x for x in days if x >= start)); e0 = max(i for i, x in enumerate(days) if x <= end)
    cands = [None]*T
    for t in range(s0, e0):
        if not above[t]: continue
        mm = mask_[t-1] & traded[t] & ~luS[t] & elig[t]
        idx = np.where(mm)[0]
        if len(idx): cands[t] = idx
    K, Hd = 8, 10; curves = []; ntr = []; att = bind = miss = 0; fs = []; parts = []; extras = []
    for k in range(nsim):
        rng = np.random.default_rng(k); cap = np.full(K, 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        frac = [1.0]*K; extra = [0.0]*K; eq = np.zeros(e0-s0+1); tl = 0
        for t in range(s0, e0+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e0):
                    r = P[t, i]/P[ent[j], i]-1
                    cap[j] *= (1+frac[j]*(r-cost-extra[j])); hold[j] = -1; tl += 1
            if t < e0 and cands[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick):
                        i = int(i); frac[j] = 1.0; extra[j] = 0.0
                        if pct is not None:
                            att += 1; slot = cap[j]*capital; a5 = AMT5[t, i]
                            if not np.isfinite(a5) or a5 <= 0: miss += 1; continue
                            buy = min(slot, pct*a5)
                            if buy < slot-1e-9: bind += 1
                            frac[j] = buy/slot; part = buy/a5
                            extra[j] = A*np.sqrt(part); fs.append(frac[j]); parts.append(part); extras.append(extra[j])
                        hold[j] = i; ent[j] = t; exd[j] = t+Hd
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*(1+frac[j]*(P[t, hold[j]]/P[ent[j], hold[j]]-1))
            eq[t-s0] = v.sum()
        curves.append(eq); ntr.append(tl)
    return dict(curves=np.array(curves), s0=s0, e0=e0, ntr_med=int(np.median(ntr)), att=att, bind=bind, miss=miss,
                mean_f=round(float(np.mean(fs)), 4) if fs else None,
                part_med=round(float(np.median(parts)), 5) if parts else None,
                extra_mean=round(float(np.mean(extras)), 5) if extras else None)

# ---------- W4 signals/trades (116/119 verbatim) ----------
LU = np.isfinite(C) & (np.abs(R) <= 0.25) & (R >= 0.095)
valid = np.isfinite(C) & (np.abs(R) <= 0.25)
H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
for t in range(60, T):
    H60[t] = np.nanmax(H[t-59:t+1], axis=0); L60[t] = np.nanmin(L[t-59:t+1], axis=0)
with np.errstate(all="ignore"): rp60 = (Cf-L60)/(H60-L60)
def w4_signals():
    sig = {}
    for t in range(max(S, 2), E):
        cand = np.where(LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3)
                        & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5))[0]
        if not len(cand): continue
        op = O[t, cand]/Cf[t-1, cand]; keep = cand[(op >= 0.96) & (op <= 0.97)]
        if len(keep): sig[t] = [int(i) for i in keep]
    return sig
def exit_day(en, i):
    x = en+1
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)): x += 1
    return x if x < T and np.isfinite(C[x, i]) else None
def w4_runs(sig, pool=None, seed0=0):
    runs = []
    for sd in range(30):
        rng = np.random.default_rng(seed0+sd); tl = []; free = S
        for en in sorted(sig):
            if en < S or en >= E or en < free: continue
            src = pool.get(en, []) if pool is not None else sig[en]
            idx = [i for i in src if np.isfinite(O[en, i])]
            if not idx: continue
            i = int(rng.choice(idx)); x = exit_day(en, i)
            if x is None or x <= en: continue
            tl.append((en, x, i)); free = x+1
        taken = []; free2 = S
        for en, x, i in tl:
            if en < free2: continue
            if int(10000//(O[en, i]*100)) <= 0: continue
            taken.append((en, x, i)); free2 = x+1
        runs.append(taken)
    return runs

# ---------- generic single-stock basket sim (W4 / 41) ----------
def run_basket(seed_trades, cost=0.005, capital=None, pct=None, A=0.0, lot=True, yr_range=None, fixed_budget=False):
    """seed_trades: list per seed of (en, ex, r_gross, amt5, price). Equity-compounding budget."""
    curves = []; ntr = []; att = bind = 0; fs = []; parts = []; extras = []
    for taken in seed_trades:
        eq = 1.0; curve = np.ones(E-S+1); tl = 0
        for en, ex, r, a5, price in taken:
            if yr_range and not (yr_range[0] <= int(days[en][:4]) <= yr_range[1]): continue
            budget = (capital if fixed_budget else eq*capital) if capital else eq
            if fixed_budget and capital: budget=capital
            buy = budget if pct is None else min(budget, pct*a5)
            if pct is not None:
                att += 1
                if buy < budget-1e-9: bind += 1
            if lot and price and np.isfinite(price) and price > 0:
                buy = int(buy//(price*100))*100*price
            f = buy/budget if budget > 0 else 0.0
            part = buy/a5 if a5 and np.isfinite(a5) and a5 > 0 else 0.0
            extra = A*np.sqrt(part) if pct is not None else 0.0
            eq *= (1+f*(r-cost-extra)); tl += 1
            if pct is not None: fs.append(f); parts.append(part); extras.append(extra)
            curve[min(ex, E)-S:] = eq
        # forward-fill steps already applied via slice assignment in chronological order
        curves.append(curve); ntr.append(tl)
    return dict(curves=np.array(curves), s0=S, e0=E, ntr_med=int(np.median(ntr)), att=att, bind=bind,
                mean_f=round(float(np.mean(fs)), 4) if fs else None,
                part_med=round(float(np.median(parts)), 5) if parts else None,
                extra_mean=round(float(np.mean(extras)), 5) if extras else None)

sig = w4_signals()
w4_seed = [[(en, x, float(C[x, i]/O[en, i]-1), float(np.nanmean(AMT_BS[en-5:en, i])), float(O[en, i]))
            for en, x, i in taken] for taken in w4_runs(sig)]
pool = {t: [int(i) for i in np.where(main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3))[0]] for t in range(max(S, 1), E)}
w4_rand = [[(en, x, float(C[x, i]/O[en, i]-1), float(np.nanmean(AMT_BS[en-5:en, i])), float(O[en, i]))
            for en, x, i in taken] for taken in w4_runs(sig, pool=pool, seed0=1000)]
print(f"W4 signals={sum(len(v) for v in sig.values())} days={len(sig)} trades_med={int(np.median([len(r) for r in w4_seed]))}")

ev_path = os.environ.get("EVENTS41", os.path.join(OUT, "..", "41_incentive", "events_draft.csv"))
if not os.path.exists(ev_path):
    ev_path = os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-41/41_incentive/events_draft.csv")
ev = pd.read_csv(ev_path); ev = ev[ev.ret20.notna()].copy()
ev["t0"] = ev.signal_date.map(di); ev = ev[ev.t0.notna()]
by_day = {}
for _, r in ev.iterrows():
    by_day.setdefault(int(r.t0), []).append(r)
def basket41(seed, use_plac=False):
    rng = np.random.default_rng(seed); free = -1; taken = []
    for en in sorted(by_day):
        if en <= free or en+20 > E: continue
        r = by_day[en][rng.integers(len(by_day[en]))]
        ret = float(r.plac20) if use_plac else float(r.ret20)
        taken.append((en, en+20, ret, float(r.amt5), float(r.prev_close*(1+r.gap))))
        free = en+20
    return taken
b41_seed = [basket41(s) for s in range(30)]; b41_plac = [basket41(s, True) for s in range(30)]
print(f"41 events_ret20={len(ev)} weeks={ev.week.nunique()} basket_trades_med={int(np.median([len(r) for r in b41_seed]))} amt5_med={ev.amt5.median():.0f}")

# bench EW terminal
lv = np.cumprod(1+mret[S+1:E+1]); print(f"BENCH main-board EW gross {days[S]}..{days[E]} fin={lv[-1]:.4f} mdd={float((lv/np.maximum.accumulate(lv)-1).min()):.4f}")

VERSIONS = {}
def cold_cell(cost, capital, pct, A, **kw): return run_cold(cost=cost, capital=capital, pct=pct, A=A, **kw)
def w4_cell(cost, capital, pct, A, **kw):
    yr = kw.get("yr_range"); return run_basket(w4_seed, cost, capital, pct, A, lot=True, yr_range=yr)
def b41_cell(cost, capital, pct, A, **kw):
    yr = kw.get("yr_range"); return run_basket(b41_seed, cost, capital, pct, A, lot=True, yr_range=yr)
VERSIONS = {"cold62": cold_cell, "w4": w4_cell, "draft41_20d": b41_cell}

# baseline alignment (no cap, A=0)
for name, fn in VERSIONS.items():
    for c in (0.0025, 0.005, 0.01):
        if name == "w4": o = run_basket(w4_seed, c, capital=10000, pct=None, A=0.0, lot=True, fixed_budget=True)  # 119口径固定1万预算对齐
        elif name == "draft41_20d": o = run_basket(b41_seed, c, capital=None, pct=None, A=0.0, lot=False)
        else: o = fn(c, None, None, 0.0)
        print(f"BASE {name} cost={c}: {curve_stats(o['curves'], o['s0'], o['e0'])} ntr_med={o['ntr_med']}", flush=True)
o = cold_cell(0.005, 2000000, 0.01, 0.0)
print(f"ALIGN cold62 cap-only A=0 200w x1% cost0.005: {curve_stats(o['curves'],o['s0'],o['e0'])} bind={o['bind']}/{o['att']} mean_f={o['mean_f']} (item30: med2.393)")

# main grid A=0.015 + cap-only A=0 at cost0.005
grid = {}
for name, fn in VERSIONS.items():
    for capital in (100000, 500000, 2000000):
        for pct in (0.01, 0.02, 0.05):
            for c in (0.0025, 0.005, 0.01):
                o = fn(c, capital, pct, 0.015); st = curve_stats(o['curves'], o['s0'], o['e0'])
                grid[f"{name}|{capital}|{pct}|{c}|A0.015"] = st
                print(f"GRID {name} cap={capital} pct={pct} cost={c} A=0.015: med={st['med']} p10={st['p10']} p90={st['p90']} mdd={st['mdd_med']} bind={o['bind']}/{o['att']} mean_f={o['mean_f']} part_med={o['part_med']} extra_mean={o['extra_mean']}", flush=True)
            o = fn(0.005, capital, pct, 0.0); st = curve_stats(o['curves'], o['s0'], o['e0'])
            grid[f"{name}|{capital}|{pct}|0.005|A0"] = st
            print(f"GRID-CAPONLY {name} cap={capital} pct={pct} cost=0.005 A=0: med={st['med']} p10={st['p10']} p90={st['p90']} mdd={st['mdd_med']} bind={o['bind']}/{o['att']} mean_f={o['mean_f']}", flush=True)
# A sensitivity worst cell
for name, fn in VERSIONS.items():
    for A in (0.0075, 0.03):
        o = fn(0.005, 2000000, 0.01, A); st = curve_stats(o['curves'], o['s0'], o['e0'])
        print(f"A-SENS {name} 200w x1% cost0.005 A={A}: med={st['med']} p10={st['p10']} mdd={st['mdd_med']} extra_mean={o['extra_mean']}", flush=True)

# detail: baseline vs worst cell (200w,1%,A=0.015,cost0.005): segments/yearly/weekly/rolling/controls
for name, fn in VERSIONS.items():
    if name == "cold62":
        base = fn(0.005, None, None, 0.0); worst = fn(0.005, 2000000, 0.01, 0.015)
        seg = {}
        for lab, kw in (("2021-23", dict(end="2023-12-29")), ("2024-26", dict(start="2024-01-02"))):
            _a=run_cold(0.005, None, None, 0.0, **kw); _b=run_cold(0.005, 2000000, 0.01, 0.015, **kw)
            seg[lab] = (curve_stats(_a['curves'], _a['s0'], _a['e0'])['med'], curve_stats(_b['curves'], _b['s0'], _b['e0'])['med'])
        roll = {}
        for y in (2024, 2025, 2026):
            kw = dict(start=f"{y}-01-01", end=f"{y}-12-31")
            _a=run_cold(0.005, None, None, 0.0, **kw); _b=run_cold(0.005, 2000000, 0.01, 0.015, **kw)
            roll[y] = (curve_stats(_a['curves'], _a['s0'], _a['e0'])['med'], curve_stats(_b['curves'], _b['s0'], _b['e0'])['med'])
        rand = run_cold(0.005, None, None, 0.0, mask_=elig)
    else:
        lot = (name == "w4")
        base = run_basket(w4_seed if name == "w4" else b41_seed, 0.005, 10000 if name == "w4" else None, None, 0.0, lot=lot, fixed_budget=(name=='w4'))
        worst = fn(0.005, 2000000, 0.01, 0.015)
        seg = {}; roll = {}
        for lab, yr in (("2021-23", (2021, 2023)), ("2024-26", (2024, 2026))):
            b = run_basket(w4_seed if name == "w4" else b41_seed, 0.005, 10000 if name == "w4" else None, None, 0.0, lot=lot, yr_range=yr)
            w_ = run_basket(w4_seed if name == "w4" else b41_seed, 0.005, 2000000, 0.01, 0.015, lot=True, yr_range=yr)
            seg[lab] = (curve_stats(b['curves'], S, E)['med'], curve_stats(w_['curves'], S, E)['med'])
        for y in (2024, 2025, 2026):
            b = run_basket(w4_seed if name == "w4" else b41_seed, 0.005, 10000 if name == "w4" else None, None, 0.0, lot=lot, yr_range=(y, y))
            w_ = run_basket(w4_seed if name == "w4" else b41_seed, 0.005, 2000000, 0.01, 0.015, lot=True, yr_range=(y, y))
            roll[y] = (curve_stats(b['curves'], S, E)['med'], curve_stats(w_['curves'], S, E)['med'])
        rand = run_basket(w4_rand if name == "w4" else b41_plac, 0.005, 10000 if name == "w4" else None, None, 0.0, lot=lot)
    print(f"DETAIL {name} base={curve_stats(base['curves'],S,E)} worst200w1pct={curve_stats(worst['curves'],S,E)}")
    print(f"DETAIL {name} segments base/worst={seg} rolling_fixed base/worst={roll}")
    print(f"DETAIL {name} weekly base_vs_EW={weekly_t(base['curves'],S,E)} worst_vs_EW={weekly_t(worst['curves'],S,E)} "
          f"base_vs_random={weekly_t(base['curves'],S,E,rand['curves'])} random_med={curve_stats(rand['curves'],S,E)['med']}")
json.dump(grid, open(os.path.join(OUT, "grid.json"), "w"), indent=1, default=str)
print("TRIALS versions3 x capital3 x pct3 x cost3 =81 main cells (A=0.015) + cap-only A=0 cost0.005 27 cells + A-sens 6 cells + baseline9; "
      "no cell selected as new strategy, capacity sensitivity only; inherited selection: cold ~15000 param sets prior rounds, W4/41 prior挖掘未洗清")
print("DONE")

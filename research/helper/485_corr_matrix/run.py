#!/usr/bin/env python3
"""485 策略相关性矩阵: 62冷门干净口径 / W4 / 41激励草案 三候选周收益相关与等权组合回撤.
冻结口径(无搜索): 窗口2021-01-04..2026-11-30, 30种子配对, 成本0.25/0.5/1%往返逐笔.
62干净(478/413 headline): 信号s=t-1 elig[s]内 r20分位>0.6 & amt20分位<=0.2 & off60分位<=0.2,
 门above[s](主板等权水平>20日线), t收盘买跳封涨停/停牌, 8槽等权持10日收盘卖(封跌停/停牌顺延).
W4(413冻结): t-1涨停&t-2无涨停, 主板PIT非ST[t-1]价>=3 rp60[t-1]<=0.5,
 t开盘∈[0.96,0.97]*前收买, en+1收盘卖(顺延), 单票1万整手, 串行free=exit+1.
41激励(41项基线持20): 事件表events_draft.csv(41项产出, 草案公告去重1874笔),
 t0=披露后首个可交易日开盘买(开盘涨>=9.5%买不进已标buyable), t0+20收盘卖(原口径无顺延),
 单票非重叠篮子(同日多事件种子随机抽1, 下一笔en>exit), 全仓无整手折扣(与41篮子一致).
 41核心分档(行权价/考核)字段缺失未核实, 本腿仅草案公告基线, 不冒充核心分档.
宇宙: 主板3446含退市, PIT逐日isST剔除. 对照=472 PIT规范主板等权(478同法复算).
组合: 两两50/50与三腿1/3, 每日再平衡(再平衡摩擦未扣,未核实), bh漂移为0.5%敏感性. 无权重搜索.
周收益: 日对数收益按ISO周聚合(基期1.0在S前一日). 相关逐种子算后报中位/p10/p90.
互补判据(跑前冻结): 周Pearson中位<0.3 且 组合MDD中位浅于两腿MDD中位平均.
组合仅研究, 与单票规则互斥, 不推荐. 纸面, 不下单.
"""
import os, datetime as dt, hashlib, itertools
import numpy as np, pandas as pd
from scipy import stats
from numpy.lib.stride_tricks import sliding_window_view as sw

W = os.path.expanduser("~/workspace/18w-work")
EV41 = os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-41/41_incentive/events_draft.csv")
for fp in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz", EV41):
    print(f"INPUT {fp} sha256={hashlib.sha256(open(fp,'rb').read()).hexdigest()} bytes={os.path.getsize(fp)}")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=False)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=False)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); T, N = C.shape
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]}")
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig = traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) \
       & (amt20 > 0) & main & (Cf >= 3) & (~ISST)
def pct(x):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o+0.5)/len(idx)
    return P_
mask = elig & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma
di = {x: i for i, x in enumerate(days)}
S, E = di["2021-01-04"], di["2026-11-30"]; dts = days[S:E+1]
print(f"WINDOW {dts[0]}..{dts[-1]} ndays={len(dts)} main={int(main.sum())}/{N}")

# ---- 62 clean ----
cand = [None]*T
for t in range(S, E):
    if above[t-1]:
        idx = np.where(mask[t-1] & traded[t] & ~luS[t])[0]
        if len(idx): cand[t] = idx
print(f"FUNNEL62 elig/day={elig[S:E].sum(1).mean():.1f} mask/day={mask[S:E].sum(1).mean():.2f} "
      f"cand_total={sum(len(c) for c in cand if c is not None)} cand_days={sum(1 for c in cand if c is not None)} gate_days={int(above[S-1:E-1].sum())}")
COSTS = (0.0025, 0.005, 0.01)
def cold_run(nsim=30, K=8, Hd=10):
    nc = len(COSTS); curves = []; ntr = np.zeros(nsim); occ = np.zeros((nsim, E-S+1))
    for k in range(nsim):
        rng = np.random.default_rng(k); cap = np.full((K, nc), 1.0/K)
        hold = [-1]*K; ent = [0]*K; exd = [0]*K; eq = np.zeros((E-S+1, nc)); ntl = 0
        for t in range(S, E+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == E):
                    cap[j] *= (P[t, i]/P[ent[j], i] - np.array(COSTS)); hold[j] = -1; ntl += 1
            if t < E and cand[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [int(i) for i in cand[t] if i not in held]
                    if cl:
                        pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                        for j, i in zip(free, pick): hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
            occ[k, t-S] = sum(1 for h in hold if h >= 0); v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-S] = v.sum(0)
        curves.append(eq); ntr[k] = ntl
    return np.array(curves), ntr, occ
cold_curves, cold_ntr, cold_occ = cold_run()
print(f"LEG62 ntr_med={int(np.median(cold_ntr))} occ_mean={cold_occ.mean():.2f}/8")

# ---- W4 ----
valid = np.isfinite(C) & (np.abs(R) <= 0.25); LU = valid & (R >= 0.095)
H60 = np.full_like(C, np.nan); L60 = np.full_like(C, np.nan)
H60[59:] = np.nanmax(sw(H, 60, axis=0), axis=2); L60[59:] = np.nanmin(sw(L, 60, axis=0), axis=2)
H60b = np.full_like(C, np.nan); L60b = np.full_like(C, np.nan)
H60b[60:] = H60[60:]; L60b[60:] = L60[60:]
with np.errstate(invalid="ignore", divide="ignore"):
    rp60 = (Cf-L60b)/(H60b-L60b)
w4_sig = {}; w4_pre = 0
for t in range(2, T):
    c = np.where(LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1]
                 & (Cf[t-1] >= 3) & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5))[0]
    if S <= t < E: w4_pre += len(c)
    if len(c):
        op = O[t, c]/Cf[t-1, c]; keep = c[(op >= 0.96) & (op <= 0.97)]
        if len(keep): w4_sig[t] = [int(i) for i in keep]
def exit_day(en, i, hold=1):
    x = en+hold
    while x < T and (not np.isfinite(C[x, i]) or (valid[x, i] and R[x, i] <= -0.095)): x += 1
    return x if x < T and np.isfinite(C[x, i]) else None
def lot_fraction(p):
    if not np.isfinite(p) or p <= 0: return 0.0
    sh = int(10000//(p*100))*100
    return sh*p/10000 if sh > 0 else 0.0
def w4_trades(seed):
    rng = np.random.default_rng(seed); tl = []; free = S
    for en in sorted(w4_sig):
        if en < S or en >= E or en < free: continue
        idx = [i for i in w4_sig[en] if np.isfinite(O[en, i]) and O[en, i] > 0]
        if not idx: continue
        i = int(rng.choice(idx)); x = exit_day(en, i)
        if x is None or x <= en: continue
        tl.append((en, x, i)); free = x+1
    taken = []; free2 = S
    for en, x, i in tl:
        if en < free2: continue
        f = lot_fraction(O[en, i])
        if f <= 0: continue
        taken.append(dict(en=en, ex=x, i=i, f=f, r=float(C[x, i]/O[en, i]-1))); free2 = x+1
    return taken
def single_curve(trades, cost):
    """trades: en,ex,i,f,r ; MTM Cf/O[en], exit cap*(1+f*(r-cost))."""
    eq = np.ones(E-S+1); cur = 1.0; ti = 0
    trades = [t for t in trades if S <= t["en"] < E]
    for t in range(S, E+1):
        while ti < len(trades) and trades[ti]["ex"] < t: ti += 1
        if ti < len(trades) and trades[ti]["en"] <= t <= trades[ti]["ex"]:
            tr = trades[ti]
            if t == tr["ex"]:
                cur = cur*(1+tr["f"]*(tr["r"]-cost)); eq[t-S] = cur; ti += 1
            else:
                eq[t-S] = cur*((1-tr["f"]) + tr["f"]*Cf[t, tr["i"]]/O[tr["en"], tr["i"]])
        else:
            eq[t-S] = cur
    return eq
w4tr = [w4_trades(k) for k in range(30)]
print(f"FUNNELW4 preopen={w4_pre} signals={sum(len(v) for t,v in w4_sig.items() if S<=t<E)} "
      f"sigdays={sum(1 for t in w4_sig if S<=t<E)} trades_med={int(np.median([len(t) for t in w4tr]))}")

# ---- 41 incentive hold20 single basket ----
ev = pd.read_csv(EV41, dtype={"code": str})
ci = {s[-6:]: i for i, s in enumerate(syms)}
by_day = {}; n_ev = 0; n_buy = 0
for _, r in ev.iterrows():
    sd = str(r.signal_date)[:10]; code = str(r.code).zfill(6)
    if sd not in di or code not in ci: continue
    n_ev += 1
    if str(r.buyable) not in ("True", "true", "1"): continue
    t0, i = di[sd], ci[code]
    if not (S <= t0 < E) or t0+20 > E: continue
    if not (np.isfinite(O[t0, i]) and O[t0, i] > 0 and np.isfinite(C[t0+20, i])): continue
    n_buy += 1
    by_day.setdefault(t0, []).append(dict(en=t0, ex=t0+20, i=i, f=1.0, r=float(C[t0+20, i]/O[t0, i]-1)))
def inc_trades(seed):
    rng = np.random.default_rng(seed); taken = []; free = -1
    for en in sorted(by_day):
        if en <= free: continue
        tr = by_day[en][int(rng.integers(len(by_day[en])))]
        taken.append(tr); free = tr["ex"]
    return taken
inctr = [inc_trades(k) for k in range(30)]
print(f"FUNNEL41 events_in_panel={n_ev} buyable_hold20_in_window={n_buy} days={len(by_day)} "
      f"trades_med={int(np.median([len(t) for t in inctr]))} range={min(len(t) for t in inctr)}..{max(len(t) for t in inctr)}")

# ---- 472 baseline ----
elig_b = np.zeros_like(valid); elig_b[1:] = main & valid[:-1] & ~ISST[:-1] & (Cf[:-1] >= 3) & valid[1:]
cnt = elig_b.sum(1)
r_b = np.where(cnt > 0, np.where(elig_b, R, 0).sum(1)/np.maximum(cnt, 1), 0.0)
months = {}
for t in range(S, E):
    idx = np.where(elig_b[t])[0]; nxt = np.where(elig_b[t+1])[0]
    w = np.zeros(N); w[idx] = (1.0/len(idx))*(1+R[t, idx])/(1+r_b[t])
    tgt = np.zeros(N); tgt[nxt] = 1.0/len(nxt)
    months[days[t][:7]] = months.get(days[t][:7], 0.0) + 0.5*np.abs(w-tgt).sum()
def base_curve(rate):
    eq = np.ones(E-S+1); v = 1.0
    for i, t in enumerate(range(S, E+1)):
        v *= (1+r_b[t])
        if t == E or days[t+1][:7] != days[t][:7]: v *= (1-rate*months.get(days[t][:7], 0.0))
        eq[i] = v
    return eq
for rate, lab in ((0.0, "gross"), (0.005, "0.5%")):
    eq = base_curve(rate); ext = np.concatenate([[1.0], eq])
    print(f"BASE472 cost={lab} term={eq[-1]:.4f} mdd={(ext/np.maximum.accumulate(ext)-1).min():.4f}")

# ---- legs per cost: curves[leg][ci] = (30, ndays) ----
legs = {"COLD62": [cold_curves[:, :, ci_] for ci_ in range(3)],
        "W4": [np.array([single_curve(w4tr[k], c) for k in range(30)]) for c in COSTS],
        "INC41": [np.array([single_curve(inctr[k], c) for k in range(30)]) for c in COSTS]}
def st(curves):
    fin = curves[:, -1]; ext = np.column_stack([np.ones(len(curves)), curves])
    mdd = (ext/np.maximum.accumulate(ext, 1)-1).min(1)
    return (f"med={np.median(fin):.4f} p10={np.percentile(fin,10):.4f} p90={np.percentile(fin,90):.4f} "
            f"mdd_med={np.median(mdd):.4f} mdd_worst={mdd.min():.4f}")
def mdds(curves):
    ext = np.column_stack([np.ones(len(curves)), curves])
    return (ext/np.maximum.accumulate(ext, 1)-1).min(1)
def rets(curves):
    r = np.empty_like(curves); r[:, 0] = curves[:, 0]-1; r[:, 1:] = curves[:, 1:]/curves[:, :-1]-1; return r
for name in legs:
    for ci_, c in enumerate(COSTS):
        print(f"LEG {name} cost={c} {st(legs[name][ci_])} annvol_med={np.median(rets(legs[name][ci_]).std(1,ddof=1)*np.sqrt(252)):.4f} "
              f"nonzero_days_med={int(np.median((rets(legs[name][ci_])!=0).sum(1)))}")

# ---- weekly aggregation ----
wk_keys = [dt.date.fromisoformat(x).isocalendar()[:2] for x in dts]
uniq_wk = sorted(set(wk_keys)); wk_idx = {k: j for j, k in enumerate(uniq_wk)}
def weekly(curves):
    lr = np.diff(np.log(np.column_stack([np.ones(len(curves)), curves])), axis=1)
    out = np.zeros((len(curves), len(uniq_wk)))
    for j, k in enumerate(wk_keys): out[:, wk_idx[k]] += lr[:, j]
    return out
print(f"WEEKS n={len(uniq_wk)} first={uniq_wk[0]} last={uniq_wk[-1]}")
wk = {name: weekly(legs[name][1]) for name in legs}  # 0.5% headline
wk_base = weekly(base_curve(0.0)[None, :])[0]
wk_base5 = weekly(base_curve(0.005)[None, :])[0]
for name in legs:
    w = wk[name]
    print(f"WEEKSTAT {name}@0.5% wk_mean_med={np.median(w.mean(1))*100:.4f}% wk_std_med={np.median(w.std(1,ddof=1))*100:.4f}% "
          f"nonzero_weeks_med={int(np.median((w!=0).sum(1)))}/{len(uniq_wk)}")
def corr_stats(A, B, sel=None):
    if sel is None: sel = np.ones(A.shape[1], bool)
    pear = np.array([np.corrcoef(A[k][sel], B[k][sel])[0, 1] for k in range(30)])
    spear = np.array([stats.spearmanr(A[k][sel], B[k][sel]).statistic for k in range(30)])
    return pear, spear
pairs = list(itertools.combinations(legs.keys(), 2))
wk_year = np.array([k[0] for k in uniq_wk])
for a, b in pairs:
    pear, spear = corr_stats(wk[a], wk[b])
    print(f"CORR_WEEKLY {a}-{b}@0.5% n={len(uniq_wk)} pearson_med={np.median(pear):.4f} p10={np.percentile(pear,10):.4f} p90={np.percentile(pear,90):.4f} "
          f"spearman_med={np.median(spear):.4f} p10={np.percentile(spear,10):.4f} p90={np.percentile(spear,90):.4f}")
    # seed-mean curve corr
    print(f"CORR_WEEKLY_SEEDMEAN {a}-{b}@0.5% pearson={np.corrcoef(wk[a].mean(0), wk[b].mean(0))[0,1]:.4f}")
    for lab, sel in [("2021-23", wk_year <= 2023), ("2024-26", wk_year >= 2024),
                     ("base_down_wk", wk_base < 0), ("base_down2pct_wk", wk_base <= -0.02)]:
        p_, _ = corr_stats(wk[a], wk[b], sel)
        print(f"CORR_WEEKLY_SEG {a}-{b} {lab} n={int(sel.sum())} pearson_med={np.median(p_):.4f} p10={np.percentile(p_,10):.4f} p90={np.percentile(p_,90):.4f}")
    for y in range(2021, 2027):
        sel = wk_year == y; p_, _ = corr_stats(wk[a], wk[b], sel)
        print(f"CORR_WEEKLY_YEAR {a}-{b} {y} n={int(sel.sum())} pearson_med={np.median(p_):.4f}")
    # daily corr for reference (413 comparability)
    ra, rb = rets(legs[a][1]), rets(legs[b][1])
    pd_ = np.array([np.corrcoef(ra[k], rb[k])[0, 1] for k in range(30)])
    both = np.array([np.corrcoef(ra[k][(ra[k]!=0)&(rb[k]!=0)], rb[k][(ra[k]!=0)&(rb[k]!=0)])[0, 1]
                     if ((ra[k]!=0)&(rb[k]!=0)).sum() > 10 else np.nan for k in range(30)])
    print(f"CORR_DAILY {a}-{b}@0.5% n={ra.shape[1]} pearson_med={np.median(pd_):.4f} both_nonzero_med={np.nanmedian(both):.4f} "
          f"both_nonzero_days_med={int(np.median(((ra!=0)&(rb!=0)).sum(1)))}")
for name in legs:
    pear = np.array([np.corrcoef(wk[name][k], wk_base)[0, 1] for k in range(30)])
    print(f"CORR_WEEKLY_VS_BASE472gross {name}@0.5% pearson_med={np.median(pear):.4f} p10={np.percentile(pear,10):.4f} p90={np.percentile(pear,90):.4f}")

# ---- combos equal-weight daily rebal (+bh sensitivity at 0.5%) ----
combos = {f"{a}+{b}": (a, b) for a, b in pairs}
combos["COLD62+W4+INC41"] = tuple(legs.keys())
combo_curves = {}
for cname, members in combos.items():
    w = 1.0/len(members)
    for ci_, c in enumerate(COSTS):
        r = sum(w*rets(legs[m][ci_]) for m in members)
        cur = np.cumprod(1+r, axis=1); combo_curves[(cname, ci_)] = cur
        print(f"COMBO {cname} rebal cost={c} {st(cur)} annvol_med={np.median(rets(cur).std(1,ddof=1)*np.sqrt(252)):.4f}")
    cur_bh = sum(w*legs[m][1] for m in members)
    print(f"COMBO {cname} bh cost=0.005 {st(cur_bh)}")
    # diversification vs legs at 0.5%
    cur = combo_curves[(cname, 1)]
    leg_mdd = [np.median(mdds(legs[m][1])) for m in members]
    leg_vol = [np.median(rets(legs[m][1]).std(1, ddof=1)) for m in members]
    print(f"DIVERS {cname}@0.5% mdd_combo_med={np.median(mdds(cur)):.4f} leg_mdd_meds={[round(x,4) for x in leg_mdd]} "
          f"avg_leg_mdd={np.mean(leg_mdd):.4f} shallower_than_avg={bool(np.median(mdds(cur))>np.mean(leg_mdd))} "
          f"shallower_than_all={bool(np.median(mdds(cur))>max(leg_mdd))} "
          f"vol_ratio_vs_avg_leg={np.median(rets(cur).std(1,ddof=1))/np.mean(leg_vol):.4f} "
          f"term_med={np.median(cur[:,-1]):.4f} leg_term_meds={[round(float(np.median(legs[m][1][:,-1])),4) for m in members]}")
def seg_factor(curves, d0, d1):
    idx = [i for i, x in enumerate(dts) if d0 <= x <= d1]
    base = curves[:, idx[0]-1] if idx[0] > 0 else np.ones(len(curves))
    seg = np.column_stack([base, curves[:, idx]]); pk = np.maximum.accumulate(seg, 1)
    return curves[:, idx[-1]]/base, (seg/pk-1).min(1)
for cname, members in combos.items():
    cur = combo_curves[(cname, 1)]
    for lab, d0, d1 in [("2021-23", "2021-01-01", "2023-12-31"), ("2024-26", "2024-01-01", "2026-11-30")] + \
                       [(str(y), f"{y}-01-01", f"{y}-12-31") for y in range(2021, 2027)]:
        f, mm = seg_factor(cur, d0, d1)
        lf = " ".join(f"{m}={np.median(seg_factor(legs[m][1],d0,d1)[0]):.4f}" for m in members)
        print(f"SEG {cname}@0.5% {lab} factor_med={np.median(f):.4f} p10={np.percentile(f,10):.4f} mdd_med={np.median(mm):.4f} legs {lf}")
for name in legs:
    cur = legs[name][1]
    for lab, d0, d1 in [("2021-23", "2021-01-01", "2023-12-31"), ("2024-26", "2024-01-01", "2026-11-30")] + \
                       [(str(y), f"{y}-01-01", f"{y}-12-31") for y in range(2021, 2027)]:
        f, mm = seg_factor(cur, d0, d1)
        print(f"SEG_LEG {name}@0.5% {lab} factor_med={np.median(f):.4f} mdd_med={np.median(mm):.4f}")
# weekly t: median curve vs base gross / base 0.5% / zero; legs too
def weekly_t(curves, lab):
    w = weekly(np.median(curves, 0, keepdims=True))[0]
    for nm, base in [("vsBASE472gross", wk_base), ("vsBASE472_0.5%", wk_base5), ("vs0", np.zeros_like(w))]:
        t, p = stats.ttest_1samp(w-base, 0)
        print(f"WEEKLYT {lab}@0.5% {nm} weeks={len(w)} mean_diff={np.mean(w-base):.6f} t={t:.2f} p={p:.4f} win={int(((w-base)>0).sum())}/{len(w)}")
for name in legs: weekly_t(legs[name][1], name)
for cname in combos: weekly_t(combo_curves[(cname, 1)], cname)
print("TRIALS 485: 3 frozen legs x3 costs; combos 4 equal-weight sets (3 pairs 50/50 + 1 triple 1/3) x3 costs rebal "
      "+ bh sensitivity at 0.5% only; no weight search, no parameter search; corr cuts (segment/year/down-week/daily) diagnostics. "
      "Legs themselves from full-sample-selected rules (62/W4/41 priors ~15k sets), combo not OOS evidence.")
print("NOTE rebal friction uncounted unverified; W4 auction fill/slippage unverified; 41 core bins (exercise/target) n=0 unverified, "
      "INC41 leg is draft-announcement baseline hold20 only; 41 exit no limit-down defer (original calibre) unverified impact; "
      "Cf split-adjusted only, dividend unverified. Combo research only, mutually exclusive with single-ticket rule, not recommended. Paper only, no orders.")
print("DONE 485")

#!/usr/bin/env python3
"""505 冷门池干净口径真滚动样本外: 前3年定参, 下1年检验, 三窗周t.

冻结规则(478干净口径)本身源于全样本筛选, 其逐年/分段独立重置只是伪OOS:
参数在看完全样本后定稿, 测试年数据参与过定稿, 不能称样本外.
真滚动做法(本脚本): 预先限定小网格 r20分位阈值{0.5,0.6,0.7} x
amt20分位阈值{0.15,0.2,0.25} x off60分位阈值{0.15,0.2,0.25} = 27组,
每窗只用训练3年(0.5%成本终值中位, 种子0..29)选参, 测试1年只测不选;
冻结参数(0.6,0.2,0.2)是网格内一格, 同窗对照其测试表现(伪OOS对照).
其余口径同478: 主板含退市, PIT isST, 上市>=120日, 价>=3, 近60日无|R|>25%;
信号s=t-1 elig[s]截面分位, 门above[s], t收盘买跳封涨停/停牌, 持10日, 8槽.
窗: 训2021-23测2024 / 训2022-24测2025 / 训2023-25测2026(至11-30).
周t: 测试年策略种子均值曲线(0.5%) vs 472基线(毛/0.5%)日对数收益ISO周聚合配对.
局限: 规则族与网格范围仍受历史全样本研究启发, 非纯净样本外; 成本外滑点未核实.
纸面研究, 不下单.
"""
import os, hashlib, datetime as dt, time, itertools
import numpy as np, pandas as pd
from scipy import stats
t0 = time.time()
W = os.path.expanduser("~/workspace/18w-work")
for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}", flush=True)
GRID_R, GRID_A, GRID_O = (0.5,0.6,0.7), (0.15,0.2,0.25), (0.15,0.2,0.25)
GRID = list(itertools.product(GRID_R, GRID_A, GRID_O)); FROZEN = (0.6,0.2,0.2)
print(f"TRIALS grid={len(GRID)} combos x3 train windows = {len(GRID)*3} train evals; "
      f"3 selected tests + 3 frozen tests; selection=train median terminal @0.5% seeds0..29, predeclared")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=False)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=False)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N}")
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, el):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o+0.5)/len(idx)
    return P_
pr, pa, po = pct(r20, elig), pct(amt20, elig), pct(off60, elig)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma20 = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma20
di = {x: i for i, x in enumerate(days)}
S, E = di["2021-01-04"], di["2026-11-30"]
gate = np.zeros(T, bool); gate[S:E] = above[S-1:E-1]
last_tr = np.where(traded.any(0), T-1-np.argmax(traded[::-1], 0), -1)
gone = main & (last_tr < E-20)
print(f"WINDOW {days[S]}..{days[E]} ndays={E-S+1} gate_above_s_days={int(above[S-1:E-1].sum())} "
      f"delist_proxy_gone={int(gone.sum())}/{int(main.sum())} (delisted vs long-suspension unverified)")

def make_cand(mask):
    cand = [None]*T; skip = denom = 0
    for t in range(S, E):
        if above[t-1]:
            b = mask[t-1] & traded[t]; denom += int(b.sum())
            idx = np.where(b & ~luS[t])[0]; skip += int(b.sum()-len(idx))
            if len(idx): cand[t] = idx
    return cand, denom, skip

def run_port(cand_, seeds, start, end, K=8, Hd=10, costs=(0.0025, 0.005, 0.01)):
    costs = np.array(costs); nc = len(costs)
    fin = np.zeros((len(seeds), nc)); mdd = np.zeros((len(seeds), nc)); ntr = np.zeros(len(seeds))
    curves = []; occ = np.zeros((len(seeds), end-start+1))
    for si, seed in enumerate(seeds):
        rng = np.random.default_rng(seed)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((end-start+1, nc)); tl = 0
        for t in range(start, end+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == end):
                    cap[j] *= (P[t, i]/P[ent[j], i] - costs); tl += 1; hold[j] = -1
            if t < end and gate[t] and cand_[t] is not None and len(cand_[t]):
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [int(i) for i in cand_[t] if i not in held]
                    if cl:
                        pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else list(cl)
                        for j, i in zip(free, pick):
                            hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
            occ[si, t-start] = sum(1 for h in hold if h >= 0)
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-start] = v.sum(0)
        fin[si] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[si] = (eq/pk-1).min(0)
        curves.append(eq); ntr[si] = tl
    return dict(fin=fin, mdd=mdd, ntr=ntr, curves=np.array(curves), occ=occ)

COSTS = ["0.25%", "0.5%", "1%"]
def summ(o, ci=1):
    f = o["fin"][:, ci]
    return (f"med={np.median(f):.4f} p10={np.percentile(f,10):.4f} p90={np.percentile(f,90):.4f} "
            f"mdd_med={np.median(o['mdd'][:,ci]):.4f} ntr_med={int(np.median(o['ntr']))} occ={o['occ'].mean():.2f}")

# 472 baseline daily (same as 478)
valid = np.isfinite(C) & (np.abs(R) <= 0.25)
elig_b = np.zeros_like(valid); elig_b[1:] = main & valid[:-1] & ~ISST[:-1] & (Cf[:-1] >= 3) & valid[1:]
cnt = elig_b.sum(1)
r_b = np.where(cnt > 0, np.where(elig_b, R, 0).sum(1)/np.maximum(cnt, 1), 0.0)
months = {}
for t in range(S, E):
    idx = np.where(elig_b[t])[0]; nxt = np.where(elig_b[t+1])[0]
    w = np.zeros(N); w[idx] = (1.0/len(idx))*(1+R[t, idx])/(1+r_b[t])
    tgt = np.zeros(N); tgt[nxt] = 1.0/len(nxt)
    months[days[t][:7]] = months.get(days[t][:7], 0.0) + 0.5*np.abs(w-tgt).sum()
def base_curve_win(start, end, rate):
    eq = np.ones(end-start+1); v = 1.0
    for i, t in enumerate(range(start, end+1)):
        v *= (1+r_b[t])
        if t == end or days[t+1][:7] != days[t][:7]: v *= (1-rate*months.get(days[t][:7], 0.0))
        eq[i] = v
    return eq
def weekly(dates, lr):
    out = {}
    for x, v in zip(dates, lr):
        kk = dt.date.fromisoformat(x).isocalendar()[:2]; out[kk] = out.get(kk, 0.0) + v
    return out

# funnel frozen + grid candidate scale
base = int(elig[S-1:E-1].sum())
print(f"FUNNEL elig_signal_stockdays={base} per_day={base/(E-S-1):.1f}")
cands = {}
for g in GRID:
    mask = elig & (pr > g[0]) & (pa <= g[1]) & (po <= g[2])
    cand, denom, skip = make_cand(mask); cands[g] = cand
    tot = sum(len(c) for c in cand if c is not None)
    print(f"FUNNEL grid r>{g[0]} a<={g[1]} o<={g[2]}: mask={int(mask[S-1:E-1].sum())} "
          f"per_day={mask[S-1:E-1].sum()/(E-S-1):.2f} cand={tot} denom={denom} skip={skip}")

def yr_range(y):
    s0 = S if y == 2021 else di[next(x for x in days if x >= f"{y}-01-01")]
    e0 = E if y == 2026 else max(i for i, x in enumerate(days) if x <= f"{y}-12-31")
    return s0, e0

WINDOWS = [(2021, 2024), (2022, 2025), (2023, 2026)]  # train start yr, test yr (train = 3y)
pooled_ex = {0.0: [], 0.005: []}; pooled_ex_frozen = {0.0: [], 0.005: []}
sel_test_med, fro_test_med = [], []
for tr_y, te_y in WINDOWS:
    tr_s, _ = yr_range(tr_y); _, tr_e = yr_range(tr_y+2)
    te_s, te_e = yr_range(te_y)
    print(f"\nWINDOW train {days[tr_s]}..{days[tr_e]} test {days[te_s]}..{days[te_e]}", flush=True)
    train_med = {}
    for g in GRID:
        o = run_port(cands[g], range(30), tr_s, tr_e)
        train_med[g] = float(np.median(o["fin"][:, 1]))
    ranked = sorted(train_med.items(), key=lambda kv: -kv[1])
    sel = ranked[0][0]
    fro_rank = [g for g, _ in ranked].index(FROZEN) + 1
    print(f"TRAIN ranked_top5 " + " | ".join(f"{g}={v:.4f}" for g, v in ranked[:5]))
    print(f"TRAIN ranked_bottom3 " + " | ".join(f"{g}={v:.4f}" for g, v in ranked[-3:]))
    print(f"SELECTED {sel} train_med@0.5%={train_med[sel]:.4f} | FROZEN {FROZEN} train_med={train_med[FROZEN]:.4f} rank={fro_rank}/{len(GRID)}")
    for lab, g, pool in (("SELECTED", sel, pooled_ex), ("FROZEN", FROZEN, pooled_ex_frozen)):
        o = run_port(cands[g], range(30), te_s, te_e)
        if lab == "SELECTED": sel_test_med.append(float(np.median(o["fin"][:, 1])))
        else: fro_test_med.append(float(np.median(o["fin"][:, 1])))
        print(f"TEST {te_y} {lab} {g}: " + " | ".join(f"{c} {summ(o,ci)}" for ci, c in enumerate(COSTS)), flush=True)
        dd = days[te_s+1:te_e+1]
        curves = o["curves"][:, :, 1]
        lr_seed = np.diff(np.log(np.maximum(curves, 1e-12)), axis=1)
        wk = np.array([list(weekly(dd, lr_seed[i]).values()) for i in range(lr_seed.shape[0])]).mean(0)
        for rate, blab in ((0.0, "BASE_gross"), (0.005, "BASE_0.5%")):
            eqb = base_curve_win(te_s, te_e, rate)
            wb = np.array(list(weekly(dd, np.diff(np.log(eqb))).values()))
            assert len(wb) == len(wk)
            ex = wk - wb; pool[rate].extend(ex.tolist())
            tt, pp = stats.ttest_1samp(ex, 0)
            print(f"WEEKLY test{te_y} {lab}@0.5% vs {blab}: base_term={eqb[-1]:.4f} n_weeks={len(wk)} "
                  f"excess_mean={ex.mean()*100:.4f}% excess_std={ex.std(ddof=1)*100:.4f}% t={tt:.2f} p={pp:.4f} win={int((ex>0).sum())}/{len(ex)}")
print(f"\nPOOLED_OOS selected_test_meds@0.5%={[round(x,4) for x in sel_test_med]} product={np.prod(sel_test_med):.4f}")
print(f"POOLED_PSEUDO frozen_test_meds@0.5%={[round(x,4) for x in fro_test_med]} product={np.prod(fro_test_med):.4f}")
for lab, pool in (("SELECTED_true_rolling", pooled_ex), ("FROZEN_pseudo", pooled_ex_frozen)):
    for rate, blab in ((0.0, "BASE_gross"), (0.005, "BASE_0.5%")):
        ex = np.array(pool[rate]); tt, pp = stats.ttest_1samp(ex, 0)
        print(f"WEEKLY_POOLED {lab}@0.5% vs {blab}: n_weeks={len(ex)} excess_mean={ex.mean()*100:.4f}% "
              f"excess_std={ex.std(ddof=1)*100:.4f}% t={tt:.2f} p={pp:.4f} win={int((ex>0).sum())}/{len(ex)}")
# frozen full/segments/yearly replication anchor for P2 (478 baseline, clean)
o = run_port(cands[FROZEN], range(30), S, E)
print("FROZEN_FULL " + " | ".join(f"{c} {summ(o,ci)}" for ci, c in enumerate(COSTS)))
for seg, a, b in (("2021-23", 2021, 2023), ("2024-26", 2024, 2026)):
    s0, _ = yr_range(a); _, e0 = yr_range(b)
    oo = run_port(cands[FROZEN], range(30), s0, e0)
    print(f"FROZEN_SEG {seg} " + " | ".join(f"{c} {summ(oo,ci)}" for ci, c in enumerate(COSTS)))
for y in range(2021, 2027):
    s0, e0 = yr_range(y)
    oo = run_port(cands[FROZEN], range(30), s0, e0)
    eqb = base_curve_win(s0, e0, 0.0)
    print(f"FROZEN_YEAR {y} {days[s0]}..{days[e0]} " + " | ".join(f"{c} {summ(oo,ci)}" for ci, c in enumerate(COSTS))
          + f" base_gross_term={eqb[-1]:.4f}")
eqb = base_curve_win(S, E, 0.0); eqb5 = base_curve_win(S, E, 0.005)
print(f"BASE472_FULL gross_term={eqb[-1]:.4f} term_0.5%={eqb5[-1]:.4f}")
print(f"NOTE grid/family informed by history, not pristine OOS; slippage beyond cost unverified; "
      f"Cf dividend unverified. Elapsed {time.time()-t0:.0f}s. Paper only, no orders.")
print("DONE")

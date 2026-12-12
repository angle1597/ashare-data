"""527 冷门池价格下限敏感: 阈值 2/3/5/8 元对比 (全列, 不选最优).

主口径 = 518 干净口径原样 (497/518: 主板, 真实ST剔除, nhist>=120, bad60==0,
r20分位>0.6 & amt20分位<=0.2 & off60分位<=0.2, 分位在elig内算, 门=主板等权>MA20
lag1, 信号s -> s+1收盘买 (封死涨停跳过), 持10交易日收盘卖 (停牌/跌停顺延),
K=8槽等权随机抽候选 seeds0..29, 往返成本0.25/0.5/1%每笔扣).
唯一变量: elig 价格下限 Cf>=thr, thr in {2,3,5,8}; 每档 elig 与三分位全重算.
thr=3 须复现 518 基线 0.5% 终值中位 1.9264.
注意 Cf 为复权价 (518 原口径), 非真实价; 479 已测复权/真实价 3/4/5.
诊断口径 (标注, 不作决策): 价格下限改用真实价 close_bs (前填) 同四档, 其余不变.
对照: 472 主板等权 (elig_b 含 Cf>=3, 月度换手成本) + 同 elig 随机抽样 (seeds1000..1029).
滚动样本外: 阈值预先给定不选参; 报 2024/2025/2026 各年独立终值 (前3年不作选择).
窗口 2021-01-04..2026-11-30. 纸面研究, 不下单.
"""
import os, hashlib, datetime as dt, time, warnings
import numpy as np, pandas as pd
from scipy import stats
warnings.filterwarnings("ignore")
t0 = time.time()
W = os.path.expanduser("~/workspace/18w-work")
for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}", flush=True)
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=False)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=False)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); RAW = bs["close_bs"].astype(float)
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N} C/RAW p10/50/90={np.nanpercentile(C/RAW,[10,50,90]).round(4)}")
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
RAWf = RAW.copy()
for t in range(1, T): RAWf[t] = np.where(np.isfinite(RAWf[t]) & (RAWf[t] > 0), RAWf[t], RAWf[t-1])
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
base_no_price = main & traded & (nhist >= 120) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, el):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o+0.5)/len(idx)
    return P_
def mask_of(el):
    return (el & (pct(r20, el) > 0.6)) & (el & (pct(amt20, el) <= 0.2)) & (el & (pct(off60, el) <= 0.2))
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); above = lvl > pd.Series(lvl).rolling(20).mean().values
di = {x: i for i, x in enumerate(days)}
S, E = di["2021-01-04"], di["2026-11-30"]
print(f"WINDOW {days[S]}..{days[E]} ndays={E-S+1} gate_above_s_days={int(above[S-1:E-1].sum())}")
last_tr = np.where(traded.any(0), T-1-np.argmax(traded[::-1], 0), -1)
gone = main & (last_tr < E-20)
print(f"DELIST_PROXY main_last_trade_before_{days[E-20]}={int(gone.sum())} of {int(main.sum())} (delisted vs long-suspension not distinguished, unverified)")

def cand_lists(mask, elig):
    cand = [None]*T; cand_rand = [None]*T; gate = np.zeros(T, bool)
    skip = denom = 0
    for t in range(S, E+1):
        gate[t] = above[t-1]
        if above[t-1]:
            b = mask[t-1] & traded[t]
            denom += int(b.sum()); skip += int(b.sum()-int((b & ~luS[t]).sum()))
            idx = np.where(b & ~luS[t])[0]
            if len(idx): cand[t] = idx
            ridx = np.where(elig[t-1] & traded[t] & ~luS[t])[0]
            if len(ridx): cand_rand[t] = ridx
    return cand, cand_rand, gate, skip, denom

def run_port(cand_, gate_, seeds, start, end, K=8, Hd=10, costs=(0.0025, 0.005, 0.01)):
    costs = np.array(costs); nc = len(costs)
    fin = np.zeros((len(seeds), nc)); mdd = np.zeros((len(seeds), nc)); ntr = np.zeros(len(seeds))
    curves = []; occ = np.zeros((len(seeds), end-start+1)); alltrades = []
    for si, seed in enumerate(seeds):
        rng = np.random.default_rng(seed)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((end-start+1, nc)); tl = 0; trades = []
        for t in range(start, end+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == end):
                    cap[j] *= (P[t, i]/P[ent[j], i] - costs); tl += 1
                    trades.append(dict(entry=ent[j], exit=t, sym=i)); hold[j] = -1
            if t < end and gate_[t] and cand_[t] is not None and len(cand_[t]):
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
        curves.append(eq); ntr[si] = tl; alltrades.append(trades)
    return dict(fin=fin, mdd=mdd, ntr=ntr, curves=np.array(curves), occ=occ, trades=alltrades)
COSTS = ["0.25%", "0.5%", "1%"]
def summ(o, ci):
    f = o["fin"][:, ci]
    return (f"med={np.median(f):.4f} p10={np.percentile(f,10):.4f} p90={np.percentile(f,90):.4f} "
            f"mdd_med={np.median(o['mdd'][:,ci]):.4f} ntr_med={int(np.median(o['ntr']))}")
def seg_bounds(a, b):
    return di[next(x for x in days if x >= a)], max(i for i, x in enumerate(days) if x <= b)
# 472 baseline (518 verbatim, Cf>=3 elig_b, monthly turnover cost)
valid = np.isfinite(C) & (np.abs(R) <= 0.25)
elig_b = np.zeros_like(valid); elig_b[1:] = main & valid[:-1] & ~ISST[:-1] & (Cf[:-1] >= 3) & valid[1:]
cnt = elig_b.sum(1)
r_b = np.where(cnt > 0, np.where(elig_b, R, 0).sum(1)/np.maximum(cnt, 1), 0.0)
months = {}
for t in range(S, E):
    idx = np.where(elig_b[t])[0]; nxt = np.where(elig_b[t+1])[0]
    if not len(idx) or not len(nxt): continue
    w = np.zeros(N); w[idx] = (1.0/len(idx))*(1+R[t, idx])/(1+r_b[t])
    tgt = np.zeros(N); tgt[nxt] = 1.0/len(nxt)
    months[days[t][:7]] = months.get(days[t][:7], 0.0) + 0.5*np.abs(w-tgt).sum()
def base_curve(rate, start=S, end=E):
    eq = np.ones(end-start+1); v = 1.0
    for i, t in enumerate(range(start, end+1)):
        v *= (1+r_b[t])
        if t == end or days[t+1][:7] != days[t][:7]: v *= (1-rate*months.get(days[t][:7], 0.0))
        eq[i] = v
    return eq
yrs = np.array([int(x[:4]) for x in days])
for rate, lab in ((0.0, "gross"), (0.0025, "0.25%"), (0.005, "0.5%"), (0.01, "1%")):
    eq = base_curve(rate); pk = np.maximum.accumulate(eq); s1 = eq[di["2023-12-29"]-S]
    yr = " ".join(f"y{y}={np.prod(1+r_b[(yrs==y)&(np.arange(T)>=S)&(np.arange(T)<=E)]):.4f}" for y in range(2021, 2027)) if rate == 0 else ""
    print(f"BASE472 cost={lab} term={eq[-1]:.4f} mdd={(eq/pk-1).min():.4f} seg21-23={s1:.4f} seg24-26={eq[-1]/s1:.4f} {yr}")
def weekly_map(dates, lr):
    out = {}
    for x, v in zip(dates, lr):
        kk = dt.date.fromisoformat(x).isocalendar()[:2]; out[kk] = out.get(kk, 0.0)+v
    return out
def wk_seedmean(curves_ci):
    lr = np.diff(np.log(np.maximum(curves_ci, 1e-12)), axis=1)
    wk = np.array([list(weekly_map(days[S+1:E+1], lr[i]).values()) for i in range(lr.shape[0])])
    return wk.mean(0)
def wk_base(rate):
    lr = np.diff(np.log(base_curve(rate)))
    return np.array(list(weekly_map(days[S+1:E+1], lr).values()))
def tline(label, ex):
    tt, pp = stats.ttest_1samp(ex, 0)
    print(f"{label}: n={len(ex)} excess_mean={ex.mean()*100:.4f}% excess_std={ex.std(ddof=1)*100:.4f}% t={tt:.2f} p={pp:.4f} win={int((ex>0).sum())}/{len(ex)}")

THRS = (2, 3, 5, 8)
print(f"TRIALS primary Cf floor x{len(THRS)} + diagnostic RAW floor x{len(THRS)} = {2*len(THRS)} variants (x3 costs, segments/years/rolling not new trials); "
      f"479 already tested 3/4/5 both price types; prior selection ~15000 sets behind 62; no optimum selected here")
results = {}
for kind, parr in (("CF", Cf), ("RAW", RAWf)):
    anchor_mask = mask_of(base_no_price & (parr >= 3))
    for thr in THRS:
        elig = base_no_price & (parr >= thr)
        mask = anchor_mask if thr == 3 else mask_of(elig)
        cand, cand_rand, gate, skip, denom = cand_lists(mask, elig)
        tot = sum(len(cand[t]) for t in range(S, E) if cand[t] is not None)
        inter = int((mask[S-1:E-1] & anchor_mask[S-1:E-1]).sum()); union = int((mask[S-1:E-1] | anchor_mask[S-1:E-1]).sum())
        # candidate price composition on signal days (gate-open denom cells)
        sig = mask[S-1:E-1] & np.repeat(above[S-1:E-1, None], N, 1)
        cp = parr[S-1:E-1][sig]
        bands = " ".join(f"[{a},{b})={np.mean((cp>=a)&(cp<b)):.4f}" for a, b in ((0,2),(2,3),(3,5),(5,8),(8,1e9)))
        print(f"FUNNEL {kind}>={thr} elig_med_per_day={int(np.median(elig[S-1:E-1].sum(1)))} mask_cells={int(mask[S-1:E-1].sum())} "
              f"cand_total={tot} denom={denom} skip={skip} skip_rate={skip/max(denom,1):.4f} "
              f"zero_mask_signal_days={int((mask[S-1:E-1].sum(1)==0).sum())}/{E-S-1} jaccard_vs_{kind}3={inter/max(union,1):.4f} "
              f"cand_price_bands {bands} cand_from_gone={sum(int(gone[cand[t]].sum()) for t in range(S,E) if cand[t] is not None)}", flush=True)
        full = run_port(cand, gate, range(30), S, E)
        for ci, c in enumerate(COSTS):
            print(f"FULL {kind}>={thr} cost={c}: {summ(full,ci)} occ_mean={full['occ'].mean():.2f}", flush=True)
        rand = run_port(cand_rand, gate, range(1000, 1030), S, E)
        for ci, c in enumerate(COSTS):
            print(f"RANDOM_ELIG {kind}>={thr} cost={c}: {summ(rand,ci)} occ_mean={rand['occ'].mean():.2f}", flush=True)
        wk = wk_seedmean(full["curves"][:, :, 1]); wk_rand = wk_seedmean(rand["curves"][:, :, 1])
        for lab, wb in (("BASE_gross", wk_base(0.0)), ("BASE_0.5%", wk_base(0.005)), ("RANDOM_0.5%", wk_rand)):
            print(f"WEEKLY {kind}>={thr}@0.5% vs {lab} strat_wk_mean={wk.mean()*100:.4f}% ctrl_wk_mean={wb.mean()*100:.4f}%")
            tline(f"WEEKLY {kind}>={thr}@0.5% vs {lab}", wk-wb)
        all_e = [tr["entry"] for trs in full["trades"] for tr in trs]
        print(f"TRADES {kind}>={thr} total_all_seeds={len(all_e)} per_seed_med={int(np.median(full['ntr']))} "
              f"entry_weeks_unique={len(set(dt.date.fromisoformat(days[t]).isocalendar()[:2] for t in all_e))}")
        for seg, a, b in (("2021-23", "2021-01-04", "2023-12-29"), ("2024-26", "2024-01-02", "2026-11-30")):
            s0, e0 = seg_bounds(a, b); o = run_port(cand, gate, range(30), s0, e0)
            print(f"SEGMENT {kind}>={thr} {seg} {days[s0]}..{days[e0]} standalone: " +
                  " | ".join(f"{c} {summ(o,ci)}" for ci, c in enumerate(COSTS)))
        yr_med = {}
        for y in range(2021, 2027):
            s0, e0 = seg_bounds(f"{y}-01-01", f"{y}-12-31"); s0 = max(s0, S); e0 = min(e0, E)
            o = run_port(cand, gate, range(30), s0, e0)
            yr_med[y] = float(np.median(o["fin"][:, 1]))
            print(f"YEAR {kind}>={thr} {y} {days[s0]}..{days[e0]} standalone: " +
                  " | ".join(f"{c} {summ(o,ci)}" for ci, c in enumerate(COSTS)) + f" occ={o['occ'].mean():.2f}", flush=True)
        roll = yr_med[2024]*yr_med[2025]*yr_med[2026]
        print(f"ROLLING_OOS_FIXED {kind}>={thr} no_param_selection test2024={yr_med[2024]:.4f} test2025={yr_med[2025]:.4f} "
              f"test2026={yr_med[2026]:.4f} product={roll:.4f} (each standalone @0.5%, prior-3y not used to choose)")
        results[(kind, thr)] = dict(wk=wk, med05=float(np.median(full["fin"][:, 1])))
# paired weekly diff vs floor=3 within each price type (seed-mean curves, descriptive)
for kind in ("CF", "RAW"):
    for thr in THRS:
        if thr == 3: continue
        tline(f"PAIRED_WEEKLY {kind}>={thr} minus {kind}>=3 @0.5%",
              results[(kind, thr)]["wk"] - results[(kind, 3)]["wk"])
print(f"REPRO_CHECK CF>=3 med@0.5%={results[('CF',3)]['med05']:.4f} target518=1.9264 diff={results[('CF',3)]['med05']-1.9264:+.4f}")
print("NOTE Cf=adjusted price (518 calibre), RAW=close_bs forward-filled real price; dividend unverified; "
      "slippage beyond flat cost unverified, esp. low-price thin names; overlapping holds not independent, weekly t on seed-mean log curve; "
      "all thresholds listed, none selected as optimum; paper only, no orders.")
print(f"Elapsed {time.time()-t0:.0f}s"); print("DONE")

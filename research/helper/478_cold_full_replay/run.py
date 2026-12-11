#!/usr/bin/env python3
"""478 冷门池全历史回放 (2021-2026, 含退市, 三档成本, 两段, 对照472主板等权).

定稿规则 = 62 D+门 lag1, 引擎复用 348_entry_price/run.py (同宇宙/漏斗/组合):
  主板600/601/603/605/000/001/002/003 含退市, PIT逐日isST剔除, 上市>=120日,
  价>=3, 近60日无|R|>25%; 信号日s=t-1: r20分位>0.6 & amt20分位<=0.2 &
  off60分位<=0.2 (elig[s]内截面分位); 8槽等权, 持10交易日, 种子0..29,
  往返成本0.25/0.5/1%逐笔扣, 窗口2021-01-04..2026-11-30.
干净口径 (headline, 348/384修正): 门 above[s] (等权水平[s]>20日均线[s],
  只用信号日收盘已知信息), t=s+1收盘买, 跳t日封涨停luS[t] (收盘时点可知、
  封板买不进, 384判定方向保守) 与停牌; 不查elig[t].
旧锚 ANCHOR (仅诊断, 不可执行, 不作headline): 门above[t]+elig[t]+t收盘买,
  即348/384同日错位口径, 应复现62的2.535@0.5%.
对照组 = 472 PIT规范主板等权: elig_b[t]=主板&valid[t-1]&非ST[t-1]&Cf[t-1]>=3
  &valid[t], 日等权再平衡; 成本按472月度单向换手法. 应复现毛1.3380/0.5%1.2434.
  策略首日S收盘才入场, 故另报基线剔首日(S+1..E)对齐版作同窗比; 逐周配对
  用S+1..E日对数收益按ISO周聚合 (策略种子均值曲线 vs 基线毛/0.5%成本曲线).
两段/逐年 = 独立重置 (伪OOS, 参数全样本选定). 无参数搜索: 1干净口径+1诊断锚
  x3成本. 纸面研究, 不下单; 成本外滑点未核实.
"""
import os, hashlib, datetime as dt, time, math
import numpy as np, pandas as pd
from scipy import stats
t0 = time.time()
W = os.path.expanduser("~/workspace/18w-work")
for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}", flush=True)
print("TRIALS 1 clean calibre + 1 diagnostic anchor, x3 costs, no search/selection")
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
G = [elig & (pr > 0.6), elig & (pa <= 0.2), elig & (po <= 0.2)]
mask = G[0] & G[1] & G[2]
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma20 = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma20
di = {x: i for i, x in enumerate(days)}
S, E = di["2021-01-04"], di["2026-11-30"]
print(f"WINDOW {days[S]}..{days[E]} ndays={E-S+1} gate_above_s_days={int(above[S-1:E-1].sum())} gate_above_t_days={int(above[S:E].sum())}")
# funnel (signal days S-1..E-2 for entries S..E-1)
base = int(elig[S-1:E-1].sum())
print(f"FUNNEL elig_signal_stockdays={base} per_day={base/(E-S-1):.1f}")
for i, nm in enumerate(["G1_r20>0.6", "G2_amt20<=0.2", "G3_off60<=0.2"]):
    pas = int(G[i][S-1:E-1].sum()); print(f"FUNNEL {nm} pass={pas} share={pas/base:.4f}")
print(f"FUNNEL mask={int(mask[S-1:E-1].sum())} per_day={mask[S-1:E-1].sum()/(E-S-1):.2f} zero_cand_signal_days={int((mask[S-1:E-1].sum(1)==0).sum())}/{E-S-1}")
# delisted proxy: last traded day well before panel end (退市/长停未区分, 未核实)
last_tr = np.where(traded.any(0), T-1-np.argmax(traded[::-1], 0), -1)
gone = main & (last_tr < E-20)
print(f"DELIST_PROXY main_syms_last_trade_before_{days[E-20]}={int(gone.sum())} of {int(main.sum())} (delisted vs long-suspension not distinguished, unverified)")

cand = {"CLEAN": [None]*T, "ANCHOR": [None]*T}
gate = {"CLEAN": np.zeros(T, bool), "ANCHOR": above.copy()}
gate["CLEAN"][S:E] = above[S-1:E-1]
skip = {"CLEAN": 0, "ANCHOR": 0}; denom = {"CLEAN": 0, "ANCHOR": 0}
for t in range(S, E):
    if above[t-1]:
        b = mask[t-1] & traded[t]; denom["CLEAN"] += int(b.sum())
        idx = np.where(b & ~luS[t])[0]; skip["CLEAN"] += int(b.sum()-len(idx))
        if len(idx): cand["CLEAN"][t] = idx
    if above[t]:
        b = mask[t-1]; denom["ANCHOR"] += int(b.sum())
        idx = np.where(b & traded[t] & ~luS[t] & elig[t])[0]; skip["ANCHOR"] += int(b.sum()-len(idx))
        if len(idx): cand["ANCHOR"][t] = idx
for k in cand:
    tot = sum(len(c) for c in cand[k] if c is not None)
    gcells = sum(int(gone[c].sum()) for c in cand[k] if c is not None)
    print(f"FUNNEL {k} cand_total={tot} denom={denom[k]} skip={skip[k]} skip_rate={skip[k]/max(denom[k],1):.4f} cand_from_gone_syms={gcells}")

def run_port(cand_, gate_, seeds, start=S, end=E, K=8, Hd=10, costs=(0.0, 0.0025, 0.005, 0.01)):
    costs = np.array(costs); nc = len(costs)
    fin = np.zeros((len(seeds), nc)); mdd = np.zeros((len(seeds), nc)); ntr = np.zeros(len(seeds))
    curves = []; occ = np.zeros((len(seeds), end-start+1)); picks = []
    for si, seed in enumerate(seeds):
        rng = np.random.default_rng(seed)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((end-start+1, nc)); tl = 0
        for t in range(start, end+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == end):
                    cap[j] *= (P[t, i]/P[ent[j], i] - costs); tl += 1; hold[j] = -1
            if t < end and gate_[t] and cand_[t] is not None and len(cand_[t]):
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [int(i) for i in cand_[t] if i not in held]
                    if cl:
                        pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else list(cl)
                        for j, i in zip(free, pick):
                            hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
                            if start == S and end == E: picks.append(int(i))
            occ[si, t-start] = sum(1 for h in hold if h >= 0)
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-start] = v.sum(0)
        fin[si] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[si] = (eq/pk-1).min(0)
        curves.append(eq); ntr[si] = tl
    return dict(fin=fin, mdd=mdd, ntr=ntr, curves=np.array(curves), occ=occ, picks=picks)

COSTS = ["0%", "0.25%", "0.5%", "1%"]
def summ(o, ci):
    f = o["fin"][:, ci]
    return (f"med={np.median(f):.4f} p10={np.percentile(f,10):.4f} p90={np.percentile(f,90):.4f} "
            f"mdd_med={np.median(o['mdd'][:,ci]):.4f} ntr_med={int(np.median(o['ntr']))}")
full = {}
for k in ["CLEAN", "ANCHOR"]:
    o = run_port(cand[k], gate[k], range(30)); full[k] = o
    for ci, c in enumerate(COSTS):
        print(f"FULL {k} cost={c}: {summ(o,ci)} occ_mean={o['occ'].mean():.2f}", flush=True)
    pk = np.array(o["picks"])
    if len(pk):
        print(f"PICKS {k} total_all_seeds={len(pk)} unique_syms={len(np.unique(pk))} picks_from_gone_syms={int(gone[pk].sum())} unique_gone_syms={len(np.unique(pk[gone[pk]])) if gone[pk].any() else 0}")
for seg, a, b in (("2021-23", "2021-01-04", "2023-12-29"), ("2024-26", "2024-01-02", "2026-11-30")):
    s0 = di[next(x for x in days if x >= a)]; e0 = max(i for i, x in enumerate(days) if x <= b)
    for k in ["CLEAN", "ANCHOR"]:
        o = run_port(cand[k], gate[k], range(30), start=s0, end=e0)
        print(f"SEGMENT {seg} {k} standalone: " + " | ".join(f"{c} {summ(o,ci)}" for ci, c in enumerate(COSTS)))
for y in range(2021, 2027):
    s0 = S if y == 2021 else di[next(x for x in days if x >= f"{y}-01-01")]
    e0 = E if y == 2026 else max(i for i, x in enumerate(days) if x <= f"{y}-12-31")
    o = run_port(cand["CLEAN"], gate["CLEAN"], range(30), start=s0, end=e0)
    print(f"YEAR {y} {days[s0]}..{days[e0]} CLEAN: " + " | ".join(f"{c} {summ(o,ci)}" for ci, c in enumerate(COSTS)) + f" occ={o['occ'].mean():.2f}", flush=True)

# ---- 472 canonical baseline (same data, in-script) ----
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
def base_curve(rate):
    eq = np.ones(E-S+1); v = 1.0
    for i, t in enumerate(range(S, E+1)):
        v *= (1+r_b[t])
        if t == E or days[t+1][:7] != days[t][:7]: v *= (1-rate*months.get(days[t][:7], 0.0))
        eq[i] = v
    return eq
yrs = np.array([int(x[:4]) for x in days])
for rate, lab in ((0.0, "gross"), (0.0025, "0.25%"), (0.005, "0.5%"), (0.01, "1%")):
    eq = base_curve(rate); pk = np.maximum.accumulate(eq)
    s1 = eq[di["2023-12-29"]-S]; 
    yr = " ".join(f"y{y}={np.prod(1+r_b[(yrs==y)&(np.arange(T)>=S)&(np.arange(T)<=E)]):.4f}" for y in range(2021, 2027)) if rate == 0 else ""
    print(f"BASE472 cost={lab} term={eq[-1]:.4f} mdd={(eq/pk-1).min():.4f} seg21-23={s1:.4f} seg24-26={eq[-1]/s1:.4f} "
          f"term_excl_first_day={eq[-1]/eq[0]:.4f} {yr}")
print(f"BASE472 turnover_oneway_total={sum(months.values()):.4f} months={len(months)} elig_stockdays={int(cnt[S:E+1].sum())} per_day={cnt[S:E+1].mean():.1f}")

# ---- weekly paired replay: strategy (seed-mean, 0.5%) vs baseline, days S+1..E ----
def weekly_from_daily_log(dates, lr):
    out = {}
    for x, v in zip(dates, lr):
        kk = dt.date.fromisoformat(x).isocalendar()[:2]; out[kk] = out.get(kk, 0.0) + v
    return out
dd = days[S+1:E+1]
for k in ["CLEAN", "ANCHOR"]:
    curves = full[k]["curves"][:, :, 2]  # 0.5%
    lr_seed = np.diff(np.log(np.maximum(curves, 1e-12)), axis=1)  # days S+1..E
    wk_seed = np.array([list(weekly_from_daily_log(dd, lr_seed[i]).values()) for i in range(lr_seed.shape[0])])
    wk = wk_seed.mean(0)
    for rate, lab in ((0.0, "BASE_gross"), (0.005, "BASE_0.5%")):
        eq = base_curve(rate); lr_b = np.diff(np.log(eq))
        wb = np.array(list(weekly_from_daily_log(dd, lr_b).values()))
        assert len(wb) == len(wk)
        ex = wk - wb; tt, pp = stats.ttest_1samp(ex, 0)
        print(f"WEEKLY {k}@0.5% vs {lab}: n_weeks={len(wk)} strat_wk_mean={wk.mean()*100:.4f}% base_wk_mean={wb.mean()*100:.4f}% "
              f"excess_mean={ex.mean()*100:.4f}% excess_std={ex.std(ddof=1)*100:.4f}% t={tt:.2f} p={pp:.4f} win_weeks={int((ex>0).sum())}/{len(ex)}")
        # segment weekly excess
        keys = list(weekly_from_daily_log(dd, lr_b).keys())
        for seg, yrs_ in (("2021-23", (2021, 2022, 2023)), ("2024-26", (2024, 2025, 2026))):
            sel = np.array([kk[0] in yrs_ for kk in keys])
            tt2, pp2 = stats.ttest_1samp(ex[sel], 0)
            print(f"WEEKLY_SEG {k}@0.5% vs {lab} {seg}: n={int(sel.sum())} excess_mean={ex[sel].mean()*100:.4f}% t={tt2:.2f} p={pp2:.4f} win={int((ex[sel]>0).sum())}/{int(sel.sum())}")
print(f"NOTE anchor=348/384 same-day misalignment, diagnostic only, NOT headline; clean gate uses signal-day close. "
      f"Yearly/segment standalone=pseudo-OOS. Slippage beyond cost unverified; Cf split-adjusted only (dividend unverified, cf 387). "
      f"Elapsed {time.time()-t0:.0f}s. Paper only, no orders.")
print("DONE")

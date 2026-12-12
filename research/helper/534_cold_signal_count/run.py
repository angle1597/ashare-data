"""534 冷门池信号拥挤度: 同日信号数多/少收益差异 + 大盘急跌日表现.

基线 = 518/497 干净口径原样 (62 定稿 D+门 lag1, 全窗 0.5% 终值中位 1.9264), 不改规则.
预先固定 (跑前写死, 不看结果调):
  同日信号数 = 入场日 t 的干净候选数 count[t] (信号 s=t-1, 门开且剔 t 日封涨停/停牌后);
    分档 1-2 / 3-5 / 6-10 / 11-20 / 21+ 五档全列; 篮子层另加聚合 1-5 / 11+ 两臂对照.
  大盘急跌 = 主板等权日收益 mret (主板可交易股 Rc 均值, |R|>25% 置 0) <= -1% / -2% / -3%
    三阈值全列, 分别按信号日 s 与入场日 t 两种时点 (均在入场收盘前已知, 可交易信息);
    篮子层只用 -2% 一档 (急跌/非急跌 x 两时点 = 4 臂), 避免阈值扫参.
事件层 (全部干净候选逐个等权, 重叠不独立) 与篮子层 (8 槽 30 种子组合) 分开报.
"""
import os, hashlib, datetime as dt, time
import numpy as np, pandas as pd
from scipy import stats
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
ISST = bs["isST"].astype(bool)
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N}")
print("PREFIXED count_bins=1-2,3-5,6-10,11-20,21+ basket_agg=1-5,11+ crash_mret<=-1%,-2%,-3% timings=signal_s,entry_t basket_crash=-2%only")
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
mask = (elig & (pr > 0.6)) & (elig & (pa <= 0.2)) & (elig & (po <= 0.2))
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma20 = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma20
di = {x: i for i, x in enumerate(days)}
S, E = di["2021-01-04"], di["2026-11-30"]
print(f"WINDOW {days[S]}..{days[E]} ndays={E-S+1} gate_above_s_days={int(above[S-1:E-1].sum())}")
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
count = np.array([len(cand[t]) if cand[t] is not None else 0 for t in range(T)])
tot = int(count[S:E].sum()); cand_days = int((count[S:E] > 0).sum())
print(f"FUNNEL elig_signal_stockdays={int(elig[S-1:E-1].sum())} mask={int(mask[S-1:E-1].sum())} zero_mask_signal_days={int((mask[S-1:E-1].sum(1)==0).sum())}/{E-S-1}")
print(f"FUNNEL CLEAN cand_total={tot} denom={denom} skip={skip} skip_rate={skip/max(denom,1):.4f} cand_days={cand_days} gate_open_entry_days={int(gate[S:E].sum())}")
last_tr = np.where(traded.any(0), T-1-np.argmax(traded[::-1], 0), -1)
gone = main & (last_tr < E-20)
print(f"DELIST_PROXY main_last_trade_before_{days[E-20]}={int(gone.sum())} of {int(main.sum())} (delisted vs long-suspension not distinguished, unverified) cand_from_gone={sum(int(gone[cand[t]].sum()) for t in range(S,E) if cand[t] is not None)}")
# count distribution
cd = count[S:E][count[S:E] > 0]; gd = count[S:E][gate[S:E]]
print(f"COUNT_DIST cand_days_only n={len(cd)} mean={cd.mean():.4f} med={np.median(cd):.1f} p10={np.percentile(cd,10):.1f} p90={np.percentile(cd,90):.1f} max={cd.max()} "
      f"gate_open_days_incl_zero n={len(gd)} zero_share={float((gd==0).mean()):.4f} mean={gd.mean():.4f}")
BINS = [("1-2", 1, 2), ("3-5", 3, 5), ("6-10", 6, 10), ("11-20", 11, 20), ("21+", 21, 10**9)]
for lab, lo, hi in BINS:
    sel = (count[S:E] >= lo) & (count[S:E] <= hi)
    print(f"COUNT_BIN_DAYS {lab} days={int(sel.sum())} cand={int(count[S:E][sel].sum())} cand_share={count[S:E][sel].sum()/tot:.4f}")
for thr in (-0.01, -0.02, -0.03):
    for lab, arr in (("signal_s", mret[S-1:E-1]), ("entry_t", mret[S:E])):
        print(f"CRASH_DAYS thr={thr:.2f} timing={lab} crash_days_window={int((arr<=thr).sum())}/{len(arr)} "
              f"crash_cand_days={int(((arr<=thr)&(count[S:E]>0)).sum())} crash_cand={int(count[S:E][arr<=thr].sum())}")
print(f"MRET window mean={mret[S:E].mean()*100:.4f}% std={mret[S:E].std(ddof=1)*100:.4f}% min={mret[S:E].min()*100:.4f}% ({days[S+int(np.argmin(mret[S:E]))]}) "
      f"spearman_count_vs_mret_entry={stats.spearmanr(count[S:E][count[S:E]>0], mret[S:E][count[S:E]>0]).statistic:.4f} "
      f"spearman_count_vs_mret_signal={stats.spearmanr(count[S:E][count[S:E]>0], mret[S-1:E-1][count[S:E]>0]).statistic:.4f}")

def run_port(cand_, seeds, start=S, end=E, K=8, Hd=10, costs=(0.0, 0.0025, 0.005, 0.01)):
    costs = np.array(costs); nc = len(costs)
    fin = np.zeros((len(seeds), nc)); mdd = np.zeros((len(seeds), nc)); ntr = np.zeros(len(seeds))
    curves = []; occ = np.zeros((len(seeds), end-start+1))
    for si, seed in enumerate(seeds):
        rng = np.random.default_rng(seed)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K; alloc = [None]*K
        eq = np.zeros((end-start+1, nc)); tl = 0
        for t in range(start, end+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == end):
                    cap[j] = alloc[j]*(P[t, i]/P[ent[j], i] - costs); tl += 1; hold[j] = -1; alloc[j] = None
            if t < end and gate[t] and cand_[t] is not None and len(cand_[t]):
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [int(i) for i in cand_[t] if i not in held]
                    if cl:
                        pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else list(cl)
                        for j, i in zip(free, pick):
                            hold[j] = int(i); ent[j] = t; exd[j] = t+Hd; alloc[j] = cap[j].copy()
            occ[si, t-start] = sum(1 for h in hold if h >= 0)
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = alloc[j]*P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-start] = v.sum(0)
        fin[si] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[si] = (eq/pk-1).min(0)
        curves.append(eq); ntr[si] = tl
    return dict(fin=fin, mdd=mdd, ntr=ntr, curves=np.array(curves), occ=occ)
COSTS = ["0%", "0.25%", "0.5%", "1%"]
def summ(o, ci):
    f = o["fin"][:, ci]
    return (f"med={np.median(f):.4f} p10={np.percentile(f,10):.4f} p90={np.percentile(f,90):.4f} "
            f"mdd_med={np.median(o['mdd'][:,ci]):.4f} ntr_med={int(np.median(o['ntr']))}")
def filt(cond):
    return [cand[t] if (cand[t] is not None and cond(t)) else None for t in range(T)]
arms = [("BASE_all", cand, range(30))]
for lab, lo, hi in BINS:
    arms.append((f"CNT_{lab}", filt(lambda t, lo=lo, hi=hi: lo <= count[t] <= hi), range(30)))
arms += [("CNT_1-5", filt(lambda t: 1 <= count[t] <= 5), range(30)),
         ("CNT_11+", filt(lambda t: count[t] >= 11), range(30)),
         ("SIGCRASH2", filt(lambda t: mret[t-1] <= -0.02), range(30)),
         ("SIGNONCRASH2", filt(lambda t: mret[t-1] > -0.02), range(30)),
         ("ENTCRASH2", filt(lambda t: mret[t] <= -0.02), range(30)),
         ("ENTNONCRASH2", filt(lambda t: mret[t] > -0.02), range(30)),
         ("RAND_elig", cand_rand, range(1000, 1030))]
# 472 baseline
valid = np.isfinite(C) & (np.abs(R) <= 0.25)
elig_b = np.zeros_like(valid); elig_b[1:] = main & valid[:-1] & ~ISST[:-1] & (Cf[:-1] >= 3) & valid[1:]
cntb = elig_b.sum(1); r_b = np.where(cntb > 0, np.where(elig_b, R, 0).sum(1)/np.maximum(cntb, 1), 0.0)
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
for rate, lab in ((0.0, "gross"), (0.0025, "0.25%"), (0.005, "0.5%"), (0.01, "1%")):
    eq = base_curve(rate); pk = np.maximum.accumulate(eq); s1 = eq[di["2023-12-29"]-S]
    print(f"BASE472 cost={lab} term={eq[-1]:.4f} mdd={(eq/pk-1).min():.4f} seg21-23={s1:.4f} seg24-26={eq[-1]/s1:.4f}")
def weekly_vals(dates, lr):
    out = {}
    for x, v in zip(dates, lr):
        kk = dt.date.fromisoformat(x).isocalendar()[:2]; out[kk] = out.get(kk, 0.0)+v
    return np.array(list(out.values()))
dd = days[S+1:E+1]
wb_gross = weekly_vals(dd, np.diff(np.log(base_curve(0.0))))
def wk_of(o):
    curves = o["curves"][:, :, 2]; lr = np.diff(np.log(np.maximum(curves, 1e-12)), axis=1)
    return np.array([weekly_vals(dd, lr[i]) for i in range(lr.shape[0])]).mean(0)
print("TRIALS 534: count 5 bins + 2 agg + crash 3 thr x 2 timings (event) + basket crash -2% 4 arms + BASE + RAND; "
      "all thresholds/bins prefixed above, no search; prior family ~15000 sets; picking best bin post hoc is selection")
wks = {}
for lab, c_, seeds in arms:
    o = run_port(c_, seeds)
    for ci, c in enumerate(COSTS):
        print(f"FULL {lab} cost={c}: {summ(o,ci)} occ_mean={o['occ'].mean():.2f}", flush=True)
    wks[lab] = wk_of(o)
for lab, c_, seeds in arms:
    refs = [(wb_gross, "BASE472_gross")]
    if lab != "BASE_all": refs.append((wks["BASE_all"], "BASE_all"))
    if lab != "RAND_elig": refs.append((wks["RAND_elig"], "RAND_elig"))
    for ref_wk, rlab in refs:
        ex = wks[lab]-ref_wk; tt, pp = stats.ttest_1samp(ex, 0)
        print(f"WEEKLY {lab}@0.5% vs {rlab}: n={len(ex)} excess={ex.mean()*100:.4f}%/wk t={tt:.2f} p={pp:.4f} win={int((ex>0).sum())}/{len(ex)}")
for a_, b_ in [("CNT_11+", "CNT_1-5"), ("CNT_21+", "CNT_1-2"), ("SIGCRASH2", "SIGNONCRASH2"), ("ENTCRASH2", "ENTNONCRASH2")]:
    ex = wks[a_]-wks[b_]; tt, pp = stats.ttest_1samp(ex, 0)
    print(f"WEEKLY_DIFF {a_}-{b_}@0.5%: excess={ex.mean()*100:.4f}%/wk t={tt:.2f} p={pp:.4f} win={int((ex>0).sum())}/{len(ex)}")
# segments / years for BASE + agg arms only (basket layer)
def seg_year(label, c_):
    for seg, a, b in (("2021-23", "2021-01-04", "2023-12-29"), ("2024-26", "2024-01-02", "2026-11-30")):
        s0 = di[next(x for x in days if x >= a)]; e0 = max(i for i, x in enumerate(days) if x <= b)
        o = run_port(c_, range(30), start=s0, end=e0)
        print(f"SEGMENT {seg} {label} standalone: " + " | ".join(f"{c} {summ(o,ci)}" for ci, c in enumerate(COSTS)), flush=True)
    for y in range(2021, 2027):
        s0 = S if y == 2021 else di[next(x for x in days if x >= f"{y}-01-01")]
        e0 = E if y == 2026 else max(i for i, x in enumerate(days) if x <= f"{y}-12-31")
        o = run_port(c_, range(30), start=s0, end=e0)
        print(f"YEAR {y} {days[s0]}..{days[e0]} {label}: " + " | ".join(f"{c} {summ(o,ci)}" for ci, c in enumerate(COSTS)) + f" occ={o['occ'].mean():.2f}", flush=True)
arm_map = dict((lab, c_) for lab, c_, _ in arms)
for lab in ("BASE_all", "CNT_1-5", "CNT_11+", "SIGCRASH2", "ENTCRASH2"):
    seg_year(lab, arm_map[lab])

# ---- event layer: all clean candidates, exit t+10 extend dn/susp, exclude exit>=E ----
rows = []; excl = 0
for t in range(S, E):
    if cand[t] is None: continue
    for i in cand[t]:
        x = t+10
        while x < E and not (traded[x, i] and not dnS[x, i]): x += 1
        if x >= E: excl += 1; continue
        rows.append((t, float(P[x, i]/P[t, i]-1)))
ev_t = np.array([r[0] for r in rows]); ev_g = np.array([r[1] for r in rows])
ev_cnt = count[ev_t]; ev_sig = mret[ev_t-1]; ev_ent = mret[ev_t]
ev_yr = np.array([int(days[t][:4]) for t in ev_t])
print(f"EVENT_ALL n={len(ev_g)} excluded_exit_ge_E={excl} cand_total={tot}")
def wk_daybasket(sel):
    """entry-day basket net@0.5% -> ISO week mean of day baskets -> dict week->val"""
    dayv = {}
    for t in np.unique(ev_t[sel]):
        dayv[t] = (ev_g[sel & (ev_t == t)]-0.005).mean()
    wk = {}
    for t, v in dayv.items():
        kk = dt.date.fromisoformat(days[t]).isocalendar()[:2]; wk.setdefault(kk, []).append(v)
    return {k: float(np.mean(v)) for k, v in wk.items()}, dayv
def event_report(label, sel):
    g = ev_g[sel]
    if len(g) == 0:
        print(f"EVENT {label} n=0"); return
    wk, dayv = wk_daybasket(sel); wv = np.array(list(wk.values()))
    tt, pp = stats.ttest_1samp(wv, 0) if len(wv) > 2 and wv.std(ddof=1) > 0 else (np.nan, np.nan)
    seg = " ".join(f"{s}_n={int((sel & (ev_yr<=2023 if s=='2021-23' else ev_yr>=2024)).sum())}_net@0.5%={(g[(ev_yr[sel]<=2023) if s=='2021-23' else (ev_yr[sel]>=2024)]-0.005).mean()*100:.4f}%"
                   for s in ("2021-23", "2024-26") if ((ev_yr[sel]<=2023) if s == "2021-23" else (ev_yr[sel]>=2024)).any())
    k = int(np.ceil(0.05*len(g))); ex_top = np.sort(g-0.005)[:-k]
    print(f"EVENT {label} n={len(g)} days={len(dayv)} weeks={len(wk)} "
          f"net_mean@0.25%={(g-0.0025).mean()*100:.4f}% net_mean@0.5%={(g-0.005).mean()*100:.4f}% net_mean@1%={(g-0.01).mean()*100:.4f}% "
          f"net_med@0.5%={np.median(g-0.005)*100:.4f}% win@0.5%={float(((g-0.005)>0).mean()):.4f} "
          f"daybasket_mean@0.5%={np.mean(list(dayv.values()))*100:.4f}% wk_mean@0.5%={wv.mean()*100:.4f}% wk_t_vs0={tt:.2f} wk_p={pp:.4f} "
          f"ex_top5pct_net@0.5%={ex_top.mean()*100:.4f}% {seg}")
    return wk
event_report("ALL", np.ones(len(ev_g), bool))
wk_bins = {}
for lab, lo, hi in BINS:
    wk_bins[lab] = event_report(f"CNT_{lab}", (ev_cnt >= lo) & (ev_cnt <= hi))
wk_lo = event_report("CNT_1-5", ev_cnt <= 5); wk_hi = event_report("CNT_11+", ev_cnt >= 11)
for lab, wa, wb_ in (("CNT_11+ minus CNT_1-5", wk_hi, wk_lo), ("CNT_21+ minus CNT_1-2", wk_bins["21+"], wk_bins["1-2"])):
    keys = sorted(set(wa) & set(wb_)); dif = np.array([wa[k]-wb_[k] for k in keys])
    tt, pp = stats.ttest_1samp(dif, 0) if len(dif) > 2 else (np.nan, np.nan)
    print(f"EVENT_WKDIFF {lab}: paired_weeks={len(keys)} diff_mean={dif.mean()*100:.4f}% t={tt:.2f} p={pp:.4f} win={int((dif>0).sum())}/{len(dif)}")
# day-basket spearman count vs return
day_t = np.unique(ev_t); day_ret = np.array([(ev_g[ev_t == t]-0.005).mean() for t in day_t])
sp = stats.spearmanr(count[day_t], day_ret)
print(f"EVENT_SPEARMAN count_vs_daybasket_net@0.5% n_days={len(day_t)} rho={sp.statistic:.4f} p={sp.pvalue:.4f} "
      f"count_vs_cand_net rho={stats.spearmanr(ev_cnt, ev_g-0.005).statistic:.4f} (candidate-level, clustered, descriptive only)")
for timing, arr in (("SIG", ev_sig), ("ENT", ev_ent)):
    for thr in (-0.01, -0.02, -0.03):
        wa = event_report(f"{timing}CRASH{int(-thr*100)}", arr <= thr)
        wb_ = event_report(f"{timing}NONCRASH{int(-thr*100)}", arr > thr)
        keys = sorted(set(wa) & set(wb_)); dif = np.array([wa[k]-wb_[k] for k in keys])
        tt, pp = stats.ttest_1samp(dif, 0) if len(dif) > 2 and dif.std(ddof=1) > 0 else (np.nan, np.nan)
        print(f"EVENT_WKDIFF {timing}CRASH{int(-thr*100)} minus NON: paired_weeks={len(keys)} diff_mean={dif.mean()*100:.4f}% t={tt:.2f} p={pp:.4f} win={int((dif>0).sum())}/{len(dif)}")
# cross: count agg x entry crash2 (descriptive, 4 cells)
for clab, csel in (("CNT_1-5", ev_cnt <= 5), ("CNT_11+", ev_cnt >= 11)):
    for xlab, xsel in (("ENTCRASH2", ev_ent <= -0.02), ("ENTNONCRASH2", ev_ent > -0.02)):
        event_report(f"{clab}x{xlab}", csel & xsel)
print("NOTE count/crash known at entry close (signal s and entry t mret both realised before t close buy); "
      "event layer overlapping holds not independent, day-basket weekly t is the inference unit; basket arms entering only on subset days suffer cash drag (occ printed) so terminal ranking != per-trade edge; "
      "crash-day candidates exist only if gate above[s] still open, gate-closed crash days produce no candidates by construction; "
      "segment/year standalone=pseudo-OOS, no true rolling OOS (rule selected full-sample, frozen 2026-12-11 after sample); "
      "slippage beyond cost unverified; Cf split-only dividend unverified; earnings-loss filter not in code (518 calibre). Paper only, no orders.")
print(f"Elapsed {time.time()-t0:.0f}s"); print("DONE")

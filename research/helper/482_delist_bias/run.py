#!/usr/bin/env python3
"""482 退市与ST幸存者偏差体检.

问题: 数据集退市覆盖率如何? 退市前60日收益如何处理? 若事后漏掉(删掉)退市股,
终值高估多少?
设计(无参数搜索, 试验数见TRIALS行):
 A 覆盖审计: meta.csv outDate名录 vs 面板syms; 面板末次成交代理; isST尾段.
 B 退市前收益: meta窗口内退市队列, last=末次成交日(V>0且C有限), 前1/5/15/20/60
   面板日Cf收益 + 前60个成交日收益; 冻结尾段(同价run>=15)分层; elig通过率@-60/-30/-10.
 C 漏删反事实(主估): FULL=全宇宙含退市 vs SURV=事后整列删meta outDate<=2026-11-30
   的203只(幸存者数据集), 其余规则逐字不变, 分位/门/基线全部在各自宇宙内重算.
   C1 主板等权基线(472 PIT口径, 月度换手成本法) FULL vs SURV;
   C2 冷门干净口径(478: 信号s=t-1, 门above[s], t收盘买, 8槽持10日, 种子0..29)
      FULL vs SURV; C3 安慰剂: 随机删203只幸存股x30种子, 等权毛终值分布;
   C4 敏感性: 删面板gone代理252只(末次成交<E-20)的等权毛终值.
窗口2021-01-04..2026-11-30. 成本往返0.25/0.5/1%逐笔(策略)/月度换手(基线).
meta退市名录完整性(对交易所公告)未核实; 摘牌后回收价未核实. 纸面研究, 不下单.
"""
import os, csv, hashlib, datetime as dt, time
import numpy as np, pandas as pd
from scipy import stats
t0 = time.time()
W = os.path.expanduser("~/workspace/18w-work")
FILES = [f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz", f"{W}/data/meta.csv"]
for f in FILES:
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}", flush=True)
print("TRIALS 1 coverage audit + 1 pre-delist cohort + 2 omission arms (EW, cold-clean) "
      "+ 2 placebos (EW 30 random deletions; cold 10 random-deletion universes x30 seeds) "
      "+ 1 sensitivity definition; no parameter search/selection")
d = np.load(FILES[0], allow_pickle=False)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(FILES[1], allow_pickle=False)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
di = {x: i for i, x in enumerate(days)}
S, E = di["2021-01-04"], di["2026-11-30"]
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N} WINDOW {days[S]}..{days[E]} ndays={E-S+1}")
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
elig_full = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) \
    & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)

# ---------- A coverage ----------
rows = list(csv.DictReader(open(FILES[2])))
meta = {r["code"].replace(".", ""): r for r in rows}
symset = set(syms)
out_rows = [r for r in rows if r["outDate"]]
def inwin(r, lo, hi): return lo <= r["outDate"] <= hi
cohort_win = [r for r in out_rows if inwin(r, days[S], days[E])]
delist_all = np.array([bool(s in meta and meta[s]["outDate"] and meta[s]["outDate"] <= days[E]) for s in syms])
delist_win = np.array([s in meta and inwin(meta[s], days[S], days[E]) if s in meta and meta[s]["outDate"] else False for s in syms])
last_tr = np.where(traded.any(0), T-1-np.argmax(traded[::-1], 0), -1)
last_valid = np.where(np.isfinite(C).any(0), T-1-np.argmax(np.isfinite(C)[::-1], 0), -1)
gone = main & (last_tr < E-20)
never_tr = ~traded.any(0)
print(f"FUNNEL meta_rows={len(rows)} meta_outDate={len(out_rows)} meta_in_panel={sum(r['code'].replace('.','') in symset for r in rows)} "
      f"panel_not_in_meta={sum(s not in meta for s in syms)}")
print(f"FUNNEL delist_meta_le_E={int(delist_all.sum())} delist_meta_in_window={len(cohort_win)} "
      f"cohort_in_panel={sum(r['code'].replace('.','') in symset for r in cohort_win)}/{len(cohort_win)} "
      f"panel_gone_proxy={int(gone.sum())} never_traded={int(never_tr.sum())} "
      f"gone_and_meta_delist={int((gone & delist_all).sum())} gone_not_meta_delist={int((gone & ~delist_all).sum())} "
      f"meta_delist_not_gone={int((delist_all & ~gone).sum())}")
yrs_out = {}
for r in cohort_win: yrs_out[r["outDate"][:4]] = yrs_out.get(r["outDate"][:4], 0)+1
print(f"FUNNEL cohort_by_outDate_year={dict(sorted(yrs_out.items()))}")
idx_win = np.where(delist_win)[0]
print(f"FUNNEL cohort_window_syms={len(idx_win)} with_traded={int((last_tr[idx_win]>=0).sum())} "
      f"last_tr_before_S={int((last_tr[idx_win]<S).sum())} last_tr_in_window={int(((last_tr[idx_win]>=S)&(last_tr[idx_win]<=E)).sum())} "
      f"last_tr_after_E={int((last_tr[idx_win]>E).sum())} ever_ST={int(ISST[:,idx_win].any(0).sum())}/{len(idx_win)}")
# after last traded: any price/volume reappears?
after_vol = sum(int((np.nan_to_num(V[last_tr[i]+1:, i]) > 0).sum()) for i in idx_win if last_tr[i] >= 0)
after_fin = sum(int(np.isfinite(C[last_tr[i]+1:, i]).sum()) for i in idx_win if last_tr[i] >= 0)
print(f"COVERAGE after_last_traded volume_positive_cells={after_vol} finiteC_cells={after_fin} "
      f"(finiteC after last trade = frozen/placeholder price cells, Cf forward-fills beyond)")

# ---------- B pre-delist returns ----------
def dist(x):
    x = np.asarray(x, float); x = x[np.isfinite(x)]
    return (f"n={len(x)} mean={x.mean():.4f} med={np.median(x):.4f} p10={np.percentile(x,10):.4f} "
            f"p90={np.percentile(x,90):.4f} frac_lt_-50pct={(x<-0.5).mean():.4f} frac_pos={(x>0).mean():.4f}")
recs = []
for i in idx_win:
    lt = last_tr[i]
    if lt < 60: continue
    tr_idx = np.where(traded[:lt+1, i])[0]
    # frozen tail: run of identical finite C ending at last_valid
    lv = last_valid[i]; run = 1
    while lv-run >= 0 and np.isfinite(C[lv-run, i]) and C[lv-run, i] == C[lv, i]: run += 1
    rec = dict(i=i, lt=lt, run=run, price=Cf[lt, i])
    for h in (1, 5, 15, 20, 60):
        rec[f"r{h}"] = Cf[lt, i]/Cf[lt-h, i]-1 if Cf[lt-h, i] > 0 else np.nan
    rec["r60_traded"] = Cf[lt, i]/Cf[tr_idx[-61], i]-1 if len(tr_idx) > 60 else np.nan
    recs.append(rec)
print(f"FUNNEL pre_delist_cohort usable_last_tr>=60: {len(recs)}/{len(idx_win)}")
for h in (1, 5, 15, 20, 60):
    print(f"PREDELIST r{h} (panel days, Cf): {dist([r[f'r{h}'] for r in recs])}")
print(f"PREDELIST r60_traded (60 traded days): {dist([r['r60_traded'] for r in recs])}")
froz = [r for r in recs if r["run"] >= 15]; real = [r for r in recs if r["run"] < 15]
print(f"PREDELIST frozen_tail_run>=15: {len(froz)}/{len(recs)} share={len(froz)/max(len(recs),1):.4f}")
print(f"PREDELIST r60 frozen: {dist([r['r60'] for r in froz])}")
print(f"PREDELIST r60 real_tail: {dist([r['r60'] for r in real])}")
print(f"PREDELIST r20 frozen: {dist([r['r20'] for r in froz])}")
print(f"PREDELIST r20 real_tail: {dist([r['r20'] for r in real])}")
for off in (60, 30, 15, 5, 0):
    ii = [r["i"] for r in recs]; tt = [r["lt"]-off for r in recs]
    print(f"PREDELIST at_last-{off}: ST_rate={np.mean([ISST[t,i] for t,i in zip(tt,ii)]):.4f} "
          f"price_lt3_rate={np.mean([Cf[t,i]<3 for t,i in zip(tt,ii)]):.4f} "
          f"traded_rate={np.mean([traded[t,i] for t,i in zip(tt,ii)]):.4f} "
          f"elig_full_rate={np.mean([elig_full[t,i] for t,i in zip(tt,ii)]):.4f}")
for y in range(2021, 2027):
    sub = [r for r in recs if days[r["lt"]][:4] == str(y)]
    if sub: print(f"PREDELIST_YEAR last_tr_year={y}: {dist([r['r60'] for r in sub])}")
# handling in engine: capped/zeroed returns in last 60d
cells_bad = sum(int(bad[max(r['lt']-59,0):r['lt']+1, r['i']].sum()) for r in recs)
cells_tot = sum(min(60, r['lt']+1) for r in recs)
print(f"HANDLING last60_cells={cells_tot} absR_gt25pct_cells={cells_bad} share={cells_bad/cells_tot:.4f} "
      f"(Rc zeroes these in portfolio marking; elig bad60 excludes such syms for 61d)")

# ---------- C omission counterfactual ----------
def ew_baseline(keep):
    valid = np.isfinite(C) & (np.abs(R) <= 0.25)
    eb = np.zeros_like(valid)
    eb[1:] = main & keep & valid[:-1] & ~ISST[:-1] & (Cf[:-1] >= 3) & valid[1:]
    cnt = eb.sum(1)
    rb = np.where(cnt > 0, np.where(eb, R, 0).sum(1)/np.maximum(cnt, 1), 0.0)
    months = {}
    for t in range(S, E):
        ix = np.where(eb[t])[0]; nx = np.where(eb[t+1])[0]
        w = np.zeros(N); w[ix] = (1.0/len(ix))*(1+R[t, ix])/(1+rb[t])
        tgt = np.zeros(N); tgt[nx] = 1.0/len(nx)
        months[days[t][:7]] = months.get(days[t][:7], 0.0) + 0.5*np.abs(w-tgt).sum()
    def curve(rate):
        eq = np.ones(E-S+1); v = 1.0
        for k, t in enumerate(range(S, E+1)):
            v *= (1+rb[t])
            if t == E or days[t+1][:7] != days[t][:7]: v *= (1-rate*months.get(days[t][:7], 0.0))
            eq[k] = v
        return eq
    return rb, cnt, months, curve

def curve_stats(eq, lab):
    pk = np.maximum.accumulate(eq); s1 = eq[di["2023-12-29"]-S]
    yr = " ".join(f"y{y}={eq[max(i for i,x in enumerate(days) if x[:4]==str(y) and i<=E)-S]/(eq[min(i for i,x in enumerate(days) if x[:4]==str(y) and i>=S)-S-1] if y>2021 else 1.0):.4f}" for y in range(2021, 2027))
    print(f"{lab} term={eq[-1]:.4f} mdd={(eq/pk-1).min():.4f} seg21-23={s1:.4f} seg24-26={eq[-1]/s1:.4f} {yr}")
    return eq[-1]

def weekly(dates, lr):
    out = {}
    for x, v in zip(dates, lr):
        k = dt.date.fromisoformat(x).isocalendar()[:2]; out[k] = out.get(k, 0.0)+v
    return out

keep_full = np.ones(N, bool); keep_surv = ~delist_all; keep_gone = ~gone
print(f"FUNNEL keep_full={int(keep_full.sum())} keep_surv={int(keep_surv.sum())} removed_meta={int(delist_all.sum())} "
      f"keep_gone_sens={int(keep_gone.sum())} removed_gone={int(gone.sum())}")
ew = {}
for lab, keep in (("EW_FULL", keep_full), ("EW_SURV", keep_surv)):
    rb, cnt, months, curve = ew_baseline(keep); ew[lab] = (rb, curve)
    print(f"{lab} elig_stockdays={int(cnt[S:E+1].sum())} per_day={cnt[S:E+1].mean():.1f} turnover_oneway={sum(months.values()):.4f}")
    for rate, cl in ((0.0,"gross"),(0.0025,"0.25%"),(0.005,"0.5%"),(0.01,"1%")):
        curve_stats(curve(rate), f"{lab} cost={cl}")
for rate, cl in ((0.0,"gross"),(0.0025,"0.25%"),(0.005,"0.5%"),(0.01,"1%")):
    f, s = ew["EW_FULL"][1](rate)[-1], ew["EW_SURV"][1](rate)[-1]
    print(f"EW_BIAS cost={cl} surv_minus_full_term={s-f:+.4f} ratio_surv/full={s/f:.4f} log_diff={np.log(s/f):+.4f}")
dd = days[S+1:E+1]
for rate, cl in ((0.0,"gross"),(0.005,"0.5%")):
    wf = np.array(list(weekly(dd, np.diff(np.log(ew['EW_FULL'][1](rate)))).values()))
    ws = np.array(list(weekly(dd, np.diff(np.log(ew['EW_SURV'][1](rate)))).values()))
    ex = ws-wf; tt, pp = stats.ttest_1samp(ex, 0)
    print(f"EW_WEEKLY surv-full cost={cl}: n_weeks={len(ex)} mean={ex.mean()*100:+.4f}% std={ex.std(ddof=1)*100:.4f}% t={tt:.2f} p={pp:.4f} win={int((ex>0).sum())}/{len(ex)}")
# delisted weight inside EW_FULL over time
valid = np.isfinite(C) & (np.abs(R) <= 0.25)
ebf = np.zeros_like(valid); ebf[1:] = main & valid[:-1] & ~ISST[:-1] & (Cf[:-1] >= 3) & valid[1:]
w_del = (ebf & delist_all).sum(1)/np.maximum(ebf.sum(1), 1)
for y in range(2021, 2027):
    sel = [t for t in range(S, E+1) if days[t][:4] == str(y)]
    print(f"EW_DELIST_WEIGHT y{y} mean={w_del[sel].mean():.4f} max={w_del[sel].max():.4f}")
print(f"EW_DELIST_WEIGHT overall mean={w_del[S:E+1].mean():.4f} max={w_del[S:E+1].max():.4f}")
# placebo: random deletion of same count from survivors, gross only
surv_idx = np.where(keep_surv & main)[0]; ndel = int(delist_all.sum())
plac = []
for seed in range(30):
    rng = np.random.default_rng(seed)
    keep = keep_full.copy(); keep[rng.choice(surv_idx, ndel, replace=False)] = False
    rb, cnt, months, curve = ew_baseline(keep) if False else (None,)*4
    valid_ = valid; eb = np.zeros_like(valid_)
    eb[1:] = main & keep & valid_[:-1] & ~ISST[:-1] & (Cf[:-1] >= 3) & valid_[1:]
    cnt_ = eb.sum(1); rb_ = np.where(cnt_ > 0, np.where(eb, R, 0).sum(1)/np.maximum(cnt_, 1), 0.0)
    plac.append(np.prod(1+rb_[S:E+1]))
plac = np.array(plac); full_gross = ew["EW_FULL"][1](0.0)[-1]; surv_gross = ew["EW_SURV"][1](0.0)[-1]
print(f"PLACEBO random_delete_{ndel}_survivors seeds0..29 EW_gross med={np.median(plac):.4f} p10={np.percentile(plac,10):.4f} "
      f"p90={np.percentile(plac,90):.4f} full_gross={full_gross:.4f} surv_gross={surv_gross:.4f} "
      f"surv_minus_placebo_med={surv_gross-np.median(plac):+.4f} placebo_ge_surv={int((plac>=surv_gross).sum())}/30")
# sensitivity: gone proxy
rb, cnt, months, curve = ew_baseline(keep_gone)
curve_stats(curve(0.0), "EW_GONE_SENS cost=gross")
curve_stats(curve(0.005), "EW_GONE_SENS cost=0.5%")
print(f"EW_GONE_BIAS gross ratio={curve(0.0)[-1]/full_gross:.4f} 0.5pct ratio={curve(0.005)[-1]/ew['EW_FULL'][1](0.005)[-1]:.4f}")

# cold clean 478, FULL vs SURV
P = np.cumprod(1+Rc, axis=0)
def cold_cand(keep):
    elig = main & keep & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) \
        & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
    def pct(x):
        P_ = np.full_like(x, np.nan)
        for t in range(T):
            ix = np.where(elig[t])[0]
            if len(ix) < 300: continue
            o = np.argsort(np.argsort(x[t, ix])); P_[t, ix] = (o+0.5)/len(ix)
        return P_
    mask = elig & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
    m = main & keep & traded & ~bad & (np.arange(T)[:, None] > 0)
    mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
    lvl = np.cumprod(1+mret); ma20 = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma20
    gate = np.zeros(T, bool); gate[S:E] = above[S-1:E-1]
    cand = [None]*T; denom = skip = 0
    for t in range(S, E):
        if above[t-1]:
            b = mask[t-1] & traded[t]; denom += int(b.sum())
            ix = np.where(b & ~luS[t])[0]; skip += int(b.sum()-len(ix))
            if len(ix): cand[t] = ix
    tot = sum(len(c) for c in cand if c is not None)
    print(f"COLD_FUNNEL elig_signal={int(elig[S-1:E-1].sum())} mask={int(mask[S-1:E-1].sum())} "
          f"mask_from_delist={int((mask[S-1:E-1] & delist_all).sum())} cand={tot} denom={denom} skip={skip} "
          f"cand_from_delist={sum(int(delist_all[c].sum()) for c in cand if c is not None)} gate_days={int(gate[S:E].sum())}")
    return cand, gate

def run_port(cand, gate, seeds, start=S, end=E, K=8, Hd=10, costs=(0.0, 0.0025, 0.005, 0.01)):
    costs = np.array(costs); nc = len(costs)
    fin = np.zeros((len(seeds), nc)); mdd = np.zeros((len(seeds), nc)); ntr = np.zeros(len(seeds))
    curves = []; occ = np.zeros((len(seeds), end-start+1)); picks = []; pick_ret = []
    for si, seed in enumerate(seeds):
        rng = np.random.default_rng(seed)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((end-start+1, nc)); tl = 0
        for t in range(start, end+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == end):
                    cap[j] *= (P[t, i]/P[ent[j], i] - costs); tl += 1; hold[j] = -1
                    if start == S and end == E: pick_ret.append((i, P[t, i]/P[ent[j], i]-1))
            if t < end and gate[t] and cand[t] is not None and len(cand[t]):
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [int(i) for i in cand[t] if i not in held]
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
    return dict(fin=fin, mdd=mdd, ntr=ntr, curves=np.array(curves), occ=occ, picks=picks, pick_ret=pick_ret)

COSTS = ["0%", "0.25%", "0.5%", "1%"]
def summ(o, ci):
    f = o["fin"][:, ci]
    return (f"med={np.median(f):.4f} p10={np.percentile(f,10):.4f} p90={np.percentile(f,90):.4f} "
            f"mdd_med={np.median(o['mdd'][:,ci]):.4f} ntr_med={int(np.median(o['ntr']))}")
cold = {}
for lab, keep in (("COLD_FULL", keep_full), ("COLD_SURV", keep_surv)):
    cand, gate = cold_cand(keep); cold[lab] = (cand, gate)
    o = run_port(cand, gate, range(30)); cold[lab] += (o,)
    for ci, c in enumerate(COSTS):
        print(f"{lab} cost={c}: {summ(o,ci)} occ_mean={o['occ'].mean():.2f}", flush=True)
    pk = np.array(o["picks"])
    print(f"{lab} picks_total={len(pk)} unique={len(np.unique(pk))} picks_from_delist={int(delist_all[pk].sum())} share={delist_all[pk].mean():.4f}")
    pr = o["pick_ret"]; rd = [r for i, r in pr if delist_all[i]]; rn = [r for i, r in pr if not delist_all[i]]
    if rd: print(f"{lab} pick_gross_ret delist: {dist(rd)}")
    print(f"{lab} pick_gross_ret non_delist: {dist(rn)}")
for ci, c in enumerate(COSTS):
    f = np.median(cold["COLD_FULL"][2]["fin"][:, ci]); s = np.median(cold["COLD_SURV"][2]["fin"][:, ci])
    # paired by seed (same rng stream, candidate sets differ)
    lr = np.log(cold["COLD_SURV"][2]["fin"][:, ci]/cold["COLD_FULL"][2]["fin"][:, ci])
    tt, pp = stats.ttest_1samp(lr, 0)
    print(f"COLD_BIAS cost={c} med_surv-med_full={s-f:+.4f} ratio={s/f:.4f} paired_seed_logdiff_mean={lr.mean():+.4f} t={tt:.2f} p={pp:.4f}")
for seg, a, b in (("2021-23","2021-01-04","2023-12-29"), ("2024-26","2024-01-02","2026-11-30")):
    s0 = di[next(x for x in days if x >= a)]; e0 = max(i for i, x in enumerate(days) if x <= b)
    for lab in ("COLD_FULL", "COLD_SURV"):
        o = run_port(cold[lab][0], cold[lab][1], range(30), start=s0, end=e0)
        print(f"SEGMENT {seg} {lab}: " + " | ".join(f"{c} {summ(o,ci)}" for ci, c in enumerate(COSTS)))
for y in range(2021, 2027):
    s0 = S if y == 2021 else di[next(x for x in days if x >= f"{y}-01-01")]
    e0 = E if y == 2026 else max(i for i, x in enumerate(days) if x <= f"{y}-12-31")
    for lab in ("COLD_FULL", "COLD_SURV"):
        o = run_port(cold[lab][0], cold[lab][1], range(30), start=s0, end=e0)
        print(f"YEAR {y} {lab}: " + " | ".join(f"{c} {summ(o,ci)}" for ci, c in enumerate(COSTS)) + f" occ={o['occ'].mean():.2f}", flush=True)
# weekly: cold surv-full and each vs EW_FULL gross/0.5
wk_cold = {}
for lab in ("COLD_FULL", "COLD_SURV"):
    curves = cold[lab][2]["curves"][:, :, 2]
    lr_seed = np.diff(np.log(np.maximum(curves, 1e-12)), axis=1)
    wk_cold[lab] = np.array([list(weekly(dd, lr_seed[i]).values()) for i in range(30)]).mean(0)
ex = wk_cold["COLD_SURV"]-wk_cold["COLD_FULL"]; tt, pp = stats.ttest_1samp(ex, 0)
print(f"COLD_WEEKLY surv-full @0.5%: n_weeks={len(ex)} mean={ex.mean()*100:+.4f}% std={ex.std(ddof=1)*100:.4f}% t={tt:.2f} p={pp:.4f} win={int((ex>0).sum())}/{len(ex)}")
for lab in ("COLD_FULL", "COLD_SURV"):
    for rate, cl in ((0.0,"EW_FULL_gross"), (0.005,"EW_FULL_0.5%")):
        wb = np.array(list(weekly(dd, np.diff(np.log(ew['EW_FULL'][1](rate)))).values()))
        ex = wk_cold[lab]-wb; tt, pp = stats.ttest_1samp(ex, 0)
        print(f"WEEKLY {lab}@0.5% vs {cl}: n={len(ex)} excess_mean={ex.mean()*100:+.4f}% t={tt:.2f} p={pp:.4f} win={int((ex>0).sum())}/{len(ex)}")
# cold placebo: delete 203 random survivors instead of delisted, same engine
plac_med = []
for u in range(10):
    rng = np.random.default_rng(100+u)
    keep = keep_full.copy(); keep[rng.choice(surv_idx, ndel, replace=False)] = False
    cand_p, gate_p = cold_cand(keep)
    o_p = run_port(cand_p, gate_p, range(30))
    med_p = np.median(o_p["fin"][:, 2]); plac_med.append(med_p)
    print(f"COLD_PLACEBO universe={u} seed={100+u} cost=0.5% {summ(o_p,2)} gate_days={int(gate_p[S:E].sum())}", flush=True)
plac_med = np.array(plac_med); full_med = np.median(cold["COLD_FULL"][2]["fin"][:, 2]); surv_med = np.median(cold["COLD_SURV"][2]["fin"][:, 2])
print(f"COLD_PLACEBO_SUMMARY med_of_meds={np.median(plac_med):.4f} min={plac_med.min():.4f} max={plac_med.max():.4f} "
      f"full_med={full_med:.4f} surv_med={surv_med:.4f} surv/placebo_med={surv_med/np.median(plac_med):.4f} "
      f"placebo_ge_surv={int((plac_med>=surv_med).sum())}/10 placebo_ge_full={int((plac_med>=full_med).sum())}/10")
print(f"NOTE meta delist list completeness vs exchange announcements unverified; post-delist recovery price unverified; "
      f"segments/yearly standalone=pseudo-OOS; slippage beyond cost unverified. Elapsed {time.time()-t0:.0f}s. Paper only, no orders.")
print("DONE")

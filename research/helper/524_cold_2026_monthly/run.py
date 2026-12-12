"""524 冷门池2026年逐月结果 (518冻结干净口径原样, 规则不改).

逐月独立重置: 每月首个交易日起 8槽资本重置为1, 月末收盘估值;
月内入场持10交易日, 跨月未到期持仓月末按收盘市值计 (未扣离场成本, pending),
不带入下月 (下月重新重置, 故逐月终值连乘 != 全年终值).
胜率 = 月内到期成交逐笔净收益@0.5% (gross-0.005>1) 占比, 报种子中位与合并值;
pending 不计入胜率. 主板等权同期 = 472 PIT口径同月独立重置 (毛 / 0.5%月度换手成本版).
面板末日以数据为准 (脚本打印), 12月为不完整月; 冻结晚于样本 => 全段伪OOS.
上下文窗 (至2026-11-30) 与2026全年复现518供P2对照.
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
print("FREEZE rule_finalised=2026-12-11 clean_calibre_checked=2026-12-12 sample_start=2026-01-01 sample_end=2026-12-08 verdict=pseudo_OOS_true_OOS_days=0")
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
S, E = di["2021-01-04"], di["2026-11-30"]   # 497 上下文窗
E2 = T-1                                     # 2026-12-08 面板末日
S26 = next(i for i, x in enumerate(days) if x >= "2026-01-01")
print(f"WINDOW_CTX {days[S]}..{days[E]} ndays={E-S+1} gate_above_s_days={int(above[S-1:E-1].sum())}")
print(f"WINDOW_2026 first_trade_day={days[S26]} last_trade_day={days[E2]} ndays={E2-S26+1} signal_days_ge_2026-01-01={E2-S26} gate_open_signal_days={int(above[S26:E2].sum())}")
# candidates for entry t (signal s=t-1), extended to panel end
cand = [None]*T; cand_rand = [None]*T; gate = np.zeros(T, bool)
skip = denom = 0
for t in range(S, E2+1):
    gate[t] = above[t-1]
    if above[t-1]:
        b = mask[t-1] & traded[t]
        if t <= E:
            denom += int(b.sum()); skip += int(b.sum()-int((b & ~luS[t]).sum()))
        idx = np.where(b & ~luS[t])[0]
        if len(idx): cand[t] = idx
        ridx = np.where(elig[t-1] & traded[t] & ~luS[t])[0]
        if len(ridx): cand_rand[t] = ridx
tot = sum(len(cand[t]) for t in range(S, E) if cand[t] is not None)
print(f"FUNNEL_CTX CLEAN cand_total={tot} denom={denom} skip={skip} skip_rate={skip/max(denom,1):.4f} mask={int(mask[S-1:E-1].sum())} zero_cand_signal_days={int((mask[S-1:E-1].sum(1)==0).sum())}/{E-S-1}")
last_tr = np.where(traded.any(0), T-1-np.argmax(traded[::-1], 0), -1)
gone = main & (last_tr < E-20)
print(f"DELIST_PROXY main_last_trade_before_{days[E-20]}={int(gone.sum())} of {int(main.sum())} (delisted vs long-suspension not distinguished, unverified)")
# 2026 funnel (signal s in [S26, E2-1], entry s+1)
den26 = sum(int((mask[s] & traded[s+1]).sum()) for s in range(S26, E2) if above[s])
cl26 = sum(len(cand[s+1]) for s in range(S26, E2) if cand[s+1] is not None)
print(f"FUNNEL_2026 elig_signal_stockdays={int(elig[S26:E2].sum())} mask_signal_cells={int(mask[S26:E2].sum())} mask_gate_open_denom={den26} clean_cand={cl26} skip_lu_or_susp={den26-cl26} skip_rate={(den26-cl26)/max(den26,1):.4f} zero_mask_signal_days={int((mask[S26:E2].sum(1)==0).sum())}/{E2-S26} cand_from_gone={sum(int(gone[cand[s+1]].sum()) for s in range(S26,E2) if cand[s+1] is not None)}")

def run_port(cand_, gate_, seeds, start, end, K=8, Hd=10, costs=(0.0, 0.0025, 0.005, 0.01)):
    costs = np.array(costs); nc = len(costs)
    fin = np.zeros((len(seeds), nc)); mdd = np.zeros((len(seeds), nc)); ntr = np.zeros(len(seeds))
    curves = []; occ = np.zeros((len(seeds), end-start+1)); alltrades = []; pend_hold = []
    for si, seed in enumerate(seeds):
        rng = np.random.default_rng(seed)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((end-start+1, nc)); tl = 0; trades = []
        for t in range(start, end+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == end):
                    cap[j] *= (P[t, i]/P[ent[j], i] - costs); tl += 1
                    trades.append(dict(entry=ent[j], exit=t, planned=exd[j], sym=i, gross=float(P[t,i]/P[ent[j],i])))
                    hold[j] = -1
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
        curves.append(eq); ntr[si] = tl; alltrades.append(trades); pend_hold.append(sum(1 for h in hold if h >= 0))
    return dict(fin=fin, mdd=mdd, ntr=ntr, curves=np.array(curves), occ=occ, trades=alltrades, pend_hold=np.array(pend_hold))
COSTS = ["0%", "0.25%", "0.5%", "1%"]
def summ(o, ci):
    f = o["fin"][:, ci]
    return (f"med={np.median(f):.4f} p10={np.percentile(f,10):.4f} p90={np.percentile(f,90):.4f} "
            f"mdd_med={np.median(o['mdd'][:,ci]):.4f} ntr_med={int(np.median(o['ntr']))}")
def seg_bounds(a, b):
    return di[next(x for x in days if x >= a)], max(i for i, x in enumerate(days) if x <= b)
# 472 baseline (extended months to E2)
valid = np.isfinite(C) & (np.abs(R) <= 0.25)
elig_b = np.zeros_like(valid); elig_b[1:] = main & valid[:-1] & ~ISST[:-1] & (Cf[:-1] >= 3) & valid[1:]
cnt = elig_b.sum(1)
r_b = np.where(cnt > 0, np.where(elig_b, R, 0).sum(1)/np.maximum(cnt, 1), 0.0)
months = {}; months_ctx = {}
for t in range(S, E2):
    idx = np.where(elig_b[t])[0]; nxt = np.where(elig_b[t+1])[0]
    if not len(idx) or not len(nxt): continue
    w = np.zeros(N); w[idx] = (1.0/len(idx))*(1+R[t, idx])/(1+r_b[t])
    tgt = np.zeros(N); tgt[nxt] = 1.0/len(nxt)
    months[days[t][:7]] = months.get(days[t][:7], 0.0) + 0.5*np.abs(w-tgt).sum()
    if t < E: months_ctx[days[t][:7]] = months_ctx.get(days[t][:7], 0.0) + 0.5*np.abs(w-tgt).sum()
def base_curve(rate, start, end, mo=None):
    mo = months if mo is None else mo
    eq = np.ones(end-start+1); v = 1.0
    for i, t in enumerate(range(start, end+1)):
        v *= (1+r_b[t])
        if t == end or days[t+1][:7] != days[t][:7]: v *= (1-rate*mo.get(days[t][:7], 0.0))
        eq[i] = v
    return eq
yrs = np.array([int(x[:4]) for x in days])
for rate, lab in ((0.0, "gross"), (0.0025, "0.25%"), (0.005, "0.5%"), (0.01, "1%")):
    eq = base_curve(rate, S, E, months_ctx); pk = np.maximum.accumulate(eq); s1 = eq[di["2023-12-29"]-S]
    yr = " ".join(f"y{y}={np.prod(1+r_b[(yrs==y)&(np.arange(T)>=S)&(np.arange(T)<=E)]):.4f}" for y in range(2021, 2027)) if rate == 0 else ""
    print(f"BASE472_CTX cost={lab} term={eq[-1]:.4f} mdd={(eq/pk-1).min():.4f} seg21-23={s1:.4f} seg24-26={eq[-1]/s1:.4f} {yr}")
for rate, lab in ((0.0, "gross"), (0.0025, "0.25%"), (0.005, "0.5%"), (0.01, "1%")):
    eq = base_curve(rate, S26, E2); pk = np.maximum.accumulate(eq)
    print(f"BASE472_2026 cost={lab} term={eq[-1]:.4f} mdd={(eq/pk-1).min():.4f} ndays={E2-S26+1}")
def weekly_map(dates, lr):
    out = {}
    for x, v in zip(dates, lr):
        kk = dt.date.fromisoformat(x).isocalendar()[:2]; out[kk] = out.get(kk, 0.0)+v
    return out
def wk_seedmean(curves_ci, start, end):
    lr = np.diff(np.log(np.maximum(curves_ci, 1e-12)), axis=1)
    dd = days[start+1:end+1]
    wk = np.array([list(weekly_map(dd, lr[i]).values()) for i in range(lr.shape[0])])
    return list(weekly_map(dd, lr[0]).keys()), wk.mean(0)
def wk_base(rate, start, end):
    lr = np.diff(np.log(base_curve(rate, start, end)))
    return np.array(list(weekly_map(days[start+1:end+1], lr).values()))
def wb_base_ctx(rate):
    lr = np.diff(np.log(base_curve(rate, S, E, months_ctx)))
    return np.array(list(weekly_map(days[S+1:E+1], lr).values()))
def tline(label, ex):
    if len(ex) < 3 or np.std(ex, ddof=1) == 0:
        print(f"{label}: n={len(ex)} excess_mean={ex.mean()*100:.4f}% t=NA"); return
    tt, pp = stats.ttest_1samp(ex, 0)
    print(f"{label}: n={len(ex)} excess_mean={ex.mean()*100:.4f}% excess_std={ex.std(ddof=1)*100:.4f}% t={tt:.2f} p={pp:.4f} win={int((ex>0).sum())}/{len(ex)}")
# context replication (497 headline)
full = run_port(cand, gate, range(30), S, E)
for ci, c in enumerate(COSTS):
    print(f"FULL_CTX CLEAN cost={c}: {summ(full,ci)} occ_mean={full['occ'].mean():.2f}", flush=True)
rand = run_port(cand_rand, gate, range(1000, 1030), S, E)
for ci, c in enumerate(COSTS):
    print(f"FULL_CTX RANDOM_ELIG cost={c}: {summ(rand,ci)} occ_mean={rand['occ'].mean():.2f}", flush=True)
keys, wk = wk_seedmean(full["curves"][:, :, 2], S, E)
_, wk_rand = wk_seedmean(rand["curves"][:, :, 2], S, E)
for lab, wb in (("BASE_gross", wk_base(0.0, S, E)), ("BASE_0.5%", wk_base(0.005, S, E)), ("RANDOM_0.5%", wk_rand)):
    print(f"WEEKLY_CTX CLEAN@0.5% vs {lab} strat_wk_mean={wk.mean()*100:.4f}% ctrl_wk_mean={wb.mean()*100:.4f}%")
    tline(f"WEEKLY_CTX CLEAN@0.5% vs {lab}", wk-wb)
all_e = [tr["entry"] for trs in full["trades"] for tr in trs]
print(f"TRADES_CTX total_all_seeds={len(all_e)} per_seed_med={int(np.median(full['ntr']))} entry_weeks_unique={len(set(dt.date.fromisoformat(days[t]).isocalendar()[:2] for t in all_e))}")
for seg, a, b in (("2021-23", "2021-01-04", "2023-12-29"), ("2024-26", "2024-01-02", "2026-11-30")):
    s0, e0 = seg_bounds(a, b); o = run_port(cand, gate, range(30), s0, e0)
    print(f"SEGMENT_CTX {seg} {days[s0]}..{days[e0]} standalone: " + " | ".join(f"{c} {summ(o,ci)}" for ci, c in enumerate(COSTS)))
for y in range(2021, 2027):
    s0, e0 = seg_bounds(f"{y}-01-01", f"{y}-12-31"); s0 = max(s0, S); e0 = min(e0, E)
    o = run_port(cand, gate, range(30), s0, e0)
    print(f"YEAR_CTX {y} {days[s0]}..{days[e0]} standalone: " + " | ".join(f"{c} {summ(o,ci)}" for ci, c in enumerate(COSTS)) + f" occ={o['occ'].mean():.2f}", flush=True)
print("TRIALS 1 frozen clean calibre x3 costs, no rule change/no search; 2026 monthly standalone descriptive split (12 resets); random control 30 seeds; context window replicates 497/518")
# ---- 2026 headline: standalone to panel end + halves + random + weekly t ----
o26 = run_port(cand, gate, range(30), S26, E2)
for ci, c in enumerate(COSTS):
    print(f"Y2026 CLEAN cost={c}: {summ(o26,ci)} occ_mean={o26['occ'].mean():.2f}", flush=True)
r26 = run_port(cand_rand, gate, range(1000, 1030), S26, E2)
for ci, c in enumerate(COSTS):
    print(f"Y2026 RANDOM_ELIG cost={c}: {summ(r26,ci)} occ_mean={r26['occ'].mean():.2f}", flush=True)
for lab, a, b in (("2026H1", "2026-01-01", "2026-06-30"), ("2026H2_to1208", "2026-07-01", "2026-12-08")):
    s0, e0 = seg_bounds(a, b); o = run_port(cand, gate, range(30), s0, e0)
    print(f"HALF_2026 {lab} {days[s0]}..{days[e0]} standalone: " + " | ".join(f"{c} {summ(o,ci)}" for ci, c in enumerate(COSTS)) + f" occ={o['occ'].mean():.2f}", flush=True)
e26 = [tr["entry"] for trs in o26["trades"] for tr in trs]
pend_seed = list(o26["pend_hold"])  # unexited holdings at E2 (planned exit > E2), marked at E2 close gross of exit cost
mat_seed = [sum(1 for tr in trs if tr["planned"] <= E2) for trs in o26["trades"]]
print("DEC_CAND " + " ".join(f"{days[t]}:{len(cand[t]) if cand[t] is not None else 0}/gate{int(gate[t])}" for t in range(di["2026-11-25"], E2+1)) + f" last_matured_entry_seed0={days[max(tr['entry'] for tr in o26['trades'][0])]} last_matured_exit_seed0={days[max(tr['exit'] for tr in o26['trades'][0])]}")
print(f"TRADES_2026 total_all_seeds={len(e26)} per_seed_med={int(np.median(o26['ntr']))} matured_entry_weeks_unique={len(set(dt.date.fromisoformat(days[t]).isocalendar()[:2] for t in e26))} matured_per_seed_med={int(np.median(mat_seed))} pending_holdings_marked_at_{days[E2]}_per_seed_med={int(np.median(pend_seed))} pending_range={min(pend_seed)}-{max(pend_seed)}")
k26, wk26 = wk_seedmean(o26["curves"][:, :, 2], S26, E2)
_, wk26r = wk_seedmean(r26["curves"][:, :, 2], S26, E2)
for lab, wb in (("BASE_gross", wk_base(0.0, S26, E2)), ("BASE_0.5%", wk_base(0.005, S26, E2)), ("RANDOM_0.5%", wk26r)):
    print(f"WEEKLY_2026 CLEAN@0.5% vs {lab} strat_wk_mean={wk26.mean()*100:.4f}% ctrl_wk_mean={wb.mean()*100:.4f}% nweeks={len(wk26)}")
    tline(f"WEEKLY_2026 CLEAN@0.5% vs {lab}", wk26-wb)
# monthly attribution of 2026 standalone (seed-median log, incl unrealised/pending mark)
lr26 = np.diff(np.log(np.maximum(o26["curves"][:, :, 2], 1e-12)), axis=1)
for mo in sorted(set(x[:7] for x in days[S26+1:E2+1])):
    sel = np.array([x[:7] == mo for x in days[S26+1:E2+1]])
    per = lr26[:, sel].sum(1)
    print(f"ATTR_2026 {mo}: ndays={int(sel.sum())} exp_med={np.exp(np.median(per)):.4f} log_p10={np.percentile(per,10):.4f} log_p90={np.percentile(per,90):.4f}")
# ---- monthly standalone reset 2026 ----
print("MONTH_DEF standalone_reset_each_month capital=1_at_month_first_trade_day pending_marked_at_month_end_close_gross_of_exit_cost not_carried_to_next_month product_of_monthly_medians_NE_annual win=matured_trades_net@0.5%>0 pending_excluded base=472PIT_same_month_standalone")
prod_med={c:1.0 for c in COSTS}
for mo in range(1,13):
    s0,e0=seg_bounds(f"2026-{mo:02d}-01", f"2026-{mo:02d}-31")
    if mo==12: e0=E2
    o=run_port(cand,gate,range(30),s0,e0)
    wins=[]; pooled=[]
    for trs in o["trades"]:
        g=np.array([tr["gross"] for tr in trs])
        if len(g): wins.append(float(np.mean(g-0.005>1))); pooled.extend(list(g))
    pooled=np.array(pooled)
    win_med=f"{np.median(wins):.4f}" if wins else "NA"
    win_pool=f"{np.mean(pooled-0.005>1):.4f}" if len(pooled) else "NA"
    netmean=f"{(pooled.mean()-0.005-1)*100:.4f}%" if len(pooled) else "NA"
    bg=base_curve(0.0,s0,e0)[-1]; b5=base_curve(0.005,s0,e0)[-1]
    med5=float(np.median(o["fin"][:,2]))
    for ci,c in enumerate(COSTS): prod_med[c]*=float(np.median(o["fin"][:,ci]))
    cand_m=sum(len(cand[t]) for t in range(s0,e0+1) if cand[t] is not None)
    print(f"MONTH 2026-{mo:02d} {days[s0]}..{days[e0]} ndays={e0-s0+1} gate_entry_days={int(gate[s0:e0+1].sum())} clean_cand_entry={cand_m} "
          + " | ".join(f"{c} {summ(o,ci)}" for ci,c in enumerate(COSTS))
          + f" occ={o['occ'].mean():.2f} win@0.5%_seedmed={win_med} win@0.5%_pooled={win_pool} pooled_trades={len(pooled)} pooled_net_mean@0.5%={netmean} "
            f"pending_hold_med={int(np.median(o['pend_hold']))} pending_range={int(o['pend_hold'].min())}-{int(o['pend_hold'].max())} "
            f"base_gross={bg:.4f} base_0.5%={b5:.4f} excess_med@0.5%-base_gross={med5-bg:+.4f} excess_med@0.5%-base_0.5%={med5-b5:+.4f} ratio_med@0.5%/base_gross={med5/bg:.4f}"
          + (" INCOMPLETE_MONTH_panel_end_unverified_beyond" if mo==12 else ""), flush=True)
print("PRODUCT_MONTHLY_MEDIANS " + " ".join(f"{c}={prod_med[c]:.4f}" for c in COSTS) + " (diagnostic only, resets+truncated holds, NE annual standalone)")
# candidate basket by signal month (supplement: all clean candidates, overlapping, not independent)
for mo in range(1,13):
    mg=[]; pend=0; clean=0
    for s in range(S26,E2):
        if int(days[s][5:7])!=mo or not above[s]: continue
        cl=cand[s+1] if cand[s+1] is not None else []
        clean+=len(cl)
        for i in cl:
            ent,ex=s+1,s+1+10
            while ex<=E2 and not (traded[ex,i] and not dnS[ex,i]): ex+=1
            if ex>E2: pend+=1
            else: mg.append(float(P[ex,i]/P[ent,i]))
    mg=np.array(mg)
    if len(mg):
        print(f"BASKET_MONTH 2026-{mo:02d} clean_cand={clean} matured={len(mg)} pending={pend} net_mean@0.5%={(mg.mean()-0.005-1)*100:.4f}% net_med@0.5%={(np.median(mg)-0.005-1)*100:.4f}% win@0.5%={np.mean(mg-0.005>1):.4f}" + (" pending_unverified" if pend else ""))
    else:
        print(f"BASKET_MONTH 2026-{mo:02d} clean_cand={clean} matured=0 pending={pend} net=NA" + (" pending_unverified" if pend else ""))
print("NOTE freeze after sample end => pseudo-OOS, not live OOS evidence; December incomplete (panel end printed above, beyond unverified), pending marked at month/panel end close gross of exit cost, final result unverified; monthly resets truncate cross-month holds so monthly medians do not compound to annual; candidate basket overlapping holds not independent; slippage beyond cost unverified; Cf split-adjusted only, dividend unverified. Paper only, no orders.")
print(f"Elapsed {time.time()-t0:.0f}s"); print("DONE")

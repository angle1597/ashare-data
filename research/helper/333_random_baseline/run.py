#!/usr/bin/env python3
"""Item 333: random baseline for strategy 62, 10000 simulations.

Null design (literal "same candidate count"): on every gate-open entry day t,
draw exactly K_t = |cold candidates of 62 on day t| stocks uniformly at random
from that day's eligible main-board pool (same eligibility/traded/not-sealed-
limit-up filters as 292/306), then fill free slots from that drawn candidate
set in drawn order, skipping stocks already held. Gate timing, 8 slots,
10-trading-day hold, T+1-close entry, exit delay on sealed limit-down /
suspension, costs 0.25/0.5/1% round-trip deducted at exit: all identical to
62 (items 292/306 engine). Only the identity of candidates is randomised, so
candidate scarcity / waiting / exposure are preserved; this tests cold-stock
selection conditional on gate+timing, not the gate itself (item 292) and not
parameter search (params full-sample chosen, inherited).

Vectorisation: state arrays over (nsim, 8 slots); loop only over trading
days. Candidate draws use rng.integers WITH replacement (pool ~2000, K~6,
duplicate probability tiny); duplicates within a sim-day are skipped and
counted, so effective candidate count is K_t minus measured duplicates.
Validation: an independent scalar implementation (rng.choice without
replacement) run for VAL_N sims; distributions compared.

62 reference: scalar engine of 306, cold-pick seeds 0..99 (first 30 = 62/292).
Percentile of 62 = share of 10000 random terminals below 62 terminal
(median of 100 seeds headline; also 30-seed median and per-seed percentiles).
Data: cache_full5_v2.npz + bs_aligned_v2.npz (hashes printed). Paper only.
"""
import os, hashlib, datetime as dt, time
import numpy as np, pandas as pd
from scipy import stats

t0 = time.time()
W = os.path.expanduser("~/workspace/18w-work")
NSIM = int(os.environ.get("NSIM", "10000"))
VAL_N = int(os.environ.get("VAL_N", "200"))
COSTS = np.array([0.0025, 0.005, 0.01]); CLAB = ["0.25%", "0.5%", "1%"]
K_SLOTS, HD = 8, 10

for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"):
    h = hashlib.sha256(open(f, "rb").read()).hexdigest()
    print(f"MANIFEST {f} sha256={h} bytes={os.path.getsize(f)}")
print(f"MANIFEST null=same-candidate-count random eligible draw; gate/slots/hold/costs = 62; "
      f"nsim={NSIM} val_scalar_n={VAL_N} rng_random single stream seed=333 (armA), seed=334 (armB); "
      f"62 seeds=0..99; trials=1 null design, no parameter search in this item")

d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
print(f"DATA v2: T={T} N={N} days {days[0]}..{days[-1]}")

main = np.array([s[-6:][:3] in ("600", "601", "603", "605", "000", "001", "002", "003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:] / Cf[:-1] - 1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf * 0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf * 1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:] - cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf * np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20) / 20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:] / Cf[:-20] - 1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf / hi60 - 1
nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, el):
    P = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o + 0.5) / len(idx)
    return P
mask = elig & (pct(r20, elig) > 0.6) & (pct(amt20, elig) <= 0.2) & (pct(off60, elig) <= 0.2)
P = np.cumprod(1 + Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1 + mret); ma20 = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma20

S = days.index(next(x for x in days if x >= "2021-01-04"))
E = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW {days[S]}..{days[E]} ({E-S+1} trading days)")

# per entry-day candidate lists (cold, as 62 sees them) and random pool
cold = [None] * T; pool = [None] * T
for t in range(S, E):
    idx = np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
    if len(idx): cold[t] = idx
    idx = np.where(elig[t] & traded[t] & ~luS[t])[0]
    if len(idx): pool[t] = idx
gate_open = int(above[S:E].sum()); gate_closed = (E - S) - gate_open
mx = cur = 0
for t in range(S, E):
    cur = 0 if above[t] else cur + 1; mx = max(mx, cur)
Kt = np.array([0 if cold[t] is None else len(cold[t]) for t in range(S, E)])
Kt_open = np.array([0 if cold[t] is None else len(cold[t]) for t in range(S, E) if above[t]])
pool_n = np.array([0 if pool[t] is None else len(pool[t]) for t in range(S, E) if above[t]])
elig_n = elig[S:E].sum(1)
print(f"GATE open={gate_open} closed={gate_closed} closed_share={gate_closed/(E-S):.3f} longest_closed_streak_td={mx}")
print(f"FUNNEL elig_min_day={days[S+int(np.argmin(elig_n))]} elig_min={elig_n.min()}")
print(f"FUNNEL eligible/day med={np.median(elig_n):.0f} min={elig_n.min()} max={elig_n.max()}; "
      f"random pool (elig&traded&~sealedLU, gate-open days) med={np.median(pool_n):.0f} min={pool_n.min()} max={pool_n.max()}")
print(f"FUNNEL cold candidates K_t/day: all med={np.median(Kt):.0f} mean={Kt.mean():.2f} max={Kt.max()} zero_days={int((Kt==0).sum())}; "
      f"gate-open med={np.median(Kt_open):.0f} mean={Kt_open.mean():.2f} max={Kt_open.max()} zero_days={int((Kt_open==0).sum())} sum_K_gateopen={Kt_open.sum()}")

# ---------- scalar 62 reference (306 engine, seeds 0..99) ----------
def run62(nsim=100, start=S, end=E):
    nc = 3; fin = np.zeros((nsim, nc)); mdd = np.zeros((nsim, nc)); ntr = np.zeros(nsim)
    curves = []; occ = np.zeros((nsim, end - start + 1)); pooled = []; fills = np.zeros((nsim, T), dtype=int)
    for k in range(nsim):
        rngc = np.random.default_rng(k)
        cap = np.full((K_SLOTS, nc), 1.0 / K_SLOTS); hold = [-1] * K_SLOTS
        ent = [0] * K_SLOTS; exd = [0] * K_SLOTS
        eq = np.zeros((end - start + 1, nc)); tl = []
        for t in range(start, end + 1):
            for j in range(K_SLOTS):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == end):
                    r = P[t, i] / P[ent[j], i] - 1
                    cap[j] *= (1 + r - COSTS); hold[j] = -1; tl.append(r)
            if t < end and above[t] and cold[t] is not None:
                free = [j for j in range(K_SLOTS) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [i for i in cold[t] if i not in held]
                    pick = list(rngc.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick):
                        hold[j] = int(i); ent[j] = t; exd[j] = t + HD; fills[k, t] += 1
            v = cap.copy()
            for j in range(K_SLOTS):
                if hold[j] >= 0: v[j] = cap[j] * P[t, hold[j]] / P[ent[j], hold[j]]
            eq[t - start] = v.sum(0); occ[k, t - start] = sum(1 for h in hold if h >= 0)
        fin[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[k] = (eq / pk - 1).min(0)
        ntr[k] = len(tl); curves.append(eq); pooled += tl
    return dict(fin=fin, mdd=mdd, ntr=ntr, curves=np.array(curves), occ=occ, pooled=np.array(pooled), fills=fills)

# ---------- scalar random (validation, without-replacement draws) ----------
def run_random_scalar(nsim, start=S, end=E, seed0=900000):
    fin = np.zeros((nsim, 3)); mdd = np.zeros((nsim, 3)); ntr = np.zeros(nsim); occ = np.zeros(nsim)
    for k in range(nsim):
        rng = np.random.default_rng(seed0 + k)
        cap = np.full((K_SLOTS, 3), 1.0 / K_SLOTS); hold = [-1] * K_SLOTS
        ent = [0] * K_SLOTS; exd = [0] * K_SLOTS; eq = np.zeros((end - start + 1, 3)); nt = 0; oc = 0
        for t in range(start, end + 1):
            for j in range(K_SLOTS):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == end):
                    r = P[t, i] / P[ent[j], i] - 1
                    cap[j] *= (1 + r - COSTS); hold[j] = -1; nt += 1
            if t < end and above[t] and cold[t] is not None and pool[t] is not None:
                cand = rng.choice(pool[t], size=min(len(cold[t]), len(pool[t])), replace=False)
                held = set(h for h in hold if h >= 0)
                free = [j for j in range(K_SLOTS) if hold[j] < 0]
                for i in cand:
                    if not free: break
                    if int(i) in held: continue
                    j = free.pop(0); hold[j] = int(i); ent[j] = t; exd[j] = t + HD; held.add(int(i))
            v = cap.copy()
            for j in range(K_SLOTS):
                if hold[j] >= 0: v[j] = cap[j] * P[t, hold[j]] / P[ent[j], hold[j]]
            eq[t - start] = v.sum(0); oc += sum(1 for h in hold if h >= 0)
        fin[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[k] = (eq / pk - 1).min(0)
        ntr[k] = nt; occ[k] = oc / (end - start + 1)
    return dict(fin=fin, mdd=mdd, ntr=ntr, occ=occ)

# ---------- vectorised random, nsim sims ----------
def run_random_vec(nsim, start=S, end=E, seed=333, snapshots=(), draw_counts=None):
    rng = np.random.default_rng(seed)
    hold = np.full((nsim, K_SLOTS), -1, dtype=np.int32)
    ent = np.zeros((nsim, K_SLOTS), dtype=np.int32)
    exd = np.zeros((nsim, K_SLOTS), dtype=np.int32)
    cap = np.full((nsim, K_SLOTS, 3), 1.0 / K_SLOTS)
    peak = np.ones((nsim, 3)); mdd = np.zeros((nsim, 3))
    ntr = np.zeros(nsim, dtype=np.int64); occ_sum = np.zeros(nsim)
    dup = held_skip = cand_total = unfilled_slot_days = exit_delay_days = forced_final = 0
    mean_eq = np.zeros((end - start + 1, 3))
    snap = {t: None for t in snapshots}
    rows = np.arange(nsim)
    for t in range(start, end + 1):
        hc = np.maximum(hold, 0)
        due = (hold >= 0) & (t >= exd)
        if due.any():
            can = traded[t, hc] & ~dnS[t, hc]
            exit_m = due & (can | (t == end))
            exit_delay_days += int((due & ~exit_m).sum())
            if t == end: forced_final += int((due & ~can).sum())
            if exit_m.any():
                r = P[t, hc] / P[np.maximum(ent, 0), hc] - 1
                cap = np.where(exit_m[:, :, None], cap * (1 + r[:, :, None] - COSTS[None, None, :]), cap)
                ntr += exit_m.sum(1); hold = np.where(exit_m, -1, hold)
        dn_t = (len(cold[t]) if cold[t] is not None else 0) if draw_counts is None else int(draw_counts[t])
        if t < end and above[t] and dn_t > 0 and pool[t] is not None:
            Kt_t = dn_t; pl = pool[t]
            cand = pl[rng.integers(0, len(pl), size=(nsim, Kt_t))].astype(np.int32)
            cand_total += nsim * Kt_t
            if Kt_t > 1:
                srt = np.sort(cand, axis=1); dup += int((np.diff(srt, axis=1) == 0).sum())
            for p in range(Kt_t):
                c = cand[:, p]
                free_m = hold < 0
                has_free = free_m.any(1)
                if not has_free.any(): break
                valid = has_free & ~((hold == c[:, None]).any(1))
                if p > 0:
                    valid &= ~((cand[:, :p] == c[:, None]).any(1))
                held_skip += int((has_free & ((hold == c[:, None]).any(1))).sum())
                if valid.any():
                    first = np.argmax(free_m, axis=1)
                    rr = rows[valid]
                    hold[rr, first[valid]] = c[valid]; ent[rr, first[valid]] = t; exd[rr, first[valid]] = t + HD
            unfilled_slot_days += int((hold < 0).sum())
        hc = np.maximum(hold, 0)
        mult = np.where(hold >= 0, P[t, hc] / P[np.maximum(ent, 0), hc], 1.0)
        eq = (cap * mult[:, :, None]).sum(1)
        peak = np.maximum(peak, eq); mdd = np.minimum(mdd, eq / peak - 1)
        mean_eq[t - start] = eq.mean(0); occ_sum += (hold >= 0).sum(1)
        if t in snap: snap[t] = eq.copy()
    return dict(fin=eq, mdd=mdd, ntr=ntr, occ=occ_sum / (end - start + 1), mean_eq=mean_eq,
                snap=snap, dup=dup, held_skip=held_skip, cand_total=cand_total,
                unfilled=unfilled_slot_days, exit_delay=exit_delay_days, forced=forced_final)

def q(x, ps=(1, 5, 10, 25, 50, 75, 90, 95, 99)):
    x = np.asarray(x, float)
    return " ".join(f"p{p}={np.percentile(x, p):.3f}" for p in ps) + \
           f" mean={x.mean():.3f} sd={x.std(ddof=1):.3f} min={x.min():.3f} max={x.max():.3f}"

# week-end snapshot days + year-end days for main window
dd = days[S:E + 1]
wk_last = {}
for i, x in enumerate(dd):
    wk_last[dt.date.fromisoformat(x).isocalendar()[:2]] = S + i
week_ends = [wk_last[k] for k in sorted(wk_last)]
year_ends = {}
for i, x in enumerate(dd):
    year_ends[int(x[:4])] = S + i
seg_split = max(i for i, x in enumerate(days) if x <= "2023-12-29")

A = run62(100)
print(f"62REF trades/seed med={np.median(A['ntr']):.0f} occ_mean={A['occ'].mean():.2f}")
for ci in range(3):
    print(f"62REF FIN cost {CLAB[ci]}: {q(A['fin'][:, ci], (10, 25, 50, 75, 90))} "
          f"med_first30={np.median(A['fin'][:30, ci]):.3f} MDDmed={np.median(A['mdd'][:, ci]):.3f}")

RND = run_random_vec(NSIM, snapshots=tuple(sorted(set(week_ends + list(year_ends.values()) + [seg_split]))))
print(f"RANDOM n={NSIM} trades/sim med={np.median(RND['ntr']):.0f} p10={np.percentile(RND['ntr'],10):.0f} "
      f"p90={np.percentile(RND['ntr'],90):.0f} occ_mean={RND['occ'].mean():.2f}")
print(f"RANDOM funnel-counts cand_draws={RND['cand_total']} duplicate_draws={RND['dup']} "
      f"dup_rate={RND['dup']/max(RND['cand_total'],1):.5f} held_skip_events={RND['held_skip']} "
      f"unfilled_slot_days_after_entry={RND['unfilled']} exit_delay_slot_days={RND['exit_delay']} forced_final_exits={RND['forced']}")
for ci in range(3):
    f = RND['fin'][:, ci]
    print(f"RANDOM FIN cost {CLAB[ci]}: {q(f)} share>1={np.mean(f>1):.4f} share>2={np.mean(f>2):.4f}")
    print(f"RANDOM MDD cost {CLAB[ci]}: {q(RND['mdd'][:, ci], (1, 10, 25, 50, 75, 90, 99))}")

for ci in range(3):
    f = RND['fin'][:, ci]
    for lab, x in (("62med100", np.median(A['fin'][:, ci])), ("62med30", np.median(A['fin'][:30, ci]))):
        pctile = 100 * np.mean(f < x); p_one = (1 + np.sum(f >= x)) / (NSIM + 1)
        print(f"PERCENTILE cost {CLAB[ci]} {lab}={x:.3f}: pctile_in_random={pctile:.2f} "
              f"share_random>={x:.3f}={np.mean(f>=x):.5f} one_sided_p={p_one:.5f} n_random_ge={int(np.sum(f>=x))}/{NSIM}")
    seed_pct = np.array([100 * np.mean(f < x) for x in A['fin'][:, ci]])
    print(f"PERCENTILE cost {CLAB[ci]} per-62-seed pctile: {q(seed_pct, (10, 25, 50, 75, 90))} "
          f"share_seeds_pctile>=95={np.mean(seed_pct>=95):.3f} share>=99={np.mean(seed_pct>=99):.3f}")


# Arm B sensitivity: same daily FILL count as median-terminal 62 seed (matches trade count/exposure)
ref = int(np.argmin(np.abs(A['fin'][:, 1] - np.median(A['fin'][:, 1]))))
print(f"ARMB ref_seed={ref} ref_fin_0.5%={A['fin'][ref,1]:.3f} ref_ntr={A['ntr'][ref]:.0f} schedule_fills_total={A['fills'][ref].sum()} entry_days={int((A['fills'][ref]>0).sum())}")
RB = run_random_vec(NSIM, seed=334, draw_counts=A['fills'][ref])
print(f"ARMB n={NSIM} trades/sim med={np.median(RB['ntr']):.0f} p10={np.percentile(RB['ntr'],10):.0f} p90={np.percentile(RB['ntr'],90):.0f} occ_mean={RB['occ'].mean():.2f} dup_rate={RB['dup']/max(RB['cand_total'],1):.5f} exit_delay_slot_days={RB['exit_delay']}")
for ci in range(3):
    f = RB['fin'][:, ci]; x = np.median(A['fin'][:, ci])
    print(f"ARMB FIN cost {CLAB[ci]}: {q(f)} share>1={np.mean(f>1):.4f} share>2={np.mean(f>2):.4f} MDDmed={np.median(RB['mdd'][:,ci]):.3f}")
    print(f"ARMB PERCENTILE cost {CLAB[ci]} 62med100={x:.3f}: pctile={100*np.mean(f<x):.2f} n_random_ge={int(np.sum(f>=x))}/{NSIM} one_sided_p={(1+np.sum(f>=x))/(NSIM+1):.5f}")

# validation scalar vs vectorised
VAL = run_random_scalar(VAL_N)
for ci in range(3):
    ks = stats.ks_2samp(VAL['fin'][:, ci], RND['fin'][:, ci])
    print(f"VALIDATION cost {CLAB[ci]} scalar_n={VAL_N} fin med={np.median(VAL['fin'][:,ci]):.3f} "
          f"p10={np.percentile(VAL['fin'][:,ci],10):.3f} p90={np.percentile(VAL['fin'][:,ci],90):.3f} "
          f"ntr_med={np.median(VAL['ntr']):.0f} occ={VAL['occ'].mean():.2f} | vec med={np.median(RND['fin'][:,ci]):.3f} "
          f"KS_D={ks.statistic:.3f} KS_p={ks.pvalue:.3f}")

# segments standalone (vectorised random) + 62 standalone scalar
for seg, a, b in (("2021-23", "2021-01-04", "2023-12-29"), ("2024-26", "2024-01-02", "2026-11-30")):
    s0 = days.index(next(x for x in days if x >= a)); e0 = max(i for i, x in enumerate(days) if x <= b)
    o = run_random_vec(NSIM, start=s0, end=e0, seed=333 + s0)
    a62 = run62(100, start=s0, end=e0)
    for ci in range(3):
        x = np.median(a62['fin'][:, ci]); f = o['fin'][:, ci]
        print(f"SEGMENT {seg} standalone cost {CLAB[ci]}: random {q(f, (10, 50, 90))} ntr_med={np.median(o['ntr']):.0f} "
              f"MDDmed={np.median(o['mdd'][:,ci]):.3f} | 62med100={x:.3f} pctile={100*np.mean(f<x):.2f} "
              f"62_ntr_med={np.median(a62['ntr']):.0f} 62_MDDmed={np.median(a62['mdd'][:,ci]):.3f}")

# yearly continuous (0.5%): random distribution of year ratio + 62 median ratio percentile
prev_r = np.ones(NSIM); prev_a = np.ones(100)
for y in range(2021, 2027):
    t = year_ends[y]; eq_r = RND['snap'][t][:, 1]
    eq_a = A['curves'][:, t - S, 1]
    rr = eq_r / prev_r - 1; ra = np.median(eq_a / prev_a - 1)
    print(f"YEARLY continuous 0.5% {y}: random med={np.median(rr):.3f} p10={np.percentile(rr,10):.3f} "
          f"p90={np.percentile(rr,90):.3f} share>0={np.mean(rr>0):.3f} | 62med={ra:.3f} pctile={100*np.mean(rr<ra):.1f}")
    prev_r, prev_a = eq_r, eq_a

# weekly t vs EW bench: random per-sim + seed-mean; 62 seed-mean
wk = {}
for i, x in enumerate(dd[1:]):
    key = dt.date.fromisoformat(x).isocalendar()[:2]; wk[key] = wk.get(key, 0) + mret[S + 1 + i]
br = np.array([wk[k] for k in sorted(wk)])
snap_eq = np.array([RND['snap'][t] for t in week_ends])          # weeks x nsim x 3
for ci in range(3):
    wlog = np.diff(np.log(np.vstack([np.ones((1, NSIM)), snap_eq[:, :, ci]])), axis=0)
    diff = wlog - br[:, None]
    ts = diff.mean(0) / (diff.std(0, ddof=1) / np.sqrt(len(br)))
    mean_curve_w = np.diff(np.log(np.concatenate([[1.0], snap_eq[:, :, ci].mean(1)])))
    tm, pm = stats.ttest_1samp(mean_curve_w - br, 0)
    print(f"WEEKLY cost {CLAB[ci]} weeks={len(br)} random per-sim t vs EW: {q(ts, (10, 50, 90))} "
          f"share_t>1.96={np.mean(ts>1.96):.4f}; random mean-curve t={tm:.2f} p={pm:.4f} mean_diff={np.mean(mean_curve_w-br):.5f}")
cur62 = A['curves'][:, :, 1]
lr = np.diff(np.log(cur62), axis=1); w62 = {}
for i, x in enumerate(dd[1:]):
    key = dt.date.fromisoformat(x).isocalendar()[:2]; w62[key] = w62.get(key, 0) + lr[:, i]
w62 = np.array([w62[k] for k in sorted(w62)])
t62, p62 = stats.ttest_1samp(w62.mean(1) - br, 0)
print(f"WEEKLY 62 seed-mean 0.5% vs EW: mean_diff={np.mean(w62.mean(1)-br):.5f} t={t62:.2f} p={p62:.4f} weeks={len(br)}")

lv = np.cumprod(1 + mret[S + 1:E + 1]); pk = np.maximum.accumulate(lv)
print(f"BENCH main-board EW full: fin={lv[-1]:.3f} mdd={(lv/pk-1).min():.3f}")
rr = A['pooled'] - 0.005
print(f"62 TRADES pooled 100 seeds 0.5% net: n={len(rr)} mean={rr.mean():.4f} med={np.median(rr):.4f} win={np.mean(rr>0):.3f} (overlapping, not independent)")
print(f"RUNTIME_SEC {time.time()-t0:.1f}")
print("NOTE: percentile is conditional on gate timing, candidate-count scarcity, slot/hold/cost rules and the "
      "full-sample-chosen 62 parameters; it does not adjust for parameter search across helper items. "
      "Candidate draws with replacement, duplicates skipped+counted (see dup_rate); scalar without-replacement "
      "validation above. Close-fill slippage 未核实. Paper only, no orders.")

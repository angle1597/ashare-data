#!/usr/bin/env python3
"""Item 304: combination of 41 (equity-incentive draft events) and 62 (cold+gate).

FROZEN COMBO DEFINITION (declared before running, no search):
- 62 leg: item-292 arm A exactly (8 slots, hold 10d, T signal / T+1 close buy,
  gate = main-board EW level above 20d MA, gate-closed = cash, 30 seeds 0..29).
  Daily leg return per seed = diff of its mark-to-market equity curve
  (round-trip cost deducted at exit inside the curve, as in 292).
- 41 leg: item-279/256 events exactly (type contains 股权激励计划, title contains
  草案, excl 员工持股, dedup code6+signal_date, t0 by disclosure timestamp,
  prev close>=3, point-in-time isST excl, buyable open gap in (-9.5%,+9.5%)),
  horizon h=20 ONLY (predeclared: shortest, least truncation, closest to 62's
  10d; h=60/120 not run here). Calendar-time equal-weight active-event
  portfolio (the construction 279 noted as untested): on each day t, leg
  return = mean over positions with t0<=t<=t0+20 of position day return
  (t=t0: C[t]/O[t]-1; t>t0: Cf[t]/Cf[t-1]-1, Cf forward-filled so suspended
  days = 0), with round-trip cost subtracted additively on the exit day
  t=t0+20 (same additive convention as 62). Daily rebalancing to equal
  weight among active positions; rebalancing friction beyond per-trade cost
  is NOT charged (limitation). Events with missing exit close dropped (as 279).
- Combo: 50/50 daily-rebalanced: r_combo(seed,t)=0.5*r62(seed,t)+0.5*r41(t),
  t = S+1..E (2021-01-05..2026-11-30 returns; equity=1 at S=2021-01-04).
  Same cost tier applied to both legs (0.25/0.5/1%). No other weights tried.
- Segments/yearly: slices of the continuous curve (NOT standalone reruns;
  differs from 292 segment convention, stated in report).
- Bench: 292 main-board EW daily return (main & traded & |R|<=25%).
- Same-day candidate overlap: 62 cold candidate set on entry day t
  (mask[t-1] & traded[t] & ~sealed-LU[t] & elig[t], as 292 cold[t]) vs 41
  buyable event set with t0=t; reported pooled and gate-open-only.
Trials: 1 weight x 1 horizon x 3 costs, no parameter search.
Data: cache_full5_v2.npz + bs_aligned_v2.npz + 04-ann shards (ANN_DIR).
"""
import glob, hashlib, math, os, re, datetime as dt
from collections import defaultdict
import numpy as np, pandas as pd
from scipy import stats

W = os.path.expanduser("~/workspace/18w-work")
ANN = os.environ.get("ANN_DIR", os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann"))
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape; di = {x: i for i, x in enumerate(days)}
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
print(f"DATA v2: T={T} N={N} days {days[0]}..{days[-1]}")
for _f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"):
    print(f"INPUT_SHA256 {_f} {hashlib.sha256(open(_f,'rb').read()).hexdigest()}")

main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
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
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60 - 1
nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, el):
    P = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o+0.5)/len(idx)
    return P
mask = elig & (pct(r20, elig) > 0.6) & (pct(amt20, elig) <= 0.2) & (pct(off60, elig) <= 0.2)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma20 = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma20
S = days.index(next(x for x in days if x >= "2021-01-04"))
E = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW {days[S]}..{days[E]} ({E-S+1} trading days)")

# ---- 62 leg: 292 arm A verbatim ----
def run62(K=8, Hd=10, costs=(0.0025, 0.005, 0.01), nsim=30, start=S, end=E):
    cold = [None]*T
    for t in range(start, end):
        idx = np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
        if len(idx): cold[t] = idx
    nc = len(costs); fin = np.zeros((nsim, nc)); ntr = np.zeros(nsim); curves = []
    for k in range(nsim):
        rngc = np.random.default_rng(k)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((end-start+1, nc)); tl = 0
        for t in range(start, end+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == end):
                    r = P[t, i]/P[ent[j], i]-1
                    cap[j] *= (1+r-np.array(costs)); hold[j] = -1; tl += 1
            if t < end and above[t]:
                cands = cold[t]
                if cands is not None:
                    free = [j for j in range(K) if hold[j] < 0]
                    if free:
                        held = set(h for h in hold if h >= 0)
                        cl = [i for i in cands if i not in held]
                        pick = list(rngc.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                        for j, i in zip(free, pick):
                            hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
            v = cap.copy()
            for j in range(K):
                if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
            eq[t-start] = v.sum(0)
        fin[k] = eq[-1]; ntr[k] = tl; curves.append(eq)
    return dict(fin=fin, ntr=ntr, curves=np.array(curves), cold=cold)

A = run62()
for ci, c in enumerate((0.0025, 0.005, 0.01)):
    f = A["fin"][:, ci]
    print(f"LEG62 cost={c} term_med={np.median(f):.3f} p10={np.percentile(f,10):.3f} "
          f"p90={np.percentile(f,90):.3f} ntr_med={np.median(A['ntr']):.0f} (292 A: 3.119/2.535/1.676)")

# ---- 41 events: 279 verbatim ----
files = sorted(glob.glob(f"{ANN}/data_raw/ann_raw_*.parquet"))
print(f"ANN files={len(files)} {os.path.basename(files[0])}..{os.path.basename(files[-1])}")
raw = pd.concat([pd.read_parquet(f, columns=["code", "title", "type_name", "notice_date",
                                              "display_time", "ei_time"]) for f in files],
                ignore_index=True)
tt_, tn = raw.title.fillna(""), raw.type_name.fillna("")
draft = raw[tn.str.contains("股权激励计划") & tt_.str.contains("草案")].copy()
draft = draft[~draft.title.str.contains("员工持股", na=False)].copy()
print(f"FUNNEL draft_excl_esop={len(draft)}")
def signal_date(row):
    ts = ""
    for col in ("ei_time", "display_time"):
        v = str(row.get(col) or "").strip().replace("T", " ")
        mm = re.match(r"(\d{4}-\d{2}-\d{2})[ ](\d{2}:\d{2}:\d{2})", v)
        if mm: ts = f"{mm.group(1)} {mm.group(2)}"; break
        mm = re.match(r"(\d{4}-\d{2}-\d{2})", v)
        if mm: ts = f"{mm.group(1)} 15:00:00"; break
    if not ts:
        nd = str(row.get("notice_date") or "")[:10]
        ts = f"{nd} 15:00:00" if nd else ""
    if not ts: return None, "unknown"
    dd, tm = ts[:10], ts[11:19]
    bucket = "pre" if tm < "09:15:00" else ("intra" if "09:30:00" <= tm < "15:00:00" else "post")
    if dd not in di: bucket = "post"
    if bucket == "pre" and dd in di: return dd, bucket
    nxt = [x for x in days if x > dd]
    return (nxt[0] if nxt else None), bucket
draft[["signal_date", "bucket"]] = draft.apply(lambda r: pd.Series(signal_date(r)), axis=1)
draft["code6"] = draft.code.astype(str).str.zfill(6)
draft["is_summary"] = draft.title.str.contains("摘要", na=False).astype(int)
draft = draft.sort_values(["signal_date", "code6", "is_summary"]).drop_duplicates(
    ["code6", "signal_date"], keep="first")
print(f"FUNNEL dedup={len(draft)}")
ci_map = {s[-6:]: i for i, s in enumerate(syms)}
ev = []  # (t0, i, code)
skips = defaultdict(int)
for _, r in draft.iterrows():
    sd = str(r.signal_date)[:10]
    if sd not in di or r.code6 not in ci_map: skips["not_in_cal_univ"] += 1; continue
    t, i = di[sd], ci_map[r.code6]
    if t-21 < 0 or t+20 >= T: skips["incomplete20"] += 1; continue
    if not (S <= t <= E): skips["outside"] += 1; continue
    prev = C[t-1, i]
    if not np.isfinite(prev) or prev < 3: skips["prev_lt3"] += 1; continue
    if ISST[t-1, i]: skips["st"] += 1; continue
    if not main[i]: skips["non_main"] += 1; continue
    gap = O[t, i]/prev-1 if np.isfinite(O[t, i]) else np.nan
    if not (np.isfinite(gap) and -0.095 < gap < 0.095): skips["not_buyable"] += 1; continue
    if not np.isfinite(C[t+20, i]): skips["trunc_no_exit"] += 1; continue
    ev.append((t, i, r.code6))
print(f"EVENTS41 h20 buyable_computable={len(ev)} skips={dict(skips)} (279: 1846, trunc 2)")

# ---- same-day candidate overlap ----
ev_by_day = defaultdict(set)
for t, i, _ in ev: ev_by_day[t].add(i)
def overlap(gate_open_only):
    n41 = n62 = inter = both_days = days41 = days62 = 0
    day_share41 = []
    for t in range(S, E):
        if gate_open_only and not above[t]: continue
        s41 = ev_by_day.get(t, set())
        s62 = set(int(x) for x in A["cold"][t]) if A["cold"][t] is not None else set()
        n41 += len(s41); n62 += len(s62); inter += len(s41 & s62)
        days41 += bool(s41); days62 += bool(s62); both_days += bool(s41 and s62)
        if s41: day_share41.append(len(s41 & s62)/len(s41))
    jac = inter/(n41+n62-inter) if n41+n62-inter else float("nan")
    print(f"OVERLAP gate_open_only={gate_open_only} n41_cand={n41} n62_cand={n62} inter={inter} "
          f"share41_in62={inter/n41:.4f} share62_in41={inter/n62:.4f} jaccard={jac:.4f} "
          f"days41={days41} days62={days62} both_days={both_days} "
          f"perday_share41_mean={np.mean(day_share41):.4f} perday_share41_med={np.median(day_share41):.4f}")
overlap(False); overlap(True)

# ---- 41 leg daily returns (calendar EW active, h=20) ----
COSTS = (0.0025, 0.005, 0.01)
def leg41(cost):
    ssum = np.zeros(T); cnt = np.zeros(T)
    for t0, i, _ in ev:
        ssum[t0] += C[t0, i]/O[t0, i]-1; cnt[t0] += 1
        seg = Cf[t0+1:t0+21, i]/Cf[t0:t0+20, i]-1
        seg = np.where(np.isfinite(seg), seg, 0.0); seg[-1] -= cost
        ssum[t0+1:t0+21] += seg; cnt[t0+1:t0+21] += 1
    r = np.where(cnt > 0, ssum/np.maximum(cnt, 1), 0.0)
    return r, cnt
r41 = {}; cnt41 = None
for c in COSTS:
    r41[c], cnt41 = leg41(c)
act = cnt41[S+1:E+1]
print(f"LEG41 active/day mean={act.mean():.2f} med={np.median(act):.0f} p90={np.quantile(act,.9):.0f} "
      f"max={act.max():.0f} zero_days={int((act==0).sum())}/{len(act)}")

# aligned daily returns t=S+1..E
dd = days[S+1:E+1]
bench_r = mret[S+1:E+1]
def curve_stats(eq):
    pk = np.maximum.accumulate(eq)
    return eq[-1], float((eq/pk-1).min())
def seg_year(eq_full):
    # eq_full indexed 0..len(dd), eq_full[0]=1 at S
    out = {}
    idx = {y: [k for k, x in enumerate(dd) if x[:4] == str(y)] for y in range(2021, 2027)}
    for y in range(2021, 2027):
        k0, k1 = idx[y][0], idx[y][-1]
        out[y] = eq_full[k1+1]/eq_full[k0]-1
    e23 = idx[2023][-1]+1
    return (eq_full[e23]-1, eq_full[-1]/eq_full[e23]-1), out

for ci, c in enumerate(COSTS):
    cur62 = A["curves"][:, :, ci]                      # seeds x (len+1)
    r62 = cur62[:, 1:]/cur62[:, :-1]-1                  # seeds x len(dd)
    r41c = r41[c][S+1:E+1]
    rcb = 0.5*r62 + 0.5*r41c[None, :]
    eq41 = np.concatenate([[1.0], np.cumprod(1+r41c)])
    eqcb = np.concatenate([np.ones((30, 1)), np.cumprod(1+rcb, axis=1)], axis=1)
    eq62 = cur62
    for tag, eqs in (("LEG62", eq62), ("COMBO50", eqcb)):
        fins = eqs[:, -1]; mdds = np.array([curve_stats(e)[1] for e in eqs])
        print(f"{tag} cost={c} term_med={np.median(fins):.3f} p10={np.percentile(fins,10):.3f} "
              f"p90={np.percentile(fins,90):.3f} mdd_med={np.median(mdds):.3f} "
              f"mdd_p10={np.percentile(mdds,10):.3f}")
    f41, m41 = curve_stats(eq41)
    print(f"LEG41 cost={c} term={f41:.3f} mdd={m41:.3f} (deterministic, no seed)")
    if c == 0.005:
        for tag, eqs in (("LEG62", eq62), ("COMBO50", eqcb)):
            segs = np.array([seg_year(e)[0] for e in eqs]); yrs = [seg_year(e)[1] for e in eqs]
            print(f"SEG {tag} 0.5% 2021-23 med={np.median(segs[:,0]):.3f} p10={np.percentile(segs[:,0],10):.3f} "
                  f"2024-26 med={np.median(segs[:,1]):.3f} p10={np.percentile(segs[:,1],10):.3f}")
            print(f"YEARLY {tag} 0.5% med: " + " ".join(
                f"{y}={np.median([d_[y] for d_ in yrs]):.3f}" for y in range(2021, 2027)))
        s41, y41 = seg_year(eq41)
        print(f"SEG LEG41 0.5% 2021-23={s41[0]:.3f} 2024-26={s41[1]:.3f}")
        print("YEARLY LEG41 0.5%: " + " ".join(f"{y}={y41[y]:.3f}" for y in range(2021, 2027)))
        # correlations (daily, 0.5%)
        r62m = r62.mean(0)
        print(f"CORR daily seedmean62_vs_41={np.corrcoef(r62m, r41c)[0,1]:.4f} "
              f"62_vs_bench={np.corrcoef(r62m, bench_r)[0,1]:.4f} "
              f"41_vs_bench={np.corrcoef(r41c, bench_r)[0,1]:.4f} "
              f"combo_vs_bench={np.corrcoef(rcb.mean(0), bench_r)[0,1]:.4f}")
        pc = np.array([np.corrcoef(r62[k], r41c)[0, 1] for k in range(30)])
        print(f"CORR daily per-seed 62_vs_41 med={np.median(pc):.4f} p10={np.percentile(pc,10):.4f} p90={np.percentile(pc,90):.4f}")
        go = above[S+1:E+1]
        print(f"CORR daily gate_open_days n={int(go.sum())} 62_vs_41={np.corrcoef(r62m[go], r41c[go])[0,1]:.4f} "
              f"gate_closed n={int((~go).sum())} 62_vs_41={np.corrcoef(r62m[~go], r41c[~go])[0,1]:.4f}")
        print(f"VOL daily std 62_seedmean={r62m.std():.5f} 41={r41c.std():.5f} "
              f"combo_seedmean={rcb.mean(0).std():.5f} bench={bench_r.std():.5f}")
        print(f"MEAN daily 62_seedmean={r62m.mean():.6f} 41={r41c.mean():.6f} "
              f"combo={rcb.mean():.6f} bench={bench_r.mean():.6f}")
        # weekly log-return t (seed-mean curves), ISO weeks
        def weekly(r):
            lr = np.log1p(r); out = {}
            for k, x in enumerate(dd):
                key = dt.date.fromisoformat(x).isocalendar()[:2]
                out[key] = out.get(key, 0.0)+lr[k]
            return np.array([out[k] for k in sorted(out)])
        w62, w41, wcb, wb = weekly(r62m), weekly(r41c), weekly(rcb.mean(0)), weekly(bench_r)
        print(f"CORR weekly 62_vs_41={np.corrcoef(w62, w41)[0,1]:.4f} nweeks={len(w62)}")
        for tag, diff in (("COMBO_vs_bench", wcb-wb), ("LEG62_vs_bench", w62-wb),
                          ("LEG41_vs_bench", w41-wb), ("COMBO_vs_LEG62", wcb-w62),
                          ("COMBO_vs_LEG41", wcb-w41)):
            t, p = stats.ttest_1samp(diff, 0)
            print(f"WEEKLY {tag} n={len(diff)} mean_diff={diff.mean():.5f} t={t:.2f} p={p:.4f}")
        # paired seed comparison combo vs 62 terminal
        dfin = eqcb[:, -1]-eq62[:, -1]
        print(f"PAIRED combo-62 term 0.5% med={np.median(dfin):.3f} share_combo>62={np.mean(dfin>0):.3f} "
              f"combo_vs_41term_share={np.mean(eqcb[:,-1]>f41):.3f}")

lv = np.cumprod(1+bench_r); pk = np.maximum.accumulate(lv)
print(f"BENCH EW term={lv[-1]:.3f} mdd={(lv/pk-1).min():.3f} (292: 1.346/-0.308, incl S day diff)")
print("NOTE 41 leg daily-rebalanced EW active portfolio; rebalance friction beyond per-trade "
      "cost not charged 未核实; exit-day cost additive; suspended days return 0 via Cf fill; "
      "41 exit suspension/LU-sellability not modelled (279 truncation convention kept).")
print("NOTE segments/yearly are continuous-curve slices, not standalone reruns (cf 292).")
print("TRIALS: 1 weight (50/50) x 1 horizon (h20) x 3 costs predeclared, no search.")
print("DONE 304")

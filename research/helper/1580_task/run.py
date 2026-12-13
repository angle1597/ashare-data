#!/usr/bin/env python3
"""HELPER_TODO 1580: isST timing audit of the records=0 four stocks
(000638/002731/600421/600696): candidate days vs isST segment start/end
precedence (PIT point check). Audit only: no filling, no filter, no new
parameters; candidate/isST calibres verbatim 1575; baseline replicated only
for P2 table. isST announcement/effective timing, ST reason, true segment
start/end inside no-row gaps, delisting/suspension: UNVERIFIED.
Trials: 1 config (baseline replication) x 3 costs x 30 seeds, all reported;
base rule from ~15,000 prior sets.
"""
import csv, json, os
import numpy as np, pandas as pd
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
F = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
IND_CSV = os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/helper-45/sina_industry_members.csv")
ROWS1560 = os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/helper-1157-1213/1560_task/sw_rows_1560.csv")
INTERVAL = 0.5
D1565 = os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-1217-1213/1565_task")
LOG = os.path.join(D1565, "fetch_log_1565.csv")
ROWS = os.path.join(D1565, "sw_rows_1565.csv")

df = pd.read_csv(F, usecols=["date", "symbol", "open", "high", "low", "close",
                             "volume", "isST", "turnover"])
print(f"COLUMNS {list(df.columns)} industry_column_present="
      f"{any(c in df.columns for c in ('industry','sector','sw'))}", flush=True)
days = sorted(df.date.unique()); syms = sorted(df.symbol.unique())
T, N = len(days), len(syms)
di = {d: i for i, d in enumerate(days)}; si = {s: i for i, s in enumerate(syms)}
def mat(col):
    m = np.full((T, N), np.nan)
    m[df.date.map(di).values, df.symbol.map(si).values] = df[col].values
    return m
O, H, L, C, V, TURN, ISST = (mat("open"), mat("high"), mat("low"), mat("close"),
                             mat("volume"), mat("turnover"), mat("isST"))
print(f"PANEL T={T} N={N} days {days[0]}..{days[-1]} rows={len(df)}", flush=True)
main = np.array([s[2:5] in ("600", "601", "603", "605", "000", "001", "002", "003") for s in syms])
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
turn_ok = np.isfinite(TURN)
turn20 = rsum(np.where(turn_ok, TURN, 0.0), 20) / np.maximum(rsum(turn_ok, 20), 1)
turn20[rsum(turn_ok, 20) < 15] = np.nan
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:] / Cf[:-20] - 1
from numpy.lib.stride_tricks import sliding_window_view as swv
hi60 = np.full_like(C, np.nan)
with np.errstate(all="ignore"):
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        hi60[59:] = np.nanmax(swv(Hf, 60, axis=0), axis=2)
off60 = Cf / hi60 - 1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 60) & (Cf >= 3) & (ISST == 0) & (bad60 == 0) \
       & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0) & np.isfinite(turn20)
def pct(x):
    P = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300:
            continue
        o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o + 0.5) / len(idx)
    return P
r20p, amtp, offp = pct(r20), pct(amt20), pct(off60)
base_mask = elig & (r20p > 0.6) & (amtp <= 0.2) & (offp <= 0.2)
P = np.cumprod(1 + Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0) & (ISST == 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0.0 for t in range(T)])
lvl = np.cumprod(1 + mret); ma = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma

# --- 1580 AUDIT: records=0 four stocks, candidate-day vs isST segment timing ---
# Candidate/isST calibres verbatim 1575 (elig requires ISST==0 on signal day,
# so cand_day isST=1 is 0 by construction -- checked, not a finding).
# isST segment = maximal consecutive panel days with ISST==1. A segment start
# is the first ISST==1 row; if preceded by no-row days the true effective date
# inside the gap is UNVERIFIED. Likewise segment end = last ISST==1 row; if
# followed by no-row days, actual ST-removal date is UNVERIFIED (right-censored
# / gap-censored), not evidence of removal on that date. Announcement vs
# effective timing of the daily isST field itself: UNVERIFIED.
S, E = 61, T - 1
sub = base_mask[S-1:E-1]; sig_days = days[S-1:E-1]; tot_sd = int(sub.sum())
print(f"SIGNAL window {sig_days[0]}..{sig_days[-1]} ({len(sig_days)} days)", flush=True)
print(f"CHECK cand_sd={tot_sd} cand_distinct={int(sub.any(0).sum())} [1575: 4928/630]",
      flush=True)
log1565 = {r["code"]: r for r in csv.DictReader(open(LOG))} if os.path.exists(LOG) else {}
FOUR = ["000638", "002731", "600421", "600696"]
codes = np.array([s[-6:] for s in syms]); code2j = {codes[j]: j for j in range(N)}
present = np.isfinite(C)
def segments(mask_col):
    idx = np.where(mask_col)[0]; segs = []
    if len(idx) == 0: return segs
    s0 = p = idx[0]
    for i in idx[1:]:
        if i == p + 1: p = i
        else: segs.append((int(s0), int(p))); s0 = p = i
    segs.append((int(s0), int(p))); return segs
def seg_str(segs):
    return ";".join(f"{days[a]}..{days[b]}({b-a+1}d)" for a, b in segs) or "NONE"
def day_desc(t, j):
    if t < 0: return "BEFORE_PANEL"
    if t >= T: return "AFTER_PANEL"
    if not present[t, j]: return f"{days[t]}:NO_ROW"
    st = ISST[t, j]
    return (f"{days[t]}:isST={'NA' if not np.isfinite(st) else int(st)}"
            f",traded={int(traded[t, j])},close={Cf[t, j]:.2f}")
def cal_gap(a, b):  # calendar days b - a
    return (pd.Timestamp(days[b]) - pd.Timestamp(days[a])).days

pooled = dict(cand=0, before_first=0, between=0, after_last=0, inside=0,
              cand_isST0=0, entry_isST0=0, entry_elig=0, exit_isST1=0,
              exit_traded=0, st_start_le_exit=0, dist_next=[])
for c in FOUR:
    j = code2j[c]
    cand_idx = np.where(base_mask[S-1:E-1, j])[0] + (S-1)
    elig_idx = np.where(elig[S-1:E-1, j])[0] + (S-1)
    st_segs = segments(ISST[:, j] == 1)
    tr = np.where(traded[:, j])[0]; pr = np.where(present[:, j])[0]
    print(f"\nSTOCK {c} records1565={log1565.get(c, {}).get('records')} "
          f"cand_sd={len(cand_idx)} elig_sd={len(elig_idx)} "
          f"cand_first={days[cand_idx.min()]} cand_last={days[cand_idx.max()]} "
          f"cand_segs={seg_str(segments(base_mask[:, j] & (np.arange(T) >= S-1) & (np.arange(T) < E-1)))}",
          flush=True)
    print(f"PANEL {c} present {days[pr[0]]}..{days[pr[-1]]} present_days={len(pr)} "
          f"traded {days[tr[0]]}..{days[tr[-1]]} traded_days={len(tr)} "
          f"isST0_days={int((ISST[:, j] == 0).sum())} isST1_days={int((ISST[:, j] == 1).sum())} "
          f"isST_missing_panel={int((~np.isfinite(ISST[:, j])).sum())} "
          f"isST_missing_while_present={int((present[:, j] & ~np.isfinite(ISST[:, j])).sum())} "
          f"missing_within_present_span={int((~present[pr[0]:pr[-1]+1, j]).sum())} "
          f"missing_after_last_present={T-1-int(pr[-1])}", flush=True)
    print(f"ST_SEGS {c} n={len(st_segs)} {seg_str(st_segs)}", flush=True)
    for k, (a, b) in enumerate(st_segs):
        # no-row gap immediately before start / after end
        gap_before = 0
        while a - 1 - gap_before >= 0 and not present[a-1-gap_before, j]: gap_before += 1
        gap_after = 0
        while b + 1 + gap_after < T and not present[b+1+gap_after, j]: gap_after += 1
        nxt = b + 1 + gap_after
        print(f"ST_SEG {c}#{k+1} {days[a]}..{days[b]} panel_days={b-a+1} "
              f"present_days={int(present[a:b+1, j].sum())} traded_days={int(traded[a:b+1, j].sum())} "
              f"day_before_start={day_desc(a-1, j)} norow_gap_before={gap_before} "
              f"last_present_before_gap={day_desc(a-1-gap_before, j) if a-1-gap_before >= 0 else 'NONE'} "
              f"start_day={day_desc(a, j)} end_day={day_desc(b, j)} "
              f"day_after_end={day_desc(b+1, j)} norow_gap_after={gap_after} "
              f"next_present_after={day_desc(nxt, j) if nxt < T else 'NONE_IN_PANEL'} "
              f"end_censored={'YES_no_next_row' if nxt >= T else 'gap_then_isST' + str(int(ISST[nxt, j])) if gap_after else 'next_day_row'}",
              flush=True)
    # candidate timing classification vs ST segments
    cls = Counter(); dists = []; cal_dists = []
    for t in cand_idx:
        if any(a <= t <= b for a, b in st_segs): cls["inside_ST"] += 1
        elif t < st_segs[0][0]: cls["before_first_ST"] += 1
        elif t > st_segs[-1][1]: cls["after_last_ST"] += 1
        else: cls["between_ST_segs"] += 1
        nxt_starts = [a for a, _ in st_segs if a > t]
        if nxt_starts:
            dists.append(nxt_starts[0] - int(t)); cal_dists.append(cal_gap(int(t), nxt_starts[0]))
    last_c, first_st = int(cand_idx.max()), st_segs[0][0]
    between = np.arange(last_c + 1, first_st)
    print(f"TIMING {c} cand_class={dict(cls)} cand_day_isST0={int((ISST[cand_idx, j] == 0).sum())}/{len(cand_idx)} "
          f"dist_cand_to_next_STstart_tradingdays min={min(dists)} med={np.median(dists):.0f} max={max(dists)} "
          f"calendar min={min(cal_dists)} med={np.median(cal_dists):.0f} max={max(cal_dists)}", flush=True)
    print(f"TIMING {c} last_cand={days[last_c]} first_ST_start={days[first_st]} "
          f"gap_tradingdays={first_st-last_c} gap_calendar={cal_gap(last_c, first_st)} "
          f"intervening_panel_days={len(between)} intervening_traded={int(traded[between, j].sum()) if len(between) else 0} "
          f"intervening_elig={int(elig[between, j].sum()) if len(between) else 0} "
          f"intervening_isST0={int((ISST[between, j] == 0).sum()) if len(between) else 0} "
          f"first_cand_to_first_ST_tradingdays={first_st-int(cand_idx.min())}", flush=True)
    # engine-relevant PIT points: entry T+1, nominal exit entry+10 = signal+11
    ent = cand_idx + 1; ext = cand_idx + 11
    print(f"ENTRY_EXIT {c} entry_isST0={int((ISST[ent, j] == 0).sum())}/{len(ent)} "
          f"entry_elig_gate_traded_notLU={int(sum(1 for t in cand_idx if above[t+1] and elig[t+1, j] and traded[t+1, j] and not luS[t+1, j]))} "
          f"gate_open_entry={int(above[ent].sum())} exit_isST1={int((ISST[ext, j] == 1).sum())}/{len(ext)} "
          f"exit_traded={int(traded[ext, j].sum())}/{len(ext)} "
          f"ST_start_on_or_before_nominal_exit={int(sum(1 for t in cand_idx if any(t < a <= t+11 for a, _ in st_segs)))} "
          f"min_dist_cand_to_STstart={min(dists)}", flush=True)
    # eligibility/candidates after ST segments (signal window only)
    after_last = elig_idx[elig_idx > st_segs[-1][1]]
    between_segs = [t for t in elig_idx if any(st_segs[k][1] < t < st_segs[k+1][0]
                                                for k in range(len(st_segs)-1))]
    print(f"POST_ST {c} elig_after_last_STend={len(after_last)} "
          f"({days[after_last.min()] if len(after_last) else 'NONE'}..{days[after_last.max()] if len(after_last) else 'NONE'}) "
          f"cand_after_last_STend={int((cand_idx > st_segs[-1][1]).sum())} "
          f"elig_between_ST_segs={len(between_segs)} cand_between_ST_segs={cls.get('between_ST_segs', 0)}",
          flush=True)
    pooled["cand"] += len(cand_idx)
    pooled["before_first"] += cls.get("before_first_ST", 0)
    pooled["between"] += cls.get("between_ST_segs", 0)
    pooled["after_last"] += cls.get("after_last_ST", 0)
    pooled["inside"] += cls.get("inside_ST", 0)
    pooled["cand_isST0"] += int((ISST[cand_idx, j] == 0).sum())
    pooled["entry_isST0"] += int((ISST[ent, j] == 0).sum())
    pooled["entry_elig"] += int(sum(1 for t in cand_idx if above[t+1] and elig[t+1, j]
                                     and traded[t+1, j] and not luS[t+1, j]))
    pooled["exit_isST1"] += int((ISST[ext, j] == 1).sum())
    pooled["exit_traded"] += int(traded[ext, j].sum())
    pooled["st_start_le_exit"] += int(sum(1 for t in cand_idx
                                           if any(t < a <= t+11 for a, _ in st_segs)))
    pooled["dist_next"] += dists
d = np.array(pooled["dist_next"])
print(f"\nPOOLED four cand_sd={pooled['cand']} before_first_ST={pooled['before_first']} "
      f"between={pooled['between']} after_last={pooled['after_last']} inside={pooled['inside']} "
      f"cand_isST0={pooled['cand_isST0']} entry_isST0={pooled['entry_isST0']} "
      f"entry_elig={pooled['entry_elig']} exit_isST1={pooled['exit_isST1']} "
      f"exit_traded={pooled['exit_traded']} ST_start_le_nominal_exit={pooled['st_start_le_exit']} "
      f"dist_to_next_STstart min={d.min()} med={np.median(d):.0f} max={d.max()}", flush=True)
print("AUDIT_NOTE isST announcement/effective timing, ST reason, true start/end inside "
      "no-row gaps, delisting/suspension status: all UNVERIFIED; no filling, no filter",
      flush=True)

COSTS = np.array([0.0025, 0.005, 0.01]); Hd = 10
print(f"ENTRY window {days[S]}..{days[E]} ({E-S+1} days) gate_open_days={int(above[S:E].sum())}/{E-S}",
      flush=True)
elig_cnt = elig[S-1:E].sum(1)
print(f"FUNNEL elig/day median={np.median(elig_cnt):.0f} mean={elig_cnt.mean():.1f}", flush=True)
cand_days = sub.sum(1)
print(f"FUNNEL baseline cand_stockdays={tot_sd} cand/day median={np.median(cand_days):.1f} "
      f"mean={cand_days.mean():.2f} zero_days={int((cand_days==0).sum())}/{len(cand_days)}",
      flush=True)

def run(mask_, nsim=30, seed0=0):
    cands = [None] * T
    for t in range(S, E):
        if not above[t]:
            continue
        idx = np.where(mask_[t-1] & traded[t] & ~luS[t] & elig[t])[0]
        if len(idx):
            cands[t] = idx
    nc = len(COSTS); curves = np.zeros((nsim, E-S+1, nc)); ntr = np.zeros(nsim)
    for k in range(nsim):
        rng = np.random.default_rng(seed0 + k)
        cap = np.full((8, nc), 1.0/8); hold = [-1]*8; ent = [0]*8; exd = [0]*8; ntl = 0
        for t in range(S, E+1):
            for j in range(8):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == E):
                    r = P[t, i] / P[ent[j], i] - 1; cap[j] *= (1 + r - COSTS); hold[j] = -1; ntl += 1
            if t < E and cands[t] is not None:
                free = [j for j in range(8) if hold[j] < 0]
                if free:
                    held = {h for h in hold if h >= 0}
                    cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick):
                        hold[j] = int(i); ent[j] = t; exd[j] = t + Hd
            eq = cap.sum(0).copy()
            for j in range(8):
                if hold[j] >= 0:
                    eq += cap[j] * (P[t, hold[j]] / P[ent[j], hold[j]] - 1)
            curves[k, t-S] = eq
        ntr[k] = ntl
    return curves, ntr

def summ(curves):
    fin = curves[:, -1, :]; out = {}
    for ci, c in enumerate(COSTS):
        v = fin[:, ci]
        out[str(c)] = dict(med=round(float(np.median(v)), 4),
                           p10=round(float(np.percentile(v, 10)), 4),
                           p90=round(float(np.percentile(v, 90)), 4))
    med_curve = np.median(curves[:, :, 1], axis=0)
    mdds = [(curves[k, :, 1] / np.maximum.accumulate(curves[k, :, 1]) - 1).min()
            for k in range(curves.shape[0])]
    out["mdd_seedmed_05"] = round(float(np.median(mdds)), 4)
    def ratio(d0, d1):
        i0 = max(i for i, d in enumerate(days) if d <= d0) - S
        i1 = max(i for i, d in enumerate(days) if d <= d1) - S
        base = np.ones(curves.shape[0]) if i0 < 0 else curves[:, i0, 1]
        return round(float(np.median(curves[:, i1, 1] / base)), 4)
    out["seg_2024_2025_05"] = round(float(np.median(
        curves[:, max(i for i, d in enumerate(days) if d <= "2025-12-31") - S, 1])), 4)
    out["seg_2026_05"] = ratio("2025-12-31", days[E])
    out["year_2024_partial_05"] = round(float(np.median(
        curves[:, max(i for i, d in enumerate(days) if d <= "2024-12-31") - S, 1])), 4)
    out["year_05"] = {str(y): ratio(f"{y-1}-12-31", f"{y}-12-31") for y in (2025, 2026)}
    wk = pd.Series(med_curve, index=pd.to_datetime(days[S:E+1])).resample("W-FRI").last().dropna()
    ew = pd.Series(lvl[S:E+1], index=pd.to_datetime(days[S:E+1])).resample("W-FRI").last().dropna()
    d = (wk.pct_change() - ew.pct_change()).dropna()
    out["weekly_t_vs_ew"] = round(float(d.mean() / (d.std(ddof=1) / np.sqrt(len(d)))), 3) \
        if len(d) > 2 and d.std(ddof=1) > 0 else None
    out["weeks"] = int(len(d)); out["wk_excess_mean"] = round(float(d.mean()), 5)
    return out

ew_fin = float(lvl[E] / lvl[S-1]); ew_curve = lvl[S:E+1] / lvl[S-1]
ew_mdd = float((ew_curve / np.maximum.accumulate(ew_curve) - 1).min())
print(f"CONTROL equal_weight fin={ew_fin:.4f} mdd={ew_mdd:.4f} window {days[S]}..{days[E]} (gross)",
      flush=True)

curves_b, ntr_b = run(base_mask); sb = summ(curves_b); fin_b = curves_b[:, -1, 1]
print(f"\nBASELINE ntr_med={np.median(ntr_b):.0f} ({int(ntr_b.min())}-{int(ntr_b.max())}) "
      f"fin_med 0.25/0.5/1% = {sb['0.0025']['med']}/{sb['0.005']['med']}/{sb['0.01']['med']} "
      f"p10_05={sb['0.005']['p10']} p90_05={sb['0.005']['p90']} "
      f"p10_025={sb['0.0025']['p10']} p90_025={sb['0.0025']['p90']} "
      f"p10_1={sb['0.01']['p10']} p90_1={sb['0.01']['p90']} mdd05={sb['mdd_seedmed_05']} "
      f"seg24-25={sb['seg_2024_2025_05']} seg26={sb['seg_2026_05']} "
      f"y2024p={sb['year_2024_partial_05']} y2025={sb['year_05']['2025']} y2026={sb['year_05']['2026']} "
      f"wk_t={sb['weekly_t_vs_ew']} weeks={sb['weeks']} wk_excess={sb['wk_excess_mean']} "
      f"(1535 baseline replication: 2.4993/2.2559/1.837)", flush=True)


print(f"\nSUMMARY1580 four_cand_sd={pooled['cand']} before_first_ST={pooled['before_first']} "
      f"inside={pooled['inside']} after_last={pooled['after_last']} "
      f"min_dist_to_STstart={int(d.min())} baseline05={sb['0.005']['med']} EW={ew_fin:.4f}",
      flush=True)
print("\nJSON " + json.dumps({"four": FOUR, "pooled_cand": pooled["cand"],
    "before_first_ST": pooled["before_first"], "between": pooled["between"],
    "after_last": pooled["after_last"], "inside": pooled["inside"],
    "min_dist_next_ST": int(d.min()), "ew_fin": round(ew_fin, 4),
    "ew_mdd": round(ew_mdd, 4), "baseline": sb,
    "baseline_ntr_med": float(np.median(ntr_b))}, ensure_ascii=False), flush=True)
print("TRIALS configs=1 baseline-replication x 3 costs x 30 seeds; audit descriptive only, "
      "no filling/filter/new params; isST timing semantics UNVERIFIED; "
      "base rule from ~15,000 prior sets", flush=True)

#!/usr/bin/env python3
"""1638: 2026-12-14 paper day-1 execution dry-run (record only, no orders,
no email, no stock recommendation; candidate lists = process rehearsal).

Rules: 62 full-corrected (1630 freeze; local json absent -> 1625/1632 engine
definition) + W4 dual-track tables (1631). Data: panel cache_full5_v2 +
bs_aligned_v2 (analysis cutoff 2026-11-30, panel rows to 2026-12-08) and
3y daily csv.gz to 2026-12-11 (2026-12-09..11 amount/isST/turnover blank).
Signal day for 12-14 (Mon) entry = 2026-12-11 (Fri). Checks field
completeness, gate determinability, missing-field list. Read-only.
"""
import csv, gzip, hashlib, os
from collections import defaultdict
import numpy as np

HOME = os.path.expanduser("~")
PANEL = f"{HOME}/workspace/18w-work/data/cache_full5_v2.npz"
BS = f"{HOME}/workspace/18w-work/bs_aligned_v2.npz"
D3Y = f"{HOME}/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
TPL = f"{HOME}/workspace/1631_task/templates"
SIG, ENTRY = "2026-12-11", "2026-12-14"
MAIN3 = ("600", "601", "603", "605", "000", "001", "002", "003")

# ---------- 1. panel (exact engine口径, to 2026-12-08) ----------
d = np.load(PANEL, allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(BS, allow_pickle=True)
ISST = bs["isST"].astype(bool); RAW = bs["close_bs"].astype(float)
AMTBS = bs["amt"].astype(float); T, N = C.shape
main = np.array([s[-6:][:3] in MAIN3 for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret)
ma20 = np.array([lvl[t-19:t+1].mean() if t >= 19 else np.nan for t in range(T)])
above = lvl > ma20
print(f"PANEL {days[0]}..{days[-1]} T={T} N={N} main={int(main.sum())} "
      f"analysis_cutoff=2026-11-30 panel_last={days[-1]}")
for dt in ("2026-11-30", "2026-12-08"):
    t = days.index(dt)
    print(f"GATE_PANEL {dt} lvl={lvl[t]:.6f} ma20={ma20[t]:.6f} "
          f"ratio={lvl[t]/ma20[t]-1:+.4%} above={bool(above[t])}")
print(f"GATE_PANEL {SIG} above=UNDETERMINED panel has no {SIG} row")
# last known isST per code (2026-12-08) -- sensitivity only, NOT a fill
t08 = days.index("2026-12-08")
isST_1208 = {syms[i][-6:]: bool(ISST[t08, i]) for i in range(N)}
print(f"ISST_PANEL 2026-12-08 true={int(ISST[t08].sum())}/{N} "
      f"(carry-forward to {SIG} would be unverified, sensitivity only)")

# ---------- 2. 3y daily to 2026-12-11: completeness + series ----------
series = defaultdict(list)
hist = defaultdict(int)          # code -> [(date,o,h,l,c,vol,amt,isST)]
comp = defaultdict(lambda: defaultdict(int))
with gzip.open(D3Y, "rt", newline="") as fh:
    for r in csv.DictReader(fh):
        dt = r["date"]
        if dt <= SIG: hist[r["code"]] += 1
        if dt >= "2026-12-01":
            c = comp[dt]; c["rows"] += 1
            for f in ("open", "high", "low", "close", "volume",
                      "amount", "prev_close", "isST", "turnover"):
                if r[f] in ("", None):
                    c[f"blank_{f}"] += 1
        if dt >= "2026-08-01":
            def num(x):
                try: return float(x)
                except (TypeError, ValueError): return np.nan
            series[r["code"]].append((dt, num(r["open"]), num(r["high"]),
                num(r["low"]), num(r["close"]), num(r["volume"]),
                num(r["amount"]), r["isST"]))
for dt in sorted(comp):
    c = comp[dt]
    print(f"D3Y {dt} rows={c['rows']} blank_amount={c['blank_amount']} "
          f"blank_isST={c['blank_isST']} blank_turnover={c['blank_turnover']} "
          f"blank_OHLCV={sum(c['blank_'+f] for f in ('open','high','low','close','volume'))} "
          f"blank_prev_close={c['blank_prev_close']}")
print(f"D3Y codes_with_series_from_2026-08-01={len(series)} "
      f"name_field=ABSENT official_preclose=ABSENT (prev_close=prior close)")

# per-code arrays aligned to its own trading rows; signal-day snapshot
snap = {}
for code, rows in series.items():
    rows.sort()
    idx = {r[0]: i for i, r in enumerate(rows)}
    if SIG not in idx:
        continue
    i = idx[SIG]
    dt = [r[0] for r in rows]
    cl = np.array([r[4] for r in rows]); hi = np.array([r[2] for r in rows])
    lo = np.array([r[3] for r in rows]); vo = np.array([r[5] for r in rows])
    am = np.array([r[6] for r in rows])
    ret = np.full(len(rows), np.nan)
    ret[1:] = cl[1:]/cl[:-1]-1
    def lu(j):  # approx: unadjusted close ratio >=9.5% (panel: fwd-adj R)
        return bool(j >= 1 and np.isfinite(ret[j]) and ret[j] >= 0.095)
    w60 = slice(max(0, i-59), i+1)
    h60, l60 = np.nanmax(hi[w60]), np.nanmin(lo[w60])
    rp60 = (cl[i]-l60)/(h60-l60) if h60 > l60 else np.nan
    amt20 = np.nansum(np.where(np.isfinite(am[max(0,i-19):i+1]) &
                               (am[max(0,i-19):i+1] > 0),
                               am[max(0,i-19):i+1], 0.0))/20.0
    snap[code] = dict(close=cl[i], ret=ret[i], lu=lu(i), lu1=lu(i-1),
                      lu2=lu(i-2), rp60=rp60, nrows=hist[code],
                      r20=cl[i]/cl[i-20]-1 if i >= 20 else np.nan,
                      off60=cl[i]/h60-1 if h60 > 0 else np.nan,
                      amt20=amt20, amt_days=int(np.isfinite(am[max(0,i-19):i+1]).sum()),
                      bad61=int(np.nansum(np.abs(ret[max(0,i-60):i+1]) > 0.25)),
                      traded=bool(np.isfinite(cl[i]) and vo[i] > 0),
                      isST_raw=rows[i][7], prev_date=dt[i-1] if i else "")
print(f"SIGDAY {SIG} codes_with_row={len(snap)} "
      f"prev_row_date_counts={ {d_: sum(1 for s in snap.values() if s['prev_date']==d_) for d_ in sorted({s['prev_date'] for s in snap.values()})} }")
print(f"SIGDAY isST_blank={sum(1 for s in snap.values() if s['isST_raw']=='')}/{len(snap)} "
      f"amt20_days_present_min={min(s['amt_days'] for s in snap.values())} "
      f"max={max(s['amt_days'] for s in snap.values())} (engine divides by 20, blanks=0)")

# gate approx from 3y equal-weight (unadjusted) for cross-check + 12-11
bydate = defaultdict(list)
for code, rows in series.items():
    rows.sort()
    for j in range(1, len(rows)):
        if rows[j][0] >= "2026-10-01" and rows[j-1][4] > 0 and rows[j][5] > 0:
            r = rows[j][4]/rows[j-1][4]-1
            if abs(r) <= 0.25:
                bydate[rows[j][0]].append(r)
dts = sorted(bydate); mr = np.array([np.mean(bydate[x]) for x in dts])
lv = np.cumprod(1+mr)
for dt in ("2026-11-30", "2026-12-08", SIG):
    t = dts.index(dt); ma = lv[t-19:t+1].mean()
    print(f"GATE_D3Y_APPROX {dt} n={len(bydate[dt])} mret={mr[t]:+.4%} "
          f"lvl/ma20-1={lv[t]/ma-1:+.4%} above={bool(lv[t] > ma)} "
          f"(unadjusted, ex-div unverified)")

# ---------- 3. W4 candidates for 12-14 (rehearsal only) ----------
def w4(isst_mode):
    out, funnel = [], defaultdict(int)
    for code, s in snap.items():
        funnel["sigday_row"] += 1
        if not s["lu"]: continue
        funnel["lu_1211"] += 1
        if s["lu1"]: continue
        funnel["prior1_not_lu"] += 1
        if not (np.isfinite(s["rp60"]) and s["rp60"] <= 0.5): continue
        funnel["rp60_le05"] += 1
        if not s["close"] >= 3: continue
        funnel["close_ge3_unadj"] += 1
        if isst_mode == "carry1208" and isST_1208.get(code, True): continue
        funnel[f"pass_isST_{isst_mode}"] += 1
        out.append(code)
    return sorted(out), dict(funnel)
for mode in ("unknown_pass", "carry1208"):
    cand, fn = w4(mode)
    pick = min(cand, key=lambda c: hashlib.sha256(
        f"1631|{ENTRY}|{c}".encode()).hexdigest()) if cand else None
    print(f"W4_REHEARSAL isST={mode} funnel={fn} candidates={cand} "
          f"preselect1631={pick} strict_flag="
          f"{ {c: int(not snap[c]['lu2']) for c in cand} }")
    for c in cand:
        s = snap[c]
        print(f"  W4CAND {c} close1211={s['close']:.2f} ret1211={s['ret']:+.2%} "
              f"rp60={s['rp60']:.3f} limit_price097={0.97*s['close']:.4f} "
              f"isST1211=BLANK name=ABSENT auction_open=AWAITS_0925 "
              f"first_min=AWAITS_0931_source_unverified")

# ---------- 4. 62 mask approx on signal day (rehearsal only) ----------
def pct(vals):
    o = np.argsort(np.argsort(vals)); return (o+0.5)/len(vals)
for mode in ("unknown_pass", "carry1208"):
    elig = [c for c, s in snap.items() if s["traded"] and s["nrows"] >= 120
            and s["bad61"] == 0 and np.isfinite(s["r20"])
            and np.isfinite(s["off60"]) and s["close"] >= 3 and s["amt20"] > 0
            and not (mode == "carry1208" and isST_1208.get(c, True))]
    r20 = np.array([snap[c]["r20"] for c in elig])
    amt = np.array([snap[c]["amt20"] for c in elig])
    off = np.array([snap[c]["off60"] for c in elig])
    keep = (pct(r20) > 0.6) & (pct(amt) <= 0.2) & (pct(off) <= 0.2)
    mask = sorted(c for c, k in zip(elig, keep) if k)
    print(f"62_REHEARSAL isST={mode} elig_approx={len(elig)} "
          f"mask_r20gt06_amtle02_offle02={len(mask)} codes={mask}")
print("62_ENTRY_DAY elig[2026-12-14]/traded/luS_sealed=AWAITS_1214_close "
      "(engine rechecks elig on entry day; pre-open undeterminable)")
print("62_SLOTS 8-slot occupancy state at paper start=EMPTY_BY_DEFINITION "
      "only if 12-14 is day 1; seed/shuffle pick = rehearsal, not frozen "
      "in 1631-style table (unverified: 1630 json absent locally)")

# ---------- 5. 1631 template field prefill audit ----------
prefill = {  # field -> status pre-open 12-14
 "trade_date": "PREFILL", "code": "PREFILL", "name": "MISSING_NO_SOURCE",
 "prev_close": "PREFILL_1211_close_unadj_official_preclose_missing",
 "prev_limit_up": "APPROX_unadj_ratio", "prior1_limit_up": "APPROX",
 "prior2_limit_up": "APPROX", "strict_flag": "APPROX",
 "rp60": "APPROX_unadj_vs_panel_fwdadj", "is_st": "MISSING_blank_1209_1211",
 "price_ge3": "APPROX_unadj_vs_fwdadj", "candidate_frozen": "PROVISIONAL_isST",
 "preselected_limit": "PREFILL_hash1631", "preselect_hash": "PREFILL",
 "slot_free_limit": "PREFILL_day1_empty", "slot_free_print": "PREFILL_day1_empty",
 "auction_open": "AWAITS_0925", "open_ratio": "AWAITS_0925",
 "open_class": "AWAITS_0925", "daily_open": "AWAITS_1214_close",
 "snapshot_dev_pct": "AWAITS_1214_close", "limit_price": "PREFILL_097x",
 "limit_event_fill": "AWAITS_0925", "limit_fill_price": "AWAITS_0925",
 "print_inband": "AWAITS_0925", "first_min_price": "AWAITS_0931_source_unverified",
 "first_min_time": "AWAITS_0931", "first_min_source": "MISSING_source_unsettled",
 "print_event_fill": "AWAITS_0931", "print_fill_price": "AWAITS_0931",
 "print_slippage_pct": "AWAITS_0931", "exit_date": "AWAITS_next_close",
 "exit_close": "AWAITS_next_close", "exit_delay_reason": "AWAITS_next_close",
 "limit_gross_ret": "AWAITS_exit", "limit_net_ret_05": "AWAITS_exit",
 "print_gross_ret": "AWAITS_exit", "print_net_ret_05": "AWAITS_exit",
 "data_status": "PREFILL_missing_isST_flag", "missing_reason": "PREFILL",
 "notes": "PREFILL"}
for fn in ("candidates_daily.csv", "trades_dual_track.csv", "daily_summary.csv"):
    with open(os.path.join(TPL, fn)) as fh:
        fields = next(csv.reader(fh))
    known = [f for f in fields if f in prefill]
    print(f"TEMPLATE {fn} fields={len(fields)} audited={len(known)}")
    if fn == "candidates_daily.csv":
        from collections import Counter
        print("  PREFILL_STATUS " + " ".join(
            f"{k}={v}" for k, v in sorted(Counter(prefill[f] for f in fields).items())))
print("MISSING_FIELDS name,is_st(12-09..11),amount(12-09..11),turnover(12-09..11),"
      "official_preclose,first_min_source,auction_snapshot_source_status_1214,"
      "1630_frozen_json_local,62_seed_pick_freeze,elig_entry_day_1214")
print("STATUS dry_run_only paper_only no_orders no_email no_recommendation "
      f"data_asof panel=2026-12-08(cutoff2026-11-30) d3y={SIG} entry={ENTRY}")

"""1836 cold-pool v2 per-stock paper ledger (description/bookkeeping only).

Frozen 62 single-stock rule (1765/1787): mask = elig & r20 pct>0.6 &
20d-amt pct<=0.2 & off60 pct<=0.2; gate = EW lvl>MA20, entry day t uses
above[t-1]; empty slot draws 1 from mask[t-1] (rng(seed,t) shuffle, seeds
0-29); buy t close full position, sealed limit-up -> pend substitute,
hold 10 trading days sell at close, limit-down/suspension defers.
Engine head exec'd verbatim from 1765_task/run.py. Anchor first:
flat0.5% terminal median 2.3442 / entries median 98 (2021-01-04..
2026-11-30); mismatch stops. Ledger then extends the SAME rule to panel
end (2026-12-08) with a bookkeeping sim that mirrors run_one selection
exactly (validated against engine in anchor mode) but does NOT force-exit
on the last day, so open holdings / pend substitutes are listed per seed.
Latest raw closes to 2026-12-11 supplemented from data-3y csv.gz
(Sina-filled 12-09..11: amount/isST/turnover missing, unverified; mask/
gate NOT recomputed past panel end). No parameter search, no passing
verdict (292: no split-half run, no candidate claim). Idempotent:
rerunning overwrites the three ledger CSVs deterministically.
"""
import os, csv
_src = open(os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/helper-1707-1213/1765_task/run.py")).read()
exec(compile(_src.split("# ---------- anchors + full-universe")[0], "1765_head", "exec"))

OUT = os.path.dirname(os.path.abspath(__file__))
mret_f, above_f, elig_f, mask_f = half_setup(None)
cands_f = cold_cands(mask_f, elig_f, above_f)
print(f"FUNNEL1836 trials=0_param_search cells=anchor_flat3+lot1w+ledger30seeds+candidates "
      f"panel={days[0]}..{days[-1]} anchor_window={days[s0]}..{days[e0]}")

# ---------- anchor (must match or stop) ----------
anchor_ok = True
for cost, must in [(0.0025, 2.9899), (0.005, 2.3442), (0.01, 1.4380)]:
    cur, sts, _ = run_cell(cands_f, "flat", cost)
    o = report(f"ANCHOR1836 flat{cost}", cur, mret_f, sts)
    ent_med = float(np.median([x["entries"] for x in sts]))
    ok = abs(o["med"] - must) < 0.00005
    if cost == 0.005:
        ok = ok and ent_med == 98
    anchor_ok &= ok
    print(f"ANCHOR_CHECK1836 flat{cost} med={o['med']:.4f} must={must:.4f} "
          f"entries_med={ent_med:.0f} match={ok}")
cur_lot, sts_lot, fees_lot = run_cell(cands_f, "real_lot", (10000.0, 0.001))
o_lot = report("ANCHOR1836 slip01_lot_10000", cur_lot, mret_f, sts_lot)
fee_report("ANCHOR1836 slip01_lot_10000", fees_lot)
ok_lot = abs(o_lot["med"] - 2.4260) < 0.00005
anchor_ok &= ok_lot
print(f"ANCHOR_CHECK1836 lot10000 med={o_lot['med']:.4f} must=2.4260 match={ok_lot}")
print(f"ANCHOR1836 match={anchor_ok}")
if not anchor_ok:
    print("STOP anchor mismatch; ledger NOT built"); raise SystemExit(1)

# ---------- bookkeeping sim mirroring run_one(flat) selection ----------
E = T - 1  # panel end index (2026-12-08)
def sim_ledger(k, end_idx, force_exit_last):
    """Mirror run_one flat logic; record per-trade ledger fields.
    force_exit_last=True replicates engine (sell at end_idx regardless)."""
    cash = 1.0; hold = -1; ent = 0; exd = 0; pend = -1; pend_sig = -1; pend_dec = -1
    trades = []; cur = None; blocked = []
    def try_buy(i, t, sig_t, via_pend):
        nonlocal hold, ent, exd, cur
        hold = i; ent = t; exd = t + 10
        cur = dict(seed=k, sym=int(i), code=syms[i], signal_day=days[sig_t],
                   entry_day=days[t], entry_idx=int(t), via_pend=bool(via_pend),
                   entry_raw=float(RAW[t, i]), entry_adj=float(Cf[t, i]),
                   entry_luS=bool(luS[t, i]), exit_day=None, exit_idx=None,
                   exit_raw=None, ret_adj=None, ret_net_flat05=None)
        trades.append(cur)
    for t in range(s0, end_idx + 1):
        if hold >= 0 and t >= exd and ((traded[t, hold] and not dnS[t, hold])
                                        or (force_exit_last and t == end_idx)):
            r = P[t, hold] / P[ent, hold] - 1
            cash *= (1 + r - 0.005)
            cur.update(exit_day=days[t], exit_idx=int(t),
                       exit_raw=float(RAW[t, hold]), ret_adj=float(r),
                       ret_net_flat05=float(r - 0.005))
            hold = -1; cur = None
        if t < end_idx:
            if pend >= 0 and traded[t, pend] and not luS[t, pend]:
                i, sg = pend, pend_sig; pend = -1
                try_buy(i, t, sg, True)
            cand_t = None
            if above_f[t - 1]:
                idx = np.where(mask_f[t - 1] & traded[t] & elig_f[t])[0]
                if len(idx):
                    cand_t = idx
            if cand_t is not None and hold < 0 and pend < 0:
                cl = [int(i) for i in cand_t]
                rng = np.random.default_rng((k, t)); rng.shuffle(cl)
                i = cl[0]
                if luS[t, i]:
                    rest = [x for x in cl[1:] if not luS[t, x]]
                    blocked.append(dict(seed=k, day=days[t], code=syms[i],
                                        sub_code=syms[rest[0]] if rest else None))
                    if rest:
                        pend = rest[0]; pend_sig = t - 1; pend_dec = t
                else:
                    try_buy(i, t, t - 1, False)
    return cash, trades, (pend, pend_sig, pend_dec), blocked

# validate mirror vs engine in anchor mode (forced exit at e0)
val_ok = True
for k in range(30):
    cash_k, tr_k, _, _ = sim_ledger(k, e0, True)
    eq_k, st_k, _ = run_one(k, cands_f, "flat", 0.005)
    same = (abs(cash_k - eq_k[-1]) < 1e-12
            and [x["entry_day"] for x in tr_k] == st_k["entry_dates"]
            and [x["exit_day"] for x in tr_k] == st_k["exit_dates"])
    val_ok &= same
print(f"MIRROR1836 anchor_mode_all30seeds_match_engine={val_ok}")
if not val_ok:
    print("STOP mirror mismatch; ledger NOT built"); raise SystemExit(1)

# ---------- trading calendar: panel + csv supplement days ----------
CSV3Y = os.path.expanduser(
    "~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
supp = {}  # (date, symbol) -> close ; only >=2026-12-01
cal_extra = set()
for chunk in pd.read_csv(CSV3Y, usecols=["date", "symbol", "close", "isST"],
                         chunksize=400000):
    ch = chunk[chunk["date"] >= "2026-12-01"]
    for dt, sy, cl, st in zip(ch["date"], ch["symbol"], ch["close"], ch["isST"]):
        supp[(dt, sy)] = (float(cl) if pd.notna(cl) else np.nan,
                          st if pd.notna(st) else None)
        cal_extra.add(dt)
cal = sorted(set(days) | cal_extra)
cal_pos = {d: i for i, d in enumerate(cal)}
def cal_add(day, n):
    """n trading days after day on known calendar; beyond end -> weekday
    estimate flagged unverified (holidays unknown)."""
    i = cal_pos[day] + n
    if i < len(cal):
        return cal[i], ""
    from datetime import date, timedelta
    y, m, dd = map(int, cal[-1].split("-")); cur = date(y, m, dd)
    left = i - (len(cal) - 1)
    while left > 0:
        cur += timedelta(days=1)
        if cur.weekday() < 5:
            left -= 1
    return cur.isoformat(), "weekday_est_unverified"

# ---------- ledger to panel end ----------
rows_hold, rows_recent, pend_rows, blocked_recent = [], [], [], []
for k in range(30):
    _, trades, (pend, pend_sig, pend_dec), blocked = sim_ledger(k, E, False)
    blocked_recent += [b for b in blocked if b["day"] >= "2026-11-01"]
    for tr in trades:
        if tr["entry_day"] < "2026-10-01":
            continue
        t1, t1f = cal_add(tr["entry_day"], 1)
        plan, planf = cal_add(tr["entry_day"], 10)
        row = dict(seed=k, code=tr["code"], signal_day=tr["signal_day"],
                   entry_day=tr["entry_day"], via_pend=tr["via_pend"],
                   entry_raw=round(tr["entry_raw"], 4),
                   entry_luS_sealed=tr["entry_luS"], t1_sellable=t1,
                   planned_exit_10d=plan, planned_exit_flag=planf,
                   status="open" if tr["exit_day"] is None else "closed",
                   exit_day=tr["exit_day"] or "",
                   exit_raw=(round(tr["exit_raw"], 4)
                             if tr["exit_raw"] is not None else ""),
                   ret_adj=(round(tr["ret_adj"], 6)
                            if tr["ret_adj"] is not None else ""),
                   ret_net_flat05=(round(tr["ret_net_flat05"], 6)
                                   if tr["ret_net_flat05"] is not None else ""))
        if tr["exit_day"] is None:
            i = tr["sym"]
            px_e = float(RAW[E, i]); r_adj = P[E, i] / P[tr["entry_idx"], i] - 1
            last_dt = max([d for (d, sy) in supp if sy == tr["code"]], default="")
            px_last, isst_last = supp.get((last_dt, tr["code"]), (np.nan, None))
            row.update(panel_end_day=days[E], panel_end_raw=round(px_e, 4),
                       float_adj=round(float(r_adj), 6),
                       float_net_flat05=round(float(r_adj - 0.005), 6),
                       supp_last_day=last_dt,
                       supp_last_raw=(round(px_last, 4)
                                      if np.isfinite(px_last) else ""),
                       float_raw_to_supp=(round(px_last / tr["entry_raw"] - 1, 6)
                                          if np.isfinite(px_last) else ""),
                       supp_isST=("missing" if isst_last is None else isst_last),
                       hold_td_so_far=E - tr["entry_idx"])
            rows_hold.append(row)
        rows_recent.append(row)
    if pend >= 0:
        pend_rows.append(dict(seed=k, code=syms[pend], signal_day=days[pend_sig],
                              decision_day=days[pend_dec],
                              pend_luS_panel_end=bool(luS[E, pend]),
                              pend_traded_panel_end=bool(traded[E, pend])))

n_open = len(rows_hold)
floats = [r["float_net_flat05"] for r in rows_hold]
print(f"LEDGER1836 panel_end={days[E]} seeds=30 open_holdings={n_open} "
      f"empty_seeds={30 - n_open} pend_pending={len(pend_rows)} "
      f"distinct_open_codes={len({r['code'] for r in rows_hold})}")
if floats:
    print(f"LEDGER1836 float_net_flat05 med={np.median(floats):.4f} "
          f"min={min(floats):.4f} max={max(floats):.4f} "
          f"frac_pos={np.mean([f > 0 for f in floats]):.4f}")
for r in sorted(rows_hold, key=lambda x: x["seed"]):
    print(f"HOLD1836 seed={r['seed']} code={r['code']} signal={r['signal_day']} "
          f"entry={r['entry_day']} via_pend={r['via_pend']} entry_raw={r['entry_raw']} "
          f"entry_luS={r['entry_luS_sealed']} t1={r['t1_sellable']} "
          f"plan_exit={r['planned_exit_10d']}{'*' if r['planned_exit_flag'] else ''} "
          f"hold_td={r['hold_td_so_far']} panel_end_raw={r['panel_end_raw']} "
          f"float_adj={r['float_adj']:.4f} float_net05={r['float_net_flat05']:.4f} "
          f"supp={r['supp_last_day']}:{r['supp_last_raw']} "
          f"float_raw_supp={r['float_raw_to_supp']}")
for p in pend_rows:
    print(f"PEND1836 seed={p['seed']} code={p['code']} signal={p['signal_day']} "
          f"decision={p['decision_day']} luS_end={p['pend_luS_panel_end']} "
          f"traded_end={p['pend_traded_panel_end']}")
from collections import Counter as _C
print(f"HOLDBYCODE1836 {sorted(_C(r['code'] for r in rows_hold).items())}")
print(f"BLOCKED1836 since_2026-11-01 n={len(blocked_recent)} "
      f"detail={[(b['seed'], b['day'], b['code'], b['sub_code']) for b in blocked_recent]}")
recent_closed = [r for r in rows_recent if r["status"] == "closed"]
print(f"RECENT1836 entries_since_2026-10-01={len(rows_recent)} "
      f"closed={len(recent_closed)} open={n_open}")

# ---------- candidate pool at panel end (signal for next entry day) ----------
lvl = np.cumprod(1 + np.where(np.arange(T) > 0, mret_f, 0))
ma20 = pd.Series(np.cumprod(1 + mret_f)).rolling(20).mean().values
lvl2 = np.cumprod(1 + mret_f)
def pct_row(x, elig_row):
    idx = np.where(elig_row)[0]; out = np.full(N, np.nan)
    o = np.argsort(np.argsort(x[idx])); out[idx] = (o + 0.5) / len(idx)
    return out
pr20, pamt, poff = (pct_row(r20[E], elig_f[E]), pct_row(amt_raw[E], elig_f[E]),
                    pct_row(off60[E], elig_f[E]))
cand_idx = np.where(mask_f[E])[0]
rows_cand = []
for i in cand_idx:
    last_dt = max([d for (d, sy) in supp if sy == syms[i]], default="")
    px_last, isst_last = supp.get((last_dt, syms[i]), (np.nan, None))
    rows_cand.append(dict(code=syms[i], signal_day=days[E],
                          raw_close=round(float(RAW[E, i]), 4),
                          r20=round(float(r20[E, i]), 6),
                          r20_pct=round(float(pr20[i]), 4),
                          amt20_amtbs_div100=round(float(amt_raw[E, i]), 2),
                          amt_pct=round(float(pamt[i]), 4),
                          off60=round(float(off60[E, i]), 6),
                          off60_pct=round(float(poff[i]), 4),
                          luS_signal_day=bool(luS[E, i]),
                          supp_last_day=last_dt,
                          supp_last_raw=(round(px_last, 4)
                                         if np.isfinite(px_last) else ""),
                          supp_isST=("missing" if isst_last is None else isst_last)))
print(f"CAND1836 signal_day={days[E]} elig_n={int(elig_f[E].sum())} "
      f"mask_n={len(cand_idx)} gate_above={bool(above_f[E])} "
      f"ew_lvl={lvl2[E]:.4f} ew_ma20={ma20[E]:.4f} "
      f"mask_luS_n={int(luS[E, cand_idx].sum()) if len(cand_idx) else 0}")
for r in sorted(rows_cand, key=lambda x: x["code"]):
    print(f"CANDROW1836 code={r['code']} raw={r['raw_close']} r20={r['r20']} "
          f"r20_pct={r['r20_pct']} amt_pct={r['amt_pct']} off60={r['off60']} "
          f"off60_pct={r['off60_pct']} luS={r['luS_signal_day']} "
          f"supp={r['supp_last_day']}:{r['supp_last_raw']} isST={r['supp_isST']}")
for t in range(E - 14, E + 1):
    cand_next = int((mask_f[t] & traded[t + 1] & elig_f[t + 1]).sum()) if t + 1 <= E else -1
    print(f"FUNNEL1836 day={days[t]} gate_above={bool(above_f[t])} "
          f"elig_n={int(elig_f[t].sum())} mask_n={int(mask_f[t].sum())} "
          f"cands_next_entry={cand_next}")
# supplement consistency: csv close on panel-end day vs RAW for open+cand codes
chk = []
for code in {r["code"] for r in rows_hold} | {r["code"] for r in rows_cand}:
    i = syms.index(code)
    v = supp.get((days[E], code), (np.nan, None))[0]
    if np.isfinite(v) and np.isfinite(RAW[E, i]):
        chk.append(abs(v - RAW[E, i]))
print(f"SUPP1836 csv_days={sorted(cal_extra)} check_vs_RAW_{days[E]} "
      f"n={len(chk)} max_abs_diff={max(chk) if chk else -1:.6f} "
      f"note=Sina-filled 2026-12-09..11 amount/isST/turnover missing unverified; "
      f"mask/gate not recomputed past panel end")

# ---------- write CSVs (idempotent overwrite) ----------
def write_csv(name, rows):
    if not rows:
        rows = [dict(note="empty")]
    keys = list(rows[0].keys())
    for r in rows:
        for kk in r:
            if kk not in keys:
                keys.append(kk)
    with open(os.path.join(OUT, name), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({kk: r.get(kk, "") for kk in keys})
    print(f"CSV1836 {name} rows={len(rows)}")
write_csv("ledger_holdings.csv", sorted(rows_hold, key=lambda x: x["seed"]))
write_csv("ledger_recent_trades.csv",
          sorted(rows_recent, key=lambda x: (x["entry_day"], x["seed"])))
write_csv("ledger_candidates.csv", sorted(rows_cand, key=lambda x: x["code"]))
print("NOTE1836 bookkeeping only: 30 seeds share mask/gate path, not independent; "
      "float_net_flat05 = adj-price return minus 0.5% roundtrip flat cost (engine "
      "caliber, cost deducted at exit); float_raw_to_supp uses raw closes, ex-div "
      "between entry and supp day unverified; planned_exit beyond csv calendar is "
      "weekday estimate unverified; no split-half, no passing verdict (292)")

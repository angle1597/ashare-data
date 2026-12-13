"""1838 slippage stress: cost 1% + entry gap eats one tick (description only).

Frozen 62 single-stock cold rule (1787/1765): mask r20 pct>0.6 & 20d amt pct
<=0.2 & off60 pct<=0.2 within elig; gate EW>MA20 via above[t-1]; empty slot
draws 1 from mask[t-1], seeds 0-29; buy t close, sealed-limit-up substitute
pend, hold 10d sell close, limit-down/suspension defer. Engine head exec'd
from 1765_task verbatim. Anchors first: flat0.5% med 2.3442, flat1% med
1.4380 (1801); mismatch stops.

Stress definitions (all on top of flat roundtrip cost 1%, deducted as engine
does: cash *= gross - 0.01):
  tick_in      entry price +1 minimum tick 0.01 CNY: factor RAW[ent]/(RAW[ent]+0.01)
  tick_inout   tick_in + exit price -1 tick: factor (RAW[ex]-0.01)/RAW[ex]
  bp10_inout   fixed-bp version of one tick: entry +10bp, exit -10bp
  nextopen     entry repriced at next-day open O[ent+1] (T+1 executable),
               same exit date (hold shortens by 1 day); if ent+1 not traded /
               O invalid / open sealed limit-up, trade skipped (cash, no cost)
  nextopen_xt  nextopen + exit -1 tick
  nextopen_cascade  full engine rerun: decision day t, buy t+1 open, exit
               entry+10 close (defer limit-down/suspension), slot occupancy
               and subsequent picks cascade; sealed-open buy skipped, no retry
Paired cells (tick/bp/nextopen/nextopen_xt) keep baseline trades (sym/entry/
exit per seed) and only reprice: isolates price stress, no cascade; curve
reconstruction verified identical to engine flat curves before repricing.
0 parameter search; cells = 3 flat anchors + 1 real-lot anchor + 6 stress.
No passing verdict (292: no split-half). Pseudo-OOS: params saw thru 2026-11.
"""
import os
_src = open(os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/helper-1707-1213/1765_task/run.py")).read()
exec(compile(_src.split("# ---------- anchors + full-universe")[0], "1765_head", "exec"))

mret_f, above_f, elig_f, mask_f = half_setup(None)
print(f"FUNNEL_POOL FULL elig_days_med={np.median(elig_f[s0:e0].sum(1)):.0f} "
      f"mask_days_med={np.median(mask_f[s0:e0].sum(1)):.0f} gate_days={int(above_f[s0:e0].sum())}/{e0-s0}")
cands_f = cold_cands(mask_f, elig_f, above_f)

# ---------- anchors ----------
anchor_ok = True
base = {}
for cost, must in [(0.0025, 2.9899), (0.005, 2.3442), (0.01, 1.4380)]:
    cur, sts, _ = run_cell(cands_f, "flat", cost)
    o = report(f"ANCHOR flat{cost}", cur, mret_f, sts)
    ok = abs(o["med"] - must) < 0.00005; anchor_ok &= ok
    print(f"ANCHOR_CHECK flat{cost} med={o['med']:.4f} must={must:.4f} match={ok}")
    base[cost] = (cur, sts)
cur_lot, sts_lot, fees_lot = run_cell(cands_f, "real_lot", (10000.0, 0.001))
o_lot = report("ANCHOR slip01_lot_10000", cur_lot, mret_f, sts_lot)
fee_report("slip01_lot_10000", fees_lot)
ok = abs(o_lot["med"] - 2.4260) < 0.00005; anchor_ok &= ok
print(f"ANCHOR_CHECK slip01_lot_10000 med={o_lot['med']:.4f} must=2.4260 match={ok}")
print(f"ANCHOR1838 match={anchor_ok}")
if not anchor_ok:
    print("STOP anchor mismatch; stress NOT read"); raise SystemExit(1)

sts_base = base[0.01][1]
# trades must be cost-independent in flat engine
same_trades = all(
    [(t["sym"], t["ent"], t["ex"]) for t in base[0.005][1][k]["trades"]] ==
    [(t["sym"], t["ent"], t["ex"]) for t in sts_base[k]["trades"]] for k in range(30))
open_end = sum(1 for k in range(30) for t in sts_base[k]["trades"] if t["ex"] < 0)
print(f"TRADES1838 cost_independent={same_trades} entries_med="
      f"{np.median([s['entries'] for s in sts_base]):.0f} pooled="
      f"{sum(s['entries'] for s in sts_base)} open_at_end_pooled={open_end}")

# ---------- paired repricing reconstruction ----------
def sealed_open(t, i):
    return bool(luS[t, i] and np.isfinite(O[t, i]) and O[t, i] >= Hf[t, i] * 0.999)

def entry_spec(kind, tr):
    """return (skip, factor_full, factor_on_entry_day)"""
    i, ent = tr["sym"], tr["ent"]
    if kind == "flat":
        return False, 1.0, 1.0
    if kind in ("tick_in", "tick_inout"):
        px = RAW[ent, i]
        f = px / (px + 0.01) if np.isfinite(px) and px > 0 else np.nan
        return (not np.isfinite(f)), f, f
    if kind == "bp10_inout":
        return False, 1 / 1.001, 1 / 1.001
    if kind in ("nextopen", "nextopen_xt"):
        t1 = ent + 1
        if t1 > e0 or not traded[t1, i] or not (np.isfinite(O[t1, i]) and O[t1, i] > 0) \
                or sealed_open(t1, i):
            return True, np.nan, 1.0
        return False, float(Cf[ent, i] / O[t1, i]), 1.0
    raise ValueError(kind)

def exit_factor(kind, tr):
    i, ex = tr["sym"], tr["ex"]
    if kind in ("tick_inout", "nextopen_xt"):
        px = RAW[ex, i]
        return (px - 0.01) / px if np.isfinite(px) and px > 0.01 else np.nan
    if kind == "bp10_inout":
        return 0.999
    return 1.0

def reprice(kind, cost=0.01):
    curves, skip_counts = [], []
    for k in range(30):
        eq = np.full(e0 - s0 + 1, np.nan); cash = 1.0; filled = 0; skips = 0
        for tr in sts_base[k]["trades"]:
            i, ent, ex = tr["sym"], tr["ent"], tr["ex"]
            skip, f_full, f_day0 = entry_spec(kind, tr)
            if skip:
                skips += 1; continue
            eq[filled:max(filled, ent - s0)] = cash
            last_mark = (ex - 1) if ex >= 0 else e0
            for d in range(ent, last_mark + 1):
                f = f_day0 if d == ent else f_full
                eq[d - s0] = cash * P[d, i] / P[ent, i] * f
            if ex >= 0:
                gross = P[ex, i] / P[ent, i] * f_full * exit_factor(kind, tr)
                cash = cash * (gross - cost)
                eq[ex - s0] = cash; filled = ex - s0 + 1
            else:
                filled = e0 - s0 + 1
        eq[filled:] = cash if np.isnan(eq[-1]) else eq[-1]
        # cash days before first entry / between trades already filled;
        # any remaining nan = idle cash at last known level
        last = 1.0
        for j in range(len(eq)):
            if np.isnan(eq[j]):
                eq[j] = last
            else:
                last = eq[j]
        curves.append(eq); skip_counts.append(skips)
    return np.array(curves), skip_counts

# reconstruction identity vs engine flat curves
for cost in (0.005, 0.01):
    rec, _ = reprice("flat", cost=cost)
    md = float(np.abs(rec - base[cost][0]).max())
    print(f"RECON1838 flat{cost} max_abs_diff_vs_engine={md:.3e} match={md < 1e-12}")
    assert md < 1e-12

# gap / tick diagnostics on baseline entries (pooled seeds + distinct)
gaps, tick_rel, sealed_n, notraded_n, distinct = [], [], 0, 0, set()
for k in range(30):
    for tr in sts_base[k]["trades"]:
        i, ent = tr["sym"], tr["ent"]; t1 = ent + 1
        tick_rel.append(0.01 / RAW[ent, i])
        if t1 <= e0 and traded[t1, i] and np.isfinite(O[t1, i]) and O[t1, i] > 0:
            gaps.append(O[t1, i] / Cf[ent, i] - 1)
            sealed_n += sealed_open(t1, i)
            distinct.add((ent, i))
        else:
            notraded_n += 1
gaps = np.array(gaps); tick_rel = np.array(tick_rel)
print(f"GAP1838 pooled_entries={sum(s['entries'] for s in sts_base)} gap_n={len(gaps)} "
      f"distinct_ent_sym={len(distinct)} notraded_or_invalid_next={notraded_n} "
      f"sealed_open_next={sealed_n} gap_mean={gaps.mean():.4f} gap_med={np.median(gaps):.4f} "
      f"gap_p10={np.percentile(gaps,10):.4f} gap_p90={np.percentile(gaps,90):.4f} "
      f"frac_gap_pos={(gaps>0).mean():.4f} frac_gap_gt2pct={(gaps>0.02).mean():.4f} "
      f"frac_gap_lt_minus2pct={(gaps<-0.02).mean():.4f} "
      f"tick_rel_med={np.median(tick_rel):.6f} tick_rel_p10={np.percentile(tick_rel,10):.6f} "
      f"tick_rel_p90={np.percentile(tick_rel,90):.6f} entry_px_med="
      f"{np.median([RAW[t['ent'],t['sym']] for k in range(30) for t in sts_base[k]['trades']]):.2f}")

# ---------- cascading next-open engine ----------
def run_cascade(k, cost=0.01):
    cash = 1.0; hold = -1; ent = 0; exd = 0; pend_buy = -1; f_in = 1.0
    eq = np.zeros(e0 - s0 + 1)
    ntr = att = blk = sub = nosub = entries = skip_sealed = skip_notraded = 0
    for t in range(s0, e0 + 1):
        if hold >= 0 and t >= exd and (traded[t, hold] and not dnS[t, hold] or t == e0):
            gross = P[t, hold] / P[ent, hold] * f_in
            cash *= (gross - cost); hold = -1; ntr += 1
        if pend_buy >= 0 and hold < 0:
            i = pend_buy; pend_buy = -1
            if not traded[t, i] or not (np.isfinite(O[t, i]) and O[t, i] > 0):
                skip_notraded += 1
            elif sealed_open(t, i):
                skip_sealed += 1
            else:
                hold = i; ent = t; exd = t + 10; entries += 1
                f_in = float(Cf[t, i] / O[t, i])
        if t < e0 and cands_f[t] is not None and hold < 0 and pend_buy < 0:
            cl = [int(i) for i in cands_f[t]]
            rng = np.random.default_rng((k, t)); rng.shuffle(cl)
            att += 1; i = cl[0]
            if luS[t, i]:
                blk += 1
                rest = [x for x in cl[1:] if not luS[t, x]]
                if rest:
                    pend_buy = rest[0]; sub += 1
                else:
                    nosub += 1
            else:
                pend_buy = i
        eq[t - s0] = cash * P[t, hold] / P[ent, hold] * f_in if hold >= 0 else cash
    st = dict(ntr=ntr, att=att, blk=blk, sub=sub, nosub=nosub, decide=entries,
              skip=skip_sealed + skip_notraded, skip_noprice=skip_notraded,
              entries=entries, hold_days=0, pend_days=0)
    return eq, st, skip_sealed, skip_notraded

# ---------- stress cells ----------
cells = {}
for kind in ("tick_in", "tick_inout", "bp10_inout", "nextopen", "nextopen_xt"):
    cur, skips = reprice(kind, cost=0.01)
    o = report(f"STRESS1838 {kind}_cost1pct", cur, mret_f, sts_base)
    cells[kind] = (cur, o)
    print(f"SKIP1838 {kind} skips_med={np.median(skips):.0f} pooled={sum(skips)}")
cur_c, sts_c, ss_c, sn_c = [], [], [], []
for k in range(30):
    eq, st, a, b = run_cascade(k)
    cur_c.append(eq); sts_c.append(st); ss_c.append(a); sn_c.append(b)
cur_c = np.array(cur_c)
o_c = report("STRESS1838 nextopen_cascade_cost1pct", cur_c, mret_f, sts_c)
cells["nextopen_cascade"] = (cur_c, o_c)
print(f"SKIP1838 nextopen_cascade sealed_med={np.median(ss_c):.0f} pooled={sum(ss_c)} "
      f"notraded_med={np.median(sn_c):.0f} pooled={sum(sn_c)} "
      f"entries_med={np.median([s['entries'] for s in sts_c]):.0f} "
      f"trades_med={np.median([s['ntr'] for s in sts_c]):.0f}")

fin1 = base[0.01][0][:, -1]
for kind, (cur, o) in cells.items():
    fin = cur[:, -1]; ld = np.log(fin / fin1)
    print(f"VERDICT1838 {kind} med={o['med']:.4f} p10={o['p10']:.4f} p90={o['p90']:.4f} "
          f"med_gt_1p5={o['med'] > 1.5} frac_seeds_ge_1p5={(fin>=1.5).mean():.4f} "
          f"frac_below1={(fin<1).mean():.4f} mdd_med={o['mdd_med']:.4f} "
          f"mdd_worst={o['mdd_worst']:.4f} seg2021_23={o['segs'][0]:.4f} "
          f"seg2024_26={o['segs'][1]:.4f} paired_logdiff_vs_flat1pct_med={np.median(ld):.4f} "
          f"p10={np.percentile(ld,10):.4f} p90={np.percentile(ld,90):.4f} "
          f"ratio_med={o['med']/np.median(fin1):.4f}")
print(f"VERDICT1838 flat1pct_anchor med={np.median(fin1):.4f} "
      f"med_gt_1p5={np.median(fin1) > 1.5} frac_seeds_ge_1p5={(fin1>=1.5).mean():.4f}")
print("NOTE1838 description/stress only: paired cells reprice baseline trades "
      "(no cascade except nextopen_cascade); nextopen same-exit shortens hold "
      "by 1 day; tick=0.01 CNY minimum price increment on RAW price; no "
      "parameter search, no threshold scan, no split-half, no passing "
      "verdict (292); pseudo-OOS, true OOS from 2026-12-14 unverified; "
      "real intraday fill/queue at open unverified")

"""1839 capacity: frozen 62 single-stock cold rule, principals 100k/500k/2M CNY,
position capped at 5% of entry-day amount (primary) / 20d mean amount (sensitivity),
partial fill + residual cash, 100-share lots, 0.5% roundtrip cost on filled notional.
Anchors first (flat0.5% 2.3442, real-fee lot 10k 2.4260 / 100k 2.7549); mismatch stops.
0 parameter search (5% and principals given); no tuning, no passing verdict (292)."""
import os
_src = open(os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/helper-1707-1213/1765_task/run.py")).read()
exec(compile(_src.split("# ---------- anchors + full-universe")[0], "1765_head", "exec"))
from scipy import stats as stats_

mret_f, above_f, elig_f, mask_f = half_setup(None)
cands_f = cold_cands(mask_f, elig_f, above_f)
print("FUNNEL1839 trials=0_param_search anchor_cells=3 capacity_cells=9 "
      "(3 principals x cap none/entryday5pct/amt20_5pct) seeds=0-29 "
      f"cand_days={sum(c is not None for c in cands_f)} window={days[s0]}..{days[e0]}")

# ---------- anchors ----------
anchor_ok = True
cur, sts, _ = run_cell(cands_f, "flat", 0.005)
med = float(np.median(cur[:, -1])); ok = abs(med - 2.3442) < 5e-5; anchor_ok &= ok
print(f"ANCHOR1839 flat0.005 med={med:.4f} must=2.3442 match={ok}")
for prin, must in [(10000.0, 2.4260), (100000.0, 2.7549)]:
    cur, sts, fees = run_cell(cands_f, "real_lot", (prin, 0.001))
    med = float(np.median(cur[:, -1])); ok = abs(med - must) < 5e-5; anchor_ok &= ok
    print(f"ANCHOR1839 real_lot_slip01 principal={int(prin)} med={med:.4f} must={must:.4f} match={ok}")
print(f"ANCHOR1839 match={anchor_ok}")
if not anchor_ok:
    print("STOP anchor mismatch; capacity NOT read"); raise SystemExit(1)

# ---------- capacity engine (selection/exit identical to run_one; sizing capped) ----------
def run_cap(k, principal, cap_basis, cost=0.005, Hd=10):
    cash = float(principal); hold = -1; ent = 0; exd = 0; pend = -1
    notional = 0.0; leftover = cash
    eq = np.zeros(e0 - s0 + 1); entries = []
    att = blk = sub = nosub = skip = 0
    def try_buy(i, t):
        nonlocal hold, ent, exd, notional, leftover, skip
        px = RAW[t, i]
        if not (np.isfinite(px) and px > 0):
            skip += 1; return False
        desired = int(cash // (100 * px))
        if cap_basis == "none":
            cap_amt = np.inf; cap_lots = desired
        elif cap_basis == "entry":
            a = AMTBS[t, i]
            cap_amt = 0.05 * a if (np.isfinite(a) and a > 0) else 0.0
            cap_lots = int(cap_amt // (100 * px))
        else:  # amt20 sensitivity: 20d mean ending t-1 (ex-ante), amt_raw=mean20(AMTBS/100), yuan=amt_raw*100
            cap_amt = 0.05 * amt_raw[t-1, i] * 100.0
            cap_lots = int(cap_amt // (100 * px))
        lots = min(desired, cap_lots)
        if lots <= 0:
            skip += 1
            entries.append(dict(t=int(t), filled=False, restricted=bool(desired > cap_lots),
                                frac=0.0, cap_amt=float(cap_amt), cash_before=float(cash)))
            return False
        notional = lots * 100 * px; leftover = cash - notional
        hold = i; ent = t; exd = t + Hd
        entries.append(dict(t=int(t), filled=True, restricted=bool(desired > cap_lots),
                            frac=float(notional / cash), cap_amt=float(cap_amt),
                            cash_before=float(cash), notional=float(notional),
                            amt_entry=float(AMTBS[t, i]), amt20_yuan=float(amt_raw[t, i] * 100.0),
                            desired_over_cap=float(desired / cap_lots) if cap_lots > 0 else np.inf))
        return True
    for t in range(s0, e0 + 1):
        if hold >= 0 and t >= exd and (traded[t, hold] and not dnS[t, hold] or t == e0):
            r = P[t, hold] / P[ent, hold] - 1
            cash = leftover + notional * (1 + r - cost)
            hold = -1
        if t < e0:
            if pend >= 0 and traded[t, pend] and not luS[t, pend]:
                i = pend; pend = -1; try_buy(i, t)
            if cands_f[t] is not None and hold < 0 and pend < 0:
                cl = [int(i) for i in cands_f[t]]
                rng = np.random.default_rng((k, t)); rng.shuffle(cl)
                att += 1; i = cl[0]
                if luS[t, i]:
                    blk += 1
                    rest = [x for x in cl[1:] if not luS[t, x]]
                    if rest: pend = rest[0]; sub += 1
                    else: nosub += 1
                else:
                    try_buy(i, t)
        v = leftover + notional * P[t, hold] / P[ent, hold] if hold >= 0 else cash
        eq[t - s0] = v / principal
    return eq, entries, dict(att=att, blk=blk, sub=sub, nosub=nosub, skip=skip)

def q(a):
    a = np.asarray(a, float)
    return float(np.median(a)), float(np.percentile(a, 10)), float(np.percentile(a, 90))

results = {}
for prin in (100000.0, 500000.0, 2000000.0):
    for basis in ("none", "entry", "amt20"):
        curves, allent, sts = [], [], []
        for k in range(30):
            eq, ent_list, st = run_cap(k, prin, basis)
            curves.append(eq); allent += ent_list; sts.append(st)
        curves = np.array(curves); fin = curves[:, -1]
        med, p10, p90 = q(fin)
        ext = np.hstack([np.ones((30, 1)), curves])
        mdd = (ext / np.maximum.accumulate(ext, 1) - 1).min(1)
        filled = [e for e in allent if e["filled"]]
        restr = [e for e in filled if e["restricted"]]
        fracs = np.array([e["frac"] for e in filled])
        segs, yrs = seg_medians(curves)
        w = weekly_from(curves)
        t0 = [stats_.ttest_1samp(w[k], 0).statistic for k in range(30)]
        results[(prin, basis)] = dict(curves=curves, med=med)
        print(f"CAP1839 principal={int(prin)} cap={basis} med={med:.4f} p10={p10:.4f} p90={p90:.4f} "
              f"min={fin.min():.4f} max={fin.max():.4f} frac_below1={(fin<1).mean():.4f} "
              f"mdd_med={np.median(mdd):.4f} mdd_worst={mdd.min():.4f} "
              f"entries_med={np.median([sum(1 for e in [x for x in allent]) for _ in [0]])/30:.1f} "
              f"filled_pooled={len(filled)} filled_per_seed={len(filled)/30:.2f} "
              f"skip_pooled={sum(s['skip'] for s in sts)} att_med={np.median([s['att'] for s in sts]):.0f} "
              f"restricted_share_filled={len(restr)/max(len(filled),1):.4f} restricted_pooled={len(restr)} "
              f"frac_mean={fracs.mean():.4f} frac_med={np.median(fracs):.4f} "
              f"frac_p10={np.percentile(fracs,10):.4f} frac_p90={np.percentile(fracs,90):.4f} "
              f"frac_mean_restricted={np.mean([e['frac'] for e in restr]) if restr else float('nan'):.4f} "
              f"wk_t_vs0_med={np.median(t0):.3f}")
        print(f"SEG1839 principal={int(prin)} cap={basis} 2021-23={segs[0]:.4f} 2024-26={segs[1]:.4f} "
              + " ".join(f"{2021+i}={y:.4f}" for i, y in enumerate(yrs)))
        if filled:
            ae = np.array([e["amt_entry"] for e in filled]); a20 = np.array([e["amt20_yuan"] for e in filled])
            print(f"AMT1839 principal={int(prin)} cap={basis} amt_entry_med={np.median(ae):.0f} "
                  f"amt_entry_p10={np.percentile(ae,10):.0f} amt_entry_p90={np.percentile(ae,90):.0f} "
                  f"amt20_med={np.median(a20):.0f} amt20_p10={np.percentile(a20,10):.0f} "
                  f"amt20_p90={np.percentile(a20,90):.0f} cap5_entry_med={0.05*np.median(ae):.0f} "
                  f"cap5_amt20_med={0.05*np.median(a20):.0f} "
                  f"cash_before_med={np.median([e['cash_before'] for e in filled]):.0f} "
                  f"cash_before_p90={np.percentile([e['cash_before'] for e in filled],90):.0f}")

# paired capped vs uncapped same principal/seed
for prin in (100000.0, 500000.0, 2000000.0):
    base = results[(prin, "none")]["curves"]
    for basis in ("entry", "amt20"):
        cur = results[(prin, basis)]["curves"]
        ld = np.log(cur[:, -1] / base[:, -1])
        w = weekly_from(cur); wb = weekly_from(base)
        td = [float((w[k]-wb[k]).mean()/((w[k]-wb[k]).std(ddof=1)/np.sqrt(len(w[k])))) if (w[k]-wb[k]).std(ddof=1)>0 else 0.0 for k in range(30)]
        print(f"PAIR1839 principal={int(prin)} cap={basis} vs_none med_ratio="
              f"{results[(prin,basis)]['med']/results[(prin,'none')]['med']:.4f} "
              f"paired_logdiff_med={np.median(ld):.4f} p10={np.percentile(ld,10):.4f} "
              f"p90={np.percentile(ld,90):.4f} share_capped_better={(ld>0).mean():.4f} "
              f"wk_t_paired_med={np.median(td):.3f}")
print("NOTE1839 partial fill at close px, residual cash earns 0, exit sale uncapped "
      "(entry cap only as tasked), 0.5% cost on filled notional at exit, no extra fees/slip; "
      "selection path independent of sizing except 0-lot skip; pseudo-OOS, true OOS unverified")

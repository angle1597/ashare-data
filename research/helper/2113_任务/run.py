"""2113 paper sample-size planning: trades/days needed for net-mean 95% CI
half-width <=0.5%, per leg. sigma from frozen 2089 engines' per-trade net
returns (0.5% cost primary; 0.25/1% sigma identical shift, shown), frequency
from 2089 schedules over 1431 trading days + 2085 paper counts. Descriptive
planning only, trials=1 (one formula, no scan), no pass claim (292)."""
import os, math, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd

print("TRIALS2113 trials=1 single formula n=(1.96*sigma/0.005)^2, no scan, no rule change")
# --- frozen engines: exec 2089 source up to schedule recording (anchors inside) ---
src = open(os.path.expanduser("~/workspace/2089_task/run.py")).read()
cut = src.index("# ----- eligible pools per entry day -----")
g = {}
exec(compile(src[:cut], "2089_head", "exec"), g)
np_ = g["np"]; P, C, O, Cf = g["P"], g["C"], g["O"], g["Cf"]
SCH62, SCHW4, SCHPAN = g["SCH62"], g["SCHW4"], g["SCHPAN"]
lot_fraction = g["lot_fraction"]; ndays = g["e0"] - g["s0"] + 1
print(f"WINDOW2113 {g['days'][g['s0']]}..{g['days'][g['e0']]} ndays={ndays} years_at_242={ndays/242:.4f}")

def stats(name, per_seed_rets, trades_per_path, note):
    """per_seed_rets: list of arrays (one path each). sigma = median per-path sd."""
    sds = np.array([np.std(r, ddof=1) for r in per_seed_rets])
    mus = np.array([np.mean(r) for r in per_seed_rets])
    pooled = np.concatenate(per_seed_rets)
    sig = float(np.median(sds)); mu = float(np.median(mus))
    freq = trades_per_path / ndays                      # trades per trading day, one path
    n_req = (1.96 * sig / 0.005) ** 2
    days_req = n_req / freq
    # lag-1 autocorr within path (median over paths with >=10 trades)
    rho = []
    for r in per_seed_rets:
        if len(r) >= 10 and np.std(r) > 0:
            rho.append(np.corrcoef(r[:-1], r[1:])[0, 1])
    rho1 = float(np.median(rho)) if rho else float("nan")
    deff = (1 + rho1) / (1 - rho1) if rho1 == rho1 and rho1 > 0 else 1.0
    print(f"LEG2113 {name} paths={len(per_seed_rets)} trades_per_path={trades_per_path} "
          f"freq_per_day={freq:.6f} freq_per_242d={freq*242:.4f} net_mu_med={mu:.6f} "
          f"sigma_med={sig:.6f} sigma_min={sds.min():.6f} sigma_max={sds.max():.6f} "
          f"pooled_mu={pooled.mean():.6f} pooled_sigma={pooled.std(ddof=1):.6f} pooled_n={len(pooled)} "
          f"rho1_med={rho1:.4f} deff_rho1={deff:.4f}")
    print(f"PLAN2113 {name} n_req_halfwidth0.5pct={n_req:.2f} ceil={math.ceil(n_req)} "
          f"trading_days_req={days_req:.2f} years242={days_req/242:.4f} "
          f"days_req_deff_adj={days_req*deff:.2f} years_deff={days_req*deff/242:.4f} "
          f"n_req_hw1pct={(1.96*sig/0.01)**2:.2f} days_hw1pct={(1.96*sig/0.01)**2/freq:.2f} "
          f"n_req_hw0.25pct={(1.96*sig/0.0025)**2:.2f} days_hw0.25pct={(1.96*sig/0.0025)**2/freq:.2f} note={note}")
    return dict(name=name, mu=mu, sig=sig, freq=freq, n=n_req, days=days_req, rho1=rho1, deff=deff)

COST = 0.005
# 62 cold single-stock: net = P[ex]/P[en]-1-cost, 98/path, sequential non-overlap
r62 = [np.array([P[x, i] / P[en, i] - 1 - COST for en, x, i, cl in tr]) for tr in SCH62]
# W4: raw net on allocated capital, and lot-fraction-scaled (1万整手) net
rw4_raw, rw4_lot, fs = [], [], []
for tr in SCHW4:
    raw, lot = [], []
    for en, x, i, cl in tr:
        r = C[x, i] / O[en, i] - 1; f = lot_fraction(O[en, i]); fs.append(f)
        raw.append(r - COST); lot.append(f * (r - COST))
    rw4_raw.append(np.array(raw)); rw4_lot.append(np.array(lot))
print(f"W4LOT2113 lot_fraction_med={np.median(fs):.4f} min={np.min(fs):.4f} max={np.max(fs):.4f}")
# PANIC: deterministic 3 slots, closed trades only for sigma (117), entries 120
pan_closed = [(en, x, i) for slot in SCHPAN for en, x, i, cl in slot if cl]
pan_all = [(en, x, i, cl) for slot in SCHPAN for en, x, i, cl in slot]
rpan = [np.array([Cf[x, i] / Cf[en, i] - 1 - COST for en, x, i in pan_closed])]
from collections import Counter
same_day = Counter(en for en, x, i, cl in pan_all)
print(f"PANIC2113 entries={len(pan_all)} closed={len(pan_closed)} entry_days={len(same_day)} "
      f"same_day_entry_counts={sorted(Counter(same_day.values()).items())} "
      f"hold_days_med={np.median([x-en for en,x,i,cl in pan_all]):.1f}")
print(f"HOLD2113 62_hold_med={np.median([x-en for tr in SCH62 for en,x,i,cl in tr]):.1f} "
      f"W4_hold_med={np.median([x-en for tr in SCHW4 for en,x,i,cl in tr]):.1f}")

res = {}
res["62"] = stats("62cold", r62, len(SCH62[0]), "sequential_single_stock_nonoverlap")
res["W4raw"] = stats("W4raw_alloc", rw4_raw, len(SCHW4[0]), "sequential_nonoverlap_band247_filled150_per_seed")
res["W4lot"] = stats("W4lot_1wan", rw4_lot, len(SCHW4[0]), "lot_fraction_scaled_portfolio_net")
res["PANIC"] = stats("PANIC_slot", rpan, len(pan_all), "3slots_overlap_same_day_clustered_freq_counts_entries")
# panic portfolio-scaled: each entry is 1/3 of capital -> net contribution (r-cost)/3
res["PANICpf"] = stats("PANIC_portfolio_third", [rpan[0] / 3], len(pan_all), "contribution_to_total_capital")

# --- 2085 paper reality check: current closed counts & CI half-width now ---
paper = pd.read_csv(os.path.expanduser("~/workspace/helper763/paper_log.csv"))
done = paper[paper["status"] == "completed_sim"]["net_ret_pct_cost0p5"].dropna().values / 100
print(f"PAPER2113 W4_paper_completed={len(done)} mu={done.mean():.6f} sigma={done.std(ddof=1):.6f} "
      f"ci_halfwidth_now={1.96*done.std(ddof=1)/math.sqrt(len(done)):.6f} "
      f"signal_days_2085=60 completed_per_day={len(done)/60:.4f} "
      f"days_at_paper_freq_for_n_W4raw={res['W4raw']['n']/(len(done)/60):.2f}")
print("PAPER2113 formal0932_closed=0 open=1 cold_closed=0 open=2 (2085) ci_halfwidth=undefined_no_closed_sample")
for nm, closed in [("62", 0), ("W4raw", len(done)), ("PANIC", 0)]:
    r = res[nm]
    print(f"REMAIN2113 {nm} closed_paper={closed} n_req={r['n']:.2f} remaining_trades={max(r['n']-closed,0):.2f} "
          f"remaining_days_at_hist_freq={max(r['n']-closed,0)/r['freq']:.2f}")
# forced pick 1/day: sigma unknown -> illustrative only, labelled unverified
for nm in ["62", "W4raw"]:
    sig = res[nm]["sig"]; n = (1.96 * sig / 0.005) ** 2
    print(f"FORCED2113 illustrative_sigma_from_{nm}={sig:.6f} n_req={n:.2f} days_at_1_per_day={n:.2f} "
          f"years242={n/242:.4f} status=sigma_forced_unverified_illustrative_only")
# distinguish-from-zero: need halfwidth < |mu| roughly
for nm, r in res.items():
    if abs(r["mu"]) > 0:
        n0 = (1.96 * r["sig"] / abs(r["mu"])) ** 2
        print(f"ZERO2113 {nm} |mu|={abs(r['mu']):.6f} n_for_hw_below_|mu|={n0:.2f} days={n0/r['freq']:.2f} years242={n0/r['freq']/242:.4f}")
# all-signal (non-sequential) frequency upper bound: track every signal, correlated
print(f"ALLSIG2113 W4_band_all={g['nb']} freq_per_day={g['nb']/ndays:.6f} "
      f"days_for_n_W4raw={res['W4raw']['n']/(g['nb']/ndays):.2f} years242={res['W4raw']['n']/(g['nb']/ndays)/242:.4f} "
      f"note=same_day_multiples_correlated_effective_n_smaller")
print(f"ALLSIG2113 PANIC_entry_days=41 entries_per_entry_day={120/41:.4f} panic_days_hist=78 "
      f"note=39_of_41_entry_days_have_3_same_day_entries_hold10_overlap_across_panic_days")
print("SUM2113 " + " ".join(f"{k}:n={v['n']:.1f},days={v['days']:.1f},yrs={v['days']/242:.2f}" for k, v in res.items())
      + " conclusion=paper_alone_needs_years_to_decades_per_leg_at_hw0.5pct_no_pass_claim")

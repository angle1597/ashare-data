#!/usr/bin/env python3
"""5744: 62 cold-pool paper-tracking daily P&L ledger (P2 basis).

Source of truth (read-only, verified 2026-12-17 via PAT get-file):
  research/helper/5611_task/paper_ledger.csv  (1201B, sha256 119bcbc0...e4c)
  research/helper/{5611,5612,5623,5738}_task/report.md
Hypothetical marks / benchmark: local ~/workspace/data-3y mainboard daily
(price-only; 2026-12-09..16 isST/amount all empty -> PIT universe unverified).
Counted paper legs = 0, so counted cumulative / drawdown are 0 / no-sample.
Hypothetical sz001234 mark is shown separately and never counted.
Cost: 0.5% total round-trip multiplier 0.995 (split unverified).
Deterministic, no network, writes nothing. Run: python3 run.py > output.txt
"""
LEDGER_SHA256 = "119bcbc0d4b71a360325c88ff08421ca109b4a303b6a7d61b0d0ca1771082e4c"
# (date, signal, code, entry_price_or_None, status, counted)
LEDGER = [
    ("2026-12-08", "2026-12-07", "sz001234", 19.96, "HOLD_未计入纸面计数", 0),
    ("2026-12-09", "", "", None, "HOLD_isST_amount缺口", 0),
    ("2026-12-10", "", "", None, "HOLD_isST_amount缺口", 0),
    ("2026-12-11", "", "", None, "HOLD_isST_amount缺口", 0),
    ("2026-12-14", "", "", None, "HOLD_isST_amount缺口", 0),
    ("2026-12-15", "", "", None, "HOLD_isST_amount缺口", 0),
    ("2026-12-16", "", "", None, "HOLD_isST_amount缺口", 0),
]
# Hypothetical only (NOT counted): sz001234 closes, entry 2026-12-08 close 19.96,
# T+1 earliest sell 2026-12-09. Local data-3y price check 2026-12-17.
HYPO_CLOSES = [
    ("2026-12-09", 19.72), ("2026-12-10", 20.15), ("2026-12-11", 20.54),
    ("2026-12-14", 20.50), ("2026-12-15", 20.16), ("2026-12-16", 19.92),
]
# Mainboard equal-weight daily mean return close/prev_close-1 (price-only,
# PIT isST unverified on gap days), local data-3y scan 2026-12-17.
BENCH = [
    ("2026-12-09", 3192, -0.01098384), ("2026-12-10", 3192, 0.01427535),
    ("2026-12-11", 3191, 0.00532713), ("2026-12-14", 3191, 0.00895809),
    ("2026-12-15", 3191, -0.00508310), ("2026-12-16", 3189, -0.00951360),
]
COST = 0.005

def main():
    checks = []
    def chk(name, cond):
        checks.append((name, bool(cond)))
        assert cond, name

    counted = sum(r[5] for r in LEDGER)
    gap = [r for r in LEDGER if r[4] == "HOLD_isST_amount缺口"]
    cand = [r for r in LEDGER if r[2]]
    chk("ledger_rows_7", len(LEDGER) == 7)
    chk("counted_zero", counted == 0)
    chk("gap_rows_6_blank", len(gap) == 6 and all(r[2] == "" and r[3] is None for r in gap))
    chk("candidate_hold_not_counted", len(cand) == 1 and cand[0][2] == "sz001234"
        and cand[0][3] == 19.96 and cand[0][5] == 0)
    chk("dates_ascending_unique", [r[0] for r in LEDGER] == sorted({r[0] for r in LEDGER}))

    # Counted portfolio: no legs -> daily net 0, cumulative 0, drawdown no-sample.
    print("5744 62冷门池纸面跟踪逐日收益账 (P2, 0.5%成本, T+1)")
    print(f"ledger_source=research/helper/5611_task/paper_ledger.csv sha256={LEDGER_SHA256}")
    print(f"ledger_rows={len(LEDGER)} counted_legs={counted} paper=HOLD_0/30")
    print("date counted_legs daily_net_pct cum_net_pct drawdown_pct status")
    cum = 0.0
    for date, _sig, _code, _px, status, c in LEDGER:
        daily = 0.0  # no counted position on any day
        cum += daily
        print(f"{date} {c} {daily:+.4f} {cum:+.4f} n/a_no_sample {status}")
    print(f"counted_cum_net_pct={cum:+.4f} counted_max_drawdown=n/a_no_sample(0_legs)")
    chk("counted_cum_zero", cum == 0.0)

    # Hypothetical mark (separate, never counted) vs price-only equal-weight bench.
    entry = cand[0][3]
    bench_cum = 1.0
    print("hypothetical_only_NOT_counted sz001234 entry=2026-12-08@19.96 T+1_earliest_sell=2026-12-09")
    print("date close gross_pct net_if_sold_0.5pct bench_daily_pct bench_cum_pct excess_net_minus_bench_pp")
    hypo_rows = []
    for (date, close), (bdate, n, bret) in zip(HYPO_CLOSES, BENCH):
        assert date == bdate
        gross = close / entry - 1
        net = close / entry * (1 - COST) - 1
        bench_cum *= 1 + bret
        hypo_rows.append((date, gross, net, bench_cum - 1))
        print(f"{date} {close:.2f} {gross*100:+.4f} {net*100:+.4f} {bret*100:+.4f} "
              f"{(bench_cum-1)*100:+.4f} {(net-(bench_cum-1))*100:+.4f} bench_n={n}")
    # Hypothetical drawdown on net-if-sold curve (incl. entry point 0 gross / -cost basis excluded)
    peak, mdd = -1e9, 0.0
    for _d, _g, net, _b in hypo_rows:
        peak = max(peak, net)
        mdd = min(mdd, net - peak)
    print(f"hypo_final_gross_pct={hypo_rows[-1][1]*100:+.4f} hypo_final_net_pct={hypo_rows[-1][2]*100:+.4f} "
          f"hypo_net_curve_max_dd_pp={mdd*100:+.4f} bench_cum_pct={hypo_rows[-1][3]*100:+.4f}")
    chk("hypo_final_gross_-0.20pct", abs(hypo_rows[-1][1] - (19.92/19.96 - 1)) < 1e-12)
    chk("hypo_not_counted", counted == 0)
    chk("bench_days_6", len(BENCH) == 6)

    for name, ok in checks:
        print(f"CHECK {name} {'PASS' if ok else 'FAIL'}")
    print(f"checks={len(checks)} passed={sum(ok for _, ok in checks)}/{len(checks)}")
    print("unverified=PIT_isST_amount_2026-12-09..16,bench_universe_PIT,cost_split,slippage,exit_day_beyond_2026-12-16")
    print("formal_pass=0 paper_62=HOLD_0/30 counted_cum=0 drawdown=no_sample")

if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""HELPER_TODO 4888: 632 slippage warning-line preregistration drill.

Spec only + synthetic drill. No real booking; paper ledger stays 0/30.
Calibers anchored to 4883 (critical slippage) and 4819 (one-sided definition,
strict >0.15% kill mark). Warning line does NOT change the 0.15% kill gate
and is NOT retroactive.
"""
import statistics

# --- Anchors from 4883 report (verified via PAT get-file) ---
T0 = 1.5274          # 632 terminal median at 0.5% cost (4883)
N_RT = 26            # 632 basket round trips, approx. (4883: 约26往返)
CRIT_BUY_ONLY = 0.070   # %/round-trip, buy-only caliber -> terminal 1.5
CRIT_BILATERAL = 0.035  # %/leg, bilateral equal caliber -> terminal 1.5
KILL = 0.15             # % one-sided, strict > triggers (4819); unchanged here

# --- Frozen warning spec (this item) ---
WARN_BILATERAL = 0.035  # median of ALL legs (buy+sell pooled), strict >
WARN_BUY_ONLY = 0.070   # median of BUY legs only, strict >

# Sample-size suggestion (warning judgement only; kill threshold unchanged,
# 4819/4871 did not state one -- 未核实):
#   provisional: n_all>=10 and n_buy>=3 and n_sell>=3 (bilateral gauge),
#                n_buy>=5 (buy-only gauge)
#   formal:      n_all>=30 and n_buy>=10 and n_sell>=10 (bilateral),
#                n_buy>=10 (buy-only)
#   below provisional: record only, status=INSUFFICIENT, no warning judgement.

def terminal_buy_only(s_pct):
    return T0 / (1 + s_pct / 100) ** N_RT

def terminal_bilateral(s_pct):
    s = s_pct / 100
    return T0 * ((1 - s) / (1 + s)) ** N_RT

def judge(buy, sell):
    """buy/sell: lists of one-sided slippage in % (adverse positive, 4819 def)."""
    all_legs = buy + sell
    med_all = statistics.median(all_legs)
    med_buy = statistics.median(buy)
    # sample-size tiers
    prov_bi = len(all_legs) >= 10 and len(buy) >= 3 and len(sell) >= 3
    formal_bi = len(all_legs) >= 30 and len(buy) >= 10 and len(sell) >= 10
    prov_buy = len(buy) >= 5
    formal_buy = len(buy) >= 10
    warn_bi = prov_bi and med_all > WARN_BILATERAL
    warn_buy = prov_buy and med_buy > WARN_BUY_ONLY
    warn = warn_bi or warn_buy
    # Candidate-level kill judgement gated by provisional sample tier in this
    # drill (kill sample threshold itself 未核实 in 4819/4871; gate value
    # 0.15% unchanged). 4819 leg-level >0.15% marks are still recorded per leg.
    kill = prov_bi and med_all > KILL
    if kill:
        status = "KILL"
    elif warn:
        status = "WARNING_FORMAL" if (formal_bi or formal_buy) else "WARNING_PROVISIONAL"
    elif not (prov_bi or prov_buy):
        status = "INSUFFICIENT"
    else:
        status = "OK"
    return dict(n_all=len(all_legs), n_buy=len(buy), n_sell=len(sell),
                med_all=med_all, med_buy=med_buy, med_sell=statistics.median(sell),
                warn_bilateral=warn_bi, warn_buy_only=warn_buy,
                kill=kill, status=status)

def spread(center, step, n=15):
    """Deterministic symmetric list with exact median=center."""
    assert n % 2 == 1
    return [center + (i - n // 2) * step for i in range(n)]

# --- Synthetic drill: 3 ledgers, 15 buy + 15 sell legs each (formal tier) ---
cases = {
    # A: below both warning lines
    "caseA_ok":      (spread(0.020, 0.001), spread(0.010, 0.001)),
    # B: buy median 0.080% > 0.070% and pooled median > 0.035%, far below kill
    "caseB_warning": (spread(0.080, 0.004), spread(0.020, 0.002)),
    # C: pooled median > 0.15% -> kill (warning superseded)
    "caseC_kill":    (spread(0.200, 0.004), spread(0.180, 0.004)),
}

print("HELPER_TODO 4888 synthetic drill (no real booking, paper 0/30)")
print(f"anchors_4883: T0={T0} N_RT~{N_RT} crit_buy_only={CRIT_BUY_ONLY:.3f}% "
      f"crit_bilateral={CRIT_BILATERAL:.3f}%/leg kill={KILL:.2f}% (strict >)")
print(f"terminal_at_warn_buy_only_0.070%: {terminal_buy_only(0.070):.4f}")
print(f"terminal_at_warn_bilateral_0.035%: {terminal_bilateral(0.035):.4f}")
print(f"terminal_at_kill_buy_only_0.150%: {terminal_buy_only(0.150):.4f} "
      f"(4883 reported 1.4690)")
print(f"terminal_at_0.100%_buy_only: {terminal_buy_only(0.100):.4f} "
      f"(4883 reported 1.4882)")

results = {}
for name, (buy, sell) in cases.items():
    r = judge(buy, sell)
    results[name] = r
    print(f"{name}: n_all={r['n_all']} n_buy={r['n_buy']} n_sell={r['n_sell']} "
          f"med_all={r['med_all']:.4f}% med_buy={r['med_buy']:.4f}% "
          f"med_sell={r['med_sell']:.4f}% warn_bilateral={int(r['warn_bilateral'])} "
          f"warn_buy_only={int(r['warn_buy_only'])} kill={int(r['kill'])} "
          f"status={r['status']} "
          f"terminal_at_med_buy={terminal_buy_only(r['med_buy']):.4f}")

# Boundary checks: strict >, equality does not trigger (4819 convention)
b1 = judge(spread(0.070, 0.0), spread(0.000, 0.0))   # buy med =0.070, pooled=0.035
b2 = judge(spread(0.150, 0.0), spread(0.150, 0.0))   # pooled med =0.150
print(f"boundary_eq_warn: med_all={b1['med_all']:.4f}% med_buy={b1['med_buy']:.4f}% "
      f"status={b1['status']}")
print(f"boundary_eq_kill: med_all={b2['med_all']:.4f}% kill={int(b2['kill'])} "
      f"status={b2['status']}")
# Insufficient sample: record only
b3 = judge([0.50, 0.50], [0.50])
print(f"insufficient_sample: n_all={b3['n_all']} med_all={b3['med_all']:.4f}% "
      f"status={b3['status']}")

# Assertions
assert abs(terminal_buy_only(0.070) - 1.5) < 0.001
assert abs(terminal_bilateral(0.035) - 1.5) < 0.001
assert abs(terminal_buy_only(0.150) - 1.4690) < 0.001  # matches 4883
assert abs(terminal_buy_only(0.100) - 1.4882) < 0.001  # matches 4883
assert results["caseA_ok"]["status"] == "OK"
assert results["caseB_warning"]["status"] == "WARNING_FORMAL"
assert results["caseB_warning"]["kill"] is False
assert results["caseC_kill"]["status"] == "KILL"
assert b1["status"] == "OK"            # equality: no warning
assert b2["kill"] is False             # equality: no kill (4819)
assert b3["status"] == "INSUFFICIENT"  # too few legs: no judgement
print("real_ledger_after_drill=0/30 formal_pass=0")
print("ALL_ASSERTIONS=PASS")

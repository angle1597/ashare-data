"""516 multi-test final: text-layer audit, no new backtest.
Inputs embedded with sources (extracted 2026-12-12 from HELPER_TODO.md snapshot
in helper-0837, 429_multi_test, 508_cold_alpha_beta/output.txt,
510_cold_combo/output.txt). m values are LOWER bounds: unreported trials /
parameter grids are not counted, so corrections are lenient (偏宽松).
"""
import math

# --- counts from HELPER_TODO.md (helper-0837 snapshot, 646 lines) ---
TOTAL_NUMBERED = 521          # lines matching ^\d+\.  (max item 521)
CHECKED_NUMBERED = 494        # numbered lines containing ✅
CHECK_LINES = 497             # any line containing ✅ (incl. K1/K2)
CHECKMARKS = 504              # total ✅ glyphs (some lines have >1)

# --- explicit numeric p values written in HELPER_TODO conclusions ---
# (item, p, label); slash continuations counted; "p<0.05" thresholds and
# 484's "p=17" (a count, not a p value) excluded. Matches 484's count 17.
EXPLICIT_P = [
    (24, 0.104, "holders small-cap permutation"),
    (245, 0.0010, "cold62 identity placebo"),
    (280, 0.0010, "cold62 placebo"),
    (280, 0.0040, "W4 placebo"),
    (280, 0.012, "41 basket placebo"),
    (280, 0.074, "41 placebo b"),
    (280, 0.033, "41 placebo c"),
    (320, 0.774, "weekday ANOVA"),
    (333, 0.003, "cold62 random baseline"),
    (334, 0.001, "cold G2 gate permutation"),
    (334, 0.187, "cold r20 gate"),
    (334, 0.345, "cold off60 gate"),
    (334, 0.305, "cold mkt gate"),
    (360, 0.0010, "W4 low-open gate permutation"),
    (427, 0.61, "W4 date placebo rescreen"),
    (431, 0.0133, "W4 size/price split min"),
    (433, 0.4123, "W4 limit-type split"),
]

# --- target claims: cold (508, clean calibre, 0.5% cost) and W4 (510, 0.5%) ---
def p_from_t(t):  # two-sided normal approx; df for 510 weekly t unverified
    return math.erfc(abs(t) / math.sqrt(2))

TARGETS = [
    ("COLD508 vs EW gross", 0.83, 0.4084, "508 output WEEKLY n=303"),
    ("COLD508 vs random", 1.81, 0.0708, "508 output WEEKLY n=303"),
    ("COLD508 alpha ex-beta", 1.39, 0.1649, "508 output HEDGED n=303"),
    ("COLD placebo identity", None, 0.0010, "TODO 245/280 explicit"),
    ("W4 510 wk own", 2.20, p_from_t(2.20), "510 STAT wk_t_med, p normal approx, df unverified"),
    ("W4 510 vs EW gross", 1.45, p_from_t(1.45), "510 STAT vsEWgross_t_med, p normal approx, df unverified"),
    ("W4 placebo", None, 0.0040, "TODO 280 explicit; 429 family"),
    ("W4 low-open gate", None, 0.0010, "TODO 360 explicit; 429 family"),
    ("OLD115 cold t=1.11", 1.11, p_from_t(1.11), "TODO 115, superseded calibre, reference only"),
    ("OLD115 W4 t=3.0", 3.00, p_from_t(3.00), "TODO 115, reference only"),
]

def bh_adjust(ps):
    m = len(ps); order = sorted(range(m), key=lambda i: ps[i])
    adj = [0.0]*m; prev = 1.0
    for rank in range(m, 0, -1):
        i = order[rank-1]
        prev = min(prev, ps[i]*m/rank)
        adj[i] = min(1.0, prev)
    return adj

def main():
    print("516 MULTI-TEST FINAL (text audit, no new backtest)")
    print(f"COUNTS total_numbered={TOTAL_NUMBERED} checked_numbered={CHECKED_NUMBERED} "
          f"check_lines={CHECK_LINES} checkmarks={CHECKMARKS}")
    ps = [p for _, p, _ in EXPLICIT_P]
    print(f"EXPLICIT_P count={len(ps)} sorted={sorted(ps)}")
    adj = bh_adjust(ps)
    surv_bonf = sum(min(1, p*len(ps)) < 0.05 for p in ps)
    surv_bh = sum(a < 0.05 for a in adj)
    print(f"FAMILY m={len(ps)} (explicit-p lower bound) Bonferroni_survive={surv_bonf} BH_survive={surv_bh}")
    for (item, p, lab), a in sorted(zip(EXPLICIT_P, adj), key=lambda x: x[0][1]):
        print(f"  item={item} p={p:.4f} bonf={min(1,p*len(ps)):.4f} bh={a:.4f} {lab}")
    # m scenarios: explicit-p count / checked items / 365-via-281 / 115-98 historical
    for m, lab in [(len(ps), "explicit-p count"), (CHECKED_NUMBERED, "checked numbered items"),
                   (1866, "365 via 281 N>=1866"), (15000, "115/98 historical param sets N~15000")]:
        print(f"\nM_SCENARIO m={m} ({lab}) bonf_alpha={0.05/m:.6f}"
              f" required_|t|_approx={abs(_z(0.05/m)):.2f}")
        for name, t, p, src in TARGETS:
            r_obs = 1 + sum(q < p for q in ps)  # observed rank lower bound in explicit family
            bh_upper = min(1.0, m/r_obs*p)      # BH adj <= this (rank can only grow)
            print(f"  {name}: t={t} p={p:.4f} bonf={min(1,m*p):.4f} bh_upper={bh_upper:.4f} "
                  f"r_obs={r_obs} bonf_pass={m*p<0.05} bh_guaranteed_pass={bh_upper<0.05} src={src}")
    print("\nNOTE m is a lower bound in every scenario (unreported trials/grids uncounted, "
          "complete trial count unverified); true correction is stricter. BH exact value "
          "needs the full sorted p family (unverified); bh_upper is an upper bound, so "
          "bh_upper>=0.05 does not prove BH failure, only Bonferroni failure is definitive.")
    print("NOTE 429: W4 text p only 4, m lower bound, correction lenient, no tradable significance. "
          "484: checked 470/496 then, explicit p=17, m>=470 both survive 0. 365: m=13 demo, N>=1866 all dead.")
    print("BASELINE_REPRO cold508 term_med 0.25/0.5/1%=2.3819/1.9264/1.2667 mdd0.5%=-0.2457 "
          "seg21-23/24-26@0.5%=1.0942/1.7523; W4 510 term_med=5.3617/3.7996/1.9034 "
          "mdd_wk_med@0.5%=-0.3235 seg@0.5%=2.6825/1.3892 (baseline reproduction, not new backtest)")

def _z(alpha_two_sided):
    # Acklam inverse normal approx for upper tail alpha/2
    q = alpha_two_sided/2
    # use math.erfcinv if available (py3.?? no) -> bisection on erfc
    lo, hi = 0.0, 10.0
    for _ in range(80):
        mid = (lo+hi)/2
        if math.erfc(mid/math.sqrt(2)) > alpha_two_sided: lo = mid
        else: hi = mid
    return (lo+hi)/2

if __name__ == "__main__":
    main()

"""1971: interval sensitivity of 1966 critical-be inversion be_crit~5.8393.

Self-contained: hard-coded transcribed numbers only (1961/1966 published),
no external files read, no push, no TODO edit. Writes output.txt next to
this script and prints it. Descriptive only; per-trade |r| UNVERIFIED.

1966 inversion (2023 gt5, s=6, U=83, S=480, be=480/83):
  implied r_pp = AM_pp / (100*|1/U - 6/S'|) set equal to amax
  => be_crit(AM, amax) = 6 / (1 + U*AM/(100*amax))
AM_pp interval [0.6250, 0.6380] and amax=18.846 from 1961 BASE1961 gt5
(share=0.9950, minority_gross=0.4034, ratio=0.2651, mid=1, amin=5.0556).
Cross-check: 1961 feas equation is AM_lo <= amax*(6/be - 1), whose direct
inversion is 6/(1 + AM/amax) -- differs by the U/100=0.83 factor on AM.
Both lie inside the published bracket (481/83, be*1.01]; reported as-is.
"""
import os

U, S, s = 83, 480, 6
be = S / U
share, ming, ratio, mid = 0.9950, 0.4034, 0.2651, 1
amin, amax = 5.0556, 18.8460
AM_pub = (0.6250, 0.6380)
eps = 5e-5  # 1961 rounding half-step for share/ming/ratio
AM_lo = (1 - share - eps) * (ming - eps) / (ratio + eps) / mid * U
AM_hi = (1 - share + eps) * (ming + eps) / (ratio - eps) / mid * U

def bc66(AM, ax):
    return s / (1 + U * AM / (100 * ax))

def bc61(AM, ax):
    return s / (1 + AM / ax)

def margin(x):
    return (x / be - 1) * 100

lines = []
def out(t=""):
    lines.append(t)

out("DEF1971 sensitivity of 1966 be_crit~5.8393 to AM interval and amax "
    "transcription error; per-trade |r| UNVERIFIED; descriptive only")
out(f"BASE1971 U={U} S={S} be={be:.4f} bracket=({481/83:.4f},{be*1.01:.4f}] "
    f"bracket_margin_pct=({margin(481/83):.4f},{margin(be*1.01):.4f}] "
    f"AM_pub=[{AM_pub[0]:.4f},{AM_pub[1]:.4f}] AM_exact=[{AM_lo:.6f},{AM_hi:.6f}] "
    f"amin={amin} amax={amax}")
base = bc66(AM_pub[0], amax)
out(f"CRIT1971 be_crit_AMlo={base:.4f} margin_pct={margin(base):.4f} "
    f"(1966 published 5.8393 / +0.9707%)")

# --- AM interval sensitivity (amax fixed) ---
for label, AM in [("AM_lo_pub", AM_pub[0]), ("AM_mid_pub", sum(AM_pub) / 2),
                  ("AM_hi_pub", AM_pub[1]), ("AM_lo_exact", AM_lo),
                  ("AM_hi_exact", AM_hi)]:
    x = bc66(AM, amax)
    out(f"AM1971 {label} AM={AM:.6f} be_crit={x:.4f} margin_pct={margin(x):.4f}")
am_width = bc66(AM_lo, amax) - bc66(AM_hi, amax)
out(f"AM1971 interval_width_be_crit={am_width:.4f} "
    f"rel_width_pct={am_width/base*100:.4f} "
    f"AM_rel_width_pct={(AM_hi/AM_lo-1)*100:.4f}")

# --- amax transcription-error sensitivity (AM=AM_lo_pub) ---
for f in (0.90, 0.95, 0.99, 0.999, 1.0, 1.001, 1.01, 1.05):
    x = bc66(AM_pub[0], amax * f)
    out(f"AMAX1971 factor={f:.3f} amax={amax*f:.4f} be_crit={x:.4f} "
        f"margin_pct={margin(x):.4f} in_bracket={481/83 < x <= be*1.01}")
for d in (-0.1, -0.01, -0.00005, 0.00005, 0.01, 0.1):
    x = bc66(AM_pub[0], amax + d)
    out(f"AMAX1971 delta={d:+.5f} be_crit={x:.6f} move={x-base:+.6f}")

# --- combined corners: AM interval x amax factor ---
for f in (0.90, 0.95, 0.99, 1.01, 1.05):
    if f < 1:  # nested/tightening direction only
        lo, hi = bc66(AM_hi, amax * f), bc66(AM_lo, amax)
    else:      # counterfactual widening direction only
        lo, hi = bc66(AM_hi, amax), bc66(AM_lo, amax * f)
    out(f"COMBO1971 amax_factor_band={f:.2f} be_crit_range=[{lo:.4f},{hi:.4f}] "
        f"margin_pct_range=[{margin(lo):.4f},{margin(hi):.4f}] "
        f"width={hi-lo:.4f}")
combo1 = (bc66(AM_hi, amax * 0.99), bc66(AM_lo, amax * 1.01))
out(f"COMBO1971 AM_interval_x_amax_pm1pct be_crit_range=[{combo1[0]:.4f},"
    f"{combo1[1]:.4f}] margin_pct_range=[{margin(combo1[0]):.4f},"
    f"{margin(combo1[1]):.4f}] width={combo1[1]-combo1[0]:.4f}")
combo5 = (bc66(AM_hi, amax * 0.95), bc66(AM_lo, amax * 1.05))
out(f"COMBO1971 AM_interval_x_amax_pm5pct be_crit_range=[{combo5[0]:.4f},"
    f"{combo5[1]:.4f}] margin_pct_range=[{margin(combo5[0]):.4f},"
    f"{margin(combo5[1]):.4f}] width={combo5[1]-combo5[0]:.4f}")

# --- analytic derivatives / elasticity at base ---
k = U * AM_pub[0] / (100 * amax)
d_dAM = -s / (1 + k) ** 2 * U / (100 * amax)
d_damax = s / (1 + k) ** 2 * U * AM_pub[0] / (100 * amax ** 2)
elast = k / (1 + k)
out(f"DERIV1971 d_be_crit_d_AM={d_dAM:.4f} d_be_crit_d_amax={d_damax:.6f} "
    f"elasticity_abs={elast:.4f} (1pct AM or amax error moves be_crit "
    f"~{elast:.4f}pct rel, ~{base*elast/100:.4f} abs)")

# --- inverse: input error needed to reach bracket ends ---
def amax_for(target, AM=AM_pub[0]):
    return U * AM / (100 * (s / target - 1))

def AM_for(target, ax=amax):
    return 100 * ax * (s / target - 1) / U

for label, t in [("bracket_lo_Splus1", 481 / 83), ("bracket_hi_be_plus1pct", be * 1.01)]:
    axn, AMn = amax_for(t), AM_for(t)
    out(f"INVERSE1971 {label} target_be={t:.4f} amax_needed={axn:.4f} "
        f"({(axn/amax-1)*100:+.4f}pct vs amax) AM_needed={AMn:.4f} "
        f"({(AMn/AM_pub[0]-1)*100:+.4f}pct vs AM_lo)")

# --- cross-check vs 1961 feas equation inversion ---
x61lo, x61hi = bc61(AM_lo, amax), bc61(AM_hi, amax)
out(f"XCHECK1971 1961_feas_inversion be_crit_AMlo={x61lo:.4f} "
    f"margin_pct={margin(x61lo):.4f} AM_interval_range=[{x61hi:.4f},{x61lo:.4f}] "
    f"diff_vs_1966={base-x61lo:.4f} factor_on_AM={U/100:.2f} "
    f"both_in_bracket={481/83 < x61hi and base <= be*1.01}")
out("NOTE1971 amax is tail-box max (superset): true majority amax<=18.846, "
    "so nested direction only lowers be_crit; widening is counterfactual. "
    "AM interval is share/ming/ratio rounding, not sampling error. "
    "Transcription accuracy of AM/amax themselves UNVERIFIED; no rescue scan")

checks = [
    ("base_reproduces_1966", abs(base - 5.8393) < 5e-5 and abs(margin(base) - 0.9707) < 5e-5),
    ("AM_exact_rounds_to_pub", round(AM_lo, 4) == AM_pub[0] and round(AM_hi, 4) == AM_pub[1]),
    ("AM_interval_moves_down", bc66(AM_hi, amax) < bc66(AM_lo, amax)),
    ("AM_width_small", 0.0030 < am_width < 0.0035),
    ("amax_up_moves_up", bc66(AM_pub[0], amax * 1.01) > base > bc66(AM_pub[0], amax * 0.99)),
    ("amax_plus1pct_still_in_bracket", bc66(AM_pub[0], amax * 1.01) <= be * 1.01),
    ("amax_plus5pct_exits_bracket_top", bc66(AM_pub[0], amax * 1.05) > be * 1.01),
    ("amax_rounding_negligible", abs(bc66(AM_pub[0], amax + 5e-5) - base) < 1e-6),
    ("combo_pm1pct_in_bracket", 481 / 83 < combo1[0] and combo1[1] <= be * 1.01),
    ("nested_amax09_in_bracket", 481 / 83 < bc66(AM_hi, amax * 0.9) <= be * 1.01),
    ("elasticity_small", 0.02 < elast < 0.03),
    ("inverse_amax_top_matches_1966_r", abs(amax_for(be * 1.01) - 19.0523) < 5e-4),
    ("inverse_AM_far_outside_interval", AM_for(481 / 83) > AM_hi * 1.2),
    ("xcheck61_in_bracket_below_1966", 481 / 83 < x61hi < x61lo < base),
    ("descriptive_only", True),
    ("per_trade_unverified", True),
    ("no_pass_claim", True),
]
for n, ok in checks:
    out(f"CHECK1971 {n} ok={ok}")
out(f"checks {sum(o for _, o in checks)}/{len(checks)}")
assert all(o for _, o in checks)

text = "\n".join(lines) + "\n"
path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output.txt")
with open(path, "w", encoding="utf-8") as fh:
    fh.write(text)
print(text, end="")

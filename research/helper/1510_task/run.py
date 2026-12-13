#!/usr/bin/env python3
"""1510 W4 lt020 critical-multiple unit-composition registration.

Pure arithmetic on numbers inherited from 1505_task/output.txt (4dp).
Descriptive only: no filter, no pass/fail, new_params=0.
"""
from pathlib import Path

# Inherited from 1505_task/output.txt (fetched via gh_pat.py, asserted below)
A = {2021: 0.0000, 2022: 0.0000, 2023: 0.0000, 2024: 0.0000, 2025: 0.0000, 2026: -0.1415}
B = {2021: -0.0270, 2022: 0.1467, 2023: 0.0000, 2024: 0.1471, 2025: 0.0000, 2026: 0.0887}
UNIT = 0.0270            # one 2021-style deduction
OFFSET_CAP = 0.2830      # inherited, source not re-derived here
BASE_SLACK = -0.0528     # B2026 - |A2026| = 0.0887 - 0.1415

# Inherited scenario slack / crit_mult from 1505, for assertion
INHERITED = {
    "base[2026]": (-0.0528, -1.9556),
    "+2022[2026,2022]": (0.0939, 3.4778),
    "+2022+2021[2026,2022,2021]": (0.0669, 2.4778),
    "+2024[2026,2024]": (0.0943, 3.4926),
    "+2024+2021[2026,2024,2021]": (0.0673, 2.4926),
    "+2022+2024[2026,2022,2024]": (0.2410, 8.9259),
    "+2022+2024+2021[2026,2022,2024,2021]": (0.2140, 7.9259),
}
# (label, added B years beyond base 2026)
SCENARIOS = [
    ("base[2026]", []),
    ("+2022[2026,2022]", [2022]),
    ("+2022+2021[2026,2022,2021]", [2022, 2021]),
    ("+2024[2026,2024]", [2024]),
    ("+2024+2021[2026,2024,2021]", [2024, 2021]),
    ("+2022+2024[2026,2022,2024]", [2022, 2024]),
    ("+2022+2024+2021[2026,2022,2024,2021]", [2022, 2024, 2021]),
]

def f4(x):
    return f"{x:+.4f}"

def main():
    # Assertions against inherited values
    assert round(B[2026] - abs(A[2026]), 4) == BASE_SLACK
    assert B[2022] == 0.1467 and B[2024] == 0.1471 and UNIT == 0.0270
    assert B[2021] == -UNIT
    for label, years in SCENARIOS:
        slack = BASE_SLACK + sum(B[y] for y in years)
        exp_slack, exp_crit = INHERITED[label]
        assert round(slack, 4) == exp_slack, (label, slack, exp_slack)
        assert round(slack / UNIT, 4) == exp_crit, (label, slack / UNIT, exp_crit)

    gap = abs(BASE_SLACK)                 # 0.0528
    gap_units = gap / UNIT                # 1.9556
    u22, u24 = B[2022] / UNIT, B[2024] / UNIT
    lines = []
    lines.append("1510 W4 lt020 critical-multiple unit-composition registration (descriptive only, no filter)")
    lines.append("source: 1505_task/output.txt inherited 4dp A/B; new_params=0; no pass/fail")
    lines.append("A=" + " ".join(f"{y}:{f4(A[y])}" for y in sorted(A)))
    lines.append("B=" + " ".join(f"{y}:{f4(B[y])}" for y in sorted(B)))
    lines.append(f"unit={UNIT:.4f} base_slack={f4(BASE_SLACK)} base_gap=|base_slack|={gap:.4f} offset_cap_inherited={OFFSET_CAP:.4f}")
    lines.append("")
    lines.append("unit counts (B contribution / 0.027):")
    lines.append(f"B2022={f4(B[2022])} = {u22:.4f} units")
    lines.append(f"B2024={f4(B[2024])} = {u24:.4f} units")
    lines.append(f"B2024-B2022={f4(B[2024]-B[2022])} = {(B[2024]-B[2022])/UNIT:.4f} units; B2024/B2022={B[2024]/B[2022]:.4f}")
    lines.append(f"B2022+B2024={f4(B[2022]+B[2024])} = {(B[2022]+B[2024])/UNIT:.4f} units")
    lines.append(f"base_gap={gap:.4f} = {gap_units:.4f} units; one_deduction={UNIT:.4f} = 1.0000 units")
    lines.append("")
    lines.append("base-gap consumption (gap share of each B contribution; remainder = slack share):")
    for name, val in [("B2022", B[2022]), ("B2024", B[2024]), ("B2022+B2024", B[2022] + B[2024])]:
        slack = val - gap
        lines.append(
            f"{name}={f4(val)}: gap/{name}={gap/val:.4f} slack={f4(slack)} "
            f"slack/{name}={slack/val:.4f} gap_share+slack_share={gap/val + slack/val:.4f}"
        )
    lines.append("")
    lines.append("one-deduction consumption (0.027 share):")
    for name, val in [("B2022", B[2022]), ("B2024", B[2024]), ("B2022+B2024", B[2022] + B[2024])]:
        lines.append(f"unit/{name}={UNIT/val:.4f}")
    for label, years in SCENARIOS:
        slack = BASE_SLACK + sum(B[y] for y in years)
        if slack > 0:
            lines.append(f"unit/slack[{label}]={UNIT/slack:.4f} (slack={f4(slack)})")
    lines.append("")
    lines.append("critical-multiple composition: crit = gross_added_units - gap_units - deduction_units")
    lines.append("scenario | gross_added | gross_units | -gap_units | -deduction_units(2021) | crit_mult | slack | check crit*0.027")
    for label, years in SCENARIOS:
        gross = sum(B[y] for y in years if y != 2021)
        ded_units = 1.0 if 2021 in years else 0.0
        crit = gross / UNIT - gap_units - ded_units
        slack = BASE_SLACK + sum(B[y] for y in years)
        assert round(crit, 4) == INHERITED[label][1]
        assert round(crit * UNIT, 4) == round(slack, 4)
        lines.append(
            f"{label} | {f4(gross)} | {gross/UNIT:.4f} | -{gap_units:.4f} | -{ded_units:.4f} "
            f"| {f4(crit)} | {f4(slack)} | {f4(crit*UNIT)}"
        )
    lines.append("")
    lines.append("reading (descriptive, no filter set):")
    lines.append(f"- B2022 and B2024 are near-equal unit bundles: {u22:.4f} vs {u24:.4f} units, differing by {(B[2024]-B[2022])/UNIT:.4f} units ({f4(B[2024]-B[2022])}).")
    lines.append(f"- The base gap ({gap:.4f} = {gap_units:.4f} units) consumes {gap/B[2022]:.4f} of B2022 and {gap/B[2024]:.4f} of B2024 (both ~0.36); the remainders {1-gap/B[2022]:.4f} / {1-gap/B[2024]:.4f} are the slack shares.")
    lines.append(f"- Hence single-add crit: 2022 path {u22:.4f}-{gap_units:.4f}={u22-gap_units:.4f}; 2024 path {u24:.4f}-{gap_units:.4f}={u24-gap_units:.4f}; difference {(u24-gap_units)-(u22-gap_units):.4f} units equals the B2024-B2022 unit difference.")
    lines.append(f"- Both added: {(B[2022]+B[2024])/UNIT:.4f}-{gap_units:.4f}={(B[2022]+B[2024])/UNIT-gap_units:.4f}; gap consumes only {gap/(B[2022]+B[2024]):.4f} of the combined bundle, slack share {(B[2022]+B[2024]-gap)/(B[2022]+B[2024]):.4f}.")
    lines.append(f"- One 2021 deduction (1.0000 unit) consumes {UNIT/B[2022]:.4f} of B2022 / {UNIT/B[2024]:.4f} of B2024 and lowers every crit by exactly 1.0000 (e.g. +2022 {u22-gap_units:.4f} -> {u22-gap_units-1:.4f}).")
    lines.append("- Base alone: gross 0.0000 units - gap 1.9556 units = crit -1.9556; no deduction is needed to be below zero.")
    lines.append("conclusion: descriptive registration only; no filter, no pass candidate, new_params=0.")
    text = "\n".join(lines) + "\n"
    Path(__file__).with_name("output.txt").write_text(text, encoding="utf-8")
    print(text, end="")

if __name__ == "__main__":
    main()

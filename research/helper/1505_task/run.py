#!/usr/bin/env python3
"""1505 W4窄带lt020饱和余量临界登记 (offline, descriptive only).

Inputs inherited verbatim (4dp) from 1500_task/output.txt, as supplied
in the task brief. No new data, no new parameters, no filter, no pass/fail.
A = yearly A contribution, B = yearly B contribution.
slack(S) = B_S - |A_S|, where B_S/A_S are sums over years in S.
2021-style deduction unit = |B[2021]| = 0.027.
"""
# Source: 1500_task/output.txt (4dp), inherited via task brief.
A = {2021: 0.0, 2022: 0.0, 2023: 0.0, 2024: 0.0, 2025: 0.0, 2026: -0.1415}
B = {2021: -0.0270, 2022: 0.1467, 2023: 0.0, 2024: 0.1471, 2025: 0.0, 2026: 0.0887}
OFFSET_CAP = 0.2830  # inherited given value; derivation not re-derived here
UNIT = abs(B[2021])  # 0.0270, one 2021-style deduction

SCENARIOS = [
    ("base[2026]", (2026,)),
    ("+2022[2026,2022]", (2026, 2022)),
    ("+2022+2021[2026,2022,2021]", (2026, 2022, 2021)),
    ("+2024[2026,2024]", (2026, 2024)),
    ("+2024+2021[2026,2024,2021]", (2026, 2024, 2021)),
    ("+2022+2024[2026,2022,2024]", (2026, 2022, 2024)),
    ("+2022+2024+2021[2026,2022,2024,2021]", (2026, 2022, 2024, 2021)),
]
# Inherited check values (B_S, slack) from the brief, 4dp.
EXPECTED = {
    "base[2026]": (0.0887, -0.0528),
    "+2022[2026,2022]": (0.2354, 0.0939),
    "+2022+2021[2026,2022,2021]": (0.2084, 0.0669),
    "+2024[2026,2024]": (0.2358, 0.0943),
    "+2024+2021[2026,2024,2021]": (0.2088, 0.0673),
    "+2022+2024[2026,2022,2024]": (0.3825, 0.2410),
    "+2022+2024+2021[2026,2022,2024,2021]": (0.3555, 0.2140),
}


def main():
    print("1505 W4 lt020 slack critical-margin registration (descriptive only, no filter)")
    print("source: 1500_task/output.txt inherited 4dp A/B; new_params=0; no pass/fail")
    print("A=" + " ".join(f"{y}:{A[y]:+.4f}" for y in sorted(A)))
    print("B=" + " ".join(f"{y}:{B[y]:+.4f}" for y in sorted(B)))
    print(f"unit_2021_deduction={UNIT:.4f} offset_cap_inherited={OFFSET_CAP:.4f} "
          f"offset_cap/unit={OFFSET_CAP / UNIT:.4f}")
    print()
    print("scenario | B_S | A_S | |A_S| | slack=B_S-|A_S| | crit_mult=slack/0.027 | "
          "slack_after_1_deduction | remaining_mult_after_1 | crit_deduction_amount=slack | "
          "slack/B2022 | slack/B2024 | slack/offset_cap")
    rows = {}
    for name, years in SCENARIOS:
        b_s = sum(B[y] for y in years)
        a_s = sum(A[y] for y in years)
        slack = b_s - abs(a_s)
        exp_b, exp_slack = EXPECTED[name]
        assert abs(round(b_s, 4) - exp_b) < 1e-9, (name, b_s, exp_b)
        assert abs(round(slack, 4) - exp_slack) < 1e-9, (name, slack, exp_slack)
        crit_mult = slack / UNIT
        after = slack - UNIT
        rows[name] = (b_s, a_s, slack, crit_mult, after)
        print(f"{name} | {b_s:+.4f} | {a_s:+.4f} | {abs(a_s):.4f} | {slack:+.4f} | "
              f"{crit_mult:+.4f} | {after:+.4f} | {after / UNIT:+.4f} | {slack:+.4f} | "
              f"{slack / B[2022]:+.4f} | {slack / B[2024]:+.4f} | {slack / OFFSET_CAP:+.4f}")
    print()
    print("composition (slack = base_slack + added B contributions; base_slack=-0.0528):")
    base_slack = rows["base[2026]"][2]
    for name, years in SCENARIOS[1:]:
        added = [y for y in years if y != 2026]
        parts = " ".join(
            f"B{y}={B[y]:+.4f} ({B[y] / UNIT:+.4f} units, "
            f"{abs(B[y]) / B[2022]:.4f}xB2022, {abs(B[y]) / B[2024]:.4f}xB2024)"
            for y in added)
        slack = rows[name][2]
        print(f"{name}: slack {slack:+.4f} = base {base_slack:+.4f} + "
              + " + ".join(f"({B[y]:+.4f})" for y in added)
              + f" ; added_total={sum(B[y] for y in added):+.4f} ; {parts}")
    print()
    print("single-year B contribution scale:")
    for y in (2022, 2024):
        print(f"B{y}={B[y]:+.4f} = {B[y] / UNIT:.4f} units of 0.027; "
              f"base deficit |{-0.0528:.4f}| consumes {abs(base_slack) / B[y]:.4f} of B{y}; "
              f"one 2021 deduction consumes {UNIT / B[y]:.4f} of B{y}")
    print(f"B2022+B2024={B[2022] + B[2024]:+.4f} = {(B[2022] + B[2024]) / UNIT:.4f} units; "
          f"(B2022+B2024)/offset_cap={(B[2022] + B[2024]) / OFFSET_CAP:.4f}")
    print()
    print("reading (descriptive, no filter set):")
    print("- base[2026] slack -0.0528 is already negative: crit_mult -1.9556, "
          "i.e. 1.9556 units short before any 2021-style deduction; "
          "after one deduction slack -0.0798, remaining_mult -2.9556.")
    print("- +2022 slack +0.0939 bears 3.4778 units; after one deduction "
          "+0.0669 remains (2.4778 units), matching the +2022+2021 row.")
    print("- +2024 slack +0.0943 bears 3.4926 units; after one deduction "
          "+0.0673 remains (2.4926 units), matching the +2024+2021 row.")
    print("- +2022+2024 slack +0.2410 bears 8.9259 units; after one deduction "
          "+0.2140 remains (7.9259 units), matching the +2022+2024+2021 row.")
    print("- crit_deduction_amount equals slack itself in every row: a further "
          "deduction larger than slack (when slack>0) would push slack below zero.")
    print("conclusion: descriptive registration only; no filter, no pass candidate, new_params=0.")


if __name__ == "__main__":
    main()

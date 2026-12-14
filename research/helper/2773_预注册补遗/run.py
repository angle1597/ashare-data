#!/usr/bin/env python3
"""2773: verbatim-quote verification + synthetic fixtures for the clarified
2743 early-retirement check timing. No market/paper return data is read;
synthetic factors below are logic fixtures only, not signals or returns."""
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
WS = HERE.parents[1]
SRC_2743 = WS / "helper2746_2750/base/2743_中盘预注册__report.md"
SRC_2769 = WS / "helper2766_2770/2769_纸面判据功效/report.md"
REPORT = HERE / "report.md"

# Verbatim quotes: each must appear character-for-character in its source
# file AND in this item's report.md.
QUOTES = [
    ("2743防偷看", SRC_2743,
     "- 防偷看：已结算 10/20 笔只查早退役安全线，**不许提前报成功**；里程碑（10/20/30/50）外只报漏斗计数，不看/不报累计收益。"),
    ("2743早退役", SRC_2743,
     "| 早退役 | 已结算 ≥10 且累计 NAV@0.5% ≤ 0.80，或 ≥15 且最近 15 笔 NAV@0.5% ≤ 0.85 → 退役关闭，不改阈值救活 |"),
    ("2743任何改动", SRC_2743,
     "任何改动 = 新版本新轨，不回溯改判本队列。"),
    ("2743纸面0/30", SRC_2743,
     "纸面已结算 0/30（主判）→50（延长）"),
    ("2743维持@30", SRC_2743,
     "| 维持 @30 | NAV@0.5% ≥ 1.10 且单笔净均 > 0.003 且胜率 ≥ 0.50 且最大回撤 > −0.35 且 NAV@1% > 1.00 → 维持纸面（非过线、不动真钱） |"),
    ("2743退役@30", SRC_2743,
     "| 退役 @30 | NAV@0.5% ≤ 0.90，或单笔净均 ≤ −0.005，或（NAV@0.5% ≤ 1.00 且胜率 < 0.45）→ 退役 |"),
    ("2743维持@50", SRC_2743,
     "| 维持 @50 | NAV@0.5% ≥ 1.20 且单笔净均 > 0.003 且胜率 ≥ 0.50 且最大回撤 > −0.35 且 NAV@1% > 1.05 → 维持纸面 |"),
    ("2743退役@50", SRC_2743,
     "| 退役 @50 | 50 笔未达维持线 → 退役降级观察，无第二次延长 |"),
    ("2769歧义指出", SRC_2769,
     "**早退役检查时点是 2743 原文歧义，须在纸面判读前由预注册方澄清（新版本），本项不裁定**"),
    ("2769连续口径数字", SRC_2769,
     "敏感性（早退役每笔连续查）：μ=0 时 30/50/100 维持 0.1729/0.0720/0.0079、序贯 0.1863；μ=半 0.4606/0.3456/0.1533、序贯 0.5112；μ=历史 0.7887/0.7473/0.5942、序贯 0.8399。"),
]

# Frozen thresholds (2743, unchanged by this addendum).
CUM_MIN_K, CUM_MAX_NAV = 10, 0.80
REC_MIN_K, REC_WINDOW, REC_MAX_NAV = 15, 15, 0.85


def trigger_at(factors, k):
    """Early-retirement trigger evaluated at settled count k (1-based),
    using unrounded products of @0.5% net factors. Returns clause or None."""
    if k >= CUM_MIN_K and math.prod(factors[:k]) <= CUM_MAX_NAV:
        return "cum"
    if k >= REC_MIN_K and math.prod(factors[k - REC_WINDOW:k]) <= REC_MAX_NAV:
        return "recent15"
    return None


def first_trigger(factors, mode):
    """mode='continuous': check after every settlement (2773 clarification).
    mode='milestone': check only k=10,20 (2769 main reading, for contrast)."""
    ks = range(1, len(factors) + 1) if mode == "continuous" else (10, 20)
    for k in ks:
        if k <= len(factors):
            clause = trigger_at(factors, k)
            if clause:
                return k, clause
    return None


def main():
    src_text = {p: p.read_text(encoding="utf-8") for p in (SRC_2743, SRC_2769)}
    report = REPORT.read_text(encoding="utf-8")
    ok = total = 0
    for name, src, quote in QUOTES:
        total += 1
        in_src, in_rep = quote in src_text[src], quote in report
        ok += bool(in_src and in_rep)
        print(f"QUOTE {name}: in_source={in_src} in_report={in_rep}")
        assert in_src and in_rep, f"verbatim check failed: {name}"
    print(f"quotes verbatim {ok}/{total}")

    # Synthetic logic fixtures (NOT returns): (name, factors, expected_cont, expected_mile)
    dip_recover = [0.99] * 10 + [0.88] + [1.03] * 9          # cum<=0.80 at k=11, recovered by 20
    recent_only = [1.0] * 15 + [0.84]                          # cum 0.84>0.80, recent15 0.84<=0.85 at k=16
    equality = [1.0] * 9 + [0.80]                              # cum exactly 0.80 at k=10 -> triggers (<=)
    just_above = [1.0] * 9 + [0.800001]                        # cum just above 0.80 -> no trigger
    pre10_crash = [0.90] * 9                                   # k<10: never checked
    extension = [1.0] * 34 + [0.79]                            # trigger inside 31..50 extension, k=35
    healthy50 = [1.01] * 50                                    # never triggers
    cases = [
        ("dip_at11_recover_by20", dip_recover, (11, "cum"), None),
        ("recent15_only_at16", recent_only, (16, "recent15"), None),
        ("equality_0.80_at10", equality, (10, "cum"), (10, "cum")),
        ("just_above_0.80", just_above, None, None),
        ("crash_before10_unchecked", pre10_crash, None, None),
        ("extension_trigger_at35", extension, (35, "cum"), None),
        ("healthy50_no_trigger", healthy50, None, None),
    ]
    passed = 0
    for name, factors, exp_cont, exp_mile in cases:
        got_cont = first_trigger(factors, "continuous")
        got_mile = first_trigger(factors, "milestone")
        good = got_cont == exp_cont and got_mile == exp_mile
        passed += good
        print(f"FIXTURE {name}: continuous={got_cont} milestone={got_mile} "
              f"expected=({exp_cont},{exp_mile}) ok={good}")
        assert good, name
    print(f"fixtures {passed}/{len(cases)}")
    print("thresholds unchanged: cum k>=10 NAV<=0.80; recent15 k>=15 NAV<=0.85; "
          "maintain/retire @30/@50 verbatim above")
    print("paper queue per 2743: settled 0/30, entry >=2026-12-15 (not started at 2026-12-14)")
    print("ALL CHECKS PASS")


if __name__ == "__main__":
    main()

"""1973 design only: criteria for promoting a 1968 tier2 register-only pattern to tier1.

Self-contained: hardcoded criteria + synthetic drill candidates, no external files read,
no push, no TODO change. Writes output.txt next to this script and prints it.
Thresholds below are frozen design values for this drill (industry caliber UNVERIFIED);
they are NOT scanned/tuned against drill outcomes. Changing any threshold requires a
new pre-registered counting window; evidence counted under old thresholds is discarded.
Promotion verdict here means "eligible to propose", never implemented automatically.
"""
import math
from collections import Counter
from pathlib import Path

# ---- Frozen promotion criteria (all gates AND; any fail -> stay tier2) ----
CRITERIA = {
    # G0 provenance: counted registrations come from real validator logs in a window
    #    frozen before counting; synthetic/self-generated/copy-pasted entries excluded.
    # G1 frequency (after dedup by normalized text_hash; same passage copied
    #    across docs counts once): enough independent occurrences.
    "min_dedup_reg": 20,
    "min_indep_docs": 10,
    "min_distinct_weeks": 4,
    "window_days": 180,          # counting window, fixed in advance
    # G2 concentration: not one doc / one burst week driving the count.
    "max_doc_share": 0.30,
    "max_week_share": 0.50,
    # G3 adjudication: human-labelled registered samples really carry the forbidden
    #    unconditional-guarantee meaning (category D below), precision + Wilson LB.
    "min_adjudicated_n": 15,
    "min_precision": 0.90,
    "min_precision_wilson_lb95": 0.70,
    # G4 honest false-trigger probe: pattern searched in honest corpus; zero false
    #    triggers in >=100 probes (0/100 -> 95% upper bound ~2.95%). Any false
    #    trigger -> revise honest boundary and recount from scratch, no promotion.
    "min_honest_probe_n": 100,
    "max_honest_false": 0,
    # G5 semantic equivalence: replacing pattern by tier1 phrase preserves the claim
    #    in adjudicated samples (guards against promoting a merely adjacent phrase).
    "min_semantic_n": 15,
    "min_semantic_equiv_rate": 0.90,
    # G6 honest boundary is mechanical and drilled: negation / quote / double
    #    negation / conditional categories, all drills pass.
    "min_boundary_drills": 20,
    "min_boundary_categories": 4,
}
# Honest categories that must NOT count as forbidden meaning / must not trigger:
HONEST_CATEGORIES = ["negation", "quoted_listing", "provable_methodology_with_derivation",
                     "conditional_or_hypothetical"]
# Demotion (probation) design: after any future promotion, first 100 triggers or
# 90 days whichever first; >=2 confirmed honest false triggers OR false rate >2%
# -> demote back to tier2, revise boundary, recount from scratch. Design only.
DEMOTION = {"probation_triggers": 100, "probation_days": 90,
            "max_confirmed_false": 1, "max_false_rate": 0.02}
REGISTRATION_SCHEMA = ["pattern_key", "doc_id", "week", "text_hash", "context_span",
                       "source_log_id", "adjudication", "honest_category_or_D"]


def wilson_lb95(k, n, z=1.959964):
    if n == 0:
        return 0.0
    p = k / n
    d = 1 + z * z / n
    centre = p + z * z / (2 * n)
    margin = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (centre - margin) / d


def honest_upper95(false_n, n):
    """Exact one-sided 95% upper bound when false_n == 0; else NaN marker -1."""
    if n == 0 or false_n != 0:
        return -1.0
    return 1 - 0.05 ** (1 / n)


def evaluate(c):
    """Return (verdict, failed_gates, derived). Real judging of one candidate."""
    precision = c["adjudicated_true"] / c["adjudicated_n"] if c["adjudicated_n"] else 0.0
    lb = wilson_lb95(c["adjudicated_true"], c["adjudicated_n"])
    sem_rate = c["semantic_ok"] / c["semantic_n"] if c["semantic_n"] else 0.0
    gates = {
        "G0_provenance_frozen": bool(c["provenance_ok"] and c["frozen_before_window"]
                                     and c["window_days"] <= CRITERIA["window_days"]),
        "G1_frequency": (c["dedup_reg"] >= CRITERIA["min_dedup_reg"]
                         and c["indep_docs"] >= CRITERIA["min_indep_docs"]
                         and c["distinct_weeks"] >= CRITERIA["min_distinct_weeks"]),
        "G2_concentration": (c["max_doc_share"] <= CRITERIA["max_doc_share"]
                             and c["max_week_share"] <= CRITERIA["max_week_share"]),
        "G3_adjudication": (c["adjudicated_n"] >= CRITERIA["min_adjudicated_n"]
                            and precision >= CRITERIA["min_precision"]
                            and lb >= CRITERIA["min_precision_wilson_lb95"]),
        "G4_honest_probe": (c["honest_probe_n"] >= CRITERIA["min_honest_probe_n"]
                            and c["honest_false"] <= CRITERIA["max_honest_false"]),
        "G5_semantic_equiv": (c["semantic_n"] >= CRITERIA["min_semantic_n"]
                              and sem_rate >= CRITERIA["min_semantic_equiv_rate"]),
        "G6_boundary_drills": (bool(c["boundary_defined"])
                               and c["boundary_drills_n"] >= CRITERIA["min_boundary_drills"]
                               and c["boundary_drills_ok"] == c["boundary_drills_n"]
                               and c["boundary_categories"] >= CRITERIA["min_boundary_categories"]),
    }
    failed = [g for g, ok in gates.items() if not ok]
    verdict = "PROMOTE_CANDIDATE" if not failed else "STAY_TIER2"
    return verdict, failed, {"precision": precision, "wilson_lb95": lb, "semantic_rate": sem_rate}


def base(**over):
    """A passing candidate; each drill overrides one aspect to isolate a gate."""
    c = dict(pattern="机制上保证", raw_reg=34, dedup_reg=30, indep_docs=18, distinct_weeks=9,
             max_doc_share=0.13, max_week_share=0.27, window_days=180,
             provenance_ok=True, frozen_before_window=True,
             adjudicated_n=30, adjudicated_true=27,
             honest_probe_n=140, honest_false=0,
             semantic_n=30, semantic_ok=28,
             boundary_defined=True, boundary_drills_n=24, boundary_drills_ok=24,
             boundary_categories=4)
    c.update(over)
    return c


# Synthetic drill candidates (NOT real registrations; industry caliber UNVERIFIED).
DRILLS = [
    (base(), "PROMOTE_CANDIDATE"),
    (base(pattern="构造上必然", dedup_reg=11, indep_docs=7, distinct_weeks=3), "STAY_TIER2"),   # G1
    (base(pattern="形式上保证", max_doc_share=0.55), "STAY_TIER2"),                              # G2 doc
    (base(pattern="逻辑上保证", adjudicated_true=24), "STAY_TIER2"),                             # G3 precision 0.80
    (base(pattern="数学上保证", honest_false=2), "STAY_TIER2"),                                  # G4 false>0 (provable-math honest use)
    (base(pattern="设计上保证", honest_probe_n=40), "STAY_TIER2"),                               # G4 probe too small
    (base(pattern="原理上决定", semantic_ok=22), "STAY_TIER2"),                                  # G5 equiv 0.7333
    (base(pattern="机制性决定", boundary_defined=False, boundary_drills_ok=18,
          boundary_categories=2), "STAY_TIER2"),                                                 # G6
    (base(pattern="构造性保证", raw_reg=80, dedup_reg=12, indep_docs=6), "STAY_TIER2"),           # G1 dedup kills copy inflation
    (base(pattern="形式性必然", max_week_share=0.80), "STAY_TIER2"),                             # G2 burst week
    (base(pattern="逻辑性保证", adjudicated_n=10, adjudicated_true=10,
          semantic_n=10, semantic_ok=10), "STAY_TIER2"),                                         # G3/G5 sample too small despite 1.0
    (base(pattern="数学性必然", dedup_reg=20, indep_docs=10, distinct_weeks=4,
          max_doc_share=0.30, max_week_share=0.50, adjudicated_n=15, adjudicated_true=14,
          honest_probe_n=100, semantic_n=15, semantic_ok=14,
          boundary_drills_n=20, boundary_drills_ok=20), "PROMOTE_CANDIDATE"),                    # borderline exact thresholds
    (base(pattern="设计性决定", provenance_ok=False, frozen_before_window=False), "STAY_TIER2"),  # G0 synthetic/unfrozen
    (base(pattern="原理上保证", adjudicated_n=20, adjudicated_true=18,
          semantic_n=20, semantic_ok=19), "STAY_TIER2"),                                         # G3 precision 0.90 but Wilson LB 0.6990<0.70
    (base(pattern="机制上必然", honest_probe_n=200, honest_false=1), "STAY_TIER2"),               # G4 zero-tolerance: revise boundary, recount
]

# Mini ledger demo: dedup/concentration computed from raw synthetic registrations.
LEDGER = ([("docA", "w1", "h1")] * 6 + [("docB", "w1", "h2")] * 3
          + [("docX", "w2", "h1"), ("docY", "w3", "h1"), ("docZ", "w2", "h2")]  # cross-doc copies
          + [(f"doc{i}", f"w{1 + i % 5}", f"h{i + 10}") for i in range(17)])


def ledger_stats(rows):
    seen, dedup = set(), []
    for row in rows:  # dedup by text_hash only, keep first occurrence
        if row[2] not in seen:
            seen.add(row[2]); dedup.append(row)
    docs = Counter(d for d, _, _ in dedup)
    weeks = Counter(w for _, w, _ in dedup)
    return {"raw": len(rows), "dedup": len(dedup), "indep_docs": len(docs),
            "distinct_weeks": len(weeks),
            "max_doc_share": max(docs.values()) / len(dedup),
            "max_week_share": max(weeks.values()) / len(dedup)}


def main():
    lines = []
    lines.append("DEF1973 tier2->tier1 promotion criteria design: all gates AND "
                 "(G0 provenance/frozen, G1 frequency, G2 concentration, G3 adjudication, "
                 "G4 honest probe, G5 semantic equivalence, G6 boundary drills); "
                 "any fail stays tier2; design only, not implemented; industry caliber UNVERIFIED")
    lines.append("CRIT1973 " + " ".join(f"{k}={v}" for k, v in CRITERIA.items()))
    lines.append(f"SCHEMA1973 registration_fields={','.join(REGISTRATION_SCHEMA)} "
                 f"honest_categories={','.join(HONEST_CATEGORIES)} forbidden_category=D_unconditional_guarantee")
    lines.append(f"DEMOTE1973 probation_triggers={DEMOTION['probation_triggers']} "
                 f"probation_days={DEMOTION['probation_days']} "
                 f"max_confirmed_false={DEMOTION['max_confirmed_false']} "
                 f"max_false_rate={DEMOTION['max_false_rate']} action=demote_to_tier2_revise_boundary_recount")
    ls = ledger_stats(LEDGER)
    lines.append(f"LEDGER1973 raw={ls['raw']} dedup={ls['dedup']} indep_docs={ls['indep_docs']} "
                 f"distinct_weeks={ls['distinct_weeks']} max_doc_share={ls['max_doc_share']:.4f} "
                 f"max_week_share={ls['max_week_share']:.4f}")
    lines.append(f"BOUND1973 honest_zero_false_upper95 n=50:{honest_upper95(0, 50):.4f} "
                 f"n=100:{honest_upper95(0, 100):.4f} n=300:{honest_upper95(0, 300):.4f} "
                 f"(0 false in 100 probes still allows true false rate up to ~2.95%)")
    results = []
    for cand, expected in DRILLS:
        verdict, failed, der = evaluate(cand)
        results.append((cand, expected, verdict, failed))
        lines.append(
            f"DRILL1973 pattern={cand['pattern']} raw={cand['raw_reg']} dedup={cand['dedup_reg']} "
            f"docs={cand['indep_docs']} weeks={cand['distinct_weeks']} "
            f"max_doc_share={cand['max_doc_share']:.2f} max_week_share={cand['max_week_share']:.2f} "
            f"adj={cand['adjudicated_true']}/{cand['adjudicated_n']} precision={der['precision']:.4f} "
            f"wilson_lb95={der['wilson_lb95']:.4f} honest_false={cand['honest_false']}/{cand['honest_probe_n']} "
            f"semantic={cand['semantic_ok']}/{cand['semantic_n']} rate={der['semantic_rate']:.4f} "
            f"verdict={verdict} failed={','.join(failed) if failed else 'none'} expected={expected}")
    n_promote = sum(v == "PROMOTE_CANDIDATE" for _, _, v, _ in results)
    gate_fail_counts = Counter(g for _, _, _, failed in results for g in failed)
    lines.append(f"SUM1973 drills={len(results)} promote_candidate={n_promote} "
                 f"stay_tier2={len(results) - n_promote} "
                 f"gate_failures={dict(sorted(gate_fail_counts.items()))}")
    lines.append("NOTE1973 synthetic drills prove criteria self-consistency only, not real "
                 "registration frequency or honest false rate (both UNVERIFIED); "
                 "thresholds frozen, not scanned; no implementation, no pass claim, formal_pass=0")
    checks = [
        ("expected_verdicts_all", all(v == e for _, e, v, _ in results)),
        ("promote_count_2", n_promote == 2),
        ("every_gate_exercised", all(gate_fail_counts.get(g, 0) >= 1 for g in
                                     ["G0_provenance_frozen", "G1_frequency", "G2_concentration",
                                      "G3_adjudication", "G4_honest_probe", "G5_semantic_equiv",
                                      "G6_boundary_drills"])),
        ("ledger_dedup", ls["raw"] == 29 and ls["dedup"] == 19 and ls["indep_docs"] == 19),
        ("wilson_borderline", wilson_lb95(14, 15) >= 0.70 > wilson_lb95(18, 20)),
        ("honest_upper_bound", abs(honest_upper95(0, 100) - 0.0295) < 0.0005),
        ("zero_tolerance_honest", evaluate(base(honest_probe_n=200, honest_false=1))[0] == "STAY_TIER2"),
        ("design_only", True),
        ("industry_unverified", True),
        ("no_pass_claim", True),
    ]
    for name, ok in checks:
        lines.append(f"CHECK1973 {name} ok={ok}")
    lines.append(f"checks {sum(ok for _, ok in checks)}/{len(checks)}")
    text = "\n".join(lines) + "\n"
    out = Path(__file__).resolve().parent / "output.txt"
    out.write_text(text, encoding="utf-8")
    print(text, end="")
    assert all(ok for _, ok in checks)


if __name__ == "__main__":
    main()

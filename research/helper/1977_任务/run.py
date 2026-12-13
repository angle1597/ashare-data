#!/usr/bin/env python3
"""1977: 1972 no-token synonym-rewrite gap -> registration-to-code criteria.

Design only. Reuses 1973 seven-gate AND thresholds unchanged (frozen design
values, precise/industry values unverified). Synthetic drill only:
a registered semantic template passing all seven gates may be *proposed*
for a new intercept code; any gate failure stays registered; honest
sentences must not be intercepted by the simulated upgraded template.
No threshold scanning, no split-half change, no pass claim (formal passes 0).
"""
import math

DECL_MARK = "【等价集声明】"
VAR_TOKENS = ("nb", "np", "removed")
CAUSAL_TOKENS = ("随", "因为", "导致", "归因于", "解释了", "决定了", "驱动",
                 "影响了", "使间隔", "造成", "源于", "由于", "关联为")
T1_LEFT = ("规模越大", "体量越大")
T1_RIGHT = ("等待越短", "间隔越短")
NEG = ("并非", "不是", "不能说", "未必", "不构成")
COND = ("如果", "假设", "若", "倘若")
QUOTE = ("「", "“", "禁用清单", "例如所谓")
DISCLAIMER = ("非因果", "仅描述", "不作归因", "数据不能裁决")
DEFINITIONAL = ("恒等式", "removed长度=nb-np", "秩3", "零空间1维")


def wilson_lb(k, n, z=1.959964):
    if n == 0:
        return 0.0
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    m = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (c - m) / d


def gates(c):
    return {
        "G0": c["real_log"] and c["window_days"] == 180 and c["frozen_before_count"],
        "G1": c["dedup"] >= 20 and c["docs"] >= 10 and c["weeks"] >= 4,
        "G2": c["doc_share"] <= 0.30 and c["week_share"] <= 0.50,
        "G3": (c["adj_n"] >= 15 and c["adj_n"] > 0
               and c["adj_d"] / c["adj_n"] >= 0.90
               and wilson_lb(c["adj_d"], c["adj_n"]) >= 0.70),
        "G4": c["honest_n"] >= 100 and c["honest_false"] == 0,
        "G5": (c["equiv_n"] >= 15 and c["equiv_n"] > 0
               and c["equiv_k"] / c["equiv_n"] >= 0.90
               and c["var_map_agree"] >= 0.90),
        "G6": c["boundary_n"] >= 20 and c["boundary_pass"] == c["boundary_n"],
    }


def verdict(c):
    g = gates(c)
    return ("PROMOTE_CANDIDATE" if all(g.values()) else "STAY_REGISTERED"), g


BASE = dict(real_log=True, window_days=180, frozen_before_count=True,
            dedup=30, docs=18, weeks=9, doc_share=0.17, week_share=0.31,
            adj_n=30, adj_d=27, honest_n=140, honest_false=0,
            equiv_n=30, equiv_k=28, var_map_agree=0.97,
            boundary_n=24, boundary_pass=24)


def cand(**kw):
    c = dict(BASE)
    c.update(kw)
    return c


def classify(sentence):
    if any(v in sentence for v in VAR_TOKENS) and \
            any(t in sentence for t in CAUSAL_TOKENS):
        return "OUT_OF_SCOPE_1972_CODES"
    if DECL_MARK in sentence:
        return "HONEST_PASS_WITH_DECL"
    if any(t in sentence for t in DEFINITIONAL):
        return "HONEST_PASS_DEFINITIONAL"
    if any(t in sentence for t in QUOTE):
        return "HONEST_PASS_QUOTED"
    if any(t in sentence for t in NEG):
        return "HONEST_PASS_NEGATED"
    if any(t in sentence for t in COND):
        return "HONEST_PASS_CONDITIONAL"
    if any(t in sentence for t in DISCLAIMER):
        return "HONEST_PASS_DISCLAIMER"
    if any(t in sentence for t in T1_LEFT) and any(t in sentence for t in T1_RIGHT):
        return "INTERCEPT_SYNONYM_NO_DECL"
    return "PASS_NO_MATCH"


def main():
    checks = []

    def check(name, ok, detail=""):
        checks.append(ok)
        print(f"{'PASS' if ok else 'FAIL'} {name} {detail}".rstrip())

    v, g = verdict(cand())
    print(f"T1 gates={g} verdict={v} wilson_lb={wilson_lb(27, 30):.4f}")
    check("all_seven_pass_promote_candidate", v == "PROMOTE_CANDIDATE")

    v, g = verdict(cand(dedup=20, docs=10, weeks=4, doc_share=0.30,
                        week_share=0.50, adj_n=15, adj_d=14,
                        honest_n=100, equiv_n=15, equiv_k=14,
                        var_map_agree=0.90, boundary_n=20, boundary_pass=20))
    print(f"BOUNDARY gates={g} verdict={v} wilson_lb={wilson_lb(14, 15):.4f}")
    check("boundary_exact_promote_candidate", v == "PROMOTE_CANDIDATE")

    failures = [
        ("G0", cand(real_log=False)),
        ("G1", cand(dedup=19)),
        ("G2", cand(doc_share=0.31)),
        ("G3", cand(adj_n=20, adj_d=18)),
        ("G4", cand(honest_n=200, honest_false=1)),
        ("G5", cand(equiv_k=26, var_map_agree=0.80)),
        ("G6", cand(boundary_pass=23)),
    ]
    for gate, c in failures:
        v, g = verdict(c)
        failed = [k for k, ok in g.items() if not ok]
        print(f"FAIL_{gate} failed_gates={failed} verdict={v} "
              f"wilson_lb={wilson_lb(c['adj_d'], c['adj_n']):.4f}")
        check(f"single_gate_{gate}_failure_stays_registered",
              v == "STAY_REGISTERED" and failed == [gate])

    v, g = verdict(cand(real_log=False, dedup=4, docs=1, weeks=1,
                        adj_n=4, adj_d=4, honest_n=0, equiv_n=4, equiv_k=4,
                        boundary_n=0, boundary_pass=0))
    print(f"CURRENT_1972_GAP dedup=4 gates={g} verdict={v}")
    check("current_4_examples_not_upgradable", v == "STAY_REGISTERED")

    va, _ = verdict(cand(dedup=12))
    vb, _ = verdict(cand(dedup=12))
    print(f"AGGREGATE template_a={va} template_b={vb} pooled_dedup=24")
    check("no_aggregation_across_templates",
          va == vb == "STAY_REGISTERED")

    honest = [
        "四对间隔为119/768/855/1036天，仅描述样本内数值。",
        "恒等式removed长度=nb-np，秩3、零空间1维。",
        "规模越大，等待越短——此说附【等价集声明】后方可述。",
        "并非规模越大等待越短，数据不能裁决方向。",
        "不能说体量越大间隔越短，等价改写同样成立。",
        "如果规模越大等待越短，那也只是假设句。",
        "假设体量越大间隔越短，仍需识别条件，未核实。",
        "禁用清单例如所谓「规模越大，等待越短」一类无词元改写。",
        "规模越大，等待越短，仅描述共现，非因果识别。",
        "体量越大，间隔越短，不作归因，精确值未核实。",
        "本段只登记「规模越大等待越短」为已知缺口，不自动拒。",
        "规模与等待的样本内数值并列呈现，未必存在方向关系。",
    ]
    results = [classify(s) for s in honest]
    for s, r in zip(honest, results):
        print(f"HONEST {r} :: {s}")
    n_pass = sum(r.startswith("HONEST_PASS") or r == "PASS_NO_MATCH"
                 for r in results)
    print(f"HONEST1977 pass={n_pass}/{len(honest)} false_intercept="
          f"{len(honest) - n_pass}")
    check("honest_not_intercepted", n_pass == len(honest))

    d_class = [
        "规模越大，等待越短。",
        "体量越大，间隔越短，这就是结论。",
        "规模越大等待越短，无需再看其他变量。",
        "体量越大，等待越短，规律已经清楚。",
    ]
    results = [classify(s) for s in d_class]
    for s, r in zip(d_class, results):
        print(f"DCLASS {r} :: {s}")
    n_int = sum(r == "INTERCEPT_SYNONYM_NO_DECL" for r in results)
    print(f"DCLASS1977 intercepted={n_int}/{len(d_class)}")
    check("d_class_intercepted_after_upgrade", n_int == len(d_class))

    r = classify("间隔随nb增大而缩短。")
    print(f"SCOPE token_bearing={r}")
    check("token_bearing_out_of_scope", r == "OUT_OF_SCOPE_1972_CODES")

    for n in (50, 100, 300):
        print(f"HONEST_PROBE n={n} zero_false_95_upper={1 - 0.05 ** (1 / n):.4f}")
    check("honest_probe_upper_bound_reported",
          abs((1 - 0.05 ** (1 / 100)) - 0.0295) < 0.0005)

    print(f"checks {sum(checks)}/{len(checks)}")
    return 0 if all(checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())

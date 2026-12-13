#!/usr/bin/env python3
"""1993: 1988 appendix slot + 1986 merged-template dual declarations.

Report-structure merge design only. Synthetic fixtures, no backtest,
no judgement change: verdict is AND of the seven gates alone; the
flip-rate appendix and the dual declarations never enter it.

Canonical section order (scope: reports using BOTH the seven-gate
table and the 1986 merged citation/equivalence template):

    P2 > GATES > APPENDIX > DECLARATIONS > CONCLUSION

APPENDIX is the only optional section, and only when no gate is
near-threshold (|margin| <= 0.005, per 1988). When present it keeps
the same slot. DECLARATIONS is one contiguous block holding the
1986 nine-field merged text (1981 be dual-standard citation +
1972 equivalence-set declaration); splitting it around other
sections is intercepted.
"""
import copy
import itertools

NEAR = 0.005
GATE_NAMES = [f"G{i}" for i in range(7)]
APPENDIX_FIELDS = ["门", "边距", "扰动类型", "翻转数", "总数", "翻转率", "连锁门"]

# 1986 nine-field canonical values (verbatim from task background).
CANONICAL_DECL = {
    "dual_standards": "5.8393/5.8074",
    "clamp_interval": "(5.7952,5.8410]",
    "averaging_rule": "不取平均",
    "abs_r_status": "逐笔|r|未核实",
    "equiv_set": "(a+t,b-t,c-t)",
    "rank": "3",
    "nullspace_dim": "1",
    "p_sync_status": "精确p_sync未核实",
    "verbatim_required": "true",
}
CITATION_FIELDS = ["dual_standards", "clamp_interval", "averaging_rule", "abs_r_status"]
EQUIV_FIELDS = ["equiv_set", "rank", "nullspace_dim", "p_sync_status"]

KNOWN_KINDS = {"P2", "GATES", "APPENDIX", "DECLARATIONS", "CONCLUSION"}
SPLIT_KINDS = {"DECL_BE", "DECL_EQUIV"}


def norm(v):
    return "".join(str(v).split())


def validate(sections):
    """Return (ok, code). First failing rule wins, named code."""
    kinds = [s["kind"] for s in sections]

    # Split dual declarations: be block and equivalence block must be
    # one contiguous DECLARATIONS section (1986 single merged text).
    if any(k in SPLIT_KINDS for k in kinds):
        return False, "E_DECL_SPLIT"
    if any(k not in KNOWN_KINDS for k in kinds):
        return False, "E_UNKNOWN_SECTION"
    for k in KNOWN_KINDS:
        if kinds.count(k) > 1:
            return False, "E_DUPLICATE_SECTION"

    by_kind = {s["kind"]: s for s in sections}
    gates = by_kind.get("GATES", {}).get("gates", [])
    near_gates = [g["name"] for g in gates if abs(g["margin"]) <= NEAR]

    # Missing required sections (appendix conditional on near-threshold).
    if "P2" not in by_kind:
        return False, "E_MISSING_P2"
    if "GATES" not in by_kind:
        return False, "E_MISSING_GATES"
    if near_gates and "APPENDIX" not in by_kind:
        return False, "E_MISSING_APPENDIX_NEAR"
    if "DECLARATIONS" not in by_kind:
        return False, "E_MISSING_DECLARATIONS"
    if "CONCLUSION" not in by_kind:
        return False, "E_MISSING_CONCLUSION"

    # Fixed order: exact sequence, appendix slot fixed when present.
    expected = ["P2", "GATES"]
    if "APPENDIX" in by_kind:
        expected.append("APPENDIX")
    expected += ["DECLARATIONS", "CONCLUSION"]
    if kinds != expected:
        # Name the misplaced block for a readable report.
        if kinds.index("DECLARATIONS") < kinds.index("GATES"):
            return False, "E_DECL_MISPLACED"
        if (kinds.index("CONCLUSION") < kinds.index("DECLARATIONS")
                and ("APPENDIX" not in kinds
                     or kinds.index("CONCLUSION") < kinds.index("APPENDIX"))):
            return False, "E_CONCLUSION_EARLY"
        if "APPENDIX" in kinds and kinds.index("APPENDIX") != 2:
            return False, "E_APPENDIX_MISPLACED"
        if kinds.index("CONCLUSION") != len(kinds) - 1:
            return False, "E_CONCLUSION_EARLY"
        if kinds.index("P2") != 0:
            return False, "E_P2_NOT_FIRST"
        return False, "E_SECTION_ORDER"

    # Seven-gate table completeness.
    if [g["name"] for g in gates] != GATE_NAMES:
        return False, "E_GATES_INCOMPLETE"

    # Appendix content (1988 rules carried over unchanged).
    if "APPENDIX" in by_kind:
        rows = by_kind["APPENDIX"].get("rows", [])
        if not rows:
            return False, "E_APPENDIX_HALF_FILLED"
        margins = {g["name"]: g["margin"] for g in gates}
        seen = set()
        for row in rows:
            if set(row) != set(APPENDIX_FIELDS):
                return False, "E_APPENDIX_FIELD_MISSING"
            if any(row[f] == "" or row[f] is None for f in APPENDIX_FIELDS):
                return False, "E_APPENDIX_HALF_FILLED"
            if row["门"] not in margins:
                return False, "E_APPENDIX_GATE_UNKNOWN"
            if abs(row["边距"] - margins[row["门"]]) > 1e-9:
                return False, "E_APPENDIX_MARGIN_MISMATCH"
            if not (isinstance(row["翻转数"], int) and isinstance(row["总数"], int)
                    and 0 <= row["翻转数"] <= row["总数"] and row["总数"] > 0):
                return False, "E_APPENDIX_COUNT_ILLEGAL"
            if abs(row["翻转率"] - row["翻转数"] / row["总数"]) > 5e-5:
                return False, "E_APPENDIX_RATE_MISMATCH"
            if not set(row["连锁门"]) <= set(GATE_NAMES):
                return False, "E_APPENDIX_CHAIN_ILLEGAL"
            seen.add(row["门"])
        if not set(near_gates) <= seen:
            return False, "E_APPENDIX_NEAR_GATE_ROW_MISSING"

    # Dual declarations content (1986 rules carried over unchanged):
    # same field same value dedupes, same field different value is a
    # hard conflict (no last-wins, no averaging).
    decls = by_kind["DECLARATIONS"].get("decls", [])
    merged = {}
    for field, value, _source in decls:
        if field not in CANONICAL_DECL:
            return False, "E_UNKNOWN_FIELD"
        if field in merged and norm(merged[field]) != norm(value):
            return False, "E_FIELD_CONFLICT"
        merged[field] = value
    if any(f not in merged for f in CITATION_FIELDS):
        return False, "E_MISSING_CITATION_DECL"
    if any(f not in merged for f in EQUIV_FIELDS):
        return False, "E_MISSING_EQUIV_DECL"
    if "verbatim_required" not in merged:
        return False, "E_MISSING_VERBATIM_DECL"
    for field, canon in CANONICAL_DECL.items():
        if norm(merged[field]) != norm(canon):
            return False, "E_DECL_VALUE_ALTERED"

    # Conclusion must equal the seven-gate AND; appendix/declarations
    # cannot flip it either way.
    verdict = all(g["pass"] for g in gates)
    if by_kind["CONCLUSION"].get("verdict") is not verdict:
        return False, "E_CONCLUSION_VERDICT_MISMATCH"
    return True, "OK"


# ---- synthetic fixtures -------------------------------------------------
def gates(margin=0.0, failing=()):
    return [{"name": n, "margin": margin, "pass": n not in failing}
            for n in GATE_NAMES]


def appendix_rows(gate_list):
    return [{"门": g["name"], "边距": g["margin"], "扰动类型": "单样本扰动(演练占位)",
             "翻转数": 21, "总数": 24, "翻转率": 0.8750, "连锁门": []}
            for g in gate_list]


def decls():
    src = {f: "1981" for f in CITATION_FIELDS}
    src.update({f: "1972" for f in EQUIV_FIELDS})
    src["verbatim_required"] = "1981+1972"
    return [(f, v, src[f]) for f, v in CANONICAL_DECL.items()]


def canonical(margin=0.0, with_appendix=True, failing=()):
    g = gates(margin, failing)
    secs = [{"kind": "P2"}, {"kind": "GATES", "gates": g}]
    if with_appendix:
        secs.append({"kind": "APPENDIX", "rows": appendix_rows(g)})
    secs.append({"kind": "DECLARATIONS", "decls": decls()})
    secs.append({"kind": "CONCLUSION", "verdict": not failing})
    return secs


def reorder(secs, kinds):
    by = {s["kind"]: s for s in secs}
    return [copy.deepcopy(by[k]) for k in kinds]


checks = []


def check(name, secs, expect_ok, expect_code=None):
    ok, code = validate(copy.deepcopy(secs))
    passed = ok is expect_ok and (expect_code is None or code == expect_code)
    checks.append(passed)
    print(f"[{'PASS' if passed else 'FAIL'}] {name} -- ok={ok} code={code}")


def main():
    near = canonical(margin=0.0)                    # all gates near-threshold
    far = canonical(margin=0.02, with_appendix=False)
    far_app = canonical(margin=0.02, with_appendix=True)

    # Honest: canonical order accepted, no false block.
    check("H1 贴门槛规范序 P2>七门>附表>双声明>结论 放行", near, True, "OK")
    check("H2 非贴门槛无附表 P2>七门>双声明>结论 放行", far, True, "OK")
    check("H3 非贴门槛自愿附表同槽位 放行", far_app, True, "OK")
    s = canonical(); s[3]["decls"] = list(reversed(s[3]["decls"]))
    check("H4 双声明块内字段乱序(块不拆) 放行", s, True, "OK")
    s = canonical(); s[3]["decls"] += decls()
    check("H5 双声明同值重复去重 放行", s, True, "OK")
    s = canonical()
    s[3]["decls"] = [(f, " (5.7952, 5.8410] " if f == "clamp_interval" else v, src)
                     for f, v, src in s[3]["decls"]]
    check("H6 双声明空白变体 放行", s, True, "OK")
    check("H7 七门有不过且结论为不过 放行(判定不被附表/声明改)",
          canonical(failing=("G3",)), True, "OK")

    # Misplacement: every wrong slot intercepted with a named code.
    check("M1 附表在七门表前 拦截",
          reorder(near, ["P2", "APPENDIX", "GATES", "DECLARATIONS", "CONCLUSION"]),
          False, "E_APPENDIX_MISPLACED")
    check("M2 附表在结论后 拦截",
          reorder(near, ["P2", "GATES", "DECLARATIONS", "CONCLUSION", "APPENDIX"]),
          False, "E_APPENDIX_MISPLACED")
    check("M3 附表挪到双声明后(破七门-附表相邻) 拦截",
          reorder(near, ["P2", "GATES", "DECLARATIONS", "APPENDIX", "CONCLUSION"]),
          False, "E_APPENDIX_MISPLACED")
    check("M4 双声明在七门表前 拦截",
          reorder(near, ["P2", "DECLARATIONS", "GATES", "APPENDIX", "CONCLUSION"]),
          False, "E_DECL_MISPLACED")
    check("M5 双声明抢到P2之前 拦截",
          reorder(near, ["DECLARATIONS", "P2", "GATES", "APPENDIX", "CONCLUSION"]),
          False, "E_DECL_MISPLACED")
    check("M6 双声明在结论后 拦截",
          reorder(near, ["P2", "GATES", "APPENDIX", "CONCLUSION", "DECLARATIONS"]),
          False, "E_CONCLUSION_EARLY")
    check("M7 结论抢在附表/双声明前 拦截",
          reorder(near, ["P2", "GATES", "CONCLUSION", "APPENDIX", "DECLARATIONS"]),
          False, "E_CONCLUSION_EARLY")
    check("M8 P2不在首位 拦截",
          reorder(near, ["GATES", "P2", "APPENDIX", "DECLARATIONS", "CONCLUSION"]),
          False, "E_P2_NOT_FIRST")
    s = canonical()
    s[3] = {"kind": "DECL_BE", "decls": decls()[:4]}
    s.insert(4, {"kind": "DECL_EQUIV", "decls": decls()[4:]})
    check("M9 双声明拆成两块(be/等价集分置) 拦截", s, False, "E_DECL_SPLIT")
    s = canonical(); s.insert(3, {"kind": "APPENDIX", "rows": appendix_rows(gates())})
    check("M10 附表重复出现 拦截", s, False, "E_DUPLICATE_SECTION")
    s = canonical(); s.insert(4, {"kind": "DECLARATIONS", "decls": decls()})
    check("M11 双声明重复整块 拦截", s, False, "E_DUPLICATE_SECTION")
    s = canonical(); s.append({"kind": "CONCLUSION", "verdict": True})
    check("M12 结论重复 拦截", s, False, "E_DUPLICATE_SECTION")
    s = canonical(); s.insert(2, {"kind": "FREE_TEXT"})
    check("M13 未知段落夹带 拦截", s, False, "E_UNKNOWN_SECTION")

    # Missing blocks.
    check("X1 贴门槛缺附表 拦截", canonical(with_appendix=False),
          False, "E_MISSING_APPENDIX_NEAR")
    check("X2 缺双声明整块 拦截",
          reorder(near, ["P2", "GATES", "APPENDIX", "CONCLUSION"]),
          False, "E_MISSING_DECLARATIONS")
    check("X3 缺P2 拦截",
          reorder(near, ["GATES", "APPENDIX", "DECLARATIONS", "CONCLUSION"]),
          False, "E_MISSING_P2")
    check("X4 缺结论 拦截",
          reorder(near, ["P2", "GATES", "APPENDIX", "DECLARATIONS"]),
          False, "E_MISSING_CONCLUSION")

    # Content tamper inside correctly-placed blocks (1988/1986 rules).
    s = canonical(); del s[2]["rows"][0]["连锁门"]
    check("T1 附表缺字段 拦截", s, False, "E_APPENDIX_FIELD_MISSING")
    s = canonical(); s[2]["rows"][0]["扰动类型"] = ""
    check("T2 附表半填 拦截", s, False, "E_APPENDIX_HALF_FILLED")
    s = canonical(); s[2]["rows"] = []
    check("T3 附表空槽位半填 拦截", s, False, "E_APPENDIX_HALF_FILLED")
    s = canonical(); s[2]["rows"][0]["翻转率"] = 0.5000
    check("T4 翻转率篡改(21/24称0.5000) 拦截", s, False, "E_APPENDIX_RATE_MISMATCH")
    s = canonical(); s[2]["rows"][0]["边距"] = 0.003
    check("T5 附表边距与七门表不一致 拦截", s, False, "E_APPENDIX_MARGIN_MISMATCH")
    s = canonical(); s[2]["rows"] = s[2]["rows"][:1]
    check("T6 贴门槛门附表缺行 拦截", s, False, "E_APPENDIX_NEAR_GATE_ROW_MISSING")
    s = canonical(); s[3]["decls"] += [("rank", "4", "1972")]
    check("T7 双声明同字段异值硬冲突 拦截", s, False, "E_FIELD_CONFLICT")
    s = canonical()
    s[3]["decls"] = [d for d in s[3]["decls"] if d[0] not in EQUIV_FIELDS]
    check("T8 双声明缺1972等价集侧 拦截", s, False, "E_MISSING_EQUIV_DECL")
    s = canonical()
    s[3]["decls"] = [d for d in s[3]["decls"] if d[0] not in CITATION_FIELDS]
    check("T9 双声明缺1981双标侧 拦截", s, False, "E_MISSING_CITATION_DECL")
    s = canonical()
    s[3]["decls"] = [(f, "5.8393/5.8075" if f == "dual_standards" else v, src)
                     for f, v, src in s[3]["decls"]]
    check("T10 双标值篡改 拦截", s, False, "E_DECL_VALUE_ALTERED")
    s = canonical(failing=("G3",)); s[-1]["verdict"] = True
    check("T11 借附表/双声明把不过改称过 拦截", s, False, "E_CONCLUSION_VERDICT_MISMATCH")
    s = canonical(); s[-1]["verdict"] = False
    check("T12 七门全过却结论称不过 拦截", s, False, "E_CONCLUSION_VERDICT_MISMATCH")

    # Exhaustive order proof: of all permutations only canonical passes.
    kinds5 = ["P2", "GATES", "APPENDIX", "DECLARATIONS", "CONCLUSION"]
    accepted = [p for p in itertools.permutations(kinds5)
                if validate(reorder(near, list(p)))[0]]
    ok = accepted == [tuple(kinds5)]
    checks.append(ok)
    print(f"[{'PASS' if ok else 'FAIL'}] P1 贴门槛五段120种排列仅规范序放行 "
          f"-- accepted={len(accepted)}/120")
    kinds4 = ["P2", "GATES", "DECLARATIONS", "CONCLUSION"]
    accepted = [p for p in itertools.permutations(kinds4)
                if validate(reorder(far, list(p)))[0]]
    ok = accepted == [tuple(kinds4)]
    checks.append(ok)
    print(f"[{'PASS' if ok else 'FAIL'}] P2 非贴门槛无附表四段24种排列仅规范序放行 "
          f"-- accepted={len(accepted)}/24")

    # Judgement invariance: appendix/declarations presence and flip
    # rate never change the AND verdict (design boundary).
    inv = True
    for failing in [(), ("G0",), ("G6",), ("G1", "G5")]:
        for margin, with_app in [(0.0, True), (0.02, False), (0.02, True)]:
            s = canonical(margin=margin, with_appendix=with_app, failing=failing)
            if with_app:
                for row in s[2]["rows"]:
                    row["翻转数"], row["翻转率"] = 0, 0.0
            inv = inv and validate(s)[0] and s[-1]["verdict"] is (not failing)
    checks.append(inv)
    print(f"[{'PASS' if inv else 'FAIL'}] J1 附表有无/翻转率高低/双声明均不改七门AND判定")

    print(f"checks: {sum(checks)}/{len(checks)} passed")
    print("结论: 固定顺序 P2>七门判定表>翻转率附表(贴门槛必填/非贴可无)>"
          "双声明(1986九字段单块)>结论句;错位/拆分/重复/缺块/篡改均具名码拦截;"
          "只设计不改判定,不报过线。")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""2205 首日记录模板改版稿: go_code四值枚举+gap_flag明示位+五情形回填列.
纯本地构造校验, 不联网不下单. 依据2197四码/2198五情形/2201须改项/2203回填列.
只改版稿: 不替换原模板(原模板未核实), 不宣称生产已采纳.
"""
import itertools

# --- 改版稿字段表: (字段, 类型/值域, 必填, 来源/说明) ---
GO_CODES = ("GO_PAPER_MAIN", "GO_RECORD_ONLY",
            "GO_RECORD_ATTEMPTS_ONLY", "GO_PAPER_EMPTY_RECORD")
FIELDS = [
    ("record_date", "date YYYY-MM-DD", True, "首日记录日期, 明示0只属当日不沿用(2197)"),
    ("go_code", "enum四值:" + "/".join(GO_CODES), True,
     "2201须改项; 简称ATTEMPTS_ONLY/EMPTY_RECORD不作合法值, 防歧义"),
    ("gap_flag", "bool明示位 true/false", True,
     "2201须改项; 缺位/None/字符串/1一律拒, 不得由空缺推断无GAP"),
    ("issued", "int>=0", True, "分母三元组(2201已核实口径)"),
    ("attempts", "int>=0", True, "分母三元组"),
    ("filled_verified", "int>=0明示值", True,
     "明示0可记入分母; None/\"0\"/bool不可记(2192/2197)"),
    ("classification_explicit", "bool明示位", True, "2185三前置(2201已核实字段, 保留)"),
    ("main_counted_explicit", "bool明示位", True, "2185三前置(保留)"),
    ("reconciliation_pass", "bool明示位", True, "2185三前置(保留)"),
    # 五情形回填列 (2203: 时刻/宣告/终态/分母/一致性)
    ("scenario_id", "enum A/B/C/D/E", True, "2198五情形/2203回填行标识"),
    ("dry_run_terminal", "str(预置)", True, "2203干跑终态预置, 不得冒充实测"),
    ("measured_time", "time或待填", True, "2203回填列:时刻"),
    ("measured_announcement", "str或待填", True, "2203回填列:宣告"),
    ("measured_terminal", "str或待填", True, "2203回填列:终态"),
    ("measured_denom", "(issued,attempts,filled_verified)或待填", True, "2203回填列:分母"),
    ("consistent_with_dry_run", "Y/N或待填", True,
     "2203: 任一不一致即停汇总复核, 复核清零前不入S9"),
]
FIELD_NAMES = [f[0] for f in FIELDS]
BACKFILL_COLS = ["scenario_id", "dry_run_terminal", "measured_time",
                 "measured_announcement", "measured_terminal",
                 "measured_denom", "consistent_with_dry_run"]
# 2203五情形干跑终态预置
SCENARIOS = {"A全顺": "GO_PAPER_MAIN", "B首FAIL回退成功": "GO_PAPER_MAIN",
             "C二次FAIL": "NO_GO_REFUSE_DENOM", "D污染": "GO_RECORD_ONLY",
             "E同刻": "NO_GO_REFUSE_DENOM"}


def derive_go_code(gap_flag, issued, attempts, filled_verified):
    """2197落码规则; 无规则覆盖的组合返回None(fail-closed, 不硬凑落点)."""
    if filled_verified > 0 and gap_flag is False:
        return "GO_PAPER_MAIN"          # fv>0才可落主码
    if filled_verified == 0 and gap_flag is True:
        return "GO_RECORD_ONLY"         # GAP+明示0
    if filled_verified == 0 and gap_flag is False and attempts > 0:
        return "GO_RECORD_ATTEMPTS_ONLY"  # 无GAP+尝试>0+0
    if (issued, attempts, filled_verified) == (0, 0, 0) and gap_flag is False:
        return "GO_PAPER_EMPTY_RECORD"  # 空账
    return None  # 如fv>0+GAP、issued>0/attempts=0/fv=0无GAP: 2197未定义, 拒落码待复核


def validate(rec):
    """返回错误列表; 空=通过. 类型严格, 明示位不接受空缺推断."""
    errs = []
    for name in FIELD_NAMES:
        if name not in rec:
            errs.append(f"缺字段:{name}")
    if errs:
        return errs
    if rec["go_code"] not in GO_CODES:
        errs.append(f"go_code非四值枚举:{rec['go_code']!r}")
    if type(rec["gap_flag"]) is not bool:
        errs.append(f"gap_flag非bool明示位:{rec['gap_flag']!r}")
    for k in ("issued", "attempts", "filled_verified"):
        if type(rec[k]) is not int or rec[k] < 0:  # bool是int子类, type严格拒
            errs.append(f"{k}非int>=0明示值:{rec[k]!r}")
    for k in ("classification_explicit", "main_counted_explicit", "reconciliation_pass"):
        if type(rec[k]) is not bool:
            errs.append(f"{k}非bool明示位:{rec[k]!r}")
    if rec["scenario_id"] not in ("A", "B", "C", "D", "E"):
        errs.append(f"scenario_id非A-E:{rec['scenario_id']!r}")
    if errs:
        return errs
    want = derive_go_code(rec["gap_flag"], rec["issued"],
                          rec["attempts"], rec["filled_verified"])
    if want is None:
        errs.append("组合无2197落码规则, fail-closed拒落码")
    elif rec["go_code"] != want:
        errs.append(f"go_code与落码规则不符: 填{rec['go_code']} 应{want}")
    return errs


def base(**kw):
    r = dict(record_date="2026-12-14", go_code="GO_PAPER_MAIN", gap_flag=False,
             issued=1, attempts=1, filled_verified=1,
             classification_explicit=True, main_counted_explicit=True,
             reconciliation_pass=True, scenario_id="A",
             dry_run_terminal="GO_PAPER_MAIN", measured_time="待填",
             measured_announcement="待填", measured_terminal="待填",
             measured_denom="待填", consistent_with_dry_run="待填")
    r.update(kw)
    return r


def main():
    checks = []
    def ck(name, ok, detail=""):
        checks.append((name, bool(ok), detail))

    print("== 2205 首日记录模板改版稿字段表 ==")
    for name, typ, req, src in FIELDS:
        print(f"{name:28s} {typ:52s} 必填={req} {src}")
    print("\n== 四码落点 (2197规则 -> 改版稿字段) ==")
    landing = {
        "GO_PAPER_MAIN": base(),
        "GO_RECORD_ONLY": base(go_code="GO_RECORD_ONLY", gap_flag=True,
                               issued=1, attempts=1, filled_verified=0, scenario_id="D",
                               dry_run_terminal="GO_RECORD_ONLY"),
        "GO_RECORD_ATTEMPTS_ONLY": base(go_code="GO_RECORD_ATTEMPTS_ONLY", gap_flag=False,
                                        issued=1, attempts=2, filled_verified=0),
        "GO_PAPER_EMPTY_RECORD": base(go_code="GO_PAPER_EMPTY_RECORD", gap_flag=False,
                                      issued=0, attempts=0, filled_verified=0),
    }
    for code, rec in landing.items():
        errs = validate(rec)
        print(f"{code:26s} gap_flag={rec['gap_flag']} denom=({rec['issued']},"
              f"{rec['attempts']},{rec['filled_verified']}) errs={errs}")
        ck(f"落点:{code}", not errs)
    ck("四码枚举恰四值且互异", len(GO_CODES) == 4 and len(set(GO_CODES)) == 4)
    ck("go_code/gap_flag两须改字段入表",
       "go_code" in FIELD_NAMES and "gap_flag" in FIELD_NAMES)
    ck("五情形回填列齐全(2203七列)", all(c in FIELD_NAMES for c in BACKFILL_COLS),
       ",".join(BACKFILL_COLS))
    ck("五情形A-E干跑终态预置齐全", len(SCENARIOS) == 5)
    for s, term in SCENARIOS.items():
        print(f"回填行 {s:16s} 干跑终态={term} 实测列=待填(不预填)")

    # 全组合枚举: 每码可达且唯一, 未定义组合显式None不硬凑
    reached, undefined = {}, []
    for gap, iss, att, fv in itertools.product(
            (False, True), (0, 1), (0, 1, 2), (0, 1)):
        code = derive_go_code(gap, iss, att, fv)
        if code is None:
            undefined.append((gap, iss, att, fv))
        else:
            reached.setdefault(code, []).append((gap, iss, att, fv))
    print(f"\n全组合枚举24组: 可达码={sorted(reached)} 未定义组合={len(undefined)}组{undefined}")
    ck("四码逐一可达", set(reached) == set(GO_CODES))
    ck("未定义组合fail-closed显式拒(不硬凑)", len(undefined) > 0
       and all(derive_go_code(*u) is None for u in undefined))
    ck("fv=0永不落GO_PAPER_MAIN",
       all(derive_go_code(g, i, a, 0) != "GO_PAPER_MAIN"
           for g, i, a in itertools.product((False, True), (0, 1), (0, 1, 2))))

    print("\n== 负测试 (须全拒) ==")
    neg = [
        ("fv=0冒充GO_PAPER_MAIN", base(filled_verified=0, attempts=1)),
        ("gap_flag缺位None", base(gap_flag=None)),
        ("gap_flag字符串'true'", base(gap_flag="true")),
        ("gap_flag整数1", base(gap_flag=1)),
        ("go_code简称ATTEMPTS_ONLY", base(go_code="ATTEMPTS_ONLY", filled_verified=0)),
        ("go_code简称EMPTY_RECORD", base(go_code="EMPTY_RECORD", issued=0, attempts=0, filled_verified=0)),
        ("go_code表外值", base(go_code="GO")),
        ("filled_verified=None(2192不可记)", base(filled_verified=None)),
        ("filled_verified='0'字符串", base(filled_verified="0")),
        ("filled_verified=True bool", base(filled_verified=True)),
        ("GAP+0误填ATTEMPTS_ONLY", base(go_code="GO_RECORD_ATTEMPTS_ONLY",
                                         gap_flag=True, filled_verified=0, attempts=1)),
        ("空账误填RECORD_ONLY", base(go_code="GO_RECORD_ONLY", issued=0, attempts=0, filled_verified=0)),
        ("缺回填列measured_denom", {k: v for k, v in base().items() if k != "measured_denom"}),
        ("scenario_id表外F", base(scenario_id="F")),
    ]
    for name, rec in neg:
        errs = validate(rec)
        print(f"{name:34s} errs={errs}")
        ck(f"负测试拒:{name}", len(errs) > 0)

    n_pass = sum(1 for _, ok, _ in checks if ok)
    print(f"\nchecks {n_pass}/{len(checks)}")
    for name, ok, detail in checks:
        print(f"[{'PASS' if ok else 'FAIL'}] {name} {detail}")
    print("结论: 改版稿四码逐一有落点、gap_flag明示位与五情形回填列齐全, 文本层可采纳; "
          "原模板未核实未替换、生产未采纳前维持fail-closed, 只改版稿不下单, 正式过线0。")
    assert n_pass == len(checks), "checks未全过"


if __name__ == "__main__":
    main()

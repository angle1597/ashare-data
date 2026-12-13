#!/usr/bin/env python3
"""2216 2210残余探针放行负测试: 4处校验放行逐条构造穿透用例.
对象: ../2205_任务/run.py 校验器(2210残余探针原文四处):
 1 scenario与dry_run_terminal不一致  2 measured列任意值/consistent任意串
 3 三前置全False仍过校验             4 不可能分母(0,0,1)落主码
判据: 任一穿透用例 errs=[] 即该处放行成立; 任一处成立判模板校验须加层.
只测试不改模板, 不联网不下单, 正式过线0.
"""
import importlib.util, pathlib

HERE = pathlib.Path(__file__).resolve().parent
SRC = HERE.parent / "2205_任务" / "run.py"
spec = importlib.util.spec_from_file_location("m2205", SRC)
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)

def main():
    checks = []
    def ck(name, ok, detail=""):
        checks.append((name, bool(ok), detail))
        print(f"[{'PASS' if ok else 'FAIL'}] {name} {detail}")
    print("测试对象: ../2205_任务/run.py validate() (2210残余探针4处放行)")
    print("穿透定义: 语义非法记录 errs=[] 被放行; 对照须证明校验器存活")

    # 对照组: 合法过 / 已知非法拒 (校验器存活, 穿透非全放行假象)
    ck("对照0 合法base放行", m.validate(m.base()) == [], f"errs={m.validate(m.base())}")
    for name, rec in [("fv=0冒充主码", m.base(filled_verified=0)),
                      ("gap_flag=None", m.base(gap_flag=None)),
                      ("GAP+fv>0未定义组合", m.base(gap_flag=True)),
                      ("scenario_id=F表外", m.base(scenario_id="F"))]:
        ck(f"对照拒:{name}", len(m.validate(rec)) > 0, f"errs={m.validate(rec)}")

    groups = {
     "P1 scenario与dry_run_terminal不一致": [
        ("A全顺+dry=GO_RECORD_ONLY(2210原探针)", m.base(dry_run_terminal="GO_RECORD_ONLY")),
        ("A全顺+dry=NO_GO_REFUSE_DENOM", m.base(dry_run_terminal="NO_GO_REFUSE_DENOM")),
        ("C二次FAIL+dry=GO_PAPER_MAIN+主码", m.base(scenario_id="C")),
        ("D污染+dry=GO_PAPER_MAIN+主码", m.base(scenario_id="D")),
        ("E同刻+dry=GO_PAPER_MAIN+主码", m.base(scenario_id="E")),
        ("B回退+dry=NO_GO_REFUSE_DENOM", m.base(scenario_id="B", dry_run_terminal="NO_GO_REFUSE_DENOM")),
        ("dry=任意串XYZ", m.base(dry_run_terminal="XYZ")),
        ("dry=空串", m.base(dry_run_terminal="")),
        ("dry=None", m.base(dry_run_terminal=None)),
        ("dry=整数123", m.base(dry_run_terminal=123)),
     ],
     "P2 measured列任意值/consistent任意串": [
        ("measured_terminal=乱填+consistent=X(2210原探针)",
         m.base(measured_terminal="乱填", consistent_with_dry_run="X")),
        ("consistent=N(明示不一致)仍落主码", m.base(consistent_with_dry_run="N",
         measured_terminal="NO_GO_REFUSE_DENOM")),
        ("consistent=Y但实测终态≠干跑终态", m.base(consistent_with_dry_run="Y",
         measured_terminal="GO_RECORD_ONLY")),
        ("measured_denom=(9,9,9)≠分母(1,1,1)", m.base(measured_denom="(9,9,9)",
         consistent_with_dry_run="Y")),
        ("measured_time=乱填时刻", m.base(measured_time="25:99:99")),
        ("measured五列全None", m.base(measured_time=None, measured_announcement=None,
         measured_terminal=None, measured_denom=None, consistent_with_dry_run=None)),
        ("measured列全整数", m.base(measured_time=1, measured_announcement=2,
         measured_terminal=3, measured_denom=4, consistent_with_dry_run=5)),
        ("consistent=空串", m.base(consistent_with_dry_run="")),
     ],
     "P3 三前置False仍过校验": [
        ("三前置全False+主码(2210原探针)", m.base(classification_explicit=False,
         main_counted_explicit=False, reconciliation_pass=False)),
        ("仅classification=False+主码", m.base(classification_explicit=False)),
        ("仅main_counted=False+主码", m.base(main_counted_explicit=False)),
        ("仅reconciliation=False+主码", m.base(reconciliation_pass=False)),
        ("三前置全False+空账码", m.base(classification_explicit=False,
         main_counted_explicit=False, reconciliation_pass=False,
         go_code="GO_PAPER_EMPTY_RECORD", issued=0, attempts=0, filled_verified=0)),
        ("三前置全False+ATTEMPTS_ONLY", m.base(classification_explicit=False,
         main_counted_explicit=False, reconciliation_pass=False,
         go_code="GO_RECORD_ATTEMPTS_ONLY", attempts=2, filled_verified=0)),
     ],
     "P4 不可能分母落码": [
        ("(0,0,1) issued=attempts=0却fv=1落主码(2210原探针)",
         m.base(issued=0, attempts=0, filled_verified=1)),
        ("(1,0,1) attempts=0却fv=1", m.base(issued=1, attempts=0, filled_verified=1)),
        ("(0,1,1) issued=0却attempts/fv>0", m.base(issued=0, attempts=1, filled_verified=1)),
        ("(1,1,99) fv远超issued/attempts", m.base(issued=1, attempts=1, filled_verified=99)),
        ("(2,3,3) fv>issued", m.base(issued=2, attempts=3, filled_verified=3)),
        ("(3,1,2) fv>attempts", m.base(issued=3, attempts=1, filled_verified=2)),
        ("(0,5,5) issued=0 attempts=fv=5", m.base(issued=0, attempts=5, filled_verified=5)),
     ],
    }
    penetrated = {}
    for gname, cases in groups.items():
        print(f"\n== {gname} ==")
        hits = 0
        for name, rec in cases:
            errs = m.validate(rec)
            pen = errs == []
            hits += pen
            print(f"穿透{'成立' if pen else '未成立'}: {name} errs={errs}")
            ck(f"{gname[:2]}穿透:{name}", pen, "errs=[]放行" if pen else f"被拒{errs}")
        penetrated[gname] = (hits, len(cases))
        print(f"{gname}: 穿透 {hits}/{len(cases)}")

    n = sum(1 for _, ok, _ in checks if ok)
    any_pen = any(h > 0 for h, _ in penetrated.values())
    all_pen = all(h == t for h, t in penetrated.values())
    print(f"\nchecks {n}/{len(checks)}")
    print("四处穿透汇总: " + "; ".join(f"{k} {h}/{t}" for k, (h, t) in penetrated.items()))
    verdict = ("4处放行全部穿透成立, 判模板校验须加层(只测试不改模板)" if all_pen
               else "存在穿透, 判模板校验须加层" if any_pen else "无穿透, 放行不成立")
    print(f"结论: {verdict}; 维持降级fail-closed, 生产采纳前须补齐四处校验, "
          f"只测试不下单, 正式过线0。")
    assert n == len(checks), "checks未全过: 穿透预期与实际不符, 须复核"

if __name__ == "__main__":
    main()

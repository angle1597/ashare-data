#!/usr/bin/env python3
"""2220 2216加层校验稿: 4处穿透逐条写加层校验规则稿并重演.
规则稿(只稿不改模板, 不替换2205校验器):
 R1 dry_run预置一致: dry_run_terminal须为str且恰等于情形预置
    A/B->GO_PAPER_MAIN, C/E->NO_GO_REFUSE_DENOM, D->GO_RECORD_ONLY
    (预置源: 2205 SCENARIOS A全顺/B首FAIL回退成功/C二次FAIL/D污染/E同刻).
 R2 measured类型一致: 五列须全为str; consistent∈{Y,N,待填};
    measured_terminal∈{待填}∪四码∪{NO_GO_REFUSE_DENOM};
    measured_time为待填或合法HH:MM:SS; measured_announcement为待填或非空str;
    measured_denom为待填或"(i,a,f)"且三元组恰等于(issued,attempts,fv);
    回填成套: 全待填+consistent待填, 或四实测列全填+consistent∈{Y,N};
    consistent=Y须measured_terminal==dry_run_terminal且分母三元组相等;
    consistent=N一律拒落码(停汇总复核, fail-closed).
 R3 三前置须True: classification/main_counted/reconciliation须全is True才可落任一码.
 R4 分母自洽: fv<=attempts, fv<=issued, issued=0=>attempts=fv=0,
    attempts=0=>fv=0. (不要求attempts<=issued: 2205落点attempts=2,issued=1合法.)
验收: 2216的31穿透用例在原校验器下仍全放行(errs=[], 重演保真),
      加层后全拒; 合法对照不误拒; 已知非法对照仍拒. 全拒才算稿可采纳.
纯本地, 不联网不下单, 正式过线0.
"""
import importlib.util, pathlib, re

HERE = pathlib.Path(__file__).resolve().parent
SRC = HERE.parent / "2205_任务" / "run.py"
spec = importlib.util.spec_from_file_location("m2205", SRC)
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)

DRY_PRESET = {"A": "GO_PAPER_MAIN", "B": "GO_PAPER_MAIN",
              "C": "NO_GO_REFUSE_DENOM", "D": "GO_RECORD_ONLY",
              "E": "NO_GO_REFUSE_DENOM"}
TERMINALS = set(m.GO_CODES) | {"NO_GO_REFUSE_DENOM"}
MEASURED = ("measured_time", "measured_announcement", "measured_terminal",
            "measured_denom", "consistent_with_dry_run")
PREREQ = ("classification_explicit", "main_counted_explicit", "reconciliation_pass")


def layer_errs(rec):
    """加层校验稿: 只查2216四处, 返回错误列表, 空=加层通过."""
    errs = []
    # R1 dry_run预置一致
    dry = rec.get("dry_run_terminal")
    if type(dry) is not str:
        errs.append(f"R1 dry_run_terminal非str:{dry!r}")
    elif rec.get("scenario_id") in DRY_PRESET and dry != DRY_PRESET[rec["scenario_id"]]:
        errs.append(f"R1 dry_run_terminal与情形{rec['scenario_id']}预置不符:"
                    f"填{dry} 应{DRY_PRESET[rec['scenario_id']]}")
    # R2 measured类型一致
    for k in MEASURED:
        if type(rec.get(k)) is not str:
            errs.append(f"R2 {k}非str:{rec.get(k)!r}")
    if not any(e.startswith("R2") for e in errs):
        cons = rec["consistent_with_dry_run"]
        if cons not in ("Y", "N", "待填"):
            errs.append(f"R2 consistent非Y/N/待填:{cons!r}")
        if rec["measured_terminal"] not in TERMINALS | {"待填"}:
            errs.append(f"R2 measured_terminal非终态值域:{rec['measured_terminal']!r}")
        t = rec["measured_time"]
        mt = re.fullmatch(r"(\d{2}):(\d{2}):(\d{2})", t)
        if t != "待填" and not (mt and int(mt[1]) < 24 and int(mt[2]) < 60
                                and int(mt[3]) < 60):
            errs.append(f"R2 measured_time非合法HH:MM:SS:{t!r}")
        if rec["measured_announcement"] != "待填" and not rec["measured_announcement"].strip():
            errs.append("R2 measured_announcement为空串")
        denom = (rec.get("issued"), rec.get("attempts"), rec.get("filled_verified"))
        md = re.fullmatch(r"\((\d+),(\d+),(\d+)\)", rec["measured_denom"])
        if rec["measured_denom"] != "待填":
            if not md:
                errs.append(f"R2 measured_denom非(i,a,f)格式:{rec['measured_denom']!r}")
            elif tuple(int(x) for x in md.groups()) != denom:
                errs.append(f"R2 measured_denom{rec['measured_denom']}≠分母{denom}")
        filled = [k for k in MEASURED[:4] if rec[k] != "待填"]
        if cons == "待填" and filled:
            errs.append(f"R2 回填未成套:已填{filled}但consistent待填")
        if cons in ("Y", "N") and len(filled) != 4:
            errs.append("R2 回填未成套:consistent已判但实测列未全填")
        if cons == "Y" and rec["measured_terminal"] != dry:
            errs.append(f"R2 consistent=Y但实测终态{rec['measured_terminal']}≠干跑终态{dry!r}")
        if cons == "N":
            errs.append("R2 consistent=N:停汇总复核, 拒落码(fail-closed)")
    # R3 三前置须True
    for k in PREREQ:
        if rec.get(k) is not True:
            errs.append(f"R3 {k}非True:{rec.get(k)!r}")
    # R4 分母自洽
    iss, att, fv = rec.get("issued"), rec.get("attempts"), rec.get("filled_verified")
    if all(type(x) is int for x in (iss, att, fv)):
        if fv > att:
            errs.append(f"R4 fv={fv}>attempts={att}")
        if fv > iss:
            errs.append(f"R4 fv={fv}>issued={iss}")
        if iss == 0 and (att != 0 or fv != 0):
            errs.append(f"R4 issued=0但attempts={att},fv={fv}")
        if att == 0 and fv != 0:
            errs.append(f"R4 attempts=0但fv={fv}")
    return errs


def validate2(rec):
    return m.validate(rec) + layer_errs(rec)


def main():
    checks = []
    def ck(name, ok, detail=""):
        checks.append((name, bool(ok), detail))
        print(f"[{'PASS' if ok else 'FAIL'}] {name} {detail}")
    print("对象: ../2205_任务/run.py validate()+本稿加层R1-R4; 用例: 2216的31穿透(构造照抄2216 run.py)")
    print("验收: 31例原校验器全放行(保真)且加层后全拒, 合法对照不误拒, 才算稿可采纳")

    # 合法对照: 加层不得误拒
    legit = [
        ("A全顺待填base", m.base()),
        ("A全顺实测全填consistent=Y", m.base(
            measured_time="09:32:00", measured_announcement="宣告文本(构造)",
            measured_terminal="GO_PAPER_MAIN", measured_denom="(1,1,1)",
            consistent_with_dry_run="Y")),
        ("B回退成功dry=GO_PAPER_MAIN", m.base(scenario_id="B")),
        ("D污染RECORD_ONLY", m.base(go_code="GO_RECORD_ONLY", gap_flag=True,
         filled_verified=0, scenario_id="D", dry_run_terminal="GO_RECORD_ONLY")),
        ("ATTEMPTS_ONLY attempts=2>issued=1", m.base(
         go_code="GO_RECORD_ATTEMPTS_ONLY", attempts=2, filled_verified=0)),
        ("空账EMPTY_RECORD(0,0,0)", m.base(go_code="GO_PAPER_EMPTY_RECORD",
         issued=0, attempts=0, filled_verified=0)),
    ]
    for name, rec in legit:
        ck(f"合法不误拒:{name}", validate2(rec) == [], f"errs={validate2(rec)}")
    # 已知非法对照: 原校验器拒, 加层后仍拒
    for name, rec in [("fv=0冒充主码", m.base(filled_verified=0)),
                      ("gap_flag=None", m.base(gap_flag=None)),
                      ("GAP+fv>0未定义组合", m.base(gap_flag=True)),
                      ("scenario_id=F表外", m.base(scenario_id="F"))]:
        ck(f"已知非法仍拒:{name}", len(validate2(rec)) > 0, f"errs={validate2(rec)}")

    # 2216的31穿透用例, 构造与2216 run.py逐条一致
    groups = {
     "P1/R1 scenario与dry_run_terminal不一致": [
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
     "P2/R2 measured列任意值/consistent任意串": [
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
     "P3/R3 三前置False仍过校验": [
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
     "P4/R4 不可能分母落码": [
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
    total = rejected = penetrated_orig = 0
    for gname, cases in groups.items():
        print(f"\n== {gname} ==")
        hits = 0
        for name, rec in cases:
            orig, new = m.validate(rec), validate2(rec)
            total += 1; penetrated_orig += orig == []; hits += len(new) > 0
            print(f"原errs={orig} 加层errs={new} : {name}")
            ck(f"{gname[:2]}重演:{name}", orig == [] and len(new) > 0,
               "原放行且加层拒" if orig == [] and new else "与预期不符")
        rejected += hits
        print(f"{gname}: 加层拒 {hits}/{len(cases)}")
    ck("31穿透用例数", total == 31, f"total={total}")
    ck("原校验器31/31放行(重演保真)", penetrated_orig == 31, f"{penetrated_orig}/31")
    ck("加层后31/31全拒", rejected == 31, f"{rejected}/31")

    n = sum(1 for _, ok, _ in checks if ok)
    print(f"\nchecks {n}/{len(checks)}")
    ok_all = n == len(checks) and rejected == 31
    print("结论: " + ("加层稿R1-R4重演2216的31穿透全拒、合法6例不误拒, 稿可采纳(只稿不改模板, "
          "生产是否采纳未核实); 维持fail-closed, 只判据不下单, 正式过线0。"
          if ok_all else "加层稿未全拒或误拒合法, 稿不可采纳, 须复核; 正式过线0。"))
    assert ok_all, "checks未全过: 稿不可采纳"


if __name__ == "__main__":
    main()

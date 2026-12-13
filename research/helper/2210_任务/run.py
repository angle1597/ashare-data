#!/usr/bin/env python3
"""2210 2205模板改版稿采纳验收: 独立判据重演2205校验器.
判据: 四码落点+gap_flag+五情形七列逐项、未定义7组fail-closed; 任一缺判未采纳维持降级.
只判据不下单; 原模板未核实未替换, 生产采纳未核实, 不因文本层通过解除降级.
"""
import importlib.util, itertools, pathlib, sys

HERE = pathlib.Path(__file__).resolve().parent
SRC = HERE.parent / "2205_任务" / "run.py"
spec = importlib.util.spec_from_file_location("m2205", SRC)
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)

EXP_CODES = ("GO_PAPER_MAIN","GO_RECORD_ONLY","GO_RECORD_ATTEMPTS_ONLY","GO_PAPER_EMPTY_RECORD")
EXP_COLS = ["scenario_id","dry_run_terminal","measured_time","measured_announcement",
            "measured_terminal","measured_denom","consistent_with_dry_run"]
EXP_SCEN = {"A全顺":"GO_PAPER_MAIN","B首FAIL回退成功":"GO_PAPER_MAIN",
            "C二次FAIL":"NO_GO_REFUSE_DENOM","D污染":"GO_RECORD_ONLY","E同刻":"NO_GO_REFUSE_DENOM"}
EXP_UNDEF = {(False,1,0,0),(True,0,0,1),(True,0,1,1),(True,0,2,1),
             (True,1,0,1),(True,1,1,1),(True,1,2,1)}  # (gap,issued,attempts,fv) 2205报7组
LANDING = {
 "GO_PAPER_MAIN": dict(go_code="GO_PAPER_MAIN",gap_flag=False,issued=1,attempts=1,filled_verified=1),
 "GO_RECORD_ONLY": dict(go_code="GO_RECORD_ONLY",gap_flag=True,issued=1,attempts=1,filled_verified=0,scenario_id="D",dry_run_terminal="GO_RECORD_ONLY"),
 "GO_RECORD_ATTEMPTS_ONLY": dict(go_code="GO_RECORD_ATTEMPTS_ONLY",gap_flag=False,issued=1,attempts=2,filled_verified=0),
 "GO_PAPER_EMPTY_RECORD": dict(go_code="GO_PAPER_EMPTY_RECORD",gap_flag=False,issued=0,attempts=0,filled_verified=0),
}

def main():
    checks=[]
    def ck(name,ok,detail=""):
        checks.append((name,bool(ok),detail)); print(f"[{'PASS' if ok else 'FAIL'}] {name} {detail}")
    print("验收对象: ../2205_任务/run.py (2205改版稿校验器, 独立判据重演)")
    # A 四码落点
    ck("A1 go_code枚举恰四全名", tuple(m.GO_CODES)==EXP_CODES, str(m.GO_CODES))
    for code,kw in LANDING.items():
        errs=m.validate(m.base(**kw)); ck(f"A落点:{code}", not errs, f"errs={errs}")
    ck("A6 fv=0永不落GO_PAPER_MAIN",
       all(m.derive_go_code(g,i,a,0)!="GO_PAPER_MAIN" for g,i,a in itertools.product((False,True),(0,1),(0,1,2))))
    for bad in ("ATTEMPTS_ONLY","EMPTY_RECORD","GO"):
        ck(f"A简称/表外拒:{bad}", len(m.validate(m.base(go_code=bad)))>0)
    # B gap_flag
    fld={f[0]:f for f in m.FIELDS}
    ck("B1 gap_flag字段必填bool明示位", "gap_flag" in fld and fld["gap_flag"][2] is True and "bool" in fld["gap_flag"][1])
    for name,kw in [("缺位",None),("None",dict(gap_flag=None)),("字符串'true'",dict(gap_flag="true")),("整数1",dict(gap_flag=1))]:
        rec=m.base(**(kw or {}))
        if kw is None: rec.pop("gap_flag")
        ck(f"B gap_flag拒:{name}", len(m.validate(rec))>0, str(m.validate(rec)))
    # C 五情形七列: 逐列存在+必填+缺失拒
    for col in EXP_COLS:
        rec=m.base(); rec.pop(col)
        ck(f"C七列:{col}", col in fld and fld[col][2] is True and len(m.validate(rec))>0)
    # D 五情形干跑终态预置逐项
    for s,term in EXP_SCEN.items():
        ck(f"D五情形:{s}", m.SCENARIOS.get(s)==term, f"预置={m.SCENARIOS.get(s)} 期望={term}")
    # E 未定义7组: derive=None 且填任一四码皆拒(fail-closed落点)
    undef=set()
    for gap,iss,att,fv in itertools.product((False,True),(0,1),(0,1,2),(0,1)):
        if m.derive_go_code(gap,iss,att,fv) is None: undef.add((gap,iss,att,fv))
    for u in sorted(EXP_UNDEF, key=str):
        gap,iss,att,fv=u
        allrej=all(len(m.validate(m.base(go_code=c,gap_flag=gap,issued=iss,attempts=att,filled_verified=fv)))>0 for c in EXP_CODES)
        ck(f"E未定义组{u}", u in undef and allrej, "derive=None且四码全拒" if allrej else "未全拒")
    ck("F1 全组合24组未定义集恰7组", undef==EXP_UNDEF, f"实际{len(undef)}组={sorted(undef,key=str)}")
    ck("F2 已定义17组四码全可达", 24-len(undef)==17 and
       {m.derive_go_code(g,i,a,f) for g,i,a,f in itertools.product((False,True),(0,1),(0,1,2),(0,1)) if m.derive_go_code(g,i,a,f)}==set(EXP_CODES))
    # 残余探针(超出2210判据, 不计checks, 生产采纳前须补)
    print("\n== 残余探针(不计入2210判据, 仅记录) ==")
    probes=[("scenario与dry_run_terminal不一致(A+GO_RECORD_ONLY)",m.base(dry_run_terminal="GO_RECORD_ONLY")),
            ("measured列任意值/consistent任意串",m.base(measured_terminal="乱填",consistent_with_dry_run="X")),
            ("三前置全False仍过校验",m.base(classification_explicit=False,main_counted_explicit=False,reconciliation_pass=False)),
            ("不可能分母issued=0,attempts=0,fv=1落主码",m.base(issued=0,attempts=0,filled_verified=1))]
    for name,rec in probes: print(f"探针 {name}: errs={m.validate(rec)}")
    n=sum(1 for _,ok,_ in checks if ok)
    print(f"\nchecks {n}/{len(checks)}")
    verdict = "采纳验收通过(文本层)" if n==len(checks) else "未采纳, 维持降级"
    print(f"结论: 2210判据{n}/{len(checks)}, {verdict}; 原模板未核实未替换、生产采纳未核实, 维持降级fail-closed, 只判据不下单, 正式过线0。")
    assert n==len(checks), "验收未全过: 判未采纳维持降级"

if __name__=="__main__": main()

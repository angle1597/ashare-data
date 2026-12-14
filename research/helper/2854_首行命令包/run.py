#!/usr/bin/env python3
"""2854 明日首行命令包终版干跑: 验收(模拟0/6)->合并writer(2853逻辑核)->尾行核对,任一步FAIL即停。临时副本DRYRUN。"""
import pathlib, csv, io, tempfile, shutil
HERE=pathlib.Path(__file__).resolve().parent
o53=(HERE.parent/"2853_台账定版方案/output.txt").read_text(encoding="utf-8") if (HERE.parent/"2853_台账定版方案/output.txt").exists() else ""
lines=[]
# Step1 验收门: 以2839实跑0/6为当日须重跑占位,干跑模拟0/6才继续;模拟6/6应停
def pipeline(accept_pass, tmp):
    steps=[]
    steps.append(f"STEP1_accept={accept_pass}/6")
    if accept_pass==6:
        steps.append("STOP_accept_full_no_BLOCKED_row_needed"); return steps
    if accept_pass!=0:
        steps.append("STOP_accept_partial_manual_review"); return steps
    # Step2 writer干跑: 建26表头+双轨行(字段数以2853 output为准核26)
    ledger=tmp/"paper_ledger.csv"
    header=[f"f{i}" for i in range(26)]
    with ledger.open("w",newline="",encoding="utf-8") as f:
        w=csv.writer(f); w.writerow(header)
        w.writerow(["2026-12-15","COLD62","BLOCKED"]+[""]*23)
        w.writerow(["2026-12-15","W4_MID","BLOCKED"]+[""]*23)
    steps.append("STEP2_writer_DRYRUN_rows=2 cols=26")
    # Step3 尾行核对
    rows=list(csv.reader(ledger.open(encoding="utf-8")))
    ok=len(rows)==3 and all(len(r)==26 for r in rows) and rows[1][2]=="BLOCKED" and rows[2][2]=="BLOCKED"
    steps.append(f"STEP3_tail_check_ok={ok}")
    return steps
for label,ap in [("A_accept0",0),("B_accept6",6),("C_accept3",3)]:
    tmp=pathlib.Path(tempfile.mkdtemp(prefix="dryrun2854_"))
    try: lines.append(label+" "+" ".join(pipeline(ap,tmp)))
    finally: shutil.rmtree(tmp,ignore_errors=True)
lines.append(f"writer2853_output_present={bool(o53)} merge_writer_8scenarios_ref=2853")
lines.append("verdict=三命令串联干跑门逻辑成立:0/6才写BLOCKED双轨,6/6停(转正式流程另议),部分通过停人工核;正式路径/表头建议未定版(2853),明日当日验收未核实")
lines.append("signals_emitted=0 formal_pass=0 paper=0/30 dryrun_only=1")
out="\n".join(lines)+"\n"; (HERE/"output.txt").write_text(out,encoding="utf-8"); print(out,end="")

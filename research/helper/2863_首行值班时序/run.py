# -*- coding: utf-8 -*-
"""2863 明日首行值班时序表完整性校验：只校验时序表，不执行验收/writer，不出信号。"""
STEPS=[
 # id, 时间窗(建议,未核实是否已排班), 步骤, PASS去向, FAIL分支
 ("S0","08:30-08:40","前置确认:日期=2026-12-15/交易日/补数落盘(ext_fields+provenance)有无","S1","停+人工核+不出信号"),
 ("S1","08:40-08:50","当日验收实跑(版本以C14确认结果为准,未确认不得擅自换2856草案)","S2(记n/6)","停+人工核+不出信号"),
 ("S2","08:50-09:00","验收门判定:0/6->S3;6/6->停writer;1-5/6->停","S3仅0/6","停+人工核+不出信号"),
 ("S3","09:00-09:10","定版确认:2858十五项复核,C02/C04/C11/C12/C13/C14须全清","S4","停+人工核+不出信号"),
 ("S4","09:10-09:15","writer:合并writer写双轨BLOCKED行(26字段+去重+表头守卫),仅S2=0/6且S3全清","S5","停+人工核+不出信号"),
 ("S5","09:15-09:20","尾行核对:双轨各1行/日期/26列/信号字段空/formal_eligible=False/无重复","S6","停+人工核+不出信号"),
 ("S6","09:20-09:25","收尾存档:验收n/6+定版结果+尾行核对结果留痕,硬截止09:25","完成","停+人工核+不出信号"),
]
ALLOWED_FAIL={"停+人工核+不出信号"}
def main():
    errs=[]
    times=[s[1] for s in STEPS]
    if times!=sorted(times): errs.append("时间窗未单调递增")
    for sid,t,name,nxt,fail in STEPS:
        if not all([sid,t,name,nxt,fail]): errs.append(f"{sid}字段缺失")
        if fail not in ALLOWED_FAIL: errs.append(f"{sid} FAIL分支不在允许集:{fail}")
        if "信号" in name and "不出信号" not in name and "信号字段空" not in name:
            errs.append(f"{sid}疑似出信号步骤")
    ids=[s[0] for s in STEPS]
    if ids!=[f"S{i}" for i in range(len(STEPS))]: errs.append("步骤编号不连续")
    # 关键门必须在时序表中出现
    blob=" ".join(s[2]+s[3] for s in STEPS)
    for k in ["0/6","6/6","1-5/6","C02","C14","去重","表头守卫","尾行","09:25"]:
        if k not in blob: errs.append(f"缺关键门:{k}")
    print(f"steps={len(STEPS)} time_monotonic={times==sorted(times)}")
    for s in STEPS: print(" | ".join(s))
    print("errors=",errs)
    print("formal_pass=0 signal=none executed=none")
    print("RESULT","PASS" if not errs else "FAIL")
    return 0 if not errs else 1
if __name__=="__main__": raise SystemExit(main())

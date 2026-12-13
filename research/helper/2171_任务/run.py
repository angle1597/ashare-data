#!/usr/bin/env python3
"""2171 判停分母单计审计: 2166主判6/3与2167降级0两账分母逐行溯源+x4污染负测试.
源(PAT 2026-12-14 status200): 2166 report sha1a2c063 output7be84b0 run08659e0;
2167 report a31c132 output e815b81 run7feb0a3. 只审计构造演练账,真实落点未核实.trials=0.
"""
import copy
# 2166八事件(signal,账,terminal) 原样溯源自2166 run.py ACCOUNTS / output LEDGER行
R2166=[("62-F2","acct62_shadow48","precheck_fail"),("62-G0","acct62_shadow48","not_issued"),
("62-F3c","acct62_shadow48","attempt_filled"),("W4-F3a","acctW4_2145","attempt_filled"),
("W4-F5","acctW4_2145","attempt_unfilled"),("FORMAL-F2","acctFormal_probe","precheck_fail"),
("FORMAL-F6","acctFormal_probe","precheck_fail"),("PANIC-F0a","acctPanic_probe","zero_day")]
# 2167八事件(signal,腿,terminal,main_counted) 原样溯源自2167 run.py EVENTS/main_counted恒False
R2167=[("S2167-62-1","62","filled_downgraded",False),("S2167-62-2","62","unfilled",False),
("S2167-62-3","62","pre_fail",False),("S2167-W4-1","W4","filled_downgraded",False),
("S2167-W4-2","W4","pre_fail",False),("S2167-F-1","formal","pre_fail",False),
("S2167-F-2","formal","not_issued",False),("S2167-P-1","panic","zero_downgraded",False)]

def denom2166(rows): # issued=pre+filled+unfilled; attempts=filled+unfilled (2166 issued()/attempts())
    i=sum(t in("precheck_fail","attempt_filled","attempt_unfilled") for _,_,t in rows)
    a=sum(t in("attempt_filled","attempt_unfilled") for _,_,t in rows); return i,a
def denom2167(rows): # main_denom=filled_verified且main_counted (2167 D2)
    return sum(t=="filled_verified" and m for _,_,t,m in rows)
def audit2166(rows,rep=None):
    e=[]; ids=[r[0] for r in rows]
    if len(ids)!=len(set(ids)): e.append(f"R2 duplicate {[x for x in ids if ids.count(x)>1]}")
    if len(rows)!=8: e.append(f"R4 total rows {len(rows)}!=8")
    i,a=denom2166(rows)
    if (i,a)!=(6,3): e.append(f"R4 denom primary-only {(i,a)}!=(6,3)")
    if rep and rep!=(i,a): e.append(f"R4 denom reported={rep} primary-only={(i,a)}")
    return e
def audit2167(rows,rep=None):
    e=[]; ids=[r[0] for r in rows]
    if len(ids)!=len(set(ids)): e.append("R2 duplicate")
    if len(rows)!=8: e.append(f"R4 total rows {len(rows)}!=8")
    d=denom2167(rows); bad=[r[0] for r in rows if r[3] and r[2]!="filled_verified"]
    if bad: e.append(f"D2 non-verified counted {bad}")
    if d!=0: e.append(f"D2 main_denom {d}!=0")
    if rep is not None and rep!=d: e.append(f"D2 reported={rep} main_denom={d}")
    return e

checks=[]
def chk(n,c,d=""): checks.append(c); print(f"{'PASS' if c else 'FAIL'} {n} {d}".rstrip())
print("TRACE2166 per-row issued/attempts contribution (1=计入分母):")
for s,acc,t in R2166:
    print(f"  {s} {acc} {t} issued+{int(t in('precheck_fail','attempt_filled','attempt_unfilled'))} attempts+{int(t in('attempt_filled','attempt_unfilled'))}")
for acc in dict.fromkeys(a for _,a,_ in R2166):
    sub=[r for r in R2166 if r[1]==acc]; print(f"  SUBTOTAL {acc} rows={len(sub)} issued/attempts={denom2166(sub)}")
i,a=denom2166(R2166); print(f"DENOM2166 issued={i}=pre3+attempts{a} attempts={a}=filled2+unfilled1 x4-wrong={i*4}/{a*4}")
print("TRACE2167 per-row main_denom contribution (filled_verified&main_counted):")
for s,leg,t,m in R2167: print(f"  {s} {leg} {t} main_counted={m} main_denom+{int(t=='filled_verified' and m)}")
d=denom2167(R2167)
# 2167同批事件按2166式issued/attempts口径(映射pre_fail->pre,filled_downgraded/unfilled->attempt)
i67=sum(t in("pre_fail","filled_downgraded","unfilled") for _,_,t,_ in R2167)
a67=sum(t in("filled_downgraded","unfilled") for _,_,t,_ in R2167)
print(f"DENOM2167 main_denom={d} (filled_verified0,filled_downgraded2 excluded,record_only8) ; same-rows issued/attempts-style={i67}/{a67}")
print(f"CROSS 2166-rows under2167-style filled-count=2(attempt_filled,verified未单列未核实) !=2166 issued/attempts 6/3")
chk("trace2166_6_3", (i,a)==(6,3) and audit2166(R2166,(6,3))==[])
chk("trace2167_0", d==0 and audit2167(R2167,0)==[])
chk("same_partition_diff_denom", (i67,a67)==(6,3) and d==0, "同为issued6/attempts3分区,2167主判分母却是0->名称同义不同物")
# x4污染负测试
chk("neg2166_report_x4_24_12", len(audit2166(R2166,(24,12)))==1, str(audit2166(R2166,(24,12))))
poll=[r for r in R2166 for _ in range(4)]  # 每行复制进四账
chk("neg2166_rows_x4_pollution", denom2166(poll)==(24,12) and len(audit2166(poll))>=2, f"polluted={denom2166(poll)} errs={audit2166(poll)}")
poll67=[r for r in R2167 for _ in range(4)]
chk("neg2167_rows_x4_masked_by_zero", denom2167(poll67)==0 and len(audit2167(poll67))>=1,
    f"0x4=0分母值不变掩盖污染,仅靠rows32!=8/R2捕获 errs={audit2167(poll67)}")
chk("neg2167_report_x4_of_issued", len(audit2167(R2167,24))==1, "把issued x4=24报作main_denom被拒")
m=[(s,l,t,True) if t=="filled_downgraded" else (s,l,t,mc) for s,l,t,mc in R2167]
chk("neg2167_downgraded_counted_then_x4", denom2167(m)==0 and len(audit2167(m))==1, str(audit2167(m)))
# 口径唯一性判定: 未限定名'判停/主判分母'在两账指三物
defs={"2166 issued分母":6,"2166 attempts分母":3,"2167 main_denom(filled_verified)":0}
chk("denom_name_not_unique", len(set(defs.values()))==3, str(defs))
chk("per_leg_vs_total2166", [denom2166([r for r in R2166 if r[1]==acc]) for acc in dict.fromkeys(a for _,a,_ in R2166)]==[(2,1),(2,2),(2,0),(0,0)],
    "里程碑cum逐腿[2,2,2,0]与总分母6亦不同层级,混报即错")
print(f"SUMMARY checks={len(checks)} pass={sum(checks)} fail={len(checks)-sum(checks)}")
print("CONCLUSION 分母口径不唯一:2166的6/3=issued/attempts单计,2167的0=filled_verified主判计数;须限定名denom_issued/denom_attempts/denom_main_filled_verified分开报,裸称判停分母禁用;2167的0对x4污染免疫掩盖,须靠行数/R2兜底。正式过线0不报过线。")
assert all(checks)

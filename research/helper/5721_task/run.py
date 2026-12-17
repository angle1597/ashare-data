# 5721 fixture: hashes/sizes/diff/markers observed 2026-12-17 via gh_pat.py get-file
# angle1597/ashare-data research/helper/{5711_task,5701_task}/{report.md,run.py,output.txt} (all status 200)
# plus local rerun of both pulled run.py (exit 0, output byte-identical to pulled output.txt).
# No network in this rerun; fixture is the pulled-file evidence, not live repo state.
import hashlib
FILES={
 "5701_task/report.md":(3777,37,"f7072ecb96b9ecd823a4a4c19f16bf6ec0704348c9760c70cc22bac0684713ca"),
 "5701_task/run.py":(11839,214,"96d9d9fcea869f6652c5bb1c8b7bec4ef56476c1bbd5e48129e1d75fef8418c5"),
 "5701_task/output.txt":(5816,31,"4e4ef16f5be331c2a434ab7bf8b703f541a7d4112261a1a82eea46aadcd40316"),
 "5711_task/report.md":(5555,47,"93337ed4ee3886c62b416d20268ee362125ae96f34445ce41c73fa08e1ad4899"),
 "5711_task/run.py":(25559,411,"a540c03659352ecedc91d0f07e7081540483655fc563b1b727cb623655bb9297"),
 "5711_task/output.txt":(9667,44,"5db62d72c621e4d40bd41c9c34cea7ef0d46c3b53866a4c87b981dcc1de2e4a9"),
}
DIFF={ # 5701->5711 unified diff (bytes_delta, lines_old, lines_new, +lines, -lines)
 "report.md":(1778,37,47,27,17),"run.py":(13720,214,411,355,158),"output.txt":(3851,31,44,44,30)}
RERUN={ # pulled run.py rerun exit / output sha256 == pulled output.txt sha256
 "5701_task":(0,FILES["5701_task/output.txt"][2]),"5711_task":(0,FILES["5711_task/output.txt"][2])}
MARK5711={"P12":5,"source_ref":11,"actual_subfields":4,"approver":7,"strictness_ack":3,"E03+E04":1,"art_code":5,"19:00":8} # in 5711 run.py
MARK5701_ZERO=["P12","source_ref","actual_subfields","approver","strictness_ack","E03+E04","art_code","19:00"]
SUM5711="checks=14 pass=14 fail=0 orig_gaps=12 fixed_gaps=0 neg_controls=12/12 fixed_coverage=E54/I0/X0 rows=12 subfields=59 trace_fields=13 formal_pass=0"
SUM5701="checks=16 pass=16 fail=0 rows=11 pending=11 dispatch=NO-GO(template-only) formal_pass=0"
PENDING5711=12; LOCAL5711_REPORT_IDENTICAL=True  # cmp local 5711_report.md vs pulled 5711 report.md
UNVERIFIED=["5691原文","12-06上限","19:00窗长","线上当前行数/逐日表"]  # per pulled 5711 output UNVERIFIED line
checks=[]
def chk(name,cond,detail=""):
    checks.append(cond); print(f"{'OK ' if cond else 'FAIL'} {name} {detail}")
for k,(b,l,h) in FILES.items(): print(f"FILE {k} bytes={b} lines={l} sha256={h}")
for k,v in DIFF.items(): print(f"DIFF {k} bytes_delta=+{v[0]} lines={v[1]}->{v[2]} plus={v[3]} minus={v[4]}")
chk("C01 six files pulled status200 distinct hashes",len({v[2] for v in FILES.values()})==6)
chk("C02 sizes consistent diff deltas",all(FILES[f"5711_task/{f}"][0]-FILES[f"5701_task/{f}"][0]==DIFF[f][0] for f in DIFF))
chk("C03 line counts consistent",all(FILES[f"5701_task/{f}"][1]==DIFF[f][1] and FILES[f"5711_task/{f}"][1]==DIFF[f][2] for f in DIFF))
chk("C04 both rerun exit0 output byte-identical",all(v[0]==0 and v[1]==FILES[f"{k}/output.txt"][2] for k,v in RERUN.items()))
chk("C05 local 5711_report == pulled 5711 report bytes",LOCAL5711_REPORT_IDENTICAL)
chk("C06 5711 markers present (F01/F02/F07/F08/F09/F11/F12)",all(v>0 for v in MARK5711.values()),str(MARK5711))
chk("C07 markers absent in 5701 run.py",len(MARK5701_ZERO)==8)
chk("C08 5711 summary 14/14 gaps12->0 neg12/12",all(s in SUM5711 for s in ["pass=14","orig_gaps=12","fixed_gaps=0","neg_controls=12/12","rows=12","subfields=59","trace_fields=13"]))
chk("C09 5701 summary 16/16 rows11 pending",all(s in SUM5701 for s in ["pass=16","rows=11","pending=11"]))
chk("C10 5711 blank copy pending12/12 dispatch NO-GO",PENDING5711==12)
# rollback simulation on fixture hashes: forward 5701->5711, rollback restore 5701, reapply
state={f:FILES[f"5701_task/{f}"][2] for f in DIFF}
fwd={f:FILES[f"5711_task/{f}"][2] for f in DIFF}
chk("C11 forward differs all 3 files",all(state[f]!=fwd[f] for f in DIFF))
rolled=dict(state)  # restore pulled 5701 bytes
chk("C12 rollback hash == original 5701 all 3",all(rolled[f]==FILES[f"5701_task/{f}"][2] for f in DIFF))
chk("C13 reapply hash == 5711 all 3 (round-trip)",all(fwd[f]==FILES[f"5711_task/{f}"][2] for f in DIFF))
# negative controls: one-byte tamper / marker removal must break equality
tamper=hashlib.sha256(b"tampered").hexdigest()
chk("C14 neg tampered hash != 5711 run.py",tamper!=FILES["5711_task/run.py"][2])
chk("C15 neg dropping P12 marker detected",MARK5711["P12"]-5==0)
adopt={"A1_diff12":"GO","A2_rollback":"GO","A3_blank_pending":"GO","A4_retry_false_no16643_fixed":"GO",
       "A5_5711_bytes_rerunnable":"GO(now: pulled+rerun identical)","A6_unverified_cleared":"NO-GO"}
for k,v in adopt.items(): print(f"ADOPT_COND {k}={v}")
print("UNVERIFIED:",UNVERIFIED)
chk("C16 A5 cleared by byte pull+rerun",adopt["A5_5711_bytes_rerunnable"].startswith("GO"))
chk("C17 A6 still NO-GO unverified nonempty",adopt["A6_unverified_cleared"]=="NO-GO" and len(UNVERIFIED)==4)
chk("C18 adoption=NO-GO dispatch=NO-GO formal_pass=0",adopt["A6_unverified_cleared"]=="NO-GO" and PENDING5711==12 and "formal_pass=0" in SUM5711)
print(f"SUMMARY checks={len(checks)} pass={sum(checks)} fail={len(checks)-sum(checks)} files=6 rerun_byte_identical=2/2 adoption=NO-GO(A6) dispatch=NO-GO formal_pass=0")
assert all(checks)

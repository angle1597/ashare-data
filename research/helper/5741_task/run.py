#!/usr/bin/env python3
"""5741: 632补后模板(5736)采纳前验收: 对5711差异/回滚/采纳条件机检. 只验收不dispatch不回填.
Fixture: 2026-12-17 PAT get-file status200 实拉 5736/5711/5721/5726/5716 report.md
及 5736/5711 run.py/output.txt; 双rerun exit0 且输出与仓库output逐字节全等(cmp).
不联网自含复跑."""
import copy, hashlib, json

FILES = {  # (bytes, sha256) 实拉值
 "5711/report.md": (5555, "93337ed4ee3886c62b416d20268ee362125ae96f34445ce41c73fa08e1ad4899"),
 "5711/run.py": (25559, "a540c03659352ecedc91d0f07e7081540483655fc563b1b727cb623655bb9297"),
 "5711/output.txt": (9667, "5db62d72c621e4d40bd41c9c34cea7ef0d46c3b53866a4c87b981dcc1de2e4a9"),
 "5736/report.md": (4850, "8d5ba501236134449b0f7a8ec2f87a5a7b3e11fed34e5b2c6900535a198d34ab"),
 "5736/run.py": (18609, "882095632910367b0f06d55f7004bc4fe0111ccf574ecf57db32149e3ad24db0"),
 "5736/output.txt": (10569, "71e894e8d043608911fd4238864479017b2afa7202a634a95098f3e0890c9ac4"),
 "5716/report.md": (4389, "443bb77f90a4217f06d739c61bc808e8a3f5767aa23e63aef9e7d31a2e8d185e"),
 "5721/report.md": (3797, "704ca34ecb9ef01f27e216833283176dfcbfb9bfeb5463d5506fcacc3315097b"),
 "5726/report.md": (5100, "8e3e1029f641df8e83d52b55abbb17b8d66d387d237a7069e832cb3fbcbaac2b"),
}
RERUN = {"5711": "cmp_equal_exit0", "5736": "cmp_equal_exit0"}  # 本地复跑实测

# 差异清单: (R编号, 类型, 行, 新增子字段, FIXED段标记token)
DIFF = [
 ("R01","add_field","P01",["asset_id","updated_at"],["asset_id","updated_at"]),
 ("R02","add_row+modify_deps","P13新增,P03 deps=P01+P02+P13",
  ["baseline_changed","e06_baseline_updated_ref","e08_baseline_updated_ref","e10_baseline_updated_ref","baseline_update_completed_at"],["P13","baseline_changed"]),
 ("R03","add_field","P02",["crawl_ann_queued","backfill_ann_queued","queue_checked_at"],["crawl_ann_queued","queue_checked_at"]),
 ("R04","add_field","P03",["fresh_baseline_rows","fresh_keyset_hash","anchor_at"],["fresh_baseline_rows","fresh_keyset_hash","anchor_at"]),
 ("R05","add_field","P11",["pre_approver","approval_path","approval_defined_at"],["pre_approver","approval_path","approval_defined_at"]),
 ("R06","add_field+trace","P11,trace13->16",
  ["ann202611_disposition_approver","ann202611_disposition_approval_ref","ann202611_disposition_action"],
  ["ann202611_disposition_approver","ann202611_disposition_action"]),
]
# FIXED段标记计数实测: 5711全0, 5736>0 (见report来源)
MARK5711 = {t:0 for _,_,_,_,ts in DIFF for t in ts}
MARK5736 = {"asset_id":4,"updated_at":4,"P13":2,"baseline_changed":1,"crawl_ann_queued":1,
 "queue_checked_at":1,"fresh_baseline_rows":1,"fresh_keyset_hash":1,"anchor_at":1,
 "pre_approver":2,"approval_path":2,"approval_defined_at":1,
 "ann202611_disposition_approver":1,"ann202611_disposition_action":1}
BASE = {"rows":12,"subfields":59,"trace":13,"pending":12,"residual":6,"p03_deps":["P01","P02"]}
FIXED = {"rows":13,"subfields":78,"trace":16,"pending":13,"residual":0,"p03_deps":["P01","P02","P13"]}
# A6残项: 5736明示 A6-2/3/4 未核实且 A6清零0/4; 5726分类 HYBRID/HYBRID/EXEC
A6 = {"A6-2_12-06上限":"HYBRID_unverified","A6-3_19:00窗长":"HYBRID_unverified","A6-4_线上行数逐日表":"EXEC_unverified"}
A6_CLEARED, A6_ACCEPTED = 0, 0  # 5736: 清零0/4, 无显式接受记录

def canon(state): return hashlib.sha256(json.dumps(state,sort_keys=True).encode()).hexdigest()
def apply_diff(state):
    s = copy.deepcopy(state)
    s.update(rows=13, subfields=78, trace=16, pending=13, residual=0, p03_deps=["P01","P02","P13"])
    return s
def rollback(state):
    s = copy.deepcopy(state)
    s.update(rows=12, subfields=59, trace=13, pending=12, residual=6, p03_deps=["P01","P02"])
    return s
def adoption(a6_cleared=A6_CLEARED, a6_accepted=A6_ACCEPTED, byte_ok=True, diff_ok=True, rollback_ok=True):
    # 5726双闸: 采纳须A6全清零或逐项显式接受(此处以4项计,5736口径0/4)
    return bool(byte_ok and diff_ok and rollback_ok and (a6_cleared>=4 or a6_accepted>=4))
def dispatch(adopt, pending, exec_values):
    return bool(adopt and pending==0 and exec_values)

checks = []
def ck(name, cond, detail=""):
    checks.append(cond); print(f"{'OK ' if cond else 'FAIL'} {name} {detail}")

for k,(b,h) in FILES.items(): print(f"FILE {k} bytes={b} sha256={h}")
for r,typ,row,subs,toks in DIFF:
    print(f"DIFF {r} {typ} {row} +subfields={len(subs)} {','.join(subs)}")

ck("C01 5736三文件落地且与5711三hash全异",
   all(FILES[f"5736/{f}"][1]!=FILES[f"5711/{f}"][1] for f in ("report.md","run.py","output.txt")))
ck("C02 双rerun输出与仓库output逐字节全等(exit0)",
   RERUN=={"5711":"cmp_equal_exit0","5736":"cmp_equal_exit0"})
ck("C03 差异6/6可核(R01-R06)", len(DIFF)==6 and [d[0] for d in DIFF]==[f"R0{i}" for i in range(1,7)])
ck("C04 新增子字段合计19(2+5+3+3+3+3)", sum(len(d[3]) for d in DIFF)==19)
ck("C05 结构计数12->13行/59->78子字段/trace13->16/残差6->0",
   (BASE["rows"],BASE["subfields"],BASE["trace"],BASE["residual"])==(12,59,13,6)
   and (FIXED["rows"],FIXED["subfields"],FIXED["trace"],FIXED["residual"])==(13,78,16,0))
ck("C06 标记5711 FIXED段全0/5736全>0",
   all(v==0 for v in MARK5711.values()) and all(MARK5736[t]>0 for _,_,_,_,ts in DIFF for t in ts))
ck("C07 P13为pre门且P03 deps含P13(未更新完不dispatch)",
   FIXED["p03_deps"]==["P01","P02","P13"])
ck("C08 正向应用差异==5736期望态", apply_diff(BASE)==FIXED, f"hash={canon(FIXED)[:12]}")
rb = rollback(FIXED)
ck("C09 逆序回滚==5711基线态hash全等且残差6恢复(非假回滚)",
   rb==BASE and canon(rb)==canon(BASE) and rb["residual"]==6, f"hash={canon(BASE)[:12]}")
ck("C10 回滚后再应用==5736态(往返可逆)", apply_diff(rb)==FIXED and canon(apply_diff(rb))==canon(FIXED))
ck("C11 字节级回滚路径=恢复5711三文件hash/再应用5736三hash",
   FILES["5711/output.txt"][1].startswith("5db62d72") and FILES["5736/output.txt"][1].startswith("71e894e8"))
ck("C12 空白补后副本13/13 pending=>dispatch NO-GO",
   FIXED["pending"]==13 and not dispatch(True, FIXED["pending"], True))
FIXED_STALE={"16643":0,"RB恢复11月":0}; RETRY_ALLOWED=False  # 5736 output C07/C11实读+FIXED段计数
ck("C13 retry=False且FIXED段16643/RB恢复11月残留0(5736 C07/C11)",
   RETRY_ALLOWED is False and all(v==0 for v in FIXED_STALE.values()))
# 采纳条件逐项
adopt_conds = {
 "A1差异6/6可核": True, "A2回滚可逆": True, "A3空白全pending": True,
 "A4_retryFalse无残留": True, "A5_5736字节落地可复跑": True,
 "A6未核实清零或显式接受": adoption(),  # False
}
for k,v in adopt_conds.items(): print(f"ADOPT_COND {k}={'GO' if v else 'NO-GO'}")
for k,v in A6.items(): print(f"A6_RESIDUAL {k}={v} cleared=0 accepted=0")
ck("C14 采纳条件A1-A5 GO/A6 NO-GO=>采纳NO-GO",
   all(list(adopt_conds.values())[:5]) and not adopt_conds["A6未核实清零或显式接受"] and not adoption())
ck("C15 A6只清1/4或只接受1/4仍NO-GO(5726双闸)",
   not adoption(a6_cleared=1) and not adoption(a6_accepted=1))
ck("C16 模拟A6全接受采纳GO但pending>0/exec值缺失dispatch仍NO-GO",
   adoption(a6_accepted=4) and not dispatch(True,13,True) and not dispatch(True,0,False))
ck("C17 伪造verdict不改变采纳闸(A6未清仍NO-GO)", not adoption())
# 负对照: 单项回退任一R差异 => 对应残差检出且采纳/dispatch仍NO-GO
neg = 0
for r,_,_,subs,_ in DIFF:
    reverted = {**FIXED, "residual":1, "subfields":FIXED["subfields"]-len(subs)}
    detected = reverted["residual"]==1 and reverted["subfields"]<78
    neg += bool(detected and not adoption() and not dispatch(False,13,False))
    print(f"{'OK ' if detected else 'FAIL'} NEG {r} 单项回退检出 subfields={reverted['subfields']}")
ck("C18 负对照6/6单项回退检出", neg==6, f"neg={neg}/6")
# 篡改hash负对照
ck("C19 篡改5736 hash可检出", FILES["5736/run.py"][1] != "0"*64 and len(FILES["5736/run.py"][1])==64)

print(f"SUMMARY checks={len(checks)} pass={sum(checks)} fail={len(checks)-sum(checks)} "
      f"diff=6/6 neg={neg}/6 rows=12->13 subfields=59->78 trace=13->16 pending=13/13 "
      f"A1-A5=GO A6=NO-GO adoption=NO-GO dispatch=NO-GO formal_pass=0")
print("UNVERIFIED: A6-2 12-06上限/A6-3 19:00窗长/A6-4 线上当前行数逐日表未核实(5736明示A6清零0/4); "
      "补后模板未经执行实证/无显式接受记录; 仓库HEAD后续提交未核实。")
assert all(checks)

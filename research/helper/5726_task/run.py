# 5726 fixture: A6 four unverified items per 5721 report (read 2026-12-17) and
# 5711 report unverified line: 5691原文 / 12-06「0~数行」上限 / 北京19:00窗长 /
# 线上当前行数/逐日表 (16389/3318 = 5671 snapshot). This run only classifies
# local-vs-execution-time clearance paths and machine-checks evidence rules.
# No network, no dispatch, no backfill; synthetic packets never clear an item.
import copy

# class: LOCAL=clearable pre-adoption by repo/doc pull; HYBRID=definition local,
# actual value execution-time; EXEC=only execution-time (time-varying).
ITEMS = [
 dict(id="A6-1", name="5691原文", cls="LOCAL",
      local_part="仓库拉5691三文件(status/hash/大小),P01-P11逐字抽取与5701/5711行逐行diff",
      exec_part="无(非线上时变数据)",
      evidence=["source_ref(仓库路径+拉取时点)","sha256+bytes","P01-P11逐行diff清单","不一致处置(改模板或显式接受重构)"],
      criterion="逐字全等,或不一致逐条处置后重跑5711机检仍14/14",
      accept_for_adoption=True, status="UNVERIFIED", invented_forbidden="不得以5696/5701重构冒充5691原文"),
 dict(id="A6-2", name="12-06上限", cls="HYBRID",
      local_part="上限原文出处拉取:「0~数行」是否有数值上限,无则明示record-only",
      exec_part="12-06实际行数(P01逐日表/P06 actual_subfields)执行时记录并比对",
      evidence=["上限原文引用+source_ref+hash","数值上限或record-only明示+strictness_ack","执行时12-06实际行数+查询时点","比对判定(pass/fail/record-only)"],
      criterion="有数值上限则实际<=上限;record-only则实际已记录且ack齐,不得事后补造上限",
      accept_for_adoption=True, status="UNVERIFIED", invented_forbidden="不得把「数行」自创为任一数值(如<=9/<=99)"),
 dict(id="A6-3", name="19:00窗长", cls="HYBRID",
      local_part="日常窗定义出处:窗起止/时长/时区(Asia/Shanghai)与临窗阈值",
      exec_part="计划dispatch北京时间与距19:00窗分钟数(P02)执行时记录,临窗推迟",
      evidence=["窗定义source_ref+hash","窗长分钟数+临窗阈值分钟数","计划dispatch时间戳(Asia/Shanghai)","距窗分钟数计算+推迟判定"],
      criterion="距窗分钟数>临窗阈值,或已推迟到窗外并记录新时点",
      accept_for_adoption=True, status="UNVERIFIED", invented_forbidden="不得自创窗长/临窗阈值(如30分钟)"),
 dict(id="A6-4", name="线上当前行数/逐日表", cls="EXEC",
      local_part="无(时变;16389/3318为5671时点快照,本地/旧拉取必过期)",
      exec_part="执行时P01重算基准:12-01~07逐日表/双源计数/schema10列/三类hash,P08总行数>=P01,P05以P01为准",
      evidence=["查询时点+source_ref","逐日表2026-12-01~07","双源计数+schema10列","文件/键集/全行三hash","P08总行数>=P01判定"],
      criterion="执行时重算齐全且P08>=P01;字面16389不符以P01为准并解释",
      accept_for_adoption=True, status="UNVERIFIED", invented_forbidden="不得以16389/3318快照冒充当前行数"),
]

def validate_packet(item, pkt):
    """Evidence packet completeness; synthetic/stale/invented packets rejected."""
    errs = []
    if pkt.get("synthetic") and pkt.get("claims_clearance"):
        errs.append("synthetic_cannot_clear")
    for f in item["evidence"]:
        if not pkt.get(f):
            errs.append(f"missing:{f}")
    if pkt.get("invented_value"):
        errs.append("invented_value_forbidden")
    if item["cls"] == "EXEC" and pkt.get("source_kind") != "execution_time":
        errs.append("exec_item_needs_execution_time_source")
    if item["cls"] in ("HYBRID", "EXEC") and pkt.get("actual_at_execution") is not True \
            and pkt.get("claims_clearance"):
        errs.append("actual_must_be_recorded_at_execution")
    return errs

def adoption_go(items):
    return all(i["status"] == "CLEARED" or i.get("explicit_accept") for i in items)

def dispatch_go(items, pending_rows):
    # explicit accept may waive a definition unknown for adoption; it never
    # fills execution-time actuals or pending rows.
    return adoption_go(items) and pending_rows == 0 and \
        all(i.get("exec_actual_recorded") for i in items if i["cls"] in ("HYBRID", "EXEC"))

checks = []
def chk(name, cond, detail=""):
    checks.append(cond); print(f"{'OK ' if cond else 'FAIL'} {name} {detail}")

for i in ITEMS:
    print(f"ITEM {i['id']} {i['name']} class={i['cls']} status={i['status']} "
          f"evidence_fields={len(i['evidence'])} accept_for_adoption={i['accept_for_adoption']}")
    print(f"  local={i['local_part']}")
    print(f"  exec={i['exec_part']}")
    print(f"  criterion={i['criterion']} forbidden={i['invented_forbidden']}")

chk("C01 four items exactly A6-1..A6-4", [i["id"] for i in ITEMS] == ["A6-1", "A6-2", "A6-3", "A6-4"])
chk("C02 classes LOCAL/HYBRID/HYBRID/EXEC",
    [i["cls"] for i in ITEMS] == ["LOCAL", "HYBRID", "HYBRID", "EXEC"])
chk("C03 every item has local/exec split + criterion + forbidden-invention",
    all(i["local_part"] and i["exec_part"] and i["criterion"] and i["invented_forbidden"] for i in ITEMS))
chk("C04 every item evidence>=4 fields, all distinct within item",
    all(len(i["evidence"]) >= 4 and len(set(i["evidence"])) == len(i["evidence"]) for i in ITEMS))
chk("C05 all four still UNVERIFIED (this run clears none)",
    all(i["status"] == "UNVERIFIED" for i in ITEMS))
chk("C06 adoption NO-GO now (0 cleared, 0 explicit-accept)", not adoption_go(ITEMS))
chk("C07 dispatch NO-GO now (pending12, no exec actuals)", not dispatch_go(ITEMS, 12))

# positive: complete (synthetic, non-claiming) packets pass validator shape only
pos = 0
for i in ITEMS:
    pkt = {f: "SYNTHETIC" for f in i["evidence"]}
    pkt.update(synthetic=True, claims_clearance=False,
               source_kind="execution_time" if i["cls"] == "EXEC" else "repo_pull",
               actual_at_execution=True)
    pos += validate_packet(i, pkt) == []
chk("C08 positive complete packets validate 4/4 (shape only, not clearance)", pos == 4)

# gate logic positives on copies (real ITEMS untouched)
sim = copy.deepcopy(ITEMS)
for i in sim:
    i["status"] = "CLEARED"; i["exec_actual_recorded"] = True
chk("C09 sim all-cleared+actuals+pending0 => adoption GO and dispatch GO",
    adoption_go(sim) and dispatch_go(sim, 0))
sim2 = copy.deepcopy(ITEMS)
for i in sim2:
    i["explicit_accept"] = True
chk("C10 sim explicit-accept-all => adoption GO but dispatch still NO-GO",
    adoption_go(sim2) and not dispatch_go(sim2, 12) and not dispatch_go(sim2, 0))

# negative controls: each must be rejected / keep gate closed
def full_pkt(i, **kw):
    p = {f: "x" for f in i["evidence"]}
    p.update(synthetic=False, claims_clearance=True, source_kind="execution_time",
             actual_at_execution=True)
    p.update(kw); return p

neg = []
neg.append(("N01 missing evidence field", validate_packet(ITEMS[0], {k: "x" for k in ITEMS[0]["evidence"][1:]}) != []))
neg.append(("N02 synthetic claims clearance", validate_packet(ITEMS[0], full_pkt(ITEMS[0], synthetic=True)) != []))
neg.append(("N03 invented 12-06 numeric bound", validate_packet(ITEMS[1], full_pkt(ITEMS[1], invented_value="<=99")) != []))
neg.append(("N04 invented 19:00 window length", validate_packet(ITEMS[2], full_pkt(ITEMS[2], invented_value="30min")) != []))
neg.append(("N05 stale 16389 snapshot clears A6-4", validate_packet(ITEMS[3], full_pkt(ITEMS[3], source_kind="5671_snapshot")) != []))
neg.append(("N06 A6-4 local pull claims clearance", validate_packet(ITEMS[3], full_pkt(ITEMS[3], source_kind="repo_pull")) != []))
neg.append(("N07 hybrid without execution actual", validate_packet(ITEMS[1], full_pkt(ITEMS[1], actual_at_execution=False)) != []))
sim3 = copy.deepcopy(ITEMS); sim3[0]["status"] = "CLEARED"
neg.append(("N08 clearing 1/4 keeps adoption NO-GO", not adoption_go(sim3)))
sim4 = copy.deepcopy(sim); 
neg.append(("N09 cleared but pending>0 keeps dispatch NO-GO", not dispatch_go(sim4, 1)))
sim5 = copy.deepcopy(sim); sim5[3]["exec_actual_recorded"] = False
neg.append(("N10 cleared but A6-4 actual missing keeps dispatch NO-GO", not dispatch_go(sim5, 0)))
for name, ok in neg:
    print(f"{'OK ' if ok else 'FAIL'} neg {name}")
chk("C11 negative controls 10/10 rejected", all(ok for _, ok in neg))
chk("C12 real ITEMS untouched by sims (still 4 UNVERIFIED, no accept)",
    all(i["status"] == "UNVERIFIED" and not i.get("explicit_accept") for i in ITEMS))

print("UNVERIFIED: ['5691原文','12-06上限','19:00窗长','线上当前行数/逐日表'] "
      "5691仓库是否存在/上限原文出处/窗定义出处未核实(本项未联网)")
print(f"SUMMARY checks={len(checks)} pass={sum(checks)} fail={len(checks)-sum(checks)} "
      f"items=4 local=1 hybrid=2 exec=1 cleared=0/4 neg_controls={sum(ok for _,ok in neg)}/10 "
      f"adoption=NO-GO(A6) dispatch=NO-GO formal_pass=0")
assert all(checks)

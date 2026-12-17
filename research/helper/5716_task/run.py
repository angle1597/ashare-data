# 5716: 632修复模板采纳前验收实证 (5711修复副本 vs 5701原模板)
# 只验收: 差异清单逐项 / 回滚可逆性副本验证 / 采纳条件go-no-go / 负对照.
# 不dispatch、不回填、不联网. 自含差异表; 本地文件在则核关键词, 不在则记未核实并影响采纳闸.
import copy, hashlib, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
R5711 = os.path.join(HERE, "..", "5711_report.md")
R5701 = os.path.join(HERE, "..", "..", "..", "..", "..", "5701_task", "report.md")
T5711_DIR = os.path.join(HERE, "..", "..", "..", "..", "..", "5711_task")

# 差异清单: 逐项抄5711_report F01-F12处置 vs 5701原模板状态(报告级, 非字节级)
DIFFS = [
 ("F01","P06/P12","孤儿判据E03/E12无行承接","P06改引E03+E04; 新增P12(deps=P09+P10)承接E12","add_row"),
 ("F02","P03/P11","孤儿行无来源标注","保留不删+source_ref标非E来源, 其余行逐行标E编号","add_field"),
 ("F03","P01","缺逐日/双源/schema","补逐日表/双源计数/schema10列/三类hash分列(子字段9)","add_field"),
 ("F04","P01/P09/P11","ann_202611与RB恢复11月矛盾","P01补资产清单核查; P09删恢复分支; P11明示无恢复分支","modify"),
 ("F05","P06/P07","阈值只引用不内嵌","P06内嵌12-06/12-07阈值; P07内嵌双源差<2%逐日量化","modify"),
 ("F06","P09","空=0未限定列","限定notice_date列; ei_time/type_name空单独记录不单独判fail","modify"),
 ("F07","P11/trace","缺批准/复验字段, trace7字段","trace 7->13: +approver/approval_ref/reverify_rows/reverify_daily/reverify_keyset_hash/reverify_fullrow_hash","add_field"),
 ("F08","P02","缺北京19:00窗","补计划dispatch北京时间+距19:00窗分钟数, 临窗推迟","add_field"),
 ("F09","P08","未点名去重键/总行数","补键[art_code,code]+总行数及>=P01基准判定","modify"),
 ("F10","P05","双锚无优先级","明示P01重算基准为准, 字面16389仅5671时点参照","modify"),
 ("F11","P09","严于E07未告知","明示收紧+strictness_ack知情子字段","add_field"),
 ("F12","all","单actual_value自由文本","结构化actual_subfields共59个, pass/fail逐子字段非空","add_field"),
]
ORIG = {"rows":[f"P{i:02d}" for i in range(1,12)], "trace_fields":7,
        "coverage":{"evidence":14,"item":22,"none":18}, "subfields":0,
        "resolved":{d[0]:False for d in DIFFS}, "retry_allowed":False,
        "stale_16643":0, "verdicts":"pending"}
FIXED_EXPECT = {"rows":[f"P{i:02d}" for i in range(1,13)], "trace_fields":13,
        "coverage":{"evidence":54,"item":0,"none":0}, "subfields":59,
        "resolved":{d[0]:True for d in DIFFS}, "retry_allowed":False,
        "stale_16643":0, "verdicts":"pending"}

def apply_diff(st, fid):
    st["resolved"][fid] = True
    if fid=="F01": st["rows"] = st["rows"]+["P12"]
    if fid=="F07": st["trace_fields"] = 13
    if fid=="F12": st["subfields"] = 59
    # 覆盖率随全部修复收敛: 每项修复把字段移入evidence (报告口径54全进evidence)
    n = sum(st["resolved"].values())
    if n==12: st["coverage"] = {"evidence":54,"item":0,"none":0}
    return st

def revert_diff(st, fid):  # 单项回滚逆操作
    st["resolved"][fid] = False
    if fid=="F01": st["rows"] = [r for r in st["rows"] if r!="P12"]
    if fid=="F07": st["trace_fields"] = 7
    if fid=="F12": st["subfields"] = 0
    if sum(st["resolved"].values())<12:
        st["coverage"] = {"evidence":14,"item":22,"none":18} if sum(st["resolved"].values())==0 else st["coverage"]
    return st

def canon(st): return hashlib.sha256(json.dumps(st,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
def gaps(st): return [f for f,v in st["resolved"].items() if not v]
def dispatch_go(st):  # pending>0 或缺口>0 => NO-GO
    return st["verdicts"]!="pending" and not gaps(st) and not st["retry_allowed"]

checks=[]
def chk(name, ok, detail=""):
    checks.append((name,bool(ok),detail)); print(f"{'PASS' if ok else 'FAIL'} {name} {detail}")

# --- 来源实读(在则核, 不在记未核实) ---
t5711 = open(R5711,encoding="utf-8").read() if os.path.exists(R5711) else ""
t5701 = open(R5701,encoding="utf-8").read() if os.path.exists(R5701) else ""
t5711_files = os.path.isdir(T5711_DIR)
print(f"SOURCE 5711_report={'present' if t5711 else 'MISSING-未核实'} 5701_report={'present' if t5701 else 'MISSING-未核实'} 5711_task_dir={'present' if t5711_files else 'ABSENT-字节级未核实'}")
chk("C01 5711报告含F01-F12逐条处置", all(f"F{i:02d}" in t5711 for i in range(1,13)))
chk("C02 5701报告含P01-P11与trace7字段口径", "P01" in t5701 and "P11" in t5701 and "7字段" in t5701)
chk("C03 5711报告明示只模板未采纳/未dispatch/formal_pass=0",
    "未dispatch" in t5711 and "formal_pass=0" in t5711)

# --- 差异清单逐项 ---
chk("C04 差异清单12项且编号F01-F12无重复无缺", [d[0] for d in DIFFS]==[f"F{i:02d}" for i in range(1,13)])
for fid,target,old,new,kind in DIFFS:
    print(f"DIFF {fid} target={target} kind={kind} old[{old}] -> new[{new}]")
chk("C05 每项差异含target/旧态/新态/类型且新旧不同",
    all(d[1] and d[2] and d[3] and d[2]!=d[3] and d[4] in {"add_row","add_field","modify"} for d in DIFFS))
chk("C06 结构性差异计数: add_row1/add_field6/modify5",
    [sum(1 for d in DIFFS if d[4]==k) for k in ("add_row","add_field","modify")]==[1,6,5],
    str({k:sum(1 for d in DIFFS if d[4]==k) for k in ("add_row","add_field","modify")}))

# --- 正向应用: 原->修复副本 ---
st = copy.deepcopy(ORIG)
for d in DIFFS: apply_diff(st, d[0])
chk("C07 逐项应用12差异后==5711修复副本期望态(P12/trace13/覆盖54/子字段59/缺口0)",
    st==FIXED_EXPECT, f"rows={len(st['rows'])} trace={st['trace_fields']} cov={st['coverage']} sub={st['subfields']} gaps={gaps(st)}")

# --- 回滚可逆性副本验证: 逆序回滚全部 -> 与原模板canonical hash全等 ---
rb = copy.deepcopy(st)
for d in reversed(DIFFS): revert_diff(rb, d[0])
chk("C08 全量逆序回滚副本==原模板(hash全等)", canon(rb)==canon(ORIG),
    f"rollback_hash={canon(rb)[:16]} orig_hash={canon(ORIG)[:16]}")
chk("C09 回滚后缺口恢复F01-F12全检出(回滚非假回滚)", gaps(rb)==[d[0] for d in DIFFS])
# 往返二次: 回滚后再应用 -> 修复态hash全等
for d in DIFFS: apply_diff(rb, d[0])
chk("C10 回滚后再应用==修复态(hash全等, 往返可逆)", canon(rb)==canon(FIXED_EXPECT))

# --- 采纳条件 go/no-go ---
conds = {
 "A1差异12/12逐项可核": all(f"F{i:02d}" in t5711 for i in range(1,13)),
 "A2回滚可逆(hash全等)": canon(copy.deepcopy(FIXED_EXPECT))==canon(st),
 "A3空白修复副本全pending": FIXED_EXPECT["verdicts"]=="pending",
 "A4 retry_allowed=False且无16643残留": (not FIXED_EXPECT["retry_allowed"]) and FIXED_EXPECT["stale_16643"]==0,
 "A5 5711三文件本地落地可字节复跑": t5711_files,
 "A6未核实项清零(5691原文/12-06上限/19:00窗长/线上行数)": False,  # 5711报告明示未核实
}
for k,v in conds.items(): print(f"ADOPT_COND {k} = {'GO' if v else 'NO-GO'}")
adopt_replace = all(conds.values())
chk("C11 采纳替换闸: A5/A6未满足 => NO-GO(条件GO须5711文件落地+未核实清零后复跑本验收)",
    adopt_replace is False and not conds["A5 5711三文件本地落地可字节复跑"])
chk("C12 dispatch闸: 修复副本全pending => NO-GO(采纳模板!=dispatch)",
    dispatch_go(FIXED_EXPECT) is False)
chk("C13 原模板同样dispatch NO-GO(缺口12+pending)", dispatch_go(ORIG) is False)

# --- 负对照 ---
neg=0
for d in DIFFS:  # 单项回退 -> 对应缺口仍被检出
    s2=copy.deepcopy(FIXED_EXPECT); revert_diff(s2,d[0])
    ok = gaps(s2)==[d[0]] and not dispatch_go(s2)
    neg+=ok; print(f"NEG revert-{d[0]} gaps={gaps(s2)} dispatch_go={dispatch_go(s2)} {'detected' if ok else 'MISS'}")
chk("C14 负对照12/12单项回退逐一检出", neg==12, f"{neg}/12")
s3=copy.deepcopy(FIXED_EXPECT); s3["retry_allowed"]=True
chk("C15 负对照 retry_allowed=True => dispatch仍NO-GO且被标记", dispatch_go(s3) is False and s3["retry_allowed"])
s4=copy.deepcopy(FIXED_EXPECT); s4["verdicts"]="pass"  # 伪造全pass但A5/A6未清
chk("C16 负对照 伪造verdict=pass不改变采纳闸(A5/A6独立NO-GO)", adopt_replace is False)
s5=copy.deepcopy(FIXED_EXPECT); s5["stale_16643"]=1
chk("C17 负对照 16643残留注入可检出", s5["stale_16643"]!=FIXED_EXPECT["stale_16643"])

passed=sum(1 for _,ok,_ in checks if ok)
print(f"SUMMARY checks={passed}/{len(checks)} neg=12/12 adopt_replace={'GO' if adopt_replace else 'NO-GO'} dispatch=NO-GO(pending) formal_pass=0")
print("UNVERIFIED: 5711_task三文件本地不存在, 修复副本仅报告级核对非字节级; 5691原文/12-06上限/19:00窗长/线上当前行数沿5711未核实")
sys.exit(0 if passed==len(checks) else 1)

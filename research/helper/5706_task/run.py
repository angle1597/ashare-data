# 5706: 632 checklist-template (5701 P01-P11) evidence-field vs E01-E12 criteria
# alignment machine check. Read-only, no dispatch/backfill/network/repo push.
# Sources parsed at runtime:
#   5701_task/run.py  ROWS (P01-P11 item/evidence_required/pass_criterion/trigger)
#   5661_task/run.py  crit list (E01-E12 original, 16643 baseline)
#   5671_task/report.md (E01/E06/E08/E10 baseline revised 16643 -> online 16389)
#   5666_task/report.md (E01 snapshot 6 items, E10/RB rollback 7 items)
# Task-named dirs 5691/5686/5681/5676_task checked for existence below.
import ast, os, re

WS = os.path.expanduser("~/workspace")
def read(p): return open(os.path.join(WS, p), encoding="utf-8").read()

def literal_assign(src, name):
    for node in ast.parse(src).body:
        if isinstance(node, ast.Assign) and any(
                isinstance(t, ast.Name) and t.id == name for t in node.targets):
            return ast.literal_eval(node.value)
    raise KeyError(name)

src5701, src5661 = read("5701_task/run.py"), read("5661_task/run.py")
rep5671, rep5666 = read("5671_task/report.md"), read("5666_task/report.md")
ROWS = literal_assign(src5701, "ROWS")          # id,phase,deps,item,evidence,pass,trigger
CRIT = literal_assign(src5661, "crit")          # E01..E12 strings
ROW_FIELDS = literal_assign(src5701, "ROW_FIELDS")
TRACE_FIELDS = literal_assign(src5701, "TRACE_FIELDS")
P = {r[0]: {"phase": r[1], "deps": r[2], "item": r[3], "evidence": r[4],
            "pass": r[5], "trigger": r[6]} for r in ROWS}
E = {c[:3]: c for c in CRIT}

checks, findings = [], []
def chk(name, ok, detail=""):
    checks.append((name, bool(ok)))
    print(f"{'OK ' if ok else 'FAIL'} {name} {detail}")
def find(fid, text): findings.append((fid, text)); print(f"FINDING {fid} {text}")

# --- source integrity ---
chk("C01 parsed 5701 ROWS=11 P01..P11", list(P) == [f"P{i:02d}" for i in range(1, 12)])
chk("C02 parsed 5661 crit=12 E01..E12", list(E) == [f"E{i:02d}" for i in range(1, 13)])
missing = [d for d in ("5691_task", "5686_task", "5681_task", "5676_task")
           if not os.path.isdir(os.path.join(WS, d))]
chk("C03 task-named E-source dirs present except recorded missing",
    os.path.isdir(os.path.join(WS, "5696_task")), f"missing={missing} (5696 present)")
chk("C04 5671 revision source states online 16389 / local 16643 / 254 keys",
    all(s in rep5671 for s in ("16,389", "16,643", "254")))
chk("C05 5666 source states RB approval + reverify hashes",
    "须另行批准" in rep5666 and "全行内容 hash" in rep5666)

# --- P->E mapping extracted from 5701 item text (regex, not hand-asserted) ---
p2e = {pid: sorted(set(re.findall(r"E\d\d", r["item"]))) for pid, r in P.items()}
# P06 threshold 1000 is E03 even though item text cites only E04; record separately.
e_in_rows = sorted({e for v in p2e.values() for e in v})
orphan_e = [e for e in E if e not in e_in_rows]
orphan_p = [pid for pid, v in p2e.items() if not v]
print("--- ALIGNMENT MATRIX (P row -> E cited in item | evidence_required | pass_criterion) ---")
for pid, r in P.items():
    print(f"{pid} -> {','.join(p2e[pid]) or '(no E cited)'} | evidence: {r['evidence']}"
          f" | pass: {r['pass']}")
print(f"E cited in P items={e_in_rows}")
print(f"orphan E (no P row cites it)={orphan_e}  orphan P (cites no E)={orphan_p}")
chk("C06 orphan E by item citation == E03+E12 (E03 threshold in P06, citation missing)",
    orphan_e == ["E03", "E12"] and ">=1000" in P["P06"]["pass"], f"orphan_e={orphan_e}")
chk("C07 P03/P11 cite no E (inputs / RB sourced elsewhere)",
    orphan_p == ["P03", "P11"], f"orphan_p={orphan_p}")
if orphan_e: find("F01", f"孤儿判据 {orphan_e}: E03阈值>=1000在P06 pass但item未引E03(引用孤儿);"
                         "E12(raw只验收/HOLD不解除)无P行、无verdict/evidence字段,仅hold_632字符串"
                         "+P06 trigger提classify,执行时无逐项留痕位")
if orphan_p: find("F02", f"孤儿行 {orphan_p}: P03=5661确切inputs(非E编号)、P11=5666 RB清单(非E编号),"
                         "来源可溯但矩阵上无E对应,勿误读为E覆盖")

# --- field-level coverage: E criterion fields (from 5661 crit + 5666/5671 revisions)
#     vs keyword presence in evidence_required alone, then item+pass+trigger.
#     (field, [keyword alternatives], source note)
SPEC = {
 "P01": [("快照文件", ["快照文件"], "E01"), ("行数", ["行数"], "E01"),
         ("逐日表", ["逐日"], "E01"), ("双源计数", ["双源"], "E01"),
         ("schema", ["schema"], "E01"), ("键集hash", ["键集"], "E01"),
         ("hash类型(文件/键集/全行)", ["全行"], "5666 E01"),
         ("ann_202611快照", ["202611", "11月"], "5666 E01-5/5671改判"),
         ("基准16389", ["16389"], "5671改版")],
 "P02": [("crawl-ann不在跑", ["crawl-ann"], "E11"), ("backfill-ann不在跑", ["backfill-ann"], "E11"),
         ("北京19:00日常窗", ["19:00"], "E11/5661")],
 "P03": [("start=2026-12-01", ["2026-12-01"], "5661 inputs"), ("end=2026-12-07", ["2026-12-07"], "5661"),
         ("date空", ["date空"], "5661"), ("force=0", ["force=0"], "5661")],
 "P04": [("7天fetch清单", ["7天"], "E02"), ("fail:计数", ["fail:"], "E02"),
         ("retry:计数", ["retry:"], "E02"), ("403/429计数", ["403", "429"], "E02纪律")],
 "P05": [("upsert日志N", ["N"], "E10"), ("基准16389", ["16389"], "5671改版"),
         ("N>=基准", [">="], "E10")],
 "P06": [("逐日notice_date计数", ["逐日", "notice_date"], "E03/E04"),
         ("12-01~05各>=1000", [">=1000"], "E03"),
         ("12-06周日0~数行", ["0~", "周日"], "E04"),
         ("12-07>=106", ["106"], "E04"), ("12-07量级106~189", ["189"], "E04")],
 "P07": [("逐日双源计数", ["双源"], "E05"), ("em>0", ["em"], "E05"),
         ("cninfo>0", ["cninfo"], "E05"), ("双源差<2%量化", ["2%"], "5661 E05")],
 "P08": [("旧键集16389", ["16389"], "E06/5671"), ("子集差集", ["差集", "⊆"], "E06"),
         ("重复=0", ["重复"], "E06"), ("键定义[art_code,code]", ["art_code"], "E06"),
         ("总行数>=16389", ["总行数", "总"], "E06(子集+重复0隐含)")],
 "P09": [("schema10列", ["10列", "schema"], "E07"), ("列名/顺序", ["列名", "顺序"], "E07"),
         ("notice_date无空", ["空"], "E07"), ("无12月外", ["12月外"], "E07"),
         ("仅ann_202612", ["ann_202612"], "E09"), ("ann_202611出现即停", ["11月"], "E09/5671"),
         ("ei_time/type空不对称口径", ["ei_time"], "5666")],
 "P10": [("12-08~17逐日新旧对照", ["逐日", "对照"], "E08"),
         ("逐日不减少", ["不减少"], "E08"), ("增加逐条对账", ["逐条对账", "对账"], "E08"),
         ("线上逐日基准值(12-15=3318等)", ["3318", "3,318"], "5671改版")],
 "P11": [("回滚留痕表", ["留痕"], "5666 RB"), ("重下复验比对", ["复验"], "5666 RB"),
         ("复验四字段行数/逐日/键集/全行hash", ["全行"], "5666 RB-4"),
         ("回滚须另行批准", ["批准"], "5666 RB-3"), ("原因未明禁重试", ["禁重试"], "5666 RB"),
         ("11月恢复分支", ["11月"], "5666 RB-5/5671")],
}
print("--- FIELD COVERAGE (E=evidence_required内, I=item/pass/trigger内才有, X=全行皆无) ---")
cov = {"E": 0, "I": 0, "X": 0}; gaps = []
for pid, fields in SPEC.items():
    r = P[pid]; rest = r["item"] + r["pass"] + r["trigger"]
    cells = []
    for fname, kws, srcnote in fields:
        if any(k in r["evidence"] for k in kws): tag = "E"
        elif any(k in rest for k in kws): tag = "I"
        else: tag = "X"
        cov[tag] += 1; cells.append(f"{fname}[{tag}]")
        if tag != "E": gaps.append((pid, fname, tag, srcnote))
    print(f"{pid} {' '.join(cells)}")
print(f"field_coverage total={sum(cov.values())} in_evidence={cov['E']} "
      f"only_item/pass/trigger={cov['I']} missing_everywhere={cov['X']}")
for pid, fname, tag, srcnote in gaps:
    print(f"GAP {pid} {fname} tag={tag} src={srcnote}")
chk("C08 field spec covers all 11 P rows", set(SPEC) == set(P),
    f"spec_fields={sum(cov.values())}")
# specific, source-backed gap findings (each asserted from the computed gaps)
gset = {(p, f) for p, f, _, _ in gaps}
if ("P01", "逐日表") in gset and ("P01", "双源计数") in gset and ("P01", "schema") in gset:
    find("F03", "P01 evidence缺E01三字段: 逐日表/双源计数/schema仅靠'快照文件+hash+行数/键集',"
                "而P10逐日对账、P09 schema比对的基准正出自P01快照,链上证据要求未点名")
if ("P01", "ann_202611快照") in gset:
    find("F04", "P01无ann_202611快照字段(5666 E01-5);5671已改判线上无11月资产、出现即溢出新建,"
                "但P09 trigger仍写'必要时RB恢复11月'与5671不一致(无11月线上件可恢复)")
if ("P06", "12-07>=106") in gset or ("P07", "双源差<2%量化") in gset:
    find("F05", "阈值只引用不内嵌: P06的E04阈值(12-06 0~数行/12-07>=106/106~189)与P07双源差<2%"
                "均未写进evidence/pass,执行时须回查5661原文,模板自含性缺口")
if ("P09", "ei_time/type空不对称口径") in gset:
    find("F06", "P09'空=0'口径未限定列: 5666实测ei_time空8303=cninfo行数、type_name空8303为正常不对称,"
                "若按全列空=0判必误杀;E07原义仅notice_date无空,模板须注明")
if ("P11", "回滚须另行批准") in gset:
    find("F07", "P11缺5666 RB'回滚须另行批准'字段与复验四字段(行数/逐日/键集hash/全行hash)点名,"
                "TRACE_FIELDS亦无approver字段")
if ("P02", "北京19:00日常窗") in gset:
    find("F08", "P02只判'两workflow均不在跑',E11的北京19:00日常窗时间字段未进evidence/pass,"
                "临窗dispatch仍可过P02")
if ("P08", "键定义[art_code,code]") in gset:
    find("F09", "P08未点名去重键[art_code,code]、总行数>=16389仅由子集+重复=0隐含,evidence未单列")

# --- threshold / baseline consistency (numbers extracted, not asserted from memory) ---
all5701 = "".join(r["item"] + r["evidence"] + r["pass"] + r["trigger"] for r in P.values())
chk("C09 baseline 16389 present, stale 16643 absent in 5701 rows",
    "16389" in all5701 and "16643" not in all5701,
    f"16389_count={all5701.count('16389')} 16643_count={all5701.count('16643')}")
chk("C10 E03 threshold >=1000 and 10列 and dup/empty zeros preserved",
    ">=1000" in P["P06"]["pass"] and "10列" in P["P09"]["pass"]
    and "重复=0" in P["P08"]["pass"])
chk("C11 inputs frozen values match 5661 exact input",
    all(s in P["P03"]["item"] for s in ("2026-12-01", "2026-12-07", "force=0"))
    and "start=2026-12-01" in src5661)
chk("C12 E06/E10 revised baseline is dispatch-time online value, P05 wording keeps both anchors",
    "dispatch前线上基准" in P["P05"]["item"] and "16389" in P["P05"]["pass"],
    "note: literal 16389 is 5671 time-point; P01 re-download must refresh it")
find("F10", "P05 pass字面锚16389与item'dispatch前线上基准'双锚: 线上若已被日常爬取更新,"
            "字面16389即过期,执行时以P01重算值为准(5671明说快照有时效),模板未写优先级")
# stricter-than-E checks
chk("C13 P09 stricter than E07 (12月外=0 vs E07逐条说明可过)",
    "12月外=0" in P["P09"]["pass"] and "逐条说明" in E["E07"])
find("F11", "P09比E07严: E07允许12月外逐条说明,P09 pass要求12月外=0——方向安全但属判据收紧,须知情")
# structural: one free-text actual_value for multi-field rows
chk("C14 execution fields uniform ROW_FIELDS, no per-row actual subfields",
    ROW_FIELDS == ["verdict", "actual_value", "evidence_ref", "checked_at", "checker"]
    and len(TRACE_FIELDS) == 7, f"row_fields={ROW_FIELDS} trace_fields={len(TRACE_FIELDS)}")
find("F12", "结构缺口: 11行共用单actual_value自由文本,P06(7日计数)/P09(schema+空+溢出+资产清单)等"
            "多字段行无结构化子字段,机检只能查非空、查不了逐字段齐全")
chk("C15 no dispatch/backfill/release in template rows (E12 HOLD preserved in source)",
    "HOLD 0/30" in src5701 and "dispatch_allowed" in src5701)

print("--- INCONSISTENCY / GAP LIST ---")
for fid, text in findings: print(f"{fid} {text}")
fails = [c for c in checks if not c[1]]
print(f"SUMMARY checks={len(checks)} pass={len(checks)-len(fails)} fail={len(fails)} "
      f"matrix_rows=11 E=12 orphan_E={orphan_e} orphan_P={orphan_p} "
      f"fields={sum(cov.values())} in_evidence={cov['E']} item_only={cov['I']} "
      f"missing={cov['X']} findings={len(findings)} formal_pass=0")
print("UNVERIFIED: 5691/5686/5681/5676_task本地无目录,E判据源以5661原版+5666清单+5671改版为准;"
      "5696/5701的P01-P11逐字表述系重构未核实;线上当前行数/逐日表未联网核实,16389为5671时点值。")
raise SystemExit(1 if fails else 0)

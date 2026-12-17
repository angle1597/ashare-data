# 5711: 632 checklist 12-gap (5706 F01-F12) fix TEMPLATE copy + machine-check rerun.
# Template only: no dispatch, no backfill, no network, no repo push, no TODO edit.
# Sources (read via PAT get-file before writing, embedded for self-contained rerun):
#   5706_task/report.md+output.txt: F01-F12, SPEC 54 fields, coverage 14/22/18.
#   5701_task/run.py ROWS P01-P11 + TRACE_FIELDS (7), blank all-pending NO-GO.
# Fix is a COPY: original rows kept verbatim below as negative baseline; the
# fixed copy adds fields/orphan disposition only. Nothing here is execution
# evidence; synthetic fills are labelled SYNTHETIC.
import copy, re

# --- original 5701 rows, verbatim (id,phase,deps,item,evidence,pass,trigger) ---
ORIG_ROWS = [
 ("P01","pre",[],"dispatch前重下线上快照并重算16389口径基准(E01改版)",
  "快照文件+hash+重算行数/键集记录","快照成功且基准口径=线上16389、hash漂移已解释",
  "快照失败/hash漂移未解释->NO-GO,不dispatch"),
 ("P02","pre",["P01"],"执行窗无并发:日常crawl-ann/backfill-ann均不在跑(E11)",
  "执行窗workflow运行列表截图/日志时间戳","两workflow均不在跑",
  "有并发->推迟,不dispatch"),
 ("P03","pre",["P01","P02"],"dispatch inputs复核 start=2026-12-01/end=2026-12-07/date空/force=0",
  "dispatch inputs逐字段记录","四字段与冻结值逐字一致",
  "inputs不符->NO-GO,不dispatch"),
 ("P04","post",["P03"],"dispatch后日志7天fetch齐全且无fail:/retry:(E02,403/429立停)",
  "run日志全文+7天fetch行清单","7天齐全且fail:/retry:计数=0",
  "出现fail/retry->停验收,记录,不判过"),
 ("P05","post",["P04"],"upsert日志行数闸 N>=dispatch前线上基准(E10)",
  "upsert日志N值+P01基准值","N>=P01线上基准(16389口径)",
  "N<基准->疑clobber,立即停后续,触发RB回滚"),
 ("P06","post",["P05"],"notice_date逐日量级12-01~05各>=1000,12-06/07按E04判",
  "逐日notice_date计数表","12-01~05各>=1000且12-06/07符合E04",
  "量级不达->不过,停搬运/classify"),
 ("P07","post",["P05"],"双源齐全12-01~05 em/cninfo均>0量级接近(E05)",
  "逐日双源计数表","12-01~05 em/cninfo均>0且量级接近",
  "单源缺失->不过,停后续"),
 ("P08","post",["P05"],"旧键集(线上16389键)为新键集子集且重复=0(E06)",
  "旧/新键集差集与重复计数","旧键集⊆新键集且重复=0",
  "非子集->立即停,触发RB回滚评估"),
 ("P09","post",["P05"],"schema10列全等/notice无空/无12月外(E07)+仅ann_202612发布(E09,11月出现即停)",
  "schema比对+空值/月份溢出计数+发布资产清单","10列全等、空=0、12月外=0、仅ann_202612",
  "溢出/11月新建->停下核对,必要时RB恢复11月"),
 ("P10","post",["P05"],"12-08~17逐日不减少,增加逐条对账(E08线上逐日表)",
  "12-08~17逐日计数新旧对照表","逐日不减少且增加逐条可对账",
  "逐日减少->不过,触发RB回滚评估"),
 ("P11","rollback",["P05","P08","P10"],"回滚决策与复验:RB触发时以P01快照clobber恢复并重下全等复验,原因未明禁重试",
  "回滚留痕表(见TRACE_FIELDS)+重下复验比对","未触发=记未触发;触发=恢复后重下全等",
  "复验不全等->保持停机,不重试dispatch"),
]
ORIG_TRACE = ["triggered_by","triggered_at","trigger_reason","action_taken",
              "snapshot_ref","reverify_result","retry_allowed"]

# --- fixed template copy: P01-P11 patched + P12 (E12) ; source_ref labels
#     orphan rows; subfields = structured actual_* keys (F12) ---
# (id,phase,deps,source_ref,item,evidence_required,pass_criterion,trigger,subfields)
FIXED_ROWS = [
 ("P01","pre",[],"E01(5671改版)",
  "dispatch前重下线上快照并重算基准(E01改版;16389为5671时点值)",
  "快照文件+文件hash/键集hash/全行hash(三类hash分列)+重算行数+逐日表+双源计数+schema(10列列名/顺序)+键集记录+ann_202611资产清单核查(预期不存在,11月出现即溢出)+基准16389时点参照",
  "快照成功且P01重算基准已记录(优先级:P01重算值>字面16389)、hash漂移已解释、ann_202611不存在",
  "快照失败/hash漂移未解释/ann_202611出现->NO-GO,不dispatch",
  ["snapshot_ref","file_hash","keyset_hash","fullrow_hash","row_count",
   "daily_table_ref","dual_source_counts","schema_cols","ann_202611_present"]),
 ("P02","pre",["P01"],"E11",
  "执行窗无并发且避开北京19:00日常窗:crawl-ann/backfill-ann均不在跑(E11)",
  "crawl-ann运行状态+backfill-ann运行状态+workflow运行列表截图/日志时间戳+计划dispatch北京时间+距北京19:00日常窗分钟数(窗口时长未核实,须显式记录不得临窗)",
  "两workflow均不在跑且计划时刻不临北京19:00日常窗(checked_at含北京时间)",
  "有并发或临19:00日常窗->推迟,不dispatch",
  ["crawl_ann_running","backfill_ann_running","planned_at_beijing",
   "minutes_to_1900_window"]),
 ("P03","pre",["P01","P02"],"非E:5661确切inputs(孤儿行处置:保留并标注,不得计作E覆盖)",
  "dispatch inputs复核 start=2026-12-01/end=2026-12-07/date空/force=0",
  "dispatch inputs逐字段记录:start=2026-12-01、end=2026-12-07、date空、force=0",
  "四字段与冻结值逐字一致",
  "inputs不符->NO-GO,不dispatch",
  ["start","end","date","force"]),
 ("P04","post",["P03"],"E02",
  "dispatch后日志7天fetch齐全且无fail:/retry:(E02,403/429立停)",
  "run日志全文+7天fetch行清单+fail:计数+retry:计数+403/429计数",
  "7天齐全且fail:=0、retry:=0、403/429=0",
  "出现fail/retry/403/429->停验收,记录,不判过",
  ["fetch_days","fail_count","retry_count","http_403_429_count"]),
 ("P05","post",["P04"],"E10(5671改版)",
  "upsert日志行数闸 N>=dispatch前线上基准(E10)",
  "upsert日志N值+P01重算基准值+字面16389时点参照+N>=基准判定(优先级:P01重算基准为准,字面16389仅5671时点参照,二者不符以P01为准并解释)",
  "N>=P01重算基准(16389为5671时点参照;优先级已按P01重算值判定)",
  "N<P01重算基准->疑clobber,立即停后续,触发RB回滚",
  ["upsert_n","p01_baseline","literal_16389_ref","n_ge_baseline"]),
 ("P06","post",["P05"],"E03+E04",
  "notice_date逐日量级12-01~05各>=1000(E03),12-06/07按E04判",
  "逐日notice_date计数表(12-01~07逐日值)+12-01~05各>=1000判定+12-06周日0~数行(上限原文未核实,记录实值)+12-07>=106且量级106~189判定",
  "12-01~05各>=1000(E03)且12-06周日0~数行、12-07>=106且在106~189量级(E04)",
  "量级不达->不过,停搬运/classify",
  ["d1201","d1202","d1203","d1204","d1205","d1206","d1207"]),
 ("P07","post",["P05"],"E05",
  "双源齐全12-01~05 em/cninfo均>0量级接近(E05)",
  "逐日双源计数表+em逐日值+cninfo逐日值+双源差<2%逐日量化值",
  "12-01~05 em>0、cninfo>0且双源差<2%",
  "单源缺失或双源差>=2%->不过,停后续",
  ["em_daily","cninfo_daily","dual_diff_pct_daily"]),
 ("P08","post",["P05"],"E06(5671改版)",
  "旧键集(线上16389键,5671时点)为新键集子集且重复=0(E06)",
  "旧键集16389(5671时点)键集+去重键[art_code,code]定义+旧/新键集差集+重复计数+总行数+总行数>=P01重算基准(16389时点参照)判定",
  "键[art_code,code]下旧键集⊆新键集、重复=0、总行数>=P01重算基准",
  "非子集/重复>0/总行数<基准->立即停,触发RB回滚评估",
  ["dedup_key","subset_diff_count","dup_count","total_rows"]),
 ("P09","post",["P05"],"E07+E09",
  "schema10列全等/notice_date无空/无12月外(E07)+仅ann_202612发布(E09,11月出现即停);12月外=0为严于E07逐条说明的收紧,须知情确认(strictness_ack)",
  "schema比对(10列列名/顺序逐列)+notice_date空计数(空=0仅限notice_date列)+ei_time/type_name空计数(正常不对称,5666实测空8303=cninfo行数,不单独判fail)+12月外计数+发布资产清单(仅ann_202612,ann_202611(11月)出现即停)+strictness_ack知情确认",
  "10列列名/顺序全等、notice_date空=0(仅限该列)、ei_time/type_name空不对称已记录、12月外=0(收紧知情)、仅ann_202612",
  "溢出/11月新建->停下核对,不恢复11月(线上无11月件,5671改判),不dispatch后续",
  ["schema_cols","notice_date_empty","ei_time_empty","type_name_empty",
   "outside_dec_count","asset_list","strictness_ack"]),
 ("P10","post",["P05"],"E08(5671改版)",
  "12-08~17逐日不减少,增加逐条对账(E08线上逐日表)",
  "12-08~17逐日计数新旧对照表+P01线上逐日基准值(5671例12-15=3318,执行时以P01重算逐日表为准)+逐日不减少判定+增加逐条对账清单",
  "逐日不减少且增加逐条可对账(基准=P01重算逐日表)",
  "逐日减少->不过,触发RB回滚评估",
  ["daily_old","daily_new","decrease_days","increase_reconciled"]),
 ("P11","rollback",["P05","P08","P10"],"非E:5666 RB清单(孤儿行处置:保留并标注,不得计作E覆盖)",
  "回滚决策与复验:RB触发时以P01快照clobber恢复并重下全等复验,回滚须另行批准,原因未明禁重试;11月无恢复分支(线上无11月件)",
  "回滚留痕表(含approver/approval_ref)+重下复验比对四字段:行数/逐日表/键集hash/全行hash+回滚须另行批准记录+原因未明禁重试确认+11月资产不存在确认(无恢复分支)",
  "未触发=记未触发;触发=批准齐全且恢复后复验四字段全等",
  "复验不全等或无批准->保持停机,不回滚、不重试dispatch",
  ["approver","approval_ref","reverify_rows","reverify_daily",
   "reverify_keyset_hash","reverify_fullrow_hash"]),
 ("P12","post",["P09","P10"],"E12(孤儿判据处置:新增逐项留痕行)",
  "raw只验收、632 HOLD不解除(E12):验收通过不解除HOLD、不转classify/纸面入账",
  "HOLD台账记录(632纸面0/30不变)+raw验收范围声明+未触发classify/入账确认",
  "HOLD 0/30不变且无classify/纸面入账动作",
  "出现解除HOLD/classify/入账动作->停,记fail,不后续",
  ["hold_ledger_ref","hold_count","classify_action"]),
]
FIXED_TRACE = ORIG_TRACE + ["approver", "approval_ref",
                            "reverify_rows", "reverify_daily",
                            "reverify_keyset_hash", "reverify_fullrow_hash"]

# 5706 SPEC verbatim in structure: 54 fields (field, keywords, source)
SPEC = {
 "P01": [("快照文件",["快照文件"],"E01"),("行数",["行数"],"E01"),
         ("逐日表",["逐日"],"E01"),("双源计数",["双源"],"E01"),
         ("schema",["schema"],"E01"),("键集hash",["键集"],"E01"),
         ("hash类型(文件/键集/全行)",["全行"],"5666 E01"),
         ("ann_202611快照",["202611","11月"],"5666 E01-5/5671改判"),
         ("基准16389",["16389"],"5671改版")],
 "P02": [("crawl-ann不在跑",["crawl-ann"],"E11"),("backfill-ann不在跑",["backfill-ann"],"E11"),
         ("北京19:00日常窗",["19:00"],"E11/5661")],
 "P03": [("start=2026-12-01",["2026-12-01"],"5661 inputs"),("end=2026-12-07",["2026-12-07"],"5661"),
         ("date空",["date空"],"5661"),("force=0",["force=0"],"5661")],
 "P04": [("7天fetch清单",["7天"],"E02"),("fail:计数",["fail:"],"E02"),
         ("retry:计数",["retry:"],"E02"),("403/429计数",["403","429"],"E02纪律")],
 "P05": [("upsert日志N",["N"],"E10"),("基准16389",["16389"],"5671改版"),
         ("N>=基准",[">="],"E10")],
 "P06": [("逐日notice_date计数",["逐日","notice_date"],"E03/E04"),
         ("12-01~05各>=1000",[">=1000"],"E03"),
         ("12-06周日0~数行",["0~","周日"],"E04"),
         ("12-07>=106",["106"],"E04"),("12-07量级106~189",["189"],"E04")],
 "P07": [("逐日双源计数",["双源"],"E05"),("em>0",["em"],"E05"),
         ("cninfo>0",["cninfo"],"E05"),("双源差<2%量化",["2%"],"5661 E05")],
 "P08": [("旧键集16389",["16389"],"E06/5671"),("子集差集",["差集","⊆"],"E06"),
         ("重复=0",["重复"],"E06"),("键定义[art_code,code]",["art_code"],"E06"),
         ("总行数>=16389",["总行数","总"],"E06")],
 "P09": [("schema10列",["10列","schema"],"E07"),("列名/顺序",["列名","顺序"],"E07"),
         ("notice_date无空",["空"],"E07"),("无12月外",["12月外"],"E07"),
         ("仅ann_202612",["ann_202612"],"E09"),("ann_202611出现即停",["11月"],"E09/5671"),
         ("ei_time/type空不对称口径",["ei_time"],"5666")],
 "P10": [("12-08~17逐日新旧对照",["逐日","对照"],"E08"),
         ("逐日不减少",["不减少"],"E08"),("增加逐条对账",["逐条对账","对账"],"E08"),
         ("线上逐日基准值(12-15=3318等)",["3318","3,318"],"5671改版")],
 "P11": [("回滚留痕表",["留痕"],"5666 RB"),("重下复验比对",["复验"],"5666 RB"),
         ("复验四字段行数/逐日/键集/全行hash",["全行"],"5666 RB-4"),
         ("回滚须另行批准",["批准"],"5666 RB-3"),("原因未明禁重试",["禁重试"],"5666 RB"),
         ("11月恢复分支",["11月"],"5666 RB-5/5671")],
}

def to_tpl(rows, trace_fields, fixed):
    out = []
    for r in rows:
        if fixed:
            pid, phase, deps, src, item, ev, crit, trig, subs = r
        else:
            pid, phase, deps, item, ev, crit, trig = r
            src, subs = "", []
        out.append({"id": pid, "phase": phase, "deps": list(deps),
                    "source_ref": src, "item": item, "evidence_required": ev,
                    "pass_criterion": crit, "rollback_trigger": trig,
                    "subfields": list(subs),
                    "verdict": "pending", "actual_value": "",
                    "actual_subfields": {s: "" for s in subs},
                    "evidence_ref": "", "checked_at": "", "checker": ""})
    trace = {f: "" for f in trace_fields}
    trace["retry_allowed"] = False
    return {"rows": out, "rollback_trace": trace,
            "hold_632": "HOLD 0/30 (E12 raw验收不解除)"}

def detect_gaps(tpl):
    """F01-F12 detectors (5706 findings operationalised). Returns sorted list."""
    P = {r["id"]: r for r in tpl["rows"]}
    def txt(pid):  # item+evidence+pass+trigger+source
        r = P.get(pid)
        return "" if r is None else (r["item"] + r["evidence_required"]
               + r["pass_criterion"] + r["rollback_trigger"] + r["source_ref"])
    gaps = []
    cited = sorted({e for r in tpl["rows"]
                    for e in re.findall(r"E\d\d", r["item"])})
    if "E03" not in P["P06"]["item"] or "E12" not in cited:
        gaps.append("F01")  # orphan E03/E12
    orphan_unexplained = [r["id"] for r in tpl["rows"]
                          if not re.findall(r"E\d\d", r["item"])
                          and "非E" not in r["source_ref"]]
    if orphan_unexplained:
        gaps.append("F02")  # orphan P rows without disposition label
    if any(k not in P["P01"]["evidence_required"] for k in ("逐日", "双源", "schema")):
        gaps.append("F03")
    if "202611" not in txt("P01") or "RB恢复11月" in txt("P09"):
        gaps.append("F04")
    evpass = lambda pid: P[pid]["evidence_required"] + P[pid]["pass_criterion"]
    if any(k not in evpass("P06") for k in ("106", "189")) or "2%" not in evpass("P07"):
        gaps.append("F05")
    if "空=0" in P["P09"]["pass_criterion"] and (
            "仅限notice_date" not in txt("P09") or "ei_time" not in txt("P09")):
        gaps.append("F06")
    if ("批准" not in txt("P11") or "全行" not in txt("P11")
            or "approver" not in tpl["rollback_trace"]):
        gaps.append("F07")
    if "19:00" not in evpass("P02"):
        gaps.append("F08")
    if "art_code" not in txt("P08") or "总行数" not in txt("P08"):
        gaps.append("F09")
    if "16389" in P["P05"]["pass_criterion"] and "优先级" not in txt("P05"):
        gaps.append("F10")
    if "12月外=0" in P["P09"]["pass_criterion"] and "收紧" not in txt("P09"):
        gaps.append("F11")
    if any(len(r["subfields"]) < 2 for r in tpl["rows"]):
        gaps.append("F12")
    return gaps

def coverage(tpl):
    P = {r["id"]: r for r in tpl["rows"]}
    cov = {"E": 0, "I": 0, "X": 0}
    for pid, fields in SPEC.items():
        r = P[pid]
        rest = r["item"] + r["pass_criterion"] + r["rollback_trigger"]
        for _fname, kws, _src in fields:
            if any(k in r["evidence_required"] for k in kws): cov["E"] += 1
            elif any(k in rest for k in kws): cov["I"] += 1
            else: cov["X"] += 1
    return cov

def validate(tpl):
    errs, rows = [], tpl["rows"]
    ids = [r["id"] for r in rows]; pos = {x: i for i, x in enumerate(ids)}
    for r in rows:
        for f in ("item", "evidence_required", "pass_criterion",
                  "rollback_trigger", "source_ref"):
            if not str(r.get(f, "")).strip():
                errs.append(f"{r['id']} empty {f}")
        if r["verdict"] in ("pass", "fail"):
            for f in ("evidence_ref", "checked_at", "checker"):
                if not str(r.get(f, "")).strip():
                    errs.append(f"{r['id']} {r['verdict']} without {f}")
            for s in r["subfields"]:
                if not str(r["actual_subfields"].get(s, "")).strip():
                    errs.append(f"{r['id']} {r['verdict']} without subfield {s}")
        if r["verdict"] == "pass":
            by = {x["id"]: x for x in rows}
            for d in r["deps"]:
                if by[d]["verdict"] != "pass":
                    errs.append(f"{r['id']} pass but dep {d}={by[d]['verdict']}")
    failed = [r["id"] for r in rows if r["verdict"] == "fail"]
    if failed:
        for f, v in tpl["rollback_trace"].items():
            if f != "retry_allowed" and not str(v).strip():
                errs.append(f"fail {failed} but rollback_trace.{f} empty")
    if tpl["rollback_trace"].get("retry_allowed") is not False:
        errs.append("retry_allowed must be False (原因未明禁重试)")
    return errs

def fill(tpl, pid, verdict):
    r = next(x for x in tpl["rows"] if x["id"] == pid)
    r.update(verdict=verdict, evidence_ref=f"dryrun://{pid}",
             checked_at="DRYRUN", checker="SYNTHETIC",
             actual_value=f"SYNTHETIC-{pid}")
    r["actual_subfields"] = {s: f"SYNTHETIC-{s}" for s in r["subfields"]}

checks = []
def chk(name, ok, detail=""):
    checks.append((name, bool(ok)))
    print(f"{'OK ' if ok else 'FAIL'} {name} {detail}")

orig = to_tpl(ORIG_ROWS, ORIG_TRACE, fixed=False)
fixed = to_tpl(FIXED_ROWS, FIXED_TRACE, fixed=True)

# --- baseline reproduction: detectors must find all 12 on the original ---
orig_gaps = detect_gaps(orig)
orig_cov = coverage(orig)
print(f"ORIGINAL gaps={orig_gaps} coverage={orig_cov} spec_fields="
      f"{sum(len(v) for v in SPEC.values())}")
chk("C01 original 5701 template reproduces 5706 F01-F12 (12/12)",
    orig_gaps == [f"F{i:02d}" for i in range(1, 13)], f"gaps={orig_gaps}")
chk("C02 original coverage matches 5706 (54=14 evidence/22 item-only/18 missing)",
    orig_cov == {"E": 14, "I": 22, "X": 18}, f"coverage={orig_cov}")

# --- fixed copy: gaps cleared, coverage full, orphans disposed ---
fixed_gaps = detect_gaps(fixed)
fixed_cov = coverage(fixed)
cited = sorted({e for r in fixed["rows"] for e in re.findall(r"E\d\d", r["item"])})
orphan_e = [f"E{i:02d}" for i in range(1, 13) if f"E{i:02d}" not in cited]
labelled = [r["id"] for r in fixed["rows"] if "非E" in r["source_ref"]]
print(f"FIXED gaps={fixed_gaps} coverage={fixed_cov} rows={len(fixed['rows'])} "
      f"cited_E={cited} orphan_E={orphan_e} nonE_labelled={labelled} "
      f"subfields_total={sum(len(r['subfields']) for r in fixed['rows'])} "
      f"trace_fields={len(FIXED_TRACE)}")
chk("C03 fixed copy clears F01-F12 (0 gaps)", fixed_gaps == [], f"gaps={fixed_gaps}")
chk("C04 fixed coverage 54/54 in evidence_required",
    fixed_cov == {"E": 54, "I": 0, "X": 0}, f"coverage={fixed_cov}")
chk("C05 orphan E disposed: E03 cited by P06, E12 has P12 row, orphan_E=[]",
    orphan_e == [] and "E03" in fixed["rows"][5]["item"]
    and fixed["rows"][-1]["id"] == "P12", f"orphan_E={orphan_e}")
chk("C06 orphan P disposed: P03/P11 labelled non-E source, retained not deleted",
    labelled == ["P03", "P11"], f"labelled={labelled}")
chk("C07 stale 16643 absent, 16389 only as 5671 time-point ref w/ P01 priority",
    "16643" not in str(FIXED_ROWS)
    and "优先级:P01重算" in fixed["rows"][4]["evidence_required"])
chk("C08 P09 empty=0 scoped to notice_date, ei_time asymmetry recorded",
    "仅限notice_date" in fixed["rows"][8]["evidence_required"]
    and "ei_time" in fixed["rows"][8]["evidence_required"]
    and "RB恢复11月" not in str(FIXED_ROWS))
chk("C09 trace adds approver/approval + reverify 4 fields, retry_allowed=False",
    all(k in FIXED_TRACE for k in ("approver", "approval_ref", "reverify_rows",
        "reverify_daily", "reverify_keyset_hash", "reverify_fullrow_hash"))
    and fixed["rollback_trace"]["retry_allowed"] is False,
    f"trace_fields={len(FIXED_TRACE)} (orig {len(ORIG_TRACE)})")

# --- blank fixed template still NO-GO; synthetic fills only in-sim ---
blank_errs = validate(fixed)
dispatch = all(r["verdict"] == "pass" for r in fixed["rows"][:3])
chk("C10 blank fixed template validates, all pending => dispatch NO-GO",
    blank_errs == [] and not dispatch
    and all(r["verdict"] == "pending" for r in fixed["rows"]),
    f"errors={blank_errs} dispatch={dispatch}")
sim = copy.deepcopy(fixed)
for pid in ("P01", "P02", "P03"): fill(sim, pid, "pass")
chk("C11 synthetic P01-P03 pass (subfields filled) validates in-sim only",
    validate(sim) == [], f"errors={validate(sim)}")
bad = copy.deepcopy(fixed); fill(bad, "P01", "pass")
bad["rows"][0]["actual_subfields"]["daily_table_ref"] = ""
chk("C12 pass with empty structured subfield rejected (F12 enforcement)",
    any("subfield daily_table_ref" in e for e in validate(bad)),
    f"errors={validate(bad)}")
bad2 = copy.deepcopy(fixed); bad2["rollback_trace"]["retry_allowed"] = True
chk("C13 retry_allowed=True rejected", validate(bad2) != [],
    f"errors={validate(bad2)}")

# --- negative controls: revert each fix one at a time, detector must fire ---
def mut(fn):
    t = copy.deepcopy(fixed); fn(t); return detect_gaps(t)
def row(t, pid): return next(r for r in t["rows"] if r["id"] == pid)
NEG = [
 ("F01", lambda t: t["rows"].pop()),                                   # drop P12/E12
 ("F02", lambda t: row(t, "P03").update(source_ref="")),
 ("F03", lambda t: row(t, "P01").update(evidence_required="快照文件+hash+行数/键集")),
 ("F04", lambda t: row(t, "P09").update(rollback_trigger="溢出->必要时RB恢复11月")),
 ("F05", lambda t: row(t, "P07").update(evidence_required="逐日双源计数表",
                                        pass_criterion="em/cninfo均>0")),
 ("F06", lambda t: row(t, "P09").update(
     evidence_required="schema比对+空值计数", item="schema(E07)",
     pass_criterion="10列全等、空=0、12月外=0、仅ann_202612",
     source_ref="E07+E09 收紧")),
 ("F07", lambda t: t["rollback_trace"].pop("approver")),
 ("F08", lambda t: row(t, "P02").update(
     evidence_required="workflow运行列表", pass_criterion="两workflow均不在跑",
     item="执行窗无并发(E11)")),
 ("F09", lambda t: row(t, "P08").update(evidence_required="差集与重复计数",
                                        item="旧键集子集(E06)",
                                        pass_criterion="旧键集⊆新键集且重复=0")),
 ("F10", lambda t: row(t, "P05").update(evidence_required="upsert日志N值",
                                        pass_criterion="N>=16389")),
 ("F11", lambda t: row(t, "P09").update(source_ref="E07+E09",
                                        item="schema(E07)",
                                        evidence_required="仅限notice_date空=0 ei_time不对称",
                                        pass_criterion="10列全等、notice_date空=0、12月外=0、仅ann_202612")),
 ("F12", lambda t: row(t, "P06").update(subfields=[])),
]
neg_ok = 0
for fid, fn in NEG:
    got = mut(fn)
    ok = fid in got
    neg_ok += ok
    print(f"{'OK ' if ok else 'FAIL'} NEG {fid} revert detected gaps={got}")
chk("C14 negative controls 12/12 single-fix reverts still detected",
    neg_ok == 12, f"neg_ok={neg_ok}/12")

print("--- FIXED TEMPLATE COPY (blank, fill at execution only) ---")
for r in fixed["rows"]:
    print(f"{r['id']} {r['phase']} deps={'+'.join(r['deps']) or '-'} "
          f"source={r['source_ref']} | {r['item']} | evidence: "
          f"{r['evidence_required']} | pass: {r['pass_criterion']} | "
          f"subfields={','.join(r['subfields'])} | verdict=pending | "
          f"trigger: {r['rollback_trigger']}")
print(f"TRACE_FIELDS_FIXED={','.join(FIXED_TRACE)} retry_allowed=False")
fails = [c for c in checks if not c[1]]
print(f"SUMMARY checks={len(checks)} pass={len(checks)-len(fails)} fail={len(fails)} "
      f"orig_gaps=12 fixed_gaps={len(fixed_gaps)} neg_controls={neg_ok}/12 "
      f"spec_fields=54 orig_coverage=E{orig_cov['E']}/I{orig_cov['I']}/X{orig_cov['X']} "
      f"fixed_coverage=E{fixed_cov['E']}/I{fixed_cov['I']}/X{fixed_cov['X']} "
      f"rows={len(fixed['rows'])} subfields="
      f"{sum(len(r['subfields']) for r in fixed['rows'])} "
      f"trace_fields={len(FIXED_TRACE)} formal_pass=0")
print("UNVERIFIED: P01-P11 wording inherited 5696/5701 reconstruction (5691原文未核实); "
      "12-06 '0~数行'上限、北京19:00日常窗时长、线上当前行数/逐日表未核实"
      "(16389/3318为5671时点值,执行时以P01重算为准);固定副本未经执行时实证,"
      "是否采纳替换5701模板不在本项范围。")
raise SystemExit(1 if fails else 0)

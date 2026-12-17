# 5736: 632 residual-6 (5731 PEND01/03/05/08/09/11) template-copy supplement + 5711-style machine-check rerun.
# Template only: no dispatch, no backfill, no adoption, no network, no repo push, no TODO edit.
# Sources pulled via PAT get-file 2026-12-17 (status 200 each):
#   research/helper/5731_task/report.md 4851B sha256=8828b0f41d7f6f680e38d63876c654c19b4c9715ed92ad0c390813d5740fc0bb
#   research/helper/5731_task/output.txt 5213B sha256=6b792a58b490a4fef003e6008e35a0bc1cfe85675d4bf3e09cd7d0de560464bd
#   research/helper/5711_task/report.md 5555B sha256=93337ed4ee3886c62b416d20268ee362125ae96f34445ce41c73fa08e1ad4899
#   research/helper/5711_task/run.py 25559B sha256=a540c03659352ecedc91d0f07e7081540483655fc563b1b727cb623655bb9297
#   research/helper/5711_task/output.txt 9667B sha256=5db62d72c621e4d40bd41c9c34cea7ef0d46c3b53866a4c87b981dcc1de2e4a9
# BASE_ROWS below = 5711 FIXED_ROWS verbatim (extracted programmatically from pulled 5711 run.py).
# Residual-6 verbatim (5731 output PEND lines): PEND01 asset_id/updated_at; PEND03 baseline-changed
# update E06/E08/E10 before dispatch; PEND05 queue state; PEND08 fresh baseline+keyset hash anchor
# at entry; PEND09 approval path/approver defined in advance; PEND11 ann_202611-new disposition approval.
# Synthetic fills labelled SYNTHETIC; nothing here is execution evidence.
import copy
ORIG_TRACE = ["triggered_by","triggered_at","trigger_reason","action_taken","snapshot_ref","reverify_result","retry_allowed"]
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

BASE_ROWS = FIXED_ROWS
BASE_TRACE = FIXED_TRACE

def to_tpl(rows, trace_fields):
    out=[]
    for pid,phase,deps,src,item,ev,crit,trig,subs in rows:
        out.append({"id":pid,"phase":phase,"deps":list(deps),"source_ref":src,"item":item,
          "evidence_required":ev,"pass_criterion":crit,"rollback_trigger":trig,
          "subfields":list(subs),"verdict":"pending","actual_value":"",
          "actual_subfields":{s:"" for s in subs},"evidence_ref":"","checked_at":"","checker":""})
    trace={f:"" for f in trace_fields}; trace["retry_allowed"]=False
    return {"rows":out,"rollback_trace":trace,"hold_632":"HOLD 0/30"}

def build_fixed():
    rows=copy.deepcopy([list(r) for r in BASE_ROWS])
    # tuple fields: 0 id 1 phase 2 deps 3 source 4 item 5 evidence 6 pass 7 trigger 8 subfields
    by={r[0]:r for r in rows}
    # R01 PEND01 -> P01 asset_id/updated_at
    by["P01"][5]+="+新asset_id+updated_at(dispatch前重下线上ann_202612并记新asset_id/updated_at)"
    by["P01"][6]+="、asset_id/updated_at已记录"
    by["P01"][8]+=["asset_id","updated_at"]
    # R03 PEND05 -> P02 queue state
    by["P02"][4]+=";含排队状态核查"
    by["P02"][5]+="+backfill-ann排队状态+crawl-ann排队状态+排队核查时刻(在跑与排队均须查)"
    by["P02"][6]+="、两workflow均不在跑且均不在排队"
    by["P02"][7]="有并发/排队或临19:00日常窗->推迟,不dispatch"
    by["P02"][8]+=["crawl_ann_queued","backfill_ann_queued","queue_checked_at"]
    # R04 PEND08 -> P03 fresh baseline anchor
    by["P03"][2]=["P01","P02","P13"]
    by["P03"][5]+="+录入时新鲜基准行数+新鲜键集hash锚(非5671时点值,录入时刻记录)"
    by["P03"][6]+="、新鲜基准行数与键集hash锚已记录且与P01重算一致"
    by["P03"][8]+=["fresh_baseline_rows","fresh_keyset_hash","anchor_at"]
    # R05+R06 PEND09/PEND11 -> P11 pre-defined approval + ann_202611 disposition approval
    by["P11"][5]+="+回滚批准路径/批准人预先明确记录(dispatch前预先明确批准路径与批准人,含明确时刻)+ann_202611若新建的处置批准记录(处置批准人/批准引用/处置动作)"
    by["P11"][6]+="、批准路径/批准人已预先明确;ann_202611新建时处置批准齐全才处置,无批准即停"
    by["P11"][7]+=";ann_202611新建无处置批准->停,不处置不dispatch后续"
    by["P11"][8]+=["pre_approver","approval_path","approval_defined_at",
                   "ann202611_disposition_approver","ann202611_disposition_approval_ref",
                   "ann202611_disposition_action"]
    # R02 PEND03 -> new pre row P13, gate before P03/dispatch
    rows.append(["P13","pre",["P01"],"5691 PEND03(5731残差补行,非E覆盖)",
      "基准若已变先更新E06/E08/E10基准再dispatch(PEND03)",
      "基准是否已变判定+P01重算基准与旧基准差值+E06基准更新记录+E08基准更新记录+E10基准更新记录+更新完成时刻(均须在dispatch前)",
      "基准未变=记未变;基准已变=E06/E08/E10基准均已更新且更新完成时刻在dispatch前,未更新完不dispatch",
      "基准已变但E06/E08/E10任一未更新->NO-GO,不dispatch",
      ["baseline_changed","e06_baseline_updated_ref","e08_baseline_updated_ref",
       "e10_baseline_updated_ref","baseline_update_completed_at"]])
    trace=BASE_TRACE+["pre_approver","approval_path","ann202611_disposition_approval_ref"]
    return [tuple(r) for r in rows], trace

FIXED2_ROWS, FIXED2_TRACE = build_fixed()

def detect_residual(tpl):
    P={r["id"]:r for r in tpl["rows"]}
    def has(pid,*keys):
        r=P.get(pid); return r is not None and all(k in r["subfields"] for k in keys)
    def txt(pid):
        r=P.get(pid); return "" if r is None else r["item"]+r["evidence_required"]+r["pass_criterion"]+r["rollback_trigger"]+r["source_ref"]
    gaps=[]
    if not (has("P01","asset_id","updated_at") and "asset_id" in txt("P01") and "updated_at" in txt("P01")): gaps.append("R01")
    p13=P.get("P13"); p03=P.get("P03")
    if not (p13 and p13["phase"]=="pre" and has("P13","baseline_changed","e06_baseline_updated_ref","e08_baseline_updated_ref","e10_baseline_updated_ref")
            and all(x in txt("P13") for x in ["E06","E08","E10","先更新","再dispatch"])
            and p03 and "P13" in p03["deps"]): gaps.append("R02")
    if not (has("P02","crawl_ann_queued","backfill_ann_queued","queue_checked_at") and "排队" in txt("P02")): gaps.append("R03")
    if not (has("P03","fresh_baseline_rows","fresh_keyset_hash","anchor_at") and "新鲜基准" in txt("P03") and "键集hash" in txt("P03")): gaps.append("R04")
    if not (has("P11","pre_approver","approval_path","approval_defined_at")
            and all(x in txt("P11") for x in ["批准路径","批准人","预先"])): gaps.append("R05")
    if not (has("P11","ann202611_disposition_approver","ann202611_disposition_approval_ref","ann202611_disposition_action")
            and "ann_202611若新建的处置批准" in txt("P11")): gaps.append("R06")
    return gaps

def validate(tpl):
    errs=[]
    for r in tpl["rows"]:
        if r["verdict"] in ("pass","fail"):
            for s in r["subfields"]:
                if not str(r["actual_subfields"].get(s,"")).strip():
                    errs.append(f"{r['id']} {r['verdict']} without subfield {s}")
    if tpl["rollback_trace"].get("retry_allowed") is not False:
        errs.append("retry_allowed must be False (原因未明禁重试)")
    ids={r["id"] for r in tpl["rows"]}
    for r in tpl["rows"]:
        for d in r["deps"]:
            if d not in ids: errs.append(f"{r['id']} dep {d} missing")
    return errs

def dispatch_go(tpl):
    return all(r["verdict"]=="pass" for r in tpl["rows"] if r["phase"]=="pre")

checks=[]
def ck(name,cond,detail=""):
    checks.append(cond); print(f"{'OK ' if cond else 'FAIL'} {name} {detail}")

base=to_tpl(BASE_ROWS,BASE_TRACE); fixed=to_tpl(FIXED2_ROWS,FIXED2_TRACE)
base_gaps=detect_residual(base); fixed_gaps=detect_residual(fixed)
base_subs=sum(len(r["subfields"]) for r in base["rows"]); fixed_subs=sum(len(r["subfields"]) for r in fixed["rows"])
print(f"BASE(5711) rows={len(base['rows'])} subfields={base_subs} trace={len(BASE_TRACE)} residual_gaps={base_gaps}")
print(f"FIXED2 rows={len(fixed['rows'])} subfields={fixed_subs} trace={len(FIXED2_TRACE)} residual_gaps={fixed_gaps}")
ck("C01 base 5711 copy reproduces 5731 residual-6 (6/6)", base_gaps==["R01","R02","R03","R04","R05","R06"], f"gaps={base_gaps}")
absent=[w for w in ["asset_id","updated_at","排队","新鲜","批准人","预先"] if w not in str(BASE_ROWS)]
ck("C02 base keywords absent (5731 C08)", len(absent)==6, f"absent={absent}")
ck("C03 fixed copy clears residual-6 (0 gaps)", fixed_gaps==[], f"gaps={fixed_gaps}")
p03=[r for r in fixed["rows"] if r["id"]=="P03"][0]; p13=[r for r in fixed["rows"] if r["id"]=="P13"][0]
ck("C04 P13 pre gate added, P03 deps include P13", p13["phase"]=="pre" and p03["deps"]==["P01","P02","P13"], f"P03deps={p03['deps']}")
ck("C05 subfields 59->78 (+19), trace 13->16", (base_subs,fixed_subs,len(BASE_TRACE),len(FIXED2_TRACE))==(59,78,13,16),
   f"base_subs={base_subs} fixed_subs={fixed_subs}")
markers=["19:00","ann_202611","approver","优先级:P01","无恢复分支","notice_date","[art_code,code]","strictness_ack","E12","不得计作E覆盖","双源差<2%","403/429"]
missing=[m for m in markers if m not in str(FIXED2_ROWS)]
ck("C06 5711 markers retained (12/12, no regression)", missing==[], f"missing={missing}")
ck("C07 stale 16643 / RB恢复11月 absent", "16643" not in str(FIXED2_ROWS) and "RB恢复11月" not in str(FIXED2_ROWS))
errs=validate(fixed)
ck("C08 blank fixed template validates, all pending => dispatch NO-GO", errs==[] and not dispatch_go(fixed)
   and all(r["verdict"]=="pending" for r in fixed["rows"]), f"errors={errs} dispatch={dispatch_go(fixed)}")
syn=copy.deepcopy(fixed)
for r in syn["rows"]:
    if r["phase"]=="pre":
        r["verdict"]="pass"; r["actual_subfields"]={s:"SYNTHETIC" for s in r["subfields"]}
ck("C09 synthetic pre pass (subfields filled) validates in-sim only", validate(syn)==[] and dispatch_go(syn), f"errors={validate(syn)}")
bad=copy.deepcopy(syn); bad["rows"][0]["actual_subfields"]["asset_id"]=""
ck("C10 pass with empty asset_id subfield rejected", any("asset_id" in e for e in validate(bad)), f"errors={validate(bad)}")
bad2=copy.deepcopy(fixed); bad2["rollback_trace"]["retry_allowed"]=True
ck("C11 retry_allowed=True rejected", validate(bad2)!=[], f"errors={validate(bad2)}")
# negative controls: revert each residual fix singly
def revert(idx):
    rows=copy.deepcopy([list(r) for r in FIXED2_ROWS]); by={r[0]:r for r in rows}
    if idx==1: by["P01"][8]=[s for s in by["P01"][8] if s not in ("asset_id","updated_at")]
    if idx==2: rows=[r for r in rows if r[0]!="P13"]; by={r[0]:r for r in rows}; by["P03"][2]=["P01","P02"]
    if idx==3: by["P02"][8]=[s for s in by["P02"][8] if "queued" not in s and s!="queue_checked_at"]
    if idx==4: by["P03"][8]=["start","end","date","force"]
    if idx==5: by["P11"][8]=[s for s in by["P11"][8] if s not in ("pre_approver","approval_path","approval_defined_at")]
    if idx==6: by["P11"][8]=[s for s in by["P11"][8] if not s.startswith("ann202611_disposition")]
    return to_tpl([tuple(r) for r in rows],FIXED2_TRACE)
neg_ok=0
for i in range(1,7):
    g=detect_residual(revert(i)); ok=(f"R0{i}" in g); neg_ok+=ok
    print(f"{'OK ' if ok else 'FAIL'} NEG R0{i} revert detected gaps={g}")
ck("C12 negative controls 6/6 single-fix reverts still detected", neg_ok==6, f"neg_ok={neg_ok}/6")
ck("C13 adoption/dispatch remain NO-GO (template only, not adopted)", not dispatch_go(fixed))
print("--- FIXED2 TEMPLATE COPY (blank, fill at execution only) ---")
for r in fixed["rows"]:
    print(f"{r['id']} {r['phase']} deps={'+'.join(r['deps']) or '-'} source={r['source_ref']} | {r['item']} | evidence: {r['evidence_required']} | pass: {r['pass_criterion']} | subfields={','.join(r['subfields'])} | verdict={r['verdict']} | trigger: {r['rollback_trigger']}")
print(f"TRACE_FIELDS_FIXED2={','.join(FIXED2_TRACE)} retry_allowed=False")
print(f"SUMMARY checks={len(checks)} pass={sum(checks)} fail={len(checks)-sum(checks)} base_residual=6 fixed_residual=0 neg_controls=6/6 rows=12->13 subfields=59->78 trace=13->16 adoption=NO-GO dispatch=NO-GO formal_pass=0")
print("UNVERIFIED: A6-2 12-06上限/A6-3 19:00窗长/A6-4 线上当前行数逐日表仍未核实; 残差6补模板未经执行实证、未采纳替换5711模板,采纳仍须另议; 合成填充非执行证据。")

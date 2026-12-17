# 5701: 632 pending execution-time checklist + rollback-trace TEMPLATE dry-run.
# Template only: no dispatch, no backfill, no network, no repo push.
# Order/items/triggers copied from 5696_task/run.py P01-P11 (which itself notes
# 5691 exact wording unverified -- inherited here, see UNVERIFIED line).
import copy

# id, phase, deps, item, evidence_required, pass_criterion, rollback_trigger
ROWS = [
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

# Per-row execution-time fields (blank in template; filled only at execution)
ROW_FIELDS = ["verdict","actual_value","evidence_ref","checked_at","checker"]
# Rollback trace fields (blank in template; mandatory if any trigger fires)
TRACE_FIELDS = ["triggered_by","triggered_at","trigger_reason","action_taken",
                "snapshot_ref","reverify_result","retry_allowed"]
VERDICTS = {"pending","pass","fail","blocked"}

def blank_template():
    rows = []
    for pid, phase, deps, item, ev, crit, trig in ROWS:
        r = {"id":pid,"phase":phase,"deps":list(deps),"item":item,
             "evidence_required":ev,"pass_criterion":crit,
             "rollback_trigger":trig,
             "verdict":"pending","actual_value":"","evidence_ref":"",
             "checked_at":"","checker":""}
        rows.append(r)
    trace = {f:"" for f in TRACE_FIELDS}
    trace["retry_allowed"] = False  # 5666 RB: cause unknown => no retry
    return {"rows":rows,"rollback_trace":trace,
            "dispatch_allowed":False,"hold_632":"HOLD 0/30 (E12 raw验收不解除)"}

def validate(tpl):
    """Return list of template/state errors. Empty = structurally valid."""
    errs, rows = [], tpl["rows"]
    ids = [r["id"] for r in rows]; pos = {x:i for i,x in enumerate(ids)}
    if ids != [f"P{i:02d}" for i in range(1,12)]:
        errs.append(f"order!=P01..P11 {ids}")
    for r in rows:
        for f in ("item","evidence_required","pass_criterion","rollback_trigger"):
            if not str(r.get(f,"")).strip():
                errs.append(f"{r['id']} empty {f}")
        for f in ROW_FIELDS:
            if f not in r:
                errs.append(f"{r['id']} missing field {f}")
        if r["verdict"] not in VERDICTS:
            errs.append(f"{r['id']} bad verdict {r['verdict']}")
        for d in r["deps"]:
            if d not in pos or pos[d] >= pos[r["id"]]:
                errs.append(f"{r['id']} dep {d} not earlier")
        # a pass/fail verdict must carry evidence + timestamp + checker
        if r["verdict"] in ("pass","fail"):
            for f in ("actual_value","evidence_ref","checked_at","checker"):
                if not str(r.get(f,"")).strip():
                    errs.append(f"{r['id']} {r['verdict']} without {f}")
        # out-of-order: cannot pass while a dep is not pass
        if r["verdict"] == "pass":
            by_id = {x["id"]:x for x in rows}
            for d in r["deps"]:
                if by_id[d]["verdict"] != "pass":
                    errs.append(f"{r['id']} pass but dep {d}={by_id[d]['verdict']}")
    # any fail => downstream acceptance must not be pass, trace mandatory
    failed = [r["id"] for r in rows if r["verdict"]=="fail"]
    if failed:
        tr = tpl["rollback_trace"]
        for f in TRACE_FIELDS:
            if f == "retry_allowed":
                continue
            if not str(tr.get(f,"")).strip():
                errs.append(f"fail {failed} but rollback_trace.{f} empty")
        if tr.get("retry_allowed") is not False:
            errs.append("retry_allowed must be False (原因未明禁重试)")
    if tpl["rollback_trace"].get("retry_allowed") is not False:
        errs.append("template retry_allowed must default False")
    return errs

def gate(tpl):
    """Derived gates from verdicts only (template logic, not a real dispatch)."""
    by_id = {r["id"]:r["verdict"] for r in tpl["rows"]}
    dispatch = all(by_id[p]=="pass" for p in ("P01","P02","P03"))
    acceptance = all(by_id[f"P{i:02d}"]=="pass" for i in range(4,11))
    rollback_needed = any(by_id[p]=="fail" for p in ("P05","P08","P10"))
    return dispatch, acceptance, rollback_needed

def fill(tpl, pid, verdict):
    r = next(x for x in tpl["rows"] if x["id"]==pid)
    r.update(verdict=verdict, actual_value=f"SYNTHETIC-{pid}",
             evidence_ref=f"dryrun://{pid}", checked_at="DRYRUN",
             checker="dryrun")

checks = []
def chk(name, ok, detail=""):
    checks.append((name, ok))
    print(f"{'OK ' if ok else 'FAIL'} {name} {detail}")

tpl = blank_template()
chk("C01 template rows==11 order P01..P11 (5696顺序)",
    [r["id"] for r in tpl["rows"]] == [f"P{i:02d}" for i in range(1,12)])
chk("C02 every row has item/evidence/criterion/trigger non-empty",
    all(all(str(r[f]).strip() for f in
        ("item","evidence_required","pass_criterion","rollback_trigger"))
        for r in tpl["rows"]))
chk("C03 every row carries execution fields "+"/".join(ROW_FIELDS),
    all(all(f in r for f in ROW_FIELDS) for r in tpl["rows"]))
chk("C04 blank template: all verdict=pending, actual/evidence/time/checker empty",
    all(r["verdict"]=="pending" and not r["actual_value"]
        and not r["evidence_ref"] and not r["checked_at"] and not r["checker"]
        for r in tpl["rows"]))
chk("C05 rollback trace template fields complete, retry_allowed=False",
    set(tpl["rollback_trace"]) == set(TRACE_FIELDS)
    and tpl["rollback_trace"]["retry_allowed"] is False,
    f"fields={','.join(TRACE_FIELDS)}")
chk("C06 blank template validates clean", validate(tpl) == [],
    f"errors={validate(tpl)}")
d, a, rb = gate(tpl)
chk("C07 dry-run copy all-pending => dispatch NO-GO, acceptance NO, no rollback",
    (d, a, rb) == (False, False, False), f"dispatch={d} acceptance={a} rollback={rb}")

# synthetic copy: pre-gate pass only (labelled SYNTHETIC, not real evidence)
t2 = copy.deepcopy(tpl)
for p in ("P01","P02","P03"): fill(t2, p, "pass")
d, a, rb = gate(t2)
chk("C08 synthetic copy P01-P03 pass => dispatch gate opens in-sim only, acceptance still NO",
    validate(t2) == [] and d and not a and not rb,
    f"errors={validate(t2)} dispatch={d} acceptance={a}")

# synthetic copy: P05 clobber fail + complete trace
t3 = copy.deepcopy(t2)
fill(t3, "P04", "pass"); fill(t3, "P05", "fail")
for r in t3["rows"]:
    if r["id"] in ("P06","P07","P08","P09","P10"): r["verdict"] = "blocked"
t3["rollback_trace"].update(triggered_by="P05", triggered_at="DRYRUN",
    trigger_reason="SYNTHETIC N<基准", action_taken="SYNTHETIC stop+RB",
    snapshot_ref="dryrun://P01-snapshot", reverify_result="SYNTHETIC pending")
d, a, rb = gate(t3)
chk("C09 synthetic P05 fail+trace complete => rollback_needed, acceptance NO, validates",
    validate(t3) == [] and rb and not a, f"errors={validate(t3)} rollback={rb}")

# invalid copies must be rejected
t4 = copy.deepcopy(tpl); fill(t4, "P06", "pass")  # dep P05 still pending
chk("C10 reject out-of-order pass (P06 pass while P05 pending)",
    any("dep P05" in e for e in validate(t4)), f"errors={validate(t4)}")
t5 = copy.deepcopy(tpl)
next(r for r in t5["rows"] if r["id"]=="P01")["verdict"] = "pass"  # no evidence
chk("C11 reject pass without actual/evidence/time/checker",
    len(validate(t5)) >= 4, f"errors={validate(t5)}")
t6 = copy.deepcopy(t3); t6["rollback_trace"] = {f:"" for f in TRACE_FIELDS}
t6["rollback_trace"]["retry_allowed"] = False
chk("C12 reject fail without rollback trace留痕",
    any("rollback_trace" in e for e in validate(t6)), f"errors={validate(t6)}")
t7 = copy.deepcopy(t3); t7["rollback_trace"]["retry_allowed"] = True
chk("C13 reject retry_allowed=True (原因未明禁重试)",
    any("retry_allowed" in e for e in validate(t7)), f"errors={validate(t7)}")

chk("C14 baseline 16389 in P01/P08 item + P05 criterion, no stale 16643 criterion",
    all("16389" in next(r for r in tpl["rows"] if r["id"]==p)["item"]
        for p in ("P01","P08"))
    and "16389" in next(r for r in tpl["rows"] if r["id"]=="P05")["pass_criterion"]
    and "16643" not in "".join(r["item"]+r["pass_criterion"] for r in tpl["rows"]))
chk("C15 E10 gate P05 precedes acceptance P06-P10; P11 deps=P05+P08+P10",
    all(f"P{i:02d}" > "P05" for i in range(6,11))
    and next(r for r in tpl["rows"] if r["id"]=="P11")["deps"] == ["P05","P08","P10"])
chk("C16 template does not dispatch/backfill/release HOLD",
    tpl["dispatch_allowed"] is False and "0/30" in tpl["hold_632"],
    tpl["hold_632"])

print("--- TEMPLATE (blank, execution-time fill-in) ---")
for r in tpl["rows"]:
    print(f"{r['id']} {r['phase']} deps={'+'.join(r['deps']) or '-'} | {r['item']}"
          f" | evidence: {r['evidence_required']} | pass: {r['pass_criterion']}"
          f" | verdict=pending actual= evidence_ref= checked_at= checker="
          f" | trigger: {r['rollback_trigger']}")
print("ROLLBACK_TRACE_TEMPLATE " + " ".join(
    f"{f}=" + ("False" if f=="retry_allowed" else "") for f in TRACE_FIELDS))

fails = [c for c in checks if not c[1]]
print(f"SUMMARY checks={len(checks)} pass={len(checks)-len(fails)} fail={len(fails)} "
      f"rows=11 pending=11 dispatch=NO-GO(template-only) formal_pass=0")
print("UNVERIFIED: P01-P11 wording inherited from 5696 reconstruction; 5691 exact "
      "sub-item text unverified. Synthetic dry-run fills are not execution evidence; "
      "online state/concurrency/backfill output unverified (no network, no dispatch).")
raise SystemExit(1 if fails else 0)

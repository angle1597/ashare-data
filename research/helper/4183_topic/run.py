#!/usr/bin/env python3
"""4183 premLT20 台账 12-16 首日入账演练：首日扫描清单与对账表模板干跑。

口径沿 4178/4173/4168 冻结不改（漏斗顺序、标题 4031 首命中、同 code 同日
去重留 art_code 首篇、双字段>0、剔 hard_anomaly、premium=cap_yuan/ref_close-1、
Decimal 精确比较 <0.20、38 字段台账）。不造数：
  A) 真实首日干跑：as_of=2026-12-15、start>=2026-12-16，对已有 2101 篇
     真实历史公告跑漏斗，真实台账应 0 行；
  B) 单日代理演练：取合并表最近真实公告日（脚本实测 max announce_date）
     的真实公告作「首日形状」演练，逐行出扫描清单并填对账表，
     演练行明确不入真实台账、不是 12-16 样本；
  C) 模板完整性：扫描清单覆盖全部漏斗阶段与输入列、38 字段逐一归类
     首日填写/下游 pending；就绪门实测数据新鲜度（合并表/面板最大日期），
     不满足则 HOLD，不冒充可入账。
不测收益、premLT20 只排除非买入、formal_pass=0。
可复跑：python3 run.py > output.txt
"""
import bisect
import csv
import sys
from collections import Counter
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

import numpy as np

START = "2026-12-16"
AS_OF = "2026-12-15"
THRESHOLD = Decimal("0.20")
W = Path.home() / "workspace"
MERGED = W / "4117_task/merged_fields.csv"
PANEL = W / "18w-work/data/cache_full5_v2.npz"

FIELDS = (
    "event_id,announce_date,code,art_code,title_group,cap_yuan,amt_high_wan,"
    "amt_low_wan,ref_close,ref_close_date,premium,prem_lt20_flag,hard_anomaly,"
    "dedup_status,entry_date,entry_eligible,entry_sealed_lu,entry_close,"
    "entry_week,entry_mktcap_yuan,exclude_reason,h20_due_date,h20_exit_date,"
    "h20_exit_close,h20_stock_ret,h20_ctrl_ret,h20_excess,h20_status,"
    "h60_due_date,h60_exit_date,h60_exit_close,h60_stock_ret,h60_ctrl_ret,"
    "h60_excess,h60_status,source_ref,recorded_at,notes"
).split(",")

INPUT_COLS = ("announce_date,code,art_code,title,cap_yuan,amt_high_wan,"
              "amt_low_wan,ref_close,ref_close_date,hard_anomaly,"
              "source_ref").split(",")

TITLE_RULES = [
    ("restricted_stock", ("限制性股票",)),
    ("supplement", ("补充公告",)),
    ("correction", ("更正公告",)),
    ("first_buyback", ("首次回购", "首次实施回购")),
    ("dividend_subst", ("替代分红",)),
    ("perf_comp", ("业绩补偿",)),
]

# 4178 漏斗阶段（对账表行序即此序）
STAGES = ["input_total", "before_start", "in_window", "title_not_keep",
          "title_keep", "dup_same_code_day", "dedup_keep",
          "dual_field_missing", "dual_field_ok", "hard_anomaly",
          "prem_not_calculable", "prem_calculable", "premLT20",
          "premGE20", "premNA", "ledger_rows"]

# 首日扫描清单：(编号, 覆盖阶段, 检查, 不过时动作) —— 4178 口径逐项落表
CHECKLIST = [
    ("C01", "input_total", "扫描源公告全量拉取并记 source_ref/拉取时点", "完整性未核实则整批 HOLD 不入账"),
    ("C02", "input_total", "输入 11 列齐全（announce_date..source_ref）", "缺列整批停，不猜列"),
    ("C03", "before_start/in_window", "announce_date>=2026-12-16 才入窗，旧样本淘汰计数", "旧样本误入即整批作废重跑"),
    ("C04", "title_not_keep/title_keep", "4031 标题规则顺序首命中，只留 title_group=keep", "非 keep 计数淘汰，不入台账"),
    ("C05", "dup_same_code_day/dedup_keep", "同 code 同日去重留 art_code 首篇（4178 顺序差：首篇 hard 则标 NA 留痕，不改规格）", "重复篇计数淘汰"),
    ("C06", "dual_field_missing/dual_field_ok", "cap_yuan 与 amt_high_wan 均 >0", "缺失 fail-closed 标 NA+exclude_reason，不插补"),
    ("C07", "hard_anomaly", "hard_anomaly=1 剔除", "标 NA+exclude_reason 留痕"),
    ("C08", "prem_not_calculable/prem_calculable", "ref_close>0 且 ref_close_date<=announce_date，且面板已更新至首日前一交易日之后", "面板陈旧/不可算标 NA 或 HOLD，不用旧收盘冒充"),
    ("C09", "premLT20/premGE20/premNA", "premium=cap_yuan/ref_close-1，Decimal 精确比较 <0.20（恰=0.20 不标记）", "边界行单独计数 prem_eq20_boundary"),
    ("C10", "ledger_rows", "台账行 38 字段键序对齐 4168、event_id 唯一", "键序/重复即停批修复"),
    ("C11", "ledger_rows", "对账表每步进=出+淘汰，ledger_rows=dedup_keep，LT20+GE20+NA=dedup_keep", "任一等式不平不入账"),
    ("C12", "ledger_rows", "entry/H20/H60 下游字段首日留空 pending，严禁用工作日冒充交易日", "日历未核实则保持 pending"),
    ("C13", "ledger_rows", "recorded_at/notes/source_ref 留痕；合成与演练行不入真实台账", "演练行混入即作废"),
    ("C14", "premLT20", "判定门槛冻结（n>=60/周>=40/H60 走完一次性判定），只排除非买入", "formal_pass=0，不提前报过线"),
]

# 38 字段首日填写归类（脚本断言合计=38 且与 FIELDS 集合一致）
DAY1_FIELDS = ["event_id", "announce_date", "code", "art_code", "title_group",
               "cap_yuan", "amt_high_wan", "amt_low_wan", "ref_close",
               "ref_close_date", "premium", "prem_lt20_flag", "hard_anomaly",
               "dedup_status", "exclude_reason", "h20_status", "h60_status",
               "source_ref", "recorded_at", "notes"]
DOWNSTREAM_FIELDS = [f for f in FIELDS if f not in DAY1_FIELDS]


def title_group(title):
    for name, kws in TITLE_RULES:
        if any(k in (title or "") for k in kws):
            return name
    return "keep"


def dec(v):
    if v is None or str(v).strip() in ("", "NA", "None"):
        return None
    try:
        return Decimal(str(v).strip())
    except InvalidOperation:
        return None


def scan(rows, start, note):
    """4178 漏斗原样（仅 start 参数化）。每步断言进=出+淘汰。"""
    f = dict(input_total=len(rows), before_start=0, in_window=0,
             title_not_keep=0, title_keep=0, dup_same_code_day=0,
             dedup_keep=0, dual_field_missing=0, dual_field_ok=0,
             hard_anomaly=0, prem_not_calculable=0, prem_calculable=0,
             prem_lt20=0, prem_ge20=0, prem_na=0, ledger_rows=0,
             prem_eq20_boundary=0)
    ledger, seen = [], set()
    for r in sorted(rows, key=lambda x: (x.get("announce_date", ""),
                                          x.get("code", ""),
                                          x.get("art_code", ""))):
        if (r.get("announce_date") or "") < start:
            f["before_start"] += 1
            continue
        f["in_window"] += 1
        tg = title_group(r.get("title"))
        if tg != "keep":
            f["title_not_keep"] += 1
            continue
        f["title_keep"] += 1
        key = (r.get("announce_date"), r.get("code"))
        if key in seen:
            f["dup_same_code_day"] += 1
            continue
        seen.add(key)
        f["dedup_keep"] += 1
        cap, amt_high = dec(r.get("cap_yuan")), dec(r.get("amt_high_wan"))
        ref = dec(r.get("ref_close"))
        hard = str(r.get("hard_anomaly") or "0").strip() == "1"
        if cap is None or cap <= 0 or amt_high is None or amt_high <= 0:
            f["dual_field_missing"] += 1
            reason, flag, premium = "dual_field_missing", "NA", None
        elif hard:
            f["dual_field_ok"] += 1
            f["hard_anomaly"] += 1
            reason, flag, premium = "hard_anomaly", "NA", None
        elif ref is None or ref <= 0 or not r.get("ref_close_date") \
                or r["ref_close_date"] > r["announce_date"]:
            f["dual_field_ok"] += 1
            f["prem_not_calculable"] += 1
            reason, flag, premium = "prem_not_calculable", "NA", None
        else:
            f["dual_field_ok"] += 1
            f["prem_calculable"] += 1
            premium = cap / ref - 1
            if premium == THRESHOLD:
                f["prem_eq20_boundary"] += 1
            flag = "1" if premium < THRESHOLD else "0"
            reason = ""
        if flag == "1":
            f["prem_lt20"] += 1
        elif flag == "0":
            f["prem_ge20"] += 1
        else:
            f["prem_na"] += 1
        row = {k: "" for k in FIELDS}
        row.update(
            event_id=f"{r.get('announce_date')}_{r.get('code')}_{r.get('art_code')}",
            announce_date=r.get("announce_date", ""), code=r.get("code", ""),
            art_code=r.get("art_code", ""), title_group=tg,
            cap_yuan=r.get("cap_yuan", ""), amt_high_wan=r.get("amt_high_wan", ""),
            amt_low_wan=r.get("amt_low_wan", ""), ref_close=r.get("ref_close", ""),
            ref_close_date=r.get("ref_close_date", ""),
            premium="" if premium is None else f"{premium:.6f}",
            prem_lt20_flag=flag, hard_anomaly="1" if hard else "0",
            dedup_status="keep_first", exclude_reason=reason,
            h20_status="excluded" if reason else "pending",
            h60_status="excluded" if reason else "pending",
            source_ref=r.get("source_ref", ""), notes=note,
        )
        ledger.append(row)
    f["ledger_rows"] = len(ledger)
    assert f["input_total"] == f["before_start"] + f["in_window"]
    assert f["in_window"] == f["title_not_keep"] + f["title_keep"]
    assert f["title_keep"] == f["dup_same_code_day"] + f["dedup_keep"]
    assert f["dedup_keep"] == f["dual_field_missing"] + f["dual_field_ok"]
    assert f["dual_field_ok"] == (f["hard_anomaly"] + f["prem_not_calculable"]
                                   + f["prem_calculable"])
    assert f["prem_calculable"] == f["prem_lt20"] + f["prem_ge20"]
    assert f["dedup_keep"] == f["prem_lt20"] + f["prem_ge20"] + f["prem_na"]
    assert f["ledger_rows"] == f["dedup_keep"]
    return f, ledger


def recon_table(tag, f):
    """对账表模板填数：每行 (阶段, 进, 出, 淘汰, 等式) 并逐行验平。"""
    rows = [
        ("入窗", f["input_total"], f["in_window"], f["before_start"]),
        ("标题keep", f["in_window"], f["title_keep"], f["title_not_keep"]),
        ("同日去重", f["title_keep"], f["dedup_keep"], f["dup_same_code_day"]),
        ("双字段", f["dedup_keep"], f["dual_field_ok"], f["dual_field_missing"]),
        ("hard+prem可算", f["dual_field_ok"], f["prem_calculable"],
         f["hard_anomaly"] + f["prem_not_calculable"]),
        ("prem三分", f["dedup_keep"],
         f["prem_lt20"] + f["prem_ge20"] + f["prem_na"], 0),
        ("台账行", f["dedup_keep"], f["ledger_rows"], 0),
    ]
    ok_all = True
    for stage, inn, out, excl in rows:
        ok = (inn == out + excl)
        ok_all &= ok
        print(f"RECON[{tag}] stage={stage} in={inn} out={out} "
              f"excluded={excl} in_eq_out_plus_excluded={ok}")
    print(f"RECON[{tag}] premLT20={f['prem_lt20']} premGE20={f['prem_ge20']} "
          f"premNA={f['prem_na']} prem_eq20_boundary={f['prem_eq20_boundary']} "
          f"all_equations_balanced={ok_all}")
    return ok_all


def main():
    assert len(FIELDS) == 38 and len(set(FIELDS)) == 38
    assert len(DAY1_FIELDS) + len(DOWNSTREAM_FIELDS) == 38
    assert set(DAY1_FIELDS) | set(DOWNSTREAM_FIELDS) == set(FIELDS)
    print(f"4183 premLT20 first-day booking rehearsal as_of={AS_OF} "
          f"start>={START} formal_pass=0")
    print(f"INPUT merged={MERGED} panel={PANEL}")
    raw = list(csv.DictReader(open(MERGED, encoding="utf-8")))
    d = np.load(PANEL, allow_pickle=True)
    days = [str(x)[:10] for x in d["days"]]
    syms = [str(s) for s in d["syms"]]
    close = d["C"].astype(float)
    code2j = {s[2:]: j for j, s in enumerate(syms)}
    merged_max = max(r["announce_date"] for r in raw)
    panel_max = days[-1]
    print(f"DATA merged_rows={len(raw)} announce "
          f"{min(r['announce_date'] for r in raw)}..{merged_max} "
          f"panel T={len(days)} N={len(syms)} {days[0]}..{panel_max}")

    # 组装 4178 入口行（ref_close=公告日含前最近有限收盘回填，同 4178）
    rows, ref_status = [], Counter()
    for r in raw:
        j = code2j.get(r["code"])
        ref_close, ref_date = "", ""
        if j is None:
            ref_status["nocode_in_panel"] += 1
        else:
            ai = bisect.bisect_right(days, r["announce_date"]) - 1
            while ai >= 0 and not np.isfinite(close[ai, j]):
                ai -= 1
            if ai < 0:
                ref_status["no_prev_close"] += 1
            else:
                ref_close, ref_date = repr(float(close[ai, j])), days[ai]
                ref_status["ok"] += 1
        rows.append(dict(
            announce_date=r["announce_date"], code=r["code"],
            art_code=r["art_code"], title=r["title"],
            cap_yuan=r["cap_yuan"], amt_high_wan=r["amt_high_wan"],
            amt_low_wan=r["amt_low_wan"], ref_close=ref_close,
            ref_close_date=ref_date, hard_anomaly=r["hard_anomaly"],
            source_ref=f"4117_merged_grid{r['source_grid']}",
        ))
    print(f"REF_CLOSE_BACKFILL ok={ref_status['ok']} "
          f"nocode_in_panel={ref_status['nocode_in_panel']} "
          f"no_prev_close={ref_status['no_prev_close']} total={len(rows)}")

    # ---- 模板完整性：清单覆盖阶段/输入列，38 字段归类 ----
    covered = set()
    for _, stage, _, _ in CHECKLIST:
        covered.update(stage.split("/"))
    print(f"CHECKLIST items={len(CHECKLIST)} stages_covered={len(covered)}/"
          f"{len(STAGES)} missing_stages={sorted(set(STAGES) - covered)}")
    for cid, stage, check, action in CHECKLIST:
        print(f"CHECK {cid} stage={stage} check={check} fail_action={action}")
    print(f"INPUT_COLS n={len(INPUT_COLS)} cols={','.join(INPUT_COLS)}")
    print(f"FIELD_TIMING day1_fill={len(DAY1_FIELDS)} "
          f"downstream_pending={len(DOWNSTREAM_FIELDS)} total=38 "
          f"day1={','.join(DAY1_FIELDS)}")
    print(f"FIELD_TIMING downstream={','.join(DOWNSTREAM_FIELDS)}")

    # ---- 就绪门：数据新鲜度实测（不满足=HOLD，不冒充可入账）----
    def gap(a, b):
        return (date.fromisoformat(b) - date.fromisoformat(a)).days
    gate_merged = merged_max >= START
    gate_panel = panel_max >= "2026-12-15"  # 首日前一日历日，交易日未核实
    print(f"READINESS merged_max_announce={merged_max} "
          f"gap_days_to_start={gap(merged_max, START)} "
          f"has_start_day_samples={gate_merged} "
          f"(as_of={AS_OF}<start, expected False, real ledger stays 0)")
    print(f"READINESS panel_max_day={panel_max} "
          f"gap_days_to_start={gap(panel_max, START)} "
          f"panel_fresh_enough_for_ref_close={gate_panel} "
          f"(False=HOLD on 12-16 until panel updated; "
          f"stale ref_close must not be booked)")
    print("READINESS trading_calendar=unverified announce_source_12_16=unverified "
          "parse_vs_original_text=unverified")

    # ---- A) 真实首日干跑：start>=2026-12-16，真实台账 0 行 ----
    rf, rledger = scan(rows, START, "real first-day ledger")
    print(f"REAL_FIRSTDAY input_total={rf['input_total']} "
          f"before_start={rf['before_start']} in_window={rf['in_window']} "
          f"ledger_rows={rf['ledger_rows']}")
    real_ok = recon_table("REAL", rf)
    print(f"REAL_LEDGER rows={len(rledger)} fabricated=0 "
          f"(no announce_date>={START} sample exists yet)")

    # ---- B) 单日代理演练：最近真实公告日逐行扫描清单（不入台账）----
    rehearsal_day = merged_max
    day_rows = [r for r in rows if r["announce_date"] == rehearsal_day]
    hf, hledger = scan(day_rows, rehearsal_day,
                       "rehearsal only; not written to real ledger")
    print(f"REHEARSAL day={rehearsal_day} (latest real announce day, "
          f"NOT {START}) input_rows={len(day_rows)} "
          f"written_to_real_ledger=False")
    for row in hledger:
        assert list(row.keys()) == FIELDS
        print(f"REHEARSAL_SCANLIST event_id={row['event_id']} "
              f"code={row['code']} cap_yuan={row['cap_yuan']} "
              f"ref_close={row['ref_close']} ref_close_date={row['ref_close_date']} "
              f"premium={row['premium'] or 'NA'} "
              f"prem_lt20_flag={row['prem_lt20_flag']} "
              f"exclude_reason={row['exclude_reason'] or 'none'} "
              f"h20_status={row['h20_status']} fields={len(row)}")
    reh_ok = recon_table("REHEARSAL", hf)
    ids = [r["event_id"] for r in hledger]
    print(f"REHEARSAL_LEDGER_SHAPE rows={len(hledger)} fields=38 "
          f"event_id_unique={len(ids) == len(set(ids))} "
          f"premLT20={hf['prem_lt20']} premGE20={hf['prem_ge20']} "
          f"premNA={hf['prem_na']}")

    checks = {
        "checklist_covers_all_stages": covered == set(STAGES),
        "field_timing_sums_38": len(DAY1_FIELDS) + len(DOWNSTREAM_FIELDS) == 38,
        "real_ledger_zero_no_fabrication": len(rledger) == 0
        and rf["before_start"] == rf["input_total"],
        "real_recon_balanced": real_ok,
        "rehearsal_recon_balanced": reh_ok,
        "rehearsal_fields_38_unique_id": all(
            list(r.keys()) == FIELDS for r in hledger)
        and len(ids) == len(set(ids)),
        "matches_4178_literal": rf["input_total"] == 2101
        and rf["before_start"] == 2101 and rf["ledger_rows"] == 0,
    }
    print("CHECKS " + " ".join(f"{k}={v}" for k, v in checks.items())
          + f" all_pass={all(checks.values())}")
    assert all(checks.values())
    print("NO_RETURNS_TESTED new_return_tests=0 premLT20=exclusion_only "
          "not_buy_signal formal_pass=0")
    print("UNVERIFIED announce_source_completeness_12_16, trading_calendar, "
          "announce_timestamp_per_article, parse_vs_original_text, "
          "panel_update_by_12_16, entry_eligibility_downstream")
    return 0


if __name__ == "__main__":
    sys.exit(main())

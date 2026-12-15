#!/usr/bin/env python3
"""4173 premLT20 台账 2026-12-16 首日入账准备：回购公告扫描入口与漏斗对账干跑。

规格沿 4168 冻结模板（38 字段），不改规格、不调参、不测收益。
- 无 --input 时：真实新样本（announce_date>=2026-12-16）记 0 行，不造数；
  仅用合成行干跑扫描入口与漏斗对账，合成行不入台账。
- 有 --input CSV 时：对真实公告行跑同一漏斗。输入列：
  announce_date,code,art_code,title,cap_yuan,amt_high_wan,amt_low_wan,
  ref_close,ref_close_date,hard_anomaly,source_ref
  （cap/amt/ref_close 为公告解析与行情回填结果；缺失留空，fail-closed 标 NA。）
premium = cap_yuan/ref_close - 1，Decimal 精确比较 premium < 0.20（恰=0.20 不标记）。
可复跑：python3 run.py > output.txt
"""
import argparse
import csv
import sys
from decimal import Decimal, InvalidOperation

START = "2026-12-16"
AS_OF = "2026-12-15"
THRESHOLD = Decimal("0.20")

# 4168 ledger_template.csv 38 字段，顺序即列序（本项只对齐，不增删改名）
FIELDS = (
    "event_id,announce_date,code,art_code,title_group,cap_yuan,amt_high_wan,"
    "amt_low_wan,ref_close,ref_close_date,premium,prem_lt20_flag,hard_anomaly,"
    "dedup_status,entry_date,entry_eligible,entry_sealed_lu,entry_close,"
    "entry_week,entry_mktcap_yuan,exclude_reason,h20_due_date,h20_exit_date,"
    "h20_exit_close,h20_stock_ret,h20_ctrl_ret,h20_excess,h20_status,"
    "h60_due_date,h60_exit_date,h60_exit_close,h60_stock_ret,h60_ctrl_ret,"
    "h60_excess,h60_status,source_ref,recorded_at,notes"
).split(",")

# 4031 标题分类（沿 4168 title_group=keep 口径）：顺序首命中
TITLE_RULES = [
    ("restricted_stock", ("限制性股票",)),
    ("supplement", ("补充公告",)),
    ("correction", ("更正公告",)),
    ("first_buyback", ("首次回购", "首次实施回购")),
    ("dividend_subst", ("替代分红",)),
    ("perf_comp", ("业绩补偿",)),
]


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


def scan(rows):
    """扫描入口：返回 (漏斗计数 dict, 台账行 list)。每行必落入一个淘汰步或跟踪。"""
    f = dict(input_total=len(rows), before_start=0, in_window=0,
             title_not_keep=0, title_keep=0, dup_same_code_day=0,
             dedup_keep=0, dual_field_missing=0, dual_field_ok=0,
             hard_anomaly=0, prem_not_calculable=0, prem_calculable=0,
             prem_lt20=0, prem_ge20=0, prem_na=0, ledger_rows=0)
    ledger, seen = [], set()
    for r in sorted(rows, key=lambda x: (x.get("announce_date", ""),
                                          x.get("code", ""),
                                          x.get("art_code", ""))):
        if (r.get("announce_date") or "") < START:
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
            source_ref=r.get("source_ref", ""),
            notes="entry/H pending: trading calendar unverified" if not reason else reason,
        )
        ledger.append(row)
    f["ledger_rows"] = len(ledger)
    # 漏斗对账：每一步进=出+淘汰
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


# 合成干跑行（非真实事件、不入台账）：覆盖 LT20/恰20%边界/缺cap NA/
# 标题污染淘汰/同code同日去重/12-16前旧样本淘汰
SYNTHETIC = [
    dict(announce_date="2026-12-15", code="600000", art_code="SYN0",
         title="关于回购公司股份方案的公告", cap_yuan="11.0",
         amt_high_wan="10000", amt_low_wan="5000", ref_close="10.0",
         ref_close_date="2026-12-15", hard_anomaly="0", source_ref="synthetic"),
    dict(announce_date="2026-12-16", code="600000", art_code="SYN1",
         title="关于回购公司股份方案的公告", cap_yuan="11.0",
         amt_high_wan="10000", amt_low_wan="5000", ref_close="10.0",
         ref_close_date="2026-12-16", hard_anomaly="0", source_ref="synthetic"),
    dict(announce_date="2026-12-16", code="600000", art_code="SYN2",
         title="关于回购公司股份方案的公告", cap_yuan="11.0",
         amt_high_wan="10000", amt_low_wan="5000", ref_close="10.0",
         ref_close_date="2026-12-16", hard_anomaly="0", source_ref="synthetic"),
    dict(announce_date="2026-12-16", code="000001", art_code="SYN3",
         title="关于回购公司股份方案的公告", cap_yuan="12.0",
         amt_high_wan="10000", amt_low_wan="", ref_close="10.0",
         ref_close_date="2026-12-15", hard_anomaly="0", source_ref="synthetic"),
    dict(announce_date="2026-12-16", code="002001", art_code="SYN4",
         title="关于回购公司股份方案的公告", cap_yuan="",
         amt_high_wan="10000", amt_low_wan="", ref_close="10.0",
         ref_close_date="2026-12-16", hard_anomaly="0", source_ref="synthetic"),
    dict(announce_date="2026-12-16", code="603001", art_code="SYN5",
         title="关于回购公司股份方案的补充公告", cap_yuan="11.0",
         amt_high_wan="10000", amt_low_wan="", ref_close="10.0",
         ref_close_date="2026-12-16", hard_anomaly="0", source_ref="synthetic"),
]


def fmt(tag, f):
    return (f"{tag} input_total={f['input_total']} before_start={f['before_start']} "
            f"in_window(>={START})={f['in_window']} title_not_keep={f['title_not_keep']} "
            f"title_keep={f['title_keep']} dup_same_code_day={f['dup_same_code_day']} "
            f"dedup_keep={f['dedup_keep']} dual_field_missing={f['dual_field_missing']} "
            f"dual_field_ok={f['dual_field_ok']} hard_anomaly={f['hard_anomaly']} "
            f"prem_not_calculable={f['prem_not_calculable']} "
            f"prem_calculable={f['prem_calculable']} premLT20={f['prem_lt20']} "
            f"premGE20={f['prem_ge20']} premNA={f['prem_na']} "
            f"ledger_rows={f['ledger_rows']} funnel_reconciled=True")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", help="真实公告 CSV（12-16 起扫描入口）；缺省=干跑")
    args = ap.parse_args()
    assert len(FIELDS) == 38 and len(set(FIELDS)) == 38
    print(f"4173 premLT20 ledger first-day prep as_of={AS_OF} start>={START} formal_pass=0")
    print(f"TEMPLATE fields={len(FIELDS)} source=4168_ledger_template frozen=True")
    print("FIELDS " + ",".join(FIELDS))
    print("SCAN_ENTRY input_cols=announce_date,code,art_code,title,cap_yuan,"
          "amt_high_wan,amt_low_wan,ref_close,ref_close_date,hard_anomaly,source_ref")
    print("FUNNEL announce>=start -> title_group=keep -> dedup_same_code_day_first "
          "-> dual_field(cap_yuan+amt_high_wan) -> not_hard_anomaly "
          "-> prem_calculable(ref_close>0,ref_close_date<=announce_date) "
          "-> premLT20/premGE20/NA")
    sf, sledger = scan(SYNTHETIC)
    print("DRYRUN synthetic_only=True not_real_events=True not_written_to_ledger=True")
    print(fmt("DRYRUN_FUNNEL", sf))
    for row in sledger:
        assert list(row.keys()) == FIELDS
        print(f"DRYRUN_ROW code={row['code']} premium={row['premium'] or 'NA'} "
              f"prem_lt20_flag={row['prem_lt20_flag']} "
              f"exclude_reason={row['exclude_reason'] or 'none'} "
              f"h20_status={row['h20_status']} fields={len(row)}")
    checks = {
        "lt20_flagged": sf["prem_lt20"] == 1,
        "eq20_boundary_not_flagged": sf["prem_ge20"] == 1,
        "missing_cap_na_fail_closed": sf["prem_na"] == 1,
        "title_pollution_excluded": sf["title_not_keep"] == 1,
        "dup_deduped": sf["dup_same_code_day"] == 1,
        "before_start_excluded": sf["before_start"] == 1,
        "ledger_fields_38_aligned": all(list(r.keys()) == FIELDS for r in sledger),
    }
    print("DRYRUN_CHECKS " + " ".join(f"{k}={v}" for k, v in checks.items())
          + f" all_pass={all(checks.values())}")
    assert all(checks.values())
    if args.input:
        with open(args.input, newline="", encoding="utf-8") as fh:
            real = list(csv.DictReader(fh))
        rf, _ = scan(real)
        print(fmt("REAL_FUNNEL", rf))
        print(f"REAL_LEDGER rows={rf['ledger_rows']}")
    else:
        rf, _ = scan([])
        print(fmt("REAL_FUNNEL", rf))
        print(f"REAL_LEDGER rows=0 (as_of={AS_OF} < start {START}; "
              "no new sample yet, zero rows recorded, nothing fabricated)")
    print("CRITERIA_FROZEN min_n_each_horizon=60 min_entry_weeks_each_horizon=40 "
          "judge_once_after_last_h60=True no_threshold_scan=True formal_pass=0")
    print("UNVERIFIED real_announcement_scan_completeness, trading_calendar, "
          "announce_timestamp_per_article, parse_vs_original_text, "
          "entry_eligibility_fields(entry_date/entry_close/entry_week/mktcap) "
          "pending first real scan day")
    return 0


if __name__ == "__main__":
    sys.exit(main())

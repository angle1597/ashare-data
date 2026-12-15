#!/usr/bin/env python3
"""4178 premLT20 扫描入口真实历史样本漏斗实跑。

用已有回购公告数据（4117 七格合并表 merged_fields.csv，2101 篇）跑 4173
扫描入口，逐阶段对账计数；不改规格：标题规则（4031 顺序首命中）、
同 code 同日去重留 art_code 首篇、双字段（cap_yuan 与 amt_high_wan 均 >0）、
剔 hard_anomaly、premium=cap_yuan/ref_close-1（ref_close=公告日含前最近收盘）、
Decimal 精确比较 premium<0.20 标 premLT20（恰=0.20 不标记）全部沿 4173/4168。
ref_close 由本地面板 cache_full5_v2.npz 回填（公告日含前最近有限收盘及其日期，
与 4121 前向填充取值一致）；合并表本身无 ref_close 列。
两遍漏斗：
  LITERAL_4173：原样 start>=2026-12-16，历史样本应全部 before_start 淘汰
    （fail-closed，旧样本不入真实台账）；
  HIST_REPLAY：仅把 start 放宽到历史窗首日以实跑下游各阶段（规格其余不变），
    历史行不入 12-16 台账、不测收益、非买入信号。
另以 4121 顺序（keep->双字段->剔hard->去重）做对账诊断，解释顺序差异。
可复跑：python3 run.py > output.txt
"""
import bisect
import csv
import sys
from collections import Counter
from decimal import Decimal, InvalidOperation
from pathlib import Path

import numpy as np

START_LITERAL = "2026-12-16"   # 4173/4168 冻结台账起始日，不改
AS_OF = "2026-12-15"
THRESHOLD = Decimal("0.20")
W = Path.home() / "workspace"
MERGED = W / "4117_task/merged_fields.csv"
PANEL = W / "18w-work/data/cache_full5_v2.npz"

# 4168 ledger_template.csv 38 字段（沿 4173，只对齐不增删改名）
FIELDS = (
    "event_id,announce_date,code,art_code,title_group,cap_yuan,amt_high_wan,"
    "amt_low_wan,ref_close,ref_close_date,premium,prem_lt20_flag,hard_anomaly,"
    "dedup_status,entry_date,entry_eligible,entry_sealed_lu,entry_close,"
    "entry_week,entry_mktcap_yuan,exclude_reason,h20_due_date,h20_exit_date,"
    "h20_exit_close,h20_stock_ret,h20_ctrl_ret,h20_excess,h20_status,"
    "h60_due_date,h60_exit_date,h60_exit_close,h60_stock_ret,h60_ctrl_ret,"
    "h60_excess,h60_status,source_ref,recorded_at,notes"
).split(",")

# 4031 标题分类（沿 4173）：顺序首命中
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


def scan(rows, start):
    """4173 扫描入口原样（仅 start 参数化以便历史回放）。每步断言进=出+淘汰。"""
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
            source_ref=r.get("source_ref", ""),
            notes="historical replay only; not written to 12-16 ledger",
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


def fmt(tag, f, start):
    return (f"{tag} start>={start} input_total={f['input_total']} "
            f"before_start={f['before_start']} in_window={f['in_window']} "
            f"title_not_keep={f['title_not_keep']} title_keep={f['title_keep']} "
            f"dup_same_code_day={f['dup_same_code_day']} dedup_keep={f['dedup_keep']} "
            f"dual_field_missing={f['dual_field_missing']} "
            f"dual_field_ok={f['dual_field_ok']} hard_anomaly={f['hard_anomaly']} "
            f"prem_not_calculable={f['prem_not_calculable']} "
            f"prem_calculable={f['prem_calculable']} premLT20={f['prem_lt20']} "
            f"premGE20={f['prem_ge20']} premNA={f['prem_na']} "
            f"prem_eq20_boundary={f['prem_eq20_boundary']} "
            f"ledger_rows={f['ledger_rows']} funnel_reconciled=True")


def main():
    assert len(FIELDS) == 38 and len(set(FIELDS)) == 38
    print(f"4178 premLT20 scan-entry historical funnel replay as_of={AS_OF} "
          f"literal_start>={START_LITERAL} formal_pass=0")
    print(f"INPUT merged={MERGED} panel={PANEL}")
    raw = list(csv.DictReader(open(MERGED, encoding="utf-8")))
    d = np.load(PANEL, allow_pickle=True)
    days = [str(x)[:10] for x in d["days"]]
    syms = [str(s) for s in d["syms"]]
    close = d["C"].astype(float)
    code2j = {s[2:]: j for j, s in enumerate(syms)}
    print(f"DATA merged_rows={len(raw)} announce "
          f"{min(r['announce_date'] for r in raw)}.."
          f"{max(r['announce_date'] for r in raw)} "
          f"panel T={len(days)} N={len(syms)} {days[0]}..{days[-1]}")
    print("SPEC frozen_from=4173/4168 title_rules=4031_first_hit "
          "dedup=same_code_day_first_art dual_field=cap_yuan+amt_high_wan>0 "
          "hard_anomaly_excluded premium=cap_yuan/ref_close-1 "
          "ref_close=last_close_on_or_before_announce flag=premium<0.20_decimal")

    # 回填 ref_close（公告日含前最近有限收盘）组装 4173 入口行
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
            title_group_col=r["title_group"],
        ))
    print(f"REF_CLOSE_BACKFILL ok={ref_status['ok']} "
          f"nocode_in_panel={ref_status['nocode_in_panel']} "
          f"no_prev_close={ref_status['no_prev_close']} "
          f"total={len(rows)} reconciled={sum(ref_status.values()) == len(rows)}")

    # 标题重算 vs 合并表 title_group 列：keep 集合须一致（非 keep 命名口径不同）
    keep_recomputed = {i for i, r in enumerate(rows)
                       if title_group(r["title"]) == "keep"}
    keep_col = {i for i, r in enumerate(rows) if r["title_group_col"] == "keep"}
    print(f"TITLE_CHECK keep_recomputed={len(keep_recomputed)} "
          f"keep_column={len(keep_col)} keep_set_identical="
          f"{keep_recomputed == keep_col} "
          f"nonkeep_recomputed={dict(Counter(title_group(r['title']) for r in rows if title_group(r['title']) != 'keep'))} "
          f"nonkeep_column={dict(Counter(r['title_group_col'] for r in rows if r['title_group_col'] != 'keep'))}")

    # 第一遍：4173 原样入口（start>=2026-12-16），历史样本应全淘汰
    lf, lledger = scan(rows, START_LITERAL)
    print(fmt("LITERAL_4173_FUNNEL", lf, START_LITERAL))
    print(f"LITERAL_4173_LEDGER rows={len(lledger)} "
          "(historical samples all before_start; nothing enters 12-16 ledger)")

    # 第二遍：历史回放（仅 start 放宽到历史窗首日，下游规格不变）
    hist_start = min(r["announce_date"] for r in rows)
    hf, hledger = scan(rows, hist_start)
    print(fmt("HIST_REPLAY_FUNNEL", hf, hist_start))
    assert all(list(r.keys()) == FIELDS for r in hledger)
    print(f"HIST_REPLAY_LEDGER_SHAPE rows={len(hledger)} fields=38 "
          "written_to_real_ledger=False (replay only)")
    lt_by_year = Counter(r["announce_date"][:4] for r in hledger
                         if r["prem_lt20_flag"] == "1")
    na_reasons = Counter(r["exclude_reason"] for r in hledger
                         if r["prem_lt20_flag"] == "NA")
    print(f"HIST_PREM lt20_share_of_calculable="
          f"{hf['prem_lt20'] / hf['prem_calculable']:.4f} "
          f"lt20_by_announce_year={dict(sorted(lt_by_year.items()))} "
          f"na_reasons={dict(na_reasons)}")

    # 对账诊断：4121 顺序（keep->双字段->剔hard->去重）已知计数
    keep = [r for r in rows if title_group(r["title"]) == "keep"]
    both = [r for r in keep if dec(r["cap_yuan"]) and dec(r["cap_yuan"]) > 0
            and dec(r["amt_high_wan"]) and dec(r["amt_high_wan"]) > 0]
    clean = [r for r in both if r["hard_anomaly"] != "1"]
    seen, ded = set(), []
    for r in sorted(clean, key=lambda x: (x["announce_date"], x["code"],
                                          x["art_code"])):
        k = (r["announce_date"], r["code"])
        if k in seen:
            continue
        seen.add(k)
        ded.append(r)
    lt4121 = sum(1 for r in ded if r["ref_close"]
                 and dec(r["cap_yuan"]) / dec(r["ref_close"]) - 1 < THRESHOLD)
    print(f"ORDER_4121_DIAG keep={len(keep)} both_fields={len(both)} "
          f"excl_hard={len(clean)} dedup={len(ded)} premLT20_in_dedup={lt4121}")
    print("CROSSCHECK_4121 published keep=2047 both_fields=1969 "
          "excl_hard=1968 dedup=1957 entry_eligible=1705 "
          f"match_keep={len(keep) == 2047} match_both={len(both) == 1969} "
          f"match_excl_hard={len(clean) == 1968} match_dedup={len(ded) == 1957}")
    print("ORDER_DIFF_NOTE 4173 dedups before dual-field/hard checks, 4121 "
          "after; final prem_calculable/LT20 sets compared above, "
          "entry_eligible stage is downstream of 4173 funnel (not in spec here)")
    # 顺序差定位：同 code 同日首篇被双字段/hard 淘汰、次篇本可算 premium 的组
    from collections import defaultdict
    groups = defaultdict(list)
    for r in keep:
        groups[(r["announce_date"], r["code"])].append(r)
    def calculable(r):
        return (dec(r["cap_yuan"]) and dec(r["cap_yuan"]) > 0
                and dec(r["amt_high_wan"]) and dec(r["amt_high_wan"]) > 0
                and r["hard_anomaly"] != "1" and bool(r["ref_close"]))
    lost = []
    for k, v in sorted(groups.items()):
        v = sorted(v, key=lambda x: x["art_code"])
        if len(v) > 1 and not calculable(v[0]) and any(calculable(x) for x in v[1:]):
            lost.append(f"{k[0]}_{k[1]}_first_hard={v[0]['hard_anomaly']}")
    print(f"ORDER_DIFF_LOST_CLEAN_DUP n={len(lost)} cases={lost} "
          f"prem_calculable_4173={hf['prem_calculable']} "
          f"prem_calculable_4121order={len(ded)} "
          f"diff={len(ded) - hf['prem_calculable']} lt20_both={hf['prem_lt20']}")
    checks = {
        "literal_all_before_start": lf["before_start"] == lf["input_total"]
        and lf["ledger_rows"] == 0,
        "hist_funnel_reconciled": True,  # scan() 内逐级断言已过
        "title_keep_set_identical": keep_recomputed == keep_col,
        "crosscheck_4121_counts": (len(keep), len(both), len(clean), len(ded))
        == (2047, 1969, 1968, 1957),
        "ledger_fields_38": all(list(r.keys()) == FIELDS for r in hledger),
    }
    print("CHECKS " + " ".join(f"{k}={v}" for k, v in checks.items())
          + f" all_pass={all(checks.values())}")
    assert all(checks.values())
    print("NO_RETURNS_TESTED new_return_tests=0 premLT20=exclusion_only "
          "not_buy_signal formal_pass=0")
    print("UNVERIFIED merged_table_completeness_beyond_4117_seven_grids, "
          "announce_timestamp_per_article, parse_vs_original_text, "
          "panel_close_adjustment_dividend, true_sealed_limit, "
          "entry_eligibility_downstream_of_funnel")
    return 0


if __name__ == "__main__":
    sys.exit(main())

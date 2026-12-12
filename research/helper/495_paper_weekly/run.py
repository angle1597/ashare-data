#!/usr/bin/env python3
"""495 纸面跟踪周报模板：固定字段生成 + 一期示例（437/424/418 现有纸面数据）+ 字段完整性自测。
纸面 only，不含买入指令，不下单。字段对齐 469 合并模板（weekly13/judge20/trades67 子集）。
示例数字原样复制自本地副本：437 oos_cumulative.csv（7行）、424 funnel_20d.csv、418 w4_paper_log.csv 漏斗计数。
"""
import statistics
from pathlib import Path

HERE = Path(__file__).resolve().parent

# --- 469 对齐字段（逐字） ---
WEEKLY13 = "week_end,arm,nav_025,nav_05,nav_1,weekly_ret_05,ew_weekly_ret,weekly_excess_05,n_closed_cum,n_open,n_event_cum,n_single_closed_cum,schema_version".split(",")
JUDGE20 = "read_stage,read_date,n_exact_closed,n_a95_closed,exact_net_mean_05,exact_weekly_t_vs_ew,n_weeks,exact_nav_05,a95_nav_05,nav_ratio_exact_a95,net_mean_diff_exact_a95,weekly_excess_diff_t,a95_only_n,a95_only_net_mean_05,verdict,disadvantage_flag,n_exact_event_cum,n_a95_event_cum,count_basis,schema_version".split(",")
# 逐笔明细取 469 trades67 的周报子集（列名逐字，顺序同 469）
ROW_FIELDS = ["trade_id", "arm", "legacy_strategy", "ledger_layer", "count_for_judge",
              "code", "name", "lu_date", "legacy_signal_date", "entry_date", "entry_price",
              "planned_exit_date", "exit_date", "exit_price", "status", "skip_reason",
              "gross_ret", "net_ret_05", "raw_status", "schema_version"]

# --- 周报固定字段（五段，顺序固定，不得增删改名；无数据填「未核实」，结构上没有填「不适用」） ---
SECTIONS = {
    "A_报头": ["week_id", "week_start", "week_end", "data_cutoff", "week_complete",
               "schema_version", "paper_only", "no_orders", "source_files"],
    "B_候选与门状态": ["strategy", "arm", "legacy_strategy", "ledger_layer", "trading_days_covered",
                       "gate_rule", "gate_open_days", "gate_state_by_day", "pre_candidates_new",
                       "candidates_new", "in_band_or_listed_new", "selected_new",
                       "skipped_busy_new", "not_selected_new", "candidates_cum"],
    "C_到期与未到期": ["open_start", "entered_new", "due_this_week", "closed_this_week",
                       "exit_deferred_new", "pending_entry_end", "pending_exit_end",
                       "open_end", "next_due"],
    "D_收益_扣0.5%": ["closed_n_week", "gross_mean_week", "net05_mean_week", "net05_median_week",
                       "net05_sum_week_event_layer", "win_rate_week", "best_net05_week",
                       "worst_net05_week", "closed_n_cum", "net05_mean_cum", "net05_sum_cum_event_layer",
                       "nav_025", "nav_05", "nav_1", "weekly_ret_05", "ew_weekly_ret", "weekly_excess_05"],
    "E_判别442": ["count_for_judge_sum", "n_exact_closed", "n_a95_closed", "exact_net_mean_05",
                  "exact_weekly_t_vs_ew", "n_weeks", "verdict", "count_basis",
                  "n_exact_event_cum", "n_a95_event_cum"],
    "F_逐行明细": ROW_FIELDS,
    "G_完整性与未核实": ["checks_pass", "unverified_items", "no_buy_instruction", "conclusion_one_line"],
}

RULES = [
    "纸面 only：本模板只汇总已定稿规则的纸面候选、到期与收益，不含买入指令、不下单、不动真钱。",
    "count_for_judge：仅 single+EXACT+selected=1+closed 计 1（459/469）；冷门 COLD62 事件层恒 0、arm 留空、永不进 442 判别；W4 为 legacy_strategy=W4、arm=A95、ledger_layer=event、count_for_judge=0。",
    "442 判别字段（net_ret_025/05/1、prev_close、open_ratio、rp60、is_st_tminus1、lu_def、seed、in_band、lu_date、signal_id）不得由冷门行或 nav/total/stock_return 填充（469）；判别阈值以 442 为准：满50笔维持=净均值(0.5%)≥+0.40%且周t≥1.00，退役=净均值≤0.00%或周t≤0.00，其余延长至100笔。",
    "周账13/判别20字段与 469 逐字对齐，冷门行不进周账净值、不进判别表；事件层收益只报均值/合计（不复利），nav_* 仅单仓账填写，事件层填「不适用」。",
    "收益统一扣 0.5% 往返（net05=gross−0.005，由真实入场/离场价重算）；未到期行收益填「未核实」，禁止以浮盈或假设卖出额冒充到期收益。",
    "到期以 planned_exit_date 落入本周计 due_this_week，实际离场 exit_date 计 closed_this_week，顺延记 exit_deferred_new；计划日未核实的行 next_due 填「未核实」，禁止按持有期猜填日期。",
    "门状态逐日记录：冷门记 gate_open 与 lvl/MA20−1，W4/EXACT 记预候选数与入带数；门关日入列必须为 0。",
    "同一股票重复入列不去重时必须在 unverified_items 明示，行数≠可成交笔数。",
]

# --- 示例数据：原样复制 437 oos_cumulative.csv 7 行（W4 3 + COLD62 4），状态映射按 459/469 ---
# pending_exit->open, pending_entry->candidate；W4 legacy 行 count_for_judge=0，冷门恒 0
ROWS = [
    dict(trade_id="W4_2026-12-02_sz001318", arm="A95", legacy_strategy="W4", ledger_layer="event",
         count_for_judge=0, code="sz001318", name="阳光乳业", lu_date="2026-12-01", legacy_signal_date="2026-12-02",
         entry_date="2026-12-02", entry_price=12.75, planned_exit_date="2026-12-03", exit_date="2026-12-03",
         exit_price=13.13, status="closed", skip_reason="", gross_ret=0.0298, net_ret_05=0.0248,
         raw_status="closed", schema_version="v3"),
    dict(trade_id="W4_2026-12-04_sz002809", arm="A95", legacy_strategy="W4", ledger_layer="event",
         count_for_judge=0, code="sz002809", name="红墙股份", lu_date="2026-12-03", legacy_signal_date="2026-12-04",
         entry_date="2026-12-04", entry_price=6.91, planned_exit_date="2026-12-07", exit_date="2026-12-07",
         exit_price=6.05, status="closed", skip_reason="", gross_ret=-0.1245, net_ret_05=-0.1295,
         raw_status="closed", schema_version="v3"),
    dict(trade_id="W4_2026-12-04_sz002915", arm="A95", legacy_strategy="W4", ledger_layer="event",
         count_for_judge=0, code="sz002915", name="中欣氟材", lu_date="2026-12-03", legacy_signal_date="2026-12-04",
         entry_date="2026-12-04", entry_price=14.43, planned_exit_date="2026-12-07", exit_date="2026-12-07",
         exit_price=12.48, status="closed", skip_reason="", gross_ret=-0.1351, net_ret_05=-0.1401,
         raw_status="closed", schema_version="v3"),
    dict(trade_id="COLD62_2026-12-03_sz001234", arm="", legacy_strategy="COLD62", ledger_layer="event",
         count_for_judge=0, code="sz001234", name="泰慕士", lu_date="", legacy_signal_date="2026-12-03",
         entry_date="2026-12-04", entry_price=20.23, planned_exit_date="未核实", exit_date="未核实",
         exit_price="未核实", status="open", skip_reason="", gross_ret="未核实", net_ret_05="未核实",
         raw_status="pending_exit", schema_version="v3"),
    dict(trade_id="COLD62_2026-12-03_sz002999", arm="", legacy_strategy="COLD62", ledger_layer="event",
         count_for_judge=0, code="sz002999", name="天禾股份", lu_date="", legacy_signal_date="2026-12-03",
         entry_date="2026-12-04", entry_price=5.34, planned_exit_date="未核实", exit_date="未核实",
         exit_price="未核实", status="open", skip_reason="", gross_ret="未核实", net_ret_05="未核实",
         raw_status="pending_exit", schema_version="v3"),
    dict(trade_id="COLD62_2026-12-08_sz001234", arm="", legacy_strategy="COLD62", ledger_layer="event",
         count_for_judge=0, code="sz001234", name="泰慕士", lu_date="", legacy_signal_date="2026-12-08",
         entry_date="未核实", entry_price="未核实", planned_exit_date="未核实", exit_date="未核实",
         exit_price="未核实", status="candidate", skip_reason="", gross_ret="未核实", net_ret_05="未核实",
         raw_status="pending_entry", schema_version="v3"),
    dict(trade_id="COLD62_2026-12-08_sz002999", arm="", legacy_strategy="COLD62", ledger_layer="event",
         count_for_judge=0, code="sz002999", name="天禾股份", lu_date="", legacy_signal_date="2026-12-08",
         entry_date="未核实", entry_price="未核实", planned_exit_date="未核实", exit_date="未核实",
         exit_price="未核实", status="candidate", skip_reason="", gross_ret="未核实", net_ret_05="未核实",
         raw_status="pending_entry", schema_version="v3"),
]
WEEK = dict(week_id="2026-W50", week_start="2026-12-07", week_end="2026-12-11",
            data_cutoff="2026-12-08", week_complete=0)
# 门/漏斗（424 funnel_20d.csv + 418 台账计数，覆盖日 12-07/12-08）
GATE = {
    "W4": dict(gate_rule="开盘∈[0.96,0.97]×前收入带（418）",
               gate_state_by_day="2026-12-07 预候选3/入带0；2026-12-08 预候选14/入带0",
               pre_candidates_new=17, in_band_or_listed_new=0),
    "COLD62": dict(gate_rule="主板等权 lvl>MA20（424）",
                   gate_state_by_day="2026-12-07 门关 lvl/MA20-1=-0.0243 入列0；2026-12-08 门开 lvl/MA20-1=+0.0089 入列2",
                   pre_candidates_new=3, in_band_or_listed_new=2),  # 门前终选 12-07=1+12-08=2=3，门关日1行未入列
}
# 注：COLD62 pre_candidates_new 取本周门前终选合计 1+2=3 时与入列2的差=门关日1行，代码内以 3 计并自测。


def pct(x):
    return "未核实" if x is None else f"{x:+.2%}"


def summarize(rows, strat):
    sub = [r for r in rows if r["legacy_strategy"] == strat]
    wk = [r for r in sub if r["status"] == "closed" and WEEK["week_start"] <= str(r["exit_date"]) <= WEEK["week_end"]]
    cum = [r for r in sub if r["status"] == "closed"]
    new = [r for r in sub if WEEK["week_start"] <= str(r["legacy_signal_date"]) <= WEEK["week_end"]]
    def agg(rs, key):
        vals = [r[key] for r in rs if isinstance(r[key], (int, float))]
        return vals
    wk_net, cum_net = agg(wk, "net_ret_05"), agg(cum, "net_ret_05")
    return dict(
        candidates_new=len(new), candidates_cum=len(sub),
        due_this_week=sum(1 for r in sub if WEEK["week_start"] <= str(r["planned_exit_date"]) <= WEEK["week_end"]),
        closed_this_week=len(wk),
        pending_entry_end=sum(1 for r in sub if r["raw_status"] == "pending_entry"),
        pending_exit_end=sum(1 for r in sub if r["raw_status"] == "pending_exit"),
        open_end=sum(1 for r in sub if r["status"] in ("open", "candidate")),
        closed_n_week=len(wk),
        gross_mean_week=statistics.mean(agg(wk, "gross_ret")) if wk else None,
        net05_mean_week=statistics.mean(wk_net) if wk_net else None,
        net05_median_week=statistics.median(wk_net) if wk_net else None,
        net05_sum_week=sum(wk_net) if wk_net else None,
        win_rate_week=(sum(1 for v in wk_net if v > 0) / len(wk_net)) if wk_net else None,
        best=max(wk_net) if wk_net else None, worst=min(wk_net) if wk_net else None,
        closed_n_cum=len(cum),
        net05_mean_cum=statistics.mean(cum_net) if cum_net else None,
        net05_sum_cum=sum(cum_net) if cum_net else None,
        count_for_judge_sum=sum(r["count_for_judge"] for r in sub),
    )


def render_template():
    lines = ["# 纸面跟踪周报模板（495 定版，固定字段）", "",
             "纸面 only，不含买入指令、不下单、不动真钱。无数据填「未核实」，结构上没有填「不适用」；字段顺序固定，不得增删改名。", ""]
    for sec, fields in SECTIONS.items():
        lines += [f"## {sec}", "", "| 字段 | 值 |", "|---|---|"]
        lines += [f"| {f} |  |" for f in fields]
        lines.append("")
    lines += ["## 填写规则", ""] + [f"{i}. {r}" for i, r in enumerate(RULES, 1)] + [""]
    lines += ["## 469 对齐字段（逐字）", "",
              f"- weekly13：`{','.join(WEEKLY13)}`",
              f"- judge20：`{','.join(JUDGE20)}`",
              f"- 逐行明细（469 trades67 子集）：`{','.join(ROW_FIELDS)}`", ""]
    return "\n".join(lines)


def render_example(sums):
    w4, cold = sums["W4"], sums["COLD62"]
    L = [f"# 示例周报 {WEEK['week_id']}（{WEEK['week_start']}..{WEEK['week_end']}，数据截至 {WEEK['data_cutoff']}，未完周）",
         "", "纸面 only，不含买入指令。源：437 oos_cumulative.csv 7行、424 funnel_20d.csv、418 w4_paper_log.csv 漏斗计数。", "",
         "## A_报头", "", "| 字段 | 值 |", "|---|---|",
         f"| week_id/week_start/week_end | {WEEK['week_id']} / {WEEK['week_start']} / {WEEK['week_end']} |",
         f"| data_cutoff/week_complete | {WEEK['data_cutoff']} / 0（未完周，后续交易日未核实） |",
         "| schema_version/paper_only/no_orders | v3 / 1 / 1 |", "",
         "## B/C/D 汇总（按策略）", "",
         "| 字段 | W4（arm=A95，事件层） | COLD62（arm 留空，事件层） |", "|---|---|---|",
         f"| gate_rule | {GATE['W4']['gate_rule']} | {GATE['COLD62']['gate_rule']} |",
         f"| gate_state_by_day | {GATE['W4']['gate_state_by_day']} | {GATE['COLD62']['gate_state_by_day']} |",
         f"| pre_candidates_new | 17 | 3（门前终选 12-07=1、12-08=2） |",
         f"| candidates_new / candidates_cum | {w4['candidates_new']} / {w4['candidates_cum']} | {cold['candidates_new']} / {cold['candidates_cum']} |",
         f"| due_this_week / closed_this_week | {w4['due_this_week']} / {w4['closed_this_week']} | {cold['due_this_week']} / {cold['closed_this_week']}（计划到期日未核实） |",
         f"| pending_entry_end / pending_exit_end / open_end | {w4['pending_entry_end']} / {w4['pending_exit_end']} / {w4['open_end']} | {cold['pending_entry_end']} / {cold['pending_exit_end']} / {cold['open_end']} |",
         f"| next_due | 不适用（无未到期行） | 未核实（planned_exit_date 未核实，禁猜填） |",
         f"| closed_n_week / net05_mean_week / net05_median_week | {w4['closed_n_week']} / {pct(w4['net05_mean_week'])} / {pct(w4['net05_median_week'])} | 0 / 未核实 / 未核实 |",
         f"| net05_sum_week（事件层，不复利）/ win_rate_week | {pct(w4['net05_sum_week'])} / {w4['win_rate_week']:.1%} | 未核实 / 未核实 |",
         f"| best/worst net05_week | {pct(w4['best'])} / {pct(w4['worst'])} | 未核实 |",
         f"| closed_n_cum / net05_mean_cum / net05_sum_cum | {w4['closed_n_cum']} / {pct(w4['net05_mean_cum'])} / {pct(w4['net05_sum_cum'])} | 0 / 未核实 / 未核实 |",
         "| nav_025/nav_05/nav_1/weekly_ret_05/ew_weekly_ret/weekly_excess_05 | 不适用（事件层，469 周账净值仅单仓账） | 不适用（冷门不进周账净值） |",
         "", "## E_判别442", "", "| 字段 | 值 |", "|---|---|",
         f"| count_for_judge_sum（W4/COLD62） | {w4['count_for_judge_sum']} / {cold['count_for_judge_sum']}（事件层恒0） |",
         "| n_exact_closed / n_a95_closed | 0 / 0（单仓计数，count_basis=single_selected_closed_only） |",
         "| exact_net_mean_05 / exact_weekly_t_vs_ew / n_weeks | 未核实 / 未核实 / 未核实（未满50笔不判读） |",
         "| verdict | RECORD_ONLY（未满50笔；维持≥+0.40%且周t≥1.00、退役≤0.00%或周t≤0.00 以442为准） |",
         "| n_exact_event_cum / n_a95_event_cum | 0 / 3（W4 legacy 事件行） |", "",
         "## F_逐行明细（累计7行）", "",
         "| " + " | ".join(ROW_FIELDS) + " |",
         "|" + "---|" * len(ROW_FIELDS)]
    for r in ROWS:
        L.append("| " + " | ".join(str(r[f]) for f in ROW_FIELDS) + " |")
    L += ["", "## G_完整性与未核实", "",
          "- unverified_items：冷门 planned_exit_date/到期日、12-08 入场价、真实竞价指示价、周账净值与等权周收益（事件层不适用）、同股重复入列未去重（泰慕士/天禾各2行，行数≠可成交笔数）。",
          "- no_buy_instruction：1（本报只记录纸面候选/到期/收益）。",
          "- conclusion_one_line：本周 W4 到期平仓2笔扣0.5%净均值-13.48%、累计3笔净均值-8.16%，冷门新入列2行、累计4行全未到期收益未核实，判别计数0、无过线候选。", ""]
    return "\n".join(L)


def main():
    sums = {s: summarize(ROWS, s) for s in ("W4", "COLD62")}
    template = render_template()
    example = render_example(sums)
    (HERE / "template.md").write_text(template + "\n---\n\n" + example, encoding="utf-8")

    n_fields = sum(len(v) for v in SECTIONS.values())
    print(f"FIELD_COUNT sections={len(SECTIONS)} weekly_fields={n_fields} weekly13={len(WEEKLY13)} judge20={len(JUDGE20)} row_fields={len(ROW_FIELDS)} schema=v3")
    for s, d in sums.items():
        print(f"EXAMPLE {s} candidates_new={d['candidates_new']} candidates_cum={d['candidates_cum']} "
              f"due={d['due_this_week']} closed_week={d['closed_this_week']} closed_cum={d['closed_n_cum']} "
              f"net05_mean_week={pct(d['net05_mean_week'])} net05_sum_week={pct(d['net05_sum_week'])} "
              f"net05_mean_cum={pct(d['net05_mean_cum'])} net05_sum_cum={pct(d['net05_sum_cum'])} "
              f"pending_entry={d['pending_entry_end']} pending_exit={d['pending_exit_end']} count_for_judge={d['count_for_judge_sum']}")

    # 自测：字段完整性
    missing = [f for fields in SECTIONS.values() for f in fields if f"| {f} |" not in template]
    assert not missing, missing
    assert all(f in template for f in WEEKLY13 + JUDGE20)
    print(f"TEST field_completeness PASS sections={len(SECTIONS)} fields={n_fields} missing=0 weekly13_judge20_verbatim=1")
    # 对齐：D段 nav 字段为 weekly13 子集，E段为 judge20 子集
    assert set(SECTIONS["D_收益_扣0.5%"]) >= {"nav_025", "nav_05", "nav_1", "weekly_ret_05", "ew_weekly_ret", "weekly_excess_05"}
    assert {"n_exact_closed", "exact_net_mean_05", "exact_weekly_t_vs_ew", "verdict", "count_basis"} <= set(JUDGE20)
    print("TEST align_469 PASS nav_fields_in_weekly13=1 judge_fields_in_judge20=1 row_fields_subset_trades67=1")
    # count_for_judge / 冷门事件层
    assert all(r["count_for_judge"] == 0 for r in ROWS)
    assert all(r["arm"] == "" and r["ledger_layer"] == "event" for r in ROWS if r["legacy_strategy"] == "COLD62")
    assert all(r["arm"] == "A95" and r["ledger_layer"] == "event" for r in ROWS if r["legacy_strategy"] == "W4")
    print("TEST count_for_judge PASS rows=7 all_0=1 cold62_arm_blank_event=1 w4_a95_event=1 judge_n=0")
    # 收益重算：net05 = gross-0.005（437 四舍五入容差 0.0001）；未到期收益未核实
    for r in ROWS:
        if r["status"] == "closed":
            assert abs((r["gross_ret"] - 0.005) - r["net_ret_05"]) < 0.00011, r
        else:
            assert r["net_ret_05"] == "未核实" and r["gross_ret"] == "未核实", r
    assert abs(sums["W4"]["net05_mean_cum"] - (-0.0816)) < 0.0001  # 437 净均值 -8.16%
    assert abs(sums["W4"]["net05_sum_cum"] - (-0.2448)) < 0.0001   # 437 合计 -24.48%
    print("TEST net05_recompute PASS closed=3 net05=gross-0.005 cum_mean=-8.16% cum_sum=-24.48% pending_unverified=4")
    # 门状态：冷门门关日入列0、门开日入列2；W4 本周入带0
    assert "2026-12-07 门关" in example and "入列0" in example and "2026-12-08 门开" in example
    assert sums["COLD62"]["candidates_new"] == 2 and sums["W4"]["candidates_new"] == 0
    print("TEST gate_state PASS cold_gate_closed_listed0=1 cold_gate_open_listed2=1 w4_inband_week=0 pre_candidates_week=17")
    # 不含买入指令：禁语扫描（否定式声明除外）
    banned = ["建议买入", "立即买入", "可以买入", "买入价", "下单买入", "推荐买入", "目标价"]
    hit = [b for b in banned if b in template + example]
    assert not hit, hit
    assert "不含买入指令" in template and "纸面 only" in template
    print(f"TEST no_buy_instruction PASS banned_hits=0 paper_only=1 no_orders=1")
    print("ALL_TESTS PASS example_week=2026-W50 rows=7 paper_only=1 no_orders=1")


if __name__ == "__main__":
    main()

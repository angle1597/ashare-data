#!/usr/bin/env python3
"""1345 真纸面台账模板字段完整性校验（只读校验，不改模板、不联网）。
用法: python3 run.py > output.txt 2>&1 ; 退出码 0=PASS。
校验: 三张模板存在、表头与规格逐字一致、无重复字段、空台账(0 数据行)、
      每条冻结规则/触发/判别线都有对应字段承接、report.md 含关键口径词。
"""
import csv, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
START = "2026-12-14"

SCHEMA = {
 "template_daily.csv": "date,is_trading_day,data_status,data_source,data_asof,isst_pit_status,eps_gate_above_tminus1,eps_candidates_tminus1,eps_slots_occupied_eod,eps_entries_today,eps_exits_today,eps_sleeve_weight_open,eps_sleeve_nav_close,eps_sleeve_ret_day,panic_ndn_tminus1,panic_ndn_t,panic_entry_signal,panic_trigger_t,panic_slots_occupied_eod,panic_entries_today,panic_exits_today,panic_sleeve_weight_open,panic_sleeve_nav_close,panic_sleeve_ret_day,combo_nav_close_cost025,combo_nav_close_cost050,combo_nav_close_cost100,combo_ret_day_cost050,ew_nav_close,ew_ret_day,rebalance_flag,rebalance_tau,rebalance_cost_cost050,w4_candidates_today,w4_band_events_today,w4_signal_day,w4_position_code_eod,w4_nav_close_cost025,w4_nav_close_cost050,w4_nav_close_cost100,w4_ret_day_cost050,w4_cum_events_since_20261214,w4_cum_combo_trades_since_20261214,notes,correction_of".split(","),
 "template_trades.csv": "trade_id,line,code,name,signal_date,entry_date,entry_timepoint,entry_price,entry_ref_price,entry_ratio,exit_due_date,exit_date,exit_timepoint,exit_price,exit_reason,deferred_days,slot_id,sleeve_weight_at_entry,notional_capital,lots,shares,fill_fraction_f,gross_ret,cost_rate_primary,net_ret_primary,net_ret_cost025,net_ret_cost100,contribution_primary,status,rng_seed,selection_rank,candidates_that_day,chosen_flag,counts_toward_discrimination,discrimination_layer,source_snapshot,notes".split(","),
 "template_signals.csv": "signal_id,date,line,code,name,stage_reached,pass_universe,pass_pit_nonst,price_signal_day,pass_price_ge3,mask_a,eps_ttm,eps_pub_date,pass_eps_positive,gate_above_tminus1,ndn_tminus1,pass_panic_ndn_ge50,prev_limit_up,limit_up_two_days_ago,pass_no_lu_before,rp60,pass_rp60_le05,open_price,prev_close,open_ratio,pass_open_band,selected,reject_reason,source_snapshot,notes".split(","),
}

# 规则 -> 承接字段（文件名:字段）；任一缺失即 FAIL，防规格与模板漂移
COVERAGE = {
 "eps门above[t-1]": ["template_daily.csv:eps_gate_above_tminus1", "template_signals.csv:gate_above_tminus1"],
 "eps候选maskA&PIT epsTTM>0(pubDate)": ["template_signals.csv:mask_a", "template_signals.csv:eps_ttm",
   "template_signals.csv:eps_pub_date", "template_signals.csv:pass_eps_positive"],
 "eps8槽hold10收盘进出": ["template_daily.csv:eps_slots_occupied_eod", "template_trades.csv:slot_id",
   "template_trades.csv:entry_timepoint", "template_trades.csv:exit_due_date", "template_trades.csv:deferred_days"],
 "恐慌nDN[t-1]>=50触发/3槽hold10": ["template_daily.csv:panic_ndn_tminus1", "template_daily.csv:panic_entry_signal",
   "template_daily.csv:panic_slots_occupied_eod", "template_signals.csv:pass_panic_ndn_ge50"],
 "袖套各半月度再平衡tau*c": ["template_daily.csv:eps_sleeve_weight_open", "template_daily.csv:panic_sleeve_weight_open",
   "template_daily.csv:rebalance_flag", "template_daily.csv:rebalance_tau", "template_daily.csv:rebalance_cost_cost050"],
 "W4前日涨停+前一日无涨停": ["template_signals.csv:prev_limit_up", "template_signals.csv:limit_up_two_days_ago",
   "template_signals.csv:pass_no_lu_before"],
 "W4 rp60<=0.5": ["template_signals.csv:rp60", "template_signals.csv:pass_rp60_le05"],
 "W4开盘比[0.960,0.970]开盘买次日收盘卖": ["template_signals.csv:open_ratio", "template_signals.csv:pass_open_band",
   "template_trades.csv:entry_ratio", "template_trades.csv:exit_reason"],
 "W4单票1万整手f": ["template_trades.csv:notional_capital", "template_trades.csv:lots",
   "template_trades.csv:fill_fraction_f", "template_trades.csv:contribution_primary"],
 "PIT非ST/价>=3/主板含退市": ["template_signals.csv:pass_universe", "template_signals.csv:pass_pit_nonst",
   "template_signals.csv:pass_price_ge3", "template_daily.csv:isst_pit_status"],
 "三档成本0.25/0.5/1%": ["template_daily.csv:combo_nav_close_cost025", "template_daily.csv:combo_nav_close_cost050",
   "template_daily.csv:combo_nav_close_cost100", "template_trades.csv:net_ret_cost025", "template_trades.csv:net_ret_cost100"],
 "对照主板等权+周t原料": ["template_daily.csv:ew_nav_close", "template_daily.csv:ew_ret_day",
   "template_daily.csv:combo_ret_day_cost050", "template_daily.csv:w4_ret_day_cost050"],
 "92判别计数(事件层+组合层双记)": ["template_daily.csv:w4_cum_events_since_20261214",
   "template_daily.csv:w4_cum_combo_trades_since_20261214", "template_trades.csv:counts_toward_discrimination",
   "template_trades.csv:discrimination_layer", "template_trades.csv:net_ret_primary"],
 "选笔可复现(rng/排名/候选数)": ["template_trades.csv:rng_seed", "template_trades.csv:selection_rank",
   "template_trades.csv:candidates_that_day", "template_trades.csv:chosen_flag"],
 "数据状态/来源快照/更正链": ["template_daily.csv:data_status", "template_daily.csv:data_source",
   "template_daily.csv:correction_of", "template_trades.csv:source_snapshot", "template_signals.csv:source_snapshot"],
}

REPORT_KEYS = [START, "above[t-1]", "epsTTM>0", "nDN[t-1]≥50", "rp60≤0.5", "[0.960,0.970]",
               "满50笔", "0.005", "0.01", "周t>2", "未核实", "纸面only"]

def main():
    fails, headers = [], {}
    print(f"SPEC1345 start={START} templates={len(SCHEMA)}")
    for fn, want in SCHEMA.items():
        p = HERE / fn
        if not p.exists():
            fails.append(f"{fn} missing"); print(f"FAIL {fn} missing"); continue
        rows = list(csv.reader(p.open(newline="", encoding="utf-8")))
        got, data = (rows[0] if rows else []), rows[1:]
        headers[fn] = got
        ok = got == want and len(got) == len(set(got)) and len(data) == 0
        print(f"{'PASS' if ok else 'FAIL'} {fn} fields={len(got)} want={len(want)} data_rows={len(data)} dup={len(got)-len(set(got))}")
        if got != want:
            fails.append(f"{fn} header mismatch missing={sorted(set(want)-set(got))} extra={sorted(set(got)-set(want))}")
        if data:
            fails.append(f"{fn} not empty: {len(data)} rows (空模板应为0)")
    for rule, refs in COVERAGE.items():
        miss = [r for r in refs if r.split(":")[1] not in headers.get(r.split(":")[0], [])]
        print(f"{'PASS' if not miss else 'FAIL'} coverage {rule} refs={len(refs)} missing={miss}")
        if miss: fails.append(f"coverage {rule}: {miss}")
    rep = HERE / "report.md"
    text = rep.read_text(encoding="utf-8") if rep.exists() else ""
    miss = [k for k in REPORT_KEYS if k not in text]
    print(f"{'PASS' if not miss else 'FAIL'} report.md keys={len(REPORT_KEYS)} missing={miss}")
    if miss: fails.append(f"report keys {miss}")
    total = sum(len(v) for v in SCHEMA.values())
    print(f"SUMMARY fields_total={total} rules_covered={len(COVERAGE)} fails={len(fails)}")
    for f in fails: print("FAILDETAIL", f)
    print("RESULT", "PASS" if not fails else "FAIL")
    return 0 if not fails else 1

if __name__ == "__main__":
    sys.exit(main())

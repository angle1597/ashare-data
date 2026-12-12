#!/usr/bin/env python3
"""1371 eps台账首日空表生成器（纸面only，不下单、不联网、不回测）。
按1345模板字段（daily45/trades37/signals30，字段清单经PAT拉取
research/helper/1345_paper-ledger-spec/template_*.csv核实）生成2026-12-14
首日三张表：表头+1行预填。冻结值（1353）：seed=0双流、基日2026-12-11净值=1.0、
eps分数槽位eps_ttm留待填、name留空。1350预演eps候选1只sz001234预填入
trades/signals占位行；价格/eps值/门状态等未核实一律留空，不编造。
用法: python3 run.py > output.txt 2>&1 ; 退出码0=PASS。生成 daily.csv/trades.csv/signals.csv 于同目录。
"""
import csv, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DAY = "2026-12-14"
BASE_DAY = "2026-12-11"
SEED = "0"
CODE = "sz001234"

SCHEMA = {
 "daily.csv": "date,is_trading_day,data_status,data_source,data_asof,isst_pit_status,eps_gate_above_tminus1,eps_candidates_tminus1,eps_slots_occupied_eod,eps_entries_today,eps_exits_today,eps_sleeve_weight_open,eps_sleeve_nav_close,eps_sleeve_ret_day,panic_ndn_tminus1,panic_ndn_t,panic_entry_signal,panic_trigger_t,panic_slots_occupied_eod,panic_entries_today,panic_exits_today,panic_sleeve_weight_open,panic_sleeve_nav_close,panic_sleeve_ret_day,combo_nav_close_cost025,combo_nav_close_cost050,combo_nav_close_cost100,combo_ret_day_cost050,ew_nav_close,ew_ret_day,rebalance_flag,rebalance_tau,rebalance_cost_cost050,w4_candidates_today,w4_band_events_today,w4_signal_day,w4_position_code_eod,w4_nav_close_cost025,w4_nav_close_cost050,w4_nav_close_cost100,w4_ret_day_cost050,w4_cum_events_since_20261214,w4_cum_combo_trades_since_20261214,notes,correction_of".split(","),
 "trades.csv": "trade_id,line,code,name,signal_date,entry_date,entry_timepoint,entry_price,entry_ref_price,entry_ratio,exit_due_date,exit_date,exit_timepoint,exit_price,exit_reason,deferred_days,slot_id,sleeve_weight_at_entry,notional_capital,lots,shares,fill_fraction_f,gross_ret,cost_rate_primary,net_ret_primary,net_ret_cost025,net_ret_cost100,contribution_primary,status,rng_seed,selection_rank,candidates_that_day,chosen_flag,counts_toward_discrimination,discrimination_layer,source_snapshot,notes".split(","),
 "signals.csv": "signal_id,date,line,code,name,stage_reached,pass_universe,pass_pit_nonst,price_signal_day,pass_price_ge3,mask_a,eps_ttm,eps_pub_date,pass_eps_positive,gate_above_tminus1,ndn_tminus1,pass_panic_ndn_ge50,prev_limit_up,limit_up_two_days_ago,pass_no_lu_before,rp60,pass_rp60_le05,open_price,prev_close,open_ratio,pass_open_band,selected,reject_reason,source_snapshot,notes".split(","),
}
WANT = {"daily.csv": 45, "trades.csv": 37, "signals.csv": 30}

def row(fname, **kw):
    r = {f: "" for f in SCHEMA[fname]}
    for k, v in kw.items():
        assert k in r, f"{fname} unknown field {k}"
        r[k] = str(v)
    return r

# 首日预填：净值=基日1.0（12-14收盘后更新，日收益留空）；占用/计数=0；
# eps候选数=1（1350预演）；门/nDN/价格未核实留空；data_status=missing表示首日数据未到、非ok冒充
ROWS = {
 "daily.csv": row("daily.csv", date=DAY, is_trading_day=1, data_status="missing",
   isst_pit_status="unknown", eps_candidates_tminus1=1,
   eps_slots_occupied_eod=0, eps_entries_today=0, eps_exits_today=0,
   eps_sleeve_weight_open="0.5", eps_sleeve_nav_close="1.0",
   panic_slots_occupied_eod=0, panic_entries_today=0, panic_exits_today=0,
   panic_sleeve_weight_open="0.5", panic_sleeve_nav_close="1.0",
   combo_nav_close_cost025="1.0", combo_nav_close_cost050="1.0", combo_nav_close_cost100="1.0",
   ew_nav_close="1.0", w4_candidates_today=0, w4_band_events_today=0, w4_signal_day=0,
   w4_nav_close_cost025="1.0", w4_nav_close_cost050="1.0", w4_nav_close_cost100="1.0",
   w4_cum_events_since_20261214=0, w4_cum_combo_trades_since_20261214=0,
   notes=f"day1_prefill;base_day={BASE_DAY}_nav=1.0;seed={SEED}_dual_stream;eps_candidate_1350={CODE};close_data_pending_unverified"),
 "trades.csv": row("trades.csv", trade_id=f"20261214-eps_cold-{CODE}-1", line="eps_cold",
   code=CODE, name="", entry_date=DAY, entry_timepoint="close", slot_id=1,
   cost_rate_primary="0.005", rng_seed=SEED, selection_rank=1, candidates_that_day=1,
   notes="day1_prefill_placeholder;name_blank_frozen;entry_price_signal_date_gate_unverified_blank;not_filled"),
 "signals.csv": row("signals.csv", signal_id=f"20261214-eps_cold-{CODE}", date=DAY,
   line="eps_cold", code=CODE, name="",
   notes="day1_prefill_placeholder;name_blank_frozen;eps_ttm_slot_blank_pending;pass_fields_unverified_blank"),
}

def main():
    fails = []
    def check(label, ok, detail=""):
        print(f"{'PASS' if ok else 'FAIL'} {label} {detail}".rstrip())
        if not ok: fails.append(label)
    print(f"GEN1371 day={DAY} base_day={BASE_DAY} base_nav=1.0 seed={SEED} candidate={CODE} tables=3")
    for fname, fields in SCHEMA.items():
        with open(HERE / fname, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=fields); w.writeheader(); w.writerow(ROWS[fname])
    data = {}
    for fname, fields in SCHEMA.items():
        with open(HERE / fname, newline="", encoding="utf-8") as fh:
            rd = list(csv.DictReader(fh)); hdr = rd and list(rd[0].keys())
        data[fname] = rd[0] if rd else {}
        check(fname, hdr == fields and len(fields) == WANT[fname] and len(rd) == 1
              and len(set(fields)) == len(fields),
              f"fields={len(fields)} want={WANT[fname]} data_rows={len(rd)} dup={len(fields)-len(set(fields))} header_exact={hdr==fields}")
    d, t, s = data["daily.csv"], data["trades.csv"], data["signals.csv"]
    navs = [d[k] for k in ("eps_sleeve_nav_close","panic_sleeve_nav_close","combo_nav_close_cost025",
            "combo_nav_close_cost050","combo_nav_close_cost100","ew_nav_close",
            "w4_nav_close_cost025","w4_nav_close_cost050","w4_nav_close_cost100")]
    check("daily_frozen", d["date"] == DAY and d["is_trading_day"] == "1" and all(v == "1.0" for v in navs)
          and d["eps_sleeve_weight_open"] == "0.5" and d["panic_sleeve_weight_open"] == "0.5"
          and float(d["eps_sleeve_weight_open"]) + float(d["panic_sleeve_weight_open"]) == 1.0
          and d["eps_candidates_tminus1"] == "1" and d["eps_slots_occupied_eod"] == "0"
          and d["panic_slots_occupied_eod"] == "0" and d["w4_cum_events_since_20261214"] == "0"
          and d["data_status"] == "missing" and d["eps_sleeve_ret_day"] == "" and d["combo_ret_day_cost050"] == "",
          f"date={d['date']} navs_all_1.0={all(v=='1.0' for v in navs)} weights=0.5+0.5 eps_candidates={d['eps_candidates_tminus1']}")
    check("trades_frozen", t["line"] == "eps_cold" and t["code"] == CODE and t["name"] == ""
          and t["entry_date"] == DAY and t["entry_timepoint"] == "close" and t["slot_id"] == "1"
          and t["cost_rate_primary"] == "0.005" and t["rng_seed"] == SEED
          and t["candidates_that_day"] == "1" and t["selection_rank"] == "1"
          and t["entry_price"] == "" and t["status"] == "" and t["chosen_flag"] == "",
          f"code={t['code']} name_blank={t['name']==''} seed={t['rng_seed']} cost={t['cost_rate_primary']} price_blank={t['entry_price']==''}")
    check("signals_frozen", s["date"] == DAY and s["line"] == "eps_cold" and s["code"] == CODE
          and s["name"] == "" and s["eps_ttm"] == "" and s["selected"] == "" and s["pass_eps_positive"] == "",
          f"code={s['code']} name_blank={s['name']==''} eps_ttm_slot_blank={s['eps_ttm']==''}")
    check("no_fabrication", d["eps_gate_above_tminus1"] == "" and d["panic_ndn_tminus1"] == ""
          and t["signal_date"] == "" and s["price_signal_day"] == "" and s["gate_above_tminus1"] == "",
          "gate/ndn/signal_date/price blank=unverified")
    print(f"SUMMARY fields_total={sum(WANT.values())} tables=3 rows_each=1 fails={len(fails)}")
    print("RESULT " + ("PASS" if not fails else "FAIL"))
    return 0 if not fails else 1

if __name__ == "__main__":
    sys.exit(main())

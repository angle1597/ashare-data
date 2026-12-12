#!/usr/bin/env python3
"""1373 auction(1368) -> ledger(1345 via 1371 headers) field-map + synthetic 3-case e2e check.
0 network, 0 backtest. Headers copied verbatim from 1371 signals.csv(30)/daily.csv(45) fetched via PAT.
1368 row fields (from its run.py/output.txt): ok={code,auction_price,auction_time,auction_volume,
volume_unit,open_ratio,pass_open_band,reject_reason,data_status,source,notes};
missing={code,auction_price=None,open_ratio=None,pass_open_band=None,reject_reason=no_open_price,
data_status=missing_auction,notes} (no auction_time/volume/source keys)."""
import csv, io

SIGNALS = "signal_id,date,line,code,name,stage_reached,pass_universe,pass_pit_nonst,price_signal_day,pass_price_ge3,mask_a,eps_ttm,eps_pub_date,pass_eps_positive,gate_above_tminus1,ndn_tminus1,pass_panic_ndn_ge50,prev_limit_up,limit_up_two_days_ago,pass_no_lu_before,rp60,pass_rp60_le05,open_price,prev_close,open_ratio,pass_open_band,selected,reject_reason,source_snapshot,notes".split(",")
DAILY = "date,is_trading_day,data_status,data_source,data_asof,isst_pit_status,eps_gate_above_tminus1,eps_candidates_tminus1,eps_slots_occupied_eod,eps_entries_today,eps_exits_today,eps_sleeve_weight_open,eps_sleeve_nav_close,eps_sleeve_ret_day,panic_ndn_tminus1,panic_ndn_t,panic_entry_signal,panic_trigger_t,panic_slots_occupied_eod,panic_entries_today,panic_exits_today,panic_sleeve_weight_open,panic_sleeve_nav_close,panic_sleeve_ret_day,combo_nav_close_cost025,combo_nav_close_cost050,combo_nav_close_cost100,combo_ret_day_cost050,ew_nav_close,ew_ret_day,rebalance_flag,rebalance_tau,rebalance_cost_cost050,w4_candidates_today,w4_band_events_today,w4_signal_day,w4_position_code_eod,w4_nav_close_cost025,w4_nav_close_cost050,w4_nav_close_cost100,w4_ret_day_cost050,w4_cum_events_since_20261214,w4_cum_combo_trades_since_20261214,notes,correction_of".split(",")

# (1368 field, ledger target, transform, gap?)
MAP = [
 ("code (bare 6-digit)","signals.code","prefix 6/9->sh,0/2/3->sz (1371 uses sz001234); signal_id=YYYYMMDD-w4_auction-<prefixed>",""),
 ("auction_price","signals.open_price","float->str; None->blank (never 0)",""),
 ("(template prev_close, denominator)","signals.prev_close","template value, NOT source prev_close (1368 keeps template on mismatch)","1368 row does not carry prev_close: mapper must receive template_prev separately"),
 ("open_ratio","signals.open_ratio","round 6dp; None->blank",""),
 ("pass_open_band True/False/None","signals.pass_open_band","1/0/blank (None never 0: missing != band-out)",""),
 ("reject_reason ''/outside_band/no_open_price","signals.reject_reason","verbatim; ''->blank",""),
 ("source sina_hq/tencent_current_pre0930","signals.source_snapshot","fold: source@date auction_time","no dedicated source column"),
 ("auction_time","signals.source_snapshot+notes","fold into snapshot string","no dedicated column"),
 ("auction_volume+volume_unit","signals.notes","fold auction_volume=<raw>;volume_unit=unit_unverified","no dedicated column; unit unverified"),
 ("data_status ok/missing_auction","signals.notes + daily.data_status/notes","row: notes tag data_status=...; daily: see aggregation","no signals.data_status column"),
 ("notes (partial_missing/mismatch/parse_error)","signals.notes","verbatim, ';'-joined with folded tags",""),
 ("(derived) selected","signals.selected","1 only if pass=1 and chosen later; mapper leaves blank pending selection step","1368 does not decide selection"),
 ("count(rows)","daily.w4_candidates_today","int",""),
 ("count(pass=1)","daily.w4_band_events_today","int; ALL missing -> blank not 0 (1358 via 1368 report)",""),
 ("any(pass=1)","daily.w4_signal_day","1/0; all missing -> blank",""),
 ("(batch) source/attempt log","daily.data_source/data_asof/notes","source name; asof=date auction_time; partial_missing tag","daily has no auction-specific source column"),
]

def prefixed(code): return ("sh" if code[0] in "69" else "sz") + code

def to_signal(row, date, template_prev):
    s = {k: "" for k in SIGNALS}
    code = prefixed(row["code"])
    s.update(signal_id=f"{date.replace('-','')}-w4_auction-{code}", date=date, line="w4_auction",
             code=code, stage_reached="auction", prev_close=f"{template_prev:.2f}",
             reject_reason=row["reject_reason"])
    tags = [f"data_status={row['data_status']}"]
    if row["auction_price"] is not None:
        s["open_price"] = f"{row['auction_price']:.2f}"
        s["open_ratio"] = f"{row['open_ratio']:.6f}"
        s["pass_open_band"] = "1" if row["pass_open_band"] else "0"
        s["source_snapshot"] = f"{row.get('source','')}@{date} {row.get('auction_time','')}"
        tags.append(f"auction_volume={row.get('auction_volume','')};volume_unit={row.get('volume_unit','')}")
    # missing: open_price/open_ratio/pass_open_band/selected/source_snapshot stay blank
    if row.get("notes"): tags.append(row["notes"])
    s["notes"] = ";".join(tags)
    return s

def to_daily(signals, date):
    d = {k: "" for k in DAILY}
    judged = [s for s in signals if s["pass_open_band"] in ("0", "1")]
    band = [s for s in signals if s["pass_open_band"] == "1"]
    d.update(date=date, is_trading_day="1", w4_candidates_today=str(len(signals)))
    if judged:
        d["w4_band_events_today"] = str(len(band)); d["w4_signal_day"] = "1" if band else "0"
        d["data_status"] = "ok" if len(judged) == len(signals) else "partial_missing_auction"
    else:  # all missing: band/signal blank not 0
        d["data_status"] = "missing_auction"
    d["notes"] = f"auction_judged={len(judged)}/{len(signals)};auction_missing={len(signals)-len(judged)}"
    return d

def main():
    print("1373 auction-ledger field map, synthetic only, 0 network, 0 backtest")
    print(f"headers signals={len(SIGNALS)} daily={len(DAILY)} (1371 verbatim)")
    for a, b, t, g in MAP: print(f"MAP {a} -> {b} | {t}" + (f" | GAP {g}" if g else ""))
    date, prev = "2026-12-14", 10.00
    rows = [  # 1368-shaped synthetic rows: in-band / out-band / missing
      {"code":"600000","auction_price":9.65,"auction_time":"09:25:03","auction_volume":"123456","volume_unit":"unit_unverified","open_ratio":0.965,"pass_open_band":True,"reject_reason":"","data_status":"ok","source":"sina_hq","notes":"partial_missing_1/3"},
      {"code":"000001","auction_price":9.90,"auction_time":"09:25:03","auction_volume":"123456","volume_unit":"unit_unverified","open_ratio":0.99,"pass_open_band":False,"reject_reason":"outside_band","data_status":"ok","source":"sina_hq","notes":"partial_missing_1/3"},
      {"code":"600001","auction_price":None,"open_ratio":None,"pass_open_band":None,"reject_reason":"no_open_price","data_status":"missing_auction","notes":"missing_row;partial_missing_1/3"},
    ]
    sigs = [to_signal(r, date, prev) for r in rows]
    daily = to_daily(sigs, date)
    for s in sigs: print("SIGNAL", {k: s[k] for k in ("signal_id","code","open_price","prev_close","open_ratio","pass_open_band","selected","reject_reason","source_snapshot","notes")})
    print("DAILY", {k: daily[k] for k in ("date","data_status","w4_candidates_today","w4_band_events_today","w4_signal_day","notes")})
    # CSV round-trip: header exact, blanks stay blank
    buf = io.StringIO(); w = csv.DictWriter(buf, fieldnames=SIGNALS); w.writeheader(); w.writerows(sigs)
    back = list(csv.DictReader(io.StringIO(buf.getvalue())))
    checks = []
    def ck(name, cond): checks.append((name, bool(cond))); print(f"CHECK1373 {name} {'PASS' if cond else 'FAIL'}")
    ck("headers_30_45_no_dup", len(SIGNALS)==30 and len(DAILY)==45 and len(set(SIGNALS))==30 and len(set(DAILY))==45)
    ck("inband_pass1_reject_blank", sigs[0]["pass_open_band"]=="1" and sigs[0]["reject_reason"]=="" and sigs[0]["open_price"]=="9.65" and sigs[0]["open_ratio"]=="0.965000")
    ck("outband_pass0_outside_band", sigs[1]["pass_open_band"]=="0" and sigs[1]["reject_reason"]=="outside_band")
    m = sigs[2]
    ck("missing_all_blank_not_zero", m["open_price"]=="" and m["open_ratio"]=="" and m["pass_open_band"]=="" and m["selected"]=="" and m["source_snapshot"]=="")
    ck("missing_reason_and_status_tag", m["reject_reason"]=="no_open_price" and "data_status=missing_auction" in m["notes"] and "missing_row" in m["notes"])
    ck("missing_prev_close_kept_template", m["prev_close"]=="10.00")
    ck("code_prefix_sh_sz", [s["code"] for s in sigs]==["sh600000","sz000001","sh600001"])
    ck("folded_source_time_volume", "sina_hq@2026-12-14 09:25:03" in sigs[0]["source_snapshot"] and "volume_unit=unit_unverified" in sigs[0]["notes"])
    ck("selected_blank_pending", all(s["selected"]=="" for s in sigs))
    ck("daily_aggregation_3_1_1_partial", daily["w4_candidates_today"]=="3" and daily["w4_band_events_today"]=="1" and daily["w4_signal_day"]=="1" and daily["data_status"]=="partial_missing_auction")
    ck("daily_counts_match_signals", int(daily["w4_band_events_today"])==sum(s["pass_open_band"]=="1" for s in sigs))
    ck("csv_roundtrip_blanks", back[2]["pass_open_band"]=="" and back[0]["pass_open_band"]=="1" and list(back[0])==SIGNALS)
    allmiss = to_daily([to_signal(rows[2], date, prev)], date)
    ck("all_missing_daily_blank_not_zero", allmiss["w4_band_events_today"]=="" and allmiss["w4_signal_day"]=="" and allmiss["data_status"]=="missing_auction" and allmiss["w4_candidates_today"]=="1")
    print(f"all_missing_daily { {k: allmiss[k] for k in ('w4_candidates_today','w4_band_events_today','w4_signal_day','data_status')} }")
    n = sum(c for _, c in checks)
    print(f"SUMMARY1373 checks={n}/{len(checks)} {'PASS' if n==len(checks) else 'FAIL'} cases=3 map_rows={len(MAP)} gaps={sum(1 for m in MAP if m[3])} network=0 backtest=0")
    print("unverified: live auction values, volume unit, selected-step rule, daily data_status enum (partial_missing_auction proposed, not in 1345/1371), line name w4_auction proposed")
    return 0 if n == len(checks) else 1

if __name__ == "__main__":
    raise SystemExit(main())

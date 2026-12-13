# 1653 MOCK rehearsal: fill 1648 12-14 execution sheet with 2026-12-11 data.
# MOCK only: no judgement, no real signal list / recommendation, no orders.
import csv, gzip, collections, statistics
P="/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
rows=[]
with gzip.open(P,"rt",newline="") as f:
    for r in csv.DictReader(f):
        if r["date"] in ("2026-12-10","2026-12-11"): rows.append(r)
by=collections.defaultdict(list)
for r in rows: by[r["date"]].append(r)
for d in sorted(by):
    rs=by[d]
    blanks={c:sum(1 for r in rs if r[c]=="") for c in rs[0]}
    rets=[float(r["close"])/float(r["prev_close"])-1 for r in rs if r["close"] and r["prev_close"]]
    print(f"MOCK_DATA date={d} rows={len(rs)} blanks={ {k:v for k,v in blanks.items() if v} } eqw_ret={statistics.mean(rets)*100:+.4f}% n_ret={len(rets)}")
# status: FILLED_MOCK / APPROX_MOCK (filled w/ approx source) / MISSING
F=[
("preopen","gate_above_tminus1","APPROX_MOCK","True ratio=+2.6414% (1638 approx, panel recheck pending)"),
("preopen","gate_level_ma20_ratio","APPROX_MOCK","+2.6414% (1638)"),
("preopen","n_elig_62","APPROX_MOCK","2908 isST-unknown approx (1638); carry-1208 sens=2826"),
("preopen","n_mask_62","APPROX_MOCK","4 isST-unknown approx (1638); codes NOT listed by design"),
("preopen","n_candidates_w4","APPROX_MOCK","20 provisional (1638 funnel 3191->56->41->21->20)"),
("preopen","candidate_codes","MISSING","not generated: MOCK rehearsal, no signal list/recommendation"),
("preopen","shuffle_order","MISSING","1630 frozen json absent locally (1638/1648)"),
("preopen","slots_empty_8","FILLED_MOCK","8 empty slots by day-1 definition"),
("preopen","slot_weight","FILLED_MOCK","0.125 per slot"),
("preopen","candidate_frozen","MISSING","PROVISIONAL only: isST/amount blank 12-09..11"),
("preopen","preselected_limit","MISSING","not generated: MOCK, no preselection as recommendation"),
("preopen","preselect_hash","MISSING","not generated with preselection"),
("preopen","slot_free_limit","FILLED_MOCK","free (day-1 empty)"),
("preopen","slot_free_print","FILLED_MOCK","free (day-1 empty)"),
("preopen","prev_close","FILLED_MOCK","3191/3191 present on 2026-12-11, blank=0 (aggregate only)"),
("preopen","limit_price_formula","FILLED_MOCK","0.97*prev_close (formula only, per-code values not listed)"),
("preopen","strict_flag","APPROX_MOCK","all 1 among 20 provisional (1638, unadjusted approx)"),
("preopen","rp60","APPROX_MOCK","computable 20/20 provisional, unadjusted approx (1638)"),
("preopen","limit_up_flag","APPROX_MOCK","56 limit-up approx on 2026-12-11 (1638, unadjusted >=9.5%)"),
("preopen","data_status","FILLED_MOCK","MOCK_PROVISIONAL"),
("preopen","missing_reason","FILLED_MOCK","is_st/amount/turnover blank; name/preclose/first_min_source absent"),
("preopen","notes","FILLED_MOCK","MOCK rehearsal only, no judgement"),
("t0925","auction_open","MISSING","no auction snapshot source for mock day; daily open not substituted"),
("t0925","open_ratio","MISSING","depends on auction_open"),
("t0925","open_class","MISSING","depends on auction_open"),
("t0925","limit_event_fill","MISSING","no auction print; no fill assumed in MOCK"),
("t0925","limit_fill_price","MISSING","no fill assumed in MOCK"),
("t0925","print_inband","MISSING","depends on auction_open"),
("t0925","snapshot_status","MISSING","snapshot source status unverified (1638/1648)"),
("t0932","first_min_price","MISSING","first-min source unsettled (1638); daily price not substituted"),
("t0932","first_min_time","MISSING","no first-min source"),
("t0932","first_min_source","MISSING","source unsettled (1638)"),
("t0932","print_event_fill","MISSING","no first-min price; no fill assumed"),
("t0932","print_fill_price","MISSING","no fill assumed"),
("t0932","print_slippage_pct","MISSING","no fill assumed"),
("close","daily_open","FILLED_MOCK","3191/3191 present on 2026-12-11, blank=0 (aggregate only)"),
("close","snapshot_dev_pct","MISSING","no auction snapshot to compare"),
("close","anomaly_count","MISSING","depends on snapshot_dev_pct"),
("close","n_candidates_frozen","MISSING","cannot freeze: isST/amount missing"),
("close","n_strict","APPROX_MOCK","20 provisional strict (1638)"),
("close","n_inband","MISSING","no auction_open"),
("close","n_leak_lt096","MISSING","no auction_open"),
("close","n_above097","MISSING","no auction_open"),
("close","elig_entry_recheck","MISSING","entry-day elig only knowable on entry day (1648)"),
("close","sealed_substitute_status","MISSING","no entry/no picks generated in MOCK"),
("close","entry_price_raw","MISSING","no picks generated in MOCK"),
("close","entry_price_fwdadj","MISSING","no fwd-adj source in 3y daily (unadjusted)"),
("close","planned_exit_date","MISSING","no entry in MOCK"),
("close","slot_capital_3cost","MISSING","no fills in MOCK"),
("close","portfolio_nav","MISSING","no fills in MOCK"),
("close","benchmark_eqw_ret_mockday","FILLED_MOCK","see MOCK_DATA 2026-12-11 eqw_ret (1638: +0.5327%, n=3191)"),
("close","exit_date","MISSING","no entry in MOCK"),
("close","exit_close","MISSING","no entry in MOCK"),
("close","exit_delay_reason","MISSING","no entry in MOCK"),
("close","gross_ret","MISSING","no fills; no return judgement in MOCK"),
("close","net_ret_025","MISSING","no fills"),
("close","net_ret_05","MISSING","no fills"),
("close","net_ret_10","MISSING","no fills"),
("close","cum_net05_factor","MISSING","no fills"),
]
cnt=collections.Counter(); per=collections.defaultdict(collections.Counter)
for tp,name,st,val in F:
    print(f"FIELD {tp} {name} {st} {val}")
    cnt[st]+=1; per[tp][st]+=1; per[tp]["TOTAL"]+=1
for tp in ("preopen","t0925","t0932","close"):
    c=per[tp]; print(f"COUNT {tp} total={c['TOTAL']} filled_mock={c['FILLED_MOCK']} approx_mock={c['APPROX_MOCK']} missing={c['MISSING']}")
print(f"SUMMARY total_fields={len(F)} filled_mock={cnt['FILLED_MOCK']} approx_mock={cnt['APPROX_MOCK']} fillable={cnt['FILLED_MOCK']+cnt['APPROX_MOCK']} missing={cnt['MISSING']}")
print("STATUS MOCK_ONLY no_judgement no_signal_list no_recommendation no_orders data_asof=2026-12-11 mock_for=2026-12-14_sheet(1648)")

# aucseries_202612.parquet schema verified 2026-12-18 from parquet footer (file 1190430 bytes, Release auction, updated 2026-12-17T15:24:11Z)
# columns: date str, code str, time str, price float64, matched_vol int64, unmatched_vol int64, unmatched_dir int64
# footer stats: date max 2026-12-17, code range 000001..605599, time range 09:15:00..15:00:00
# local env has no pyarrow/fastparquet: row counts and per-code snapshot cadence UNVERIFIED
cols=["date","code","time","price","matched_vol","unmatched_vol","unmatched_dir"]
need={"fill_proxy":"last snapshot <=09:25:00 matched_vol = auction matched volume proxy","price_proxy":"last snapshot <=09:25:00 price = virtual match/open proxy","imbalance":"unmatched_vol x unmatched_dir at <=09:25:00 = residual buy/sell pressure"}
print("aucseries_202612 size 1190430 updated 2026-12-17T15:24:11Z date_max 2026-12-17 time_range 09:15:00..15:00:00")
print("columns",cols)
for k,v in need.items(): print("prereg_proxy",k,"=",v)
print("caveats: snapshot cadence/row counts unverified (no local parquet engine); time max 15:00:00 suggests rows beyond auction window exist, MUST filter time<=09:25:00; matched_vol unit (shares vs lots) unverified; formal auc_202612 still unverified (6510), proxy != formal match")
print("verdict: aucseries字段齐全可代理96项填充/滑点,预注册口径=09:25前最后一快照price/matched_vol/unmatched,单位与节奏未核实")
print("formal_pass=0")

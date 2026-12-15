#!/usr/bin/env python3
"""4083 isST快照今日第二跑与台账更新 (paper only, formal_pass=0).
按4043值班规格v1/4033口径: 新浪名称快照当日截面, 80只/批 sleep0.6,
403/429立刻停当日零重试不绕过; 非PIT、不回填历史;
连续计数按4037/4043: 无baostock同日对照=pending不增计数,
consecutive_pass_real=0, 等价性未启用。"""
import csv, datetime as dt, hashlib, math, pathlib, re, time
import urllib.error, urllib.request
import pandas as pd

W = pathlib.Path.home() / "workspace"
SRC = W / "data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE / "output.txt"
DATE = "2026-12-15"
FIELDS = ["date","symbol","name","name_has_ST","fetch_ts","source"]
SOURCE = "sina_hq_name_snapshot"
TZ = dt.timezone(dt.timedelta(hours=8), "Asia/Shanghai")
BATCH, SLEEP = 80, 0.6
assert BATCH <= 80 and SLEEP >= 0.5
lines=[]
def p(s=""):
    print(s, flush=True); lines.append(s)

p("4083 isST快照今日第二跑与台账更新 (paper only, 不下单, formal_pass=0)")
p(f"CONFIG snapshot_date={DATE} batch={BATCH} sleep={SLEEP} source={SOURCE} spec=4043_duty_v1+4037_equivalence_v1 scope=same_day_cross_section_only_not_PIT_no_backfill")

latest=None
for ch in pd.read_csv(SRC, usecols=["date"], chunksize=500_000):
    m=ch["date"].max(); latest=m if latest is None or m>latest else latest
parts=[]
for ch in pd.read_csv(SRC, usecols=["date","symbol"], dtype={"symbol":str}, chunksize=500_000):
    parts.append(ch[ch["date"]==latest])
uni=sorted(pd.concat(parts)["symbol"].dropna().unique())
p(f"UNIVERSE panel_latest_date={latest} universe_date={latest} symbols={len(uni)} universe_stale_note=panel_latest_is_prev_trading_day_unverified_calendar")

snap = HERE / f"snapshot_{DATE}_run2.csv"
done={}
if snap.exists():
    with snap.open(newline="",encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row.get("symbol") and (row.get("name") or "").strip():
                done[row["symbol"]]=row
todo=[s for s in uni if s not in done]
p(f"RESUME snapshot_file={snap.name} exists={snap.exists()} already_done_nonempty={len([s for s in uni if s in done])} todo={len(todo)}")

batches=[todo[i:i+BATCH] for i in range(0,len(todo),BATCH)]
requests_made=batches_done=fetched=0
stop_reason="none"; new_rows=[]
for bi,batch in enumerate(batches):
    if bi>0: time.sleep(SLEEP)
    url="https://hq.sinajs.cn/list="+",".join(batch)
    req=urllib.request.Request(url,headers={"Referer":"https://finance.sina.com.cn","User-Agent":"Mozilla/5.0"})
    fetch_ts=dt.datetime.now(TZ).isoformat(timespec="seconds")
    requests_made+=1
    try:
        with urllib.request.urlopen(req,timeout=15) as r:
            status=r.status; body=r.read().decode("gbk",errors="replace")
    except urllib.error.HTTPError as e:
        status=e.code
        stop_reason="403_429_stop_no_bypass_no_retry" if status in (403,429) else f"http_error_{status}_stop"
        p(f"FETCH batch={bi+1}/{len(batches)} status={status} stop={stop_reason} completed_batches={batches_done}")
        break
    except Exception as e:
        stop_reason=f"network_error_stop:{type(e).__name__}:{e}"
        p(f"FETCH batch={bi+1}/{len(batches)} status=ERR stop={stop_reason} completed_batches={batches_done}")
        break
    if status!=200:
        stop_reason=f"http_status_{status}_stop"
        p(f"FETCH batch={bi+1}/{len(batches)} status={status} stop={stop_reason}")
        break
    got=dict(re.findall(r'hq_str_(\w+)="([^"]*)"',body))
    nonempty=0
    for s in batch:
        raw=got.get(s,""); name=raw.split(",")[0].strip() if raw else ""
        nonempty+=bool(name)
        new_rows.append({"date":DATE,"symbol":s,"name":name,
            "name_has_ST":(int("ST" in name.upper()) if name else ""),
            "fetch_ts":fetch_ts,"source":SOURCE})
    batches_done+=1; fetched+=len(batch)
    p(f"FETCH batch={bi+1}/{len(batches)} status=200 requested={len(batch)} name_nonempty={nonempty} fetch_ts={fetch_ts}")
trig=int(stop_reason.startswith("403_429"))
p(f"FETCH_SUMMARY requests_made={requests_made} batches_total={len(batches)} batches_done={batches_done} fetched_rows={fetched} stop_reason={stop_reason} triggered_403_429={trig}")

merged={}
if snap.exists():
    with snap.open(newline="",encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row.get("symbol"): merged[row["symbol"]]={k:row.get(k,"") for k in FIELDS}
for row in new_rows:
    old=merged.get(row["symbol"])
    if old is None or (row["name"] and not (old.get("name") or "").strip()):
        merged[row["symbol"]]=row
rows=[merged[s] for s in sorted(merged)]
with snap.open("w",newline="",encoding="utf-8") as f:
    w=csv.DictWriter(f,fieldnames=FIELDS); w.writeheader(); w.writerows(rows)
sha=hashlib.sha256(snap.read_bytes()).hexdigest()
p(f"SNAPSHOT file={snap.name} fields={','.join(FIELDS)} rows_written={len(rows)} sha256={sha}")

# 4043 hard gates
uni_set=set(uni)
in_uni=[r for r in rows if r["symbol"] in uni_set]
def preopen(r):
    try:
        t=dt.datetime.fromisoformat(r["fetch_ts"])
        return t.date().isoformat()==DATE and t.time()<dt.time(9,30)
    except Exception: return False
covered=[r for r in in_uni if (r["name"] or "").strip() and preopen(r)]
st1=sum(1 for r in covered if str(r["name_has_ST"])=="1")
st0=sum(1 for r in covered if str(r["name_has_ST"])=="0")
dup=len(rows)-len({r["symbol"] for r in rows})
recomp=sum(1 for r in covered if int("ST" in r["name"].upper())!=int(r["name_has_ST"]))
bad_sym=sum(1 for r in rows if not re.fullmatch(r"(sh|sz)\d{6}",r["symbol"]))
date_ok=sum(1 for r in rows if r["date"]==DATE)
src_ok=sum(1 for r in rows if r["source"]==SOURCE)
min_cov=math.ceil(len(uni)*0.999)
cov_ratio=len(covered)/len(uni) if uni else 0
header_exact=int(snap.read_text(encoding="utf-8").splitlines()[0]==",".join(FIELDS))
hard=int(header_exact and len(covered)>=min_cov and dup==0 and bad_sym==0
         and date_ok==len(rows) and src_ok==len(rows) and recomp==0 and 0<st1<300)
p(f"VALIDATE universe_total={len(uni)} snapshot_rows={len(rows)} covered_preopen={len(covered)} coverage={len(covered)}/{len(uni)}={cov_ratio:.4f} min_covered_for_99.9pct={min_cov} max_missing_allowed={len(uni)-min_cov} name_empty={len(in_uni)-len([r for r in in_uni if (r['name'] or '').strip()])} missing_symbols={len(uni)-len(in_uni)} duplicate_symbol={dup} name_has_ST1={st1} name_has_ST0={st0}")
p(f"HARD_GATE_4043 header_exact={header_exact} coverage_ge_99.9pct={int(len(covered)>=min_cov)} duplicate_symbol={dup} bad_symbol={bad_sym} date_ok={date_ok}/{len(rows)} source_ok={src_ok}/{len(rows)} internal_recompute_mismatch={recomp} st1_in_0_300={int(0<st1<300)} hard_gate_pass={hard}")
if rows:
    ts=[r["fetch_ts"] for r in rows if r["fetch_ts"]]
    p(f"SNAPSHOT_TS fetch_ts_min={min(ts)} fetch_ts_max={max(ts)} counted_preopen_rows={len(covered)}/{len(uni)}")

# same-day compare vs 4072 snapshot (07:49) if present: name/ST consistency, not baostock equivalence
prev = W/"4072_task"/f"snapshot_{DATE}.csv"
if prev.exists():
    pm={}
    with prev.open(newline="",encoding="utf-8") as f:
        for row in csv.DictReader(f): pm[row["symbol"]]=row
    both=[r for r in covered if r["symbol"] in pm and (pm[r["symbol"]].get("name") or "").strip()]
    name_diff=[r["symbol"] for r in both if r["name"]!=pm[r["symbol"]]["name"]]
    st_diff=[r["symbol"] for r in both if str(r["name_has_ST"])!=str(pm[r["symbol"]]["name_has_ST"])]
    pst1=sum(1 for r in pm.values() if str(r.get("name_has_ST"))=="1")
    p(f"COMPARE_4072_SAMEDAY prev_file=4072_task/snapshot_{DATE}.csv prev_rows={len(pm)} prev_name_has_ST1={pst1} compared={len(both)} name_diff={len(name_diff)} st_flag_diff={len(st_diff)} name_diff_symbols={name_diff[:20]} note=same_day_name_consistency_only_not_baostock_equivalence")

# consecutive counting per 4037/4043
p("CONSECUTIVE rule=4037/4043 pass_requires_snapshot_hard_gate_AND_baostock_same_day_compare_mismatch0; baostock_compare_status=pending_not_done equivalence_enabled=0")
p(f"CONSECUTIVE_RESULT date={DATE} day_verdict=pending_baostock hard_gate_pass={hard} consecutive_pass_real=0 quota_up=0 quota_down=0 unlocked=0 unlock_requires=20_consecutive_pass_plus_changes_ge3_both_directions note=pending_no_increment_no_unlock_no_clear;_prior_consecutive_also_0_per_4043")
p("NOTE 当日截面非PIT历史不回填; 名称含ST与baostock isST等价性未启用未核实; 403/429停不绕过; 交易日历未落盘未核实(calendar_unverified=1 per 4043该日不计入连续计数, 与pending结论一致); 不下单")
# 4079 ledger: one row per date; same-day second run updates evidence only, no duplicate count
LEDGER_FIELDS=["date","calendar","universe","covered","coverage","name_has_ST","hard_gate","baostock_compare","mismatch","unexplained","only_baostock","transitions_up","transitions_down","verdict","consecutive_after","quota_up","quota_down","quota_total","quota_met","unlocked","evidence"]
prev_sha=hashlib.sha256(prev.read_bytes()).hexdigest() if prev.exists() else "NA"
evidence=f"4072_snapshot_sha256_{prev_sha[:8]}+4083_run2_sha256_{sha[:8]}_same_day_name_diff_{len(name_diff) if prev.exists() else 'NA'}_st_diff_{len(st_diff) if prev.exists() else 'NA'}"
ledger_row={"date":DATE,"calendar":"unverified","universe":len(uni),"covered":len(covered),"coverage":f"{len(covered)}/{len(uni)}={cov_ratio:.4f}","name_has_ST":st1,"hard_gate":hard,"baostock_compare":"pending","mismatch":"NA","unexplained":"NA","only_baostock":"NA","transitions_up":"NA","transitions_down":"NA","verdict":"pending_no_increment_no_unlock_no_clear","consecutive_after":0,"quota_up":0,"quota_down":0,"quota_total":0,"quota_met":0,"unlocked":0,"evidence":evidence}
led=HERE/"ledger_4079_updated.csv"
with led.open("w",newline="",encoding="utf-8") as f:
    w=csv.DictWriter(f,fieldnames=LEDGER_FIELDS); w.writeheader(); w.writerow(ledger_row)
p(f"LEDGER_4079_UPDATED file={led.name} rows=1 date={DATE} verdict=pending_no_increment_no_unlock_no_clear consecutive_after=0 quota_up=0 quota_down=0 quota_total=0 unlocked=0 evidence={evidence}")
p("COUNTING_RULE one_row_per_date=1 same_day_second_run_updates_evidence_only=1 duplicate_date_rejected_per_4079 pending_baostock_no_increment_no_unlock_no_clear=1 calendar_unverified_no_count=1 unlock_requires=consecutive20_plus_changes_ge3_both_directions_ge1_per_4037")
p("UNLOCK_PROGRESS consecutive=0/20 remaining_pass_days=20 quota_total=0/3 quota_up=0/1 quota_down=0/1 unlocked=0 signal_enabled=0")
p(f"SUMMARY snapshot_date={DATE} run=2 covered={len(covered)}/{len(uni)} coverage={cov_ratio:.4f} name_has_ST1={st1} name_has_ST0={st0} hard_gate_pass={hard} requests={requests_made} triggered_403_429={trig} stop_reason={stop_reason} ledger_rows=1 consecutive_pass_real=0 quota_total=0 equivalence_enabled=0 formal_pass=0")
p("formal_pass=0")
OUT.write_text("\n".join(lines)+"\n",encoding="utf-8")
print(f"WROTE {OUT} and {snap}")

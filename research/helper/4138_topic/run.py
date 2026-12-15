#!/usr/bin/env python3
"""4138 isST快照落盘与台账更新（续） (paper only, formal_pass=0).
按4079台账/4043规格: 新浪名称快照当日截面, 80只/批 sleep0.6,
403/429立刻停不绕过不重试; 非PIT、不回填历史;
同日追加续跑台账行只记evidence不重复计数, 无baostock同日对照=pending
不增不清连续计数, 等价性未启用。"""
import csv, datetime as dt, hashlib, math, pathlib, re, time
import urllib.error, urllib.request
import pandas as pd

W = pathlib.Path.home() / "workspace"
SRC = W / "data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
HERE = pathlib.Path(__file__).resolve().parent
DATE = "2026-12-15"
FIELDS = ["date","symbol","name","name_has_ST","fetch_ts","source"]
SOURCE = "sina_hq_name_snapshot"
TZ = dt.timezone(dt.timedelta(hours=8), "Asia/Shanghai")
BATCH, SLEEP = 80, 0.6
assert BATCH <= 80 and SLEEP >= 0.5
lines=[]
def p(s=""):
    print(s, flush=True); lines.append(s)

p("4138 isST快照落盘与台账更新（续） (paper only, 不下单, formal_pass=0)")
p(f"CONFIG snapshot_date={DATE} session=4138_cont_task_run batch={BATCH} sleep={SLEEP} source={SOURCE} spec=4079_ledger+4043_duty_v1 scope=same_day_cross_section_only_not_PIT_no_backfill run_at_cst={dt.datetime.now(TZ).isoformat(timespec='seconds')}")

latest=None
for ch in pd.read_csv(SRC, usecols=["date"], chunksize=500_000):
    m=ch["date"].max(); latest=m if latest is None or m>latest else latest
parts=[]
for ch in pd.read_csv(SRC, usecols=["date","symbol"], dtype={"symbol":str}, chunksize=500_000):
    parts.append(ch[ch["date"]==latest])
uni=sorted(pd.concat(parts)["symbol"].dropna().unique())
p(f"UNIVERSE panel_latest_date={latest} symbols={len(uni)} universe_stale_note=panel_latest_prev_day_unverified_calendar")

snap = HERE / f"snapshot_{DATE}_4138.csv"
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

uni_set=set(uni)
in_uni=[r for r in rows if r["symbol"] in uni_set]
covered=[r for r in in_uni if (r["name"] or "").strip()]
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
p(f"VALIDATE universe_total={len(uni)} snapshot_rows={len(rows)} covered={len(covered)} coverage={len(covered)}/{len(uni)}={cov_ratio:.4f} min_covered_for_99.9pct={min_cov} name_empty={len(in_uni)-len(covered)} missing_symbols={len(uni)-len(in_uni)} duplicate_symbol={dup} name_has_ST1={st1} name_has_ST0={st0}")
p(f"HARD_GATE header_exact={header_exact} coverage_ge_99.9pct={int(len(covered)>=min_cov)} duplicate_symbol={dup} bad_symbol={bad_sym} date_ok={date_ok}/{len(rows)} source_ok={src_ok}/{len(rows)} internal_recompute_mismatch={recomp} st1_in_0_300={int(0<st1<300)} hard_gate_pass={hard} note=4138_no_preopen_gate")
if rows:
    ts=[r["fetch_ts"] for r in rows if r["fetch_ts"]]
    p(f"SNAPSHOT_TS fetch_ts_min={min(ts)} fetch_ts_max={max(ts)}")

# compare vs today's prior snapshots
cur={r["symbol"]:r for r in covered}
for label,rel in [("4033",f"4033_task/snapshot_{DATE}.csv"),("4072",f"4072_task/snapshot_{DATE}.csv"),("4083_run2",f"4083_task/snapshot_{DATE}_run2.csv"),("4113_midday",f"4113_task/snapshot_{DATE}_midday.csv"),("4119_afternoon",f"4119_task/snapshot_{DATE}_afternoon.csv"),("4123_evening",f"4123_task/snapshot_{DATE}_evening.csv"),("4128_night",f"goals/goal-4/hidden_files/helper-20261215-1047/4128_task/snapshot_{DATE}_night.csv"),("4133_late",f"4133_task/snapshot_{DATE}_late.csv")]:
    prev=W/rel
    if not prev.exists():
        p(f"COMPARE_{label} prev_file={rel} exists=0 compared=NA note=prior_snapshot_missing_unverified"); continue
    pm={}
    with prev.open(newline="",encoding="utf-8") as f:
        for row in csv.DictReader(f): pm[row["symbol"]]=row
    both=[s for s in cur if s in pm and (pm[s].get("name") or "").strip()]
    name_diff=[s for s in both if cur[s]["name"]!=pm[s]["name"]]
    up=[s for s in both if str(pm[s]["name_has_ST"])=="0" and str(cur[s]["name_has_ST"])=="1"]
    down=[s for s in both if str(pm[s]["name_has_ST"])=="1" and str(cur[s]["name_has_ST"])=="0"]
    pst1=sum(1 for r in pm.values() if str(r.get("name_has_ST"))=="1")
    p(f"COMPARE_{label} prev_file={rel} prev_rows={len(pm)} prev_name_has_ST1={pst1} compared={len(both)} only_prev={len(set(pm)-set(cur))} only_cur={len(set(cur)-set(pm))} name_diff={len(name_diff)}{name_diff[:20]} st_flag_diff={len(up)+len(down)} dai_mao_up_0to1={len(up)}{up} zhai_mao_down_1to0={len(down)}{down} note=same_day_name_consistency_only_not_baostock_equivalence")

# 4079 ledger: append 4138 row to copy of 4133 updated ledger; same date = evidence only, no double count
LEDGER_FIELDS=["date","calendar","universe","covered","coverage","name_has_ST","hard_gate","baostock_compare","mismatch","unexplained","only_baostock","transitions_up","transitions_down","verdict","consecutive_after","quota_up","quota_down","quota_total","quota_met","unlocked","evidence"]
src_led=W/"4133_task/ledger_4079_updated.csv"
prior_rows=[]
if src_led.exists():
    with src_led.open(newline="",encoding="utf-8") as f: prior_rows=list(csv.DictReader(f))
p(f"LEDGER_4079_PRIOR file=4133_task/ledger_4079_updated.csv exists={int(src_led.exists())} rows={len(prior_rows)}")
for x in prior_rows:
    p(f"LEDGER_PRIOR_ROW date={x.get('date')} verdict={x.get('verdict')} consecutive_after={x.get('consecutive_after')} quota_total={x.get('quota_total')} unlocked={x.get('unlocked')} name_has_ST={x.get('name_has_ST')}")
evidence=f"4138_snapshot_sha256_{sha[:8]}_same_day_append_evidence_only_no_double_count"
late_row={"date":DATE,"calendar":"unverified","universe":len(uni),"covered":len(covered),"coverage":f"{len(covered)}/{len(uni)}={cov_ratio:.4f}","name_has_ST":st1,"hard_gate":hard,"baostock_compare":"pending","mismatch":"NA","unexplained":"NA","only_baostock":"NA","transitions_up":"NA","transitions_down":"NA","verdict":"pending_no_increment_no_unlock_no_clear","consecutive_after":0,"quota_up":0,"quota_down":0,"quota_total":0,"quota_met":0,"unlocked":0,"evidence":evidence}
led=HERE/"ledger_4079_updated.csv"
all_rows=prior_rows+[late_row]
with led.open("w",newline="",encoding="utf-8") as f:
    w=csv.DictWriter(f,fieldnames=LEDGER_FIELDS); w.writeheader(); w.writerows(all_rows)
p(f"LEDGER_4079_UPDATED file={led.name} rows_total={len(all_rows)} prior_rows={len(prior_rows)} appended_4138_rows=1 date={DATE} verdict=pending_no_increment_no_unlock_no_clear consecutive_after=0 quota_up=0 quota_down=0 quota_total=0 unlocked=0 evidence={evidence}")
p("COUNTING_RULE one_count_per_date=1 same_day_4138_append_evidence_only=1 pending_baostock_no_increment_no_unlock_no_clear=1 calendar_unverified_no_count=1 unlock_requires=consecutive20_plus_changes_ge3_both_directions_ge1_per_4037")
p("UNLOCK_PROGRESS consecutive=0/20 remaining_pass_days=20 quota_total=0/3 quota_up=0/1 quota_down=0/1 unlocked=0 signal_enabled=0")
p("NOTE 当日截面非PIT历史不回填; 名称含ST与baostock isST等价性未启用未核实; 403/429停不绕过; 不下单")
p(f"SUMMARY snapshot_date={DATE} session=4138_cont covered={len(covered)}/{len(uni)} coverage={cov_ratio:.4f} name_has_ST1={st1} name_has_ST0={st0} hard_gate_pass={hard} requests={requests_made} triggered_403_429={trig} stop_reason={stop_reason} ledger_rows_total={len(all_rows)} consecutive_pass_real=0 quota_total=0 equivalence_enabled=0 formal_pass=0")
p("formal_pass=0")
(HERE/"output.txt").write_text("\n".join(lines)+"\n",encoding="utf-8")
print(f"WROTE {HERE/'output.txt'} and {snap} and {led}")

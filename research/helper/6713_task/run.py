import subprocess,json,os,datetime
CST=datetime.timezone(datetime.timedelta(hours=8))
print("now_cst",datetime.datetime.now(CST).isoformat(timespec="seconds"))
print("next_trading_day_assumed 2026-12-21 Monday (weekend 12-19/20; holiday calendar for 12-21 not re-verified here)")
# gates still pending at run time
for name,gate in [("6710_aucseries_evening_final","evening, unspecified"),("6711_daily_increment_3proofs","2026-12-18 17:40 CST"),("6712_fetch_daily","2026-12-18 18:30 CST")]:
    print("pending_gate",name,gate)
# local daily increment state
d=os.path.expanduser("~/workspace/data-3y")
for f in ["gap_20261218.csv","gap_20261218_done.txt","gap_20261218_failures.txt"]:
    p=os.path.join(d,f)
    print(f,"lines",sum(1 for _ in open(p)) if os.path.exists(p) else "MISSING")
main=os.path.join(d,"ashare_mainboard_daily_20231212_20261211.csv.gz")
print("main_mtime_cst",datetime.datetime.fromtimestamp(os.path.getmtime(main),CST).isoformat(timespec="seconds"),"size",os.path.getsize(main))
man=open(os.path.join(d,"manifest.md")).read()
print("manifest_has_2026-12-18_record","增量记录 2026-12-18" in man)
print("isST_gap_baseline_rows 22336 (2026-12-09..12-17, per 6531/6698; 12-18 increment leaves isST blank by design)")
# scoreboard local edition
sb=os.path.expanduser("~/workspace/goals/goal-4/hidden_files/score-board-20261218.md")
print("scoreboard_20261218_local_exists",os.path.exists(sb))
# PAT: auction asset + latest runs (403/429 = stop, no retry)
def call(*a):
    out=subprocess.check_output(["python3",os.path.expanduser("~/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py"),*a],text=True)
    return json.loads(out)
rel=call("get-release","angle1597","ashare-data","auction")
print("release_status",rel["status"])
assert rel["status"] not in (403,429), "403/429 stop"
for a in rel["payload"]["assets"]:
    if a["name"]=="aucseries_202612.parquet":
        print("asset",a["name"],a["size"],a["updated_at"])
runs=call("list-runs","angle1597","ashare-data")
print("runs_status",runs["status"],"total",runs["payload"]["total_count"])
assert runs["status"] not in (403,429), "403/429 stop"
for r in runs["payload"]["workflow_runs"][:5]:
    print("run",r["name"],r["id"],r["created_at"],r["status"],r["conclusion"])
print("auction_accumulation 2/20 baseline (12-17+12-18 opening segment; 12-18 close segment 0 rows per 6700/6705)")
print("62_blockers P1,P2,P5 append_allowed=0 paper_HOLD_0/30 (6707)")
print("formal_pass=0")

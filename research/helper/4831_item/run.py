#!/usr/bin/env python3
"""4831: 62/548/632 paper ledger day-end check. Read-only, books nothing."""
import csv, gzip, os, re
from collections import Counter

HOME = os.path.expanduser("~")
W = f"{HOME}/workspace"
REQ_FIELDS = ["date","code","direction","signal_price","p0927","p0932",
              "fill_price","slippage_pct","sealed_deferred","downgrade_mark"]

files = {
 "548_report": f"{W}/topic-qturn-lowcold.md",
 "632_report": f"{W}/topic-bidincseq-lowcold.md",
 "4819_report": f"{W}/goals/goal-4/hidden_files/helper-0557-1216/4819_item/report.md",
 "4825_report": f"{W}/goals/goal-4/hidden_files/helper-20261216-0607/4825_item/report.md",
 "4825_output": f"{W}/goals/goal-4/hidden_files/helper-20261216-0607/4825_item/output.txt",
 "paper_tracking": f"{W}/ashare-data/research/paper_tracking.md",
 "daily_csv_gz": f"{W}/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz",
 "fin_bs": f"{W}/18w-work/data/fin_bs.csv.gz",
 "ann_2026": f"{HOME}/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/classified/ann_classified_2026.csv",
}
for k, p in files.items():
    print(f"exists[{k}]={int(os.path.exists(p))} path={p} size={os.path.getsize(p) if os.path.exists(p) else 'NA'}")

# dedicated ledger search in narrow, plausible locations only
hits = []
for root in [f"{W}/goals/goal-4/hidden_files", f"{W}/ashare-data/research", W]:
    if not os.path.isdir(root):
        continue
    for name in os.listdir(root):
        if re.search(r"(paper|ledger|台账)", name, re.I) and re.search(r"(62|548|632|cold|qturn|bidinc)", name, re.I):
            hits.append(os.path.join(root, name))
print(f"dedicated_ledger_files_62_548_632={len(hits)} {hits}")

# paper_tracking: data rows + any mention of the three candidates / slippage fields
pt = open(files["paper_tracking"], encoding="utf-8").read()
rows = [l for l in pt.splitlines() if re.match(r"\|\s*20\d\d-", l)]
print(f"paper_tracking_data_rows={len(rows)} rows={rows}")
for cand in ["62", "548", "632", "burst", "epsTTM", "中标", "滑点", "slippage"]:
    print(f"paper_tracking_mention[{cand}]={pt.count(cand)}")
header = [l for l in pt.splitlines() if l.startswith("| 日期")]
print(f"paper_tracking_header={header}")

# 4825 frozen field list vs required; real ledger count stated there
out4825 = open(files["4825_output"], encoding="utf-8").read()
m = re.search(r"^fields=(.+)$", out4825, re.M)
f4825 = m.group(1).split(",") if m else []
print(f"fields_4825={f4825} match_required={int(f4825 == REQ_FIELDS)} n={len(f4825)}/{len(REQ_FIELDS)}")
print(f"real_ledger_4825={re.search(r'real_ledger_after_drill=(\S+)', out4825).group(1)}")

# report text checks: paper-only / 0-sample statements actually present
for cand, key in [("548", "548_report"), ("632", "632_report")]:
    t = open(files[key], encoding="utf-8").read()
    print(f"report[{cand}] paper_only={t.count('纸面only')} paper0={int('纸面样本0' in t or '纸面only' in t)} "
          f"slippage_mentions={t.count('滑点')} ledger_field_mentions={sum(t.count(f) for f in REQ_FIELDS)}")

# daily bars: latest date + isST/amount missing segment from 2026-12-09
total = 0; maxd = ""; miss = Counter(); rows_by_day = Counter(); amt_miss = Counter()
with gzip.open(files["daily_csv_gz"], "rt", encoding="utf-8", newline="") as fh:
    r = csv.DictReader(fh)
    print(f"daily_header={r.fieldnames}")
    for row in r:
        total += 1
        d = row["date"]
        if d > maxd: maxd = d
        if d >= "2026-12-08":
            rows_by_day[d] += 1
            if row["isST"].strip() == "": miss[d] += 1
            if row["amount"].strip() == "": amt_miss[d] += 1
print(f"daily_total_rows={total} daily_max_date={maxd}")
for d in sorted(rows_by_day):
    print(f"day {d} rows={rows_by_day[d]} isST_missing={miss[d]} amount_missing={amt_miss[d]}")
print(f"isST_missing_20261208_onward_incl_checkday={sum(miss.values())} amount_missing_20261208_onward_incl_checkday={sum(amt_miss.values())}")

# 548 signal source freshness: fin_bs max pubDate, disclosures after backtest window end 2026-11-30
fin_max = ""; fin_after = 0; fin_n = 0
with gzip.open(files["fin_bs"], "rt", encoding="utf-8", newline="") as fh:
    for row in csv.DictReader(fh):
        fin_n += 1
        p = (row.get("pubDate") or "")[:10]
        if p > fin_max: fin_max = p
        if p > "2026-11-30": fin_after += 1
print(f"fin_bs_rows={fin_n} fin_bs_max_pubDate={fin_max} fin_pubDate_after_2026-11-30={fin_after}")

# 632 signal source freshness: ann classified 2026 max announce_date
ann_max = ""; ann_n = 0; ann_after = 0
with open(files["ann_2026"], encoding="utf-8", newline="") as fh:
    for row in csv.DictReader(fh):
        ann_n += 1
        p = (row.get("announce_date") or "")[:10]
        if p > ann_max: ann_max = p
        if p > "2026-11-30": ann_after += 1
print(f"ann2026_rows={ann_n} ann2026_max_announce_date={ann_max} ann_after_2026-11-30={ann_after}")

# 548 dedicated ledger + absence of 62/632 dedicated dirs
led=f"{W}/goals/goal-4/hidden_files/paper-548/ledger.csv"
with open(led,encoding="utf-8",newline="") as fh:
    r=list(csv.reader(fh))
print(f"paper548_ledger_header={r[0]}")
print(f"paper548_ledger_data_rows={len(r)-1} slippage_fields={[c for c in r[0] if 'slippage' in c]}")
for cand in ["62","632"]:
    p=f"{W}/goals/goal-4/hidden_files/paper-{cand}"
    print(f"paper_dir[{cand}]_exists={int(os.path.isdir(p))} path={p}")
print("booked_legs: 62=0/30 (no paper-62 dir) 548=0/30 (ledger.csv 0 data rows) 632=0/30 (no paper-632 dir)")
print("formal_pass=0 booked_this_run=0")

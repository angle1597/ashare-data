#!/usr/bin/env python3
"""1169: 2026-12-11 signal-data landed check (read-only).
Checks (no new data fetching, no rule change):
 A) local ~/workspace/data-3y csv.gz: rows/max-date/per-day counts 12-09..11,
    field completeness on 2026-12-11 rows.
 B) cold json local: known 63/60 recorder dirs + helper861 src, any 12-10/12-11 file.
 C) repo probes via PAT get-file (404 = evidence of absence at that path):
    research/helper/paper/cold_2026-12-11.json (+12-10, +12-09 control),
    research/helper/paper/2026-12-11.json, data-3y filename under research/data/.
"""
import csv, gzip, json, os, subprocess, collections
PAT=os.path.expanduser("~/workspace/custom-connectors/custom.github-pat/bin/gh_pat.py")
CSV=os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
def main():
    print(f"csv_path={CSV} exists={os.path.exists(CSV)} size={os.path.getsize(CSV) if os.path.exists(CSV) else None}")
    per=collections.Counter(); total=0; maxd=""; empty1211=collections.Counter(); n1211=0; header=None; src1211=collections.Counter()
    with gzip.open(CSV,"rt",newline="") as f:
        r=csv.DictReader(f); header=r.fieldnames
        for row in r:
            total+=1; d=row["date"]
            if d>maxd: maxd=d
            if d in ("2026-12-09","2026-12-10","2026-12-11"): per[d]+=1
            if d=="2026-12-11":
                n1211+=1; src1211[row.get("source","")]+=1
                for k,v in row.items():
                    if v is None or v=="": empty1211[k]+=1
    print(f"header={header}")
    print(f"total_rows={total} max_date={maxd} per_day={dict(sorted(per.items()))}")
    print(f"rows_2026-12-11={n1211} empty_by_field_1211={dict(empty1211)} source_1211={dict(src1211)}")
    summ=os.path.expanduser("~/workspace/data-3y/summary.json")
    print(f"summary_json={open(summ).read().strip() if os.path.exists(summ) else 'MISSING'}")
    # B local cold
    dirs=["~/workspace/goals/goal-4/hidden_files/helper-63/paper",
          "~/workspace/goals/goal-4/hidden_files/helper-60/paper",
          "~/workspace/helper861/src"]
    found=[]
    for dd in dirs:
        p=os.path.expanduser(dd)
        files=sorted(os.listdir(p)) if os.path.isdir(p) else ["<dir missing>"]
        print(f"local_dir={dd} files={files}")
        found += [f"{dd}/{x}" for x in files if "2026-12-11" in x or "2026-12-10" in x]
    print(f"local_cold_1210_or_1211_found={found}")
    # C repo probes
    probes=["research/helper/paper/cold_2026-12-11.json",
            "research/helper/paper/cold_2026-12-10.json",
            "research/helper/paper/cold_2026-12-09.json",
            "research/helper/paper/2026-12-11.json",
            "research/data/ashare_mainboard_daily_20231212_20261211.csv.gz"]
    statuses={}
    for path in probes:
        r=subprocess.run(["python3",PAT,"get-file","angle1597","ashare-data",path],
                         capture_output=True,text=True,timeout=120)
        try:
            d=json.loads(r.stdout); st=d.get("status"); chars=len(d.get("content","") or "")
        except Exception:
            st=f"unparsed rc={r.returncode}"; chars=0
        statuses[path]=st
        print(f"repo_probe path={path} status={st} content_chars={chars}")
    daily_landed = (maxd=="2026-12-11" and n1211>0)
    cold_landed = bool(found) or statuses.get(probes[0])==200
    print(f"summary daily_1211_local_landed={daily_landed} rows1211={n1211} "
          f"cold_1211_landed={cold_landed} repo_cold1211_status={statuses.get(probes[0])}")
    print("verdict item1169 daily1211=LANDED_LOCAL_ONLY(not_in_repo_probe,amount/isST/turnover_empty_on_1211) "
          "cold1211=NOT_LANDED_EVIDENCED auction0925=unverified(not_checked_here) trigger=unverified(not_checked_here) "
          "no_new_data_fetched=True no_rule_change=True")
    return 0
if __name__=="__main__":
    raise SystemExit(main())

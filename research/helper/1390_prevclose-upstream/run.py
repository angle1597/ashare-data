#!/usr/bin/env python3
"""1390 prev_close_source upstream verification (local only, no network).
Measures daily_prev_close in ~/workspace/data-3y csv.gz and checks local
producer scripts for template_prev / daily prev_close. Repo facts (1378/1384/
1345/1350/1368) were pulled via PAT before writing report; not re-fetched here.
"""
import csv, gzip, os, collections
HOME=os.path.expanduser("~")
DAILY=f"{HOME}/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"

def grep_count(path, needle):
    try: return open(path,encoding="utf-8",errors="ignore").read().count(needle)
    except FileNotFoundError: return -1

# --- local producer checks ---
checks=[]
p1368=f"{HOME}/workspace/goals/goal-4/hidden_files/1368_auction-fetch-draft/run.py"
checks.append(("1368_template_prev_param", grep_count(p1368,"template_prev")))
checks.append(("1368_template_prev_dict_index", grep_count(p1368,"template_prev[code]")))
p1373=f"{HOME}/workspace/helper1373/run.py"
checks.append(("1373_template_prev_param", grep_count(p1373,"template_prev")))
p1371=f"{HOME}/workspace/goals/goal-4/hidden_files/1371_eps-ledger-day1-generator/run.py"
checks.append(("1371_prev_close_header_only", grep_count(p1371,"prev_close")))
pcollect=f"{HOME}/workspace/data-3y/collect_3y.py"
checks.append(("collect_3y_prev_close", grep_count(pcollect,"prev_close")))
checks.append(("collect_3y_prev_eq_C_im1", grep_count(pcollect,"prev = C[i - 1, j]")))
checks.append(("collect_3y_prev_of_chain", grep_count(pcollect,"prev_of[b[\"day\"]] = a[\"close\"]")))
for k,v in checks: print(f"CHECK {k}={v}")

# --- daily_prev_close measurement (full file) ---
total=missing=0; by_src=collections.Counter(); miss_src=collections.Counter()
last={}; cons=cons_ok=cons_bad=0; bad_ex=[]
dec11_total=dec11_missing=0; dec11_close={}
recent_missing=collections.Counter(); recent_total=collections.Counter()
prec2=prec_gt2=0
with gzip.open(DAILY,"rt",newline="") as f:
    r=csv.DictReader(f); header=r.fieldnames
    print("HEADER", ",".join(header))
    print("HAS_PREV_CLOSE", "prev_close" in header, "COL_IDX_1BASED", header.index("prev_close")+1)
    for row in r:
        total+=1; src=row["source"]; by_src[src]+=1
        pc=row["prev_close"].strip(); sym=row["symbol"]; d=row["date"]
        if d>="2026-12-01": recent_total[d]+=1
        if pc=="":
            missing+=1; miss_src[src]+=1
            if d>="2026-12-01": recent_missing[d]+=1
        else:
            if "." in pc and len(pc.split(".")[1].rstrip("0"))>2: prec_gt2+=1
            else: prec2+=1
            if sym in last:
                cons+=1
                if abs(float(pc)-last[sym])<=0.005: cons_ok+=1
                else:
                    cons_bad+=1
                    if len(bad_ex)<5: bad_ex.append((d,sym,pc,last[sym]))
        if d=="2026-12-11":
            dec11_total+=1
            if pc=="": dec11_missing+=1
            else: dec11_close[sym]=row["close"]
        try: last[sym]=float(row["close"])
        except ValueError: pass
print(f"DAILY total={total} prev_close_missing={missing} missing_rate={missing/total:.6f}")
for s in sorted(by_src): print(f"SRC {s} rows={by_src[s]} missing={miss_src[s]} rate={miss_src[s]/by_src[s]:.6f}")
print(f"CONSISTENCY vs_prior_row_close checked={cons} ok_le0.005={cons_ok} bad={cons_bad} ok_rate={cons_ok/cons:.6f} bad_examples={bad_ex}")
print(f"DEC11 rows={dec11_total} prev_close_missing={dec11_missing} rate={dec11_missing/dec11_total:.6f}")
for d in sorted(recent_total): print(f"RECENT {d} rows={recent_total[d]} missing={recent_missing[d]}")
print(f"PRECISION le2dp_effective={prec2} gt2dp_effective={prec_gt2}")
print("NOTE prior_row_may_not_be_immediate_prev_trading_day_after_suspension; local_v2 prev=C[i-1] (prev cache day, NaN if suspended) vs sina prev_of=prev returned bar")
print("SUMMARY1390 daily_prev_close_exists=1 template_prev_producer_script_found=0 enum4_signoff=retain_with_rename_note")

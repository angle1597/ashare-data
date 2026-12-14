#!/usr/bin/env python3
"""2567 read-only inventory of 09:32 / paper signal records. No cron/rule changes, no sensitive fields copied."""
import csv, json, re, glob
from pathlib import Path
from collections import Counter
H=Path.home(); OUT=Path(__file__).parent
res={}
# A daily-pick-log
p=H/"workspace/goals/goal-4/hidden_files/daily-pick-log.md"
a={"path":"goal-4/hidden_files/daily-pick-log.md","exists":p.exists()}
if p.exists():
    t=p.read_text(errors="ignore")
    dates=re.findall(r"^## (\d{4}-\d{2}-\d{2})",t,re.M)
    a.update(bytes=len(t.encode()),lines=len(t.splitlines()),sections=len(dates),dates=dates,
             date_min=min(dates) if dates else None,date_max=max(dates) if dates else None,
             has_structured_csv=False,
             keyword_counts={k:t.count(k) for k in ["强制票","纸面空仓","非交易日","买入价带","离场","数据缺口","实际股数"]},
             # field presence in free text (not structured)
             field_presence={k:(k in t) for k in ["09:32","策略版本","数据来源","买入价带","离场"]},
             missing_structured_fields=["signal_id","entry_open_actual","fill_price","fill_shares","exit_date_actual","exit_price_actual","slippage_bps","status_enum","rules_version_id","data_through_structured"])
res["A_daily_pick_log"]=a
# B/C csvs
def csv_inv(rel):
    fp=H/rel; d={"path":rel,"exists":fp.exists()}
    if not fp.exists(): return d
    rows=list(csv.DictReader(fp.open(errors="ignore")))
    fields=list(rows[0].keys()) if rows else []
    d.update(rows=len(rows),fields=fields,n_fields=len(fields),
             missing_by_field={k:sum(1 for r in rows if not str(r.get(k,"")).strip()) for k in fields},
             unverified_by_field={k:sum(1 for r in rows if str(r.get(k,"")).strip()=="未核实") for k in fields if any(str(r.get(k,"")).strip()=="未核实" for r in rows)})
    for dc in ["signal_date","entry_date"]:
        if dc in fields:
            vals=[r[dc] for r in rows if r.get(dc)]
            if vals: d[dc+"_range"]=[min(vals),max(vals)]
    if "status" in fields: d["status_counts"]=dict(Counter(r["status"] for r in rows))
    if "row_type" in fields: d["row_type_counts"]=dict(Counter(r["row_type"] for r in rows))
    return d
res["B_947_recon"]=csv_inv("workspace/helper947/paper_log_recon_20261201_1211.csv")
res["C_763_w4"]=csv_inv("workspace/helper763/paper_log.csv")
# paper jsons (exclude rerun copies / helper861 src extracts to avoid double count)
files=[]
for pat in ["workspace/**/cold_*.json","workspace/**/w4_*.json"]:
    for f in glob.glob(str(H/pat),recursive=True):
        if "rerun_copies" in f or "/helper861/" in f or f.endswith("cold_manifest.json"): continue
        files.append(f)
files=sorted(set(files))
items=[]
for f in files:
    fp=Path(f); rel=str(fp.relative_to(H))
    try:
        d=json.loads(fp.read_text(errors="ignore"))
        keys=list(d.keys())[:25] if isinstance(d,dict) else []
        dt=d.get("signal_date") or d.get("entry_date") or d.get("data_cutoff") if isinstance(d,dict) else None
    except Exception as e:
        keys=[]; dt=None
    items.append({"path":rel,"bytes":fp.stat().st_size,"top_keys":keys,"date_field":dt})
res["D_paper_json"]={"n_files":len(items),"files":items,
  "dates":sorted({str(i["date_field"]) for i in items if i["date_field"]})}
# 2543 anchor (cited, not recomputed)
res["anchor_2543"]={"real_0932_entries":1,"entry":"2026-12-11 002197 record 11.36 (2026-12-08 close) open 10.60 dev -6.69%",
  "empty_day":"2026-12-14 paper empty (>=80% guard)","note":"copied from 2543 report; this script does not recompute prices"}
res["gaps_summary"]=[
 "A is free-text md only: no structured per-signal row, no signal_id/status enum",
 "A has no entry_open_actual/fill_price/fill_shares/exit actual/slippage backfill fields",
 "A record price may lag entry by 2 trading days (2543) with no data_through structured field to flag staleness",
 "B is recon rows not formal 09:32 signals; exit_price/ret all missing (see missing_by_field)",
 "C actual_buy_price/actual_sell_price all '未核实'; sim only, pending_entry rows lack entry_open",
 "D cold/w4 jsons are scattered snapshots, differing schemas, no unified daily ledger / dedup key",
 "No single daily ledger joining signal->entry->exit with rules_version and funnel counts"]
lines=[]
lines.append("2567 09:32 signal record inventory (read-only)")
lines.append(f"A daily-pick-log exists={a['exists']} sections={a.get('sections')} dates={a.get('dates')} lines={a.get('lines')} bytes={a.get('bytes')}")
lines.append(f"A keyword_counts={a.get('keyword_counts')}")
lines.append(f"A missing_structured_fields={a.get('missing_structured_fields')}")
for k in ["B_947_recon","C_763_w4"]:
    d=res[k]; lines.append(f"{k} exists={d['exists']} rows={d.get('rows')} n_fields={d.get('n_fields')} signal_range={d.get('signal_date_range')} entry_range={d.get('entry_date_range')}")
    lines.append(f"{k} status={d.get('status_counts')} row_type={d.get('row_type_counts')}")
    lines.append(f"{k} missing_by_field={d.get('missing_by_field')}")
    lines.append(f"{k} unverified_by_field={d.get('unverified_by_field')}")
    lines.append(f"{k} fields={d.get('fields')}")
d=res["D_paper_json"]; lines.append(f"D paper_json n_files={d['n_files']} dates={d['dates']}")
for i in d["files"]: lines.append(f"D file {i['path']} bytes={i['bytes']} date={i['date_field']} keys={i['top_keys']}")
lines.append(f"anchor_2543={res['anchor_2543']}")
lines.append("gaps:")
for g in res["gaps_summary"]: lines.append("- "+g)
(OUT/"output.txt").write_text("\n".join(lines)+"\n")
(OUT/"results.json").write_text(json.dumps(res,ensure_ascii=False,indent=2)+"\n")
print("\n".join(lines))

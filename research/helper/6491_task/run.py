import gzip,csv,hashlib,pathlib
from datetime import date
p="/home/hatch/workspace/18w-work/data/fin_bs.csv.gz"
print("input",p,"sha256",hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest())
with gzip.open(p,"rt") as f:
 rows=list(csv.DictReader(f))
pubs=sorted(r["pubDate"] for r in rows if r["pubDate"])
latest=pubs[-1]
print("rows",len(rows),"pubDate_min",pubs[0],"pubDate_max",latest,"statDate_max",max(r["statDate"] for r in rows if r["statDate"]))
print("rows_at_latest_pubDate",sum(1 for r in rows if r["pubDate"]==latest))
today=date(2026,12,18); apr=date(2027,4,1)
print("asof",today,"days_since_latest_pubDate",(today-date.fromisoformat(latest)).days,"days_to_2027-04-01",(apr-today).days)
led=pathlib.Path("/home/hatch/workspace/5631_task/paper_ledger_548.csv")
lrows=list(csv.DictReader(led.open(encoding="utf-8-sig",newline="")))
counted=sum(int(float((r.get("counted_in_paper") or "0").strip() or 0)) for r in lrows)
print("548_ledger_rows",len(lrows),"counted",counted,"paper",f"{counted}/30","statuses",[r.get("status") for r in lrows],"ledger_sha256",hashlib.sha256(led.read_bytes()).hexdigest())
print("april_share_pct_prior_58.48 not_recomputed_this_item")
print("verdict: fin_bs latest pubDate",latest,"stale, April window in",(apr-today).days,"days, 548 paper HOLD",f"{counted}/30","no fresh disclosure source, no return, no filter")
print("formal_pass=0")

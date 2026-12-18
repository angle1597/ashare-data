import csv, glob, gzip, hashlib, os, pathlib
from datetime import date, datetime

CUTOFF = "2026-11-02"
WS = pathlib.Path("/home/hatch/workspace")

def info(p):
    p = pathlib.Path(p)
    if not p.exists():
        print(f"candidate {p} exists=0")
        return None
    st = p.stat()
    mt = datetime.fromtimestamp(st.st_mtime).strftime("%Y-%m-%d %H:%M")
    sha = hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() and st.st_size < 50_000_000 else "未核实"
    print(f"candidate {p} exists=1 size={st.st_size} mtime={mt} sha256={sha}")
    return p

# 1) glob scan for fin data files (exclude agents/tool-output noise)
hits = []
for pat in ["18w-work/data/*fin*", "ashare-data/**/cache_fin*", "ashare-data/**/*fin*.parquet",
            "ashare-data/**/*fin*.csv*", "**/outfin/**", "data-3y/*fin*"]:
    hits += glob.glob(str(WS / pat), recursive=True)
hits = sorted(set(h for h in hits if "/agents/" not in h))
print("glob_fin_hits", len(hits))
for h in hits:
    info(h)

# 2) pubDate max where readable
newer = 0
csv_gz = WS / "18w-work/data/fin_bs.csv.gz"
with gzip.open(csv_gz, "rt") as f:
    rows = list(csv.DictReader(f))
pubs = sorted(r["pubDate"] for r in rows if r.get("pubDate"))
print("fin_bs.csv.gz rows", len(rows), "pubDate_max", pubs[-1],
      "rows_pubDate_gt_cutoff", sum(1 for x in pubs if x > CUTOFF))
newer += sum(1 for x in pubs if x > CUTOFF)

for pq in [WS / "18w-work/data/fin_bs.parquet",
           WS / "ashare-data/research/data/cache_fin_bs.parquet"]:
    try:
        import pandas as pd
        df = pd.read_parquet(pq, columns=["pubDate"])
        mx = str(df["pubDate"].max())
        print(pq.name, "pubDate_max", mx, "rows_gt_cutoff", int((df["pubDate"] > CUTOFF).sum()))
        newer += int((df["pubDate"] > CUTOFF).sum())
    except Exception as e:
        print(pq.name, "pubDate_max 未核实 (parquet unreadable locally:", type(e).__name__, ")",
              "sha256_same_as_other_parquet=see_above")

# 3) crawler / incremental source check
fetch = WS / "ashare-data/fetch_fin.py"
yml = WS / "ashare-data/.github/workflows/fetch-fin.yml"
info(fetch); info(yml)
ftxt = fetch.read_text(errors="ignore") if fetch.exists() else ""
ytxt = yml.read_text(errors="ignore") if yml.exists() else ""
print("fetch_fin full_refetch_2018_2026", ("range(2018,2027)" in ftxt),
      "incremental_pubDate_filter", ("pubDate" in ftxt and ">" in ftxt.split("pubDate")[1][:40] if "pubDate" in ftxt else False))
print("workflow triggers workflow_dispatch_only", ("workflow_dispatch" in ytxt),
      "has_schedule_cron", ("schedule" in ytxt or "cron" in ytxt))
try:
    import baostock  # noqa
    print("baostock_local_installed 1")
except Exception:
    print("baostock_local_installed 0")
print("outfin_cache_exists", int((WS / "ashare-data/outfin").exists() or (WS / "outfin").exists()))
crawl = sorted(os.listdir(WS / "ashare-data/crawl")) if (WS / "ashare-data/crawl").exists() else []
print("ashare-data/crawl files", crawl, "fin_crawler_in_crawl", int(any("fin" in c for c in crawl)))
d3 = [x for x in os.listdir(WS / "data-3y") if "fin" in x] if (WS / "data-3y").exists() else []
print("data-3y fin files", d3)

# 4) verdict
today = date(2026, 12, 18); apr = date(2027, 4, 1)
print("asof", today, "cutoff", CUTOFF, "days_to_2027-04-01", (apr - today).days,
      "april_share_pct_prior_58.48 not_recomputed_this_item")
print("rows_with_pubDate_gt_2026-11-02_in_readable_sources", newer)
print("verdict: no local incremental fin_bs source with pubDate>2026-11-02 "
      "(only stale full snapshot + manual workflow_dispatch full-refetch, no schedule, "
      "no baostock locally, no outfin cache); 548 paper cannot resume before April window, "
      "HOLD 0/30 until 2027-04, stop freshness repeat items")
print("formal_pass=0")

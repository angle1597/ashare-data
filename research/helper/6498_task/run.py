import gzip, csv, pathlib, os, datetime
WS = pathlib.Path.home() / "workspace"
p = WS / "data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
print("input", p)
print("asof", datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).strftime("%Y-%m-%d %H:%M"), "Asia/Shanghai")
rows = {}; gap = {}
with gzip.open(p, "rt") as f:
    for r in csv.DictReader(f):
        if r["date"] >= "2026-12-08":
            d = r["date"]; rows[d] = rows.get(d, 0) + 1
            g = gap.setdefault(d, {"isST":0,"amount":0,"turnover":0})
            for k in g:
                if (r.get(k) or "").strip() == "": g[k] += 1
for d in sorted(rows):
    print(d, "rows", rows[d], "isST_gap", gap[d]["isST"], "amount_gap", gap[d]["amount"], "turnover_gap", gap[d]["turnover"])
total = sum(gap[d]["isST"] for d in gap if d >= "2026-12-09")
print("max_date", max(rows), "total_isST_gap_from_1209", total)
# filename scan for cninfo/tencent backfill products (prune noise dirs)
prune = {".git","node_modules","hidden_files","self_improvement","proactivity",".crawl-tmp","__pycache__"}
hits = {"cninfo":[], "tencent":[], "supplement":[]}
for root, dirs, files in os.walk(WS):
    dirs[:] = [d for d in dirs if d not in prune and not d.startswith(".venv")]
    for name in files + dirs:
        low = name.lower()
        rel = str(pathlib.Path(root, name).relative_to(WS))
        if "cninfo" in low: hits["cninfo"].append(rel)
        if "tencent" in low: hits["tencent"].append(rel)
for k in ("cninfo","tencent"):
    print(k, "filename_hits", len(hits[k]), hits[k][:20])
supp = WS / "data-3y/supplement"
print("supplement_dir_exists", supp.exists(),
      "ext_fields", (supp/"ext_fields.csv").exists(),
      "provenance", (supp/"provenance.json").exists())
for rel in ["18w-work/bs_aligned_v2.npz","18w-work/turn_aligned_v2.npz",
            "helper2816_2820/2816_isST延段通道/report.md",
            "helper2821_2825/2824_isST验收器/report.md","6493_task/report.md"]:
    q = WS / rel
    print("exists", rel, q.exists(), q.stat().st_size if q.exists() else "-")
data_ext = (".csv",".parquet",".npz",".json",".csv.gz")
prod = [h for k in ("cninfo","tencent") for h in hits[k] if h.lower().endswith(data_ext)]
print("cninfo_tencent_data_products", len(prod), prod[:20], "(md notes/library code excluded)")
no_product = not prod and not (supp/"ext_fields.csv").exists()
print("verifiable_PIT_backfill_source_on_disk", not no_product)
if total > 0 and no_product:
    print(f"verdict: isST gap {total} rows 2026-12-09..{max(rows)}, no cninfo/tencent backfill product and no supplement on disk; cninfo announcement date != ST effective date and Tencent amount probe full-volume rate-limit unverified (prior evidence, not re-probed); no verifiable PIT backfill source, maintain fail-closed HOLD 0/30, stop per-round re-checks, reopen only on new data source passing 2824 six-item acceptance")
else:
    print(f"verdict: gap={total} no_product={no_product}, recheck required before any backfill")
print("formal_pass=0")

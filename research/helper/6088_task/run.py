import gzip, csv, collections, pathlib, hashlib
base=pathlib.Path.home()/"workspace/data-3y"
f=base/"ashare_mainboard_daily_20231212_20261211.csv.gz"
manifest=(base/"manifest.md").read_text(errors="replace")
print("manifest_has_20261217_increment", "增量记录 2026-12-17" in manifest)
print("manifest_total_rows_claim 2325999", "2,325,999" in manifest)
# manifest arithmetic for sina segment
parts={"2026-12-09":3192,"2026-12-10":3192,"2026-12-11":3191,"2026-12-14":3191,"2026-12-15":3191,"2026-12-16":3189,"2026-12-17":3190}
print("manifest_sina_sum", sum(parts.values()), parts)
per=collections.Counter(); empty=collections.Counter(); total=0; maxd=""; samples=[]
with gzip.open(f,"rt",newline="") as fh:
    r=csv.DictReader(fh)
    print("header", r.fieldnames)
    for row in r:
        total+=1; d=row["date"]; maxd=max(maxd,d)
        if d>="2026-12-09":
            per[d]+=1
            for c in ("isST","amount","turnover"):
                if row[c]=="" or row[c] is None: empty[(d,c)]+=1
            if len(samples)<3 and d=="2026-12-17": samples.append({k:row[k] for k in ("date","code","close","amount","isST","turnover","source")})
print("total_rows_streamed", total)
print("max_date", maxd)
for d in sorted(per):
    print(d, "rows",per[d], "isST_empty",empty[(d,"isST")], "amount_empty",empty[(d,"amount")], "turnover_empty",empty[(d,"turnover")], "manifest_rows",parts.get(d), "match",per[d]==parts.get(d))
print("gap_isST_empty_20261209_17", sum(empty[(d,"isST")] for d in per))
print("gap_dates", sorted(per))
print("samples_20261217", samples)
print("paper_legs 0/30 HOLD (isST gap unresolved, fail-closed, no backfill)")
print("slippage_kill median_one_sided>0.15% (frozen spec, not triggered: no legs)")
print("formal_pass=0")

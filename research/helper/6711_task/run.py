# 6711 日线增量落盘三证终查: done=3446 / 主文件mtime+12-18行 / manifest 12-18记录
import gzip, csv, hashlib, os, datetime
base = os.path.expanduser("~/workspace/data-3y")
main = os.path.join(base, "ashare_mainboard_daily_20231212_20261211.csv.gz")
done = sum(1 for _ in open(os.path.join(base, "gap_20261218_done.txt")))
print("done_lines", done)
st = os.stat(main)
print("main_mtime_cst", datetime.datetime.fromtimestamp(st.st_mtime, datetime.timezone(datetime.timedelta(hours=8))).isoformat(), "size", st.st_size)
total = 0; by = {}; blank_gap = 0
with gzip.open(main, "rt") as f:
    for r in csv.DictReader(f):
        total += 1
        if r["date"] >= "2026-12-09":
            by[r["date"]] = by.get(r["date"], 0) + 1
            if r["isST"] == "":
                blank_gap += 1
print("total_rows", total)
print("rows_by_day_1209_1218", by)
print("blank_isST_1209_1218", blank_gap)
print("sha256", hashlib.sha256(open(main, "rb").read()).hexdigest())
man = open(os.path.join(base, "manifest.md")).read()
print("manifest_has_2026-12-18_record", "增量记录 2026-12-18" in man)
print("proof1_done_3446", done == 3446)
print("proof2_main_has_1218", by.get("2026-12-18", 0) > 0)
print("proof3_manifest", "增量记录 2026-12-18" in man)
print("formal_pass=0")

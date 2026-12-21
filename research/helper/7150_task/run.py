import re,sys,pathlib,csv,datetime,gzip,collections
# args: tencent_csv tencent_done gap_fill_log main_gz DAILY HELPER_TODO
tc,td,log,main,daily,todo=[pathlib.Path(p) for p in sys.argv[1:7]]
rows=list(csv.DictReader(tc.open()))
done=[l.strip() for l in td.read_text().splitlines() if l.strip()]
dates=collections.Counter(r['date'] for r in rows)
print(f"snapshot_cst={datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).strftime('%Y-%m-%d %H:%M:%S')}")
print(f"tencent_rows={len(rows)} done={len(done)} dup_done={len(done)-len(set(done))} date_min={min(dates) if dates else None} date_max={max(dates) if dates else None} rows_2026-12-21={dates.get('2026-12-21',0)}")
print(f"gap_fill_log_first={log.read_text().splitlines()[0] if log.exists() else 'missing'}")
print(f"gap_fill_log_lines={len(log.read_text().splitlines()) if log.exists() else 0}")
n=0; miss=collections.Counter(); c21=0; maxd=""
with gzip.open(main,"rt") as f:
    rd=csv.DictReader(f)
    for r in rd:
        n+=1; maxd=max(maxd,r["date"])
        if r["date"]=="2026-12-21":
            c21+=1
            for c in ("amount","isST","turnover"):
                if not r[c]: miss[c]+=1
print(f"main_total={n} maxdate={maxd} rows_2026-12-21={c21} miss_2026-12-21={dict(miss)} main_size={main.stat().st_size}")
d=daily.read_text() if daily.exists() else ""
print(f"daily_has_7149={'7149' in d} daily_has_7150={'7150' in d}")
unc=[re.match(r'(\d+)',l).group(1) for l in todo.read_text().splitlines() if re.match(r'^\d+\.\s',l) and '✅' not in l]
print(f"todo_unchecked={len(unc)} ids={unc}")
print("formal_pass=0")

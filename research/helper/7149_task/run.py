import re,sys,pathlib,csv,datetime,gzip,collections
# args: gap_csv done_txt failures_txt increment_log main_gz daily_md HELPER_TODO.md
gap,done,fail,log,main,daily,todo=[pathlib.Path(p) for p in sys.argv[1:8]]
rows=list(csv.DictReader(gap.open()))
done_n=len([l for l in done.read_text().splitlines() if l.strip()])
fail_lines=[l for l in fail.read_text().splitlines() if l.strip()]
logt=log.read_text()
finals=re.findall(r'\{"stopped".*\}',logt)
dates=sorted(set(r['date'] for r in rows)); syms=[r['symbol'] for r in rows]
n=0; bydate=collections.Counter(); miss=collections.Counter(); seen=set(); dup=0; maxd=""
with gzip.open(main,"rt") as f:
    rd=csv.DictReader(f)
    for r in rd:
        n+=1; maxd=max(maxd,r["date"])
        if r["date"]>="2026-12-18": bydate[r["date"]]+=1
        k=(r["date"],r["symbol"])
        if k in seen: dup+=1
        seen.add(k)
        if r["date"]=="2026-12-21":
            for c in rd.fieldnames:
                if not r[c]: miss[c]+=1
print(f"snapshot_cst={datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).strftime('%Y-%m-%d %H:%M:%S')}")
print(f"gap_rows={len(rows)} dates={dates} dup_symbol={len(syms)-len(set(syms))} done={done_n} failures_file_lines={len(fail_lines)}")
print(f"log_finals={finals}")
print(f"main_total={n} maxdate={maxd} bydate={dict(sorted(bydate.items()))} dup_date_symbol={dup} size={main.stat().st_size}")
print(f"miss_2026-12-21={dict(miss)}")
d=daily.read_text(); print(f"daily_has_7148={'7148' in d} daily_has_7149={'7149' in d}")
unc=[re.match(r'(\d+)',l).group(1) for l in todo.read_text().splitlines() if re.match(r'^\d+\.\s',l) and '✅' not in l]
print(f"todo_unchecked={len(unc)} ids={unc}")
print("formal_pass=0")

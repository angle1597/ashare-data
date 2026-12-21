import re,sys,pathlib,csv,datetime
# args: gap_csv done_txt failures_txt increment_log daily_md top20_md HELPER_TODO.md
gap,done,fail,log,daily,top20,todo=[pathlib.Path(p) for p in sys.argv[1:8]]
rows=list(csv.DictReader(gap.open()))
done_n=len([l for l in done.read_text().splitlines() if l.strip()])
fail_n=len([l for l in fail.read_text().splitlines() if l.strip()])
prog=re.findall(r'progress (\d+)/(\d+) ok=(\d+) fail=(\d+) rows=(\d+)',log.read_text())
dates=sorted(set(r['date'] for r in rows)); syms=[r['symbol'] for r in rows]
print(f"snapshot_cst={datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).strftime('%Y-%m-%d %H:%M:%S')}")
print(f"gap_rows={len(rows)} dates={dates} dup_symbol={len(syms)-len(set(syms))} done={done_n} failures={fail_n}")
print(f"log_progress_last={prog[-1] if prog else '未核实'} universe=3446")
d=daily.read_text(); print(f"daily_has_7145={'7145' in d} daily_has_7146={'7146' in d} daily_has_7147={'7147' in d}")
t=top20.read_text(); print(f"top20_2026_12_21_sections={len(re.findall(r'^## 2026-12-21',t,re.M))}")
unc=[re.match(r'(\d+)',l).group(1) for l in todo.read_text().splitlines() if re.match(r'^\d+\.\s',l) and '✅' not in l]
print(f"todo_unchecked={len(unc)} ids={unc}")
print("formal_pass=0")

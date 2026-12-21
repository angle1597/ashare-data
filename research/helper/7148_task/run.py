import re,sys,pathlib,csv,datetime,json
# args: gap_csv done_txt failures_txt increment_log daily_md HELPER_TODO.md
gap,done,fail,log,daily,todo=[pathlib.Path(p) for p in sys.argv[1:7]]
rows=list(csv.DictReader(gap.open()))
done_n=len([l for l in done.read_text().splitlines() if l.strip()])
fail_lines=[l for l in fail.read_text().splitlines() if l.strip()]
logt=log.read_text()
prog=re.findall(r'progress (\d+)/(\d+) ok=(\d+) fail=(\d+) rows=(\d+)',logt)
stop='STOP 3 consecutive failures' in logt
m=re.search(r'\{"stopped".*\}',logt)
dates=sorted(set(r['date'] for r in rows)); syms=[r['symbol'] for r in rows]
print(f"snapshot_cst={datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).strftime('%Y-%m-%d %H:%M:%S')}")
print(f"gap_rows={len(rows)} dates={dates} dup_symbol={len(syms)-len(set(syms))} done={done_n} failures={len(fail_lines)}")
print(f"failure_symbols={[l.split()[0] for l in fail_lines]}")
print(f"log_progress_last={prog[-1] if prog else '未核实'} stop3={stop}")
print(f"log_final={m.group(0) if m else '未核实'}")
d=daily.read_text(); print(f"daily_has_7147={'7147' in d} daily_has_7148={'7148' in d}")
unc=[re.match(r'(\d+)',l).group(1) for l in todo.read_text().splitlines() if re.match(r'^\d+\.\s',l) and '✅' not in l]
print(f"todo_unchecked={len(unc)} ids={unc}")
print("formal_pass=0")

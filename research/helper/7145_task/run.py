import re,sys,pathlib
score=pathlib.Path(sys.argv[1]).read_text() if len(sys.argv)>1 else ''
todo=pathlib.Path(sys.argv[2]).read_text() if len(sys.argv)>2 else ''
rows=[]
for l in score.splitlines():
    m=re.match(r'^(\d+)\s+(\S+)\s+(\d{6})\s+([\d.]+)\s+(.*)$',l)
    if m: rows.append((int(m.group(1)),m.group(2),m.group(3),float(m.group(4)),m.group(5)))
main=lambda c:c[:3] in ('600','601','603','605','000','001','002','003')
lt60=[r for r in rows if r[3]<60]; ge60=[r for r in rows if r[3]>=60]
print(f"rows={len(rows)} rank_ok={ [r[0] for r in rows]==list(range(1,len(rows)+1)) } score_desc={all(rows[i][3]>=rows[i+1][3] for i in range(len(rows)-1))}")
print(f"lt60={len(lt60)} lt60_mainboard={sum(main(r[2]) for r in lt60)} ge60={len(ge60)} ge60_list={[(r[1],r[2],r[3]) for r in ge60]}")
print(f"label_avoid_ge60={[(r[1],r[2],r[3]) for r in ge60 if r[4].startswith('回避')]}")
for k in ['t_date','t_plus_1_date','preopen_increment_asof','collect_ts','总行数']:
    m=re.search(rf'^- {k}.*$',score,re.M); print(m.group(0) if m else f"{k}=未核实")
unc=[re.match(r'(\d+)',l).group(1) for l in todo.splitlines() if re.match(r'^\d+\.\s',l) and '✅' not in l]
print(f"todo_unchecked={len(unc)} ids={unc}")
print("formal_pass=0")

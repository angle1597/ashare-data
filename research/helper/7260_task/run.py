import csv,gzip,re,sys,collections,os,datetime
main,ledger,gap,daily,todo=sys.argv[1:6]
led=list(csv.DictReader(open(ledger,encoding='utf-8')))
print('ledger_rows',len(led))
print('by_line_status',dict(collections.Counter((r['line'],r['status']) for r in led)))
print('by_signal',dict(sorted(collections.Counter(r['signal_date'] for r in led).items())))
print('entry_filled',sum(bool(r['entry_price'].strip()) for r in led),'leg_unique',len({r['leg_id'] for r in led}),'code_unique',len({r['code'] for r in led}))
print('ledger_mtime_cst',datetime.datetime.fromtimestamp(os.path.getmtime(ledger),datetime.timezone(datetime.timedelta(hours=8))).isoformat())
g=list(csv.DictReader(open(gap,encoding='utf-8')))
gc=[r['symbol'][-6:] for r in g]
print('gap_rows',len(g),'dates',sorted({r['date'] for r in g}),'unique',len(set(gc)),'dup',len(gc)-len(set(gc)),'close_bad',sum(not r['close'] or float(r['close'])<=0 for r in g))
targets={r['code'] for r in led}|{'000955'}
print('gap_target_cover',len(targets&set(gc)),'/',len(targets))
total=0; d22=[]; maxd=''
with gzip.open(main,'rt',encoding='utf-8') as f:
    for r in csv.DictReader(f):
        total+=1; maxd=max(maxd,r['date'])
        if r['date']=='2026-12-22': d22.append(r)
codes=[r['code'] for r in d22]
print('main_total',total,'maxdate',maxd,'d22_rows',len(d22),'unique',len(set(codes)),'dup',len(codes)-len(set(codes)))
for k in ('close','amount','turnover','isST'):
    print('d22_missing_'+k,sum(not str(r[k]).strip() for r in d22))
print('main_target_cover',len(targets&set(codes)),'/',len(targets),'gap_eq_main',set(gc)==set(codes))
dt=open(daily,encoding='utf-8').read()
print('daily_sections',len(re.findall(r'^## \d+ ',dt,re.M)),'daily_last',re.findall(r'^## (\d+) ',dt,re.M)[-1:])
tt=open(todo,encoding='utf-8',errors='replace').read().splitlines()
un=[int(re.match(r'^(\d+)\.',l).group(1)) for l in tt if re.match(r'^\d+\.',l) and '✅' not in l]
print('todo_unchecked',un)
print('todo_last_numbered',max(int(re.match(r'^(\d+)\.',l).group(1)) for l in tt if re.match(r'^\d+\.',l)))
print('formal_pass=0')

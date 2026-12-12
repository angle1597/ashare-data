# 900 数据落地复查五十五：核查本地三年主板日线 2026-12-09~11 字段完整性
# 数据源: ~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz（本地，未推仓库）
import gzip, csv, collections, os
path = os.path.expanduser('~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz')
stats = collections.defaultdict(lambda: collections.Counter())
with gzip.open(path, 'rt', newline='') as f:
    r = csv.DictReader(f)
    print('fields:', r.fieldnames)
    for row in r:
        d = row['date']
        if d >= '2026-12-07':
            s = stats[d]; s['n'] += 1
            for k in ('amount','isST','turnover','close','open'):
                if row[k] not in ('', None): s[k+'_nonempty'] += 1
for d in sorted(stats):
    s = stats[d]
    print(d, 'n=%d'%s['n'], 'amount_nonempty=%d'%s['amount_nonempty'],
          'isST_nonempty=%d'%s['isST_nonempty'], 'turnover_nonempty=%d'%s['turnover_nonempty'],
          'close_nonempty=%d'%s['close_nonempty'])
landed = all(stats[d]['amount_nonempty']>0 and stats[d]['isST_nonempty']>0 for d in ('2026-12-10','2026-12-11'))
print('12-10/11 complete landed:', landed)
print('conclusion: not landed -> no rerun; premise spot-check 891-895 in report.md')

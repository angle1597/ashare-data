import pandas as pd,datetime
fin=pd.read_csv('/home/hatch/workspace/18w-work/data/fin_bs.csv.gz',usecols=['pubDate'])
m=fin['pubDate'].max(); print('rows',len(fin),'pubDate_max',m)
print('stale_days',(datetime.date(2026,12,17)-datetime.date.fromisoformat(m)).days)
print('days_to_2027-01-01',(datetime.date(2027,1,1)-datetime.date(2026,12,17)).days,'verdict=HOLD 0/30')

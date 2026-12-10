import urllib.request,urllib.parse,json,numpy as np,datetime as dt
U='http://www.cninfo.com.cn/new/hisAnnouncement/query'
MAIN=('600','601','603','605','000','001','002','003')
out=[]
import sys
_t=dt.date.today();SD=(sys.argv[1] if len(sys.argv)>1 else (_t-dt.timedelta(days=1)).isoformat())+'~'+(_t+dt.timedelta(days=1)).isoformat()
for kw in ['增持计划','回购股份方案','回购公司股份方案','以集中竞价交易方式回购']:
  for p in range(1,6):
    data=urllib.parse.urlencode(dict(pageNum=p,pageSize=30,column='szse',tabName='fulltext',searchkey=kw,seDate=SD,isHLtitle='true')).encode()
    j=json.loads(urllib.request.urlopen(urllib.request.Request(U,data=data,headers={'User-Agent':'Mozilla/5.0'}),timeout=20).read())
    a=j.get('announcements') or []
    for x in a:
      t=x['announcementTitle'].replace('<em>','').replace('</em>','');c=x['secCode'] or ''
      if c.startswith(MAIN) and 'ST' not in x['secName']: out.append((c,x['secName'],dt.datetime.fromtimestamp(x['announcementTime']/1000).strftime('%m-%d'),t))
    if len(a)<30: break
d=np.load('cache/full.npz',allow_pickle=True);C,H=d['C'],d['H'];syms=[str(s)[-6:] for s in d['syms']]
seen=set()
for c,n,day,t in out:
  if (c,t) in seen: continue
  seen.add((c,t))
  bad=any(w in t for w in ['实施','进展','完成','结果','首次','累计','届满','注销','回购报告书','法律意见','核查'])
  if bad: continue
  if c in syms:
    i=syms.index(c)
    with np.errstate(all='ignore'):
      low=C[-1,i]/np.nanmax(H[-250:,i])-1;r20=C[-1,i]/C[-21,i]-1;r60=C[-1,i]/C[-61,i]-1
    print(f'{c}|{n}|{day}|low{low*100:.0f}%|20d{r20*100:.0f}%|60d{r60*100:.0f}%|{t[:60]}')
  else: print(f'{c}|{n}|{day}|nodata|{t[:60]}')

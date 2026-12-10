import urllib.request,urllib.parse,json,time,pickle,os,sys,datetime as dt
from concurrent.futures import ThreadPoolExecutor
KW={'buyback':'回购股份方案','buyback2':'回购公司股份方案','dingzeng':'发行股票预案','chongzu':'重大资产重组','faxinggou':'发行股份购买资产','kongzhi':'控制权','tingpai':'筹划','yuzeng':'业绩预增','niukui':'扭亏','zhongbiao':'中标','hetong':'重大合同','zengchi':'增持计划','jili':'激励计划（草案）'}
U='http://www.cninfo.com.cn/new/hisAnnouncement/query'
MAIN=('600','601','603','605','000','001','002','003')
def months():
    d=dt.date(2023,1,1)
    while d<dt.date(2026,12,8):
        e=(d.replace(day=28)+dt.timedelta(days=4)).replace(day=1)
        yield d,min(e-dt.timedelta(days=1),dt.date(2026,12,7)); d=e
def q(kw,a,b,p):
    for _ in range(4):
        try:
            data=urllib.parse.urlencode(dict(pageNum=p,pageSize=30,column='szse',tabName='fulltext',searchkey=kw,seDate=f'{a}~{b}',isHLtitle='true')).encode()
            rq=urllib.request.Request(U,data=data,headers={'User-Agent':'Mozilla/5.0'})
            return json.loads(urllib.request.urlopen(rq,timeout=20).read())
        except Exception: time.sleep(2)
    return None
def job(args):
    k,a,b=args;kw=KW[k];out=[];p=1
    while True:
        j=q(kw,a,b,p)
        if not j or not j.get('announcements'): break
        for x in j['announcements']:
            c=x['secCode'] or ''
            if c.startswith(MAIN):
                out.append((c,x['secName'],x['announcementTime'],k,x['announcementTitle'].replace('<em>','').replace('</em>','')))
        if p*30>=j.get('totalAnnouncement',0) or p>=100: break
        p+=1
    return out
tasks=[(k,a,b) for k in KW for a,b in months()]
res=[]
with ThreadPoolExecutor(10) as ex:
    for i,o in enumerate(ex.map(job,tasks)):
        res+=o
        if i%50==0: print(i,len(tasks),len(res),flush=True); pickle.dump(res,open('cache/events_part.pkl','wb'))
pickle.dump(res,open('cache/events.pkl','wb'));print('done',len(res))

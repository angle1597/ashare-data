import json,time,numpy as np,urllib.request
H={"Referer":"https://finance.sina.com.cn","User-Agent":"Mozilla/5.0"}
import os,hashlib
def get(u):
    f='/tmp/bk_'+hashlib.md5(u.encode()).hexdigest()
    if os.path.exists(f): return json.load(open(f))
    for k in range(4):
        try:
            d=json.loads(urllib.request.urlopen(urllib.request.Request(u,headers=H),timeout=15).read().decode("utf-8","ignore"));json.dump(d,open(f,'w'));return d
        except Exception as e: time.sleep(2)
    raise
B="https://vip.stock.finance.sina.com.cn/quotes_service/api/json_v2.php/"
bks=get(B+"MoneyFlow.ssl_bkzj_bk?page=1&num=200&sort=netamount&asc=0&fenlei=0")
print('boards',len(bks))
out=[]
for b in bks:
    r=get(B+f"MoneyFlow.ssl_bkzj_zjlrqs?page=1&num=60&sort=opendate&asc=0&bankuai=0%2F{b['category']}")
    r=r[::-1]
    net=np.array([float(x['r0_net']) for x in r])/1e8; ch=np.array([float(x['avg_changeratio']) for x in r])
    def w(n):
        return net[-n:].sum(), (net[-n:]>0).sum(), np.prod(1+ch[-n:])-1
    o={'name':b['name'],'n':len(r),'d0':r[0]['opendate'],'d1':r[-1]['opendate']}
    for n in (5,20,60): o[n]=w(n)
    out.append(o);time.sleep(0.15)
json.dump(out,open('bkflow_1210.json','w'),ensure_ascii=False,default=float)
for n in (5,20,60):
    print('== 近',n,'日 主力净流入前8')
    for o in sorted(out,key=lambda o:-o[n][0])[:8]:
        print(o['name'],round(o[n][0],1),'亿 流入天',o[n][1],'涨跌',round(o[n][2]*100,1),'%')
    print('-- 净流出前3')
    for o in sorted(out,key=lambda o:o[n][0])[:3]:
        print(o['name'],round(o[n][0],1),'亿 涨跌',round(o[n][2]*100,1),'%')
print(out[0]['d0'],out[0]['d1'],min(o['n'] for o in out))
# persistent: positive in all three windows
print('== 三个窗口都净流入:',[ (o['name'],round(o[5][0],1),round(o[20][0],1),round(o[60][0],1)) for o in out if o[5][0]>0 and o[20][0]>0 and o[60][0]>0])

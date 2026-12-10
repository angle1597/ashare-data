import json,time,urllib.request,os,hashlib,numpy as np,pickle
H={"Referer":"https://finance.sina.com.cn","User-Agent":"Mozilla/5.0"}
B="https://vip.stock.finance.sina.com.cn/quotes_service/api/json_v2.php/"
def get(u):
    f='/tmp/bk_'+hashlib.md5(u.encode()).hexdigest()
    if os.path.exists(f): return json.load(open(f))
    for k in range(5):
        try:
            d=json.loads(urllib.request.urlopen(urllib.request.Request(u,headers=H),timeout=30).read().decode());json.dump(d,open(f,'w'));return d
        except Exception: time.sleep(3)
    raise SystemExit('fail '+u)
bks=get(B+"MoneyFlow.ssl_bkzj_bk?page=1&num=200&sort=netamount&asc=0&fenlei=0")
data={}
for b in bks:
    r=get(B+f"MoneyFlow.ssl_bkzj_zjlrqs?page=1&num=2500&sort=opendate&asc=0&bankuai=0%2F{b['category']}")
    data[b['name']]=r[::-1]
pickle.dump(data,open('cache/bkflow_hist.pkl','wb'))
print(len(data),{k:len(v) for k,v in list(data.items())[:5]})

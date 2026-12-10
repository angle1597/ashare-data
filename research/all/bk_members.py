import json,time,urllib.request,pickle,os
H={"Referer":"https://finance.sina.com.cn","User-Agent":"Mozilla/5.0"}
B="https://vip.stock.finance.sina.com.cn/quotes_service/api/json_v2.php/"
def get(u):
    for k in range(5):
        try: return json.loads(urllib.request.urlopen(urllib.request.Request(u,headers=H),timeout=30).read().decode('gbk','ignore'))
        except Exception as e: time.sleep(3)
    return []
bks=json.load(open([f for f in ['/tmp/'+x for x in os.listdir('/tmp') if x.startswith('bk_')] if 'new_' in open(f).read()[:300] and 'category' in open(f).read()[:300]][0]))
mem={}
for b in bks:
    out=[]
    for p in range(1,8):
        r=get(B+f"Market_Center.getHQNodeData?page={p}&num=100&sort=symbol&asc=1&node={b['category']}")
        if not r: break
        out+= [x['symbol'] for x in r]
        if len(r)<100: break
    mem[b['name']]=out;time.sleep(0.1)
pickle.dump(mem,open('cache/bk_members.pkl','wb'))
print(len(mem),sum(len(v) for v in mem.values()),list(mem.items())[0][1][:5])

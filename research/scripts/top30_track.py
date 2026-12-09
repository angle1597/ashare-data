"""主板涨幅榜前30 每日追踪。
用法：
  python3 top30_track.py snapshot   # 收盘后抓当日主板涨幅前30，存 track/top30_YYYYMMDD.json
  python3 top30_track.py update     # 更新所有20个交易日内入榜票与预测的后续最高涨幅，输出统计
  python3 top30_track.py pick 代码 "理由"   # 记录当日唯一候选（以当日收盘价为基准）
判定：入榜/预测日收盘价为基准，之后20个交易日内最高价≥1.5倍算命中“涨50%”。
"""
import json,os,sys,time,datetime,backtest as B
T='track';os.makedirs(T,exist_ok=True)
MAIN=('600','601','603','605','000','001','002','003')
def node(page):
    t=B.get(f"https://vip.stock.finance.sina.com.cn/quotes_service/api/json_v2.php/Market_Center.getHQNodeData?page={page}&num=100&sort=changepercent&asc=0&node=hs_a")
    return json.loads(t) if t and t.strip() not in('[]','null') else []
def kl(sym,n=40):
    t=B.get(f"https://quotes.sina.cn/cn/api/json_v2.php/CN_MarketDataService.getKLineData?symbol={sym}&scale=240&ma=no&datalen={n}")
    try: return [(r['day'],float(r['open']),float(r['high']),float(r['low']),float(r['close']),float(r['volume'])) for r in json.loads(t)]
    except Exception: return []
def snapshot():
    rows=[];p=1
    while len(rows)<30 and p<6:
        for r in node(p):
            if r['code'][:3] in MAIN and 'ST' not in r['name'] and '退' not in r['name'] and r['name'][:1] not in ('N','C') and float(r['trade'] or 0)>0:
                rows.append(dict(code=r['code'],symbol=r['symbol'],name=r['name'],close=float(r['trade']),chg=float(r['changepercent']),amount_yi=round(float(r['amount'])/1e8,2),turnover=float(r.get('turnoverratio') or 0),nmc_yi=round(float(r['nmc'])/1e4,1)))
        p+=1
    rows=rows[:30]
    k=kl(rows[0]['symbol'],2);day=k[-1][0] if k else datetime.date.today().isoformat()
    if day!=datetime.date.today().isoformat(): print('今日非交易日或数据未更新',day);return
    for r in rows:
        kk=kl(r['symbol'],260)
        if len(kk)>60:
            c=[x[4] for x in kk];h=[x[2] for x in kk];v=[x[5] for x in kk]
            r['r5']=round(c[-1]/c[-6]*100-100,1);r['r20']=round(c[-1]/c[-21]*100-100,1)
            r['lu20']=sum(1 for j in range(-20,0) if c[j]>=round(c[j-1]*1.1,2)-0.005)
            r['vs_hi250']=round(c[-1]/max(h[:-1])*100-100,1);r['vol5_vs60']=round(sum(v[-5:])/5/(sum(v[-65:-5])/60),2)
        time.sleep(0.1)
    json.dump(dict(day=day,rows=rows),open(f'{T}/top30_{day.replace("-","")}.json','w'),ensure_ascii=False,indent=0)
    print(day,'已存',len(rows));[print(r) for r in rows]
def pick(code,reason):
    f=f'{T}/predictions.json';P=json.load(open(f)) if os.path.exists(f) else []
    snap=sorted(x for x in os.listdir(T) if x.startswith('top30_'))[-1];S=json.load(open(f'{T}/{snap}'))
    r=[x for x in S['rows'] if x['code']==code]
    base=r[0]['close'] if r else kl(('sh' if code[0]=='6' else 'sz')+code,2)[-1][4]
    name=r[0]['name'] if r else code
    P.append(dict(day=S['day'],code=code,name=name,base=base,reason=reason));json.dump(P,open(f,'w'),ensure_ascii=False,indent=0);print('记录',P[-1])
def follow(sym,day,base):
    k=[x for x in kl(sym,60) if x[0]>day][:20]
    if not k: return None
    return dict(n=len(k),maxup=round(max(x[2] for x in k)/base*100-100,1),now=round(k[-1][4]/base*100-100,1),hit=max(x[2] for x in k)>=base*1.5,done=len(k)>=20)
def update():
    out={};snaps=sorted(x for x in os.listdir(T) if x.startswith('top30_'))
    for s in snaps:
        S=json.load(open(f'{T}/{s}'))
        for r in S['rows']:
            if 'follow' in r and r['follow'] and r['follow']['done']: continue
            r['follow']=follow(r['symbol'],S['day'],r['close']);time.sleep(0.05)
        json.dump(S,open(f'{T}/{s}','w'),ensure_ascii=False,indent=0)
        fs=[r['follow'] for r in S['rows'] if r.get('follow')]
        out[S['day']]=dict(n=len(fs),hit=sum(f['hit'] for f in fs),best=max([f['maxup'] for f in fs],default=None))
    print('入榜批次后续（20日内最高≥+50%只数）:',out)
    f=f'{T}/predictions.json'
    if os.path.exists(f):
        P=json.load(open(f))
        for p in P:
            if p.get('follow',{}) and p['follow'].get('done'): continue
            p['follow']=follow(('sh' if p['code'][0]=='6' else 'sz')+p['code'],p['day'],p['base'])
        json.dump(P,open(f,'w'),ensure_ascii=False,indent=0)
        done=[p for p in P if p.get('follow') and p['follow']['done']]
        print(f"预测 {len(P)} 次，已满20日 {len(done)} 次，命中 {sum(p['follow']['hit'] for p in done)}")
        for p in P[-10:]: print(p)
if __name__=='__main__':
    a=sys.argv[1]
    if a=='snapshot': snapshot()
    elif a=='update': update()
    elif a=='pick': pick(sys.argv[2],sys.argv[3] if len(sys.argv)>3 else '')

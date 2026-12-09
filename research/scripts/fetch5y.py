import json,os,time,pickle,sys
from concurrent.futures import ThreadPoolExecutor
import backtest as B
U=json.load(open('cache/main_universe.json'))
syms=[(s['symbol'] if isinstance(s,dict) else s) for s in U]
def k(sym):
    f=f'cache/k5/{sym}.json'
    if os.path.exists(f): return 1
    t=B.get(f"https://quotes.sina.cn/cn/api/json_v2.php/CN_MarketDataService.getKLineData?symbol={sym}&scale=240&ma=no&datalen=1500")
    try:
        x=[[r['day'],float(r['open']),float(r['high']),float(r['low']),float(r['close']),float(r['volume'])] for r in json.loads(t)]
        json.dump(x,open(f,'w'));return 1
    except Exception: return 0
with ThreadPoolExecutor(6) as ex: r=list(ex.map(k,syms))
print('kline ok',sum(r),'/',len(syms),flush=True)
# 2021-2022 公告
idx=json.load(open('cache/k5/sh600000.json'))
days=[d[0].replace('-','') for d in idx if '20201201'<=d[0].replace('-','')<'20230101']
import akshare as ak
KW=['重大资产重组','重组','控制权','实际控制人','业绩预增','预增','扭亏','中标','重大合同','合同','回购','增持','定增','收购','股权转让','摘牌']
def one(day):
    fn=f'cache/ev/{day}.pkl'
    if os.path.exists(fn): return 1
    for _ in range(3):
        try: df=ak.stock_notice_report(symbol='全部',date=day);break
        except Exception: time.sleep(3);df=None
    if df is None: return 0
    df=df[df['代码'].str[:3].isin(['600','601','603','605','000','001','002','003'])]
    df=df[df['公告标题'].str.contains('|'.join(KW))|df['公告类型'].str.contains('重组|控制权|业绩|回购|增持|合同')]
    pickle.dump(df[['代码','公告标题','公告类型','公告日期']],open(fn,'wb'));return 1
with ThreadPoolExecutor(4) as ex: r=list(ex.map(one,days))
print('events ok',sum(r),'/',len(days))

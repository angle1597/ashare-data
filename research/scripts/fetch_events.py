import akshare as ak, numpy as np, pickle, os, sys, time
from concurrent.futures import ThreadPoolExecutor
d=np.load('cache/full.npz',allow_pickle=True); days=[str(x)[:10].replace('-','') for x in d['days']]
os.makedirs('cache/ev',exist_ok=True)
KW=['重大资产重组','重组','控制权','实际控制人','业绩预增','预增','扭亏','中标','重大合同','合同','回购','增持','定增','收购','股权转让','摘牌']
def one(day):
    fn=f'cache/ev/{day}.pkl'
    if os.path.exists(fn): return
    for k in range(3):
        try:
            df=ak.stock_notice_report(symbol='全部',date=day); break
        except Exception as e:
            time.sleep(2); df=None
    if df is None: return
    df=df[df['代码'].str[:3].isin(['600','601','603','605','000','001','002','003'])]
    df=df[df['公告标题'].str.contains('|'.join(KW))|df['公告类型'].str.contains('重组|控制权|业绩|回购|增持|合同')]
    pickle.dump(df[['代码','公告标题','公告类型','公告日期']],open(fn,'wb'))
with ThreadPoolExecutor(6) as ex: list(ex.map(one,days))
print('done')

"""Item14 P3 streaming expansion: deterministic random main-board sample from v2 universe.
Seed 14, 220 codes excl pilot73. Stream HF 1min -> daily tail metrics -> delete raw.
403/429: stop immediately, record. 404: skip (not in HF), count. No retries on 403/429.
"""
import os, time, urllib.request, urllib.error, json
import numpy as np, pandas as pd
OUT=os.path.expanduser('~/workspace/helper-14-tail_lift'); TMP='/tmp/h14dl'; os.makedirs(TMP,exist_ok=True)
z=np.load(os.path.expanduser('~/workspace/18w-work/data/cache_full5_v2.npz'),allow_pickle=True)
syms=[s[2:] for s in z['syms']]  # sh600000->600000
pilot=pd.read_parquet(os.path.expanduser('~/workspace/helper-03-hf-intraday/hf_intraday_daily_pilot.parquet'))
pilot_codes=sorted(set(c.replace('test_hf_','') for c in pilot.code.unique()))
pool=[c for c in syms if c not in pilot_codes]
rng=np.random.default_rng(14); sample=sorted(rng.choice(pool,size=220,replace=False).tolist())
json.dump({'pilot':pilot_codes,'sample220':sample,'pool':len(pool),'universe':len(syms)},open(f'{OUT}/sample_list.json','w'))
print('universe',len(syms),'pilot',len(pilot_codes),'pool',len(pool),'sample',len(sample),flush=True)
def daily(code,df):
    df=df[(df.timestamp>='2021-01-01')&(df.timestamp<='2026-08-07 23:59')].copy()
    if df.empty: return None
    df['date']=df.timestamp.dt.normalize(); df['hm']=df.timestamp.dt.strftime('%H:%M')
    g=df.groupby('date')
    base=pd.DataFrame({'day_vol':g.volume.sum(),'n_bars':g.size()})
    def pick(hm,col):
        s=df[df.hm==hm].groupby('date')[col].first(); return s
    base['open_px']=pick('09:30','open'); base['close_px']=pick('15:00','close')
    base['open1430']=pick('14:30','open'); base['close0934']=pick('09:34','close')
    t=df[(df.hm>='14:30')&(df.hm<='15:00')].groupby('date').agg(tail30_vol=('volume','sum'),tail30_amt=('turnover','sum'))
    o=df[df.hm.isin(['09:30','09:31','09:32','09:33','09:34'])].groupby('date').agg(open5_vol=('volume','sum'),open5_amt=('turnover','sum'))
    base=base.join(t).join(o).dropna(subset=['open_px','close_px','open1430','close0934']).reset_index()
    base['code']=code; base['day_ret']=base.close_px/base.open_px-1
    base['open5_ret']=base.close0934/base.open_px-1; base['tail30_ret']=base.close_px/base.open1430-1
    base['tail30_vol_share']=base.tail30_vol/base.day_vol; base['open5_vol_share']=base.open5_vol/base.day_vol
    return base[['code','date','open_px','close_px','day_ret','open5_ret','open5_vol','open5_amt','open5_vol_share','tail30_ret','tail30_vol','tail30_amt','tail30_vol_share','n_bars','day_vol']]
frames=[]; log={'ok':[],'404':[],'err':[],'stopped':None}
ckpt=f'{OUT}/expanded_daily.parquet'
if os.path.exists(ckpt):
    prev=pd.read_parquet(ckpt); frames=[prev]; done=set(prev.code.unique()); print('resume done',len(done),flush=True)
else: done=set()
for k,code in enumerate(sample):
    if code in done: continue
    ex='SH' if code.startswith('6') else 'SZ'; p=f'{TMP}/{code}.parquet'
    try:
        urllib.request.urlretrieve(f"https://huggingface.co/datasets/vessel888/china-a-share-1min-ohlcv/resolve/main/data/stock_1m/{ex}/{code}.parquet",p)
    except urllib.error.HTTPError as e:
        if e.code in (403,429):
            log['stopped']=f'{code} HTTP {e.code}'; print('STOP',log['stopped'],flush=True); break
        log['404' if e.code==404 else 'err'].append(f'{code}:{e.code}'); continue
    except Exception as e:
        log['err'].append(f'{code}:{repr(e)[:80]}'); continue
    try:
        out=daily(code,pd.read_parquet(p))
        if out is not None and len(out): frames.append(out); log['ok'].append(code)
        else: log['err'].append(f'{code}:empty')
    except Exception as e: log['err'].append(f'{code}:{repr(e)[:80]}')
    finally:
        if os.path.exists(p): os.remove(p)
    if (k+1)%20==0:
        pd.concat(frames,ignore_index=True).to_parquet(ckpt,index=False)
        print(k+1,'ok',len(log['ok']),'404',len(log['404']),'err',len(log['err']),flush=True)
if frames: pd.concat(frames,ignore_index=True).to_parquet(ckpt,index=False)
json.dump(log,open(f'{OUT}/expand_log.json','w'),indent=1)
print('DONE ok',len(log['ok']),'404',len(log['404']),'err',log['err'][:10],'stopped',log['stopped'])

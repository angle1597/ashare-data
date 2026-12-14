#!/usr/bin/env python3
"""2668 data freshness / staleness inventory (local assets only, no crawling).
Reference date 2026-12-14 (today per task clock). For each known local source:
file existence, size, mtime, and max data date where cheaply readable
(npz days array; csv.gz date column via chunked scan of first col only for data-3y;
parquet skipped if pyarrow unavailable -> marked unverified).
HF source end 2026-08-07 is from TODO text, not re-verified here (marked).
No network, no secrets. Diagnostic, formal_pass=0.
"""
import os, json, gzip, csv
from datetime import date, datetime
import numpy as np
OUT=os.path.dirname(os.path.abspath(__file__)); REF=date(2026,12,14)
WS='/home/hatch/workspace'
def info(path):
 if not os.path.exists(path): return dict(path=path,exists=False)
 st=os.stat(path)
 return dict(path=path,exists=True,size=st.st_size,
             mtime=datetime.fromtimestamp(st.st_mtime).strftime('%Y-%m-%d %H:%M'))
def npz_days(path):
 try:
  d=np.load(path)
  if 'days' in d: 
   days=[str(x)[:10] for x in d['days']]
   return days[0],days[-1],len(days)
 except Exception as e: return None,None,str(e)
 return None,None,'no days key'
rows=[]
panels=[('cache_full5_v2 主面板OHLCV',f'{WS}/18w-work/data/cache_full5_v2.npz'),
 ('cache_full5_9y 九年面板',f'{WS}/18w-work/data/cache_full5_9y.npz'),
 ('bs_aligned_v2 isST/amt',f'{WS}/18w-work/bs_aligned_v2.npz'),
 ('turn_aligned_v2 换手',f'{WS}/18w-work/turn_aligned_v2.npz')]
for name,p in panels:
 r=info(p); r['name']=name
 if r['exists']:
  a,b,n=npz_days(p); r.update(data_first=a,data_last=b,n_days=n)
  if b: r['stale_days']=(REF-date.fromisoformat(b)).days
 rows.append(r)
# data-3y csv.gz max date (scan date col)
p=f'{WS}/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz'
r=info(p); r['name']='data-3y 主板日线csv.gz'
if r['exists']:
 mx=''; mn='9999'; cnt=0
 with gzip.open(p,'rt') as f:
  rd=csv.reader(f); hdr=next(rd); di=hdr.index('date')
  for row in rd:
   cnt+=1; d0=row[di][:10]
   if d0>mx: mx=d0
   if d0<mn: mn=d0
 r.update(data_first=mn,data_last=mx,rows=cnt,stale_days=(REF-date.fromisoformat(mx)).days)
rows.append(r)
p=f'{WS}/data-3y/gap_20261214.csv'; r=info(p); r['name']='gap_20261214 补数'
if r['exists']:
 ds=[row[0][:10] for row in list(csv.reader(open(p)))[1:] if row]
 r.update(data_first=min(ds),data_last=max(ds),rows=len(ds),stale_days=(REF-date.fromisoformat(max(ds))).days)
rows.append(r)
for name,p in [
 ('fin_bs 财务',f'{WS}/18w-work/data/fin_bs.csv.gz'),
 ('meta 证券元数据',f'{WS}/18w-work/data/meta.csv'),
 ('daily_bs parquet',f'{WS}/18w-work/data/daily_bs.parquet')]:
 r=info(p); r['name']=name; r['data_last']='未核实(未解析)'; rows.append(r)
# helper申万 latest local dirs
import glob
sw=sorted(glob.glob(f'{WS}/helper26*/sw_rows*.csv')+glob.glob(f'{WS}/helper26*/*sw*.csv'))
rows.append(dict(name='申万映射本地csv(helper26*)',exists=bool(sw),files=[os.path.basename(os.path.dirname(x))+'/'+os.path.basename(x) for x in sw][-8:],
                 data_last='静态映射无日期轴;覆盖见2647(2153只)与2660(本地1708只)不一致未核实'))
res=dict(meta=dict(task='2668 data freshness inventory',formal_pass=0,ref_date=str(REF),
 note='HF源止于2026-08-07为TODO原文转述,本项未联网复核=未核实;本地盘点无爬取'),
 sources=rows)
lines=[]
def emit(s=''): lines.append(s); print(s)
emit(f"2668 freshness ref={REF}")
for r in rows:
 emit(f"{r['name']}: exists={r.get('exists')} data={r.get('data_first','?')}..{r.get('data_last','?')} stale_days={r.get('stale_days','?')} size={r.get('size','?')} mtime={r.get('mtime','?')}")
emit("HF源止于2026-08-07(TODO转述,未核实) stale≈129d if true")
emit("formal_pass=0")
with open(f'{OUT}/results.json','w') as f: json.dump(res,f,indent=2,ensure_ascii=False)
with open(f'{OUT}/output.txt','w') as f: f.write('\n'.join(lines)+'\n')

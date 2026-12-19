# 7135: Tencent newfqkline small closed-loop acceptance probe (ITEM2 amount/turnover only)
# Mechanism/decision: if overlap rows match local data-3y amount/turnover/close within stated
# precision, this source qualifies as candidate for ITEM2 of the 2824 six-item gate;
# it cannot supply isST (ITEM1) or Cf (ITEM3), so HOLD stays regardless. No backfill.
import csv, gzip, json, statistics, urllib.request, urllib.error
from collections import defaultdict

LOCAL="/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
OVERLAP=("2026-12-01","2026-12-08")   # local amount/turnover present (anchor 12-08)
GAP=("2026-12-09","2026-12-18")       # local amount/turnover missing segment
# deterministic sample picked from local 2026-12-08 rows below, not hand-chosen winners
rows=[]
with gzip.open(LOCAL,'rt',encoding='utf-8') as f:
    for r in csv.DictReader(f):
        if "2026-12-01"<=r['date']<="2026-12-18":
            rows.append(r)
by=defaultdict(dict)
for r in rows: by[r['symbol']][r['date']]=r
anchor={s:d["2026-12-08"] for s,d in by.items() if "2026-12-08" in d}
def amt(s):
    try: return float(anchor[s]['amount'] or 0)
    except: return 0
sh=sorted([s for s in anchor if s.startswith('sh') and anchor[s]['isST']=='0'],key=amt)
sz=sorted([s for s in anchor if s.startswith('sz') and anchor[s]['isST']=='0'],key=amt)
st=sorted([s for s in anchor if anchor[s]['isST']=='1'],key=amt)
susp=[s for s in anchor if float(anchor[s]['volume'] or 0)==0]
sample=[]
for pool in (sh,sz):
    if pool: sample += [pool[len(pool)//10],pool[len(pool)//2],pool[-len(pool)//10-1]]
if st: sample += [st[len(st)//2], st[-1]]
sample=list(dict.fromkeys(sample))
print(f"funnel local_rows_1201_1218={len(rows)} anchor_1208={len(anchor)} sh_nonST={len(sh)} sz_nonST={len(sz)} ST={len(st)} vol0_anchor={len(susp)} sample={len(sample)} {sample}")

def fetch(sym):
    url=f"https://web.ifzq.gtimg.cn/appstock/app/newfqkline/get?param={sym},day,2026-12-01,2026-12-18,20,"
    req=urllib.request.Request(url,headers={"Referer":"https://gu.qq.com/","User-Agent":"Mozilla/5.0"})
    with urllib.request.urlopen(req,timeout=20) as resp:
        status=resp.status; payload=json.loads(resp.read().decode('utf-8'))
    return status,payload['data'][sym]['day']

cmp_rows=[]; gap_rows=[]; errors=[]
for sym in sample:
    try:
        status,day=fetch(sym)
    except urllib.error.HTTPError as e:
        errors.append((sym,e.code)); print(f"HTTP_ERROR {sym} {e.code} STOP"); break
    except Exception as e:
        errors.append((sym,type(e).__name__)); print(f"ERROR {sym} {type(e).__name__} {e}"); continue
    print(f"fetch {sym} status={status} rows={len(day)} range={day[0][0]}..{day[-1][0]}")
    for it in day:
        date,close,vol,turn,amount_wan=it[0],float(it[2]),float(it[5]),float(it[7]),float(it[8])
        loc=by.get(sym,{}).get(date)
        if loc is None: continue
        if OVERLAP[0]<=date<=OVERLAP[1] and loc['amount'] and loc['turnover']:
            la,lt,lc=float(loc['amount']),float(loc['turnover']),float(loc['close'])
            cmp_rows.append(dict(sym=sym,date=date,close_diff=abs(close-lc),
                amt_rel=abs(amount_wan*10000-la)/la if la else None,
                turn_diff=abs(turn-lt),isST=loc['isST']))
        if GAP[0]<=date<=GAP[1]:
            gap_rows.append(dict(sym=sym,date=date,amount_wan=amount_wan,turn=turn,
                local_amount=loc['amount'],local_turnover=loc['turnover'],local_isST=loc['isST']))
def stats(key,rows):
    v=[r[key] for r in rows if r[key] is not None]
    return f"n={len(v)} median={statistics.median(v):.6g} max={max(v):.6g}" if v else "n=0"
print("OVERLAP close_abs_diff",stats('close_diff',cmp_rows))
print("OVERLAP amount_rel_diff",stats('amt_rel',cmp_rows))
print("OVERLAP turnover_abs_diff_pp",stats('turn_diff',cmp_rows))
for r in cmp_rows:
    if r['amt_rel'] and r['amt_rel']>0.001 or r['turn_diff']>0.01 or r['close_diff']>0.005:
        print("MISMATCH",r)
print(f"GAP rows_returned={len(gap_rows)} amount>0={sum(1 for r in gap_rows if r['amount_wan']>0)} turn>0={sum(1 for r in gap_rows if r['turn']>0)} local_amount_nonempty={sum(1 for r in gap_rows if r['local_amount'])} local_isST_nonempty={sum(1 for r in gap_rows if r['local_isST'])}")
print("errors",errors)
# verdict thresholds preregistered here: close exact to cent, amount rel<=0.1% (100 yuan precision), turnover <=0.01pp (2dp)
ok = bool(cmp_rows) and all(r['close_diff']<=0.005 and (r['amt_rel'] or 0)<=0.001 and r['turn_diff']<=0.01 for r in cmp_rows)
print(f"VERDICT item2_candidate={'PASS_SMALL_SAMPLE' if ok else 'FAIL'} overlap_n={len(cmp_rows)} formal_pass=0 hold_unchanged=1")

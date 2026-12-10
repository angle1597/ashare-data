import json,os,sys
sys.argv=['x']
import screener
rows=screener.spot_all()
U=[{'symbol':r['symbol'],'code':r['code'],'name':r['name']} for r in rows if r['code'][:3] in('600','601','603','605','000','001','002','003') and 'ST' not in r['name']]
json.dump(U,open('cache/main_universe.json','w'),ensure_ascii=False)
print('universe',len(U))
sys.argv=['x','cache/main_universe.json']
# refetch short files
for u in U:
    fn=f"cache/q_{u['symbol']}.json"
    if os.path.exists(fn):
        try:
            if len(json.load(open(fn)))<300: os.remove(fn)
        except Exception: os.remove(fn)
import fetch_qfq

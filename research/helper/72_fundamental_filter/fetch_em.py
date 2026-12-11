#!/usr/bin/env python3
"""Fetch Eastmoney datacenter F10 balance/cashflow by report quarter.
Fields: NOTICE_DATE (PIT publish date), GOODWILL, TOTAL_ASSETS,
TOTAL_LIABILITIES, TOTAL_EQUITY / NETCASH_OPERATE. Main-board codes only
kept on save. Throttled, cached per quarter; stop on 403/429."""
import urllib.request, urllib.parse, json, time, os, gzip, csv, sys
from concurrent.futures import ThreadPoolExecutor
OUT=os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-72/em_cache"); os.makedirs(OUT,exist_ok=True)
MAIN=("600","601","603","605","000","001","002","003")
QUARTERS=[f"{y}-{m}" for y in range(2019,2027) for m in ("03-31","06-30","09-30","12-31")
          if "2019-12-31"<=f"{y}-{m}"<="2026-09-30"]
TABLES={"bal":("RPT_F10_FINANCE_GBALANCE","SECURITY_CODE,REPORT_DATE,NOTICE_DATE,GOODWILL,TOTAL_ASSETS,TOTAL_LIABILITIES,TOTAL_EQUITY"),
        "cf":("RPT_F10_FINANCE_GCASHFLOW","SECURITY_CODE,REPORT_DATE,NOTICE_DATE,NETCASH_OPERATE")}
def fetch_page(args):
    tag,rep,cols,q,pg=args
    params={"reportName":rep,"columns":cols,"filter":f"(REPORT_DATE='{q}')","pageNumber":str(pg),
            "pageSize":"500","sortColumns":"SECURITY_CODE","sortTypes":"1","source":"WEB","client":"WEB"}
    url="https://datacenter-web.eastmoney.com/api/data/v1/get?"+urllib.parse.urlencode(params)
    req=urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0","Referer":"https://data.eastmoney.com/"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req,timeout=30) as r:
                if r.status in (403,429): raise SystemExit(f"STOP http {r.status}")
                d=json.load(r); break
        except urllib.error.HTTPError as e:
            if e.code in (403,429): raise SystemExit(f"STOP http {e.code}")
            if attempt==3: raise
            time.sleep(2+attempt*2)
        except Exception:
            if attempt==3: raise
            time.sleep(2+attempt*2)
    data=(d.get("result") or {}).get("data") or []
    return [x for x in data if x["REPORT_DATE"][:10]==q]
def fetch_quarter(tag,q):
    rep,cols=TABLES[tag]; path=f"{OUT}/{tag}_{q}.json.gz"
    if os.path.exists(path): return tag,q,-1
    rows=[]; pg=1
    while True:
        batch=fetch_page((tag,rep,cols,q,pg)); time.sleep(0.25)
        rows+=batch
        if len(batch)<500: break
        pg+=1
        if pg>20: break
    rows=[x for x in rows if x["SECURITY_CODE"][:3] in MAIN]
    with gzip.open(path,"wt") as f: json.dump(rows,f)
    return tag,q,len(rows)
if __name__=="__main__":
    jobs=[(tag,q) for tag in TABLES for q in QUARTERS]
    done=0
    with ThreadPoolExecutor(max_workers=3) as ex:
        for tag,q,n in ex.map(lambda a: fetch_quarter(*a),jobs):
            done+=1; print(done,"/",len(jobs),tag,q,n,flush=True)

#!/usr/bin/env python3
"""Probe v2: parse top-level rows/total; oldest-page depth; SSE feeds with lastid/show.
Throttle >=1s, stop host on 403/429."""
import re, time
from datetime import datetime, timezone
import requests
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36"}
last=[0.0]; STOP=set(); S=requests.Session(); S.headers.update(UA)
def call(host, method, url, **kw):
    if host in STOP: print("SKIP stopped",host); return None
    d=time.time()-last[0]
    if d<1: time.sleep(1-d)
    last[0]=time.time(); kw.setdefault("timeout",25); t0=time.time()
    try: r=S.request(method,url,**kw)
    except Exception as e: print(host,method,url.split('?')[0],"ERR",type(e).__name__,str(e)[:140]); return None
    print(f"{host} {method} {url.split('?')[0]} -> {r.status_code} bytes={len(r.content)} ({time.time()-t0:.1f}s)")
    if r.status_code in (403,429): STOP.add(host); print("STOP",host,r.status_code)
    return r
def ts(x):
    try: return datetime.fromtimestamp(int(x)/1000,tz=timezone.utc).strftime("%Y-%m-%d")
    except Exception: return str(x)[:19]
def szse(code,org,page=1,size=10,start="",end="",kw=""):
    p={"_t":1,"stockcode":code,"orgId":org,"pageSize":size,"pageNum":page,"keyWord":kw,"startDay":start,"endDay":end}
    r=call("szse","POST","https://irm.cninfo.com.cn/newircs/company/question",params=p)
    if r is None or r.status_code!=200: return None
    d=r.json(); rows=d.get("rows") or []
    print(f"  code={code} page={page}/{d.get('totalPage')} size={size} start={start!r} end={end!r} kw={kw!r} total={d.get('total')} count={d.get('count')} rows={len(rows)}")
    if rows:
        print("  rowkeys=",list(rows[0].keys()))
        for f in rows[0]:
            if any(k in f.lower() for k in ("date","time")):
                v=[x.get(f) for x in rows if x.get(f) is not None]
                if v: print(f"  {f}: {ts(v[0])} .. {ts(v[-1])}")
        for f in ("stockCode","companyShortName","shortName"):
            if rows[0].get(f): print(f"  {f}={rows[0].get(f)}")
    return d
def main():
    print("probe2_start",datetime.now().isoformat())
    for code in ("000001","000725","002594"):
        r=call("szse","POST","https://irm.cninfo.com.cn/newircs/index/queryKeyboardInfo",data={"keyWord":code})
        if r is None or r.status_code!=200: continue
        rows=r.json().get("data") or []
        if not rows: print(code,"no org"); continue
        org=rows[0]["secid"]; print(code,"org",org)
        d=szse(code,org,1,10)
        szse(code,org,1,500)
        if d and d.get("totalPage"): szse(code,org,int(d["totalPage"]),10)  # oldest page
        szse(code,org,1,10,start="2021-01-01",end="2021-12-31")
        szse(code,org,1,10,start="2026-01-01",end="2026-12-11")
        szse(code,org,1,10,kw="AI")
        szse(code,org,1,10,kw="重组")
    # SSE: homepage first for cookies, then feeds as page JS does
    r=call("sse","GET","https://sns.sseinfo.com/")
    if r is not None:
        print("sse home",r.status_code,"dates",sorted(set(re.findall(r'20\d\d-\d\d-\d\d',r.text)))[:5])
    for typ,page in ((11,1),(11,100),(11,1000),(10,1)):
        r=call("sse","GET","https://sns.sseinfo.com/ajax/feeds.do",
               params={"type":typ,"show":1,"pageSize":10,"lastid":-1,"page":page},
               headers={**UA,"Referer":"https://sns.sseinfo.com/","X-Requested-With":"XMLHttpRequest"})
        if r is None: continue
        dates=sorted(set(re.findall(r'20\d\d[-/]\d\d[-/]\d\d',r.text)))
        print(f"  sse type={typ} page={page} status={r.status_code} dates={dates[:2]}..{dates[-2:] if dates else []} head={r.text[:120]!r}")
    print("probe2_end",datetime.now().isoformat(),"stopped",sorted(STOP))
if __name__=="__main__": main()

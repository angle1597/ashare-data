#!/usr/bin/env python3
"""Probe v3: more SZSE codes retention window + market-wide endpoint guess (1 try).
Throttle >=1s, stop on 403/429."""
import time
from datetime import datetime, timezone
import requests
UA={"User-Agent":"Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36"}
S=requests.Session(); S.headers.update(UA); last=[0.0]
def call(method,url,**kw):
    d=time.time()-last[0]
    if d<1: time.sleep(1-d)
    last[0]=time.time(); kw.setdefault("timeout",25); t0=time.time()
    try: r=S.request(method,url,**kw)
    except Exception as e: print(method,url,"ERR",type(e).__name__,str(e)[:140]); return None
    print(f"{method} {url.split('?')[0]} -> {r.status_code} bytes={len(r.content)} ({time.time()-t0:.1f}s)")
    return r
def ts(x):
    try: return datetime.fromtimestamp(int(x)/1000,tz=timezone.utc).strftime("%Y-%m-%d")
    except Exception: return str(x)[:19]
print("probe3_start",datetime.now().isoformat())
for code in ("000002","002475","001979"):
    r=call("POST","https://irm.cninfo.com.cn/newircs/index/queryKeyboardInfo",data={"keyWord":code})
    if r is None or r.status_code!=200: continue
    rows=r.json().get("data") or []
    if not rows: print(code,"no org"); continue
    org=rows[0]["secid"]
    r=call("POST","https://irm.cninfo.com.cn/newircs/company/question",
           params={"_t":1,"stockcode":code,"orgId":org,"pageSize":500,"pageNum":1,"keyWord":"","startDay":"","endDay":""})
    if r is None or r.status_code!=200: continue
    d=r.json(); q=d.get("rows") or []
    dates=[ts(x["pubDate"]) for x in q if x.get("pubDate")]
    ans=sum(1 for x in q if x.get("attachedContent"))
    print(f"  {code} total={d.get('total')} rows={len(q)} pubDate {min(dates) if dates else None}..{max(dates) if dates else None} answered_rows={ans}")
# market-wide latest-question endpoint (publicly documented name, single try, no brute force)
r=call("POST","https://irm.cninfo.com.cn/newircs/index/queryQuestionforSzse",
       data={"pageNo":1,"pageSize":10,"searchTypes":"11,12,13,14,15","marketType":"1"})
if r is not None:
    print("  body[:300]=",r.text[:300].replace("\n"," "))
print("probe3_end",datetime.now().isoformat())

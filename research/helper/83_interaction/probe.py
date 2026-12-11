#!/usr/bin/env python3
"""HELPER_TODO #83 probe: SZSE irm.cninfo + SSE sns.sseinfo public history depth.
Throttle >=1s between requests. Stop that host on 403/429. No bypass, no login.
Prints only status/counts/date ranges (no question text dump beyond 0 chars)."""
import json, re, time, sys
from datetime import datetime, timezone
import requests

UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36"}
last = [0.0]
STOP = set()

def call(host, method, url, **kw):
    if host in STOP:
        print(f"SKIP {host} stopped"); return None
    dt = time.time() - last[0]
    if dt < 1.0: time.sleep(1.0 - dt)
    last[0] = time.time()
    kw.setdefault("headers", UA); kw.setdefault("timeout", 20)
    t0 = time.time()
    try:
        r = requests.request(method, url, **kw)
    except Exception as e:
        print(f"{host} {method} {url.split('?')[0]} ERR {type(e).__name__}: {str(e)[:160]} ({time.time()-t0:.1f}s)")
        return None
    print(f"{host} {method} {url.split('?')[0]} -> {r.status_code} bytes={len(r.content)} ({time.time()-t0:.1f}s)")
    if r.status_code in (403, 429):
        STOP.add(host); print(f"STOP {host} on {r.status_code}, no retry/bypass")
    return r

def ts_ms(x):
    try:
        return datetime.fromtimestamp(int(x)/1000, tz=timezone.utc).strftime("%Y-%m-%d")
    except Exception:
        return str(x)[:20]

def szse_company(code):
    r = call("szse", "POST", "https://irm.cninfo.com.cn/newircs/index/queryKeyboardInfo",
             data={"keyWord": code})
    if r is None or r.status_code != 200: return None
    try: d = r.json()
    except Exception: print("szse keyboard non-json", r.text[:200]); return None
    rows = d.get("data") or []
    print(f"szse keyboard {code}: n={len(rows)} keys={list(rows[0].keys()) if rows else []} "
          f"secid={rows[0].get('secid') if rows else None} code_field={rows[0].get('stockcode') or rows[0].get('code') if rows else None}")
    return rows[0].get("secid") if rows else None

def szse_q(code, org, page=1, size=10, start="", end="", kw=""):
    params = {"_t": 1, "stockcode": code, "orgId": org, "pageSize": size,
              "pageNum": page, "keyWord": kw, "startDay": start, "endDay": end}
    r = call("szse", "POST", "https://irm.cninfo.com.cn/newircs/company/question", params=params)
    if r is None: return None
    if r.status_code != 200:
        print("  body[:200]=", r.text[:200].replace("\n", " ")); return None
    try: d = r.json()
    except Exception: print("  non-json", r.text[:200]); return None
    # find rows/total generically
    data = d.get("data")
    rows, total = [], None
    if isinstance(data, dict):
        total = data.get("total") or data.get("totalRecordNum") or data.get("count")
        for k, v in data.items():
            if isinstance(v, list): rows = v; print(f"  data.{k} list n={len(v)}")
        print(f"  data keys={list(data.keys())} total={total}")
    elif isinstance(data, list):
        rows = data; print(f"  data list n={len(rows)} topkeys={list(d.keys())}")
    else:
        print(f"  topkeys={list(d.keys())} data_type={type(data)} msg={str(d.get('msg') or d.get('message'))[:120]}")
    if rows:
        print(f"  row keys={list(rows[0].keys())}")
        for f in ("pubDate", "questionDate", "askDate", "createTime", "updateTime", "replyDate"):
            vals = [x.get(f) for x in rows if x.get(f) is not None]
            if vals: print(f"  {f}: first={ts_ms(vals[0])} last={ts_ms(vals[-1])} n={len(vals)}")
    print(f"  => code={code} page={page} size={size} start={start!r} end={end!r} kw={kw!r} rows={len(rows)} total={total}")
    return rows, total

def main():
    print("probe_start", datetime.now().isoformat())
    for code in ("000001", "000725"):
        org = szse_company(code)
        if not org: continue
        szse_q(code, org, page=1, size=10)
        szse_q(code, org, page=1, size=100)
        szse_q(code, org, page=1, size=10, start="2021-01-01", end="2021-12-31")
        szse_q(code, org, page=1, size=10, start="20210101", end="20211231")
        szse_q(code, org, page=1, size=10, kw="AI")
        if code == "000001":
            szse_q(code, org, page=200, size=10)
    # SSE e互动 public feed (type 11=answered, 10=questions per public docs; verify dates)
    for typ, page in ((11, 1), (11, 50), (11, 500), (10, 1)):
        r = call("sse", "GET", "https://sns.sseinfo.com/ajax/feeds.do",
                 params={"type": typ, "page": page, "pageSize": 10})
        if r is None: continue
        if r.status_code != 200:
            print("  body[:200]=", r.text[:200].replace("\n", " ")); continue
        dates = sorted(set(re.findall(r"20\d\d[-/]\d\d[-/]\d\d", r.text)))
        print(f"  sse type={typ} page={page} dates_in_page={dates[:3]}..{dates[-3:] if dates else []} n_dates={len(dates)}")
    print("probe_end", datetime.now().isoformat(), "stopped_hosts=", sorted(STOP))

if __name__ == "__main__":
    main()

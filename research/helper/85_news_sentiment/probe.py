#!/usr/bin/env python3
"""HELPER_TODO #85 news-sentiment data probe (no backtest).

Question: can public per-stock news-title sources give a 2021-2026
main-board title panel (code, timestamp, title) for simple pos/neg
counting vs 5-day returns?
Sources probed (public, >=1s throttle, stop on 403/429, no bypass):
 1) Eastmoney search-api-web cmsArticleWebOld (akshare stock_news_em
    underlying endpoint), keyword=code, sort=time, pageSize=100,
    all pages until hitsTotal exhausted.
 2) Sina per-stock news list vCB_AllNewsStock.php?symbol=&Page=,
    40 titles/page, probe page depth until empty.
Sample: 600519 (hot), 000001 (hot bank), 001234 (cold, listed
2021-12), 002999 (cold). Prints status/dates only; no sentiment
scoring, no returns, nothing fabricated.
"""
import json, re, sys, time
import requests

UA = {"User-Agent": "Mozilla/5.0"}
def get(url, **kw):
    r = requests.get(url, timeout=20, **kw)
    if r.status_code in (403, 429):
        print(f"STOP status={r.status_code} url={url}")
        sys.exit(2)
    time.sleep(1.0)
    return r

print("== Eastmoney search-api-web cmsArticleWebOld ==")
for code in ["600519", "000001", "001234", "002999"]:
    dates, hits, page = [], None, 1
    while page <= 20:
        param = {"uid": "", "keyword": code, "type": ["cmsArticleWebOld"],
                 "client": "web", "clientType": "web", "clientVersion": "curr",
                 "param": {"cmsArticleWebOld": {"searchScope": "default",
                          "sort": "time", "pageIndex": page, "pageSize": 100,
                          "preTag": "<em>", "postTag": "</em>"}}}
        r = get("https://search-api-web.eastmoney.com/search/jsonp",
                params={"cb": "jQuery3510", "param": json.dumps(param)},
                headers={**UA, "Referer": "https://so.eastmoney.com/"})
        j = json.loads(r.text[r.text.index("(") + 1:r.text.rindex(")")])
        arts = (j.get("result") or {}).get("cmsArticleWebOld") or []
        hits = j.get("hitsTotal")
        dates += [a.get("date", "") for a in arts]
        print(f"EM {code} page={page} status={r.status_code} hitsTotal={hits} n={len(arts)}")
        if not arts or len(dates) >= (hits or 0):
            break
        page += 1
    dates = sorted(d for d in dates if d)
    print(f"EM {code} TOTAL fetched={len(dates)} hitsTotal={hits} "
          f"min={dates[0] if dates else None} max={dates[-1] if dates else None}")

print("== Sina vCB_AllNewsStock per-stock list ==")
for sym, pages in [("sh600519", [1, 10, 20, 26, 27, 28]),
                   ("sz000001", [1, 27, 28]),
                   ("sz001234", [1, 10, 20, 24, 25])]:
    for page in pages:
        t0 = time.time()
        r = get("https://vip.stock.finance.sina.com.cn/corp/view/vCB_AllNewsStock.php",
                params={"symbol": sym, "Page": page},
                headers={**UA, "Referer": "https://finance.sina.com.cn/"})
        r.encoding = "gbk"
        items = re.findall(r"(\d{4}-\d{2}-\d{2})&nbsp;(\d{2}:\d{2})&nbsp;&nbsp;<a[^>]*>([^<]+)</a>", r.text)
        print(f"SINA {sym} page={page} status={r.status_code} n={len(items)} "
              f"sec={time.time()-t0:.2f} first={items[0][0] if items else None} "
              f"last={items[-1][0] if items else None} "
              f"sample_title={items[0][2][:40] if items else None}")
print("PROBE DONE: no 403/429 encountered")

"""东方财富数据中心 datacenter-web 通用分页读取。"""
import requests, time
import pandas as pd
from common import retry

H = {"User-Agent": "Mozilla/5.0", "Referer": "https://data.eastmoney.com/"}
URL = "https://datacenter-web.eastmoney.com/api/data/v1/get"


def dc_all(report, flt="", sort="", sort_type="-1", ps=500, max_pages=100000, sleep=0.15):
    rows, page = [], 1
    while page <= max_pages:
        def get():
            j = requests.get(URL, headers=H, timeout=30, params=dict(
                reportName=report, columns="ALL", filter=flt, pageNumber=page, pageSize=ps,
                sortColumns=sort, sortTypes=sort_type, source="WEB", client="WEB")).json()
            if not j.get("success") and "没有数据" not in (j.get("message") or "") and j.get("code") != 9201:
                raise RuntimeError(f"{report} {flt} p{page}: {j.get('message')}")
            return j
        j = retry(get, n=5, wait=3)
        res = j.get("result") or {}
        data = res.get("data") or []
        rows += data
        if not data or page >= (res.get("pages") or 0): break
        page += 1; time.sleep(sleep)
    return pd.DataFrame(rows)


def push2(url, params, n=5):
    def get():
        r = requests.get(url, params=params, headers={"User-Agent": "Mozilla/5.0", "Referer": "https://quote.eastmoney.com/"}, timeout=20)
        return r.json()
    return retry(get, n=n, wait=3)

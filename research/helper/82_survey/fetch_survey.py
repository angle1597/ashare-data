#!/usr/bin/env python3
"""Fetch EM RPT_ORG_SURVEY NUM=1 survey events (one row per event;
SUM = participating institutions), NOTICE_DATE 2020-07-01..2026-12-31,
restricted server-side to RECEIVE_WAY_EXPLAIN like %特定对象调研% and
SECURITY_CODE like 6% / 0% (main board + STAR/ChiNext, filtered locally).
pageSize=90 (100+ returns 服务器繁忙 on this report; 500 works only on
RPT_ORG_SURVEYNEW which holds ~1y rolling). Sleep 0.8s; stop on 403/429;
retry soft-busy <=4 with backoff. Checkpoint: appends per month-prefix
to survey_events.csv and records done chunks in fetch_done.txt (resume-safe).
"""
import csv
import os
import sys
import time

import requests

OUT = os.path.dirname(os.path.abspath(__file__))
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
           "Referer": "https://data.eastmoney.com/"}
URL = "https://datacenter-web.eastmoney.com/api/data/v1/get"
COLS = ("SECURITY_CODE,SECURITY_NAME_ABBR,NOTICE_DATE,RECEIVE_START_DATE,"
        "RECEIVE_END_DATE,RECEIVE_WAY_EXPLAIN,RECEIVE_OBJECT,SUM")
CSV_PATH = os.path.join(OUT, "survey_events.csv")
DONE_PATH = os.path.join(OUT, "fetch_done.txt")
LOG_PATH = os.path.join(OUT, "fetch_log.txt")


def months():
    y, m = 2020, 7
    while (y, m) <= (2026, 12):
        yield y, m
        m += 1
        if m > 12:
            y, m = y + 1, 1


def main():
    done = set()
    if os.path.exists(DONE_PATH):
        done = set(open(DONE_PATH).read().split())
    new_file = not os.path.exists(CSV_PATH)
    fh = open(CSV_PATH, "a", newline="")
    writer = csv.DictWriter(fh, fieldnames=COLS.split(","))
    if new_file:
        writer.writeheader()
        fh.flush()
    sess = requests.Session()
    total_rows = 0
    for y, m in months():
        y2, m2 = (y + 1, 1) if m == 12 else (y, m + 1)
        for prefix in ("6", "0"):
            chunk = f"{y}-{m:02d}-{prefix}"
            if chunk in done:
                continue
            filt = (f"(NOTICE_DATE>='{y}-{m:02d}-01')"
                    f"(NOTICE_DATE<'{y2}-{m2:02d}-01')(NUM=1)"
                    f'(RECEIVE_WAY_EXPLAIN like "%特定对象调研%")'
                    f'(SECURITY_CODE like "{prefix}%")')
            page, got, total = 1, 0, None
            buf = []
            while True:
                params = {"reportName": "RPT_ORG_SURVEY", "columns": COLS,
                          "source": "WEB", "client": "WEB", "pageNumber": page,
                          "pageSize": 90, "sortColumns": "NOTICE_DATE",
                          "sortTypes": "1", "filter": filt}
                payload = None
                for attempt in range(5):
                    resp = sess.get(URL, params=params, headers=HEADERS, timeout=30)
                    if resp.status_code in (403, 429):
                        print(f"STOP {resp.status_code} at {chunk} p{page}", flush=True)
                        sys.exit(2)
                    payload = resp.json()
                    if payload.get("success"):
                        break
                    print(f"soft-fail {chunk} p{page} attempt{attempt}: "
                          f"{payload.get('message')}", flush=True)
                    time.sleep(8 * (attempt + 1))
                else:
                    print(f"GIVEUP {chunk} p{page}", flush=True)
                    sys.exit(3)
                result = payload["result"]
                total = result["count"]
                data = result["data"] or []
                buf.extend(data)
                got += len(data)
                time.sleep(0.8)
                if got >= total or not data:
                    break
                page += 1
            for r in buf:
                writer.writerow({k: r.get(k) for k in COLS.split(",")})
            fh.flush()
            total_rows += got
            with open(DONE_PATH, "a") as df:
                df.write(chunk + "\n")
            line = f"{chunk} api_count={total} got={got} pages={page}"
            print(line, flush=True)
            with open(LOG_PATH, "a") as lf:
                lf.write(line + "\n")
    fh.close()
    print("TOTAL this run", total_rows)


if __name__ == "__main__":
    main()

"""Backfill EM announcements 2021-01-01..2026-11-30, main-board only, raw monthly shards.
Resume-safe: checkpoint.json lists completed days. 403/429 -> stop immediately, record, exit 2.
Usage: START=2021-01-01 END=2026-11-30 python3 backfill.py
"""
import os, sys, json, time, datetime as dt, requests
import pandas as pd

MAIN = ("600", "601", "603", "605", "000", "001", "002", "003")
H = {"User-Agent": "Mozilla/5.0", "Referer": "https://data.eastmoney.com/"}
OUT = os.environ.get("OUT", "data_raw")
CK = os.path.join(OUT, "checkpoint.json")
LOG = os.path.join(OUT, "crawl.log")

def log(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    with open(LOG, "a") as f: f.write(s + "\n")

def is_main(code):
    return str(code).zfill(6)[:3] in MAIN

def em_day(day):
    rows, page = [], 1
    while True:
        for attempt in range(4):
            try:
                r = requests.get("https://np-anotice-stock.eastmoney.com/api/security/ann", headers=H, timeout=25,
                    params=dict(sr=-1, page_size=100, page_index=page, ann_type="SHA,SZA", client_source="web",
                                f_node=0, s_node=0, begin_time=str(day), end_time=str(day)))
            except Exception:
                if attempt == 3: raise
                time.sleep(2 * (attempt + 1)); continue
            if r.status_code in (403, 429):
                raise RuntimeError(f"BLOCKED http={r.status_code} day={day} page={page}")
            try:
                d = r.json()["data"]; break
            except Exception as e:
                if attempt == 3: raise
                time.sleep(2 * (attempt + 1))
        lst = d.get("list") or []
        for a in lst:
            cols = a.get("columns") or []
            for c in a.get("codes") or []:
                code = c.get("stock_code", "")
                if not is_main(code) or len(code) != 6: continue
                rows.append(dict(art_code=a["art_code"], code=code, name=c.get("short_name"),
                    title=a.get("title"),
                    type_name="|".join(x.get("column_name", "") for x in cols),
                    type_code="|".join(x.get("column_code", "") for x in cols),
                    notice_date=(a.get("notice_date") or "")[:10],
                    display_time=a.get("display_time"), ei_time=a.get("eiTime"), source="em"))
        total = d.get("total_hits") or 0
        if not lst or page * 100 >= total: break
        page += 1; time.sleep(0.05)
    return rows

def main():
    s = dt.date.fromisoformat(os.environ["START"]); e = dt.date.fromisoformat(os.environ["END"])
    ck = json.load(open(CK)) if os.path.exists(CK) else {"done": [], "blocked": None}
    done = set(ck["done"])
    day = s
    while day <= e:
        ds = str(day)
        if ds not in done:
            try:
                rows = em_day(day)
            except RuntimeError as ex:
                ck["blocked"] = str(ex); json.dump(ck, open(CK, "w"))
                log("STOP BLOCKED:", ex); return 2
            except Exception as ex:
                log("DAY FAIL", ds, type(ex).__name__, ex, "-> will retry next run"); time.sleep(5)
                day += dt.timedelta(days=1); continue
            if rows:
                df = pd.DataFrame(rows)
                ym = ds[:7].replace("-", "")
                p = os.path.join(OUT, f"ann_raw_{ym}.parquet")
                if os.path.exists(p):
                    old = pd.read_parquet(p)
                    df = pd.concat([old, df], ignore_index=True)
                df = df.drop_duplicates(["art_code", "code"], keep="first").reset_index(drop=True)
                df.to_parquet(p, index=False, compression="zstd")
            done.add(ds); ck["done"] = sorted(done)
            json.dump(ck, open(CK, "w"))
            log(ds, len(rows), "cum_days", len(done))
            time.sleep(0.05)
        day += dt.timedelta(days=1)
    log("DONE all days", s, "->", e)
    return 0

if __name__ == "__main__":
    sys.exit(main())

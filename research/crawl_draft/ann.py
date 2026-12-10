"""每日公告（东方财富公告大全 + 巨潮 cninfo 两个源都抓）：沪深主板全部公告的标题、类型、时间。
按公告日期(notice_date)所在月累积到 Release `ann` 的 ann_YYYYMM.parquet。
日常：DATE(默认今天) 前 4 天 ~ 后 1 天（盘后公告的 notice_date 记为次日）。回填：START/END 环境变量。"""
import os, datetime as dt, requests, time
import pandas as pd
from common import *

TAG = "ann"
H = {"User-Agent": "Mozilla/5.0", "Referer": "https://data.eastmoney.com/"}


def em_day(day):
    rows, page = [], 1
    while True:
        def get():
            r = requests.get("https://np-anotice-stock.eastmoney.com/api/security/ann", headers=H, timeout=20,
                             params=dict(sr=-1, page_size=100, page_index=page, ann_type="SHA,SZA", client_source="web",
                                         f_node=0, s_node=0, begin_time=str(day), end_time=str(day)))
            return r.json()["data"]
        d = retry(get)
        lst = d.get("list") or []
        for a in lst:
            cols = a.get("columns") or []
            for c in a.get("codes") or []:
                code = c.get("stock_code", "")
                if not is_main(code) or len(code) != 6: continue
                rows.append(dict(art_code=a["art_code"], code=code, name=c.get("short_name"), title=a.get("title"),
                                 type_name="|".join(x.get("column_name", "") for x in cols),
                                 type_code="|".join(x.get("column_code", "") for x in cols),
                                 notice_date=(a.get("notice_date") or "")[:10], display_time=a.get("display_time"),
                                 ei_time=a.get("eiTime"), source="em"))
        total = d.get("total_hits") or 0
        if not lst or page * 100 >= total: break
        page += 1; time.sleep(0.2)
    return rows


def cninfo_day(day):
    rows, page = [], 1
    while True:
        def get():
            r = requests.post("http://www.cninfo.com.cn/new/hisAnnouncement/query", headers={"User-Agent": "Mozilla/5.0"},
                              timeout=20, data=dict(pageNum=page, pageSize=30, column="szse", tabName="fulltext",
                                                    plate="szmb;shmb", seDate=f"{day}~{day}", isHLtitle="true"))
            return r.json()
        j = retry(get)
        lst = j.get("announcements") or []
        for a in lst:
            if not is_main(a.get("secCode", "")): continue
            rows.append(dict(art_code=str(a["announcementId"]), code=a["secCode"], name=a.get("secName"),
                             title=a.get("announcementTitle"), type_name="", type_code=a.get("announcementType") or "",
                             notice_date=str(day),
                             display_time=dt.datetime.fromtimestamp(a["announcementTime"] / 1000, CN).strftime("%Y-%m-%d %H:%M:%S"),
                             ei_time=None, source="cninfo"))
        if not j.get("hasMore"): break
        page += 1; time.sleep(0.3)
    return rows


def fetch(day):
    """两个源都抓（同一公告各存一行，source 区分；去重可按 code+title+日期）。任一失败不影响另一个。"""
    out = []
    for fn in (em_day, cninfo_day):
        try: out += fn(day)
        except Exception as e: print(fn.__name__, "fail:", e, flush=True)
    return out


if __name__ == "__main__":
    if os.environ.get("START"):
        s = dt.date.fromisoformat(os.environ["START"]); e = dt.date.fromisoformat(os.environ.get("END") or str(today_cn()))
    else:
        d = target_date(); exit_if_not_trading(d)
        s, e = d - dt.timedelta(days=4), d + dt.timedelta(days=1)
    rows, day = [], s
    while day <= e:
        r = fetch(day); rows += r; print(day, len(r), flush=True); day += dt.timedelta(days=1)
    df = pd.DataFrame(rows)
    if df.empty: raise SystemExit("no rows")
    out = []
    for ym, g in df.groupby(df.notice_date.str[:7].str.replace("-", "")):
        out.append(upsert(TAG, f"ann_{ym}.parquet", g, ["art_code", "code"]))
    publish(TAG, out, "沪深主板公告标题/类型/时间，按月")

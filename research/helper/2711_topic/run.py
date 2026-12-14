#!/usr/bin/env python3
"""2711 sz002731长停牌复牌isST 1->0路径核实（诊断非回测，只观察不改面板）。

问题（承2706）：2706唯一股日误差sz002731：末行2026-08-31 isST=1，
2026-10-23复牌首行即0，公告窗2026-09-25~10-30「风险警示」宽窄词
枚举无其条目。假设待验：H1摘帽（撤销风险警示公告漏检）；
H2非摘帽状态变更（终止上市/退市整理期，简称冠「退」而面板isST记0，
标题不含撤销X风险警示故2706枚举结构性漏检）。
方法：(1)本地data-3y面板抽sz002731全史isST变更与>10日间隔、末行；
(2)巨潮hisAnnouncement按关键词分页枚举2026-08-25~2026-11-15，
过滤secCode=002731：终止上市/退市整理/停牌/撤销退市风险警示/
撤销其他风险警示/风险警示（宽词复核2706窗外延段）；
(3)关键公告PDF抽文本行（终止上市决定/退市整理期首日/停牌相关）。
串行>=1.0s，403/429/412立即停不重试。trials=1，零调参。
写output.txt（stdout同内容由调用方tee）。不改面板/HELPER_TODO。
"""
import csv, gzip, json, os, re, subprocess, tempfile, time
import urllib.request, urllib.error, urllib.parse
from datetime import date

PANEL = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
SYM, CODE = "sz002731", "002731"
ANN_WIN = "2026-08-25~2026-11-15"
KEYWORDS = ["终止上市", "退市整理", "停牌", "撤销退市风险警示",
            "撤销其他风险警示", "风险警示"]
res = {"formal_pass": 0, "trials": 1, "network_calls": 0, "stopped": []}
_last = [0.0]

def fetch(req, timeout=25):
    wait = 1.0 - (time.time() - _last[0])
    if wait > 0:
        time.sleep(wait)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            _last[0] = time.time(); res["network_calls"] += 1
            return resp.status, resp.read()
    except urllib.error.HTTPError as e:
        _last[0] = time.time(); res["network_calls"] += 1
        if e.code in (403, 429, 412):
            res["stopped"].append([req.full_url[:80], e.code])
            raise RuntimeError(f"STOP http={e.code} {req.full_url[:80]}")
        return e.code, b""

# ---------- 1. 面板 ----------
print("== 面板 sz002731 全史 ==")
rows = []
with gzip.open(PANEL, "rt") as f:
    for row in csv.DictReader(f):
        if row["symbol"] == SYM:
            rows.append(row)
print(f"panel_rows={len(rows)} first={rows[0]['date']} last={rows[-1]['date']} "
      f"last_isST={rows[-1]['isST']} last_close={rows[-1]['close']}")
prev = None
for r in rows:
    if prev is None or prev[1] != r["isST"]:
        print(f"isST_transition prev={prev} -> {r['date']} isST={r['isST']} close={r['close']}")
    prev = (r["date"], r["isST"])
for a, b in zip(rows, rows[1:]):
    gap = (date.fromisoformat(b["date"]) - date.fromisoformat(a["date"])).days
    if a["date"] >= "2026-01-01" and gap > 10:
        print(f"gap>{10}d {a['date']}(isST={a['isST']},close={a['close']}) -> "
              f"{b['date']}(isST={b['isST']},close={b['close']}) gap_days={gap}")
oct_rows = [r for r in rows if "2026-10-01" <= r["date"] <= "2026-11-15"]
print(f"rows_2026-10-01~11-15={len(oct_rows)} "
      f"dates={[r['date'] for r in oct_rows]} isST_set={sorted({r['isST'] for r in oct_rows})}")
res["panel"] = {"rows": len(rows), "last": rows[-1]["date"]}

# ---------- 2. 巨潮枚举 ----------
print(f"\n== 巨潮hisAnnouncement枚举 窗={ANN_WIN} 过滤secCode={CODE} ==")
def cninfo_all(kw):
    items, total, page = [], None, 1
    while True:
        data = urllib.parse.urlencode(
            {"pageNum": page, "pageSize": 30, "column": "szse", "tabName": "fulltext",
             "plate": "", "stock": "", "searchkey": kw, "secid": "", "category": "",
             "trade": "", "seDate": ANN_WIN, "sortName": "", "sortType": "",
             "isHLtitle": "true"}).encode()
        req = urllib.request.Request(
            "https://www.cninfo.com.cn/new/hisAnnouncement/query", data=data,
            headers={"User-Agent": "Mozilla/5.0", "Referer": "https://www.cninfo.com.cn/",
                     "Content-Type": "application/x-www-form-urlencoded"})
        status, body = fetch(req)
        if status != 200:
            print(f"{kw} page={page} http={status} 停"); break
        payload = json.loads(body.decode("utf-8", errors="replace"))
        total = payload.get("totalRecordNum")
        batch = [[a.get("secCode"), a.get("secName"),
                  (a.get("announcementTitle") or "").replace("<em>", "").replace("</em>", ""),
                  a.get("adjunctUrl")] for a in (payload.get("announcements") or [])]
        items += batch
        if not batch or (total is not None and len(items) >= total):
            break
        page += 1
        if page > 60:
            print(f"{kw} page_cap=60 停（未取齐，标注未核实）"); break
    mine = [it for it in items if it[0] == CODE]
    print(f"kw={kw} total={total} fetched={len(items)} pages={page} code002731={len(mine)}")
    for it in mine:
        print(f"  HIT {it[0]} {it[1]} | {it[2]} | {it[3]}")
    return total, items, mine

hits = {}
try:
    for kw in KEYWORDS:
        total, items, mine = cninfo_all(kw)
        hits[kw] = mine
except RuntimeError as e:
    print(f"巨潮通道 {e}（停，不绕过）"); res["cninfo_error"] = str(e)

# 去重关键公告：标题含终止上市决定/退市整理期交易首日/停牌
seen, key_pdfs = set(), []
for kw, mine in hits.items():
    for code, nm, title, url in mine:
        if url in seen:
            continue
        seen.add(url)
        if any(w in title for w in ("终止上市", "退市整理", "停牌")):
            key_pdfs.append((nm, title, url))
print(f"\ndedup_002731_hits={len(seen)} key_pdfs={len(key_pdfs)}")

# ---------- 3. 关键PDF抽行 ----------
PAT = re.compile(r"(终止上市|退市整理|证券简称|复牌|停牌|摘牌|最后交易|风险警示板|冠以|2026年10月|2026年11月|2026年9月|2026年8月)")
for nm, title, url in key_pdfs[:8]:
    print(f"\n-- PDF {nm} | {title} | {url}")
    try:
        req = urllib.request.Request("https://static.cninfo.com.cn/" + url,
                                     headers={"User-Agent": "Mozilla/5.0"})
        status, body = fetch(req)
    except RuntimeError as e:
        print(f"  {e}（停）"); break
    if status != 200:
        print(f"  http={status} 跳过"); continue
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tf:
        tf.write(body); pdf = tf.name
    txt = subprocess.run(["pdftotext", "-layout", pdf, "-"],
                         capture_output=True, text=True).stdout
    os.unlink(pdf)
    lines = [re.sub(r"\s+", "", ln) for ln in txt.splitlines()]
    picked = [ln for ln in lines if ln and PAT.search(ln)][:14]
    for ln in picked:
        print(f"  {ln[:160]}")

print(f"\nnetwork_calls={res['network_calls']} stopped={res['stopped']} "
      f"trials={res['trials']} formal_pass={res['formal_pass']}")
print("结论数据：见上（H1摘帽 vs H2终止上市退市整理期，由HIT标题与PDF行判定）")

#!/usr/bin/env python3
"""4176 isST候选变更生效日核实:
- 读4171候选表两条主板公告PDF(002305/600735)定生效日(停牌/复牌/简称变更日)
- 追603778/002717名称快照差异来源: 巨潮按股查2026-11-01..12-15风险警示相关公告
只核实不回填面板、不启用信号。限速间隔2s; 403/429立刻停全部联网, 不重试不绕过。
本地基线: ~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz
4171候选表adjunctUrl来源: helper-4171-1215/output.txt
"""
import csv, gzip, os, re, subprocess, sys, tempfile, time
from datetime import datetime, timezone, timedelta

try:
    import requests
except ImportError:
    requests = None

PANEL = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
CODES = ["002305", "600735", "603778", "002717"]
# 4171候选表(公告日2026-12-12) adjunctUrl, 原样抄自4171 output.txt
PDFS = {
    "002305": "finalpage/2026-12-12/1225722908.PDF",  # 撤销退市风险警示及继续实施其他风险警示暨停复牌
    "600735": "finalpage/2026-12-12/1225722940.PDF",  # 被实施其他风险警示事项的进展公告
    # 以下两条为阶段4追差异命中后补读(首跑2026-12-15实测adjunctUrl):
    "603778": "finalpage/2026-12-08/1225712843.PDF",  # 关于实施其他风险警示暨停牌的公告
    "002717": "finalpage/2026-12-12/1225722896.PDF",  # 关于公司股票和可转换公司债券终止上市暨摘牌的公告
}
H = {"User-Agent": "Mozilla/5.0", "Referer": "https://www.cninfo.com.cn/"}
CST = timezone(timedelta(hours=8))
stopped = []

def funnel(stage, msg):
    print(f"[漏斗] {stage}: {msg}", flush=True)

# ---- 阶段1: 本地基线(4只, 2026-12-01..12-14) ----
rows = {c: [] for c in CODES}
if os.path.exists(PANEL):
    with gzip.open(PANEL, "rt", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["code"] in rows and "2026-12-01" <= row["date"] <= "2026-12-14":
                rows[row["code"]].append(row)
else:
    funnel("1-本地", f"面板不存在 {PANEL} 未核实")
for c in CODES:
    dates = [r["date"] for r in rows[c]]
    base = [r for r in rows[c] if r["date"] == "2026-12-08"]
    funnel("1-本地", f"{c} 12-01..12-14行数={len(rows[c])} 日期={','.join(dates)} "
                     f"12-08isST={base[0]['isST'] if base else '无行(未核实)'}")
    for r in rows[c]:
        if r["date"] >= "2026-12-07":
            print(f"  {c} {r['date']} close={r['close']} volume={r['volume'] or '空'} "
                  f"isST={r['isST'] if r['isST'] != '' else '空白'} source={r['source']}")

if requests is None:
    funnel("2-联网", "requests未安装 未核实"); print("formal_pass=0"); sys.exit(0)

def req(method, url, **kw):
    """限速2s; 403/429记停止并返回None, 调用方须停全部联网。"""
    if stopped:
        return None
    time.sleep(2)
    r = requests.request(method, url, headers=H, timeout=30, **kw)
    if r.status_code in (403, 429):
        stopped.append(f"{method} {url} HTTP{r.status_code}停")
        funnel("停止", stopped[-1])
        return None
    return r

# ---- 阶段2: orgId映射(取4只简称/orgId, 对照名称快照差异) ----
orgid, zwjc = {}, {}
try:
    r = req("GET", "https://www.cninfo.com.cn/new/data/szse_stock.json")
    if r is not None:
        funnel("2-orgId", f"GET szse_stock.json HTTP={r.status_code} bytes={len(r.content)}")
        if r.status_code == 200:
            for x in r.json().get("stockList", []):
                if x["code"] in CODES:
                    orgid[x["code"]] = x.get("orgId", "")
                    zwjc[x["code"]] = x.get("zwjc", "")
            for c in CODES:
                funnel("2-orgId", f"{c} orgId={orgid.get(c,'无映射')} 巨潮简称={zwjc.get(c,'未核实')}")
        else:
            stopped.append(f"orgId HTTP{r.status_code}停")
except Exception as e:
    funnel("2-orgId", f"请求失败 {type(e).__name__}: {str(e)[:120]} 未核实")
    stopped.append("orgId请求失败停")

# ---- 阶段3: 读002305/600735公告PDF定生效日 ----
KEY = ("停牌", "复牌", "撤销", "实施", "简称", "变更为", "风险警示", "自20", "起", "生效")
DATE_RE = re.compile(r"20\d{2}\s*年\s*\d{1,2}\s*月\s*\d{1,2}\s*日")
for c in ("002305", "600735", "603778", "002717"):
    if stopped:
        funnel("3-PDF", f"{c} 已停止联网, 未核实"); continue
    url = "https://static.cninfo.com.cn/" + PDFS[c]
    try:
        r = req("GET", url)
    except Exception as e:
        funnel("3-PDF", f"{c} 请求失败 {type(e).__name__}: {str(e)[:120]} 未核实")
        stopped.append(f"PDF{c}请求失败停"); continue
    if r is None:
        funnel("3-PDF", f"{c} 403/429停 未核实"); continue
    funnel("3-PDF", f"{c} GET {PDFS[c]} HTTP={r.status_code} bytes={len(r.content)} "
                    f"magic={r.content[:4]!r}")
    if r.status_code != 200 or not r.content.startswith(b"%PDF"):
        stopped.append(f"PDF{c} HTTP{r.status_code}/非PDF停"); continue
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tf:
        tf.write(r.content); pdf_path = tf.name
    try:
        txt = subprocess.run(["pdftotext", "-layout", pdf_path, "-"],
                             capture_output=True, timeout=60).stdout.decode("utf-8", "replace")
    except Exception as e:
        funnel("3-PDF", f"{c} pdftotext失败 {type(e).__name__} 未核实"); txt = ""
    finally:
        os.unlink(pdf_path)
    lines = [re.sub(r"\s+", " ", ln).strip() for ln in txt.splitlines()]
    lines = [ln for ln in lines if ln]
    funnel("3-PDF", f"{c} 抽文行数={len(lines)} 含日期行={sum(1 for ln in lines if DATE_RE.search(ln))}")
    print(f"--- {c} PDF关键行(停牌/复牌/撤销/实施/简称/日期) ---")
    shown = 0
    for ln in lines:
        if DATE_RE.search(ln) or any(k in ln for k in KEY[:7]):
            print(f"  {ln[:200]}"); shown += 1
            if shown >= 40:
                print("  ...(截断40行)"); break

# ---- 阶段4: 追603778/002717差异: 按股查2026-11-01..12-15公告 ----
# 每只两查: searchkey=风险警示; searchkey空(看近期全部公告标题, 页1=30条)
for c in ("603778", "002717"):
    for key in ("风险警示", ""):
        if stopped:
            funnel("4-追差异", f"{c} searchkey={key!r} 已停止联网, 未核实"); continue
        if not orgid.get(c):
            funnel("4-追差异", f"{c} 无orgId 未核实"); continue
        data = {"pageNum": 1, "pageSize": 30, "column": "szse", "tabName": "fulltext",
                "plate": "", "stock": f"{c},{orgid[c]}", "searchkey": key, "secid": "",
                "category": "", "trade": "", "seDate": "2026-11-01~2026-12-15",
                "sortName": "", "sortType": "", "isHLtitle": "true"}
        try:
            r = req("POST", "https://www.cninfo.com.cn/new/hisAnnouncement/query", data=data)
        except Exception as e:
            funnel("4-追差异", f"{c} searchkey={key!r} 请求失败 {type(e).__name__}: {str(e)[:120]} 停")
            stopped.append(f"追差异{c}请求失败停"); continue
        if r is None:
            funnel("4-追差异", f"{c} searchkey={key!r} 403/429停 未核实"); continue
        funnel("4-追差异", f"{c} searchkey={key!r} HTTP={r.status_code} bytes={len(r.content)}")
        if r.status_code != 200:
            stopped.append(f"追差异{c} HTTP{r.status_code}停"); continue
        j = r.json()
        items = j.get("announcements") or []
        funnel("4-追差异", f"{c} searchkey={key!r} totalAnnouncement={j.get('totalAnnouncement')} 本页={len(items)}")
        for a in sorted(items, key=lambda x: x.get("announcementTime") or 0):
            ts = a.get("announcementTime")
            date = datetime.fromtimestamp(ts / 1000, CST).strftime("%Y-%m-%d") if ts else "未核实"
            title = re.sub(r"</?em>", "", a.get("announcementTitle", ""))
            print(f"  {date}|{a.get('secCode')}|{a.get('secName')}|{title}|{a.get('adjunctUrl','')}")

print(f"\n停止记录: {stopped if stopped else '无(全程无403/429/失败)'}")
print("不回填面板、不启用信号; 生效日以PDF关键行为准, 未读到原文者标未核实")
print("formal_pass=0")

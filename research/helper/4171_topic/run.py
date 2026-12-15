#!/usr/bin/env python3
"""4171 isST PIT增量重建小闭环：巨潮orgId映射 + 2026-12-09..12-15风险警示公告扫描
+ 12-08基线(140只)增量判定。只落候选变更表，不启用信号，不回填面板。
限速: 请求间隔2s; 单探针失败/403/429即停该阶段, 不重试、不绕过。
本地基线: ~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz
"""
import csv, gzip, os, re, sys, time
from datetime import datetime, timezone, timedelta

try:
    import requests
except ImportError:
    requests = None

PANEL = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
BASE_DATE = "2026-12-08"
WIN = "2026-12-09~2026-12-15"
H = {"User-Agent": "Mozilla/5.0", "Referer": "https://www.cninfo.com.cn/"}
CST = timezone(timedelta(hours=8))
MAIN_PREFIX = ("600", "601", "603", "605", "000", "001", "002", "003")
stopped = []

def funnel(stage, msg):
    print(f"[漏斗] {stage}: {msg}", flush=True)

# ---- 阶段1: 本地基线 ----
baseline = {}   # code -> isST on BASE_DATE
blank = {}
if not os.path.exists(PANEL):
    funnel("1-基线", f"面板不存在 {PANEL} 未核实"); sys.exit(0)
with gzip.open(PANEL, "rt", encoding="utf-8") as f:
    for row in csv.DictReader(f):
        d = row["date"]
        if d == BASE_DATE:
            baseline[row["code"]] = row["isST"]
        elif "2026-12-09" <= d <= "2026-12-15":
            blank[d] = blank.get(d, [0, 0])
            blank[d][0] += 1
            if row["isST"] in ("", None):
                blank[d][1] += 1
base_st = sorted(c for c, v in baseline.items() if v == "1")
funnel("1-基线", f"{BASE_DATE} 面板行数={len(baseline)} isST=1={len(base_st)} isST=0={sum(1 for v in baseline.values() if v=='0')}")
for d in sorted(blank):
    funnel("1-基线", f"{d} 行数={blank[d][0]} isST空白={blank[d][1]}")
print("基线ST代码(140只以实测为准):", ",".join(base_st))

if requests is None:
    funnel("2-orgId", "requests未安装 未核实"); sys.exit(0)

def get(url, **kw):
    time.sleep(2)
    r = requests.get(url, headers=H, timeout=20, **kw)
    return r

def post(url, data):
    time.sleep(2)
    return requests.post(url, headers=H, data=data, timeout=20)

# ---- 阶段2: orgId映射 (巨潮全表 szse_stock.json, 含沪深) ----
orgid = {}
try:
    r = get("https://www.cninfo.com.cn/new/data/szse_stock.json")
    funnel("2-orgId", f"GET szse_stock.json HTTP={r.status_code} bytes={len(r.content)}")
    if r.status_code in (403, 429):
        stopped.append("orgId 403/429停")
    elif r.status_code == 200:
        lst = r.json().get("stockList", [])
        orgid = {x["code"]: x.get("orgId", "") for x in lst}
        cov_base = sum(1 for c in base_st if orgid.get(c))
        funnel("2-orgId", f"映射条数={len(orgid)} 基线ST覆盖={cov_base}/{len(base_st)}")
    else:
        stopped.append(f"orgId HTTP{r.status_code}停")
except Exception as e:
    funnel("2-orgId", f"请求失败 {type(e).__name__}: {str(e)[:120]} 未核实")
    stopped.append("orgId请求失败停")

# ---- 阶段3: 风险警示公告扫描 12-09..12-15 (szse+sse两column, 去重) ----
anns = {}
for column in ("szse", "sse"):
    if stopped and "公告" in stopped[-1]:
        break
    page = 1
    while page <= 10:
        data = {"pageNum": page, "pageSize": 30, "column": column, "tabName": "fulltext",
                "plate": "", "stock": "", "searchkey": "风险警示", "secid": "",
                "category": "", "trade": "", "seDate": WIN, "sortName": "",
                "sortType": "", "isHLtitle": "true"}
        try:
            r = post("https://www.cninfo.com.cn/new/hisAnnouncement/query", data)
        except Exception as e:
            funnel("3-公告扫描", f"column={column} page={page} 请求失败 {type(e).__name__}: {str(e)[:120]} 停")
            stopped.append("公告请求失败停"); break
        funnel("3-公告扫描", f"column={column} page={page} HTTP={r.status_code} bytes={len(r.content)}")
        if r.status_code in (403, 429):
            stopped.append(f"公告{column} {r.status_code}停"); break
        if r.status_code != 200:
            stopped.append(f"公告{column} HTTP{r.status_code}停"); break
        j = r.json()
        items = j.get("announcements") or []
        funnel("3-公告扫描", f"column={column} page={page} totalAnnouncement={j.get('totalAnnouncement')} 本页={len(items)}")
        for a in items:
            aid = a.get("announcementId") or (a.get("secCode"), a.get("announcementTitle"))
            anns.setdefault(aid, a)
        if len(items) < 30:
            break
        page += 1
funnel("3-公告扫描", f"两column去重后公告={len(anns)}")

# ---- 阶段4: 分类 + 主板过滤 + 基线增量判定 (候选, 不启用) ----
def classify(title):
    t = re.sub(r"</?em>", "", title)
    if "可能被实施" in t or "可能被实行" in t or "进展公告" in t or "事项的进展" in t:
        return "观察(可能/进展,无变更)"
    if "撤销退市风险警示" in t and "继续实施其他风险警示" in t:
        return "候选:*ST->ST(isST保持1)"
    if re.search(r"撤销(退市|其他)?风险警示", t):
        return "候选:摘帽(isST 1->0)"
    if re.search(r"(实施|实行|被实施|被实行)退市风险警示", t):
        return "候选:戴*ST(isST ->1)"
    if re.search(r"(叠加实施|实施|实行)其他风险警示", t):
        return "候选:戴ST(isST ->1)"
    return "其他风险警示相关(未分类,人工核)"

rows = []
for a in anns.values():
    code = a.get("secCode", "")
    title = re.sub(r"</?em>", "", a.get("announcementTitle", ""))
    ts = a.get("announcementTime")
    date = datetime.fromtimestamp(ts / 1000, CST).strftime("%Y-%m-%d") if ts else "未核实"
    main = code.startswith(MAIN_PREFIX)
    base = baseline.get(code, "不在12-08面板")
    rows.append((date, code, a.get("secName", ""), "主板" if main else "非主板",
                 base, classify(title), title, a.get("adjunctUrl", ""),
                 orgid.get(code, "无映射")))
rows.sort()
n_main = sum(1 for r in rows if r[3] == "主板")
n_cand = sum(1 for r in rows if r[3] == "主板" and r[5].startswith("候选"))
funnel("4-判定", f"公告={len(rows)} 主板={n_main} 非主板={len(rows)-n_main} 主板候选变更={n_cand}")
print("\n候选变更表(只落候选,不启用;生效日未核实须读PDF原文):")
print("公告日|代码|简称|板块|12-08基线isST|判定|标题|orgId|adjunctUrl")
for r in rows:
    print("|".join(str(x) for x in r))
print(f"\n停止记录: {stopped if stopped else '无(全程无403/429/失败)'}")
print("formal_pass=0")

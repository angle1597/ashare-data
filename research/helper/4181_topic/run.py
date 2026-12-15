#!/usr/bin/env python3
"""4181 isST增量重建扫描窗修正 + 4176四只回归测试。只落候选表, 不启用信号, 不回填面板。

4171旧规则缺陷(4176溯源):
  - 扫描窗 2026-12-09~12-15(searchkey=风险警示): 603778公告日2026-12-08(基线日,
    12-08停牌/12-09起ST国晟)落在窗外 -> 漏检戴ST。
  - 只搜「风险警示」: 002717终止上市暨摘牌(公告2026-12-12/摘牌2026-12-14)标题
    不含该词 -> 漏检摘牌退出。
修正规则(本项实测):
  - 扫描起点前移至基线日: scan_start = 基线日2026-12-08(=首个目标日12-09前一日),
    不再用基线日+1。理由: 公告日可等于基线日而生效日在其后(603778)。
  - 关键词扩为 风险警示/终止上市/摘牌 三查去重, 摘牌类单独分类为退出宇宙候选。
  - 另实测缓冲区2026-12-01~12-07(基线前7天)同关键词命中量: 量化若再前移做
    重叠窗的代价(缓冲区候选须读PDF定生效日>基线才可落账, 本项不落账)。
回归(期望值来自4176 report.md, 以本脚本实测命中为准, 不符打印FAIL):
  002305 2026-12-12 *ST->ST保持1 / 600735 2026-12-12 进展观察保持1 /
  603778 2026-12-08 戴ST 0->1 / 002717 2026-12-12 摘牌退出(基线1)。
  并模拟旧规则(公告日>=12-09且仅风险警示命中)对四只的漏检数。
限速: 请求间隔2s; 403/429立刻停全部联网, 不重试不绕过。
本地基线: ~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz
"""
import csv, gzip, os, re, sys, time
from datetime import datetime, timezone, timedelta

try:
    import requests
except ImportError:
    requests = None

PANEL = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
BASE_DATE = "2026-12-08"          # 最后PIT isST基线日
OLD_START = "2026-12-09"          # 4171旧扫描起点(基线+1)
NEW_START = "2026-12-08"          # 修正起点=基线日(首个目标日前一日)
BUF_START = "2026-12-01"          # 缓冲区起点(基线前7天, 只量化代价不落账)
WIN_END = "2026-12-15"
SCAN_WIN = f"{BUF_START}~{WIN_END}"   # 一次扫描, 按公告日分区: 缓冲/修正窗/旧窗
KEYWORDS = ["风险警示", "终止上市", "摘牌"]
CODES4 = ["002305", "600735", "603778", "002717"]
# 4176期望: 代码 -> (公告日, 判定子串, 基线或最近isST)
EXPECT = {
    "002305": ("2026-12-12", "*ST->ST(isST保持1)", "1"),
    "600735": ("2026-12-12", "观察(可能/进展/风险提示,无变更)", "1"),
    "603778": ("2026-12-08", "戴ST(isST ->1)", "0"),
    "002717": ("2026-12-12", "摘牌退出宇宙", "1"),
}
H = {"User-Agent": "Mozilla/5.0", "Referer": "https://www.cninfo.com.cn/"}
CST = timezone(timedelta(hours=8))
MAIN_PREFIX = ("600", "601", "603", "605", "000", "001", "002", "003")
stopped = []

def funnel(stage, msg):
    print(f"[漏斗] {stage}: {msg}", flush=True)

# ---- 阶段1: 本地基线(12-08 + 四只最近<=12-08行) ----
baseline, last_known = {}, {}
if not os.path.exists(PANEL):
    funnel("1-基线", f"面板不存在 {PANEL} 未核实"); print("formal_pass=0"); sys.exit(0)
with gzip.open(PANEL, "rt", encoding="utf-8") as f:
    for row in csv.DictReader(f):
        d, c = row["date"], row["code"]
        if d == BASE_DATE:
            baseline[c] = row["isST"]
        if c in CODES4 and d <= BASE_DATE and row["isST"] in ("0", "1"):
            if c not in last_known or d > last_known[c][0]:
                last_known[c] = (d, row["isST"])
base_st = sorted(c for c, v in baseline.items() if v == "1")
funnel("1-基线", f"{BASE_DATE} 面板行数={len(baseline)} isST=1={len(base_st)} "
                 f"isST=0={sum(1 for v in baseline.values() if v == '0')}")
for c in CODES4:
    funnel("1-基线", f"{c} 12-08isST={baseline.get(c, '无行')} "
                     f"最近<=12-08行={last_known.get(c, '无(未核实)')}")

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

# ---- 阶段2: orgId映射 ----
orgid = {}
try:
    r = req("GET", "https://www.cninfo.com.cn/new/data/szse_stock.json")
    if r is not None:
        funnel("2-orgId", f"GET szse_stock.json HTTP={r.status_code} bytes={len(r.content)}")
        if r.status_code == 200:
            orgid = {x["code"]: x.get("orgId", "") for x in r.json().get("stockList", [])}
            funnel("2-orgId", f"映射条数={len(orgid)} 基线ST覆盖="
                              f"{sum(1 for c in base_st if orgid.get(c))}/{len(base_st)} "
                              f"四只orgId=" + ",".join(f"{c}:{orgid.get(c,'无映射')}" for c in CODES4))
        else:
            stopped.append(f"orgId HTTP{r.status_code}停")
except Exception as e:
    funnel("2-orgId", f"请求失败 {type(e).__name__}: {str(e)[:120]} 未核实")
    stopped.append("orgId请求失败停")

# ---- 阶段3: 三关键词扫描 12-01~12-15 (szse+sse两column, announcementId去重) ----
anns = {}   # announcementId -> dict(ann, keywords=set)
for key in KEYWORDS:
    for column in ("szse", "sse"):
        page = 1
        while page <= 10:
            if stopped:
                funnel("3-扫描", f"searchkey={key} column={column} 已停止联网, 未核实")
                page = 99; break
            data = {"pageNum": page, "pageSize": 30, "column": column, "tabName": "fulltext",
                    "plate": "", "stock": "", "searchkey": key, "secid": "",
                    "category": "", "trade": "", "seDate": SCAN_WIN, "sortName": "",
                    "sortType": "", "isHLtitle": "true"}
            try:
                r = req("POST", "https://www.cninfo.com.cn/new/hisAnnouncement/query", data=data)
            except Exception as e:
                funnel("3-扫描", f"searchkey={key} column={column} page={page} "
                                 f"请求失败 {type(e).__name__}: {str(e)[:120]} 停")
                stopped.append(f"扫描{key}请求失败停"); break
            if r is None:
                funnel("3-扫描", f"searchkey={key} column={column} page={page} 403/429停 未核实")
                break
            funnel("3-扫描", f"searchkey={key} column={column} page={page} "
                             f"HTTP={r.status_code} bytes={len(r.content)}")
            if r.status_code != 200:
                stopped.append(f"扫描{key} HTTP{r.status_code}停"); break
            j = r.json()
            items = j.get("announcements") or []
            funnel("3-扫描", f"searchkey={key} column={column} page={page} "
                             f"totalAnnouncement={j.get('totalAnnouncement')} 本页={len(items)}")
            for a in items:
                aid = a.get("announcementId") or (a.get("secCode"), a.get("announcementTitle"))
                e = anns.setdefault(aid, {"ann": a, "keywords": set()})
                e["keywords"].add(key)
            if len(items) < 30:
                break
            page += 1
funnel("3-扫描", f"三关键词两column去重后公告={len(anns)} 窗口={SCAN_WIN}")

# ---- 阶段4: 分类(4171风险警示规则 + 摘牌处理) + 分区 + 基线join ----
def classify(title):
    t = re.sub(r"</?em>", "", title)
    if "终止发行" in t or "终止分拆" in t:
        return "其他相关(终止发行/分拆上市,非终止上市)"
    if "可能" in t or "风险提示" in t or "进展公告" in t or "事项的进展" in t \
            or "申请撤销" in t or "提示性公告" in t:
        return "观察(可能/进展/风险提示,无变更)"
    if "摘牌" in t and ("股票" in t or "A股" in t):
        return "候选:摘牌退出宇宙(终止上市,移出ST集合与上市宇宙)"
    if "摘牌" in t:
        return "观察(摘牌未明股票,人工核)"
    if "收到" in t and "终止上市" in t:
        return "观察(终止上市相关函件/决定,摘牌日未核实须读PDF)"
    if "终止上市" in t:
        return "候选:终止上市(摘牌日未核实须读PDF)"
    if "撤销退市风险警示" in t and "继续实施其他风险警示" in t:
        return "候选:*ST->ST(isST保持1)"
    if re.search(r"撤销(退市|其他)?风险警示", t):
        return "候选:摘帽(isST 1->0)"
    if re.search(r"(实施|实行|被实施|被实行)退市风险警示", t):
        return "候选:戴*ST(isST ->1)"
    if re.search(r"(叠加实施|实施|实行)其他风险警示", t):
        return "候选:戴ST(isST ->1)"
    return "其他相关(未分类,人工核)"

rows = []
for e in anns.values():
    a = e["ann"]
    code = a.get("secCode", "")
    title = re.sub(r"</?em>", "", a.get("announcementTitle", ""))
    ts = a.get("announcementTime")
    date = datetime.fromtimestamp(ts / 1000, CST).strftime("%Y-%m-%d") if ts else "未核实"
    zone = ("缓冲(12-01~12-07)" if date < NEW_START else
            "修正窗(12-08~12-15)" if date <= WIN_END else "窗外")
    rows.append({"date": date, "code": code, "name": a.get("secName", ""),
                 "main": code.startswith(MAIN_PREFIX), "zone": zone,
                 "base": baseline.get(code, "不在12-08面板"),
                 "cls": classify(title), "title": title,
                 "kw": "+".join(sorted(e["keywords"])),
                 "orgid": orgid.get(code, "无映射"), "url": a.get("adjunctUrl", "")})
rows.sort(key=lambda r: (r["date"], r["code"]))
for zone in ("缓冲(12-01~12-07)", "修正窗(12-08~12-15)", "窗外"):
    z = [r for r in rows if r["zone"] == zone]
    funnel("4-分区", f"{zone} 公告={len(z)} 主板={sum(r['main'] for r in z)} "
                     f"主板候选={sum(1 for r in z if r['main'] and r['cls'].startswith('候选'))} "
                     f"主板观察={sum(1 for r in z if r['main'] and r['cls'].startswith('观察'))}")

print("\n候选变更表-修正窗主板(公告日>=2026-12-08, 只落候选不启用; 生效日未核实须读PDF原文):")
print("公告日|代码|简称|12-08基线isST|判定|命中关键词|标题|orgId|adjunctUrl")
for r in rows:
    if r["zone"] == "修正窗(12-08~12-15)" and r["main"]:
        print("|".join(str(r[k]) for k in
                       ("date", "code", "name", "base", "cls", "kw", "title", "orgid", "url")))
print("\n缓冲区主板候选/观察(公告日2026-12-01~12-07, 不落账; 若采重叠窗须逐条读PDF定生效日>基线):")
print("公告日|代码|简称|12-08基线isST|判定|命中关键词|标题")
n_buf = 0
for r in rows:
    if r["zone"] == "缓冲(12-01~12-07)" and r["main"] and r["cls"] != "其他相关(未分类,人工核)":
        print("|".join(str(r[k]) for k in ("date", "code", "name", "base", "cls", "kw", "title")))
        n_buf += 1
funnel("4-分区", f"缓冲区主板候选/观察列示={n_buf}")

# ---- 阶段5: 4176四只回归(新规则命中 vs 旧规则模拟) ----
print("\n回归测试(期望来自4176, 实测命中为准):")
n_pass = n_old_miss = 0
for c in CODES4:
    exp_date, exp_cls, exp_base = EXPECT[c]
    hits = [r for r in rows if r["code"] == c and r["date"] == exp_date]
    new_hit = [r for r in hits if r["zone"] == "修正窗(12-08~12-15)"]
    old_hit = [r for r in hits if r["date"] >= OLD_START and "风险警示" in r["kw"]]
    base_ok = (baseline.get(c) == exp_base) or \
              (c not in baseline and last_known.get(c, ("", ""))[1] == exp_base)
    cls_ok = any(exp_cls in r["cls"] for r in new_hit)
    ok = bool(new_hit) and cls_ok and base_ok
    n_pass += ok
    n_old_miss += (not old_hit)
    for r in hits:
        print(f"  {c} 实测 公告日={r['date']} 判定={r['cls']} 关键词={r['kw']} 标题={r['title']}")
    print(f"  {c} 期望 公告日={exp_date} 判定含[{exp_cls}] 基线/最近isST={exp_base} -> "
          f"{'PASS' if ok else 'FAIL'} (新规则命中={len(new_hit)} 旧规则命中={len(old_hit)}"
          f"{' 旧规则漏检' if not old_hit else ''} 基线核对={'ok' if base_ok else '不符'})")
funnel("5-回归", f"四只新规则PASS={n_pass}/4 旧规则漏检={n_old_miss}/4")

# 候选算术(承4176, 仅四只+基线, 未回填未启用; 窗内其他候选生效日未核实故不完整)
print(f"\n候选算术(仅候选): 基线ST={len(base_st)}只 +603778(12-09起戴ST,4176已核生效日)"
      f"={len(base_st)+1}只(12-09~12-11) -002717(12-14摘牌退出,4176已核)={len(base_st)}只(12-14起); "
      f"002305/600735保持1。此算术未含修正窗内其他主板候选(生效日未核实), 不得据此启用, fail-closed不变。")
print(f"\n停止记录: {stopped if stopped else '无(全程无403/429/失败)'}")
print("只落候选表、不回填面板、不启用信号")
print("formal_pass=0")

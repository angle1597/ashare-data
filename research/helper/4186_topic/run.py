#!/usr/bin/env python3
"""4186 isST候选600818生效日核实 + 缓冲区4条PDF过滤。只落候选表, 不启用信号。

承4181: 修正窗候选600818(2026-12-08公告, 叠加实施其他风险警示, 基线isST已1)
生效日未读PDF未核实; 缓冲区(2026-12-01~12-07)主板候选4条/3只
(000698撤销其他风险警示 基线0 / 600476叠加实施 基线1 / 000877将被实施x2 基线1)
未读PDF, 若采7天重叠窗须逐条以「生效日>基线日2026-12-08」过滤防重复落账。
本项: 限速查巨潮补全5条adjunctUrl -> 下载PDF -> pdftotext抽文 ->
打印含日期/实施/撤销/停复牌/简称的原文行 + 正则尝试定生效日 ->
缓冲区按生效日>基线日保留/<=基线日过滤(已含基线)/未核实fail-closed。
600818只核生效日, 基线已1、计数方向不变, 不回填面板、不启用信号。
限速: 请求间隔2s; 403/429立刻停全部联网, 不重试不绕过, 未核实如实标。
本地基线: ~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz
"""
import csv, gzip, os, re, subprocess, sys, tempfile, time
from datetime import datetime, timezone, timedelta

try:
    import requests
except ImportError:
    requests = None

PANEL = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
BASE_DATE = "2026-12-08"
# 目标5条: (代码, 公告日, 标题子串, 4181判定, 4181基线isST, 区)
TARGETS = [
    ("600818", "2026-12-08", "被叠加实施其他风险警示", "候选:戴ST(isST ->1)叠加", "1", "修正窗"),
    ("000698", "2026-12-02", "撤销其他风险警示暨停复牌", "候选:摘帽(isST 1->0)", "0", "缓冲区"),
    ("600476", "2026-12-02", "被叠加实施其他风险警示", "候选:戴ST(isST ->1)叠加", "1", "缓冲区"),
    ("000877", "2026-12-03", "临时受托管理事务报告", "候选:戴ST(isST ->1)", "1", "缓冲区"),
    ("000877", "2026-12-03", "将被实施其他风险警示暨停复牌", "候选:戴ST(isST ->1)", "1", "缓冲区"),
]
H = {"User-Agent": "Mozilla/5.0", "Referer": "https://www.cninfo.com.cn/"}
CST = timezone(timedelta(hours=8))
stopped = []

def funnel(stage, msg):
    print(f"[漏斗] {stage}: {msg}", flush=True)

# ---- 阶段1: 本地基线 + 目标代码12-01~12-11 isST序列(交叉核对, 面板至12-11) ----
codes = sorted({t[0] for t in TARGETS})
baseline, seq = {}, {c: [] for c in codes}
if not os.path.exists(PANEL):
    funnel("1-基线", f"面板不存在 {PANEL} 未核实"); print("formal_pass=0"); sys.exit(0)
with gzip.open(PANEL, "rt", encoding="utf-8") as f:
    for row in csv.DictReader(f):
        d, c = row["date"], row["code"]
        if d == BASE_DATE:
            baseline[c] = row["isST"]
        if c in seq and "2026-12-01" <= d <= "2026-12-11":
            seq[c].append((d, row["isST"]))
funnel("1-基线", f"{BASE_DATE} 面板行数={len(baseline)} isST=1={sum(1 for v in baseline.values() if v=='1')}")
for c in codes:
    funnel("1-基线", f"{c} 12-08isST={baseline.get(c,'无行')} 12-01~12-11序列=" +
           ",".join(f"{d[5:]}:{v}" for d, v in seq[c]))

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

# ---- 阶段2: 巨潮查「风险警示」2026-12-01~12-08 补全adjunctUrl ----
found = {}  # (code,date,title子串) -> ann
page = 1
while page <= 10 and not stopped:
    data = {"pageNum": page, "pageSize": 30, "column": "szse", "tabName": "fulltext",
            "plate": "", "stock": "", "searchkey": "风险警示", "secid": "",
            "category": "", "trade": "", "seDate": "2026-12-01~2026-12-08",
            "sortName": "", "sortType": "", "isHLtitle": "true"}
    try:
        r = req("POST", "https://www.cninfo.com.cn/new/hisAnnouncement/query", data=data)
    except Exception as e:
        funnel("2-查询", f"page={page} 请求失败 {type(e).__name__}: {str(e)[:120]} 停")
        stopped.append("查询请求失败停"); break
    if r is None:
        funnel("2-查询", f"page={page} 403/429停 未核实"); break
    funnel("2-查询", f"page={page} HTTP={r.status_code} bytes={len(r.content)}")
    if r.status_code != 200:
        stopped.append(f"查询 HTTP{r.status_code}停"); break
    j = r.json(); items = j.get("announcements") or []
    funnel("2-查询", f"page={page} totalAnnouncement={j.get('totalAnnouncement')} 本页={len(items)}")
    for a in items:
        code = a.get("secCode", "")
        title = re.sub(r"</?em>", "", a.get("announcementTitle", ""))
        ts = a.get("announcementTime")
        date = datetime.fromtimestamp(ts / 1000, CST).strftime("%Y-%m-%d") if ts else "未核实"
        for (tc, td, sub, *_rest) in TARGETS:
            if code == tc and date == td and sub in title:
                found[(tc, td, sub)] = {"title": title, "url": a.get("adjunctUrl", ""),
                                         "orgId": a.get("orgId", ""), "name": a.get("secName", "")}
    if len(items) < 30:
        break
    page += 1
funnel("2-查询", f"目标命中={len(found)}/{len(TARGETS)}")
for (tc, td, sub, cls, base4181, zone) in TARGETS:
    e = found.get((tc, td, sub))
    print(f"目标|{zone}|{td}|{tc}|{cls}|4181基线={base4181}|" +
          (f"{e['name']}|{e['title']}|orgId={e['orgId']}|adjunctUrl={e['url']}" if e else "未命中 未核实"))

# ---- 阶段3: 逐条下载PDF + pdftotext抽文 + 生效日原文行 ----
DATE_RE = re.compile(r"(\d{4})年\s*(\d{1,2})月\s*(\d{1,2})日")
KEYS = ("风险警示", "停牌", "复牌", "简称", "涨跌幅", "生效", "撤销", "实施")
results = []
for (tc, td, sub, cls, base4181, zone) in TARGETS:
    e = found.get((tc, td, sub))
    rec = {"code": tc, "date": td, "zone": zone, "cls": cls, "eff": "未核实", "verdict": "未核实(fail-closed)"}
    results.append(rec)
    if not e or not e["url"]:
        funnel("3-PDF", f"{tc} {td} 无adjunctUrl 未核实"); continue
    if stopped:
        funnel("3-PDF", f"{tc} {td} 已停止联网 未核实"); continue
    url = "https://static.cninfo.com.cn/" + e["url"]
    try:
        r = req("GET", url)
    except Exception as ex:
        funnel("3-PDF", f"{tc} {td} 请求失败 {type(ex).__name__}: {str(ex)[:120]} 停")
        stopped.append("PDF请求失败停"); continue
    if r is None:
        funnel("3-PDF", f"{tc} {td} 403/429停 未核实"); continue
    funnel("3-PDF", f"{tc} {td} GET {e['url']} HTTP={r.status_code} bytes={len(r.content)} "
                    f"magic={r.content[:4]!r}")
    if r.status_code != 200 or not r.content.startswith(b"%PDF"):
        stopped.append(f"PDF {tc} HTTP{r.status_code}/非PDF停"); continue
    text = ""
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tf:
        tf.write(r.content); pdf_path = tf.name
    try:
        p = subprocess.run(["pdftotext", "-layout", pdf_path, "-"],
                           capture_output=True, timeout=60)
        text = p.stdout.decode("utf-8", "replace")
        funnel("3-PDF", f"{tc} {td} pdftotext rc={p.returncode} 抽文字符={len(text)} 页(换页符)={text.count(chr(12))}")
    except Exception as ex:
        funnel("3-PDF", f"{tc} {td} pdftotext失败 {type(ex).__name__}: {str(ex)[:120]} 未核实")
    finally:
        os.unlink(pdf_path)
    if not text.strip():
        continue
    flat = re.sub(r"\s+", "", text)
    # 原文行: 含关键词且含日期/自/起 的行(去空白后截断)
    print(f"--- {tc} {td} {e['title']} 原文关键行 ---")
    shown = 0
    for line in text.splitlines():
        s = re.sub(r"\s+", "", line)
        if len(s) < 6:
            continue
        if any(k in s for k in KEYS) and (DATE_RE.search(s) or "自" in s or "停牌" in s or "复牌" in s):
            print(f"  {s[:220]}"); shown += 1
            if shown >= 30:
                break
    funnel("3-PDF", f"{tc} {td} 原文关键行打印={shown}")
    # 生效日正则: 自YYYY年M月D日(开市)起 ... 实施/撤销/复牌/简称 ; 或 YYYY年M月D日起实施/撤销
    eff = None; how = ""
    for pat, label in [
        (r"(?:叠加实施|实施|撤销)其他风险警示的?起始日[:：](\d{4})年(\d{1,2})月(\d{1,2})日", "实施/撤销其他风险警示起始日:X"),
        (r"自(\d{4})年(\d{1,2})月(\d{1,2})日(?:开市)?起[^。；]{0,60}?(?:实施|撤销|复牌|简称|涨跌幅)", "自X日起+实施/撤销/复牌"),
        (r"(\d{4})年(\d{1,2})月(\d{1,2})日(?:开市)?起[^。；]{0,40}?(?:实施|撤销)其他风险警示", "X日起实施/撤销其他风险警示"),
        (r"(?:实施|撤销)[^。；]{0,30}?自(\d{4})年(\d{1,2})月(\d{1,2})日", "实施/撤销...自X日"),
    ]:
        m = re.search(pat, flat)
        if m:
            eff = f"{int(m.group(1)):04d}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"
            how = label + " 原文片段=" + flat[max(0, m.start()-20):m.end()+40]
            break
    # 停复牌辅助: X日停牌一天 / X日复牌
    aux = []
    for m in re.finditer(r"(\d{4})年(\d{1,2})月(\d{1,2})日[^。；]{0,30}?(停牌|复牌)", flat):
        try:
            datetime(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            continue
        aux.append(f"{int(m.group(1)):04d}-{int(m.group(2)):02d}-{int(m.group(3)):02d}{m.group(4)}")
    funnel("4-生效日", f"{tc} {td} 生效日正则={eff or '未核实'} {how} 停复牌辅助={','.join(aux) or '无'}")
    if eff:
        rec["eff"] = eff
        if zone == "缓冲区":
            rec["verdict"] = ("保留候选(生效日>基线日,重叠窗须落账)" if eff > BASE_DATE
                              else "过滤(生效日<=基线日,已含基线,防重复落账)")
        else:
            rec["verdict"] = f"生效日已核(基线isST已1,计数不变;生效{eff}{'>' if eff>BASE_DATE else '<='}基线日)"

print("\n结果表(只落候选不启用):")
print("区|公告日|代码|判定(4181)|生效日|过滤判定")
for rec in results:
    print(f"{rec['zone']}|{rec['date']}|{rec['code']}|{rec['cls']}|{rec['eff']}|{rec['verdict']}")
buf = [r for r in results if r["zone"] == "缓冲区"]
funnel("5-汇总", f"缓冲区4条: 过滤={sum(1 for r in buf if r['verdict'].startswith('过滤'))} "
                 f"保留={sum(1 for r in buf if r['verdict'].startswith('保留'))} "
                 f"未核实={sum(1 for r in buf if r['eff']=='未核实')}; "
                 f"600818生效日={results[0]['eff']}")
print(f"停止记录: {'; '.join(stopped) if stopped else '无(全程无403/429/失败)'}")
print("只落候选表、不回填面板、不启用信号、fail-closed不变")
print("formal_pass=0")

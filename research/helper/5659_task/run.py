#!/usr/bin/env python3
"""5659 巨潮沪市戴摘帽语义核对: 5656样本公告日vs生效日逐条核对 + 600053漏检补查路径。
前置(5656): 巨潮 stock_zh_a_disclosure_report_cninfo category=特别处理和退市 5只58行,
600053当前*ST但该分类最新行止于2007-02-14、近期戴帽漏检1/5; 公告日!=生效日未核实。
本轮: (1)600053换分类/关键词补查(分类可选值内省自akshare docstring: 无'简称变更',
有'风险提示'/'退市整理期'等26类); 顺序试 A1风险提示+kw风险警示 A2无分类+kw退市风险警示
A3无分类+kw实施其他风险警示 A4退市整理期, 命中近期实施事件即停、未试项明记。
(2)语义核对: 600079/600715各1次同分类复查取公告链接, 对目标事件(600079 2025-12-13实施;
600715 2024-04-26/2025-01-07/2025-04-30; 加600053补查命中事件)查标题含停牌/生效/简称/日期否,
再抽链接正文(PDF经系统pdftotext, 至多5份)找停牌/复牌/简称变更/生效日期; 抽不到写未核实不编。
(3)本地日线 data-3y 核公告日星期/是否交易日/后首个交易日/个股缺席(停牌)日与本地isST原样,
只作日历证据, 不等于生效日。调用克制: 每只每分类至多1次、间隔>=1s; 403/429/限流立停不重试;
单调用90s超时fail-soft。只读: 不回填不解冻不入账不推仓库。formal_pass=0。
可复跑: cd ~/workspace/5659_task && python3 run.py > output.txt
(系统python无akshare时自动re-exec ~/workspace/.venv-realtime/bin/python)
"""
import os, sys, signal, time, re, gzip, csv, subprocess, datetime

try:
    import akshare  # noqa
except ImportError:
    venv_py = os.path.expanduser("~/workspace/.venv-realtime/bin/python")
    if os.path.exists(venv_py) and ".venv-realtime" not in sys.executable:
        os.execv(venv_py, [venv_py, os.path.abspath(__file__)] + sys.argv[1:])
    print("IMPORT_FAIL akshare未装且无.venv-realtime 未核实 formal_pass=0")
    sys.exit(0)

import akshare as ak
import requests

END = "20261217"
STOP_MARKERS = ("403", "429", "RateLimit", "限流", "ConnectionError", "ConnectTimeout",
                "ReadTimeout", "Connection reset", "Connection refused",
                "RemoteDisconnected", "NameResolutionError", "Max retries exceeded",
                "ProxyError", "JSONDecodeError")
stopped = ""
hit403_429 = 0
ak_calls = ak_ok = pdf_calls = pdf_ok = 0
_last_call = [0.0]


class Timeout(Exception):
    pass


def _alarm(sig, frm):
    raise Timeout("单调用90s超时")


def pace():
    gap = time.time() - _last_call[0]
    if _last_call[0] and gap < 1.2:
        time.sleep(1.2 - gap)
    _last_call[0] = time.time()


def cninfo(code, category, keyword, start):
    """一次巨潮检索; 返回 df 或 None; 403/429/限流/连接失败置 stopped。"""
    global stopped, hit403_429, ak_calls, ak_ok
    label = f"cninfo({code},category={category or '无'},keyword={keyword or '无'},{start}..{END})"
    if stopped:
        print(f"skip {label} (已立停: {stopped})")
        return None
    pace()
    ak_calls += 1
    t0 = time.time()
    signal.signal(signal.SIGALRM, _alarm)
    signal.alarm(90)
    try:
        df = ak.stock_zh_a_disclosure_report_cninfo(
            symbol=code, market="沪深京", keyword=keyword,
            category=category, start_date=start, end_date=END)
    except Exception as e:
        signal.alarm(0)
        msg = f"{type(e).__name__}: {e}"[:300]
        print(f"FAIL {label} {msg} elapsed={time.time()-t0:.1f}s")
        if any(m in msg for m in ("403", "429", "RateLimit", "限流")):
            hit403_429 += 1
        if any(m in msg for m in STOP_MARKERS):
            stopped = f"{label} {msg[:120]}"
            print(f"STOP 403/429/限流/连接失败立停不重试: {stopped}")
        return None
    signal.alarm(0)
    ak_ok += 1
    n = 0 if df is None else len(df)
    print(f"OK {label} rows={n} elapsed={time.time()-t0:.1f}s")
    return df


def rows_of(df):
    out = []
    if df is None or len(df) == 0:
        return out
    for _, r in df.iterrows():
        title = re.sub(r"<[^>]+>", "", str(r.get("公告标题", "")))  # 去关键词<em>高亮标签
        out.append((str(r.get("公告时间", "")), title,
                    str(r.get("简称", "")), str(r.get("公告链接", ""))))
    return out


def is_recent_impl(date_s, title):
    return (date_s[:4] >= "2020" and "实施" in title
            and ("风险警示" in title or "特别处理" in title)
            and "可能被实施" not in title and "提示" not in title)


print(f"akshare_version={ak.__version__} end={END}")
doc = ak.stock_zh_a_disclosure_report_cninfo.__doc__ or ""
cats = re.findall(r"'([^']+)'", doc.split("category")[1]) if "category" in doc else []
print(f"category可选值(内省docstring)={cats}")
print("注: 可选值无'简称变更'类; 补查用风险提示/退市整理期分类+关键词检索")

# ---------- (1) 600053 补查 ----------
print("\n== (1) 600053 近期戴帽补查 (命中即停) ==")
attempts = [
    ("A1", "风险提示", "风险警示", "20200101"),
    ("A2", "", "退市风险警示", "20200101"),
    ("A3", "", "实施其他风险警示", "20200101"),
    ("A4", "退市整理期", "", "20200101"),
]
hit053 = None
tried = []
for tag, cat, kw, start in attempts:
    if hit053:
        print(f"{tag} 未试 (已在{tried[-1]}命中, 克制调用)")
        continue
    if stopped:
        print(f"{tag} 未试 (已立停)")
        continue
    tried.append(tag)
    df = cninfo("600053", cat, kw, start)
    for date_s, title, short, link in rows_of(df)[:30]:
        mark = " <<<命中近期实施" if is_recent_impl(date_s, title) else ""
        print(f"  [{tag}] {date_s} | {short} | {title[:90]}{mark}")
        if mark and hit053 is None:
            hit053 = (date_s, title, link, tag, cat, kw)
    if df is not None and len(df) > 30:
        print(f"  [{tag}] ...(余{len(df)-30}行截断)")
print(f"600053补查 tried={tried} hit={hit053 if hit053 else '无(未核实)'}")

# ---------- (2) 语义核对目标事件 ----------
print("\n== (2) 公告日vs生效日语义核对 ==")
targets = [  # code, 公告日(5656), 说明
    ("600079", "2025-12-13", "实施其他风险警示暨停牌"),
    ("600715", "2024-04-26", "被实施退市风险警示及叠加其他风险警示暨停牌"),
    ("600715", "2025-01-07", "撤销退市风险警示暨继续被实施"),
    ("600715", "2025-04-30", "撤销退市风险警示及其他风险警示"),
]
events = []  # dict: code, ann_date, title, link, src
if hit053:
    events.append(dict(code="600053", ann=hit053[0][:10], title=hit053[1],
                       link=hit053[2], src=f"补查{hit053[3]} cat={hit053[4] or '无'} kw={hit053[5] or '无'}"))
for code in ("600079", "600715"):
    df = cninfo(code, "特别处理和退市", "", "20000101")
    for date_s, title, short, link in rows_of(df):
        for tc, td, _ in targets:
            if tc == code and date_s[:10] == td:
                events.append(dict(code=code, ann=td, title=title, link=link,
                                   src="5656同分类复查取链接"))
found_keys = {(e["code"], e["ann"]) for e in events}
for tc, td, desc in targets:
    if (tc, td) not in found_keys:
        print(f"目标事件未定位 {tc} {td} {desc} (复查未返回/已立停, 未核实)")

KEY_LINES = ("停牌", "复牌", "简称", "生效", "变更为", "起实施", "起撤销", "实施退市",
             "实施其他", "撤销退市", "撤销其他", "起始日")
PRIORITY = ("起始日：", "起始日:", "停牌日期为", "复牌日", "变更为", "仍为")
DATE_RE = re.compile(r"20\d\d\s*年\s*\d{1,2}\s*月\s*\d{1,2}\s*日")


def fetch_pdf_text(url):
    """抽公告正文; 返回文本或 None; 403/429 立停。
    链接为巨潮HTML详情页(JS壳, 无PDF地址); 正文PDF走静态路径
    static.cninfo.com.cn/finalpage/<announcementTime日期>/<announcementId>.PDF,
    两参数均取自链接本身, 拼不出则未抽。"""
    global stopped, hit403_429, pdf_calls, pdf_ok
    if stopped:
        print(f"  pdf skip (已立停: {stopped})")
        return None
    if pdf_calls >= 5:
        print("  pdf skip (已达5份上限)")
        return None
    m_id = re.search(r"announcementId=(\d+)", url)
    m_dt = re.search(r"announcementTime=(\d{4}-\d{2}-\d{2})", url)
    if not (m_id and m_dt):
        print("  链接缺announcementId/Time, 正文未抽(未核实)")
        return None
    url = f"http://static.cninfo.com.cn/finalpage/{m_dt.group(1)}/{m_id.group(1)}.PDF"
    print(f"  pdf_url(由链接参数拼静态路径): {url}")
    pace()
    pdf_calls += 1
    try:
        r = requests.get(url, timeout=30,
                         headers={"User-Agent": "Mozilla/5.0 (research; read-only)"})
    except Exception as e:
        msg = f"{type(e).__name__}: {e}"[:200]
        print(f"  pdf FAIL {msg}")
        if any(m in msg for m in STOP_MARKERS):
            stopped = f"pdf {msg[:120]}"
            print(f"STOP 立停不重试: {stopped}")
        return None
    print(f"  pdf http={r.status_code} type={r.headers.get('Content-Type','?')[:40]} bytes={len(r.content)}")
    if r.status_code in (403, 429):
        hit403_429 += 1
        stopped = f"pdf http={r.status_code} {url[:80]}"
        print(f"STOP 403/429立停不重试: {stopped}")
        return None
    if r.status_code != 200 or not r.content.startswith(b"%PDF"):
        print("  pdf 非PDF正文/状态异常, 正文未抽(未核实)")
        return None
    try:
        p = subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", "-", "-"],
                           input=r.content, capture_output=True, timeout=60)
        text = p.stdout.decode("utf-8", "replace")
    except Exception as e:
        print(f"  pdftotext FAIL {type(e).__name__}: {e} 正文未抽(未核实)")
        return None
    if len(text.strip()) < 50:
        print(f"  pdftotext 抽得{len(text.strip())}字, 正文未抽(未核实)")
        return None
    pdf_ok += 1
    print(f"  pdftotext OK chars={len(text)}")
    return text


for e in events:
    title = e["title"]
    print(f"\n事件 {e['code']} 公告日={e['ann']} src={e['src']}")
    print(f"  标题: {title}")
    print(f"  标题含: 停牌={'停牌' in title} 生效={'生效' in title} 简称={'简称' in title} "
          f"日期字样={DATE_RE.findall(title) or '无'}")
    print(f"  链接: {e['link'][:140]}")
    text = fetch_pdf_text(e["link"]) if e["link"].startswith("http") else None
    if text is None:
        print("  正文未抽/未核实: 生效日未核实, 不以公告日冒充")
        e["eff_dates"] = []
        continue
    lines, seen = [], set()
    for ln in text.splitlines():
        s = re.sub(r"\s+", "", ln)
        if len(s) < 6 or s in seen:
            continue
        if any(k in s for k in KEY_LINES):
            seen.add(s)
            lines.append(s)
    lines.sort(key=lambda s: 0 if any(p in s for p in PRIORITY) else 1)
    for s in lines[:14]:
        print(f"  正文| {s[:200]}")
    if len(lines) > 14:
        print(f"  正文| ...(余{len(lines)-14}行关键词行截断)")
    eff = []
    for s in lines:
        if any(k in s for k in ("停牌", "复牌", "简称", "生效", "起实施", "起撤销", "起始日")):
            eff += [re.sub(r"\s+", "", d) for d in DATE_RE.findall(s)]
    e["eff_dates"] = sorted(set(eff))
    print(f"  正文停牌/复牌/简称/生效语境日期={e['eff_dates'] or '无(未核实)'}")

# ---------- (3) 本地日线日历证据 ----------
print("\n== (3) 本地日线日历证据 (只作日历证据, 不等于生效日) ==")
daily_path = os.path.expanduser(
    "~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
cal, present = set(), {}
want = {e["code"] for e in events} | {"600053", "600079", "600715"}
try:
    with gzip.open(daily_path, "rt", newline="") as f:
        for row in csv.DictReader(f):
            cal.add(row["date"])
            if row["code"] in want:
                present.setdefault(row["code"], {})[row["date"]] = row["isST"]
    cal = sorted(cal)
    print(f"daily={os.path.basename(daily_path)} 交易日历 {cal[0]}..{cal[-1]} n={len(cal)}")
except Exception as ex:
    cal = []
    print(f"daily读取FAIL {type(ex).__name__}: {ex} 日历证据未核实")

for e in events:
    ann = e["ann"]
    wd = datetime.date.fromisoformat(ann).strftime("%A")
    nxt = [d for d in cal if d > ann][:5]
    same = ann in cal
    stock = present.get(e["code"], {})
    window = [d for d in cal if ann <= d <= (nxt[-1] if nxt else ann)]
    desc = " ".join(f"{d}:{'有行isST='+stock[d] if d in stock else '缺席(停牌?)'}"
                    for d in window)
    print(f"{e['code']} 公告日={ann}({wd}) 是否交易日={same} 后首个交易日={nxt[0] if nxt else '未核实'}")
    print(f"  公告日起5个交易日个股行: {desc or '未核实(日历外)'}")

print(f"\nak_calls={ak_calls} ak_ok={ak_ok} pdf_calls={pdf_calls} pdf_ok={pdf_ok} "
      f"hit403_429={hit403_429} stopped={stopped or '无'}")
print(f"events_checked={len(events)} 600053_hit={'有' if hit053 else '无'}")
print("snapshot_backfill=0 unfreeze=0 paper_HOLD=0/30 formal_pass=0")
print("conclusion=见report.md(只核对不回填不解冻 formal_pass=0)")

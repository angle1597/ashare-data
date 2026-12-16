#!/usr/bin/env python3
"""5669 巨潮B独有事件正文生效日实证: 5664 B独有(风险提示分类独有,A漏检)非锚点7条抽正文核公告日vs生效日。
7条清单抄5664 output/report(B独有8条减600053 2026-04-29已知锚点):
600715 2012-05-25 id61044260 / 2012-08-29 id61497444 / 2015-01-29 id1200588248 / 2016-03-11 id1202036918
600145 2010-04-30 id57900825 / 2012-08-28 id61491831 ; 600209 2018-04-23 id1204683226
方法沿5659: 正文PDF静态路径 static.cninfo.com.cn/finalpage/<公告日>/<announcementId>.PDF,
requests取+系统pdftotext抽, 找停牌/复牌/起始日/简称变更句式; 抽不到写未核实不编。
不重查akshare分类(5664已查, 克制调用); 每份间隔>=1.2s, 共<=7份;
403/429/限流/连接失败立停不重试不绕过。只读: 不回填不解冻不入账不推仓库。formal_pass=0。
可复跑: cd ~/workspace/5669_task && python3 run.py > output.txt
(系统python无requests时自动re-exec ~/workspace/.venv-realtime/bin/python)"""
import os, sys, time, re, subprocess, datetime
try:
    import requests  # noqa
except ImportError:
    venv_py = os.path.expanduser("~/workspace/.venv-realtime/bin/python")
    if os.path.exists(venv_py) and ".venv-realtime" not in sys.executable:
        os.execv(venv_py, [venv_py, os.path.abspath(__file__)] + sys.argv[1:])
    print("IMPORT_FAIL requests未装且无.venv-realtime 未核实 formal_pass=0"); sys.exit(0)
import requests

# code, 公告日(5664), announcementId, 简称(5664), 标题(5664,去空格)
EVENTS = [
    ("600715", "2012-05-25", "61044260", "*ST松辽", "关于撤销退市风险警示特别处理的公告"),
    ("600715", "2012-08-29", "61497444", "ST松辽", "关于股票交易撤销其他风险警示的公告"),
    ("600715", "2015-01-29", "1200588248", "松辽汽车", "股票实施退市风险警示公告"),
    ("600715", "2016-03-11", "1202036918", "*ST松辽", "关于公司股票撤销退市风险警示的公告"),
    ("600145", "2010-04-30", "57900825", "四维控股", "关于股票被实施退市风险警示公告"),
    ("600145", "2012-08-28", "61491831", "ST国创", "关于撤消股票交易其他风险警示的公告"),
    ("600209", "2018-04-23", "1204683226", "罗顿发展", "关于公司股票被实施退市风险警示的公告"),
]
STOP_MARKERS = ("403", "429", "RateLimit", "限流", "ConnectionError", "ConnectTimeout",
                "ReadTimeout", "Connection reset", "Connection refused",
                "RemoteDisconnected", "NameResolutionError", "Max retries exceeded", "ProxyError")
stopped = ""; hit403_429 = 0; pdf_calls = pdf_ok = 0; _last = [0.0]
DATE_RE = re.compile(r"20\d\d\s*年\s*\d{1,2}\s*月\s*\d{1,2}\s*日")
KEY_LINES = ("停牌", "复牌", "简称", "生效", "变更为", "起始日", "涨跌幅", "仍为", "继续被实施")
PRIORITY = ("起始日", "停牌日期为", "复牌", "变更为", "仍为", "自20", "停牌一天", "停牌一日")

def pace():
    gap = time.time() - _last[0]
    if _last[0] and gap < 1.2: time.sleep(1.2 - gap)
    _last[0] = time.time()

def fetch_pdf_text(ann_date, ann_id):
    global stopped, hit403_429, pdf_calls, pdf_ok
    url = f"http://static.cninfo.com.cn/finalpage/{ann_date}/{ann_id}.PDF"
    print(f"  pdf_url(5659静态路径法): {url}")
    if stopped:
        print(f"  pdf skip (已立停: {stopped})"); return None
    pace(); pdf_calls += 1
    try:
        r = requests.get(url, timeout=30, headers={"User-Agent": "Mozilla/5.0 (research; read-only)"})
    except Exception as e:
        msg = f"{type(e).__name__}: {e}"[:200]
        print(f"  pdf FAIL {msg}")
        if any(m in msg for m in ("403", "429", "RateLimit", "限流")): hit403_429 += 1
        if any(m in msg for m in STOP_MARKERS):
            stopped = f"pdf {msg[:120]}"; print(f"STOP 立停不重试不绕过: {stopped}")
        return None
    print(f"  pdf http={r.status_code} type={r.headers.get('Content-Type','?')[:40]} bytes={len(r.content)}")
    if r.status_code in (403, 429):
        hit403_429 += 1; stopped = f"pdf http={r.status_code} {url[:80]}"
        print(f"STOP 403/429立停不重试不绕过: {stopped}"); return None
    if r.status_code != 200 or not r.content.startswith(b"%PDF"):
        print("  pdf 非PDF正文/状态异常, 正文未抽(未核实)"); return None
    try:
        p = subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", "-", "-"],
                           input=r.content, capture_output=True, timeout=60)
        text = p.stdout.decode("utf-8", "replace")
    except Exception as e:
        print(f"  pdftotext FAIL {type(e).__name__}: {e} 正文未抽(未核实)"); return None
    if len(text.strip()) < 50:
        print(f"  pdftotext 抽得{len(text.strip())}字, 正文未抽(未核实)"); return None
    pdf_ok += 1; print(f"  pdftotext OK chars={len(text)}")
    return text

print("events=7 source=5664 B独有非锚点(B独有8条减600053 2026-04-29锚点) method=5659静态PDF+pdftotext")
print("note=不重查akshare分类; 公告日/id/标题抄5664 output.txt")
results = []
for code, ann, ann_id, short, title in EVENTS:
    wd = datetime.date.fromisoformat(ann).strftime("%A")
    print(f"\n事件 {code} 公告日={ann}({wd}) id={ann_id} 简称(5664)={short}")
    print(f"  标题(5664): {title}")
    text = fetch_pdf_text(ann, ann_id)
    if text is None:
        print("  正文未抽/未核实: 生效日未核实, 不以公告日冒充")
        results.append((code, ann, ann_id, "未抽")); continue
    lines, seen = [], set()
    for ln in text.splitlines():
        s = re.sub(r"\s+", "", ln)
        if len(s) < 6 or s in seen: continue
        if any(k in s for k in KEY_LINES):
            seen.add(s); lines.append(s)
    lines.sort(key=lambda s: 0 if any(p in s for p in PRIORITY) else 1)
    for s in lines[:20]:
        print(f"  正文| {s[:220]}")
    if len(lines) > 20:
        print(f"  正文| ...(余{len(lines)-20}行关键词行截断)")
    eff = []
    for s in lines:
        if any(k in s for k in ("停牌", "复牌", "简称", "生效", "起始日", "变更为")):
            eff += [re.sub(r"\s+", "", d) for d in DATE_RE.findall(s)]
    eff = sorted(set(eff))
    print(f"  正文停牌/复牌/简称/生效语境日期={eff or '无(未核实)'}")
    # 结构化抽取(只报正文原样命中, 无命中=未核实)
    flat = re.sub(r"\s+", "", text)
    pats = {
        "停牌日期为": r"停牌日期为(20\d\d年\d{1,2}月\d{1,2}日)",
        "起始日": r"(?:实施|撤销|撤消)[^。；]{0,20}起始日[：:]?(20\d\d年\d{1,2}月\d{1,2}日)",
        "起始日为": r"起始日为(20\d\d年\d{1,2}月\d{1,2}日)",
        "自X起实施/撤销": r"自(20\d\d年\d{1,2}月\d{1,2}日)起[^。；]{0,30}(?:实施|撤销|撤消|实行)",
        "简称变更": r"简称由[“\"]([^”\"]+)[”\"]变更为[“\"]([^”\"]+)[”\"]",
        "简称变更为": r"简称(?:将)?变更为[“\"]([^”\"]+)[”\"]",
        "实施后简称": r"(?:实施|撤销)后[^。；]{0,10}简称为[“\"]?([^，。；”\"]+)",
        "简称仍为": r"简称仍为[“\"]([^”\"]+)[”\"]",
        "复牌日": r"复牌日[期为：:]?(20\d\d年\d{1,2}月\d{1,2}日)",
    }
    hits = {}
    for name, pat in pats.items():
        m = re.findall(pat, flat)
        if m: hits[name] = m[:3]
    print(f"  结构化命中={hits if hits else '无(句式未覆盖, 以正文行原样为准, 生效日未核实)'}")
    results.append((code, ann, ann_id, f"抽取OK eff_dates={eff} hits={list(hits)}"))

print("\n== 汇总 ==")
for code, ann, ann_id, st in results:
    print(f"{code} {ann} id={ann_id} {st}")
print(f"pdf_calls={pdf_calls} pdf_ok={pdf_ok} hit403_429={hit403_429} stopped={stopped or '无'}")
print("snapshot_backfill=0 unfreeze=0 paper_HOLD=0/30 formal_pass=0")
print("conclusion=见report.md(只抽正文核对不回填不解冻 formal_pass=0)")

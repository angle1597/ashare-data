#!/usr/bin/env python3
"""5679 巨潮生效日抽取样本外小闭环: 5674抽取器模式冻结不改, 新抽5只未用沪市样本正文验命中/误抽。

选样(句式未知时定死, 防手挑): 本地data-3y主板日线(2023-12-12..2026-12-11文件)中
沪市60xxxx、排除已用600053/600079/600715/600145/600209、isST有翻转的136只,
按代码升序取首翻转, 步长27取前5只: 600070/600277/600543/600823/603389。
本地isST翻转日只作选样锚点(生成口径未核实), 不作生效日真值。
每只: 巨潮双分类(特别处理和退市+风险提示, 沿5664)检索20230101..20261217,
标题规则(5664: 含实施|撤销|实行|撤消且含风险警示|特别处理, 不含可能/申请/提示/继续被实施)
候选中先取公告日<=本地翻转日且距翻转日<=15自然日的最近一条;
首跑实测3/5锚点附近无事件(本地isST翻转日与公告事件不对齐, 见report), 故预设备选:
锚点无候选时, 在标题规则候选中再排除进展/解决措施/更正/叠加(非新翻转公告),
取公告日最新一条正文验抽取; 仍无=如实记未定位, 不换样本。备选事件句式在选定前未看。
正文: 5659静态路径 static.cninfo.com.cn/finalpage/<公告日>/<announcementId>.PDF + pdftotext全文。
抽取器: 5674 PATTERNS逐字冻结(P1/P1b/P2/P3优先级不变), 仅预处理去全部空白(pdftotext断行),
在全文上抽(5674只验关键词行摘录, 本项更严)。人工生效日=读正文关键词行判读后内嵌TRUTH,
与抽取结果比对计命中/误抽/未抽; TRUTH为空时只打印抽取与正文行, 判读未核实。
403/429/限流/连接失败立停不重试不绕过; 间隔>=1.2s; 单调用90s超时。
只读: 不回填isST、不解冻HOLD、不入账、不推仓库。formal_pass=0。
可复跑: cd ~/workspace/goals/goal-4/hidden_files/helper-0727-1217/5679_task && python3 run.py > output.txt
(系统python无akshare时自动re-exec ~/workspace/.venv-realtime/bin/python)"""
import os, sys, signal, time, re, subprocess, datetime
try:
    import akshare  # noqa
except ImportError:
    venv_py = os.path.expanduser("~/workspace/.venv-realtime/bin/python")
    if os.path.exists(venv_py) and ".venv-realtime" not in sys.executable:
        os.execv(venv_py, [venv_py, os.path.abspath(__file__)] + sys.argv[1:])
    print("IMPORT_FAIL akshare未装且无.venv-realtime 未核实 formal_pass=0"); sys.exit(0)
import akshare as ak
import requests

# code, 本地isST首翻转日(选样锚点), 翻转方向
SAMPLES = [
    ("600070", "2025-04-30", "1->0"),
    ("600277", "2024-05-06", "0->1"),
    ("600543", "2024-07-08", "1->0"),
    ("600823", "2024-06-14", "1->0"),
    ("603389", "2025-05-06", "0->1"),
]
USED = {"600053", "600079", "600715", "600145", "600209"}
assert not (set(c for c, _, _ in SAMPLES) & USED)
CATS = ["特别处理和退市", "风险提示"]
START, END = "20230101", "20261217"
# 人工生效日(读正文关键词行判读; 判读依据见report.md逐条)
TRUTH = {
    "600070": ("2023-05-04", "正文:实施其他风险警示的起始日:2023年5月4日;4月28日停牌1天,于5月4日起实施;简称浙江富润->ST富润"),
    "600277": ("2024-05-06", "正文:实施其他风险警示的起始日:2024年5月6日;4月30日停牌,5月6日起实施;简称亿利洁能->ST亿利"),
    "600543": ("2026-04-27", "正文:实施退市风险警示的起始日:2026年4月27日;4月24日停牌,4月27日复牌并实施;简称莫高股份->*ST莫高"),
    "600823": ("2024-05-06", "正文:实施起始日为2024年5月6日,5月6日复牌/起实施,简称ST世茂->*ST世茂;注正文一处写起始日为2024年4月30日(=停牌日)与摘要/复牌句矛盾,按复牌实施日判读,该处疑笔误未核实"),
    "603389": ("2025-05-06", "正文:实施风险警示的起始日:2025年5月6日;4月30日停牌,5月6日复牌并实施;简称亚振家居->*ST亚振"),
}
STOP_MARKERS = ("403", "429", "RateLimit", "限流", "ConnectionError", "ConnectTimeout",
                "ReadTimeout", "Connection reset", "Connection refused",
                "RemoteDisconnected", "NameResolutionError", "Max retries exceeded",
                "ProxyError", "JSONDecodeError")
stopped = ""; hit403_429 = 0; ak_calls = ak_ok = pdf_calls = pdf_ok = 0; _last = [0.0]

# ===== 5674抽取器模式冻结: 以下PATTERNS逐字抄5674 run.py, 不改 =====
DATE = r"(20\d\d)年(\d{1,2})月(\d{1,2})日"
PATTERNS = [
    ("P1_起始日", re.compile(r"(?:实施|撤销|撤消|实行)[^。；]{0,24}起始日[：:]?" + DATE)),
    ("P1b_起始日为", re.compile(r"起始日为" + DATE)),
    ("P2_从DATE起撤销实行", re.compile(r"从" + DATE + r"起[^。；]{0,20}(?:撤销|撤消|实行|实施)")),
    ("P3_复牌日简称变更", re.compile(DATE + r"复牌[^。；]{0,20}简称由")),
]
def extract(text, patterns):
    for name, rx in patterns:
        m = rx.search(text)
        if m:
            y, mo, d = m.groups()
            return f"{int(y):04d}-{int(mo):02d}-{int(d):02d}", name
    return None, None
# ===== 冻结结束 =====

class Timeout(Exception): pass
def _alarm(sig, frm): raise Timeout("单调用90s超时")
def pace():
    gap = time.time() - _last[0]
    if _last[0] and gap < 1.2: time.sleep(1.2 - gap)
    _last[0] = time.time()

def cninfo(code, cat):
    global stopped, hit403_429, ak_calls, ak_ok
    label = f"cninfo({code},category={cat},keyword=无,{START}..{END})"
    if stopped:
        print(f"skip {label} (已立停: {stopped})"); return None
    pace(); ak_calls += 1; t0 = time.time()
    signal.signal(signal.SIGALRM, _alarm); signal.alarm(90)
    try:
        df = ak.stock_zh_a_disclosure_report_cninfo(
            symbol=code, market="沪深京", keyword="", category=cat,
            start_date=START, end_date=END)
    except Exception as e:
        signal.alarm(0); msg = f"{type(e).__name__}: {e}"[:300]
        print(f"FAIL {label} {msg} elapsed={time.time()-t0:.1f}s")
        if any(m in msg for m in ("403", "429", "RateLimit", "限流")): hit403_429 += 1
        if any(m in msg for m in STOP_MARKERS):
            stopped = f"{label} {msg[:120]}"
            print(f"STOP 403/429/限流/连接失败立停不重试不绕过: {stopped}")
        return None
    signal.alarm(0); ak_ok += 1
    print(f"OK {label} rows={0 if df is None else len(df)} elapsed={time.time()-t0:.1f}s")
    return df

def is_event(title):
    return (any(k in title for k in ("实施", "撤销", "实行", "撤消"))
            and any(k in title for k in ("风险警示", "特别处理"))
            and not any(k in title for k in ("可能", "申请", "提示", "继续被实施")))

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

KEY_LINES = ("停牌", "复牌", "简称", "生效", "变更为", "起始日", "涨跌幅", "仍为", "继续被实施")
PRIORITY = ("起始日", "停牌日期为", "复牌", "变更为", "仍为", "自20", "停牌一天", "停牌一日")

print(f"akshare_version={ak.__version__} samples={[c for c,_,_ in SAMPLES]} range={START}..{END}")
print("选样=本地isST翻转136只(沪市60xxxx排除已用5只)代码升序步长27前5只, 句式未知时定死; 本地翻转日仅选样锚点非真值")
print("抽取器=5674 PATTERNS逐字冻结(P1/P1b/P2/P3), 全文去空白后抽; 人工生效日读正文行判读(TRUTH)")
results = []
for code, flip, direction in SAMPLES:
    flip_d = datetime.date.fromisoformat(flip)
    print(f"\n样本 {code} 本地isST首翻转={flip}({direction})")
    cand = {}
    for cat in CATS:
        df = cninfo(code, cat)
        if df is None or len(df) == 0: continue
        for _, r in df.iterrows():
            title = re.sub(r"\s+", "", re.sub(r"<[^>]+>", "", str(r.get("公告标题", ""))))
            date10 = str(r.get("公告时间", ""))[:10]
            m = re.search(r"announcementId=(\d+)", str(r.get("公告链接", "")))
            if not m or not is_event(title): continue
            try: ann_d = datetime.date.fromisoformat(date10)
            except ValueError: continue
            cand[m.group(1)] = (date10, title, str(r.get("简称", "")), cat, (flip_d - ann_d).days)
    near = {k: v for k, v in cand.items() if 0 <= v[4] <= 15}
    print(f"  标题规则事件候选={len(cand)} 其中公告日在翻转日前0..15天={len(near)}")
    for k, v in sorted(cand.items(), key=lambda kv: kv[1][0]):
        print(f"  CAND {v[0]} 距翻转{v[4]}天 | {v[2]} | {v[1][:80]} | {v[3]} | id={k}")
    stage = "锚点"
    if not near:
        fb = {k: v for k, v in cand.items()
              if not any(x in v[1] for x in ("进展", "解决措施", "更正", "叠加"))}
        print(f"  锚点附近无事件, 备选(排除进展/解决措施/更正/叠加后最新一条)候选={len(fb)}")
        if not fb:
            print("  未定位事件公告(未核实, 不换样本不冒充)")
            results.append((code, None, None, None, "未定位")); continue
        near, stage = fb, "备选最新"
    ann_id, (ann, title, short, cat, gap) = max(near.items(), key=lambda kv: kv[1][0])
    print(f"  选定事件[{stage}] 公告日={ann} 距翻转{gap}天 简称={short} 分类={cat} id={ann_id}")
    print(f"  标题: {title}")
    text = fetch_pdf_text(ann, ann_id)
    if text is None:
        print("  正文未抽/未核实")
        results.append((code, ann, ann_id, None, "正文未抽")); continue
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
    flat = re.sub(r"\s+", "", text)
    got, pat = extract(flat, PATTERNS)
    truth, basis = TRUTH.get(code, (None, "未判读"))
    if truth is None:
        verdict = "未核实(TRUTH未判读)"
    elif got == truth:
        verdict = "命中"
    elif got is None:
        verdict = "未抽(漏抽)"
    else:
        verdict = "误抽"
    print(f"  抽取生效日={got} 模式={pat} 人工生效日={truth} 判读依据={basis} 判定={verdict}")
    results.append((code, ann, ann_id, got, verdict))

print("\n== 汇总 ==")
for code, ann, ann_id, got, verdict in results:
    print(f"{code} 公告日={ann} id={ann_id} 抽取={got} 判定={verdict}")
n_hit = sum(1 for r in results if r[4] == "命中")
n_mis = sum(1 for r in results if r[4] == "误抽")
n_miss = sum(1 for r in results if r[4] == "未抽(漏抽)")
n_un = sum(1 for r in results if r[4] not in ("命中", "误抽", "未抽(漏抽)"))
print(f"命中={n_hit}/5 误抽={n_mis}/5 未抽={n_miss}/5 未核实={n_un}/5")
print(f"ak_calls={ak_calls} ak_ok={ak_ok} pdf_calls={pdf_calls} pdf_ok={pdf_ok} hit403_429={hit403_429} stopped={stopped or '无'}")
print("snapshot_backfill=0 unfreeze=0 paper_HOLD=0/30 formal_pass=0")
print("conclusion=见report.md(样本外小闭环只验抽取不回填不解冻 formal_pass=0)")

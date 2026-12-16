#!/usr/bin/env python3
"""5684 巨潮P2/P3与撤销句式样本外小闭环: 5679未验句式新抽未用沪市样本验命中/误抽。

5679样本外5/5全为2023-2026现代实施戴帽(P1x4+P1bx1), P2(从DATE起撤销实行)/
P3(复牌日+简称由)老句式与撤销摘帽句式样本外0触发未验。本项专抽撤销类:
老年代2012-2013(P2/P3实见年代,5669)+现代2023-2026撤销, 各3只未用沪市。
选样(句式未知时定死,防手挑): 巨潮全市场(symbol="")关键词"撤销"双分类
(特别处理和退市+风险提示,沿5679/5664)检索; 过滤沪市60xxxx、排除已用
{600053,600079,600715,600145,600209(5674),600070,600277,600543,600823,603389(5679)}、
标题含撤销/撤消且含风险警示/特别处理、不含申请/可能/提示/进展/更正/继续/叠加;
每只取最早一条事件, 代码升序后取下标0,n//3,2n//3三只(两年代间代码亦不重叠,
现代组先排除老组已选)。标题在选定前可见(检索必需), 正文句式选定前未看。
正文: 5659静态路径 static.cninfo.com.cn/finalpage/<公告日>/<announcementId>.PDF + pdftotext全文。
抽取器: 5674 PATTERNS逐字冻结(P1/P1b/P2/P3优先级不变), 全文去空白后抽;
另逐模式单独报告命中(诊断P2/P3是否触发, 不改冻结优先级判定)。
人工生效日=读正文关键词行判读后内嵌TRUTH(按announcementId), 与抽取比对命中/误抽/未抽。
403/429/限流/连接失败立停不重试不绕过; 间隔>=1.2s; 单调用90s超时。
只读: 不回填isST、不解冻HOLD、不入账、不推仓库。formal_pass=0。
可复跑: cd ~/workspace/goals/goal-4/hidden_files/helper-0727-1217/5684_task && python3 run.py > output.txt
(系统python无akshare时自动re-exec ~/workspace/.venv-realtime/bin/python)"""
import os, sys, signal, time, re, subprocess
try:
    import akshare  # noqa
except ImportError:
    venv_py = os.path.expanduser("~/workspace/.venv-realtime/bin/python")
    if os.path.exists(venv_py) and ".venv-realtime" not in sys.executable:
        os.execv(venv_py, [venv_py, os.path.abspath(__file__)] + sys.argv[1:])
    print("IMPORT_FAIL akshare未装且无.venv-realtime 未核实 formal_pass=0"); sys.exit(0)
import akshare as ak
import requests

USED = {"600053", "600079", "600715", "600145", "600209",
        "600070", "600277", "600543", "600823", "603389"}
ERAS = [("老年代撤销2012-2013", "20120101", "20131231"),
        ("现代撤销2023-2026", "20230101", "20261217")]
CATS = ["特别处理和退市", "风险提示"]
# 人工生效日(读正文关键词行判读; 判读依据见report.md逐条) key=announcementId
TRUTH = {
    "61520233": ("2012-09-04", "正文:停牌一天,2012年9月4日复牌,简称由ST中达变更为中达股份,涨跌幅恢复10%;注历史句自2012年6月12日起撤销退市风险警示并实施其他特别处理(ST中达)为上一事件干扰"),
    "62335731": ("2013-04-10", "正文:2013年4月9日继续停牌一天,4月10日复牌,简称由*ST新农变更为新农开发"),
    "60601455": ("2012-03-01", "正文:公司股票自2012年3月1日起撤销其他特别处理,简称变更为辽源得亨,涨跌幅由5%恢复10%(自DATE起句式,5674未纳入)"),
    "1220416877": ("2024-06-24", "正文:撤销其他风险警示的起始日:2024年6月24日;6月21日停牌,6月24日起复牌并撤销,简称ST澄星->澄星股份"),
    "1217293076": ("2023-07-17", "正文:撤销其他风险警示的起始日:2023年7月17日;7月14日停牌,7月17日复牌并撤销,简称ST龙净->龙净环保"),
    "1225378259": ("2026-06-23", "正文:撤销退市风险警示及其他风险警示的起始日:2026年6月23日;6月22日停牌,6月23日起复牌并撤销,简称*ST新潮->新潮能源"),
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

def cninfo(cat, start, end):
    global stopped, hit403_429, ak_calls, ak_ok
    label = f"cninfo(symbol=全市场,category={cat},keyword=撤销,{start}..{end})"
    if stopped:
        print(f"skip {label} (已立停: {stopped})"); return None
    pace(); ak_calls += 1; t0 = time.time()
    signal.signal(signal.SIGALRM, _alarm); signal.alarm(90)
    try:
        df = ak.stock_zh_a_disclosure_report_cninfo(
            symbol="", market="沪深京", keyword="撤销", category=cat,
            start_date=start, end_date=end)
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

def is_revoke_event(title):
    return (any(k in title for k in ("撤销", "撤消"))
            and any(k in title for k in ("风险警示", "特别处理"))
            and not any(k in title for k in ("申请", "可能", "提示", "进展", "更正", "继续", "叠加")))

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

KEY_LINES = ("停牌", "复牌", "简称", "生效", "变更为", "起始日", "涨跌幅", "仍为", "撤销", "撤消")
PRIORITY = ("起始日", "停牌日期为", "复牌", "变更为", "仍为", "自20", "停牌一天", "停牌一日", "从20")

print(f"akshare_version={ak.__version__} eras={ERAS} used_excluded={sorted(USED)}")
print("选样=全市场关键词撤销双分类检索, 沪市60xxxx排除已用10只, 标题撤销事件规则, 每只最早一条, 代码升序取下标0,n//3,2n//3; 正文句式选定前未看")
print("抽取器=5674 PATTERNS逐字冻结(P1/P1b/P2/P3), 全文去空白后抽; 人工生效日读正文行判读(TRUTH)")
results = []; picked_codes = set()
for era, start, end in ERAS:
    cand = {}
    for cat in CATS:
        df = cninfo(cat, start, end)
        if df is None or len(df) == 0: continue
        for _, r in df.iterrows():
            code = str(r.get("代码", ""))[:6]
            title = re.sub(r"\s+", "", re.sub(r"<[^>]+>", "", str(r.get("公告标题", ""))))
            date10 = str(r.get("公告时间", ""))[:10]
            m = re.search(r"announcementId=(\d+)", str(r.get("公告链接", "")))
            if not m or not code.startswith("60") or code in USED or code in picked_codes:
                continue
            if not is_revoke_event(title):
                continue
            cand[m.group(1)] = (code, date10, title, str(r.get("简称", "")), cat)
    by_code = {}
    for ann_id, v in cand.items():
        if v[0] not in by_code or v[1] < by_code[v[0]][1][1]:
            by_code[v[0]] = (ann_id, v)
    codes = sorted(by_code)
    n = len(codes)
    idx = [0, n // 3, 2 * n // 3] if n >= 3 else list(range(n))
    sel = [codes[i] for i in idx]
    print(f"\n[{era}] 标题规则撤销事件候选={len(cand)}条 独立沪市未用代码={n}只 选定下标={idx} 代码={sel}")
    if n < 3:
        print(f"  合格样本不足3只(n={n}), 如实记录不冒充不换规则")
    for code in sel:
        picked_codes.add(code)
        ann_id, (_, ann, title, short, cat) = by_code[code]
        print(f"\n样本[{era}] {code} 公告日={ann} 简称={short} 分类={cat} id={ann_id}")
        print(f"  标题: {title}")
        text = fetch_pdf_text(ann, ann_id)
        if text is None:
            print("  正文未抽/未核实")
            results.append((era, code, ann, ann_id, None, None, "正文未抽")); continue
        lines, seen = [], set()
        for ln in text.splitlines():
            s = re.sub(r"\s+", "", ln)
            if len(s) < 6 or s in seen: continue
            if any(k in s for k in KEY_LINES):
                seen.add(s); lines.append(s)
        lines.sort(key=lambda s: 0 if any(p in s for p in PRIORITY) else 1)
        for s in lines[:24]:
            print(f"  正文| {s[:220]}")
        if len(lines) > 24:
            print(f"  正文| ...(余{len(lines)-24}行关键词行截断)")
        flat = re.sub(r"\s+", "", text)
        got, pat = extract(flat, PATTERNS)
        per = []
        for name, rx in PATTERNS:
            g, _ = extract(flat, [(name, rx)])
            per.append(f"{name}={g}")
        print(f"  逐模式单独命中(诊断): {' '.join(per)}")
        truth, basis = TRUTH.get(ann_id, (None, "未判读"))
        if truth is None:
            verdict = "未核实(TRUTH未判读)"
        elif got == truth:
            verdict = "命中"
        elif got is None:
            verdict = "未抽(漏抽)"
        else:
            verdict = "误抽"
        print(f"  抽取生效日={got} 模式={pat} 人工生效日={truth} 判读依据={basis} 判定={verdict}")
        results.append((era, code, ann, ann_id, got, pat, verdict))

print("\n== 汇总 ==")
for era, code, ann, ann_id, got, pat, verdict in results:
    print(f"[{era}] {code} 公告日={ann} id={ann_id} 抽取={got} 模式={pat} 判定={verdict}")
tot = len(results)
n_hit = sum(1 for r in results if r[6] == "命中")
n_mis = sum(1 for r in results if r[6] == "误抽")
n_miss = sum(1 for r in results if r[6] == "未抽(漏抽)")
n_un = tot - n_hit - n_mis - n_miss
print(f"命中={n_hit}/{tot} 误抽={n_mis}/{tot} 未抽={n_miss}/{tot} 未核实={n_un}/{tot}")
from collections import Counter
print(f"命中模式分布={dict(Counter(r[5] for r in results if r[6]=='命中'))}")
print(f"ak_calls={ak_calls} ak_ok={ak_ok} pdf_calls={pdf_calls} pdf_ok={pdf_ok} hit403_429={hit403_429} stopped={stopped or '无'}")
print("snapshot_backfill=0 unfreeze=0 paper_HOLD=0/30 formal_pass=0")
print("conclusion=见report.md(P2/P3与撤销句式样本外小闭环只验抽取不回填不解冻 formal_pass=0)")

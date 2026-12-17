#!/usr/bin/env python3
"""5699 巨潮现代级别变更起始日句式样本外小闭环。
前置5694: 沪市主板级别变更标题候选42条,最新7只不同代码(603398/603789/600165/
603007/600136/600671/603030)正文现代句式「撤销退市风险警示并(继续)实施其他
风险警示的起始日:DATE」7/7,P2严格0/7、宽式7/7但每份2-6处必误抽。
本项样本外: 同一候选口径(关键词「撤销退市风险警示并实施其他风险警示」
2018-01-01..2026-12-17,沪市主板600/601/603/605,标题含撤销退市+(实施|实行)
其他,剔申请/进展/可能/提示),避开5694的7只代码,按公告日降序取下一批7只
不同代码(未用样本),抽正文验现代起始日句式命中/误抽。
审计口径(只审计不改模式不回填):
 MODERN=撤销退市风险警示(?:并|及)?(?:继续)?(?:被)?(?:实施|实行)?(?:其他风险警示)?的?起始日[:：]?(DATE)
   --5694实证句式族(含603789「撤销退市风险警示的起始日」无其他段变体)
 BROAD_START=起始日[:：]?(DATE)  --无锚宽式,数 distinct 日期看误抽候选(含停牌起始日等)
 P2_LOOSE=撤销退市风险警示[^。；]{0,60}(继续)?(被)?(实行|实施)其他风险警示 (对照,5694口径)
命中判定: MODERN命中>=1且distinct日期==1且该日>公告日; 误抽判定: MODERN
distinct>1或命中日<=公告日。另交叉核对复牌语境日期与简称*ST->ST变更行;
对不上/抽不到写未核实不编。交易日历未本地核实,仅报自然日差与星期。
正文PDF沿5659静态路径 static.cninfo.com.cn/finalpage/<公告日>/<id>.PDF +
pdftotext,间隔>=1.2s,共<=7份;403/429/限流/连接失败立停不重试不绕过。
formal_pass=0。可复跑: cd ~/workspace/5699_task && python3 run.py > output.txt
(系统python无akshare/requests时自动re-exec ~/workspace/.venv-realtime/bin/python)"""
import os, sys, time, re, subprocess, datetime, signal
try:
    import akshare, requests  # noqa
except ImportError:
    venv_py = os.path.expanduser("~/workspace/.venv-realtime/bin/python")
    if os.path.exists(venv_py) and ".venv-realtime" not in sys.executable:
        os.execv(venv_py, [venv_py, os.path.abspath(__file__)] + sys.argv[1:])
    print("IMPORT_FAIL akshare/requests未装且无.venv-realtime 未核实 formal_pass=0"); sys.exit(0)
import akshare as ak, requests

KW = "撤销退市风险警示并实施其他风险警示"
START, END = "20180101", "20261217"
EXCLUDE_5694 = {"603398", "603789", "600165", "603007", "600136", "600671", "603030"}
STOP_MARKERS = ("403", "429", "RateLimit", "限流", "ConnectionError", "ConnectTimeout",
                "ReadTimeout", "Connection reset", "Connection refused",
                "RemoteDisconnected", "NameResolutionError", "Max retries exceeded", "ProxyError")
stopped = ""; hit403_429 = 0; pdf_calls = pdf_ok = 0; _last = [0.0]
DATE = r"20\d\d年\d{1,2}月\d{1,2}日"
MODERN = re.compile(r"撤销退市风险警示(?:并|及)?(?:继续)?(?:被)?(?:实施|实行)?(?:其他风险警示)?的?起始日[：:]?(" + DATE + r")")
BROAD_START = re.compile(r"起始日[：:]?(" + DATE + r")")
P2_LOOSE = re.compile(r"撤销退市风险警示[^。；]{0,60}(?:继续)?(?:被)?(?:实行|实施)其他风险警示")
RESUME_RE = re.compile(r"(" + DATE + r")起?复牌|复牌日[：为]?(" + DATE + r")")
SHORT_RE = re.compile(r"(?:证券简称|股票简称|简称)(?:由)?[“\"]([^”\"]+)[”\"]变更为[“\"]([^”\"]+)[”\"]|简称(?:将)?变更为[“\"]([^”\"]+)[”\"]")

class Timeout(Exception): pass
def _alarm(s, f): raise Timeout("单调用120s超时")
def pace():
    gap = time.time() - _last[0]
    if _last[0] and gap < 1.2: time.sleep(1.2 - gap)
    _last[0] = time.time()
def to_date(s):
    m = re.match(r"(20\d\d)年(\d{1,2})月(\d{1,2})日", s)
    return datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3))) if m else None

print(f"akshare_version={ak.__version__} keyword={KW} range={START}..{END}")
print(f"exclude_5694={sorted(EXCLUDE_5694)} note=样本外新抽未用沪市级别变更,只审计不改模式不回填")
signal.signal(signal.SIGALRM, _alarm); signal.alarm(120)
try:
    df = ak.stock_zh_a_disclosure_report_cninfo(symbol="", market="沪深京", keyword=KW,
                                                 category="", start_date=START, end_date=END)
    signal.alarm(0)
except Exception as e:
    signal.alarm(0); msg = f"{type(e).__name__}: {e}"[:300]
    print(f"FAIL cninfo_keyword {msg}")
    if any(m in msg for m in ("403", "429", "RateLimit", "限流")): hit403_429 += 1
    print(f"STOP 立停不重试不绕过 hit403_429={hit403_429} formal_pass=0"); sys.exit(0)
print(f"cninfo_keyword rows={len(df)} cols={list(df.columns)}")
rows = []
for _, r in df.iterrows():
    code = str(r["代码"]).strip(); title = re.sub(r"</?em>", "", str(r["公告标题"]))
    date = str(r["公告时间"])[:10]
    m = re.search(r"announcementId=(\d+)", str(r["公告链接"]))
    if not re.match(r"^(600|601|603|605)\d{3}$", code): continue
    if any(k in title for k in ("申请", "进展", "可能", "提示")): continue
    if not ("撤销退市风险警示" in title and re.search(r"(实施|实行)其他风险警示", title)): continue
    rows.append((date, code, str(r["简称"]).strip(), title, m.group(1) if m else ""))
rows.sort(reverse=True)
print(f"沪市主板级别变更标题候选(剔申请/进展/可能/提示)={len(rows)}")
seen, picked = set(EXCLUDE_5694), []
for row in rows:
    if row[1] in seen: continue
    seen.add(row[1]); picked.append(row)
    if len(picked) == 7: break
print(f"picked_distinct_codes={len(picked)} (避开5694的7只,公告日降序下一批7只不同代码)")
for d, c, s, t, i in picked:
    print(f"  PICK {c} {d} {s} id={i} | {t[:80]}")

results = []
for date, code, short, title, ann_id in picked:
    ann = datetime.date.fromisoformat(date)
    print(f"\n事件 {code} 公告日={date}({ann.strftime('%A')}) id={ann_id} 简称={short}")
    print(f"  标题: {title[:100]}")
    if stopped:
        print(f"  pdf skip (已立停: {stopped}) 正文未核实"); results.append((code, date, "立停未抽")); continue
    url = f"http://static.cninfo.com.cn/finalpage/{date}/{ann_id}.PDF"
    print(f"  pdf_url(5659静态路径法): {url}")
    pace(); pdf_calls += 1
    try:
        r = requests.get(url, timeout=30, headers={"User-Agent": "Mozilla/5.0 (research; read-only)"})
    except Exception as e:
        msg = f"{type(e).__name__}: {e}"[:200]; print(f"  pdf FAIL {msg}")
        if any(m in msg for m in ("403", "429", "RateLimit", "限流")): hit403_429 += 1
        if any(m in msg for m in STOP_MARKERS):
            stopped = f"pdf {msg[:120]}"; print(f"STOP 立停不重试不绕过: {stopped}")
        results.append((code, date, "正文未抽未核实")); continue
    print(f"  pdf http={r.status_code} bytes={len(r.content)}")
    if r.status_code in (403, 429):
        hit403_429 += 1; stopped = f"pdf http={r.status_code}"
        print(f"STOP 403/429立停不重试不绕过: {stopped}")
        results.append((code, date, "403/429立停未抽")); continue
    if r.status_code != 200 or not r.content.startswith(b"%PDF"):
        print("  pdf 非PDF/状态异常 正文未核实"); results.append((code, date, "正文未抽未核实")); continue
    try:
        p = subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", "-", "-"],
                           input=r.content, capture_output=True, timeout=60)
        text = p.stdout.decode("utf-8", "replace")
    except Exception as e:
        print(f"  pdftotext FAIL {type(e).__name__}: {e} 未核实"); results.append((code, date, "正文未抽未核实")); continue
    if len(text.strip()) < 50:
        print(f"  pdftotext 抽得{len(text.strip())}字 未核实"); results.append((code, date, "正文未抽未核实")); continue
    pdf_ok += 1; flat = re.sub(r"\s+", "", text)
    print(f"  pdftotext OK chars={len(text)}")
    modern = MODERN.findall(flat); modern_distinct = sorted(set(modern))
    broad = sorted(set(BROAD_START.findall(flat)))
    loose_n = len(P2_LOOSE.findall(flat))
    resumes = sorted(set(a or b for a, b in RESUME_RE.findall(flat)))
    shorts = [tuple(x for x in g if x) for g in SHORT_RE.findall(flat)][:4]
    print(f"  MODERN命中={modern or '无'} distinct={modern_distinct or '无'}")
    print(f"  BROAD_START起始日distinct={broad or '无(未核实)'} P2_loose命中数={loose_n}")
    print(f"  复牌语境日期={resumes or '无(未核实)'} 简称变更命中={shorts or '无(未核实)'}")
    for s in re.split(r"(?<=。)", flat):
        if "起始日" in s and "撤销退市" in s and len(s) > 10:
            print(f"  正文| {s[:200]}")
    if not modern_distinct:
        verdict = "MODERN未命中"
    elif len(modern_distinct) > 1:
        verdict = "MODERN多distinct日期(误抽风险)"
    else:
        d0 = to_date(modern_distinct[0]); delta = (d0 - ann).days
        if d0 <= ann:
            verdict = f"MODERN命中但日期<=公告日(误抽) delta={delta}"
        else:
            agree = "与复牌语境一致" if modern_distinct[0] in resumes else ("复牌语境无此日(未核实)" if resumes else "无复牌语境可核(未核实)")
            verdict = f"MODERN命中唯一 delta自然日=+{delta} 起始日星期={d0.strftime('%A')} {agree}"
    print(f"  判定: {verdict}")
    results.append((code, date, f"{verdict} modern={modern_distinct} broad={broad} loose_n={loose_n} resumes={resumes} shorts={shorts}"))

print("\n== 汇总 ==")
for c, d, st in results: print(f"{c} {d} {st}")
n_hit = sum("MODERN命中唯一" in s for _, _, s in results)
n_multi = sum("多distinct" in s for _, _, s in results)
n_miss = sum("MODERN未命中" in s for _, _, s in results)
n_false = sum("误抽)" in s for _, _, s in results)
print(f"picked={len(picked)} pdf_calls={pdf_calls} pdf_ok={pdf_ok} MODERN命中唯一={n_hit} 多distinct={n_multi} 未命中={n_miss} 日期误抽={n_false} hit403_429={hit403_429} stopped={stopped or '无'}")
print("snapshot_backfill=0 unfreeze=0 paper_HOLD=0/30 formal_pass=0")
print("conclusion=见report.md(只审计不改模式不回填 formal_pass=0)")

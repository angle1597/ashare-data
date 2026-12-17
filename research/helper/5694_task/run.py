#!/usr/bin/env python3
"""5694 巨潮级别变更正文P2触发小闭环: 5689定位7只级别变更标题抽正文验P2触发/误抽。
前置: 5656巨潮可达/5659公告日!=生效日/5664双分类/5669 B独有7条(1条*ST->ST级别变更,
句式「从2012年5月28日起撤销退市风险警示特别处理,实行其他特别处理,简称变更为ST松辽」)/
5674多模式11/11 in-sample/5679样本外5/5 P2/P3未验/5684撤销5/6 P2仍未验/
5689 P2零触发系搜寻错位+样本小(级别变更占老入池标题9.0%)。
本地缺口(明说): 5674/5679/5684/5689_task目录本地不存在,HELPER_TODO仅有一句结论,
故5689的7只清单与5674 P2精确正则本地未核实;本项按5689结论独立复定位:
巨潮全市场关键词「撤销退市风险警示并实施其他风险警示」2018-2026检索,
筛沪市主板(600/601/603/605)、标题去<em>后含撤销退市+实施/实行其他、
剔申请/进展/可能/提示,按公告日降序取7只不同代码。
P2审计口径(重构自5669级别变更正文句式,精确正则未核实,只审计不改模式不采纳新模式):
 P2_strict=(从|自)DATE起[^。；]{0,40}撤销退市风险警示[^。；]{0,40}(实行|实施)其他
 P2_loose =撤销退市风险警示[^。；]{0,60}(继续)?(被)?(实行|实施)其他风险警示 (同句,无日期锚)
误抽核对: P2_strict抽得日期 vs 正文起始日/复牌语境日期、简称是否*ST->ST真级别变更;
抽不到/对不上写未核实不编。正文PDF沿5659静态路径+pdftotext,间隔>=1.2s,共<=7份;
403/429/限流/连接失败立停不重试不绕过。只审计: 不改模式不回填不解冻不入账不推仓库。
formal_pass=0。可复跑: cd ~/workspace/5694_task && python3 run.py > output.txt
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
STOP_MARKERS = ("403", "429", "RateLimit", "限流", "ConnectionError", "ConnectTimeout",
                "ReadTimeout", "Connection reset", "Connection refused",
                "RemoteDisconnected", "NameResolutionError", "Max retries exceeded", "ProxyError")
stopped = ""; hit403_429 = 0; pdf_calls = pdf_ok = 0; _last = [0.0]
DATE = r"20\d\d年\d{1,2}月\d{1,2}日"
P2_STRICT = re.compile(r"(?:从|自)(" + DATE + r")起[^。；]{0,40}撤销退市风险警示[^。；]{0,40}(?:实行|实施)其他")
P2_LOOSE = re.compile(r"撤销退市风险警示[^。；]{0,60}(?:继续)?(?:被)?(?:实行|实施)其他风险警示")
START_RE = re.compile(r"(?:起始日|复牌日)[：为期]?(" + DATE + r")|(" + DATE + r")[^。；]{0,20}(?:复牌|起始)")
SHORT_RE = re.compile(r"简称由[“\"]([^”\"]+)[”\"]变更为[“\"]([^”\"]+)[”\"]|简称(?:将)?变更为[“\"]([^”\"]+)[”\"]")

class Timeout(Exception): pass
def _alarm(s, f): raise Timeout("单调用120s超时")
def pace():
    gap = time.time() - _last[0]
    if _last[0] and gap < 1.2: time.sleep(1.2 - gap)
    _last[0] = time.time()

print(f"akshare_version={ak.__version__} keyword={KW} range={START}..{END}")
print("note=5674/5679/5684/5689_task本地缺失,5689的7只清单与5674 P2精确正则未核实;本项独立复定位+P2重构口径审计,不改模式")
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
seen, picked = set(), []
for row in rows:
    if row[1] in seen: continue
    seen.add(row[1]); picked.append(row)
    if len(picked) == 7: break
print(f"picked_distinct_codes={len(picked)} (公告日降序前7只不同代码)")
for d, c, s, t, i in picked:
    print(f"  PICK {c} {d} {s} id={i} | {t[:80]}")

results = []
for date, code, short, title, ann_id in picked:
    print(f"\n事件 {code} 公告日={date}({datetime.date.fromisoformat(date).strftime('%A')}) id={ann_id} 简称={short}")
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
    strict = P2_STRICT.findall(flat); loose = P2_LOOSE.findall(flat)
    starts = sorted(set(a or b for a, b in START_RE.findall(flat)))
    shorts = [tuple(x for x in g if x) for g in SHORT_RE.findall(flat)][:4]
    print(f"  P2_strict命中日期={strict or '无'} P2_loose命中数={len(loose)}")
    print(f"  正文起始日/复牌语境日期={starts or '无(未核实)'} 简称变更命中={shorts or '无(未核实)'}")
    for s in re.split(r"(?<=。)", flat):
        if "撤销退市风险警示" in s and ("其他" in s or "起始日" in s) and len(s) > 10:
            print(f"  正文| {s[:200]}")
    verdict = "P2_strict触发" if strict else ("仅P2_loose触发(无日期锚)" if loose else "P2未触发")
    agree = ""
    if strict and starts:
        agree = "日期与起始/复牌语境一致" if any(d in starts for d in strict) else "日期与起始/复牌语境不一致(疑误抽,未核实)"
    results.append((code, date, f"{verdict} strict={strict} loose_n={len(loose)} starts={starts} shorts={shorts} {agree}"))

print("\n== 汇总 ==")
for c, d, st in results: print(f"{c} {d} {st}")
n_strict = sum("P2_strict触发" in s for _, _, s in results)
n_loose_only = sum("仅P2_loose" in s for _, _, s in results)
n_none = sum("P2未触发" in s for _, _, s in results)
print(f"picked={len(picked)} pdf_calls={pdf_calls} pdf_ok={pdf_ok} P2_strict触发={n_strict} 仅loose={n_loose_only} 未触发={n_none} hit403_429={hit403_429} stopped={stopped or '无'}")
print("snapshot_backfill=0 unfreeze=0 paper_HOLD=0/30 formal_pass=0")
print("conclusion=见report.md(只审计不改模式不回填 formal_pass=0)")

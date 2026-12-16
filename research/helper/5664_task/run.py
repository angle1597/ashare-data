#!/usr/bin/env python3
"""5664 巨潮双分类沪市交叉漏检实证: 5659双分类(特别处理和退市+风险提示)对5656五只样本交叉核对漏检/重复。
样本(抄5656): 600053/600079/600715/600145/600209。方法复用5656/5659:
akshare stock_zh_a_disclosure_report_cninfo, market=沪深京, 区间20000101..20261217。
双分类纯口径: A category=特别处理和退市 keyword='' (5656原口径);
B category=风险提示 keyword='' (5659 A1为风险提示+kw风险警示, 本项去关键词测分类本身, 差异明记)。
交叉键: 公告链接announcementId, 缺失则公告日+去HTML标题。事件候选(标题规则, 非真值):
含(实施|撤销|实行|撤消)且含(风险警示|特别处理), 且不含可能/申请/提示/继续被实施(提示性与继续实施为非翻转, 单计excluded)。
只读: 不回填不解冻不入账不推仓库; 每只每分类1次共10次, 间隔>=1.2s;
403/429/限流/连接失败立停不重试不绕过; 单调用90s超时fail-soft。formal_pass=0。
可复跑: cd ~/workspace/5664_task && python3 run.py > output.txt
(系统python无akshare时自动re-exec ~/workspace/.venv-realtime/bin/python)
"""
import os, sys, signal, time, re
try:
    import akshare  # noqa
except ImportError:
    venv_py = os.path.expanduser("~/workspace/.venv-realtime/bin/python")
    if os.path.exists(venv_py) and ".venv-realtime" not in sys.executable:
        os.execv(venv_py, [venv_py, os.path.abspath(__file__)] + sys.argv[1:])
    print("IMPORT_FAIL akshare未装且无.venv-realtime 未核实 formal_pass=0"); sys.exit(0)
import akshare as ak

SAMPLES = ["600053", "600079", "600715", "600145", "600209"]  # 抄5656
CATS = [("A", "特别处理和退市"), ("B", "风险提示")]
START, END = "20000101", "20261217"
# 5656 A分类行数锚点(复现核对): 600053=6 600079=1 600715=8 600145=15 600209=28
ANCHOR_A = {"600053": 6, "600079": 1, "600715": 8, "600145": 15, "600209": 28}
# 已知事件锚点(5656/5659): code -> [(公告日, 说明)]
ANCHOR_EV = {
    "600053": [("2026-04-29", "实施退市风险警示(5659在风险提示+kw命中,A漏检)")],
    "600079": [("2025-12-13", "实施其他风险警示")],
    "600715": [("2024-04-26", "实施退市+叠加其他"), ("2025-01-07", "撤销暨继续被实施(非翻转)"),
               ("2025-04-30", "撤销退市及其他")],
    "600145": [("2014-04-30", "实施退市风险警示")],
    "600209": [],
}
STOP_MARKERS = ("403", "429", "RateLimit", "限流", "ConnectionError", "ConnectTimeout",
                "ReadTimeout", "Connection reset", "Connection refused",
                "RemoteDisconnected", "NameResolutionError", "Max retries exceeded",
                "ProxyError", "JSONDecodeError")
stopped = ""; hit403_429 = 0; calls = ok = 0; _last = [0.0]

class Timeout(Exception): pass
def _alarm(sig, frm): raise Timeout("单调用90s超时")
def pace():
    gap = time.time() - _last[0]
    if _last[0] and gap < 1.2: time.sleep(1.2 - gap)
    _last[0] = time.time()

def cninfo(code, cat):
    global stopped, hit403_429, calls, ok
    label = f"cninfo({code},category={cat},keyword=无,{START}..{END})"
    if stopped:
        print(f"skip {label} (已立停: {stopped})"); return None
    pace(); calls += 1; t0 = time.time()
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
    signal.alarm(0); ok += 1
    print(f"OK {label} rows={0 if df is None else len(df)} elapsed={time.time()-t0:.1f}s")
    return df

def rows_of(df):
    """key -> (date10, title_norm, short); key=announcementId或date+title。"""
    out = {}
    if df is None or len(df) == 0: return out
    for _, r in df.iterrows():
        title = re.sub(r"\s+", "", re.sub(r"<[^>]+>", "", str(r.get("公告标题", ""))))
        date10 = str(r.get("公告时间", ""))[:10]
        m = re.search(r"announcementId=(\d+)", str(r.get("公告链接", "")))
        key = f"id:{m.group(1)}" if m else f"dt:{date10}|{title}"
        out[key] = (date10, title, str(r.get("简称", "")))
    return out

def is_event(title):
    return (any(k in title for k in ("实施", "撤销", "实行", "撤消"))
            and any(k in title for k in ("风险警示", "特别处理"))
            and not any(k in title for k in ("可能", "申请", "提示", "继续被实施")))

def is_excluded_prompt(title):
    return (any(k in title for k in ("风险警示", "特别处理"))
            and any(k in title for k in ("可能", "申请", "提示", "继续被实施")))

print(f"akshare_version={ak.__version__} samples={SAMPLES} range={START}..{END}")
print("dual=A:特别处理和退市+kw无(5656口径) B:风险提示+kw无(5659 A1为风险提示+kw风险警示,本项去kw测分类本身)")
print("event_rule=标题含(实施|撤销|实行|撤消)且含(风险警示|特别处理)且不含可能/申请/提示/继续被实施 (标题规则非真值)")

tot = dict(A=0, B=0, inter=0, Aonly=0, Bonly=0, union=0,
           evA=0, evB=0, ev_inter=0, ev_Aonly=0, ev_Bonly=0, ev_union=0)
for code in SAMPLES:
    sets = {}
    for tag, cat in CATS:
        sets[tag] = rows_of(cninfo(code, cat))
    A, B = sets["A"], sets["B"]
    if stopped and (not A or not B):
        print(f"{code} 交叉未核实(已立停或调用失败) A_rows={len(A)} B_rows={len(B)}")
        continue
    inter, Aonly, Bonly = set(A) & set(B), set(A) - set(B), set(B) - set(A)
    evA = {k for k, v in A.items() if is_event(v[1])}
    evB = {k for k, v in B.items() if is_event(v[1])}
    ev_inter, ev_Aonly, ev_Bonly = evA & evB, evA - evB, evB - evA
    # 注: ev_Aonly含'在B中但B标题不合规则'情形需查, 同key标题应一致, 故等价于key不在B; 仍逐条标注
    print(f"\n{code} A_rows={len(A)} (5656锚点={ANCHOR_A[code]} 复现={'是' if len(A)==ANCHOR_A[code] else '否'}) "
          f"B_rows={len(B)} inter={len(inter)} Aonly={len(Aonly)} Bonly={len(Bonly)} union={len(A|B) if False else len(set(A)|set(B))}")
    print(f"{code} event A={len(evA)} B={len(evB)} both={len(ev_inter)} Aonly={len(ev_Aonly)} Bonly={len(ev_Bonly)} union={len(evA|evB)}")
    exA = sum(1 for v in A.values() if is_excluded_prompt(v[1]))
    exB = sum(1 for v in B.values() if is_excluded_prompt(v[1]))
    print(f"{code} excluded_prompt_or_nonflip A={exA} B={exB} (可能/申请/提示/继续被实施, 不计事件)")
    for k in sorted(evA | evB, key=lambda k: (A.get(k) or B.get(k))[0]):
        src = "A+B重复" if k in ev_inter else ("仅A(B漏检)" if k in ev_Aonly else "仅B(A漏检)")
        date10, title, short = A.get(k) or B.get(k)
        flip = " [继续被实施:非翻转嫌疑]" if "继续被实施" in title else ""
        print(f"  EV {date10} | {short} | {title[:80]} | {src}{flip} | {k}")
    for date10, desc in ANCHOR_EV.get(code, []):
        inA = [k for k, v in A.items() if v[0] == date10 and is_event(v[1])]
        inB = [k for k, v in B.items() if v[0] == date10 and is_event(v[1])]
        print(f"  锚点 {date10} {desc}: A命中={len(inA)} B命中={len(inB)}")
    for name, val in [("A", len(A)), ("B", len(B)), ("inter", len(inter)), ("Aonly", len(Aonly)),
                      ("Bonly", len(Bonly)), ("union", len(set(A) | set(B))),
                      ("evA", len(evA)), ("evB", len(evB)), ("ev_inter", len(ev_inter)),
                      ("ev_Aonly", len(ev_Aonly)), ("ev_Bonly", len(ev_Bonly)), ("ev_union", len(evA | evB))]:
        tot[name] += val

print(f"\nTOTAL A_rows={tot['A']} B_rows={tot['B']} inter={tot['inter']} Aonly={tot['Aonly']} Bonly={tot['Bonly']} union={tot['union']}")
print(f"TOTAL event A={tot['evA']} B={tot['evB']} both={tot['ev_inter']} Aonly_B漏检={tot['ev_Aonly']} Bonly_A漏检={tot['ev_Bonly']} union={tot['ev_union']}")
if tot['ev_union']:
    print(f"event漏检率 A单查漏={tot['ev_Bonly']}/{tot['ev_union']}={tot['ev_Bonly']/tot['ev_union']:.3f} "
          f"B单查漏={tot['ev_Aonly']}/{tot['ev_union']}={tot['ev_Aonly']/tot['ev_union']:.3f} "
          f"重复率 both/union={tot['ev_inter']}/{tot['ev_union']}={tot['ev_inter']/tot['ev_union']:.3f} (5只小样本,不可外推全沪市)")
print(f"calls={calls} ok={ok} hit403_429={hit403_429} stopped={stopped or '无'}")
print("snapshot_backfill=0 unfreeze=0 paper_HOLD=0/30 formal_pass=0")
print("conclusion=见report.md(只交叉核对不回填不解冻 formal_pass=0)")

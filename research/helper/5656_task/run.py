#!/usr/bin/env python3
"""5656 沪市戴摘帽公告源小闭环探活: 巨潮公告检索5只沪市样本查戴摘帽公告日期字段。
前置不重复: 5644 深交所简称变更表仅深市/巨潮概况曾用名无日期/东财限流未核实;
5651 新浪曾用名5/5无日期/上交所列表1700行无ST标记, 未探方向=上交所公告检索/巨潮公告。
本轮: akshare函数表内省找上交所/巨潮公告检索类函数; 巨潮 stock_zh_a_disclosure_report_cninfo
category='特别处理和退市' 逐股查5只沪市曾ST样本, 看公告日期字段与戴/摘帽标题命中。
样本依据: 600053(*ST九鼎)/600079(ST人福)=5644当前ST沪市主板; 600715/600145/600209=
5651曾用名序列含ST戴摘帽痕迹的沪市主板。区间20000101..20261217(探活日)。
只读探活: 不回填、不解冻、不入账; 403/429/限流/连接失败立停不重试; 单调用90s超时fail-soft。
formal_pass=0。可复跑: cd ~/workspace/5656_task && python3 run.py > output.txt
(系统python无akshare时自动re-exec ~/workspace/.venv-realtime/bin/python)
"""
import os, sys, signal, time

try:
    import akshare  # noqa
except ImportError:
    venv_py = os.path.expanduser("~/workspace/.venv-realtime/bin/python")
    if os.path.exists(venv_py) and ".venv-realtime" not in sys.executable:
        os.execv(venv_py, [venv_py, os.path.abspath(__file__)] + sys.argv[1:])
    print("IMPORT_FAIL akshare未装且无.venv-realtime 未核实 formal_pass=0")
    sys.exit(0)

import akshare as ak

SAMPLES = ["600053", "600079", "600715", "600145", "600209"]
START, END = "20000101", "20261217"
STOP_MARKERS = ("403", "429", "RateLimit", "限流", "ConnectionError", "ConnectTimeout",
                "ReadTimeout", "Connection reset", "Connection refused",
                "RemoteDisconnected", "NameResolutionError", "Max retries exceeded",
                "ProxyError", "JSONDecodeError")
TITLE_KEYS = ["特别处理", "风险警示", "戴帽", "摘帽", "撤销", "实施", "ST"]
stopped = ""
hit403_429 = 0
calls = ok = 0
total_rows = 0
date_field_rows = 0  # 带非空公告日期的行数合计


class Timeout(Exception):
    pass


def _alarm(sig, frm):
    raise Timeout("单调用90s超时")


print(f"akshare_version={ak.__version__} samples={SAMPLES} range={START}..{END}")
names = [n for n in dir(ak) if not n.startswith("_")]
notice_funcs = [n for n in names if "notice" in n or "disclosure" in n]
sse_announce = [n for n in names if "sse" in n and any(k in n for k in ("notice", "announce", "disclosure"))]
cninfo_announce = [n for n in names if "cninfo" in n and "disclosure" in n]
print(f"notice_disclosure_funcs={notice_funcs}")
print(f"sse_announcement_funcs={sse_announce} (上交所公告检索类函数; stock_sns_sseinfo=上证e互动问答非公告, stock_info_sh_name_code=5651已探列表不重复)")
print(f"cninfo_disclosure_funcs={cninfo_announce}")
print("probed_before=5644深交所简称变更/巨潮概况/东财限流, 5651新浪曾用名/上交所列表 本轮不重复; 东财公告stock_individual_notice_report走东财已知限流风险本轮不调用")

for code in SAMPLES:
    label = f"cninfo_disclosure({code},category=特别处理和退市)"
    if stopped:
        print(f"skip {label} (已立停: {stopped})")
        continue
    calls += 1
    t0 = time.time()
    signal.signal(signal.SIGALRM, _alarm)
    signal.alarm(90)
    try:
        df = ak.stock_zh_a_disclosure_report_cninfo(
            symbol=code, market="沪深京", keyword="",
            category="特别处理和退市", start_date=START, end_date=END)
    except Exception as e:  # fail-soft: 记录证据不崩溃
        signal.alarm(0)
        msg = f"{type(e).__name__}: {e}"[:300]
        print(f"FAIL {label} {msg} elapsed={time.time()-t0:.1f}s")
        if "403" in msg or "429" in msg or "RateLimit" in msg or "限流" in msg:
            hit403_429 += 1
        if any(m in msg for m in STOP_MARKERS):
            stopped = f"{label} {msg[:120]}"
            print(f"STOP 403/429/限流/连接失败立停不重试: {stopped}")
        continue
    signal.alarm(0)
    ok += 1
    cols = list(getattr(df, "columns", []))
    print(f"OK {label} shape={getattr(df, 'shape', 'n/a')} cols={cols} elapsed={time.time()-t0:.1f}s")
    if df is None or len(df) == 0:
        print(f"  {code} rows=0 戴摘帽公告命中=0 日期字段=无行可核(未核实)")
        continue
    total_rows += len(df)
    date_cols = [c for c in cols if any(k in str(c) for k in ("日期", "时间", "date", "Date", "time"))]
    title_cols = [c for c in cols if any(k in str(c) for k in ("标题", "公告", "title", "Title"))]
    print(f"  date_cols={date_cols} title_cols={title_cols}")
    for c in date_cols:
        s = df[c].astype(str)
        nonempty = int(((s.str.len() > 0) & (s != "nan") & (s != "None")).sum())
        date_field_rows += nonempty
        print(f"  日期列 {c}: min={s.min()} max={s.max()} 非空={nonempty}/{len(df)}")
    tcol = title_cols[0] if title_cols else None
    if tcol:
        titles = df[tcol].astype(str)
        for k in TITLE_KEYS:
            print(f"  标题含[{k}]行数={int(titles.str.contains(k, na=False).sum())}/{len(df)}")
        dcol = date_cols[0] if date_cols else None
        for _, r in df.head(15).iterrows():
            print(f"    {r[dcol] if dcol else '无日期列'} | {str(r[tcol])[:90]}")
        if len(df) > 15:
            print(f"    ...(余{len(df)-15}行截断)")

print(f"calls={calls} ok={ok} hit403_429={hit403_429} stopped={stopped or '无'}")
print(f"total_rows={total_rows} date_field_nonempty_rows={date_field_rows}")
print("snapshot_backfill=0 unfreeze=0 paper_HOLD=0/30 formal_pass=0")
print("conclusion=见report.md(只探活不回填不解冻 formal_pass=0)")

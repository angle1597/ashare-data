#!/usr/bin/env python3
"""5644 isST名称变更史日期源探活: akshare其它函数(5639未探)查ST戴帽/摘帽日期字段。
5639已探: stock_info_change_name(新浪曾用名,无日期); 未调用: stock_zh_a_st_em。
本轮未探函数: stock_info_sz_change_name(深交所简称变更) / stock_profile_cninfo(巨潮概况)
              / stock_zh_a_st_em(东财风险警示板) / stock_individual_info_em(东财个股信息)
5只样本: 600053(*ST九鼎,5639末名) 600079(ST人福,5639末名) 000503(深市,akshare曾用名
          doc默认例,曾ST未核实) 000001/600000(普通对照)。
只读探活: 不回填、不解冻、不入账; 403/429/连接失败立停不重试(东财放最后)。formal_pass=0。
可复跑: cd ~/workspace/5644_task && python3 run.py > output.txt
        (系统python无akshare时自动re-exec ~/workspace/.venv-realtime/bin/python)
"""
import os, sys

try:
    import akshare  # noqa
except ImportError:
    venv_py = os.path.expanduser("~/workspace/.venv-realtime/bin/python")
    if os.path.exists(venv_py) and ".venv-realtime" not in sys.executable:
        os.execv(venv_py, [venv_py, os.path.abspath(__file__)] + sys.argv[1:])
    print("IMPORT_FAIL akshare未装且无.venv-realtime 未核实 formal_pass=0")
    sys.exit(0)

import akshare as ak

SAMPLES = ["600053", "600079", "000503", "000001", "600000"]
STOP_MARKERS = ("403", "429", "ConnectionError", "ConnectTimeout", "ReadTimeout",
                "Connection reset", "Connection refused", "RemoteDisconnected",
                "NameResolutionError", "Max retries exceeded", "ProxyError",
                "RateLimit", "限流", "JSONDecodeError")
stopped = ""
date_field_hits = []   # (func, col) 含日期/时间字样的列
sample_rows_total = 0


def guard(label, fn):
    """调用fn; 失败且命中立停标记则置stopped。返回df或None。"""
    global stopped
    if stopped:
        print(f"skip {label} (已立停: {stopped})")
        return None
    try:
        df = fn()
    except Exception as e:  # noqa
        msg = f"{type(e).__name__}: {e}"[:300]
        print(f"FAIL {label} {msg}")
        if any(m in msg for m in STOP_MARKERS):
            stopped = f"{label} {msg[:120]}"
            print(f"STOP 403/429/连接失败立停不重试: {stopped}")
        return None
    print(f"OK {label} shape={getattr(df, 'shape', 'n/a')} cols={list(getattr(df, 'columns', []))}")
    for c in getattr(df, "columns", []):
        if any(k in str(c) for k in ("日期", "时间", "date", "Date")):
            date_field_hits.append((label, str(c)))
    return df


def show_filtered(label, df, code_cols):
    """在整表里过滤5只样本并打印(截断)。返回命中行数。"""
    global sample_rows_total
    if df is None or len(df) == 0:
        print(f"  {label} 整表为空/无数据 样本命中=0")
        return 0
    col = next((c for c in code_cols if c in df.columns), None)
    if col is None:  # 兜底: 任一列含样本代码
        for c in df.columns:
            if df[c].astype(str).isin(SAMPLES).any():
                col = c
                break
    if col is None:
        print(f"  {label} 未找到代码列(cols={list(df.columns)}) 样本命中=未核实")
        return 0
    sub = df[df[col].astype(str).str.zfill(6).isin(SAMPLES)]
    print(f"  {label} 代码列={col} 整表行数={len(df)} 样本命中={len(sub)}")
    for _, r in sub.head(20).iterrows():
        print("   ", dict(r))
    sample_rows_total += len(sub)
    return len(sub)


print(f"akshare_version={ak.__version__} samples={SAMPLES}")
names = [n for n in dir(ak) if not n.startswith("_")]
print("name_change_funcs=", [n for n in names if "change_name" in n])
print("st_board_funcs=", [n for n in names if n == "stock_zh_a_st_em"])
print("probed_5639=stock_info_change_name(无日期) 本轮不重复")

# 1) 深交所简称变更(整表; 最可能带变更日期; 仅深市)
df = guard("stock_info_sz_change_name(简称变更)",
           lambda: ak.stock_info_sz_change_name(symbol="简称变更"))
show_filtered("sz_change_name", df, ["证券代码", "代码", "A股代码"])
if df is not None and len(df):
    # 日期列取值范围(若有) + 含ST字样行数(只计数不全量落盘)
    for c in df.columns:
        if any(k in str(c) for k in ("日期", "时间")):
            s = df[c].astype(str)
            print(f"  日期列 {c}: min={s.min()} max={s.max()} 非空={int((s.str.len() > 0).sum())}/{len(df)}")
    dcol = df["变更日期"].astype(str)
    print(f"  变更日期>=2026-12-09 行数={int((dcol >= '2026-12-09').sum())} "
          f">=2026-01-01 行数={int((dcol >= '2026-01-01').sum())}")
    before = df["变更前简称"].astype(str); after = df["变更后简称"].astype(str)
    print(f"  ST戴帽(前无ST后有ST)={int((~before.str.contains('ST') & after.str.contains('ST')).sum())} "
          f"ST摘帽(前有ST后无ST)={int((before.str.contains('ST') & ~after.str.contains('ST')).sum())}")
    name_cols = [c for c in df.columns if "简称" in str(c) or "名称" in str(c)]
    for c in name_cols:
        n_st = int(df[c].astype(str).str.contains("ST", na=False).sum())
        print(f"  列 {c} 含ST行数={n_st}/{len(df)}")

# 2) 巨潮公司概况(逐只; 看有无曾用名/变更日期字段)
for code in SAMPLES:
    df = guard(f"stock_profile_cninfo({code})",
               lambda c=code: ak.stock_profile_cninfo(symbol=c))
    if df is not None:
        print(f"  {code} rows={len(df)}")
        keep = [c for c in ("A股代码", "A股简称", "曾用简称", "所属市场", "成立日期", "上市日期") if c in df.columns]
        for _, r in df.head(5).iterrows():
            print("   ", {c: r[c] for c in keep})
        sample_rows_total += len(df)

# 3) 东财风险警示板(整表当前快照; 查有无戴帽日期列) —— 东财放最后,失败立停不影响前两源
df = guard("stock_zh_a_st_em()", lambda: ak.stock_zh_a_st_em())
show_filtered("st_em", df, ["代码", "证券代码"])

# 4) 东财个股信息(逐只; 仅st_em未立停才继续)
for code in SAMPLES:
    df = guard(f"stock_individual_info_em({code})",
               lambda c=code: ak.stock_individual_info_em(symbol=c))
    if df is not None:
        for _, r in df.head(30).iterrows():
            print("   ", dict(r))
        sample_rows_total += len(df)

print(f"date_field_hits={date_field_hits}")
print(f"sample_rows_total={sample_rows_total} stopped={stopped or '无'}")
print("snapshot_backfill=0 unfreeze=0 paper_HOLD=0/30 formal_pass=0")
print("conclusion=见report.md(只探活不回填不解冻 formal_pass=0)")

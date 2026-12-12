#!/usr/bin/env python3
"""1337 数据完整性盘点: 只读本地文件, 不联网/不爬取. 输出各源覆盖表+TODO未打勾数据卡点分类."""
import sys, os, re, json, glob
sys.path.insert(0, os.path.expanduser("~/.local/lib/python3.12/site-packages"))
import numpy as np
H = os.path.expanduser("~/workspace")
CUT = "2026-08-07"  # HF分钟数据集截止(TODO第3项记录)

def pq_info(path):
    """rows, cols, date-like col min/max (string cols with date pattern / datetime)."""
    try:
        import pyarrow.parquet as pq, pyarrow.compute as pc
        f = pq.ParquetFile(path); t = f.read()
    except Exception as e:
        return f"READ_FAIL {type(e).__name__}: {e}"
    out = [f"rows={t.num_rows}", f"cols={t.column_names}"]
    for c in t.column_names:
        if not re.search(r"date|time|day", c, re.I): continue
        col = t[c]
        try:
            vals = [v for v in col.to_pylist() if v not in (None, "")]
            if vals: out.append(f"{c}=[{min(map(str,vals))}..{max(map(str,vals))}] n_nonempty={len(vals)}")
            else: out.append(f"{c}=ALL_EMPTY")
        except Exception as e:
            out.append(f"{c}=ERR {e}")
    return " ".join(out)

print("=== A 日线面板 helper942/*_v3_ext.npz ===")
for name in ["cache_full5_v3_ext.npz", "bs_aligned_v3_ext.npz", "turn_aligned_v3_ext.npz"]:
    p = f"{H}/helper942/{name}"; z = np.load(p, allow_pickle=True)
    days = [str(d) for d in z["days"]]; syms = z["syms"]
    print(f"{name} shape_days={len(days)} syms={len(syms)} range={days[0]}..{days[-1]} keys={list(z.files)}")
    for d in days[-6:]:
        i = days.index(d); parts = []
        for k in z.files:
            if k in ("days", "syms"): continue
            a = z[k][i]
            parts.append(f"{k}_true={int(a.sum())}" if a.dtype == bool else f"{k}_nonnan={int(np.isfinite(a).sum())}")
        print(f"  {d} " + " ".join(parts))
    # 2026-08-07之后交易日数
    print(f"  days_after_{CUT}={sum(d>CUT for d in days)} last5={days[-5:]}")

print("\n=== B data-3y manifest/summary (文件自报, 本脚本只读summary.json) ===")
s = json.load(open(f"{H}/data-3y/summary.json"))
print(f"total_rows={s['total_rows']} gap_rows={s['gap_rows']} gap_by_day={s['gap_by_day']} by_year2026={s['by_year']['2026']}")
print("manifest口径: 2023-12-12..2026-12-11, 727交易日, 12-09..11新浪补9575行 amount/isST/turnover留空, 官方preclose全程缺失(见manifest.md)")

print("\n=== C HF分钟 (本地hf_backfill样本 + TODO第3项记录) ===")
for p in sorted(glob.glob(f"{H}/.crawl-tmp/run/hf_backfill/data/*.parquet")):
    print(os.path.basename(p), pq_info(p))
print("TODO第3项记录(未在本机全量核实): 试点73只/93650股日 2021-01-04..2026-08-06; HF数据集止于2026-08-07; 原始约35GB, 全量3446只须分片流式")
print(f"GAP_HF: {CUT}之后分钟数据本地无全量源; 2026-08-08..2026-12-11 日线面板该段84个交易日有日线、无分钟")

print("\n=== D 财报 cache_fin_bs.parquet ===")
print("cache_fin_bs", pq_info(f"{H}/ashare-data/research/data/cache_fin_bs.parquet"))

print("\n=== E 爬虫本地表 .crawl-tmp/run + fixes/run (只读) ===")
for pat in ["run/ann/data/*.parquet","run/margin/data/*.parquet","run/holders/data/*.parquet",
            "run/zt/data/*.parquet","run/hot/data/*.parquet","run/lhb/data/*.parquet",
            "run/north/data/*.parquet","run/auction/data/*.parquet","run/bigorder/data/*.parquet",
            "run/board/data/*.parquet","fixes/run/lhb/data/*.parquet","fixes/run/holders/data/*.parquet",
            "fixes/run/board_test/data/*.parquet","fixes/run/north_day/data/*.parquet","fixes/run/north_q/data/*.parquet"]:
    hits = sorted(glob.glob(f"{H}/.crawl-tmp/{pat}"))
    if not hits: print(pat, "NO_FILE rows=0")
    for p in hits: print(p.replace(H+"/",""), pq_info(p))
ff = sorted(glob.glob(f"{H}/.crawl-tmp/run/fflow_hist/data/*.parquet"))
print(f"fflow_sina files={len(ff)} (s0单分片样本, 非全市场)")
for p in ff[-3:]: print(" ", os.path.basename(p), pq_info(p))

print("\n=== F ashare-data/research/data parquet盘点 ===")
for p in sorted(glob.glob(f"{H}/ashare-data/research/data/*.parquet")):
    print(os.path.basename(p), pq_info(p))
print("other_files:", sorted(os.path.basename(p) for p in glob.glob(f"{H}/ashare-data/research/data/*") if not p.endswith(".parquet")))

print("\n=== G HELPER_TODO未打勾项与数据卡点分类 ===")
todo = open(f"{H}/goals/goal-4/hidden_files/helper-0507-1213/HELPER_TODO_new3.md", encoding="utf-8").read().splitlines()
items = [(int(m.group(1)), ln) for ln in todo if (m := re.match(r"^(\d+)\.\s", ln))]
unchecked = [(n, ln) for n, ln in items if "✅" not in ln]
print(f"numbered_items={len(items)} unchecked={len(unchecked)} unchecked_ids={[n for n,_ in unchecked]}")
# 分类规则(关键词, 人工口径写死便于复跑): 数据卡点=已注明缺数据/字段/0行/未落地; 未来样本=等纸面/快照积累; 其余=待做队列
DATA_KW = ["未打勾", "卡点", "0行", "数据未落地", "字段缺失", "无回购", "受阻"]
FUT_KW = ["12-14起", "满50笔", "满20个交易日", "纸面3个月", "纸面期", "WEEKLY"]
OVERRIDE={94:"FUTURE_SAMPLE"}  # 94含"未打勾"但卡点是纸面期未开始, 非数据源缺口
def classify(n,ln): return OVERRIDE.get(n, "DATA_BLOCKED" if any(k in ln for k in DATA_KW) else ("FUTURE_SAMPLE" if any(k in ln for k in FUT_KW) else "QUEUE"))
for n, ln in unchecked:
    cat = classify(n,ln)
    print(f"[{cat}] {ln[:220]}")
from collections import Counter
cats = Counter(classify(n,ln) for n, ln in unchecked)
print("category_counts=", dict(cats))

print("\n=== H 缺口汇总(机器可读) ===")
print("GAP1 HF分钟: 止2026-08-07(TODO记录), 之后无全量分钟源, 本地仅1只hf_backfill样本")
print("GAP2 日线amount/isST/turnover: 2026-12-09..11占位/NaN(新浪无此字段), 官方preclose全程缺失")
print("GAP3 北向: 本地0行, 2024-08-19后无日频(季度披露), 源站繁忙code9701(TODO记录)")
print("GAP4 公告正文字段: 回购金额/价上限/激励行权价/考核目标缺失(TODO 39/41), 本地ann仅2026-12月表")
print("GAP5 财报: pubDate max见D段, statDate max见D段; 其后新财报未补(未核实应补量)")
print("GAP6 龙虎榜/股东户数本地run目录: lhb run无文件(仅fixes测试表), holders见E段; 全量回填表在仓库Release未在本机核实(TODO第5项自报行数)")
print("DONE1337")

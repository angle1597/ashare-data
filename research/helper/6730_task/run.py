#!/usr/bin/env python3
"""HELPER 6730: 2026-12-18 vs 2026-12-17 日线落盘数据质量实查。
只读数据，不改数据文件。复跑: cd ~/workspace/6730_task && python3 run.py
"""
import pandas as pd
import numpy as np
from pathlib import Path

DATA = "/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
OUT = Path(__file__).resolve().parent / "output.txt"
DATES = ["2026-12-17", "2026-12-18"]

lines = []
def p(s=""):
    print(s)
    lines.append(str(s))

def is_missing(s):
    # 空值: NaN 或空字符串/空白
    return s.isna() | (s.astype(str).str.strip().isin(["", "nan", "NaN", "None", "<NA>"]) & s.isna().eq(False) & s.astype(str).str.strip().eq(""))

def missing_count(s):
    # pandas read: empty -> NaN; also count literal empty strings if object
    n = int(s.isna().sum())
    if s.dtype == object:
        n += int((s.fillna("").astype(str).str.strip() == "").sum()) - int(s.isna().sum() if False else 0)
        # above double counts? NaN fillna "" -> counted; so recompute cleanly:
        n = int(((s.isna()) | (s.astype(str).str.strip() == "")).sum())
    return n

def check(df, date):
    sub = df[df["date"].astype(str).str[:10] == date].copy()
    r = {}
    r["date"] = date
    r["rows"] = len(sub)
    r["unique_code"] = int(sub["code"].nunique(dropna=True)) if len(sub) else 0
    # code重复数: 重复行数(keep=False) 与 重复code个数
    if len(sub):
        dup_mask = sub.duplicated(subset=["code"], keep=False)
        r["dup_rows"] = int(dup_mask.sum())
        r["dup_codes"] = int(sub.loc[dup_mask, "code"].nunique())
        r["extra_rows_beyond_first"] = int(sub.duplicated(subset=["code"], keep="first").sum())
    else:
        r["dup_rows"] = r["dup_codes"] = r["extra_rows_beyond_first"] = 0
    # numeric coercion (errors -> NaN, counted separately)
    for c in ["open","high","low","close","volume","amount","prev_close","turnover"]:
        sub[c+"_num"] = pd.to_numeric(sub[c], errors="coerce")
    def cnt(mask):
        return int(mask.fillna(False).sum()) if len(sub) else 0
    r["high_lt_max_oc"] = cnt(sub["high_num"] < np.maximum(sub["open_num"], sub["close_num"]))
    r["low_gt_min_oc"] = cnt(sub["low_num"] > np.minimum(sub["open_num"], sub["close_num"]))
    r["high_lt_low"] = cnt(sub["high_num"] < sub["low_num"])
    price_cols = ["open_num","high_num","low_num","close_num"]
    r["price_le0_any"] = cnt((sub[price_cols] <= 0).any(axis=1))
    for c in ["open","high","low","close"]:
        r[f"{c}_le0"] = cnt(sub[c+"_num"] <= 0)
        r[f"{c}_missing"] = missing_count(sub[c]) if len(sub) else 0
    r["ohlc_violation_any"] = cnt(
        (sub["high_num"] < np.maximum(sub["open_num"], sub["close_num"])) |
        (sub["low_num"] > np.minimum(sub["open_num"], sub["close_num"])) |
        (sub["high_num"] < sub["low_num"]) |
        (sub[price_cols] <= 0).any(axis=1)
    )
    r["volume_le0"] = cnt(sub["volume_num"] <= 0)
    r["volume_missing"] = missing_count(sub["volume"]) if len(sub) else 0
    r["amount_missing"] = missing_count(sub["amount"]) if len(sub) else 0
    r["turnover_missing"] = missing_count(sub["turnover"]) if len(sub) else 0
    r["isST_missing"] = missing_count(sub["isST"]) if len(sub) else 0
    r["prev_close_missing"] = missing_count(sub["prev_close"]) if len(sub) else 0
    r["amount_le0"] = cnt(sub["amount_num"] <= 0)
    r["prev_close_le0"] = cnt(sub["prev_close_num"] <= 0)
    # source构成
    if len(sub):
        vc = sub["source"].fillna("<空>").astype(str).value_counts(dropna=False)
        r["source"] = {str(k): int(v) for k, v in vc.items()}
    else:
        r["source"] = {}
    # isST构成 (辅助)
    if len(sub):
        vc = sub["isST"].fillna("<空>").astype(str).value_counts(dropna=False)
        r["isST_dist"] = {str(k): int(v) for k, v in vc.items()}
    else:
        r["isST_dist"] = {}
    return r, sub

def main():
    p("HELPER 6730 12-18日线落盘数据质量实查")
    p(f"数据: {DATA}")
    p("机制: 12-21判定分母依赖落盘质量; 本项只查落盘质量, 不做策略回测")
    df = pd.read_csv(DATA, dtype=str, keep_default_na=True)
    p(f"全文件行数: {len(df)}")
    p(f"列: {list(df.columns)}")
    p(f"date范围(字符串min/max): {df['date'].min()} .. {df['date'].max()}")
    results = {}
    subs = {}
    for d in DATES:
        r, sub = check(df, d)
        results[d] = r
        subs[d] = sub
    # 漏斗
    p("")
    p("== 漏斗 ==")
    p(f"全文件 {len(df)} 行")
    for d in DATES:
        r = results[d]
        p(f"{d}: {r['rows']} 行 -> 唯一code {r['unique_code']} -> OHLC违规any {r['ohlc_violation_any']} -> volume<=0 {r['volume_le0']} -> amount空 {r['amount_missing']} / turnover空 {r['turnover_missing']} / isST空 {r['isST_missing']} / prev_close空 {r['prev_close_missing']}")
    # 对照表
    p("")
    p("== 对照 (2026-12-17 vs 2026-12-18) ==")
    keys = ["rows","unique_code","dup_rows","dup_codes","extra_rows_beyond_first",
            "high_lt_max_oc","low_gt_min_oc","high_lt_low","price_le0_any",
            "open_le0","high_le0","low_le0","close_le0",
            "open_missing","high_missing","low_missing","close_missing",
            "ohlc_violation_any","volume_le0","volume_missing",
            "amount_missing","amount_le0","turnover_missing","isST_missing",
            "prev_close_missing","prev_close_le0"]
    p(f"{'指标':<28} {'2026-12-17':>12} {'2026-12-18':>12} {'差(18-17)':>12}")
    for k in keys:
        a, b = results["2026-12-17"][k], results["2026-12-18"][k]
        p(f"{k:<28} {a:>12} {b:>12} {b-a:>+12}")
    for d in DATES:
        p(f"{d} source构成: {results[d]['source']}")
        p(f"{d} isST构成: {results[d]['isST_dist']}")
    # code集合差异 (分母相关)
    c17 = set(subs["2026-12-17"]["code"].dropna().astype(str))
    c18 = set(subs["2026-12-18"]["code"].dropna().astype(str))
    p("")
    p("== code集合差异 ==")
    p(f"12-17 code数 {len(c17)}, 12-18 code数 {len(c18)}, 交集 {len(c17 & c18)}, 仅12-17 {len(c17-c18)}, 仅12-18 {len(c18-c17)}")
    p(f"仅12-17样本(前20): {sorted(c17-c18)[:20]}")
    p(f"仅12-18样本(前20): {sorted(c18-c17)[:20]}")
    # 违规样本
    for d in DATES:
        sub = subs[d]
        if len(sub)==0:
            continue
        mask = ((sub["high_num"] < np.maximum(sub["open_num"], sub["close_num"])) |
                (sub["low_num"] > np.minimum(sub["open_num"], sub["close_num"])) |
                (sub["high_num"] < sub["low_num"]) |
                (sub[["open_num","high_num","low_num","close_num"]] <= 0).any(axis=1) |
                (sub["volume_num"] <= 0))
        bad = sub[mask]
        p(f"{d} OHLC违规或volume<=0 样本行数 {len(bad)}")
        if len(bad):
            cols = [c for c in ["date","code","symbol","open","high","low","close","volume","amount","prev_close","isST","turnover","source"] if c in bad.columns]
            p(bad[cols].head(20).to_string(index=False))
    OUT.write_text("\n".join(lines)+"\n", encoding="utf-8")
    print(f"\n已写 {OUT}")

if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""6535 aucseries代理口径96项首算: 按6530预注册口径算12月积累天数与填充代理分布.
口径冻结(6530): 每(date,code)取time<=09:25:00末快照; matched/unmatched原始值(手)
不修正; 金额=price*vol*100; 缺快照=缺失不填0; unmatched_dir符号语义未核实只报原始符号.
只报计数/分布, 不改成本假设, 不跑收益. 需pandas+pyarrow; 同目录无parquet时从
Release tag auction下载 aucseries_202612.parquet."""
import os, urllib.request
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
NAME = "aucseries_202612.parquet"
BASE = "https://github.com/angle1597/ashare-data/releases/download/auction/"

def q(s, ps=(0.1, 0.25, 0.5, 0.75, 0.9, 0.99)):
    return " ".join(f"p{int(p*100)}={s.quantile(p):.4f}" for p in ps)

def main():
    lines = []
    path = os.path.join(HERE, NAME)
    if not os.path.exists(path):
        urllib.request.urlretrieve(BASE + NAME, path)
        lines.append(f"downloaded={NAME} bytes={os.path.getsize(path)}")
    else:
        lines.append(f"local={NAME} bytes={os.path.getsize(path)}")
    df = pd.read_parquet(path)
    lines.append(f"rows={len(df)} cols={','.join(df.columns)}")
    dates = sorted(df["date"].astype(str).unique())
    lines.append(f"dates={','.join(dates)} n_days={len(dates)}")
    lines.append(f"accumulated_days={len(dates)}/20 short_of_20={20-len(dates)}")
    lines.append("note_96=12-14起真实快照满20日才判; 本资产仅含上述日期, 此前交易日快照是否另存未核实, 不计入")
    open_df = df[df["time"].astype(str) <= "09:25:00"].copy()
    lines.append(f"funnel_total={len(df)} dropped_time_gt_092500={len(df)-len(open_df)} kept_open={len(open_df)}")
    open_df = open_df.sort_values(["date", "code", "time"])
    last = open_df.groupby(["date", "code"], as_index=False).tail(1).copy()
    lines.append(f"last_snapshot_pairs={len(last)} codes={last['code'].nunique()}")
    lines.append(f"coverage codes_total={df['code'].nunique()} codes_with_open_snapshot={last['code'].nunique()} missing={df['code'].nunique()-last['code'].nunique()} (missing=missing_not_zero)")
    lines.append(f"last_time_mode={last['time'].astype(str).mode().iloc[0]} last_time_max={last['time'].astype(str).max()}")
    lines.append(f"matched_vol_lots {q(last['matched_vol'].astype(float))} eq0_share={(last['matched_vol']==0).mean():.4f}")
    lines.append(f"unmatched_vol_lots {q(last['unmatched_vol'].astype(float))} eq0_share={(last['unmatched_vol']==0).mean():.4f}")
    denom = last["matched_vol"] + last["unmatched_vol"]
    imb = (last["unmatched_vol"] / denom)[denom > 0]
    lines.append(f"abs_imbalance_unmatched_over_matched_plus_unmatched n={len(imb)} {q(imb)}")
    ratio = (last["unmatched_vol"] / last["matched_vol"])[last["matched_vol"] > 0]
    lines.append(f"unmatched_over_matched n={len(ratio)} {q(ratio)}")
    amt = last["price"] * last["matched_vol"] * 100
    lines.append(f"matched_amount_yuan {q(amt)}")
    for d in (-1, 1):
        sub = last[last["unmatched_dir"] == d]
        lines.append(f"unmatched_dir_raw={d} n={len(sub)} share={len(sub)/len(last):.4f} (sign semantics UNVERIFIED)")
    lines.append("proxy=matched_raw_lower_bound_no_correction; unmatched_snapshot_value_not_final; cost_assumption_unchanged; returns_not_run")
    lines.append("formal_pass=0")
    out = "\n".join(lines) + "\n"
    with open(os.path.join(HERE, "output.txt"), "w", encoding="utf-8") as f:
        f.write(out)
    print(out, end="")

if __name__ == "__main__":
    main()

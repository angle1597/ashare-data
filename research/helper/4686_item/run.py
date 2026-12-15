#!/usr/bin/env python3
"""4686 缩放价误剔量化（续4683）。只量化污染，不改历史结论，formal_pass=0。
VWAP代理=amount/volume，实际价口径未核实。价>=3门槛 close vs VWAP代理 对比：
 (A) W4池代理，(B) 每日10日涨幅top20。
"""
import os
import numpy as np
import pandas as pd

BASE = os.path.expanduser("~/workspace/data-3y")
MAIN = os.path.join(BASE, "ashare_mainboard_daily_20231212_20261211.csv.gz")
MAIN_PREFIX = ("600", "601", "603", "605", "000", "001", "002", "003")

def pct(x, d=4):
    return f"{100*x:.{d}f}%"

def main():
    # ---- gap 文件表头/日期核查：是否需合并 ----
    print("== gap文件核查 ==")
    for fn in ["gap_20261214.csv", "gap_20261215.csv"]:
        g = pd.read_csv(os.path.join(BASE, fn), dtype={"symbol": str})
        print(f"{fn}: rows={len(g)} cols={list(g.columns)} dates={sorted(g['date'].astype(str).unique())} "
              f"has_amount={'amount' in g.columns} has_isST={'isST' in g.columns}")

    df = pd.read_csv(MAIN, dtype={"code": str, "symbol": str},
                     parse_dates=["date"])
    df["code"] = df["code"].str.zfill(6)
    df = df.sort_values(["code", "date"]).reset_index(drop=True)
    print("\n== 主文件 ==")
    print(f"rows={len(df)} date_min={df['date'].min().date()} date_max={df['date'].max().date()} "
          f"codes={df['code'].nunique()} trading_days={df['date'].nunique()}")
    for d in ["2026-12-14", "2026-12-15"]:
        print(f"main rows on {d}: {(df['date'] == d).sum()}  (gap文件同日行数见上, 已在主文件内则不合并防重复)")
    print(f"cols={list(df.columns)}")
    print("prefix counts:", df["code"].str[:3].value_counts().sort_index().to_dict())
    print(f"isST value counts (incl NaN): {df['isST'].value_counts(dropna=False).to_dict()}")
    print(f"amount missing={df['amount'].isna().sum()} volume missing={df['volume'].isna().sum()} "
          f"close missing={df['close'].isna().sum()}")

    # ---- VWAP代理量纲验证 ----
    df["vwap"] = np.where((df["volume"] > 0) & (df["amount"] > 0),
                          df["amount"] / df["volume"], np.nan)
    ok = df["vwap"].notna() & (df["close"] > 0)
    ratio = (df.loc[ok, "vwap"] / df.loc[ok, "close"])
    print("\n== VWAP代理=amount/volume 量纲验证 ==")
    print(f"vwap computable rows={ok.sum()} / {len(df)} ({pct(ok.mean())})")
    print("vwap/close percentiles:",
          {f"p{q}": round(float(np.percentile(ratio, q)), 4) for q in [0.1, 1, 5, 25, 50, 75, 95, 99, 99.9]})
    for lo, hi in [(0.9, 1.1), (0.5, 2.0), (0.1, 10.0)]:
        print(f"share vwap/close in [{lo},{hi}]: {pct(((ratio>=lo)&(ratio<=hi)).mean())}")
    print(f"close median={df['close'].median():.4f} vwap median={df['vwap'].median():.4f} "
          f"-> 同量级(元/股), 非手/股错位100倍")

    # ---- 误剔行盘点 ----
    both = df["close"].notna() & df["vwap"].notna()
    mis = both & (df["close"] < 3) & (df["vwap"] >= 3)      # close误剔候选
    rev = both & (df["close"] >= 3) & (df["vwap"] < 3)      # 反向
    print("\n== 价>=3门槛两口径行级盘点 (close与vwap均可算) ==")
    print(f"both computable={both.sum()}")
    print(f"close<3 & vwap>=3 (误剔候选): {mis.sum()}")
    print(f"close>=3 & vwap<3 (反向): {rev.sum()}")
    print(f"close<3 & vwap<3: {(both & (df['close']<3) & (df['vwap']<3)).sum()}")
    print(f"close>=3 & vwap>=3: {(both & (df['close']>=3) & (df['vwap']>=3)).sum()}")
    print(f"close<3 total (incl vwap missing): {(df['close']<3).sum()}  "
          f"of which vwap missing: {((df['close']<3) & df['vwap'].isna()).sum()}")
    m = df[mis]
    print(f"误剔候选 distinct codes={m['code'].nunique()} date_range={m['date'].min().date()}..{m['date'].max().date()}")
    print("误剔候选 by year:", m["date"].dt.year.value_counts().sort_index().to_dict())
    print("误剔候选 isST counts:", m["isST"].value_counts(dropna=False).to_dict())
    print(f"误剔候选 close: min={m['close'].min():.4f} median={m['close'].median():.4f} max={m['close'].max():.4f}")
    print(f"误剔候选 vwap:  min={m['vwap'].min():.4f} median={m['vwap'].median():.4f} max={m['vwap'].max():.4f}")
    print(f"误剔候选 vwap/close median={(m['vwap']/m['close']).median():.4f} "
          f"p90={np.percentile(m['vwap']/m['close'],90):.4f} max={(m['vwap']/m['close']).max():.4f}")
    print(f"题面5315行对账: 原始定义close<3&vwap>=3={mis.sum()}; "
          f"附加vwap/close>=1.1时={((m['vwap']/m['close'])>=1.1).sum()}; "
          f"isST==0子集={(m['isST']==0).sum()}; 题面5315来源未核实, 本项以原始定义6597为准" 
          if mis.sum() == 6597 else
          f"题面5315行对账: 原始定义={mis.sum()}; vwap/close>=1.1子集={((m['vwap']/m['close'])>=1.1).sum()}; 来源未核实")
    top_codes = m["code"].value_counts().head(10)
    print("误剔候选 top10 codes (code:rows):", top_codes.to_dict())
    r = df[rev]
    if len(r):
        print(f"反向行 distinct codes={r['code'].nunique()} close median={r['close'].median():.4f} "
              f"vwap median={r['vwap'].median():.4f} by year={r['date'].dt.year.value_counts().sort_index().to_dict()}")

    # ---- 逐股时序特征 ----
    g = df.groupby("code", sort=False)
    df["ret"] = df["close"] / df["prev_close"] - 1          # 当日涨幅(信号日口径)
    df["is_main"] = df["code"].str[:3].isin(MAIN_PREFIX)
    # rp60: 60日close位置(含当日), 需满60行
    roll = g["close"].rolling(60)
    cmin = roll.min().reset_index(level=0, drop=True)
    cmax = roll.max().reset_index(level=0, drop=True)
    df["rp60"] = np.where(cmax > cmin, (df["close"] - cmin) / (cmax - cmin), np.nan)
    df["n_hist"] = g.cumcount() + 1

    # ============ (A) W4池代理 ============
    # 事件=买入日d; 信号日s=d的上一行(同股). 条件在s: ret>=9.5%, s-1/s-2 ret<9.5%,
    # rp60(s)<=0.5(满60行); gap_d=open_d/close_s-1 in [-4%,-3%]; 主板; isST(s,d)均==0 fail-closed.
    # 价>=3门槛主口径在信号日s(买入前已知): close_s vs vwap_s. 另报d日诊断口径(用close_d含未来信息,仅诊断).
    s = df.groupby("code", sort=False).shift(1).add_suffix("_s")
    s1_ret = df.groupby("code", sort=False)["ret"].shift(2)   # s-1
    s2_ret = df.groupby("code", sort=False)["ret"].shift(3)   # s-2
    w = pd.concat([df, s], axis=1)
    w["ret_s_1"] = s1_ret.values
    w["ret_s_2"] = s2_ret.values
    w["gap_d"] = w["open"] / w["close_s"] - 1

    print("\n== (A) W4池代理漏斗 ==")
    print("口径: s=信号日(买入日d上一行); ret_s=close_s/prev_close_s-1>=9.5%; ret_{s-1},ret_{s-2}<9.5%; "
          "rp60_s<=0.5(满60行); gap_d=open_d/close_s-1 in [-4%,-3%]; 主板; isST_s==0且isST_d==0(fail-closed)")
    stages = []
    cur = pd.Series(True, index=w.index); stages.append(("全部行(候选买入日d)", cur.sum()))
    cur &= w["is_main"]; stages.append(("主板前缀", cur.sum()))
    cur &= w["close_s"].notna(); stages.append(("有信号日s", cur.sum()))
    cur &= w["ret_s"] >= 0.095; stages.append(("ret_s>=9.5% (前日涨停代理)", cur.sum()))
    cur &= (w["ret_s_1"] < 0.095) & (w["ret_s_2"] < 0.095); stages.append(("前2日无涨停(ret<9.5%,缺失剔)", cur.sum()))
    cur &= w["rp60_s"] <= 0.5; stages.append(("rp60_s<=0.5 (满60行,缺失剔)", cur.sum()))
    cur &= (w["gap_d"] >= -0.04) & (w["gap_d"] <= -0.03); stages.append(("gap_d in [-4%,-3%]", cur.sum()))
    cur &= (w["isST_s"] == 0) & (w["isST"] == 0); stages.append(("isST_s==0且isST_d==0 fail-closed = 无价门槛基池", cur.sum()))
    for name, n in stages:
        print(f"  {name}: {n}")
    base = w[cur].copy()
    print(f"基池 date_range={base['date'].min().date()}..{base['date'].max().date()} codes={base['code'].nunique()}")

    def pool_compare(base, close_col, vwap_col, label):
        pc = base[base[close_col] >= 3]
        pv = base[base[vwap_col] >= 3]
        both_n = ((base[close_col] >= 3) & (base[vwap_col] >= 3)).sum()
        only_c = base[(base[close_col] >= 3) & ~(base[vwap_col] >= 3)]
        only_v = base[~(base[close_col] >= 3) & (base[vwap_col] >= 3)]
        neither = ((~(base[close_col] >= 3)) & (~(base[vwap_col] >= 3))).sum()
        print(f"\n-- W4价门槛对比 [{label}] 基池={len(base)} --")
        print(f"  close>=3 入选={len(pc)} ({pct(len(pc)/len(base)) if len(base) else 'NA'} of基池)")
        print(f"  vwap>=3  入选={len(pv)} ({pct(len(pv)/len(base)) if len(base) else 'NA'} of基池)  "
              f"其中vwap缺失被剔={base[vwap_col].isna().sum()}")
        print(f"  两口径都入选={both_n} 仅close入选={len(only_c)} 仅vwap入选(被close误剔救回)={len(only_v)} 都不入选={neither}")
        if len(pv):
            print(f"  救回占vwap池={pct(len(only_v)/len(pv))}  救回占基池={pct(len(only_v)/len(base))}")
        return only_v, only_c

    only_v_s, only_c_s = pool_compare(base, "close_s", "vwap_s", "主口径:信号日s价门槛(买入前已知)")
    if len(only_v_s):
        print("  救回明细(买入日,code,close_s,vwap_s,gap_d):")
        for _, r_ in only_v_s.sort_values("date").iterrows():
            print(f"    {r_['date'].date()} {r_['code']} close_s={r_['close_s']:.4f} vwap_s={r_['vwap_s']:.4f} gap_d={pct(r_['gap_d'],2)}")
    if len(only_c_s):
        print("  仅close入选明细(买入日,code,close_s,vwap_s):")
        for _, r_ in only_c_s.sort_values("date").iterrows():
            print(f"    {r_['date'].date()} {r_['code']} close_s={r_['close_s']:.4f} vwap_s={r_['vwap_s'] if pd.notna(r_['vwap_s']) else 'NaN'}")
    only_v_d, _ = pool_compare(base, "close", "vwap", "诊断口径:买入日d价门槛(close_d买入时未知,含未来信息,仅诊断)")
    if len(only_v_d):
        print("  d日救回明细(买入日,code,close_s,vwap_s,close_d,vwap_d,gap_d):")
        for _, r_ in only_v_d.sort_values("date").iterrows():
            print(f"    {r_['date'].date()} {r_['code']} close_s={r_['close_s']:.4f} vwap_s={r_['vwap_s']:.4f} "
                  f"close_d={r_['close']:.4f} vwap_d={r_['vwap']:.4f} gap_d={pct(r_['gap_d'],2)}")
    # 双日门槛
    pc2 = base[(base["close_s"] >= 3) & (base["close"] >= 3)]
    pv2 = base[(base["vwap_s"] >= 3) & (base["vwap"] >= 3)]
    print(f"\n-- W4双日(s且d)价门槛: close双日入选={len(pc2)} vwap双日入选={len(pv2)} "
          f"仅vwap双日={len(base[~((base['close_s']>=3)&(base['close']>=3)) & ((base['vwap_s']>=3)&(base['vwap']>=3))])}")

    # ============ (B) 每日10日涨幅top20 ============
    df["close_10ago"] = df.groupby("code", sort=False)["close"].shift(10)
    df["gain10"] = df["close"] / df["close_10ago"] - 1
    elig_base = df[df["is_main"] & (df["isST"] == 0) & df["gain10"].notna()].copy()
    print("\n== (B) 每日10日涨幅top20漏斗 ==")
    print("口径: gain10=close_t/close_{t-10行}-1(同股); 主板; isST==0 fail-closed; 价>=3门槛在t日 close vs vwap")
    print(f"  全部行={len(df)} 主板+isST==0+gain10可算={len(elig_base)} "
          f"dates={elig_base['date'].nunique()} range={elig_base['date'].min().date()}..{elig_base['date'].max().date()}")
    print(f"  其中 close<3&vwap>=3 行={((elig_base['close']<3)&(elig_base['vwap']>=3)).sum()} "
          f"close>=3&vwap<3 行={((elig_base['close']>=3)&(elig_base['vwap']<3)).sum()} "
          f"vwap缺失={elig_base['vwap'].isna().sum()}")

    def top20_sets(frame):
        out = {}
        for d, grp in frame.groupby("date"):
            top = grp.nlargest(20, "gain10")
            out[d] = set(top["code"])
        return out

    elig_c = elig_base[elig_base["close"] >= 3]
    elig_v = elig_base[elig_base["vwap"] >= 3]
    print(f"  close>=3 可选池行={len(elig_c)}  vwap>=3 可选池行={len(elig_v)}")
    tc, tv = top20_sets(elig_c), top20_sets(elig_v)
    dates = sorted(set(tc) | set(tv))
    tot_c = sum(len(tc.get(d, set())) for d in dates)
    tot_v = sum(len(tv.get(d, set())) for d in dates)
    inter = sum(len(tc.get(d, set()) & tv.get(d, set())) for d in dates)
    only_c = sum(len(tc.get(d, set()) - tv.get(d, set())) for d in dates)
    only_v = sum(len(tv.get(d, set()) - tc.get(d, set())) for d in dates)
    diff_days = [d for d in dates if tc.get(d, set()) != tv.get(d, set())]
    per_day_diff = [len(tc.get(d, set()) ^ tv.get(d, set())) // 2 for d in dates]
    print(f"\n-- top20 主口径(先价门槛后排名) days={len(dates)} --")
    print(f"  close口径总席位={tot_c} vwap口径总席位={tot_v} 交集={inter} 仅close={only_c} 仅vwap={only_v}")
    print(f"  有成员差异的天数={len(diff_days)} ({pct(len(diff_days)/len(dates))}) "
          f"单日最大替换数={max(per_day_diff) if per_day_diff else 0} "
          f"差异席位占close席位={pct(only_c/tot_c) if tot_c else 'NA'}")
    if diff_days:
        print("  差异日明细(日期: 仅vwap入选codes / 仅close入选codes):")
        for d in diff_days:
            print(f"    {pd.Timestamp(d).date()}: only_vwap={sorted(tv.get(d,set())-tc.get(d,set()))} "
                  f"only_close={sorted(tc.get(d,set())-tv.get(d,set()))}")

    # 敏感性: 先排名(无价门槛)后门槛
    t0 = top20_sets(elig_base)
    key = elig_base.set_index(["date", "code"])
    rm_c = rm_v = tot0 = 0
    rm_c_days = rm_v_days = 0
    rescued_rows = []
    for d, codes in t0.items():
        tot0 += len(codes)
        dc = dv = 0
        for c in codes:
            row = key.loc[(d, c)]
            if not (row["close"] >= 3):
                rm_c += 1; dc += 1
                if row["vwap"] >= 3:
                    rescued_rows.append((d, c, row["close"], row["vwap"], row["gain10"]))
            if not (row["vwap"] >= 3):
                rm_v += 1; dv += 1
        rm_c_days += dc > 0; rm_v_days += dv > 0
    print(f"\n-- top20 敏感性(先无门槛排名后价门槛) days={len(t0)} 总席位={tot0} --")
    print(f"  close<3 被剔席位={rm_c} (涉及{rm_c_days}天)  vwap<3或缺失 被剔席位={rm_v} (涉及{rm_v_days}天)")
    print(f"  其中 close剔但vwap>=3 (误剔席位)={len(rescued_rows)}")
    for d, c, cl, vw, gn in rescued_rows:
        print(f"    {pd.Timestamp(d).date()} {c} close={cl:.4f} vwap={vw:.4f} gain10={pct(gn,2)}")

    print("\n== 结论标记 ==")
    print("formal_pass=0; 本项只量化价门槛污染, 无策略收益/五线/分半判定; 实际价口径未核实(VWAP为代理); 不改历史结论")

if __name__ == "__main__":
    main()

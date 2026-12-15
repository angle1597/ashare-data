#!/usr/bin/env python3
"""4796 放量突破20日新高后10日净收益（剔涨停买不进），按年与市场状态(MA60上下)拆分。

冻结单一规则，不扫参（本项试次=1）：
  信号日 t：close[t] > max(close[t-20:t]) 且 volume[t] > 1.5*mean(volume[t-20:t])，
            isST[t]==0（缺失 fail-closed 剔除），close[t]>=3；
            前20日窗口要求20个交易日 close/volume 全部有限（停牌缺行即不合格）。
  入场：t+1 开盘买；t+1 封涨停近似（open>=prev_close*1.095 且 (high-low)/low<=0.001）剔除并计数。
  离场：入场日后第10个交易日（t+11）收盘卖；离场日封跌停近似（close<=prev_close*0.905
        且 (high-low)/low<=0.001）剔除并计数（无顺延，计数明示）。
  入场/离场日无行、价格非有限/<=0、volume 非有限/<=0（停牌近似）剔除并计数。
  成本：往返 c，net = (exit/entry)*(1-c)-1，c in {0.25%,0.5%,1%}。
市场状态：主板等权指数 = 每日 eligible（isST==0、close>=3、close 与前一交易日 close 均有限>0）
  等权 close-to-close 收益复利；信号日指数 > MA60（含当日60日均）为上，否则为下；
  指数历史<60日信号状态未知，只进总样本不进拆分。
对照：每个信号日同日 eligible（isST==0、close>=3）全集，同样 t+1 开盘买、t+11 收盘卖、
  同样剔封涨停/封跌停/缺价，等权平均，净@0.5%；差值 = 信号净@0.5% - 同日对照净@0.5%。
按周等权 t：按信号日 ISO 周聚合周内信号净@0.5% 均值（及差值均值），周等权 t 检验。
数据：主板含退市、不复权（除权除息日价格跳空未修正，明示局限）。
未做五线判定与代码末位奇偶分半 => formal_pass=0。
"""
import hashlib
import math
import os

import numpy as np
import pandas as pd
from scipy import stats

DATA = os.path.expanduser(
    "~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
COSTS = [0.0025, 0.005, 0.01]


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def fmt_stats(name, x):
    x = np.asarray(x, dtype=float)
    x = x[np.isfinite(x)]
    if len(x) == 0:
        print(f"{name}: n=0")
        return
    print(f"{name}: n={len(x)} mean={x.mean():.4%} median={np.median(x):.4%} "
          f"p10={np.percentile(x,10):.4%} p90={np.percentile(x,90):.4%} "
          f"win={(x>0).mean():.2%} hit50={(x>=0.5).mean():.4%} "
          f"({int((x>=0.5).sum())}笔) min={x.min():.2%} max={x.max():.2%}")


def weekly_t(dates, vals, label):
    s = pd.Series(vals, index=pd.DatetimeIndex(dates))
    wk = s.groupby(s.index.isocalendar().year.astype(str) + "-W" +
                   s.index.isocalendar().week.astype(str).str.zfill(2)).mean()
    n = len(wk)
    if n < 3 or wk.std(ddof=1) == 0:
        print(f"{label}: 周数={n} 不足")
        return wk
    t = wk.mean() / (wk.std(ddof=1) / math.sqrt(n))
    p = 2 * stats.t.sf(abs(t), n - 1)
    print(f"{label}: 周数={n} 周均值={wk.mean():.4%} 周std={wk.std(ddof=1):.4%} "
          f"t={t:.3f} p={p:.4f}")
    return wk


def main():
    print(f"data={DATA}")
    print(f"sha256={sha256(DATA)}")
    df = pd.read_csv(DATA, dtype={"code": str})
    df["date"] = pd.to_datetime(df["date"])
    print(f"rows={len(df)} codes={df['code'].nunique()} "
          f"dates={df['date'].min().date()}..{df['date'].max().date()} "
          f"ndates={df['date'].nunique()}")
    dup = df.duplicated(["date", "code"]).sum()
    print(f"dup(date,code)={dup}")
    print(f"isST missing rows={df['isST'].isna().sum()} "
          f"isST==1 rows={int((df['isST']==1).sum())} "
          f"isST==0 rows={int((df['isST']==0).sum())}")
    last = df.groupby("code")["date"].max()
    print(f"codes last_date<max_date (含退市/停牌未归近似)="
          f"{int((last < df['date'].max()).sum())}")

    dates = np.sort(df["date"].unique())
    codes = np.sort(df["code"].unique())
    di = {d: i for i, d in enumerate(dates)}
    ci = {c: i for i, c in enumerate(codes)}
    T, N = len(dates), len(codes)
    print(f"matrix T={T} N={N}")

    def mat(col):
        m = np.full((T, N), np.nan)
        m[df["date"].map(di).to_numpy(), df["code"].map(ci).to_numpy()] = \
            df[col].to_numpy(dtype=float)
        return m

    O, H, L, C, V, PC, ST = (mat(c) for c in
                             ["open", "high", "low", "close", "volume",
                              "prev_close", "isST"])

    # ---- 市场等权指数 ----
    elig_idx = (ST == 0) & np.isfinite(C) & (C >= 3)
    prevC = np.vstack([np.full((1, N), np.nan), C[:-1]])
    ret = np.where(elig_idx & np.isfinite(prevC) & (prevC > 0) & (C > 0),
                   C / prevC - 1.0, np.nan)
    cnt = np.isfinite(ret).sum(axis=1)
    daily = np.zeros(T)
    ok_day = cnt > 0
    daily[ok_day] = np.nansum(np.where(np.isfinite(ret[ok_day]), ret[ok_day], 0.0),
                              axis=1) / cnt[ok_day]
    daily[0] = 0.0  # 首日无前收盘，指数=1
    zero_days = [str(pd.Timestamp(dates[i]).date()) for i in range(1, T) if cnt[i] == 0]
    print(f"[指数] eligible=0日(isST全缺失,fail-closed,指数当日收益记0顺延)="
          f"{len(zero_days)} {zero_days}")
    index = np.cumprod(1.0 + daily)
    ma60 = pd.Series(index).rolling(60).mean().to_numpy()
    above = index > ma60  # ma60 nan -> False, 用 valid 区分
    ma_valid = np.isfinite(ma60)
    peak = np.maximum.accumulate(index)
    mdd_idx = float(np.min(index / peak - 1.0))
    print(f"[指数] eligible/日 min={cnt[1:].min()} median={int(np.median(cnt[1:]))} "
          f"max={cnt[1:].max()}; 终值={index[-1]:.4f} 最大回撤={mdd_idx:.2%}; "
          f"MA60可用首日={pd.Timestamp(dates[np.argmax(ma_valid)]).date()} "
          f"指数在MA60上天数={int((above & ma_valid).sum())}/{int(ma_valid.sum())}")

    # ---- 信号漏斗 ----
    c_df = pd.DataFrame(C)
    v_df = pd.DataFrame(V)
    prior_max = c_df.shift(1).rolling(20).max().to_numpy()
    prior_cnt_c = c_df.shift(1).rolling(20).count().to_numpy()
    prior_vmean = v_df.shift(1).rolling(20).mean().to_numpy()
    prior_cnt_v = v_df.shift(1).rolling(20).count().to_numpy()

    print("[漏斗] 信号筛选")
    m0 = np.ones((T, N), dtype=bool)
    print(f"  全部矩阵格={T*N} 有行格={int(np.isfinite(C).sum())}")
    m1 = np.isfinite(C) & (C > 0) & np.isfinite(V) & (V > 0)
    print(f"  信号日 close/volume 有限>0: {int(m1.sum())}")
    m2 = m1 & (prior_cnt_c == 20) & (prior_cnt_v == 20) & np.isfinite(prior_max) \
        & np.isfinite(prior_vmean) & (prior_vmean > 0)
    print(f"  +前20日窗口完整(20/20): {int(m2.sum())}")
    m3 = m2 & (ST == 0)
    print(f"  +isST==0(缺失fail-closed): {int(m3.sum())} "
          f"(此步剔 {int(m2.sum()-m3.sum())})")
    m4 = m3 & (C >= 3)
    print(f"  +close>=3: {int(m4.sum())} (此步剔 {int(m3.sum()-m4.sum())})")
    m5 = m4 & (C > prior_max)
    print(f"  +close>前20日close最大值(突破): {int(m5.sum())}")
    sig = m5 & (V > 1.5 * prior_vmean)
    print(f"  +volume>1.5x前20日均量(放量)=信号: {int(sig.sum())}")
    # 信号只能落在 t+11<=T-1 才能完整持有
    sig_idx = np.argwhere(sig)
    sig_full = sig_idx[sig_idx[:, 0] + 11 <= T - 1]
    print(f"  信号中 t+11 超出数据尾(无法完整持有): "
          f"{len(sig_idx)-len(sig_full)}; 可评估信号={len(sig_full)}")

    # ---- 入场/离场可成交性（对任意 t 的逐股判定，矩阵化）----
    def trade_gross(t):
        """信号日 t 的全体股票 gross 收益与剔除原因计数。返回 gross 向量(N, nan=不可成交)。"""
        e, x = t + 1, t + 11
        entry_ok = np.isfinite(O[e]) & (O[e] > 0) & np.isfinite(V[e]) & (V[e] > 0)
        pc_e = np.where(np.isfinite(PC[e]) & (PC[e] > 0), PC[e], C[t])
        sealed_up = entry_ok & np.isfinite(H[e]) & np.isfinite(L[e]) & (L[e] > 0) \
            & (O[e] >= pc_e * 1.095) & ((H[e] - L[e]) / L[e] <= 0.001)
        exit_ok = np.isfinite(C[x]) & (C[x] > 0) & np.isfinite(V[x]) & (V[x] > 0)
        pc_x = PC[x]
        sealed_dn = exit_ok & np.isfinite(H[x]) & np.isfinite(L[x]) & (L[x] > 0) \
            & np.isfinite(pc_x) & (pc_x > 0) \
            & (C[x] <= pc_x * 0.905) & ((H[x] - L[x]) / L[x] <= 0.001)
        ok = entry_ok & ~sealed_up & exit_ok & ~sealed_dn
        gross = np.where(ok, C[x] / np.where(ok, O[e], 1.0) - 1.0, np.nan)
        return gross, entry_ok, sealed_up, exit_ok, sealed_dn, ok

    # 对照：每个信号日的 eligible 等权 gross（缓存）
    sig_dates = sorted(set(sig_full[:, 0].tolist()))
    ctrl_gross_by_t = {}
    for t in sig_dates:
        gross, *_ = trade_gross(t)
        elig = (ST[t] == 0) & np.isfinite(C[t]) & (C[t] >= 3) & np.isfinite(gross)
        ctrl_gross_by_t[t] = float(np.mean(gross[elig])) if elig.sum() else np.nan
    print(f"[对照] 信号日数={len(sig_dates)} 对照缺失日="
          f"{sum(1 for v in ctrl_gross_by_t.values() if not np.isfinite(v))}")

    # ---- 信号逐笔 ----
    rows = []
    n_entry_bad = n_sealed_up = n_exit_bad = n_sealed_dn = 0
    cache = {}
    for t, j in sig_full:
        if t not in cache:
            cache[t] = trade_gross(t)
        gross, entry_ok, sealed_up, exit_ok, sealed_dn, ok = cache[t]
        if not entry_ok[j]:
            n_entry_bad += 1
            continue
        if sealed_up[j]:
            n_sealed_up += 1
            continue
        if not exit_ok[j]:
            n_exit_bad += 1
            continue
        if sealed_dn[j]:
            n_sealed_dn += 1
            continue
        rows.append((t, j, gross[j], ctrl_gross_by_t[t]))
    print(f"[漏斗] 可评估信号={len(sig_full)} 入场缺价/停牌剔={n_entry_bad} "
          f"入场封涨停近似剔={n_sealed_up} 离场缺价/停牌剔={n_exit_bad} "
          f"离场封跌停近似剔={n_sealed_dn} 可成交={len(rows)}")

    tr = pd.DataFrame(rows, columns=["t", "j", "gross", "ctrl_gross"])
    tr["date"] = pd.DatetimeIndex(dates[tr["t"].to_numpy()])
    tr["code"] = [codes[j] for j in tr["j"]]
    for c in COSTS:
        tr[f"net_{c}"] = (1 + tr["gross"]) * (1 - c) - 1
    tr["ctrl_net"] = (1 + tr["ctrl_gross"]) * (1 - 0.005) - 1
    tr["diff"] = tr["net_0.005"] - tr["ctrl_net"]
    tr["state"] = ["未知" if not ma_valid[t] else ("上" if above[t] else "下")
                   for t in tr["t"]]
    print(f"可成交信号日期范围 {tr['date'].min().date()}..{tr['date'].max().date()} "
          f"涉及股票={tr['code'].nunique()} 信号日数={tr['date'].nunique()}")

    print("\n[总样本] 逐笔净收益")
    for c in COSTS:
        fmt_stats(f"net@{c:.2%}", tr[f"net_{c}"])
        term = 1 + tr[f"net_{c}"]
        print(f"  终值倍数@{c:.2%} median={term.median():.4f} "
              f"p10={term.quantile(0.10):.4f} p90={term.quantile(0.90):.4f}")
    fmt_stats("gross", tr["gross"])
    fmt_stats("对照净@0.5%(逐笔匹配同日)", tr["ctrl_net"])
    fmt_stats("差值(信号-对照)@0.5%", tr["diff"])

    print("\n[按年] 净@0.5%（信号年）")
    for y, g in tr.groupby(tr["date"].dt.year):
        fmt_stats(f"{y}", g["net_0.005"])
        print(f"  {y} 对照mean={g['ctrl_net'].mean():.4%} "
              f"差值mean={g['diff'].mean():.4%} 差值median={g['diff'].median():.4%}")

    print("\n[市场状态] 信号日等权指数 vs MA60，净@0.5%")
    for s in ["上", "下", "未知"]:
        g = tr[tr["state"] == s]
        if len(g):
            fmt_stats(f"MA60{s}", g["net_0.005"])
            print(f"  MA60{s} 对照mean={g['ctrl_net'].mean():.4%} "
                  f"差值mean={g['diff'].mean():.4%} 差值median={g['diff'].median():.4%}")

    print("\n[两段] 按信号日期中位切分，净@0.5%")
    med_date = tr["date"].median()
    print(f"切分日(信号日期中位)={med_date.date()}")
    for lab, g in [("前半", tr[tr["date"] <= med_date]),
                   ("后半", tr[tr["date"] > med_date])]:
        fmt_stats(lab, g["net_0.005"])
        print(f"  {lab} {g['date'].min().date()}..{g['date'].max().date()} "
              f"对照mean={g['ctrl_net'].mean():.4%} 差值mean={g['diff'].mean():.4%}")

    print("\n[按周等权t] 信号周聚合")
    wk = weekly_t(tr["date"], tr["net_0.005"].to_numpy(), "净@0.5%周均值")
    weekly_t(tr["date"], tr["diff"].to_numpy(), "差值周均值")
    for s in ["上", "下"]:
        g = tr[tr["state"] == s]
        weekly_t(g["date"], g["net_0.005"].to_numpy(), f"MA60{s}净@0.5%周均值")
        weekly_t(g["date"], g["diff"].to_numpy(), f"MA60{s}差值周均值")
    cum = np.cumprod(1 + wk.to_numpy())
    mdd_wk = float(np.min(cum / np.maximum.accumulate(cum) - 1))
    print(f"周均值复利终值={cum[-1]:.4f} 最大回撤={mdd_wk:.2%} "
          f"(周等权均值复利，非组合净值，重叠持仓未建模)")

    print("\nformal_pass=0（未做五线判定+代码末位奇偶分半两半全过，不报过线候选）")
    print("试次=1（冻结单一规则，未扫参；累计试次未核实）")


if __name__ == "__main__":
    main()

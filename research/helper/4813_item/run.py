#!/usr/bin/env python3
"""4813 策略相关性矩阵：透明近似周频策略集（非冻结规则复刻），formal_pass=0。
信号=上周最后交易日收盘后形成；入场=本周首个交易日开盘；离场=本周最后交易日收盘。
成本近似：每周全换手，净收益=(1+毛收益)*(1-c)-1，c=0.5%（另报0.25%/1%终值）。
空篮周收益=0（现金，不计成本）。
"""
import itertools
import numpy as np
import pandas as pd

DATA = "/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
OUTDIR = "/home/hatch/workspace/helper_4813"

df = pd.read_csv(DATA, usecols=["date", "code", "open", "close", "prev_close",
                                 "isST", "turnover", "volume"],
                 dtype={"code": str})
df["date"] = pd.to_datetime(df["date"])
df["code"] = df["code"].str.zfill(6)
print(f"rows={len(df)} codes={df.code.nunique()} dates={df.date.min().date()}..{df.date.max().date()} "
      f"trading_days={df.date.nunique()}")

def piv(col):
    return df.pivot(index="date", columns="code", values=col).sort_index()

close, open_, prev_close = piv("close"), piv("open"), piv("prev_close")
isST, turnover, volume = piv("isST"), piv("turnover"), piv("volume")
dates = close.index
print(f"matrix {close.shape[0]} days x {close.shape[1]} codes")

# ---- 特征（全部只用信号日及之前数据）----
turn20 = turnover.rolling(20, min_periods=20).mean()
ret5 = close / close.shift(5) - 1
mom = close.shift(5) / close.shift(60) - 1            # 12-1周动量近似: 60日窗跳过最近5日
prior20max = close.shift(1).rolling(20, min_periods=20).max()
priorvol20 = volume.shift(1).rolling(20, min_periods=20).mean()
breakout = (close > prior20max) & (volume >= 1.5 * priorvol20)
limitup = (close / prev_close - 1 >= 0.095)           # 非ST 10%涨停近似(信号日)

# ---- 周划分 ----
iso = dates.isocalendar()
week_key = list(zip(iso["year"].astype(int), iso["week"].astype(int)))
weeks = []  # (key, [idx...])
for i, k in enumerate(week_key):
    if weeks and weeks[-1][0] == k:
        weeks[-1][1].append(i)
    else:
        weeks.append((k, [i]))
print(f"calendar_weeks_in_data={len(weeks)}")

STRATS = ["S1_EW", "S2_COLD", "S3_REV5", "S4_MOM", "S5_BRK", "S6_LU"]
LABELS = {
    "S1_EW": "等权主板(合格池)",
    "S2_COLD": "低换手冷门池(20日均换手分位≤20%)",
    "S3_REV5": "5日跌幅最大五分位反转",
    "S4_MOM": "12-1周动量Q5近似(60-5日)",
    "S5_BRK": "放量突破20日新高篮子(量≥1.5×20日均量)",
    "S6_LU": "涨停次日篮子(信号日涨停→次交易日开盘买)",
}

rows, pool_rows = [], []
dropped = []
for wi in range(1, len(weeks)):
    sig = weeks[wi - 1][1][-1]
    ent, ext = weeks[wi][1][0], weeks[wi][1][-1]
    if sig < 60:
        dropped.append((str(dates[ent].date()), "warmup<60d"))
        continue
    c_sig, o_ent, c_ext = close.iloc[sig], open_.iloc[ent], close.iloc[ext]
    elig = ((isST.iloc[sig] == 0) & (c_sig >= 3) & (o_ent > 0) & (c_ext > 0)
            & (o_ent < c_sig * 1.095))  # 入场日近似封板(开盘≥信号收盘+9.5%)不可买,剔除
    n_elig = int(elig.sum())
    if n_elig < 500:  # isST/turnover缺失段(如2026-12-09起)信号周不可用
        dropped.append((str(dates[ent].date()), f"eligible={n_elig}<500"))
        continue
    indiv = (c_ext / o_ent - 1).where(elig)

    def quintile(feat, low=True):
        f = feat.iloc[sig].where(elig)
        pct = f.rank(pct=True)
        return (pct <= 0.20) if low else (pct > 0.80)

    masks = {
        "S1_EW": elig,
        "S2_COLD": elig & quintile(turn20, low=True),
        "S3_REV5": elig & quintile(ret5, low=True),
        "S4_MOM": elig & quintile(mom, low=False),
        "S5_BRK": elig & breakout.iloc[sig].fillna(False),
        "S6_LU": elig & limitup.iloc[sig].fillna(False),
    }
    row = {"entry_date": dates[ent], "signal_date": dates[sig], "exit_date": dates[ext],
           "hold_days": ext - ent + 1, "n_elig": n_elig}
    prow = {"entry_date": dates[ent]}
    for s in STRATS:
        m = masks[s]
        vals = indiv[m.fillna(False)]
        prow[s] = int(m.sum())
        row[s] = float(vals.mean()) if len(vals) else 0.0  # 空篮=现金0
        row[s + "_empty"] = int(len(vals) == 0)
    rows.append(row); pool_rows.append(prow)

W = pd.DataFrame(rows).set_index("entry_date")
P = pd.DataFrame(pool_rows).set_index("entry_date")
print(f"usable_weeks={len(W)} entry {W.index.min().date()}..{W.index.max().date()} "
      f"signal {W.signal_date.min().date()}..{W.signal_date.max().date()}")
print(f"dropped_weeks={len(dropped)} {dropped}")
print(f"avg_eligible={W.n_elig.mean():.1f} avg_hold_days={W.hold_days.mean():.2f} "
      f"min_eligible={int(W.n_elig.min())}@{W.n_elig.idxmin().date()}")
for s in STRATS:
    print(f"pool {s}: avg_n={P[s].mean():.1f} min={P[s].min()} max={P[s].max()} "
          f"empty_weeks={int(W[s+'_empty'].sum())}")

gross = W[STRATS]
def net(c):
    n = (1 + gross) * (1 - c) - 1
    for s in STRATS:  # 空篮不计成本
        n.loc[W[s + "_empty"] == 1, s] = 0.0
    return n
net05, net025, net10 = net(0.005), net(0.0025), net(0.01)

def stats(r):
    cum = (1 + r).cumprod()
    dd = (cum / cum.cummax() - 1).min()
    return dict(term=float(cum.iloc[-1]), mean=float(r.mean()), sd=float(r.std()),
                annvol=float(r.std() * np.sqrt(52)),
                t=float(r.mean() / (r.std() / np.sqrt(len(r)))) if r.std() > 0 else np.nan,
                maxdd=float(dd))

ST = {s: stats(net05[s]) for s in STRATS}
TERM = {c: {s: float((1 + net(c)[s]).prod()) for s in STRATS} for c in (0.0025, 0.005, 0.01)}
for s in STRATS:
    a = ST[s]
    print(f"{s} {LABELS[s]}: term@0.5%={a['term']:.4f} mean_wk={a['mean']*100:.3f}% "
          f"sd_wk={a['sd']*100:.3f}% annvol={a['annvol']*100:.1f}% t={a['t']:.2f} maxDD={a['maxdd']:.4f} "
          f"term025={TERM[0.0025][s]:.4f} term10={TERM[0.01][s]:.4f}")

# ---- 相关矩阵: 全样本 / 两段 / 对EW残差 ----
half = len(net05) // 2
seg1, seg2 = net05.iloc[:half], net05.iloc[half:]
print(f"segments: seg1 {seg1.index.min().date()}..{seg1.index.max().date()} n={len(seg1)}; "
      f"seg2 {seg2.index.min().date()}..{seg2.index.max().date()} n={len(seg2)}")
corr_full = net05.corr(method="pearson")
corr_s1, corr_s2 = seg1.corr(), seg2.corr()
corr_spear = net05.corr(method="spearman")
for name, cm in [("PEARSON_FULL", corr_full), ("PEARSON_SEG1", corr_s1),
                 ("PEARSON_SEG2", corr_s2), ("SPEARMAN_FULL", corr_spear)]:
    print(f"\n{name}\n{cm.round(3).to_string()}")

# 残差相关: 各策略对S1_EW回归(截距+斜率)后残差的Pearson
resid = pd.DataFrame(index=net05.index)
x = net05["S1_EW"].values
X = np.column_stack([np.ones(len(x)), x])
betas = {}
for s in STRATS[1:]:
    coef, *_ = np.linalg.lstsq(X, net05[s].values, rcond=None)
    betas[s] = coef[1]
    resid[s] = net05[s].values - X @ coef
corr_resid = resid.corr()
print(f"\nbeta_vs_EW: " + " ".join(f"{s}={betas[s]:.3f}" for s in STRATS[1:]))
print(f"\nRESIDUAL_CORR_vs_EW\n{corr_resid.round(3).to_string()}")

def mean_abs(cm, combo):
    vals = [abs(cm.loc[a, b]) for a, b in itertools.combinations(combo, 2)]
    return float(np.mean(vals)), float(np.max(vals))

cands = STRATS[1:]  # EW是市场基准,不进独立组合候选
print("\nPAIRS among S2-S6 ranked by mean|corr| full:")
pair_rank = sorted(itertools.combinations(cands, 2), key=lambda c: mean_abs(corr_full, c)[0])
for c in pair_rank:
    print(f"  {c}: corr_full={corr_full.loc[c[0],c[1]]:.3f} seg1={corr_s1.loc[c[0],c[1]]:.3f} "
          f"seg2={corr_s2.loc[c[0],c[1]]:.3f} resid={corr_resid.loc[c[0],c[1]]:.3f}")

print("\nTRIPLES among S2-S6 ranked by mean|corr| full:")
trip_rank = sorted(itertools.combinations(cands, 3), key=lambda c: mean_abs(corr_full, c)[0])
trip_info = []
for c in trip_rank:
    mf, xf = mean_abs(corr_full, c)
    m1, _ = mean_abs(corr_s1, c); m2, _ = mean_abs(corr_s2, c)
    mr, _ = mean_abs(corr_resid, c)
    combo_r = net05[list(c)].mean(axis=1)  # 等权周再平衡组合(成本已含在各腿)
    cs = stats(combo_r)
    avg_sd = np.mean([ST[s]["sd"] for s in c])
    trip_info.append(dict(combo=c, mf=mf, xf=xf, m1=m1, m2=m2, mr=mr,
                          combo_sd=cs["sd"], avg_sd=float(avg_sd),
                          vol_ratio=float(cs["sd"] / avg_sd), term=cs["term"],
                          mean=cs["mean"], maxdd=cs["maxdd"]))
    print(f"  {c}: mean|corr| full={mf:.3f} max={xf:.3f} seg1={m1:.3f} seg2={m2:.3f} "
          f"resid={mr:.3f} combo_sd_wk={cs['sd']*100:.3f}% avg_sd={avg_sd*100:.3f}% "
          f"vol_ratio={cs['sd']/avg_sd:.3f} term={cs['term']:.4f} maxDD={cs['maxdd']:.4f}")

best = trip_info[0]
# 最独立三条的滚动26周两两相关范围
roll = {}
for a, b in itertools.combinations(best["combo"], 2):
    rc = net05[a].rolling(26).corr(net05[b]).dropna()
    roll[(a, b)] = (float(rc.min()), float(rc.max()), float(rc.iloc[-1]))
    print(f"rolling26 corr {a}-{b}: min={rc.min():.3f} max={rc.max():.3f} last={rc.iloc[-1]:.3f}")

# 逐年终值@0.5%(按入场年连乘)
years = sorted(net05.index.year.unique())
year_term = {y: {s: float((1 + net05[net05.index.year == y][s]).prod()) for s in STRATS}
             for y in years}
seg_term = {s: (float((1 + seg1[s]).prod()), float((1 + seg2[s]).prod())) for s in STRATS}
for y in years:
    print(f"year {y}: " + " ".join(f"{s}={year_term[y][s]:.4f}" for s in STRATS))
for s in STRATS:
    print(f"seg_term {s}: seg1={seg_term[s][0]:.4f} seg2={seg_term[s][1]:.4f}")

offdiag = [abs(corr_full.loc[a, b]) for a, b in itertools.combinations(cands, 2)]
print(f"\nmean|offdiag corr| S2-S6 full={np.mean(offdiag):.3f}; "
      f"corr_vs_EW: " + " ".join(f"{s}={corr_full.loc[s,'S1_EW']:.3f}" for s in cands))
print("formal_pass=0")

# ---------------- report.md ----------------
def md_corr(cm, cols):
    head = "| | " + " | ".join(cols) + " |"
    sep = "|---|" + "---|" * len(cols)
    body = "\n".join(f"| {r} | " + " | ".join(f"{cm.loc[r, c]:.3f}" for c in cols) + " |"
                     for r in cols)
    return "\n".join([head, sep, body])

bc = "+".join(best["combo"])
concl = (f"最独立三条为{bc}（全样本两两平均|相关|={best['mf']:.3f}、段1={best['m1']:.3f}、段2={best['m2']:.3f}、"
         f"对等权残差平均|相关|={best['mr']:.3f}，等权组合周波动为单腿均值的{best['vol_ratio']:.3f}倍），"
         f"但六条近似策略对等权主板相关0.86–0.99量级、独立性主要是相对的；formal_pass=0，不报过线。")
# 用实测corr_vs_EW范围替换上面占位量级
ew_corrs = [corr_full.loc[s, "S1_EW"] for s in cands]
concl = (f"最独立三条为{bc}（全样本两两平均|相关|={best['mf']:.3f}、段1={best['m1']:.3f}、段2={best['m2']:.3f}、"
         f"对等权残差平均|相关|={best['mr']:.3f}，等权组合周波动为单腿均值的{best['vol_ratio']:.3f}倍），"
         f"但五条候选对等权主板相关{min(ew_corrs):.3f}–{max(ew_corrs):.3f}、独立性主要是相对的；formal_pass=0，不报过线。")

p2 = f"""| P2固定表 | 值 |
|---|---|
| 样本数 | 周频{len(W)}周；代码{close.shape[1]}只；平均合格池{W.n_elig.mean():.0f}只/周；各策略平均持仓见下表 |
| 区间 | 数据{dates.min().date()}..{dates.max().date()}；信号{W.signal_date.min().date()}..{W.signal_date.max().date()}；入场{W.index.min().date()}..{W.index.max().date()} |
| 宇宙/ST/退市 | 主板文件全池；合格池=isST=0（point-in-time，缺失即不合格）、信号日close≥3、入场开盘<信号收盘×1.095（近似封板不可买剔除）；退市/早结束票在有行期间正常入选、整周无行自动退出（终端清算收益未核实） |
| 入场离场 | 上周最后交易日收盘形成信号→本周首个交易日开盘等权买入→本周最后交易日收盘离场/再平衡（平均持有{W.hold_days.mean():.2f}个交易日）；离场日封跌停顺延未模拟（未核实），空篮周=现金0 |
| 成本0.25/0.5/1% | 每周全换手近似，净=(1+毛)×(1−c)−1；终值 """ + \
    "；".join(f"{s} {TERM[0.0025][s]:.4f}/{TERM[0.005][s]:.4f}/{TERM[0.01][s]:.4f}" for s in STRATS) + f""" |
| 终值中位p10p90 | N/A（单路径篮子终值，非截面分布）；@0.5%终值见下表 |
| 最大回撤 | """ + "；".join(f"{s} {ST[s]['maxdd']:.4f}" for s in STRATS) + f""" |
| 两段 | 段1入场{seg1.index.min().date()}..{seg1.index.max().date()}（{len(seg1)}周）/段2 {seg2.index.min().date()}..{seg2.index.max().date()}（{len(seg2)}周）；段终值@0.5% """ + \
    "；".join(f"{s} {seg_term[s][0]:.4f}/{seg_term[s][1]:.4f}" for s in STRATS) + f""" |
| 逐年 | @0.5%按入场年连乘：""" + "；".join(
        f"{y} " + " ".join(f"{s}={year_term[y][s]:.4f}" for s in STRATS) for y in years) + f""" |
| 按周t | 周净收益均值t（仅描述，非显著性判定）：""" + "；".join(f"{s} {ST[s]['t']:.2f}" for s in STRATS) + f""" |
| 对照组差值t | N/A（相关性量测，非策略vs对照判定） |
| 滚动样本外 | N/A（非策略验证）；最独立三条滚动26周两两相关范围见下 |
| 结论一句 | {concl} |"""

strat_table = "\n".join(
    f"| {s} | {LABELS[s]} | {P[s].mean():.1f} | {int(W[s+'_empty'].sum())} | {ST[s]['term']:.4f} | "
    f"{ST[s]['mean']*100:.3f}% | {ST[s]['sd']*100:.3f}% | {ST[s]['maxdd']:.4f} | "
    f"{corr_full.loc[s,'S1_EW']:.3f} |" + (f" {betas[s]:.3f} |" if s in betas else " — |")
    for s in STRATS)

trip_table = "\n".join(
    f"| {'+'.join(t['combo'])} | {t['mf']:.3f} | {t['xf']:.3f} | {t['m1']:.3f} | {t['m2']:.3f} | "
    f"{t['mr']:.3f} | {t['vol_ratio']:.3f} | {t['term']:.4f} | {t['maxdd']:.4f} |"
    for t in trip_info)

pair_table = "\n".join(
    f"| {a}+{b} | {corr_full.loc[a,b]:.3f} | {corr_s1.loc[a,b]:.3f} | {corr_s2.loc[a,b]:.3f} | "
    f"{corr_resid.loc[a,b]:.3f} |" for a, b in pair_rank)

roll_txt = "；".join(f"{a}-{b} min{v[0]:.3f}/max{v[1]:.3f}/末{v[2]:.3f}"
                     for (a, b), v in roll.items())

report = f"""# 4813 策略相关性矩阵：透明近似周频策略集的周收益相关与最独立组合

**声明：本项是透明近似策略集，不是已记录候选策略冻结规则的复刻**（冻结规则含公告事件、冷门定稿
参数、纸面规格等，本文件数据无法干净复刻）；结论只回答「这类收益来源彼此有多独立」，
不构成任何候选策略的有效性证据。formal_pass=0，不报过线候选。数字全部来自 `run.py`（`output.txt`），未推仓库。

{p2}

可复跑：`python3 ~/workspace/helper_4813/run.py > ~/workspace/helper_4813/output.txt 2>&1`（脚本同时重写本 report.md）

## 定义（漏斗）

- 数据 {len(df)} 行、{df.code.nunique()} 码、{dates.min().date()}..{dates.max().date()}（文件名标 20261211，文件实际到 {dates.max().date()}）。
- 周：ISO 周；信号=上周最后交易日收盘后，入场=本周首个交易日开盘，离场=本周最后交易日收盘。
  候选周中剔除：预热<60 交易日（动量窗）及合格池<500 的周（isST/turnover 自 2026-12-09 起缺失的信号周），
  共剔 {len(dropped)} 周，余 {len(W)} 周；平均合格池 {W.n_elig.mean():.0f} 只/周。
- 合格池：isST=0（point-in-time，缺失不合格）、信号日 close≥3、入场开盘>0 且 <信号收盘×1.095
  （近似封板不可买）、离场收盘>0。分位均在当周合格池内算。
- S1 等权主板=合格池等权（市场基准）；S2 低换手冷门=20日均换手分位≤20%；
  S3 反转=5日收益分位≤20%（跌幅最大五分位）；S4 动量=close(t−5)/close(t−60)−1 分位>80%（12-1周近似）；
  S5 突破=信号日 close>此前20日最高 close 且量≥1.5×此前20日均量；S6 涨停次日=信号日 close/prev_close−1≥9.5%，
  次交易日（本周首日）开盘买、持至周末收盘。
- 成本：每周全换手近似 @0.5%（净=(1+毛)×0.995−1，空篮周=0 不计成本）；真实换手低于全换手的策略
  （S1/S2）成本被高估、篮子小的策略滑点未计，均未核实——相关系数对常数成本平移不敏感，空篮周除外。

## 策略周收益概览（@0.5%成本）

| 策略 | 定义 | 平均持仓 | 空篮周 | 终值 | 周均 | 周波动 | 最大回撤 | 与S1相关 | β对S1 |
|---|---|---|---|---|---|---|---|---|---|
{strat_table}

## 相关矩阵（Pearson，周净收益）

全样本（{len(W)}周）：

{md_corr(corr_full, STRATS)}

段1（{seg1.index.min().date()}..{seg1.index.max().date()}，{len(seg1)}周）：

{md_corr(corr_s1, STRATS)}

段2（{seg2.index.min().date()}..{seg2.index.max().date()}，{len(seg2)}周）：

{md_corr(corr_s2, STRATS)}

对 S1 等权回归后的残差相关（剔除共同市场因子后还剩多少共动，S2–S6）：

{md_corr(corr_resid, cands)}

Spearman 全样本矩阵见 output.txt（与 Pearson 同序，未在正文重复）。

## 独立性排序（候选 S2–S6，S1 为基准不入选）

两两（按全样本|相关|升序）：

| 对 | 全样本 | 段1 | 段2 | 残差 |
|---|---|---|---|---|
{pair_table}

三条组合（按全样本平均|相关|升序；组合=三腿等权周再平衡，成本已含在各腿）：

| 组合 | 平均\\|相关\\|全 | 最大\\|相关\\|全 | 段1平均 | 段2平均 | 残差平均 | 组合波动/单腿均值 | 组合终值 | 组合最大回撤 |
|---|---|---|---|---|---|---|---|---|
{trip_table}

最独立三条 {bc} 的滚动26周两两相关：{roll_txt}。

## 解读与局限

- 五条候选对等权主板（S1）相关 {min(ew_corrs):.3f}–{max(ew_corrs):.3f}、β {min(betas.values()):.3f}–{max(betas.values()):.3f}：
  周频长仓篮子的共同市场因子占主导，所谓独立只能是相对排序；残差相关矩阵才是剔除市场后的真实共动，
  选组合时应同时看残差列（上表）。
- 最独立三条为 {bc}：全样本平均|相关| {best['mf']:.3f}（段1 {best['m1']:.3f}，与次选
  {'+'.join(trip_info[1]['combo'])} 的段1 {trip_info[1]['m1']:.3f} 接近、并非段1最优；段2 {best['m2']:.3f} 为各组合最低）、
  残差平均|相关| {best['mr']:.3f}，等权组合周波动压到单腿均值的 {best['vol_ratio']:.3f} 倍。
  若改按残差平均|相关|排序，最优是 {'+'.join(min(trip_info, key=lambda t: t['mr'])['combo'])}
  （{min(t['mr'] for t in trip_info):.3f}），与原始相关口径不一致——独立性结论对口径敏感，只报相对排序。
  次选与最差组合见上表全排序，不挑报。
- 合格池最小周 {int(W.n_elig.min())} 只（入场 {W.n_elig.idxmin().date()}）：普涨后大量股票入场日开盘近似封板被剔除，
  是可执行口径的真实收缩而非数据缺口；该周各篮子构成与常态周差异大，对相关有单周影响（未做剔除敏感性，未核实）。
- 终值普遍远低于1主因是每周全换手×0.5%成本假设（{len(W)}周累计拖累量级 (0.995)^{len(W)}≈{0.995**len(W):.3f}），
  终值只作 P2 完整性记录，不作任何策略收益结论。
- 机械关系提醒：S3 反转与 S4 动量信号窗相邻、S5 突破与 S6 涨停同属强势延续，相关符号含构造性成分，
  不能当作两条独立 alpha 的证据；S6 篮子小（平均 {P['S6_LU'].mean():.1f} 只）、S5 平均 {P['S5_BRK'].mean():.1f} 只，
  其周收益噪声与不可成交（封板剔除只做了开盘近似）均未核实。
- 本项固定 6 条近似策略、无参数扫描（试次=6 条定义本身）；未做五线/分半判定，formal_pass=0。
- 未核实项：复权口径（close 是否复权、除权周收益）、离场封跌停顺延、真实换手与滑点、
  2026-12-09 起 isST/turnover 缺失段被整周剔除对尾部相关的影响、冻结候选规则的真实周收益相关（需各自纸面账本积累）。
"""

with open(f"{OUTDIR}/report.md", "w") as f:
    f.write(report)
print(f"\nwrote {OUTDIR}/report.md")
print("CONCLUSION:", concl)

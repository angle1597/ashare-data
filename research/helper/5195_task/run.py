#!/usr/bin/env python3
"""5195 62池资金容量: 前20日日均成交额(data-3y)1%/2%/5%上限 x 10万/100万/1000万.
版本: 62 det版(D+门确定性化, 非原D+门lag1收盘买随机版, 非burst-day版):
主板3446全池(不分半), point-in-time isST剔除含退市, RAW价>=3, 上市>=120日,
近61日无|收益|>25%, r20分位>0.6 且 amt20分位<=0.20 且 off60分位<=0.20,
信号日主板等权MA20门开, T+1开盘入(跳空<9.5%, T+1可执行), 按amt20升序填8槽,
持10日收盘出(封跌停/停牌顺延, 窗口末强制结清标记).
成交额: 只用 ~/workspace/data-3y 日线 amount(元); amt20=信号日含在内前20个
面板交易日 amount 均值, 20日须全有>0值否则NaN(不合格/不可成交, 不编造).
data-3y amount 区间2023-12-12..2026-12-08, 2026-12-09起amount全空(新浪补数无此字段)
-> 窗口入场2024-01-10(首个amt20可算信号日次日)..2026-11-30; 2021-23段未核实.
容量模型事前定: partial fill, 实际投入=min(槽当时资本, cap%*amt20), 超限现金闲置
至离场并回槽; 可成交比例=实际/意愿(逐笔均值/中位/资金加权/全额占比).
成本主口径0.5%(容量矩阵), 无上限另报0.25%/1%. 未含整手取整/冲击随参与率上升/
卖出端容量/分红税单独调整, 均未核实, 真实衰减只会更重(下限估计).
只估容量不立规则不判五线, formal_pass=0. 试验: 3上限x3资金+无上限确定性矩阵.
与2653区别: 2653用信号日单日成交额+奇偶分半+2021-26全窗; 本项前20日均额+全池+data-3y窗.
"""
import hashlib, os, sys, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as sw
HERE = os.path.dirname(os.path.abspath(__file__))
W = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/workspace/18w-work")
D3 = sys.argv[2] if len(sys.argv) > 2 else os.path.expanduser(
    "~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
LINES = []
def log(*a):
    s = " ".join(str(x) for x in a); LINES.append(s); print(s, flush=True)
for f, exp in ((f"{W}/data/cache_full5_v2.npz", "d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605"),
               (f"{W}/bs_aligned_v2.npz", "9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf")):
    h = hashlib.sha256()
    with open(f, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""): h.update(chunk)
    log(f"INPUT {f} sha256={h.hexdigest()} bytes={os.path.getsize(f)}")
    assert h.hexdigest() == exp, "SHA mismatch STOP"
log(f"INPUT {D3} bytes={os.path.getsize(D3)} (amount源, 内容随16:30增量变, 不assert sha)")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); RAW = bs["close_bs"].astype(float); AMT_BS = bs["amt"].astype(float)
T, N = C.shape
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
# --- data-3y amount aligned to panel ---
df = pd.read_csv(D3, usecols=["date", "symbol", "amount"])
amt_days = sorted(df.loc[df["amount"].notna(), "date"].unique())
log(f"DATA3Y rows={len(df)} date={df['date'].min()}..{df['date'].max()} amount_nonnull_days={len(amt_days)} "
    f"{amt_days[0]}..{amt_days[-1]} amount_null_rows={int(df['amount'].isna().sum())} (2026-12-09起全空=缺口未核实)")
piv = df.pivot_table(index="date", columns="symbol", values="amount", aggfunc="first")
piv = piv.reindex(index=days, columns=syms)
AMT = piv.values.astype(float)
both = np.isfinite(AMT) & np.isfinite(AMT_BS) & (AMT > 0) & (AMT_BS > 0)
rel = np.abs(AMT[both] / AMT_BS[both] - 1)
log(f"AMT_XCHECK data3y_vs_bs matched_cells={int(both.sum())} exact_share={float((rel==0).mean()):.4f} "
    f"rel_diff_p99={float(np.quantile(rel,0.99)):.6f} (仅核对, 计算只用data3y)")
# amt20: 20 panel days ending signal day, all 20 valid >0
valid_amt = np.isfinite(AMT) & (AMT > 0)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:] - cs[:-w]; return out
cnt20 = rsum(valid_amt.astype(float), 20)
amt20 = np.where(cnt20 >= 20, rsum(np.where(valid_amt, AMT, 0.0), 20) / 20.0, np.nan)
amt20[:19] = np.nan
# --- panel features (2653/2601 lineage) ---
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:] / Cf[:-1] - 1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R); valid = np.isfinite(C) & ~bad
mret_mask = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mr = np.array([Rc[t, mret_mask[t]].mean() if mret_mask[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1 + mr); above = lvl > pd.Series(lvl).rolling(20).mean().values
Lf = np.where(np.isfinite(L), L, Cf)
dnS = traded & (R <= -0.095) & (Cf <= Lf * 1.001)
bad60 = rsum(bad.astype(float), 61)
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:] / Cf[:-20] - 1
Hf = np.where(np.isfinite(H), H, Cf)
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf / hi60 - 1; nhist = np.cumsum(traded, 0)
with np.errstate(invalid="ignore", divide="ignore"):
    open_gap = np.full_like(C, np.nan); open_gap[1:] = O[1:] / Cf[:-1] - 1
tradable_entry = traded & np.isfinite(O) & (O > 0) & np.isfinite(open_gap) & (open_gap < 0.095)
def pct_within(x, elig):
    Pp = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); Pp[t, idx] = (o + 0.5) / len(idx)
    return Pp
s0 = days.index("2024-01-10"); e0 = days.index("2026-11-30"); ND = e0 - s0 + 1
log(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} nav={days[s0]}..{days[e0]} ndays={ND}")
elig = (traded & (nhist >= 120) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60)
        & main & (~ISST) & np.isfinite(RAW) & (RAW >= 3) & np.isfinite(amt20) & (amt20 > 0))
mask = elig & (pct_within(r20, elig) > 0.6) & (pct_within(amt20, elig) <= 0.20) & (pct_within(off60, elig) <= 0.2)
cands = [None] * T; cand_days = 0
for t in range(s0, e0 + 1):
    if not above[t-1]: continue
    idx = np.where(mask[t-1] & tradable_entry[t])[0]
    if len(idx): cands[t] = idx; cand_days += 1
log(f"FUNNEL elig_stockdays={int(elig[s0-1:e0].sum())} cand_stockdays={int(mask[s0-1:e0].sum())} "
    f"gate_open_entry_days_with_cand={cand_days} nav_days={ND}")
CAPS = [None, 0.01, 0.02, 0.05]; CAPITALS = [100000, 1000000, 10000000]
def run(cap, capital, cost=0.005, K=8, Hd=10):
    slot = np.full(K, capital / K); hold = [-1]*K; exd = [0]*K; fr = [0.0]*K; opn = [0.0]*K
    eq = np.zeros(ND); st = dict(nent=0, ncapped=0, fracs=[], desired=0.0, filled=0.0, amts=[])
    for t in range(s0, e0 + 1):
        if t < e0 and cands[t] is not None:
            free = [j for j in range(K) if hold[j] < 0]
            if free:
                held = set(h for h in hold if h >= 0)
                cl = sorted([int(i) for i in cands[t] if int(i) not in held],
                            key=lambda i: (amt20[t-1, i], syms[i]))
                for j, i in zip(free, cl):
                    a20 = float(amt20[t-1, i])
                    f = 1.0 if cap is None else float(min(1.0, cap * a20 / slot[j]))
                    hold[j] = i; exd[j] = t + Hd; fr[j] = f; opn[j] = O[t, i]
                    st["nent"] += 1; st["fracs"].append(f); st["amts"].append(a20)
                    st["desired"] += slot[j]; st["filled"] += slot[j] * f
                    if f < 1.0: st["ncapped"] += 1
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e0):
                r = Cf[t, i] / opn[j] - 1
                slot[j] = slot[j] * ((1 - fr[j]) + fr[j] * (1 + r - cost)); hold[j] = -1
        eq[t - s0] = sum(slot[j] * ((1 - fr[j]) + fr[j] * Cf[t, hold[j]] / opn[j])
                         if hold[j] >= 0 else slot[j] for j in range(K)) / capital
    frs = np.array(st.pop("fracs")); amts = np.array(st.pop("amts"))
    st.update(terminal=float(eq[-1]), curve=eq,
              mean_frac=float(frs.mean()), median_frac=float(np.median(frs)),
              full_share=float((frs >= 1.0).mean()),
              yuan_frac=float(st["filled"] / st["desired"]),
              amt20_median=float(np.median(amts)), amt20_p10=float(np.quantile(amts, 0.1)))
    return st
def mdd(cur):
    ext = np.concatenate([[1.0], cur]); return float((ext / np.maximum.accumulate(ext) - 1).min())
def yearly(cur):
    out = {}
    for y in (2024, 2025, 2026):
        idx = [i for i, x in enumerate(days[s0:e0+1]) if int(x[:4]) == y]
        base = cur[idx[0]-1] if idx[0] > 0 else 1.0
        out[y] = float(cur[idx[-1]] / base)
    return out
def wk_series(cur):
    dd = pd.to_datetime(days[s0:e0+1]); iso = pd.Series(dd).dt.isocalendar()
    wk = iso.year.astype(str) + "-" + iso.week.astype(str).str.zfill(2)
    groups = list(wk.groupby(wk, sort=False).indices.values())
    ext = np.concatenate([[1.0], cur])
    return np.array([ext[idx[-1]+1] / ext[idx[0]] - 1 for idx in groups]), len(groups)
cells = {}
for cap in CAPS:
    for capital in CAPITALS:
        st = run(cap, capital)
        key = f"cap{'inf' if cap is None else int(cap*100)}_{capital}"
        cells[key] = st
        log(f"CAP cap={'inf' if cap is None else f'{cap:.0%}'} capital={capital} terminal={st['terminal']:.4f} "
            f"mdd={mdd(st['curve']):.4f} nent={st['nent']} ncapped={st['ncapped']} "
            f"mean_frac={st['mean_frac']:.4f} median_frac={st['median_frac']:.4f} "
            f"full_share={st['full_share']:.4f} yuan_frac={st['yuan_frac']:.4f} "
            f"amt20_median={st['amt20_median']:.0f} amt20_p10={st['amt20_p10']:.0f}")
for cap in (0.01, 0.02, 0.05):
    for capital in CAPITALS:
        log(f"DECAY cap={cap:.0%} capital={capital} "
            f"ratio_vs_uncapped={cells[f'cap{int(cap*100)}_{capital}']['terminal']/cells[f'capinf_{capital}']['terminal']:.4f}")
costs = {c: run(None, 100000, cost=c)["terminal"] for c in (0.0025, 0.005, 0.01)}
base = cells["capinf_100000"]; yy = yearly(base["curve"])
wr, nwk = wk_series(base["curve"])
wk_t = float(wr.mean() / (wr.std(ddof=1) / np.sqrt(len(wr))))
# main-board EW control over same window
ew = np.cumprod(1 + mr[s0:e0+1]); ew = ew / ew[0] * (1 + mr[s0])
ewr, _ = wk_series(ew / ew[0])
diff = wr - ewr
diff_t = float(diff.mean() / (diff.std(ddof=1) / np.sqrt(len(diff))))
log(f"BASE uncapped costs 0.25%={costs[0.0025]:.4f} 0.5%={costs[0.005]:.4f} 1%={costs[0.01]:.4f} "
    f"mdd={mdd(base['curve']):.4f} yearly2024/25/26=" + "/".join(f"{yy[y]:.4f}" for y in yy) +
    f" wk_t={wk_t:.3f} nweeks={nwk} ew_terminal={float(ew[-1]/ew[0]*(1+mr[s0])):.4f} wk_diff_t_vs_ew={diff_t:.3f}")
checks = total = 0
for capital in CAPITALS:
    vals = [cells[f"cap{c}_{capital}"]["terminal"] for c in (1, 2, 5)] + [cells[f"capinf_{capital}"]["terminal"]]
    total += 1; ok = all(vals[i] <= vals[i+1] + 1e-9 for i in range(3)); checks += ok
    log(f"CHECK mono_cap capital={capital} {'OK' if ok else 'FAIL'} vals=" + "/".join(f"{v:.4f}" for v in vals))
for c in (1, 2, 5):
    vals = [cells[f"cap{c}_{capital}"]["terminal"] for capital in CAPITALS]
    total += 1; ok = all(vals[i] >= vals[i+1] - 1e-9 for i in range(2)); checks += ok
    log(f"CHECK mono_capital cap={c}% {'OK' if ok else 'FAIL'} vals=" + "/".join(f"{v:.4f}" for v in vals))
log(f"CHECKS {checks}/{total} formal_pass=0 (非单调可为现金拖累砍亏损段, 非程序错误)")
c1 = cells["cap1_10000000"]; c1m = cells["cap1_1000000"]; c1s = cells["cap1_100000"]
concl = (f"62det全池data-3y窗{days[s0]}..{days[e0]}无上限@0.5%终值{base['terminal']:.4f}(nent={base['nent']}); "
         f"1%前20日均额上限: 10万可成交均值{c1s['mean_frac']:.4f}终值{c1s['terminal']:.4f}, "
         f"100万均值{c1m['mean_frac']:.4f}终值{c1m['terminal']:.4f}, "
         f"1000万均值{c1['mean_frac']:.4f}/全额占比{c1['full_share']:.4f}终值{c1['terminal']:.4f}"
         f"(衰减比{c1['terminal']/base['terminal']:.4f}); 1000万5%上限终值{cells['cap5_10000000']['terminal']:.4f}; "
         f"观察非过线 formal_pass=0。")
log("CONCLUSION " + concl)
open(os.path.join(HERE, "output.txt"), "w", encoding="utf-8").write("\n".join(LINES) + "\n")
def row(cap):
    lab = "无" if cap is None else f"{int(cap*100)}%"
    return f"| 上限{lab} | " + " | ".join(
        f"{cells[f'cap{'inf' if cap is None else int(cap*100)}_{capital}']['terminal']:.4f}"
        f"（均可成交{cells[f'cap{'inf' if cap is None else int(cap*100)}_{capital}']['mean_frac']:.4f}）"
        for capital in CAPITALS) + " |"
report = f"""# 5195 62池资金容量：前20日日均成交额1%/2%/5%上限×10万/100万/1000万（62 det版，观察非过线）

formal_pass=0（只估容量，不判五线、不报过线候选）

## P2固定表

| 项目 | 数值（全部从 output.txt 原样复制） |
|---|---|
| 样本数（笔数/独立周数） | 入场 nent={base['nent']} 笔（8槽 det 单路径），{nwk} 周；amt20 中位={base['amt20_median']:.0f} 元 p10={base['amt20_p10']:.0f} 元 |
| 区间 | {days[s0]}..{days[e0]}（{ND} 交易日，2026 残年至 11-30；data-3y amount 自 2023-12-12 起、2026-12-09 起全空，故窗口如此截取） |
| 宇宙与ST/退市口径 | 主板 {int(main.sum())} 全池不分半；point-in-time isST 剔除、含退市；RAW 价≥3、上市≥120 日、近61日无\\|收益\\|>25% |
| 入场离场时点 | 62 det 版：T 日信号（r20 分位>0.6、amt20 分位≤0.20、off60 分位≤0.20、信号日 MA20 门开），T+1 开盘入（跳空<9.5%，T+1 可执行），amt20 升序填 8 槽，持 10 日收盘出（封跌停/停牌顺延） |
| 成本0.25%/0.5%/1%三列 | 无上限终值 0.25%={costs[0.0025]:.4f} 0.5%={costs[0.005]:.4f} 1%={costs[0.01]:.4f}；容量矩阵在 0.5% 主口径 |
| 终值中位p10p90 | det 确定性单值 {base['terminal']:.4f}（无上限@0.5%）；p10/p90 未核实（无随机种子分布） |
| 最大回撤 | 无上限@0.5% mdd={mdd(base['curve']):.4f}；各格 mdd 见 output.txt CAP 行 |
| 两段2021-23/2024-26 | 2021-23 未核实（data-3y amount 2023-12-12 前无数据，不外推）；2024-26 段即本窗终值 {base['terminal']:.4f} |
| 逐年 | 2024={yy[2024]:.4f} 2025={yy[2025]:.4f} 2026(至11-30)={yy[2026]:.4f}（无上限@0.5%） |
| 按周等权t | wk_t={wk_t:.3f}（{nwk} 周，无上限@0.5% 自身周收益 t） |
| 对照组（主板等权+同期随机）及差值t | 主板等权同期终值={float(ew[-1]/ew[0]*(1+mr[s0])):.4f}，逐周配对差值 t={diff_t:.3f}；同期随机对照未核实（本项未跑） |
| 滚动样本外 | 未核实（本项未做，无新参数） |
| 结论一句 | {concl} |

可复跑：`python3 run.py [18w-work目录] [data-3y csv.gz路径]`（默认 ~/workspace/18w-work 与 ~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz；同目录写 output.txt/report.md）

## 容量模型（事前定）

- 版本口径：62 **det 版**（D+门确定性化：amt20 升序填槽、T+1 开盘入），不是原 62 定稿 D+门 lag1（T+1 收盘买、随机抽槽、2021-26 终值中位 2.535），也不是 burst-day 版；本窗终值不可与 2.535 直接比（窗口与入场时点都不同）。
- 成交额：只用 data-3y `amount`（元）。amt20 = 信号日含在内前 20 个面板交易日均值，20 日须全有 >0 值否则该股当日不合格（停牌/缺行不编造）。data-3y amount 非空日 {amt_days[0]}..{amt_days[-1]}，2026-12-09 起 amount/isST/turnover 全空（新浪补数无此字段）——该段容量未核实，窗口止于 2026-11-30 亦为持仓完整离场。价格/isST 沿 cache_full5_v2/bs_aligned_v2（SHA 在脚本内 assert）；amount 与 bs amt 交叉核对见 output.txt AMT_XCHECK 行（仅核对，计算只用 data-3y）。
- partial fill：实际投入 = min(该槽当时资本, 上限% × amt20)，超限部分现金闲置至离场并回槽，不跳过整笔、不改填其他股。可成交比例 = 实际/意愿，逐格报均值/中位/全额占比/资金加权（output.txt CAP 行）。
- 未含：整手（100股）取整、冲击成本随参与率上升、卖出端容量、分红税单独调整，均未核实——真实大资金衰减只会更重，本表为下限估计。amt20 为事前可知量（信号日收盘后可算），盘中可参与比例未核实。

## 终值矩阵（@0.5%，括号内逐笔可成交比例均值）

| 上限＼本金 | 10万 | 100万 | 1000万 |
|---|---|---|---|
{row(None)}
{row(0.01)}
{row(0.02)}
{row(0.05)}

衰减比（有上限/无上限）与逐格 ncapped/median_frac/full_share/yuan_frac 见 output.txt DECAY/CAP 行；单调性诊断 checks {checks}/{total}（非单调可为现金拖累同时砍亏损段，非程序错误）。

## 边界

与 2653 的区别：2653 用信号日单日成交额、奇偶分半、2021-26 全窗；本项用前20日日均成交额、全池、data-3y 窗口，两表数字不可直接互比。62 仍观察/纸面 HOLD，本项只估容量不立规则，formal_pass=0。试验计数：3 上限×3 本金+无上限确定性矩阵，无参数扫描。
"""
open(os.path.join(HERE, "report.md"), "w", encoding="utf-8").write(report)
print("WROTE report.md output.txt")

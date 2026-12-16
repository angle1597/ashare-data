#!/usr/bin/env python3
"""5539 最近财报不亏过滤的有无对照:62池加减该过滤的两段收益与t值(只审计不立过滤,formal_pass=0).
复用5415_task/run.py的62部分(独立复核5347):主口径A=PIT最近一期已披露财报netProfit>=0,
披露日pubDate<=信号日(62信号日=入场日前一交易日);5347口径B(pubDate<入场日)与A仅差1/6258格、
终值/回撤四位小数相同(5415已证),本项只跑A,不重复B.
字段:~/workspace/18w-work/data/fin_bs.csv.gz netProfit(报告期累计净利,厂商口径未核实)/pubDate.
无已披露财报或netProfit缺失=fail-closed剔除并单独计数.
62沿冻结池(mask/elig/traded/luS/dnS/P/mret来自5200_task面板构建,爆发日候选>20共42/1430日
冻结不随过滤重算,只过滤入场候选以隔离过滤本身),T信号T+1收盘买/8槽/持10日/30种子0-29,
槽位引擎同5415自写实现.成本0.25/0.5/1%加性.
本项新增:两段(2021-23段重启至2023-12-29/2024-26段自2024-01-02重启,同5415分段口径)
子乘积中位有无对照+逐段周t(30种子中位权益曲线@0.5%周log收益,超额=减主板等权代理mret周和;
另报原始周log t)+被剔亏损候选格数/净均(候选格前向收益:入场日收盘买、t+10起首个可卖日
(traded且非跌停封板)收盘卖,同引擎离场规则,净@0.5%=毛-0.005;候选格含同股多日重叠、
非槽位实际成交,仅作被剔组本身收益描述).
锚断言:无过滤2.7307/过滤2.6516、回撤-0.2797/-0.2198、两段1.5217->1.5848与1.7074->1.6848、
全程周超额t +1.2985->+1.2613(均5415/5347).不改冻结、不立过滤、纸面HOLD 0/30不变."""
import bisect
import datetime as dt

import numpy as np
import pandas as pd

COSTS = [0.0025, 0.005, 0.01]
W = "/home/hatch/workspace"


def mdd(curve):
    c = np.asarray(curve, float)
    return float((c / np.maximum.accumulate(c) - 1).min())


def wt(x):
    x = np.asarray(x, float)
    return float(x.mean() / (x.std(ddof=1) / np.sqrt(len(x)))) if len(x) > 1 else float("nan")


# ---------- frozen 62 panel (same as 5415) ----------
src = open(f"{W}/5200_task/run.py").read()
g = {}
exec(src[: src.index("o=run(curve=True")], g)
days, syms = g["days"], g["syms"]
mask, elig, traded, luS, dnS, P, mret = (g[k] for k in
                                         ["mask", "elig", "traded", "luS", "dnS", "P", "mret"])
T, N = len(days), len(syms)

# ---------- fin_bs status matrix, caliber A only ----------
fin = pd.read_csv(f"{W}/18w-work/data/fin_bs.csv.gz", dtype={"code": str})
fin["sym"] = fin["code"].str.replace(".", "", regex=False)
fin = fin.sort_values(["sym", "pubDate", "statDate"])
print(f"fin_bs rows={len(fin)} codes={fin['sym'].nunique()} pubDate {fin.pubDate.min()}..{fin.pubDate.max()} "
      f"netProfit_missing={int(fin.netProfit.isna().sum())}")
print(f"panel T={T} N={N} {days[0]}..{days[-1]} window 2021-01-04..2026-11-30")
fin_by_sym = {}
for sym, grp in fin.groupby("sym", sort=False):
    fin_by_sym[sym] = (list(grp["pubDate"]), grp["netProfit"].to_numpy(float))

# status[t,i] for entry day t: 1 pass(netProfit>=0, pubDate<=days[t-1]) / 0 loss / -1 missing
stA = np.full((T, N), -1, dtype=np.int8)
for i, sym in enumerate(syms):
    rec = fin_by_sym.get(sym)
    if rec is None:
        continue
    pubs, npv = rec
    for t in range(T):
        cut = days[max(t - 1, 0)]
        k = bisect.bisect_right(pubs, cut) - 1
        if k < 0 or not np.isfinite(npv[k]):
            continue
        stA[t, i] = 1 if npv[k] >= 0 else 0
print(f"fin syms in panel={sum(1 for s in syms if s in fin_by_sym)}/{N}")


# ================= 62 slot engine (5415 own implementation, verbatim logic) =================
def run62(start="2021-01-04", end="2026-11-30", status=None, curve=False):
    s = next(i for i, d in enumerate(days) if d >= start)
    e = max(i for i, d in enumerate(days) if d <= end)
    cands, burst, sigdays = {}, 0, 0
    funnel = dict(cand=0, pas=0, loss=0, miss=0)
    for t in range(s, e):
        sigdays += 1
        if int(mask[t - 1].sum()) > 20:      # burst day frozen, not recomputed after filter
            burst += 1
            continue
        idx = np.where(mask[t - 1] & traded[t] & ~luS[t] & elig[t])[0]
        if status is not None:
            st = status[t, idx]
            funnel["cand"] += len(idx)
            funnel["pas"] += int((st == 1).sum())
            funnel["loss"] += int((st == 0).sum())
            funnel["miss"] += int((st == -1).sum())
            idx = idx[st == 1]
        if len(idx):
            cands[t] = idx
    finv = np.zeros((30, 3)); mdds = np.zeros((30, 3)); ntr = np.zeros(30); curves = []
    for k in range(30):
        rng = np.random.default_rng(k)
        cap = np.full((8, 3), 1 / 8); hold = [-1] * 8; ent = [0] * 8; exd = [0] * 8
        eq = np.zeros((e - s + 1, 3)); ntl = 0
        for t in range(s, e + 1):
            for j in range(8):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e):
                    cap[j] *= 1 + (P[t, i] / P[ent[j], i] - 1) - np.array(COSTS)
                    hold[j] = -1; ntl += 1
            if t < e and t in cands:
                free = [j for j in range(8) if hold[j] < 0]
                if free:
                    held = {h for h in hold if h >= 0}
                    cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick):
                        hold[j] = int(i); ent[j] = t; exd[j] = t + 10
            v = cap.copy()
            for j in range(8):
                if hold[j] >= 0:
                    v[j] = cap[j] * P[t, hold[j]] / P[ent[j], hold[j]]
            eq[t - s] = v.sum(0)
        finv[k] = eq[-1]
        mdds[k] = (eq / np.maximum.accumulate(eq, 0) - 1).min(0)
        ntr[k] = ntl
        if curve:
            curves.append(eq)
    return dict(fin=finv, mdd=mdds, ntr=ntr, burst=burst, sigdays=sigdays, s=s, e=e,
                funnel=funnel, curves=np.array(curves) if curve else None)


def show62(tag, o):
    print(f"[62 {tag}] burst={o['burst']}/{o['sigdays']} trades_med={np.median(o['ntr']):.0f} "
          f"term_med@0.25/0.5/1%=" + "/".join(f"{np.median(o['fin'][:, c]):.4f}" for c in range(3)) +
          f" p10@0.5%={np.percentile(o['fin'][:, 1], 10):.4f} p90@0.5%={np.percentile(o['fin'][:, 1], 90):.4f} "
          f"mdd_med@0.5%={np.median(o['mdd'][:, 1]):.4f} mdd_worst={o['mdd'][:, 1].min():.4f} "
          f"seeds_lt1@0.5%={int((o['fin'][:, 1] < 1).sum())}/30")
    return o


def weekly(tag, o):
    """median-seed curve @0.5%: weekly log return, excess vs EQW proxy mret (5415 caliber)."""
    cur = np.median(o["curves"][:, :, 1], axis=0)
    dd = days[o["s"]:o["e"] + 1]
    lr = np.diff(np.log(cur)); br = mret[o["s"] + 1:o["e"] + 1]
    wk = {}
    for i, x in enumerate(dd[1:]):
        key = dt.date.fromisoformat(x).isocalendar()[:2]
        wk.setdefault(key, [0.0, 0.0]); wk[key][0] += lr[i]; wk[key][1] += br[i]
    raw = np.array([wk[k][0] for k in sorted(wk)])
    ex = np.array([wk[k][0] - wk[k][1] for k in sorted(wk)])
    print(f"[62 WEEKLY {tag}] weeks={len(ex)} raw_log_mean={raw.mean():+.6f} raw_t={wt(raw):+.4f} "
          f"excess_mean={ex.mean():+.6f} excess_t_vs_EQW={wt(ex):+.4f} cont_curve_mdd@0.5%={mdd(cur):.4f}")
    return len(ex), wt(raw), wt(ex)


def paired(tag, o, base):
    ratio = o["fin"][:, 1] / base["fin"][:, 1]
    dmdd = o["mdd"][:, 1] - base["mdd"][:, 1]
    print(f"[62 PAIRED {tag} filt/base@0.5%] ratio_med={np.median(ratio):.4f} "
          f"ratio_p10={np.percentile(ratio, 10):.4f} ratio_p90={np.percentile(ratio, 90):.4f} "
          f"seeds_ratio_gt1={int((ratio > 1).sum())}/30 dmdd_med={np.median(dmdd):+.4f} "
          f"seeds_mdd_shallower={int((dmdd > 0).sum())}/30")


# ================= full window =================
base = show62("BASE no-filter", run62(curve=True))
filt = show62("FILT-A pubDate<=signal netProfit>=0", run62(status=stA, curve=True))
assert abs(float(np.median(base["fin"][:, 1])) - 2.7307) < 5e-4, "62 base replica fail"
assert abs(float(np.median(filt["fin"][:, 1])) - 2.6516) < 5e-4, "62 filt replica fail"
assert abs(float(np.median(base["mdd"][:, 1])) + 0.2797) < 5e-4
assert abs(float(np.median(filt["mdd"][:, 1])) + 0.2198) < 5e-4
print(f"ANCHOR full med@0.5% base/filt={np.median(base['fin'][:, 1]):.4f}/{np.median(filt['fin'][:, 1]):.4f} "
      f"target5415=2.7307/2.6516 mdd_med={np.median(base['mdd'][:, 1]):.4f}/{np.median(filt['mdd'][:, 1]):.4f} "
      f"target5415=-0.2797/-0.2198")
paired("FULL", filt, base)
wb = weekly("FULL BASE", base)
wf = weekly("FULL FILT-A", filt)
assert abs(wb[2] - 1.2985) < 1e-3 and abs(wf[2] - 1.2613) < 1e-3, "weekly t replica fail"
print(f"ANCHOR weekly excess_t base/filt={wb[2]:+.4f}/{wf[2]:+.4f} target5415=+1.2985/+1.2613 weeks={wb[0]}/{wf[0]}")

# ================= two segments (restart, 5415 caliber) =================
seg_anchor = {"2021-23": (1.5217, 1.5848), "2024-26": (1.7074, 1.6848)}
for tag, kw in [("2021-23", dict(end="2023-12-29")), ("2024-26", dict(start="2024-01-02"))]:
    b = show62(f"BASE SEG {tag}", run62(curve=True, **kw))
    f = show62(f"FILT-A SEG {tag}", run62(status=stA, curve=True, **kw))
    assert abs(float(np.median(b["fin"][:, 1])) - seg_anchor[tag][0]) < 5e-4, f"seg {tag} base fail"
    assert abs(float(np.median(f["fin"][:, 1])) - seg_anchor[tag][1]) < 5e-4, f"seg {tag} filt fail"
    print(f"ANCHOR seg {tag} med@0.5% base/filt={np.median(b['fin'][:, 1]):.4f}/{np.median(f['fin'][:, 1]):.4f} "
          f"target5415={seg_anchor[tag][0]:.4f}/{seg_anchor[tag][1]:.4f} "
          f"delta={np.median(f['fin'][:, 1]) - np.median(b['fin'][:, 1]):+.4f} "
          f"seg_range={days[b['s']]}..{days[b['e']]} funnel_filt={f['funnel']}")
    paired(f"SEG {tag}", f, b)
    weekly(f"SEG {tag} BASE", b)
    weekly(f"SEG {tag} FILT-A", f)

# ================= yearly (restart each year, 5415 caliber) =================
for y in range(2021, 2027):
    kw = dict(start=f"{y}-01-01", end=min(f"{y}-12-31", "2026-11-30"))
    b, f = run62(**kw), run62(status=stA, **kw)
    print(f"[62 YEAR {y}] base_med@0.5%={np.median(b['fin'][:, 1]):.4f} filtA_med@0.5%={np.median(f['fin'][:, 1]):.4f} "
          f"base_mdd_med={np.median(b['mdd'][:, 1]):.4f} filtA_mdd_med={np.median(f['mdd'][:, 1]):.4f} "
          f"trades_med base/filtA={np.median(b['ntr']):.0f}/{np.median(f['ntr']):.0f}")

# ================= excluded candidate cells: count + forward net mean =================
s0 = next(i for i, d in enumerate(days) if d >= "2021-01-04")
e0 = max(i for i, d in enumerate(days) if d <= "2026-11-30")
cells = []  # (entry_year, status, gross_fwd_return)
truncated = 0
for t in range(s0, e0):
    if int(mask[t - 1].sum()) > 20:
        continue
    idx = np.where(mask[t - 1] & traded[t] & ~luS[t] & elig[t])[0]
    for i in idx:
        if t + 10 > e0:
            truncated += 1
        u = min(t + 10, e0)
        while u < e0 and not (traded[u, i] and not dnS[u, i]):
            u += 1
        gross = P[u, i] / P[t, i] - 1
        cells.append((int(days[t][:4]), int(stA[t, i]), float(gross)))
print(f"[62 CELL truncated_hold_cells t+10>window_end]={truncated}")
assert len(cells) == 6258, f"candidate cells {len(cells)} != 6258"
for seg, m in [("FULL", lambda y: True), ("2021-23", lambda y: y <= 2023), ("2024-26", lambda y: y >= 2024)]:
    sub = [c for c in cells if m(c[0])]
    for lab, stv in [("pass", 1), ("loss_excl", 0), ("missing_excl", -1)]:
        grp = np.array([c[2] for c in sub if c[1] == stv], float)
        if len(grp):
            print(f"[62 CELL {seg} {lab}] n={len(grp)} share={len(grp) / len(sub):.4f} "
                  f"gross_mean={grp.mean():+.4f} net_mean@0.5%={grp.mean() - 0.005:+.4f} "
                  f"net_med@0.5%={np.median(grp) - 0.005:+.4f} win@0.5%={(grp > 0.005).mean():.4f} "
                  f"finite={int(np.isfinite(grp).sum())}/{len(grp)}")
        else:
            print(f"[62 CELL {seg} {lab}] n=0")
    print(f"[62 CELL {seg} total] cand={len(sub)}")

# ================= control =================
for tag, lo, hi in [("FULL", "2021-01-04", "2026-11-30"), ("2021-23", "2021-01-04", "2023-12-29"),
                    ("2024-26", "2024-01-02", "2026-11-30")]:
    idxw = [i for i, d in enumerate(days) if lo <= d <= hi]
    print(f"[62 CONTROL {tag}] mainboard_EQW_nocost_terminal={float(np.prod(1 + mret[idxw])):.4f} "
          f"days={len(idxw)} (filter not applied)")

print("formal_pass=0 (filter with/without two-segment audit only; no pass claim, frozen unchanged, "
      "filter NOT adopted, paper HOLD 0/30)")
print("DONE 5539")

#!/usr/bin/env python3
"""5415 最近财报不亏过滤有无对照(独立复核5347,只审计不立过滤,formal_pass=0).
主口径(本项题目): PIT最近财报 netProfit>=0, 披露日 pubDate <= 信号日.
  62信号日=入场日前一交易日(mask[t-1]); 548/632信号日=入场日(en=t,date=days[t]).
对账口径(5347): pubDate < 入场日. 两口径都跑,差值即口径偏差来源,不扫阈值.
字段: ~/workspace/18w-work/data/fin_bs.csv.gz 的 netProfit(报告期累计净利,厂商口径未核实),
  pubDate=披露日, statDate=报告期; epsTTM仅做符号一致性计数(548信号本身epsTTM转正,不作过滤字段).
无已披露财报/netProfit缺失=fail-closed剔除并单独计数.
62沿冻结池(mask/elig/traded/luS/dnS/P来自5200_task面板构建,爆发日候选>20冻结不随过滤重算),
  T信号T+1收盘买/8槽/持10日/30种子0-29,本脚本自写槽位引擎;548/632沿冻结build(5)/basket.
成本0.25/0.5/1%加性. 不改冻结、不立过滤、纸面HOLD不变."""
import bisect
import datetime as dt
from collections import defaultdict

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


# ---------- frozen 62 panel ----------
src = open(f"{W}/5200_task/run.py").read()
g = {}
exec(src[: src.index("o=run(curve=True")], g)
days, syms = g["days"], g["syms"]
mask, elig, traded, luS, dnS, P, mret = (g[k] for k in
                                         ["mask", "elig", "traded", "luS", "dnS", "P", "mret"])
T, N = len(days), len(syms)
day_idx = {d: i for i, d in enumerate(days)}

# ---------- fin_bs: per-sym disclosure lists, bisect lookup (independent of 5347 matrix) ----------
fin = pd.read_csv(f"{W}/18w-work/data/fin_bs.csv.gz", dtype={"code": str})
fin["sym"] = fin["code"].str.replace(".", "", regex=False)
fin = fin.sort_values(["sym", "pubDate", "statDate"])
print(f"fin_bs rows={len(fin)} codes={fin['sym'].nunique()} pubDate {fin.pubDate.min()}..{fin.pubDate.max()} "
      f"netProfit_missing={int(fin.netProfit.isna().sum())} epsTTM_missing={int(fin.epsTTM.isna().sum())}")
print(f"panel T={T} N={N} {days[0]}..{days[-1]} window 2021-01-04..2026-11-30")
fin_by_sym = {}
for sym, grp in fin.groupby("sym", sort=False):
    fin_by_sym[sym] = (list(grp["pubDate"]), grp["netProfit"].to_numpy(float),
                       grp["epsTTM"].to_numpy(float))


def latest(sym, cutoff, inclusive):
    """(netProfit, epsTTM) of latest report with pubDate <= cutoff (inclusive) or < cutoff; (nan,nan) if none."""
    rec = fin_by_sym.get(sym)
    if rec is None:
        return np.nan, np.nan
    pubs, npv, eps = rec
    k = (bisect.bisect_right(pubs, cutoff) if inclusive else bisect.bisect_left(pubs, cutoff)) - 1
    if k < 0:
        return np.nan, np.nan
    return float(npv[k]), float(eps[k])


def status_matrix(cutoff_of_t, inclusive):
    """status[t,i]: 1 pass(netProfit>=0) / 0 loss / -1 missing; eps_sign[t,i] likewise for epsTTM.
    cutoff_of_t(t) gives the cutoff date string for a candidate entering on day t."""
    st = np.full((T, N), -1, dtype=np.int8)
    es = np.full((T, N), -1, dtype=np.int8)
    for i, sym in enumerate(syms):
        rec = fin_by_sym.get(sym)
        if rec is None:
            continue
        pubs, npv, eps = rec
        for t in range(T):
            cut = cutoff_of_t(t)
            k = (bisect.bisect_right(pubs, cut) if inclusive else bisect.bisect_left(pubs, cut)) - 1
            if k < 0:
                continue
            if np.isfinite(npv[k]):
                st[t, i] = 1 if npv[k] >= 0 else 0
            if np.isfinite(eps[k]):
                es[t, i] = 1 if eps[k] >= 0 else 0
    return st, es


# 62: entry t, signal t-1. A: pubDate<=days[t-1]; B(5347): pubDate<days[t]
stA62, esA62 = status_matrix(lambda t: days[max(t - 1, 0)], True)
stB62, _ = status_matrix(lambda t: days[t], False)
# 548/632: entry=signal=t. A: pubDate<=days[t]; B(5347): pubDate<days[t]
stAev, esAev = status_matrix(lambda t: days[t], True)
stBev, _ = status_matrix(lambda t: days[t], False)
print(f"fin syms in panel={sum(1 for s in syms if s in fin_by_sym)}/{N}")


# ================= 62 slot engine (own implementation) =================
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


def funnel62(status, eps_status=None):
    """candidate-cell funnel over full window, non-burst days (same cells as run62)."""
    s = next(i for i, d in enumerate(days) if d >= "2021-01-04")
    e = max(i for i, d in enumerate(days) if d <= "2026-11-30")
    cand = pas = loss = miss = eps_agree = eps_both = 0
    for t in range(s, e):
        if int(mask[t - 1].sum()) > 20:
            continue
        idx = np.where(mask[t - 1] & traded[t] & ~luS[t] & elig[t])[0]
        st = status[t, idx]
        cand += len(idx); pas += int((st == 1).sum())
        loss += int((st == 0).sum()); miss += int((st == -1).sum())
        if eps_status is not None:
            es = eps_status[t, idx]
            both = (st >= 0) & (es >= 0)
            eps_both += int(both.sum()); eps_agree += int((st[both] == es[both]).sum())
    return cand, pas, loss, miss, eps_agree, eps_both


base = show62("BASE no-filter", run62(curve=True))
assert abs(float(np.median(base["fin"][:, 1])) - 2.7307) < 5e-4, "62 base replica fail"
print(f"REPLICA 62 base med@0.5%={np.median(base['fin'][:, 1]):.4f} target5347=2.7307 "
      f"mdd_med={np.median(base['mdd'][:, 1]):.4f} target5347=-0.2797")
filtA = show62("FILT-A pubDate<=signal netProfit>=0", run62(status=stA62, curve=True))
filtB = show62("FILT-B pubDate<entry (5347口径)", run62(status=stB62))
print(f"RECONCILE 62 B med@0.5%={np.median(filtB['fin'][:, 1]):.4f} target5347=2.6516 "
      f"mdd_med={np.median(filtB['mdd'][:, 1]):.4f} target5347=-0.2198")
for tag, st, es in [("A<=signal", stA62, esA62), ("B<entry", stB62, None)]:
    cand, pas, loss, miss, ea, eb = funnel62(st, es)
    extra = f" epsTTM_sign_agree={ea}/{eb} ({ea / eb:.4f})" if eb else ""
    print(f"[62 FUNNEL {tag}] cand={cand} pass={pas} ({pas / cand:.4f}) loss_excl={loss} "
          f"({loss / cand:.4f}) missing_excl={miss}{extra}")
# cells whose status differs A vs B
s0 = next(i for i, d in enumerate(days) if d >= "2021-01-04")
e0 = max(i for i, d in enumerate(days) if d <= "2026-11-30")
diff = 0
for t in range(s0, e0):
    if int(mask[t - 1].sum()) > 20:
        continue
    idx = np.where(mask[t - 1] & traded[t] & ~luS[t] & elig[t])[0]
    diff += int((stA62[t, idx] != stB62[t, idx]).sum())
print(f"[62 A-vs-B status-diff candidate cells]={diff}")
for tag, o in [("A", filtA), ("B", filtB)]:
    ratio = o["fin"][:, 1] / base["fin"][:, 1]
    dmdd = o["mdd"][:, 1] - base["mdd"][:, 1]
    print(f"[62 PAIRED {tag}/base@0.5%] ratio_med={np.median(ratio):.4f} "
          f"ratio_p10={np.percentile(ratio, 10):.4f} ratio_p90={np.percentile(ratio, 90):.4f} "
          f"seeds_ratio_gt1={int((ratio > 1).sum())}/30 dmdd_med={np.median(dmdd):+.4f} "
          f"seeds_mdd_shallower={int((dmdd > 0).sum())}/30")
for tag, kw in [("2021-23", dict(end="2023-12-29")), ("2024-26", dict(start="2024-01-02"))]:
    show62(f"BASE SEG {tag}", run62(**kw))
    show62(f"FILT-A SEG {tag}", run62(status=stA62, **kw))
for y in range(2021, 2027):
    kw = dict(start=f"{y}-01-01", end=min(f"{y}-12-31", "2026-11-30"))
    b, f = run62(**kw), run62(status=stA62, **kw)
    print(f"[62 YEAR {y}] base_med@0.5%={np.median(b['fin'][:, 1]):.4f} filtA_med@0.5%={np.median(f['fin'][:, 1]):.4f} "
          f"base_mdd_med={np.median(b['mdd'][:, 1]):.4f} filtA_mdd_med={np.median(f['mdd'][:, 1]):.4f} "
          f"trades_med base/filtA={np.median(b['ntr']):.0f}/{np.median(f['ntr']):.0f}")
for tag, o in [("BASE", base), ("FILT-A", filtA)]:
    cur = np.median(o["curves"][:, :, 1], axis=0)
    dd = days[o["s"]:o["e"] + 1]
    lr = np.diff(np.log(cur)); br = mret[o["s"] + 1:o["e"] + 1]
    wk = {}
    for i, x in enumerate(dd[1:]):
        key = dt.date.fromisoformat(x).isocalendar()[:2]
        wk.setdefault(key, [0.0, 0.0]); wk[key][0] += lr[i]; wk[key][1] += br[i]
    ex = np.array([wk[k][0] - wk[k][1] for k in sorted(wk)])
    print(f"[62 WEEKLY {tag}] weeks={len(ex)} excess_t_vs_EQW={wt(ex):+.4f} cont_curve_mdd@0.5%={mdd(cur):.4f}")
idxw = [i for i, d in enumerate(days) if "2021-01-04" <= d <= "2026-11-30"]
print(f"[62 CONTROL] mainboard_EQW_nocost_terminal={float(np.prod(1 + mret[idxw])):.4f} (filter not applied)")

# ================= 548 / 632 (frozen build/basket, own filter+stats) =================
for name, path, expect_n, expect_med, tgt_filt, tgt_mdd in [
        ("548", f"{W}/18w-work/548_qturn_lowcold.py", 153, 1.9259, 1.9068, -0.0917),
        ("632", f"{W}/18w-work/632_bidincseq_lowcold.py", 35, 1.5274, 1.4531, -0.1296)]:
    src2 = open(path).read()
    gg = {}
    exec(src2[: src2.index("out=dict(funnel=funnel")], gg)
    by, _sk = gg["build"](5)
    ev = [x for v in by.values() for x in v]
    assert len(ev) == expect_n, f"{name} events {len(ev)} != {expect_n}"
    assert gg["days"] == days and gg["syms"] == syms, f"{name} panel mismatch"
    basket, Cf, O = gg["basket"], gg["Cf"], gg["O"]
    s_idx, e_idx = gg["s"], gg["e"]
    for x in ev:   # signal day = entry day en
        x["stA"] = int(stAev[x["en"], x["i"]])
        x["stB"] = int(stBev[x["en"], x["i"]])
        x["esA"] = int(esAev[x["en"], x["i"]])
    ndiff = sum(1 for x in ev if x["stA"] != x["stB"])
    both = [x for x in ev if x["stA"] >= 0 and x["esA"] >= 0]
    agree = sum(1 for x in both if x["stA"] == x["esA"])
    print(f"[{name} A-vs-B status-diff events]={ndiff}/{len(ev)} epsTTM_sign_agree={agree}/{len(both)}")

    def prod_vals(trades_list, cost):
        return np.array([float(np.prod([1 + x["f"] * (x["r"] - cost) for x in trs])) if trs else 1.0
                         for trs in trades_list])

    def curves_of(runs):
        curves = []
        for r in runs:
            eq = np.ones(e_idx - s_idx + 1); cap = 1.0; pos = s_idx
            for x in r["trades"]:
                en_, ex_, i = x["en"], x["ex"], x["i"]
                eq[pos - s_idx:en_ - s_idx] = cap
                for t in range(en_, ex_):
                    eq[t - s_idx] = cap * (1 + x["f"] * (Cf[t, i] / O[en_, i] - 1))
                cap *= 1 + x["f"] * (x["r"] - 0.005)
                eq[ex_ - s_idx] = cap; pos = ex_ + 1
            eq[pos - s_idx:] = cap
            curves.append(eq)
        return np.array(curves)

    variants = {}
    for tag, key in [("BASE", None), ("FILT-A", "stA"), ("FILT-B", "stB")]:
        if key is None:
            byx, kept = by, ev
        else:
            kept = [x for x in ev if x[key] == 1]
            byx = {t: [x for x in lst if x[key] == 1] for t, lst in by.items()}
            byx = {t: lst for t, lst in byx.items() if lst}
            loss = [x for x in ev if x[key] == 0]
            miss = [x for x in ev if x[key] == -1]
            print(f"[{name} FUNNEL {tag}] events={len(ev)} pass={len(kept)} ({len(kept) / len(ev):.4f}) "
                  f"loss_excl={len(loss)} ({len(loss) / len(ev):.4f}) missing_excl={len(miss)} "
                  f"days base/filt={len(by)}/{len(byx)}")
            for lab, grp in [("pass", kept), ("loss_excl", loss), ("missing_excl", miss)]:
                if grp:
                    r = np.array([x["r"] for x in grp])
                    print(f"[{name} EV {tag} {lab}] n={len(grp)} gross_mean={r.mean():+.4f} "
                          f"net_mean@0.5%={r.mean() - 0.005:+.4f} net_med@0.5%={np.median(r) - 0.005:+.4f} "
                          f"win@0.5%={(r > 0.005).mean():.4f}")
        runs = [basket(byx, sd) for sd in range(30)]
        full = [prod_vals([r["trades"] for r in runs], c) for c in COSTS]
        mdds = np.array([mdd(c) for c in curves_of(runs)])
        variants[tag] = (runs, full, mdds, kept)
        print(f"[{name} {tag}] taken_med={np.median([len(r['trades']) for r in runs]):.0f} "
              f"term_med@0.25/0.5/1%=" + "/".join(f"{np.median(v):.4f}" for v in full) +
              f" p10@0.5%={np.percentile(full[1], 10):.4f} p90@0.5%={np.percentile(full[1], 90):.4f} "
              f"mdd_daily_med@0.5%={np.median(mdds):.4f} mdd_worst={mdds.min():.4f} "
              f"seeds_lt1@0.5%={int((full[1] < 1).sum())}/30")
        for seg, m in [("2021-23", lambda y: y <= 2023), ("2024-26", lambda y: y >= 2024)]:
            v = prod_vals([[x for x in r["trades"] if m(x["yr"])] for r in runs], 0.005)
            print(f"[{name} {tag} SEG {seg}] med@0.5%={np.median(v):.4f}")
        print(f"[{name} {tag} YEAR med@0.5%] " + " ".join(
            f"{y}:{np.median(prod_vals([[x for x in r['trades'] if x['yr'] == y] for r in runs], 0.005)):.4f}"
            for y in range(2021, 2027)))
    assert abs(float(np.median(variants["BASE"][1][1])) - expect_med) < 5e-4, f"{name} replica fail"
    print(f"REPLICA {name} base med@0.5%={np.median(variants['BASE'][1][1]):.4f} target={expect_med}")
    print(f"RECONCILE {name} B med@0.5%={np.median(variants['FILT-B'][1][1]):.4f} target5347={tgt_filt} "
          f"mdd_med={np.median(variants['FILT-B'][2]):.4f} target5347={tgt_mdd}")
    for tag in ("FILT-A", "FILT-B"):
        ratio = variants[tag][1][1] / variants["BASE"][1][1]
        dmdd = variants[tag][2] - variants["BASE"][2]
        print(f"[{name} PAIRED {tag}/base@0.5%] ratio_med={np.median(ratio):.4f} "
              f"ratio_p10={np.percentile(ratio, 10):.4f} ratio_p90={np.percentile(ratio, 90):.4f} "
              f"seeds_ratio_gt1={int((ratio > 1).sum())}/30 dmdd_med={np.median(dmdd):+.4f} "
              f"seeds_mdd_shallower={int((dmdd > 0).sum())}/30")
    for tag in ("BASE", "FILT-A"):
        wk2 = defaultdict(list)
        for x in variants[tag][3]:
            wk2[dt.date.fromisoformat(x["date"]).isocalendar()[:2]].append(x["r"] - 0.005)
        wseries = np.array([np.mean(wk2[k]) for k in sorted(wk2)])
        print(f"[{name} WEEKLY {tag}] event_weeks={len(wseries)} weekly_t={wt(wseries):+.4f}")
    ctrl_by = gg["control"](5)
    cruns = [basket(ctrl_by, 1000 + sd) for sd in range(30)]
    cmed = float(np.median([r["terminal"] for r in cruns]))
    print(f"[{name} CONTROL] random_med@0.5%={cmed:.4f} (frozen control, filter not applied) "
          f"increment_base={np.median(variants['BASE'][1][1]) - cmed:+.4f} "
          f"increment_filtA={np.median(variants['FILT-A'][1][1]) - cmed:+.4f} diff_t=UNVERIFIED(not computed)")
    keptA = variants["FILT-A"][3]
    print(f"[{name} YEAR events base/passA] " + " ".join(
        f"{y}:{sum(1 for x in ev if x['yr'] == y)}/{sum(1 for x in keptA if x['yr'] == y)}"
        for y in range(2021, 2027)))

print("formal_pass=0 (filter-effect audit only; no pass claim, frozen unchanged, filter NOT adopted, paper HOLD 0/30)")
print("DONE 5415")

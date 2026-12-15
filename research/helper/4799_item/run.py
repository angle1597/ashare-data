#!/usr/bin/env python3
"""4799 周频动量(12-1周)与反转(1周)主板分层五档单调性检验。
口径: 周末(ISO周最后交易日)信号; 次周首个交易日open入场, 持5交易日(entry+4 close卖);
mom12_1 = close(W_{k-1})/close(W_{k-13})-1; rev1w = close(W_k)/close(W_{k-1})-1 (Q1=上周跌最多);
两信号共用同一eligible宇宙; isST信号日缺失fail-closed; 封涨停开盘近似剔除; 封跌停离场顺延。
成本为每笔往返, net=(1+gross)*(1-c)-1; 五档等权周收益按全换手近似扣成本。
五线(先例): 单票篮子(每周随机抽1只,种子0..29)终值中位>1.44 / 两段中位均>1 / p10>1 /
增量(中位-对照篮子中位)>0.2 / 周收益bootstrap重抽终值p10>1。任一档5/5才续跑奇偶分半。
"""
import hashlib, itertools
import numpy as np, pandas as pd
from scipy import stats

P = "/home/hatch/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
h = hashlib.sha256(open(P, "rb").read()).hexdigest()
print(f"input={P} sha256={h}")
df = pd.read_csv(P, dtype={"code": str},
                 usecols=["date", "code", "open", "high", "low", "close", "prev_close", "isST"])
df["code"] = df["code"].str.zfill(6)
print(f"rows={len(df)} dates={df.date.min()}..{df.date.max()} codes={df.code.nunique()} "
      f"dup(date,code)={df.duplicated(['date','code']).sum()}")
print("isST missing rows:", int(df.isST.isna().sum()),
      "dates:", sorted(df.loc[df.isST.isna(), "date"].unique()))
df = df.drop_duplicates(["date", "code"])
cal = sorted(df.date.unique())
cidx = {d: i for i, d in enumerate(cal)}
def mat(col):
    return df.pivot(index="date", columns="code", values=col).reindex(cal)
CLOSE, OPEN, HIGH, LOW, PREV, ISST = (mat(c) for c in
    ["close", "open", "high", "low", "prev_close", "isST"])
codes = CLOSE.columns.to_numpy()
last_digit = np.array([int(c[-1]) for c in codes])

# ISO周最后交易日
s = pd.Series(cal)
iso = pd.to_datetime(s).dt.isocalendar()
wk = list(zip(iso.year, iso.week))
week_ends = [cal[i] for i in range(len(cal)) if i == len(cal) - 1 or wk[i + 1] != wk[i]]
print(f"trading_days={len(cal)} week_ends={len(week_ends)} first={week_ends[0]} last={week_ends[-1]}")

COSTS = [0.0025, 0.005, 0.01]
funnel = dict(universe=0, isst_missing=0, isst_st=0, price_lt3=0, anchor_missing=0,
              entry_missing=0, sealed_up_entry=0, exit_missing=0, exit_deferred=0, eligible=0)
weeks = []          # per-week dict
skipped_weeks = []
for k in range(13, len(week_ends)):
    S, W1, W13 = week_ends[k], week_ends[k - 1], week_ends[k - 13]
    ei = cidx[S] + 1
    if ei + 4 >= len(cal):
        skipped_weeks.append((S, "no_entry_or_exit_window")); continue
    E, X = cal[ei], cal[ei + 4]
    cS = CLOSE.loc[S].to_numpy(float)
    present = ~np.isnan(cS)
    funnel["universe"] += int(present.sum())
    isst = ISST.loc[S].to_numpy(float)
    miss = present & np.isnan(isst); st = present & (isst == 1)
    funnel["isst_missing"] += int(miss.sum()); funnel["isst_st"] += int(st.sum())
    ok = present & (isst == 0)
    lowp = ok & (cS < 3); funnel["price_lt3"] += int(lowp.sum()); ok &= cS >= 3
    c1 = CLOSE.loc[W1].to_numpy(float); c13 = CLOSE.loc[W13].to_numpy(float)
    anch = ok & (np.isnan(c1) | np.isnan(c13) | (c1 <= 0) | (c13 <= 0))
    funnel["anchor_missing"] += int(anch.sum()); ok &= ~anch
    eopen = OPEN.loc[E].to_numpy(float); eprev = PREV.loc[E].to_numpy(float)
    em = ok & (np.isnan(eopen) | (eopen <= 0) | np.isnan(eprev) | (eprev <= 0))
    funnel["entry_missing"] += int(em.sum()); ok &= ~em
    sealed = ok & (eopen / eprev - 1 >= 0.095)
    funnel["sealed_up_entry"] += int(sealed.sum()); ok &= ~sealed
    xclose = CLOSE.loc[X].to_numpy(float).copy()
    xm = ok & np.isnan(xclose)
    # 封跌停顺延: 离场日收盘<=-9.5%且high==low -> 次日close, 最多顺延5日
    deferred = 0
    for j in np.where(ok & ~np.isnan(xclose))[0]:
        d = ei + 4
        while d + 1 < len(cal) and d < ei + 9:
            pc = PREV.iat[d, j]; cl = CLOSE.iat[d, j]
            if pd.notna(pc) and pc > 0 and pd.notna(cl) and cl / pc - 1 <= -0.095 \
               and HIGH.iat[d, j] == LOW.iat[d, j]:
                d += 1; deferred += 1
                xclose[j] = CLOSE.iat[d, j]
            else:
                break
    funnel["exit_deferred"] += deferred
    xm = ok & np.isnan(xclose)
    funnel["exit_missing"] += int(xm.sum()); ok &= ~xm
    funnel["eligible"] += int(ok.sum())
    if ok.sum() < 100:
        skipped_weeks.append((S, f"eligible={int(ok.sum())}")); continue
    idx = np.where(ok)[0]
    mom = c1[idx] / c13[idx] - 1
    rev = cS[idx] / c1[idx] - 1
    fwd = xclose[idx] / eopen[idx] - 1
    def quint(sig):
        r = pd.Series(sig).rank(method="first").to_numpy()
        return np.minimum((r - 1) * 5 // len(sig), 4)
    weeks.append(dict(signal=S, entry=E, exit=X, year=int(S[:4]), idx=idx,
                      mom=mom, rev=rev, fwd=fwd, q_mom=quint(mom), q_rev=quint(rev)))
print("funnel(stock-weeks):", funnel)
print("skipped_weeks:", skipped_weeks)
print(f"signal_weeks={len(weeks)} {weeks[0]['signal']}..{weeks[-1]['signal']} "
      f"entry {weeks[0]['entry']}..{weeks[-1]['entry']} exit ..{weeks[-1]['exit']}")
print("weeks_by_year:", pd.Series([w['year'] for w in weeks]).value_counts().sort_index().to_dict())
print("eligible_per_week mean/min/max:",
      round(np.mean([len(w['idx']) for w in weeks]), 1),
      min(len(w['idx']) for w in weeks), max(len(w['idx']) for w in weeks))

def tstat(x):
    x = np.asarray(x, float); x = x[~np.isnan(x)]
    if len(x) < 3 or x.std(ddof=1) == 0: return np.nan
    return x.mean() / (x.std(ddof=1) / np.sqrt(len(x)))
def maxdd(rets):
    eq = np.cumprod(1 + np.asarray(rets)); peak = np.maximum.accumulate(eq)
    return float((eq / peak - 1).min())
def net(g, c): return (1 + g) * (1 - c) - 1

# 对照: eligible等权
ctrl_gross = np.array([w["fwd"].mean() for w in weeks])
years = np.array([w["year"] for w in weeks]); seg = np.where(years <= 2025, 0, 1)
print(f"\nCONTROL eligible-EW gross weekly mean={ctrl_gross.mean():.4f} t={tstat(ctrl_gross):.3f} "
      f"net@0.5% mean={net(ctrl_gross,0.005).mean():.4f} cum@0.5%={np.prod(1+net(ctrl_gross,0.005)):.4f} "
      f"maxDD@0.5%={maxdd(net(ctrl_gross,0.005)):.4f}")

def basket(weekly_members, ctrl_members=None):
    """weekly_members: list of net@0.5% arrays per week. 返回五线指标。"""
    terms, seg_terms, dd, mat_r = [], [[], []], [], []
    for seed in range(30):
        rng = np.random.default_rng(seed)
        r = np.array([m[rng.integers(len(m))] for m in weekly_members])
        mat_r.append(r); terms.append(np.prod(1 + r)); dd.append(maxdd(r))
        for sg in (0, 1): seg_terms[sg].append(np.prod(1 + r[seg == sg]))
    terms = np.array(terms); mat_r = np.array(mat_r)
    rng = np.random.default_rng(42)
    boot = []
    for _ in range(500):
        cols = rng.integers(0, mat_r.shape[1], mat_r.shape[1])
        boot.extend(np.prod(1 + mat_r[:, cols], axis=1))
    return dict(median=float(np.median(terms)), p10=float(np.percentile(terms, 10)),
                p90=float(np.percentile(terms, 90)),
                seg=[float(np.median(seg_terms[0])), float(np.median(seg_terms[1]))],
                dd=float(np.median(dd)), boot_p10=float(np.percentile(boot, 10)),
                nweeks=len(weekly_members))

ctrl_members = [net(w["fwd"], 0.005) for w in weeks]
ctrl_b = basket(ctrl_members)
print(f"CONTROL basket@0.5% median={ctrl_b['median']:.4f} p10={ctrl_b['p10']:.4f} p90={ctrl_b['p90']:.4f} "
      f"seg={ctrl_b['seg'][0]:.4f}/{ctrl_b['seg'][1]:.4f} maxDDmed={ctrl_b['dd']:.4f} boot_p10={ctrl_b['boot_p10']:.4f}")

results = {}
for name, qkey, skey in [("MOM12_1", "q_mom", "mom"), ("REV1W", "q_rev", "rev")]:
    print(f"\n=== {name} (Q1=signal lowest, Q5=highest) ===")
    # IC
    ics = np.array([stats.spearmanr(w[skey], w["fwd"]).statistic for w in weeks])
    print(f"IC all mean={ics.mean():.4f} t={tstat(ics):.3f} IC>0 ratio={(ics>0).mean():.4f} nweeks={len(ics)}")
    for y in sorted(set(years)):
        m = years == y
        print(f"IC {y} mean={ics[m].mean():.4f} t={tstat(ics[m]):.3f} IC>0={(ics[m]>0).mean():.4f} nweeks={m.sum()}")
    for sg, lab in [(0, "2023-2025"), (1, "2026")]:
        m = seg == sg
        print(f"IC seg{lab} mean={ics[m].mean():.4f} t={tstat(ics[m]):.3f} nweeks={m.sum()}")
    q_means = []
    for q in range(5):
        gross_w = np.array([w["fwd"][w[qkey] == q].mean() for w in weeks])
        members = [net(w["fwd"][w[qkey] == q], 0.005) for w in weeks]
        allnet = np.concatenate(members); allgross = np.concatenate(
            [w["fwd"][w[qkey] == q] for w in weeks])
        b = basket(members)
        incr = b["median"] - ctrl_b["median"]
        lines = [b["median"] > 1.44, b["seg"][0] > 1 and b["seg"][1] > 1,
                 b["p10"] > 1, incr > 0.2, b["boot_p10"] > 1]
        diff = net(gross_w, 0.005) - net(ctrl_gross, 0.005)
        q_means.append(net(gross_w, 0.005).mean())
        results[(name, q)] = dict(b=b, lines=lines, incr=incr)
        print(f"Q{q+1} n_stockweeks={len(allgross)} sig_mean={np.concatenate([w[skey][w[qkey]==q] for w in weeks]).mean():.4f} "
              f"gross_wkmean={gross_w.mean():.4f} net_wkmean@.25/.5/1%="
              f"{net(gross_w,0.0025).mean():.4f}/{net(gross_w,0.005).mean():.4f}/{net(gross_w,0.01).mean():.4f} "
              f"wk_t@0.5%={tstat(net(gross_w,0.005)):.3f} cumEW@0.5%={np.prod(1+net(gross_w,0.005)):.4f} "
              f"maxDD_EW={maxdd(net(gross_w,0.005)):.4f}")
        print(f"   stockweek net@0.5% mean={allnet.mean():.4f} median={np.median(allnet):.4f} "
              f"p10={np.percentile(allnet,10):.4f} p90={np.percentile(allnet,90):.4f} "
              f"win={(allnet>0).mean():.4f} hit50_gross={(allgross>=0.5).mean():.4f}")
        print(f"   seg net_wkmean@0.5% 2023-2025={net(gross_w[seg==0],0.005).mean():.4f}(t={tstat(net(gross_w[seg==0],0.005)):.3f}) "
              f"2026={net(gross_w[seg==1],0.005).mean():.4f}(t={tstat(net(gross_w[seg==1],0.005)):.3f}) "
              f"yearly=" + " ".join(f"{y}:{net(gross_w[years==y],0.005).mean():.4f}" for y in sorted(set(years))))
        print(f"   vsCTRL diff_wkmean@0.5%={diff.mean():.4f} t={tstat(diff):.3f}")
        print(f"   basket@0.5% median={b['median']:.4f} p10={b['p10']:.4f} p90={b['p90']:.4f} "
              f"seg={b['seg'][0]:.4f}/{b['seg'][1]:.4f} maxDDmed={b['dd']:.4f} boot_p10={b['boot_p10']:.4f} "
              f"incr={incr:.4f} five_lines={sum(lines)}/5 {''.join('1' if x else '0' for x in lines)}")
    q_means = np.array(q_means)
    ls = np.array([w["fwd"][w[qkey] == 4].mean() - w["fwd"][w[qkey] == 0].mean() for w in weeks])
    print(f"MONOTONICITY net_wkmean Q1..Q5={np.round(q_means,4)} adj_diffs={np.round(np.diff(q_means),4)} "
          f"spearman(rank,mean)={stats.spearmanr(range(5), q_means).statistic:.4f} "
          f"Q5-Q1 wkmean_gross={ls.mean():.4f} t={tstat(ls):.3f} "
          f"seg Q5-Q1 {ls[seg==0].mean():.4f}(t={tstat(ls[seg==0]):.3f})/{ls[seg==1].mean():.4f}(t={tstat(ls[seg==1]):.3f})")

# formal pass gate
passing = [(n, q) for (n, q), r in results.items() if sum(r["lines"]) == 5]
print("\nquintiles 5/5 full-sample:", passing)
if not passing:
    print("formal_pass=0 (no quintile 5/5; split-half not triggered, no threshold scan)")
else:
    for name, q in passing:
        qkey = "q_mom" if name == "MOM12_1" else "q_rev"
        skey = "mom" if name == "MOM12_1" else "rev"
        half_ok = []
        for parity in (1, 0):
            members, ctrl_m = [], []
            for w in weeks:
                m = last_digit[w["idx"]] % 2 == parity
                sig, fwd = w[skey][m], w["fwd"][m]
                r = pd.Series(sig).rank(method="first").to_numpy()
                qq = np.minimum((r - 1) * 5 // len(sig), 4)
                members.append(net(fwd[qq == q], 0.005)); ctrl_m.append(net(fwd, 0.005))
            b, cb = basket(members), basket(ctrl_m)
            lines = [b["median"] > 1.44, b["seg"][0] > 1 and b["seg"][1] > 1,
                     b["p10"] > 1, b["median"] - cb["median"] > 0.2, b["boot_p10"] > 1]
            half_ok.append(sum(lines) == 5)
            print(f"SPLITHALF {name} Q{q+1} parity={parity} median={b['median']:.4f} p10={b['p10']:.4f} "
                  f"seg={b['seg'][0]:.4f}/{b['seg'][1]:.4f} incr={b['median']-cb['median']:.4f} "
                  f"boot_p10={b['boot_p10']:.4f} lines={sum(lines)}/5")
        print(f"formal_pass={1 if all(half_ok) else 0} for {name} Q{q+1}")
print("trials: 2 frozen signals x 5 quintiles, no parameter search; momentum/reversal are "
      "textbook factors previously falsified in relay/chase forms locally (LESSONS), not new hypotheses")

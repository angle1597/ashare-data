#!/usr/bin/env python3
"""4855: two-half & yearly sign stability of right-minus-left pre-entry feature diffs (续4850, record only).
Adds sign-consistency counting on top of exact 4850 recomputation: median diff primary,
mean diff printed too; cut = 4850 existing 2025-07-22 (A-pool signal-date midpoint).
No selection, no scan, formal_pass=0.
4850 base: pre-entry features (signal-day pos60/prior10/turnover pct) of 4844 independent tail events, right vs left (record only).
Record only. Reuses 4835 data loading / gate / subpool construction exactly.
Tail: net0.005 (T+1 open -> +10d close, 0.5% cost) <=-20% left, >=+50% right.
Concentration per (subpool,year,tail): unique codes, repeat-seat share (seats whose code
has >=2 tail seats in that cell), top1/top5 code seat share, HHI of code seat shares.
Also overall per subpool. No selection, no buy signal, no parameter scan.
"""
import hashlib, os
import numpy as np, pandas as pd

DATA = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
OUTDIR = os.path.dirname(os.path.abspath(__file__))
COSTS = [0.0025, 0.005, 0.01]

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()

def stats(r):
    r = pd.Series(r).dropna()
    if len(r) == 0:
        return dict(n=0, mean=np.nan, med=np.nan, p10=np.nan, p90=np.nan, pos=np.nan, hit50=np.nan, le_m20=np.nan)
    q = r.quantile([.1, .5, .9])
    return dict(n=len(r), mean=r.mean(), med=q.iloc[1], p10=q.iloc[0], p90=q.iloc[2],
                pos=(r > 0).mean(), hit50=(r >= .5).mean(), le_m20=(r <= -.2).mean())

def weekly(df, col):
    w = df.groupby("week")[col].mean()
    t = w.mean() / (w.std(ddof=1) / np.sqrt(len(w))) if len(w) > 2 and w.std(ddof=1) > 0 else np.nan
    term = float(np.prod(1 + w.values)) if len(w) else np.nan
    cum = np.cumprod(1 + w.values); peak = np.maximum.accumulate(cum)
    mdd = float(np.min(cum / peak - 1)) if len(w) else np.nan
    return w, t, term, mdd

def fmt_pct(x, d=2):
    return "未核实" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x*100:.{d}f}%"

def tail_conc(sub):
    """sub: tail seats df with code col. Returns dict."""
    n = len(sub)
    if n == 0:
        return dict(n=0, codes=0, repeat_share=np.nan, top1=np.nan, top5=np.nan, hhi=np.nan,
                    max_per_code=0, singleton_share=np.nan)
    vc = sub.code.value_counts()
    shares = vc / n
    repeat_seats = int(vc[vc >= 2].sum())
    return dict(n=n, codes=int(vc.size), repeat_share=repeat_seats / n,
                top1=float(shares.iloc[0]), top5=float(shares.iloc[:5].sum()),
                hhi=float((shares ** 2).sum()), max_per_code=int(vc.iloc[0]),
                singleton_share=float((vc == 1).sum() / vc.size))

CAL = None
def dedup_events(sub):
    """Frozen rule: same code+subpool+tail; sort by entry_date; greedy keep first seat,
    merge later seat if entry trading-day index diff vs last KEPT seat <10, else new event.
    Trading-day index = global calendar of all dates in data file. Returns kept df."""
    if len(sub)==0: return sub.copy()
    d=sub.copy()
    d["entry_idx"]=np.searchsorted(CAL, d["entry_date"].values.astype("datetime64[ns]"))
    d=d.sort_values(["code","entry_idx","date"])
    keep=[]; last={}
    for idx,row in d.iterrows():
        c=row.code; e=int(row.entry_idx)
        if c not in last or e-last[c]>=10:
            keep.append(idx); last[c]=e
    return d.loc[keep].copy()

def main():
    print(f"data={DATA} sha256={sha(DATA)}")
    cols = ["date","code","open","high","low","close","amount","prev_close","isST","turnover"]
    df = pd.read_csv(DATA, usecols=cols, dtype={"code": str}, parse_dates=["date"])
    print(f"rows={len(df)} codes={df.code.nunique()} dates={df.date.min().date()}..{df.date.max().date()} ndays={df.date.nunique()}")
    print("missing:", df.isna().sum().to_dict())
    global CAL; CAL=np.sort(df.date.unique().astype("datetime64[ns]")); print(f"calendar_days={len(CAL)} dedup_rule=same_code_pool_tail entry_idx_diff_vs_last_kept<10 merge greedy_first")
    df = df.sort_values(["code","date"]).reset_index(drop=True)
    g = df.groupby("code", sort=False)
    df["high60"] = g["high"].transform(lambda s: s.rolling(60, min_periods=60).max())
    df["low60"] = g["low"].transform(lambda s: s.rolling(60, min_periods=60).min())
    df["pos60"] = (df.close - df.low60) / (df.high60 - df.low60)
    df["prior10"] = df.close / g["close"].shift(10) - 1
    df["turn_pct60"] = g["turnover"].transform(lambda s: s.rolling(60, min_periods=60).rank(pct=True))
    df["entry_date"] = g["date"].shift(-1); df["entry_open"] = g["open"].shift(-1)
    df["entry_high"] = g["high"].shift(-1); df["entry_low"] = g["low"].shift(-1)
    df["entry_close"] = g["close"].shift(-1); df["entry_prev"] = g["prev_close"].shift(-1)
    df["entry_isST"] = g["isST"].shift(-1); df["entry_amount"] = g["amount"].shift(-1)
    df["exit_date"] = g["date"].shift(-11); df["exit_close"] = g["close"].shift(-11)
    df["gross"] = df.exit_close / df.entry_open - 1
    df["sealed_lu_entry"] = ((df.entry_open == df.entry_high) & (df.entry_open == df.entry_low)
                             & (df.entry_open == df.entry_close) & (df.entry_close / df.entry_prev - 1 >= 0.095))
    df["open_limit_entry"] = (df.entry_open / df.entry_prev - 1 >= 0.095)

    steps = [
        ("all_rows", pd.Series(True, index=df.index)),
        ("feature_complete_pos60_prior10_turnpct60", df[["pos60","prior10","turn_pct60"]].notna().all(axis=1) & (df.high60 > df.low60)),
        ("isST0_failclosed", df.isST == 0),
        ("close>=3", df.close >= 3),
        ("amount_turnover_present_pos", (df.amount > 0) & (df.turnover.notna())),
    ]
    cum = pd.Series(True, index=df.index); funnel = []
    for name, mask in steps:
        cum &= mask.fillna(False); funnel.append((name, int(cum.sum()))); print(f"cum_funnel {name}: {int(cum.sum())}")
    base = df[cum].copy()
    print(f"base qualified pool rows={len(base)} dates={base.date.min().date()}..{base.date.max().date()}")
    base["turn_xs"] = base.groupby("date")["turnover"].rank(pct=True)
    lowcold = (base.pos60 <= 0.3) & (base.prior10 <= 0)
    print(f"gate stages within base={len(base)}: pos60<=0.3 {int((base.pos60<=0.3).sum())}, +prior10<=0 {int(lowcold.sum())}")
    gates = {"A_own60": lowcold & base.turn_pct60.between(0.6, 0.9),
             "B_xs_day": lowcold & base.turn_xs.between(0.6, 0.9)}
    raw = {k: base[m].copy() for k, m in gates.items()}

    def executable(d, label):
        n0 = len(d)
        no_exit = d.entry_open.isna() | d.exit_close.isna() | (d.entry_open <= 0)
        sealed = d.sealed_lu_entry.fillna(False)
        entry_missing = d.entry_isST.isna() | d.entry_amount.isna()
        keep = ~no_exit & ~sealed & ~entry_missing
        print(f"{label}: raw={n0} no_entry_or_exit={int(no_exit.sum())} sealed_limitup_entry={int((sealed & ~no_exit).sum())} "
              f"entry_isST_or_amount_missing_failclosed={int((entry_missing & ~no_exit & ~sealed).sum())} "
              f"open_at_limit_not_sealed_kept={int((d.open_limit_entry.fillna(False) & keep).sum())} executable={int(keep.sum())}")
        return d[keep].copy()

    pools = {k: executable(v, k) for k, v in raw.items()}
    key = lambda d: set(zip(d.date, d.code))
    eA, eB = key(pools["A_own60"]), key(pools["B_xs_day"])
    print(f"RECONCILE_4835 expect A97088 B139994 inter32027 Aonly65061 Bonly107967")
    print(f"overlap_exec A={len(eA)} B={len(eB)} inter={len(eA&eB)} A_only={len(eA-eB)} B_only={len(eB-eA)} jaccard={len(eA&eB)/len(eA|eB):.4f}")
    assert (len(eA&eB),len(eA-eB),len(eB-eA))==(32027,65061,107967), "RECONCILE_FAIL subpool counts vs 4839"
    print("RECONCILE_OK subpools 32027/65061/107967")
    mk = lambda d, ks: d[[k in ks for k in zip(d.date, d.code)]].copy()
    pools["AB_inter"] = mk(pools["A_own60"], eA & eB)
    pools["A_only"] = mk(pools["A_own60"], eA - eB)
    pools["B_only"] = mk(pools["B_xs_day"], eB - eA)
    base_ex = executable(base, "base_control")
    for d in list(pools.values()) + [base_ex]:
        for c in COSTS:
            d[f"net{c}"] = (1 + d.gross) * (1 - c) - 1
        d["week"] = d.date.dt.strftime("%G-W%V")
        d["year"] = d.date.dt.year
    ctrl = base_ex.groupby("date")["net0.005"].mean().rename("ctrl_net005")
    for d in pools.values():
        d["ctrl_net005"] = d.date.map(ctrl); d["excess005"] = d["net0.005"] - d["ctrl_net005"]

    SUB = [("AB_inter","交集 A∩B"),("A_only","A独有"),("B_only","B独有")]
    res, wk, halves = {}, {}, {}
    mid = pools["A_own60"].date.min() + (pools["A_own60"].date.max() - pools["A_own60"].date.min()) / 2
    for k, _ in SUB:
        p = pools[k]
        res[k] = {c: stats(p[f"net{c}"]) for c in COSTS}
        res[k]["excess"] = stats(p["excess005"])
        for c in COSTS:
            s = res[k][c]
            print(f"{k} cost={c:.4f} n={s['n']} mean={s['mean']:.6f} med={s['med']:.6f} p10={s['p10']:.6f} p90={s['p90']:.6f} hit50={s['hit50']:.6f} le-20={s['le_m20']:.6f}")
        w, t, term, mdd = weekly(p, "net0.005"); _, te, _, _ = weekly(p, "excess005")
        wk[k] = dict(weeks=len(w), t=t, term=term, mdd=mdd, excess_t=te)
        print(f"weekly {k} weeks={len(w)} t={t:.4f} compounded_overlapping_approx={term:.4f} mdd={mdd:.4f} excess_t={te:.4f}")
        halves[k] = {}
        for label, sub in [("first_half", p[p.date <= mid]), ("second_half", p[p.date > mid])]:
            s = stats(sub["net0.005"]); _, th, _, _ = weekly(sub, "net0.005"); _, teh, _, _ = weekly(sub, "excess005")
            halves[k][label] = (s, th, teh)
            print(f"{k} {label} cut={mid.date()} n={s['n']} mean={s['mean']:.6f} med={s['med']:.6f} hit50={s['hit50']:.6f} le-20={s['le_m20']:.6f} weekly_t={th:.4f} excess_t={teh:.4f}")
    sb = stats(base_ex["net0.005"])
    print(f"base_control net0.005 n={sb['n']} mean={sb['mean']:.6f} med={sb['med']:.6f} hit50={sb['hit50']:.6f} le-20={sb['le_m20']:.6f}")

    # --- core 4839: yearly tails + concentration, also control yearly for reference ---
    tail_rows = []   # (pool,label,year,n,left dict,right dict,left share,right share)
    for k, lab in SUB + [("base_control","合格池对照")]:
        p = base_ex if k == "base_control" else pools[k]
        for y in sorted(p.year.unique()):
            sub = p[p.year == y]
            left = sub[sub["net0.005"] <= -0.20]; right = sub[sub["net0.005"] >= 0.50]
            lc, rc = tail_conc(left), tail_conc(right)
            tail_rows.append((k, lab, int(y), len(sub), lc, rc))
            print(f"TAIL {k} year={y} n={len(sub)} left_n={lc['n']} left_share={lc['n']/len(sub):.6f} left_codes={lc['codes']} "
                  f"left_repeat_share={lc['repeat_share']:.4f} left_top1={lc['top1']:.4f} left_top5={lc['top5']:.4f} left_hhi={lc['hhi']:.6f} left_max_per_code={lc['max_per_code']} "
                  f"right_n={rc['n']} right_share={rc['n']/len(sub):.6f} right_codes={rc['codes']} right_repeat_share={rc['repeat_share']:.4f} "
                  f"right_top1={rc['top1']:.4f} right_top5={rc['top5']:.4f} right_hhi={rc['hhi']:.6f} right_max_per_code={rc['max_per_code']}")
        # overall
        left = p[p["net0.005"] <= -0.20]; right = p[p["net0.005"] >= 0.50]
        lc, rc = tail_conc(left), tail_conc(right)
        tail_rows.append((k, lab, "ALL", len(p), lc, rc))
        print(f"TAIL {k} year=ALL n={len(p)} left_n={lc['n']} left_share={lc['n']/len(p):.6f} left_codes={lc['codes']} "
              f"left_repeat_share={lc['repeat_share']:.4f} left_top1={lc['top1']:.4f} left_top5={lc['top5']:.4f} left_hhi={lc['hhi']:.6f} left_max_per_code={lc['max_per_code']} "
              f"right_n={rc['n']} right_share={rc['n']/len(p):.6f} right_codes={rc['codes']} right_repeat_share={rc['repeat_share']:.4f} "
              f"right_top1={rc['top1']:.4f} right_top5={rc['top5']:.4f} right_hhi={rc['hhi']:.6f} right_max_per_code={rc['max_per_code']}")
        # pool-level repeat baseline (all seats) for comparison, yearly
        for y in sorted(p.year.unique()):
            sub = p[p.year == y]; pc = tail_conc(sub)
            print(f"POOLCONC {k} year={y} n={len(sub)} codes={pc['codes']} repeat_share={pc['repeat_share']:.4f} top1={pc['top1']:.4f} top5={pc['top5']:.4f}")

    # --- core 4844: dedup tail seats into independent events (overall, chief-year attribution) ---
    dedup_rows=[]  # dict per pool/year/tail
    kept_dict={}
    for k, lab in SUB + [("base_control","合格池对照")]:
        p = base_ex if k == "base_control" else pools[k]
        for tail_name, mask in [("left", p["net0.005"] <= -0.20), ("right", p["net0.005"] >= 0.50)]:
            seats = p[mask]
            kept = dedup_events(seats); kept_dict[(k,tail_name)]=kept
            # cross-year merged: seats whose year != chief year is not tracked per-seat; report chief years
            for y in sorted(p.year.unique())+["ALL"]:
                n_pool = len(p) if y=="ALL" else int((p.year==y).sum())
                n_seat = len(seats) if y=="ALL" else int((seats.year==y).sum())
                n_ind = len(kept) if y=="ALL" else int((kept.year==y).sum())
                codes_ind = int(kept.code.nunique()) if y=="ALL" else int(kept[kept.year==y].code.nunique())
                dedup_rows.append(dict(pool=k,label=lab,year=y,tail=tail_name,n_pool=n_pool,seats=n_seat,ind=n_ind,codes=codes_ind))
                print(f"DEDUP {k} tail={tail_name} year={y} n_pool={n_pool} seats={n_seat} seat_share={n_seat/n_pool:.6f} independent={n_ind} ind_share_of_pool={n_ind/n_pool:.6f} compression_ind_per_seat={(n_ind/n_seat if n_seat else float('nan')):.4f} seats_per_ind={(n_seat/n_ind if n_ind else float('nan')):.4f} ind_codes={codes_ind}")
    # reconcile tail rates vs 4839
    exp={("AB_inter","left"):(403,0.0126),("AB_inter","right"):(79,0.0025),("A_only","left"):(324,0.0050),("A_only","right"):(64,0.0010),("B_only","left"):(1671,0.0155),("B_only","right"):(245,0.0023)}
    for (k,t),(n_exp,rate_exp) in exp.items():
        r=[x for x in dedup_rows if x["pool"]==k and x["tail"]==t and x["year"]=="ALL"][0]
        assert r["seats"]==n_exp and abs(r["seats"]/r["n_pool"]-rate_exp)<0.00005, f"RECONCILE_FAIL tail {k} {t} {r}"
    print("RECONCILE_OK tail seats/rates vs 4839 (403/79,324/64,1671/245; 1.26/0.25,0.50/0.10,1.55/0.23 pct)")

    # --- core 4850: chief independent-event pre-entry (signal-day) features, right vs left ---
    exp_ind={("AB_inter","left"):287,("AB_inter","right"):53,("A_only","left"):229,("A_only","right"):52,("B_only","left"):791,("B_only","right"):134}
    for kk,vv in exp_ind.items():
        assert len(kept_dict[kk])==vv, f"RECONCILE_FAIL ind {kk} {len(kept_dict[kk])}!={vv}"
    print("RECONCILE_OK independent events vs 4844 (inter 287/53, Aonly 229/52, Bonly 791/134)")
    FEATS=["pos60","prior10","turn_pct60","turn_xs"]
    def fstats(sub,col):
        r=sub[col].dropna()
        if len(r)==0: return dict(n=0,mean=np.nan,med=np.nan,p10=np.nan,p25=np.nan,p75=np.nan,p90=np.nan)
        q=r.quantile([.1,.25,.5,.75,.9])
        return dict(n=len(r),mean=float(r.mean()),med=float(q.iloc[2]),p10=float(q.iloc[0]),p25=float(q.iloc[1]),p75=float(q.iloc[3]),p90=float(q.iloc[4]))
    feat_rows=[]  # pool,label,period,tail,feat,stats
    for k,lab in SUB+[("base_control","合格池对照")]:
        pool_all = base_ex if k=="base_control" else pools[k]
        periods=[("ALL",None),(2024,2024),(2025,2025),(2026,2026),("first_half","fh"),("second_half","sh")]
        for tail_name in ["left","right","pool_all_seats"]:
            src = pool_all if tail_name=="pool_all_seats" else kept_dict[(k,tail_name)]
            for per,pv in periods:
                if pv is None: sub=src
                elif pv=="fh": sub=src[src.date<=mid]
                elif pv=="sh": sub=src[src.date>mid]
                else: sub=src[src.year==pv]
                for col in FEATS:
                    st=fstats(sub,col); feat_rows.append((k,lab,per,tail_name,col,st))
                    print(f"FEAT {k} period={per} tail={tail_name} feat={col} n={st['n']} mean={st['mean']:.6f} med={st['med']:.6f} p10={st['p10']:.6f} p25={st['p25']:.6f} p75={st['p75']:.6f} p90={st['p90']:.6f}")
        # right-left median diff ALL
        for col in FEATS:
            L=[r[5] for r in feat_rows if r[0]==k and r[2]=="ALL" and r[3]=="left" and r[4]==col][0]
            R=[r[5] for r in feat_rows if r[0]==k and r[2]=="ALL" and r[3]=="right" and r[4]==col][0]
            print(f"FEATDIFF {k} feat={col} right_med_minus_left_med={R['med']-L['med']:.6f} right_mean_minus_left_mean={R['mean']-L['mean']:.6f} n_left={L['n']} n_right={R['n']}")

    # --- core 4855: sign stability of right-minus-left diffs, two halves + yearly ---
    def sgn(x):
        return "+" if x > 0 else ("-" if x < 0 else "0")
    sign_rows = {}  # (pool,feat,period) -> dict
    for k, lab in SUB + [("base_control", "合格池对照")]:
        for col in FEATS:
            for per in ["ALL", "first_half", "second_half", 2024, 2025, 2026]:
                L = [r[5] for r in feat_rows if r[0] == k and r[2] == per and r[3] == "left" and r[4] == col][0]
                R = [r[5] for r in feat_rows if r[0] == k and r[2] == per and r[3] == "right" and r[4] == col][0]
                dmed, dmean = R['med'] - L['med'], R['mean'] - L['mean']
                sign_rows[(k, col, per)] = dict(dmed=dmed, dmean=dmean, smed=sgn(dmed), smean=sgn(dmean),
                                                n_left=L['n'], n_right=R['n'], med_left=L['med'], med_right=R['med'])
                print(f"SIGN {k} feat={col} period={per} right_med_minus_left_med={dmed:.6f} sign_med={sgn(dmed)} "
                      f"right_mean_minus_left_mean={dmean:.6f} sign_mean={sgn(dmean)} n_left={L['n']} n_right={R['n']}")
    # consistency counts, three subpools only (control excluded, labelled)
    half_agree = half_zero = year_same = year_total = all_same = mean_half_agree = 0
    per_feat = {}
    for col in FEATS:
        pf = dict(half_agree=0, year_same=0, year_total=0)
        for k, lab in SUB:
            a = sign_rows[(k, col, "ALL")]['smed']; fh = sign_rows[(k, col, "first_half")]['smed']
            sh = sign_rows[(k, col, "second_half")]['smed']
            if fh == sh and fh != "0": half_agree += 1; pf['half_agree'] += 1
            if "0" in (fh, sh): half_zero += 1
            if sign_rows[(k, col, "first_half")]['smean'] == sign_rows[(k, col, "second_half")]['smean'] != "0":
                mean_half_agree += 1
            ys = [sign_rows[(k, col, y)]['smed'] for y in (2024, 2025, 2026)]
            year_same += sum(1 for s in ys if s == a); year_total += 3
            pf['year_same'] += sum(1 for s in ys if s == a); pf['year_total'] += 3
            if fh == sh == a and all(s == a for s in ys) and a != "0": all_same += 1
        per_feat[col] = pf
        print(f"SIGNCOUNT feat={col} half_agree={pf['half_agree']}/3 year_same_as_ALL={pf['year_same']}/{pf['year_total']}")
    print(f"SIGNCOUNT TOTAL pools=3 feats=4 half_agree={half_agree}/12 half_zero_cells={half_zero} "
          f"year_same_as_ALL={year_same}/{year_total} all_periods_same_as_ALL={all_same}/12 mean_diff_half_agree={mean_half_agree}/12 cut={mid.date()}")

    def get(k, y):
        for r in tail_rows:
            if r[0] == k and r[2] == y: return r
    si, sa, sb2 = res["AB_inter"][0.005], res["A_only"][0.005], res["B_only"][0.005]
    # conclusion from ALL rows
    def fmed(k,tail,col):
        return [r[5]['med'] for r in feat_rows if r[0]==k and r[2]=="ALL" and r[3]==tail and r[4]==col][0]
    parts=[]
    for k,lab in SUB:
        parts.append(f"{lab}右/左独立{exp_ind[(k,'right')]}/{exp_ind[(k,'left')]} pos60中位{fmed(k,'right','pos60'):.3f}/{fmed(k,'left','pos60'):.3f} prior10中位{fmt_pct(fmed(k,'right','prior10'),1)}/{fmt_pct(fmed(k,'left','prior10'),1)} turn60中位{fmed(k,'right','turn_pct60'):.3f}/{fmed(k,'left','turn_pct60'):.3f} turnXS中位{fmed(k,'right','turn_xs'):.3f}/{fmed(k,'left','turn_xs'):.3f}")
    conclusion=(f"4850右尾事前特征两段/逐年符号只记录(切点{mid.date()},右-左中位差,三池×4特征):"
                f"两段同号{half_agree}/12,逐年与ALL同号{year_same}/{year_total},两段+逐年全与ALL同号{all_same}/12"
                f"(pos60两段{per_feat['pos60']['half_agree']}/3逐年{per_feat['pos60']['year_same']}/9;"
                f"prior10两段{per_feat['prior10']['half_agree']}/3逐年{per_feat['prior10']['year_same']}/9;"
                f"turn_pct60两段{per_feat['turn_pct60']['half_agree']}/3逐年{per_feat['turn_pct60']['year_same']}/9;"
                f"turn_xs两段{per_feat['turn_xs']['half_agree']}/3逐年{per_feat['turn_xs']['year_same']}/9);"
                + "；".join(parts) +
                "@信号日首席事件,门内截断,右尾n小;符号一致性只记录不选优不扫参,追涨证伪、不作买信号,formal_pass=0。")
    print("CONCLUSION:", conclusion)

    def cost_cell(k):
        return (f"中位 {fmt_pct(res[k][0.0025]['med'])} / {fmt_pct(res[k][0.005]['med'])} / {fmt_pct(res[k][0.01]['med'])}；"
                f"均值 {fmt_pct(res[k][0.0025]['mean'])} / {fmt_pct(res[k][0.005]['mean'])} / {fmt_pct(res[k][0.01]['mean'])}")
    def half_cell(k):
        h1, h2 = halves[k]["first_half"], halves[k]["second_half"]
        return (f"前半 n={h1[0]['n']} 中位{fmt_pct(h1[0]['med'])} 均值{fmt_pct(h1[0]['mean'])} 左尾{fmt_pct(h1[0]['le_m20'])} 右尾{fmt_pct(h1[0]['hit50'])} 按周t={h1[1]:.2f} 超额周t={h1[2]:.2f}；"
                f"后半 n={h2[0]['n']} 中位{fmt_pct(h2[0]['med'])} 均值{fmt_pct(h2[0]['mean'])} 左尾{fmt_pct(h2[0]['le_m20'])} 右尾{fmt_pct(h2[0]['hit50'])} 按周t={h2[1]:.2f} 超额周t={h2[2]:.2f}")
    funnel_rows = "\n".join(f"| {n} | {v} |" for n, v in funnel)

    def tail_table():
        rows = []
        for k, lab, y, n, lc, rc in tail_rows:
            rows.append(f"| {lab} | {y} | {n} | {lc['n']} | {fmt_pct(lc['n']/n)} | {lc['codes']} | {fmt_pct(lc['repeat_share'],1)} | {fmt_pct(lc['top1'],1)} | {fmt_pct(lc['top5'],1)} | {lc['max_per_code']} "
                        f"| {rc['n']} | {fmt_pct(rc['n']/n)} | {rc['codes']} | {fmt_pct(rc['repeat_share'],1)} | {fmt_pct(rc['top1'],1)} | {fmt_pct(rc['top5'],1)} | {rc['max_per_code']} |")
        return "\n".join(rows)

    def dedup_table():
        rows=[]
        for k,lab in SUB+[("base_control","合格池对照")]:
            for y in [2024,2025,2026,"ALL"]:
                L=[x for x in dedup_rows if x["pool"]==k and x["tail"]=="left" and x["year"]==y][0]
                R=[x for x in dedup_rows if x["pool"]==k and x["tail"]=="right" and x["year"]==y][0]
                rows.append(f"| {lab} | {y} | {L['n_pool']} | {L['seats']} | {L['ind']} | {L['ind']/L['seats']:.3f} | {L['seats']/L['ind']:.2f} | {fmt_pct(L['ind']/L['n_pool'])} | {R['seats']} | {R['ind']} | {R['ind']/R['seats']:.3f} | {R['seats']/R['ind']:.2f} | {fmt_pct(R['ind']/R['n_pool'])} |")
        return "\n".join(rows)
    def feat_table(periods):
        rows=[]
        for k,lab in SUB+[("base_control","合格池对照")]:
            for per in periods:
                for tail_name,tn in [("right","右尾独立"),("left","左尾独立"),("pool_all_seats","池全部席")]:
                    cells=[]
                    n=None
                    for col in FEATS:
                        st=[r[5] for r in feat_rows if r[0]==k and r[2]==per and r[3]==tail_name and r[4]==col][0]; n=st['n']
                        cells.append(f"{st['med']:.3f} [{st['p25']:.3f},{st['p75']:.3f}]" if col!="prior10" else f"{fmt_pct(st['med'],1)} [{fmt_pct(st['p25'],1)},{fmt_pct(st['p75'],1)}]")
                    rows.append(f"| {lab} | {per} | {tn} | {n} | "+" | ".join(cells)+" |")
        return "\n".join(rows)
    def dcell(k, col, per):
        r = sign_rows[(k, col, per)]
        v = (("+" if r['dmed'] > 0 else "") + fmt_pct(r['dmed'], 1)) if col == "prior10" else f"{r['dmed']:+.3f}"
        return f"{v} ({r['smed']})"
    def sign_half_table():
        rows = []
        for k, lab in SUB + [("base_control", "合格池对照(不计入计数)")]:
            for col in FEATS:
                fh, sh = sign_rows[(k, col, "first_half")], sign_rows[(k, col, "second_half")]
                agree = "同号" if fh['smed'] == sh['smed'] and fh['smed'] != "0" else "异号/零"
                rows.append(f"| {lab} | {col} | {dcell(k,col,'ALL')} | {dcell(k,col,'first_half')} | {dcell(k,col,'second_half')} | {agree} | 右/左 {fh['n_right']}/{fh['n_left']} | 右/左 {sh['n_right']}/{sh['n_left']} |")
        return "\n".join(rows)
    def sign_year_table():
        rows = []
        for k, lab in SUB + [("base_control", "合格池对照(不计入计数)")]:
            for col in FEATS:
                a = sign_rows[(k, col, "ALL")]['smed']
                ys = [sign_rows[(k, col, y)]['smed'] for y in (2024, 2025, 2026)]
                ns = "/".join(f"{sign_rows[(k,col,y)]['n_right']}/{sign_rows[(k,col,y)]['n_left']}" for y in (2024, 2025, 2026))
                rows.append(f"| {lab} | {col} | {dcell(k,col,'ALL')} | {dcell(k,col,2024)} | {dcell(k,col,2025)} | {dcell(k,col,2026)} | {sum(1 for s in ys if s==a)}/3 | {ns} |")
        return "\n".join(rows)
    report = f"""# 4855 4850右尾事前特征两段稳定性只记录（续4850）

**只记录、追涨证伪、不作买信号、不选优、不扫参。** 复用4839三子池与尾部定义
（门=pos60≤0.3且prior10≤0且换手分位0.6–0.9，A=个股60日rank、B=当日合格池
横截面分位，交集/A独有/B独有可执行；后续10日净收益0.5%成本，左尾≤-20%/
右尾≥+50%），对账复刻4839：交集32027/A独有65061/B独有107967，左尾率
1.26/0.50/1.55%、右尾0.25/0.10/0.23%（脚本assert，见output.txt RECONCILE_OK）。
**本项（续4850）**：按4850已有两段切分（切点2025-07-22，A池信号日区间中点，前半信号日≤切点）与逐年（2024/2025/2026，首席信号日年份归属），记录4844独立事件首席席信号日（入场前）pos60/prior10/换手（turn_pct60=个股60日rank、turn_xs=当日横截面分位，两者都报）右尾−左尾中位差的符号一致性（均值差符号附记于output.txt SIGN行）；计数口径：三子池×4特征=12格，两段同号=前后半符号相同且非零，逐年同号=该年符号与ALL符号相同（共36格），合格池对照只附表不计入计数。符号为差值精确符号（>0为+、<0为-、=0为0），近零差不设阈值、不扫参。注意门截断：pos60≤0.3、prior10≤0，A门截turn_pct60、B门截turn_xs于0.6–0.9，交集两者皆截、独有池另一分位未截，差异只记录不选优、不作买信号。**去重规则（4844冻结）**：同代码+同子池+同尾别，按入场日排序贪心取首席，
后续席入场日与上一保留席入场日的交易日序号差（全文件交易日历）<10则合并
为同一独立事件，≥10另起一事件；逐年独立事件按首席信号日年份归属（逐年
和=ALL），席数按席信号日年份。压缩比=独立事件/席；独立事件占比分母=
该池该年（ALL为全期）可执行席总数n。**formal_pass=0**：未做代码末位奇偶
分半五线判定，不报过线候选。试次=0新门。数字全部来自 `run.py`（`output.txt`）。

| P2固定表 | 值 |
|---|---|
| 样本数 | 交集 {si['n']} 笔；A独有 {sa['n']} 笔；B独有 {sb2['n']} 笔；合格池可执行 {len(base_ex)} 笔（对照） |
| 区间 | 数据 {df.date.min().date()}..{df.date.max().date()}；信号日 {pools['A_own60'].date.min().date()}..{pools['A_own60'].date.max().date()}；逐年按信号日年份（2024/2025/2026，2026为至11-30信号的截尾年） |
| 宇宙/ST/退市 | 主板文件全池含退市行；信号日点时 isST=0（缺失fail-closed）、close≥3、amount>0、turnover非缺；2026-12-09..15 isST/amount/turnover 整段缺失，该段信号与入场一律剔除不造数 |
| 入场离场 | 信号日收盘后可知；T+1次日开盘入场，封板涨停（入场日open=high=low=close且涨幅≥9.5%）剔除并计数；持有10交易日，入场日后第10个交易日收盘出（信号行+11） |
| 成本0.25/0.5/1% | 交集 {cost_cell('AB_inter')}；A独有 {cost_cell('A_only')}；B独有 {cost_cell('B_only')}（净收益=(1+毛收益)(1-成本)-1；尾部判定用0.5%口径） |
| 终值中位p10p90 | 单笔净倍数(0.5%) 交集 中位{1+si['med']:.4f}/p10 {1+si['p10']:.4f}/p90 {1+si['p90']:.4f}，A独有 中位{1+sa['med']:.4f}/p10 {1+sa['p10']:.4f}/p90 {1+sa['p90']:.4f}，B独有 中位{1+sb2['med']:.4f}/p10 {1+sb2['p10']:.4f}/p90 {1+sb2['p90']:.4f}；按周等权连乘终值 交集{wk['AB_inter']['term']:.4f}/A独有{wk['A_only']['term']:.4f}/B独有{wk['B_only']['term']:.4f}（重叠持有近似，非可执行组合终值） |
| 最大回撤 | 按周等权净值最大回撤 交集{fmt_pct(wk['AB_inter']['mdd'])}/A独有{fmt_pct(wk['A_only']['mdd'])}/B独有{fmt_pct(wk['B_only']['mdd'])}（重叠近似） |
| 两段 | 切点 {mid.date()}（4850已有切分）。符号一致性：两段同号{half_agree}/12、均值差两段同号{mean_half_agree}/12（见下符号表）。收益：交集：{half_cell('AB_inter')}。A独有：{half_cell('A_only')}。B独有：{half_cell('B_only')} |
| 逐年 | 符号与ALL同号{year_same}/{year_total}、两段+逐年全与ALL同号{all_same}/12（见下逐年符号表）；收益/尾部见去重表与尾部表（0.5%成本） |
| 按周t | 按周等权（ISO周，0.5%）交集 t={wk['AB_inter']['t']:.2f}（{wk['AB_inter']['weeks']}周）/ A独有 t={wk['A_only']['t']:.2f} / B独有 t={wk['B_only']['t']:.2f}（未消除10日重叠自相关，只作量级记录） |
| 对照组差值t | 同日合格池等权对照：交集超额均值{fmt_pct(res['AB_inter']['excess']['mean'])}、中位{fmt_pct(res['AB_inter']['excess']['med'])}、按周超额t={wk['AB_inter']['excess_t']:.2f}；A独有{fmt_pct(res['A_only']['excess']['mean'])}/{fmt_pct(res['A_only']['excess']['med'])}/t={wk['A_only']['excess_t']:.2f}；B独有{fmt_pct(res['B_only']['excess']['mean'])}/{fmt_pct(res['B_only']['excess']['med'])}/t={wk['B_only']['excess_t']:.2f}。对照池左尾{fmt_pct(sb['le_m20'])}、右尾{fmt_pct(sb['hit50'])}、中位{fmt_pct(sb['med'])} |
| 滚动样本外 | 未核实（N/A，只记录尾部构成、非策略验证） |
| 结论一句 | {conclusion} |

可复跑：`python3 ~/workspace/goals/goal-4/hidden_files/helper-loop/run-20261216-0707/4855_item/run.py > ~/workspace/goals/goal-4/hidden_files/helper-loop/run-20261216-0707/4855_item/output.txt 2>&1`（脚本同时重写本 report.md）

## 漏斗（累计，与4835共用合格池）

| 阶段 | 行数 |
|---|---|
{funnel_rows}
| A 原始信号 / 可执行 | {len(raw['A_own60'])} / {len(pools['A_own60'])} |
| B 原始信号 / 可执行 | {len(raw['B_xs_day'])} / {len(pools['B_xs_day'])} |
| 交集 / A独有 / B独有（可执行） | {si['n']} / {sa['n']} / {sb2['n']} |

剔除计数明细（无入场/离场、封板涨停入场、入场isST/amount缺失fail-closed）见 output.txt。

## 右−左中位差符号：前后两段（切点 {mid.date()}，4850已有切分）

差值=右尾独立中位−左尾独立中位（prior10为百分点，其余为分位/位置差）；括号内为符号。
计数（三子池×4特征）：两段同号 {half_agree}/12（零差格 {half_zero}），均值差两段同号 {mean_half_agree}/12。

| 子池 | 特征 | ALL差(号) | 前半差(号) | 后半差(号) | 两段 | 前半n | 后半n |
|---|---|---|---|---|---|---|---|
{sign_half_table()}

## 右−左中位差符号：逐年（首席年份归属）

计数：逐年与ALL同号 {year_same}/{year_total}，两段+逐年全与ALL同号 {all_same}/12；
分特征 两段/逐年：pos60 {per_feat['pos60']['half_agree']}/3、{per_feat['pos60']['year_same']}/9；
prior10 {per_feat['prior10']['half_agree']}/3、{per_feat['prior10']['year_same']}/9；
turn_pct60 {per_feat['turn_pct60']['half_agree']}/3、{per_feat['turn_pct60']['year_same']}/9；
turn_xs {per_feat['turn_xs']['half_agree']}/3、{per_feat['turn_xs']['year_same']}/9。
2026为截尾年（信号至11-30）且左尾独立数远多于前两年，逐年符号不可比作稳定性证明。

| 子池 | 特征 | ALL差(号) | 2024差(号) | 2025差(号) | 2026差(号) | 与ALL同号 | 逐年n右/左(24/25/26) |
|---|---|---|---|---|---|---|---|
{sign_year_table()}

读法（只记录）：符号一致/不一致只刻画该冻结门、事后尾别定义下中位差方向的
跨段跨年记录；右尾独立n小（逐年个位至数十）、门内截断、近零差符号易翻，
不构成选特征/选池/选年依据，不选优、不作买信号。精确差值与均值差见
output.txt SIGN/SIGNCOUNT 行。


## 事前特征：右尾独立（4850复刻，水平值） vs 左尾独立 vs 池全部席（信号日，中位[IQR]）

| 子池 | 期 | 组 | n | pos60 | prior10 | turn_pct60(个股60日) | turn_xs(当日横截面) |
|---|---|---|---|---|---|---|---|
{feat_table(["ALL","first_half","second_half"])}

逐年（首席年份归属；池全部席按席年份）：

| 子池 | 期 | 组 | n | pos60 | prior10 | turn_pct60(个股60日) | turn_xs(当日横截面) |
|---|---|---|---|---|---|---|---|
{feat_table([2024,2025,2026])}

读法（只记录）：右尾独立事件数远少于左尾（见去重表），小样本中位易受单年/单码
影响；特征在门内截断、且尾别由后续10日收益事后定义，事前差异不构成可交易
规则，不选优、不作买信号。右-左中位差精确值见 output.txt SIGN 行（ALL与FEATDIFF一致）。

## 去重：席数→独立事件数（逐年，首席年份归属，4844复刻）

| 子池 | 年 | n池席 | 左尾席 | 左尾独立 | 左压缩比(独立/席) | 左席/独立 | 左独立占比(分母n池席) | 右尾席 | 右尾独立 | 右压缩比 | 右席/独立 | 右独立占比(分母n池席) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
{dedup_table()}

读法（只记录）：压缩比越低说明尾部席越由同码重叠入池堆出；独立事件占比
与席占比之差即重复席虚增部分。去重不改变收益分布与中位为负的事实，
不构成选池/选年依据，不作买信号。精确小数见 output.txt DEDUP 行。

## 逐年尾部构成与重复码集中度（4839复刻对账）（后续10日，0.5%成本；左尾≤-20%，右尾≥+50%）

| 子池 | 年 | n | 左尾席 | 左尾占比 | 左尾码数 | 左尾重复席占比 | 左尾top1 | 左尾top5 | 左尾单码最多席 | 右尾席 | 右尾占比 | 右尾码数 | 右尾重复席占比 | 右尾top1 | 右尾top5 | 右尾单码最多席 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
{tail_table()}

读法（只记录）：信号逐日重叠、同一股票可连续多日入池，尾部席不是独立事件，
重复席占比高首先反映重叠入池而非独立机会集中；全池席重复占比基线见 output.txt
POOLCONC 行。左/右尾占比逐年变化只刻画该冻结池在各年的尾部构成，不构成选池/
选年依据，不作买信号。HHI 与精确小数见 output.txt TAIL 行。

## 局限与未核实

- 本项只记录右-左中位差两段/逐年符号一致性（尾别事后定义、门内截断、右尾n小、近零差符号易翻、2026截尾年）；符号计数非显著性检验，稳定性未核实且不作判断；去重窗10交易日为冻结口径，去重窗10交易日为冻结口径（与持有期同长），换窗结果未核实且不扫窗选优；三子池/各年孰优未核实且不作判断；formal_pass=0，不报过线。\n- 原4839只记录尾部构成：三子池/各年孰优未核实且不作判断；formal_pass=0，不报过线。
- 门阈值源自4821 in-sample赢家共性取整（经4830/4835），全历史非样本外验证。
- close复权口径未核实；停牌致入场/离场延迟未剔除；退市无离场价者剔除，终端收益
  未核实（幸存者偏差方向为高估尾部、左尾或被低估）。
- 封板判定为全日一字近似；集合竞价真实可成交量未核实；离场日封板跌停未递延，
  左尾可执行性未核实。
- 2026-12-09..15 isST/amount/turnover缺失原因未核实，fail-closed截尾，2026年为
  不完整年（信号至11-30），逐年比较须注意。
- turnover字段口径未核实，横截面比较默认同口径。
"""
    with open(os.path.join(OUTDIR, "report.md"), "w") as f: f.write(report)
    print("wrote report.md")

if __name__ == "__main__":
    main()

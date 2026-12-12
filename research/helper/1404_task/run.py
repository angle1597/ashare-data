#!/usr/bin/env python3
"""1404 cold-pool excluding recent earnings-loss: before/after (paper only).
Baseline = helper981 Panel/run_cold cold_A (maskA elig&pr>0.6&po<=0.2&pa<=0.2,
gate above[t-1], 8 slots hold10 lag1 close), panel helper942 ext
2021-01-04..2026-12-11, 30 seeds paired, costs 0.25/0.5/1%.
PROXY (declared, not a financial-statement loss field): local classified ann
table has NO earn_down/loss category (6 cats only, earn_up only) and no
income-statement field was found locally -> true 'recent reported loss'
UNVERIFIED. Proxy earn_down_proxy built from 04-ann data_raw announcement
titles: title contains (预亏|首亏|业绩亏损|预告亏损) [v1 (业绩预告|业绩快报)&(预亏|首亏|亏损)
matched only 5 rows because loss forecasts are titled 业绩预亏公告, not 业绩预告;
definition corrected to intended semantics before any non-null result, disclosed], PIT
signal_date by disclose ts bucket (pre<09:15 same trading day, else next
trading day; classify.py convention). Exclusion rule (1 cell tested, frozen,
not searched): at entry decision t, drop candidate if its latest proxy
signal_date in [t-1-90 calendar days, t-1]. Regular annual/semiannual report
losses without such a forecast title are NOT captured (proxy gap).
Local run_cold variant with exclusion mask; asserted identical to helper981
run_cold when exclusion empty (seed0, 0.5%)."""
import glob, math, os, re, sys, warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.expanduser("~/workspace/helper981"))
sys.path.insert(0, os.path.expanduser("~/.local/lib/python3.12/site-packages"))
import numpy as np, pandas as pd
from run import Panel, run_cold, mdd, stats, weekly_log

ANN = os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann")
p = Panel(os.path.expanduser("~/workspace/helper942/cache_full5_v3_ext.npz"),
          os.path.expanduser("~/workspace/helper942/bs_aligned_v3_ext.npz"))
days, syms = p.days, p.syms
a, b = p.di["2021-01-04"], p.di["2026-12-11"]
dates = days[a:b+1]; ret_yrs = np.array([int(x[:4]) for x in dates[1:]])
ew = np.concatenate([[1.0], np.cumprod(1 + p.mret[a+1:b+1])]); ew_w = weekly_log(ew, dates)
ew_rets = ew[1:] / ew[:-1] - 1
print(f"ITEM1404 WINDOW {dates[0]}..{dates[-1]} ndays={b-a+1} PANEL {days[0]}..{days[-1]} T={p.T} N={p.N} main={int(p.main.sum())}")
print(f"EW term_gross={ew[-1]:.4f} mdd={mdd(ew):.4f} seg21-23={np.prod(1+ew_rets[ret_yrs<=2023]):.4f} "
      f"seg24-26={np.prod(1+ew_rets[ret_yrs>=2024]):.4f} "
      + " ".join(f"yr{y}={np.prod(1+ew_rets[ret_yrs==y]):.4f}" for y in range(2021, 2027)))

def tstat(v):
    v = np.asarray(v, float); v = v[np.isfinite(v)]
    if len(v) < 2 or v.std(ddof=1) == 0: return len(v), float('nan'), float('nan')
    return len(v), float(v.mean()), float(v.mean() / (v.std(ddof=1) / math.sqrt(len(v))))

# ---- classified check + proxy build ----
cl = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(f"{ANN}/classified/ann_classified_20??.parquet"))],
               ignore_index=True)
print(f"ANN_CLASSIFIED1404 shape={cl.shape} cats={cl.category.value_counts().to_dict()} "
      f"earn_down_in_classified={int((cl.category=='earn_down').sum())} signal {cl.signal_date.min()}..{cl.signal_date.max()}")
ci = {s[-6:]: i for i, s in enumerate(syms)}
day_arr = np.array(days)
def signal_idx(ts):
    d, tm = ts[:10], ts[11:19]
    k = int(np.searchsorted(day_arr, d))
    if k < len(days) and days[k] == d and tm < "09:15:00":
        return k
    k = int(np.searchsorted(day_arr, d, side='right'))
    return k if k < len(days) else None
raw_files = sorted(glob.glob(f"{ANN}/data_raw/ann_raw_*.parquet"))
events = []; n_raw = 0; n_title = 0
for f in raw_files:
    df = pd.read_parquet(f, columns=["art_code", "code", "title", "notice_date", "display_time", "ei_time"])
    n_raw += len(df)
    t = df.title.fillna("")
    m = t.str.contains("预亏|首亏|业绩亏损|预告亏损")
    n_title += int(m.sum())
    for _, r in df[m].iterrows():
        ts = ""
        for col in ("ei_time", "display_time"):
            v = str(r[col] or "").strip().replace("T", " ")
            mm = re.match(r"(\d{4}-\d{2}-\d{2})[ ](\d{2}:\d{2}:\d{2})", v)
            if mm: ts = f"{mm.group(1)} {mm.group(2)}"; break
            mm = re.match(r"(\d{4}-\d{2}-\d{2})", v)
            if mm: ts = f"{mm.group(1)} 15:00:00"; break
        if not ts:
            nd = str(r.notice_date or "")[:10]
            ts = f"{nd} 15:00:00" if nd else ""
        if not ts: continue
        k = signal_idx(ts)
        code6 = str(r.code).zfill(6)
        if k is None or code6 not in ci: continue
        events.append((k, ci[code6], str(r.art_code), str(r.title)[:60]))
ev = pd.DataFrame(events, columns=["sig_idx", "i", "art", "title"]).drop_duplicates(["art", "i"])
print(f"PROXY1404 raw_files={len(raw_files)} raw_rows={n_raw} title_match_rows={n_title} "
      f"events_dedup_in_universe={len(ev)} stocks={ev.i.nunique()} "
      f"signal {days[ev.sig_idx.min()]}..{days[ev.sig_idx.max()]} "
      + " ".join(f"yr{y}={int((pd.Series([days[k][:4] for k in ev.sig_idx])==str(y)).sum())}" for y in range(2021, 2027)))
for _, r in ev.head(3).iterrows():
    print(f"PROXYEX1404 signal={days[r.sig_idx]} sym={syms[r.i][-6:]} title={r.title}")
# bad[t,i]: proxy signal in [t-90cal, t] (decision uses bad[t-1])
bad = np.zeros((p.T, p.N), bool)
cal = pd.to_datetime(days).values.astype('datetime64[D]').astype(int)
for k, i in zip(ev.sig_idx, ev.i):
    lo = k; hi = int(np.searchsorted(cal, cal[k] + 90, side='right')) - 1
    bad[lo:hi+1, i] = True
print(f"PROXY1404 bad_stockdays_window={int(bad[a:b+1].sum())} maskA_stockdays={int(p.maskA[a:b+1].sum())} "
      f"maskA_and_bad_stockdays={int((p.maskA[a:b+1] & bad[a:b+1]).sum())} "
      f"share={float((p.maskA[a:b+1] & bad[a:b+1]).sum()/max(p.maskA[a:b+1].sum(),1)):.4f}")

def run_cold_excl(p, a, b, cost, seed, badmask=None):
    rng = np.random.default_rng(seed); K = 8
    cap = np.full(K, 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K; entcap = [0.0]*K
    eq = np.zeros(b-a+1); trades = []
    for t in range(a, b+1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((p.traded[t, i] and not p.dnS[t, i]) or t == b):
                r = p.P[t, i]/p.P[ent[j], i]-1; cap[j] *= (1+r-cost)
                trades.append((ent[j], t, i, float(r), float(entcap[j]))); hold[j] = -1
        if t < b and p.above[t-1]:
            base = p.maskA[t-1] if badmask is None else (p.maskA[t-1] & ~badmask[t-1])
            cand = np.where(base & p.traded[t] & ~p.luS[t])[0]
            free = [j for j in range(K) if hold[j] < 0]; held = {h for h in hold if h >= 0}
            cl_ = [int(i) for i in cand if i not in held]
            if free and cl_:
                pick = list(rng.choice(cl_, len(free), replace=False)) if len(cl_) > len(free) else list(cl_)
                for j, i in zip(free, pick): hold[j] = int(i); ent[j] = t; exd[j] = t+10; entcap[j] = cap[j]
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0: v[j] = cap[j]*p.P[t, hold[j]]/p.P[ent[j], hold[j]]
        eq[t-a] = v.sum()
    return eq, trades

eq_ref, _ = run_cold(p, a, b, 0.005, 0)
eq_loc, _ = run_cold_excl(p, a, b, 0.005, 0, None)
print(f"ASSERT1404 local_engine_noexcl_vs_helper981 seed0 maxdiff={np.max(np.abs(eq_ref-eq_loc)):.2e}")
assert np.max(np.abs(eq_ref - eq_loc)) < 1e-12

def summarize(tag, eqs, ntrs=None):
    eqs = np.array(eqs); rets = eqs[:, 1:] / eqs[:, :-1] - 1
    tm, t10, t90 = stats(eqs[:, -1]); dm, d10, d90 = stats([mdd(e) for e in eqs])
    seg = [float(np.median([np.prod(1+rets[k, m]) for k in range(len(eqs))]))
           for m in (ret_yrs <= 2023, ret_yrs >= 2024)]
    yrs = [float(np.median([np.prod(1+rets[k, ret_yrs == y]) for k in range(len(eqs))])) for y in range(2021, 2027)]
    ts, te = [], []
    for k in range(len(eqs)):
        lw = weekly_log(eqs[k], dates); ts.append(tstat(lw.values)[2])
        df = pd.concat([lw, ew_w], axis=1, join='inner').dropna()
        te.append(tstat((df.iloc[:, 0] - df.iloc[:, 1]).values)[2])
    roll = []
    for y0 in range(2021, 2026):
        m = (ret_yrs >= y0) & (ret_yrs <= y0 + 1)
        roll.append(float(np.median([np.prod(1+rets[k, m]) for k in range(len(eqs))])))
    print(f"{tag} term_med={tm:.4f} p10={t10:.4f} p90={t90:.4f} mdd_med={dm:.4f} mdd_p10={d10:.4f} mdd_p90={d90:.4f} "
          f"seg21-23={seg[0]:.4f} seg24-26={seg[1]:.4f} "
          + " ".join(f"yr{y}={yrs[y-2021]:.4f}" for y in range(2021, 2027))
          + f" weekly_t_self_med={np.median(ts):.2f} vsEW_t_med={np.median(te):.2f} nweeks={len(ew_w)}"
          + (f" ntr_med={np.median(ntrs):.0f}" if ntrs is not None else "")
          + " roll2y=" + "/".join(f"{v:.4f}" for v in roll) + " (2021-22..2025-26 pseudo-OOS)")
    return eqs

elig_n = p.elig[a:b+1].sum(1); mask_n = p.maskA[a:b+1].sum(1); gate = p.above[a-1:b]
print(f"FUNNEL1404 elig_per_day_med={np.median(elig_n):.0f} maskA_per_day_med={np.median(mask_n):.0f} "
      f"maskA_excl_per_day_med={np.median((p.maskA[a:b+1] & ~bad[a:b+1]).sum(1)):.0f} "
      f"gate_open_days={int(gate.sum())}/{len(gate)}")
for cost in (0.0025, 0.005, 0.01):
    eqs0, eqs1, n0, n1, tr0_all, tr1_all = [], [], [], [], [], []
    for sd in range(30):
        e0, t0 = run_cold_excl(p, a, b, cost, sd, None)
        e1, t1 = run_cold_excl(p, a, b, cost, sd, bad)
        eqs0.append(e0); eqs1.append(e1); n0.append(len(t0)); n1.append(len(t1))
        tr0_all.append(t0); tr1_all.append(t1)
    summarize(f"BASE1404 cost={cost:.3%}", eqs0, n0)
    summarize(f"EXCL1404 cost={cost:.3%}", eqs1, n1)
    ratio = np.array(eqs1)[:, -1] / np.array(eqs0)[:, -1]
    # paired weekly log diff t (median seed)
    dts = []
    for k in range(30):
        d = (weekly_log(np.array(eqs1)[k], dates) - weekly_log(np.array(eqs0)[k], dates)).dropna()
        dts.append(tstat(d.values)[2])
    print(f"DIFF1404 cost={cost:.3%} term_ratio_excl_over_base_med={np.median(ratio):.4f} "
          f"p10={np.percentile(ratio,10):.4f} p90={np.percentile(ratio,90):.4f} "
          f"seeds_excl_better={int((ratio>1).sum())}/30 paired_weekly_diff_t_med={np.median(dts):.2f} "
          f"ntr_base_med={np.median(n0):.0f} ntr_excl_med={np.median(n1):.0f}")
    if cost == 0.005:
        for tag, alltr in (("base", tr0_all), ("excl", tr1_all)):
            trs = [tr for s in alltr for tr in s]
            net = np.array([r - cost for _, _, _, r, _ in trs])
            flagged = [tr for tr in trs if bad[tr[0]-1, tr[2]]]
            fnet = np.array([r - cost for _, _, _, r, _ in flagged]) if flagged else np.array([np.nan])
            print(f"TRADE1404 {tag} cost=0.500% n_all_seeds={len(trs)} net_mean={net.mean():.4f} "
                  f"net_median={np.median(net):.4f} winrate={(net>0).mean():.4f} "
                  f"flagged_trades={len(flagged)} flagged_share={len(flagged)/len(trs):.4f} "
                  f"flagged_net_mean={np.nanmean(fnet):.4f} flagged_net_median={np.nanmedian(fnet):.4f} "
                  f"flagged_winrate={float((fnet>0).mean()) if flagged else float('nan'):.4f}")
# control random elig 0.5%
eqs_r, ntrs_r = [], []
for sd in range(30):
    eq, tr = run_cold(p, a, b, 0.005, sd, rand=True); eqs_r.append(eq); ntrs_r.append(len(tr))
summarize("CTRL1404 random_elig cost=0.500%", eqs_r, ntrs_r)
print("NOTE1404 PROXY ONLY: classified ann has no earn_down/loss category, no income-statement loss field found locally -> "
      "true recent-reported-loss exclusion UNVERIFIED; proxy=ann title (预亏|首亏|业绩亏损|预告亏损) [v1 conjunction matched 5 rows, corrected+disclosed], signal PIT bucket, "
      "exclude if signal within prior 90 calendar days at decision t-1; annual-report losses w/o forecast title not captured; "
      "预减-only (decline, not loss) not excluded; 亏损收窄-type titles still flagged (still loss). "
      "2026-12-09..11 isST placeholder + Dec ann unclassified/unverified; delisted final-crash/dividend/slippage unverified; "
      "pseudo-OOS. Trials: 1 exclusion cell tested (90d proxy), 0 params selected/searched. Paper only, no orders.")
print("DONE1404")

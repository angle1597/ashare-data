#!/usr/bin/env python3
"""1326 R2公告窄口复跑汇总 (paper only, no orders, no push).

Frozen definition (HELPER_TODO #4/#7/#8/#103, no new thresholds, no new event def):
 R2 = ctrl_change (控股权/实控人变更) + earn_up (业绩预增/扭亏标题明示子集) two cells.
 Entry (103 main): all buckets; signal_date open (pre=same day, intra/post=next
 trading day per classified table); if that open is one-word limit-up
 (H==L and gap>=9.5% vs last known close) or no open (suspension), defer to
 first buyable open within 10 trading days; non-one-word limit-up open and
 limit-down open count buyable (fill assumption unverified). PIT isST excluded
 at candidate day, last known close >=3. Same code+signal_date dedup (earliest
 disclose), then same code+entry_date dedup.
 Exit: close at entry+5/10/20 trading days, defer past limit-down/no-close
 (<=60d, else NaN/truncated). Costs 0.25/0.5/1% round-trip deducted per trade.
 Terminal: single-stock non-overlapping basket (same-day multi-signal random
 pick 1, 30 seeds, median) exactly as #103.
 Random control: 200 sims per cell; same entry days as events, each day pick
 1 random eligible main-board stock (prev close>=3, PIT non-ST, open>0, not
 one-word limit-up), same hold/exit/cost/non-overlap basket logic.
 Hit rate = share of 200 random terminals >= event basket median terminal.
Data: classified announcements 2021-2026 (signal to 2026-11-30 ctrl /
2026-10-21 earn; Dec-2026 raw crawl exists but unclassified -> NOT used,
unverified) + helper942 v3_ext panel to 2026-12-11 incl delisted
(2026-12-09..11 isST placeholder False, amount/turnover NaN, unverified).
Engine: helper981 Panel (O/C/H/L/ISST/days/syms). Trials: 0 new params;
3 tags (ctrl/earn/both) x 3 holds x 3 costs = 27 frozen cells rerun.
"""
import glob, json, os, sys, warnings
warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.expanduser("~/workspace/helper981"))
sys.path.insert(0, os.path.expanduser("~/.local/lib/python3.12/site-packages"))
import numpy as np, pandas as pd
from run import Panel  # helper981 engine

ANN = os.path.expanduser("~/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann")
CACHE = os.path.expanduser("~/workspace/helper942/cache_full5_v3_ext.npz")
BS = os.path.expanduser("~/workspace/helper942/bs_aligned_v3_ext.npz")
HOLDS = [5, 10, 20]; COSTS = [0.0025, 0.005, 0.01]; MAXDEFER = 10; NRAND = 200

p = Panel(CACHE, BS)
O, C, H, L, isST = p.O, p.C, p.H, p.L, p.ISST
days, syms, T, N = p.days, p.syms, p.T, p.N
di = {x: i for i, x in enumerate(days)}; ci = {s[-6:]: i for i, s in enumerate(syms)}
Cf = p.Cf
Rday = np.zeros((T, N)); Rday[1:] = Cf[1:] / Cf[:-1] - 1; Rday[~np.isfinite(Rday)] = 0
print(f"PANEL_EXT {days[0]}..{days[-1]} T={T} N={N} main={int(p.main.sum())} "
      f"note 2026-12-09..11 isST placeholder unverified")

def exit_idx(en, i, h):
    ex = en + h
    for _ in range(60):
        if ex >= T: return None
        if np.isfinite(C[ex, i]) and Rday[ex, i] > -0.095: return ex
        ex += 1
    return None

def stats(s):
    s = pd.Series(s).dropna()
    if len(s) == 0: return dict(n=0)
    return dict(n=int(len(s)), mean=round(float(s.mean()), 4), median=round(float(s.median()), 4),
                win=round(float((s > 0).mean()), 4), p10=round(float(s.quantile(.1)), 4),
                p90=round(float(s.quantile(.9)), 4))

def weekly_t(df, col):
    w = df.groupby("week")[col].mean()
    t = float(w.mean() / (w.std(ddof=1) / np.sqrt(len(w)))) if len(w) > 2 and w.std(ddof=1) > 0 else np.nan
    return dict(weeks=int(len(w)), weekly_mean=round(float(w.mean()), 4), t=round(t, 3))

cl = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(f"{ANN}/classified/ann_classified_20??.parquet"))],
               ignore_index=True)
print("ANN_CLASSIFIED", cl.shape, cl.category.value_counts().to_dict())
for cat in ("ctrl_change", "earn_up"):
    e = cl[cl.category == cat]
    print(f"ANN {cat} rows={len(e)} signal {e.signal_date.min()}..{e.signal_date.max()} "
          f"bucket={e.bucket.value_counts().to_dict()}")
print("ANN_DEC2026 classified rows signal>=2026-12-01:",
      int((cl.signal_date.astype(str) >= "2026-12-01").sum()),
      "(raw crawl ann_202612.parquet unclassified, not used, unverified)")

def build(cat):
    e0 = cl[cl.category == cat].copy()
    funnel = {"rows": int(len(e0)), "bucket": {k: int(v) for k, v in e0.bucket.value_counts().items()}}
    e = e0.copy(); e["code6"] = e.code.astype(str).str.zfill(6)
    e = e.sort_values("disclose_ts").drop_duplicates(["code6", "signal_date"], keep="first")
    funnel["dedup_code_signaldate"] = int(len(e))
    rows, skips = [], {}
    first_sealed = first_noopen = 0
    for _, r in e.iterrows():
        sd = str(r.signal_date)[:10]
        if sd not in di or r.code6 not in ci:
            skips["not_in_calendar_or_universe"] = skips.get("not_in_calendar_or_universe", 0) + 1; continue
        t0, i = di[sd], ci[r.code6]
        reasons, entry = [], None
        for k in range(MAXDEFER + 1):
            t = t0 + k
            if t >= T: reasons.append("beyond_data"); break
            prev, o = Cf[t - 1, i], O[t, i]
            if not np.isfinite(o) or o <= 0:
                if k == 0: first_noopen += 1
                reasons.append("no_open"); continue
            if not np.isfinite(prev) or prev < 3:
                skips["prev_lt3_or_missing_at_candidate"] = skips.get("prev_lt3_or_missing_at_candidate", 0) + 1
                entry = "drop"; break
            if isST[t, i]:
                skips["st_pit_at_candidate"] = skips.get("st_pit_at_candidate", 0) + 1
                entry = "drop"; break
            gap = o / prev - 1
            one_word = bool(np.isfinite(H[t, i]) and H[t, i] == L[t, i])
            if gap >= 0.095 and one_word:
                if k == 0: first_sealed += 1
                reasons.append("one_word_limup"); continue
            entry = (t, o, prev, gap, one_word); break
        if entry is None:
            skips["no_buyable_open_within_10d"] = skips.get("no_buyable_open_within_10d", 0) + 1; continue
        if entry == "drop": continue
        t, o, prev, gap, one_word = entry
        if t == t0 and gap >= 0.095: grp = "incremental_nononeword_limup_open"
        elif t == t0 and gap <= -0.095: grp = "incremental_limdown_open"
        elif t == t0 and r.bucket != "post": grp = "incremental_pre_intra"
        elif t == t0 and (not np.isfinite(C[t - 1, i]) or C[t - 1, i] < 3): grp = "incremental_stale_prev"
        elif t == t0: grp = "same_as_7_8_buyable"
        else: grp = "incremental_deferred"
        rec = dict(category=cat, code=r.code6, bucket=r.bucket, signal_date=sd,
                   entry_date=days[t], entry_idx=t, defer_days=t - t0,
                   defer_reasons="|".join(reasons), gap=float(gap), group103=grp)
        for h in HOLDS:
            ex = exit_idx(t, i, h)
            rec[f"ret{h}"] = float(C[ex, i] / o - 1) if ex is not None else np.nan
            rec[f"exit{h}_idx"] = ex
        rows.append(rec)
    tr = pd.DataFrame(rows); before = len(tr)
    tr = tr.sort_values(["signal_date"]).drop_duplicates(["code", "entry_date"], keep="first").reset_index(drop=True)
    funnel.update(dedup_same_code_entrydate_dropped=int(before - len(tr)), skips=skips,
                  entered_executable=int(len(tr)),
                  first_open_sealed_oneword_limup=int(first_sealed),
                  first_open_no_open=int(first_noopen),
                  group103={k: int(v) for k, v in tr.group103.value_counts().items()},
                  defer_days={str(k): int(v) for k, v in tr.defer_days.value_counts().sort_index().items()},
                  entry_range=[str(tr.entry_date.min()), str(tr.entry_date.max())])
    return funnel, tr

frames = {}
for cat, tag in (("ctrl_change", "ctrl"), ("earn_up", "earn")):
    funnel, tr = build(cat); frames[tag] = tr
    print(f"FUNNEL {tag}", json.dumps(funnel, ensure_ascii=False))
both = pd.concat([frames["ctrl"], frames["earn"]], ignore_index=True)
print("COMBINED entered", len(both), "same_code_entrydate_overlap", int(both.duplicated(["code", "entry_date"]).sum()))
frames["both"] = both

# eligible random pool per entry day/hold (vectorised exit deferral)
def eligible(t):
    prev, o = C[t - 1], O[t]; gap = o / prev - 1
    oneword = np.isfinite(H[t]) & (H[t] == L[t]) & (gap >= 0.095)
    return np.where(p.main & np.isfinite(prev) & (prev >= 3) & (~isST[t]) &
                    np.isfinite(o) & (o > 0) & (~oneword))[0]

_pool = {}
def pool_rets(en, h):
    if (en, h) in _pool: return _pool[(en, h)]
    idx = eligible(en); ex = np.full(len(idx), en + h); ok = np.zeros(len(idx), bool)
    for _ in range(60):
        live = (~ok) & (ex < T)
        if not live.any(): break
        good = live & np.isfinite(C[np.minimum(ex, T - 1), idx]) & (Rday[np.minimum(ex, T - 1), idx] > -0.095)
        ok |= good; ex = np.where(live & ~good, ex + 1, ex)
    keep = ok & (ex < T)
    out = [(int(ex[j]), float(C[ex[j], idx[j]] / O[en, idx[j]] - 1)) for j in np.where(keep)[0]]
    _pool[(en, h)] = out; return out

def basket(by_day, cost, seed):
    rng = np.random.default_rng(seed); cap, free, eq, taken = 1.0, -1, [1.0], []
    for en in sorted(by_day):
        if en <= free: continue
        ex, r = by_day[en][int(rng.integers(0, len(by_day[en])))]
        cap *= 1 + r - cost; eq.append(cap); free = ex; taken.append((en, r))
    eq = np.array(eq)
    seg = {nm: float(np.prod([1 + r - cost for en, r in taken if m(int(days[en][:4]))])) if taken else np.nan
           for nm, m in (("2021-23", lambda y: y <= 2023), ("2024-26", lambda y: y >= 2024))}
    return cap, float((eq / np.maximum.accumulate(eq) - 1).min()), len(taken), seg

# main-board EW benchmark to 2026-12-11
ew_day = np.full(T, np.nan)
for t in range(1, T):
    ok = p.main & (~isST[t]) & np.isfinite(C[t - 1]) & (C[t - 1] >= 3) & np.isfinite(C[t])
    ew_day[t] = float(np.mean(C[t, ok] / C[t - 1, ok] - 1))
ew = [ew_day[t] for t in range(1, T) if "2021-01-04" <= days[t] <= "2026-12-11"]
print("EW_TERMINAL_GROSS to2026-12-11", round(float(np.prod(1 + np.array(ew))), 4), "days", len(ew))

for tag in ("ctrl", "earn", "both"):
    buy = frames[tag].copy()
    buy["year"] = buy.entry_date.str[:4].astype(int)
    buy["week"] = pd.to_datetime(buy.entry_date).dt.strftime("%G-W%V")
    print(f"TAG {tag} n={len(buy)} weeks={buy.week.nunique()} entry {buy.entry_date.min()}..{buy.entry_date.max()}")
    for h in HOLDS:
        col = f"ret{h}"
        ev = {f"cost{c}": stats(buy[col] - c) for c in COSTS}
        ev["gross"] = stats(buy[col]); ev["weekly_net05"] = weekly_t(buy.assign(x=buy[col] - 0.005), "x")
        print(f"EVENT {tag} HOLD{h}", json.dumps(ev, ensure_ascii=False))
        print(f"SEG {tag} HOLD{h}", json.dumps(
            {"2021-23": stats(buy[buy.year <= 2023][col] - 0.005),
             "2024-26": stats(buy[buy.year >= 2024][col] - 0.005)}, ensure_ascii=False))
        print(f"YEARLY {tag} HOLD{h}", json.dumps(
            {str(y): stats(g[col] - 0.005) for y, g in buy.groupby("year")}, ensure_ascii=False))
        by_day = {}
        for _, r in buy.dropna(subset=[col]).iterrows():
            by_day.setdefault(int(r.entry_idx), []).append((int(r[f"exit{h}_idx"]), float(r[col])))
        ctrl_day = {en: pool_rets(en, h) for en in by_day}
        ctrl_day = {en: v for en, v in ctrl_day.items() if v}
        for c in COSTS:
            runs = [basket(by_day, c, s) for s in range(30)]
            terms = np.array([r[0] for r in runs])
            print(f"BASKET {tag} HOLD{h} cost{c}", json.dumps(dict(
                terminal_median=round(float(np.median(terms)), 4),
                p10=round(float(np.percentile(terms, 10)), 4), p90=round(float(np.percentile(terms, 90)), 4),
                maxdd_median=round(float(np.median([r[1] for r in runs])), 4),
                n_trades_median=int(np.median([r[2] for r in runs])),
                seg_median={k: round(float(np.median([r[3][k] for r in runs])), 4)
                            for k in ("2021-23", "2024-26")}), ensure_ascii=False))
            if c == 0.005:
                ev_med = float(np.median(terms))
                cruns = [basket(ctrl_day, 0.005, 100000 + s) for s in range(NRAND)]
                cterms = np.array([r[0] for r in cruns])
                print(f"RANDOM {tag} HOLD{h} cost0.005 nsims={NRAND}", json.dumps(dict(
                    terminal_median=round(float(np.median(cterms)), 4),
                    p10=round(float(np.percentile(cterms, 10)), 4),
                    p90=round(float(np.percentile(cterms, 90)), 4),
                    maxdd_median=round(float(np.median([r[1] for r in cruns])), 4),
                    n_trades_median=int(np.median([r[2] for r in cruns])),
                    event_terminal_median=round(ev_med, 4),
                    hit_rate_random_ge_event=round(float((cterms >= ev_med).mean()), 4)),
                    ensure_ascii=False))
print("TRIALS 0 new params; 3 tags x 3 holds x 3 costs = 27 frozen cells rerun; "
      f"random {NRAND} sims/cell (hold x tag, cost0.5%); no threshold scan")
print("DONE")

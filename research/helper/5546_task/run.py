#!/usr/bin/env python3
"""5546 weekly equal-weight t vs Newey-West t (62/548/632): autocorrelation audit.
Weekly series = event net returns (@0.5%) grouped by entry ISO week, week
value = within-week mean (same series as prior weekly t anchors
62 +1.8687 / 548 +3.0091 / 632 +1.6451, asserted). Plain t vs Bartlett
Newey-West t at lags 4/8 observed weeks, autocorr lag1-4, Ljung-Box Q(4).
Also weekly excess vs main-board equal-weight proxy (5537 ALL incl-delisted
daily EW gross, anchor 1.3631 asserted; per-event proxy return over the
same holding window), and calendar-complete zero-filled sensitivity.
Builders/anchors reused from 5534/5545. formal_pass=0, audit only.
"""
import bisect, datetime as dt, glob, hashlib, pathlib, warnings
import numpy as np, pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as sw

W = pathlib.Path.home() / "workspace"; WORK = W / "18w-work"; DATA = WORK / "data"
ANN = W / "goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/classified"
CAP = 10000.0; COST = 0.005
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()
assert sha(DATA / "cache_full5_v2.npz") == "d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605"
assert sha(WORK / "bs_aligned_v2.npz") == "9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf"
print("SHA GATE PASSED v2")
d = np.load(DATA / "cache_full5_v2.npz", allow_pickle=False)
O, C, H, L, V = (d[k].astype(float).copy() for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(x) for x in d["syms"]]
T, N = C.shape; assert (T, N) == (1500, 3446)
bs = np.load(WORK / "bs_aligned_v2.npz", allow_pickle=False)
isST = bs["isST"].astype(bool); assert list(bs["days"]) == days and list(bs["syms"]) == syms
day_idx = {x: i for i, x in enumerate(days)}
code_idx = {}
for i, s_ in enumerate(syms): code_idx.setdefault(s_[-6:], i)
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t - 1, m]
R = np.zeros((T, N)); R[1:] = Cf[1:] / Cf[:-1] - 1; R[~np.isfinite(R)] = 0
yrs = np.array([int(x[:4]) for x in days]); jdx = np.arange(N)
s = days.index("2021-01-04"); e = days.index("2026-11-30")
print(f"panel T={T} N={N} {days[0]}..{days[-1]} entry window {days[s]}..{days[e]}")

# ---------- shared deferral / event builder (548, 632) ----------
_sell = np.isfinite(C) & (R > -0.095)
_next = np.full((T, N), T - 1, dtype=np.int32); _nxt = np.full(N, T - 1, dtype=np.int32)
for _t in range(T - 1, -1, -1):
    _nxt = np.where(_sell[_t], _t, _nxt); _next[_t] = _nxt
def defer(ex):
    ex = np.minimum(_next[np.minimum(ex, T - 1), jdx], np.minimum(ex + 60, T - 1))
    return ex, (ex < T) & np.isfinite(C[ex, jdx]) & (R[ex, jdx] > -0.095)
def build_events(sig, hold=5):
    by, sk = {}, dict(no_open=0, st_en=0, sealed=0, lot0=0, exit_void=0, lowprice=0)
    for t in [t for t in range(s, e + 1) if sig[t].any()]:
        en = t; ex_tgt = en + hold - 1
        if ex_tgt >= T: continue
        ex_all, ok = defer(np.full(N, ex_tgt, dtype=np.int32)); lst = []
        for i in np.where(sig[t])[0]:
            o = O[en, i]
            if not np.isfinite(o) or o <= 0: sk["no_open"] += 1; continue
            if isST[en, i]: sk["st_en"] += 1; continue
            if Cf[t - 1, i] < 3: sk["lowprice"] += 1; continue
            if o >= 1.095 * Cf[t - 1, i]: sk["sealed"] += 1; continue
            sh = int(CAP // (o * 100)) * 100
            if sh <= 0: sk["lot0"] += 1; continue
            if not ok[i]: sk["exit_void"] += 1; continue
            lst.append(dict(en=int(en), ex=int(ex_all[i]), i=int(i), date=days[en],
                            f=float(sh * o / CAP), p=float(o), r=float(C[ex_all[i], i] / o - 1), yr=int(yrs[t])))
        if lst: by[t] = lst
    return by, sk
def basket_runs(by, cost=COST):
    runs = []
    for seed in range(30):
        rng = np.random.default_rng(seed); taken, free, cap = [], -1, 1.0
        for t in sorted(by):
            if t <= free: continue
            tr = by[t][int(rng.integers(len(by[t])))]; taken.append(tr); free = tr["ex"]
            cap *= 1 + tr["f"] * (tr["r"] - cost)
        runs.append(dict(terminal=cap, trades=taken))
    return runs
def pos60_of(X):
    p = np.full((T, N), np.nan)
    for j0 in range(0, N, 512):
        w = sw(X[:, j0:j0 + 512], 60, axis=0)
        mn, mx = np.nanmin(w, axis=2), np.nanmax(w, axis=2)
        p[59:, j0:j0 + 512] = np.where(mx > mn, (X[59:, j0:j0 + 512] - mn) / np.where(mx > mn, mx - mn, np.nan), np.nan)
    return p

# ---------- 548 (5531 verbatim logic) ----------
fin = pd.read_csv(DATA / "fin_bs.csv.gz", dtype={"code": str}).dropna(subset=["epsTTM", "pubDate", "statDate"])
fin["statDate"] = pd.to_datetime(fin.statDate); fin["pubDate"] = pd.to_datetime(fin.pubDate)
fin = fin.sort_values(["code", "statDate", "pubDate"]).drop_duplicates(subset=["code", "statDate"], keep="first")
fin["eps_prev"] = fin.groupby("code").epsTTM.shift(1)
m = fin[(fin.statDate.dt.month.isin([3, 6, 9])) & (fin.epsTTM > 0) & (fin.eps_prev < 0)]
m = m.sort_values("pubDate").drop_duplicates(subset=["code", "statDate"], keep="first")
m["code6"] = m.code.str[-6:]; m["pub"] = m.pubDate.dt.strftime("%Y-%m-%d")
allr = m[["code6", "pub"]].rename(columns={"code6": "code", "pub": "signal_date"}).sort_values(["code", "signal_date"])
keep, last = [], {}
for c, sd_ in zip(allr.code, allr.signal_date):
    dd = dt.date.fromisoformat(sd_)
    if c not in last or (dd - last[c]).days > 180: keep.append((c, sd_)); last[c] = dd
inc = np.zeros((T, N), bool)
for code, sd_ in keep:
    bi = bisect.bisect_right(days, sd_)
    if bi < T and code in code_idx: inc[bi, code_idx[code]] = True
sig = inc.copy(); sig[:s] = False; sig[e + 1:] = False
pos60C = pos60_of(C)
lowcold = np.zeros((T, N), bool)
lowcold[61:] = (pos60C[60:-1] <= 0.40) & (Cf[60:-1] / Cf[40:-21] - 1 <= 0)
by548, sk548 = build_events(sig & lowcold, 5)
runs548 = basket_runs(by548)
med548 = float(np.median([r["terminal"] for r in runs548]))
print(f"548 buyable={sum(len(v) for v in by548.values())} days={len(by548)} skips={sk548} median={med548:.4f}")
assert sum(len(v) for v in by548.values()) == 153 and len(by548) == 69 and abs(med548 - 1.9259) < 0.00005

# ---------- 632 centre (5532 verbatim logic, frozen params only) ----------
rows = [pd.read_csv(f, usecols=["code", "signal_date", "category", "stage", "title"], dtype={"code": str})
        for f in sorted(glob.glob(f"{ANN}/ann_classified_20??.csv"))]
allann = pd.concat(rows, ignore_index=True)
allann["code"] = allann.code.astype(str).str.zfill(6)
allann["signal_date"] = allann.signal_date.astype(str).str[:10]
prior = allann[(allann.category == "contract") & (allann.title.str.contains("中标", na=False))
               & (~allann.title.str.contains("终止|取消|候选人|预中标|拟中标", na=False))]
pmap = {}
for c, sd_ in zip(prior.code, prior.signal_date):
    pmap.setdefault(c, []).append(dt.date.fromisoformat(sd_))
for c in pmap: pmap[c].sort()
trig = allann[(allann.category == "increase") & (allann.stage == "plan")
              & (~allann.title.str.contains("终止|取消", na=False))].sort_values(
    ["code", "signal_date"]).drop_duplicates(["code", "signal_date"])
seq = [(row.code, row.signal_date) for row in trig.itertuples()
       if any(31 <= (dt.date.fromisoformat(row.signal_date) - d0).days <= 365
              for d0 in pmap.get(row.code, []))]
keep632, last = [], {}
for c, sd_ in seq:
    dd = dt.date.fromisoformat(sd_)
    if c not in last or (dd - last[c]).days > 180: keep632.append((c, sd_)); last[c] = dd
pos60Cf = pos60_of(Cf)
sig632 = np.zeros((T, N), bool)
for code, sd_ in keep632:
    if sd_ not in day_idx or code not in code_idx: continue
    t, i = day_idx[sd_], code_idx[code]
    if t < 61 or not (np.isfinite(pos60Cf[t - 1, i]) and pos60Cf[t - 1, i] <= 0.40
                      and Cf[t - 1, i] / Cf[t - 21, i] - 1 <= 0): continue
    sig632[t, i] = True
sig632[:s] = False; sig632[e + 1:] = False
by632, sk632 = build_events(sig632, 5)
runs632 = basket_runs(by632)
med632 = float(np.median([r["terminal"] for r in runs632]))
print(f"632 seq={len(seq)} dedup={len(keep632)} buyable={sum(len(v) for v in by632.values())} "
      f"days={len(by632)} skips={sk632} median={med632:.4f}")
assert sum(len(v) for v in by632.values()) == 35 and abs(med632 - 1.5274) < 0.00005

# ---------- 62 (5533 verbatim logic + per-trade exit record) ----------
main = np.array([x[2:5] in ("600", "601", "603", "605", "000", "001", "002", "003") for x in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf * 0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf * 1.001)
nhist = np.cumsum(traded, 0); P = np.cumprod(1 + Rc, axis=0)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:] - cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf * np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20) / 20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:] / Cf[:-20] - 1
with warnings.catch_warnings():
    warnings.simplefilter("ignore"); hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf / hi60 - 1
elig62 = main & traded & (nhist >= 120) & (Cf >= 3) & (~isST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x):
    Pp = np.full_like(x, np.nan)
    for t in range(T):
        ii = np.where(elig62[t])[0]
        if len(ii) < 300: continue
        o = np.argsort(np.argsort(x[t, ii])); Pp[t, ii] = (o + 0.5) / len(ii)
    return Pp
mask = elig62 & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
cand_v = {}
for t in range(s, e):
    if int(mask[t - 1].sum()) > 20: continue
    ii = np.where(mask[t - 1] & traded[t] & elig62[t] & ~luS[t])[0]
    if len(ii): cand_v[t] = ii
cand62 = [(t, int(j)) for t in sorted(cand_v) for j in cand_v[t]]
def run62(seed, cost=COST, excl=lambda d: False):
    rng = np.random.default_rng(seed); K, Hd = 8, 10
    cap = np.full(K, 1.0 / K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    entries = []  # dicts, r filled at exit (or MTM at e if still open)
    eq = np.zeros(e - s + 1); slot_excl = np.zeros(K, bool)
    open_rec = {}
    for t in range(s, e + 1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e):
                rr = P[t, i] / P[ent[j], i] - 1
                if not slot_excl[j]: cap[j] *= (1 + rr - cost)
                hold[j] = -1; slot_excl[j] = False
                open_rec.pop(j)["r"] = float(rr)
        if t < e and t in cand_v:
            free = [j for j in range(K) if hold[j] < 0]; held = set(h for h in hold if h >= 0)
            cl = [i for i in cand_v[t] if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t + Hd; slot_excl[j] = excl(days[t])
                    rec = dict(en=int(t), i=int(i), date=days[t], r=np.nan, yr=int(yrs[t]))
                    entries.append(rec); open_rec[j] = rec
        v = cap.copy()
        for j in range(K):
            if hold[j] >= 0 and not slot_excl[j]: v[j] = cap[j] * P[t, hold[j]] / P[ent[j], hold[j]]
        eq[t - s] = v.sum()
    for j, rec in open_rec.items():  # still open at e: MTM, terminal deducts no cost -> offset so r-cost=MTM
        rec["r"] = float(P[e, rec["i"]] / P[rec["en"], rec["i"]] - 1) + cost
    term = float(cap.sum() + sum(cap[j] * (P[e, hold[j]] / P[ent[j], hold[j]] - 1)
                                 for j in range(K) if hold[j] >= 0 and not slot_excl[j]))
    return term, entries, eq
# NOTE terminal above: cap already includes exited slots; open slots MTM-added.
runs62 = []
for sd_ in range(30):
    term, entries, eq62 = run62(sd_); runs62.append(dict(terminal=term, trades=entries, eq=eq62))
med62 = float(np.median([r["terminal"] for r in runs62]))
pooled62 = sum(len(r["trades"]) for r in runs62)
print(f"62 cand_instances={len(cand62)} pooled_trades={pooled62} median={med62:.4f}")
assert len(cand62) == 6258 and pooled62 == 27432 and abs(med62 - 2.7307) < 0.00005, (len(cand62), pooled62, med62)
# 62 candidate-level events for weekly t / event counts
ev62 = [dict(date=days[t], en=t, ex=min(t + 10, e), r=float(P[min(t + 10, e), j] / P[t, j] - 1)) for t, j in cand62]


# ---------- 5546: weekly plain t vs Newey-West t, autocorrelation ----------
# Equal-weight proxy: 5537 ALL_incl_delisted daily EW gross (main prefix,
# traded, |R|>25% excluded that day), anchor gross 1.3631 over s..e.
base_ew = main[None, :] & traded & ~bad
ew_daily = np.where(base_ew.sum(1) > 0,
                    np.where(base_ew, Rc, 0.0).sum(1) / np.maximum(base_ew.sum(1), 1), 0.0)
ew_gross = float(np.prod(1 + ew_daily[s:e + 1]))
print(f"\nEW proxy ALL gross s..e={ew_gross:.4f} (5537 anchor 1.3631)")
assert abs(ew_gross - 1.3631) < 5e-4
ew_logpref = np.concatenate([[0.0], np.cumsum(np.log1p(ew_daily))])
def ew_window(a, b):  # prod(1+ew_daily[a..b]) - 1, inclusive
    return float(np.exp(ew_logpref[b + 1] - ew_logpref[a]) - 1)

def dd_of(eq):
    eq = np.asarray(eq, float)
    return float(np.min(eq / np.maximum.accumulate(eq) - 1))
def basket_eval(by, cost=COST):
    """548/632 daily-MTM equity, same draws/occupancy as basket_runs (5545)."""
    out = []
    for seed in range(30):
        rng = np.random.default_rng(seed); taken, free, cap = [], -1, 1.0
        eq = np.ones(e - s + 1)
        for t in sorted(by):
            if t <= free: continue
            tr = by[t][int(rng.integers(len(by[t])))]; taken.append(tr); free = tr["ex"]
            if tr["ex"] > tr["en"]:
                eq[tr["en"] - s:tr["ex"] - s] = cap * (1 + tr["f"] * (Cf[tr["en"]:tr["ex"], tr["i"]] / tr["p"] - 1))
            cap *= 1 + tr["f"] * (tr["r"] - cost)
            eq[tr["ex"] - s:] = cap
        out.append(dict(terminal=cap, trades=taken, eq=eq))
    return out
for by, runs in ((by548, runs548), (by632, runs632)):
    chk = basket_eval(by)
    assert all(abs(a["terminal"] - b["terminal"]) < 1e-12 for a, b in zip(chk, runs))
print("ASSERT basket_eval baseline == frozen basket_runs (548/632) OK")

def nw_stats(x, label):
    """Plain t, Bartlett NW t (lag 4/8), autocorr lag1-4, Ljung-Box Q(4)."""
    x = np.asarray(x, float); n = len(x); mu = x.mean(); xc = x - mu
    sd = x.std(ddof=1); se_plain = sd / np.sqrt(n); t_plain = mu / se_plain
    g = [float(np.sum(xc[k:] * xc[:n - k]) / n) if k else float(np.sum(xc * xc) / n)
         for k in range(9)]
    rho = [g[k] / g[0] for k in range(1, 5)]
    out = dict(n=n, mu=mu, sd=sd, t_plain=t_plain, rho=rho)
    print(f"{label} n={n} mean={mu:+.6f} sd={sd:.6f} t_plain={t_plain:+.4f} "
          f"rho1={rho[0]:+.4f} rho2={rho[1]:+.4f} rho3={rho[2]:+.4f} rho4={rho[3]:+.4f}")
    for L in (4, 8):
        lrv = g[0] + 2 * sum((1 - k / (L + 1)) * g[k] for k in range(1, L + 1))
        se_nw = np.sqrt(max(lrv, 0.0) / n); t_nw = mu / se_nw if se_nw > 0 else float("nan")
        out[f"t_nw{L}"] = t_nw; out[f"se_ratio{L}"] = se_nw / se_plain
        print(f"{label} NW{L} lrv={lrv:.8f} se_nw={se_nw:.6f} t_nw={t_nw:+.4f} "
              f"se_ratio_vs_plain={se_nw / se_plain:.4f} eff_n={n * (se_plain / se_nw) ** 2:.1f}")
    q4 = n * (n + 2) * sum(rho[k] ** 2 / (n - k - 1) for k in range(4))
    out["q4"] = q4
    print(f"{label} LjungBox_Q4={q4:.4f} (df=4, 5% crit 9.488)")
    return out

LINES = {
    "62": dict(events=ev62, by=None, win=lambda x: (x["en"] + 1, x["ex"]), t_anchor=1.8687),
    "548": dict(events=[x for t in sorted(by548) for x in by548[t]], by=by548,
                win=lambda x: (x["en"], x["ex"]), t_anchor=3.0091),
    "632": dict(events=[x for t in sorted(by632) for x in by632[t]], by=by632,
                win=lambda x: (x["en"], x["ex"]), t_anchor=1.6451),
}
for name, L_ in LINES.items():
    ev = L_["events"]
    print(f"\n=== {name} events={len(ev)} {min(x['date'] for x in ev)}..{max(x['date'] for x in ev)} ===")
    for nm, cond in (("21-23", lambda y: y <= 2023), ("24-26", lambda y: y >= 2024)):
        sub = [x for x in ev if cond(int(x["date"][:4]))]
        print(f"{name} segment {nm} events={len(sub)} ev_net_mean={np.mean([x['r']-COST for x in sub]):+.4f}")
    for y in range(2021, 2027):
        sub = [x for x in ev if int(x["date"][:4]) == y]
        if sub:
            print(f"{name} year {y} events={len(sub)} ev_net_mean={np.mean([x['r']-COST for x in sub]):+.4f}")
    # basket descriptors for P2 (3 costs, p10/p90, DD median)
    if name == "62":
        runs_by_cost = {c: [run62(sd_, c) for sd_ in range(30)] for c in (0.0025, COST, 0.01)}
        terms = {c: np.array([r[0] for r in v]) for c, v in runs_by_cost.items()}
        dds = np.array([dd_of(r[2]) for r in runs_by_cost[COST]])
        taken_med = float(np.median([len(r[1]) for r in runs_by_cost[COST]]))
    else:
        runs_by_cost = {c: basket_eval(L_["by"], c) for c in (0.0025, COST, 0.01)}
        terms = {c: np.array([r["terminal"] for r in v]) for c, v in runs_by_cost.items()}
        dds = np.array([dd_of(r["eq"]) for r in runs_by_cost[COST]])
        taken_med = float(np.median([len(r["trades"]) for r in runs_by_cost[COST]]))
    print(f"{name} basket taken_med={taken_med:.0f} terminal_med@0.25/0.5/1%="
          f"{np.median(terms[0.0025]):.4f}/{np.median(terms[COST]):.4f}/{np.median(terms[0.01]):.4f} "
          f"p10@0.5%={np.percentile(terms[COST],10):.4f} p90@0.5%={np.percentile(terms[COST],90):.4f} "
          f"dd_med={np.median(dds):.4f} dd_min={dds.min():.4f} dd_max={dds.max():.4f}")
    # weekly series: entry ISO week, within-week mean of event net / excess
    wk_net, wk_exc, wk_cnt = {}, {}, {}
    for x in ev:
        d0 = dt.date.fromisoformat(x["date"]); iso = d0.isocalendar()
        key = (iso[0], iso[1]); monday = d0 - dt.timedelta(days=d0.weekday())
        a, b = L_["win"](x)
        wk_net.setdefault(key, []).append(x["r"] - COST)
        wk_exc.setdefault(key, []).append((x["r"] - COST) - ew_window(a, b))
        wk_cnt[key] = monday
    keys = sorted(wk_net)
    net = np.array([np.mean(wk_net[k]) for k in keys])
    exc = np.array([np.mean(wk_exc[k]) for k in keys])
    cnts = np.array([len(wk_net[k]) for k in keys])
    mondays = [wk_cnt[k] for k in keys]
    gaps = np.array([(mondays[i + 1] - mondays[i]).days / 7 for i in range(len(mondays) - 1)])
    print(f"{name} weekly observed_weeks={len(keys)} events_per_week med={np.median(cnts):.0f} "
          f"max={cnts.max()} single_event_weeks={int((cnts == 1).sum())} "
          f"gap_weeks med={np.median(gaps):.0f} mean={gaps.mean():.2f} max={gaps.max():.0f} "
          f"adjacent_share={(gaps == 1).mean():.4f}")
    st_net = nw_stats(net, f"{name} NET")
    assert abs(st_net["t_plain"] - L_["t_anchor"]) < 5e-4, (name, st_net["t_plain"])
    print(f"{name} ASSERT weekly t_plain anchor {L_['t_anchor']:+.4f} OK")
    nw_stats(exc, f"{name} EXCESS_vs_EW")
    for c in (0.0025, 0.01):  # cost shifts week mean by const, sd unchanged
        shifted = net + (COST - c)
        print(f"{name} NET cost={c:.4f} week_mean={shifted.mean():+.6f} "
              f"t_plain={shifted.mean()/(shifted.std(ddof=1)/np.sqrt(len(shifted))):+.4f}")
    # calendar-complete sensitivity: zero-fill weeks with no events
    full = []
    cur = mondays[0]
    lookup = {mondays[i]: net[i] for i in range(len(keys))}
    while cur <= mondays[-1]:
        full.append(lookup.get(cur, 0.0)); cur += dt.timedelta(days=7)
    nw_stats(np.array(full), f"{name} NET_calendar0fill")
print("\nNOTE weekly value=within-week mean of event net returns (not portfolio return); "
      "observed-week lag != calendar lag when gaps>1 (see gap stats); "
      "excess proxy is gross EW over holding window vs net event return.")
print("formal_pass=0")
print("DONE 5546")

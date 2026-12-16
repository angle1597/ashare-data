#!/usr/bin/env python3
"""5534 rolling-window audit: 62/548/632, 12m train + 3m test, step 3m.

IMPORTANT: all three lines are FROZEN rules with NO parameter-fitting step.
The 12m "train" window fits nothing; it is only a window-slicing label.
This is NOT true train/test OOS (cf. 5402 W4 fixed-parameter rolling windows).
Per test window (entry-date slicing of the full-period frozen basket,
30 seeds, no per-window re-simulation / reset; occupancy carry-over from
before the window therefore remains):
  test events, taken trades (seed median), net @0.5% = median-seed
  sub-product of taken-trade factors in window - 1, weekly t of event
  net returns (ISO-week means vs 0; weeks<4 or events<4 -> not verified).
Factors: 548/632 1+f*(r-0.005), f=100-share-lot fraction of 10k;
62 is 8-slot: factor=(1+r-0.005)^(1/8) geometric slot-share decomposition
(diagnostic: full-period sub-product vs terminal printed, not asserted equal).
62 events = buyable candidate instances after burst-day exclusion
(r = close[t+10]/close[t]-1-0.005, no exit deferral, candidate level);
548/632 events = buyable events (r-0.005).
Builders reused verbatim: 62 from 5533 (orig 5405), 548 from 5531
(orig 5422/5404), 632 centre from 5532 (frozen 632). Anchors asserted:
62 median 2.7307 / cand 6258, 548 n=153 median 1.9259, 632 n=35 median 1.5274.
formal_pass=0, audit only, frozen rules unchanged.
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
                            f=float(sh * o / CAP), r=float(C[ex_all[i], i] / o - 1), yr=int(yrs[t])))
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
def run62(seed, cost=COST):
    rng = np.random.default_rng(seed); K, Hd = 8, 10
    cap = np.full(K, 1.0 / K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    entries = []  # dicts, r filled at exit (or MTM at e if still open)
    open_rec = {}
    for t in range(s, e + 1):
        for j in range(K):
            i = hold[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e):
                rr = P[t, i] / P[ent[j], i] - 1
                cap[j] *= (1 + rr - cost); hold[j] = -1
                open_rec.pop(j)["r"] = float(rr)
        if t < e and t in cand_v:
            free = [j for j in range(K) if hold[j] < 0]; held = set(h for h in hold if h >= 0)
            cl = [i for i in cand_v[t] if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick):
                    hold[j] = int(i); ent[j] = t; exd[j] = t + Hd
                    rec = dict(en=int(t), i=int(i), date=days[t], r=np.nan, yr=int(yrs[t]))
                    entries.append(rec); open_rec[j] = rec
    for j, rec in open_rec.items():  # still open at e: MTM, terminal deducts no cost -> offset so r-cost=MTM
        rec["r"] = float(P[e, rec["i"]] / P[rec["en"], rec["i"]] - 1) + cost
    return float(cap.sum() + sum(cap[j] * (P[e, hold[j]] / P[ent[j], hold[j]] - 1)
                                 for j in range(K) if hold[j] >= 0)), entries
# NOTE terminal above: cap already includes exited slots; open slots MTM-added.
runs62 = []
for sd_ in range(30):
    term, entries = run62(sd_); runs62.append(dict(terminal=term, trades=entries))
med62 = float(np.median([r["terminal"] for r in runs62]))
pooled62 = sum(len(r["trades"]) for r in runs62)
print(f"62 cand_instances={len(cand62)} pooled_trades={pooled62} median={med62:.4f}")
assert len(cand62) == 6258 and pooled62 == 27432 and abs(med62 - 2.7307) < 0.00005, (len(cand62), pooled62, med62)
# 62 candidate-level events for weekly t / event counts
ev62 = [dict(date=days[t], en=t, r=float(P[min(t + 10, e), j] / P[t, j] - 1)) for t, j in cand62]

# ---------- unified line objects ----------
def ev_list(by): return [x for t in sorted(by) for x in by[t]]
LINES = {
    "62": dict(events=ev62, runs=runs62,
               factor=lambda tr, cost=COST: (1 + tr["r"] - cost) ** (1 / 8),
               ev_net=lambda x: x["r"] - COST),
    "548": dict(events=ev_list(by548), runs=runs548,
                factor=lambda tr, cost=COST: 1 + tr["f"] * (tr["r"] - cost),
                ev_net=lambda x: x["r"] - COST),
    "632": dict(events=ev_list(by632), runs=runs632,
                factor=lambda tr, cost=COST: 1 + tr["f"] * (tr["r"] - cost),
                ev_net=lambda x: x["r"] - COST),
}
for name, L_ in LINES.items():
    terms = np.array([r["terminal"] for r in L_["runs"]])
    sub = np.array([float(np.prod([L_["factor"](tr) for tr in r["trades"]])) for r in L_["runs"]])
    print(f"LINE {name} events={len(L_['events'])} event_dates={min(x['date'] for x in L_['events'])}.."
          f"{max(x['date'] for x in L_['events'])} trades_med={np.median([len(r['trades']) for r in L_['runs']]):.0f} "
          f"terminal_med={np.median(terms):.4f} p10={np.percentile(terms,10):.4f} p90={np.percentile(terms,90):.4f} "
          f"full_subprod_med={np.median(sub):.4f}")
    for cost in (0.0025, 0.005, 0.01):
        if name == "62":
            tt = [run62(sd_, cost)[0] for sd_ in range(30)]
        else:
            by = by548 if name == "548" else by632
            tt = [r["terminal"] for r in basket_runs(by, cost)]
        print(f"LINE {name} cost={cost:.4f} terminal_med={np.median(tt):.4f}")
    for nm, cond in (("21-23", lambda y: y <= 2023), ("24-26", lambda y: y >= 2024)):
        vals = [float(np.prod([L_["factor"](tr) for tr in r["trades"] if cond(int(tr["date"][:4]))]))
                for r in L_["runs"]]
        print(f"LINE {name} segment {nm} subprod_med={np.median(vals):.4f}")
    wk = {}
    for x in L_["events"]:
        iso = dt.date.fromisoformat(x["date"]).isocalendar()
        wk.setdefault((iso[0], iso[1]), []).append(L_["ev_net"](x))
    wm = np.array([np.mean(v) for v in wk.values()])
    print(f"LINE {name} weekly_full weeks={len(wm)} week_mean={wm.mean():+.6f} "
          f"t={wm.mean()/(wm.std(ddof=1)/np.sqrt(len(wm))):+.4f}")

# ---------- windows: 12m train (label only) + 3m test, step 3m ----------
def add_months(y, m, k):
    m2 = m - 1 + k; return y + m2 // 12, m2 % 12 + 1
windows = []
k = 0
while True:
    ty, tm = add_months(2021, 1, 3 * k)          # train start
    sy, sm = add_months(ty, tm, 12)              # test start
    ey, em = add_months(sy, sm, 3)               # test end (exclusive)
    test_start = f"{sy:04d}-{sm:02d}-01"; test_end = f"{ey:04d}-{em:02d}-01"
    if test_start > "2026-11-30": break
    windows.append((f"{ty:04d}-{tm:02d}", test_start, test_end))
    k += 1
print(f"\nWINDOWS n={len(windows)} first_train={windows[0][0]} first_test={windows[0][1]}..{windows[0][2]} "
      f"last_test={windows[-1][1]}..{windows[-1][2]} (entry data to 2026-11-30, last test truncated)")

for name, L_ in LINES.items():
    print(f"\n=== {name} 12m(label)+3m test windows, step3m ===")
    print("train_start test_window | test_events trades_med net@0.5% weeks weekly_t")
    nets, n_pos, n_traded, n_empty, t_pos2 = [], 0, 0, 0, 0
    for tr_start, ts, te in windows:
        ev = [x for x in L_["events"] if ts <= x["date"] < te]
        per_seed_n, per_seed_sub = [], []
        for r in L_["runs"]:
            trs = [tr for tr in r["trades"] if ts <= tr["date"] < te]
            per_seed_n.append(len(trs))
            per_seed_sub.append(float(np.prod([L_["factor"](tr) for tr in trs])) if trs else 1.0)
        trades_med = float(np.median(per_seed_n)); net = float(np.median(per_seed_sub)) - 1
        wk = {}
        for x in ev:
            iso = dt.date.fromisoformat(x["date"]).isocalendar()
            wk.setdefault((iso[0], iso[1]), []).append(L_["ev_net"](x))
        wm = np.array([np.mean(v) for v in wk.values()]) if wk else np.array([])
        if len(wm) >= 4 and len(ev) >= 4 and wm.std(ddof=1) > 0:
            tstat = float(wm.mean() / (wm.std(ddof=1) / np.sqrt(len(wm)))); t_str = f"{tstat:+.4f}"
            if tstat > 2: t_pos2 += 1
        else:
            t_str = "未核实"
        nets.append(net)
        if trades_med > 0:
            n_traded += 1
            if net > 0: n_pos += 1
        if len(ev) == 0: n_empty += 1
        print(f"{tr_start} {ts}..{te} | {len(ev)} {trades_med:.0f} {net:+.4f} {len(wm)} {t_str}")
    nets = np.array(nets)
    print(f"SUMMARY {name} windows={len(windows)} empty_event_windows={n_empty} traded_windows={n_traded} "
          f"net>0 {n_pos}/{n_traded} traded ({n_pos/n_traded:.4f}) {n_pos}/{len(windows)} all ({n_pos/len(windows):.4f}) "
          f"net_median={np.median(nets):+.4f} net_min={nets.min():+.4f} net_max={nets.max():+.4f} weekly_t>2_windows={t_pos2}")
print("\nNOTE train window fits no parameters (frozen rules); slicing only, not true OOS. "
      "Sub-product from full-period basket subset, no per-window reset.")
print("formal_pass=0")
print("DONE 5534")

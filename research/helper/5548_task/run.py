#!/usr/bin/env python3
"""5548 five worst single events per pool, descriptive only: 62/548/632.

Topic did not specify pooled vs per-pool: this run does per-pool top-5
(NOT pooled ranking), event layer (62 candidate instances 6258; 548
buyable 153; 632 buyable 35), ranked by single-name net @0.5% (r-0.005).
Builders/anchors reused verbatim from 5545 (62 med 2.7307; 548 med
1.9259; 632 med 1.5274). 62 exit replicates frozen run62 deferral
(first t>=en+10 traded & not limit-down-sealed, else window end).
No filter/threshold is derived. formal_pass=0."""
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
ev62 = [dict(date=days[t], en=t, r=float(P[min(t + 10, e), j] / P[t, j] - 1)) for t, j in cand62]



# ---------- 5548: five worst single events per pool (descriptive, no filter) ----------
# Scope decision (topic unspecified): NOT pooled ranking; each pool's own
# top-5 worst buyable/candidate events by single-name net return @0.5%
# (r - 0.005; ranking identical to gross r). Event layer, not basket trades:
# a listed event may never have been drawn by any seed basket.
# 62 exit replicates frozen run62: first t>=en+10, t<=e, traded & not
# limit-down-sealed; if none, ex=e (truncated). Entry price = close[en]
# (62 return is close-to-close via P). 548/632 entry = open p, exit close,
# deferral already in frozen build_events. Benchmark = main-board equal
# weight close-to-close over [en, ex], stocks finite at both ends.
sig548 = {}
for code, sd_ in keep:
    bi = bisect.bisect_right(days, sd_)
    if bi < T and code in code_idx: sig548[(bi, code_idx[code])] = sd_

def ew_bench(en, ex):
    m_ = main & np.isfinite(C[en]) & np.isfinite(C[ex]) & (C[en] > 0)
    return float(np.mean(C[ex][m_] / C[en][m_] - 1)), int(m_.sum())

def describe(name, evs):
    evs = sorted(evs, key=lambda x: x["net"])
    nets = np.array([x["net"] for x in evs])
    neg = nets[nets < 0]
    print(f"\n=== {name} events={len(evs)} entry {min(x['date'] for x in evs)}..{max(x['date'] for x in evs)} "
          f"neg={len(neg)} ({len(neg)/len(evs):.2%}) net_mean={nets.mean():+.4f} net_median={np.median(nets):+.4f} "
          f"worst5_sum={nets[:5].sum():+.4f} worst5_share_of_all_neg={nets[:5].sum()/neg.sum():.2%} "
          f"5th_worst={nets[4]:+.4f} 6th_worst={nets[5]:+.4f} ===")
    for k, x in enumerate(evs[:5], 1):
        ew, n_ew = ew_bench(x["en"], x["ex"])
        print(f"{name} #{k} code={syms[x['i']]} signal={x['signal']} entry={x['date']} exit={days[x['ex']]} "
              f"target_exit={days[min(x['tgt'], T-1)]} defer_td={x['ex']-x['tgt']} hold_td={x['ex']-x['en']} "
              f"entry_px={x['p']:.4f} exit_px={C[x['ex'], x['i']]:.4f} gross={x['r']:+.4f} net@0.5%={x['net']:+.4f} "
              f"basket_contrib={x['contrib']:+.4f} min_close_during={x['minr']:+.4f} "
              f"ew_main_close2close={ew:+.4f} (n={n_ew}) excess_vs_ew={x['r']-ew:+.4f} trunc={x['trunc']}")

# 62 candidate events with frozen executable exit
ev62x = []
for t, j in cand62:
    tgt = t + 10; ex = e; trunc = tgt > e
    for tt in range(min(tgt, e), e + 1):
        if traded[tt, j] and not dnS[tt, j]:
            ex = tt; trunc = False; break
    r = float(P[ex, j] / P[t, j] - 1)
    ev62x.append(dict(en=t, ex=int(ex), tgt=int(tgt), i=int(j), date=days[t], signal=days[t-1],
                      p=float(C[t, j]), r=r, net=r - COST, contrib=(r - COST) / 8,
                      minr=float(np.nanmin(Cf[t:ex+1, j]) / C[t, j] - 1), trunc=bool(trunc)))
assert len(ev62x) == 6258
describe("62", ev62x)

for name, by, sigfun in (("548", by548, lambda tr: sig548.get((tr["en"], tr["i"]), "NA")),
                         ("632", by632, lambda tr: tr["date"])):
    evs = []
    for t in sorted(by):
        for tr in by[t]:
            evs.append(dict(en=tr["en"], ex=tr["ex"], tgt=tr["en"] + 4, i=tr["i"], date=tr["date"],
                            signal=sigfun(tr), p=tr["p"], r=tr["r"], net=tr["r"] - COST,
                            contrib=tr["f"] * (tr["r"] - COST),
                            minr=float(np.nanmin(Cf[tr["en"]:tr["ex"]+1, tr["i"]]) / tr["p"] - 1),
                            trunc=False))
    describe(name, evs)

print("\nNOTE descriptive only: no filter/threshold derived from these 15 events; "
      "event layer (62 candidates / 548,632 buyable), not seed-basket taken trades; "
      "62 basket_contrib=(r-cost)/8 slot share, 548/632 contrib=f*(r-cost) lot-fraction share.")
print("formal_pass=0")
print("DONE 5548")

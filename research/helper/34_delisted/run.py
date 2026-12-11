#!/usr/bin/env python3
"""34 delisted-stock special: cold pool (62 D+gate lag1) later-delisted share,
last-60d path, and result change after completing the pre-delisting crash segment.
Engine/features identical to 10_cold_v2 + 62_cold_final + 62_deep (real per-day
isST, slot engine K8 H10 lag1, seeds 0..29, flat round-trip cost per slot:
cap *= 1 + r - cost). Entry: signal t-1 close (mask), buy t close if eligible
at t and not sealed limit-up (62 convention; T+1-executable, no same-day exit:
exit earliest ent+10, deferred while limit-down / not traded).
Data: ~/workspace/18w-work/data/cache_full5_v2.npz (1500x3446, 2020-09-28..2026-12-08)
      + bs_aligned_v2.npz (real isST, amt CNY) + full5_last_traded_v2.npy + meta.csv.
Delisted := meta status=0 with outDate<=2026-11-30 and traded in panel;
delisted-in-window := outDate in 2021-01-04..2026-11-30.
Window 2021-01-04..2026-11-30. Base must reproduce 62: 0.5% med 2.535 p10 2.185 mdd -0.216.
Scenarios (no threshold search): rec50/rec0 = positions held through last traded
day get exit proceeds x0.5/x0 (post-delisting recovery haircut); exit_at_last =
sell at last-traded-day close (frees slot, optimistic); excl_future_delisted =
lookahead diagnostic only; unzero_bad = |R|>25% days not zeroed in holding P.
"""
import json, os, datetime as dt, itertools
import numpy as np, pandas as pd
from scipy import stats

W = os.path.expanduser("~/workspace/18w-work")
OUT = os.path.dirname(os.path.abspath(__file__))
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); AMT_BS = bs["amt"].astype(float)
lt = np.load(f"{W}/full5_last_traded_v2.npy")
meta = pd.read_csv(f"{W}/data/meta.csv", dtype=str)
meta["sym"] = meta.code.str.replace(".", "", regex=False)
mrow = {r["sym"]: r for _, r in meta.iterrows()}
name_of = {s: (mrow[s]["name"] if s in mrow and isinstance(mrow[s]["name"], str) else s) for s in syms}
status = np.array([mrow[s]["status"] if s in mrow else None for s in syms], dtype=object)
outd = np.array([mrow[s]["outDate"] if s in mrow and isinstance(mrow[s]["outDate"], str) else None for s in syms], dtype=object)
print(f"DATA v2: T={T} N={N} days {days[0]}..{days[-1]}")

main = np.array([s[-6:][:3] in ("600", "601", "603", "605", "000", "001", "002", "003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t - 1])
R = np.zeros_like(C); R[1:] = Cf[1:] / Cf[:-1] - 1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25
Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf * 0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf * 1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:] - cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf * np.nan_to_num(V), 0.0)
amt20 = rsum(AMT, 20) / 20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:] / Cf[:-20] - 1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan)
with np.errstate(all="ignore"):
    hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf / hi60 - 1
nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, el):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t])[0]
        if len(idx) < 300:
            continue
        o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o + 0.5) / len(idx)
    return P_
r20p = pct(r20, elig); amtp = pct(amt20, elig); offp = pct(off60, elig)
def cand_mask(a=0.4, b=0.2, c=0.2):
    return elig & (r20p > 1 - a) & (amtp <= b) & (offp <= c)
mask = cand_mask()
P = np.cumprod(1 + Rc, axis=0)
P_raw = np.cumprod(1 + np.where(np.isfinite(R), R, 0), axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1 + mret)
def gate_above(w=20):
    return lvl > pd.Series(lvl).rolling(w).mean().values
s = days.index(next(x for x in days if x >= "2021-01-04"))
e = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW {days[s]}..{days[e]} ({e - s + 1} trading days, yrs={(e - s) / 243:.2f})")

# ---------- delisted definitions + funnel ----------
delist_all = np.array([(status[i] == "0") and outd[i] is not None and outd[i] <= "2026-11-30" and lt[i] >= 0 for i in range(N)])
delist_win = np.array([delist_all[i] and "2021-01-04" <= outd[i] <= "2026-11-30" for i in range(N)])
ever_traded = lt >= 0
elig_ever = elig[s:e].any(0); cand_ever = mask[s:e].any(0)
cand_days = int(mask[s:e].sum()); elig_days = int(elig[s:e].sum())
cand_days_del = int(mask[s:e][:, delist_win].sum())
FUN = dict(universe=N, main_board=int(main.sum()), ever_traded=int(ever_traded.sum()),
           never_traded=int((~ever_traded).sum()), meta_status0=int(sum(1 for x in status if x == "0")),
           delist_all_traded=int(delist_all.sum()), delist_in_window=int(delist_win.sum()),
           elig_ever=int(elig_ever.sum()), elig_ever_delist_win=int((elig_ever & delist_win).sum()),
           cand_ever=int(cand_ever.sum()), cand_ever_delist_win=int((cand_ever & delist_win).sum()),
           cand_ever_share_delist=round(float((cand_ever & delist_win).sum() / cand_ever.sum()), 4),
           elig_ever_share_delist=round(float((elig_ever & delist_win).sum() / elig_ever.sum()), 4),
           universe_share_delist_win=round(float(delist_win.sum() / ever_traded.sum()), 4),
           cand_days=cand_days, cand_days_delist_win=cand_days_del,
           cand_days_share_delist=round(cand_days_del / cand_days, 4), elig_days=elig_days)
print(f"FUNNEL: {FUN}", flush=True)
by_year = pd.Series([outd[i][:4] for i in range(N) if delist_win[i]]).value_counts().sort_index().to_dict()
print(f"DELIST by outDate year (in-window): {by_year}", flush=True)
gap = [(dt.date.fromisoformat(outd[i]) - dt.date.fromisoformat(days[lt[i]])).days for i in range(N) if delist_win[i]]
print(f"DELIST outDate minus last_traded days: med {float(np.median(gap))} p10 {float(np.percentile(gap,10))} p90 {float(np.percentile(gap,90))} max {max(gap)}", flush=True)

# ---------- slot engine (62 engine + delist scenarios) ----------
def run(mask_=None, K=8, Hd=10, lag=1, gate=True, gate_w=20, costs=(0.0025, 0.005, 0.01),
        start="2021-01-04", end="2026-11-30", nsim=30, curve=False, collect=0,
        delist_rec=None, exit_at_last=False, Pmat=None):
    mask_ = mask if mask_ is None else mask_
    Pm = P if Pmat is None else Pmat
    s0 = days.index(next(x for x in days if x >= start))
    e0 = max(i for i, x in enumerate(days) if x <= end)
    okday = gate_above(gate_w) if gate else np.ones(T, bool)
    cands = [None] * T
    for t in range(s0, e0):
        if not okday[t]:
            continue
        mm = mask_[t - lag] & traded[t] & ~luS[t]
        if lag:
            mm = mm & elig[t]
        idx = np.where(mm)[0]
        if len(idx):
            cands[t] = idx
    nc = len(costs)
    fin = np.zeros((nsim, nc)); mdd = np.zeros((nsim, nc)); ntr = np.zeros(nsim)
    curves = []; trades = []
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K, nc), 1.0 / K); hold = [-1] * K; ent = [0] * K; exd = [0] * K
        eq = np.zeros((e0 - s0 + 1, nc)); tl = []
        for t in range(s0, e0 + 1):
            for j in range(K):
                i = hold[j]
                if i < 0:
                    continue
                last_exit = exit_at_last and lt[i] == t and t > ent[j]
                if last_exit or (t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e0)):
                    r = Pm[t, i] / Pm[ent[j], i] - 1
                    r_raw = r
                    if delist_rec is not None and lt[i] >= ent[j] and lt[i] < t:
                        r = (1 + r) * delist_rec - 1
                    cap[j] *= (1 + (r - np.array(costs)))
                    tl.append(dict(seed=k, ent=ent[j], ex=t, i=int(i), r=float(r_raw), r_adj=float(r)))
                    hold[j] = -1
            if t < e0 and cands[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick):
                        i = int(i); hold[j] = i; ent[j] = t; exd[j] = t + Hd
            v = cap.copy()
            for j in range(K):
                i = hold[j]
                if i >= 0:
                    v[j] = cap[j] * (1 + (Pm[t, i] / Pm[ent[j], i] - 1))
            eq[t - s0] = v.sum(0)
        fin[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[k] = (eq / pk - 1).min(0); ntr[k] = len(tl)
        if curve:
            curves.append(eq)
        if collect == 2 or (collect == 1 and k == 0):
            trades.extend(tl)
    out = dict(fin=fin, mdd=mdd, ntr=ntr, yrs=(e0 - s0) / 243, s=s0, e=e0, trades=trades)
    if curve:
        out["curves"] = np.array(curves)
    return out

def summ(o, ci=1):
    f = o["fin"][:, ci]; md = o["mdd"][:, ci]; med = np.median(f)
    return dict(med=round(float(med), 3), p10=round(float(np.percentile(f, 10)), 3),
                p90=round(float(np.percentile(f, 90)), 3), cagr=round(float(med ** (1 / o["yrs"]) - 1), 3),
                mdd_med=round(float(np.median(md)), 3), ntr=int(np.median(o["ntr"])))
def yearly(o, ci=1):
    cur = o["curves"][:, :, ci]; dd = np.array(days[o["s"]:o["e"] + 1]); yr = {}
    for y in range(2021, 2027):
        idx = np.where([x[:4] == str(y) for x in dd])[0]
        if len(idx) == 0:
            continue
        i0 = max(idx[0] - 1, 0); i1 = idx[-1]
        rr = cur[:, i1] / cur[:, i0] - 1 if y > 2021 else cur[:, i1] - 1
        yr[y] = (round(float(np.median(rr)), 3), round(float(np.percentile(rr, 10)), 3))
    return yr
def bench_stats(start="2021-01-04", end="2026-11-30"):
    s0 = days.index(next(x for x in days if x >= start))
    e0 = max(i for i, x in enumerate(days) if x <= end)
    lv = np.cumprod(1 + mret[s0 + 1:e0 + 1]); pk = np.maximum.accumulate(lv)
    dd = np.array(days[s0:e0 + 1]); by = {}; prev = 1.0
    for y in range(2021, 2027):
        idx = np.where([x[:4] == str(y) for x in dd[1:]])[0]
        if len(idx) == 0:
            continue
        v = lv[idx[-1]]; by[y] = round(float(v / prev - 1), 3); prev = v
    return dict(fin=round(float(lv[-1]), 3), mdd=round(float((lv / pk - 1).min()), 3), by_year=by)
def weekly_ttest(o, ci=1, other=None):
    cur = np.median(o["curves"][:, :, ci], axis=0)
    dd = np.array(days[o["s"]:o["e"] + 1])
    def wk_of(lr, dates):
        wk = {}
        for i, dstr in enumerate(dates):
            key = dt.date.fromisoformat(dstr).isocalendar()[:2]
            wk[key] = wk.get(key, 0.0) + lr[i]
        return wk
    wa = wk_of(np.diff(np.log(cur)), dd[1:]); keys = sorted(wa); a = np.array([wa[k] for k in keys])
    if other is None:
        wb = wk_of(mret[o["s"] + 1:o["e"] + 1], dd[1:]); b = np.array([wb[k] for k in keys])
    else:
        ocur = np.median(other["curves"][:, :, ci], axis=0)
        wb = wk_of(np.diff(np.log(ocur)), dd[1:]); b = np.array([wb[k] for k in keys])
    t, p = stats.ttest_rel(a, b)
    return dict(n_weeks=len(keys), mean_wk_excess=round(float(np.mean(a - b)), 4),
                t=round(float(t), 2), p=round(float(p), 4))

RES = {"funnel": FUN, "delist_by_year": {str(k): int(v) for k, v in by_year.items()}}
# ---------- 1. base reproduction + controls ----------
base = run(curve=True, collect=2)
B = {f"cost{c}": summ(base, ci) for ci, c in enumerate((0.0025, 0.005, 0.01))}
B["yearly_0.5%"] = {str(k): v for k, v in yearly(base, 1).items()}
for seg, kw in (("2021-23", dict(end="2023-12-29")), ("2024-26", dict(start="2024-01-02"))):
    B[seg] = summ(run(**kw), 1)
B["weekly_t_vs_bench"] = weekly_ttest(base, 1)
print(f"BASE D+gate lag1: {B}", flush=True)
BENCH = bench_stats(); print(f"BENCH main-board EQW: {BENCH}", flush=True)
for seg, kw in (("2021-23", dict(end="2023-12-29")), ("2024-26", dict(start="2024-01-02"))):
    print(f"BENCH {seg}: {bench_stats(**kw)}", flush=True)
rc = run(mask_=elig, curve=True)
RC = {f"cost{c}": summ(rc, ci) for ci, c in enumerate((0.0025, 0.005, 0.01))}
print(f"RANDOM-CONTROL gated elig lag1: {RC}", flush=True)
print(f"WEEKLY-T base vs random: {weekly_ttest(base, 1, other=rc)}", flush=True)
print(f"WEEKLY-T random vs bench: {weekly_ttest(rc, 1)}", flush=True)
RES["base"] = B; RES["bench"] = BENCH; RES["random_control"] = RC
RES["weekly_t_vs_random"] = weekly_ttest(base, 1, other=rc)

# ---------- 2. trades: later-delisted share ----------
tr = pd.DataFrame(base["trades"])
tr["sym"] = [syms[i] for i in tr.i]; tr["name"] = [name_of[syms[i]] for i in tr.i]
tr["entry"] = [days[t] for t in tr.ent]; tr["exit"] = [days[t] for t in tr.ex]
tr["r_net05"] = tr.r - 0.005
tr["delist_win"] = [bool(delist_win[i]) for i in tr.i]
tr["lt_date"] = [days[lt[i]] if lt[i] >= 0 else None for i in tr.i]
tr["out_date"] = [outd[i] for i in tr.i]
tr["days_ent_to_lt"] = [int(lt[i] - ent) if lt[i] >= 0 else None for i, ent in zip(tr.i, tr.ent)]
tr["held_through_lt"] = [(lt[i] >= ent) and (lt[i] < ex) for i, ent, ex in zip(tr.i, tr.ent, tr.ex)]
tr["deferred"] = tr.ex > tr.ent + 10
tr["entry_px"] = [float(Cf[ent, i]) for i, ent in zip(tr.i, tr.ent)]
per_seed = tr.groupby("seed").agg(n=("r", "size"), n_del=("delist_win", "sum"),
                                  n_held=("held_through_lt", "sum"), n_def=("deferred", "sum"))
TS = dict(n_pooled=int(len(tr)), n_delist_win=int(tr.delist_win.sum()),
          share_delist_win=round(float(tr.delist_win.mean()), 4),
          distinct_syms=int(tr.sym.nunique()), distinct_delist_syms=int(tr.loc[tr.delist_win, "sym"].nunique()),
          per_seed_n_med=float(per_seed.n.median()), per_seed_n_del_med=float(per_seed.n_del.median()),
          per_seed_share_del_med=round(float((per_seed.n_del / per_seed.n).median()), 4),
          held_through_lt_pooled=int(tr.held_through_lt.sum()),
          deferred_pooled=int(tr.deferred.sum()),
          deferred_delist_pooled=int((tr.deferred & tr.delist_win).sum()))
print(f"TRADES delisted share: {TS}", flush=True)
for lo, hi, lab in ((-10**9, 10, "<=10d"), (11, 30, "11-30d"), (31, 60, "31-60d"),
                    (61, 250, "61-250d"), (251, 10**9, ">250d")):
    sub = tr[tr.delist_win & (tr.days_ent_to_lt >= lo) & (tr.days_ent_to_lt <= hi)]
    print(f"TRADES ent-to-last-traded {lab}: n={len(sub)} share_of_delist_trades={len(sub)/max(TS['n_delist_win'],1):.4f} "
          f"mean_net05={sub.r_net05.mean() if len(sub) else float('nan'):.4f} median_net05={sub.r_net05.median() if len(sub) else float('nan'):.4f}", flush=True)
for lab, sub in (("delist_win", tr[tr.delist_win]), ("not_delist", tr[~tr.delist_win]),
                 ("held_through_lt", tr[tr.held_through_lt])):
    if len(sub):
        print(f"TRADE-RET {lab}: n={len(sub)} mean_net05={sub.r_net05.mean():.4f} median_net05={sub.r_net05.median():.4f} "
              f"win={(sub.r_net05>0).mean():.3f} entry_px_med={sub.entry_px.median():.2f}", flush=True)
RES["trades_delisted"] = TS
tr_out = tr.drop(columns=["i", "ent", "ex"]).sort_values(["seed", "entry"])
tr_out.to_csv(f"{OUT}/trades.csv", index=False)
print(f"TRADES file rows={len(tr_out)} delist_rows={int(tr_out.delist_win.sum())}", flush=True)

# ---------- 3. last-60d path ----------
rows = []
for i in range(N):
    if not delist_win[i] or lt[i] - 60 < 0:
        continue
    L_ = int(lt[i])
    rec = dict(sym=syms[i], name=name_of[syms[i]], out_date=outd[i], last_traded=days[L_],
               last_px=float(Cf[L_, i]), cand_ever=bool(cand_ever[i]), elig_ever=bool(elig_ever[i]),
               traded_in_last60=int(traded[L_ - 59:L_ + 1, i].sum()),
               dn_days_last60=int(dnS[L_ - 59:L_ + 1, i].sum()),
               bad_days_last60=int(bad[L_ - 59:L_ + 1, i].sum()),
               st_share_last60=round(float(ISST[L_ - 59:L_ + 1, i].mean()), 3),
               st_at_m60=bool(ISST[L_ - 60, i]), st_at_last=bool(ISST[L_, i]))
    for h in (60, 40, 20, 10, 5, 1, 0):
        rec[f"px_m{h}"] = float(Cf[L_ - h, i])
        rec[f"norm_m{h}"] = float(Cf[L_ - h, i] / Cf[L_ - 60, i]) if Cf[L_ - 60, i] > 0 else np.nan
    rec["ret_m60_to_last"] = rec["norm_m0"] - 1
    rec["ret_m20_to_last"] = float(Cf[L_, i] / Cf[L_ - 20, i] - 1) if Cf[L_ - 20, i] > 0 else np.nan
    rows.append(rec)
path = pd.DataFrame(rows)
path.to_csv(f"{OUT}/delisted_last60.csv", index=False)
print(f"LAST60 n={len(path)} of delist_win={int(delist_win.sum())} excluded_lt60={int(delist_win.sum())-len(path)}", flush=True)
for h in (60, 40, 20, 10, 5, 1, 0):
    v = path[f"norm_m{h}"]
    print(f"LAST60 norm px at lt-{h} (lt-60=1): med={v.median():.3f} p10={v.quantile(0.1):.3f} p90={v.quantile(0.9):.3f} mean={v.mean():.3f}", flush=True)
for col in ("ret_m60_to_last", "ret_m20_to_last", "last_px", "dn_days_last60", "bad_days_last60",
            "st_share_last60", "traded_in_last60"):
    v = path[col]
    print(f"LAST60 {col}: med={v.median():.3f} p10={v.quantile(0.1):.3f} p90={v.quantile(0.9):.3f} mean={v.mean():.3f}", flush=True)
print(f"LAST60 st_at_m60 share={path.st_at_m60.mean():.3f} st_at_last share={path.st_at_last.mean():.3f} "
      f"last_px<1 share={(path.last_px<1).mean():.3f} last_px>=3 share={(path.last_px>=3).mean():.3f} "
      f"cand_ever share={path.cand_ever.mean():.3f}", flush=True)
for lab, sub in (("cand_ever", path[path.cand_ever]), ("not_cand", path[~path.cand_ever]),
                 ("last_px>=3 merger-like", path[path.last_px >= 3]), ("last_px<1", path[path.last_px < 1])):
    if len(sub):
        print(f"LAST60-SPLIT {lab}: n={len(sub)} ret60 med={sub.ret_m60_to_last.median():.3f} "
              f"ret20 med={sub.ret_m20_to_last.median():.3f} last_px med={sub.last_px.median():.2f} "
              f"dn_days med={sub.dn_days_last60.median():.0f}", flush=True)
RES["last60"] = dict(n=int(len(path)),
                     norm_med={str(h): round(float(path[f"norm_m{h}"].median()), 3) for h in (60, 40, 20, 10, 5, 1, 0)},
                     ret60_med=round(float(path.ret_m60_to_last.median()), 3),
                     ret20_med=round(float(path.ret_m20_to_last.median()), 3),
                     last_px_med=round(float(path.last_px.median()), 3))

# bad-day (|R|>25% zeroed) exposure inside base trades
bad_in_trades = sum(int(bad[ent + 1:ex + 1, i].sum()) for i, ent, ex in zip(tr.i, tr.ent, tr.ex))
print(f"BAD-DAYS in pooled base holding periods: {bad_in_trades} (zeroed in Rc/P)", flush=True)

# ---------- 4. scenarios: complete the crash segment ----------
SCEN = {}
def scen(tag, **kw):
    o = run(curve=True, collect=2, **kw)
    d_ = {f"cost{c}": summ(o, ci) for ci, c in enumerate((0.0025, 0.005, 0.01))}
    d_["yearly_0.5%"] = {str(k): v for k, v in yearly(o, 1).items()}
    for seg, skw in (("2021-23", dict(end="2023-12-29")), ("2024-26", dict(start="2024-01-02"))):
        d_[seg] = summ(run(**{**kw, **skw}), 1)
    d_["weekly_t_vs_bench"] = weekly_ttest(o, 1)
    SCEN[tag] = d_
    print(f"SCEN {tag}: {d_}", flush=True)
    return o
scen("rec50_held_through_x0.5", delist_rec=0.5)
o_rec0 = scen("rec0_held_through_x0", delist_rec=0.0)
scen("exit_at_last_traded_close", exit_at_last=True)
scen("excl_future_delisted_LOOKAHEAD", mask_=mask & ~delist_win[None, :])
scen("unzero_bad_days", Pmat=P_raw)
RES["scenarios"] = SCEN
print(f"SCEN delta med0.5% vs base {B['cost0.005']['med']}: " +
      str({k: round(v['cost0.005']['med'] - B['cost0.005']['med'], 3) for k, v in SCEN.items()}), flush=True)

# breakeven cost (base vs rec0), median terminal = 1
grid = tuple(round(0.001 * i, 4) for i in range(0, 31))
for tag, kw in (("base", {}), ("rec0", dict(delist_rec=0.0))):
    o = run(costs=grid, **kw); vals = np.array([np.median(o["fin"][:, ci]) for ci in range(len(grid))])
    be = None
    for i in range(len(grid) - 1):
        if (vals[i] - 1) * (vals[i + 1] - 1) <= 0 and vals[i] != vals[i + 1]:
            be = round(float(grid[i] + (1 - vals[i]) * 0.001 / (vals[i + 1] - vals[i])), 4); break
    print(f"BREAKEVEN {tag}: med=1 at round-trip cost {be}", flush=True)
    RES[f"breakeven_{tag}"] = be

# ---------- 5. rolling OOS (train 3y grid -> test next year; fixed base + rec0) ----------
masks27 = {(a, b, c): cand_mask(a=a, b=b, c=c) for a in (0.3, 0.4, 0.5) for b in (0.15, 0.2, 0.25) for c in (0.15, 0.2, 0.25)}
WF = {}
for y in (2024, 2025, 2026):
    tr0, tr1 = f"{y-3}-01-01", f"{y-1}-12-31"
    te0, te1 = f"{y}-01-01", ("2026-11-30" if y == 2026 else f"{y}-12-31")
    sc = []
    for mk, g, Hd in itertools.product(masks27, (True, False), (5, 10)):
        o = run(mask_=masks27[mk], gate=g, Hd=Hd, nsim=10, start=tr0, end=tr1)
        sc.append((float(np.median(o["fin"][:, 1])), mk, g, Hd))
    sc.sort(key=lambda x: -x[0])
    _, mk, g, Hd = sc[0]
    o = run(mask_=masks27[mk], gate=g, Hd=Hd, nsim=30, start=te0, end=te1)
    o_fixed = run(nsim=30, start=te0, end=te1)
    o_rec0 = run(nsim=30, start=te0, end=te1, delist_rec=0.0)
    WF[y] = dict(train=f"{tr0}..{tr1}", chosen=dict(abc=mk, gate=g, H=Hd, train_med=round(sc[0][0], 3)),
                 test_med=summ(o, 1)["med"], test_p10=summ(o, 1)["p10"],
                 fixed_base_test_med=summ(o_fixed, 1)["med"], fixed_base_test_p10=summ(o_fixed, 1)["p10"],
                 rec0_test_med=summ(o_rec0, 1)["med"], n_grid=len(sc))
    print(f"WF3 {y}: {WF[y]}", flush=True)
cum = {k: round(float(np.prod([WF[y][k] for y in WF])), 3) for k in ("test_med", "fixed_base_test_med", "rec0_test_med")}
print(f"WF3 cumulative 2024-26: {cum} (grid {WF[2024]['n_grid']} combos/yr, train nsim10, test nsim30)", flush=True)
RES["wf3"] = {str(k): v for k, v in WF.items()}; RES["wf3_cum"] = cum
RES["trials"] = dict(note="no threshold search in this item; 1 inherited rule + 5 delist scenarios + "
                           "random control + WF grid 108 combos x 3 years (train) ; costs/seeds are not trials",
                     scenario_rules=6, wf_grid_total=324)
print(f"TRIALS: {RES['trials']}", flush=True)
with open(f"{OUT}/results.json", "w") as f:
    json.dump(RES, f, ensure_ascii=False, indent=1, default=str)
print("DONE results.json trades.csv delisted_last60.csv", flush=True)

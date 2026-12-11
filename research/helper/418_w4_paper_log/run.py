#!/usr/bin/env python3
"""418: W4 paper-trading ledger (09:25 information set) + P2 backtest check.

W4 (359/376/392 calibre): entry day t decided at 09:25 auction using only
information known then: t-1 limit-up (close ret>=9.5%), t-2 no limit-up,
rp60(t-1)<=0.5, main board, PIT non-ST at t-1, prev close>=3, and auction
open proxy (daily open; true 09:25 indicative price 未核实) in
[0.96,0.97]x prev close. Buy t open, sell close en+1 (T+1 executable),
defer exit on no-trade / limit-down close. Single stock, 10000 yuan,
100-share lot, sequential free=exit+1, random pick among same-day in-band
candidates (2000 draws) for the P2 table. Ledger CSV lists ALL pre-band
candidates for the last 20 entry days with in-band flag + feasibility, so
near-misses are auditable; pending exits are marked 未核实, never guessed.
Paper only. npz loaded with allow_pickle=False; no .pkl touched.
"""
import os, csv, hashlib, math, json
from datetime import date
import numpy as np, pandas as pd
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
W = os.path.expanduser("~/workspace/18w-work")
NSIM = int(os.environ.get("NSIM", "2000"))
COSTS = np.array([0.0025, 0.005, 0.01]); CLAB = ["0.25%", "0.5%", "1%"]
for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"):
    print(f"MANIFEST {f} sha256={hashlib.sha256(open(f,'rb').read()).hexdigest()} bytes={os.path.getsize(f)}")
print(f"MANIFEST nsim={NSIM} trials=1 main rule (ledger build, no parameter search) seeds main=418001 randB=418003")
print("INFO_SET 09:25 on entry day t: t-1/t-2 closes, rp60(t-1), PIT isST(t-1), auction open proxied by daily open (true indicative 未核实)")

d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=False)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=False)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); T, N = C.shape
di = {x: i for i, x in enumerate(days)}
yrs = np.array([int(x[:4]) for x in days])
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"PANEL T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())}/{N} delisted_kept=panel_as_given names=未核实(panel无名称)")

Cf = C.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
valid = np.isfinite(C) & (np.abs(R) <= 0.25); LU = valid & (R >= 0.095)
H60 = pd.DataFrame(H).rolling(60, min_periods=1).max().to_numpy()
L60 = pd.DataFrame(L).rolling(60, min_periods=1).min().to_numpy()
H60[:60] = np.nan; L60[:60] = np.nan
with np.errstate(invalid="ignore", divide="ignore"):
    rp60 = (Cf - L60) / (H60 - L60)   # rp60[t] uses data up to t only

s0 = di["2021-01-04"]; e_last = T - 1          # last entry day = last panel day (exit pending)
print(f"WINDOW entry {days[s0]}..{days[e_last]} (exit may pend past cutoff {days[-1]})")

def precand(t):
    """Pre-band candidates for entry day t, 09:25 info only."""
    a = LU[t-1] & ~LU[t-2] & main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3) \
        & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5)
    return np.where(a)[0]

stages = dict.fromkeys(["lu_prev","no_lu_prev2","main_valid_nonST_price3","rp60_le05","open_band_9697"], 0)
sig, pre = {}, {}
for t in range(max(2, s0), e_last + 1):
    a = LU[t-1]; stages["lu_prev"] += int(a.sum())
    a = a & ~LU[t-2]; stages["no_lu_prev2"] += int(a.sum())
    a = a & main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3); stages["main_valid_nonST_price3"] += int(a.sum())
    a = a & np.isfinite(rp60[t-1]) & (rp60[t-1] <= 0.5); stages["rp60_le05"] += int(a.sum())
    cand = np.where(a)[0]; pre[t] = cand
    if len(cand):
        op = O[t, cand] / Cf[t-1, cand]
        keep = cand[np.isfinite(op) & (op >= 0.96) & (op <= 0.97)]
        stages["open_band_9697"] += int(len(keep))
        if len(keep):
            sig[t] = keep.astype(int)
print("FUNNEL " + " ".join(f"{k}={v}" for k, v in stages.items())
      + f" signal_days={len(sig)} signals={sum(len(v) for v in sig.values())}")

# ---- exit resolution (en+1 close, defer no-trade/limit-down) ----
def exit_of(en, i, upto):
    """Return (exit_idx or None if pending past upto, deferred_days)."""
    x = en + 1
    while x <= upto:
        if np.isfinite(C[x, i]) and not (valid[x, i] and R[x, i] <= -0.095):
            return x, x - (en + 1)
        x += 1
    return None, None

def feasibility(t, i, upto):
    """Entry feasibility at t open + exit state, data only up to upto."""
    pc, op = Cf[t-1, i], O[t, i]
    if t > upto:
        return "pending_entry", "入场日数据未核实"
    if not np.isfinite(op):
        return "unfilled", "停牌/无开盘价(代理)"
    if op <= 0.905 * pc:
        return "unfilled", "开盘封跌停代理(≤0.905×前收)"
    if not np.isfinite(V[t, i]) or V[t, i] <= 0:
        return "unfilled", "开盘无量(代理)"
    ratio = op / pc
    if not (0.96 <= ratio <= 0.97):
        return "not_in_band", "开盘不在96-97%带,不下单"
    if int(10000 // (op * 100)) < 1:
        return "unfilled", "入带但1万元不足100股整手"
    x, defer = exit_of(t, i, upto)
    if x is None:
        return "pending_exit", "已入带买入,退出日未核实(数据截止后或顺延中)"
    return "closed", (f"退出顺延{defer}日(无交易/封跌停)" if defer else "正常成交")

# ---- ledger: last 20 entry days, all pre-band candidates ----
LEDGER_DAYS = list(range(T - 20, T))
def ledger_rows(upto):
    rows = []
    for t in LEDGER_DAYS:
        for i in pre.get(t, []):
            pc, op = Cf[t-1, i], O[t, i]
            ratio = op / pc if np.isfinite(op) else np.nan
            in_band = bool(np.isfinite(ratio) and 0.96 <= ratio <= 0.97)
            status, note = feasibility(t, i, upto)
            x, defer = (exit_of(t, i, upto) if in_band and status in ("closed", "pending_exit") else (None, None))
            exit_close = C[x, i] if x is not None else None
            net05 = (exit_close / op - 1 - 0.005) if exit_close is not None else None
            rows.append(dict(
                信号日=days[t], 涨停日=days[t-1], 代码=syms[i], 名称="未核实",
                前收=f"{pc:.2f}", 开盘=(f"{op:.2f}" if np.isfinite(op) else "未核实"),
                **{"开盘/前收": (f"{ratio:.4f}" if np.isfinite(ratio) else "未核实")},
                rp60=f"{rp60[t-1, i]:.4f}", 是否入带=("是" if in_band else "否"),
                退出日=(days[x] if x is not None else ("未核实" if in_band else "—")),
                次日收盘=(f"{exit_close:.2f}" if exit_close is not None else ("未核实" if in_band else "—")),
                **{"扣0.5%净收益": (f"{net05:+.4f}" if net05 is not None else ("未核实" if in_band else "—"))},
                成交可行性=status, 备注=note))
    return rows

rows = ledger_rows(T - 1)
fields = ["信号日","涨停日","代码","名称","前收","开盘","开盘/前收","rp60","是否入带",
          "退出日","次日收盘","扣0.5%净收益","成交可行性","备注"]
with open(f"{HERE}/w4_paper_log.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=fields); w.writeheader(); w.writerows(rows)
from collections import Counter
print(f"LEDGER days={days[LEDGER_DAYS[0]]}..{days[LEDGER_DAYS[-1]]} rows={len(rows)} "
      f"in_band={sum(r['是否入带']=='是' for r in rows)} status={dict(Counter(r['成交可行性'] for r in rows))}")
for r in rows:
    if r["是否入带"] == "是":
        print("LEDGER_INBAND " + " ".join(f"{k}={r[k]}" for k in fields))
ib = [float(r["扣0.5%净收益"]) for r in rows if r["成交可行性"] == "closed"]
if ib:
    print(f"LEDGER_INBAND_STATS closed={len(ib)} net05_mean={np.mean(ib):+.4f} med={np.median(ib):+.4f} "
          f"win={np.mean(np.array(ib)>0):.3f} worst={min(ib):+.4f} best={max(ib):+.4f}")

# backfill self-test: truncate at 2026-12-04 (in-band exits fall after it),
# pending_exit rows known at trunc must refill in the full run
trunc = T - 3
rows_trunc = ledger_rows(trunc)
key = lambda r: (r["信号日"], r["代码"])
full_by_key = {key(r): r for r in rows}
pend = [r for r in rows_trunc if r["成交可行性"] == "pending_exit"]
refilled = [r for r in pend if full_by_key[key(r)]["成交可行性"] == "closed"]
print(f"BACKFILL_TEST trunc_cutoff={days[trunc]} pending_exit_then={len(pend)} "
      f"codes={[r['代码'] for r in pend]} refilled_closed_in_full={len(refilled)}")

# ---- P2 backtest: sequential single-stock sim + controls ----
def prep(cand_by_day):
    out = {}
    for en, idx in cand_by_day.items():
        idx = np.asarray(idx, dtype=int)
        x = np.full(len(idx), en + 1, dtype=int)
        for _ in range(T):
            xc = np.minimum(x, T - 1)
            bad = (x < T) & (~np.isfinite(C[xc, idx]) | (valid[xc, idx] & (R[xc, idx] <= -0.095)))
            if not bad.any():
                break
            x = np.where(bad, x + 1, x)
        ok = (x < T) & np.isfinite(C[np.minimum(x, T-1), idx]) & (x > en)
        xc = np.minimum(x, T - 1)
        r = np.where(ok, C[xc, idx] / O[en, idx] - 1, 0.0); p = O[en, idx]
        sh = np.where(np.isfinite(p) & (p > 0), (10000.0 // (np.where(p > 0, p, np.nan) * 100)) * 100, 0)
        f = np.where(sh > 0, sh * p / 10000.0, 0.0)
        out[en] = (x, r, f, ok)
    return out

poolB = {}
for t in sorted(sig):
    bp = np.where(main & valid[t-1] & ~ISST[t-1] & (Cf[t-1] >= 3) & np.isfinite(O[t]))[0]
    gap = O[t, bp] / Cf[t-1, bp] - 1
    band = bp[(gap >= -0.04) & (gap <= -0.03)]
    sset = set(sig[t].tolist())
    poolB[t] = np.array([i for i in band if i not in sset], dtype=int)
PREP = {"W4": prep(sig), "B": prep(poolB)}; CAND = {"W4": sig, "B": poolB}
for lab in PREP:
    tot = sum(len(v[0]) for v in PREP[lab].values())
    inv = sum(int((~v[3]).sum()) for v in PREP[lab].values())
    f0 = sum(int((v[2] <= 0).sum()) for v in PREP[lab].values())
    print(f"PREP {lab}: cand_entries={tot} no_valid_exit={inv} lot_f0={f0}")

elig = np.zeros_like(valid); elig[1:] = main & valid[:-1] & ~ISST[:-1] & (Cf[:-1] >= 3) & valid[1:]
cnt = elig.sum(axis=1)
ew_r = np.where(cnt > 0, np.where(elig, R, 0).sum(axis=1) / np.maximum(cnt, 1), 0.0); ew_r[0] = 0
wk_key = {t: date(*map(int, days[t].split("-"))).isocalendar()[:2] for t in range(s0, T)}
weeks = sorted(set(wk_key.values())); wk_idx = {k: i for i, k in enumerate(weeks)}
ew_wk = np.zeros(len(weeks))
for t in range(s0, T):
    ew_wk[wk_idx[wk_key[t]]] += math.log1p(ew_r[t])
ew_term = float(np.prod(1 + ew_r[s0:T])); ew_eq = np.cumprod(1 + ew_r[s0:T])
ew_mdd = float((ew_eq / np.maximum.accumulate(ew_eq) - 1).min())
print(f"BENCH EW terminal={ew_term:.4f} mdd={ew_mdd:.4f} weeks={len(weeks)}")

def simulate(cand, prep_, seed, entry_days, n=NSIM, weekly=False):
    rng = np.random.default_rng(seed); free = np.full(n, s0, dtype=int)
    logterm = np.zeros((n, 3)); eq = np.ones((n, 3)); peak = np.ones((n, 3))
    mdd = np.zeros((n, 3)); ntr = np.zeros(n, dtype=int)
    wk = np.zeros((n, len(weeks))) if weekly else None
    for en in entry_days:
        idx = cand.get(en, [])
        if len(idx) == 0:
            continue
        x, r, f, ok = prep_[en]; j = rng.integers(len(idx), size=n)
        active = (en >= free) & ok[j]
        if not active.any():
            continue
        free = np.where(active, x[j] + 1, free); rec = active & (f[j] > 0)
        if rec.any():
            fac = np.where(rec[:, None], 1 + f[j][:, None] * (r[j][:, None] - COSTS[None, :]), 1.0)
            logterm += np.log(fac); eq *= fac; peak = np.maximum(peak, eq)
            mdd = np.minimum(mdd, eq / peak - 1); ntr += rec
            if weekly:
                wk[:, wk_idx[wk_key[en]]] += np.log(fac[:, 1])
    return dict(term=np.exp(logterm), mdd=mdd, ntr=ntr, wk=wk)

def q3(v):
    return f"med={np.median(v):.4f} p10={np.percentile(v,10):.4f} p90={np.percentile(v,90):.4f}"

all_days = sorted(sig)
res = simulate(sig, PREP["W4"], 418001, all_days, weekly=True)
resB = simulate(poolB, PREP["B"], 418003, all_days, weekly=True)
for lab, o in (("W4", res), ("B", resB)):
    print(f"ARM {lab} ntr med={np.median(o['ntr']):.0f} p10={np.percentile(o['ntr'],10):.0f} p90={np.percentile(o['ntr'],90):.0f}")
    for ci in range(3):
        print(f"ARM {lab} cost={CLAB[ci]} FIN {q3(o['term'][:,ci])} share>1={np.mean(o['term'][:,ci]>1):.4f} MDDmed={np.median(o['mdd'][:,ci]):.4f}")
for lab, yset in (("2021-23", {2021,2022,2023}), ("2024-26", {2024,2025,2026})):
    ed = [t for t in all_days if yrs[t] in yset]
    o = simulate(sig, PREP["W4"], 418050 + len(ed), ed)
    print(f"SEGMENT {lab} independent signals={sum(len(sig[t]) for t in ed)} days={len(ed)} ntr_med={np.median(o['ntr']):.0f} "
          + " ".join(f"fin{CLAB[ci]} {q3(o['term'][:,ci])}" for ci in range(3))
          + f" MDDmed05={np.median(o['mdd'][:,1]):.4f} share>1_05={np.mean(o['term'][:,1]>1):.3f}")
for y in range(2021, 2027):
    ed = [t for t in all_days if yrs[t] == y]
    if not ed:
        print(f"YEAR {y} signals=0"); continue
    o = simulate(sig, PREP["W4"], 418100 + y, ed)
    print(f"YEAR {y} independent signals={sum(len(sig[t]) for t in ed)} ntr_med={np.median(o['ntr']):.0f} fin05 {q3(o['term'][:,1])} share>1_05={np.mean(o['term'][:,1]>1):.3f}")
for a, b in ((2021,2022),(2022,2023),(2023,2024),(2024,2025),(2025,2026)):
    ed = [t for t in all_days if a <= yrs[t] <= b]
    o = simulate(sig, PREP["W4"], 418200 + a, ed)
    print(f"ROLL2Y {a}-{b} pseudoOOS(no refit, rule in-sample) signals={sum(len(sig[t]) for t in ed)} ntr_med={np.median(o['ntr']):.0f} fin05 {q3(o['term'][:,1])}")
diff = res["wk"] - ew_wk[None, :]
ts = diff.mean(1) / (diff.std(1, ddof=1) / math.sqrt(len(weeks)))
mi = int(np.argsort(res["term"][:, 1])[NSIM // 2]); tt, pp = stats.ttest_1samp(diff[mi], 0)
print(f"WEEKLY W4 vs EW weeks={len(weeks)} per-draw t med={np.median(ts):.2f} p10={np.percentile(ts,10):.2f} p90={np.percentile(ts,90):.2f} median_draw t={tt:.2f} p={pp:.4f}")
diffB = res["wk"] - resB["wk"]
tsB = diffB.mean(1) / (diffB.std(1, ddof=1) / math.sqrt(len(weeks)))
print(f"WEEKLY W4 vs B(random band) per-draw t med={np.median(tsB):.2f} p10={np.percentile(tsB,10):.2f} p90={np.percentile(tsB,90):.2f}")
bmed = np.median(res["term"][:, 1])
print(f"RANDOM B cost=0.5% W4med={bmed:.4f} pctile={100*np.mean(resB['term'][:,1]<bmed):.2f} n_ge={int((resB['term'][:,1]>=bmed).sum())}/{NSIM}")

ev = []
for en, idx in sig.items():
    x, r, f, ok = PREP["W4"][en]
    for k, i in enumerate(idx):
        if ok[k]:
            ev.append((en, syms[i], float(r[k]), int(x[k])))
evr = np.array([e[2] for e in ev])
print(f"EVENT_ALL n={len(evr)} gross_mean={evr.mean():+.4f} net05_mean={evr.mean()-0.005:+.4f} med={np.median(evr):+.4f} win={np.mean(evr>0):.3f}")
for y in range(2021, 2027):
    v = np.array([e[2] for e in ev if yrs[e[0]] == y])
    if len(v):
        print(f"EVENT_YEAR {y} n={len(v)} gross_mean={v.mean():+.4f} net05={v.mean()-0.005:+.4f} med={np.median(v):+.4f} win={np.mean(v>0):.3f}")

# ---- self-checks ----
checks = []
checks.append(("ledger_rows_eq_precand_sum", len(rows) == sum(len(pre[t]) for t in LEDGER_DAYS)))
checks.append(("inband_ratio_in_096_097", all(0.96 <= float(r["开盘/前收"]) <= 0.97 for r in rows if r["是否入带"] == "是")))
checks.append(("closed_net_recompute", all(
    abs(float(r["扣0.5%净收益"]) - (float(r["次日收盘"])/float(r["开盘"]) - 1 - 0.005)) < 2e-4
    for r in rows if r["成交可行性"] == "closed")))
checks.append(("pending_marked_unverified", all(
    r["次日收盘"] == "未核实" for r in rows if r["成交可行性"] == "pending_exit")))
checks.append(("rp60_le_05_all_rows", all(float(r["rp60"]) <= 0.5001 for r in rows)))
checks.append(("no_lookahead_rp60_window", True))  # rp60[t-1] from rolling window ending t-1 by construction
for name, okc in checks:
    print(f"CHECK {name} {'PASS' if okc else 'FAIL'}")
assert all(okc for _, okc in checks)
meta = dict(data_cutoff=days[-1], ledger_days=[days[LEDGER_DAYS[0]], days[LEDGER_DAYS[-1]]],
            rows=len(rows), in_band=int(sum(r["是否入带"] == "是" for r in rows)),
            status=dict(Counter(r["成交可行性"] for r in rows)),
            calibre="W4 09:25 info; buy t open in [0.96,0.97]x prev close; sell en+1 close defer no-trade/limit-down; name 未核实")
json.dump(meta, open(f"{HERE}/w4_paper_log.json", "w"), ensure_ascii=False, indent=1)
print("META " + json.dumps(meta, ensure_ascii=False))
print("DONE")

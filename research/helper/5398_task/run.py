#!/usr/bin/env python3
"""5398 冷门池v2(62号)候选逐只纸面跟踪台账: 最新可判定候选日候选的买入可成交性 + T+1逐日记录.
冻结口径同5200_task(3071/5017爆发日版): 主板含退市/PIT isST/上市>=120日/价>=3/近60日无|单日|>25%;
候选=20日涨幅分位>0.6 且 20日均成交额分位<=0.2 且 相对60日高回撤分位<=0.2; T信号/T+1收盘买/持10日/候选>20爆发日不进槽.
入场可成交(冻结引擎)= 入场日 traded 且 非涨停封死(luS: R>=9.5%且收≈高) 且 入场日 elig(含PIT isST).
面板止2026-12-08; data-3y 2026-12-09..12-16 isST/amount整日全空 -> 信号>=12-08(入场>=12-09)不可判定,HOLD,不前填.
本项只记录台账: 不计入纸面30(仍0/30 HOLD), 不立过滤, formal_pass=0. 缺口期价格仅作逐日盯市记录,不推定可成交/可卖出."""
import os, gzip, csv
import numpy as np
W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); T, N = C.shape
print(f"panel T={T} N={N} {days[0]}..{days[-1]}")
assert days[-1] == "2026-12-08", days[-1]
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1] - 1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:] - cs[:-w]; return out
bad60 = rsum(bad, 61); AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20] - 1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan)
with np.errstate(all="ignore"):
    hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60 - 1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct_day(x, t):
    idx = np.where(elig[t])[0]; P = np.full(N, np.nan)
    o = np.argsort(np.argsort(x[t, idx])); P[idx] = (o + 0.5)/len(idx); return P
def cands(t):
    m = elig[t] & (pct_day(r20, t) > 0.6) & (pct_day(amt20, t) <= 0.2) & (pct_day(off60, t) <= 0.2)
    return np.where(m)[0]

print("recent signal days funnel (elig -> cand; burst if cand>20):")
for t in range(T-11, T):
    idx = cands(t)
    print(f"  signal {days[t]} elig={int(elig[t].sum())} cand={len(idx)} burst={len(idx)>20} {[syms[i] for i in idx]}")

# latest judgeable: signal t with entry t+1 inside panel (isST known both days)
t_sig = T - 2; t_ent = T - 1
assert days[t_sig] == "2026-12-07" and days[t_ent] == "2026-12-08"
idx = cands(t_sig)
print(f"LATEST_JUDGEABLE signal={days[t_sig]} entry={days[t_ent]} cand={len(idx)} burst={len(idx)>20}")
assert len(idx) == 1 and syms[idx[0]] == "sz001234", [syms[i] for i in idx]
pr, pa, po = pct_day(r20, t_sig), pct_day(amt20, t_sig), pct_day(off60, t_sig)
ledger = []
for i in idx:
    one_word = bool(np.isfinite(O[t_ent,i]) and O[t_ent,i]==H[t_ent,i]==L[t_ent,i]==C[t_ent,i])
    exe = bool(traded[t_ent,i] and not luS[t_ent,i] and elig[t_ent,i])
    row = dict(sym=syms[i], sig_close=float(C[t_sig,i]), r20=float(r20[t_sig,i]), p_r20=float(pr[i]),
               p_amt20=float(pa[i]), off60=float(off60[t_sig,i]), p_off60=float(po[i]),
               isST_sig=bool(ISST[t_sig,i]), isST_ent=bool(ISST[t_ent,i]),
               ent_O=float(O[t_ent,i]), ent_H=float(H[t_ent,i]), ent_L=float(L[t_ent,i]), ent_C=float(C[t_ent,i]),
               ent_R=float(R[t_ent,i]), ent_V=float(V[t_ent,i]), traded=bool(traded[t_ent,i]),
               luS=bool(luS[t_ent,i]), dnS=bool(dnS[t_ent,i]), one_word=one_word,
               elig_ent=bool(elig[t_ent,i]), executable=exe)
    ledger.append(row)
    print("CAND " + " ".join(f"{k}={v}" for k, v in row.items()))
assert ledger[0]["executable"] and not ledger[0]["luS"] and not ledger[0]["one_word"]
assert not ledger[0]["isST_sig"] and not ledger[0]["isST_ent"]

# signal 12-08: candidates computable, entry 12-09 in isST gap -> NOT judgeable, HOLD, not entered
idx2 = cands(T-1)
print(f"UNJUDGEABLE signal={days[-1]} entry=2026-12-09(gap) cand={len(idx2)} {[syms[i] for i in idx2]}")
assert len(idx2) == 3

# data-3y gap audit + daily price record for ledger candidate (price only, isST empty)
path = os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
gap_rows = gap_isst_empty = 0; gap_dates = set(); daily = {}; unj = {}
want = {ledger[0]["sym"]} | {syms[i] for i in idx2}
with gzip.open(path, "rt") as f:
    for row in csv.DictReader(f):
        if row["date"] >= "2026-12-09":
            gap_rows += 1; gap_dates.add(row["date"])
            if row["isST"] == "": gap_isst_empty += 1
        if row["symbol"] in want and row["date"] >= "2026-12-08":
            daily.setdefault(row["symbol"], []).append(row); unj.setdefault(row["symbol"], []).append(row)
print(f"GAP rows={gap_rows} isST_empty={gap_isst_empty} dates={sorted(gap_dates)}")
assert gap_rows == 19146 and gap_isst_empty == 19146 and len(gap_dates) == 6
for s, rows in sorted(unj.items()):
    r9 = [r for r in rows if r["date"] == "2026-12-09"]
    assert len(r9) == 1 and r9[0]["isST"] == "" and r9[0]["amount"] == ""
    print(f"UNJUDGEABLE_ENTRY {s} 2026-12-09 isST='' amount='' source={r9[0]['source']} -> HOLD not entered (price row exists, not used to judge)")

# T+1 daily mark record: entry close baseline, then gap days (price-only, HOLD, not counted in paper 30)
rows = sorted(daily[ledger[0]["sym"]], key=lambda r: r["date"])
assert rows[0]["date"] == "2026-12-08" and abs(float(rows[0]["close"]) - ledger[0]["ent_C"]) < 1e-9
base = float(rows[0]["close"]); hold_day = 0
print(f"DAILY {ledger[0]['sym']} entry_close={base:.2f} (hypothetical mark only; paper HOLD 0/30, slot occupancy unverified)")
for r in rows:
    cl, pc = float(r["close"]), float(r["prev_close"])
    day_r = cl/pc - 1; cum = cl/base - 1
    dn = bool(day_r <= -0.095 and cl <= float(r["low"])*1.001)
    print(f"  {r['date']} hold+{hold_day} O={r['open']} H={r['high']} L={r['low']} C={r['close']} "
          f"day_ret={day_r:+.4f} cum_gross={cum:+.4f} cum_net@0.25/0.5/1%={cum-0.0025:+.4f}/{cum-0.005:+.4f}/{cum-0.01:+.4f} "
          f"dnS_price={dn} isST={r['isST']!r} source={r['source']}")
    hold_day += 1
assert hold_day == 7  # entry day + 6 gap trading days, through 2026-12-16
print("EXIT scheduled=entry+10 trading days (beyond 2026-12-16 data end; exact calendar date unverified, deferral rule needs dnS/isST -> HOLD)")
print("formal_pass=0 (ledger record only; no filter, no paper count, gap HOLD, no forward-fill)")

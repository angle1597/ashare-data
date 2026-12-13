#!/usr/bin/env python3
"""1526: cold-pool candidates sealed limit-up (cannot buy) rate by year.

Candidate definition: item10 v2 / item62 D+gate lag1 (local evidence:
helper-run-20261211-1427/10-62/{10_cold_v2,62_cold_final}/report.md).
  eligible: main-board prefix, traded, >=120 traded days in file, close>=3,
            real isST==0 (known), no |daily ret|>25% in last 61 rows,
            r20/off60 finite, amt20>0; day skipped if eligible<300.
  candidate(T): r20 pct>0.6 AND amt20 pct<=0.2 AND off60 pct<=0.2
            (pct=(rank+0.5)/n within eligible, ascending).
  entry = T+1 (lag1). Gate variant: entry-day main-board equal-weight
            level above its 20d MA (62 D+gate).
  epsTTM<0 filter of item62 NOT applied: no financial field in 3y file.
Sealed (primary, per task): one-word board approximation
  limit_px = round(prev_close*1.10,2) [1.05 if entry-day isST==1],
  open>=limit_px-0.005 AND close>=limit_px-0.005 AND (high-low)<=0.01.
  prev_close in file = prior close, not official preclose (ex-div days
  approximate; manifest.md). ST limit is 5%, non-ST 10% (main board).
Sealed (sensitivity, item62 wording): entry ret>=9.5% and close>=high*0.999.
Data: ~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz
No parameter scan. Descriptive only, no strategy return.
"""
import os
import numpy as np
import pandas as pd

SRC = os.path.expanduser(
    "~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
df = pd.read_csv(SRC, dtype={"code": str})
print(f"DATA rows={len(df)} days={df.date.nunique()} "
      f"{df.date.min()}..{df.date.max()} codes={df.code.nunique()}")
print("prefix counts:", df.code.str[:3].value_counts().sort_index().to_dict())
print(f"isST missing rows={df.isST.isna().sum()} "
      f"dates={sorted(df.loc[df.isST.isna(),'date'].unique())}")
print(f"amount missing rows={df.amount.isna().sum()}")

def piv(col):
    return df.pivot(index="date", columns="code", values=col)

O, H, L, C, V = piv("open"), piv("high"), piv("low"), piv("close"), piv("volume")
AMT, PC, ISST = piv("amount"), piv("prev_close"), piv("isST")
days = list(C.index); codes = list(C.columns)
T, N = C.shape
main = np.array([c[:3] in ("600","601","603","605","000","001","002","003")
                 for c in codes])
print(f"MATRIX T={T} N={N} main_codes={main.sum()}")

traded = C.notna() & (V.fillna(0) > 0)
Cf = C.ffill()
R = Cf / Cf.shift(1) - 1
bad = (R.abs() > 0.25)
bad61 = bad.rolling(61, min_periods=1).sum()
amt_proxy = AMT.where(AMT.notna(), C * V)          # Dec9-11 amount blank
AMT0 = amt_proxy.where(traded, 0.0)
amt20 = AMT0.rolling(20, min_periods=20).sum() / 20
r20 = Cf / Cf.shift(20) - 1
Hf = H.where(H.notna(), Cf)
hi60 = Hf.rolling(60, min_periods=60).max()
off60 = Cf / hi60 - 1
nhist = traded.cumsum()
elig = (pd.DataFrame(np.tile(main, (T, 1)), index=days, columns=codes)
        & traded & (nhist >= 120) & (Cf >= 3) & (ISST == 0)
        & (bad61 == 0) & r20.notna() & off60.notna() & (amt20 > 0))

def pct(x, el):
    P = pd.DataFrame(np.nan, index=days, columns=codes)
    for t in days:
        idx = el.columns[el.loc[t].values]
        if len(idx) < 300:
            continue
        r = x.loc[t, idx].rank(method="first").values - 1  # 0-based rank
        P.loc[t, idx] = (r + 0.5) / len(idx)
    return P

r20p, amtp, offp = pct(r20, elig), pct(amt20, elig), pct(off60, elig)
cand = elig & (r20p > 0.6) & (amtp <= 0.2) & (offp <= 0.2)

# gate: main-board equal-weight level vs 20d MA (item10/62 construction)
Rc = R.where(~bad, 0.0)
m = traded & ~bad
m = m & pd.DataFrame(np.tile(main, (T, 1)), index=days, columns=codes)
mret = Rc.where(m).mean(axis=1).fillna(0.0); mret.iloc[0] = 0.0
lvl = (1 + mret).cumprod()
above = lvl > lvl.rolling(20).mean()

# funnel by signal year
print("\nFUNNEL signal-year: days eligible_med cand_total cand_days>0 zero_days")
for y in sorted({d[:4] for d in days}):
    yy = [d for d in days if d[:4] == y]
    el = [int(elig.loc[d].sum()) for d in yy]
    cn = [int(cand.loc[d].sum()) for d in yy]
    print(f"FUNNEL {y}: days={len(yy)} elig_med={np.median(el):.0f} "
          f"cand_total={sum(cn)} cand_med/day={np.median(cn):.0f} "
          f"zero_days={sum(1 for x in cn if x==0)}")

# entry-day (T+1) evaluation
def sealed_masks(t):
    """return dict of boolean Series over codes for entry day t"""
    lim_rate = np.where(ISST.loc[t].values == 1, 1.05, 1.10)
    limit_px = np.round(PC.loc[t].values * lim_rate, 2)
    one = pd.Series((O.loc[t].values >= limit_px - 0.005)
                    & (C.loc[t].values >= limit_px - 0.005)
                    & ((H.loc[t] - L.loc[t]).values <= 0.01), index=codes)
    strict = pd.Series(O.loc[t].values >= PC.loc[t].values * lim_rate,
                       index=codes) & one
    ret = C.loc[t] / PC.loc[t] - 1
    s62 = (ret >= 0.095) & (C.loc[t] >= H.loc[t] * 0.999)
    return one, strict, s62

rows = []
for i in range(T - 1):
    t_sig, t_ent = days[i], days[i + 1]
    cs = cand.columns[cand.loc[t_sig].values]
    if len(cs) == 0:
        continue
    one, strict, s62 = sealed_masks(t_ent)
    for c in cs:
        rows.append(dict(sig=t_sig, ent=t_ent, code=c,
                         gate=bool(above.loc[t_ent]),
                         ent_traded=bool(traded.loc[t_ent, c]),
                         ent_isst_known=bool(pd.notna(ISST.loc[t_ent, c])),
                         ent_isst1=bool(ISST.loc[t_ent, c] == 1),
                         sealed_one=bool(one[c]) if traded.loc[t_ent, c] else False,
                         sealed_strict=bool(strict[c]) if traded.loc[t_ent, c] else False,
                         sealed_62=bool(s62[c]) if traded.loc[t_ent, c] else False))
ev = pd.DataFrame(rows)
print(f"\nEVENTS candidate-events={len(ev)} signal_days={ev.sig.nunique()} "
      f"entry_range={ev.ent.min()}..{ev.ent.max()}")
print(f"entry not traded={int((~ev.ent_traded).sum())} "
      f"entry isST unknown={int((~ev.ent_isst_known).sum())} "
      f"entry isST=1={int(ev.ent_isst1.sum())} gate_pass={int(ev.gate.sum())}")

def wilson(k, n):
    if n == 0:
        return (np.nan, np.nan)
    p, z = k / n, 1.959964
    den = 1 + z * z / n
    ctr = (p + z * z / (2 * n)) / den
    half = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return ctr - half, ctr + half

def table(sub, label):
    print(f"\nTABLE {label} (by entry year; denom=entry-traded candidates)")
    print("year denom sealed_one rate% wilson95% sealed_strict sealed_62 rate62% not_traded")
    for y in sorted(sub.ent.str[:4].unique()):
        s = sub[sub.ent.str[:4] == y]
        d = s[s.ent_traded]; n = len(d)
        k = int(d.sealed_one.sum()); lo, hi = wilson(k, n)
        k62 = int(d.sealed_62.sum())
        print(f"{y} {n} {k} {100*k/n if n else float('nan'):.3f} "
              f"[{100*lo:.3f},{100*hi:.3f}] {int(d.sealed_strict.sum())} "
              f"{k62} {100*k62/n if n else float('nan'):.3f} "
              f"{int((~s.ent_traded).sum())}")
    d = sub[sub.ent_traded]; n = len(d); k = int(d.sealed_one.sum())
    lo, hi = wilson(k, n); k62 = int(d.sealed_62.sum())
    print(f"ALL {n} {k} {100*k/n:.3f} [{100*lo:.3f},{100*hi:.3f}] "
          f"{int(d.sealed_strict.sum())} {k62} {100*k62/n:.3f} "
          f"{int((~sub.ent_traded).sum())}")

table(ev, "all candidates")
table(ev[ev.gate], "gate-pass candidates (62 executable batches)")
table(ev[~ev.gate], "gate-blocked candidates")

# baseline: all eligible-pool stocks on entry days (same sealed def)
print("\nBASELINE eligible pool sealed_one rate by year (stock-days)")
for y in sorted({d[:4] for d in days}):
    yy = [d for d in days if d[:4] == y]
    n = k = 0
    for t in yy:
        one, _, _ = sealed_masks(t)
        sel = elig.loc[t]
        n += int(sel.sum()); k += int((one & sel).sum())
    print(f"BASE {y} denom={n} sealed_one={k} rate%={100*k/n if n else float('nan'):.4f}")

# sealed event listing (audit)
se = ev[ev.sealed_one | ev.sealed_62]
print(f"\nSEALED_EVENTS one={int(ev.sealed_one.sum())} 62def={int(ev.sealed_62.sum())}")
for _, r in se.iterrows():
    print(f"SEALED sig={r.sig} ent={r.ent} code={r.code} gate={r.gate} "
          f"one={r.sealed_one} s62={r.sealed_62} "
          f"O={O.loc[r.ent,r.code]} H={H.loc[r.ent,r.code]} "
          f"L={L.loc[r.ent,r.code]} C={C.loc[r.ent,r.code]} "
          f"prev={PC.loc[r.ent,r.code]} isST={ISST.loc[r.ent,r.code]}")
wk = pd.to_datetime(ev.ent).dt.strftime("%G-W%V")
print(f"\nWEEKS all_entry_weeks={wk.nunique()} gate_entry_weeks={wk[ev.gate].nunique()}")
print("\nDONE no parameter scan; descriptive sealed-rate only")

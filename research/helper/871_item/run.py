#!/usr/bin/env python3
"""871: W4 base-pool composition tilt decomposition (descriptive only, no filter).

Question (from 868): base-pool density in drawdown segment 2026-04-24..2026-07-29
was ~1.9x vs rest of 2026 (863: 22.3077 vs 11.7124 per day), far above the
~1.17-1.31x rise in market-wide limit-up counts. Which of the three W4 signal
conditions drives the tilt?

Sequential funnel per ENTRY day t (signal day s=t-1), order fixed as listed:
  stage0 eligible universe: main-board (all rows in file) & valid[s] & non-ST[s]
          & Cf[s]>=3
  stage1 + prior-day limit-up: LU[s]
  stage2 + no limit-up the day before signal: ~LU[s-1]   (i.e. ~LU[t-2], W4 def)
  stage3 + rp60[s]<=0.5 (finite)                        (= W4 base pool)
Conditional pass rate of each condition = stage_k / stage_{k-1} (pooled counts).
Density ratio (seg vs 2026-rest) factorises exactly:
  (U/day ratio) x (pass1 ratio) x (pass2 ratio) x (pass3 ratio).
Log shares attribute the total log ratio across the four factors (sequential
order as above; descriptive accounting, not causal/Shapley).

Definitions verbatim from W4 engine (116 / helper-117-118/engine.py):
  Cf = close forward-filled; R[t]=Cf[t]/Cf[t-1]-1; valid=finite(C)&|R|<=0.25;
  LU = valid & R>=0.095  (863/W4 caliber; 868 market count used >=9.8%, not used here);
  rp60[s]=(Cf[s]-min Low[s-59..s])/(max High[s-59..s]-min Low[s-59..s]),
  first computed at day index 60 (116 loop `for t in range(60,T)`), NaN before.
Data: ~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz
(2023-12-12..2026-12-11; 3282 symbols with rows vs 3446 v2 universe in 863,
so absolute densities here need not match 863 exactly; isST missing
2026-12-09..11 rows -> treated as not-non-ST, i.e. excluded from stage0).
Zero new parameters, no scan, no filter proposed. Trials=1 descriptive funnel.
"""
import hashlib, math, os, warnings
import numpy as np
import pandas as pd

warnings.filterwarnings("ignore", category=RuntimeWarning)
PATH = os.path.expanduser(os.environ.get(
    "DATA_3Y", "~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"))

h = hashlib.sha256()
with open(PATH, "rb") as f:
    for chunk in iter(lambda: f.read(1 << 20), b""):
        h.update(chunk)
print(f"MANIFEST871 file={PATH} sha256={h.hexdigest()} bytes={os.path.getsize(PATH)}")

df = pd.read_csv(PATH, usecols=["date", "symbol", "high", "low", "close", "isST"],
                 dtype={"date": str, "symbol": str})
days = sorted(df.date.unique()); syms = sorted(df.symbol.unique())
T, N = len(days), len(syms)
print(f"ROWS871 rows={len(df)} symbols={N} dates={days[0]}..{days[-1]} trading_days={T} "
      f"isST_missing_rows={int(df.isST.isna().sum())}")

def mat(col):
    return df.pivot(index="date", columns="symbol", values=col).reindex(
        index=days, columns=syms).to_numpy(dtype=float)

C, H, L, ISST = mat("close"), mat("high"), mat("low"), mat("isST")
Cf = pd.DataFrame(C).ffill().to_numpy()
R = np.zeros_like(C); R[1:] = Cf[1:] / Cf[:-1] - 1.0
R[~np.isfinite(R)] = 0.0; R[0] = 0.0
valid = np.isfinite(C) & (np.abs(R) <= 0.25)
LU = valid & (R >= 0.095)
H60 = pd.DataFrame(H).rolling(60, min_periods=1).max().to_numpy()
L60 = pd.DataFrame(L).rolling(60, min_periods=1).min().to_numpy()
with np.errstate(invalid="ignore", divide="ignore"):
    rp60 = (Cf - L60) / (H60 - L60)
rp60[:60] = np.nan  # 116 loop starts at index 60
print(f"RP60_871 first_finite_day_index=60 date={days[60]} "
      f"finite_share_2026={float(np.isfinite(rp60[[i for i,d in enumerate(days) if d>='2026-01-01']]).mean()):.4f}")

# Funnel counts per entry day t (signal s=t-1); t>=2 so s-1 exists.
stage = np.zeros((T, 4), dtype=np.int64)  # stage0..3 counts on entry day t
for t in range(2, T):
    s = t - 1
    m0 = valid[s] & (ISST[s] == 0) & (Cf[s] >= 3)
    m1 = m0 & LU[s]
    m2 = m1 & ~LU[s - 1]
    m3 = m2 & np.isfinite(rp60[s]) & (rp60[s] <= 0.5)
    stage[t] = [m0.sum(), m1.sum(), m2.sum(), m3.sum()]

didx = {d: i for i, d in enumerate(days)}
def group(name, mask):
    idx = [i for i, d in enumerate(days) if mask(d) and i >= 61]  # signal s=t-1 index>=60 so rp60 finite-able
    tot = stage[idx].sum(axis=0); nd = len(idx)
    per_day = tot / nd
    passes = [tot[1] / tot[0], tot[2] / tot[1], tot[3] / tot[2]]
    print(f"GROUP871 {name} entry_days={nd} range={days[idx[0]]}..{days[idx[-1]]} "
          f"stage0_total={tot[0]} stage1_LU_total={tot[1]} stage2_noLU_t2_total={tot[2]} "
          f"stage3_basepool_total={tot[3]} "
          f"stage0_per_day={per_day[0]:.4f} stage1_per_day={per_day[1]:.4f} "
          f"stage2_per_day={per_day[2]:.4f} basepool_per_day={per_day[3]:.4f} "
          f"basepool_daily_median={float(np.median(stage[idx,3])):.1f} "
          f"pass1_LU={passes[0]:.6f} pass2_noLU_t2={passes[1]:.6f} pass3_rp60={passes[2]:.6f}")
    return dict(name=name, nd=nd, tot=tot, per_day=per_day, passes=passes)

seg = group("SEG_20260424_20260729", lambda d: "2026-04-24" <= d <= "2026-07-29")
rest = group("Y2026_REST_EX_SEG", lambda d: d >= "2026-01-01" and not ("2026-04-24" <= d <= "2026-07-29"))
group("Y2026_ALL_TO_20261211", lambda d: d >= "2026-01-01")
group("Y2024_2026", lambda d: "2024-01-01" <= d <= "2026-12-11")
for y in ["2024", "2025", "2026"]:
    group(f"YEAR{y}", lambda d, y=y: d.startswith(y))
print("MISSING871 Y2021_2023: file starts 2023-12-12 and rp60 first finite "
      f"{days[60]}; 2021-01-01..2023-12-11 not in file = 未核实, no 2021-23 funnel")
print("NOTE871 base_pool_863 seg=22.3077/day y2026_rest=11.7124/day ratio=1.9x approx "
      "(863引用, 3446 v2宇宙; 本项3y文件3282只重算, 绝对密度可差)")

# Exact multiplicative decomposition seg vs 2026-rest.
u_ratio = seg["per_day"][0] / rest["per_day"][0]
p_ratios = [seg["passes"][k] / rest["passes"][k] for k in range(3)]
total_ratio = seg["per_day"][3] / rest["per_day"][3]
prod = u_ratio * p_ratios[0] * p_ratios[1] * p_ratios[2]
labels = ["eligible_universe_per_day", "pass1_prior_day_LU", "pass2_no_LU_t2", "pass3_rp60_le_0.5"]
ratios = [u_ratio] + p_ratios
log_total = math.log(total_ratio)
print(f"DECOMP871 total_basepool_density_ratio={total_ratio:.6f} "
      f"seg_per_day={seg['per_day'][3]:.4f} rest_per_day={rest['per_day'][3]:.4f} "
      f"product_of_factors={prod:.6f} check_diff={prod-total_ratio:.2e}")
for lab, r in zip(labels, ratios):
    print(f"FACTOR871 {lab} ratio={r:.6f} log={math.log(r):.6f} "
          f"log_share_of_total={math.log(r)/log_total:.4f}")
for k, lab in enumerate(["pass1_LU", "pass2_noLU_t2", "pass3_rp60"]):
    print(f"PASSDIFF871 {lab} seg={seg['passes'][k]:.6f} rest={rest['passes'][k]:.6f} "
          f"diff_pp={(seg['passes'][k]-rest['passes'][k])*100:.4f} ratio={p_ratios[k]:.6f}")

# Reconciliation diagnostics: seg reproduces 863 exactly (1450/65=22.3077);
# check whether 863's 2026-rest 11.7124 matches a different rest window.
for lab, mask in [
    ("REST_TO_20261130", lambda d: "2026-01-01" <= d <= "2026-11-30" and not ("2026-04-24" <= d <= "2026-07-29")),
    ("REST_PRE_SEG_20260101_20260423", lambda d: "2026-01-01" <= d <= "2026-04-23"),
    ("REST_POST_SEG_20260730_20261211", lambda d: "2026-07-30" <= d <= "2026-12-11"),
]:
    idx = [i for i, d in enumerate(days) if mask(d) and i >= 61]  # signal s=t-1 index>=60 so rp60 finite-able
    tot = stage[idx].sum(axis=0)
    print(f"RECON871 {lab} entry_days={len(idx)} basepool_total={tot[3]} "
          f"basepool_per_day={tot[3]/len(idx):.4f} pass1={tot[1]/tot[0]:.6f} "
          f"pass2={tot[2]/tot[1]:.6f} pass3={tot[3]/tot[2]:.6f}")

# Funnel counts print (screening funnel as numbers, per standing rule).
for g in [seg, rest]:
    t = g["tot"]
    print(f"FUNNEL871 {g['name']} eligible={t[0]} -> LU={t[1]} -> noLU_t2={t[2]} -> rp60={t[3]} "
          f"entry_days={g['nd']}")
print("CALIBER871 LU=R>=9.5%(Cf比值, valid=finite close&|R|<=25%; 与863/W4一致, 868市场家数用>=9.8%故不可逐只对账) "
      "rp60=(Cf-60日最低Low)/(60日最高High-最低Low) 含信号日, 首算index60; "
      "stage0=valid&isST==0&Cf>=3(主板文件内全部); isST缺失行不入stage0; "
      "顺序漏斗归因(宇宙->涨停->t-2无涨停->rp60), 非因果/Shapley; 只描述不立过滤, 试次=1")

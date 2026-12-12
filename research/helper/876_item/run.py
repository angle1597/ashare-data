#!/usr/bin/env python3
"""876: reconcile 863 vs 871 '2026 rest' base-pool density (11.7124 vs 14.1043).

863 (panel cache_full5_v2+bs_aligned_v2, 3446 syms): entry window ends
2026-11-27, Y2026_REST=153 entry days, base=1792, 11.7124/day.
871 (3y csv.gz, 3282 syms): 2026 rest entry to 2026-12-11, 163 days,
base=2299, 14.1043/day. Same base-pool definition both (871 funnel):
signal s=t-1; stage0 valid[s]&non-ST[s]&Cf[s]>=3; +LU[s] (R>=9.5%);
+~LU[s-1]; +rp60[s]<=0.5. Recompute daily base counts on BOTH datasets,
align by entry day, decompose numerator/denominator difference.
Reconciliation only, no filter, zero new parameters, trials=1.
"""
import hashlib, os, re
import numpy as np, pandas as pd

BASE = os.path.dirname(os.path.abspath(__file__))
PANEL = os.path.expanduser(os.environ.get("W4_PANEL", "~/workspace/18w-work/data/cache_full5_v2.npz"))
BS = os.path.expanduser(os.environ.get("W4_BS", "~/workspace/18w-work/bs_aligned_v2.npz"))
DATA3Y = os.path.expanduser(os.environ.get("DATA_3Y", "~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"))
SEG = lambda d: "2026-04-24" <= d <= "2026-07-29"

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""): h.update(c)
    return h.hexdigest()

def funnel(days, C, H, L, nonst):
    Cf = pd.DataFrame(C).ffill().to_numpy()
    R = np.zeros_like(C); R[1:] = Cf[1:] / Cf[:-1] - 1.0
    R[~np.isfinite(R)] = 0.0; R[0] = 0.0
    valid = np.isfinite(C) & (np.abs(R) <= 0.25); LU = valid & (R >= 0.095)
    H60 = pd.DataFrame(H).rolling(60, min_periods=1).max().to_numpy()
    L60 = pd.DataFrame(L).rolling(60, min_periods=1).min().to_numpy()
    with np.errstate(invalid="ignore", divide="ignore"): rp = (Cf - L60) / (H60 - L60)
    rp[:60] = np.nan
    stage = np.zeros((len(days), 4), dtype=np.int64)
    for t in range(2, len(days)):
        s = t - 1
        m0 = valid[s] & nonst[s] & (Cf[s] >= 3)
        m1 = m0 & LU[s]; m2 = m1 & ~LU[s - 1]
        m3 = m2 & np.isfinite(rp[s]) & (rp[s] <= 0.5)
        stage[t] = [m0.sum(), m1.sum(), m2.sum(), m3.sum()]
    return stage

for p in (PANEL, BS, DATA3Y):
    print(f"MANIFEST876 file={p} sha256={sha(p)} bytes={os.path.getsize(p)}")

z = np.load(PANEL, allow_pickle=True); b = np.load(BS, allow_pickle=True)
pdays = [str(d) for d in z["days"]]
pst = funnel(pdays, z["C"], z["H"], z["L"], ~b["isST"])
print(f"PANEL876 days={pdays[0]}..{pdays[-1]} n={len(pdays)} syms={len(z['syms'])}")

df = pd.read_csv(DATA3Y, usecols=["date", "symbol", "high", "low", "close", "isST"],
                 dtype={"date": str, "symbol": str})
days = sorted(df.date.unique()); syms = sorted(df.symbol.unique())
def mat(c): return df.pivot(index="date", columns="symbol", values=c).reindex(index=days, columns=syms).to_numpy(float)
sst = funnel(days, mat("close"), mat("high"), mat("low"), mat("isST") == 0)
print(f"DATA3Y876 days={days[0]}..{days[-1]} n={len(days)} syms={len(syms)} rows={len(df)} "
      f"isST_missing_rows={int(df.isST.isna().sum())} "
      f"isST_missing_dates={sorted(df.loc[df.isST.isna(),'date'].unique())}")

# anchors from pulled 863 output (inputs/863_output.txt)
txt = open(os.path.join(BASE, "inputs", "863_output.txt")).read()
m = re.search(r"GROUP863 Y2026_REST entry_days=(\d+) base=(\d+) base_per_day=([\d.]+)", txt)
print(f"ANCHOR863 Y2026_REST entry_days={m.group(1)} base={m.group(2)} base_per_day={m.group(3)} "
      f"(inputs/863_output.txt, PAT拉取)")

def agg(name, ds, st, mask):
    idx = [i for i, d in enumerate(ds) if mask(d)]; tot = st[idx].sum(axis=0)
    print(f"GROUP876 {name} entry_days={len(idx)} range={ds[idx[0]]}..{ds[idx[-1]]} "
          f"stage0={tot[0]} stage1_LU={tot[1]} stage2_noLU_t2={tot[2]} base={tot[3]} "
          f"base_per_day={tot[3]/len(idx):.4f}")
    return len(idx), int(tot[3])

for nm, ds, st in [("PANEL863", pdays, pst), ("3Y871", days, sst)]:
    agg(nm + "_SEG", ds, st, SEG)
    agg(nm + "_REST_863WIN_to20261127", ds, st, lambda d: d.startswith("2026") and d <= "2026-11-27" and not SEG(d))
    agg(nm + "_REST_871WIN_to20261211", ds, st, lambda d: d.startswith("2026") and not SEG(d))
    agg(nm + "_EXTRA_20261130_20261211", ds, st, lambda d: "2026-11-30" <= d <= "2026-12-11")
    agg(nm + "_REST_PRE_SEG", ds, st, lambda d: "2026-01-01" <= d <= "2026-04-23")
    agg(nm + "_REST_POST_SEG_to20261127", ds, st, lambda d: "2026-07-30" <= d <= "2026-11-27")

pmap = {d: pst[i] for i, d in enumerate(pdays)}; smap = {d: sst[i] for i, d in enumerate(days)}
common = [d for d in days if d.startswith("2026") and d in pmap]
diff_days = [d for d in common if smap[d][3] != pmap[d][3]]
stage_diff = [d for d in common if not (smap[d] == pmap[d]).all()]
print(f"DAILY876 common_2026_entry_days={len(common)} range={common[0]}..{common[-1]} "
      f"base_diff_days={len(diff_days)} any_stage_diff_days={len(stage_diff)} "
      f"sum_base_diff={sum(int(smap[d][3]-pmap[d][3]) for d in common)}")

# per-day table: all 2026 entry days in 3y file
for d in days:
    if not d.startswith("2026"): continue
    grp = "SEG" if SEG(d) else ("REST863WIN" if d <= "2026-11-27" else "EXTRA")
    p = int(pmap[d][3]) if d in pmap else None
    print(f"DAY876 {d} group={grp} panel863_base={p} data3y871_base={int(smap[d][3])} "
          f"diff={None if p is None else int(smap[d][3])-p} stage3y={smap[d].tolist()}")

# decomposition 863 rest -> 871 rest
n0, b0 = 153, 1792; n1, b1 = 163, 2299
print(f"DECOMP876 rest863 {b0}/{n0}={b0/n0:.4f} rest871 {b1}/{n1}={b1/n1:.4f} "
      f"density_diff={b1/n1-b0/n0:.4f} density_ratio={(b1/n1)/(b0/n0):.6f} "
      f"numerator_diff={b1-b0} ({(b1-b0)/b0*100:.2f}%) denominator_diff={n1-n0} ({(n1-n0)/n0*100:.2f}%) "
      f"extra10d_base={b1-b0} extra_density={(b1-b0)/(n1-n0):.4f}")
nov30 = int(smap["2026-11-30"][3])
print(f"EXTRA876 2026-11-30_base={nov30} share_of_extra={nov30/(b1-b0):.4f} "
      f"stage={smap['2026-11-30'].tolist()} signal_day=2026-11-27")
print(f"SENS876 excl_20261130_only_diag base={b1-nov30} days={n1-1} per_day={(b1-nov30)/(n1-1):.4f} (诊断,非口径)")
print(f"SENS876 excl_isSTmissing_entry_20261210_11 base={b1} days={n1-2} per_day={b1/(n1-2):.4f} "
      f"seg_ratio={1450/65/(b1/(n1-2)):.6f}")
print(f"RATIO876 seg_density={1450/65:.4f} seg/rest863={1450/65/(b0/n0):.6f} "
      f"seg/rest871={1450/65/(b1/n1):.6f}")
print("CALIBER876 定死: 基础池密度=基础池只次/入场交易日数; 对照必须同入场窗口同截止日同分母定义; "
      "分母只计信号日isST完整入场日(isST缺失日单列剔分母); 跨截止日数字禁止直接相比/混引; "
      "更新截止日须整表重算并标注截止日。只对账不立过滤, 试次=1, 纸面不下单")
print("DONE876")

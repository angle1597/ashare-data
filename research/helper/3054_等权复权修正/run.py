#!/usr/bin/env python3
"""3054 等权基准复权修正: 3039 PIT口径(前日非ST+前日cache价>=3, 每日等权)
同掩码同格子上 cache粗复权 vs 原始不复权 vs preclose精确复权(close/preclose-1).
preclose不在cache/bs_aligned npz中, 在daily_bs.parquet中(250项). 若字段缺失:
打印缺失证据并做|R|>25%截尾代理敏感性(标代理未核实, 不冒充复权). 纸面only."""
import sys, os
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))
import numpy as np, pathlib
base = pathlib.Path.home() / "workspace/18w-work"
d = np.load(base/"data/cache_full5_v2.npz", allow_pickle=True)
b = np.load(base/"bs_aligned_v2.npz", allow_pickle=True)
C, days = d["C"], d["days"].astype(str); syms = [str(s) for s in d["syms"]]
isST = b["isST"]
print("FIELDS cache_full5_v2", list(d.files), C.shape, days[0], days[-1])
print("FIELDS bs_aligned_v2", list(b.files), [b[k].shape for k in b.files])
print("preclose in cache:", "preclose" in d.files, "| preclose in bs_aligned:", "preclose" in b.files)

idx = [i for i, x in enumerate(days) if "2021-01-04" <= x <= "2026-11-30"]
print(f"window {days[idx[0]]}~{days[idx[-1]]} days={len(idx)} universe={C.shape[1]}")
r_cache = np.full_like(C, np.nan); r_cache[1:] = C[1:]/C[:-1]-1
mask3039 = np.zeros_like(C, bool)
for i in idx:
    mask3039[i] = (~isST[i-1]) & (C[i-1] >= 3) & np.isfinite(r_cache[i])

def ew_terminal(ret, mask, label, yearly=False):
    daily = np.array([np.nanmean(ret[i, mask[i]]) if mask[i].sum() > 50 else 0.0 for i in idx])
    nav = np.cumprod(1+daily); mdd = (nav/np.maximum.accumulate(nav)-1).min()
    print(f"{label}: terminal={nav[-1]:.4f} mdd={mdd:.4f} mean_daily%={daily.mean()*100:.4f} cells={int(mask[idx].sum())}")
    if yearly:
        for y in range(2021, 2027):
            sel = [k for k, i in enumerate(idx) if days[i][:4] == str(y)]
            if sel: print(f"  {y} {np.prod(1+daily[sel]):.4f} ndays={len(sel)}")
        for lab, cond in [("2021-23", lambda x: x <= "2023-12-31"), ("2024-26.11", lambda x: x >= "2024-01-01")]:
            sel = [k for k, i in enumerate(idx) if cond(days[i])]
            print(f"  half {lab} {np.prod(1+daily[sel]):.4f} ndays={len(sel)}")
    return nav[-1], daily

# 先复刻3039
ew_terminal(r_cache, mask3039, "REPLICA3039 PIT cache(crude-adj) gross", yearly=True)

# --- preclose来源检查 ---
try:
    import pyarrow.parquet as pq, pandas as pd
    pf = pq.ParquetFile(base/"data/daily_bs.parquet")
    cols = pf.schema_arrow.names
    print("FIELDS daily_bs", cols, "rows", pf.metadata.num_rows)
    has_pre = "preclose" in cols
except Exception as e:
    print("daily_bs read failed:", repr(e)); has_pre = False

if not has_pre:
    print("MISSING_EVIDENCE preclose字段不存在于cache/bs_aligned/daily_bs, 复权终值未核实")
    for cap in (0.25, 0.11):
        rc = np.clip(r_cache, -cap, cap)
        ew_terminal(rc, mask3039, f"PROXY_UNVERIFIED clip|R|<={cap} (代理未核实,非复权)")
    print("formal_pass=0 benchmark only"); sys.exit(0)

df = pd.read_parquet(base/"data/daily_bs.parquet",
                     columns=['date','code','open','close','preclose','tradestatus','pctChg'])
df['date'] = df['date'].astype(str).str[:10]
df['code'] = df['code'].str.replace('.', '', regex=False)
df = df[df['date'].isin(set(days)) & df['code'].isin(set(syms)) & (df.tradestatus == 1)]
didx = {x: i for i, x in enumerate(days)}; sidx = {s: i for i, s in enumerate(syms)}
ti = df['date'].map(didx).to_numpy(); si = df['code'].map(sidx).to_numpy()
print(f"parquet grid rows={len(df)} codes={df.code.nunique()} dup_cells={len(df)-len(set(zip(ti.tolist(),si.tolist())))}")
def scatter(vals):
    M = np.full(C.shape, np.nan); M[ti, si] = vals; return M
R = scatter(df['close'].to_numpy(float))     # 原始不复权收盘
P = scatter(df['preclose'].to_numpy(float))  # 除权参考价
O = scatter(df['open'].to_numpy(float))
r_true = R/P - 1                              # 精确复权日收益(250项: 与pctChg偏差舍入级)
r_unadj = np.full_like(C, np.nan); r_unadj[1:] = R[1:]/R[:-1]-1
f = np.full_like(C, np.nan); f[1:] = P[1:]/R[:-1]   # 除权因子
chk = df['pctChg'].to_numpy(float) - (df['close']/df['preclose']-1).to_numpy()*100
print(f"PCTCHG_CHECK max|pctChg-100*(close/preclose-1)| pp={np.nanmax(np.abs(chk)):.3e}")

common = mask3039 & np.isfinite(r_true) & np.isfinite(r_unadj) & np.isfinite(f) & (P > 0)
print(f"COVERAGE mask3039_cells={int(mask3039[idx].sum())} common_cells={int(common[idx].sum())} "
      f"dropped={int(mask3039[idx].sum()-common[idx].sum())} ({(1-common[idx].sum()/mask3039[idx].sum())*100:.4f}%)")
t_cache, dly_cache = ew_terminal(r_cache, common, "COMMON cache粗复权(=3039口径同格子)", yearly=True)
t_unadj, _ = ew_terminal(r_unadj, common, "COMMON 原始不复权", yearly=True)
t_true, dly_true = ew_terminal(r_true, common, "COMMON preclose精确复权", yearly=True)
print(f"DIFF true-cache={t_true-t_cache:+.4f} rel={(t_true/t_cache-1)*100:+.4f}% | "
      f"true-unadj={t_true-t_unadj:+.4f} rel={(t_true/t_unadj-1)*100:+.4f}% | cache-unadj={t_cache-t_unadj:+.4f}")
yrs = len(idx)/243
print(f"ANNUALIZED drag cache vs true={(t_cache/t_true)**(1/yrs)-1:+.4%} over {yrs:.4f}y(243d/y)")
diff = np.log1p(dly_true) - np.log1p(dly_cache)
nw = len(diff)//5; wk = diff[:nw*5].reshape(nw, 5).sum(axis=1)
print(f"WEEKLY true-cache logdiff weeks={nw} mean={wk.mean()*100:+.4f}% t={wk.mean()/(wk.std(ddof=1)/np.sqrt(nw)):.2f}")
for c in (0.0025, 0.005, 0.01):
    print(f"COST one-roundtrip-haircut {c*100:.2f}% cache={t_cache*(1-c):.4f} true={t_true*(1-c):.4f}")

# --- 差额归因: 按250项类别, 逐类把cache收益换成true收益的反事实终值 ---
go = np.full_like(C, np.nan); go[1:] = O[1:]/R[:-1]
gc = np.full_like(C, np.nan); gc[1:] = R[1:]/R[:-1]
trig = (go < 0.895) & (gc < 0.895)
ex = np.abs(f-1) > 0.002
cats = [("missed_ex 漏调除权(多为现金分红)", ex & ~trig),
        ("trig_ex 粗调除权(大送转)", ex & trig),
        ("false_trig 误触发(无除权暴跌被抹)", trig & ~ex),
        ("rest 其余", ~ex & ~trig)]
tot_log = np.log(t_true/t_cache); s = 0.0
for lab, cm in cats:
    m = common & cm; n = int(m[idx].sum())
    ms = m[idx]
    err = (r_cache[idx][ms] - r_true[idx][ms])*100 if n else np.array([np.nan])
    r_cf = r_cache.copy(); r_cf[m] = r_true[m]
    t_cf, _ = ew_terminal(r_cf, common, f"  CF replace {lab}")
    dl = np.log(t_cf/t_cache); s += dl
    print(f"CAT {lab}: n={n} share_cells={n/common[idx].sum()*100:.4f}% cache-true err_pp mean={np.nanmean(err):+.4f} "
          f"median={np.nanmedian(err):+.4f} | CF terminal={t_cf:.4f} dlog={dl:+.6f} share_of_logdiff={dl/tot_log*100:+.2f}%")
print(f"ATTRIBUTION total_logdiff={tot_log:+.6f} sum_cat_dlog={s:+.6f} interaction_resid={tot_log-s:+.6f}")

# --- 敏感性: 价>=3过滤改用原始前收(250项警告cache历史价被缩) / 仅非ST ---
mask_raw = np.zeros_like(C, bool); mask_nonst = np.zeros_like(C, bool)
for i in idx:  # 同格子口径: 须相邻日原始价与f有限, 排除首日/复牌跳空格子
    adj = np.isfinite(r_true[i]) & np.isfinite(r_unadj[i]) & np.isfinite(f[i])
    mask_raw[i] = (~isST[i-1]) & (R[i-1] >= 3) & adj
    mask_nonst[i] = (~isST[i-1]) & adj
drop = mask3039 & ~common
print(f"DROPPED cells={int(drop[idx].sum())} mean_cache_ret%={np.nanmean(r_cache[idx][drop[idx]])*100:+.4f} "
      f"median%={np.nanmedian(r_cache[idx][drop[idx]])*100:+.4f} min%={np.nanmin(r_cache[idx][drop[idx]])*100:+.4f}")
ew_terminal(r_true, mask_raw, "SENS true复权+原始前收>=3过滤")
ew_terminal(r_cache, mask_raw & np.isfinite(r_cache), "SENS cache收益+原始前收>=3过滤(同掩码近似)")
ew_terminal(r_true, mask_nonst, "SENS true复权 PIT仅非ST")
print("note: 1.3397是cache粗复权终值, 非原始不复权; 分红税/配股缴款未计, true为毛复权上限")
print("formal_pass=0 benchmark only")

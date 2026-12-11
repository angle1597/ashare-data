#!/usr/bin/env python3
"""387 复权口径审计: 前复权Cf(cache C) vs 真实价close_bs(未复权), 种子冻结抽20只重算.
方法: ratio=Cf/close_bs 台阶=送转除权事件(价格跳变识别); 真实价收益在台阶日替换为
Cf收益得重构收益, 与Cf累计收益比对(恒等式检验, 事件因子源于ratio本身, 非外部核实).
现金分红: 无除权因子/分红表(两npz键OCHLV/days/syms + isST/amt/close_bs/days/syms),
只能用隔夜跳空超额质量估计, 逐只逐日识别精度以候选旗标率量化. 未核实项见report.
另: 全域对照 + 既有run.py混用点清单(正则扫描helper-0527/*/run.py, 排除本目录)."""
import os, hashlib, re, glob
import numpy as np
W = os.path.expanduser("~/workspace/18w-work")
HERE = os.path.dirname(os.path.abspath(__file__))
for f in [f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz"]:
    print(f"INPUT_SHA256 {f} {hashlib.sha256(open(f,'rb').read()).hexdigest()}", flush=True)
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
BS = bs["close_bs"].astype(float); AMT = bs["amt"].astype(float); ISST = bs["isST"].astype(bool)
T, N = C.shape
print(f"KEYS cache={list(d.keys())} bs={list(bs.keys())}  # 无除权因子/分红字段")
print(f"DATA T={T} N={N} {days[0]}..{days[-1]}")
mon = np.array([int(x[5:7]) for x in days]); yr = np.array([int(x[:4]) for x in days])
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])

SEED = 387
rng = np.random.default_rng(SEED)
idx = np.sort(rng.choice(N, size=20, replace=False))
print(f"FUNNEL universe={N} main={int(main.sum())} sampled20={','.join(syms[i] for i in idx)}")
print(f"FUNNEL sampled_main={int(main[idx].sum())}/20 (抽样不预筛, 含退市/晚上市原样保留)")

both_all = np.isfinite(C) & np.isfinite(BS) & (C > 0) & (BS > 0)
ratio_all = np.where(both_all, C / np.where(BS == 0, np.nan, BS), np.nan)

def stock_stats(j):
    a, b = C[:, j], BS[:, j]; both = both_all[:, j]; ii = np.where(both)[0]
    r = ratio_all[ii, j]
    step_mask = np.abs(np.diff(r) / r[:-1]) > 5e-4
    steps = [(days[ii[s+1]], float(r[s]), float(r[s+1]),
              float(b[ii[s+1]]/b[ii[s]]-1), float(a[ii[s+1]]/a[ii[s]]-1))
             for s in np.where(step_mask)[0]]
    # 日收益: 相邻网格日两源皆有
    ok = both[1:] & both[:-1]
    ra = a[1:][ok]/a[:-1][ok]-1; rb = b[1:][ok]/b[:-1][ok]-1
    # 重构: 真实收益, 台阶日(网格日)替换为Cf收益
    step_days = set(ii[s+1] for s in np.where(step_mask)[0])
    ok_days = np.where(ok)[0] + 1
    recon = np.where(np.isin(ok_days, list(step_days)), ra, rb)
    cum_cf, cum_real, cum_recon = np.prod(1+ra), np.prod(1+rb), np.prod(1+recon)
    yrs = max((ii[-1]-ii[0])/250.0, 1e-9)
    gate_flip = int((both & ((a >= 3) != (b >= 3))).sum())
    gate_cf_lt = int((both & (a < 3) & (b >= 3)).sum())
    m_amt = both & np.isfinite(V[:, j]) & (V[:, j] > 0) & np.isfinite(AMT[:, j]) & (AMT[:, j] > 0)
    amt_ratio = (a[m_amt]*V[m_amt, j]*100)/AMT[m_amt, j]  # V单位=手, x100对齐股
    return dict(sym=syms[j], n=int(both.sum()), first=days[ii[0]], last=days[ii[-1]],
                r0=float(r[0]), r1=float(r[-1]), nstep=len(steps), steps=steps,
                cum_cf=cum_cf, cum_real=cum_real, cum_recon=cum_recon,
                dev=cum_cf/cum_real, ann_dev=(cum_cf/cum_real)**(1/yrs)-1,
                pairs=int(ok.sum()), d01=int((np.abs(ra-rb) > 0.001).sum()),
                maxdiff=float(np.abs(ra-rb).max()) if len(ra) else np.nan,
                gate_flip=gate_flip, gate_cf_lt=gate_cf_lt,
                amt_med=float(np.median(amt_ratio)), amt_p10=float(np.quantile(amt_ratio, .1)),
                ra=ra, rb=rb, ok_days=ok_days)

rows = [stock_stats(j) for j in idx]
print("\n== 20只逐只 (sym,n,first,last,ratio_first,ratio_last,steps,cumCf,cumReal,cumRecon,dev=Cf/Real,ann_dev,pairs,diff>0.1%,maxdiff,gate_flip,CfV/amt_med,p10) ==")
for x in rows:
    print(f"{x['sym']},{x['n']},{x['first']},{x['last']},{x['r0']:.4f},{x['r1']:.4f},{x['nstep']},"
          f"{x['cum_cf']:.4f},{x['cum_real']:.4f},{x['cum_recon']:.4f},{x['dev']:.4f},{x['ann_dev']:.4%},"
          f"{x['pairs']},{x['d01']},{x['maxdiff']:.4%},{x['gate_flip']},{x['amt_med']:.4f},{x['amt_p10']:.4f}")
dev = np.array([x['dev'] for x in rows]); ann = np.array([x['ann_dev'] for x in rows])
print(f"SUM20 steps_total={sum(x['nstep'] for x in rows)} stocks_with_step={sum(x['nstep']>0 for x in rows)}/20 "
      f"ratio_last==1:{sum(abs(x['r1']-1)<1e-3 for x in rows)}/20 ratio_first==1:{sum(abs(x['r0']-1)<1e-3 for x in rows)}/20")
print(f"SUM20 dev=Cf/Real cum: med={np.median(dev):.4f} mean={dev.mean():.4f} p10={np.quantile(dev,.1):.4f} "
      f"p90={np.quantile(dev,.9):.4f} max={dev.max():.4f}  ann_dev med={np.median(ann):.4%} mean={ann.mean():.4%} max={ann.max():.4%}")
print(f"SUM20 recon_vs_cf max|cumRecon/cumCf-1|={max(abs(x['cum_recon']/x['cum_cf']-1) for x in rows):.2e} (恒等式, 见report循环性注)")
print(f"SUM20 pairs={sum(x['pairs'] for x in rows)} diff>0.1%={sum(x['d01'] for x in rows)} "
      f"rate={sum(x['d01'] for x in rows)/sum(x['pairs'] for x in rows):.4%}")
print(f"SUM20 gate_flip_cells={sum(x['gate_flip'] for x in rows)} all_Cf<3<=real={sum(x['gate_cf_lt'] for x in rows)} "
      f"overlap_cells={sum(x['n'] for x in rows)} flip_rate={sum(x['gate_flip'] for x in rows)/sum(x['n'] for x in rows):.4%}")
print("STEP_INVENTORY date,sym,ratio_before,ratio_after,step_pct,real_ret_day,cf_ret_day")
for x in rows:
    for dt, r0, r1, rb_, ra_ in x['steps']:
        print(f"  {dt},{x['sym']},{r0:.4f},{r1:.4f},{r1/r0-1:.2%},{rb_:.2%},{ra_:.2%}")
# 10日持有窗口收益差 Cf vs real (20只, 相邻网格日收益连乘10)
w_diff, w_tot = [], 0
for x in rows:
    ra, rb = x['ra'], x['rb']
    if len(ra) > 10:
        ca = np.convolve(np.log1p(ra), np.ones(10), 'valid')
        cb = np.convolve(np.log1p(rb), np.ones(10), 'valid')
        w_diff.append(np.abs(np.exp(ca-cb)-1)); w_tot += len(ca)
w_diff = np.concatenate(w_diff)
print(f"HOLD10 windows={w_tot} |Cf/Real-1|>1% share={(w_diff>0.01).mean():.4%} >10% share={(w_diff>0.10).mean():.4%} max={w_diff.max():.2%}")

# ---- 全域对照 ----
print("\n== 全域对照 (3446只) ==")
n_both = both_all.sum(0)
first_ratio = np.full(N, np.nan); last_ratio = np.full(N, np.nan); nstep_u = np.zeros(N, int)
for j in range(N):
    r = ratio_all[both_all[:, j], j]
    if len(r):
        first_ratio[j], last_ratio[j] = r[0], r[-1]
        nstep_u[j] = int((np.abs(np.diff(r)/r[:-1]) > 5e-4).sum())
has = n_both > 0
print(f"FUNNEL has_overlap={int(has.sum())}/{N} empty={int((~has).sum())} n>=1400d={int((n_both>=1400).sum())}")
print(f"UNIV stocks_with_step={int((nstep_u>0).sum())}/{int(has.sum())} ({(nstep_u[has]>0).mean():.2%}) steps_total={int(nstep_u.sum())} "
      f"steps_per_stock_year={nstep_u.sum()/ (n_both.sum()/250):.4f}")
print(f"UNIV ratio_last==1 share={np.mean(np.abs(last_ratio[has]-1)<1e-3):.4%} ratio_first med={np.nanmedian(first_ratio):.4f} "
      f"p10={np.nanquantile(first_ratio,.1):.4f} min={np.nanmin(first_ratio):.4f}")
long = has & (n_both >= 1400)
dev_u = last_ratio[long]/first_ratio[long]  # cumCf/cumReal = ratio_last/ratio_first (端点恒等)
print(f"UNIV longhist n={int(long.sum())} dev=Cf/Real med={np.median(dev_u):.4f} mean={dev_u.mean():.4f} "
      f"p90={np.quantile(dev_u,.9):.4f} p99={np.quantile(dev_u,.99):.4f} max={dev_u.max():.4f} share_dev==1={np.mean(np.abs(dev_u-1)<1e-3):.4%}")
flip_u = both_all & ((C >= 3) != (BS >= 3))
print(f"UNIV gate_flip={int(flip_u.sum())}/{int(both_all.sum())}={flip_u.sum()/both_all.sum():.4%} "
      f"Cf<3<=real={int((both_all&(C<3)&(BS>=3)).sum())} reverse={int((both_all&(C>=3)&(BS<3)).sum())}")
m_amt_u = both_all & np.isfinite(V) & (V > 0) & np.isfinite(AMT) & (AMT > 0)
ar_u = (C[m_amt_u]*V[m_amt_u]*100)/AMT[m_amt_u]
print(f"UNIV CfV*100/amt cells={int(m_amt_u.sum())} med={np.median(ar_u):.4f} p10={np.quantile(ar_u,.1):.4f} "
      f"share<0.99={(ar_u<0.99).mean():.4%} share<0.9={(ar_u<0.9).mean():.4%}")

# ---- 现金分红跳变: 隔夜跳空超额质量 (识别法 + 精度上限) ----
gap = np.full_like(C, np.nan); gap[1:] = O[1:]/C[:-1]-1          # Cf口径 (=真实口径, 台阶日除外)
gap_real = np.full_like(C, np.nan); gap_real[1:] = O[1:]/BS[:-1]-1  # 真实价分母 (混用诊断)
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
valid_gap = np.isfinite(gap) & (np.abs(gap) < 0.095)
valid_gap[1:] &= traded[1:] & traded[:-1]
# 剔除台阶日: ratio日变化>0.05%
step_day = np.zeros_like(both_all)
rr = ratio_all[1:]/ratio_all[:-1]-1
step_day[1:] = both_all[1:] & both_all[:-1] & (np.abs(rr) > 5e-4)
valid_gap &= ~step_day
print(f"\nGAP valid_cells={int(valid_gap.sum())} step_days_excluded={int(step_day.sum())} gap==0 share={(gap[valid_gap]==0).mean():.4%}")
def gap_stats(cols, label):
    g = gap[:, cols]; v = valid_gap[:, cols]
    out = {}
    for lab, m in [("May-Jul", (mon>=5)&(mon<=7)), ("Jun-Jul", (mon>=6)&(mon<=7)),
                   ("Aug", mon==8), ("rest", ~((mon>=5)&(mon<=8))), ("Apr", mon==4)]:
        x = g[m][v[m]]; out[lab] = x
        print(f"GAP {label} {lab}: n={len(x)} mean={x.mean():.5%} med={np.median(x):.5%} "
              f"flag[-4,-0.5]%={((x>=-0.04)&(x<=-0.005)).mean():.4%} flag[-2,-0.5]%={((x>=-0.02)&(x<=-0.005)).mean():.4%} "
              f"pos[0.5,2]%={((x>=0.005)&(x<=0.02)).mean():.4%}")
    # 超额均值年化: May-Jul每年交易日数(2021-2026完整年)
    dpy = np.mean([int(((yr==y)&(mon>=5)&(mon<=7)).sum()) for y in range(2021, 2027)])
    dpy_jj = np.mean([int(((yr==y)&(mon>=6)&(mon<=7)).sum()) for y in range(2021, 2027)])
    exc = out["May-Jul"].mean()-out["rest"].mean(); exc_jj = out["Jun-Jul"].mean()-out["rest"].mean()
    exc_aug = out["May-Jul"].mean()-out["Aug"].mean()
    print(f"GAP {label} excess_mean May-Jul-vs-rest={exc:.5%}/day x{dpy:.0f}d/yr={exc*dpy:.4%}/yr ; "
          f"Jun-Jul-vs-rest={exc_jj:.5%}/day x{dpy_jj:.0f}d/yr={exc_jj*dpy_jj:.4%}/yr ; "
          f"May-Jul-vs-Aug={exc_aug:.5%}/day x{dpy:.0f}d/yr={exc_aug*dpy:.4%}/yr (对照组敏感=季节性混杂, 未核实)")
    return out
gap_stats(idx, "20")
gap_stats(np.arange(N), "UNIV")
print("GAP monthly UNIV mean/flag[-4,-0.5]%:")
for m in range(1, 13):
    x = gap[mon==m][valid_gap[mon==m]]
    print(f"  m{m:02d} n={len(x)} mean={x.mean():.5%} flag={((x>=-0.04)&(x<=-0.005)).mean():.4%}")
# 候选旗标精度上限: 假设每股每年1次现金除息(假设, 未核实), May-Jul内真实事件占比
stock_years20 = sum(x['n'] for x in rows)/250
print(f"PRECISION_BOUND 20只 stock_years={stock_years20:.1f} 假设1次除息/年=>期望事件~{stock_years20:.0f}, "
      f"May-Jul股日={int(valid_gap[(mon>=5)&(mon<=7)][:,idx].sum())}, 真实事件占比~{stock_years20/valid_gap[(mon>=5)&(mon<=7)][:,idx].sum():.4%} "
      f"vs 旗标率21.5577% => 即使真实事件全被旗标, precision上限=1.6439/21.5577=7.6% (假设依赖, 未核实)")
# 开盘带混用: Cf分母 vs 真实分母
band_cf = valid_gap & (gap >= -0.04) & (gap <= -0.03)
band_real = np.isfinite(gap_real) & (gap_real >= -0.04) & (gap_real <= -0.03)
band_real[1:] &= traded[1:] & traded[:-1]
print(f"BAND UNIV Cf分母 n={int(band_cf.sum())} 真实分母 n={int(band_real.sum())} "
      f"symdiff={int((band_cf!=band_real).sum())} 台阶日band_cf={int((band_cf&step_day).sum())} "
      f"band率 May-Jul={band_cf[(mon>=5)&(mon<=7)].sum()/valid_gap[(mon>=5)&(mon<=7)].sum():.4%} "
      f"rest={band_cf[~((mon>=5)&(mon<=7))].sum()/valid_gap[~((mon>=5)&(mon<=7))].sum():.4%}")

# ---- 既有 run.py 混用点清单 ----
print("\n== 既有run.py混用点扫描 (helper-0527/*/run.py, 排除387) ==")
files = sorted(f for f in glob.glob(os.path.join(os.path.dirname(HERE), "*", "run.py"))
               if os.path.dirname(f) != HERE)
print(f"files_scanned={len(files)}: {','.join(os.path.basename(os.path.dirname(f)) for f in files)}")
pats = {
 "收益R=Cf[1:]/Cf[:-1]": r"Cf\[1:\]/Cf\[:-1\]",
 "价格门Cf>=3(含t-1)": r"Cf(\[t-1\])?\s*>=\s*3",
 "价格门C[:-1]>=3(382)": r"C\[:-1\]\s*>=\s*3",
 "开盘带O[t]/Cf[t-1]": r"O\[t[^\]]*\]/Cf",
 "amt20=Cf*V": r"Cf\*np\.nan_to_num\(V\)",
 "读close_bs真实价": r"close_bs",
 "终值cumprod(1+Rc)": r"cumprod\(1\+Rc",
 "Hf/Lf同源复权": r"Hf\s*=",
 "rp60/off60用Cf/Hf": r"(rp60|off60)\s*=",
}
for lab, p in pats.items():
    hit = [os.path.basename(os.path.dirname(f)) for f in files
           if re.search(p, open(f, encoding="utf-8", errors="ignore").read())]
    print(f"CODE {lab}: {len(hit)}/{len(files)} {','.join(hit)}")
print("DONE")

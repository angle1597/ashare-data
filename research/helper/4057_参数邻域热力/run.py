#!/usr/bin/env python3
"""4057 参数邻域热力: W4中心格各参数±1档全报不选优. paper only, formal_pass=0.

中心格(4055/3084冻结): t日涨停ret>=9.8%(主板,PIT非ST,close>=3),前2日无涨停,
  rp60<=0.5, t+1开盘gap in [-4%,-3%]买, t+2收盘卖(hold=1), 扣0.5%往返.
邻域档位(事后诊断,不升级、不选优):
  gap_lo {-4.5,-4.0,-3.5}% (步长0.5pp), gap_hi {-3.5,-3.0,-2.5}% (步长0.5pp),
  rp60 {0.4,0.5,0.6} (步长0.1),
  hold {1,2,3}日: 中心hold=1已是T+1最早可卖(t+2), -1档=当日t+1收盘卖不可执行,
  只作诊断单列(HOLD0_DIAG), 不进全因子; 全因子用{1,2,3}=中心/+1/+2.
全因子 3x3x3x3=81格全报(output.txt逐格), 试验计数=81+1诊断格.
终值口径同4055: 单槽篮子复利, 同入场日多笔等权, 占用至卖出日收盘,
  下一入场日须>卖出日, 全期重置1.0; 另报笔数/净均值/胜率(事件口径).
hold>1时数据末端卖出日不存在的候选逐格剔除(有限性过滤), 笔数变化含此效应.
"""
import sys, os, time, pathlib, itertools
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))
import numpy as np
from collections import defaultdict
t0 = time.time(); W = pathlib.Path.home() / "workspace"
d = np.load(W / "18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W / "18w-work/bs_aligned_v2.npz", allow_pickle=True)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
assert days == [str(x)[:10] for x in bs['days']] and syms == [str(s) for s in bs['syms']]
O, C = d['O'].astype(float), d['C'].astype(float)
isST = bs['isST']
main = np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
print(f"DATA T={len(days)} N={len(syms)} {days[0]}..{days[-1]} main_board={int(main.sum())}/{len(syms)}")
print("CENTER ret>=0.098 prev2_no_limit rp60<=0.5 gap[-0.04,-0.03] hold=1 cost=0.005")
print("NEIGHBORHOOD gap_lo[-.045,-.04,-.035] gap_hi[-.035,-.03,-.025] rp60[.4,.5,.6] hold[1,2,3]+hold0_diag")

# ---- 候选池: 涨停+前2日无+主板+非ST+价>=3 (rp/gap/hold留作格参数) ----
ret = np.full_like(C, np.nan); ret[1:] = C[1:] / C[:-1] - 1
limit = ret >= 0.098
pool = []  # (t, entry, idx, rp, gap, {hold: net})
funnel_limit = 0
for t in range(60, len(days) - 2):
    if days[t][:4] < "2021": continue
    cand = np.where(limit[t] & ~limit[t-1] & ~limit[t-2] & main)[0]
    funnel_limit += len(cand)
    if len(cand) == 0: continue
    w = C[t-59:t+1][:, cand]; lo = np.nanmin(w, axis=0); hi = np.nanmax(w, axis=0)
    rp = (C[t, cand] - lo) / np.where(hi > lo, hi - lo, np.nan)
    gap = O[t+1, cand] / C[t, cand] - 1
    ok = (~isST[t, cand]) & (C[t, cand] >= 3) & np.isfinite(O[t+1, cand]) & (O[t+1, cand] > 0) & np.isfinite(rp) & np.isfinite(gap)
    for j in np.where(ok)[0]:
        jj = int(cand[j]); nets = {}
        for h in (0, 1, 2, 3):
            ex = t + 1 + h
            if ex < len(days) and np.isfinite(C[ex, jj]):
                nets[h] = C[ex, jj] / O[t+1, jj] - 1 - 0.005
        if 1 in nets:
            pool.append((t, t+1, jj, float(rp[j]), float(gap[j]), nets))
pool.sort(key=lambda x: (x[1], x[2]))
print(f"POOL limit_cand={funnel_limit} after_ST_price_finite={len(pool)}")

def cell(glo, ghi, rpmax, hold):
    trs = [(x[1], x[5][hold]) for x in pool
           if x[3] <= rpmax and glo <= x[4] <= ghi and hold in x[5]]
    if not trs:
        return dict(n=0, mean=np.nan, med=np.nan, win=np.nan, baskets=0, term=1.0, dd=0.0)
    nets = np.array([v for _, v in trs])
    by_day = defaultdict(list)
    for et, v in trs: by_day[et].append(v)
    eq = peak = 1.0; dd = 0.0; last_exit = -1; baskets = 0
    for et in sorted(by_day):
        if et <= last_exit: continue
        eq *= (1 + float(np.mean(by_day[et]))); baskets += 1; last_exit = et + hold
        peak = max(peak, eq); dd = min(dd, eq / peak - 1)
    return dict(n=len(trs), mean=float(nets.mean()), med=float(np.median(nets)),
                win=float((nets > 0).mean()), baskets=baskets, term=eq, dd=dd)

def fmt(tag, glo, ghi, rpmax, hold, s):
    print(f"{tag} gap[{glo*100:+.1f}%,{ghi*100:+.1f}%] rp<={rpmax:.1f} hold={hold} "
          f"n={s['n']} mean%={s['mean']*100:+.3f} med%={s['med']*100:+.3f} win%={s['win']*100:.1f} "
          f"baskets={s['baskets']} term={s['term']:.4f} dd={s['dd']:.4f}")

# ---- 中心格复现 ----
cen = cell(-0.04, -0.03, 0.5, 1)
fmt("CENTER", -0.04, -0.03, 0.5, 1, cen)
assert cen['n'] == 198, f"replica mismatch n={cen['n']} vs 198"
print("REPLICA_OK n=198")

# ---- 单参数邻域 OAT (其余参数钉中心) ----
print("OAT one-at-a-time, others at center")
for glo in (-0.045, -0.04, -0.035):
    fmt("OAT_gap_lo", glo, -0.03, 0.5, 1, cell(glo, -0.03, 0.5, 1))
for ghi in (-0.035, -0.03, -0.025):
    fmt("OAT_gap_hi", -0.04, ghi, 0.5, 1, cell(-0.04, ghi, 0.5, 1))
for rpmax in (0.4, 0.5, 0.6):
    fmt("OAT_rp60", -0.04, -0.03, rpmax, 1, cell(-0.04, -0.03, rpmax, 1))
for hold in (1, 2, 3):
    fmt("OAT_hold", -0.04, -0.03, 0.5, hold, cell(-0.04, -0.03, 0.5, hold))
fmt("HOLD0_DIAG_NONEXECUTABLE", -0.04, -0.03, 0.5, 0, cell(-0.04, -0.03, 0.5, 0))

# ---- 热力切片1: gap_lo x gap_hi (rp=0.5, hold=1) 终值/笔数 ----
print("HEAT_GAP term (rp=0.5 hold=1) rows=gap_lo cols=gap_hi")
print("HEAT_GAP_HDR gap_lo\\gap_hi -3.5% -3.0% -2.5%")
for glo in (-0.045, -0.04, -0.035):
    row = [cell(glo, ghi, 0.5, 1) for ghi in (-0.035, -0.03, -0.025)]
    print(f"HEAT_GAP {glo*100:+.1f}% " + " ".join(f"{s['term']:.4f}(n={s['n']})" for s in row))

# ---- 热力切片2: rp60 x hold (gap中心) 终值/笔数 ----
print("HEAT_RP_HOLD term (gap[-4%,-3%]) rows=rp60 cols=hold")
print("HEAT_RP_HOLD_HDR rp60\\hold 1 2 3")
for rpmax in (0.4, 0.5, 0.6):
    row = [cell(-0.04, -0.03, rpmax, h) for h in (1, 2, 3)]
    print(f"HEAT_RP_HOLD rp<={rpmax:.1f} " + " ".join(f"{s['term']:.4f}(n={s['n']})" for s in row))

# ---- 全因子81格逐格全报 (不选优, 仅计数汇总分布) ----
print("FULL_FACTORIAL 81 cells")
terms = []
for glo, ghi, rpmax, hold in itertools.product(
        (-0.045, -0.04, -0.035), (-0.035, -0.03, -0.025), (0.4, 0.5, 0.6), (1, 2, 3)):
    s = cell(glo, ghi, rpmax, hold); terms.append(s['term'])
    fmt("CELL", glo, ghi, rpmax, hold, s)
terms = np.array(terms)
print(f"GRID_SUMMARY cells={len(terms)} term>1={int((terms>1).sum())} term<1={int((terms<1).sum())} "
      f"min={terms.min():.4f} p25={np.percentile(terms,25):.4f} median={np.median(terms):.4f} "
      f"p75={np.percentile(terms,75):.4f} max={terms.max():.4f} center={cen['term']:.4f} "
      f"center_rank_desc={int((terms>cen['term']).sum())+1}/{len(terms)}")
print("TRIALS 81 factorial cells + 1 hold0 diagnostic; post-hoc neighborhood, no selection, no upgrade")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")

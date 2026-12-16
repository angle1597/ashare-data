#!/usr/bin/env python3
"""5288 价阈值复权错位量化(续5283): 粗复权价 vs 名义价 <3 格子差异与候选影响, 只审计.
口径(5283/27_rebuild_universe.py):
  面板 C = build5 粗复权价: 相邻成交日 open/prev_close<0.895 且 close/prev_close<0.895
    时把此前全部 OHLC 乘该跳空比 g (前复权式, 末端锚定名义价, 故 C<=名义价恒成立于构造);
    Cf = C 前向填充, 62 elig 与 548/632 build/control 的价>=3 阈值都作用于 Cf.
  名义价 NOM = bs_aligned_v2.close_bs = daily_bs (baostock unadjusted) 收盘价, 同网格对齐;
    NOMf = NOM 前向填充 (与 Cf 同填充方式, 供 t-1 信号日对比).
量化: (1) 成交行四格 adj<3/nom>=3 (A: 冻结口径误排) 与 adj>=3/nom<3 (B: 误纳),
  行数/占比/逐年/涉及股票数/价段分布; (2) 62 elig+候选 mask 在 Cf>=3 (冻结) vs
  NOMf>=3 (反事实审计, 分位宇宙随之重算) 下的格子/候选/爆发日差异;
  (3) 548/632 build lowprice 跳过与可买事件在两口径下的差异 (其余冻结全同).
不改冻结阈值、不选优、不跑反事实终值、不报过线; formal_pass=0.
依赖 ~/workspace/18w-work/data/cache_full5_v2.npz + bs_aligned_v2.npz
 + 18w-work/548_qturn_lowcold.py + 632_bidincseq_lowcold.py (只exec至build定义前)."""
import os
import numpy as np
W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); NOM = bs["close_bs"].astype(float)
T, N = C.shape
main = np.array([s[-6:][:3] in ("600", "601", "603", "605", "000", "001", "002", "003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy(); NOMf = NOM.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
    NOMf[t] = np.where(np.isfinite(NOMf[t]), NOMf[t], NOMf[t-1])
s0 = days.index(next(x for x in days if x >= "2021-01-04"))
e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"panel T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} window={days[s0]}..{days[e0]}")
print("FIELD adj=C/Cf crude-adjusted (build5 open-gap<0.895 back-scale prior OHLC); nominal=close_bs (baostock unadjusted)")

# ---------- (1) row-level four cells ----------
both = traded & np.isfinite(NOM) & (NOM > 0) & main
print(f"FUNNEL cells_total={T*N} traded_main={int((traded & main).sum())} "
      f"traded_main_nominal_missing={int((traded & main & ~np.isfinite(NOM)).sum())} "
      f"nominal_finite_not_traded={int((np.isfinite(NOM) & ~traded & main).sum())} both={int(both.sum())}")
ratio = np.where(both, C/np.where(NOM == 0, np.nan, NOM), np.nan)
print(f"ratio adj/nominal: max={np.nanmax(ratio):.6f} p50={np.nanpercentile(ratio,50):.4f} "
      f"share<0.999={float(np.nanmean(ratio[both] < 0.999)):.4f} share>1.001={float(np.nanmean(ratio[both] > 1.001)):.6f}")

def cells(rows, lab):
    b = both[rows]; a = C[rows]; n = NOM[rows]
    A = b & (a < 3) & (n >= 3); B = b & (a >= 3) & (n < 3)
    LL = b & (a < 3) & (n < 3); HH = b & (a >= 3) & (n >= 3)
    tot = int(b.sum())
    print(f"[{lab}] rows={tot} A_adj<3&nom>=3={int(A.sum())} ({A.sum()/tot:.4%}) "
          f"B_adj>=3&nom<3={int(B.sum())} ({B.sum()/tot:.4%}) both<3={int(LL.sum())} ({LL.sum()/tot:.4%}) "
          f"both>=3={int(HH.sum())} ({HH.sum()/tot:.4%}) adj<3={int((A|LL).sum())} nom<3={int((B|LL).sum())} "
          f"A_share_of_adj<3={A.sum()/max((A|LL).sum(),1):.4f} A_stocks={int((A.sum(0) > 0).sum())} "
          f"B_stocks={int((B.sum(0) > 0).sum())} LL_stocks={int((LL.sum(0) > 0).sum())}")
    return A, B, LL

cells(slice(None), "ALL 2020-09-28..2026-12-08")
A, B, LL = cells(slice(s0, e0+1), "WINDOW 2021-01-04..2026-11-30")
for y in range(2020, 2027):
    rows = [t for t, x in enumerate(days) if x.startswith(str(y))]
    cells(rows, f"YEAR {y} {days[rows[0]]}..{days[rows[-1]]}")
# A-cell price bands (window)
aw = A; nomA = NOM[s0:e0+1][aw]; adjA = C[s0:e0+1][aw]
print(f"[A bands window] nominal 3-5={int(((nomA>=3)&(nomA<5)).sum())} 5-10={int(((nomA>=5)&(nomA<10)).sum())} "
      f">=10={int((nomA>=10).sum())} nominal_med={np.median(nomA):.4f} adj_med={np.median(adjA):.4f} "
      f"adj 2-3={int(((adjA>=2)&(adjA<3)).sum())} 1-2={int(((adjA>=1)&(adjA<2)).sum())} <1={int((adjA<1).sum())} "
      f"isST_share={float(ISST[s0:e0+1][aw].mean()):.4f}")
llw = LL
print(f"[both<3 window] nominal_med={np.median(NOM[s0:e0+1][llw]):.4f} adj_med={np.median(C[s0:e0+1][llw]):.4f} "
      f"isST_share={float(ISST[s0:e0+1][llw].mean()):.4f}")
# ffill variant (signal-day Cf vs NOMf, all main cells in window)
b2 = main & np.isfinite(Cf[s0:e0+1]) & np.isfinite(NOMf[s0:e0+1])
A2 = b2 & (Cf[s0:e0+1] < 3) & (NOMf[s0:e0+1] >= 3); B2 = b2 & (Cf[s0:e0+1] >= 3) & (NOMf[s0:e0+1] < 3)
print(f"[FFILL window] cells={int(b2.sum())} A={int(A2.sum())} ({A2.sum()/b2.sum():.4%}) B={int(B2.sum())}")

# ---------- (2) 62 elig / candidate mask ----------
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61); AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
Hf = np.where(np.isfinite(H), H, Cf)
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
base = main & traded & (nhist >= 120) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
elig_adj = base & (Cf >= 3)
elig_nom = base & (NOMf >= 3)   # counterfactual audit only; nominal missing/ffill as NOMf
def pct(x, elig):
    Pp = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); Pp[t, idx] = (o+0.5)/len(idx)
    return Pp
def mask_of(elig):
    return elig & (pct(r20, elig) > 0.6) & (pct(amt20, elig) <= 0.2) & (pct(off60, elig) <= 0.2)
mask_adj, mask_nom = mask_of(elig_adj), mask_of(elig_nom)
sl = slice(s0-1, e0-1)  # signal days t-1 for entry s0..e0-1 (5283 funnel convention)
for lab, el, mk in [("adj Cf>=3 (frozen)", elig_adj, mask_adj), ("nominal NOMf>=3 (counterfactual)", elig_nom, mask_nom)]:
    cand_day = mk[sl].sum(1); burst = int((cand_day > 20).sum())
    cand_nb = int(cand_day[cand_day <= 20].sum())
    entry = 0
    for t in range(s0, e0):
        if mk[t-1].sum() > 20: continue
        entry += int((mk[t-1] & traded[t] & ~luS[t] & el[t]).sum())
    print(f"[62 {lab}] elig_cells_sigwindow={int(el[sl].sum())} cand_tot={int(mk[sl].sum())} "
          f"burst_days={burst}/{len(cand_day)} cand_nonburst={cand_nb} cand_entry_elig={entry}")
ea, en = elig_adj[sl], elig_nom[sl]; ma, mn = mask_adj[sl], mask_nom[sl]
print(f"[62 diff] elig_nom_only={int((en & ~ea).sum())} elig_adj_only={int((ea & ~en).sum())} "
      f"cand_both={int((ma & mn).sum())} cand_nom_only={int((mn & ~ma).sum())} cand_adj_only={int((ma & ~mn).sum())} "
      f"cand_nom_only_stocks={int(((mn & ~ma).sum(0) > 0).sum())}")
# of elig_nom_only, how many pass the three pct gates under nominal universe (i.e. in mask_nom)
print(f"[62 diff] elig_nom_only_in_nom_mask={int((en & ~ea & mn).sum())} "
      f"base_cells_adj<3&nom>=3={int((base[sl] & (Cf[sl] < 3) & (NOMf[sl] >= 3)).sum())} "
      f"base_cells_adj>=3&nom<3={int((base[sl] & (Cf[sl] >= 3) & (NOMf[sl] < 3)).sum())}")

# ---------- (3) 548 / 632 build lowprice ----------
for name, path, expect_n, expect_low in [
        ('548 qturn-lowcold', f'{W}/548_qturn_lowcold.py', 153, 17),
        ('632 bidincseq-lowcold', f'{W}/632_bidincseq_lowcold.py', 35, 8)]:
    src = open(path).read(); cut = src.index('out=dict(funnel=funnel')
    gg = {}; exec(src[:cut], gg)
    sig, sig_days, O_, Cf_, isST_, defer = gg['sig'], gg['sig_days'], gg['O'], gg['Cf'], gg['isST'], gg['defer']
    CAP, syms_, days_ = gg['CAP'], gg['syms'], gg['days']
    assert syms_ == syms and days_ == days
    def build(price_mat, hold=5):
        by = {}; sk = dict(no_open=0, st_en=0, sealed=0, lot0=0, exit_void=0, lowprice=0)
        for t in sig_days:
            en = t; ex_tgt = en+hold-1
            if ex_tgt >= T: continue
            sel = np.where(sig[t])[0]
            if len(sel) == 0: continue
            ex_all, ok = defer(np.full(N, ex_tgt, dtype=np.int32)); lst = []
            for i in sel:
                oo = O_[en, i]
                if not np.isfinite(oo) or oo <= 0: sk['no_open'] += 1; continue
                if isST_[en, i]: sk['st_en'] += 1; continue
                if price_mat[t-1, i] < 3: sk['lowprice'] += 1; continue
                if oo >= 1.095*Cf_[t-1, i]: sk['sealed'] += 1; continue
                sh = int(CAP//(oo*100))*100
                if sh <= 0: sk['lot0'] += 1; continue
                if not ok[i]: sk['exit_void'] += 1; continue
                lst.append((int(en), int(i)))
            if lst: by[t] = lst
        return by, sk
    by_a, sk_a = build(Cf_); by_n, sk_n = build(NOMf)
    ev_a = {x for v in by_a.values() for x in v}; ev_n = {x for v in by_n.values() for x in v}
    assert len(ev_a) == expect_n and sk_a['lowprice'] == expect_low, (name, len(ev_a), sk_a)
    # signal-event mismatch cells at t-1 (before other skips)
    sigA = sigB = sigLL = 0
    for t in sig_days:
        sel = np.where(sig[t])[0]
        a_, n_ = Cf_[t-1, sel], NOMf[t-1, sel]
        sigA += int(((a_ < 3) & (n_ >= 3)).sum()); sigB += int(((a_ >= 3) & (n_ < 3)).sum())
        sigLL += int(((a_ < 3) & (n_ < 3)).sum())
    # control-pool size (elig cells summed over sig days, 5283 control definition)
    def ctrl_cells(price_mat):
        tot = 0
        for t in sig_days:
            if t+4 >= T: continue
            elig = np.where(np.isfinite(O_[t]) & (O_[t] > 0) & ~isST_[t]
                            & (price_mat[t-1] >= 3) & (O_[t] < 1.095*Cf_[t-1]))[0]
            ex_all, ok = defer(np.full(N, t+4, dtype=np.int32)); tot += int(ok[elig].sum())
        return tot
    print(f"[{name}] signal={int(sig.sum())} sig_cells_A_adj<3&nom>=3={sigA} B={sigB} both<3={sigLL} "
          f"buyable_adj={len(ev_a)} days={len(by_a)} skips_adj={sk_a}")
    for t in sig_days:
        for i in np.where(sig[t])[0]:
            if Cf_[t-1, i] < 3 <= NOMf[t-1, i]:
                print(f"[{name}] A-cell signal {days_[t]} {syms_[i]} adj={Cf_[t-1,i]:.4f} nom={NOMf[t-1,i]:.4f} "
                      f"isST_en={bool(isST_[t,i])} open={O_[t,i]:.4f}")
    print(f"[{name}] buyable_nominal={len(ev_n)} days={len(by_n)} skips_nominal={sk_n} "
          f"ev_both={len(ev_a & ev_n)} ev_nom_only={len(ev_n-ev_a)} ev_adj_only={len(ev_a-ev_n)} "
          f"control_cells_adj={ctrl_cells(Cf_)} control_cells_nominal={ctrl_cells(NOMf)}")

print("NOTE counterfactual nominal>=3 is audit-only: no terminal rerun, no threshold change, no selection")
print("formal_pass=0 (adjustment-misalignment audit only, freeze unchanged, no split-half, no pass report)")
print("rolling_OOS=UNVERIFIED(not run in this item; no true OOS, paper 0/30)")

#!/usr/bin/env python3
"""5348 价格>=3元过滤效果: 无过滤(thr=0) vs 冻结>=3 对比, 三主线62/548/632. 只记录事实.
冻结定义中价>=3过滤逐线定位:
 62 (5200引擎链,3071/5017爆发日版): elig=main&traded&(nhist>=120)&(Cf>=3)&(~ISST)
   &(bad60==0)&finite(r20)&finite(off60)&(amt20>0); elig同时是r20/amt20/off60
   横截面分位的宇宙、候选mask底座、入场日合格检查. 改阈值=>三处同改、分位重算
   (这是冻结结构本身的交互, 不另设"只改候选不改宇宙"的变体).
 548/632 (冻结脚本build(5)): 信号/低冷不含价过滤; build内 Cf[t-1]<3 记lowprice跳过,
   control池 elig 含 Cf[t-1]>=3. 改阈值=>build与control同改, 其余(信号/低冷/封板/
   整手/顺延/持5日/30种子basket)全冻结.
事前格(写死): 价阈值=[0(无过滤),3(冻结)]元, 每线2格(冻结复现+新增1格/线,三线共6格/新增3格; 历史累计试次未核实; 5283已跑2/5邻域,本项只补无过滤端). 成本0.25/0.5/1%(主判0.5%).
*ST/面值交互明示: PIT isST已逐日剔除当下ST, 价过滤是事前缓冲而非ST过滤本身;
 且Cf为粗复权价(精确复权未核实), 阈值作用于复权价, 与名义价/面值退市口径错位,
 故无过滤格放进的是"复权价<3元且当下非ST"段(含<2元), 不能读作面值风险已被定价/已排除;
 本项只描述各价段候选数与入选后20日内转isST占比(描述性, 不选优).
只审计加/不加过滤: 不选优、不改冻结、不报过线; 五线即便全过也只写文件、须代码末位奇偶
分半(本项不跑分半, 随机增量/重抽线62未跑、548/632重抽未跑), formal_pass=0.
依赖 ~/workspace/18w-work/data/cache_full5_v2.npz + bs_aligned_v2.npz
 + 18w-work/548_qturn_lowcold.py + 632_bidincseq_lowcold.py(只exec至build/control/basket定义)."""
import os, datetime as dt
from collections import defaultdict
import numpy as np
W = os.path.expanduser("~/workspace/18w-work")
COSTS = [0.0025, 0.005, 0.01]
THRS = [0.0, 3.0]
print("PREREG GRID price_thr_yuan=[0=nofilter,3=frozen] trials=2/line x3 lines=6 (3=frozen replica, 1 new/line); 5283 already did 2/5")
print("PRICE FIELD: Cf coarse-adjusted close (exact adjustment unverified); threshold on adjusted price, NOT nominal/par value")

# ================= 62 =================
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); T, N = C.shape
print(f"panel T={T} N={N} {days[0]}..{days[-1]} window 2021-01-04..2026-11-30")
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61); AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
s0 = days.index(next(x for x in days if x >= "2021-01-04"))
e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")

def elig_of(thr):
    return main & traded & (nhist >= 120) & (Cf >= thr) & (~ISST) & (bad60 == 0) \
        & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, elig):
    Pp = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); Pp[t, idx] = (o+0.5)/len(idx)
    return Pp
def run62(mask, elig, start="2021-01-04", end="2026-11-30", nsim=30, curve=False):
    s = days.index(next(x for x in days if x >= start)); e = max(i for i, x in enumerate(days) if x <= end)
    cands = [None]*T; burst = sigdays = cand_tot = cand_nb = cand_entry = 0
    for t in range(s, e):
        sigdays += 1; nc = int(mask[t-1].sum()); cand_tot += nc
        if nc > 20: burst += 1; continue
        cand_nb += nc
        idx = np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
        cand_entry += len(idx)
        if len(idx): cands[t] = idx
    fin = np.zeros((nsim, 3)); mdd = np.zeros((nsim, 3)); ntr = np.zeros(nsim); curves = []
    for k in range(nsim):
        rng = np.random.default_rng(k); cap = np.full((8, 3), 1/8); hold = [-1]*8; ent = [0]*8; exd = [0]*8
        eq = np.zeros((e-s+1, 3)); ntl = 0
        for t in range(s, e+1):
            for j in range(8):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e):
                    r = P[t, i]/P[ent[j], i]-1; cap[j] *= (1+r-np.array(COSTS)); hold[j] = -1; ntl += 1
            if t < e and cands[t] is not None:
                free = [j for j in range(8) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0); cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick): hold[j] = int(i); ent[j] = t; exd[j] = t+10
            v = cap.copy()
            for j in range(8):
                i = hold[j]
                if i >= 0: v[j] = cap[j]*P[t, i]/P[ent[j], i]
            eq[t-s] = v.sum(0)
        fin[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[k] = (eq/pk-1).min(0); ntr[k] = ntl
        if curve: curves.append(eq)
    return dict(fin=fin, mdd=mdd, ntr=ntr, burst=burst, sigdays=sigdays, s=s, e=e,
                cand_tot=cand_tot, cand_nb=cand_nb, cand_entry=cand_entry,
                curves=np.array(curves) if curve else None)

rows62 = {}
for thr in THRS:
    elig = elig_of(thr)
    mask = elig & (pct(r20, elig) > 0.6) & (pct(amt20, elig) <= 0.2) & (pct(off60, elig) <= 0.2)
    o = run62(mask, elig, curve=(thr == 3.0))
    seg1 = run62(mask, elig, end="2023-12-29"); seg2 = run62(mask, elig, start="2024-01-02")
    rows62[thr] = (o, seg1, seg2, mask, elig)
    f = o['fin'][:, 1]
    # descriptive price-band split of signal-day candidates (window, pre-burst) + ST-turn within 20d
    band = {}
    for lo, hi, lab in [(0, 2, "<2"), (2, 3, "2-3"), (3, 5, "3-5"), (5, 1e9, "5+")]:
        sel = mask[s0-1:e0] & (Cf[s0-1:e0] >= lo) & (Cf[s0-1:e0] < hi)
        tt, ii = np.where(sel); tt = tt + s0 - 1
        st20 = np.array([ISST[t+1:min(t+21, T), i].any() for t, i in zip(tt, ii)]) if len(tt) else np.array([])
        band[lab] = (len(tt), float(st20.mean()) if len(tt) else float('nan'))
    print(f"[62 GRID thr={thr:.0f}] funnel sigdays={o['sigdays']} cand_tot={o['cand_tot']} burst_days={o['burst']} "
          f"cand_nonburst={o['cand_nb']} cand_entry_elig={o['cand_entry']} "
          f"cand_per_nonburst_day={o['cand_nb']/max(o['sigdays']-o['burst'],1):.2f} trades_med={np.median(o['ntr']):.0f}")
    print(f"  cost0.25/0.5/1% med={np.median(o['fin'][:,0]):.4f}/{np.median(f):.4f}/{np.median(o['fin'][:,2]):.4f} "
          f"p10@0.5%={np.percentile(f,10):.4f} p90@0.5%={np.percentile(f,90):.4f} mdd_med@0.5%={np.median(o['mdd'][:,1]):.4f} "
          f"seg21-23@0.5%={np.median(seg1['fin'][:,1]):.4f} seg24-26@0.5%={np.median(seg2['fin'][:,1]):.4f} "
          f"seeds_below1@0.5%={int((f<1).sum())}/30")
    print("  cand_price_band(pre-burst,signal-day Cf): " +
          " ".join(f"{lab}:n={band[lab][0]},isST_within20d={band[lab][1]:.4f}" for lab in ["<2", "2-3", "3-5", "5+"]))
o, seg1, seg2, mask3, elig3 = rows62[3.0]
base_med = float(np.median(o['fin'][:, 1]))
print(f"[62 REPLICA thr=3] cost0.50% med={base_med:.4f} target3071/5017/5200=2.7307 diff={base_med-2.7307:+.6f}")
assert abs(base_med-2.7307) < 5e-4, "62 replica fail, stop"
for y in range(2021, 2027):
    oo = run62(mask3, elig3, start=f"{y}-01-01", end=min(f"{y}-12-31", "2026-11-30"))
    print(f"[62 CENTER YEAR {y}] " + " ".join(f"cost{c*100:.2f}% med={np.median(oo['fin'][:,ci]):.4f}" for ci, c in enumerate(COSTS)))
print("[62 CENTER] mdd_med " + " ".join(f"cost{c*100:.2f}%={np.median(o['mdd'][:,ci]):.4f}" for ci, c in enumerate(COSTS)))
cur = np.median(o['curves'][:, :, 1], axis=0); dd = days[o['s']:o['e']+1]
lr = np.diff(np.log(cur)); br = mret[o['s']+1:o['e']+1]; wk = {}
for i, x in enumerate(dd[1:]):
    key = dt.date.fromisoformat(x).isocalendar()[:2]; wk.setdefault(key, [0.0, 0.0])
    wk[key][0] += lr[i]; wk[key][1] += br[i]
a = np.array([wk[k][0] for k in sorted(wk)]); b = np.array([wk[k][1] for k in sorted(wk)])
ex = a-b
print(f"[62 CENTER WEEKLY] cost0.50% n={len(ex)} excess_mean={ex.mean():.6f} t={ex.mean()/(ex.std(ddof=1)/np.sqrt(len(ex))):.4f} (vs mainboard EQW proxy, median curve)")

# ================= 548 / 632 =================
def mdd_of(curve):
    curve = np.asarray(curve, float); pk = np.maximum.accumulate(curve)
    return float((curve/pk-1).min())

for name, path, expect_n, expect_med, expect_seg in [
        ('548 qturn-lowcold', f'{W}/548_qturn_lowcold.py', 153, 1.9259, (1.3065, 1.4433)),
        ('632 bidincseq-lowcold', f'{W}/632_bidincseq_lowcold.py', 35, 1.5274, (1.1941, 1.2830))]:
    src = open(path).read(); cut = src.index('out=dict(funnel=funnel')
    gg = {}; exec(src[:cut], gg)
    sig, sig_days, O_, Cf_, isST_, defer = gg['sig'], gg['sig_days'], gg['O'], gg['Cf'], gg['isST'], gg['defer']
    CAP, basket, yrs, syms_, days_ = gg['CAP'], gg['basket'], gg['yrs'], gg['syms'], gg['days']
    s_idx, e_idx = gg['s'], gg['e']
    print(f"[{name}] funnel={gg['funnel']}")

    def build_thr(thr, hold=5):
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
                if Cf_[t-1, i] < thr: sk['lowprice'] += 1; continue
                if oo >= 1.095*Cf_[t-1, i]: sk['sealed'] += 1; continue
                sh = int(CAP//(oo*100))*100
                if sh <= 0: sk['lot0'] += 1; continue
                if not ok[i]: sk['exit_void'] += 1; continue
                lst.append(dict(en=int(en), ex=int(ex_all[i]), i=int(i), sym=syms_[i],
                                f=float(sh*oo/CAP), r=float(C[ex_all[i], i]/oo-1),
                                yr=int(yrs[t]), date=days_[t]))
            if lst: by[t] = lst
        return by, sk

    def control_thr(thr, hold=5):
        by = {}
        for t in sig_days:
            en = t; ex_tgt = en+hold-1
            if ex_tgt >= T: continue
            elig = np.where(np.isfinite(O_[en]) & (O_[en] > 0) & ~isST_[en]
                            & (Cf_[t-1] >= thr) & (O_[en] < 1.095*Cf_[t-1]))[0]
            ex_all, ok = defer(np.full(N, ex_tgt, dtype=np.int32)); elig = elig[ok[elig]]
            lst = []
            for i in elig:
                oo = O_[en, i]; sh = int(CAP//(oo*100))*100
                if sh <= 0: continue
                lst.append(dict(en=int(en), ex=int(ex_all[i]), i=int(i), sym=syms_[i],
                                f=float(sh*oo/CAP), r=float(C[ex_all[i], i]/oo-1),
                                yr=int(yrs[t]), date=days_[t]))
            if lst: by[t] = lst
        return by

    def prod_med(trades_list, cost):
        vals = []
        for trs in trades_list:
            v = 1.0
            for x in trs: v *= 1 + x['f']*(x['r']-cost)
            vals.append(v)
        return float(np.median(vals)), float(np.percentile(vals, 10)), float(np.percentile(vals, 90))

    for thr in THRS:
        by, sk = build_thr(thr)
        ev = [x for v in by.values() for x in v]
        runs = [basket(by, sd) for sd in range(30)]
        meds = [prod_med([r['trades'] for r in runs], c) for c in COSTS]
        segs = []
        for mm in (lambda y: y <= 2023, lambda y: y >= 2024):
            vals = [float(np.prod([1+x['f']*(x['r']-0.005) for x in r['trades'] if mm(x['yr'])]))
                    if any(mm(x['yr']) for x in r['trades']) else np.nan for r in runs]
            segs.append(float(np.nanmedian(vals)))
        ctrl_by = control_thr(thr)
        cruns = [basket(ctrl_by, 1000+sd) for sd in range(30)]
        cmed = float(np.median([r['terminal'] for r in cruns]))
        # daily mark-to-market MDD @0.5% (5273 method)
        curves = []
        for r in runs:
            eq = np.ones(e_idx-s_idx+1); cap = 1.0; pos = s_idx
            for x in r['trades']:
                en, exx, i = x['en'], x['ex'], x['i']
                eq[pos-s_idx:en-s_idx] = cap
                for t in range(en, exx):
                    eq[t-s_idx] = cap*(1 + x['f']*(Cf_[t, i]/O_[en, i]-1))
                cap *= 1 + x['f']*(x['r']-0.005); eq[exx-s_idx] = cap; pos = exx+1
            eq[pos-s_idx:] = cap; curves.append(eq)
        curves = np.array(curves)
        assert np.allclose(curves[:, -1], [r['terminal'] for r in runs], atol=1e-9)
        mdds = np.array([mdd_of(c) for c in curves])
        band = {}
        for lo, hi, lab in [(0, 2, "<2"), (2, 3, "2-3"), (3, 5, "3-5"), (5, 1e9, "5+")]:
            sel_ev = [x for x in ev if lo <= Cf_[x['en']-1, x['i']] < hi]
            st20 = [isST_[x['en']:min(x['en']+20, T), x['i']].any() for x in sel_ev]
            band[lab] = (len(sel_ev), float(np.mean(st20)) if st20 else float('nan'))
        print(f"[{name} GRID thr={thr:.0f}] funnel signal={int(sig.sum())} buyable_events={len(ev)} days={len(by)} "
              f"skips={sk} taken_med={np.median([len(r['trades']) for r in runs]):.0f}")
        print(f"  cost0.25/0.5/1% med={meds[0][0]:.4f}/{meds[1][0]:.4f}/{meds[2][0]:.4f} "
              f"p10@0.5%={meds[1][1]:.4f} p90@0.5%={meds[1][2]:.4f} mdd_daily_med@0.5%={np.median(mdds):.4f} "
              f"seg21-23@0.5%={segs[0]:.4f} seg24-26@0.5%={segs[1]:.4f} "
              f"control_random_med@0.5%={cmed:.4f} increment={meds[1][0]-cmed:+.4f}")
        print("  event_price_band(Cf[t-1]): " +
              " ".join(f"{lab}:n={band[lab][0]},isST_within20d={band[lab][1]:.4f}" for lab in ["<2", "2-3", "3-5", "5+"]))
        if thr == 3.0:
            assert len(ev) == expect_n, f"{name} events {len(ev)} != {expect_n}"
            assert abs(meds[1][0]-expect_med) < 5e-4, f"{name} replica {meds[1][0]} vs {expect_med}"
            assert abs(segs[0]-expect_seg[0]) < 5e-4 and abs(segs[1]-expect_seg[1]) < 5e-4, f"{name} seg replica"
            print(f"[{name} REPLICA thr=3] events={len(ev)} med@0.5%={meds[1][0]:.4f} target={expect_med} "
                  f"seg={segs[0]:.4f}/{segs[1]:.4f} target={expect_seg[0]}/{expect_seg[1]}")
            wk2 = defaultdict(list)
            for x in ev:
                wk2[dt.date.fromisoformat(x['date']).isocalendar()[:2]].append(x['r']-0.005)
            wseries = np.array([np.mean(wk2[k]) for k in sorted(wk2)])
            print(f"[{name} CENTER WEEKLY] event_weeks={len(wseries)} weekly_t={wseries.mean()/(wseries.std(ddof=1)/np.sqrt(len(wseries))):+.4f}")
            for y in range(2021, 2027):
                taken_y = [[x for x in r['trades'] if x['yr'] == y] for r in runs]
                ymeds = [prod_med(taken_y, c)[0] for c in COSTS]
                print(f"[{name} CENTER YEAR {y}] events={len([x for x in ev if x['yr']==y])} "
                      f"taken_med={np.median([len(t) for t in taken_y]):.0f} "
                      f"med@0.25/0.5/1%={ymeds[0]:.4f}/{ymeds[1]:.4f}/{ymeds[2]:.4f}")

print("TRIALS: grid=2/line (0=nofilter new, 3=frozen replica), 6 cells total, 3 new; cumulative historical trials unverified")
print("CONTROL: 62 random-increment not rerun (unverified here); 548/632 random control rerun per grid above, diff_t unverified; resample/bootstrap line not run")
print("formal_pass=0 (price>=3 filter on/off audit only, no selection, freeze unchanged, no split-half, no pass report)")
print("rolling_OOS=UNVERIFIED(not run in this item; no true OOS, paper 0/30)")

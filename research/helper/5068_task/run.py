#!/usr/bin/env python3
"""5068 ST摘帽/戴帽边界日样本核对。

数据源(5066_task/run.py引用):
  ~/workspace/18w-work/data/cache_full5_9y.npz (O/C/H/L/V, 2018-01-02..2026-12-08)
  ~/workspace/18w-work/bs_aligned_9y.npz       (时点 isST, days/syms断言一致)
口径:
- 翻转事件 t>=1 且 isST[t]!=isST[t-1]; 戴帽 F->T, 摘帽 T->F。样本首日ST不算翻转。
- 收益只用两端均有限的原始(粗调)收盘比, 不前向填充: 停牌跨越的窗口自动缺失并计数,
  避免把停牌期累计收益记到边界日。|R|>0.25 单日记坏值/无涨跌幅复牌候选, 单独计数不删事件。
- 涨跌停核对(主板): 当日状态决定幅度。非ST=10%; ST在2026-07-06前=5%, 自该日起=10%
  (任务给定规则, 本脚本只核对数据是否与之相符)。贴板=|R|>=幅度-0.003(容价格最小变动/粗调);
  超板=|R|>幅度+0.005。另给非翻转ST日/非ST日基线超板率作噪声校准。
- 前后收益: 前5日=C[t-1]/C[t-6]-1, 前10日=C[t-1]/C[t-11]-1, 当日=C[t]/C[t-1]-1,
  后1/5/10日=C[t+k]/C[t]-1。均为描述性事件研究, 非可执行策略(T+1/停牌/封板未建模)。
formal_pass=0(样本核对, 非策略过线判定)。
"""
import hashlib, json, os
from collections import Counter
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
P1 = os.path.expanduser("~/workspace/18w-work/data/cache_full5_9y.npz")
P2 = os.path.expanduser("~/workspace/18w-work/bs_aligned_9y.npz")
CUT = "2026-07-06"  # ST涨跌停5%->10%生效日(任务给定)

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()

print("SHA cache_full5_9y", sha(P1))
print("SHA bs_aligned_9y ", sha(P2))
d = np.load(P1); b = np.load(P2)
C = d["C"].astype(float); days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
ISST = b["isST"].astype(bool)
assert b["days"].tolist() == days and b["syms"].tolist() == syms
T, N = C.shape
print(f"shape=({T},{N}) days {days[0]}..{days[-1]} CUT={CUT} cut_idx={[i for i,x in enumerate(days) if x>=CUT][0]} ({[x for x in days if x>=CUT][0]})")
main = np.array([x[-6:][:3] in ("600","601","603","605","000","001","002","003") for x in syms])
print("mainboard prefix pass", int(main.sum()), "/", N)
fin = np.isfinite(C)
print(f"finite C cells={int(fin.sum())} ST stock-days={int(ISST.sum())} ST&finite={int((ISST&fin).sum())} "
      f"first-day ST={int(ISST[0].sum())} last-day ST={int(ISST[-1].sum())}")

# ---- flips ----
flip = np.zeros_like(ISST); flip[1:] = ISST[1:] != ISST[:-1]
dai = np.zeros_like(ISST); dai[1:] = ~ISST[:-1] & ISST[1:]
zhai = np.zeros_like(ISST); zhai[1:] = ISST[:-1] & ~ISST[1:]
events = {}  # name -> (t array, j array)
for name, m in (("dai", dai), ("zhai", zhai)):
    t, j = np.where(m); events[name] = (t, j)
    yrs = Counter(days[x][:4] for x in t)
    print(f"\n{name}: events={len(t)} distinct_stocks={len(set(j.tolist()))} "
          f"per_stock_max={max(Counter(j.tolist()).values()) if len(t) else 0}")
    print(f"  by_year=" + " ".join(f"{y}:{yrs.get(y,0)}" for y in sorted(set(x[:4] for x in days))))
    print(f"  by_month=" + " ".join(f"{m:02d}:{c}" for m, c in sorted(Counter(int(days[x][5:7]) for x in t).items())))
    top = Counter(days[x] for x in t).most_common(5)
    print(f"  top_dates={top}")
    both = fin[t, j] & fin[t-1, j]
    print(f"  C[t]&C[t-1] finite={int(both.sum())} ({both.mean():.1%}) missing_day0={int((~fin[t,j]).sum())} missing_prev={int((~fin[t-1,j]).sum())}")
    # gap: trading days since prev finite close before t
    gaps = []
    for tt, jj in zip(t.tolist(), j.tolist()):
        prev = np.where(fin[:tt, jj])[0]
        gaps.append(tt - prev[-1] if len(prev) else -1)
    gaps = np.array(gaps)
    print(f"  gap_since_prev_finite: =1:{int((gaps==1).sum())} 2-5:{int(((gaps>=2)&(gaps<=5)).sum())} "
          f"6-20:{int(((gaps>=6)&(gaps<=20)).sum())} >20:{int((gaps>20).sum())} none:{int((gaps<0).sum())}")
    # flip back within k trading days (same stock, opposite flip)
    opp = zhai if name == "dai" else dai
    for k in (5, 20):
        back = sum(1 for tt, jj in zip(t.tolist(), j.tolist()) if opp[tt+1:min(T, tt+k+1), jj].any())
        print(f"  flip_back_within_{k}d={back}")

# ST spells (contiguous isST runs; left/right censored flagged)
spells = []
for j in range(N):
    col = ISST[:, j]; dd = np.diff(np.concatenate(([0], col.view(np.int8), [0])))
    for s, e in zip(np.where(dd == 1)[0], np.where(dd == -1)[0]):
        spells.append((int(e - s), bool(s == 0), bool(e == T)))
lens = np.array([s[0] for s in spells])
print(f"\nST spells={len(spells)} left_censored={sum(s[1] for s in spells)} right_censored={sum(s[2] for s in spells)}")
print(f"  spell_len(trading days) median={np.median(lens):.0f} p10={np.percentile(lens,10):.0f} p90={np.percentile(lens,90):.0f} "
      f"<=5:{int((lens<=5).sum())} <=20:{int((lens<=20).sum())} >250:{int((lens>250).sum())}")

# ---- returns around flips ----
def ret(t, j, a, bb):
    """C[t+a]/C[t+bb]-1, endpoints in-range & finite else nan."""
    out = np.full(len(t), np.nan)
    ok = (t + a >= 0) & (t + a < T) & (t + bb >= 0) & (t + bb < T)
    idx = np.where(ok)[0]
    va, vb = C[t[idx] + a, j[idx]], C[t[idx] + bb, j[idx]]
    good = np.isfinite(va) & np.isfinite(vb) & (vb > 0)
    out[idx[good]] = va[good] / vb[good] - 1
    return out

def stats(x):
    x = x[np.isfinite(x)]
    if len(x) == 0: return dict(n=0)
    return dict(n=int(len(x)), mean=float(x.mean()), median=float(np.median(x)),
                p10=float(np.percentile(x, 10)), p90=float(np.percentile(x, 90)),
                sd=float(x.std(ddof=1)) if len(x) > 1 else 0.0,
                pos=float((x > 0).mean()), min=float(x.min()), max=float(x.max()))

WINDOWS = [("pre10", -1, -11), ("pre5", -1, -6), ("day_m1", -1, -2), ("day0", 0, -1),
           ("day_p1", 1, 0), ("fwd5", 5, 0), ("fwd10", 10, 0)]
res = {}
for name, (t, j) in events.items():
    res[name] = {}
    print(f"\n== {name} returns (exact endpoints finite, no ffill) ==")
    for w, a, bb in WINDOWS:
        r = ret(t, j, a, bb); s = stats(r); res[name][w] = s
        print(f"  {w:7s} n={s['n']:4d}/{len(t)} mean={s['mean']:+.4f} med={s['median']:+.4f} "
              f"p10={s['p10']:+.4f} p90={s['p90']:+.4f} sd={s['sd']:.4f} pos={s['pos']:.1%} min={s['min']:+.4f} max={s['max']:+.4f}")
    r0 = ret(t, j, 0, -1)
    print(f"  day0 |R|>0.25 bad/no-limit-candidate={int(np.nansum(np.abs(r0)>0.25))} "
          f"day0<=-0.049:{int(np.nansum(r0<=-0.049))} day0>=0.049:{int(np.nansum(r0>=0.049))} "
          f"day0<=-0.099:{int(np.nansum(r0<=-0.099))} day0>=0.099:{int(np.nansum(r0>=0.099))}")
    # descriptive cost drag on fwd10 (not a strategy)
    f10 = ret(t, j, 10, 0); f10 = f10[np.isfinite(f10)]
    for rate in (0.0025, 0.005, 0.01):
        net = (1 + f10) * (1 - rate) - 1
        print(f"  fwd10 net@{rate:.2%} median={np.median(net):+.4f} mean={net.mean():+.4f}")
    # chronological halves, day0 & fwd10
    order = np.argsort(t); half = len(t) // 2
    for lab, sel in (("first_half", order[:half]), ("second_half", order[half:])):
        s0, s10 = stats(r0[sel]), stats(ret(t, j, 10, 0)[sel])
        print(f"  {lab} ({days[t[sel].min()]}..{days[t[sel].max()]}) day0 med={s0['median']:+.4f} n={s0['n']} | fwd10 med={s10['median']:+.4f} n={s10['n']}")
    # weekly aggregated day0 t
    wk = {}
    for tt, rr in zip(t.tolist(), r0.tolist()):
        if np.isfinite(rr): wk.setdefault(days[tt][:4] + "-W" + str(np.datetime64(days[tt]).astype('datetime64[W]')), []).append(rr)
    wm = np.array([np.mean(v) for v in wk.values() if len(v) >= 1])
    print(f"  weekly day0 mean-of-week-means={wm.mean():+.4f} sd={wm.std(ddof=1):.4f} t={wm.mean()/(wm.std(ddof=1)/np.sqrt(len(wm))):.2f} n_weeks={len(wm)}")

# dai vs zhai Welch t
for w, a, bb in WINDOWS:
    x = ret(*events["dai"], a, bb); y = ret(*events["zhai"], a, bb)
    x, y = x[np.isfinite(x)], y[np.isfinite(y)]
    se = np.sqrt(x.var(ddof=1)/len(x) + y.var(ddof=1)/len(y))
    print(f"Welch dai-zhai {w}: diff_mean={x.mean()-y.mean():+.4f} t={(x.mean()-y.mean())/se:.2f} (n={len(x)}/{len(y)})")

# ---- limit check ----
def limit_at(t, is_st):
    """limit fraction for day t given that day's ST status."""
    lim = np.full(len(t), 0.10)
    lim[is_st & np.array([days[x] < CUT for x in t])] = 0.05
    return lim

print("\n== limit check day0 (status on day t) ==")
lim_res = {}
for name, (t, j) in events.items():
    r0 = ret(t, j, 0, -1); lim = limit_at(t, ISST[t, j])
    for era, m in (("pre_cut", np.array([days[x] < CUT for x in t])),
                   ("post_cut", np.array([days[x] >= CUT for x in t]))):
        rr, ll = r0[m], lim[m]; ok = np.isfinite(rr); rr, ll = rr[ok], ll[ok]
        if len(rr) == 0:
            print(f"  {name} {era}: n=0"); continue
        up = rr >= ll - 0.003; dn = rr <= -(ll - 0.003); over = np.abs(rr) > ll + 0.005
        lim_res[f"{name}_{era}"] = dict(n=int(len(rr)), limit=float(ll[0]) if len(set(ll.tolist()))==1 else -1,
            near_up=int(up.sum()), near_dn=int(dn.sum()), over=int(over.sum()),
            max=float(rr.max()), min=float(rr.min()))
        print(f"  {name} {era} limit={sorted(set(ll.tolist()))} n={len(rr)} near_up={up.sum()} ({up.mean():.1%}) "
              f"near_dn={dn.sum()} ({dn.mean():.1%}) over_limit+0.5pp={over.sum()} ({over.mean():.2%}) "
              f"min={rr.min():+.4f} max={rr.max():+.4f}")
        if over.sum():
            tt = t[m][ok][over]; jj = j[m][ok][over]
            print("    over examples:", [(days[a], syms[c], round(float(rr[over][k]), 4)) for k, (a, c) in enumerate(zip(tt[:8], jj[:8]))])

# day-1 (old status) and day+1 (new status) limit adherence
for name, (t, j) in events.items():
    for lab, off in (("day_m1", -1), ("day_p1", 1)):
        tt = t + off; ok = (tt >= 1) & (tt < T)
        r = ret(t[ok], j[ok], off, off - 1); lim = limit_at(tt[ok], ISST[tt[ok], j[ok]])
        good = np.isfinite(r); r, lim = r[good], lim[good]
        print(f"  {name} {lab}: n={len(r)} near_up={int((r>=lim-0.003).sum())} near_dn={int((r<=-(lim-0.003)).sum())} "
              f"over={int((np.abs(r)>lim+0.005).sum())} ({(np.abs(r)>lim+0.005).mean():.2%})")

# baselines: all non-flip stock-days with finite prev+curr, by status & era
print("\n== baseline non-flip stock-days ==")
R = np.full_like(C, np.nan); R[1:] = C[1:] / C[:-1] - 1
R[~(fin & np.vstack([np.zeros((1, N), bool), fin[:-1]]))] = np.nan
base = {}
for lab, st in (("ST", True), ("nonST", False)):
    for era, em in (("pre_cut", np.array([x < CUT for x in days])), ("post_cut", np.array([x >= CUT for x in days]))):
        m = (ISST == st) & ~flip & em[:, None] & np.isfinite(R)
        r = R[m]; lim = 0.05 if (st and era == "pre_cut") else 0.10
        over = np.abs(r) > lim + 0.005
        base[f"{lab}_{era}"] = dict(n=int(len(r)), limit=lim, over=int(over.sum()),
            near_up=int((r >= lim - 0.003).sum()), near_dn=int((r <= -(lim - 0.003)).sum()))
        print(f"  {lab} {era} limit={lim} n={len(r)} near_up={int((r>=lim-0.003).sum())} ({(r>=lim-0.003).mean():.2%}) "
              f"near_dn={int((r<=-(lim-0.003)).sum())} ({(r<=-(lim-0.003)).mean():.2%}) over={int(over.sum())} ({over.mean():.3%})")

# ---- suspension-fill & disappearance diagnostics ----
# C在停牌期疑似前向填充(V缺失/0但C有限且R=0), 故边界日前一日收益≈0不是市场信息。
V = d["V"].astype(float)
print("\n== boundary diagnostics (V / zero-return / disappearance) ==")
diag = {}
for name, (t, j) in events.items():
    diag[name] = {}
    for off in (-1, 0, 1):
        tt = t + off; ok = (tt >= 1) & (tt < T); tt, jj = tt[ok], j[ok]
        r = C[tt, jj] / C[tt - 1, jj] - 1; v = V[tt, jj]
        diag[name][f"off{off}"] = dict(v_missing_or_zero=int((~np.isfinite(v) | (v == 0)).sum()),
                                       n=int(len(tt)), r_zero=int(np.nansum(r == 0)),
                                       v_median=float(np.nanmedian(v)))
        print(f"  {name} off{off:+d}: V缺失/0={diag[name][f'off{off}']['v_missing_or_zero']}/{len(tt)} "
              f"R==0:{diag[name][f'off{off}']['r_zero']} V中位={diag[name][f'off{off}']['v_median']:.0f}")
    for off in (0, 1, 10, 20):
        tt = t + off; ok = tt < T
        miss = int((~np.isfinite(C[tt[ok], j[ok]])).sum())
        diag[name][f"missing_p{off}"] = miss
        print(f"  {name} C缺失@+{off}d: {miss}/{int(ok.sum())}")
# zhai clean subset: exclude day0 |R|>0.105 (no-limit/特殊情形候选) and events gone by +10
t, j = events["zhai"]; r0 = ret(t, j, 0, -1)
gone10 = np.array([(tt + 10 >= T) or not np.isfinite(C[tt + 10, jj]) for tt, jj in zip(t, j)])
clean = np.isfinite(r0) & (np.abs(r0) <= 0.105) & ~gone10
print(f"  zhai clean subset (|day0|<=10.5% 且+10日仍有价): {int(clean.sum())}/{len(t)} "
      f"excluded_over={int((np.isfinite(r0)&(np.abs(r0)>0.105)).sum())} gone_by_p10={int(gone10.sum())}")
for w, a, bb in WINDOWS:
    s = stats(ret(t[clean], j[clean], a, bb))
    print(f"    clean {w:7s} n={s['n']} mean={s['mean']:+.4f} med={s['median']:+.4f} p10={s['p10']:+.4f} p90={s['p90']:+.4f} pos={s['pos']:.1%}")
diag["zhai_clean_n"] = int(clean.sum())

out = dict(formal_pass=0, diagnostics=diag, cut=CUT, data=dict(cache=P1, bs=P2, sha_cache=sha(P1), sha_bs=sha(P2),
           days=f"{days[0]}..{days[-1]}", shape=[T, N]),
           events={k: int(len(v[0])) for k, v in events.items()},
           returns=res, limit_day0=lim_res, baseline=base,
           spells=dict(n=len(spells), median_len=float(np.median(lens))))
with open(os.path.join(HERE, "results.json"), "w") as f:
    json.dump(out, f, ensure_ascii=False, indent=1)
print("formal_pass=0  DONE")

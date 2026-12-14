#!/usr/bin/env python3
"""3082 爆发日定义事前可知性审计 (审计项, 不是新回测; paper only).

逐项机械验证 3071/3079 规则每个输入量的可知时点:
 1) 信号层 mask[T] 只依赖 <=T 数据: 截断重算 + 未来扰动重算, 与全样本 mask[T] 逐位比对;
 2) 爆发日 42 天清单与 3071 output.txt 逐日一致 + 候选计数分布/阈值邻域;
 3) isST 覆盖 (bs_aligned_v2): 逐日非空数、取值、缺失在 elig 中的处理 (NaN<0.5=False);
 4) T+1 入场复核量化: 候选被 elig[T+1]/traded[T+1]/luS[T+1] 剔除的比例 (这些量
    T+1 收盘后才定版, 而买入价取 T+1 收盘 -> 执行时点问题量化);
 5) 卖出顺延量化: seed0 变体逐笔 defer 天数分布 + 窗口末强制卖出笔数.
不改参数、不扫阈值、不产生新策略结论. formal_pass=0 (审计项).
"""
import sys, os, hashlib, pathlib
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view as sw

W = pathlib.Path.home() / "workspace"
P_CACHE = W / "18w-work/data/cache_full5_v2.npz"
P_BS = W / "18w-work/bs_aligned_v2.npz"
for p in (P_CACHE, P_BS):
    h = hashlib.sha256(p.read_bytes()).hexdigest()[:16]
    print(f"INPUT {p.name} bytes={p.stat().st_size} sha256[:16]={h}")
d = np.load(P_CACHE, allow_pickle=True)
bs = np.load(P_BS, allow_pickle=True)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
assert days == [str(x)[:10] for x in bs['days']] and syms == [str(s) for s in bs['syms']]
O, C, H, L, V = (d[k].astype(float).copy() for k in 'OCHLV')
ISST = bs['isST'].astype(float).copy()
T, N = C.shape
print(f"DATA T={T} N={N} {days[0]}..{days[-1]} keys_cache={sorted(d.files)} keys_bs={sorted(bs.files)}")

def signal_layer(C, H, L, V, ISST, syms):
    """3071 信号层逐字复刻 (elig/mask/luS/dnS/traded), 输入可为截断/扰动版."""
    T, N = C.shape
    main = np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
    traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
    Cf = C.copy()
    for t in range(1, T):
        Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
    R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0
    bad = np.abs(R) > 0.25
    Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
    luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
    dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
    def rsum(x, w):
        cs = np.cumsum(x, 0, dtype=float); out = cs.copy()
        out[w:] = cs[w:]-cs[:-w]; return out
    bad60 = rsum(bad, 61)
    AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
    r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
    hi60 = np.full_like(C, np.nan)
    if T >= 60:
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
    off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
    elig = (main & traded & (nhist >= 120) & (Cf >= 3) & (ISST < 0.5)
            & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0))
    def pct(x):
        P_ = np.full_like(x, np.nan)
        for t in range(T):
            ii = np.where(elig[t])[0]
            if len(ii) < 300: continue
            o = np.argsort(np.argsort(x[t, ii])); P_[t, ii] = (o+0.5)/len(ii)
        return P_
    mask = elig & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
    return dict(main=main, traded=traded, Cf=Cf, R=R, luS=luS, dnS=dnS,
                bad60=bad60, amt20=amt20, r20=r20, off60=off60, nhist=nhist,
                elig=elig, mask=mask)

S = signal_layer(C, H, L, V, ISST, syms)
elig, mask, traded, luS, dnS = S['elig'], S['mask'], S['traded'], S['luS'], S['dnS']
s = days.index(next(x for x in days if x >= '2021-01-04'))
e = max(i for i, x in enumerate(days) if x <= '2026-11-30')
sig = list(range(s, e))
cn = np.array([int(mask[t].sum()) for t in sig])
print(f"WINDOW {days[s]}..{days[e]} signal_days={len(sig)}")

# ---------- 1) 爆发日清单与 3071 一致 + 分布 ----------
burst = [(days[t], int(mask[t].sum())) for t in sig if mask[t].sum() > 20]
EXPECTED_3071 = ("2022-10-20:21 2023-11-15:22 2024-03-13:60 2024-03-14:108 2024-03-15:107 "
 "2024-03-18:100 2024-03-19:96 2024-03-20:80 2024-03-21:69 2024-03-22:35 2024-03-27:61 "
 "2024-03-28:71 2024-03-29:71 2024-04-01:91 2024-04-02:94 2024-04-03:79 2024-04-08:73 "
 "2024-04-09:80 2024-04-10:57 2024-04-11:39 2024-04-12:30 2024-05-17:33 2024-05-20:30 "
 "2024-05-21:27 2024-05-22:33 2024-05-23:32 2024-07-03:32 2024-07-04:28 2024-07-05:52 "
 "2024-07-08:23 2024-07-09:21 2024-08-06:22 2024-08-07:28 2024-08-09:25 2024-08-12:26 "
 "2024-08-13:30 2024-08-14:24 2024-08-15:23 2025-02-10:22 2025-02-17:25 2026-08-18:27 "
 "2026-08-19:28")
got = " ".join(f"{a}:{b}" for a, b in burst)
print(f"BURST n={len(burst)} match_3071={got == EXPECTED_3071}")
assert got == EXPECTED_3071, "burst list mismatch vs 3071"
print(f"CAND_DIST median={np.median(cn):.1f} mean={cn.mean():.2f} p90={np.percentile(cn,90):.1f} "
      f"p99={np.percentile(cn,99):.1f} max={cn.max()} zero_days={int((cn==0).sum())} total={int(cn.sum())}")
for lo, hi in [(0,0),(1,5),(6,10),(11,15),(16,18),(19,20),(21,25),(26,40),(41,200)]:
    print(f"CAND_BIN {lo}-{hi} days={int(((cn>=lo)&(cn<=hi)).sum())}")
near = [(days[t], int(mask[t].sum())) for t in sig if 18 <= mask[t].sum() <= 23]
print(f"NEAR_THRESHOLD_18_23 n={len(near)} " + " ".join(f"{a}:{b}" for a, b in near))
print(f"ELIG_DIST median={np.median([int(elig[t].sum()) for t in sig]):.0f} "
      f"min={min(int(elig[t].sum()) for t in sig)} max={max(int(elig[t].sum()) for t in sig)}")

# ---------- 2) 截断重算: mask[T] 只依赖 <=T ----------
probe_dates = ['2022-10-20','2024-03-14','2024-04-12','2024-08-15','2025-02-17',
               '2026-08-19','2021-06-30','2023-06-30','2025-06-30','2026-11-27']
for pd_ in probe_dates:
    t = days.index(pd_)
    St = signal_layer(C[:t+1], H[:t+1], L[:t+1], V[:t+1], ISST[:t+1], syms)
    same_mask = bool(np.array_equal(St['mask'][t], mask[t]))
    same_elig = bool(np.array_equal(St['elig'][t], elig[t]))
    print(f"TRUNC {pd_} cand_full={int(mask[t].sum())} cand_trunc={int(St['mask'][t].sum())} "
          f"mask_identical={same_mask} elig_identical={same_elig} burst={int(mask[t].sum())>20}")
    assert same_mask and same_elig

# ---------- 3) 未来扰动: >T 数据全改, mask[T] 不变 ----------
rng = np.random.default_rng(3082)
for pd_ in ['2024-03-14', '2025-06-30']:
    t = days.index(pd_)
    C2, H2, L2, V2, I2 = C.copy(), H.copy(), L.copy(), V.copy(), ISST.copy()
    fut = slice(t+1, None)
    C2[fut] = rng.uniform(1, 100, C2[fut].shape); H2[fut] = C2[fut]*1.1
    L2[fut] = C2[fut]*0.9; V2[fut] = rng.uniform(0, 1e6, V2[fut].shape)
    I2[fut] = rng.choice([0.0, 1.0, np.nan], I2[fut].shape)
    Sp = signal_layer(C2, H2, L2, V2, I2, syms)
    same = bool(np.array_equal(Sp['mask'][t], mask[t]) and np.array_equal(Sp['elig'][t], elig[t]))
    print(f"PERTURB_FUTURE {pd_} mask_elig_identical={same} cand={int(mask[t].sum())}")
    assert same

# ---------- 4) isST 覆盖与缺失处理 ----------
nn = np.isfinite(ISST).sum(axis=1)
vals, counts = np.unique(ISST[np.isfinite(ISST)], return_counts=True)
print(f"ISST values={dict(zip([float(v) for v in vals], [int(c) for c in counts]))} "
      f"nan_cells={int(np.isnan(ISST).sum())}/{ISST.size}")
print(f"ISST nonnull_per_day min={nn.min()} median={int(np.median(nn))} max={nn.max()} "
      f"first={days[0]}:{nn[0]} last={days[-1]}:{nn[-1]}")
print(f"ISST last5 " + " ".join(f"{days[i]}:{nn[i]}" for i in range(T-5, T)))
print(f"ISST nan_lt_0.5={bool(np.nan < 0.5)} (缺失在 elig 中自动不合格, fail-closed)")
# isST 在 elig 上是否真的绑定: 若去掉 isST 条件 elig 多多少
elig_no_isst = elig | (S['main'] & traded & (S['nhist']>=120) & (S['Cf']>=3)
                       & (S['bad60']==0) & np.isfinite(S['r20']) & np.isfinite(S['off60'])
                       & (S['amt20']>0) & ~(ISST<0.5))
extra = [int(elig_no_isst[t].sum()-elig[t].sum()) for t in sig]
pre = (S['nhist'] == 0)
print(f"ISST_PRELISTING cells={int(pre.sum())} finite={int(np.isfinite(ISST[pre]).sum())} "
      f"isST1={int((ISST[pre]==1).sum())} (上市前亦全填充 => 矩阵为事后对齐重构, "
      f"逐日发布时间未核实)")
flips = np.abs(np.diff(ISST, axis=0)).sum(axis=1)
print(f"ISST_FLIPS cells={int(flips.sum())} days_with_flips={int((flips>0).sum())}/{T-1} "
      f"max_per_day={int(flips.max())} (若发布时间晚于信号时点, 受影响的仅为翻转日邻域, 量级如左)")
print(f"ISST_BINDING extra_elig_if_dropped median={np.median(extra):.0f} max={max(extra)} "
      f"(>0 说明 isST 过滤在样本内确实剔除股票, 不是空转)")

# ---------- 5) T+1 入场复核量化 (复核量 T+1 收盘后定版) ----------
tot = pass_n = fail_elig = fail_lu = fail_traded = 0
burst_tot = burst_pass = 0
for t in sig:
    cand = np.where(mask[t])[0]
    if len(cand) == 0: continue
    u = t+1
    ok = elig[u, cand] & traded[u, cand] & ~luS[u, cand]
    tot += len(cand); pass_n += int(ok.sum())
    fail_elig += int((~elig[u, cand]).sum())
    fail_traded += int((~traded[u, cand]).sum())
    fail_lu += int(luS[u, cand].sum())
    if len(cand) > 20:
        burst_tot += len(cand); burst_pass += int(ok.sum())
print(f"ENTRY_RECHECK cand_total={tot} pass_T1_recheck={pass_n} ({pass_n/tot:.4f}) "
      f"fail_elig_T1={fail_elig} fail_traded_T1={fail_traded} fail_luS_T1={fail_lu} "
      f"(三者可重叠; 全部用 T+1 收盘定版量)")
print(f"ENTRY_RECHECK_BURST cand_on_burst={burst_tot} would_pass={burst_pass} "
      f"(爆发日整批不进槽, 与复核结果无关, 判定在 T 收盘后已知)")

# ---------- 6) 卖出顺延量化 (seed0 变体, 复用 3071 引擎逻辑) ----------
Rc = np.where(np.abs(S['R']) > 0.25, 0.0, S['R'])
P_coarse = np.cumprod(1+Rc, axis=0)
def cand_lists(s_, e_):
    out = {}
    for t in range(s_, e_):
        if int(mask[t-1].sum()) > 20: continue
        ii = np.where(mask[t-1] & traded[t] & elig[t] & ~luS[t])[0]
        if len(ii): out[t] = ii
    return out
cands = cand_lists(s, e)
rng0 = np.random.default_rng(0); K, Hd, cost = 8, 10, 0.005
cap = np.full(K, 1.0/K); hold = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
defers, forced_end, same_day_reuse = [], 0, 0
for t in range(s, e+1):
    freed = 0
    for j in range(K):
        i = hold[j]
        if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e):
            if t == e and not (traded[t, i] and not dnS[t, i]): forced_end += 1
            defers.append(t - exd[j]); cap[j] *= (1 + P_coarse[t, i]/P_coarse[ent[j], i] - 1 - cost)
            hold[j] = -1; freed += 1
    if t < e and t in cands:
        free = [j for j in range(K) if hold[j] < 0]
        held = set(h for h in hold if h >= 0)
        cl = [i for i in cands[t] if i not in held]
        if free and cl:
            pick = list(rng0.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
            if freed and pick: same_day_reuse += 1
            for j, i in zip(free, pick):
                hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
defers = np.array(defers)
print(f"EXIT seed0 trades={len(defers)} defer0={int((defers==0).sum())} defer1={int((defers==1).sum())} "
      f"defer2plus={int((defers>=2).sum())} defer_max={int(defers.max())} forced_window_end={forced_end} "
      f"same_day_sell_then_buy_days={same_day_reuse}")
print("NOTE 顺延判定 traded/dnS 用到期日收盘定版量, 卖价取该日收盘 (粗复权); "
      "窗口末 t==e 强制卖出为账本终值口径, 非可执行价")
print("formal_pass=0")

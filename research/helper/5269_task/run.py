#!/usr/bin/env python3
"""5269 含退市样本存活偏差审计: 62/548/632三主线退市股占比与亏损贡献. formal_pass=0, 新增试验0.
退市判定(本地证据, 不猜): 18w-work/data/meta.csv outDate非空(status=0)为退市标记;
与面板 cache_full5_v2.npz 最后交易日交叉核对. meta无记录的sym标未核实, 不判退市/未退市.
三线口径逐字复用冻结引擎, 不新造过滤:
 62 = 5262_task/run.py 爆发日版(主板含退市PIT isST剔除/上市>=120/价>=3/近60日无|单日|>25%,
      候选三维分位门, T信号T+1收盘买, 8槽持10日, 信号日候选>20不进槽, 30种子, 成本0.5%);
 548/632 = 只读exec原脚本截断于def evaluate前(SHA门在内), build(5)+basket(seed0..29), 成本0.5%.
剔除终值=事后剔除(退市在入场时不可知): 62槽内现金替代除以prod(1+r-0.5%),
548/632终值除以prod(1+f*(r-0.5%)), 占用期不变不补位. 只量存活偏差方向/量级, 非可执行口径."""
import os, csv, collections
import numpy as np
W = os.path.expanduser("~/workspace/18w-work")

# ---------- 退市证据 ----------
meta = {}
for r in csv.DictReader(open(f"{W}/data/meta.csv")):
    meta[r["code"].replace(".", "")] = r
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); T, N = C.shape
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
last_trade, first_trade = {}, {}
for i, s in enumerate(syms):
    idx = np.where(traded[:, i])[0]
    last_trade[s] = days[idx[-1]] if len(idx) else None
    first_trade[s] = days[idx[0]] if len(idx) else None
delisted = {s for s in syms if meta.get(s, {}).get("outDate")}
unknown = {s for s in syms if s not in meta}
print(f"panel T={T} N={N} {days[0]}..{days[-1]} window 2021-01-04..2026-11-30")
print(f"FUNNEL universe={N} meta覆盖={N-len(unknown)} meta无记录未核实={len(unknown)} "
      f"退市标记outDate={len(delisted)} 其中面板内有交易={sum(1 for s in delisted if last_trade[s])} "
      f"面板内从未交易={sum(1 for s in delisted if not last_trade[s])}")
gone = [s for s in syms if last_trade[s] and last_trade[s] < "2026-11-01"]
print(f"FUNNEL 最后交易日<2026-11-01={len(gone)} 其中有outDate={sum(1 for s in gone if s in delisted)} "
      f"无outDate={[(s,last_trade[s]) for s in gone if s not in delisted]}")
lag = []
for s in delisted:
    if last_trade[s]:
        lag.append((np.datetime64(meta[s]["outDate"]) - np.datetime64(last_trade[s])).astype(int))
lag = np.array(lag)
print(f"CHECK outDate-最后交易日(天) n={len(lag)} min={lag.min()} 中位={np.median(lag):.0f} max={lag.max()} "
      f"负值={int((lag<0).sum())} (outDate为摘牌日, 晚于最后交易日为常态)")
print(f"CHECK 退市outDate年份={dict(sorted(collections.Counter(meta[s]['outDate'][:4] for s in delisted).items()))}")

def summ(tag, pool_syms, seed_trades, base_med, anchor, excl_terms):
    """pool_syms: 事件/候选池sym列表; seed_trades: list[list[(sym,r,profit)]]; excl_terms: 剔除后逐seed终值"""
    pool_del = [s for s in pool_syms if s in delisted]
    pool_unk = [s for s in pool_syms if s in unknown]
    occ = [t for sd in seed_trades for t in sd]
    occ_del = [t for t in occ if t[0] in delisted]
    occ_unk = [t for t in occ if t[0] in unknown]
    distinct = {(t[0], t[3]) for t in occ}; distinct_del = {(t[0], t[3]) for t in occ_del}
    per_seed_del = [sum(1 for t in sd if t[0] in delisted) for sd in seed_trades]
    prof_all = sum(t[2] for t in occ); prof_del = sum(t[2] for t in occ_del)
    loss_all = sum(t[2] for t in occ if t[2] < 0); loss_del = sum(t[2] for t in occ_del if t[2] < 0)
    win_all = sum(t[2] for t in occ if t[2] > 0); win_del = sum(t[2] for t in occ_del if t[2] > 0)
    excl_med = float(np.median(excl_terms))
    print(f"[{tag}] 池={len(pool_syms)} 退市={len(pool_del)}({len(pool_del)/max(len(pool_syms),1)*100:.2f}%) "
          f"未核实={len(pool_unk)} 退市distinct股={len(set(pool_del))}")
    print(f"[{tag}] 成交occurrence(30种子合并)={len(occ)} 退市={len(occ_del)}({len(occ_del)/len(occ)*100:.2f}%) "
          f"未核实={len(occ_unk)} distinct交易={len(distinct)} 退市distinct={len(distinct_del)}"
          f"({len(distinct_del)/len(distinct)*100:.2f}%) 每seed退市笔中位={np.median(per_seed_del):.1f} "
          f"min={min(per_seed_del)} max={max(per_seed_del)} 含退市seed={sum(1 for x in per_seed_del if x>0)}/30")
    if occ_del:
        rd = np.array([t[1] for t in occ_del]); ra = np.array([t[1] for t in occ])
        print(f"[{tag}] 退市笔净收益r-cost 均={rd.mean():+.4f} 中位={np.median(rd):+.4f} 胜率={(rd>0).mean()*100:.1f}% "
              f"min={rd.min():+.4f} max={rd.max():+.4f} | 全笔均={ra.mean():+.4f} 中位={np.median(ra):+.4f} 胜率={(ra>0).mean()*100:.1f}%")
        print(f"[{tag}] 利润贡献(occurrence合并, 权重口径见报告) 全={prof_all:+.4f} 退市={prof_del:+.4f} "
              f"退市占总利润={prof_del/prof_all*100 if prof_all else float('nan'):+.2f}% | "
              f"总亏损={loss_all:+.4f} 退市亏损={loss_del:+.4f} 占={loss_del/loss_all*100 if loss_all else float('nan'):.2f}% | "
              f"总盈利={win_all:+.4f} 退市盈利={win_del:+.4f} 占={win_del/win_all*100 if win_all else float('nan'):.2f}%")
        by_sym = collections.Counter(t[0] for t in occ_del)
        print(f"[{tag}] 退市成交股清单(sym:occurrence/outDate/最后交易日)="
              + ", ".join(f"{s}:{c}/{meta[s]['outDate']}/{last_trade[s]}" for s, c in by_sym.most_common()))
    print(f"[{tag}] 终值中位@0.5% 含退市={base_med:.4f}(锚{anchor}) 事后剔除退市笔={excl_med:.4f} "
          f"变化={excl_med-base_med:+.4f}({(excl_med/base_med-1)*100:+.2f}%) "
          f"剔除后p10={np.percentile(excl_terms,10):.4f} p90={np.percentile(excl_terms,90):.4f}")
    assert abs(base_med - anchor) < 5e-4, (tag, base_med, anchor)
    return excl_med

# ---------- 62 冻结引擎(5262逐字) ----------
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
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
hi60 = np.full_like(C, np.nan)
import warnings
with warnings.catch_warnings():
    warnings.simplefilter("ignore", RuntimeWarning)
    hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x):
    P = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o+0.5)/len(idx)
    return P
mask = elig & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
P = np.cumprod(1+Rc, axis=0)
COSTS = [0.0025, 0.005, 0.01]; CI = 1
s0 = days.index(next(x for x in days if x >= "2021-01-04"))
e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
cands = [None]*T; burst = 0
for t in range(s0, e0):
    if int(mask[t-1].sum()) > 20: burst += 1; continue
    idx = np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
    if len(idx): cands[t] = idx
pool62 = [syms[i] for t in range(s0, e0) if cands[t] is not None for i in cands[t]]
print(f"FUNNEL 62 信号日候选mask合计={int(mask[s0-1:e0].sum())} 爆发日={burst} "
      f"可进槽候选(occurrence)={len(pool62)}")
seed_trades62, fins62, excl62, held_del_end = [], [], [], 0
for k in range(30):
    rng = np.random.default_rng(k)
    cap = np.tile(np.full(8, 1/8), (len(COSTS), 1)).T.copy()
    hold = [-1]*8; ent = [0]*8; exd = [0]*8; trades = []
    for t in range(s0, e0+1):
        for j in range(8):
            i = hold[j]
            if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e0):
                r = P[t, i]/P[ent[j], i]-1
                trades.append((j, ent[j], t, i, r, cap[j, CI]))
                cap[j] *= (1+r-np.array(COSTS)); hold[j] = -1
        if t < e0 and cands[t] is not None:
            free = [j for j in range(8) if hold[j] < 0]
            if free:
                held = set(h for h in hold if h >= 0)
                cl = [i for i in cands[t] if i not in held]
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick): hold[j] = i; ent[j] = t; exd[j] = t+10
    marks = np.ones(8)
    for j in range(8):
        if hold[j] >= 0:
            marks[j] = P[e0, hold[j]]/P[ent[j], hold[j]]
            if syms[hold[j]] in delisted: held_del_end += 1
    fins62.append(float((cap[:, CI]*marks).sum()))
    slot = cap[:, CI].copy()
    for (j, en, ex, i, r, cp) in trades:
        if syms[i] in delisted: slot[j] /= (1+r-COSTS[CI])
    excl62.append(float((slot*marks).sum()))
    seed_trades62.append([(syms[i], r-COSTS[CI], cp*(r-COSTS[CI]), days[en]) for (j, en, ex, i, r, cp) in trades])
print(f"[62] 期末未平仓中退市股槽位occurrence={held_del_end} (盯市不变, 未剔除)")
summ("62", pool62, seed_trades62, float(np.median(fins62)), 2.7307, excl62)

# ---------- 548/632 原脚本只读复跑 ----------
for tag, fname, anchor, nev in [("548", "548_qturn_lowcold.py", 1.9259, 153),
                                ("632", "632_bidincseq_lowcold.py", 1.5274, 35)]:
    src = open(f"{W}/{fname}").read().split("def evaluate")[0]
    g = {"__name__": f"orig{tag}"}
    exec(compile(src, fname, "exec"), g)
    by, sk = g["build"](5)
    pool = [tr["sym"] for lst in by.values() for tr in lst]
    assert len(pool) == nev, (tag, len(pool))
    seed_trades, fins, excl = [], [], []
    for sd in range(30):
        run = g["basket"](by, sd)
        fins.append(run["terminal"])
        term = run["terminal"]
        for tr in run["trades"]:
            if tr["sym"] in delisted: term /= (1+tr["f"]*(tr["r"]-0.005))
        excl.append(term)
        seed_trades.append([(tr["sym"], tr["r"]-0.005, tr["f"]*(tr["r"]-0.005), tr["date"]) for tr in run["trades"]])
    # 退市事件时序: outDate vs 入场/离场
    for lst in by.values():
        for tr in lst:
            if tr["sym"] in delisted:
                print(f"[{tag}] 退市事件 {tr['sym']} 入场={tr['date']} 离场={days[tr['ex']]} "
                      f"outDate={meta[tr['sym']]['outDate']} 最后交易日={last_trade[tr['sym']]} r={tr['r']:+.4f}")
    summ(tag, pool, seed_trades, float(np.median(fins)), anchor, excl)

print("CAVEAT 退市=meta.csv outDate标记(本地证据), meta快照日期未核实, 49只meta无记录标未核实不判; "
      "剔除终值为事后剔除(入场时不可知退市), 只量存活偏差方向, 非可执行口径不立过滤; "
      "面板是否漏收已退市股日线本身无法用面板自证, 未核实; 三线纸面HOLD 0/30不变")
print("formal_pass=0 新增试验=0 (只审计退市占比与亏损贡献, 无新候选, 不升级62/548/632)")

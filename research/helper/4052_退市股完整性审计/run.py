#!/usr/bin/env python3
"""4052 退市股完整性审计: 面板内停止交易/从未成交股等距抽样50只逐只核.
机制: 若样本事后剔除退市股, 回测含幸存者偏差; 本项只审计面板内疑似退市股是否
保留在syms/elig/候选史中, 不改规则、不报过线. formal_pass=0.

判定口径(写死, 与4009对照):
 traded = 收盘有限 且 V>0.
 停止交易 = 曾traded 且 末交易日 < 面板末日(2026-12-08); 从未成交 = 全期无traded.
 数据无退市/停牌标记字段: 停止交易 != 已证退市(停牌未复牌不可辨, 未核实).
抽样(确定性, 无随机种子依赖): 抽样框 = 停止交易+从未成交 合集, 按sym代码升序,
 等距取50只: 框内序号 floor(i*M/50), i=0..49 (M=框大小).
宇宙/elig/候选口径逐字同4050: 主板前缀600/601/603/605/000/001/002/003,
 elig=main&traded&nhist>=120&Cf>=3&PIT isST<0.5&bad60==0&有限r20/off60&amt20>0;
 候选mask=elig & pct(r20)>0.6 & pct(amt20)<=0.2 & pct(off60)<=0.2 (分位在当日elig内).
 elig/候选"曾进"统计窗 = 2021-01-04..2026-11-30 (同4050 FULL窗, 含两端).
缺口类型(互斥, 按序判定):
 G1_从未成交: 全期无traded (代码残留/窗前已退市/未上市不可辨, 未核实)
 G2_短尾停止: 曾traded且尾部无成交<=20个面板日 (临末停牌可能, 未核实)
 G3_长尾停止_曾进elig: 尾部>20日且窗内曾elig (回测宇宙保留了它, 无事后剔除)
 G4_长尾停止_未曾elig: 尾部>20日且窗内未曾elig (在面板但从未进回测宇宙)
面板外退市股: 无外部退市名单可对照, 无法核实是否漏收, 标注未核实, 不编名单.
注意: 抽样框本身取自面板syms, "在面板内"对抽中者恒真(构造性), 真正可核的是
 elig/候选史保留与缺口类型; 面板外完整性未核实.
"""
import sys, os, time, pathlib
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))
import numpy as np
t0 = time.time(); W = pathlib.Path.home() / "workspace"
d = np.load(W / "18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs_path = W / "18w-work/bs_aligned_v2.npz"
if not bs_path.exists():
    bs_path = W / "18w-work/data/bs_aligned_v2.npz"
bs = np.load(bs_path, allow_pickle=True)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
assert days == [str(x)[:10] for x in bs['days']] and syms == [str(s) for s in bs['syms']]
O, C, H, L, V = (d[k].astype(float).copy() for k in 'OCHLV')
ISST = bs['isST'].astype(float).copy(); T, N = C.shape
print(f"DATA T={T} N={N} {days[0]}..{days[-1]} bs_path={bs_path}")
print(f"DATA_KEYS cache={list(d.files)} bs={list(bs.files)}")
print(f"SYMS unique={len(set(syms))} dup={N-len(set(syms))}")

# ---------- 信号层 (4050 verbatim) ----------
main = np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0
bad = np.abs(R) > 0.25
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (ISST < 0.5) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        ii = np.where(elig[t])[0]
        if len(ii) < 300: continue
        o = np.argsort(np.argsort(x[t, ii])); P_[t, ii] = (o+0.5)/len(ii)
    return P_
mask = elig & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)

s = days.index(next(x for x in days if x >= '2021-01-04'))
e = max(i for i, x in enumerate(days) if x <= '2026-11-30')
print(f"WINDOW elig/cand统计窗 {days[s]}..{days[e]} days={e-s+1} elig/day中位={np.median([int(elig[t].sum()) for t in range(s,e+1)]):.0f} cand_total={int(mask[s:e+1].sum())}")

# ---------- 停止交易/从未成交全集 (4009口径) ----------
n_traded = traded.sum(0)
last_idx = np.where(n_traded > 0, T-1-np.argmax(traded[::-1], axis=0), -1)
first_idx = np.where(n_traded > 0, np.argmax(traded, axis=0), -1)
never = n_traded == 0
stopped = (n_traded > 0) & (last_idx < T-1)
tail_gap = np.where(n_traded > 0, (T-1)-last_idx, T)  # 面板日数
print(f"FUNNEL panel_N={N} main={int(main.sum())} traded_last_day={int(traded[-1].sum())} "
      f"stopped={int(stopped.sum())} never={int(never.sum())} frame={int((stopped|never).sum())}")
print(f"CHECK_4009 stopped_expect=178 never_expect=77 match={int(stopped.sum())==178 and int(never.sum())==77}")
for lab, m in [('stopped', stopped), ('never', never)]:
    yrs = {}
    if lab == 'stopped':
        for i in np.where(m)[0]:
            y = days[last_idx[i]][:4]; yrs[y] = yrs.get(y, 0)+1
        print(f"STOP_BY_LAST_YEAR " + " ".join(f"{y}={yrs[y]}" for y in sorted(yrs)))
    print(f"FRAME_{lab} n={int(m.sum())} main={int((m&main).sum())} everST={int((m&(ISST.max(0)>=0.5)).sum())} "
          f"ever_elig_win={int((m&elig[s:e+1].any(0)).sum())} ever_cand_win={int((m&mask[s:e+1].any(0)).sum())}")

# ---------- 确定性等距抽样50 ----------
frame = sorted(np.where(stopped | never)[0].tolist(), key=lambda i: syms[i])
M = len(frame)
pick_pos = [int(i*M//50) for i in range(50)]
assert len(set(pick_pos)) == 50
sample = [frame[p] for p in pick_pos]
print(f"SAMPLE frame_M={M} n=50 rule=按sym升序等距floor(i*M/50) i=0..49 pos_first={pick_pos[0]} pos_last={pick_pos[-1]}")
print(f"SAMPLE_COMP stopped={int(stopped[sample].sum())} never={int(never[sample].sum())} "
      f"(框内占比 stopped={stopped[frame].mean():.4f} 样本占比={stopped[sample].mean():.4f})")

# ---------- 逐只核 ----------
ever_elig = elig[s:e+1].any(0); ever_cand = mask[s:e+1].any(0)
elig_days = elig[s:e+1].sum(0); cand_days = mask[s:e+1].sum(0)
def last_true_day(col, lo, hi):
    idx = np.where(col[lo:hi+1])[0]
    return days[lo+idx[-1]] if len(idx) else '-'
rows = []
for rank, i in enumerate(sample):
    st = ISST[:, i] >= 0.5
    flips = int(np.abs(np.diff(st.astype(int))).sum())
    if never[i]:
        gap_type = 'G1_从未成交'
    elif tail_gap[i] <= 20:
        gap_type = 'G2_短尾停止'
    elif ever_elig[i]:
        gap_type = 'G3_长尾停止_曾进elig'
    else:
        gap_type = 'G4_长尾停止_未曾elig'
    # 数据自洽: V>0但C缺失 / C有限但V<=0或缺失 (全期)
    vpos_cnan = int(((np.nan_to_num(V[:, i]) > 0) & ~np.isfinite(C[:, i])).sum())
    cfin_vbad = int((np.isfinite(C[:, i]) & ~(np.nan_to_num(V[:, i]) > 0)).sum())
    rows.append(dict(rank=rank, sym=syms[i], in_panel=1, main=int(main[i]),
        n_traded=int(n_traded[i]),
        first=days[first_idx[i]] if first_idx[i] >= 0 else '-',
        last=days[last_idx[i]] if last_idx[i] >= 0 else '-',
        tail=int(tail_gap[i]) if not never[i] else -1,
        last_close=float(C[last_idx[i], i]) if last_idx[i] >= 0 else float('nan'),
        everST=int(st.any()), st_days=int(st.sum()), flips=flips,
        st_at_last=int(st[last_idx[i]]) if last_idx[i] >= 0 else -1,
        st_current=int(st[-1]),
        ever_elig=int(ever_elig[i]), elig_days=int(elig_days[i]),
        last_elig=last_true_day(elig[:, i], s, e),
        ever_cand=int(ever_cand[i]), cand_days=int(cand_days[i]),
        last_cand=last_true_day(mask[:, i], s, e),
        vpos_cnan=vpos_cnan, cfin_vbad=cfin_vbad, gap=gap_type))
print("SAMPLE_TABLE rank,sym,in_panel,main,n_traded,first,last,tail_gap,last_close,everST,st_days,flips,st_at_last,st_current,ever_elig,elig_days,last_elig,ever_cand,cand_days,last_cand,vpos_cnan,cfin_vbad,gap_type")
for r in rows:
    lc = f"{r['last_close']:.4f}" if np.isfinite(r['last_close']) else '-'
    print(f"ROW {r['rank']},{r['sym']},{r['in_panel']},{r['main']},{r['n_traded']},{r['first']},{r['last']},"
          f"{r['tail']},{lc},{r['everST']},{r['st_days']},{r['flips']},{r['st_at_last']},{r['st_current']},"
          f"{r['ever_elig']},{r['elig_days']},{r['last_elig']},{r['ever_cand']},{r['cand_days']},{r['last_cand']},"
          f"{r['vpos_cnan']},{r['cfin_vbad']},{r['gap']}")

# ---------- 汇总 ----------
from collections import Counter
gc = Counter(r['gap'] for r in rows)
print("GAP_SAMPLE " + " ".join(f"{k}={gc.get(k,0)}" for k in
      ['G1_从未成交','G2_短尾停止','G3_长尾停止_曾进elig','G4_长尾停止_未曾elig']))
# 框全体缺口分布(对照样本代表性)
def gap_of(i):
    if never[i]: return 'G1_从未成交'
    if tail_gap[i] <= 20: return 'G2_短尾停止'
    return 'G3_长尾停止_曾进elig' if ever_elig[i] else 'G4_长尾停止_未曾elig'
fc = Counter(gap_of(i) for i in frame)
print("GAP_FRAME " + " ".join(f"{k}={fc.get(k,0)}" for k in
      ['G1_从未成交','G2_短尾停止','G3_长尾停止_曾进elig','G4_长尾停止_未曾elig']))
sm = np.array(sample)
print(f"SAMPLE_SUM in_panel={sum(r['in_panel'] for r in rows)}/50 main={sum(r['main'] for r in rows)}/50 "
      f"everST={sum(r['everST'] for r in rows)} st_at_last={sum(1 for r in rows if r['st_at_last']==1)} "
      f"st_current={sum(r['st_current'] for r in rows)} flips_total={sum(r['flips'] for r in rows)} "
      f"ever_elig={sum(r['ever_elig'] for r in rows)} ever_cand={sum(r['ever_cand'] for r in rows)} "
      f"cand_days_total={sum(r['cand_days'] for r in rows)} elig_days_total={sum(r['elig_days'] for r in rows)}")
stopped_rows = [r for r in rows if r['n_traded'] > 0]
if stopped_rows:
    tails = np.array([r['tail'] for r in stopped_rows])
    print(f"SAMPLE_STOPPED n={len(stopped_rows)} tail_gap面板日 min={tails.min()} median={np.median(tails):.1f} max={tails.max()} "
          f"tail>242={int((tails>242).sum())} last_close<3={sum(1 for r in stopped_rows if r['last_close']<3)}")
print(f"SAMPLE_INCONSIST vpos_cnan_total={sum(r['vpos_cnan'] for r in rows)} cfin_vbad_total={sum(r['cfin_vbad'] for r in rows)} "
      f"stocks_with_vpos_cnan={sum(1 for r in rows if r['vpos_cnan']>0)} stocks_with_cfin_vbad={sum(1 for r in rows if r['cfin_vbad']>0)}")
# 框全体 ever elig/cand 对照4009 (曾elig且停止/从未=90)
print(f"FRAME_ELIG ever_elig={int(ever_elig[frame].sum())}/{M} ever_cand={int(ever_cand[frame].sum())}/{M} "
      f"check_4009_ever_elig_never_or_stopped_expect=90 match={int(ever_elig[frame].sum())==90}")
print("OUTSIDE_PANEL 面板外退市股: 无外部退市名单对照, 是否漏收未核实, 不编名单")
print("NOTE 抽样框取自面板syms, 样本在面板内恒真(构造性); 可核项=elig/候选史保留+缺口类型; 停止交易!=已证退市(停牌不可辨,未核实)")
print("TRIALS audit only, 1 deterministic sample of 50, no rule change, no threshold scan")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")

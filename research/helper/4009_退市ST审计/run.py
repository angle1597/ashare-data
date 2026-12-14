#!/usr/bin/env python3
"""4009 退市与ST摘帽样本审计: paper only, 只审计不改规则, formal_pass=0.
(1) 中途停止交易/疑似退市: traded=收盘有限且量>0; 末次成交日<窗口末日
    (2026-12-08)记停止交易, 逐年(按末次成交年)计数+尾部无成交天数分桶;
    窗口内从未成交单列. 数据无退市/停牌标记字段, 停牌未复牌vs退市不可辨,
    一律标疑似/未核实, 不冒充退市名单.
(2) isST逐日: 每只翻转次数/曾ST/戴帽(False->True)/摘帽(True->False);
    错误口径对照="用当前(末日2026-12-08)ST状态删整段历史": 合格池与候选
    按4005冻结信号层逐字复用, 仅把逐日ISST<0.5换成~当前ST广播, 分位
    在各自合格池内重算; 窗口2021-01-04..2026-11-30信号日.
(3) 3040锚(事后剔退市代理251只, 等权终值1.3397->1.3543): 试若干
    预先写明的代理定义计数 + 合格池等权日再平衡终值(T-1合格池, Rc收益,
    同4005粗复权)剔/不剔停止交易股; 复现不了如实报差异, 不扫定义凑数.
"""
import sys, os, time, pathlib, collections
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))
import numpy as np
t0 = time.time()
W = pathlib.Path.home() / "workspace"
d = np.load(W/"18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W/"18w-work/bs_aligned_v2.npz", allow_pickle=True)
for name, z in [("cache_full5_v2.npz", d), ("bs_aligned_v2.npz", bs)]:
    print(f"FIELDS {name}: " + ", ".join(f"{k}{z[k].shape}{z[k].dtype}" for k in z.files))
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
assert days == [str(x)[:10] for x in bs['days']] and syms == [str(s) for s in bs['syms']]
O, C, H, L, V = (d[k].astype(float).copy() for k in 'OCHLV')
ISST = bs['isST'].astype(bool).copy()
T, N = C.shape
print(f"DATA T={T} N={N} {days[0]}..{days[-1]}")
main = np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
print(f"UNIVERSE main_board={int(main.sum())}/{N} traded_stockdays={int(traded.sum())}")

# ---------- (1) 停止交易 / 疑似退市 ----------
last = np.where(traded.any(0), T-1-np.argmax(traded[::-1], axis=0), -1)
first = np.where(traded.any(0), np.argmax(traded, axis=0), -1)
never = last < 0
stopped = (last >= 0) & (last < T-1)
print(f"STOP never_traded={int(never.sum())} stopped_before_end={int(stopped.sum())} "
      f"never_or_stopped={int((never|stopped).sum())} traded_on_last_day={int((last==T-1).sum())}")
by_year = collections.Counter(days[i][:4] for i in last[stopped])
print("STOP_BY_LAST_YEAR " + " ".join(f"{y}={by_year[y]}" for y in sorted(by_year)))
gaps = (T-1) - last[stopped]
for lo, hi in [(1,5),(6,20),(21,60),(61,242),(243,10**9)]:
    lab = f"{lo}-{hi}" if hi < 10**9 else f">{lo-1}"
    print(f"STOP_GAP_DAYS {lab} n={int(((gaps>=lo)&(gaps<=hi)).sum())}")
idx = np.arange(N)
st_at_last = np.zeros(N, bool); ok = last >= 0
st_at_last[ok] = ISST[last[ok], idx[ok]]
print(f"STOP_PROFILE everST={int((stopped&ISST.any(0)).sum())}/{int(stopped.sum())} "
      f"ST_at_last_trade={int((stopped&st_at_last).sum())} never_everST={int((never&ISST.any(0)).sum())}/{int(never.sum())}")
print(f"LISTING first_trade_after_day0={int((first>0).sum())} "
      + " ".join(f"{y}={c}" for y, c in sorted(collections.Counter(days[i][:4] for i in first[first>0]).items())))
print("STOP_NOTE 停牌未复牌vs退市: 数据无标记字段, 不可辨, 未核实")

# ---------- 4005冻结信号层 (逐字复用, elig参数化ST口径) ----------
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan)
with np.errstate(all='ignore'):
    hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
base_elig = main & traded & (nhist >= 120) & (Cf >= 3) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
elig_pit = base_elig & ~ISST                       # 正确: PIT逐日isST
cur_st = ISST[-1]                                   # 当前(末日)ST
elig_wrong = base_elig & (~cur_st)[None, :]         # 错误: 当前ST删整段历史
def mask_of(elig):
    def pct(x):
        P_ = np.full_like(x, np.nan)
        for t in range(T):
            ii = np.where(elig[t])[0]
            if len(ii) < 300: continue
            o = np.argsort(np.argsort(x[t, ii])); P_[t, ii] = (o+0.5)/len(ii)
        return P_
    return elig & (pct(r20) > 0.6) & (pct(amt20) <= 0.2) & (pct(off60) <= 0.2)
mask_pit, mask_wrong = mask_of(elig_pit), mask_of(elig_wrong)
s = days.index(next(x for x in days if x >= '2021-01-04'))
e = max(i for i, x in enumerate(days) if x <= '2026-11-30')
print(f"WINDOW {days[s]}..{days[e]} days={e-s+1}")
print(f"ELIG_EVER pit={int(elig_pit[s:e+1].any(0).sum())} ever_elig_and_stopped_by_e={int((elig_pit[s:e+1].any(0)&(last<e)&(last>=0)).sum())} "
      f"ever_elig_and_never_or_stopped={int((elig_pit[s:e+1].any(0)&(last<T-1)).sum())}")

# ---------- (2) isST逐日翻转 + 错误口径差异 ----------
flips = (ISST[1:] != ISST[:-1]).sum(0)
up = ((~ISST[:-1]) & ISST[1:]).sum(0)     # 戴帽事件
down = (ISST[:-1] & ~ISST[1:]).sum(0)     # 摘帽事件
ever_st = ISST.any(0)
print(f"ST ever={int(ever_st.sum())} current_lastday={int(cur_st.sum())} ST_at_last_trade={int(st_at_last.sum())} "
      f"start_day0={int(ISST[0].sum())} ever_and_not_current={int((ever_st&~cur_st).sum())}")
print("ST_FLIPS_PER_STOCK " + " ".join(f"{k}次={v}只" for k, v in sorted(collections.Counter(flips.tolist()).items()))
      + f" total_flips={int(flips.sum())}")
print(f"ST_EVENTS dai_mao_stocks={int((up>0).sum())} dai_mao_events={int(up.sum())} "
      f"zhai_mao_stocks={int((down>0).sum())} zhai_mao_events={int(down.sum())} "
      f"both={int(((up>0)&(down>0)).sum())}")
print(f"ST_STOCKDAYS total_true={int(ISST.sum())} true_and_not_traded={int((ISST&~traded).sum())} "
      f"share={float((ISST&~traded).sum()/ISST.sum()):.4f}")
win = slice(s, e+1)
# 错误口径两类误判(窗口内成交股日): 当前ST股的历史非ST日被误删; 当前非ST股的历史ST日被误纳
wrong_del = int((traded[win] & cur_st[None, :] & ~ISST[win]).sum())
wrong_keep = int((traded[win] & (~cur_st)[None, :] & ISST[win]).sum())
print(f"WRONG_CALIBER currentST_stocks={int(cur_st.sum())} hist_nonST_traded_stockdays_wrongly_deleted={wrong_del} "
      f"currentNonST_everST_stocks={int(((~cur_st)&ever_st).sum())} hist_ST_traded_stockdays_wrongly_kept={wrong_keep}")
for lab, a, b in [("ELIG", elig_pit, elig_wrong), ("CAND", mask_pit, mask_wrong)]:
    aw, bw = a[win], b[win]
    print(f"{lab}_DIFF pit_total={int(aw.sum())} wrong_total={int(bw.sum())} diff_wrong_minus_pit={int(bw.sum()-aw.sum())} "
          f"only_pit={int((aw&~bw).sum())} only_wrong={int((bw&~aw).sum())} "
          f"pit_per_day_median={float(np.median(aw.sum(1))):.1f} wrong_per_day_median={float(np.median(bw.sum(1))):.1f} "
          f"days_with_diff={int((aw.sum(1)!=bw.sum(1)).sum())}/{e-s+1}")

# ---------- (3) 3040锚复现尝试 ----------
print("ANCHOR3040 target proxy=251 ew_terminal 1.3397->1.3543 delta=+0.0146")
proxies = {
    "never_or_stopped_before_2026-12-08": never | stopped,
    "never_or_gap_gt5": never | (stopped & ((T-1-last) > 5)),
    "no_trade_last20d": ~traded[-20:].any(0),
    "no_trade_last60d": ~traded[-60:].any(0),
    "no_trade_in_2026": ~traded[[i for i, x in enumerate(days) if x >= '2026-01-01']].any(0),
    "stopped_before_2026-11-30": (last >= 0) & (last < e),
    "ever_elig_and_never_or_stopped": elig_pit[s:e+1].any(0) & (last < T-1),
}
for k, m in proxies.items():
    print(f"PROXY {k} n={int(m.sum())} diff_vs_251={int(m.sum())-251:+d}")
def ew_terminal(pool, keep):
    m = pool & keep[None, :]
    daily = np.array([Rc[t, m[t-1]].mean() if m[t-1].any() else 0.0 for t in range(s+1, e+1)])
    return float(np.prod(1+daily))
for pool_lab, pool in [("elig_pit", elig_pit), ("traded", traded)]:
    a = ew_terminal(pool, np.ones(N, bool))
    b = ew_terminal(pool, last >= e)          # 事后剔窗口末前已停止交易股
    c = ew_terminal(pool, last >= T-1)        # 事后剔never/停止交易股
    print(f"EW {pool_lab} all={a:.4f} excl_stopped_by_e={b:.4f} excl_never_or_stopped={c:.4f} "
          f"delta_excl_stopped={b-a:+.4f}")
print("ANCHOR_NOTE 上列定义均未同时命中251只与1.3397->1.3543, 差异如上, 3040原始口径未核实")
print("TRIALS audit only, no rule change, no threshold scan to fit anchor")
print("formal_pass=0")
print(f"ELAPSED_SEC {time.time()-t0:.1f}")

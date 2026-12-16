#!/usr/bin/env python3
"""5340 真实ST剔除时点审计: ST戴帽/摘帽日与样本剔除日对齐检查, 只记录事实.
口径: 面板 cache_full5_v2.npz (价格/成交) + bs_aligned_v2.npz 逐日 isST 矩阵 (同5277).
样本剔除规则(审计对象): 成交格中当日 isST=True 即剔除 (PIT当日口径).
检查: (1)漏斗 (2)原始网格翻转可观测性 (3)相邻成交日转换的翻转日->首个成交新状态日
滞后分布(交易日/日历日) (4)剔除滞后/提前k日的泄漏与误剔 (5)快照法(末日/现名/逐年年末)
误纳误剔量级 (6)左右删失. 源头厂商口径与真实戴帽公告日: 本地无, 未核实.
formal_pass=0, 不跑收益, 不改任何冻结定义."""
import csv, os
from collections import Counter
from datetime import date
import numpy as np

W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=False)
C, V = d["C"].astype(float), d["V"].astype(float)
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
ordinals = np.array([date.fromisoformat(x).toordinal() for x in days])
T, N = C.shape
b = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=False)
isST = b["isST"].astype(bool)
assert list(b["days"]) == days and list(b["syms"]) == syms
main = np.array([s[-6:][:3] in ("600", "601", "603", "605", "000", "001", "002", "003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
base = traded & main[None, :]

def q(a):
    a = np.asarray(a, float)
    if len(a) == 0: return "n=0"
    return (f"n={len(a)} min={a.min():.0f} p10={np.percentile(a,10):.1f} median={np.median(a):.1f} "
            f"mean={a.mean():.2f} p90={np.percentile(a,90):.1f} max={a.max():.0f}")

def bins(a):
    a = np.asarray(a, int)
    edges = [(0,0),(1,1),(2,2),(3,5),(6,10),(11,20),(21,10**9)]
    return {f"{lo}" if lo==hi else (f">{lo-1}" if hi>10**8 else f"{lo}-{hi}"):
            int(((a>=lo)&(a<=hi)).sum()) for lo,hi in edges}

# ---------- 1. 漏斗 ----------
print("== FUNNEL ==")
print(f"panel T={T} N={N} {days[0]}..{days[-1]} mainboard_syms={int(main.sum())} grid_cells={T*N}")
print(f"stage1 traded&main cells={int(base.sum())}")
print(f"stage2 PIT当日剔除 isST&traded&main={int((base&isST).sum())} "
      f"({(base&isST).sum()/base.sum():.4f} of stage1)")
print(f"stage3 保留 ~isST&traded&main={int((base&~isST).sum())}")
print(f"isST_cells_all={int(isST.sum())} isST&~traded={int((isST&~traded).sum())} "
      f"syms_ever_ST={int(isST.any(0).sum())} syms_ST_lastday={int(isST[-1].sum())} "
      f"syms_ST_firstday={int(isST[0].sum())}")

# ---------- 2. 原始网格翻转可观测性 ----------
# 原始翻转: isST[t]!=isST[t-1] (不问是否成交). 分类: 翻转日成交 / 翻转日未成交但
# 下次翻转前有新状态成交日 / 下次翻转前(或面板末)从未以新状态成交(不可观测).
print("\n== RAW GRID FLIPS observability ==")
raw = []  # (tag, j, flip_t, first_traded_new_t or None)
for j in range(N):
    flips = np.where(isST[1:, j] != isST[:-1, j])[0] + 1
    for idx, t in enumerate(flips):
        end = flips[idx+1] if idx+1 < len(flips) else T
        cand = np.where(traded[t:end, j] & (isST[t:end, j] == isST[t, j]))[0]
        first = int(t + cand[0]) if len(cand) else None
        raw.append(("dai_mao" if isST[t, j] else "zhai_mao", j, int(t), first))
for tag in ("dai_mao", "zhai_mao"):
    ev = [e for e in raw if e[0] == tag]
    on_day = sum(e[3] == e[2] for e in ev)
    later = sum(e[3] is not None and e[3] > e[2] for e in ev)
    never = sum(e[3] is None for e in ev)
    print(f"{tag}: raw_flips={len(ev)} flip_day_traded={on_day} "
          f"flip_day_not_traded_but_later_observed={later} never_observed_traded={never}")
    lag = [e[3]-e[2] for e in ev if e[3] is not None]
    print(f"  lag_flip_to_first_traded_newstate_tradingdays: {q(lag)} bins={bins(lag)}")
    cal = [int(ordinals[e[3]]-ordinals[e[2]]) for e in ev if e[3] is not None]
    print(f"  lag_flip_to_first_traded_newstate_calendardays: {q(cal)}")

# 原始翻转与成交转换对账: 无前一成交日(首个成交日即新状态) / 从未观测的翻转特征
amt = b["amt"].astype(float)
never = [e for e in raw if e[3] is None]
first_trade_new = []
for tag, j, t, first in raw:
    if first is not None and not traded[:first, j].any():
        first_trade_new.append((tag, j, t, first))
print(f"reconcile: raw_flips={len(raw)} = consecutive_traded_transitions(see below) "
      f"+ never_observed={len(never)} + first_traded_day_is_new_state={len(first_trade_new)} "
      f"(dai_mao={sum(e[0]=='dai_mao' for e in first_trade_new)} "
      f"zhai_mao={sum(e[0]=='zhai_mao' for e in first_trade_new)})")
if never:
    gaps_never = []
    for tag, j, t, _ in never:
        ts = np.where(traded[:, j])[0]
        gaps_never.append(t - int(ts[-1]) if len(ts) else -1)
    print(f"never_observed detail: all_zhai_mao={all(e[0]=='zhai_mao' for e in never)} "
          f"flip_after_last_traded_day={sum(g>0 for g in gaps_never)}/{len(never)} "
          f"gap_flip_minus_last_traded_tradingdays: {q(gaps_never)} "
          f"amt_nan_at_flip={sum(bool(np.isnan(amt[e[2],e[1]])) for e in never)}/{len(never)} "
          f"isST_all_false_after_flip={sum(bool(not isST[e[2]:,e[1]].any()) for e in never)}/{len(never)}")

# ---------- 3. 相邻成交日转换: 剔除日/再纳入日对齐 ----------
# 转换: 同一股票相邻两个成交日 isST 不同. 戴帽时样本剔除日=首个成交ST日,
# 摘帽时再纳入日=首个成交非ST日. flip_t=两成交日之间(含后者)首个新状态网格日.
print("\n== CONSECUTIVE-TRADED-DAY TRANSITIONS exclusion/reinclusion alignment ==")
events = []
for j in range(N):
    ts = np.where(traded[:, j])[0]
    if len(ts) < 2: continue
    st = isST[ts, j]
    for a in range(1, len(ts)):
        if st[a] != st[a-1]:
            prev, curr = int(ts[a-1]), int(ts[a])
            flip = next(t for t in range(prev+1, curr+1) if isST[t, j] == st[a])
            events.append(("dai_mao" if st[a] else "zhai_mao", j, prev, curr, flip))
print(f"transitions={len(events)} dai_mao={sum(e[0]=='dai_mao' for e in events)} "
      f"zhai_mao={sum(e[0]=='zhai_mao' for e in events)} "
      f"syms={len(set(e[1] for e in events))}")
for tag, label in [("dai_mao", "exclusion_day(first traded ST)"),
                   ("zhai_mao", "reinclusion_day(first traded nonST)")]:
    ev = [e for e in events if e[0] == tag]
    gap = [e[3]-e[2] for e in ev]                      # 相邻成交日间隔(交易日)
    lag = [e[3]-e[4] for e in ev]                      # 翻转日->剔除/再纳入日
    cal_gap = [int(ordinals[e[3]]-ordinals[e[2]]) for e in ev]
    cal_lag = [int(ordinals[e[3]]-ordinals[e[4]]) for e in ev]
    print(f"{tag} n={len(ev)} {label}")
    print(f"  gap_prev_traded_to_{label.split('(')[0]}_tradingdays: {q(gap)} bins={bins(gap)}")
    print(f"  gap_calendardays: {q(cal_gap)}")
    print(f"  lag_flagflip_to_exclusion_or_reinclusion_tradingdays: {q(lag)} bins={bins(lag)}")
    print(f"  lag_calendardays: {q(cal_lag)}")
    print(f"  flip_on_resume_day={sum(e[4]==e[3] for e in ev)} "
          f"flip_before_resume_during_suspension={sum(e[4]<e[3] for e in ev)} "
          f"continuous_trading_gap1={sum(e[3]-e[2]==1 for e in ev)}")
    print(f"  by_year={dict(sorted(Counter(days[e[3]][:4] for e in ev).items()))} "
          f"by_month={dict(sorted(Counter(days[e[3]][5:7] for e in ev).items()))}")
# 对齐自检: 剔除日当日必为ST成交格, 前一成交日必为非ST (定义性, 记录以备核)
dai = [e for e in events if e[0] == "dai_mao"]; zhai = [e for e in events if e[0] == "zhai_mao"]
print(f"selfcheck dai_mao exclusion_day isST&traded={sum(bool(isST[e[3],e[1]] and traded[e[3],e[1]]) for e in dai)}/{len(dai)} "
      f"prev_traded_nonST={sum(not isST[e[2],e[1]] for e in dai)}/{len(dai)}")
print(f"selfcheck zhai_mao reinclusion_day ~isST&traded={sum(bool((not isST[e[3],e[1]]) and traded[e[3],e[1]]) for e in zhai)}/{len(zhai)} "
      f"prev_traded_ST={sum(bool(isST[e[2],e[1]]) for e in zhai)}/{len(zhai)}")

# ---------- 4. 剔除时点错位敏感性: 滞后/提前 k 日 ----------
# 若剔除误用 isST[t-k](滞后)或 isST[t+k](提前/未来函数): 泄漏=当日真ST却被保留的成交格,
# 误剔=当日真非ST却被剔除的成交格. 仅在可比窗口内计.
print("\n== EXCLUSION TIMING OFFSET sensitivity (traded&main cells) ==")
for k in (1, 2, 5, 10, 20):
    sl, sh = slice(k, T), slice(0, T-k)          # 滞后: 用 t-k 的标志判 t
    leak = int((base[sl] & isST[sl] & ~isST[sh]).sum())
    wex = int((base[sl] & ~isST[sl] & isST[sh]).sum())
    pit_st = int((base[sl] & isST[sl]).sum()); pit_non = int((base[sl] & ~isST[sl]).sum())
    print(f"lag{k}d: window={days[k]}..{days[-1]} leak_ST_kept={leak} ({leak/pit_st:.4f} of PIT-ST) "
          f"wrong_exclude_nonST={wex} ({wex/pit_non:.4f} of PIT-kept)")
for k in (1, 5):
    sl, sh = slice(0, T-k), slice(k, T)          # 提前: 用 t+k 的标志判 t (未来函数参照)
    leak = int((base[sl] & isST[sl] & ~isST[sh]).sum())
    wex = int((base[sl] & ~isST[sl] & isST[sh]).sum())
    pit_st = int((base[sl] & isST[sl]).sum()); pit_non = int((base[sl] & ~isST[sl]).sum())
    print(f"lead{k}d(lookahead_ref): window={days[0]}..{days[T-k-1]} leak_ST_kept={leak} ({leak/pit_st:.4f} of PIT-ST) "
          f"wrong_exclude_nonST={wex} ({wex/pit_non:.4f} of PIT-kept)")

# ---------- 5. 快照法误纳/误剔量级 ----------
print("\n== SNAPSHOT counterfactual (traded&main cells) ==")
pit_st = int((base & isST).sum()); pit_non = int((base & ~isST).sum())
def snap(tag, s, mask=None):
    s = np.asarray(s, bool); m = base if mask is None else (base & mask)
    ps = int((m & isST).sum()); pn = int((m & ~isST).sum())
    wk = int((m & ~s[None, :] & isST).sum()); we = int((m & s[None, :] & ~isST).sum())
    print(f"{tag}: snap_ST_syms={int(s.sum())} wrong_keep_ST_cells={wk} "
          f"({wk/ps:.4f} of PIT-ST {ps}) wrong_exclude_nonST_cells={we} "
          f"({we/pn:.4f} of PIT-kept {pn}) syms_wrong_keep={int((m & ~s[None,:] & isST).any(0).sum())} "
          f"syms_wrong_exclude={int((m & s[None,:] & ~isST).any(0).sum())}")
snap("lastday_isST_broadcast_all_history", isST[-1])
meta_name = {}
with open(f"{W}/data/meta.csv", newline="") as f:
    for r in csv.DictReader(f):
        meta_name[r["code"].replace(".", "")] = r["name"]
snap_name = np.array(["ST" in meta_name.get(s, "") for s in syms])
print(f"meta.csv rows={len(meta_name)} panel_syms_matched={int(sum(s in meta_name for s in syms))}/{N}")
snap("meta_current_name_ST_broadcast_all_history", snap_name)
# 逐年: 以该年最后一个面板日的 isST 快照广播到该年全年
for y in sorted(set(x[:4] for x in days)):
    idx = [t for t, x in enumerate(days) if x[:4] == y]
    mask = np.zeros((T, 1), bool); mask[idx] = True
    snap(f"yearend_snapshot_within_{y} (snap_day={days[idx[-1]]})", isST[idx[-1]], mask)

# ---------- 6. 删失与 ST 时段 ----------
print("\n== CENSORING / ST spells (traded-day sequence) ==")
first_st_no_prior = last_st = ever = 0
spells = []   # (sym, start_traded_t, end_traded_t, censored_left, censored_right)
for j in range(N):
    ts = np.where(traded[:, j])[0]
    if len(ts) == 0: continue
    st = isST[ts, j]
    if st.any(): ever += 1
    if st[0]: first_st_no_prior += 1          # 首个成交日已ST: 戴帽日在面板/上市前, 左删失
    if st[-1]: last_st += 1                   # 末个成交日仍ST: 右删失
    a = 0
    while a < len(ts):
        if st[a]:
            z = a
            while z + 1 < len(ts) and st[z+1]: z += 1
            spells.append((j, int(ts[a]), int(ts[z]), a == 0, z == len(ts)-1))
            a = z + 1
        else:
            a += 1
print(f"syms_ever_ST_traded={ever} first_traded_day_already_ST(left_censored)={first_st_no_prior} "
      f"last_traded_day_still_ST(right_censored)={last_st}")
closed = [s for s in spells if not s[3] and not s[4]]
print(f"ST_spells_total={len(spells)} closed_spells={len(closed)} "
      f"left_censored_spells={sum(s[3] for s in spells)} right_censored_spells={sum(s[4] for s in spells)}")
print(f"closed_spell_calendar_days(first_to_last_traded_ST): "
      f"{q([int(ordinals[s[2]]-ordinals[s[1]]) for s in closed])}")
print(f"closed_spell_grid_trading_days_span: {q([s[2]-s[1] for s in closed])}")
print("\nsource_vendor_caliber=未核实 (本地无厂商口径文档) "
      "real_announcement_date=未核实 (本地无戴帽/摘帽公告日数据, 转换日仅为 isST 标志翻转日)")
print("formal_pass=0 (ST exclusion timing audit only; facts only; no return rerun)")

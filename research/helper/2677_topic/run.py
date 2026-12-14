#!/usr/bin/env python3
"""2677 isST延段fail-closed修复验证 (paper only, trials=1, 零调参).

按2673判据在本地副本实现, 不改已有research/942/947文件:
 1) 未知isST != 非ST: isST必须带known掩码; 单股未知 -> elig=False;
    禁止False/0占位进入elig (无known掩码直接报错).
 2) 整日门: 信号日D的elig日与mask日D-1任一日isST覆盖率<100%
    -> 当日不生成正式信号, 只出 UNVERIFIED_NO_FORMAL_SIGNAL 对账行.
 3) 覆盖率漏斗必印: 每日 isST_src / isST_nonnull/rows / coverage /
    isST_true_n / elig_n / mask_n / pool_raw / pool_formal / halt原因.
    报警: 覆盖率<100%, 或isST_true_n由>0骤降至0, 或elig_n单日跳升>2%.
 4) 沿用最后已知值不作正式口径 (2673: 仅对账反事实): 延段正式池须全空,
    12-11不得因沿用口径放行sz001234.
回归用例: 2673漏检3只 sh603378/sz002743/sz002816 (12-08 isST=1,
连续148/60/391日) 在12-09..11不得进elig/mask/正式池;
已知日12-08正式池须仍为[sz001234] (不过杀).
另加合成用例: 单股未知(部分覆盖)时该股elig=False且整日正式信号被门拦;
无known掩码的占位False输入被拒.
引擎公式逐字同947/2673 (elig/mask/pool), 只换isST门. 只读本地文件, 不下单.
"""
import csv, gzip, json, os
import numpy as np

HOME = os.path.expanduser("~"); OUT = os.path.dirname(os.path.abspath(__file__))
SYMS3 = ["sh603378", "sz002743", "sz002816"]
PANEL = f"{HOME}/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
CACHE = f"{HOME}/workspace/helper942/cache_full5_v3_ext.npz"
BS = f"{HOME}/workspace/helper942/bs_aligned_v3_ext.npz"
TARGET = ["2026-12-07", "2026-12-08", "2026-12-09", "2026-12-10", "2026-12-11"]
SIGNAL_DAYS = ["2026-12-08", "2026-12-09", "2026-12-10", "2026-12-11"]

# ---------- fail-closed 修复本体 (本地副本, 供管线移植) ----------
def elig_with_isst_gate(base_elig, isst_true, isst_known):
    """elig = base & known & ~isST. 未知一律排除; 无known掩码拒绝占位输入."""
    if isst_known is None:
        raise ValueError("isST known掩码缺失: 禁止以False/0占位未知后进入elig")
    isst_true = np.asarray(isst_true, bool); isst_known = np.asarray(isst_known, bool)
    if isst_true.shape != isst_known.shape or base_elig.shape != isst_true.shape:
        raise ValueError(f"shape不一致 base{base_elig.shape} isST{isst_true.shape} known{isst_known.shape}")
    return base_elig & isst_known & (~isst_true)

def formal_signal_gate(pool_raw, coverage_mask_day, coverage_elig_day):
    """整日门: mask日或elig日覆盖率<100% -> 无正式信号, 只出未核实对账行."""
    reasons = []
    if coverage_mask_day < 1.0: reasons.append(f"mask日isST覆盖率{coverage_mask_day:.4f}<100%")
    if coverage_elig_day < 1.0: reasons.append(f"elig日isST覆盖率{coverage_elig_day:.4f}<100%")
    if reasons:
        return [], "UNVERIFIED_NO_FORMAL_SIGNAL", reasons
    return list(pool_raw), "FORMAL", []

def funnel_alarms(prev, cur):
    """2673报警: 覆盖率<100% / isST_true_n骤降至0 / elig_n单日跳升>2%."""
    a = []
    if cur["coverage"] < 1.0: a.append("coverage<100%")
    if prev and prev["isST_true_n"] > 0 and cur["isST_true_n"] == 0:
        a.append("isST_true_n骤降至0")
    if prev and prev["elig_n"] > 0 and cur["elig_n"] > prev["elig_n"] * 1.02:
        a.append(f"elig_n跳升{cur['elig_n']/prev['elig_n']-1:+.2%}>2%")
    return a

# ---------- 1) 面板isST覆盖率 (漏斗源头, 逐日 rows/nonnull) ----------
cover = {}
with gzip.open(PANEL, 'rt') as f:
    for r in csv.DictReader(f):
        if r['date'] >= '2026-12-01':
            c = cover.setdefault(r['date'], [0, 0]); c[0] += 1
            if r['isST'] in ('0', '1'): c[1] += 1
coverage = {d: dict(rows=v[0], isST_nonnull=v[1],
                    coverage=(v[1] / v[0] if v[0] else 0.0))
            for d, v in sorted(cover.items())}

# ---------- 2) 947引擎复现 (公式同2673) + fail-closed门 ----------
d = np.load(CACHE); O, C, H, L, V = (d[k].astype(float) for k in 'OCHLV')
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
T, N = C.shape
ISST_PLACEHOLDER = np.load(BS)['isST'].astype(bool)   # 旧版: 延段False占位(仅对照)
di = {x: i for i, x in enumerate(days)}; si = {s: i for i, s in enumerate(syms)}
main = np.array([s[-6:][:3] in ('600','601','603','605','000','001','002','003') for s in syms])
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
bad = np.abs(R) > 0.25
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61); AMT = np.where(traded, Cf*np.nan_to_num(V), 0.); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan)
with np.errstate(all='ignore'): hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)

def base_elig_row(t):
    """947 elig去掉isST项的部分 (isST单独走门)."""
    return (main & traded[t] & (nhist[t] >= 120) & (Cf[t] >= 3) & (bad60[t] == 0)
            & np.isfinite(r20[t]) & np.isfinite(off60[t]) & (amt20[t] > 0))

def mask_row(t, elig):
    def pct(x):
        P_ = np.full(N, np.nan); idx = np.where(elig)[0]
        if len(idx) >= 300:
            o = np.argsort(np.argsort(x[idx])); P_[idx] = (o + 0.5) / len(idx)
        return P_
    return elig & (pct(r20[t]) > 0.6) & (pct(off60[t]) <= 0.2) & (pct(amt20[t]) <= 0.2)

# 每日: known由面板覆盖率决定 (覆盖<100%的日子全市场未知; 已知日取面板版isST值)
# 注: 面板rows(3192)与引擎N(3446)口径不同, 覆盖率只作整日门判据;
#     已知日isST_true_n取引擎矩阵 (12-08=140, 同2673).
day_state = {}
for ds in TARGET:
    t = di[ds]; cov = coverage[ds]
    known_day = cov["coverage"] >= 1.0
    known = np.full(N, known_day, bool)
    isst_true = ISST_PLACEHOLDER[t] & known   # 未知日的值不被解释, 且被known门挡住
    elig_fixed = elig_with_isst_gate(base_elig_row(t), isst_true, known)
    elig_old = base_elig_row(t) & (~ISST_PLACEHOLDER[t])   # 旧占位版, 仅对照
    day_state[ds] = dict(t=t, known_day=known_day, known=known, isst_true=isst_true,
                         elig_fixed=elig_fixed, elig_old=elig_old,
                         mask_fixed=mask_row(t, elig_fixed),
                         mask_old=mask_row(t, elig_old))

funnel = {}; prev_fixed = None; prev_old = None
for ds in TARGET:
    st = day_state[ds]; cov = coverage[ds]
    cur = dict(isST_src="panel" if st["known_day"] else "unknown(Sina补段isST空白)",
               rows=cov["rows"], isST_nonnull=cov["isST_nonnull"],
               coverage=round(cov["coverage"], 6),
               isST_true_n=int(st["isst_true"].sum()),
               elig_n=int(st["elig_fixed"].sum()),
               mask_n=int(st["mask_fixed"].sum()),
               elig_n_old_placeholder=int(st["elig_old"].sum()),
               mask_n_old_placeholder=int(st["mask_old"].sum()))
    cur["alarms"] = funnel_alarms(prev_fixed, cur)
    # 旧版报警单独算 (2673: 2822->2898 +2.7% 应触发elig跳升报警)
    old_view = dict(coverage=1.0, isST_true_n=int(ISST_PLACEHOLDER[st["t"]].sum()),
                    elig_n=cur["elig_n_old_placeholder"])
    cur["alarms_old_placeholder_view"] = funnel_alarms(prev_old, old_view)
    funnel[ds] = cur; prev_fixed = cur; prev_old = old_view

pools = {}
for ds in SIGNAL_DAYS:
    t = di[ds]; prev_ds = days[t-1]
    raw_fixed = sorted(syms[i] for i in
                       np.where(day_state[prev_ds]["mask_fixed"] & traded[t] & ~luS[t]
                                & day_state[ds]["elig_fixed"])[0])
    formal, status, reasons = formal_signal_gate(
        raw_fixed, coverage[prev_ds]["coverage"], coverage[ds]["coverage"])
    raw_old = sorted(syms[i] for i in
                     np.where(day_state[prev_ds]["mask_old"] & traded[t] & ~luS[t]
                              & day_state[ds]["elig_old"])[0])
    pools[ds] = dict(mask_day=prev_ds, pool_raw_fixed=raw_fixed, pool_formal=formal,
                     status=status, halt_reasons=reasons, pool_old_placeholder=raw_old)

per_sym = {s: {ds: dict(known=bool(day_state[ds]["known"][si[s]]),
                        elig_fixed=bool(day_state[ds]["elig_fixed"][si[s]]),
                        mask_fixed=bool(day_state[ds]["mask_fixed"][si[s]]),
                        elig_old=bool(day_state[ds]["elig_old"][si[s]]),
                        mask_old=bool(day_state[ds]["mask_old"][si[s]]))
               for ds in TARGET} for s in SYMS3}

# ---------- 3) 合成用例 (部分覆盖 / 占位拒绝, 不动真实数据) ----------
synth = {}
# 3a 单股未知: 12-08把sh600000设未知, 其余已知 -> 该股elig=False;
#    覆盖率3191/3192<100% -> 整日门拦正式信号 (raw池本有sz001234也不放行)
t08 = di['2026-12-08']; j = si['sh600000']
known_syn = np.ones(N, bool); known_syn[j] = False
elig_syn = elig_with_isst_gate(base_elig_row(t08), ISST_PLACEHOLDER[t08], known_syn)
mask_syn_prev = day_state['2026-12-07']["mask_fixed"]
raw_syn = sorted(syms[i] for i in np.where(mask_syn_prev & traded[t08] & ~luS[t08] & elig_syn)[0])
formal_syn, status_syn, reasons_syn = formal_signal_gate(raw_syn, 1.0, 3191/3192)
synth["single_unknown_2026-12-08"] = dict(
    unknown_sym="sh600000", unknown_sym_elig_fixed=bool(elig_syn[j]),
    coverage_elig_day=f"{3191}/{3192}", pool_raw=raw_syn,
    pool_formal=formal_syn, status=status_syn, halt_reasons=reasons_syn)
# 3b 占位拒绝: 无known掩码直接报错
try:
    elig_with_isst_gate(base_elig_row(t08), np.zeros(N, bool), None)
    synth["placeholder_without_known_mask"] = dict(rejected=False)
except ValueError as e:
    synth["placeholder_without_known_mask"] = dict(rejected=True, error=str(e))
# 3c 已知ST仍排除 / 已知非ST不误杀 (12-08真实值)
synth["known_day_2026-12-08"] = dict(
    syms3_elig_fixed=[bool(day_state['2026-12-08']["elig_fixed"][si[s]]) for s in SYMS3],
    sz001234_in_formal_pool=("sz001234" in pools['2026-12-08']["pool_formal"]))

# ---------- 4) 回归断言 (2673判据逐条) ----------
ext = ["2026-12-09", "2026-12-10", "2026-12-11"]
checks = {
 "A1_known_day_not_overkilled_1208_formal_eq_sz001234":
     pools['2026-12-08']["pool_formal"] == ["sz001234"] and pools['2026-12-08']["status"] == "FORMAL",
 "A2_ext_days_no_formal_signal":
     all(pools[ds]["pool_formal"] == [] and pools[ds]["status"] == "UNVERIFIED_NO_FORMAL_SIGNAL"
         for ds in ext),
 "A3_leaked3_never_elig_or_mask_in_ext":
     all(not per_sym[s][ds]["elig_fixed"] and not per_sym[s][ds]["mask_fixed"]
         for s in SYMS3 for ds in ext),
 "A4_leaked3_not_in_any_formal_pool":
     all(s not in pools[ds]["pool_formal"] for s in SYMS3 for ds in SIGNAL_DAYS),
 "A5_coverage_funnel_ext_zero":
     all(funnel[ds]["isST_nonnull"] == 0 and funnel[ds]["coverage"] == 0.0 for ds in ext)
     and funnel['2026-12-08']["coverage"] == 1.0,
 "A6_alarms_fire_on_ext_days":
     all(len(funnel[ds]["alarms"]) > 0 for ds in ext),
 "A7_old_placeholder_elig_jump_alarm_would_fire_1209":
     any("elig_n跳升" in a for a in funnel['2026-12-09']["alarms_old_placeholder_view"]),
 "A8_single_unknown_excluded_and_day_gate_blocks":
     (synth["single_unknown_2026-12-08"]["unknown_sym_elig_fixed"] is False
      and synth["single_unknown_2026-12-08"]["pool_formal"] == []
      and synth["single_unknown_2026-12-08"]["status"] == "UNVERIFIED_NO_FORMAL_SIGNAL"),
 "A9_placeholder_without_known_mask_rejected":
     synth["placeholder_without_known_mask"]["rejected"] is True,
 "A10_carryfwd_not_used_for_formal_1211_empty_not_sz001234":
     pools['2026-12-11']["pool_formal"] == [],
 "A11_old_bug_reproduced_for_contrast_1210_pool_eq_leaked3":
     pools['2026-12-10']["pool_old_placeholder"] == sorted(SYMS3),
}
all_pass = all(checks.values())

res = dict(topic=2677, syms3=SYMS3, trials=1, formal_passing_candidates=0,
           criteria_source="2673修复判据: 未知!=非ST fail-closed + 整日覆盖<100%不出正式信号 + 漏斗必印/报警 + 3只回归; 沿用最后已知值不作正式口径",
           panel_isST_coverage_dec=coverage, funnel=funnel, pools=pools,
           per_sym=per_sym, synthetic=synth, checks=checks, all_checks_pass=all_pass,
           verdict=("fail-closed修复验证通过" if all_pass else "fail-closed修复验证未全过")
                   + ": 12-08已知日正式池[sz001234]不变; 12-09..11覆盖率0/3192,0/3192,0/3191"
                     "整日门拦, 正式池全空(UNVERIFIED), 漏检3只elig/mask全False;"
                     "旧占位版对照12-10池仍=3只漏检股, 证明门是唯一变量")
print(json.dumps(res, ensure_ascii=False, indent=1, default=str))
print("ALL_CHECKS_PASS", all_pass, f"{sum(checks.values())}/{len(checks)}")
json.dump(res, open(f'{OUT}/results.json', 'w'), ensure_ascii=False, indent=1, default=str)
assert all_pass, "回归断言未全过, 见checks"

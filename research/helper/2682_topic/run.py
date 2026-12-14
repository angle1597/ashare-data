#!/usr/bin/env python3
"""2682 fail-closed选池dry-run (paper only, trials=1, 零调参, 不出正式信号).

2677实现(elig_with_isst_gate/formal_signal_gate/funnel_alarms, 逐字移植)
接09:32选池本地副本(947引擎公式同2673/2677: pool=mask[D-1]&traded[D]
&~luS[D]&elig[D]), 对信号日2026-12-09/10/11/14逐日跑:
 - 覆盖漏斗(isST_src/nonnull/rows/coverage/isST_true_n/elig_n/mask_n/报警)
 - 正式名单 vs 观察名单分离: 正式=2677整日门结果; 观察=旧占位版池与
   沿用最后已知isST反事实池, 仅对账标注, 不得作信号/纸面收益/命中统计.
数据: 2679本地面板OHLCV至12-14(1504x3446, 与942延段12-09..11逐值全等,
本脚本复核) + bs_aligned_v2 isST已知至12-08(known掩码显式, 延段未知,
不填False占位) + data-3y面板逐日isST覆盖率. 不改任何已有文件
(输入文件SHA前后复核), 不下单、不动真钱.
时点注: 947池公式含elig[D]/traded[D](D日收盘量), 本dry-run为收盘后
本地重放; 09:32盘前可判的只有mask日(D-1)覆盖, 脚本另印preopen_gate
与close_gate两层, 不把重放结果冒充盘前可得信号.
"""
import csv, gzip, hashlib, json, os
import numpy as np

HOME = os.path.expanduser("~"); OUT = os.path.dirname(os.path.abspath(__file__))
SYMS3 = ["sh603378", "sz002743", "sz002816"]  # 2673漏检3只
PANEL3Y = f"{HOME}/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
PANEL2679 = f"{HOME}/workspace/helper2679/cache_full5_v2_plus_20261209_20261214.npz"
CACHE942 = f"{HOME}/workspace/helper942/cache_full5_v3_ext.npz"
BS_V2 = f"{HOME}/workspace/18w-work/bs_aligned_v2.npz"
FUNNEL_DAYS = ["2026-12-08", "2026-12-09", "2026-12-10", "2026-12-11", "2026-12-14"]
SIGNAL_DAYS = ["2026-12-09", "2026-12-10", "2026-12-11", "2026-12-14"]
# 2677旧占位版池(回归锚, 引2677 results.json)
ANCHOR_2677_OLD_POOL = {
    "2026-12-09": ["sh603900", "sz001234", "sz002999"],
    "2026-12-10": ["sh603378", "sz002743", "sz002816"],
    "2026-12-11": ["sh603378", "sz001234", "sz002743", "sz002816"],
}

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""): h.update(chunk)
    return h.hexdigest()

INPUTS = [PANEL3Y, PANEL2679, CACHE942, BS_V2]
sha_before = {os.path.basename(p): sha(p) for p in INPUTS}

# ---------- 2677 fail-closed实现(逐字移植, 本地副本) ----------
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

# ---------- 1) data-3y面板isST覆盖率 ----------
cover = {}
with gzip.open(PANEL3Y, "rt") as f:
    for r in csv.DictReader(f):
        if r["date"] >= "2026-12-01":
            c = cover.setdefault(r["date"], [0, 0]); c[0] += 1
            if r["isST"] in ("0", "1"): c[1] += 1
coverage = {d: dict(rows=v[0], isST_nonnull=v[1],
                    coverage=(v[1] / v[0] if v[0] else 0.0))
            for d, v in sorted(cover.items())}

# ---------- 2) 2679面板 + isST known掩码(已知至12-08, 延段未知) ----------
d = np.load(PANEL2679); O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(BS_V2)
assert [str(x)[:10] for x in bs["days"]][-1] == "2026-12-08"
assert (bs["syms"] == d["syms"]).all()
ISST = np.zeros((T, N), bool); KNOWN = np.zeros((T, N), bool)
ISST[:1500] = bs["isST"].astype(bool); KNOWN[:1500] = True  # 延段值不解释, known=False
# 2679面板 vs 942延段 12-09..11 逐值复核(回归锚的数据前提)
d942 = np.load(CACHE942)
panel_vs_942_maxdiff = {}
for k in "OCHLV":
    a, b = d[k][1500:1503].astype(float), d942[k][1500:1503].astype(float)
    panel_vs_942_maxdiff[k] = float(np.nanmax(np.abs(a - b)))
    assert (np.isnan(a) == np.isnan(b)).all()

di = {x: i for i, x in enumerate(days)}; si = {s: i for i, s in enumerate(syms)}
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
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
with np.errstate(all="ignore"): hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)

def base_elig_row(t):
    return (main & traded[t] & (nhist[t] >= 120) & (Cf[t] >= 3) & (bad60[t] == 0)
            & np.isfinite(r20[t]) & np.isfinite(off60[t]) & (amt20[t] > 0))

def mask_row(t, elig):
    def pct(x):
        P_ = np.full(N, np.nan); idx = np.where(elig)[0]
        if len(idx) >= 300:
            o = np.argsort(np.argsort(x[idx])); P_[idx] = (o + 0.5) / len(idx)
        return P_
    return elig & (pct(r20[t]) > 0.6) & (pct(off60[t]) <= 0.2) & (pct(amt20[t]) <= 0.2)

# 每日三口径elig/mask: formal(fail-closed) / obs_placeholder(旧占位,仅对账)
# / obs_carryfwd(沿用12-08最后已知isST,仅对账反事实,2673不作正式口径)
LAST_KNOWN_ISST = ISST[di["2026-12-08"]]
day_state = {}
for ds in FUNNEL_DAYS:
    t = di[ds]; base = base_elig_row(t)
    elig_f = elig_with_isst_gate(base, ISST[t], KNOWN[t])
    elig_p = base & (~ISST[t])                    # 未知日ISST全False=旧占位复现
    elig_c = base & (~LAST_KNOWN_ISST) if not KNOWN[t].any() else elig_f
    day_state[ds] = dict(t=t, elig_formal=elig_f, elig_obs_placeholder=elig_p,
                         elig_obs_carryfwd=elig_c,
                         mask_formal=mask_row(t, elig_f),
                         mask_obs_placeholder=mask_row(t, elig_p),
                         mask_obs_carryfwd=mask_row(t, elig_c))

funnel = {}; prev = None; prev_old = None
for ds in FUNNEL_DAYS:
    st = day_state[ds]; cov = coverage[ds]; t = st["t"]
    cur = dict(isST_src="panel" if KNOWN[t].any() else "unknown(Sina补段isST空白)",
               rows=cov["rows"], isST_nonnull=cov["isST_nonnull"],
               coverage=round(cov["coverage"], 6),
               isST_true_n=int((ISST[t] & KNOWN[t]).sum()),
               elig_n=int(st["elig_formal"].sum()),
               mask_n=int(st["mask_formal"].sum()),
               elig_n_obs_placeholder=int(st["elig_obs_placeholder"].sum()),
               mask_n_obs_placeholder=int(st["mask_obs_placeholder"].sum()),
               elig_n_obs_carryfwd=int(st["elig_obs_carryfwd"].sum()),
               mask_n_obs_carryfwd=int(st["mask_obs_carryfwd"].sum()))
    cur["alarms"] = funnel_alarms(prev, cur)
    old_view = dict(coverage=1.0, isST_true_n=int(ISST[t].sum()),
                    elig_n=cur["elig_n_obs_placeholder"])
    cur["alarms_obs_placeholder_view"] = funnel_alarms(prev_old, old_view)
    funnel[ds] = cur; prev = cur; prev_old = old_view

def pool(ds, kind):
    t = di[ds]; prev_ds = days[t-1]
    return sorted(syms[i] for i in np.where(
        day_state[prev_ds][f"mask_{kind}"] & traded[t] & ~luS[t]
        & day_state[ds][f"elig_{kind}"])[0])

daily = {}
for ds in SIGNAL_DAYS:
    t = di[ds]; prev_ds = days[t-1]
    raw_formal = pool(ds, "formal")
    formal, status, reasons = formal_signal_gate(
        raw_formal, coverage[prev_ds]["coverage"], coverage[ds]["coverage"])
    obs_p = pool(ds, "obs_placeholder"); obs_c = pool(ds, "obs_carryfwd")
    daily[ds] = dict(
        mask_day=prev_ds,
        coverage_mask_day=coverage[prev_ds], coverage_elig_day=coverage[ds],
        # 09:32盘前层: 只看mask日覆盖(elig日当日isST盘前本就未得)
        preopen_gate_0932=("HALT_mask_day_coverage<100%"
                           if coverage[prev_ds]["coverage"] < 1.0
                           else "PASS_mask_day_only_elig_day_unverified"),
        pool_raw_formal=raw_formal, pool_formal=formal, status=status,
        halt_reasons=reasons,
        obs_placeholder_pool=obs_p, obs_carryfwd_pool=obs_c,
        obs_label="OBSERVATION_ONLY_UNVERIFIED_NOT_A_SIGNAL",
        leaked3_in_formal=[s for s in SYMS3 if s in formal],
        leaked3_in_obs_placeholder=[s for s in SYMS3 if s in obs_p],
        leaked3_in_obs_carryfwd=[s for s in SYMS3 if s in obs_c],
        formal_obs_disjoint=not (set(formal) & (set(obs_p) | set(obs_c))) or formal == [],
    )

# 占位拒绝合成核(同2677 A9)
try:
    elig_with_isst_gate(base_elig_row(di["2026-12-08"]), np.zeros(N, bool), None)
    placeholder_rejected = False
except ValueError:
    placeholder_rejected = True

sha_after = {os.path.basename(p): sha(p) for p in INPUTS}
checks = {
 "B1_formal_empty_all_4_signal_days":
     all(daily[ds]["pool_formal"] == [] and
         daily[ds]["status"] == "UNVERIFIED_NO_FORMAL_SIGNAL" for ds in SIGNAL_DAYS),
 "B2_coverage_zero_1209_1214":
     all(coverage[ds]["isST_nonnull"] == 0 and coverage[ds]["coverage"] == 0.0
         for ds in SIGNAL_DAYS) and coverage["2026-12-08"]["coverage"] == 1.0,
 "B3_elig_mask_formal_zero_unknown_days":
     all(funnel[ds]["elig_n"] == 0 and funnel[ds]["mask_n"] == 0 for ds in SIGNAL_DAYS),
 "B4_alarms_fire_all_unknown_days":
     all(len(funnel[ds]["alarms"]) > 0 for ds in SIGNAL_DAYS),
 "B5_obs_placeholder_matches_2677_anchor_1209_1211":
     all(daily[ds]["obs_placeholder_pool"] == ANCHOR_2677_OLD_POOL[ds]
         for ds in ANCHOR_2677_OLD_POOL),
 "B6_panel2679_vs_942_ext_exact_1209_1211":
     all(v == 0.0 for v in panel_vs_942_maxdiff.values()),
 "B7_leaked3_never_in_formal":
     all(daily[ds]["leaked3_in_formal"] == [] for ds in SIGNAL_DAYS),
 "B8_leaked3_never_in_obs_carryfwd":
     all(daily[ds]["leaked3_in_obs_carryfwd"] == [] for ds in SIGNAL_DAYS),
 "B9_preopen_halt_1210_1211_1214_mask_day_unknown":
     all(daily[ds]["preopen_gate_0932"].startswith("HALT")
         for ds in ["2026-12-10", "2026-12-11", "2026-12-14"])
     and daily["2026-12-09"]["preopen_gate_0932"].startswith("PASS"),
 "B10_placeholder_without_known_mask_rejected": placeholder_rejected,
 "B11_inputs_unchanged_sha": sha_before == sha_after,
 "B12_formal_obs_separated":
     all(daily[ds]["formal_obs_disjoint"] and
         daily[ds]["obs_label"] == "OBSERVATION_ONLY_UNVERIFIED_NOT_A_SIGNAL"
         for ds in SIGNAL_DAYS),
}
all_pass = all(checks.values())
res = dict(
    topic=2682, trials=1, formal_passing_candidates=0, formal_signals_emitted=0,
    dry_run=True,
    note="正式名单全空不出信号; 观察名单(占位版/沿用版)仅对账, 不计纸面收益/命中; "
         "947池公式含D日收盘量, 为收盘重放dry-run, 09:32盘前层只判mask日覆盖",
    panel_shape=[T, N], panel_days=[days[0], days[-1]],
    panel_vs_942_ext_maxdiff=panel_vs_942_maxdiff,
    isST_known_through="2026-12-08", isST_true_n_2026_12_08=int(LAST_KNOWN_ISST.sum()),
    coverage_dec=coverage, funnel=funnel, daily=daily,
    placeholder_without_known_mask_rejected=placeholder_rejected,
    inputs_sha256_before=sha_before, inputs_sha256_after=sha_after,
    inputs_unchanged=sha_before == sha_after,
    checks=checks, all_checks_pass=all_pass,
    verdict=("fail-closed dry-run完成: 信号日12-09/10/11/14 isST覆盖全0% "
             "(0/3192,0/3192,0/3191,0/3191), 正式名单4/4全空"
             "(UNVERIFIED_NO_FORMAL_SIGNAL, 正式信号0); 观察名单与正式分离, "
             "占位版12-09..11与2677锚逐日一致, 12-14观察池见daily; "
             "09:32盘前层12-10/11/14因mask日覆盖0%即HALT, "
             "12-09仅mask日过、elig日未核实仍不出正式信号"
             if all_pass else "dry-run断言未全过, 见checks"))
print(json.dumps(res, ensure_ascii=False, indent=1, default=str))
print("ALL_CHECKS_PASS", all_pass, f"{sum(checks.values())}/{len(checks)}")
json.dump(res, open(f"{OUT}/results.json", "w"), ensure_ascii=False, indent=1, default=str)
assert all_pass, "断言未全过, 见checks"

#!/usr/bin/env python3
"""5097: W22/W23单笔周放大审计(续5092),只审计,formal_pass=0,不立规则/不扫阈值。
口径沿5092: 台账5062 seed0已平仓913笔; 周等权指数=按entry_date ISO周分组,
周收益=该周入场笔(gross_r-cost)等权均值,净值按有入场周连乘(非8槽真实组合)。
焦点两单笔周: 2026W22 sz001225、2026W23 sh600983(脚本断言各周仅此1笔)。
权重反事实(均为描述性记账对照,非真实组合/非规则):
 A 仅两单笔周按1/8槽缩放: 该周收益改为 r/8,其余6周不变,8周连乘;
 B 全部周按槽位占用缩放: 周收益改为 (n/8)*周均 = 该周笔收益和/8,8周连乘;
 C 按笔数加权替代周等权: (C1)周收益以笔数n为权加权平均后连乘8次 (1+r_w)^8;
    (C2)逐笔等权几何: exp(8*mean(log(1+r_i))) 即 prod(1+r_i)^(8/21);
    (C3)逐笔等权算术: (1+mean(r_i))^8。
等权对照沿5066/5092: 9y缓存主板/含退市/PIT isST[t-1]/|R|<=0.25坏值剔除/
每日等权再平衡; 逐笔匹配持有期等权=entry收盘后至exit收盘日等权连乘。
同期随机沿5092合格池(主板/非ST[t-1]/价>=3/入出场价有限,同入出场日):
单笔分位用合格池全枚举精确计算(扣0.5%); 两笔均值/两周连乘/8周因子分位用
seed=5097抽样20000次(其余19笔/6周固定为实测时另报条件分位)。
"""
import csv, math, os, statistics as st
from collections import defaultdict
from datetime import date
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
LEDGER = os.environ.get("LEDGER_62", os.path.normpath(os.path.join(
    HERE, "..", "..", "helper-20261216-1317", "5062_task", "ledger_62_seed0.csv")))
P1 = os.path.expanduser("~/workspace/18w-work/data/cache_full5_9y.npz")
P2 = os.path.expanduser("~/workspace/18w-work/bs_aligned_9y.npz")
rows = list(csv.DictReader(open(LEDGER)))
closed = [r for r in rows if r["status"] == "closed"]
assert max(abs(float(r["net_r_05"]) - (float(r["gross_r"]) - 0.005)) for r in closed) < 1e-9
print(f"ledger={LEDGER}")
print(f"ledger rows={len(rows)} closed={len(closed)} open_excluded={len(rows)-len(closed)}")
for r in closed:
    r["_gross"] = float(r["gross_r"]); r["_net"] = float(r["net_r_05"])
    iso = date.fromisoformat(r["entry_date"]).isocalendar(); r["_wk"] = (iso[0], iso[1])
    r["_month"] = r["entry_date"][:7]

def wk_mon(w): return date.fromisocalendar(w[0], w[1], 1)
def tstat(xs):
    return st.mean(xs)/(st.stdev(xs)/math.sqrt(len(xs))) if len(xs) > 1 and st.stdev(xs) > 0 else float("nan")
def weekly(cost=0.005):
    wk = defaultdict(list)
    for r in closed: wk[r["_wk"]].append(r["_gross"] - cost)
    out, nav = [], 1.0
    for w in sorted(wk):
        wr = st.mean(wk[w]); nav *= 1 + wr
        out.append(dict(wk=w, ret=wr, nav=nav, n=len(wk[w]), tot=sum(wk[w])))
    return out
def stats(rs, label):
    net = [r["_net"] for r in rs]; hits = [x for x in net if x > 0]; losses = [x for x in net if x < 0]
    wk = defaultdict(list)
    for r in rs: wk[r["_wk"]].append(r["_net"])
    wm = [st.mean(v) for v in wk.values()]
    pf = sum(hits)/abs(sum(losses)) if losses else float("nan")
    print(f"{label}: n={len(rs)} weeks={len(wk)} net_mean={st.mean(net):+.6f} net_med={st.median(net):+.6f} "
          f"winrate={len(hits)/len(rs):.4f} PF={pf:.4f} week_t={tstat(wm):+.4f} "
          f"neg_weeks={sum(x<0 for x in wm)}/{len(wm)}")
    return wm

S = weekly(); sidx = {s["wk"]: i for i, s in enumerate(S)}
peak_wk, trough_wk = (2026, 6), (2026, 47)
seg_log = math.log(S[sidx[trough_wk]]["nav"]/S[sidx[peak_wk]]["nav"])
focus_wks = [s for s in S if wk_mon(s["wk"]).isoformat()[:7] in ("2026-05", "2026-06")
             and peak_wk < s["wk"] <= trough_wk]
focus = [r for r in closed if r["_wk"] in {s["wk"] for s in focus_wks}]
assert len(focus) == 21 and len(focus_wks) == 8
mj_log = sum(math.log(1+s["ret"]) for s in focus_wks)
obs_factor = math.prod(1+s["ret"] for s in focus_wks)
print(f"\nfocus weeks={[s['wk'] for s in focus_wks]} n={len(focus)} "
      f"entry {min(r['entry_date'] for r in focus)}..{max(r['entry_date'] for r in focus)} "
      f"exit {min(r['exit_date'] for r in focus)}..{max(r['exit_date'] for r in focus)}")
print(f"seg_log(2026W06->W47)={seg_log:+.6f} mayjun_log={mj_log:+.6f} "
      f"log_share_seg={mj_log/seg_log:.4f} obs_week_equal_factor={obs_factor:.6f} cum={obs_factor-1:+.6f}")
print(f"nav_peak_W06={S[sidx[peak_wk]]['nav']:.6f} nav_W18={S[sidx[(2026,18)]]['nav']:.6f} "
      f"dd_W18={S[sidx[(2026,18)]]['nav']/S[sidx[peak_wk]]['nav']-1:+.6f} "
      f"nav_W27={S[sidx[(2026,27)]]['nav']:.6f} dd_W27={S[sidx[(2026,27)]]['nav']/S[sidx[peak_wk]]['nav']-1:+.6f} "
      f"depth_seg={S[sidx[trough_wk]]['nav']/S[sidx[peak_wk]]['nav']-1:+.6f}")

# ---- 焦点两单笔周逐笔 ----
targets = [((2026, 22), "sz001225"), ((2026, 23), "sh600983")]
trows = []
for wk, code in targets:
    rs = [r for r in closed if r["_wk"] == wk]
    assert len(rs) == 1 and rs[0]["code"] == code, (wk, [(r["code"]) for r in rs])
    trows.append(rs[0])
for r in trows:
    print(f"TARGET wk={r['_wk']} {r['entry_date']} {r['code']} exit={r['exit_date']} "
          f"hold={r['hold_days']} defer={r['defer_days']} gross={r['_gross']:+.6f} "
          f"net_cost0.25%={r['_gross']-0.0025:+.6f} net_cost0.5%={r['_net']:+.6f} "
          f"net_cost1%={r['_gross']-0.01:+.6f} cap_ent={r['cap_ent']} burst={r['burst_signal_day']} "
          f"cand_prev={r['cand_prev_day']} log={math.log(1+r['_net']):+.6f} "
          f"log_share_mayjun={math.log(1+r['_net'])/mj_log:.4f} log_share_seg={math.log(1+r['_net'])/seg_log:.4f}")
two_log = sum(math.log(1+r["_net"]) for r in trows)
print(f"TWO combined: net_mean={st.mean([r['_net'] for r in trows]):+.6f} "
      f"two_week_factor={math.prod(1+r['_net'] for r in trows):.6f} "
      f"two_week_cum={math.prod(1+r['_net'] for r in trows)-1:+.6f} log={two_log:+.6f} "
      f"log_share_mayjun={two_log/mj_log:.4f} log_share_seg={two_log/seg_log:.4f} "
      f"share_of_21trade_gross_loss={sum(r['_net'] for r in trows)/sum(r['_net'] for r in focus if r['_net']<0):.4f}")
rest_wks = [s for s in focus_wks if s["wk"] not in {(2026,22),(2026,23)}]
print(f"rest6weeks factor={math.prod(1+s['ret'] for s in rest_wks):.6f} "
      f"cum={math.prod(1+s['ret'] for s in rest_wks)-1:+.6f} "
      f"rest19trades net_mean={st.mean([r['_net'] for r in focus if r not in trows]):+.6f}")
# 权重放大倍数(记账权重,非收益)
print(f"weight: week_equal_single_trade=1.0000 vs slot_1/8=0.1250 ratio={1/0.125:.2f}x "
      f"vs per_trade_1/21={1/21:.4f} ratio={21:.2f}x vs week_share_1/8weeks={1/8:.4f}")
# 逐笔等权log份额对照: 两笔log占21笔log和之比(注意正收益笔log为正,分母为净log和)
all_log = sum(math.log(1+r["_net"]) for r in focus)
print(f"per_trade_log: sum_log21={all_log:+.6f} two_log_share_of_sumlog21={two_log/all_log:.4f} "
      f"each={[round(math.log(1+r['_net'])/all_log,4) for r in trows]}")

# ---- 权重反事实因子(成本三档) ----
print("\n== counterfactual factors (descriptive accounting only) ==")
for cost in (0.0025, 0.005, 0.01, 0.0):
    sc = {s["wk"]: s for s in weekly(cost)}
    fw = [sc[s["wk"]] for s in focus_wks]
    rs = [r["_gross"]-cost for r in focus]
    obs = math.prod(1+s["ret"] for s in fw)
    a = math.prod((1+s["ret"]/8) if s["wk"] in {(2026,22),(2026,23)} else (1+s["ret"]) for s in fw)
    a_all_single = math.prod((1+s["ret"]/8) if s["n"] == 1 else (1+s["ret"]) for s in fw)
    b = math.prod(1+s["tot"]/8 for s in fw)
    r_w = sum(s["n"]*s["ret"] for s in fw)/sum(s["n"] for s in fw)
    c1 = (1+r_w)**8
    c2 = math.exp(8*st.mean([math.log(1+x) for x in rs]))
    c3 = (1+st.mean(rs))**8
    print(f"cost={cost:.4f}: obs_week_equal={obs:.6f} cum={obs-1:+.6f} | "
          f"A_two_single_1/8={a:.6f} cum={a-1:+.6f} A/obs={a/obs:.4f} | "
          f"A2_all3single_1/8={a_all_single:.6f} cum={a_all_single-1:+.6f} | "
          f"B_all_slot_sum/8={b:.6f} cum={b-1:+.6f} B/obs={b/obs:.4f} | "
          f"C1_nweighted_weekmean={r_w:+.6f} C1_factor8={c1:.6f} cum={c1-1:+.6f} | "
          f"C2_pertrade_geo_factor8={c2:.6f} cum={c2-1:+.6f} | "
          f"C3_pertrade_arith_factor8={c3:.6f} cum={c3-1:+.6f} | "
          f"trade_mean={st.mean(rs):+.6f} week_mean={st.mean([s['ret'] for s in fw]):+.6f}")
# 仅两周本身的缩放对照(0.5%)
for r in trows:
    print(f"scale {r['_wk']} {r['code']}: full_factor={1+r['_net']:.6f} log={math.log(1+r['_net']):+.6f} | "
          f"1/8slot_ret={r['_net']/8:+.6f} factor={1+r['_net']/8:.6f} log={math.log(1+r['_net']/8):+.6f} "
          f"log_ratio_full_over_slot={math.log(1+r['_net'])/math.log(1+r['_net']/8):.4f} | "
          f"1/21_ret={r['_net']/21:+.6f} factor={1+r['_net']/21:.6f}")

# ---- 等权 + 随机池(沿5092) ----
d = np.load(P1); b_ = np.load(P2)
C = d["C"].astype(float); days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
ISST = b_["isST"].astype(bool)
assert b_["days"].tolist() == days and b_["syms"].tolist() == syms
T, N = C.shape; didx = {x: i for i, x in enumerate(days)}
main = np.array([x[-6:][:3] in ("600","601","603","605","000","001","002","003") for x in syms])
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1
R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
prev_fin = np.zeros_like(C, bool); prev_fin[1:] = np.isfinite(Cf[:-1])
valid = np.isfinite(C) & prev_fin & ~bad
ISST_prev = np.zeros_like(ISST); ISST_prev[1:] = ISST[:-1]
sel = main[None, :] & valid & ~ISST_prev
ew_daily = np.array([Rc[t, sel[t]].mean() if sel[t].any() else 0.0 for t in range(T)])
print(f"\nEW cache shape=({T},{N}) days {days[0]}..{days[-1]} mainboard={int(main.sum())}")
def ew_between(d0, d1):
    i0, i1 = didx[d0], didx[d1]
    return float(np.prod(1+ew_daily[i0+1:i1+1])-1), i1-i0
for ym in ("2026-05", "2026-06"):
    idx = [i for i, x in enumerate(days) if x.startswith(ym)]
    print(f"EW calendar {ym}: ret={float(np.prod(1+ew_daily[idx])-1):+.6f}")
for r in focus:
    r["_ew_match"], r["_ew_days"] = ew_between(r["entry_date"], r["exit_date"])
pools = {}
for r in focus:
    i0, i1 = didx[r["entry_date"]], didx[r["exit_date"]]
    pool = np.where(main & ~ISST_prev[i0] & np.isfinite(C[i0]) & np.isfinite(Cf[i0])
                    & np.isfinite(Cf[i1]) & (Cf[i0] >= 3))[0]
    pools[r["seq"]] = Cf[i1, pool]/Cf[i0, pool]-1-0.005
print("\n== two trades vs EW matched + exact random pool (0.5% cost) ==")
for r in trows:
    a = pools[r["seq"]]
    print(f"{r['_wk']} {r['entry_date']} {r['code']} exit={r['exit_date']}: net05={r['_net']:+.6f} "
          f"EW_match={r['_ew_match']:+.6f} excess={r['_net']-r['_ew_match']:+.6f} ew_days={r['_ew_days']} | "
          f"pool_n={len(a)} pool_mean={a.mean():+.6f} pool_med={np.median(a):+.6f} "
          f"pool_p10={np.quantile(a,0.10):+.6f} pool_p90={np.quantile(a,0.90):+.6f} "
          f"pool_sd={a.std(ddof=1):.6f} pct_pool_le_obs={float((a<=r['_net']).mean()):.4f} "
          f"pct_pool_le_EWmatch={float((a<=r['_ew_match']).mean()):.4f} "
          f"z_vs_pool={(r['_net']-a.mean())/a.std(ddof=1):+.4f} "
          f"share_pool_pos={float((a>0).mean()):.4f}")
diffs2 = [r["_net"]-r["_ew_match"] for r in trows]
print(f"TWO vs EW: EW_mean={st.mean([r['_ew_match'] for r in trows]):+.6f} "
      f"net_mean={st.mean([r['_net'] for r in trows]):+.6f} diff_mean={st.mean(diffs2):+.6f} "
      f"diffs={[round(x,6) for x in diffs2]} paired_t_n2_descriptive_only={tstat(diffs2):+.4f}")
diffs21 = [r["_net"]-r["_ew_match"] for r in focus]
wk_diff = [s["ret"]-st.mean([r["_ew_match"] for r in focus if r["_wk"] == s["wk"]]) for s in focus_wks]
print(f"MAYJUN21 vs EW: EW_mean={st.mean([r['_ew_match'] for r in focus]):+.6f} "
      f"diff_mean={st.mean(diffs21):+.6f} paired_t={tstat(diffs21):+.4f} n=21 "
      f"excess_pos={sum(x>0 for x in diffs21)}/21")
print(f"MAYJUN8wk vs EW: diff_mean={st.mean(wk_diff):+.6f} t={tstat(wk_diff):+.4f} n_weeks=8 "
      f"diffs={[round(x,6) for x in wk_diff]}")
print(f"week_ret_mean8={st.mean([s['ret'] for s in focus_wks]):+.6f} week_t8={tstat([s['ret'] for s in focus_wks]):+.4f}")

# ---- 随机联合分位(seed=5097) ----
rng = np.random.default_rng(5097); REPS = 20000
a22, a23 = pools[trows[0]["seq"]], pools[trows[1]["seq"]]
d22 = a22[rng.integers(len(a22), size=REPS)]; d23 = a23[rng.integers(len(a23), size=REPS)]
obs_two_mean = st.mean([r["_net"] for r in trows])
obs_two_factor = math.prod(1+r["_net"] for r in trows)
rest_factor = math.prod(1+s["ret"] for s in rest_wks)
for lab, arr, obs in (
        ("rand_two_mean", (d22+d23)/2, obs_two_mean),
        ("rand_two_week_factor", (1+d22)*(1+d23), obs_two_factor),
        ("rand_8wk_factor_cond_rest6_fixed", rest_factor*(1+d22)*(1+d23), obs_factor)):
    print(f"{lab}: reps={REPS} mean={arr.mean():+.6f} med={np.median(arr):+.6f} "
          f"p10={np.quantile(arr,0.10):+.6f} p90={np.quantile(arr,0.90):+.6f} "
          f"obs={obs:+.6f} share_rand_le_obs={float((arr<=obs).mean()):.4f}")
# 全21笔随机复刻(与5092同口径,seed不同仅作对照锚)
draws = np.column_stack([pools[r["seq"]][rng.integers(len(pools[r["seq"]]), size=REPS)] for r in focus])
wk_of = [r["_wk"] for r in focus]
rand_means = draws.mean(1)
rand_factors = np.ones(REPS)
for s in focus_wks:
    cols = [i for i, w in enumerate(wk_of) if w == s["wk"]]
    rand_factors *= 1 + draws[:, cols].mean(1)
# 同批随机抽样的槽位缩放因子B与逐笔几何C2: 量化口径放大在随机下亦存在
rand_B = np.ones(REPS)
for s in focus_wks:
    cols = [i for i, w in enumerate(wk_of) if w == s["wk"]]
    rand_B *= 1 + draws[:, cols].sum(1)/8
rand_C2 = np.exp(8*np.log1p(draws).mean(1))
obs_B = math.prod(1+s["tot"]/8 for s in focus_wks)
obs_C2 = math.exp(8*st.mean([math.log(1+r["_net"]) for r in focus]))
for lab, arr, obs in (
        ("rand21_mean", rand_means, st.mean([r["_net"] for r in focus])),
        ("rand21_week_equal_factor", rand_factors, obs_factor),
        ("rand21_B_slot_factor", rand_B, obs_B),
        ("rand21_C2_pertrade_geo_factor", rand_C2, obs_C2)):
    print(f"{lab}: reps={REPS} mean={arr.mean():+.6f} med={np.median(arr):+.6f} "
          f"p10={np.quantile(arr,0.10):+.6f} p90={np.quantile(arr,0.90):+.6f} "
          f"obs={obs:+.6f} share_rand_le_obs={float((arr<=obs).mean()):.4f}")

print("\n== context full ledger ==")
stats(closed, "ALL")
stats([r for r in closed if r["entry_date"][:4] in ("2021","2022","2023")], "SEG2021-23")
stats([r for r in closed if r["entry_date"][:4] in ("2024","2025","2026")], "SEG2024-26")
for y in sorted({r["entry_date"][:4] for r in closed}):
    stats([r for r in closed if r["entry_date"].startswith(y)], f"Y{y}")
print(f"ALL week_t={tstat([s['ret'] for s in S]):+.4f} weeks={len(S)} final_nav={S[-1]['nav']:.6f}")
print("formal_pass=0")

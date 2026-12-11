#!/usr/bin/env python3
"""HELPER_TODO #73 爆雷排除: 冷门池(62-deep D+门lag1, 基线0.5%中位2.535)中剔除
业绩预亏/立案调查/问询函/减持公告后60个日历日内的票, 看终值/回撤/两段变化.

预声明(跑前固定, 不扫窗口/阈值):
- 窗口: 公告有效日(披露>=15:00或非交易日 -> 下一交易日; 盘前/盘中 -> 当日)起60个日历日,
  入场日落在 [有效日, 有效日+60天] 内即剔除该候选(入场时点决策, PIT).
- 四类标题规则(04原始公告表 data_raw 全量标题, 分类表六类无爆雷类):
  earn_loss: 标题含(预亏|首亏|续亏) 或 (业绩预告|业绩快报 且 亏损), 排除扭亏/减亏;
  investigation: 标题含立案;
  inquiry: 标题含问询函 且 不含回复 (关注函不算);
  reduce: 标题含减持, 排除不减持/未减持/终止减持/取消减持.
  通用「业绩预告」标题不写方向者无法判预亏 -> 计数并标未核实(同04 earn_up低估问题).
- 配置: 基线 + 四类单项剔除 + 四类合并剔除 = 6格; 成本0.25/0.5/1%同跑; 种子0-29配对.
  对照: 主板等权 + 随机同形(elig随机抽, 同62). 滚动样本外: 规则无拟合参数,
  报2024/2025/2026逐年重置(基线vs合并)累计, 非前3年定参.
引擎/特征逐行复用 helper-62deep run.py (D阈值0.4/0.2/0.2, 8槽, 持10日, T信号T+1收盘买,
入场日大盘20日线上方才开仓, 封涨停不买, 封跌停/停牌顺延卖).
复跑: PYTHONPATH=$HOME/.local/lib/python3.12/site-packages:$PYTHONPATH python3 run.py > output.txt 2>&1
依赖: ~/workspace/18w-work/data/cache_full5_v2.npz, bs_aligned_v2.npz,
      04原始公告 ~/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann/data_raw/
"""
import glob, json, os, datetime as dt
import numpy as np, pandas as pd
from scipy import stats

W = os.path.expanduser("~/workspace/18w-work")
ANN = os.environ.get("ANN_DIR", os.path.expanduser(
    "~/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann"))
OUT = os.path.dirname(os.path.abspath(__file__))
WINDOW_DAYS = 60  # 预声明, 不扫

d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
print(f"DATA v2: T={T} N={N} days {days[0]}..{days[-1]}")

main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan)
with np.errstate(all="ignore"):
    hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) \
       & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, el):
    P_ = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P_[t, idx] = (o+0.5)/len(idx)
    return P_
r20p = pct(r20, elig); amtp = pct(amt20, elig); offp = pct(off60, elig)
mask = elig & (r20p > 0.6) & (amtp <= 0.2) & (offp <= 0.2)
P = np.cumprod(1+Rc, axis=0)
m = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, m[t]].mean() if m[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret)
above = lvl > pd.Series(lvl).rolling(20).mean().values
s = days.index(next(x for x in days if x >= "2021-01-04"))
e = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW {days[s]}..{days[e]} ({e-s+1} trading days, yrs={(e-s)/243:.2f})")
day_ord = np.array([dt.date.fromisoformat(x).toordinal() for x in days])
ci = {sym[-6:]: i for i, sym in enumerate(syms)}

# ---------- 爆雷公告分类 (04原始表) ----------
raw = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(f"{ANN}/data_raw/ann_raw_*.parquet"))],
                ignore_index=True)
raw = raw.drop_duplicates(["art_code", "code"])
print(f"ANN-RAW rows={len(raw)} codes={raw.code.nunique()} notice {raw.notice_date.min()}..{raw.notice_date.max()}")
title = raw.title.fillna("").astype(str)
def has(pat): return title.str.contains(pat, regex=True)
cats = {
 "earn_loss": ((has("预亏|首亏|续亏") | (has("业绩预告|业绩快报") & has("亏损")))
               & ~has("扭亏|减亏")),
 "investigation": has("立案"),
 "inquiry": has("问询函") & ~has("回复"),
 "reduce": has("减持") & ~has("不减持|未减持|终止减持|取消减持"),
}
generic_earn = has("业绩预告") & ~has("预亏|首亏|续亏|预增|扭亏|亏损|增长|下降|预减|盈利")
print(f"ANN generic_业绩预告_no_direction rows={int(generic_earn.sum())} (方向未核实, 不进earn_loss)")
# 有效日 -> 入场日剔除矩阵 excl[cat][t,i]
excl, ev_rows = {}, {}
for cat, sel in cats.items():
    ev = raw[sel].copy()
    ev["code6"] = ev.code.astype(str).str.zfill(6)
    mat = np.zeros((T, N), bool); used = 0; in_univ = 0
    for r in ev.itertuples():
        if r.code6 not in ci: continue
        in_univ += 1
        ts = str(r.ei_time)[:19]
        try: dts = dt.datetime.fromisoformat(ts)
        except ValueError: continue
        eff_ord = dts.date().toordinal() + (1 if dts.hour >= 15 else 0)
        # 入场日 t: day_ord[t] in [eff_ord, eff_ord+60] 且有效日须为交易日或其后首个交易日起算
        lo = np.searchsorted(day_ord, eff_ord); hi = np.searchsorted(day_ord, eff_ord+WINDOW_DAYS, side="right")
        if lo < T and hi > lo:
            mat[lo:hi, ci[r.code6]] = True; used += 1
    excl[cat] = mat
    ev_rows[cat] = dict(rows=int(len(ev)), codes=int(ev.code6.nunique()), in_universe=in_univ, used=used,
                        years=ev.notice_date.astype(str).str[:4].value_counts().sort_index().to_dict(),
                        sample_titles=ev.title.head(3).tolist())
    print(f"CAT {cat}: {ev_rows[cat]}")
excl["all"] = excl["earn_loss"] | excl["investigation"] | excl["inquiry"] | excl["reduce"]

# ---------- 槽位引擎 (62-deep, 加 excl 入场剔除) ----------
def run(mask_=None, excl_=None, K=8, Hd=10, costs=(0.0025, 0.005, 0.01),
        start="2021-01-04", end="2026-11-30", nsim=30, curve=False, collect=0):
    mask_ = mask if mask_ is None else mask_
    s0 = days.index(next(x for x in days if x >= start))
    e0 = max(i for i, x in enumerate(days) if x <= end)
    cands = [None]*T
    for t in range(s0, e0):
        if not above[t]: continue
        mm = mask_[t-1] & traded[t] & ~luS[t] & elig[t]
        if excl_ is not None: mm = mm & ~excl_[t]
        idx = np.where(mm)[0]
        if len(idx): cands[t] = idx
    nc = len(costs)
    fin = np.zeros((nsim, nc)); mdd = np.zeros((nsim, nc)); ntr = np.zeros(nsim)
    curves, trades = [], []
    for k in range(nsim):
        rng = np.random.default_rng(k)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((e0-s0+1, nc)); tl = []
        for t in range(s0, e0+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not dnS[t, i] or t == e0):
                    r = P[t, i]/P[ent[j], i]-1
                    cap[j] *= (1 + r - np.array(costs))
                    tl.append(dict(seed=k, ent=ent[j], ex=t, i=int(i), r=float(r)))
                    hold[j] = -1
            if t < e0 and cands[t] is not None:
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick):
                        i = int(i); hold[j] = i; ent[j] = t; exd[j] = t+Hd
            v = cap.copy()
            for j in range(K):
                i = hold[j]
                if i >= 0: v[j] = cap[j]*(1 + P[t, i]/P[ent[j], i]-1)
            eq[t-s0] = v.sum(0)
        fin[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[k] = (eq/pk-1).min(0); ntr[k] = len(tl)
        if curve: curves.append(eq)
        if collect == 2 or (collect == 1 and k == 0): trades.extend(tl)
    return dict(fin=fin, mdd=mdd, ntr=ntr, yrs=(e0-s0)/243, s=s0, e=e0,
                trades=trades, curves=np.array(curves) if curve else None)

def summ(o, cidx=1):
    f = o["fin"][:, cidx]; md = o["mdd"][:, cidx]; med = np.median(f)
    return dict(med=round(float(med), 3), p10=round(float(np.percentile(f, 10)), 3),
                p90=round(float(np.percentile(f, 90)), 3),
                cagr=round(float(med**(1/o["yrs"])-1), 3),
                mdd_med=round(float(np.median(md)), 3), ntr=int(np.median(o["ntr"])))
def yearly(o, cidx=1):
    cur = o["curves"][:, :, cidx]; dd = np.array(days[o["s"]:o["e"]+1]); yr = {}
    for y in range(2021, 2027):
        idx = np.where([x[:4] == str(y) for x in dd])[0]
        if not len(idx): continue
        i0, i1 = max(idx[0]-1, 0), idx[-1]
        rr = cur[:, i1]/cur[:, i0]-1 if y > 2021 else cur[:, i1]-1
        yr[y] = (round(float(np.median(rr)), 3), round(float(np.percentile(rr, 10)), 3))
    return yr
def weekly(curve_vals, s0, e0):
    dd = np.array(days[s0:e0+1]); lr = np.diff(np.log(curve_vals)); wk = {}
    for i, dstr in enumerate(dd[1:]):
        key = dt.date.fromisoformat(dstr).isocalendar()[:2]; wk[key] = wk.get(key, 0.0)+lr[i]
    keys = sorted(wk); return keys, np.array([wk[k] for k in keys])
def weekly_t(o, other=None):
    cur = np.median(o["curves"][:, :, 1], axis=0); keys, a = weekly(cur, o["s"], o["e"])
    if other is None:
        br = mret[o["s"]+1:o["e"]+1]; wk = {}
        dd = np.array(days[o["s"]:o["e"]+1])
        for i, dstr in enumerate(dd[1:]):
            key = dt.date.fromisoformat(dstr).isocalendar()[:2]; wk[key] = wk.get(key, 0.0)+br[i]
        b = np.array([wk[k] for k in keys])
    else:
        _, b = weekly(np.median(other["curves"][:, :, 1], axis=0), other["s"], other["e"])
    t, p = stats.ttest_rel(a, b)
    return dict(n_weeks=len(keys), mean_wk_excess=round(float(np.mean(a-b)), 4),
                t=round(float(t), 2), p=round(float(p), 4))
def bench_stats(start="2021-01-04", end="2026-11-30"):
    s0 = days.index(next(x for x in days if x >= start))
    e0 = max(i for i, x in enumerate(days) if x <= end)
    lv = np.cumprod(1+mret[s0+1:e0+1]); pk = np.maximum.accumulate(lv)
    dd = np.array(days[s0:e0+1]); by, prev = {}, 1.0
    for y in range(2021, 2027):
        idx = np.where([x[:4] == str(y) for x in dd[1:]])[0]
        if not len(idx): continue
        v = lv[idx[-1]]; by[y] = round(float(v/prev-1), 3); prev = v
    return dict(fin=round(float(lv[-1]), 3), mdd=round(float((lv/pk-1).min()), 3), by_year=by)

# 候选漏斗: 入场候选格被各类别剔除多少
cand_entry = np.zeros((T, N), bool)
for t in range(s, e):
    if above[t]: cand_entry[t] = mask[t-1] & traded[t] & ~luS[t] & elig[t]
print(f"FUNNEL candidate_entry_cells={int(cand_entry.sum())} candidate_days={int((cand_entry.sum(1)>0).sum())}")
for cat in ["earn_loss", "investigation", "inquiry", "reduce", "all"]:
    rm = cand_entry & excl[cat]
    print(f"FUNNEL remove {cat}: cells={int(rm.sum())} share={rm.sum()/max(cand_entry.sum(),1):.4f} "
          f"codes={int((rm.sum(0)>0).sum())} days_hit={int((rm.sum(1)>0).sum())}")

RES = {"events": ev_rows, "generic_earn_no_direction": int(generic_earn.sum())}
runs = {}
for name, ex in [("base", None), ("ex_earn_loss", excl["earn_loss"]),
                 ("ex_investigation", excl["investigation"]), ("ex_inquiry", excl["inquiry"]),
                 ("ex_reduce", excl["reduce"]), ("ex_all", excl["all"])]:
    o = run(excl_=ex, curve=True, collect=2 if name == "base" else 1)
    runs[name] = o
    r = {f"cost{c}": summ(o, i) for i, c in enumerate((0.0025, 0.005, 0.01))}
    r["yearly_0.5%"] = yearly(o)
    for seg, kw in (("2021-23", dict(end="2023-12-29")), ("2024-26", dict(start="2024-01-02"))):
        r[seg] = summ(run(excl_=ex, **kw), 1)
    r["weekly_t_vs_bench"] = weekly_t(o)
    if name != "base":
        r["weekly_t_vs_base"] = weekly_t(o, other=runs["base"])
        # 配对种子终值差 (0.5%)
        diff = o["fin"][:, 1] - runs["base"]["fin"][:, 1]
        r["paired_seed_diff_0.5%"] = dict(med=round(float(np.median(diff)), 3),
            share_better=round(float((diff > 0).mean()), 3))
    RES[name] = r
    print(f"RUN {name}: {json.dumps(r, ensure_ascii=False, default=str)}", flush=True)

print(f"BENCH main-board EQW: {bench_stats()}")
for seg, kw in (("2021-23", dict(end="2023-12-29")), ("2024-26", dict(start="2024-01-02"))):
    print(f"BENCH {seg}: {bench_stats(**kw)}")
rc = run(mask_=elig, curve=True)
print(f"RANDOM-CONTROL gated same-shape: {{f'cost{{c}}': summ(rc,i) for i,c in enumerate((0.0025,0.005,0.01))}}"
      .replace("{f'cost{c}': summ(rc,i) for i,c in enumerate((0.0025,0.005,0.01))}",
               str({f"cost{c}": summ(rc, i) for i, c in enumerate((0.0025, 0.005, 0.01))})))
print(f"WEEKLY-T base vs random: {weekly_t(runs['base'], other=rc)}")
print(f"WEEKLY-T ex_all vs random: {weekly_t(runs['ex_all'], other=rc)}")
RES["bench"] = bench_stats(); RES["random"] = {f"cost{c}": summ(rc, i) for i, c in enumerate((0.0025, 0.005, 0.01))}

# 基线交易中本会被剔的笔: 收益对照 (机制检验)
tr = pd.DataFrame(runs["base"]["trades"]); tr["r_net05"] = tr.r - 0.005
tr["entry_day"] = [days[t] for t in tr.ent]; tr["code"] = [syms[i][-6:] for i in tr.i]
for cat in ["earn_loss", "investigation", "inquiry", "reduce", "all"]:
    flag = np.array([excl[cat][t, i] for t, i in zip(tr.ent, tr.i)])
    a, b = tr[flag], tr[~flag]
    print(f"BASE-TRADES would-remove {cat}: n={len(a)}/{len(tr)} mean_net05={a.r_net05.mean() if len(a) else float('nan'):.4f} "
          f"median={a.r_net05.median() if len(a) else float('nan'):.4f} win={(a.r_net05>0).mean() if len(a) else float('nan'):.3f} "
          f"| kept mean_net05={b.r_net05.mean():.4f} median={b.r_net05.median():.4f} win={(b.r_net05>0).mean():.3f}")
    RES[f"base_trades_remove_{cat}"] = dict(n=int(len(a)),
        mean_net05=round(float(a.r_net05.mean()), 4) if len(a) else None,
        kept_mean_net05=round(float(b.r_net05.mean()), 4))
tr.to_csv(f"{OUT}/trades_base.csv", index=False)

# 滚动样本外口径: 无拟合参数, 2024/25/26逐年重置基线vs合并
for name, ex in [("base", None), ("ex_all", excl["all"])]:
    prod, per = 1.0, {}
    for y in (2024, 2025, 2026):
        o = run(excl_=ex, start=f"{y}-01-01", end=f"{y}-12-31" if y < 2026 else "2026-11-30")
        per[y] = summ(o, 1); prod *= per[y]["med"]
    print(f"ROLLING fixed-rule yearly-reset {name}: {per} cum_med_product={prod:.3f}")
    RES[f"rolling_{name}"] = dict(per_year={str(k): v for k, v in per.items()},
                                  cum_med_product=round(float(prod), 3))

# 集中度: 合并版最高3月占对数收益
for name in ("base", "ex_all"):
    cur = np.median(runs[name]["curves"][:, :, 1], axis=0)
    dd = np.array(days[s:e+1]); months = sorted(set(x[:7] for x in dd)); lm, prev = {}, 1.0
    for mo in months:
        idx = np.where([x[:7] == mo for x in dd])[0]
        lm[mo] = float(np.log(cur[idx[-1]]/prev)); prev = cur[idx[-1]]
    top3 = sorted(lm.items(), key=lambda kv: -kv[1])[:3]; tot = sum(lm.values())
    print(f"CONCENTRATION {name}: top3={[(k, round(v,4)) for k,v in top3]} share={sum(v for _,v in top3)/tot:.4f} "
          f"terminal_wo_top3={np.exp(tot-sum(v for _,v in top3)):.3f}")

print("TRIALS: main 6 configs (base+4 single+all) x3 costs same-run, window60d predeclared no scan; "
      "segments/yearly/rolling are decompositions; +1 random control. Prior background ~15000 param sets (62).")
RES["meta"] = dict(window_days=WINDOW_DAYS, rule="62-deep D+gate lag1 + blowup exclusion at entry",
                   trials="6 main configs, no window/threshold scan")
json.dump(RES, open(f"{OUT}/results.json", "w"), ensure_ascii=False, indent=1, default=str)
print("SAVED results.json + trades_base.csv")

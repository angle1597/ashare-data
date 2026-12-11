#!/usr/bin/env python3
"""HELPER_TODO #332: 39回购按回购占市值比分档, 20/60日, 两段, 滚动样本外.

冻结口径(跑前):
- 核心变量 ratio = 回购金额(方案金额, 下限/上限口径待字段到位再定) / 市值;
  市值 = fin_bs.totalShare(PIT: pubDate < signal_date 的最近一期) * t0-1收盘.
  预定分档(字段到位后用, 本项不改): <0.5% / 0.5-1% / 1-2% / 2-5% / >=5%, 持20/60,
  两段2021-23/2024-26, 滚动: 前3年定分档边界(固定阈值则无定参)测下一年.
- 字段审计先行: 04公告表 / v2面板 / bs / daily_bs / fin_bs 逐表查金额与股本列;
  标题正则查金额样模式. 任一分子缺失 -> ratio n=0, 标未核实, 不以成交额/事前跌幅等代理冒充.
- 可执行基线(沿39引擎逐字口径, 仅作对照, 不是分档结果): stage=plan,
  t0=signal_date开盘买(开盘涨>=9.5%或<=-9.5%买不进, T+1可执行), t0+20/t0+60收盘卖,
  成本0.25/0.5/1%, 主板等权同期超额 + 同日随机安慰剂, 逐周t, 单票非重叠篮子30种子.
复跑: PYTHONPATH=$HOME/.local/lib/python3.12/site-packages:$PYTHONPATH python3 run.py
  (ANN_DIR/CACHE/BS/FIN 可覆盖路径)
"""
import glob, hashlib, json, os, re
import numpy as np, pandas as pd

ANN = os.environ.get("ANN_DIR", "/home/hatch/workspace/goals/goal-4/hidden_files/helper-run-20261211-1427/04-ann")
CACHE = os.environ.get("CACHE", "/home/hatch/workspace/18w-work/data/cache_full5_v2.npz")
BS = os.environ.get("BS", "/home/hatch/workspace/18w-work/bs_aligned_v2.npz")
FIN = os.environ.get("FIN", "/home/hatch/workspace/18w-work/data/fin_bs.parquet")
HOLDS = [20, 60]; COSTS = [0.0025, 0.005, 0.01]

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""): h.update(ch)
    return h.hexdigest()

print("MANIFEST universe=沪深主板v2含退市 PIT_isST_tminus1 prev_close>=3 财报亏损过滤无字段未做(未核实)")
print("MANIFEST signal=buyback stage=plan entry=t0_open(|gap|<9.5%) exit=t0+20/t0+60_close costs=0.25/0.5/1%")
print("MANIFEST core_bins_planned=ratio<0.5/0.5-1/1-2/2-5/>=5% x holds20/60 x seg2 + rolling2024/25/26 (字段缺失则n=0未核实)")
for p in [CACHE, BS, FIN]:
    print(f"INPUT {p} sha256={sha(p)}")

d = np.load(CACHE); O, C = d["O"].astype(float), d["C"].astype(float)
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
b = np.load(BS); isST = b["isST"].astype(bool); amt = b["amt"].astype(float)
assert list(b["days"]) == days and list(b["syms"]) == syms
print(f"PANEL keys={list(d.files)} BS keys={list(b.files)} T={C.shape[0]} N={C.shape[1]} {days[0]}..{days[-1]}")
T, N = C.shape; di = {x: i for i, x in enumerate(days)}; ci = {s[-6:]: i for i, s in enumerate(syms)}
Cf = C.copy()
for t in range(1, T):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]
R = np.zeros((T, N)); R[1:] = Cf[1:]/Cf[:-1] - 1; R[~np.isfinite(R)] = 0
elig = np.isfinite(C) & np.vstack([np.zeros((1, N), bool), C[:-1] >= 3]) & ~isST
mkt = np.where(elig.sum(1) > 0, (R*elig).sum(1)/np.maximum(elig.sum(1), 1), 0.0)
bench_cum = float(np.prod(1 + mkt[di["2021-01-04"]:di["2026-11-30"]+1]))
print(f"BENCH ew_gross_20210104_20261130={bench_cum:.4f} elig_mean={elig.sum(1).mean():.1f}")

cl = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(f"{ANN}/classified/ann_classified_20??.parquet"))], ignore_index=True)
print(f"ANN rows={len(cl)} cols={list(cl.columns)}")
bb = cl[cl.category == "buyback"].copy(); bb["code6"] = bb.code.astype(str).str.zfill(6)
print(f"FUNNEL buyback_rows={len(bb)} stage={bb.stage.value_counts().to_dict()} bucket={bb.bucket.value_counts().to_dict()}")

# ---- 核心字段审计: 分子(回购金额) / 分母(股本市值) ----
keys = ["amount", "money", "price", "cap", "share", "mkt", "value", "金额", "价格", "上限", "股本", "市值"]
found = [c for c in cl.columns if any(k in c.lower() for k in keys)]
print(f"FIELD_AUDIT ann_amount_or_cap_or_mktcap_columns={found}")
# 标题金额样模式: 数字+亿/万/元/股
pat = re.compile(r"\d+(?:\.\d+)?\s*(?:亿元|万元|亿|万股|万|元|股)")
hits = bb[bb.title.astype(str).str.contains(pat, na=False)]
print(f"TITLE_AUDIT amount_like_title_rows={len(hits)} of {len(bb)} examples={list(hits.title.astype(str).head(5))}")
fin = pd.read_parquet(FIN)
print(f"FIN rows={len(fin)} cols={list(fin.columns)} pubDate {fin.pubDate.min()}..{fin.pubDate.max()}")
fin["code6"] = fin.code.astype(str).str[-6:]
fin["totalShare"] = pd.to_numeric(fin.totalShare, errors="coerce")
fin = fin.dropna(subset=["totalShare"]).sort_values(["code6", "pubDate"])
print(f"FIN totalShare_nonnull={len(fin)} codes={fin.code6.nunique()} totalShare_median={fin.totalShare.median():.0f}")
print("CORE numerator=buyback_amount columns_found=0 -> ratio_n=0 UNVERIFIED (denominator audit below)")

def wk_t(vals, weeks):
    s = pd.DataFrame({"v": vals, "w": weeks}).dropna().groupby("w").v.mean()
    if len(s) < 3 or s.std(ddof=1) == 0: return len(s), float("nan")
    return len(s), float(s.mean()/(s.std(ddof=1)/np.sqrt(len(s))))

def basket(by_day, cost, seed):
    rng = np.random.default_rng(seed); cap, free, eq, taken = 1.0, -1, [1.0], 0
    for en in sorted(by_day):
        if en <= free: continue
        ex, ret = by_day[en][rng.integers(len(by_day[en]))]
        cap *= (1 + ret - cost); free = ex; eq.append(cap); taken += 1
    eq = np.array(eq); dd = float((eq/np.maximum.accumulate(eq) - 1).min())
    return cap, dd, taken

# ---- 事件构建(39口径) + 分母市值PIT覆盖 ----
rng0 = np.random.default_rng(0); recs = []; skips = {}
e = bb.sort_values(["signal_date", "code6"]).drop_duplicates(["code6", "signal_date", "stage"], keep="first")
print(f"FUNNEL dedup_code_date_stage={len(e)}")
fin_by = {c: (g.pubDate.astype(str).str[:10].to_numpy(), g.totalShare.to_numpy(float))
          for c, g in fin.groupby("code6")}
for _, r in e.iterrows():
    sd = str(r.signal_date)[:10]
    if sd not in di or r.code6 not in ci:
        skips["not_in_calendar_or_universe"] = skips.get("not_in_calendar_or_universe", 0) + 1; continue
    t, i = di[sd], ci[r.code6]
    if t - 21 < 0 or t + 60 >= T:
        skips["incomplete_window"] = skips.get("incomplete_window", 0) + 1; continue
    prev = C[t-1, i]
    if not np.isfinite(prev) or prev < 3:
        skips["prev_lt3_or_missing"] = skips.get("prev_lt3_or_missing", 0) + 1; continue
    if isST[t-1, i]:
        skips["st_pit_tminus1"] = skips.get("st_pit_tminus1", 0) + 1; continue
    gap = O[t, i]/prev - 1 if np.isfinite(O[t, i]) else np.nan
    buyable = bool(np.isfinite(gap) and -0.095 < gap < 0.095)
    # 分母: PIT totalShare (pubDate < signal_date 最近一期) * prev_close
    mktcap, share_age_days = np.nan, np.nan
    if r.code6 in fin_by:
        pubs, shares = fin_by[r.code6]
        k = np.searchsorted(pubs, sd, side="left") - 1
        if k >= 0:
            mktcap = float(shares[k] * prev)
            share_age_days = (pd.Timestamp(sd) - pd.Timestamp(pubs[k])).days
    rec = dict(code=r.code6, signal_date=sd, year=int(sd[:4]), stage=str(r.stage), t0=t,
               gap=gap, buyable=buyable, prev_close=prev, mktcap=mktcap, share_age_days=share_age_days,
               buyback_amount=np.nan, ratio=np.nan)
    for h in HOLDS:
        rec[f"ret{h}"] = C[t+h, i]/O[t, i] - 1 if buyable and np.isfinite(C[t+h, i]) else np.nan
        rec[f"bench{h}"] = float(np.prod(1 + mkt[t:t+h+1]) - 1)
        rec[f"exc{h}"] = rec[f"ret{h}"] - rec[f"bench{h}"] if np.isfinite(rec[f"ret{h}"]) else np.nan
        pool = np.where(elig[t-1] & np.isfinite(O[t]) & np.isfinite(C[t+h]))[0]
        j = pool[rng0.integers(len(pool))] if len(pool) else -1
        rec[f"plac{h}"] = C[t+h, j]/O[t, j] - 1 if j >= 0 else np.nan
    recs.append(rec)
ev = pd.DataFrame(recs)
print(f"FUNNEL skips={json.dumps(skips)} events={len(ev)} by_stage={ev.stage.value_counts().to_dict()}")
ev["week"] = pd.to_datetime(ev.signal_date).dt.strftime("%G-W%V")
plan = ev[ev.stage == "plan"].copy()
print(f"PLAN n={len(plan)} weeks={plan.week.nunique()} buyable={int(plan.buyable.sum())} buyable_share={plan.buyable.mean():.4f} gap_mean={plan.gap.mean():.6f} gap_median={plan.gap.median():.6f}")
cov = plan.mktcap.notna()
print(f"DENOM plan_mktcap_covered={int(cov.sum())}/{len(plan)} share={cov.mean():.4f} mktcap_median_yi={plan.mktcap.median()/1e8:.2f} mktcap_p10_yi={plan.mktcap.quantile(.1)/1e8:.2f} mktcap_p90_yi={plan.mktcap.quantile(.9)/1e8:.2f} share_age_days_median={plan.share_age_days.median():.0f} share_age_days_p90={plan.share_age_days.quantile(.9):.0f}")
print(f"DENOM by_year=" + json.dumps({int(y): [int(g.mktcap.notna().sum()), len(g)] for y, g in plan.groupby('year')}))
print(f"CORE ratio_nonnull={int(plan.ratio.notna().sum())} bins_executed=0 UNVERIFIED numerator_missing_all={int(plan.buyback_amount.isna().sum())}/{len(plan)}")

rows = []
def summ(name, sub):
    for h in HOLDS:
        v = sub[f"ret{h}"].dropna(); exc = sub[f"exc{h}"].dropna()
        nw, tt = wk_t(exc.to_numpy(), sub.loc[exc.index, "week"].to_numpy())
        _, tp = wk_t((sub[f"ret{h}"] - sub[f"plac{h}"]).to_numpy(), sub.week.to_numpy())
        row = dict(group=name, hold=h, n=int(len(v)), weeks=int(nw),
                   mean=round(float(v.mean()), 6) if len(v) else None,
                   median=round(float(v.median()), 6) if len(v) else None,
                   win=round(float((v > 0).mean()), 4) if len(v) else None,
                   exc_mean=round(float(exc.mean()), 6) if len(exc) else None,
                   t_week_exc=round(tt, 3), t_week_vs_placebo=round(tp, 3),
                   placebo_mean=round(float(sub[f"plac{h}"].mean()), 6))
        for c in COSTS: row[f"net{int(c*10000)}bp"] = round(float(v.mean() - c), 6) if len(v) else None
        rows.append(row); print("SUMM", json.dumps(row, ensure_ascii=False))

# 基线(非分档): 全样本/两段/逐年 -> 滚动样本外读数
summ("plan_ALL", plan)
for seg, m in [("2021-23", plan.year <= 2023), ("2024-26", plan.year >= 2024)]:
    summ(f"plan_{seg}", plan[m])
for y in range(2021, 2027): summ(f"plan_{y}", plan[plan.year == y])
for y in [2024, 2025, 2026]:
    prior, cur = plan[plan.year.between(y-3, y-1)], plan[plan.year == y]
    print(f"ROLLING test={y} prior3y_exc20={prior.exc20.mean():.6f} test_exc20={cur.exc20.mean():.6f} test_n={int(cur.ret20.notna().sum())} prior3y_exc60={prior.exc60.mean():.6f} test_exc60={cur.exc60.mean():.6f} test_n60={int(cur.ret60.notna().sum())} ratio_bins=UNVERIFIED")
for h in HOLDS:
    by_day = {}
    for _, r in plan[plan[f"ret{h}"].notna()].iterrows():
        by_day.setdefault(int(r.t0), []).append((int(r.t0) + h, float(r[f"ret{h}"])))
    for c in COSTS:
        caps, dds, tks = zip(*[basket(by_day, c, s) for s in range(30)])
        print(f"BASKET plan hold{h} cost={c} term_p10={np.quantile(caps,.1):.4f} term_median={np.median(caps):.4f} term_p90={np.quantile(caps,.9):.4f} maxdd_median={np.median(dds):.4f} trades_median={np.median(tks):.0f}")
print("TRIALS core_bins_planned=5xholds2=10cells executed=0(numerator missing, UNVERIFIED); baseline groups=1+2seg+6year=9xholds2=18cells; costs3; basket_seeds30; placebo1_per_event; no parameter search in this item (39 prior trials: 48 cells, see 39 report)")
print("DONE")

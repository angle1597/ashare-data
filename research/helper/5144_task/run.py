#!/usr/bin/env python3
"""5144 剔2026组分位差MC误差审计(续5139):剔2026组(2022+2024)分位与
剔2022/剔2024组分位差的配对MC标准误构成,及B/C池并列,只审计。
5144新增段全部为同一批抽样上的事后聚合(指示变量计数/方差分解/相关),
不改变rng调用顺序;种子20261216、B=1000、池定义与5139完全一致。
未校正多重检验,formal_pass=0。
(以下为5139原说明)5139 剔2026两年组最高分位构成审计(续5134):三组两年合并75.00-77.80(池A)中
剔2026组(2022+2024,313笔)分位最高77.80,拆其笔数/sd/超额与另两组差,只审计。

完全沿5109随机对照口径/种子/池定义复算,不改阈值:同种子20261216、
每池同种子新rng、组按sorted、(入场日,出场日)617组同笔数无放回抽股、同出场日、
同成本0.5%;池A主板+入场日点时非ST+入出场收盘有限>0+|毛|<=2,B=A+价>=3,
C=B+剔入场涨>=9.8%。同一批抽样上新增聚合五年合并(剔2025,729笔)、六年合并(913笔)与
五年逐年剔一的五个四年合并,均为抽样后聚合,不改变rng调用顺序。
断言对账5109分年分位(三池2021-2026)及段1/段2分位(见文末)。
分位=随机分布中<62实际净均占比x100。formal_pass=0,未校正多重检验。
数据源同5109:18w-work 9y缓存+5079台账副本。
"""
import csv, hashlib, json, os
from collections import defaultdict
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
P1 = os.path.expanduser("~/workspace/18w-work/data/cache_full5_9y.npz")
P2 = os.path.expanduser("~/workspace/18w-work/bs_aligned_9y.npz")
LEDGER = os.path.join(HERE, "..", "..", "helper-20261216-1317", "5079_task", "ledger_62_seed0.csv")
REPS, SEED, COST = 1000, 20261216, 0.005

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()

print("SHA cache_full5_9y", sha(P1)); print("SHA bs_aligned_9y ", sha(P2))
print("ledger", os.path.normpath(LEDGER))
d = np.load(P1); b = np.load(P2)
C = d["C"].astype(float); days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
ISST = b["isST"].astype(bool)
assert b["days"].tolist() == days and b["syms"].tolist() == syms
didx = {x: i for i, x in enumerate(days)}
main = np.array([x[-6:][:3] in ("600","601","603","605","000","001","002","003") for x in syms])
print(f"cache shape={C.shape} days {days[0]}..{days[-1]}")

rows = list(csv.DictReader(open(LEDGER)))
closed = [r for r in rows if r["status"] == "closed" and r["net_r_05"] not in ("", None)]
net = np.array([float(r["net_r_05"]) for r in closed])
years = np.array([int(r["entry_date"][:4]) for r in closed])
print(f"ledger rows={len(rows)} closed={len(closed)} actual net_mean={net.mean():+.6f}")

SUBSETS = [("seg1_2021-23", years <= 2023),
           ("seg2_2024-26", years >= 2024),
           ("seg2_ex2025_2024+2026", (years == 2024) | (years == 2026)),
           ("y2025_only", years == 2025),
           ("y2024_only", years == 2024),
           ("y2026_only", years == 2026),
           ("y2021_only", years == 2021),
           ("y2022_only", years == 2022),
           ("y2023_only", years == 2023),
           ("five_ex2025_2021-24+2026", years != 2025),
           ("six_2021-26", years >= 2021),
           ("loo_drop2021_2022-24+2026", (years != 2025) & (years != 2021)),
           ("loo_drop2022_2021+2023-24+2026", (years != 2025) & (years != 2022)),
           ("loo_drop2023_2021-22+2024+2026", (years != 2025) & (years != 2023)),
           ("loo_drop2024_2021-23+2026", (years != 2025) & (years != 2024)),
           ("loo_drop2026_2021-24", (years != 2025) & (years != 2026))]
for lab, m in SUBSETS:
    a = net[m]
    print(f"actual {lab}: n={int(m.sum())} entry_days={len({closed[i]['entry_date'] for i in np.where(m)[0]})} "
          f"uniq_codes={len({closed[i]['code'] for i in np.where(m)[0]})} net_mean={a.mean():+.6f} "
          f"net_med={np.median(a):+.6f} win={(a>0).mean():.4f} sd={a.std(ddof=1):.6f} "
          f"p10={np.percentile(a,10):+.6f} p90={np.percentile(a,90):+.6f} "
          f"ge10%={(a>=0.10).mean():.4f}({int((a>=0.10).sum())}) le-10%={(a<=-0.10).mean():.4f}({int((a<=-0.10).sum())}) "
          f"PF={a[a>0].sum()/abs(a[a<0].sum()):.4f} sum={a.sum():+.6f}")

for lab, m in [("two_2024+2026_drop2022", (years==2024)|(years==2026)),
               ("two_2022+2026_drop2024", (years==2022)|(years==2026)),
               ("two_2022+2024_drop2026", (years==2022)|(years==2024)),
               ("three_2022+2024+2026", np.isin(years,[2022,2024,2026]))]:
    idx=np.where(m)[0]
    print(f"actual_5134 {lab}: n={int(m.sum())} entry_days={len({closed[i]['entry_date'] for i in idx})} "
          f"uniq_codes={len({closed[i]['code'] for i in idx})} net_mean={net[m].mean():+.6f} "
          f"entry_min={min(closed[i]['entry_date'] for i in idx)} entry_max={max(closed[i]['entry_date'] for i in idx)}")

groups = defaultdict(list)
for i, r in enumerate(closed):
    groups[(r["entry_date"], r["exit_date"])].append(i)
print(f"groups={len(groups)} entry_days={len({r['entry_date'] for r in closed})}")

Cf = C.copy()
for t in range(1, len(days)):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]

YRS = sorted(set(years.tolist()))
def run_pool(label, price_min=None, excl_limitup=False):
    rng = np.random.default_rng(SEED)  # 与5089一致:每池同种子新rng
    sub_sums = {lab: np.zeros(REPS) for lab, _ in SUBSETS}
    sub_n = {lab: 0 for lab, _ in SUBSETS}
    yr_sums = {y: np.zeros(REPS) for y in YRS}; yr_n = {y: 0 for y in YRS}
    pool_sizes = {lab: [] for lab, _ in SUBSETS}
    for (ed, xd), idxs in sorted(groups.items()):
        e, x, k = didx[ed], didx[xd], len(idxs)
        elig = main & np.isfinite(C[e]) & np.isfinite(C[x]) & (C[e] > 0) & (C[x] > 0)
        elig &= ~ISST[e]
        if price_min is not None: elig &= C[e] >= price_min
        if excl_limitup:
            day_ret = np.where(np.isfinite(Cf[e-1]) & (Cf[e-1] > 0), C[e]/np.where(Cf[e-1]>0, Cf[e-1], 1) - 1, 0)
            elig &= ~(day_ret >= 0.098)
        pool = np.where(elig)[0]
        g = C[x, pool] / C[e, pool] - 1
        g = g[np.abs(g) <= 2]
        assert len(g) >= k
        keys = rng.random((REPS, len(g)))
        pick = np.argpartition(keys, k, axis=1)[:, :k]
        drawn_sum = (g[pick] - COST).sum(axis=1)
        y = years[idxs[0]]; assert (years[idxs] == y).all()
        yr_sums[y] += drawn_sum; yr_n[y] += k
        for lab, m in SUBSETS:
            if m[idxs[0]]:
                sub_sums[lab] += drawn_sum; sub_n[lab] += k; pool_sizes[lab].append(len(g))
    print(f"\n== pool {label} reps={REPS} seed={SEED}")
    st = {}
    for lab, m in SUBSETS:
        dd = sub_sums[lab] / sub_n[lab]; act = float(net[m].mean())
        pct = float((dd < act).mean() * 100)
        z = (act - dd.mean()) / dd.std(ddof=1)
        st[lab] = dict(n=int(sub_n[lab]), actual=act, rand_mean=float(dd.mean()),
                       rand_med=float(np.median(dd)), rand_sd=float(dd.std(ddof=1)),
                       rand_p10=float(np.percentile(dd,10)), rand_p90=float(np.percentile(dd,90)),
                       p95=float(np.percentile(dd, 95)), p99=float(np.percentile(dd, 99)),
                       excess=float(act - dd.mean()), z=float(z), pct=pct,
                       share_ge=float((dd >= act).mean()),
                       mc_se_pp=float(np.sqrt(pct/100*(1-pct/100)/REPS)*100),
                       pool_med=int(np.median(pool_sizes[lab])))
        print(f"{lab}: n={int(sub_n[lab])} pool_med={st[lab]['pool_med']} actual={act:+.6f} "
              f"rand_mean={dd.mean():+.6f} rand_med={np.median(dd):+.6f} rand_sd={dd.std(ddof=1):.6f} "
              f"rand_p10={np.percentile(dd,10):+.6f} rand_p90={np.percentile(dd,90):+.6f} "
              f"rand_p95={np.percentile(dd,95):+.6f} rand_p99={np.percentile(dd,99):+.6f} "
              f"rand_min={dd.min():+.6f} rand_max={dd.max():+.6f} excess={act-dd.mean():+.6f} "
              f"z={z:+.3f} percentile={pct:.2f} share_ge={(dd>=act).mean():.4f} mc_se={st[lab]['mc_se_pp']:.2f}pp")
    # 剔除效应:段2全 -> 段2剔2025
    f, ex, y25, s1 = st["seg2_2024-26"], st["seg2_ex2025_2024+2026"], st["y2025_only"], st["seg1_2021-23"]
    print(f"drop2025: pct {f['pct']:.2f}->{ex['pct']:.2f} (d={ex['pct']-f['pct']:+.2f}pp) "
          f"excess {f['excess']:+.6f}->{ex['excess']:+.6f} (d={ex['excess']-f['excess']:+.6f}) "
          f"actual {f['actual']:+.6f}->{ex['actual']:+.6f} rand_mean {f['rand_mean']:+.6f}->{ex['rand_mean']:+.6f} "
          f"z {f['z']:+.3f}->{ex['z']:+.3f} rand_sd {f['rand_sd']:.6f}->{ex['rand_sd']:.6f}")
    print(f"drop2025 vs seg1: pct {s1['pct']:.2f} vs ex2025 {ex['pct']:.2f} (d={ex['pct']-s1['pct']:+.2f}pp) "
          f"excess seg1 {s1['excess']:+.6f} vs ex2025 {ex['excess']:+.6f} (d={ex['excess']-s1['excess']:+.6f})")
    # 2025对段2超额总和的贡献(笔数加权恒等式)
    tot = f["excess"] * f["n"]; c25 = y25["excess"] * y25["n"]; cex = ex["excess"] * ex["n"]
    print(f"excess_sum seg2={tot:+.6f} = 2025 {c25:+.6f} ({c25/tot*100:.1f}%) + ex2025 {cex:+.6f} ({cex/tot*100:.1f}%) "
          f"check={c25+cex:+.6f}; 2025 n share={y25['n']/f['n']*100:.1f}%")
    # 配对MC SE:段2全 vs 剔2025 分位差 / 剔2025 vs 段1 分位差(同rep指示差,仅模拟噪声)
    dist = {lab: sub_sums[lab] / sub_n[lab] for lab, _ in SUBSETS}
    act = {lab: float(net[m].mean()) for lab, m in SUBSETS}
    for a, bb in (("seg2_2024-26", "seg2_ex2025_2024+2026"), ("seg2_ex2025_2024+2026", "seg1_2021-23")):
        ind = (dist[a] < act[a]).astype(float) - (dist[bb] < act[bb]).astype(float)
        print(f"pct_diff_mc_se_paired {a} - {bb} = {ind.std(ddof=1)/np.sqrt(REPS)*100:.2f}pp")
    # 反事实:剔2025实际放入段1分布 / 段1实际放入剔2025分布
    print(f"counterfactual act_ex2025_vs_dist_seg1 percentile={(dist['seg1_2021-23'] < act['seg2_ex2025_2024+2026']).mean()*100:.2f}")
    print(f"counterfactual act_seg1_vs_dist_ex2025 percentile={(dist['seg2_ex2025_2024+2026'] < act['seg1_2021-23']).mean()*100:.2f}")

    # 5104 focus: seg1 yearly 2021/2022/2023 vs seg1 combined
    y21, y22, y23 = st["y2021_only"], st["y2022_only"], st["y2023_only"]
    for lab, yy in (("y2021", y21), ("y2022", y22), ("y2023", y23)):
        print(f"seg1_year {lab}: n={yy['n']} pct={yy['pct']:.2f} excess={yy['excess']:+.6f} "
              f"actual={yy['actual']:+.6f} rand_mean={yy['rand_mean']:+.6f} z={yy['z']:+.3f} "
              f"vs_seg1 pct_d={yy['pct']-s1['pct']:+.2f}pp excess_d={yy['excess']-s1['excess']:+.6f}")
    seg1_tot = s1["excess"]*s1["n"]
    cs = [(lab, yy["excess"]*yy["n"]) for lab, yy in (("2021", y21), ("2022", y22), ("2023", y23))]
    print(f"excess_sum seg1={seg1_tot:+.6f} = " + " + ".join(f"{lab} {c:+.6f} ({c/seg1_tot*100:.1f}%)" for lab, c in cs) +
          f" check={sum(c for _, c in cs):+.6f}; n_share " +
          "/".join(f"{lab}={yy['n']/s1['n']*100:.1f}%" for lab, yy in (("2021", y21), ("2022", y22), ("2023", y23))))
    print(f"weighted_check seg1 actual {(y21['actual']*y21['n']+y22['actual']*y22['n']+y23['actual']*y23['n'])/s1['n']:+.6f} vs {s1['actual']:+.6f}; "
          f"rand_mean {(y21['rand_mean']*y21['n']+y22['rand_mean']*y22['n']+y23['rand_mean']*y23['n'])/s1['n']:+.6f} vs {s1['rand_mean']:+.6f}; "
          f"excess {sum(c for _, c in cs)/s1['n']:+.6f} vs {s1['excess']:+.6f}")
    for a, bb in (("y2021_only","y2022_only"),("y2021_only","y2023_only"),("y2022_only","y2023_only"),
                  ("y2021_only","seg1_2021-23"),("y2022_only","seg1_2021-23"),("y2023_only","seg1_2021-23")):
        ind = (dist[a] < act[a]).astype(float) - (dist[bb] < act[bb]).astype(float)
        print(f"pct_diff_mc_se_paired {a} - {bb} = {ind.std(ddof=1)/np.sqrt(REPS)*100:.2f}pp diff={st[a]['pct']-st[bb]['pct']:+.2f}pp")
    for a, bb in (("y2021_only","y2022_only"),("y2022_only","y2021_only"),("y2021_only","y2023_only"),
                  ("y2023_only","y2021_only"),("y2022_only","y2023_only"),("y2023_only","y2022_only"),
                  ("y2021_only","seg1_2021-23"),("y2022_only","seg1_2021-23"),("y2023_only","seg1_2021-23")):
        print(f"counterfactual act_{a}_vs_dist_{bb} percentile={(dist[bb] < act[a]).mean()*100:.2f}")
    for c in (0.0025, 0.005, 0.01):
        print(f"cost_seg1yearly {c:.4f}: y2021/y2022/y2023/seg1 actual "
              f"{y21['actual']+(COST-c):+.6f}/{y22['actual']+(COST-c):+.6f}/{y23['actual']+(COST-c):+.6f}/{s1['actual']+(COST-c):+.6f} "
              f"rand_mean {y21['rand_mean']+(COST-c):+.6f}/{y22['rand_mean']+(COST-c):+.6f}/{y23['rand_mean']+(COST-c):+.6f}/{s1['rand_mean']+(COST-c):+.6f} "
              f"pct_same {y21['pct']:.2f}/{y22['pct']:.2f}/{y23['pct']:.2f}/{s1['pct']:.2f}")
    # leave-one-year-out within seg1 (same draws): seg1 minus each year
    for drop_lab, keep in (("drop2021_2022+2023", ("y2022_only","y2023_only")),
                           ("drop2022_2021+2023", ("y2021_only","y2023_only")),
                           ("drop2023_2021+2022", ("y2021_only","y2022_only"))):
        nn = sum(st[k]["n"] for k in keep)
        dd = sum(dist[k]*st[k]["n"] for k in keep)/nn
        aa = sum(act[k]*st[k]["n"] for k in keep)/nn
        print(f"seg1_{drop_lab}: n={nn} actual={aa:+.6f} rand_mean={dd.mean():+.6f} rand_sd={dd.std(ddof=1):.6f} "
              f"excess={aa-dd.mean():+.6f} z={(aa-dd.mean())/dd.std(ddof=1):+.3f} percentile={(dd<aa).mean()*100:.2f}")

    # 5099 focus: 2024 vs 2026 yearly, reconcile seg2 full & ex2025
    y24, y26 = st["y2024_only"], st["y2026_only"]
    print(f"y2024_vs_y2026: pct {y24['pct']:.2f} vs {y26['pct']:.2f} (d={y24['pct']-y26['pct']:+.2f}pp) "
          f"excess {y24['excess']:+.6f} vs {y26['excess']:+.6f} (d={y24['excess']-y26['excess']:+.6f}) "
          f"actual {y24['actual']:+.6f} vs {y26['actual']:+.6f} rand_mean {y24['rand_mean']:+.6f} vs {y26['rand_mean']:+.6f} "
          f"z {y24['z']:+.3f} vs {y26['z']:+.3f} n {y24['n']} vs {y26['n']}")
    ex_tot = ex["excess"]*ex["n"]; c24 = y24["excess"]*y24["n"]; c26 = y26["excess"]*y26["n"]
    print(f"excess_sum ex2025={ex_tot:+.6f} = 2024 {c24:+.6f} ({c24/ex_tot*100:.1f}%) + 2026 {c26:+.6f} ({c26/ex_tot*100:.1f}%) check={c24+c26:+.6f}; "
          f"n_share 2024={y24['n']/ex['n']*100:.1f}% 2026={y26['n']/ex['n']*100:.1f}%")
    print(f"weighted_check ex2025 actual {(y24['actual']*y24['n']+y26['actual']*y26['n'])/ex['n']:+.6f} vs {ex['actual']:+.6f}; "
          f"rand_mean {(y24['rand_mean']*y24['n']+y26['rand_mean']*y26['n'])/ex['n']:+.6f} vs {ex['rand_mean']:+.6f}; "
          f"excess {(c24+c26)/ex['n']:+.6f} vs {ex['excess']:+.6f}")
    print(f"seg2_reconcile pct full={f['pct']:.2f} ex2025={ex['pct']:.2f} y2024={y24['pct']:.2f} y2026={y26['pct']:.2f} y2025={y25['pct']:.2f}; "
          f"excess full={f['excess']:+.6f} ex2025={ex['excess']:+.6f}")
    for a, bb in (("y2024_only","y2026_only"),("y2024_only","seg2_ex2025_2024+2026"),("y2026_only","seg2_ex2025_2024+2026")):
        ind = (dist[a] < act[a]).astype(float) - (dist[bb] < act[bb]).astype(float)
        print(f"pct_diff_mc_se_paired {a} - {bb} = {ind.std(ddof=1)/np.sqrt(REPS)*100:.2f}pp diff={st[a]['pct']-st[bb]['pct']:+.2f}pp")
    print(f"counterfactual act_2024_vs_dist_2026 percentile={(dist['y2026_only'] < act['y2024_only']).mean()*100:.2f}")
    print(f"counterfactual act_2026_vs_dist_2024 percentile={(dist['y2024_only'] < act['y2026_only']).mean()*100:.2f}")
    print(f"counterfactual act_2024_vs_dist_ex2025 percentile={(dist['seg2_ex2025_2024+2026'] < act['y2024_only']).mean()*100:.2f}")
    print(f"counterfactual act_2026_vs_dist_ex2025 percentile={(dist['seg2_ex2025_2024+2026'] < act['y2026_only']).mean()*100:.2f}")
    for c in (0.0025, 0.005, 0.01):
        print(f"cost_yearly {c:.4f}: y2024/y2026/ex2025/seg2 actual "
              f"{y24['actual']+(COST-c):+.6f}/{y26['actual']+(COST-c):+.6f}/{ex['actual']+(COST-c):+.6f}/{f['actual']+(COST-c):+.6f} "
              f"rand_mean {y24['rand_mean']+(COST-c):+.6f}/{y26['rand_mean']+(COST-c):+.6f}/{ex['rand_mean']+(COST-c):+.6f}/{f['rand_mean']+(COST-c):+.6f} "
              f"pct_same {y24['pct']:.2f}/{y26['pct']:.2f}/{ex['pct']:.2f}/{f['pct']:.2f}")
    print("yearly (actual vs rand, same draws):")
    yr_out = {}
    for y in YRS:
        dd = yr_sums[y] / yr_n[y]; a = float(net[years == y].mean())
        yr_out[str(y)] = dict(n=int(yr_n[y]), actual=a, rand_mean=float(dd.mean()),
                              rand_med=float(np.median(dd)), pct=float((dd < a).mean()*100))
        print(f"year {y}: n={yr_n[y]} actual={a:+.6f} rand_mean={dd.mean():+.6f} rand_med={np.median(dd):+.6f} "
              f"rand_sd={dd.std(ddof=1):.6f} excess={a-dd.mean():+.6f} percentile={(dd<a).mean()*100:.2f}")
    # 5109 focus: six-year table (2021-2026) + seg1/seg2 merged-vs-yearly relation.
    # Pure post-draw aggregation on the same draws; rng order untouched.
    ylabs = [(2021, "y2021_only"), (2022, "y2022_only"), (2023, "y2023_only"),
             (2024, "y2024_only"), (2025, "y2025_only"), (2026, "y2026_only")]
    print(f"table_5109 pool={label} (year/seg n actual rand_mean rand_sd excess z pct share_ge mc_se pool_med)")
    for lab in [l for _, l in ylabs] + ["seg1_2021-23", "seg2_2024-26"]:
        v = st[lab]
        print(f"table_5109 {lab}: n={v['n']} actual={v['actual']:+.6f} rand_mean={v['rand_mean']:+.6f} "
              f"rand_med={v['rand_med']:+.6f} rand_sd={v['rand_sd']:.6f} excess={v['excess']:+.6f} "
              f"z={v['z']:+.3f} pct={v['pct']:.2f} share_ge={v['share_ge']:.4f} "
              f"mc_se={v['mc_se_pp']:.2f}pp pool_med={v['pool_med']}")
    for seg_lab, seg_years in (("seg1_2021-23", ylabs[:3]), ("seg2_2024-26", ylabs[3:])):
        sv = st[seg_lab]
        for y, lab in seg_years:
            v = st[lab]
            ind = (dist[seg_lab] < act[seg_lab]).astype(float) - (dist[lab] < act[lab]).astype(float)
            print(f"merged_vs_yearly {seg_lab} vs y{y}: pct {sv['pct']:.2f} vs {v['pct']:.2f} "
                  f"(d={sv['pct']-v['pct']:+.2f}pp paired_mc_se={ind.std(ddof=1)/np.sqrt(REPS)*100:.2f}pp) "
                  f"rand_sd {sv['rand_sd']:.6f} vs {v['rand_sd']:.6f} (ratio={sv['rand_sd']/v['rand_sd']:.4f}) "
                  f"excess {sv['excess']:+.6f} vs {v['excess']:+.6f} z {sv['z']:+.3f} vs {v['z']:+.3f} n {sv['n']} vs {v['n']}")
        tot_y = sum(st[l]["excess"]*st[l]["n"] for _, l in seg_years)
        print(f"excess_contrib {seg_lab} total={sv['excess']*sv['n']:+.6f} = " +
              " + ".join(f"{y} {st[l]['excess']*st[l]['n']:+.6f} ({st[l]['excess']*st[l]['n']/tot_y*100:.1f}%, n_share={st[l]['n']/sv['n']*100:.1f}%)"
                         for y, l in seg_years) +
              f" check={tot_y:+.6f}")
        print(f"weighted_check {seg_lab} actual {sum(st[l]['actual']*st[l]['n'] for _, l in seg_years)/sv['n']:+.6f} vs {sv['actual']:+.6f}; "
              f"rand_mean {sum(st[l]['rand_mean']*st[l]['n'] for _, l in seg_years)/sv['n']:+.6f} vs {sv['rand_mean']:+.6f}; "
              f"excess {tot_y/sv['n']:+.6f} vs {sv['excess']:+.6f}")
    six_tot = sum(st[l]["excess"]*st[l]["n"] for _, l in ylabs)
    six_n = sum(st[l]["n"] for _, l in ylabs)
    print(f"excess_contrib sixyear_2021-26 total={six_tot:+.6f} n={six_n} = " +
          " + ".join(f"{y} {st[l]['excess']*st[l]['n']:+.6f} ({st[l]['excess']*st[l]['n']/six_tot*100:.1f}%)" for y, l in ylabs) +
          f"; seg1 {s1['excess']*s1['n']:+.6f} ({s1['excess']*s1['n']/six_tot*100:.1f}%) "
          f"seg2 {f['excess']*f['n']:+.6f} ({f['excess']*f['n']/six_tot*100:.1f}%) check={s1['excess']*s1['n']+f['excess']*f['n']:+.6f}")
    print(f"pct_rank_5109 pool={label} years_desc=" +
          ">".join(f"{y}({st[l]['pct']:.2f})" for y, l in sorted(ylabs, key=lambda t: -st[t[1]]["pct"])) +
          f" seg1={s1['pct']:.2f} seg2={f['pct']:.2f}")
    for c in (0.0025, 0.005, 0.01):
        print(f"cost_sixyear {c:.4f}: " +
              " ".join(f"y{y} actual={st[l]['actual']+(COST-c):+.6f}/rand_mean={st[l]['rand_mean']+(COST-c):+.6f}/pct={st[l]['pct']:.2f}"
                       for y, l in ylabs) +
              f" seg1 actual={s1['actual']+(COST-c):+.6f}/rand_mean={s1['rand_mean']+(COST-c):+.6f}/pct={s1['pct']:.2f}"
              f" seg2 actual={f['actual']+(COST-c):+.6f}/rand_mean={f['rand_mean']+(COST-c):+.6f}/pct={f['pct']:.2f}")

    # 5114 focus: five-year merged ex-2025 (2021-24+2026) vs six-year merged
    # and vs yearly. Pure post-draw aggregation on the same draws.
    f5, f6 = st["five_ex2025_2021-24+2026"], st["six_2021-26"]
    print(f"table_5114 pool={label} (subset n actual rand_mean rand_sd excess z pct share_ge mc_se pool_med)")
    for lab in [l for _, l in ylabs] + ["five_ex2025_2021-24+2026", "six_2021-26"]:
        v = st[lab]
        print(f"table_5114 {lab}: n={v['n']} actual={v['actual']:+.6f} rand_mean={v['rand_mean']:+.6f} "
              f"rand_med={v['rand_med']:+.6f} rand_sd={v['rand_sd']:.6f} rand_p10={v['rand_p10']:+.6f} "
              f"rand_p90={v['rand_p90']:+.6f} excess={v['excess']:+.6f} excess_pp={v['excess']*100:+.4f} "
              f"z={v['z']:+.3f} pct={v['pct']:.2f} share_ge={v['share_ge']:.4f} "
              f"mc_se={v['mc_se_pp']:.2f}pp pool_med={v['pool_med']}")
    ind = (dist["five_ex2025_2021-24+2026"] < act["five_ex2025_2021-24+2026"]).astype(float) - \
          (dist["six_2021-26"] < act["six_2021-26"]).astype(float)
    print(f"five_vs_six pool={label}: pct {f5['pct']:.2f} vs {f6['pct']:.2f} "
          f"(d={f5['pct']-f6['pct']:+.2f}pp paired_mc_se={ind.std(ddof=1)/np.sqrt(REPS)*100:.2f}pp) "
          f"excess {f5['excess']:+.6f} vs {f6['excess']:+.6f} (d={f5['excess']-f6['excess']:+.6f}) "
          f"actual {f5['actual']:+.6f} vs {f6['actual']:+.6f} rand_mean {f5['rand_mean']:+.6f} vs {f6['rand_mean']:+.6f} "
          f"rand_sd {f5['rand_sd']:.6f} vs {f6['rand_sd']:.6f} (ratio_five/six={f5['rand_sd']/f6['rand_sd']:.4f}) "
          f"z {f5['z']:+.3f} vs {f6['z']:+.3f} n {f5['n']} vs {f6['n']}")
    for y, lab in ylabs:
        v = st[lab]
        ind5 = (dist["five_ex2025_2021-24+2026"] < act["five_ex2025_2021-24+2026"]).astype(float) - \
               (dist[lab] < act[lab]).astype(float)
        ind6 = (dist["six_2021-26"] < act["six_2021-26"]).astype(float) - \
               (dist[lab] < act[lab]).astype(float)
        print(f"merged_vs_yearly_5114 five vs y{y}: pct {f5['pct']:.2f} vs {v['pct']:.2f} "
              f"(d={f5['pct']-v['pct']:+.2f}pp paired_mc_se={ind5.std(ddof=1)/np.sqrt(REPS)*100:.2f}pp) "
              f"rand_sd {f5['rand_sd']:.6f} vs {v['rand_sd']:.6f} (ratio={f5['rand_sd']/v['rand_sd']:.4f}) "
              f"excess {f5['excess']:+.6f} vs {v['excess']:+.6f} z {f5['z']:+.3f} vs {v['z']:+.3f} n {f5['n']} vs {v['n']}")
        print(f"merged_vs_yearly_5114 six vs y{y}: pct {f6['pct']:.2f} vs {v['pct']:.2f} "
              f"(d={f6['pct']-v['pct']:+.2f}pp paired_mc_se={ind6.std(ddof=1)/np.sqrt(REPS)*100:.2f}pp) "
              f"rand_sd {f6['rand_sd']:.6f} vs {v['rand_sd']:.6f} (ratio={f6['rand_sd']/v['rand_sd']:.4f}) "
              f"excess {f6['excess']:+.6f} vs {v['excess']:+.6f} z {f6['z']:+.3f} vs {v['z']:+.3f} n {f6['n']} vs {v['n']}")
    five_years = [(y, l) for y, l in ylabs if y != 2025]
    five_tot = sum(st[l]["excess"]*st[l]["n"] for _, l in five_years)
    print(f"excess_contrib five_ex2025 total={f5['excess']*f5['n']:+.6f} n={f5['n']} = " +
          " + ".join(f"{y} {st[l]['excess']*st[l]['n']:+.6f} ({st[l]['excess']*st[l]['n']/five_tot*100:.1f}%, n_share={st[l]['n']/f5['n']*100:.1f}%)"
                     for y, l in five_years) +
          f" check={five_tot:+.6f}")
    print(f"excess_contrib six_vs_five pool={label}: six_total={f6['excess']*f6['n']:+.6f} = "
          f"five {f5['excess']*f5['n']:+.6f} ({f5['excess']*f5['n']/(f6['excess']*f6['n'])*100:.1f}%, n_share={f5['n']/f6['n']*100:.1f}%) + "
          f"2025 {y25['excess']*y25['n']:+.6f} ({y25['excess']*y25['n']/(f6['excess']*f6['n'])*100:.1f}%, n_share={y25['n']/f6['n']*100:.1f}%) "
          f"check={f5['excess']*f5['n']+y25['excess']*y25['n']:+.6f}")
    print(f"weighted_check five actual {sum(st[l]['actual']*st[l]['n'] for _, l in five_years)/f5['n']:+.6f} vs {f5['actual']:+.6f}; "
          f"rand_mean {sum(st[l]['rand_mean']*st[l]['n'] for _, l in five_years)/f5['n']:+.6f} vs {f5['rand_mean']:+.6f}; "
          f"excess {five_tot/f5['n']:+.6f} vs {f5['excess']:+.6f}")
    print(f"weighted_check six actual {(f5['actual']*f5['n']+y25['actual']*y25['n'])/f6['n']:+.6f} vs {f6['actual']:+.6f}; "
          f"rand_mean {(f5['rand_mean']*f5['n']+y25['rand_mean']*y25['n'])/f6['n']:+.6f} vs {f6['rand_mean']:+.6f}; "
          f"excess {(f5['excess']*f5['n']+y25['excess']*y25['n'])/f6['n']:+.6f} vs {f6['excess']:+.6f}")
    for c in (0.0025, 0.005, 0.01):
        print(f"cost_five_six {c:.4f}: five actual={f5['actual']+(COST-c):+.6f}/rand_mean={f5['rand_mean']+(COST-c):+.6f}/pct={f5['pct']:.2f} "
              f"six actual={f6['actual']+(COST-c):+.6f}/rand_mean={f6['rand_mean']+(COST-c):+.6f}/pct={f6['pct']:.2f} "
              f"excess_pp five={f5['excess']*100:+.4f} six={f6['excess']*100:+.4f}")

    # 5119 focus: leave-one-out within five-year merged ex-2025.
    # Pure post-draw aggregation on the same draws; rng order untouched.
    loo_defs = [(2021, "loo_drop2021_2022-24+2026", "y2021_only"),
                (2022, "loo_drop2022_2021+2023-24+2026", "y2022_only"),
                (2023, "loo_drop2023_2021-22+2024+2026", "y2023_only"),
                (2024, "loo_drop2024_2021-23+2026", "y2024_only"),
                (2026, "loo_drop2026_2021-24", "y2026_only")]
    print(f"table_5119 pool={label} base_five pct={f5['pct']:.2f} excess_pp={f5['excess']*100:+.4f} n={f5['n']}")
    for drop_y, lab, ylab in loo_defs:
        v, yv = st[lab], st[ylab]
        print(f"table_5119 {lab}: drop={drop_y} n={v['n']} actual={v['actual']:+.6f} rand_mean={v['rand_mean']:+.6f} "
              f"rand_med={v['rand_med']:+.6f} rand_sd={v['rand_sd']:.6f} rand_p10={v['rand_p10']:+.6f} "
              f"rand_p90={v['rand_p90']:+.6f} excess={v['excess']:+.6f} excess_pp={v['excess']*100:+.4f} "
              f"z={v['z']:+.3f} pct={v['pct']:.2f} share_ge={v['share_ge']:.4f} "
              f"mc_se={v['mc_se_pp']:.2f}pp pool_med={v['pool_med']}")
        ind_loo = (dist[lab] < act[lab]).astype(float) - (dist["five_ex2025_2021-24+2026"] < act["five_ex2025_2021-24+2026"]).astype(float)
        print(f"loo_vs_five pool={label} drop{drop_y}: pct {v['pct']:.2f} vs five {f5['pct']:.2f} "
              f"(d={v['pct']-f5['pct']:+.2f}pp paired_mc_se={ind_loo.std(ddof=1)/np.sqrt(REPS)*100:.2f}pp) "
              f"excess {v['excess']:+.6f} vs {f5['excess']:+.6f} (d={v['excess']-f5['excess']:+.6f}, d_pp={(v['excess']-f5['excess'])*100:+.4f}) "
              f"actual {v['actual']:+.6f} vs {f5['actual']:+.6f} rand_mean {v['rand_mean']:+.6f} vs {f5['rand_mean']:+.6f} "
              f"rand_sd {v['rand_sd']:.6f} vs {f5['rand_sd']:.6f} (ratio_loo/five={v['rand_sd']/f5['rand_sd']:.4f}) "
              f"z {v['z']:+.3f} vs {f5['z']:+.3f} n {v['n']} vs {f5['n']} dropped_n={yv['n']} dropped_pct={yv['pct']:.2f} dropped_excess_pp={yv['excess']*100:+.4f}")
        # excess-sum decomposition: five total = loo total + dropped year
        print(f"excess_contrib_5119 drop{drop_y} pool={label}: five_total={f5['excess']*f5['n']:+.6f} = "
              f"loo {v['excess']*v['n']:+.6f} ({v['excess']*v['n']/(f5['excess']*f5['n'])*100:.1f}%, n_share={v['n']/f5['n']*100:.1f}%) + "
              f"dropped{drop_y} {yv['excess']*yv['n']:+.6f} ({yv['excess']*yv['n']/(f5['excess']*f5['n'])*100:.1f}%, n_share={yv['n']/f5['n']*100:.1f}%) "
              f"check={v['excess']*v['n']+yv['excess']*yv['n']:+.6f}")
        print(f"weighted_check_5119 drop{drop_y} actual {(v['actual']*v['n']+yv['actual']*yv['n'])/f5['n']:+.6f} vs {f5['actual']:+.6f}; "
              f"rand_mean {(v['rand_mean']*v['n']+yv['rand_mean']*yv['n'])/f5['n']:+.6f} vs {f5['rand_mean']:+.6f}; "
              f"excess {(v['excess']*v['n']+yv['excess']*yv['n'])/f5['n']:+.6f} vs {f5['excess']:+.6f}")
    loo_pcts = [(st[lab]["pct"], drop_y) for drop_y, lab, _ in loo_defs]
    loo_ex = [(st[lab]["excess"], drop_y) for drop_y, lab, _ in loo_defs]
    print(f"loo_range pool={label}: pct min={min(loo_pcts)[0]:.2f}(drop{min(loo_pcts)[1]}) max={max(loo_pcts)[0]:.2f}(drop{max(loo_pcts)[1]}) "
          f"span={max(loo_pcts)[0]-min(loo_pcts)[0]:.2f}pp vs_five_d_min={min(loo_pcts)[0]-f5['pct']:+.2f}pp d_max={max(loo_pcts)[0]-f5['pct']:+.2f}pp; "
          f"excess_pp min={min(loo_ex)[0]*100:+.4f}(drop{min(loo_ex)[1]}) max={max(loo_ex)[0]*100:+.4f}(drop{max(loo_ex)[1]}) "
          f"all_pct_ge90={all(x>=90 for x,_ in loo_pcts)} all_excess_pos={all(x>0 for x,_ in loo_ex)}")
    for c in (0.0025, 0.005, 0.01):
        print(f"cost_loo {c:.4f} pool={label}: five actual={f5['actual']+(COST-c):+.6f}/rand_mean={f5['rand_mean']+(COST-c):+.6f}/pct={f5['pct']:.2f} " +
              " ".join(f"drop{drop_y} actual={st[lab]['actual']+(COST-c):+.6f}/rand_mean={st[lab]['rand_mean']+(COST-c):+.6f}/pct={st[lab]['pct']:.2f}/excess_pp={st[lab]['excess']*100:+.4f}"
                       for drop_y, lab, _ in loo_defs))
    # 5124 focus: composition of loo_drop2023 four-year merged (2021/22/24/26).
    # Pure post-draw aggregation on same draws; rng order untouched.
    m4 = st["loo_drop2023_2021-22+2024+2026"]
    yrs4 = [(2021, "y2021_only"), (2022, "y2022_only"), (2024, "y2024_only"), (2026, "y2026_only")]
    tot4 = m4["excess"] * m4["n"]
    print(f"table_5124 pool={label} merged_drop2023_2021+2022+2024+2026: n={m4['n']} actual={m4['actual']:+.6f} "
          f"rand_mean={m4['rand_mean']:+.6f} rand_med={m4['rand_med']:+.6f} rand_sd={m4['rand_sd']:.6f} "
          f"rand_p10={m4['rand_p10']:+.6f} rand_p90={m4['rand_p90']:+.6f} excess={m4['excess']:+.6f} "
          f"excess_pp={m4['excess']*100:+.4f} z={m4['z']:+.3f} pct={m4['pct']:.2f} share_ge={m4['share_ge']:.4f} "
          f"mc_se={m4['mc_se_pp']:.2f}pp pool_med={m4['pool_med']}")
    for y, lab in yrs4:
        v = st[lab]; contrib = v["excess"] * v["n"]
        ind4 = (dist["loo_drop2023_2021-22+2024+2026"] < act["loo_drop2023_2021-22+2024+2026"]).astype(float) - (dist[lab] < act[lab]).astype(float)
        print(f"table_5124 y{y}: n={v['n']} n_share={v['n']/m4['n']*100:.1f}% actual={v['actual']:+.6f} rand_mean={v['rand_mean']:+.6f} "
              f"rand_sd={v['rand_sd']:.6f} excess={v['excess']:+.6f} excess_pp={v['excess']*100:+.4f} z={v['z']:+.3f} pct={v['pct']:.2f} "
              f"share_ge={v['share_ge']:.4f} mc_se={v['mc_se_pp']:.2f}pp pool_med={v['pool_med']} "
              f"excess_sum_contrib={contrib:+.6f} contrib_share={contrib/tot4*100:.1f}% "
              f"contrib_to_merged_excess_pp={contrib/m4['n']*100:+.4f} "
              f"merged_vs_year pct_d={m4['pct']-v['pct']:+.2f}pp paired_mc_se={ind4.std(ddof=1)/np.sqrt(REPS)*100:.2f}pp "
              f"excess_d_pp={(m4['excess']-v['excess'])*100:+.4f} sd_ratio_merged/year={m4['rand_sd']/v['rand_sd']:.4f} "
              f"sd_narrowing={(1-m4['rand_sd']/v['rand_sd'])*100:.1f}% iid_sqrt_n_share={np.sqrt(v['n']/m4['n']):.4f} "
              f"z_merged_vs_year={m4['z']:+.3f} vs {v['z']:+.3f}")
    print(f"excess_contrib_5124 pool={label} merged_total={tot4:+.6f} n={m4['n']} = " +
          " + ".join(f"{y} {st[l]['excess']*st[l]['n']:+.6f} ({st[l]['excess']*st[l]['n']/tot4*100:.1f}%, n_share={st[l]['n']/m4['n']*100:.1f}%)" for y, l in yrs4) +
          f" check={sum(st[l]['excess']*st[l]['n'] for _, l in yrs4):+.6f}")
    print(f"weighted_check_5124 pool={label} actual {sum(st[l]['actual']*st[l]['n'] for _, l in yrs4)/m4['n']:+.6f} vs {m4['actual']:+.6f}; "
          f"rand_mean {sum(st[l]['rand_mean']*st[l]['n'] for _, l in yrs4)/m4['n']:+.6f} vs {m4['rand_mean']:+.6f}; "
          f"excess {sum(st[l]['excess']*st[l]['n'] for _, l in yrs4)/m4['n']:+.6f} vs {m4['excess']:+.6f}")
    # Aggregation narrowing: empirical merged var vs independent-draws prediction.
    # Draws are independent across (entry,exit) groups by construction (separate rng keys),
    # so cross-year covariance of the random means should be ~0; this is a design property,
    # not an economic diversification claim.
    w = np.array([st[l]["n"] / m4["n"] for _, l in yrs4])
    sds = np.array([st[l]["rand_sd"] for _, l in yrs4])
    pred_sd = float(np.sqrt(np.sum((w * sds) ** 2)))
    wavg_sd = float(np.sum(w * sds))
    print(f"sd_narrowing_5124 pool={label}: merged_sd={m4['rand_sd']:.6f} n_weighted_avg_year_sd={wavg_sd:.6f} "
          f"ratio_merged/wavg={m4['rand_sd']/wavg_sd:.4f} narrowing_vs_wavg={(1-m4['rand_sd']/wavg_sd)*100:.1f}% "
          f"indep_pred_sd={pred_sd:.6f} ratio_merged/pred={m4['rand_sd']/pred_sd:.4f} "
          f"var_merged={m4['rand_sd']**2:.8f} var_indep_pred={pred_sd**2:.8f} "
          f"year_sd_range={sds.min():.6f}-{sds.max():.6f} ratio_range={m4['rand_sd']/sds.max():.4f}-{m4['rand_sd']/sds.min():.4f}")
    for i in range(len(yrs4)):
        for j in range(i + 1, len(yrs4)):
            a_, b_ = dist[yrs4[i][1]], dist[yrs4[j][1]]
            print(f"rand_corr_5124 pool={label} y{yrs4[i][0]}_vs_y{yrs4[j][0]} corr={np.corrcoef(a_, b_)[0,1]:+.4f}")
    # Supplementary post-hoc: drop each year from the four-year set (three-year merged).
    for drop_y, drop_lab in yrs4:
        keep = [(y, l) for y, l in yrs4 if y != drop_y]
        nn = sum(st[l]["n"] for _, l in keep)
        dd = sum(dist[l] * st[l]["n"] for _, l in keep) / nn
        aa = sum(act[l] * st[l]["n"] for _, l in keep) / nn
        print(f"drop2023_then_drop{drop_y} pool={label}: keep={'+'.join(str(y) for y, _ in keep)} n={nn} actual={aa:+.6f} "
              f"rand_mean={dd.mean():+.6f} rand_sd={dd.std(ddof=1):.6f} excess={aa-dd.mean():+.6f} excess_pp={(aa-dd.mean())*100:+.4f} "
              f"z={(aa-dd.mean())/dd.std(ddof=1):+.3f} pct={(dd<aa).mean()*100:.2f} pct_d_vs_merged4={(dd<aa).mean()*100-m4['pct']:+.2f}pp")
    for c in (0.0025, 0.005, 0.01):
        print(f"cost_5124 {c:.4f} pool={label}: merged4 actual={m4['actual']+(COST-c):+.6f}/rand_mean={m4['rand_mean']+(COST-c):+.6f}/pct={m4['pct']:.2f}/excess_pp={m4['excess']*100:+.4f} " +
              " ".join(f"y{y} actual={st[l]['actual']+(COST-c):+.6f}/rand_mean={st[l]['rand_mean']+(COST-c):+.6f}/pct={st[l]['pct']:.2f}/excess_pp={st[l]['excess']*100:+.4f}" for y, l in yrs4))


    # 5129 focus: composition of three-year merged 2022+2024+2026 (four-year ex2023
    # further ex2021). Pure post-draw aggregation on same draws; rng order untouched.
    yrs3 = [(2022, "y2022_only"), (2024, "y2024_only"), (2026, "y2026_only")]
    n3 = sum(st[l]["n"] for _, l in yrs3)
    d3 = sum(dist[l] * st[l]["n"] for _, l in yrs3) / n3
    a3 = sum(act[l] * st[l]["n"] for _, l in yrs3) / n3
    pct3 = float((d3 < a3).mean() * 100)
    m3 = dict(n=int(n3), actual=float(a3), rand_mean=float(d3.mean()),
              rand_med=float(np.median(d3)), rand_sd=float(d3.std(ddof=1)),
              rand_p10=float(np.percentile(d3, 10)), rand_p90=float(np.percentile(d3, 90)),
              excess=float(a3 - d3.mean()), z=float((a3 - d3.mean()) / d3.std(ddof=1)),
              pct=pct3, share_ge=float((d3 >= a3).mean()),
              mc_se_pp=float(np.sqrt(pct3/100*(1-pct3/100)/REPS)*100),
              pool_med=int(np.median(pool_sizes["y2022_only"] + pool_sizes["y2024_only"] + pool_sizes["y2026_only"])))
    st["three_2022+2024+2026"] = m3
    tot3 = m3["excess"] * m3["n"]
    print(f"table_5129 pool={label} merged_three_2022+2024+2026: n={m3['n']} actual={m3['actual']:+.6f} "
          f"rand_mean={m3['rand_mean']:+.6f} rand_med={m3['rand_med']:+.6f} rand_sd={m3['rand_sd']:.6f} "
          f"rand_p10={m3['rand_p10']:+.6f} rand_p90={m3['rand_p90']:+.6f} excess={m3['excess']:+.6f} "
          f"excess_pp={m3['excess']*100:+.4f} z={m3['z']:+.3f} pct={m3['pct']:.2f} share_ge={m3['share_ge']:.4f} "
          f"mc_se={m3['mc_se_pp']:.2f}pp pool_med={m3['pool_med']} "
          f"vs_merged4 pct_d={m3['pct']-m4['pct']:+.2f}pp excess_d_pp={(m3['excess']-m4['excess'])*100:+.4f} "
          f"sd_ratio_three/four={m3['rand_sd']/m4['rand_sd']:.4f} z_vs_four={m3['z']:+.3f} vs {m4['z']:+.3f}")
    for y, lab in yrs3:
        v = st[lab]; contrib = v["excess"] * v["n"]
        ind3 = (d3 < a3).astype(float) - (dist[lab] < act[lab]).astype(float)
        print(f"table_5129 y{y}: n={v['n']} n_share={v['n']/m3['n']*100:.1f}% actual={v['actual']:+.6f} rand_mean={v['rand_mean']:+.6f} "
              f"rand_sd={v['rand_sd']:.6f} excess={v['excess']:+.6f} excess_pp={v['excess']*100:+.4f} z={v['z']:+.3f} pct={v['pct']:.2f} "
              f"share_ge={v['share_ge']:.4f} mc_se={v['mc_se_pp']:.2f}pp pool_med={v['pool_med']} "
              f"excess_sum_contrib={contrib:+.6f} contrib_share={contrib/tot3*100:.1f}% "
              f"contrib_to_merged_excess_pp={contrib/m3['n']*100:+.4f} "
              f"merged_vs_year pct_d={m3['pct']-v['pct']:+.2f}pp paired_mc_se={ind3.std(ddof=1)/np.sqrt(REPS)*100:.2f}pp "
              f"excess_d_pp={(m3['excess']-v['excess'])*100:+.4f} sd_ratio_merged/year={m3['rand_sd']/v['rand_sd']:.4f} "
              f"sd_narrowing={(1-m3['rand_sd']/v['rand_sd'])*100:.1f}% iid_sqrt_n_share={np.sqrt(v['n']/m3['n']):.4f} "
              f"z_merged_vs_year={m3['z']:+.3f} vs {v['z']:+.3f}")
    print(f"excess_contrib_5129 pool={label} merged_total={tot3:+.6f} n={m3['n']} = " +
          " + ".join(f"{y} {st[l]['excess']*st[l]['n']:+.6f} ({st[l]['excess']*st[l]['n']/tot3*100:.1f}%, n_share={st[l]['n']/m3['n']*100:.1f}%)" for y, l in yrs3) +
          f" check={sum(st[l]['excess']*st[l]['n'] for _, l in yrs3):+.6f}")
    print(f"weighted_check_5129 pool={label} actual {sum(st[l]['actual']*st[l]['n'] for _, l in yrs3)/m3['n']:+.6f} vs {m3['actual']:+.6f}; "
          f"rand_mean {sum(st[l]['rand_mean']*st[l]['n'] for _, l in yrs3)/m3['n']:+.6f} vs {m3['rand_mean']:+.6f}; "
          f"excess {sum(st[l]['excess']*st[l]['n'] for _, l in yrs3)/m3['n']:+.6f} vs {m3['excess']:+.6f}")
    w3 = np.array([st[l]["n"] / m3["n"] for _, l in yrs3])
    sds3 = np.array([st[l]["rand_sd"] for _, l in yrs3])
    pred3 = float(np.sqrt(np.sum((w3 * sds3) ** 2))); wavg3 = float(np.sum(w3 * sds3))
    print(f"sd_narrowing_5129 pool={label}: merged_sd={m3['rand_sd']:.6f} n_weighted_avg_year_sd={wavg3:.6f} "
          f"ratio_merged/wavg={m3['rand_sd']/wavg3:.4f} narrowing_vs_wavg={(1-m3['rand_sd']/wavg3)*100:.1f}% "
          f"indep_pred_sd={pred3:.6f} ratio_merged/pred={m3['rand_sd']/pred3:.4f} "
          f"var_merged={m3['rand_sd']**2:.8f} var_indep_pred={pred3**2:.8f} "
          f"year_sd_range={sds3.min():.6f}-{sds3.max():.6f} ratio_range={m3['rand_sd']/sds3.max():.4f}-{m3['rand_sd']/sds3.min():.4f}")
    for i in range(len(yrs3)):
        for j in range(i + 1, len(yrs3)):
            print(f"rand_corr_5129 pool={label} y{yrs3[i][0]}_vs_y{yrs3[j][0]} corr={np.corrcoef(dist[yrs3[i][1]], dist[yrs3[j][1]])[0,1]:+.4f}")
    # Leave-one-out within the three-year set (two-year merged), same draws.
    for drop_y, drop_lab in yrs3:
        keep = [(y, l) for y, l in yrs3 if y != drop_y]
        nn = sum(st[l]["n"] for _, l in keep)
        dd = sum(dist[l] * st[l]["n"] for _, l in keep) / nn
        aa = sum(act[l] * st[l]["n"] for _, l in keep) / nn
        pct_loo = float((dd < aa).mean() * 100)
        st[f"three_then_drop{drop_y}"] = dict(n=int(nn), actual=float(aa), rand_mean=float(dd.mean()),
            rand_sd=float(dd.std(ddof=1)), excess=float(aa - dd.mean()),
            z=float((aa - dd.mean()) / dd.std(ddof=1)), pct=pct_loo)
        ind_loo3 = (dd < aa).astype(float) - (d3 < a3).astype(float)
        print(f"three_then_drop{drop_y} pool={label}: keep={'+'.join(str(y) for y, _ in keep)} n={nn} actual={aa:+.6f} "
              f"rand_mean={dd.mean():+.6f} rand_sd={dd.std(ddof=1):.6f} excess={aa-dd.mean():+.6f} excess_pp={(aa-dd.mean())*100:+.4f} "
              f"z={(aa-dd.mean())/dd.std(ddof=1):+.3f} pct={pct_loo:.2f} pct_d_vs_merged3={pct_loo-m3['pct']:+.2f}pp "
              f"paired_mc_se={ind_loo3.std(ddof=1)/np.sqrt(REPS)*100:.2f}pp pct_d_vs_merged4={pct_loo-m4['pct']:+.2f}pp "
              f"dropped_excess_pp={st[drop_lab]['excess']*100:+.4f} dropped_contrib_share={st[drop_lab]['excess']*st[drop_lab]['n']/tot3*100:.1f}%")
    for c in (0.0025, 0.005, 0.01):
        print(f"cost_5129 {c:.4f} pool={label}: merged3 actual={m3['actual']+(COST-c):+.6f}/rand_mean={m3['rand_mean']+(COST-c):+.6f}/pct={m3['pct']:.2f}/excess_pp={m3['excess']*100:+.4f} " +
              " ".join(f"y{y} actual={st[l]['actual']+(COST-c):+.6f}/rand_mean={st[l]['rand_mean']+(COST-c):+.6f}/pct={st[l]['pct']:.2f}/excess_pp={st[l]['excess']*100:+.4f}" for y, l in yrs3))


    # 5134 focus: composition & narrowing of the three two-year merged sets
    # (three-year 2022+2024+2026 leave-one-year-out). Same draws, post-aggregation.
    two_defs = [(2022, [(2024, "y2024_only"), (2026, "y2026_only")]),
                (2024, [(2022, "y2022_only"), (2026, "y2026_only")]),
                (2026, [(2022, "y2022_only"), (2024, "y2024_only")])]
    for drop_y, keep in two_defs:
        nn = sum(st[l]["n"] for _, l in keep)
        dd = sum(dist[l] * st[l]["n"] for _, l in keep) / nn
        aa = sum(act[l] * st[l]["n"] for _, l in keep) / nn
        pct2 = float((dd < aa).mean() * 100)
        v2 = dict(n=int(nn), actual=float(aa), rand_mean=float(dd.mean()),
                  rand_med=float(np.median(dd)), rand_sd=float(dd.std(ddof=1)),
                  rand_p10=float(np.percentile(dd, 10)), rand_p90=float(np.percentile(dd, 90)),
                  excess=float(aa - dd.mean()), z=float((aa - dd.mean()) / dd.std(ddof=1)),
                  pct=pct2, share_ge=float((dd >= aa).mean()),
                  mc_se_pp=float(np.sqrt(pct2/100*(1-pct2/100)/REPS)*100),
                  pool_med=int(np.median(sum([pool_sizes[l] for _, l in keep], []))))
        st[f"two_drop{drop_y}"] = v2
        tot2 = v2["excess"] * v2["n"]
        ind_vs3 = (dd < aa).astype(float) - (d3 < a3).astype(float)
        print(f"table_5134 pool={label} two_drop{drop_y}_keep={'+'.join(str(y) for y,_ in keep)}: n={v2['n']} actual={v2['actual']:+.6f} "
              f"rand_mean={v2['rand_mean']:+.6f} rand_med={v2['rand_med']:+.6f} rand_sd={v2['rand_sd']:.6f} "
              f"rand_p10={v2['rand_p10']:+.6f} rand_p90={v2['rand_p90']:+.6f} excess={v2['excess']:+.6f} "
              f"excess_pp={v2['excess']*100:+.4f} z={v2['z']:+.3f} pct={v2['pct']:.2f} share_ge={v2['share_ge']:.4f} "
              f"mc_se={v2['mc_se_pp']:.2f}pp pool_med={v2['pool_med']} "
              f"vs_three pct_d={v2['pct']-m3['pct']:+.2f}pp paired_mc_se={ind_vs3.std(ddof=1)/np.sqrt(REPS)*100:.2f}pp "
              f"excess_d_pp={(v2['excess']-m3['excess'])*100:+.4f} sd_ratio_two/three={v2['rand_sd']/m3['rand_sd']:.4f} "
              f"z_vs_three={v2['z']:+.3f} vs {m3['z']:+.3f} dropped_y={drop_y} "
              f"dropped_excess_pp={st[f'y{drop_y}_only']['excess']*100:+.4f} dropped_contrib_share_three={st[f'y{drop_y}_only']['excess']*st[f'y{drop_y}_only']['n']/tot3*100:.1f}%")
        for y, lab in keep:
            v = st[lab]; contrib = v["excess"] * v["n"]
            ind2 = (dd < aa).astype(float) - (dist[lab] < act[lab]).astype(float)
            print(f"table_5134 two_drop{drop_y} y{y}: n={v['n']} n_share={v['n']/v2['n']*100:.1f}% actual={v['actual']:+.6f} rand_mean={v['rand_mean']:+.6f} "
                  f"rand_sd={v['rand_sd']:.6f} excess={v['excess']:+.6f} excess_pp={v['excess']*100:+.4f} z={v['z']:+.3f} pct={v['pct']:.2f} "
                  f"share_ge={v['share_ge']:.4f} mc_se={v['mc_se_pp']:.2f}pp pool_med={v['pool_med']} "
                  f"excess_sum_contrib={contrib:+.6f} contrib_share={contrib/tot2*100:.1f}% "
                  f"contrib_to_two_excess_pp={contrib/v2['n']*100:+.4f} "
                  f"two_vs_year pct_d={v2['pct']-v['pct']:+.2f}pp paired_mc_se={ind2.std(ddof=1)/np.sqrt(REPS)*100:.2f}pp "
                  f"excess_d_pp={(v2['excess']-v['excess'])*100:+.4f} sd_ratio_two/year={v2['rand_sd']/v['rand_sd']:.4f} "
                  f"sd_narrowing={(1-v2['rand_sd']/v['rand_sd'])*100:.1f}% iid_sqrt_n_share={np.sqrt(v['n']/v2['n']):.4f} "
                  f"z_two_vs_year={v2['z']:+.3f} vs {v['z']:+.3f}")
        print(f"excess_contrib_5134 pool={label} two_drop{drop_y} merged_total={tot2:+.6f} n={v2['n']} = " +
              " + ".join(f"{y} {st[l]['excess']*st[l]['n']:+.6f} ({st[l]['excess']*st[l]['n']/tot2*100:.1f}%, n_share={st[l]['n']/v2['n']*100:.1f}%)" for y, l in keep) +
              f" check={sum(st[l]['excess']*st[l]['n'] for _, l in keep):+.6f}")
        print(f"weighted_check_5134 pool={label} two_drop{drop_y} actual {sum(st[l]['actual']*st[l]['n'] for _, l in keep)/v2['n']:+.6f} vs {v2['actual']:+.6f}; "
              f"rand_mean {sum(st[l]['rand_mean']*st[l]['n'] for _, l in keep)/v2['n']:+.6f} vs {v2['rand_mean']:+.6f}; "
              f"excess {sum(st[l]['excess']*st[l]['n'] for _, l in keep)/v2['n']:+.6f} vs {v2['excess']:+.6f}")
        w2 = np.array([st[l]["n"] / v2["n"] for _, l in keep]); sds2 = np.array([st[l]["rand_sd"] for _, l in keep])
        pred2 = float(np.sqrt(np.sum((w2 * sds2) ** 2))); wavg2 = float(np.sum(w2 * sds2))
        print(f"sd_narrowing_5134 pool={label} two_drop{drop_y}: merged_sd={v2['rand_sd']:.6f} n_weighted_avg_year_sd={wavg2:.6f} "
              f"ratio_merged/wavg={v2['rand_sd']/wavg2:.4f} narrowing_vs_wavg={(1-v2['rand_sd']/wavg2)*100:.1f}% "
              f"indep_pred_sd={pred2:.6f} ratio_merged/pred={v2['rand_sd']/pred2:.4f} "
              f"var_merged={v2['rand_sd']**2:.8f} var_indep_pred={pred2**2:.8f} "
              f"year_sd_range={sds2.min():.6f}-{sds2.max():.6f} ratio_range={v2['rand_sd']/sds2.max():.4f}-{v2['rand_sd']/sds2.min():.4f} "
              f"corr_keep={np.corrcoef(dist[keep[0][1]], dist[keep[1][1]])[0,1]:+.4f}")
        for c in (0.0025, 0.005, 0.01):
            print(f"cost_5134 {c:.4f} pool={label} two_drop{drop_y} actual={v2['actual']+(COST-c):+.6f}/rand_mean={v2['rand_mean']+(COST-c):+.6f}/pct={v2['pct']:.2f}/excess_pp={v2['excess']*100:+.4f} " +
                  " ".join(f"y{y} actual={st[l]['actual']+(COST-c):+.6f}/rand_mean={st[l]['rand_mean']+(COST-c):+.6f}/pct={st[l]['pct']:.2f}/excess_pp={st[l]['excess']*100:+.4f}" for y, l in keep))
    pcts2 = [(st[f"two_drop{dy}"]["pct"], dy) for dy, _ in two_defs]
    exs2 = [(st[f"two_drop{dy}"]["excess"]*100, dy) for dy, _ in two_defs]
    print(f"two_range_5134 pool={label}: pct min={min(pcts2)[0]:.2f}(drop{min(pcts2)[1]}) max={max(pcts2)[0]:.2f}(drop{max(pcts2)[1]}) "
          f"span={max(pcts2)[0]-min(pcts2)[0]:.2f}pp excess_pp min={min(exs2)[0]:+.4f}(drop{min(exs2)[1]}) max={max(exs2)[0]:+.4f}(drop{max(exs2)[1]}) "
          f"three_pct={m3['pct']:.2f} three_excess_pp={m3['excess']*100:+.4f}")

    # 5139 focus: why is the highest-percentile two-year group highest?
    # Recompute the three two-year random-mean distributions from the same
    # draws (post-aggregation only, rng order untouched) and decompose the
    # gap vs each other group: log-z split into excess-mean effect and
    # sd-narrowing effect; sd effect further split into n effect
    # (0.5*ln(n_hi/n_other)) and implied per-trade sd effect
    # (ln(sd_other*sqrt(n_other)/(sd_hi*sqrt(n_hi)))). Empirical
    # counterfactual percentiles rescale/shift the hi distribution.
    import math as _math
    two_dist, two_act = {}, {}
    for drop_y, keep in two_defs:
        nn = sum(st[l]["n"] for _, l in keep)
        two_dist[drop_y] = sum(dist[l] * st[l]["n"] for _, l in keep) / nn
        two_act[drop_y] = sum(act[l] * st[l]["n"] for _, l in keep) / nn
    hi_y = max((dy for dy, _ in two_defs), key=lambda dy: st[f"two_drop{dy}"]["pct"])
    hi = st[f"two_drop{hi_y}"]
    print(f"table_5139 pool={label} highest=two_drop{hi_y} keep={'+'.join(str(y) for y,_ in dict(two_defs)[hi_y])} "
          f"n={hi['n']} actual={hi['actual']:+.6f} rand_mean={hi['rand_mean']:+.6f} rand_sd={hi['rand_sd']:.6f} "
          f"excess_pp={hi['excess']*100:+.4f} z={hi['z']:+.3f} pct={hi['pct']:.2f} share_ge={hi['share_ge']:.4f} mc_se={hi['mc_se_pp']:.2f}pp")
    for dy, keep in two_defs:
        v = st[f"two_drop{dy}"]
        yrs = "+".join(f"{y}(n={st[l]['n']},excess_pp={st[l]['excess']*100:+.4f},rand_sd={st[l]['rand_sd']:.6f},pct={st[l]['pct']:.2f})" for y, l in keep)
        print(f"table_5139 pool={label} two_drop{dy}: n={v['n']} rand_sd={v['rand_sd']:.6f} excess_pp={v['excess']*100:+.4f} "
              f"z={v['z']:+.3f} pct={v['pct']:.2f} implied_pertrade_sd={v['rand_sd']*_math.sqrt(v['n']):.6f} years={yrs}")
    for dy, keep in two_defs:
        if dy == hi_y: continue
        v = st[f"two_drop{dy}"]
        ind = (two_dist[hi_y] < two_act[hi_y]).astype(float) - (two_dist[dy] < two_act[dy]).astype(float)
        ln_z = _math.log(hi["z"] / v["z"]); ln_ex = _math.log(hi["excess"] / v["excess"])
        ln_sd = _math.log(v["rand_sd"] / hi["rand_sd"])
        ln_n = 0.5 * _math.log(hi["n"] / v["n"]); ln_pt = ln_sd - ln_n
        print(f"decomp_5139 pool={label} hi_drop{hi_y}_vs_drop{dy}: pct {hi['pct']:.2f} vs {v['pct']:.2f} "
              f"(d={hi['pct']-v['pct']:+.2f}pp paired_mc_se={ind.std(ddof=1)/np.sqrt(REPS)*100:.2f}pp) "
              f"n {hi['n']} vs {v['n']} (d={hi['n']-v['n']:+d}) rand_sd {hi['rand_sd']:.6f} vs {v['rand_sd']:.6f} "
              f"(ratio_hi/other={hi['rand_sd']/v['rand_sd']:.4f}) excess_pp {hi['excess']*100:+.4f} vs {v['excess']*100:+.4f} "
              f"(d_pp={(hi['excess']-v['excess'])*100:+.4f}) z {hi['z']:+.3f} vs {v['z']:+.3f} (d={hi['z']-v['z']:+.3f}) "
              f"ln_z_ratio={ln_z:+.4f} = ln_excess_effect {ln_ex:+.4f} ({ln_ex/ln_z*100:.1f}%) + ln_sd_effect {ln_sd:+.4f} ({ln_sd/ln_z*100:.1f}%); "
              f"ln_sd_effect = ln_n_effect {ln_n:+.4f} ({ln_n/ln_z*100:.1f}% of ln_z) + ln_pertrade_sd_effect {ln_pt:+.4f} ({ln_pt/ln_z*100:.1f}% of ln_z) "
              f"check={ln_ex+ln_n+ln_pt:+.4f}")
        # Empirical counterfactuals on the hi distribution (same draws):
        # (i) hi excess replaced by other's excess (actual shifted);
        # (ii) hi sd rescaled to other's sd around hi rand_mean;
        # (iii) both. Percentile of (possibly shifted) actual in cf dist.
        dd_hi = two_dist[hi_y]
        act_ex_cf = hi["rand_mean"] + v["excess"]
        dd_sd_cf = hi["rand_mean"] + (dd_hi - hi["rand_mean"]) * (v["rand_sd"] / hi["rand_sd"])
        print(f"counterfactual_5139 pool={label} hi_drop{hi_y}_vs_drop{dy}: pct_hi={hi['pct']:.2f} pct_other={v['pct']:.2f} "
              f"pct_hi_with_other_excess={(dd_hi < act_ex_cf).mean()*100:.2f} "
              f"pct_hi_with_other_sd={(dd_sd_cf < two_act[hi_y]).mean()*100:.2f} "
              f"pct_hi_with_both={(dd_sd_cf < act_ex_cf).mean()*100:.2f} "
              f"z_hi_with_other_excess={v['excess']/hi['rand_sd']:+.3f} z_hi_with_other_sd={hi['excess']/v['rand_sd']:+.3f}")
        # Excess-gap composition: common year weight shift + swapped years.
        hi_years = dict((y, l) for y, l in dict(two_defs)[hi_y]); ot_years = dict((y, l) for y, l in keep)
        common = sorted(set(hi_years) & set(ot_years))
        parts = []
        for y in common:
            w_hi = st[hi_years[y]]["n"] / hi["n"]; w_ot = st[ot_years[y]]["n"] / v["n"]
            parts.append(f"common{y} w {w_hi*100:.1f}% vs {w_ot*100:.1f}% contrib_d_pp={(w_hi-w_ot)*st[hi_years[y]]['excess']*100:+.4f}")
        for y in sorted(set(hi_years) - set(ot_years)):
            parts.append(f"hi_only{y} w={st[hi_years[y]]['n']/hi['n']*100:.1f}% excess_pp={st[hi_years[y]]['excess']*100:+.4f} "
                         f"contrib_pp={st[hi_years[y]]['n']/hi['n']*st[hi_years[y]]['excess']*100:+.4f}")
        for y in sorted(set(ot_years) - set(hi_years)):
            parts.append(f"other_only{y} w={st[ot_years[y]]['n']/v['n']*100:.1f}% excess_pp={st[ot_years[y]]['excess']*100:+.4f} "
                         f"contrib_pp={st[ot_years[y]]['n']/v['n']*st[ot_years[y]]['excess']*100:+.4f}")
        print(f"excess_gap_5139 pool={label} hi_drop{hi_y}_vs_drop{dy} d_pp={(hi['excess']-v['excess'])*100:+.4f}: " + "; ".join(parts))
    for c in (0.0025, 0.005, 0.01):
        print(f"cost_5139 {c:.4f} pool={label}: " +
              " ".join(f"two_drop{dy} actual={st[f'two_drop{dy}']['actual']+(COST-c):+.6f}/rand_mean={st[f'two_drop{dy}']['rand_mean']+(COST-c):+.6f}/pct={st[f'two_drop{dy}']['pct']:.2f}/excess_pp={st[f'two_drop{dy}']['excess']*100:+.4f}"
                       for dy, _ in two_defs))

    # 5144 focus: MC-error audit of the drop2026 percentile gaps.
    # Same draws as 5139 (post-aggregation only, rng order untouched).
    # For hi=drop2026 vs each other two-year group, the paired MC SE of the
    # percentile difference is sd(ind_hi-ind_other)/sqrt(B) with
    # ind = 1{random mean < actual}. Decompose its variance into
    # Var(ind_hi)+Var(ind_other)-2Cov(ind_hi,ind_other) (sample, ddof=1,
    # matching the 5139 paired_se formula), count the 2x2 indicator table
    # (diff is carried entirely by discordant reps), compare with the
    # independent-indicator benchmark sqrt(se_hi^2+se_other^2), and report
    # the MC-only interval diff +- 1.96*paired_se. This SE measures
    # simulation noise at B=1000 only; it is NOT sampling/economic
    # uncertainty and NOT multiple-testing corrected.
    mc5144 = {}
    ind_hi = (two_dist[hi_y] < two_act[hi_y]).astype(float)
    for dy, keep in two_defs:
        if dy == hi_y: continue
        v = st[f"two_drop{dy}"]
        ind_ot = (two_dist[dy] < two_act[dy]).astype(float)
        d = ind_hi - ind_ot
        p_hi, p_ot = float(ind_hi.mean()), float(ind_ot.mean())
        diff_pp = (p_hi - p_ot) * 100
        paired_se = float(d.std(ddof=1) / np.sqrt(REPS) * 100)
        se_hi = float(np.sqrt(p_hi * (1 - p_hi) / REPS) * 100)
        se_ot = float(np.sqrt(p_ot * (1 - p_ot) / REPS) * 100)
        se_ind = float(np.sqrt(se_hi**2 + se_ot**2))
        var_hi = float(ind_hi.var(ddof=1)); var_ot = float(ind_ot.var(ddof=1))
        cov_ind = float(np.cov(ind_hi, ind_ot, ddof=1)[0, 1])
        var_d = float(d.var(ddof=1))
        # variance components in pp^2 of the paired SE
        comp_hi = var_hi / REPS * 100**2; comp_ot = var_ot / REPS * 100**2
        comp_cov = -2 * cov_ind / REPS * 100**2
        both1 = int(((ind_hi == 1) & (ind_ot == 1)).sum())
        hi_only = int(((ind_hi == 1) & (ind_ot == 0)).sum())
        ot_only = int(((ind_hi == 0) & (ind_ot == 1)).sum())
        both0 = int(((ind_hi == 0) & (ind_ot == 0)).sum())
        assert both1 + hi_only + ot_only + both0 == REPS
        assert hi_only - ot_only == round(diff_pp * REPS / 100)
        corr_ind = float(np.corrcoef(ind_hi, ind_ot)[0, 1])
        corr_dist = float(np.corrcoef(two_dist[hi_y], two_dist[dy])[0, 1])
        # shared-year channel: common year weight in each group and the
        # covariance it mechanically induces between the random means
        hi_years = dict((y, l) for y, l in dict(two_defs)[hi_y])
        ot_years = dict((y, l) for y, l in keep)
        common = sorted(set(hi_years) & set(ot_years))
        assert len(common) == 1
        cy = common[0]
        w_hi = st[hi_years[cy]]["n"] / hi["n"]; w_ot = st[ot_years[cy]]["n"] / v["n"]
        var_cy = float(dist[hi_years[cy]].var(ddof=1))
        cov_dist = float(np.cov(two_dist[hi_y], two_dist[dy], ddof=1)[0, 1])
        cov_shared_pred = w_hi * w_ot * var_cy
        # approx SE of the paired-SE estimate itself (delta method on the
        # variance of d in {-1,0,1}; labelled approx, population moments)
        m_d = float(d.mean()); sig2 = float(((d - m_d)**2).mean())
        mu4 = float(((d - m_d)**4).mean())
        se_of_var = float(np.sqrt(max(mu4 - sig2**2, 0.0) / REPS))
        se_of_se = float(100 / (2 * np.sqrt(REPS * sig2)) * se_of_var) if sig2 > 0 else float("nan")
        mc_z = diff_pp / paired_se if paired_se > 0 else float("nan")
        ci_lo, ci_hi = diff_pp - 1.96 * paired_se, diff_pp + 1.96 * paired_se
        # B needed (same p/cov structure extrapolated, NOT rerun) for the
        # 95% MC interval to just exclude 0, and for paired_se=0.50pp
        b_req_excl0 = float(REPS * (1.96 * paired_se / diff_pp)**2) if diff_pp != 0 else float("inf")
        b_req_se050 = float(REPS * (paired_se / 0.50)**2)
        mc5144[dy] = dict(diff_pp=float(diff_pp), paired_se=paired_se,
                          se_hi=se_hi, se_ot=se_ot, se_ind=se_ind,
                          both1=both1, hi_only=hi_only, ot_only=ot_only, both0=both0,
                          corr_ind=corr_ind, ind_hi=ind_hi, ind_ot=ind_ot, d=d)
        print(f"table_5144 pool={label} hi_drop{hi_y}_vs_drop{dy}: pct {hi['pct']:.2f} vs {v['pct']:.2f} "
              f"diff_pp={diff_pp:+.2f} paired_mc_se={paired_se:.4f}pp (5139 rounded {paired_se:.2f}pp) "
              f"mc_z_diff/se={mc_z:+.3f} mc95ci=[{ci_lo:+.2f},{ci_hi:+.2f}]pp ci_includes_0={ci_lo <= 0 <= ci_hi} "
              f"B={REPS} granularity_pp_per_rep={100/REPS:.2f} net_discordant_reps={hi_only-ot_only:+d}")
        print(f"counts_5144 pool={label} hi_drop{hi_y}_vs_drop{dy}: both_below={both1} hi_only={hi_only} "
              f"other_only={ot_only} both_ge={both0} discordant={hi_only+ot_only} ({(hi_only+ot_only)/REPS*100:.1f}% of reps) "
              f"concordant={both1+both0} check_diff_pp={(hi_only-ot_only)/REPS*100:+.2f}")
        print(f"se_decomp_5144 pool={label} hi_drop{hi_y}_vs_drop{dy}: paired_var_pp2={paired_se**2:.4f} = "
              f"var_hi {comp_hi:.4f} ({comp_hi/paired_se**2*100:.1f}%) + var_other {comp_ot:.4f} ({comp_ot/paired_se**2*100:.1f}%) "
              f"+ (-2cov) {comp_cov:+.4f} ({comp_cov/paired_se**2*100:+.1f}%) check={comp_hi+comp_ot+comp_cov:.4f}; "
              f"se_hi={se_hi:.4f}pp se_other={se_ot:.4f}pp independent_benchmark_se={se_ind:.4f}pp "
              f"paired/independent={paired_se/se_ind:.4f} pairing_var_reduction={(1-paired_se**2/se_ind**2)*100:+.1f}% "
              f"corr_indicators={corr_ind:+.4f} cov_indicators={cov_ind:+.6f} var_d={var_d:.6f}")
        print(f"shared_year_5144 pool={label} hi_drop{hi_y}_vs_drop{dy}: common_year={cy} "
              f"w_hi={w_hi*100:.1f}% w_other={w_ot*100:.1f}% corr_random_means={corr_dist:+.4f} "
              f"cov_random_means={cov_dist:+.8f} shared_year_pred_cov={cov_shared_pred:+.8f} "
              f"ratio_cov/pred={cov_dist/cov_shared_pred if cov_shared_pred != 0 else float('nan'):.4f}")
        print(f"se_uncertainty_5144 pool={label} hi_drop{hi_y}_vs_drop{dy}: approx_se_of_paired_se={se_of_se:.4f}pp "
              f"(delta-method approx) paired_se_rel_unc={se_of_se/paired_se*100:.1f}% "
              f"B_req_95ci_excl0_extrapolated={b_req_excl0:.0f} B_req_se0.50pp_extrapolated={b_req_se050:.0f} "
              f"(same p/cov structure assumed, not rerun)")
    # the two comparisons share the hi indicator: correlation of their d
    d22, d24 = mc5144[2022]["d"], mc5144[2024]["d"]
    print(f"joint_5144 pool={label}: corr_d_vs_drop2022_d_vs_drop2024={np.corrcoef(d22, d24)[0,1]:+.4f} "
          f"diffs_pp={mc5144[2022]['diff_pp']:+.2f}/{mc5144[2024]['diff_pp']:+.2f} "
          f"paired_ses_pp={mc5144[2022]['paired_se']:.4f}/{mc5144[2024]['paired_se']:.4f}")
    for c in (0.0025, 0.005, 0.01):
        print(f"cost_5144 {c:.4f} pool={label}: diffs_pp vs_drop2022={mc5144[2022]['diff_pp']:+.2f} "
              f"vs_drop2024={mc5144[2024]['diff_pp']:+.2f} paired_ses_pp={mc5144[2022]['paired_se']:.2f}/{mc5144[2024]['paired_se']:.2f} "
              f"(actual and random shift together, pct/diff/SE unchanged)")

    for c in (0.0025, 0.005, 0.01):
        print(f"cost {c:.4f}: seg1/seg2/seg2ex2025 actual "
              f"{s1['actual']+(COST-c):+.6f}/{f['actual']+(COST-c):+.6f}/{ex['actual']+(COST-c):+.6f} "
              f"rand_mean {s1['rand_mean']+(COST-c):+.6f}/{f['rand_mean']+(COST-c):+.6f}/{ex['rand_mean']+(COST-c):+.6f} "
              f"pct_same {s1['pct']:.2f}/{f['pct']:.2f}/{ex['pct']:.2f}")
    return dict(label=label, subsets=st, yearly=yr_out, mc5144=mc5144,
                excess_sum=dict(seg2=float(tot), y2025=float(c25), ex2025=float(cex),
                                y2025_share=float(c25/tot)))

res = [run_pool("A_main_nonST"),
       run_pool("B_A+price>=3", price_min=3.0),
       run_pool("C_B+excl_entry_ret>=9.8%", price_min=3.0, excl_limitup=True)]
exp = [(95.60, 99.40), (95.00, 99.50), (96.10, 99.40)]
for r, (e0, e1) in zip(res, exp):
    assert abs(r["subsets"]["seg1_2021-23"]["pct"] - e0) < 1e-9, (r["label"], r["subsets"]["seg1_2021-23"])
    assert abs(r["subsets"]["seg2_2024-26"]["pct"] - e1) < 1e-9, (r["label"], r["subsets"]["seg2_2024-26"])
print("\nreproduce_5089_segment_percentiles OK (A 95.60/99.40 B 95.00/99.50 C 96.10/99.40)")
# 5099 reconcile assertions vs 5094 pool A
a=res[0]["subsets"]
for lab, exp_pct in [("seg2_2024-26",99.40),("seg2_ex2025_2024+2026",75.20),("y2024_only",73.40),("y2026_only",67.90),("y2025_only",99.90)]:
    assert abs(a[lab]["pct"]-exp_pct)<1e-9, (lab,a[lab]["pct"])
print("reconcile_5094_poolA OK seg2=99.40 ex2025=75.20 y2024=73.40 y2026=67.90 y2025=99.90")
# 5104 reconcile vs 5099 yearly percentiles, all pools
exp_yr = [(83.50, 70.20, 92.90), (85.70, 70.20, 92.90), (87.80, 71.10, 93.90)]
for r, e in zip(res, exp_yr):
    for lab, ev in zip(("y2021_only", "y2022_only", "y2023_only"), e):
        assert abs(r["subsets"][lab]["pct"] - ev) < 1e-9, (r["label"], lab, r["subsets"][lab]["pct"])
print("reconcile_5099_yearly OK A 83.50/70.20/92.90 B 85.70/70.20/92.90 C 87.80/71.10/93.90")
# 5109 reconcile vs 5104/5099 six-year percentiles, all pools (2021..2026)
exp_six = [(83.50, 70.20, 92.90, 73.40, 99.90, 67.90),
           (85.70, 70.20, 92.90, 76.00, 99.90, 63.90),
           (87.80, 71.10, 93.90, 79.10, 99.70, 65.20)]
for r, e in zip(res, exp_six):
    for lab, ev in zip(("y2021_only", "y2022_only", "y2023_only",
                        "y2024_only", "y2025_only", "y2026_only"), e):
        assert abs(r["subsets"][lab]["pct"] - ev) < 1e-9, (r["label"], lab, r["subsets"][lab]["pct"])
print("reconcile_5104_5099_sixyear OK A 83.50/70.20/92.90/73.40/99.90/67.90 "
      "B 85.70/70.20/92.90/76.00/99.90/63.90 C 87.80/71.10/93.90/79.10/99.70/65.20")
for r in res:
    assert r["subsets"]["five_ex2025_2021-24+2026"]["n"] == 729, r["label"]
    assert r["subsets"]["six_2021-26"]["n"] == 913, r["label"]
print("reconcile_5109_yearly_and_counts OK five_n=729 six_n=913 (yearly pct asserted above)")
# 5119 reconcile vs 5114 five/six percentiles, all pools
exp_five_six = [(94.40, 99.60), (95.50, 99.90), (96.80, 99.70)]
for r, (e5, e6) in zip(res, exp_five_six):
    assert abs(r["subsets"]["five_ex2025_2021-24+2026"]["pct"] - e5) < 1e-9, (r["label"], r["subsets"]["five_ex2025_2021-24+2026"])
    assert abs(r["subsets"]["six_2021-26"]["pct"] - e6) < 1e-9, (r["label"], r["subsets"]["six_2021-26"])
    for lab, exp_n in [("loo_drop2021_2022-24+2026",601),("loo_drop2022_2021+2023-24+2026",562),
                       ("loo_drop2023_2021-22+2024+2026",567),("loo_drop2024_2021-23+2026",583),
                       ("loo_drop2026_2021-24",603)]:
        assert r["subsets"][lab]["n"] == exp_n, (r["label"], lab, r["subsets"][lab]["n"])
print("reconcile_5114_five_six_and_loo_counts OK A five/six=94.40/99.60 B 95.50/99.90 C 96.80/99.70 loo_n=601/562/567/583/603")
# 5124 reconcile vs 5119 loo percentiles, all pools (drop2021/22/23/24/26)
exp_loo = [(91.70, 95.10, 88.90, 93.70, 95.70),
           (92.40, 94.90, 89.10, 94.10, 96.40),
           (93.50, 96.60, 90.60, 94.70, 97.00)]
loo_labs = ["loo_drop2021_2022-24+2026", "loo_drop2022_2021+2023-24+2026",
            "loo_drop2023_2021-22+2024+2026", "loo_drop2024_2021-23+2026",
            "loo_drop2026_2021-24"]
for r, e in zip(res, exp_loo):
    for lab, ev in zip(loo_labs, e):
        assert abs(r["subsets"][lab]["pct"] - ev) < 1e-9, (r["label"], lab, r["subsets"][lab]["pct"])
assert res[0]["subsets"]["loo_drop2023_2021-22+2024+2026"]["n"] == 567
assert abs(res[0]["subsets"]["loo_drop2023_2021-22+2024+2026"]["excess"] * 100 - 0.4662) < 0.0001
print("reconcile_5119_loo OK A 91.70/95.10/88.90/93.70/95.70 B 92.40/94.90/89.10/94.10/96.40 "
      "C 93.50/96.60/90.60/94.70/97.00 drop2023_A n=567 excess_pp=+0.4662")
# 5129 reconcile vs 5124: four-year merged pct and three-year (ex2021) pct, all pools
exp_three = [82.00, 81.10, 81.80]
for r, e3 in zip(res, exp_three):
    assert abs(r["subsets"]["three_2022+2024+2026"]["pct"] - e3) < 1e-9, (r["label"], r["subsets"]["three_2022+2024+2026"])
    assert r["subsets"]["three_2022+2024+2026"]["n"] == 439, r["label"]
assert abs(res[0]["subsets"]["loo_drop2023_2021-22+2024+2026"]["pct"] - 88.90) < 1e-9
assert abs(res[0]["subsets"]["three_2022+2024+2026"]["excess"] * 100 - 0.3571) < 0.0001
print("reconcile_5124_four_three OK four_A pct=88.90 three pct A/B/C=82.00/81.10/81.80 three_A n=439 excess_pp=+0.3571")

# 5134 reconcile vs 5129: three-year and three two-year (leave-one-out) pct, all pools
exp_two = [(75.20, 75.00, 77.80), (76.90, 73.90, 81.10), (77.80, 73.30, 80.60)]
for r, e in zip(res, exp_two):
    for dy, ev in zip((2022, 2024, 2026), e):
        assert abs(r["subsets"][f"two_drop{dy}"]["pct"] - ev) < 1e-9, (r["label"], dy, r["subsets"][f"two_drop{dy}"]["pct"])
        assert abs(r["subsets"][f"three_then_drop{dy}"]["pct"] - ev) < 1e-9, (r["label"], dy)
for dy, en in ((2022, 272), (2024, 293), (2026, 313)):
    assert res[0]["subsets"][f"two_drop{dy}"]["n"] == en, dy
for dy, ee in ((2022, 0.3597), (2024, 0.3429), (2026, 0.3680)):
    assert abs(res[0]["subsets"][f"two_drop{dy}"]["excess"] * 100 - ee) < 0.0001, dy
print("reconcile_5129_three_two OK three pct A/B/C=82.00/81.10/81.80 two_A pct drop2022/24/26=75.20/75.00/77.80 "
      "two_B=76.90/73.90/81.10 two_C=77.80/73.30/80.60 two_A n=272/293/313 excess_pp=+0.3597/+0.3429/+0.3680")
# 5139 reconcile: highest two-year group is drop2026 in every pool, anchors as 5134
for r in res:
    pcts = {dy: r["subsets"][f"two_drop{dy}"]["pct"] for dy in (2022, 2024, 2026)}
    assert max(pcts, key=pcts.get) == 2026, (r["label"], pcts)
assert abs(res[0]["subsets"]["two_drop2026"]["pct"] - 77.80) < 1e-9
assert res[0]["subsets"]["two_drop2026"]["n"] == 313
assert abs(res[0]["subsets"]["two_drop2026"]["excess"] * 100 - 0.3680) < 0.0001
print("reconcile_5134_highest OK highest=two_drop2026 all pools A pct=77.80 n=313 excess_pp=+0.3680 "
      "vs drop2022 75.20/+0.3597 drop2024 75.00/+0.3429")
# 5144 reconcile vs 5139: percentile diffs and paired MC SEs (rounded 2dp
# as printed in 5139 decomp_5139 lines), all pools, both comparisons
exp_5144 = [((2.60, 1.58), (2.80, 1.54)),
            ((4.20, 1.52), (7.20, 1.56)),
            ((2.80, 1.56), (7.30, 1.54))]
for r, e in zip(res, exp_5144):
    for dy, (ed, es) in zip((2022, 2024), e):
        m = r["mc5144"][dy]
        assert abs(m["diff_pp"] - ed) < 1e-9, (r["label"], dy, m["diff_pp"])
        assert abs(round(m["paired_se"], 2) - es) < 1e-9, (r["label"], dy, m["paired_se"])
print("reconcile_5139_mc_se OK A diff/se vs2022=+2.60/1.58 vs2024=+2.80/1.54 "
      "B +4.20/1.52 +7.20/1.56 C +2.80/1.56 +7.30/1.54 (pp)")
# 5144 cross-pool side-by-side: B/C pools reuse the same seed and ledger and
# overlap pool A, so they are NOT independent replicates; quantify how
# correlated the hi indicators and the diff indicators are across pools.
for i, j in ((0, 1), (0, 2), (1, 2)):
    ri, rj = res[i], res[j]
    for dy in (2022, 2024):
        mi, mj = ri["mc5144"][dy], rj["mc5144"][dy]
        print(f"cross_pool_5144 {ri['label']} vs {rj['label']} vs_drop{dy}: "
              f"corr_ind_hi={np.corrcoef(mi['ind_hi'], mj['ind_hi'])[0,1]:+.4f} "
              f"corr_ind_other={np.corrcoef(mi['ind_ot'], mj['ind_ot'])[0,1]:+.4f} "
              f"corr_d={np.corrcoef(mi['d'], mj['d'])[0,1]:+.4f} "
              f"diffs_pp={mi['diff_pp']:+.2f}/{mj['diff_pp']:+.2f} "
              f"paired_ses_pp={mi['paired_se']:.4f}/{mj['paired_se']:.4f}")
print("side_by_side_5144 (pool: vs_drop2022 diff/se/mc_z/ci95 | vs_drop2024 diff/se/mc_z/ci95):")
for r in res:
    parts = []
    for dy in (2022, 2024):
        m = r["mc5144"][dy]
        parts.append(f"vs{dy} {m['diff_pp']:+.2f}pp/{m['paired_se']:.2f}pp/z={m['diff_pp']/m['paired_se']:+.2f}/"
                     f"[{m['diff_pp']-1.96*m['paired_se']:+.2f},{m['diff_pp']+1.96*m['paired_se']:+.2f}]")
    print(f"side_by_side_5144 pool={r['label']}: " + " | ".join(parts))
print("formal_pass=0 DONE")

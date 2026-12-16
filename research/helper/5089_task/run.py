#!/usr/bin/env python3
"""5089 随机分位两段差审计(续5079):2021-23段95.60分位 vs 2024-26段99.40分位构成,只审计。

5079未存随机样本(results.json仅汇总),故同种子20261216、同口径重跑1000次:
池A主板+入场日点时非ST+入出场收盘有限>0+|毛|<=2;B=A+价>=3;C=B+剔入场涨>=9.8%。
按(入场日,出场日)617组同笔数无放回抽股、同出场日、同成本0.5%;rng调用顺序与5079一致
(每池新rng同种子,组按sorted),先断言复现5079两段分位再分解。
分解:段实际净均/随机分布均值中位p95p99sd/超额/z/分位;Δ超额=Δ实际-Δ随机均值;
反事实分位(换实际/换基准/仅位置平移/标准化形状);逐年实际vs随机。formal_pass=0。
数据源同5079:18w-work 9y缓存+5079台账副本。未校正多重检验。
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
didx = {x: i for i, x in enumerate(days)}; sidx = {s: i for i, s in enumerate(syms)}
main = np.array([x[-6:][:3] in ("600","601","603","605","000","001","002","003") for x in syms])
print(f"cache shape={C.shape} days {days[0]}..{days[-1]}")

rows = list(csv.DictReader(open(LEDGER)))
closed = [r for r in rows if r["status"] == "closed" and r["net_r_05"] not in ("", None)]
net = np.array([float(r["net_r_05"]) for r in closed])
years = np.array([int(r["entry_date"][:4]) for r in closed])
seg = np.array([0 if y <= 2023 else 1 for y in years])
print(f"ledger rows={len(rows)} closed={len(closed)} actual net_mean={net.mean():+.6f}")
for s, lab in ((0, "2021-23"), (1, "2024-26")):
    m = seg == s; a = net[m]
    print(f"actual seg {lab}: n={int(m.sum())} entry_days={len({closed[i]['entry_date'] for i in np.where(m)[0]})} "
          f"uniq_codes={len({closed[i]['code'] for i in np.where(m)[0]})} net_mean={a.mean():+.6f} "
          f"net_med={np.median(a):+.6f} win={(a>0).mean():.4f} sd={a.std(ddof=1):.6f} "
          f"p10={np.percentile(a,10):+.6f} p90={np.percentile(a,90):+.6f} "
          f"ge10%={(a>=0.10).mean():.4f}({int((a>=0.10).sum())}) le-10%={(a<=-0.10).mean():.4f}({int((a<=-0.10).sum())}) "
          f"PF={a[a>0].sum()/abs(a[a<0].sum()):.4f} sum={a.sum():+.6f}")

groups = defaultdict(list)
for i, r in enumerate(closed):
    groups[(r["entry_date"], r["exit_date"])].append(i)
print(f"groups={len(groups)} entry_days={len({r['entry_date'] for r in closed})}")

Cf = C.copy()
for t in range(1, len(days)):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]

YRS = sorted(set(years.tolist()))
def run_pool(label, price_min=None, excl_limitup=False):
    rng = np.random.default_rng(SEED)  # 与5079一致:每池同种子新rng
    seg_sums = np.zeros((REPS, 2)); seg_n = np.zeros(2)
    yr_sums = {y: np.zeros(REPS) for y in YRS}; yr_n = {y: 0 for y in YRS}
    pool_sizes_seg = [[], []]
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
        s = seg[idxs[0]]; assert (seg[idxs] == s).all()
        seg_sums[:, s] += drawn_sum; seg_n[s] += k
        pool_sizes_seg[s].append(len(g))
        y = years[idxs[0]]; yr_sums[y] += drawn_sum; yr_n[y] += k
    dist = [seg_sums[:, s] / seg_n[s] for s in (0, 1)]
    act = [float(net[seg == s].mean()) for s in (0, 1)]
    print(f"\n== pool {label} reps={REPS} seed={SEED}")
    st = []
    for s, lab in ((0, "2021-23"), (1, "2024-26")):
        dd = dist[s]; pct = float((dd < act[s]).mean() * 100)
        z = (act[s] - dd.mean()) / dd.std(ddof=1)
        st.append(dict(n=int(seg_n[s]), actual=act[s], rand_mean=float(dd.mean()),
                       rand_med=float(np.median(dd)), rand_sd=float(dd.std(ddof=1)),
                       p95=float(np.percentile(dd, 95)), p99=float(np.percentile(dd, 99)),
                       excess=float(act[s] - dd.mean()), z=float(z), pct=pct,
                       share_ge=float((dd >= act[s]).mean()),
                       mc_se_pp=float(np.sqrt(pct/100*(1-pct/100)/REPS)*100),
                       pool_med=int(np.median(pool_sizes_seg[s]))))
        print(f"seg {lab}: n={int(seg_n[s])} pool_med={int(np.median(pool_sizes_seg[s]))} "
              f"actual={act[s]:+.6f} rand_mean={dd.mean():+.6f} rand_med={np.median(dd):+.6f} "
              f"rand_sd={dd.std(ddof=1):.6f} rand_p10={np.percentile(dd,10):+.6f} rand_p90={np.percentile(dd,90):+.6f} "
              f"rand_p95={np.percentile(dd,95):+.6f} rand_p99={np.percentile(dd,99):+.6f} "
              f"rand_min={dd.min():+.6f} rand_max={dd.max():+.6f} excess={act[s]-dd.mean():+.6f} "
              f"z={z:+.3f} percentile={pct:.2f} share_ge={ (dd>=act[s]).mean():.4f} mc_se={st[-1]['mc_se_pp']:.2f}pp")
    # 分解
    d_act = act[1] - act[0]; d_rand = dist[1].mean() - dist[0].mean()
    d_exc = (act[1] - dist[1].mean()) - (act[0] - dist[0].mean())
    print(f"decomp: d_actual={d_act:+.6f} d_rand_mean={d_rand:+.6f} d_excess={d_exc:+.6f} "
          f"(check d_act-d_rand={d_act-d_rand:+.6f}) d_pct={st[1]['pct']-st[0]['pct']:+.2f}pp "
          f"d_sd={st[1]['rand_sd']-st[0]['rand_sd']:+.6f} sd_ratio={st[1]['rand_sd']/st[0]['rand_sd']:.4f} "
          f"d_z={st[1]['z']-st[0]['z']:+.3f}")
    print(f"decomp shares of d_excess: actual {d_act/d_exc*100:.1f}% / rand_mean {-d_rand/d_exc*100:.1f}% "
          f"(负=基准变强抵消)")
    # 反事实分位
    cf = {}
    cf["act2_vs_dist1"] = float((dist[0] < act[1]).mean() * 100)
    cf["act1_vs_dist2"] = float((dist[1] < act[0]).mean() * 100)
    # 仅位置:把段2实际按基准均值差平移回段1位置,再对段1分布
    cf["act2_locadj_vs_dist1"] = float((dist[0] < act[1] - d_rand).mean() * 100)
    cf["act1_locadj_vs_dist2"] = float((dist[1] < act[0] + d_rand).mean() * 100)
    # 标准化形状:z2放入段1标准化分布 / z1放入段2
    zstd = [(dist[s] - dist[s].mean()) / dist[s].std(ddof=1) for s in (0, 1)]
    cf["z2_in_shape1"] = float((zstd[0] < st[1]['z']).mean() * 100)
    cf["z1_in_shape2"] = float((zstd[1] < st[0]['z']).mean() * 100)
    # 超额不变反事实:段2实际=段2基准均值+段1超额
    cf["act2_excess1_vs_dist2"] = float((dist[1] < dist[1].mean() + st[0]['excess']).mean() * 100)
    cf["act1_excess2_vs_dist1"] = float((dist[0] < dist[0].mean() + st[1]['excess']).mean() * 100)
    for kk, vv in cf.items():
        print(f"counterfactual {kk} percentile={vv:.2f}")
    # 分位差蒙特卡洛SE(同rep配对指示差)
    ind = (dist[1] < act[1]).astype(float) - (dist[0] < act[0]).astype(float)
    print(f"pct_diff_mc_se_paired={ind.std(ddof=1)/np.sqrt(REPS)*100:.2f}pp")
    print("yearly (actual vs rand, same draws):")
    yr_out = {}
    for y in YRS:
        dd = yr_sums[y] / yr_n[y]; a = float(net[years == y].mean())
        yr_out[str(y)] = dict(n=int(yr_n[y]), actual=a, rand_mean=float(dd.mean()),
                              rand_med=float(np.median(dd)), pct=float((dd < a).mean()*100))
        print(f"year {y}: n={yr_n[y]} actual={a:+.6f} rand_mean={dd.mean():+.6f} rand_med={np.median(dd):+.6f} "
              f"rand_sd={dd.std(ddof=1):.6f} excess={a-dd.mean():+.6f} percentile={(dd<a).mean()*100:.2f}")
    # 成本三列:常数平移,分位不变
    for c in (0.0025, 0.005, 0.01):
        print(f"cost {c:.4f}: seg actual {act[0]+(COST-c):+.6f}/{act[1]+(COST-c):+.6f} "
              f"rand_mean {dist[0].mean()+(COST-c):+.6f}/{dist[1].mean()+(COST-c):+.6f} pct_same {st[0]['pct']:.2f}/{st[1]['pct']:.2f}")
    return dict(label=label, segs=st, d_actual=float(d_act), d_rand_mean=float(d_rand),
                d_excess=float(d_exc), counterfactual=cf, yearly=yr_out)

res = [run_pool("A_main_nonST"),
       run_pool("B_A+price>=3", price_min=3.0),
       run_pool("C_B+excl_entry_ret>=9.8%", price_min=3.0, excl_limitup=True)]
# 复现5079断言(池A 95.60/99.40,B 95.00/99.50,C 96.10/99.40)
exp = [(95.60, 99.40), (95.00, 99.50), (96.10, 99.40)]
for r, (e0, e1) in zip(res, exp):
    assert abs(r["segs"][0]["pct"] - e0) < 1e-9 and abs(r["segs"][1]["pct"] - e1) < 1e-9, (r["label"], r["segs"])
print("\nreproduce_5079_segment_percentiles OK (A 95.60/99.40 B 95.00/99.50 C 96.10/99.40)")
with open(os.path.join(HERE, "results.json"), "w") as f:
    json.dump(dict(formal_pass=0, reps=REPS, seed=SEED, cost=COST,
                   note="5079未存随机样本,同种子重跑;未校正多重检验", pools=res), f, ensure_ascii=False, indent=1)
print("formal_pass=0 DONE")

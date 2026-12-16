#!/usr/bin/env python3
"""5079 随机选股1000次对照组分布与62池分位。

62实际: seed0台账已平仓913笔(5017导出,5062对账),T信号/T+1收盘买/持10日收盘卖,
净收益=毛收益-0.5%(台账net_r_05逐笔核对)。
随机对照: 按(入场日,出场日)分组,每组同笔数无放回抽股,同持有期(同出场日,含台账defer),
同成本0.5%;1000次重复,种子固定20261216。统计每次913笔净均分布与62实际净均分位。
池口径(主口径A,任务字面): 主板前缀 + 入场日非ST(点时isST[入场日]) + 入/出场日收盘有限且>0
  + |毛收益|<=2(坏值剔除并计数)。含退市(不按现名删史)。
敏感性B: A + 入场价>=3(贴近62宇宙价门槛;62另有上市>=120日,本项未复刻,未核实)。
敏感性C: B + 剔入场日涨幅>=9.8%(封板买不进代理;真实封板状态未核实)。
收益: cache粗调收盘 C[出场]/C[入场]-1。先用台账实际代码复刻毛收益核对缓存对齐。
数据源: ~/workspace/18w-work/data/cache_full5_9y.npz + ~/workspace/18w-work/bs_aligned_9y.npz
  (5066同源,2018-01-02..2026-12-08)。formal_pass=0(对照测算,非过线判定)。
向量化: 每组以随机键argsort一次生成1000次无放回抽样,无近似抽样,全1000次实算。
"""
import csv, hashlib, json, os
from collections import defaultdict
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
P1 = os.path.expanduser("~/workspace/18w-work/data/cache_full5_9y.npz")
P2 = os.path.expanduser("~/workspace/18w-work/bs_aligned_9y.npz")
LEDGER = os.path.join(HERE, "ledger_62_seed0.csv")
REPS, SEED, COST = 1000, 20261216, 0.005

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()

print("SHA cache_full5_9y", sha(P1)); print("SHA bs_aligned_9y ", sha(P2))
d = np.load(P1); b = np.load(P2)
C = d["C"].astype(float); days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
ISST = b["isST"].astype(bool)
assert b["days"].tolist() == days and b["syms"].tolist() == syms
didx = {x: i for i, x in enumerate(days)}; sidx = {s: i for i, s in enumerate(syms)}
main = np.array([x[-6:][:3] in ("600","601","603","605","000","001","002","003") for x in syms])
print(f"cache shape={C.shape} days {days[0]}..{days[-1]} mainboard={int(main.sum())}/{len(syms)}")

rows = list(csv.DictReader(open(LEDGER)))
closed = [r for r in rows if r["status"] == "closed" and r["net_r_05"] not in ("", None)]
net = np.array([float(r["net_r_05"]) for r in closed])
gross_led = np.array([float(r["gross_r"]) for r in closed])
print(f"ledger rows={len(rows)} closed={len(closed)} open_excluded={len(rows)-len(closed)}")
print(f"cost check max|net-(gross-0.005)|={np.abs(net-(gross_led-COST)).max():.2e}")
print(f"actual net_mean={net.mean():+.6f} net_med={np.median(net):+.6f} win={(net>0).mean():.4f}")
print(f"entry {min(r['entry_date'] for r in closed)}..{max(r['entry_date'] for r in closed)} "
      f"exit_max={max(r['exit_date'] for r in closed)} uniq_codes={len({r['code'] for r in closed})}")
print("hold_days", {k: sum(1 for r in closed if int(r['hold_days'])==k) for k in sorted({int(r['hold_days']) for r in closed})},
      "defer>0", sum(1 for r in closed if int(r['defer_days'])>0))

# cache replication of actual gross
rep = np.array([C[didx[r["exit_date"]], sidx[r["code"]]] / C[didx[r["entry_date"]], sidx[r["code"]]] - 1
                if r["code"] in sidx else np.nan for r in closed])
ok = np.isfinite(rep)
print(f"replication: finite={int(ok.sum())}/{len(closed)} max|rep-gross|={np.abs(rep[ok]-gross_led[ok]).max():.2e} "
      f"mean|diff|={np.abs(rep[ok]-gross_led[ok]).mean():.2e} rep_net_mean={rep[ok].mean()-COST:+.6f}")

groups = defaultdict(list)
for i, r in enumerate(closed):
    groups[(r["entry_date"], r["exit_date"])].append(i)
print(f"groups(entry,exit)={len(groups)} group_size max={max(len(v) for v in groups.values())} "
      f"entry_days={len({r['entry_date'] for r in closed})}")
seg = np.array([0 if int(r["entry_date"][:4]) <= 2023 else 1 for r in closed])
print(f"seg counts 2021-23={int((seg==0).sum())} 2024-26={int((seg==1).sum())} "
      f"actual seg net_mean {net[seg==0].mean():+.6f} / {net[seg==1].mean():+.6f}")

Cf = C.copy()
for t in range(1, len(days)):
    m = ~np.isfinite(Cf[t]); Cf[t, m] = Cf[t-1, m]

def run_pool(label, price_min=None, excl_limitup=False, seed=SEED):
    rng = np.random.default_rng(seed)
    sums = np.zeros(REPS); seg_sums = np.zeros((REPS, 2)); seg_n = np.zeros(2)
    pool_sizes, bad_excl, st_excl = [], 0, 0
    for (ed, xd), idxs in sorted(groups.items()):
        e, x, k = didx[ed], didx[xd], len(idxs)
        elig = main & np.isfinite(C[e]) & np.isfinite(C[x]) & (C[e] > 0) & (C[x] > 0)
        st_excl += int((elig & ISST[e]).sum()); elig &= ~ISST[e]
        if price_min is not None: elig &= C[e] >= price_min
        if excl_limitup:
            day_ret = np.where(np.isfinite(Cf[e-1]) & (Cf[e-1] > 0), C[e]/np.where(Cf[e-1]>0, Cf[e-1], 1) - 1, 0)
            elig &= ~(day_ret >= 0.098)
        pool = np.where(elig)[0]
        g = C[x, pool] / C[e, pool] - 1
        bad = np.abs(g) > 2; bad_excl += int(bad.sum())
        g = g[~bad]; pool_sizes.append(len(g))
        assert len(g) >= k, (ed, len(g), k)
        keys = rng.random((REPS, len(g)))
        pick = np.argpartition(keys, k, axis=1)[:, :k]  # 无放回:每行k个最小随机键
        drawn = g[pick] - COST
        sums += drawn.sum(axis=1)
        s = seg[idxs[0]]  # 同组同入场日同段
        assert (seg[idxs] == s).all()
        seg_sums[:, s] += drawn.sum(axis=1); seg_n[s] += k
    dist = sums / len(closed)
    actual = float(net.mean())
    pct = float((dist < actual).mean() * 100)
    print(f"\n== pool {label} reps={REPS} seed={seed} pool_size min/med/max="
          f"{min(pool_sizes)}/{int(np.median(pool_sizes))}/{max(pool_sizes)} bad_excluded={bad_excl} st_excluded_slots={st_excl}")
    qs = [1,5,10,25,50,75,90,95,99]
    print("dist net_mean: mean=%+.6f sd=%.6f min=%+.6f max=%+.6f" % (dist.mean(), dist.std(ddof=1), dist.min(), dist.max()))
    print("quantiles " + " ".join(f"p{q}={np.percentile(dist,q):+.6f}" for q in qs))
    print(f"actual={actual:+.6f} percentile={pct:.2f} share_ge_actual={(dist>=actual).mean():.4f} "
          f"z={(actual-dist.mean())/dist.std(ddof=1):+.3f} mc_se_pct={np.sqrt(pct/100*(1-pct/100)/REPS)*100:.2f}pp")
    for s, lab in ((0, "2021-23"), (1, "2024-26")):
        sd_dist = seg_sums[:, s] / seg_n[s]; act = float(net[seg==s].mean())
        print(f"seg {lab}: n={int(seg_n[s])} rand_mean={sd_dist.mean():+.6f} rand_p10={np.percentile(sd_dist,10):+.6f} "
              f"rand_p50={np.percentile(sd_dist,50):+.6f} rand_p90={np.percentile(sd_dist,90):+.6f} "
              f"actual={act:+.6f} percentile={(sd_dist<act).mean()*100:.2f}")
    # cost columns: net mean shifts by constant, percentile invariant
    for c in (0.0025, 0.005, 0.01):
        print(f"cost {c:.4f}: rand_mean_net={dist.mean()+(COST-c):+.6f} actual_net={actual+(COST-c):+.6f} percentile_same={pct:.2f}")
    return dict(label=label, pool_min=int(min(pool_sizes)), pool_med=int(np.median(pool_sizes)),
                pool_max=int(max(pool_sizes)), bad_excluded=int(bad_excl),
                dist_mean=float(dist.mean()), dist_sd=float(dist.std(ddof=1)),
                quantiles={f"p{q}": float(np.percentile(dist, q)) for q in qs},
                actual=actual, percentile=pct, share_ge=float((dist >= actual).mean()),
                z=float((actual-dist.mean())/dist.std(ddof=1)))

res = [run_pool("A_main_nonST"),
       run_pool("B_A+price>=3", price_min=3.0),
       run_pool("C_B+excl_entry_ret>=9.8%", price_min=3.0, excl_limitup=True)]
with open(os.path.join(HERE, "results.json"), "w") as f:
    json.dump(dict(formal_pass=0, reps=REPS, seed=SEED, cost=COST, n_closed=len(closed),
                   actual_net_mean=float(net.mean()), pools=res), f, ensure_ascii=False, indent=1)
print("\nformal_pass=0 DONE")

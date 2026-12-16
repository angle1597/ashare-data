#!/usr/bin/env python3
"""5338 K1随机命中率复跑: 10日+50%事件随机命中率重算(~0.22%), 解释0.221% vs 0.217%.
独立复跑(承5275口径): 周五收盘入场t, 事件=Cf[t+10]/Cf[t]-1>=+50%(收盘对收盘,毛收益,
Cf=前向填充粗复权收盘); 可买=入场/离场收盘有限 & 入场价>=3 & PIT非ST & 入场日未涨停(R<9.5%).
主面板 cache_full5_v2.npz(N=3446); 对照旧宇宙 cache_full5_stfiltered.npz(N=3223,现cache_full5已与v2同hash).
桥分解: A旧283周 -> B旧243周(只改区间) -> C v2 243周(再改宇宙); D v2 283周验顺序依赖.
只记录脚本输出事实, formal_pass=0(基准率审计,非策略).
"""
import hashlib
from datetime import datetime
import numpy as np

W = "/home/hatch/workspace/18w-work"


def load(cache, bs):
    d = np.load(f"{W}/data/{cache}", allow_pickle=False)
    C = d["C"].astype(float)
    days = [str(x)[:10] for x in d["days"]]
    syms = [str(s) for s in d["syms"]]
    b = np.load(f"{W}/{bs}", allow_pickle=False)
    isST = b["isST"]
    assert b["days"].tolist() == days and b["syms"].tolist() == syms
    Cf = C.copy()
    for t in range(1, len(days)):
        m = ~np.isfinite(Cf[t])
        Cf[t, m] = Cf[t - 1, m]
    R = np.zeros_like(Cf)
    R[1:] = Cf[1:] / Cf[:-1] - 1
    R[~np.isfinite(R)] = 0
    return C, Cf, R, isST, days, syms


def panel(C, Cf, R, isST, days, entries):
    """漏斗: 总股周->收盘有限->价>=3->非ST->未涨停可买->命中; 附每周(n,hit)与可买ret10."""
    Wk, N = len(entries), C.shape[1]
    s_fin = s_px = s_st = s_lu = hits = 0
    weekly, rets = [], []
    for f in entries:
        g = f + 10
        m = np.isfinite(C[f]) & np.isfinite(C[g]); s_fin += int(m.sum())
        m &= C[f] >= 3; s_px += int(m.sum())
        m &= ~isST[f]; s_st += int(m.sum())
        m &= R[f] < 0.095; s_lu += int(m.sum())
        r = Cf[g] / Cf[f] - 1
        h = int((m & (r >= 0.5)).sum()); hits += h
        weekly.append((days[f], int(m.sum()), h))
        rets.append(r[m])
    rets = np.concatenate(rets)
    return dict(weeks=Wk, first=days[entries[0]], last=days[entries[-1]],
                tot=Wk * N, fin=s_fin, px=s_px, st=s_st, buy=s_lu, hit=hits,
                rate=hits / s_lu * 100, weekly=weekly, rets=rets,
                wkmean=float(np.mean([h / n * 100 for _, n, h in weekly])))


def show(tag, p):
    print(f"{tag}: 周数={p['weeks']} 入场{p['first']}..{p['last']}")
    print(f"  漏斗 总股周={p['tot']} ->收盘有限={p['fin']} ->价>=3={p['px']} "
          f"->非ST={p['st']} ->未涨停可买={p['buy']} ->命中={p['hit']}")
    print(f"  pooled命中率={p['hit']}/{p['buy']}={p['rate']:.6f}%  "
          f"周均share={p['wkmean']:.6f}%  mean10d={p['rets'].mean()*100:.4f}% "
          f"med10d={np.median(p['rets'])*100:.4f}%")


def main():
    for f in ["data/cache_full5.npz", "data/cache_full5_v2.npz",
              "data/cache_full5_stfiltered.npz"]:
        print(f, hashlib.md5(open(f"{W}/{f}", "rb").read()).hexdigest())
    old = load("cache_full5_stfiltered.npz", "bs_aligned_stfiltered.npz")
    v2 = load("cache_full5_v2.npz", "bs_aligned_v2.npz")
    for nm, x in [("旧宇宙", old), ("v2宇宙", v2)]:
        print(f"{nm}: T={x[0].shape[0]} N={x[0].shape[1]} {x[4][0]}..{x[4][-1]}")
    days = old[4]
    assert days == v2[4]
    fri = [t for t, x in enumerate(days)
           if datetime.strptime(x, "%Y-%m-%d").weekday() == 4]
    e283 = [t for t in fri if t >= 60 and t + 10 < len(days)]
    e243 = [t for t in fri if t >= 250 and t + 20 < len(days)]
    A = panel(*old[:4], days, e283)
    B = panel(*old[:4], days, e243)
    C = panel(*v2[:4], days, e243)
    D = panel(*v2[:4], days, e283)
    show("A 旧宇宙283周(0.217%出处)", A)
    show("B 旧宇宙243周(只改区间)", B)
    show("C v2宇宙243周(0.221%出处,主面板cache_full5_v2)", C)
    show("D v2宇宙283周(只改宇宙,验顺序)", D)
    print(f"桥分解(pp): A={A['rate']:.6f} B-A(区间效应)={B['rate']-A['rate']:+.6f} "
          f"C-B(宇宙效应)={C['rate']-B['rate']:+.6f} C-A总差={C['rate']-A['rate']:+.6f}")
    print(f"反序(pp): D-A(宇宙效应@283)={D['rate']-A['rate']:+.6f} "
          f"C-D(区间效应@v2)={C['rate']-D['rate']:+.6f}")
    print(f"分子分母: A {A['hit']}/{A['buy']} -> C {C['hit']}/{C['buy']} "
          f"(分子{A['hit']}->{C['hit']}, 分母{A['buy']}->{C['buy']})")
    print(f"周均vs pooled(A): 周均{A['wkmean']:.6f}% pooled{A['rate']:.6f}% "
          f"差{A['wkmean']-A['rate']:+.6f}pp")
    drop = [w for w in A["weekly"] if w[0] not in {x[0] for x in B["weekly"]}]
    dn = sum(n for _, n, h in drop); dh = sum(h for _, n, h in drop)
    print(f"区间剔除{len(drop)}周({drop[0][0]}..{drop[-1][0]}含首尾两段): "
          f"n={dn} hit={dh} rate={dh/dn*100:.6f}%")
    oldset = set(old[5])
    newidx = [i for i, s in enumerate(v2[5]) if s not in oldset]
    common = [i for i, s in enumerate(v2[5]) if s in oldset]
    print(f"v2比旧多{len(newidx)}只, 旧不在v2 {len(oldset - set(v2[5]))}只")

    def panel_cols(x, entries, cols):
        return panel(x[0][:, cols], x[1][:, cols], x[2][:, cols],
                     x[3][:, cols], days, entries)

    show("C1 v2中与旧共同股243周", panel_cols(v2, e243, common))
    show("C2 v2新增股243周", panel_cols(v2, e243, newidx))
    for tag, p in [("A", A), ("C", C)]:
        for seg, cond in [("2021-23", lambda y: y <= 2023),
                          ("2024-26", lambda y: y >= 2024)]:
            n = sum(n for d, n, h in p["weekly"] if cond(int(d[:4])))
            h = sum(h for d, n, h in p["weekly"] if cond(int(d[:4])))
            print(f"{tag} {seg}: n={n} hit={h} rate={h/n*100:.6f}%")
        yrs = sorted({d[:4] for d, _, _ in p["weekly"]})
        print(tag, "逐年rate%:", {
            y: round(sum(h for d, n, h in p["weekly"] if d[:4] == y) /
                     sum(n for d, n, h in p["weekly"] if d[:4] == y) * 100, 4)
            for y in yrs})
        for cost in (0.0025, 0.005, 0.01):
            h = int((p["rets"] >= 0.5 + cost).sum())
            print(f"{tag} 扣成本{cost*100:.2f}%后仍>=50%: hit={h} "
                  f"rate={h/p['buy']*100:.6f}%")
        sh = np.array([h / n for _, n, h in p["weekly"]])
        print(f"{tag} 周share均值={sh.mean()*100:.6f}% "
              f"周t(均值/标准误,重叠未修正)={sh.mean()/(sh.std(ddof=1)/np.sqrt(len(sh))):.2f} "
              f"去重叠(隔周)rate={sum(h for _, n, h in p['weekly'][::2])/sum(n for _, n, h in p['weekly'][::2])*100:.6f}%")
    alld = [t for t in range(250, len(days) - 10)]
    show("E v2任意交易日版(敏感性,非两数口径)", panel(*v2[:4], days, alld))
    assert A["buy"] == 766751 and A["hit"] == 1661, (A["buy"], A["hit"])
    assert C["buy"] == 687993 and C["hit"] == 1519, (C["buy"], C["hit"])
    print("复现门PASS: A=1661/766751, C=1519/687993")
    print("formal_pass=0")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""408 退市股处理审计。

口径冻结:
- 数据 v2: cache_full5_v2.npz (O/C/H/L/V) + bs_aligned_v2.npz (isST/amt/close_bs)
  + data/meta.csv (code/name/outDate/status, 仅作对照, 非面板本身)。
- 退市总体: 面板内最后有效收盘日 last < T-20 (距数据末端>=20交易日消失)
  且有效日>=60。永无有效价/末端20日内消失单列漏斗, 不混入。
- 抽样: 按 last 年份分层比例分配 20 只, 层内 seed=408 无放回抽样 (可复跑)。
- 核对: 最后交易日收益/最后5/15/20有效日收益, 退市整理期代理=最后15个
  有效交易日 (真实整理期起止未核实, 面板无标记), 整理期内日收益分布与
  ±10%板触及, last 后 NaN/量, isST 与 amt 在 last-60..last 的可用性,
  meta outDate 与 last 的日历差, 持有穿越退市的三种记账 (末价退出/NaN记0/
  记-100%) 对 last-20 买入收益的影响。
"""
import csv, hashlib, os
import numpy as np

W = os.path.expanduser("~/workspace/18w-work")

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""):
            h.update(ch)
    return h.hexdigest()

def main():
    for f in [f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz", f"{W}/data/meta.csv"]:
        print(f"sha256 {f}={sha(f)}")
    z = np.load(f"{W}/data/cache_full5_v2.npz")
    C, V, days, syms = z["C"], z["V"], z["days"], z["syms"]
    b = np.load(f"{W}/bs_aligned_v2.npz"); isST, amt = b["isST"], b["amt"]
    T, N = C.shape
    print(f"面板 T={T} N={N} {days[0]}..{days[-1]}")
    meta = {}
    for r in csv.DictReader(open(f"{W}/data/meta.csv")):
        meta[r["code"].replace(".", "")] = r
    print(f"meta行={len(meta)} syms不在meta={sum(s not in meta for s in syms)} "
          f"meta outDate非空={sum(bool(r['outDate']) for r in meta.values())}")

    valid = np.isfinite(C) & (C > 0); nv = valid.sum(0)
    last = np.array([np.where(valid[:, j])[0][-1] if nv[j] else -1 for j in range(N)])
    pop = np.where((last >= 0) & (last < T - 20) & (nv >= 60))[0]
    print(f"漏斗: N={N} 永无有效价={(nv==0).sum()} 有效日<60={(nv<60).sum()} "
          f"末端仍交易={(last==T-1).sum()} 末20日内消失={((last>=T-20)&(last<T-1)).sum()} "
          f"退市总体(last<T-20且nv>=60)={len(pop)}")
    years = np.array([str(days[last[j]])[:4] for j in pop])
    for y in sorted(set(years)):
        print(f"  总体年份 {y}: {(years==y).sum()}")
    # 全总体诊断 (20只抽样之外, 防抽样偏差)
    def rets_back(j, k):
        idx = np.where(valid[:, j])[0]
        return C[idx[-1], j] / C[idx[-1 - k], j] - 1 if len(idx) > k else np.nan
    for k in [1, 5, 15, 20, 60]:
        r = np.array([rets_back(j, k) for j in pop])
        print(f"总体最后{k}有效日收益 mean={np.nanmean(r):.4f} med={np.nanmedian(r):.4f} "
              f"p10={np.nanpercentile(r,10):.4f} p90={np.nanpercentile(r,90):.4f} "
              f"frac<-50%={(r<-0.5).mean():.3f}")
    print(f"总体 last价 med={np.median(C[last[pop],pop]):.3f} frac价<1={(C[last[pop],pop]<1).mean():.3f} "
          f"frac价<3={(C[last[pop],pop]<3).mean():.3f}")
    for back in [0, 5, 15, 30, 60]:
        idx = last[pop] - back
        print(f"总体 last-{back}: isST率={isST[idx,pop].mean():.3f} amt缺失率={np.isnan(amt[idx,pop]).mean():.3f}")
    print(f"总体 last后有量(V>0)股票数={sum((np.nan_to_num(V[last[j]+1:,j])>0).any() for j in pop)} "
          f"last日V缺失/0={np.mean(~(np.nan_to_num(V[last[pop],pop])>0)):.3f}")
    # meta 对照
    diffs, nomatch = [], 0
    for j in pop:
        r = meta.get(syms[j])
        if not r or not r["outDate"]:
            nomatch += 1; continue
        diffs.append((np.datetime64(r["outDate"]) - np.datetime64(str(days[last[j]]))).astype(int))
    diffs = np.array(diffs)
    print(f"总体 meta outDate匹配={len(diffs)}/{len(pop)} 无匹配={nomatch} "
          f"outDate-last日历差 med={np.median(diffs):.0f} p10={np.percentile(diffs,10):.0f} p90={np.percentile(diffs,90):.0f} min={diffs.min()} max={diffs.max()}")
    print(f"总体 name以退市开头={sum(meta.get(syms[j],{}).get('name','').startswith('退市') for j in pop)}/{len(pop)}")

    # 分层抽样 20
    rng = np.random.default_rng(408)
    alloc = {}
    raw = {y: 20 * (years == y).mean() for y in sorted(set(years))}
    alloc = {y: int(np.floor(v)) for y, v in raw.items()}
    for y in sorted(raw, key=lambda y: raw[y] - alloc[y], reverse=True)[:20 - sum(alloc.values())]:
        alloc[y] += 1
    sample = []
    for y in sorted(alloc):
        pool = pop[years == y]
        sample += list(rng.choice(pool, size=min(alloc[y], len(pool)), replace=False))
    sample = sorted(sample, key=lambda j: last[j])
    print(f"\n抽样分配 {alloc} 实抽={len(sample)} seed=408")

    print("\n-- 20只明细: sym name last日 last价 last日收益 最后15日收益 最后20日收益 "
          "整理期代理15日中跌停日/涨停日 last后NaN天数 isST(last-15/last) amt缺失(last) meta_outDate 差天 --")
    rows = []
    for j in sample:
        idx = np.where(valid[:, j])[0]; li = idx[-1]
        r1 = C[li, j] / C[idx[-2], j] - 1
        r15 = C[li, j] / C[idx[-16], j] - 1
        r20 = C[li, j] / C[idx[-21], j] - 1
        tail = C[idx[-15:], j] / C[idx[-16:-1], j] - 1  # 最后15个日收益
        r = meta.get(syms[j], {})
        diff = (np.datetime64(r["outDate"]) - np.datetime64(str(days[li]))).astype(int) if r.get("outDate") else -999
        rows.append((j, r1, r15, r20, tail))
        print(f"{syms[j]} {r.get('name','未核实')} last={days[li]} C={C[li,j]:.3f} r1={r1:+.4f} "
              f"r15={r15:+.4f} r20={r20:+.4f} tail15跌<=-9%日={int((tail<=-0.09).sum())} "
              f"涨>=9%日={int((tail>=0.09).sum())} tail15日收益med={np.median(tail):+.4f} "
              f"last后NaN={int(np.isnan(C[li+1:,j]).sum())}/{T-1-li} "
              f"isST15={bool(isST[li-15,j])} isSTlast={bool(isST[li,j])} "
              f"amtNaNlast={bool(np.isnan(amt[li,j]))} out={r.get('outDate','未核实')} diff={diff} "
              f"gap_prev={li-idx[-2]}")
    r1 = np.array([x[1] for x in rows]); r15 = np.array([x[2] for x in rows]); r20 = np.array([x[3] for x in rows])
    print(f"\n样本20汇总 r1 mean={r1.mean():.4f} med={np.median(r1):.4f} min={r1.min():.4f} max={r1.max():.4f}")
    print(f"样本20汇总 r15 mean={r15.mean():.4f} med={np.median(r15):.4f} frac<-50%={(r15<-0.5).mean():.3f}")
    print(f"样本20汇总 r20 mean={r20.mean():.4f} med={np.median(r20):.4f}")
    # 记账方式影响: last-20有效日收盘买入
    print(f"记账: 末价退出 mean={r20.mean():.4f}; NaN记0(收益清零) mean=0.0000 偏差={-r20.mean():+.4f}/笔; "
          f"记-100% mean=-1.0000 偏差={-1-r20.mean():+.4f}/笔")
    # 整理期板幅: 总体最后15日收益分布
    tails = np.concatenate([C[np.where(valid[:,j])[0][-15:],j]/C[np.where(valid[:,j])[0][-16:-1],j]-1 for j in pop])
    print(f"总体整理期代理(每股最后15日收益,n={len(tails)}) med={np.median(tails):.4f} "
          f"frac<=-9%={(tails<=-0.09).mean():.3f} frac>=9%={(tails>=0.09).mean():.3f} "
          f"frac| r |>11%={(np.abs(tails)>0.11).mean():.3f} min={tails.min():.4f} max={tails.max():.4f}")
    # 冻结价审计: 尾部连续同价且无量 = 停牌/整理期缺失被前值填充的嫌疑段
    flat, vnan_run = [], []
    for j in pop:
        li = last[j]; k = 0
        while li - k - 1 >= 0 and C[li - k - 1, j] == C[li, j]:
            k += 1
        flat.append(k + 1)
        k = 0
        while li - k >= 0 and not (np.nan_to_num(V[li - k, j]) > 0):
            k += 1
        vnan_run.append(k)
    flat, vnan_run = np.array(flat), np.array(vnan_run)
    frozen = flat >= 15
    print(f"\n冻结尾段: 连续同价run med={np.median(flat):.0f} p90={np.percentile(flat,90):.0f} max={flat.max()} "
          f"frac>=15={frozen.mean():.3f} frac>=5={(flat>=5).mean():.3f}; "
          f"尾部无量run med={np.median(vnan_run):.0f} frac>=15={(vnan_run>=15).mean():.3f}")
    for exch in ["sh", "sz"]:
        m = np.array([syms[j].startswith(exch) for j in pop])
        print(f"  {exch} n={m.sum()} 冻结>=15占比={frozen[m].mean():.3f} last日V缺失={np.mean([np.isnan(V[last[j],j]) for j in pop[m]]):.3f}")
    for label, m in [("冻结组(flat>=15)", frozen), ("真实交易尾组(flat<15)", ~frozen)]:
        r20g = np.array([rets_back(j, 20) for j in pop[m]])
        r60g = np.array([rets_back(j, 60) for j in pop[m]])
        print(f"  {label} n={m.sum()} 最后20日收益 mean={np.nanmean(r20g):.4f} med={np.nanmedian(r20g):.4f}; "
              f"最后60日 mean={np.nanmean(r60g):.4f} med={np.nanmedian(r60g):.4f}")
    samp_flat = [int(flat[list(pop).index(j)]) for j in sample]
    print(f"样本20冻结run={samp_flat} 冻结>=15只数={sum(x>=15 for x in samp_flat)}")
    print("注: 真实退市整理期起止/摘牌后老三板回收未核实(面板无标记); last为面板最后有效价, "
          "非交易所摘牌日。试验数=1次审计+分层抽样, 无参数搜索。")

if __name__ == "__main__":
    main()

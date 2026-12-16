#!/usr/bin/env python3
"""5222 548/632同窗等权对照补算(续5217). 只审计, formal_pass=0.
窗证据: 548报告+预注册+脚本均写2021-01-04~2026-11-30,终值1.9259;
632报告+预注册未逐字写窗起止(5217标未核实),其可执行脚本
18w-work/632_bidincseq_lowcold.py 第31行 s=days.index('2021-01-04');
e=days.index('2026-11-30'),终值1.5274. 本项以脚本为据补核632窗,
报告文本层面的缺失仍明示,不假装报告写过.
等权口径照5217 run.py: 主板前缀600/601/603/605/000/001/002/003,含退市,
当日traded(C有限且V>0),|单日|>25%粗复权异常置0且剔除当日成分,
每日等权再平衡,毛终值;净值列为漂移换手成本模型(5217同).
候选终值为记录值(0.5%成本净、顺序不重叠篮子、闲置现金),等权为毛、
全仓日再平衡: 净对毛+暴露口径不同,比值/pp仅终值算术对照,非alpha.
依赖 ~/workspace/18w-work/data/cache_full5_v2.npz + bs_aligned_v2.npz"""
import os, re, datetime as dt, math
import numpy as np
HOME = os.path.expanduser("~")
W = f"{HOME}/workspace/18w-work"

# ---- 窗证据核查(文本层级分开) ----
def read(p):
    with open(p, encoding="utf-8") as f: return f.read()
ev = {}
for tag, rep, pre, scr in [
    ("548", f"{HOME}/workspace/topic-qturn-lowcold.md",
     f"{W}/548_qturn_lowcold_prereg.md", f"{W}/548_qturn_lowcold.py"),
    ("632", f"{HOME}/workspace/topic-bidincseq-lowcold.md",
     f"{W}/632_bidincseq_lowcold_prereg.md", f"{W}/632_bidincseq_lowcold.py"),
]:
    rt, pt, st = read(rep), read(pre), read(scr)
    m = re.search(r"s=days\.index\('([\d-]+)'\); e=days\.index\('([\d-]+)'\)", st)
    assert m, f"{tag} script window not found"
    ev[tag] = dict(script_win=(m.group(1), m.group(2)),
                   report_has_win=("2021-01-04" in rt and "2026-11-30" in rt),
                   prereg_has_win=("2021-01-04" in pt and "2026-11-30" in pt))
    print(f"WINDOW_EVIDENCE {tag} script={m.group(1)}..{m.group(2)} "
          f"report_verbatim={ev[tag]['report_has_win']} prereg_verbatim={ev[tag]['prereg_has_win']}")
assert ev["548"]["script_win"] == ev["632"]["script_win"] == ("2021-01-04", "2026-11-30")

# ---- 面板与5217 ALL等权口径 ----
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
C, V = d["C"].astype(float), d["V"].astype(float)
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
T, N = C.shape
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
mask_all = main & traded & ~bad
print(f"panel T={T} N={N} {days[0]}..{days[-1]} main_syms={int(main.sum())}")

def window_stats(s_date, e_date):
    s, e = days.index(s_date), days.index(e_date)
    vals = np.zeros(e-s+1); tos = np.zeros(e-s+1); ns = np.zeros(e-s+1, int)
    for i, t in enumerate(range(s, e+1)):
        idx = np.where(mask_all[t])[0]; ns[i] = len(idx)
        if len(idx) == 0: continue
        r = Rc[t, idx]; vals[i] = r.mean()
        tos[i] = 0.5*np.abs(1/len(idx) - (1/len(idx))*(1+r)/(1+r.mean())).sum()
    nav = np.cumprod(1+vals)
    pk = np.maximum.accumulate(np.concatenate([[1.0], nav]))
    mdd = float((np.concatenate([[1.0], nav])/pk - 1).min())
    dd = days[s:e+1]
    yr = {y: float(np.prod(1+vals[[i for i, x in enumerate(dd) if int(x[:4]) == y]]))
          for y in range(2021, 2027)}
    seg = {f"{a}-{b}": float(np.prod(1+vals[[i for i, x in enumerate(dd) if a <= int(x[:4]) <= b]]))
           for a, b in [(2021, 2023), (2024, 2026)]}
    wk = {}
    for i, t in enumerate(range(s, e+1)):
        key = dt.date.fromisoformat(days[t]).isocalendar()[:2]
        wk[key] = wk.get(key, 0.0) + math.log1p(vals[i])
    a = np.array([wk[x] for x in sorted(wk)])
    return dict(s=s, e=e, ndays=e-s+1, prev=days[s-1], gross=float(nav[-1]), mdd=mdd,
                avgN=float(ns.mean()), empty=int((ns == 0).sum()), driftTO=float(tos.mean()),
                net={c: float(nav[-1]*np.prod(1-c*tos)) for c in (0.0025, 0.005, 0.01)},
                yr=yr, seg=seg, wk_n=len(a), wk_t=float(a.mean()/(a.std(ddof=1)/math.sqrt(len(a)))))

POOLS = [
    # tag, 记录终值@0.5%, 事件/笔数, 记录两段, 记录随机对照中位/增量, 记录p10
    ("548", 1.9259, "153事件/约29笔顺序不重叠", (1.3065, 1.4433), (1.0293, 0.8966), 1.7610),
    ("632", 1.5274, "35事件/约26笔顺序不重叠", (1.1941, 1.2830), (0.9294, 0.5980), 1.4683),
]
for tag, term, note, seg_rec, rand_rec, p10_rec in POOLS:
    w0, w1 = ev[tag]["script_win"]
    st = window_stats(w0, w1)
    g, n05 = st["gross"], st["net"][0.005]
    print(f"POOL {tag} window={w0}..{w1} days={st['ndays']} prev_close={st['prev']} "
          f"EW_ALL_gross={g:.4f} (full {g:.6f}) mdd={st['mdd']:.4f} avgN={st['avgN']:.0f} "
          f"empty_days={st['empty']} driftTO_day={st['driftTO']:.5f} "
          f"net_c0.25%={st['net'][0.0025]:.4f} net_c0.5%={n05:.4f} net_c1%={st['net'][0.01]:.4f}")
    print(f"POOL {tag} YEARLY " + " ".join(f"{y}={st['yr'][y]:.4f}" for y in st['yr']) +
          f" | SEG 2021-2023={st['seg']['2021-2023']:.4f} 2024-2026={st['seg']['2024-2026']:.4f}"
          f" | WEEKLY n={st['wk_n']} t={st['wk_t']:.4f}")
    print(f"POOL {tag} EXCESS term_recorded_net05={term:.4f} ({note},p10={p10_rec:.4f}) vs EW_gross={g:.4f}: "
          f"ratio={term/g:.4f} rel_excess={(term/g-1)*100:+.2f}% term_diff_pp={(term-g)*100:+.2f} | "
          f"vs EW_net05={n05:.4f}: ratio={term/n05:.4f} rel_excess={(term/n05-1)*100:+.2f}% "
          f"term_diff_pp={(term-n05)*100:+.2f} (净对净敏感性,暴露口径仍不同)")
    print(f"POOL {tag} SEG_EXCESS recorded_basket_seg={seg_rec[0]:.4f}/{seg_rec[1]:.4f} vs "
          f"EW_seg={st['seg']['2021-2023']:.4f}/{st['seg']['2024-2026']:.4f}: "
          f"ratio21-23={seg_rec[0]/st['seg']['2021-2023']:.4f} ratio24-26={seg_rec[1]/st['seg']['2024-2026']:.4f} "
          f"(篮子两段为入场年子集复利,非日历净值分段,仅算术对照) | "
          f"recorded_random_median={rand_rec[0]:.4f} random_increment={rand_rec[1]:+.4f}")
    if tag == "548":
        anchor = st
    else:
        assert abs(st["gross"] - anchor["gross"]) < 1e-12  # 两池同窗=>等权终值必然相同

g = anchor["gross"]
print(f"ANCHOR_RECONCILE EW_ALL_gross={g:.6f} vs 5217新锚记录1.3631 diff={g-1.3631:+.6f}")
assert abs(g - 1.3631) < 5e-4
print("SAME_WINDOW 两池脚本窗同为2021-01-04..2026-11-30,故各自窗内等权终值同为一数;"
      "5217对632的同窗性未核实标签由此补核为脚本层级已核实,报告/预注册文本未逐字写窗仍属实")
print("CAVEAT 候选=0.5%成本净篮子(顺序不重叠/闲置现金/约29与26笔) vs 等权=毛全仓每日再平衡:"
      "净对毛使比值偏保守,暴露口径不同使比值/pp仅为终值算术对照,非alpha/真超额;"
      "无候选逐日净值序列,周超额t/年化超额未核实不硬算;粗复权|单日|>25%置0沿5217")
print("formal_pass=0 (只审计补算,无新候选,不升级548/632,不报过线)")

#!/usr/bin/env python3
"""5271 T+1卖出跌停卡死概率: 62/548/632三主线持仓期遇跌停比例与顺延损失分布.
只审计, formal_pass=0, 新增试验0, 不改冻结/不立过滤/不升级/不报过线.
冻结复用:
 62 = 3071/5017爆发日版 (5200_task/run.py引擎逐字): T信号/T+1收盘买/8槽/持10日收盘卖
      (exd=ent+10), 信号日候选>20爆发日不进槽, 30种子0-29.
      出场顺延(冻结): t>=exd且(traded且非dnS)才卖; 窗口末日t==e强制卖(哪怕封跌停/停牌).
      dnS(封跌停)=traded & R<=-9.5% & 收盘<=最低价*1.001.
 548 = 18w-work/548_qturn_lowcold.py build(5)+basket(种子0-29)截断exec(写json前,不改原文件):
      pubDate后首交易日开盘买, ex_tgt=en+4收盘卖.
 632 = 18w-work/632_bidincseq_lowcold.py 同法: signal_date开盘买, ex_tgt=en+4.
 548/632出场顺延(冻结): _sell=有收盘且R>-9.5%; 顺延至下一_sell日, 上限ex_tgt+60/面板末日;
      上限日仍不可卖=exit_void整笔剔除(build计数). 注意: R<=-9.5%但收盘未贴最低(未封死)
      在548/632冻结口径下同样顺延(比62的封死判定更保守), 本审计分开计数.
ST口径: 三线入场均PIT isST剔除(62信号+入场elig, 548/632入场日isST); 持仓期转ST不触发
      任何冻结规则, 出场阈值不随ST调整(-9.5%一刀切). 故ST股5%涨跌幅年代的封跌停
      (R<=-4.5%且收盘贴最低, 诊断代理)会被冻结口径当作可卖, 本审计单列计数;
      ST涨跌幅放宽日期本地面板无字段, 未核实, 代理数只作上限诊断.
指标: 主分母=30种子篮子逐笔池化(含跨种子重复路径, 另报逐种子中位); 548/632另报事件池.
      持仓期遇跌停=en+1..ex_tgt任一日sealed_dn(62买入日为收盘买, 548/632买入日开盘买
      另报买入当日收盘封跌停=T+1当晚卡死); 顺延损失=Cf[ex]/Cf[ex_tgt]-1 及
      r_actual-r_tgt_hypo(pp, 目标日收盘为不可执行对照价, 只作损失度量).
依赖 ~/workspace/18w-work/data/cache_full5_v2.npz + bs_aligned_v2.npz (双SHA门沿548/632)
     + 548/632冻结脚本与ann/fin数据源(只读)."""
import os, hashlib, datetime as dt
import numpy as np
W = os.path.expanduser("~/workspace/18w-work")

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()
assert sha(f"{W}/data/cache_full5_v2.npz") == "d302e4b91669f91bf625b8a00044e65e5df91f247d5c59652e4383d4f1f1f605", "cache SHA STOP"
assert sha(f"{W}/bs_aligned_v2.npz") == "9da1f1817e67ccd203744278773f47dea6b15d5cfc017ade0bf6f9d5e7863acf", "bs SHA STOP"
print("SHA GATE PASSED")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); T, N = C.shape
print(f"panel T={T} N={N} {days[0]}..{days[-1]} window 2021-01-04..2026-11-30")
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1] - 1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
sealed_dn = traded & (R <= -0.095) & (Cf <= Lf*1.001)          # 62冻结dnS
bigdrop_unsealed = traded & (R <= -0.095) & ~sealed_dn          # 跌>=9.5%未封死
st_sealed_proxy = traded & ISST & (R <= -0.045) & (Cf <= Lf*1.001)  # ST 5%封跌停诊断代理
no_trade = ~traded
print(f"panel sealed_dn_days_cells={int(sealed_dn.sum())} bigdrop_unsealed={int(bigdrop_unsealed.sum())} "
      f"st_sealed_proxy={int(st_sealed_proxy.sum())}")

# ---------- generic per-trade audit ----------
def audit(tag, trades):
    """trades: list of dict(seed,en,tgt,ex,i,entry_price,r) r=gross actual."""
    n = len(trades)
    for x in trades:
        en, tgt, ex, i = x["en"], x["tgt"], x["ex"], x["i"]
        x["defer"] = ex - tgt
        x["tgt_sealed"] = bool(sealed_dn[tgt, i]) if tgt < T else False
        x["tgt_bigdrop"] = bool(bigdrop_unsealed[tgt, i]) if tgt < T else False
        x["tgt_notrade"] = bool(no_trade[tgt, i]) if tgt < T else False
        x["tgt_st_proxy"] = bool(st_sealed_proxy[tgt, i]) if tgt < T else False
        x["tgt_isst"] = bool(ISST[tgt, i]) if tgt < T else False
        lo, hi = en + 1, min(tgt, T - 1)
        x["enc_sealed"] = bool(sealed_dn[lo:hi+1, i].any()) if hi >= lo else False
        x["enc_bigdrop"] = bool((R[lo:hi+1, i] <= -0.095).any()) if hi >= lo else False
        x["enc_notrade"] = bool(no_trade[lo:hi+1, i].any()) if hi >= lo else False
        x["enc_days_sealed"] = int(sealed_dn[lo:hi+1, i].sum()) if hi >= lo else 0
        x["en_day_sealed"] = bool(sealed_dn[en, i])
        x["hold_isst"] = bool(ISST[en+1:ex+1, i].any()) if ex > en else False
        x["r_tgt"] = float(Cf[min(tgt, T-1), i] / x["entry_price"] - 1)
        x["defer_loss_rel"] = float(Cf[ex, i] / Cf[min(tgt, T-1), i] - 1) if ex > tgt else 0.0
        x["defer_loss_pp"] = float(x["r"] - x["r_tgt"]) if ex > tgt else 0.0
    def cnt(k): return int(sum(x[k] for x in trades))
    def pct(k): return f"{cnt(k)}/{n}={cnt(k)/n*100:.2f}%" if n else "0/0"
    dfr = [x for x in trades if x["defer"] > 0]
    print(f"[{tag}] n={n} enc_sealed(en+1..tgt)={pct('enc_sealed')} enc_R<=-9.5%={pct('enc_bigdrop')} "
          f"enc_notrade={pct('enc_notrade')} en_day_sealed={pct('en_day_sealed')}")
    print(f"[{tag}] tgt_sealed={pct('tgt_sealed')} tgt_bigdrop_unsealed={pct('tgt_bigdrop')} "
          f"tgt_notrade={pct('tgt_notrade')} tgt_st_sealed_proxy={pct('tgt_st_proxy')} tgt_isst={pct('tgt_isst')} "
          f"hold_any_isst={pct('hold_isst')}")
    print(f"[{tag}] defer>0: {len(dfr)}/{n}={len(dfr)/n*100:.2f}% defer_days_dist=" +
          str({k: int(sum(x['defer'] == k for x in dfr)) for k in sorted(set(x['defer'] for x in dfr))}))
    if dfr:
        dl = np.array([x["defer_loss_rel"] for x in dfr]); dp = np.array([x["defer_loss_pp"] for x in dfr])
        dd = np.array([x["defer"] for x in dfr], float)
        q = lambda a, p: float(np.percentile(a, p))
        print(f"[{tag}] defer_loss_rel mean={dl.mean()*100:+.2f}% med={np.median(dl)*100:+.2f}% "
              f"p10={q(dl,10)*100:+.2f}% p90={q(dl,90)*100:+.2f}% min={dl.min()*100:+.2f}% max={dl.max()*100:+.2f}% "
              f"share_further_loss={(dl<0).mean()*100:.1f}% share_loss<=-9.5%={(dl<=-0.095).mean()*100:.1f}%")
        print(f"[{tag}] defer_loss_pp mean={dp.mean()*100:+.2f}pp med={np.median(dp)*100:+.2f}pp "
              f"min={dp.min()*100:+.2f}pp defer_days mean={dd.mean():.2f} med={np.median(dd):.0f} max={dd.max():.0f}")
        print(f"[{tag}] unconditional drag per trade mean_pp={np.mean([x['defer_loss_pp'] for x in trades])*100:+.4f}pp "
              f"(defer share x conditional mean)")
        worst = sorted(dfr, key=lambda x: x["defer_loss_rel"])[:5]
        for x in worst:
            print(f"[{tag}] worst_defer {syms[x['i']]} en={days[x['en']]} tgt={days[min(x['tgt'],T-1)]} ex={days[x['ex']]} "
                  f"defer={x['defer']}d loss_rel={x['defer_loss_rel']*100:+.2f}% r_actual={x['r']*100:+.2f}% r_tgt_hypo={x['r_tgt']*100:+.2f}% "
                  f"tgt_sealed={x['tgt_sealed']} tgt_notrade={x['tgt_notrade']}")
    # cause breakdown + dedup (跨种子重复路径去重)
    print(f"[{tag}] defer_cause tgt_sealed&defer={sum(x['tgt_sealed'] and x['defer']>0 for x in trades)} "
          f"tgt_notrade&defer={sum(x['tgt_notrade'] and x['defer']>0 for x in trades)} "
          f"tgt_bigdrop_unsealed_sold_normally={sum(x['tgt_bigdrop'] and x['defer']<=0 for x in trades)} "
          f"enc_sealed_but_no_defer={sum(x['enc_sealed'] and x['defer']<=0 for x in trades)}")
    uniq={}
    for x in dfr: uniq.setdefault((x['en'],x['i'],x['tgt'],x['ex']),x)
    if uniq:
        u=list(uniq.values()); dl=np.array([x['defer_loss_rel'] for x in u])
        print(f"[{tag}] defer_unique(en,i,tgt,ex)={len(u)} distinct_syms={len(set(x['i'] for x in u))} "
              f"unique_loss_rel mean={dl.mean()*100:+.2f}% med={np.median(dl)*100:+.2f}% min={dl.min()*100:+.2f}% max={dl.max()*100:+.2f}% "
              f"unique_defer_days={ {k:int(sum(x['defer']==k for x in u)) for k in sorted(set(x['defer'] for x in u))} }")
        for x in sorted(u,key=lambda x:x['defer_loss_rel'])[:3]:
            print(f"[{tag}] worst_unique {syms[x['i']]} en={days[x['en']]} tgt={days[min(x['tgt'],T-1)]} ex={days[x['ex']]} defer={x['defer']}d loss_rel={x['defer_loss_rel']*100:+.2f}% r={x['r']*100:+.2f}%")
    else:
        print(f"[{tag}] defer_loss: no deferred trades; zero-count 95% upper bound (1-0.05^(1/n))={ (1-0.05**(1/n))*100:.2f}% at n={n} (篮子池化非独立,事件池为准)")
    en_sealed=[x for x in trades if x['en_day_sealed']]
    if en_sealed:
        u={}
        for x in en_sealed: u.setdefault((x['en'],x['i']),x)
        print(f"[{tag}] en_day_sealed_unique(en,i)={len(u)} examples=" +
              ",".join(f"{syms[x['i']]}@{days[x['en']]} r={x['r']*100:+.2f}% defer={x['defer']}" for x in list(u.values())[:5]))
    # deferred vs not: actual gross r
    for lab, sub in (("deferred", dfr), ("not_deferred", [x for x in trades if x["defer"] <= 0])):
        if sub:
            rr = np.array([x["r"] for x in sub])
            print(f"[{tag}] r_actual[{lab}] n={len(sub)} mean={rr.mean()*100:+.2f}% med={np.median(rr)*100:+.2f}% "
                  f"p10={np.percentile(rr,10)*100:+.2f}% min={rr.min()*100:+.2f}% win={(rr>0).mean()*100:.1f}%")
    # per-seed defer share (basket only)
    seeds = sorted(set(x["seed"] for x in trades if x["seed"] is not None))
    if len(seeds) > 1:
        per = []
        for sd in seeds:
            sub = [x for x in trades if x["seed"] == sd]
            per.append((len(sub), sum(x["defer"] > 0 for x in sub), sum(x["tgt_sealed"] for x in sub),
                        sum(x["enc_sealed"] for x in sub)))
        per = np.array(per, float)
        print(f"[{tag}] per_seed trades med={np.median(per[:,0]):.0f} defer_cnt med={np.median(per[:,1]):.0f} "
              f"range[{per[:,1].min():.0f},{per[:,1].max():.0f}] defer_share med={np.median(per[:,1]/per[:,0])*100:.2f}% "
              f"tgt_sealed_cnt med={np.median(per[:,2]):.0f} enc_sealed_share med={np.median(per[:,3]/per[:,0])*100:.2f}%")
    # yearly defer / tgt sealed
    yrs = sorted(set(int(days[x["en"]][:4]) for x in trades))
    print(f"[{tag}] yearly(en) " + " ".join(
        f"{y}:n{sum(int(days[x['en']][:4])==y for x in trades)}/defer{sum(x['defer']>0 for x in trades if int(days[x['en']][:4])==y)}"
        f"/tgtsealed{sum(x['tgt_sealed'] for x in trades if int(days[x['en']][:4])==y)}" for y in yrs))
    return trades

# ---------- 62 frozen engine (5200 verbatim) ----------
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:] - cs[:-w]; return out
bad60 = rsum(bad, 61); AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20] - 1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60 - 1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pctile(x):
    P = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o + 0.5)/len(idx)
    return P
mask = elig & (pctile(r20) > 0.6) & (pctile(amt20) <= 0.2) & (pctile(off60) <= 0.2)
P = np.cumprod(1 + Rc, axis=0)
COSTS = [0.0025, 0.005, 0.01]
def run62(start="2021-01-04", end="2026-11-30", nsim=30):
    s = days.index(next(x for x in days if x >= start)); e = max(i for i, x in enumerate(days) if x <= end)
    cands = [None]*T; burst = 0; sigdays = 0
    for t in range(s, e):
        sigdays += 1
        if int(mask[t-1].sum()) > 20: burst += 1; continue
        idx = np.where(mask[t-1] & traded[t] & ~luS[t] & elig[t])[0]
        if len(idx): cands[t] = idx
    nc = len(COSTS); fin = np.zeros((nsim, nc)); mdd = np.zeros((nsim, nc)); ntr = np.zeros(nsim); trades = []
    for k in range(nsim):
        rng = np.random.default_rng(k); cap = np.full((8, nc), 1/8); hold = [-1]*8; ent = [0]*8; exd = [0]*8
        eq = np.zeros((e - s + 1, nc)); ntl = 0
        for t in range(s, e + 1):
            for j in range(8):
                i = hold[j]
                if i >= 0 and t >= exd[j] and (traded[t, i] and not sealed_dn[t, i] or t == e):
                    r = P[t, i]/P[ent[j], i] - 1; cap[j] *= (1 + r - np.array(COSTS)); hold[j] = -1; ntl += 1
                    trades.append(dict(seed=k, en=int(ent[j]), tgt=int(exd[j]), ex=int(t), i=int(i),
                                       entry_price=float(Cf[ent[j], i]), r=float(r),
                                       forced_end=bool(t == e and not (traded[t, i] and not sealed_dn[t, i]))))
            if t < e and cands[t] is not None:
                free = [j for j in range(8) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0); cl = [i for i in cands[t] if i not in held]
                    pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                    for j, i in zip(free, pick): hold[j] = int(i); ent[j] = t; exd[j] = t + 10
            v = cap.copy()
            for j in range(8):
                i = hold[j]
                if i >= 0: v[j] = cap[j]*P[t, i]/P[ent[j], i]
            eq[t - s] = v.sum(0)
        fin[k] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[k] = (eq/pk - 1).min(0); ntr[k] = ntl
        # open positions at window end not in trades (never exited in-window)
    return dict(fin=fin, mdd=mdd, ntr=ntr, burst=burst, sigdays=sigdays, s=s, e=e, trades=trades)
o62 = run62()
med62 = float(np.median(o62["fin"][:, 1]))
print(f"[62] funnel burst_days={o62['burst']}/{o62['sigdays']} trades_pooled={len(o62['trades'])} "
      f"trades_per_seed_med={np.median(o62['ntr']):.0f} forced_end_exits={sum(x['forced_end'] for x in o62['trades'])} "
      f"tgt_beyond_window={sum(x['tgt']>o62['e'] for x in o62['trades'])}")
print(f"[62] REPLICA terminal med@0.5%={med62:.4f} target2.7307 diff={med62-2.7307:+.6f} "
      f"costs med=" + "/".join(f"{np.median(o62['fin'][:,c]):.4f}" for c in range(3)) +
      f" p10/p90@0.5%={np.percentile(o62['fin'][:,1],10):.4f}/{np.percentile(o62['fin'][:,1],90):.4f} "
      f"mdd_med@0.5%={np.median(o62['mdd'][:,1]):.4f}")
assert abs(med62 - 2.7307) < 5e-4 and len(o62["trades"]) == 27342, "62 replica fail, stop"
audit("62 basket30", o62["trades"])

# ---------- 548 / 632 frozen scripts, truncated exec ----------
def load_line(fname):
    src = open(f"{W}/{fname}").read()
    cut = src.index("\nout=dict(funnel")
    ns = {"__name__": "frozen_" + fname}
    exec(compile(src[:cut], fname, "exec"), ns)
    return ns
ANCH = {"548": dict(buyable=153, med=1.9259, ntr=29), "632": dict(buyable=35, med=1.5274, ntr=26)}
for tag, fname in (("548", "548_qturn_lowcold.py"), ("632", "632_bidincseq_lowcold.py")):
    ns = load_line(fname)
    by, sk = ns["build"](5)
    ev = [x for v in by.values() for x in v]
    runs = [ns["basket"](by, sd) for sd in range(30)]
    terms = np.array([r["terminal"] for r in runs])
    print(f"[{tag}] funnel={ns['funnel']} skips={sk} buyable={len(ev)} days={len(by)}")
    print(f"[{tag}] REPLICA basket med@0.5%={np.median(terms):.4f} target{ANCH[tag]['med']} "
          f"ntr_med={np.median([len(r['trades']) for r in runs]):.0f} hold0={sum(x['ex']==x['en'] for r in runs for x in r['trades'])}")
    assert len(ev) == ANCH[tag]["buyable"] and abs(np.median(terms) - ANCH[tag]["med"]) < 5e-4, f"{tag} replica fail, stop"
    # P2 bits from basket trades
    for c in COSTS:
        tt = [float(np.prod([1 + x["f"]*(x["r"] - c) for x in r["trades"]])) for r in runs]
        print(f"[{tag}] terminal cost{c*100:.2f}% med={np.median(tt):.4f} p10={np.percentile(tt,10):.4f} p90={np.percentile(tt,90):.4f}")
    for lab, m in (("21-23", lambda y: y <= 2023), ("24-26", lambda y: y >= 2024)):
        vals = [float(np.prod([1 + x["f"]*(x["r"] - 0.005) for x in r["trades"] if m(x["yr"])])) for r in runs]
        print(f"[{tag}] segment {lab} med@0.5%={np.median(vals):.4f}")
    print(f"[{tag}] yearly med@0.5% " + " ".join(
        f"{y}={np.median([float(np.prod([1+x['f']*(x['r']-0.005) for x in r['trades'] if x['yr']==y])) if any(x['yr']==y for x in r['trades']) else float('nan') for r in runs]):.4f}"
        for y in range(2021, 2027)))
    # trade-step maxDD @0.5%
    dds = []
    for r in runs:
        eq = np.cumprod([1 + x["f"]*(x["r"] - 0.005) for x in r["trades"]]); eq = np.r_[1.0, eq]
        dds.append((eq/np.maximum.accumulate(eq) - 1).min())
    print(f"[{tag}] maxDD trade-step med@0.5%={np.median(dds):.4f} (逐笔步进, 非日频)")
    # weekly event t
    wk = {}
    for x in ev:
        key = dt.date.fromisoformat(days[x["en"]]).isocalendar()[:2]
        wk.setdefault(key, []).append(x["r"] - 0.005)
    wm = np.array([np.mean(v) for v in wk.values()])
    print(f"[{tag}] weekly event net mean t={wm.mean()/(wm.std(ddof=1)/np.sqrt(len(wm))):.4f} n_weeks={len(wm)}")
    def conv(x, seed):
        return dict(seed=seed, en=int(x["en"]), tgt=int(x["en"] + 4), ex=int(x["ex"]), i=int(x["i"]),
                    entry_price=float(O[x["en"], x["i"]]), r=float(x["r"]))
    audit(f"{tag} basket30", [conv(x, sd) for sd, r in enumerate(runs) for x in r["trades"]])
    audit(f"{tag} events", [conv(x, None) for x in ev])

print("CAVEAT 顺延损失对照价=目标日收盘(封跌停/停牌日不可执行), 只度量被迫多持有的价格变化, 不是可实现差额; "
      "30种子池化含重复路径, 逐种子中位同报; 548/632事件池与篮子分母不同不可混读; "
      "冻结出场阈值-9.5%不随ST调整, ST封跌停代理(R<=-4.5%贴最低)为诊断上限, ST涨跌幅规则变更日未核实; "
      "62窗口末强制卖/未平仓尾部见funnel行; 粗复权沿冻结, 精确复权未核实; 三线纸面HOLD 0/30, 无真OOS")
print("trials this item: 0 new (audit only, frozen definitions reused)")
print("formal_pass=0")
print("DONE 5271")

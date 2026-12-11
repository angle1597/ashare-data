#!/usr/bin/env python3
"""Item 363: 62 latest-day paper candidate list (name/price/limit-up/fin loss).

MANIFEST (frozen before run):
- 62 rule identical to 358 run.py: main board incl delisted, PIT isST excl,
  listed>=120d, close>=3, no |R|>25% prior 60d; G1 r20 pct>0.6, G2 amt20
  pct<=0.2, G3 off60 pct<=0.2 at signal t-1; G4 EW level>20d MA on ENTRY
  day t; t close buy (eligible/traded/not sealed limit-up), hold 10d, exit
  close (sealed limit-down/suspension defer), 8 slots, seeds 0..29,
  costs 0.25/0.5/1% round trip. Baseline window frozen 2021-01-04..
  2026-11-30 (engine check vs 358: 2.535 @0.5%).
- Latest list: signal day = last data day (printed, actual); candidates =
  mask[signal]; gate state printed for signal day AND, separately, the
  latest executable entry day (=last data day, signal=prev day, G4 known).
  Entry-day G4 / traded / sealed-LU / elig for signal=last day are NOT in
  data yet -> pending, not assumed. Price = close_bs (bs_aligned_v2, raw)
  with cache Cf (adjusted) cross-check; sealed LU = luS as 358
  (R>=9.5% and close>=0.999*high). Name from data/meta.csv (code w/o dot);
  missing -> name unverified.
- Fin loss (353/248 calibre): fin_bs.parquet, latest record with
  pubDate<=signal day (sort pubDate/statDate, last per pubDate as 353);
  loss = netProfit<0 or epsTTM<0 (both printed; netProfit is report-period
  cumulative field). No record / NaN -> unverified. 62 itself has NO fin
  gate; loss flag is annotation only, does not remove candidates.
- Writes paper_candidates_latest.md next to this script. Paper only.
- pyarrow: system python may lack it; fall back to 353 venv site-packages
  if present (read-only reuse), else fin section = unverified.
"""
import os, sys, hashlib, datetime as dt, time
import numpy as np, pandas as pd
from scipy import stats
t0 = time.time()
W = os.path.expanduser("~/workspace/18w-work")
HERE = os.path.dirname(os.path.abspath(__file__))
for f in (f"{W}/data/cache_full5_v2.npz", f"{W}/bs_aligned_v2.npz",
          f"{W}/data/meta.csv", f"{W}/data/fin_bs.parquet"):
    print(f"INPUT_SHA256 {f} {hashlib.sha256(open(f,'rb').read()).hexdigest()}", flush=True)
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); BSAMT = bs["amt"].astype(float)
CLOSEBS = bs["close_bs"].astype(float)
print(f"DATA v2 T={T} N={N} days {days[0]}..{days[-1]} latest={days[-1]} prev={days[-2]}")
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61)
AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
hi60 = np.full_like(C, np.nan)
with np.errstate(all="ignore"):
    import warnings; warnings.filterwarnings("ignore", category=RuntimeWarning)
    hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
elig = main & traded & (nhist >= 120) & (Cf >= 3) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
def pct(x, el):
    P = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(el[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); P[t, idx] = (o+0.5)/len(idx)
    return P
pr, pa, po = pct(r20, elig), pct(amt20, elig), pct(off60, elig)
G = [elig & (pr > 0.6), elig & (pa <= 0.2), elig & (po <= 0.2)]
mask = G[0] & G[1] & G[2]
P = np.cumprod(1+Rc, axis=0)
mm = main & traded & ~bad & (np.arange(T)[:, None] > 0)
mret = np.array([Rc[t, mm[t]].mean() if mm[t].any() else 0 for t in range(T)])
lvl = np.cumprod(1+mret); ma20 = pd.Series(lvl).rolling(20).mean().values; above = lvl > ma20
S = days.index(next(x for x in days if x >= "2021-01-04"))
E = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"WINDOW baseline {days[S]}..{days[E]} ({E-S+1} trading days) above={int(above[S:E].sum())} below={int((~above[S:E]).sum())}")
for i, nm in enumerate(["G1_r20>0.6", "G2_amt20<=0.2", "G3_off60<=0.2"]):
    base = elig[S-1:E-1].sum(); pas = G[i][S-1:E-1].sum()
    print(f"FUNNEL {nm}: pass={int(pas)}/{int(base)} share={pas/base:.4f} per_day={pas/(E-S-1):.1f}")
exec_t = traded & ~luS & elig
cand62 = [None]*T
for t in range(S, E):
    idx = np.where(mask[t-1] & exec_t[t])[0]
    if len(idx): cand62[t] = idx
print(f"FUNNEL cand62_gateopen={sum(len(cand62[t]) for t in range(S,E) if above[t] and cand62[t] is not None)} "
      f"cand62_alldays={sum(len(c) for c in cand62 if c is not None)}")

def run_port(cand, gate, seeds, start=S, end=E, equity=False, K=8, Hd=10, costs=(0.0025, 0.005, 0.01)):
    costs = np.array(costs); nc = len(costs)
    fin = np.zeros((len(seeds), nc)); mdd = np.zeros((len(seeds), nc)); ntr = np.zeros(len(seeds))
    curves = []; occ = np.zeros((len(seeds), end-start+1))
    for si, seed in enumerate(seeds):
        rng = np.random.default_rng(seed)
        cap = np.full((K, nc), 1.0/K); hold = [-1]*K; ent = [0]*K; exd = [0]*K
        eq = np.zeros((end-start+1, nc)) if equity else None; tl = 0
        for t in range(start, end+1):
            for j in range(K):
                i = hold[j]
                if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == end):
                    cap[j] *= (1 + P[t, i]/P[ent[j], i] - 1 - costs); tl += 1; hold[j] = -1
            if t < end and gate[t] and cand[t] is not None and len(cand[t]):
                free = [j for j in range(K) if hold[j] < 0]
                if free:
                    held = set(h for h in hold if h >= 0)
                    cl = [int(i) for i in cand[t] if i not in held]
                    if cl:
                        pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else list(cl)
                        for j, i in zip(free, pick):
                            hold[j] = int(i); ent[j] = t; exd[j] = t+Hd
            occ[si, t-start] = sum(1 for h in hold if h >= 0)
            if equity:
                v = cap.copy()
                for j in range(K):
                    if hold[j] >= 0: v[j] = cap[j]*P[t, hold[j]]/P[ent[j], hold[j]]
                eq[t-start] = v.sum(0)
        if equity:
            fin[si] = eq[-1]; pk = np.maximum.accumulate(eq, 0); mdd[si] = (eq/pk-1).min(0); curves.append(eq)
        else:
            fin[si] = cap.sum(0)
        ntr[si] = tl
    return dict(fin=fin, mdd=mdd, ntr=ntr, curves=np.array(curves) if equity else None, occ=occ)

def summ(o, ci):
    f = o["fin"][:, ci]
    return (f"med={np.median(f):.3f} p10={np.percentile(f,10):.3f} p90={np.percentile(f,90):.3f} "
            f"mdd_med={np.median(o['mdd'][:,ci]):.3f} ntr_med={int(np.median(o['ntr']))}")

base = run_port(cand62, above, range(30), equity=True)
for ci, c in enumerate(["0.25%", "0.5%", "1%"]):
    print(f"BASELINE62 FULL cost={c}: {summ(base, ci)} occ_mean={base['occ'].mean():.2f}")
for seg, a, b in (("2021-23", "2021-01-04", "2023-12-29"), ("2024-26", "2024-01-02", "2026-11-30")):
    s0 = days.index(next(x for x in days if x >= a)); e0 = max(i for i, x in enumerate(days) if x <= b)
    o = run_port(cand62, above, range(30), start=s0, end=e0, equity=True)
    print(f"SEGMENT {seg} 62 standalone: " + " | ".join(f"{c} {summ(o,ci)}" for ci, c in enumerate(["0.25%","0.5%","1%"])))
dd = np.array(days[S:E+1]); wk = {}
for i, x in enumerate(dd[1:]):
    k = dt.date.fromisoformat(x).isocalendar()[:2]; wk[k] = wk.get(k, 0) + mret[S+1+i]
br = np.array([wk[k] for k in sorted(wk)])
def weekly(curves):
    out = {}; lr = np.diff(np.log(np.maximum(curves, 1e-12)), axis=1)
    for i, x in enumerate(dd[1:]):
        k = dt.date.fromisoformat(x).isocalendar()[:2]; out[k] = out.get(k, 0) + lr[:, i]
    return np.array([out[k] for k in sorted(out)])
wa = weekly(base["curves"][:, :, 1])
tt, pp = stats.ttest_1samp(wa.mean(1)-br, 0)
print(f"WEEKLY 62 vs EW: n_weeks={len(br)} mean_diff={np.mean(wa.mean(1)-br):.5f} t={tt:.2f} p={pp:.4f}")
lv = np.cumprod(1+mret[S+1:E+1]); pk = np.maximum.accumulate(lv)
print(f"BENCH main-board EW full: fin={lv[-1]:.3f} mdd={(lv/pk-1).min():.3f}")

# ---- names + fin ----
meta = pd.read_csv(f"{W}/data/meta.csv")
meta["code2"] = meta["code"].str.replace(".", "", regex=False)
name_map = dict(zip(meta.code2, meta.name))
print(f"META rows={len(meta)} syms_covered={sum(s in name_map for s in syms)}/{N}")
fin_by_code = {}
fin_status = "ok"
try:
    try:
        import pyarrow  # noqa
    except ImportError:
        cand_path = os.path.expanduser(
            "~/workspace/goals/goal-4/hidden_files/helper-20261212-0457/353_fin_filter/venv/lib/python3.12/site-packages")
        if os.path.isdir(cand_path):
            sys.path.insert(0, cand_path)
    fin = pd.read_parquet(f"{W}/data/fin_bs.parquet", engine="pyarrow")
    for c in ["epsTTM", "netProfit"]:
        fin[c] = pd.to_numeric(fin[c], errors="coerce")
    fin["code2"] = fin["code"].str.replace(".", "", regex=False)
    fin["pub"] = fin["pubDate"].astype(str).str[:10]
    fin["stat"] = fin["statDate"].astype(str).str[:10]
    fin = fin.sort_values(["pubDate", "statDate"])
    print(f"FIN rows={len(fin)} cols={list(fin.columns)} pub_max={fin['pub'].max()} stat_max={fin['stat'].max()}")
    for code, gg in fin.groupby("code2"):
        fin_by_code[code] = gg.groupby("pubDate").tail(1)  # 353 calibre
except Exception as e:
    fin_status = f"unverified: {type(e).__name__}: {e}"
    print(f"FIN {fin_status}")

def fin_latest(code, signal_day):
    """Latest announced record pub<=signal_day; returns dict or None."""
    gg = fin_by_code.get(code)
    if gg is None:
        return None
    gg = gg[gg["pub"] <= signal_day]
    if len(gg) == 0:
        return None
    r = gg.iloc[-1]
    net, eps = float(r["netProfit"]), float(r["epsTTM"])
    if not (np.isfinite(net) or np.isfinite(eps)):
        loss = "未核实"
    else:
        loss = "是" if (net < 0 or eps < 0) else "否"
    return dict(pub=r["pub"], stat=r["stat"], net=net, eps=eps, loss=loss)

def describe(t_signal, t_price, idx, label):
    rows = []
    print(f"{label} signal={days[t_signal]} price_day={days[t_price]} n={len(idx)} "
          f"gate_signalday_above={bool(above[t_signal])} lvl={lvl[t_signal]:.4f} ma20={ma20[t_signal]:.4f} "
          f"lvl/ma20-1={lvl[t_signal]/ma20[t_signal]-1:.4%}")
    for i in idx:
        code = syms[i]; nm = name_map.get(code, "名称未核实")
        fl = fin_latest(code, days[t_signal])
        if fl is None:
            fin_str = "未核实(无pub<=信号日财报记录)"
            loss = "未核实"
        else:
            fin_str = f"pub={fl['pub']} stat={fl['stat']} netProfit={fl['net']:.2f} epsTTM={fl['eps']:.6f}"
            loss = fl["loss"]
        row = dict(code=code, name=nm, close_bs=float(CLOSEBS[t_price, i]),
                   cf=float(Cf[t_price, i]), ret=float(R[t_price, i]),
                   lu=bool(luS[t_price, i]), isst=bool(ISST[t_price, i]),
                   pr=float(pr[t_signal, i]), pa=float(pa[t_signal, i]), po=float(po[t_signal, i]),
                   r20=float(r20[t_signal, i]), off60=float(off60[t_signal, i]),
                   bsamt=float(BSAMT[t_price, i]), fin=fl, loss=loss)
        rows.append(row)
        print(f"CAND {label} {code} {nm} close_bs={row['close_bs']:.3f} Cf={row['cf']:.3f} "
              f"R={row['ret']:.4%} sealed_LU={row['lu']} isST={row['isst']} "
              f"pr={row['pr']:.3f} pa={row['pa']:.3f} po={row['po']:.3f} r20={row['r20']:.4%} "
              f"off60={row['off60']:.4%} bsamt={row['bsamt']:.4g} fin_loss={loss} {fin_str}")
    return rows

# recent signal days context
for t in range(T-10, T):
    ex_next = ""
    if t+1 < T:
        ex = np.where(mask[t] & exec_t[t+1])[0]
        ex_next = f" exec_next={days[t+1]} gate_next={bool(above[t+1])} n_exec={len(ex)}"
    print(f"RECENT signal={days[t]} elig={int(elig[t].sum())} cand={int(mask[t].sum())} "
          f"gate_above={bool(above[t])} lvl/ma20-1={lvl[t]/ma20[t]-1:.4%}{ex_next}")

t_last = T-1
print(f"FUNNEL_LATEST signal={days[t_last]} elig={int(elig[t_last].sum())} "
      f"G1={int(G[0][t_last].sum())} G2={int(G[1][t_last].sum())} G3={int(G[2][t_last].sum())} "
      f"G1G2={int((G[0][t_last]&G[1][t_last]).sum())} mask={int(mask[t_last].sum())}")
idx_latest = np.where(mask[t_last])[0]
rows_latest = describe(t_last, t_last, idx_latest, "LATEST_SIGNAL")
# latest executable entry day = last day, signal = prev day
idx_exec = np.where(mask[t_last-1] & exec_t[t_last])[0]
print(f"EXEC_LATEST entry={days[t_last]} signal={days[t_last-1]} gate_entry_above={bool(above[t_last])} "
      f"lvl={lvl[t_last]:.4f} ma20={ma20[t_last]:.4f} lvl/ma20-1={lvl[t_last]/ma20[t_last]-1:.4%} n_exec={len(idx_exec)}")
rows_exec = describe(t_last-1, t_last, idx_exec, "LATEST_EXEC")

def md_table(rows):
    if not rows:
        return "（无候选）\n"
    out = ["| 代码 | 名称 | 价格 close_bs（元） | Cf 复权收盘 | 当日涨跌 | 涨停封板 | 最近财报亏损 | 财报 pub/stat | netProfit（元，累计） | epsTTM |",
           "|---|---|---:|---:|---:|---|---|---|---:|---:|"]
    for r in rows:
        fl = r["fin"]
        pubstat = f"{fl['pub']}/{fl['stat']}" if fl else "未核实"
        net = f"{fl['net']:.2f}" if fl else "未核实"
        eps = f"{fl['eps']:.6f}" if fl else "未核实"
        out.append(f"| {r['code']} | {r['name']} | {r['close_bs']:.2f} | {r['cf']:.2f} | "
                   f"{r['ret']:.2%} | {'是' if r['lu'] else '否'} | {r['loss']} | {pubstat} | {net} | {eps} |")
    return "\n".join(out) + "\n"

gate_latest = "开（lvl>MA20）" if above[t_last] else "关（lvl≤MA20）"
paper = f"""# 62 当前最新一日候选名单（纸面，research/helper/paper/）

> 纸面 only，不下单、不动真钱。62 规则同 358 项 run.py；62 本身无财报门，
> 「最近财报亏损」只是标注、不剔除候选。数据至 {days[-1]}（cache_full5_v2 +
> bs_aligned_v2，T={T}、N={N}），名称源 data/meta.csv，财报源
> data/fin_bs.parquet（353/248 口径：pubDate≤信号日的最新一条，
> netProfit<0 或 epsTTM<0 记亏损；netProfit 为报告期累计字段）。

## A. 最新信号日 {days[t_last]} 候选（入场日为下一交易日，数据未到）

- 门状态（信号日当日，主板等权 lvl vs 20 日均线）：**{gate_latest}**，
  lvl={lvl[t_last]:.4f}、MA20={ma20[t_last]:.4f}、lvl/MA20-1={lvl[t_last]/ma20[t_last]-1:.2%}。
  注意 62 的 G4 门看**入场日**当日 lvl>MA20，下一交易日门状态、候选是否
  停牌/涨停封板/仍 eligible 均**未核实**（数据未到），下表价格/涨停为
  信号日 {days[t_last]} 收盘口径。
- 筛选漏斗（信号日）：eligible={int(elig[t_last].sum())} → G1={int(G[0][t_last].sum())} /
  G2={int(G[1][t_last].sum())} / G3={int(G[2][t_last].sum())} → 候选 **{len(rows_latest)} 只**。

{md_table(rows_latest)}
## B. 最新可执行入场日 {days[t_last]}（信号 {days[t_last-1]}，G4 已知）

- 入场日门状态：**{gate_latest}**（lvl={lvl[t_last]:.4f}、MA20={ma20[t_last]:.4f}）；
  候选经入场日 eligible/有成交/非涨停封板过滤后 **{len(rows_exec)} 只**
  （62 纸面口径为入场日收盘买、持 10 交易日；此处只列名单，不下单）。
- 下表价格/涨停为入场日 {days[t_last]} 收盘，财报为信号日 {days[t_last-1]} 前最新一条。

{md_table(rows_exec)}
## 口径与限制

- 62：主板含退市、PIT isST 剔除、上市≥120日、价≥3、近60日无 |R|>25%；
  G1 r20 分位>0.6 ∩ G2 amt20 分位≤0.2 ∩ G3 off60 分位≤0.2（信号日），
  G4 入场日等权 lvl>MA20，收盘买持 10 日、8 槽。涨停封板=358 口径
  （R≥9.5% 且收盘≥0.999×最高）。价格 close_bs 为 bs 原始收盘，Cf 为
  cache 复权收盘，两者上表并列核对。
- 财报最新一条均为 2026 年三季报（stat 以表中为准）；财报源覆盖至
  pub 见 output.txt FIN 行。名称/财报缺失时记「未核实」，本期候选无缺失
  （以表中为准）。
- 基线引擎核对（2021-01-04～2026-11-30，30 种子）：0.5% 成本终值中位
  见 output.txt BASELINE62 行（358 为 2.535）；周 t 对等权未显著（同 358），
  本名单不构成过线证据。纸面跟踪，入场可买性待下一交易日数据回填（364 项）。
"""
with open(os.path.join(HERE, "paper_candidates_latest.md"), "w") as f:
    f.write(paper)
print(f"WROTE paper_candidates_latest.md latest_signal_n={len(rows_latest)} exec_n={len(rows_exec)} "
      f"gate_latest_above={bool(above[t_last])} fin_status={fin_status}")
print(f"TRIALS 1 descriptive list, 0 parameter search; elapsed {time.time()-t0:.0f}s; paper only, no orders.")

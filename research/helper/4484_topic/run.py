#!/usr/bin/env python3
"""4484 行业中性化后候选是否仍成立 (62爆发日变体 + 548季报epsTTM负转正x低位冷票).
机制一句: 若候选收益主要来自某几个行业的beta/景气周期, 行业中性化(同行业内选股或行业等权对冲)后
 应大幅缩水; 若中性化后仍成立, 才说明是跨行业的个股层面效应而非行业押注.
前置审计: 先查本地三源有无point-in-time行业字段(申万一级等). 4403结论为无, 本项复核.
 若确无: 如实HOLD/未核实, 不回填当前行业分类(退市股缺失=幸存者偏差, 行业变更/当前分类
 回填历史=前视偏差), 不做伪中性化. 替代描述仅报候选按代码段/交易所的分布集中度,
 明确标注非行业中性化(代码段与行业弱相关, 不能替代).
基线assert复现4480: 62扣0.5%终值中位2.7307, 548=1.9259, 不符停. formal_pass=0.
复跑: python3 run.py > output.txt (只读 ~/workspace/18w-work 本地面板+fin_bs+meta, data-3y表头)
"""
import pathlib, datetime, warnings, bisect, gzip, collections
import numpy as np, pandas as pd
from numpy.lib.stride_tricks import sliding_window_view as sw
W = pathlib.Path.home() / "workspace"

# ---------- 字段审计: 本地三源 + meta + data-3y ----------
IND_KEYS = ("industry", "sector", "申万", "行业", "sw1", "sw_l1", "citic", "中信")
def audit_npz(p):
    d = np.load(W / p, allow_pickle=True); ks = list(d.files)
    hit = [k for k in ks if any(x in k.lower() for x in IND_KEYS)]
    print(f"FIELD_AUDIT {p} keys={','.join(ks)} industry_like={hit if hit else 'NONE'}")
    return ks, hit
def audit_header(p, gz=False):
    f = gzip.open(W / p, "rt") if gz else open(W / p)
    hdr = f.readline().strip(); f.close()
    hit = [c for c in hdr.split(",") if any(x in c.lower() for x in IND_KEYS)]
    print(f"FIELD_AUDIT {p} header={hdr} industry_like={hit if hit else 'NONE'}")
    return hit
def audit_parquet_footer(p):
    b = open(W / p, "rb").read()
    hit = [k for k in ("industry", "sector", "申万", "行业") if k.encode() in b]
    print(f"FIELD_AUDIT {p} bytes={len(b)} industry_keyword_in_file={hit if hit else 'NONE'}")
    return hit
hits = []
hits += audit_npz("18w-work/data/cache_full5_v2.npz")[1]
hits += audit_npz("18w-work/bs_aligned_v2.npz")[1]
hits += audit_header("18w-work/data/fin_bs.csv.gz", gz=True)
hits += audit_header("18w-work/data/meta.csv")
hits += audit_parquet_footer("18w-work/data/daily_bs.parquet")
hits += audit_parquet_footer("18w-work/data/fin_bs.parquet")
try:
    hits += audit_header("data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz", gz=True)
except Exception as ex:
    print(f"FIELD_AUDIT data-3y header unreadable: {ex}")
print(f"INDUSTRY_FIELD_VERDICT pit_industry_field={'FOUND:'+str(hits) if hits else 'NONE'} "
      f"note=4403_conclusion_rechecked; meta.csv_has_only_code_name_ipo_out_type_status; "
      f"no_PIT_industry_history_no_effective_date_no_delisted_industry")
assert not hits, "industry field appeared - redo as true neutralization, do not HOLD"
print("HOLD industry_neutralization=NOT_RUN reason=no_PIT_industry_field_local; "
      "backfilling_current_industry_rejected=survivorship+lookahead; "
      "substitute=code_prefix_exchange_concentration_ONLY_not_industry_neutralization")

# ---------- 面板与基线引擎 (同4480) ----------
d = np.load(W / "18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W / "18w-work/bs_aligned_v2.npz", allow_pickle=True)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
assert days == [str(x)[:10] for x in bs['days']] and syms == [str(s) for s in bs['syms']]
O, C, H, L, V = (d[k].astype(float).copy() for k in 'OCHLV')
ISST = bs['isST'].astype(float); T, N = C.shape
yrs = np.array([int(x[:4]) for x in days])
print(f"DATA panel T={T} N={N} {days[0]}..{days[-1]} trials_new=0 "
      f"(industry neutralization HOLD, descriptive concentration only, no new rule)")
main = np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:] / Cf[:-1] - 1; R[~np.isfinite(R)] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
luS = traded & (R >= 0.095) & (Cf >= Hf * 0.999); dnS = traded & (R <= -0.095) & (Cf <= Lf * 1.001)
nhist = np.cumsum(traded, 0); P = np.cumprod(1 + Rc, axis=0)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:] - cs[:-w]; return out
bad60 = rsum(bad, 61); AMT = np.where(traded, Cf * np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20) / 20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:] / Cf[:-20] - 1
hi60 = np.full_like(C, np.nan)
with warnings.catch_warnings():
    warnings.simplefilter("ignore"); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf / hi60 - 1
s = days.index(next(x for x in days if x >= '2021-01-04')); e = max(i for i, x in enumerate(days) if x <= '2026-11-30')
print(f"WINDOW {days[s]}..{days[e]} days={e-s+1} universe=mainboard PIT_isST<0.5 incl_delisted_in_panel")
def tstat(x):
    x = np.asarray(x, float); x = x[np.isfinite(x)]
    return float(x.mean() / (x.std(ddof=1) / np.sqrt(len(x)))) if len(x) > 2 and x.std(ddof=1) > 0 else float('nan')
PREFIX = [x[2:5] for x in syms]; EXCH = [x[:2] for x in syms]
def conc(label, idx_list, uni_idx):
    """idx_list: candidate stock indices (with repeats); uni_idx: universe indices for control share."""
    c = collections.Counter(PREFIX[i] for i in idx_list); tot = sum(c.values())
    cu = collections.Counter(PREFIX[i] for i in uni_idx); totu = sum(cu.values())
    shares = {k: c.get(k, 0) / tot for k in sorted(cu)}
    hhi = sum(v * v for v in shares.values())
    hhi_u = sum((v / totu) ** 2 for v in cu.values())
    ce = collections.Counter(EXCH[i] for i in idx_list)
    print(f"CONC {label} n={tot} uniq_stocks={len(set(idx_list))} prefix_shares=" +
          ",".join(f"{k}:{shares[k]:.4f}(uni{cu[k]/totu:.4f})" for k in sorted(shares)) +
          f" HHI_prefix={hhi:.4f} HHI_universe={hhi_u:.4f} max_prefix_share={max(shares.values()):.4f} "
          f"sh_share={ce.get('sh',0)/tot:.4f} sz_share={ce.get('sz',0)/tot:.4f} "
          f"note=code_prefix_exchange_ONLY_not_industry")
    return shares
uni_main = [i for i in range(N) if main[i]]
print(f"UNIVERSE mainboard_stocks={len(uni_main)} panel_stocks={N}")

# ---------- 62 ----------
def pct_mats(price_floor=3.0):
    elig = main & traded & (nhist >= 120) & (Cf >= price_floor) & (ISST < 0.5) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
    def pct(x):
        Pp = np.full_like(x, np.nan)
        for t in range(T):
            ii = np.where(elig[t])[0]
            if len(ii) < 300: continue
            o = np.argsort(np.argsort(x[t, ii])); Pp[t, ii] = (o + 0.5) / len(ii)
        return Pp
    return elig, pct(r20), pct(amt20), pct(off60)
elig, pr, pa, po = pct_mats()
mask = elig & (pr > 0.6) & (pa <= 0.2) & (po <= 0.2)
cv = {}
for t in range(s, e):
    if int(mask[t-1].sum()) > 20: continue
    ii = np.where(mask[t-1] & traded[t] & elig[t] & ~luS[t])[0]
    if len(ii): cv[t] = ii
cand62 = [int(i) for v in cv.values() for i in v]
print(f"CAND62 total={len(cand62)} cand_days={len(cv)}")
conc("62_candidates", cand62, uni_main)
for y0, y1 in [(2021, 2023), (2024, 2026)] + [(y, y) for y in range(2021, 2027)]:
    sub = [int(i) for t, v in cv.items() if y0 <= yrs[t] <= y1 for i in v]
    if sub: conc(f"62_candidates_{y0}-{y1}", sub, uni_main)
def run62(seed, cost):
    rng = np.random.default_rng(seed); K = 8
    cap = np.full(K, 1.0 / K); hold_i = np.full(K, -1); ent = np.zeros(K, int); exd = np.zeros(K, int)
    eq = np.zeros(e - s + 1); legs = []
    for t in range(s, e + 1):
        for j in range(K):
            i = hold_i[j]
            if i >= 0 and t >= exd[j] and ((traded[t, i] and not dnS[t, i]) or t == e):
                f = float(P[t, i] / P[ent[j], i] - cost); cap[j] *= f; legs.append((int(ent[j]), t, int(i), f)); hold_i[j] = -1
        if t < e and t in cv:
            free = [j for j in range(K) if hold_i[j] < 0]; held = set(h for h in hold_i if h >= 0)
            cl = [i for i in cv[t] if i not in held]
            if free and cl:
                pick = list(rng.choice(cl, len(free), replace=False)) if len(cl) > len(free) else cl
                for j, i in zip(free, pick): hold_i[j] = int(i); ent[j] = t; exd[j] = t + 10
        v = cap.copy()
        for j in range(K):
            if hold_i[j] >= 0: v[j] = cap[j] * P[t, hold_i[j]] / P[ent[j], hold_i[j]]
        eq[t - s] = v.sum()
    return eq, legs
runs62 = {cost: [run62(sd, cost) for sd in range(30)] for cost in (0.0025, 0.005, 0.01)}
eqs62 = np.array([x[0] for x in runs62[0.005]])
base62 = float(np.median(eqs62[:, -1]))
assert abs(base62 - 2.7307) < 0.00005, f"62 replica failed {base62}"
print(f"REPLICA_OK 62 baseline={base62:.4f} term_c025={np.median([x[0][-1] for x in runs62[0.0025]]):.4f} "
      f"term_c10={np.median([x[0][-1] for x in runs62[0.01]]):.4f}")
legs62 = [lg for _, lgs in runs62[0.005] for lg in lgs]
conc("62_legs_pooled30seeds", [lg[2] for lg in legs62], uni_main)
for ex in ("sh", "sz"):
    f = np.array([lg[3] for lg in legs62 if EXCH[lg[2]] == ex])
    print(f"LEGS62 {ex} legs={len(f)} share={len(f)/len(legs62):.4f} leg_factor_mean={f.mean():.4f} "
          f"leg_factor_med={np.median(f):.4f} win_rate={(f>1).mean():.4f} mean_net_ret={f.mean()-1:.4f} "
          f"note=exchange_split_descriptive_not_neutralized")
med = np.median(eqs62, axis=0); wk = {}
for k, t in enumerate(range(s, e + 1)):
    wk[datetime.date.fromisoformat(days[t]).isocalendar()[:2]] = med[k]
vals = np.array(list(wk.values())); wret = np.diff(np.log(vals))
print(f"WEEK62 all week_t={tstat(wret):.3f} nweeks={len(wret)}")
dd62 = float(np.median([np.min(q / np.maximum.accumulate(q) - 1) for q in eqs62]))
print(f"BASE62 term_c05={base62:.4f} p10={np.percentile(eqs62[:,-1],10):.4f} p90={np.percentile(eqs62[:,-1],90):.4f} dd_med={dd62:.4f}")

# ---------- 548 ----------
fin = pd.read_csv(W / "18w-work/data/fin_bs.csv.gz", dtype={'code': str})
fin = fin.dropna(subset=['epsTTM', 'pubDate', 'statDate'])
fin['statDate'] = pd.to_datetime(fin.statDate); fin['pubDate'] = pd.to_datetime(fin.pubDate)
fin = fin.sort_values(['code', 'statDate', 'pubDate']).drop_duplicates(subset=['code', 'statDate'], keep='first')
fin['eps_prev'] = fin.groupby('code').epsTTM.shift(1)
m = fin[(fin.statDate.dt.month.isin([3, 6, 9])) & (fin.epsTTM > 0) & (fin.eps_prev < 0)].copy()
m['code6'] = m.code.str[-6:]; m['pub'] = m.pubDate.dt.strftime('%Y-%m-%d')
allr = m[['code6', 'pub']].sort_values(['code6', 'pub'])
code_idx = {}
for i, sym in enumerate(syms): code_idx.setdefault(sym[-6:], i)
pos60 = np.full((T, N), np.nan)
for j0 in range(0, N, 512):
    w = sw(C[:, j0:j0+512], 60, axis=0)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore"); mn = np.nanmin(w, axis=2); mx = np.nanmax(w, axis=2)
    pos60[59:, j0:j0+512] = np.where(mx > mn, (C[59:, j0:j0+512] - mn) / np.where(mx > mn, mx - mn, np.nan), np.nan)
sell = np.isfinite(C) & (R > -0.095); jdx = np.arange(N)
_next = np.full((T, N), T - 1, dtype=np.int32); _nxt = np.full(N, T - 1, dtype=np.int32)
for _t in range(T - 1, -1, -1):
    _nxt = np.where(sell[_t], _t, _nxt); _next[_t] = _nxt
CAP = 10000.0; keep = []; last = {}
for c, sd in zip(allr.code6, allr.pub):
    dd = datetime.date.fromisoformat(sd)
    if c not in last or (dd - last[c]).days > 180: keep.append((c, sd)); last[c] = dd
sig = np.zeros((T, N), bool)
for code, sd in keep:
    bi = bisect.bisect_right(days, sd)
    if bi < T and code in code_idx: sig[bi, code_idx[code]] = True
sig[:s] = False; sig[e+1:] = False
low = np.zeros((T, N), bool); low[61:] = (pos60[60:-1] <= 0.40) & (Cf[60:-1] / Cf[40:-21] - 1 <= 0)
sig = sig & low
by = {}
for t in range(s, e + 1):
    if not sig[t].any(): continue
    ex_tgt = t + 5 - 1
    if ex_tgt >= T: continue
    ex_all = np.minimum(_next[min(ex_tgt, T - 1), jdx], min(ex_tgt + 60, T - 1))
    ok = (ex_all < T) & np.isfinite(C[ex_all, jdx]) & (R[ex_all, jdx] > -0.095)
    lst = []
    for i in np.where(sig[t])[0]:
        o = O[t, i]
        if not np.isfinite(o) or o <= 0 or ISST[t, i] >= 0.5 or Cf[t-1, i] < 3.0 or o >= 1.095 * Cf[t-1, i] or not ok[i]: continue
        sh = int(CAP // (o * 100)) * 100
        if sh <= 0: continue
        lst.append(dict(en=t, ex=int(ex_all[i]), i=int(i), f=float(sh * o / CAP),
                        r=float(C[ex_all[i], i] / o - 1), yr=int(yrs[t]), date=days[t]))
    if lst: by[t] = lst
ev = [x for v in by.values() for x in v]
print(f"EVENTS548 total={len(ev)} days={len(by)}")
conc("548_events", [x['i'] for x in ev], uni_main)
for y0, y1 in [(2021, 2023), (2024, 2026)] + [(y, y) for y in range(2021, 2027)]:
    sub = [x['i'] for x in ev if y0 <= x['yr'] <= y1]
    if sub: conc(f"548_events_{y0}-{y1}", sub, uni_main)
def basket548(seed, cost):
    rng = np.random.default_rng(seed); taken = []; free = -1; cap = 1.0
    for t in sorted(by):
        if t <= free: continue
        tr = by[t][int(rng.integers(len(by[t])))]; taken.append(tr); free = tr['ex']; cap *= 1 + tr['f'] * (tr['r'] - cost)
    return cap, taken
runs548 = {cost: [basket548(sd, cost) for sd in range(30)] for cost in (0.0025, 0.005, 0.01)}
base548 = float(np.median([x[0] for x in runs548[0.005]]))
assert abs(base548 - 1.9259) < 0.00005, f"548 replica failed {base548}"
print(f"REPLICA_OK 548 baseline={base548:.4f} term_c025={np.median([x[0] for x in runs548[0.0025]]):.4f} "
      f"term_c10={np.median([x[0] for x in runs548[0.01]]):.4f}")
for ex in ("sh", "sz"):
    sub = [x for x in ev if EXCH[x['i']] == ex]
    net = np.array([x['r'] - 0.005 for x in sub])
    print(f"EV548 {ex} events={len(sub)} share={len(sub)/len(ev):.4f} mean_net_ret={net.mean():.4f} "
          f"med_net_ret={np.median(net):.4f} win_rate={(net>0).mean():.4f} "
          f"note=exchange_split_descriptive_not_neutralized")
wk548 = {}
for x in ev: wk548.setdefault(datetime.date.fromisoformat(x['date']).isocalendar()[:2], []).append(x['r'] - 0.005)
print(f"WEEK548 all week_t={tstat([np.mean(v) for v in wk548.values()]):.3f} nweeks={len(wk548)}")
terms548 = np.array([x[0] for x in runs548[0.005]])
dds = []
for _, tr in runs548[0.005]:
    eq = np.cumprod([1] + [1 + x['f'] * (x['r'] - 0.005) for x in tr])
    dds.append(np.min(eq / np.maximum.accumulate(eq) - 1))
print(f"BASE548 term_c05={base548:.4f} p10={np.percentile(terms548,10):.4f} p90={np.percentile(terms548,90):.4f} "
      f"dd_med={float(np.median(dds)):.4f} trades_med={int(np.median([len(x[1]) for x in runs548[0.005]]))}")
print("NEUTRALIZED_RESULT industry_neutralized_terminal=未核实(HOLD) "
      "required_to_unblock=PIT_industry_history_with_effective_dates_incl_delisted(e.g.申万一级变更史) "
      "then_rerun_same_frozen_rules_within_industry_or_industry_demeaned")
print("formal_pass=0 (industry neutralization HOLD for missing PIT industry field; "
      "code-prefix/exchange concentration is descriptive substitute only, frozen paper-only candidates unchanged)")

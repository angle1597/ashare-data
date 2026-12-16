#!/usr/bin/env python3
"""5293 62候选收缩288个构成(续5288): 年份/行业/后续收益构成, 只审计不改冻结.
5288口径复刻: 62 elig/mask 在 Cf>=3(冻结,粗复权价) vs NOMf>=3(名义价反事实,
 分位宇宙随之重算)下, 信号窗 sl=[s0-1,e0-1) (entry s0..e0-1):
 冻结候选8423, 名义8711, 共同8264, cand_nom_only=447, cand_adj_only=159,
 净差447-159=288. 注意288不是一个集合: 本项两边差异候选分别拆, 净额=两边相减.
拆分: 信号年 / 行业(5279/5286源: 本地申万一级F004V静态最新VARYDATE映射,
 非PIT未核实, 缺失标UNMAPPED) / 机制(elig新增格 vs 分位宇宙重算) / 爆发日与
 入场可行性 / 后续收益.
后续收益口径(沿62冻结): 信号日s, T+1即entry=s+1收盘买, 持10日, exit=首个
 u>=entry+10 且 u<=e0(2026-11-30) 的成交且非跌停封板(dnS)日, 无则强制e0
 (截断标记); r10=P[exit]/P[entry]-1, P=cumprod(1+Rc), Rc为Cf日收益且
 |R|>25%置0(5279引擎同). 两层: (a)全部差异候选的假设r10(不论爆发/入场可行,
 入场日未成交时P为前填价, 明示计数); (b)可进槽子集=非爆发日(本口径候选<=20)
 且入场日 traded & ~luS & 本口径elig(entry) 的候选r10(仍非成交: 8槽随机选股
 未模拟, 不跑反事实终值). 共同候选8264同法作参照.
不改冻结、不立过滤、不选优、不报过线; formal_pass=0.
依赖 ~/workspace/18w-work/data/cache_full5_v2.npz + bs_aligned_v2.npz + 5279行业源."""
import os, csv, glob, json
from collections import Counter, defaultdict
import numpy as np

W = os.path.expanduser("~/workspace/18w-work"); WS = os.path.expanduser("~/workspace")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); NOM = bs["close_bs"].astype(float)
T, N = C.shape
main = np.array([s[-6:][:3] in ("600", "601", "603", "605", "000", "001", "002", "003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy(); NOMf = NOM.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
    NOMf[t] = np.where(np.isfinite(NOMf[t]), NOMf[t], NOMf[t-1])
s0 = days.index(next(x for x in days if x >= "2021-01-04"))
e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"panel T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} window={days[s0]}..{days[e0]}")

# ---------- 62 elig/mask: 5288 verbatim ----------
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1]-1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25; Rc = np.where(bad, 0.0, R)
def rsum(x, w):
    cs = np.cumsum(x, 0, dtype=float); out = cs.copy(); out[w:] = cs[w:]-cs[:-w]; return out
bad60 = rsum(bad, 61); AMT = np.where(traded, Cf*np.nan_to_num(V), 0.0); amt20 = rsum(AMT, 20)/20
r20 = np.full_like(C, np.nan); r20[20:] = Cf[20:]/Cf[:-20]-1
from numpy.lib.stride_tricks import sliding_window_view as sw
Hf = np.where(np.isfinite(H), H, Cf); Lf = np.where(np.isfinite(L), L, Cf)
hi60 = np.full_like(C, np.nan); hi60[59:] = np.nanmax(sw(Hf, 60, axis=0), axis=2)
off60 = Cf/hi60-1; nhist = np.cumsum(traded, 0)
luS = traded & (R >= 0.095) & (Cf >= Hf*0.999)
dnS = traded & (R <= -0.095) & (Cf <= Lf*1.001)
base = main & traded & (nhist >= 120) & (~ISST) & (bad60 == 0) & np.isfinite(r20) & np.isfinite(off60) & (amt20 > 0)
elig_adj = base & (Cf >= 3)
elig_nom = base & (NOMf >= 3)
def pct(x, elig):
    Pp = np.full_like(x, np.nan)
    for t in range(T):
        idx = np.where(elig[t])[0]
        if len(idx) < 300: continue
        o = np.argsort(np.argsort(x[t, idx])); Pp[t, idx] = (o+0.5)/len(idx)
    return Pp
def mask_of(elig):
    return elig & (pct(r20, elig) > 0.6) & (pct(amt20, elig) <= 0.2) & (pct(off60, elig) <= 0.2)
mask_adj, mask_nom = mask_of(elig_adj), mask_of(elig_nom)
sl = slice(s0-1, e0-1)  # signal days; entry = signal+1 in [s0, e0-1]
P = np.cumprod(1+Rc, axis=0)

# ---------- industry map: 5279/5286 recipe verbatim ----------
def load_sw(path, f004="F004V"):
    return [{"code": r["code"], "VARYDATE": r["VARYDATE"], "F004V": r[f004]}
            for r in csv.DictReader(open(path, encoding="utf-8"))]
sw_sources = []
_cache = json.load(open(f"{WS}/goals/goal-4/hidden_files/helper-1327/2565_topic/fetch_cache.json"))
sw_sources.append(("pilot2565_cache", [{"code": c, "VARYDATE": r.get("VARYDATE", ""),
                                        "F004V": r.get("F004V", "")}
                                       for c, v in sorted(_cache.items())
                                       for r in v.get("sw_rows") or []]))
sw_sources.append(("batch2_2582", load_sw(
    f"{WS}/goals/goal-4/hidden_files/helper-1337/2582_topic/sw_rows_2582.csv")))
_local = sorted(glob.glob(f"{WS}/helper*/sw_rows_*.csv") +
                glob.glob(f"{WS}/helper*/out/sw_rows_*.csv"))
for _f in _local: sw_sources.append((os.path.basename(_f), load_sw(_f)))
for _n, _rel in [(1560, "goals/goal-4/hidden_files/helper-1157-1213/1560_task/sw_rows_1560.csv"),
                 (1565, "goals/goal-4/hidden_files/helper-1217-1213/1565_task/sw_rows_1565.csv")]:
    sw_sources.append((f"done600_{_n}", load_sw(f"{WS}/{_rel}", "F004V_menlei")))
sw_rows_by_code = defaultdict(list); _seen = set()
for _label, _rows in sw_sources:
    _seen |= set(r["code"] for r in _rows)
    for r in _rows:
        if r["F004V"]: sw_rows_by_code[r["code"]].append(r)
ind_of_code = {c: sorted(rs, key=lambda r: r["VARYDATE"])[-1]["F004V"]
               for c, rs in sw_rows_by_code.items()}
multi = sum(1 for rs in sw_rows_by_code.values() if len(set(r["F004V"] for r in rs)) > 1)
ind = np.array([ind_of_code.get(s[-6:], "UNMAPPED") for s in syms])
print(f"SW sources={len(sw_sources)} union_codes={len(_seen)} industries={len(set(ind_of_code.values()))} "
      f"multi_F004V_codes={multi} panel_mapped={int((ind!='UNMAPPED').sum())}/{N} "
      f"rate={(ind!='UNMAPPED').mean():.4f} (static latest-VARYDATE SW L1 F004V, not PIT UNVERIFIED)")

# ---------- candidate sets + reconciliation vs 5288 ----------
ma, mn = mask_adj[sl], mask_nom[sl]
ea, en = elig_adj[sl], elig_nom[sl]
sig_idx = np.arange(s0-1, e0-1)  # absolute signal-day indices
burst_adj_day = ma.sum(1) > 20; burst_nom_day = mn.sum(1) > 20
def entry_set(mask, elig, burst_day):
    """non-burst candidates passing entry-day traded & ~luS & elig(entry); signal-window coords"""
    out = np.zeros_like(mask)
    for k, s in enumerate(sig_idx):
        if burst_day[k]: continue
        t = s+1
        out[k] = mask[k] & traded[t] & ~luS[t] & elig[t]
    return out
entry_adj = entry_set(ma, elig_adj, burst_adj_day)
entry_nom = entry_set(mn, elig_nom, burst_nom_day)
sets = {
    "both_common": ma & mn,
    "nom_only": mn & ~ma,
    "adj_only": ma & ~mn,
    "entry_nom_only": entry_nom & ~entry_adj,
    "entry_adj_only": entry_adj & ~entry_nom,
    "entry_both": entry_adj & entry_nom,
}
print(f"[62 frozen adj] elig={int(ea.sum())} cand={int(ma.sum())} burst={int(burst_adj_day.sum())}/{len(sig_idx)} "
      f"cand_nonburst={int(ma[~burst_adj_day].sum())} entry_elig={int(entry_adj.sum())}")
print(f"[62 nominal] elig={int(en.sum())} cand={int(mn.sum())} burst={int(burst_nom_day.sum())}/{len(sig_idx)} "
      f"cand_nonburst={int(mn[~burst_nom_day].sum())} entry_elig={int(entry_nom.sum())}")
print(f"[DIFF] elig_nom_only={int((en & ~ea).sum())} elig_adj_only={int((ea & ~en).sum())} "
      f"cand_both={int(sets['both_common'].sum())} cand_nom_only={int(sets['nom_only'].sum())} "
      f"cand_adj_only={int(sets['adj_only'].sum())} net={int(sets['nom_only'].sum()-sets['adj_only'].sum())} "
      f"entry_both={int(sets['entry_both'].sum())} entry_nom_only={int(sets['entry_nom_only'].sum())} "
      f"entry_adj_only={int(sets['entry_adj_only'].sum())} "
      f"entry_net={int(sets['entry_nom_only'].sum()-sets['entry_adj_only'].sum())}")
assert int(ma.sum()) == 8423 and int(mn.sum()) == 8711
assert int(sets['both_common'].sum()) == 8264
assert int(sets['nom_only'].sum()) == 447 and int(sets['adj_only'].sum()) == 159
assert int(sets['nom_only'].sum() - sets['adj_only'].sum()) == 288
assert int((en & ~ea).sum()) == 12684 and int((ea & ~en).sum()) == 0
assert int(burst_adj_day.sum()) == 42 and int(burst_nom_day.sum()) == 44
assert int(entry_adj.sum()) == 6258 and int(entry_nom.sum()) == 6443
assert int((ind != 'UNMAPPED').sum()) == 2951
print("RECONCILE 5288 OK: cand 8423/8711 both=8264 nom_only=447 adj_only=159 net=288 "
      "elig_diff=+12684/0 burst=42/44 entry=6258/6443")

# ---------- per-candidate records with forward return ----------
def exit_day(entry, i):
    tgt = entry + 10
    for u in range(tgt, e0+1):
        if traded[u, i] and not dnS[u, i]:
            return u, u - tgt, False
    return e0, 0, True  # forced at window end (truncated if tgt>e0)

def records(cellmask, own_mask, own_elig, own_burst):
    recs = []
    ks, is_ = np.where(cellmask)
    for k, i in zip(ks, is_):
        s = int(sig_idx[k]); t = s + 1
        ex, defer, trunc = exit_day(t, int(i))
        recs.append(dict(k=int(k), s=s, t=t, i=int(i), yr=int(days[s][:4]),
                         ind=str(ind[i]), sym=syms[i],
                         elig_new=bool(en[k, i] and not ea[k, i]),
                         elig_both=bool(ea[k, i] and en[k, i]),
                         burst_own=bool(own_burst[k]),
                         entry_ok=bool(traded[t, i] and not luS[t, i] and own_elig[t, i]),
                         entry_traded=bool(traded[t, i]),
                         cf=float(Cf[s, i]), nom=float(NOMf[s, i]),
                         r10=float(P[ex, i]/P[t, i]-1), hold=int(ex-t),
                         defer=int(defer), trunc=bool(trunc), ex=ex))
    return recs

rec = {
    "nom_only": records(sets["nom_only"], mn, elig_nom, burst_nom_day),
    "adj_only": records(sets["adj_only"], ma, elig_adj, burst_adj_day),
    "both_common": records(sets["both_common"], ma, elig_adj, burst_adj_day),
    "entry_nom_only": records(sets["entry_nom_only"], mn, elig_nom, burst_nom_day),
    "entry_adj_only": records(sets["entry_adj_only"], ma, elig_adj, burst_adj_day),
}

def rstats(rs):
    if not rs: return "n=0"
    r = np.array([x["r10"] for x in rs])
    return (f"n={len(r)} mean={r.mean():+.4f} med={np.median(r):+.4f} "
            f"p10={np.percentile(r,10):+.4f} p90={np.percentile(r,90):+.4f} "
            f"share>0={(r>0).mean():.4f} share>=+50%={(r>=0.5).mean():.4f} "
            f"share<=-20%={(r<=-0.2).mean():.4f} sum_r={r.sum():+.4f} "
            f"mean_net@0.5%={r.mean()-0.005:+.4f}")

for name in ["nom_only", "adj_only", "both_common", "entry_nom_only", "entry_adj_only"]:
    rs = rec[name]
    print(f"[SET {name}] {rstats(rs)} stocks={len(set(x['i'] for x in rs))} "
          f"sig_days={len(set(x['s'] for x in rs))} elig_new={sum(x['elig_new'] for x in rs)} "
          f"elig_both={sum(x['elig_both'] for x in rs)} burst_own={sum(x['burst_own'] for x in rs)} "
          f"entry_ok={sum(x['entry_ok'] for x in rs)} entry_not_traded={sum(not x['entry_traded'] for x in rs)} "
          f"exit_defer>0={sum(x['defer']>0 for x in rs)} exit_trunc={sum(x['trunc'] for x in rs)} "
          f"hold_med={np.median([x['hold'] for x in rs]):.0f} "
          f"Cf_sig_med={np.median([x['cf'] for x in rs]):.4f} NOMf_sig_med={np.median([x['nom'] for x in rs]):.4f} "
          f"UNMAPPED={sum(x['ind']=='UNMAPPED' for x in rs)}")
# enterable (non-burst & entry_ok) subsets of the two diff sides, own-universe definition
for name in ["nom_only", "adj_only"]:
    sub = [x for x in rec[name] if not x["burst_own"] and x["entry_ok"]]
    print(f"[ENTERABLE {name}] {rstats(sub)} (non-burst own + entry_ok own; not 8-slot trades)")
sub_n = [x for x in rec["nom_only"] if not x["burst_own"] and x["entry_ok"]]
sub_a = [x for x in rec["adj_only"] if not x["burst_own"] and x["entry_ok"]]
print(f"[NET enterable] n_net={len(sub_n)-len(sub_a)} sum_r_net={sum(x['r10'] for x in sub_n)-sum(x['r10'] for x in sub_a):+.4f} "
      f"(candidate-pool arithmetic only, NOT terminal/portfolio effect)")
print(f"[NET all-cand] n_net=288 sum_r_net={sum(x['r10'] for x in rec['nom_only'])-sum(x['r10'] for x in rec['adj_only']):+.4f} "
      f"mean_diff={np.mean([x['r10'] for x in rec['nom_only']])-np.mean([x['r10'] for x in rec['adj_only']]):+.4f}")

# mechanism split within nom_only
for lab, f in [("elig_new(Cf<3<=NOMf)", lambda x: x["elig_new"]),
               ("pct_universe(elig_both)", lambda x: x["elig_both"])]:
    print(f"[nom_only mechanism {lab}] {rstats([x for x in rec['nom_only'] if f(x)])}")
print(f"[adj_only mechanism elig_both(pct squeeze)] {rstats([x for x in rec['adj_only'] if x['elig_both']])} "
      f"elig_new={sum(x['elig_new'] for x in rec['adj_only'])}")

# ---------- by signal year ----------
print("BY_YEAR signal_year: nom_only / adj_only / net / common-ref; r10 = hypothetical all-cand")
for y in range(2021, 2027):
    rn = [x for x in rec["nom_only"] if x["yr"] == y]
    ra = [x for x in rec["adj_only"] if x["yr"] == y]
    rc = [x for x in rec["both_common"] if x["yr"] == y]
    en_ = [x for x in sub_n if x["yr"] == y]; ea_ = [x for x in sub_a if x["yr"] == y]
    def mm(rs): return f"{np.mean([x['r10'] for x in rs]):+.4f}/{np.median([x['r10'] for x in rs]):+.4f}" if rs else "NA"
    print(f"YEAR {y} nom_only={len(rn)} adj_only={len(ra)} net={len(rn)-len(ra):+d} "
          f"nom_share={len(rn)/447:.4f} adj_share={len(ra)/159:.4f} common={len(rc)} "
          f"r10_mean/med nom={mm(rn)} adj={mm(ra)} common={mm(rc)} "
          f"burst_own nom={sum(x['burst_own'] for x in rn)} adj={sum(x['burst_own'] for x in ra)} "
          f"enterable nom={len(en_)} adj={len(ea_)} net={len(en_)-len(ea_):+d} "
          f"stocks nom={len(set(x['i'] for x in rn))} adj={len(set(x['i'] for x in ra))}")
for lab, yrs in [("2021-23", (2021, 2023)), ("2024-26", (2024, 2026))]:
    rn = [x for x in rec["nom_only"] if yrs[0] <= x["yr"] <= yrs[1]]
    ra = [x for x in rec["adj_only"] if yrs[0] <= x["yr"] <= yrs[1]]
    print(f"SEG {lab} nom_only={len(rn)} adj_only={len(ra)} net={len(rn)-len(ra):+d} "
          f"r10 nom {rstats(rn)} | adj {rstats(ra)}")

# ---------- by industry ----------
print("BY_INDUSTRY (static SW L1, UNMAPPED separate): sorted by nom_only+adj_only desc")
inds = sorted(set(x["ind"] for x in rec["nom_only"] + rec["adj_only"]),
              key=lambda g: -(sum(x["ind"] == g for x in rec["nom_only"]) +
                              sum(x["ind"] == g for x in rec["adj_only"])))
for g in inds:
    rn = [x for x in rec["nom_only"] if x["ind"] == g]
    ra = [x for x in rec["adj_only"] if x["ind"] == g]
    def mm(rs): return f"{np.mean([x['r10'] for x in rs]):+.4f}/{np.median([x['r10'] for x in rs]):+.4f}" if rs else "NA"
    print(f"IND {g} nom_only={len(rn)} ({len(rn)/447:.4f}) adj_only={len(ra)} ({len(ra)/159:.4f}) "
          f"net={len(rn)-len(ra):+d} stocks_nom={len(set(x['i'] for x in rn))} stocks_adj={len(set(x['i'] for x in ra))} "
          f"r10_mean/med nom={mm(rn)} adj={mm(ra)}")
for name in ["nom_only", "adj_only"]:
    ctr = Counter(x["ind"] for x in rec[name]); tot = len(rec[name])
    hhi = sum((v/tot)**2 for v in ctr.values())
    mapped = [(k, v) for k, v in ctr.most_common() if k != "UNMAPPED"]
    print(f"DIST {name} n={tot} n_ind_mapped={len(mapped)} unmapped={ctr.get('UNMAPPED',0)}({ctr.get('UNMAPPED',0)/tot:.4f}) "
          f"HHI={hhi:.4f} effN={1/hhi:.2f} top1={mapped[0][0]}={mapped[0][1]/tot:.4f}({mapped[0][1]}) "
          f"top3_share={sum(v for _, v in mapped[:3])/tot:.4f} " +
          " ".join(f"{k}={v}({v/tot:.3f})" for k, v in mapped[:5]))
    sctr = Counter(x["sym"] for x in rec[name])
    print(f"STOCKS {name} uniq={len(sctr)} top: " +
          " ".join(f"{k}({ind[syms.index(k)]})x{v}" for k, v in sctr.most_common(8)))

# burst-day detail: days where burst status flips
flip = [k for k in range(len(sig_idx)) if burst_adj_day[k] != burst_nom_day[k]]
print(f"BURST_FLIP days={len(flip)}: " + "; ".join(
    f"sig={days[sig_idx[k]]} adj_cand={int(ma[k].sum())} nom_cand={int(mn[k].sum())} "
    f"nom_only={int(sets['nom_only'][k].sum())} adj_only={int(sets['adj_only'][k].sum())}" for k in flip))
print(f"DIFF_ON_BURST nom_only_on_nom_burst={sum(x['burst_own'] for x in rec['nom_only'])} "
      f"adj_only_on_adj_burst={sum(x['burst_own'] for x in rec['adj_only'])} "
      f"nom_only_on_adj_burst={int(sets['nom_only'][burst_adj_day].sum())} "
      f"adj_only_on_nom_burst={int(sets['adj_only'][burst_nom_day].sum())}")

for name in ["nom_only", "adj_only"]:
    for lab, f in [("UNMAPPED", lambda x: x["ind"] == "UNMAPPED"),
                   ("MAPPED", lambda x: x["ind"] != "UNMAPPED")]:
        print(f"[SET {name} {lab}] {rstats([x for x in rec[name] if f(x)])}")
    bysym = defaultdict(list)
    for x in rec[name]: bysym[x["sym"]].append(x)
    top = sorted(bysym.items(), key=lambda kv: -len(kv[1]))[:8]
    print(f"TOPSTOCK {name} top3_share={sum(len(v) for _, v in top[:3])/len(rec[name]):.4f} " +
          "; ".join(f"{k}({v[0]['ind']}) n={len(v)} yrs={min(x['yr'] for x in v)}-{max(x['yr'] for x in v)} "
                    f"r10mean={np.mean([x['r10'] for x in v]):+.4f} r10med={np.median([x['r10'] for x in v]):+.4f} "
                    f"enterable={sum(not x['burst_own'] and x['entry_ok'] for x in v)}" for k, v in top))

print("NOTE net288 = 447-159 arithmetic, not a candidate set; r10 hypothetical/enterable-pool only,")
print("no 8-slot simulation, no counterfactual terminal, no filter proposed; industry static not PIT")
print("formal_pass=0 (composition audit only, freeze unchanged, no split-half, no pass report)")
print("rolling_OOS=UNVERIFIED(not run in this item; no true OOS, paper 0/30)")

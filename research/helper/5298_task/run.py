#!/usr/bin/env python3
"""5298 UNMAPPED行业映射缺口(续5293): 425个nom_only的映射缺失原因与映射率分年, 只审计.
5293对账: 面板映射2951/3446=0.8564, nom_only 447中UNMAPPED 425(18只股), nom_only共31只,
 top sz002898x100. 本项逐只核18只UNMAPPED股的缺失原因(只认本地源文件证据):
  (a)不在19份SW源任何一份 / (b)在源但F004V为空 / (c)代码格式(sh/sz前缀等)不匹配 /
  (d)退市/新股时点(面板首末成交日代理, 真退市未核实);
 并回溯19份源的抓取缓存fetch_cache.json/fetch_log(源文件同目录本地证据): 每只股的
 抓取尝试结果 ERR / http200 records=0 / http200有records但无申银万国标准行.
映射率分年: 面板全体(逐年成交股/成交格)与62候选池(冻结/名义/共同)、nom_only池
 (及adj_only对照)各自逐年映射率. UNMAPPED与复权价Cf<3(nom_only机制)的关联构成:
 股票级/格级(base格2x2)/候选级三层.
只审计不改冻结不立过滤; formal_pass=0.
依赖 ~/workspace/18w-work/data/cache_full5_v2.npz + bs_aligned_v2.npz + 5279行业源及抓取缓存."""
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
code6 = [s[-6:] for s in syms]
main = np.array([s[-6:][:3] in ("600", "601", "603", "605", "000", "001", "002", "003") for s in syms])
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy(); NOMf = NOM.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
    NOMf[t] = np.where(np.isfinite(NOMf[t]), NOMf[t], NOMf[t-1])
s0 = days.index(next(x for x in days if x >= "2021-01-04"))
e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"panel T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} window={days[s0]}..{days[e0]}")

# ---------- 62 elig/mask: 5293 verbatim ----------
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
sl = slice(s0-1, e0-1)  # signal days
sig_idx = np.arange(s0-1, e0-1)
sig_year = np.array([int(days[s][:4]) for s in sig_idx])

# ---------- industry map: 5279/5293 recipe verbatim, keep source detail ----------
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
ind = np.array([ind_of_code.get(c, "UNMAPPED") for c in code6])
mapped = ind != "UNMAPPED"
print(f"SW sources={len(sw_sources)} union_codes={len(_seen)} industries={len(set(ind_of_code.values()))} "
      f"multi_F004V_codes={multi} panel_mapped={int(mapped.sum())}/{N} "
      f"rate={mapped.mean():.4f} (static latest-VARYDATE SW L1 F004V, not PIT UNVERIFIED)")
assert int(mapped.sum()) == 2951 and len(_seen) == 2951

# ---------- reconcile 5293 candidate sets ----------
ma, mn = mask_adj[sl], mask_nom[sl]
ea, en = elig_adj[sl], elig_nom[sl]
nom_only = mn & ~ma; adj_only = ma & ~mn; both = ma & mn
assert int(ma.sum()) == 8423 and int(mn.sum()) == 8711 and int(both.sum()) == 8264
assert int(nom_only.sum()) == 447 and int(adj_only.sum()) == 159
nom_unm = nom_only & ~mapped[None, :]
assert int(nom_unm.sum()) == 425
nom_stocks = sorted(set(np.where(nom_only.any(0))[0].tolist()))
nom_unm_stocks = sorted(set(np.where(nom_unm.any(0))[0].tolist()))
top_sym, top_n = Counter(syms[i] for i in np.where(nom_only)[1]).most_common(1)[0]
print(f"RECONCILE 5293 OK: cand_adj=8423 cand_nom=8711 both=8264 nom_only=447 adj_only=159 "
      f"nom_only_UNMAPPED=425 nom_only_stocks={len(nom_stocks)} nom_unm_stocks={len(nom_unm_stocks)} "
      f"top={top_sym}x{top_n} panel_unmapped={int((~mapped).sum())}")
assert len(nom_stocks) == 31 and top_sym == "sz002898" and top_n == 100

# ---------- SW source-file audit: empty F004V / code format ----------
print("SW_SOURCE_AUDIT per source: rows/codes/empty_F004V/non6digit_codes/VARYDATE_range")
all_src_codes = set()
for label, rows in sw_sources:
    codes = [r["code"] for r in rows]; all_src_codes |= set(codes)
    non6 = [c for c in set(codes) if not (len(c) == 6 and c.isdigit())]
    vd = [r["VARYDATE"] for r in rows if r["VARYDATE"]]
    print(f"SRC {label} rows={len(rows)} codes={len(set(codes))} empty_F004V={sum(1 for r in rows if not r['F004V'])} "
          f"non6digit={len(non6)} vary={min(vd) if vd else 'NA'}..{max(vd) if vd else 'NA'}")
tot_rows = sum(len(r) for _, r in sw_sources)
tot_empty = sum(1 for _, rows in sw_sources for r in rows if not r["F004V"])
print(f"SRC_TOTAL sources={len(sw_sources)} rows={tot_rows} empty_F004V_rows={tot_empty} "
      f"union_codes={len(all_src_codes)} union_in_panel={len(all_src_codes & set(code6))} "
      f"union_not_in_panel={len(all_src_codes - set(code6))} "
      f"panel_not_in_any_source={len(set(code6) - all_src_codes)}")
# format variants of unmapped codes anywhere in source code sets?
def variants(sym, c):
    return [sym, sym.upper(), c + ".SZ", c + ".SH", c.lstrip("0"), "SZ" + c, "SH" + c]
var_hits = [(syms[i], v) for i in range(N) if not mapped[i]
            for v in variants(syms[i], code6[i]) if v in all_src_codes]
print(f"FORMAT_CHECK unmapped_panel={int((~mapped).sum())} variant_form_hits_in_sources={len(var_hits)} {var_hits[:5]}")

# ---------- fetch-cache audit (local evidence behind the 19 sources) ----------
cache_files = sorted(glob.glob(f"{WS}/helper*/fetch_cache.json") +
                     glob.glob(f"{WS}/helper*/out/fetch_cache.json") +
                     [f"{WS}/goals/goal-4/hidden_files/helper-1327/2565_topic/fetch_cache.json",
                      f"{WS}/goals/goal-4/hidden_files/helper-1337/2582_topic/fetch_cache.json"])
attempts = defaultdict(list)  # code -> [(label, outcome, records, standards)]
for fp in cache_files:
    lab = os.path.relpath(fp, WS)
    for c, v in json.load(open(fp)).items():
        if v.get("sw_rows"): oc = "SW_OK"
        elif v.get("http") == "ERR": oc = "ERR"
        elif v.get("http") == 200 and not v.get("records"): oc = "200_records0"
        elif v.get("http") == 200: oc = "200_noSWstd"
        else: oc = f"http{v.get('http')}"
        attempts[c].append((lab, oc, v.get("records"), tuple(sorted((v.get("standards") or {}).keys()))))
print(f"FETCH_CACHES files={len(cache_files)} union_keys={len(attempts)} "
      f"keys_in_panel={len(set(attempts) & set(code6))} keys_not_in_panel={len(set(attempts) - set(code6))}")
for n, rel in [(1560, "goals/goal-4/hidden_files/helper-1157-1213/1560_task/fetch_log_1560.csv"),
               (1565, "goals/goal-4/hidden_files/helper-1217-1213/1565_task/fetch_log_1565.csv")]:
    rows = list(csv.DictReader(open(f"{WS}/{rel}", encoding="utf-8")))
    ctr = Counter((r["http"], int(r["sw_rows"] or 0) > 0) for r in rows)
    print(f"FETCH_LOG done600_{n} rows={len(rows)} codes={len(set(r['code'] for r in rows))} "
          f"(http,sw>0)={dict(ctr)} codes_in_cache_keys={len(set(r['code'] for r in rows) & set(attempts))} "
          f"codes_mapped={sum(1 for c in set(r['code'] for r in rows) if c in ind_of_code)}")
def fetch_class(c):
    """best-evidence class for a code from caches; mapped handled separately"""
    ats = attempts.get(c, [])
    ocs = [a[1] for a in ats]
    if "SW_OK" in ocs: return "SW_OK_in_cache"
    if "200_noSWstd" in ocs: return "200_noSWstd"
    if "200_records0" in ocs: return "200_records0"
    if ocs: return "ERR_only"
    return "never_in_cache"
panel_class = Counter()
for i in range(N):
    panel_class["MAPPED" if mapped[i] else fetch_class(code6[i])] += 1
print(f"PANEL_CLASS {dict(panel_class)} sum={sum(panel_class.values())} (N={N})")
unm_codes = [code6[i] for i in range(N) if not mapped[i]]
print(f"UNMAPPED_CLASS {dict(Counter(fetch_class(c) for c in unm_codes))} "
      f"attempts_per_unmapped={dict(Counter(len(attempts.get(c, [])) for c in unm_codes))} "
      f"attempt_outcomes={dict(Counter(a[1] for c in unm_codes for a in attempts.get(c, [])))}")
old_sw = [c for c in unm_codes for a in attempts.get(c, []) if "申银万国行业分类标准(旧)" in a[3]]
print(f"UNMAPPED_with_old_SW_standard_only={sorted(set(old_sw))} "
      f"(standards present but no current-SW sw_rows; filter semantics UNVERIFIED)")

# ---------- the 18 UNMAPPED nom_only stocks, per-stock reason evidence ----------
print("NOM_ONLY_UNMAPPED_STOCKS (425 events): code n years per_year mech Cf/NOMf med, panel span, ST, Cf<3, fetch class")
reason_events = Counter(); reason_stocks = Counter()
for i in sorted(nom_unm_stocks, key=lambda i: -int(nom_unm[:, i].sum())):
    ks = np.where(nom_unm[:, i])[0]
    yrs = Counter(int(sig_year[k]) for k in ks)
    elig_new_n = int((nom_unm[:, i] & en[:, i] & ~ea[:, i]).sum())
    tr = np.where(traded[:, i])[0]
    sig_tr = traded[sl][:, i]
    cf_sig = Cf[sl][ks + (s0 - 1) - (s0 - 1), i] if False else Cf[sig_idx[ks], i]
    nom_sig = NOMf[sig_idx[ks], i]
    fc = fetch_class(code6[i])
    reason_events[fc] += len(ks); reason_stocks[fc] += 1
    ats = attempts.get(code6[i], [])
    print(f"STOCK {syms[i]} n={len(ks)} yrs={min(yrs)}-{max(yrs)} per_year={dict(sorted(yrs.items()))} "
          f"elig_new={elig_new_n} pct_univ={len(ks)-elig_new_n} "
          f"Cf_sig_med={np.median(cf_sig):.4f} NOMf_sig_med={np.median(nom_sig):.4f} "
          f"panel_traded={days[tr[0]]}..{days[tr[-1]]} traded_days={len(tr)} "
          f"isST_share_sigwin={ISST[sl][sig_tr, i].mean() if sig_tr.any() else float('nan'):.4f} "
          f"Cf<3_share_traded_sigwin={(Cf[sl][sig_tr, i] < 3).mean() if sig_tr.any() else float('nan'):.4f} "
          f"in_any_SW_source={code6[i] in all_src_codes} fetch_class={fc} attempts={len(ats)} "
          f"outcomes={[a[1] for a in ats]} records={[a[2] for a in ats]}")
print(f"REASON_425 by fetch_class events={dict(reason_events)} stocks={dict(reason_stocks)} "
      f"(all 18 absent from every SW source file; empty-F004V and format-mismatch counts are 0 above)")
# mapped nom_only contrast
map_stocks = [i for i in nom_stocks if mapped[i]]
print(f"NOM_ONLY_MAPPED events={int((nom_only & mapped[None, :]).sum())} stocks={len(map_stocks)} "
      f"detail=" + " ".join(f"{syms[i]}({ind[i]})x{int(nom_only[:, i].sum())}"
                            for i in sorted(map_stocks, key=lambda i: -int(nom_only[:, i].sum()))))

# ---------- mapping rate by year ----------
print("MAPRATE_BY_YEAR panel: stocks traded>=1d in year / traded cells; signal pools by signal year")
years_all = sorted(set(int(x[:4]) for x in days))
day_year = np.array([int(x[:4]) for x in days])
for y in years_all:
    rows_y = day_year == y
    act = traded[rows_y].any(0)
    cells = traded[rows_y]
    print(f"PANEL_YEAR {y} active_stocks={int(act.sum())} mapped_stocks={int((act & mapped).sum())} "
          f"stock_rate={(act & mapped).sum()/act.sum():.4f} traded_cells={int(cells.sum())} "
          f"cell_rate={cells[:, mapped].sum()/cells.sum():.4f}")
pools = [("cand_adj_frozen", ma), ("cand_nom", mn), ("both_common", both),
         ("nom_only", nom_only), ("adj_only", adj_only),
         ("elig_adj_cells", ea), ("elig_nom_cells", en),
         ("elig_new_cells", en & ~ea), ("base_cells", base[sl])]
for name, m in pools:
    tot = int(m.sum()); tot_m = int((m & mapped[None, :]).sum())
    per = []
    for y in range(2021, 2027):
        my = m[sig_year == y]; n_y = int(my.sum()); nm_y = int((my & mapped[None, :]).sum())
        per.append(f"{y}:{nm_y}/{n_y}={nm_y/n_y:.4f}" if n_y else f"{y}:0/0=NA")
    print(f"POOL {name} total_mapped={tot_m}/{tot}={tot_m/tot:.4f} by_year " + " ".join(per))

# ---------- UNMAPPED x Cf<3 association ----------
print("ASSOC stock level (panel 3446, signal-window traded days)")
for lab, sel in [("MAPPED", mapped), ("UNMAPPED", ~mapped)]:
    idx = np.where(sel)[0]
    cf3_share, ever_cf3, st_ever, last_yr, cf_med = [], 0, 0, Counter(), []
    for i in idx:
        tr = traded[sl][:, i]
        if tr.any():
            cf3_share.append((Cf[sl][tr, i] < 3).mean()); cf_med.append(np.median(Cf[sl][tr, i]))
            ever_cf3 += bool((Cf[sl][tr, i] < 3).any()); st_ever += bool(ISST[sl][tr, i].any())
        tr_all = np.where(traded[:, i])[0]
        last_yr[int(days[tr_all[-1]][:4]) if len(tr_all) else 0] += 1
    print(f"STOCKLVL {lab} n={len(idx)} ever_Cf<3={ever_cf3}({ever_cf3/len(idx):.4f}) "
          f"Cf<3_dayshare_med={np.median(cf3_share):.4f} Cf_med_of_meds={np.median(cf_med):.4f} "
          f"isST_ever={st_ever}({st_ever/len(idx):.4f}) last_traded_year={dict(sorted(last_yr.items()))} "
          f"prefix={dict(Counter(code6[i][:3] for i in idx))}")
print("ASSOC cell level (signal-window base cells, 2x2 mapped x Cf<3; elig_new=Cf<3<=NOMf subset)")
b = base[sl]; cf3 = Cf[sl] < 3; elig_new_cell = en & ~ea
for lab, m in [("base", b), ("base_Cf>=3", b & ~cf3), ("base_Cf<3", b & cf3),
               ("elig_new_Cf<3<=NOMf", elig_new_cell), ("elig_adj", ea), ("elig_nom", en)]:
    n = int(m.sum()); nm = int((m & mapped[None, :]).sum())
    print(f"CELL {lab} n={n} mapped={nm} rate={nm/n:.4f} unmapped={n-nm}({(n-nm)/n:.4f})")
# reverse conditional: within mapped/unmapped base cells, Cf<3 share
for lab, sel in [("MAPPED", mapped), ("UNMAPPED", ~mapped)]:
    m = b & sel[None, :]
    print(f"CELL_REV {lab} base_cells={int(m.sum())} Cf<3_share={(m & cf3).sum()/m.sum():.4f} "
          f"elig_new_share={(m & elig_new_cell).sum()/m.sum():.4f}")
print("ASSOC candidate level unmapped share: " +
      " ".join(f"{name}={int((m & ~mapped[None, :]).sum())}/{int(m.sum())}"
               f"={(m & ~mapped[None, :]).sum()/m.sum():.4f}"
               for name, m in [("cand_adj", ma), ("cand_nom", mn), ("both", both),
                               ("nom_only", nom_only), ("adj_only", adj_only)]))
nom_elig_new = nom_only & en & ~ea; nom_pct = nom_only & ea & en
print(f"NOM_ONLY_MECH elig_new n={int(nom_elig_new.sum())} unmapped={int((nom_elig_new & ~mapped[None, :]).sum())} "
      f"({(nom_elig_new & ~mapped[None, :]).sum()/nom_elig_new.sum():.4f}); "
      f"pct_univ n={int(nom_pct.sum())} unmapped={int((nom_pct & ~mapped[None, :]).sum())}")
# concentration: how much of unmapped universe ever touches these pools
unm_idx = np.where(~mapped)[0]
for name, m in [("elig_new_cell", elig_new_cell), ("nom_only", nom_only),
                ("cand_adj", ma), ("cand_nom", mn), ("base", b)]:
    ever = int((m[:, unm_idx].any(0)).sum()); ever_m = int((m[:, mapped].any(0)).sum())
    print(f"EVER {name} unmapped_stocks_ever={ever}/{len(unm_idx)}={ever/len(unm_idx):.4f} "
          f"mapped_stocks_ever={ever_m}/{int(mapped.sum())}={ever_m/mapped.sum():.4f}")
top3 = sorted(nom_unm_stocks, key=lambda i: -int(nom_unm[:, i].sum()))[:3]
print(f"CONC 425 top3_stocks_share={sum(int(nom_unm[:, i].sum()) for i in top3)/425:.4f} "
      f"top8_share={sum(int(nom_unm[:, i].sum()) for i in sorted(nom_unm_stocks, key=lambda i: -int(nom_unm[:, i].sum()))[:8])/425:.4f} "
      f"18stocks_of_495unmapped={18/495:.4f}")
# unmapped subclasses vs panel span / distress markers (descriptive, no causal claim)
for fc in ["200_records0", "200_noSWstd"]:
    idx = [i for i in range(N) if not mapped[i] and fetch_class(code6[i]) == fc]
    last_yr, ever_cf3, st_ever, never = Counter(), 0, 0, 0
    for i in idx:
        tr_all = np.where(traded[:, i])[0]
        if len(tr_all): last_yr[int(days[tr_all[-1]][:4])] += 1
        else: never += 1
        tr = traded[sl][:, i]
        if tr.any():
            ever_cf3 += bool((Cf[sl][tr, i] < 3).any()); st_ever += bool(ISST[sl][tr, i].any())
    print(f"CLASS_X {fc} n={len(idx)} never_traded_panel={never} last_traded_year={dict(sorted(last_yr.items()))} "
          f"ever_Cf<3={ever_cf3}({ever_cf3/len(idx):.4f}) isST_ever={st_ever}({st_ever/len(idx):.4f}) "
          f"prefix={dict(Counter(code6[i][:3] for i in idx))} "
          f"nom_only_stocks={sum(1 for i in idx if i in nom_unm_stocks)}")
never_idx = [i for i in range(N) if not traded[:, i].any()]
print(f"NEVER_TRADED panel n={len(never_idx)} mapped={sum(1 for i in never_idx if mapped[i])} "
      f"class={dict(Counter(fetch_class(code6[i]) for i in never_idx))} "
      f"prefix={dict(Counter(code6[i][:3] for i in never_idx))}")
print("NOTE static SW L1 not PIT (UNVERIFIED); fetch-cache outcome is local-file evidence only,")
print("why source returned records0/no-SW-standard for a code is UNVERIFIED (no re-fetch in this item);")
print("panel first/last traded is a span proxy, true IPO/delist dates UNVERIFIED")
print("formal_pass=0 (mapping-gap audit only, freeze unchanged, no filter, no split-half, no pass report)")
print("rolling_OOS=UNVERIFIED(not run in this item; no true OOS, paper 0/30)")

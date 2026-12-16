#!/usr/bin/env python3
"""5308 records0类从未成交77只构成审计(续5303): 年份/价格/ST样貌与成交至2026的19只对照.
复用5303面板/映射口径: cache_full5_v2 + bs_aligned_v2, 19源SW一级F004V最新VARYDATE静态映射
(非PIT), fetch_cache分类 http200 records=0 / http200有records无申万标准行.
77只面板内无价格/ST记录如实写未核实不编造; 实测 bs_aligned/cache 原始字段是否有有限值/isST True.
只审计不立过滤; formal_pass=0."""
import os, csv, glob, json
from collections import Counter, defaultdict
import numpy as np

W = os.path.expanduser("~/workspace/18w-work"); WS = os.path.expanduser("~/workspace")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = [d[k].astype(float) for k in "OCHLV"]
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool); NOM = bs["close_bs"].astype(float); AMT = bs["amt"].astype(float)
T, N = C.shape
code6 = [s[-6:] for s in syms]
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy(); NOMf = NOM.copy()
for t in range(1, T):
    Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
    NOMf[t] = np.where(np.isfinite(NOMf[t]), NOMf[t], NOMf[t-1])
s0 = days.index(next(x for x in days if x >= "2021-01-04"))
e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
sl = slice(s0-1, e0-1)
day_year = np.array([int(x[:4]) for x in days])
print(f"panel T={T} N={N} {days[0]}..{days[-1]} window={days[s0]}..{days[e0]}")

# ---------- industry map + fetch class: 5303 verbatim ----------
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
ind = np.array([ind_of_code.get(c, "UNMAPPED") for c in code6])
mapped = ind != "UNMAPPED"
print(f"SW sources={len(sw_sources)} union_codes={len(_seen)} panel_mapped={int(mapped.sum())}/{N} rate={mapped.mean():.4f}")
assert int(mapped.sum()) == 2951 and len(_seen) == 2951

cache_files = sorted(glob.glob(f"{WS}/helper*/fetch_cache.json") +
                     glob.glob(f"{WS}/helper*/out/fetch_cache.json") +
                     [f"{WS}/goals/goal-4/hidden_files/helper-1327/2565_topic/fetch_cache.json",
                      f"{WS}/goals/goal-4/hidden_files/helper-1337/2582_topic/fetch_cache.json"])
attempts = defaultdict(list)
for fp in cache_files:
    lab = os.path.relpath(fp, WS)
    for c, v in json.load(open(fp)).items():
        if v.get("sw_rows"): oc = "SW_OK"
        elif v.get("http") == "ERR": oc = "ERR"
        elif v.get("http") == 200 and not v.get("records"): oc = "200_records0"
        elif v.get("http") == 200: oc = "200_noSWstd"
        else: oc = f"http{v.get('http')}"
        attempts[c].append((lab, oc, v.get("records"), tuple(sorted((v.get("standards") or {}).keys()))))
def fetch_class(c):
    ocs = [a[1] for a in attempts.get(c, [])]
    if "SW_OK" in ocs: return "SW_OK_in_cache"
    if "200_noSWstd" in ocs: return "200_noSWstd"
    if "200_records0" in ocs: return "200_records0"
    if ocs: return "ERR_only"
    return "never_in_cache"
cls = np.array(["MAPPED" if mapped[i] else fetch_class(code6[i]) for i in range(N)])
panel_class = Counter(cls.tolist())
print(f"PANEL_CLASS {dict(panel_class)} sum={sum(panel_class.values())} (N={N})")
assert panel_class["200_records0"] == 253 and panel_class["200_noSWstd"] == 242
assert panel_class["MAPPED"] == 2951 and int((~mapped).sum()) == 495
print("RECONCILE OK: records0=253 noSWstd=242 mapped=2951 unmapped=495")

def q(x, ps=(10, 50, 90)):
    x = np.array([v for v in x if v is not None and np.isfinite(v)], dtype=float)
    if len(x) == 0: return "NA"
    return "/".join(f"{np.percentile(x, p):.4f}" for p in ps) + f"(n={len(x)})"
def longest_gap(tr_idx):
    if len(tr_idx) < 2: return 0
    return int(np.max(np.diff(tr_idx) - 1))

desc = {}
for i in range(N):
    tr = np.where(traded[:, i])[0]; tr_sig = traded[sl][:, i]
    rec = {"cls": cls[i], "prefix": code6[i][:3], "seg4": code6[i][:4], "exch": syms[i][:2],
           "never": len(tr) == 0, "traded_days": len(tr)}
    if len(tr):
        rec.update(first_year=int(days[tr[0]][:4]), last_year=int(days[tr[-1]][:4]),
                   first_at_panel_start=bool(tr[0] == 0),
                   density=len(tr) / (tr[-1] - tr[0] + 1), longest_gap=longest_gap(tr),
                   gap_to_panel_end=int(T - 1 - tr[-1]),
                   last_Cf=float(Cf[tr[-1], i]), isST_last=bool(ISST[tr[-1], i]))
    if tr_sig.any():
        rec.update(isST_ever_sig=bool(ISST[sl][tr_sig, i].any()),
                   isST_share_sig=float(ISST[sl][tr_sig, i].mean()),
                   Cf_med_sig=float(np.median(Cf[sl][tr_sig, i])),
                   NOMf_med_sig=float(np.median(NOMf[sl][tr_sig, i])),
                   Cf_lt3_ever_sig=bool((Cf[sl][tr_sig, i] < 3).any()))
    desc[i] = rec

rec0 = [i for i in range(N) if cls[i] == "200_records0"]
never77 = [i for i in rec0 if desc[i]["never"]]
last2026_19 = [i for i in rec0 if not desc[i]["never"] and desc[i]["last_year"] == 2026]
le2025_157 = [i for i in rec0 if not desc[i]["never"] and desc[i]["last_year"] <= 2025]
assert len(rec0) == 253 and len(never77) == 77 and len(last2026_19) == 19 and len(le2025_157) == 157
assert panel_class["200_noSWstd"] == 242
print("RECONCILE_SUB OK: records0=253 never=77 last_le2025=157 last2026=19 noSWstd=242")

GROUPS = [("never77", never77), ("last_le2025_157", le2025_157), ("last2026_19", last2026_19)]
for label, idx in GROUPS:
    r = [desc[i] for i in idx]; sig_r = [x for x in r if "Cf_med_sig" in x]
    traded_r = [x for x in r if not x["never"]]
    print(f"GROUP {label} n={len(idx)} share_of_records0={len(idx)/253:.4f} codes={[syms[i] for i in idx]}")
    print(f"  CODE prefix={dict(sorted(Counter(x['prefix'] for x in r).items()))} "
          f"seg4={dict(sorted(Counter(x['seg4'] for x in r).items()))} "
          f"exch={dict(sorted(Counter(x['exch'] for x in r).items()))} "
          f"code_int_p10p50p90={q([int(code6[i]) for i in idx])}")
    # raw field presence in panel / bs_aligned (measured, not inferred)
    raw = {}
    for name, arr in [("O", O), ("C", C), ("H", H), ("L", L), ("V", V), ("NOM_close_bs", NOM), ("amt_bs", AMT)]:
        fin_per_stock = np.isfinite(arr[:, idx]).sum(0)
        raw[name] = (int((fin_per_stock > 0).sum()), int(fin_per_stock.sum()))
    vpos = (np.nan_to_num(V[:, idx]) > 0)
    isst_true_per_stock = ISST[:, idx].sum(0)
    print(f"  RAW finite_stocks_cells={raw} Vpos_stocks={int((vpos.sum(0)>0).sum())}/{len(idx)} "
          f"Vpos_cells={int(vpos.sum())} traded_stocks={len(traded_r)}/{len(idx)} traded_cells={int(traded[:,idx].sum())}")
    print(f"  RAW isST_bool True_stocks={int((isst_true_per_stock>0).sum())}/{len(idx)} True_cells={int(isst_true_per_stock.sum())} "
          f"isST_True_cells_on_traded={int((ISST[:,idx]&traded[:,idx]).sum())} "
          f"isST_True_cells_on_untraded={int((ISST[:,idx]&~traded[:,idx]).sum())} "
          f"(bool has no NaN encoding: False!=verified non-ST when no price row)")
    if traded_r:
        print(f"  YEARS first_year={dict(sorted(Counter(x['first_year'] for x in traded_r).items()))} "
              f"last_year={dict(sorted(Counter(x['last_year'] for x in traded_r).items()))} "
              f"first_at_panel_start={sum(x['first_at_panel_start'] for x in traded_r)}/{len(traded_r)}")
        print(f"  SPAN traded_days_p10p50p90={q([x['traded_days'] for x in traded_r])} "
              f"density={q([x['density'] for x in traded_r])} longest_gap={q([x['longest_gap'] for x in traded_r])} "
              f"gap_ge20={sum(x['longest_gap']>=20 for x in traded_r)}/{len(traded_r)} "
              f"gap_to_panel_end={q([x['gap_to_panel_end'] for x in traded_r])}")
        print(f"  STPRICE sig_ever={sum(x.get('isST_ever_sig',False) for x in r)}/{len(idx)}"
              f"={sum(x.get('isST_ever_sig',False) for x in r)/len(idx):.4f} "
              f"share_sig={q([x.get('isST_share_sig') for x in sig_r])} "
              f"isST_last={sum(x['isST_last'] for x in traded_r)}/{len(traded_r)} "
              f"Cf_med_sig={q([x.get('Cf_med_sig') for x in sig_r])} "
              f"NOMf_med_sig={q([x.get('NOMf_med_sig') for x in sig_r])} "
              f"last_Cf={q([x['last_Cf'] for x in traded_r])} "
              f"Cf_lt3_ever={sum(x.get('Cf_lt3_ever_sig',False) for x in r)}/{len(idx)}"
              f"={sum(x.get('Cf_lt3_ever_sig',False) for x in r)/len(idx):.4f}")
    else:
        print("  YEARS first/last=UNVERIFIED(never traded in panel) ST=UNVERIFIED price=UNVERIFIED traded_days=0")
    # fetch evidence
    att_n = Counter(len(attempts.get(code6[i], [])) for i in idx)
    outcomes = Counter(a[1] for i in idx for a in attempts.get(code6[i], []))
    rec_vals = Counter(str(a[2]) for i in idx for a in attempts.get(code6[i], []))
    std_n = Counter(len(a[3]) for i in idx for a in attempts.get(code6[i], []))
    labs = Counter(a[0] for i in idx for a in attempts.get(code6[i], []))
    print(f"  FETCH attempts_per_stock={dict(sorted(att_n.items()))} total_attempts={sum(att_n[k]*k for k in att_n)} "
          f"outcomes={dict(outcomes)} records_values={dict(rec_vals)} n_standards_per_attempt={dict(sorted(std_n.items()))}")
    print(f"  FETCH cache_files={dict(labs)}")

# yearly active for 19 vs 157 (77 zero by construction, printed for completeness)
print("YEARLY active by subgroup")
for y in sorted(set(day_year.tolist())):
    rows = day_year == y; parts = []
    for label, idx in GROUPS:
        cells = traded[np.ix_(rows, idx)]
        act = int(cells.any(0).sum())
        st = float(ISST[np.ix_(rows, idx)][cells].mean()) if cells.any() else float("nan")
        parts.append(f"{label}:act={act}/{len(idx)} isSTcell={st:.4f}" if cells.any() else f"{label}:act=0/{len(idx)} isSTcell=NA")
    print(f"YEAR {y} " + " | ".join(parts))

for i in never77:
    fin = np.where(np.isfinite(C[:, i]))[0]
    if len(fin):
        st_idx = np.where(ISST[:, i])[0]
        print(f"NEVER77_FINITE_ROW {syms[i]} finite_C_cells={len(fin)} {days[fin[0]]}..{days[fin[-1]]} "
              f"C_first_last={C[fin[0],i]:.4f}/{C[fin[-1],i]:.4f} C_unique={len(np.unique(C[fin,i]))} "
              f"V_finite={int(np.isfinite(V[:,i]).sum())} V_unique_finite={sorted(np.unique(V[np.isfinite(V[:,i]),i]).tolist())} "
              f"NOM_first_last={NOM[fin[0],i]:.4f}/{NOM[fin[-1],i]:.4f} amt_finite={int(np.isfinite(AMT[:,i]).sum())} "
              f"isST_True_cells={len(st_idx)} isST_span={days[st_idx[0]]}..{days[st_idx[-1]] if len(st_idx) else 'NA'}")
print("NOTE never77: 75/77 no finite O/C/H/L/V/NOM/amt and no isST True (measured above); 2/77 finite frozen-price rows with V=0 only (above);")
print("for 75/77 year/price/ST appearance UNVERIFIED not 0/non-ST; for 2/77 only frozen row observed, true status UNVERIFIED;")
print("panel first/last traded = proxy only; true IPO/delist/long-suspension status UNVERIFIED; source records0 reason UNVERIFIED (local cache, no re-fetch)")
print("formal_pass=0 (composition audit only, no filter, no pass report)")
print("rolling_OOS=UNVERIFIED(not run; no true OOS, paper 0/30)")

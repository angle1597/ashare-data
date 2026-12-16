#!/usr/bin/env python3
"""5303 records0类253只构成(续5298): 面板未映射records0类 vs 有records无申万类242只
年份/ST/退市样貌对照, 只审计. 复用5298映射口径: 19源SW一级F004V最新VARYDATE静态映射
(非PIT), 抓取缓存fetch_cache.json分类 http200 records=0 / http200有records无申万标准行.
对照字段: 首末成交年/成交天数/停牌样貌(成交密度/最长未成交段)/ST(曾触发/占比/末日)/
价格中位(Cf粗复权收盘与NOMf名义收盘, 信号窗成交日)/前缀/抓取尝试与records/standards构成.
面板首末成交只是代理, 真IPO/退市日未核实; 只审计不立过滤; formal_pass=0.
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
sl = slice(s0-1, e0-1)  # 5298 signal window, for ST/Cf ever reconcile
day_year = np.array([int(x[:4]) for x in days])
print(f"panel T={T} N={N} {days[0]}..{days[-1]} main={int(main.sum())} window={days[s0]}..{days[e0]}")

# ---------- industry map + fetch class: 5298 verbatim ----------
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
print(f"SW sources={len(sw_sources)} union_codes={len(_seen)} panel_mapped={int(mapped.sum())}/{N} "
      f"rate={mapped.mean():.4f} (static latest-VARYDATE SW L1 F004V, not PIT UNVERIFIED)")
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
# reconcile with 5298: 253 / 242 / 495
assert panel_class["200_records0"] == 253 and panel_class["200_noSWstd"] == 242
assert panel_class["MAPPED"] == 2951 and int((~mapped).sum()) == 495
print("RECONCILE 5298 OK: mapped=2951 records0=253 noSWstd=242 unmapped=495")

# ---------- per-stock descriptors ----------
def q(x, ps=(10, 50, 90)):
    x = np.array([v for v in x if v is not None and np.isfinite(v)], dtype=float)
    if len(x) == 0: return "NA"
    return "/".join(f"{np.percentile(x, p):.4f}" for p in ps) + f"(n={len(x)})"
def longest_gap(tr_idx):
    """longest run of panel days without trade strictly between first and last traded day"""
    if len(tr_idx) < 2: return 0
    return int(np.max(np.diff(tr_idx) - 1))

desc = {}
for i in range(N):
    tr = np.where(traded[:, i])[0]
    tr_sig = traded[sl][:, i]
    rec = {"cls": cls[i], "prefix": code6[i][:3], "exch": syms[i][:2],
           "never": len(tr) == 0, "traded_days": len(tr)}
    if len(tr):
        rec.update(first_year=int(days[tr[0]][:4]), last_year=int(days[tr[-1]][:4]),
                   first_at_panel_start=bool(tr[0] == 0),
                   span_panel_days=int(tr[-1] - tr[0] + 1),
                   density=len(tr) / (tr[-1] - tr[0] + 1),
                   longest_gap=longest_gap(tr),
                   active_years=len(set(day_year[tr].tolist())),
                   gap_to_panel_end=int(T - 1 - tr[-1]),
                   last_Cf=float(Cf[tr[-1], i]), last_NOMf=float(NOMf[tr[-1], i]),
                   isST_last_traded=bool(ISST[tr[-1], i]),
                   isST_ever_panel=bool(ISST[tr, i].any()),
                   isST_share_panel=float(ISST[tr, i].mean()))
    if tr_sig.any():
        rec.update(isST_ever_sig=bool(ISST[sl][tr_sig, i].any()),
                   isST_share_sig=float(ISST[sl][tr_sig, i].mean()),
                   Cf_med_sig=float(np.median(Cf[sl][tr_sig, i])),
                   NOMf_med_sig=float(np.median(NOMf[sl][tr_sig, i])),
                   Cf_lt3_ever_sig=bool((Cf[sl][tr_sig, i] < 3).any()),
                   Cf_lt3_share_sig=float((Cf[sl][tr_sig, i] < 3).mean()),
                   NOMf_lt3_ever_sig=bool((NOMf[sl][tr_sig, i] < 3).any()),
                   amt_med_sig=float(np.median(Cf[sl][tr_sig, i] * V[sl][tr_sig, i])))
    desc[i] = rec

CLASSES = ["200_records0", "200_noSWstd", "MAPPED"]
for c in CLASSES:
    idx = [i for i in range(N) if cls[i] == c]
    r = [desc[i] for i in idx]
    traded_r = [x for x in r if not x["never"]]
    sig_r = [x for x in r if "Cf_med_sig" in x]
    print(f"CLASS {c} n={len(idx)} prefix={dict(sorted(Counter(x['prefix'] for x in r).items()))} "
          f"exch={dict(sorted(Counter(x['exch'] for x in r).items()))}")
    print(f"  YEARS never_traded={sum(x['never'] for x in r)} "
          f"first_year={dict(sorted(Counter(x['first_year'] for x in traded_r).items()))} "
          f"last_year={dict(sorted(Counter(x['last_year'] for x in traded_r).items()))} "
          f"first_at_panel_start={sum(x['first_at_panel_start'] for x in traded_r)}/{len(traded_r)}")
    print(f"  SPAN traded_days_p10p50p90={q([x['traded_days'] for x in traded_r])} "
          f"span_panel_days={q([x['span_panel_days'] for x in traded_r])} "
          f"active_years={q([x['active_years'] for x in traded_r])} "
          f"gap_to_panel_end_days={q([x['gap_to_panel_end'] for x in traded_r])} "
          f"last2026={sum(x['last_year']==2026 for x in traded_r)}/{len(idx)} "
          f"last_le2025={sum(x['last_year']<=2025 for x in traded_r)}/{len(idx)}")
    print(f"  SUSP density_p10p50p90={q([x['density'] for x in traded_r])} "
          f"longest_gap_days={q([x['longest_gap'] for x in traded_r])} "
          f"gap_ge20={sum(x['longest_gap']>=20 for x in traded_r)}/{len(traded_r)} "
          f"gap_ge60={sum(x['longest_gap']>=60 for x in traded_r)}/{len(traded_r)} "
          f"gap_ge120={sum(x['longest_gap']>=120 for x in traded_r)}/{len(traded_r)}")
    print(f"  ST sig_ever={sum(x.get('isST_ever_sig', False) for x in r)}/{len(idx)}"
          f"={sum(x.get('isST_ever_sig', False) for x in r)/len(idx):.4f} "
          f"panel_ever={sum(x.get('isST_ever_panel', False) for x in r)}/{len(idx)}"
          f"={sum(x.get('isST_ever_panel', False) for x in r)/len(idx):.4f} "
          f"share_sig_p10p50p90={q([x.get('isST_share_sig') for x in sig_r])} "
          f"share_sig_p50_STonly={q([x['isST_share_sig'] for x in sig_r if x['isST_ever_sig']], (50,))} "
          f"isST_last_traded={sum(x.get('isST_last_traded', False) for x in traded_r)}/{len(traded_r)}")
    print(f"  PRICE Cf_med_sig_p10p50p90={q([x.get('Cf_med_sig') for x in sig_r])} "
          f"NOMf_med_sig={q([x.get('NOMf_med_sig') for x in sig_r])} "
          f"last_Cf={q([x.get('last_Cf') for x in traded_r])} last_NOMf={q([x.get('last_NOMf') for x in traded_r])} "
          f"Cf_lt3_ever_sig={sum(x.get('Cf_lt3_ever_sig', False) for x in r)}/{len(idx)}"
          f"={sum(x.get('Cf_lt3_ever_sig', False) for x in r)/len(idx):.4f} "
          f"Cf_lt3_share_p10p50p90={q([x.get('Cf_lt3_share_sig') for x in sig_r])} "
          f"NOMf_lt3_ever_sig={sum(x.get('NOMf_lt3_ever_sig', False) for x in r)}/{len(idx)}"
          f"={sum(x.get('NOMf_lt3_ever_sig', False) for x in r)/len(idx):.4f} "
          f"amt_med_sig={q([x.get('amt_med_sig') for x in sig_r])}")

# records0 subgroups: never / last<=2025 / last2026 ; noSW old-SW subgroup
def subgroup(label, idx):
    r = [desc[i] for i in idx]; sig_r = [x for x in r if "Cf_med_sig" in x]
    traded_r = [x for x in r if not x["never"]]
    print(f"SUB {label} n={len(idx)} codes={[syms[i] for i in idx][:25]} "
          f"prefix={dict(sorted(Counter(x['prefix'] for x in r).items()))} "
          f"last_year={dict(sorted(Counter(x['last_year'] for x in traded_r).items()))} "
          f"ST_sig_ever={sum(x.get('isST_ever_sig', False) for x in r)}/{len(idx)}"
          f"={sum(x.get('isST_ever_sig', False) for x in r)/max(len(idx),1):.4f} "
          f"Cf_lt3_ever={sum(x.get('Cf_lt3_ever_sig', False) for x in r)}/{len(idx)}"
          f"={sum(x.get('Cf_lt3_ever_sig', False) for x in r)/max(len(idx),1):.4f} "
          f"Cf_med_sig_p50={q([x.get('Cf_med_sig') for x in sig_r], (50,))} "
          f"NOMf_med_sig_p50={q([x.get('NOMf_med_sig') for x in sig_r], (50,))} "
          f"traded_days_p50={q([x['traded_days'] for x in traded_r], (50,))} "
          f"density_p50={q([x['density'] for x in traded_r], (50,))} "
          f"longest_gap_p50={q([x['longest_gap'] for x in traded_r], (50,))}")
rec0 = [i for i in range(N) if cls[i] == "200_records0"]
nosw = [i for i in range(N) if cls[i] == "200_noSWstd"]
subgroup("records0_never_traded", [i for i in rec0 if desc[i]["never"]])
subgroup("records0_last_le2025", [i for i in rec0 if not desc[i]["never"] and desc[i]["last_year"] <= 2025])
subgroup("records0_last2026", [i for i in rec0 if not desc[i]["never"] and desc[i]["last_year"] == 2026])
old_sw = [i for i in nosw if any("申银万国行业分类标准(旧)" in a[3] for a in attempts.get(code6[i], []))]
subgroup("noSWstd_oldSW_only", old_sw)
subgroup("noSWstd_rest", [i for i in nosw if i not in set(old_sw)])
# reconcile subgroup counts with 5298 (never 77, last2026 19)
assert sum(desc[i]["never"] for i in rec0) == 77
assert sum(1 for i in rec0 if not desc[i]["never"] and desc[i]["last_year"] == 2026) == 19
print("RECONCILE_SUB OK: records0 never=77 last2026=19 last_le2025="
      f"{sum(1 for i in rec0 if not desc[i]['never'] and desc[i]['last_year']<=2025)}")

# yearly active / ST cell share per class
print("YEARLY active stocks (traded>=1d) and isST share of traded cells, by class")
for y in sorted(set(day_year.tolist())):
    rows = day_year == y
    parts = []
    for c in CLASSES:
        idx = np.array([i for i in range(N) if cls[i] == c])
        cells = traded[np.ix_(rows, idx)]
        act = int(cells.any(0).sum())
        st_share = float(ISST[np.ix_(rows, idx)][cells].mean()) if cells.any() else float("nan")
        parts.append(f"{c}:act={act}/{len(idx)} cells={int(cells.sum())} isSTcell={st_share:.4f}")
    print(f"YEAR {y} " + " | ".join(parts))

# fetch evidence composition
for c in ["200_records0", "200_noSWstd"]:
    idx = [i for i in range(N) if cls[i] == c]
    att_n = Counter(len(attempts.get(code6[i], [])) for i in idx)
    outcomes = Counter(a[1] for i in idx for a in attempts.get(code6[i], []))
    print(f"FETCH {c} attempts_per_stock={dict(sorted(att_n.items()))} outcomes={dict(outcomes)}")
    if c == "200_noSWstd":
        rec_vals = [a[2] for i in idx for a in attempts.get(code6[i], []) if a[1] == "200_noSWstd"]
        std_ctr = Counter(s for i in idx for a in attempts.get(code6[i], []) for s in a[3])
        nstd = Counter(len(a[3]) for i in idx for a in attempts.get(code6[i], []) if a[1] == "200_noSWstd")
        print(f"FETCH noSWstd records_p10p50p90={q(rec_vals)} records_minmax={min(rec_vals)}/{max(rec_vals)} "
              f"n_standards_per_attempt={dict(sorted(nstd.items()))} standards={dict(std_ctr.most_common())}")

print("NOTE panel first/last traded = span proxy only; true IPO/delist/suspension status UNVERIFIED;")
print("why source returned records0 vs no-SW-standard UNVERIFIED (local fetch-cache evidence, no re-fetch);")
print("Cf=cache close (coarse adjusted), NOMf=close_bs nominal; price medians over signal-window traded days")
print("formal_pass=0 (composition audit only, no filter, no freeze change, no split-half, no pass report)")
print("rolling_OOS=UNVERIFIED(not run in this item; no true OOS, paper 0/30)")

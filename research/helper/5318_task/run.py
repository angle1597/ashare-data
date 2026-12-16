#!/usr/bin/env python3
"""5318 冻结价末行构成审计(续5313): 两只末行量额缺失+isST转False与面板截尾机制、75只对照
只审计不立过滤、不改冻结、不扫阈值; formal_pass=0.
复用5308/5303口径与面板: cache_full5_v2 + bs_aligned_v2, 19源SW一级F004V最新
VARYDATE静态映射(非PIT), fetch_cache分类 http200 records=0; 从未成交=面板内
无一日(C有限且V>0). isST为bool数组无NaN编码: False且无价格行不可判非ST,
单列; 编码缺失格恒0. 未核实不编造."""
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
s0 = days.index(next(x for x in days if x >= "2021-01-04"))
e0 = max(i for i, x in enumerate(days) if x <= "2026-11-30")
print(f"panel T={T} N={N} {days[0]}..{days[-1]} window={days[s0]}..{days[e0]}")
print(f"dtypes isST={bs['isST'].dtype} amt={bs['amt'].dtype} close_bs={bs['close_bs'].dtype} "
      f"O/C/H/L/V=float64 (isST bool: no NaN/missing encoding)")

# ---------- industry map + fetch class: 5308/5303 verbatim ----------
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
    for c, v in json.load(open(fp)).items():
        if v.get("sw_rows"): oc = "SW_OK"
        elif v.get("http") == "ERR": oc = "ERR"
        elif v.get("http") == 200 and not v.get("records"): oc = "200_records0"
        elif v.get("http") == 200: oc = "200_noSWstd"
        else: oc = f"http{v.get('http')}"
        attempts[c].append(oc)
def fetch_class(c):
    ocs = attempts.get(c, [])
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

# ---------- 5318: last-row composition + panel truncation mechanism ----------
import csv as _csv
TURN = np.load(f"{W}/turn_aligned_v2.npz", allow_pickle=True)["turn"].astype(float)
meta = {r["code"].replace(".", ""): r
        for r in _csv.DictReader(open(f"{W}/data/meta.csv", encoding="utf-8"))}
print(f"meta rows={len(meta)} panel_syms_not_in_meta={sum(s not in meta for s in syms)} "
      f"(meta snapshot date UNVERIFIED)")
# builder mechanism evidence (read-only grep of the v2 alignment builder)
_src = open(f"{W}/28a_rebuild.py", encoding="utf-8").read().splitlines()
for _ln in _src:
    if any(k in _ln for k in ("isST = np.zeros", "amt = np.full", "close_bs = np.full",
                              "isST[ti, si]", "amt[ti, si]", "close_bs[ti, si]")):
        print(f"BUILDER 28a_rebuild.py: {_ln.strip()}")
print("BUILDER note: isST zero-init bool, amt/close_bs NaN-init, filled only where a "
      "daily_bs row exists on grid -> finite close_bs implies a bs row that day "
      "(inference from builder code; raw daily_bs.parquet rows UNVERIFIED, no pyarrow locally)")

rec0 = [i for i in range(N) if cls[i] == "200_records0"]
never77 = [i for i in rec0 if not traded[:, i].any()]
assert len(rec0) == 253 and len(never77) == 77
FIELDS = [("O", O), ("C", C), ("H", H), ("L", L), ("V", V), ("NOM_close_bs", NOM), ("amt_bs", AMT)]
def finite_cells(i):
    return {name: int(np.isfinite(arr[:, i]).sum()) for name, arr in FIELDS}
def all_missing(i):
    return all(v == 0 for v in finite_cells(i).values()) and int(ISST[:, i].sum()) == 0
rest75 = [i for i in never77 if all_missing(i)]
frozen2 = [i for i in never77 if not all_missing(i)]
assert len(rest75) == 75 and [syms[i] for i in frozen2] == ["sh600485", "sh600677"]
print("RECONCILE OK: records0=253 never77=77=75_all_missing+2_frozen(sh600485,sh600677) "
      "noSWstd=242 mapped=2951 unmapped=495 (same as 5308/5313)")

last = np.full(N, -1); first = np.full(N, -1)
for j in range(N):
    f = np.where(np.isfinite(C[:, j]))[0]
    if len(f): first[j], last[j] = f[0], f[-1]
none75 = [j for j in range(N) if last[j] < 0]
ended = [j for j in range(N) if 0 <= last[j] < T - 1]
alive = [j for j in range(N) if last[j] == T - 1]
assert sorted(none75) == sorted(rest75), "panel-wide no-finite-C must equal rest75"
print(f"PANEL_TRUNCATION no_finite_C={len(none75)} (=rest75, asserted) "
      f"ended_last_before_panel_end={len(ended)} last_eq_panel_end={len(alive)} "
      f"sum={len(none75)+len(ended)+len(alive)} N={N}")
print(f"PANEL first_finite_C at panel_start={int((first==0).sum())} after_start={int((first>0).sum())} none={len(none75)}")

def vclass(arr, t, j):
    x = arr[t, j]
    return "miss" if not np.isfinite(x) else ("zero" if x == 0 else "pos")
def out_rel(j):
    m = meta.get(syms[j])
    if m is None: return "no_meta"
    if not m["outDate"]: return "meta_no_outDate"
    if m["outDate"] == days[last[j]]: return "outDate_eq_last"
    return "outDate_after_last" if m["outDate"] > days[last[j]] else "outDate_before_last"

# two targets: last-row neighbourhood, verbatim cells
for i in frozen2:
    b = int(last[i]); m = meta.get(syms[i], {})
    print(f"\nTARGET_LASTROW {syms[i]} idx={i} first={days[first[i]]} last={days[b]} "
          f"meta_name={m.get('name')} ipoDate={m.get('ipoDate')} outDate={m.get('outDate')} "
          f"status={m.get('status')} out_rel={out_rel(i)}")
    for t in range(b - 2, b + 3):
        print(f"  {days[t]} O={O[t,i]} C={C[t,i]} H={H[t,i]} L={L[t,i]} V={V[t,i]} "
              f"NOM={NOM[t,i]} amt={AMT[t,i]} turn={TURN[t,i]} isST={bool(ISST[t,i])}")
    print(f"  turn_finite_cells={int(np.isfinite(TURN[:,i]).sum())}/{T} "
          f"NOM_finite={int(np.isfinite(NOM[:,i]).sum())} NOM_eq_C_maxdiff="
          f"{float(np.nanmax(np.abs(NOM[:,i]-C[:,i]))):.3e} "
          f"lastrow V={vclass(V,b,i)} amt={vclass(AMT,b,i)} turn={vclass(TURN,b,i)} "
          f"NOM_finite={bool(np.isfinite(NOM[b,i]))} isST_prev={bool(ISST[b-1,i])}->last={bool(ISST[b,i])} "
          f"tail_rows_after_last={T-1-b} tail_all_fields_missing="
          f"{bool(all(not np.isfinite(a[b+1:,i]).any() for _,a in FIELDS))} "
          f"tail_isST_True={int(ISST[b+1:,i].sum())}")

# ended 179: last-row typology (panel truncation mechanism)
print(f"\nENDED n={len(ended)} lastrow_V={dict(Counter(vclass(V,last[j],j) for j in ended))} "
      f"lastrow_amt={dict(Counter(vclass(AMT,last[j],j) for j in ended))} "
      f"lastrow_turn={dict(Counter(vclass(TURN,last[j],j) for j in ended))} "
      f"lastrow_NOM_finite={sum(bool(np.isfinite(NOM[last[j],j])) for j in ended)}/{len(ended)} "
      f"lastrow_OHL_finite={[sum(bool(np.isfinite(a[last[j],j])) for j in ended) for a in (O,H,L)]}")
print(f"ENDED crosstab (Vclass,isST_prev,isST_last)="
      f"{dict(Counter((vclass(V,last[j],j),bool(ISST[last[j]-1,j]),bool(ISST[last[j],j])) for j in ended))}")
print(f"ENDED crosstab (Vclass,out_rel)="
      f"{dict(Counter((vclass(V,last[j],j),out_rel(j)) for j in ended))}")
print(f"ENDED meta_status={dict(Counter((meta.get(syms[j]) or {}).get('status','NO_META') for j in ended))} "
      f"last_year={dict(sorted(Counter(days[last[j]][:4] for j in ended).items()))}")
for lo, hi in [(2020, 2020), (2021, 2023), (2024, 2026)]:
    g = [j for j in ended if lo <= int(days[last[j]][:4]) <= hi]
    print(f"ENDED period {lo}-{hi} n={len(g)} Vclass={dict(Counter(vclass(V,last[j],j) for j in g))}")

def run_before(j, kind):
    b = int(last[j])
    if kind == "V0":
        k = b - 1
        while k >= 0 and np.isfinite(V[k, j]) and V[k, j] == 0: k -= 1
        return b - 1 - k
    k = b
    while k >= 0 and np.isfinite(C[k, j]) and C[k, j] == C[b, j]: k -= 1
    return b - k
groups = {
    "ended_pos108": [j for j in ended if vclass(V, last[j], j) == "pos"],
    "ended_miss_flip44": [j for j in ended if vclass(V, last[j], j) == "miss"
                          and ISST[last[j]-1, j] and not ISST[last[j], j]],
    "ended_miss_stay27": [j for j in ended if vclass(V, last[j], j) == "miss" and ISST[last[j], j]],
}
assert [len(g) for g in groups.values()] == [108, 44, 27]
for name, g in groups.items():
    ex = [j for j in g if j not in frozen2]
    print(f"GROUP {name} n={len(g)} ever_traded={sum(bool(traded[:,j].any()) for j in g)} "
          f"first_at_panel_start={sum(first[j]==0 for j in g)} "
          f"outDate_eq_last={sum(out_rel(j)=='outDate_eq_last' for j in g)} "
          f"prevV={dict(Counter(vclass(V,last[j]-1,j) for j in g))} "
          f"lastC_eq_prevC={sum(C[last[j],j]==C[last[j]-1,j] for j in g)}/{len(g)} "
          f"targets_in_group={[syms[j] for j in g if j in frozen2]}")
    for kind in ("V0", "Cconst"):
        vals = [run_before(j, kind) for j in ex]
        print(f"  {kind}_run excl_targets n={len(vals)} min={min(vals)} "
              f"median={float(np.median(vals))} max={max(vals)}"
              + (f" targets={[(syms[j],run_before(j,kind)) for j in g if j in frozen2]}"
                 if any(j in frozen2 for j in g) else ""))
print(f"GROUP miss_flip44 codes={[syms[j] for j in groups['ended_miss_flip44']]}")

# interior cells with same signature (not only last row)
mask = np.isfinite(C) & ~np.isfinite(V) & ~np.isfinite(AMT)
cells = np.argwhere(mask)
print(f"\nSIGNATURE_CELLS C_finite_Vmiss_amtmiss panel_cells={int(mask.sum())} "
      f"stocks={int((mask.sum(0)>0).sum())} at_last_finite_C={sum(1 for t,j in cells if t==last[j])} "
      f"isST_True_cells={int(ISST[mask].sum())} isST_False_cells={int((~ISST[mask]).sum())}")

# rest75 contrast: meta / default-fill appearance
print(f"\nREST75 n={len(rest75)} codes={[syms[i] for i in rest75]}")
for name, arr in FIELDS + [("turn", TURN)]:
    per = np.isfinite(arr[:, rest75]).sum(0)
    print(f"  REST75 FIELD {name} stocks_with_finite={int((per>0).sum())}/75 finite_cells={int(per.sum())} "
          f"missing_cells={75*T-int(per.sum())}")
print(f"  REST75 isST True_cells={int(ISST[:,rest75].sum())} False_cells={75*T-int(ISST[:,rest75].sum())} "
      f"encoded_missing=0 (bool zero-init; no bs row on grid per NOM all-missing + builder)")
print(f"  REST75 meta: in_meta={sum(syms[j] in meta for j in rest75)} no_meta={sum(syms[j] not in meta for j in rest75)} "
      f"status={dict(Counter((meta.get(syms[j]) or {}).get('status','NO_META') for j in rest75))} "
      f"outDate_year={dict(sorted(Counter(meta[syms[j]]['outDate'][:4] for j in rest75 if syms[j] in meta).items()))} "
      f"outDate_max={max(meta[syms[j]]['outDate'] for j in rest75 if syms[j] in meta)} panel_start={days[0]} "
      f"ST_in_meta_name={sum('ST' in meta[syms[j]]['name'] for j in rest75 if syms[j] in meta)}")
print(f"  REST75 idx_lt3223_old_grid={sum(j<3223 for j in rest75)} idx_ge3223_added223={sum(j>=3223 for j in rest75)} "
      f"no_meta_all_old_grid={all(j<3223 for j in rest75 if syms[j] not in meta)} "
      f"targets_idx={[int(i) for i in frozen2]} (both in added223)")
print("NOTE last-row isST=False with finite NOM: bs row existed that day per builder inference, "
      "so flip is in source row not zero-init default; raw daily_bs row UNVERIFIED (no pyarrow). "
      "V missing mechanism in full5 cache UNVERIFIED (builder not located). "
      "meta snapshot date/outDate semantics beyond header UNVERIFIED. "
      "75 no-meta listing/delist history UNVERIFIED; in-meta 26 outDate all before panel start.")
print("formal_pass=0 (last-row/truncation audit only, no filter, no frozen change, no threshold scan, no pass report)")
print("rolling_OOS=UNVERIFIED(not run; no true OOS, paper 0/30)")

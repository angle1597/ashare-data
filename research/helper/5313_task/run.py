#!/usr/bin/env python3
"""5313 sh600485/sh600677冻结价行构成审计(续5308): 两只冻结价起止/isST格/量恒0段
与77只其余75只对照,只审计不立过滤、不改冻结、不扫阈值; formal_pass=0.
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
assert len(rest75) == 75 and len(frozen2) == 2
assert [syms[i] for i in frozen2] == ["sh600485", "sh600677"], [syms[i] for i in frozen2]
assert len(never77) == len(rest75) + len(frozen2) == 75 + 2
print("RECONCILE OK: records0=253 never77=77=75_all_missing+2_frozen(sh600485,sh600677) "
      "noSWstd=242 mapped=2951 unmapped=495 (same as 5308)")

def runs(mask):
    """contiguous True runs -> [(start_idx,end_idx,len)] inclusive"""
    out, t = [], 0
    m = np.asarray(mask, dtype=bool)
    while t < len(m):
        if m[t]:
            a = t
            while t < len(m) and m[t]: t += 1
            out.append((a, t - 1, t - a))
        else:
            t += 1
    return out
def fmt_runs(rr):
    return ";".join(f"{days[a]}..{days[b]} len={n}" for a, b, n in rr) if rr else "none"
def const_runs(arr_col):
    """runs of finite & constant value -> [(a,b,len,value)]"""
    out, t = [], 0
    while t < T:
        if np.isfinite(arr_col[t]):
            a, val = t, arr_col[t]
            while t < T and np.isfinite(arr_col[t]) and arr_col[t] == val: t += 1
            out.append((a, t - 1, t - a, float(val)))
        else:
            t += 1
    return out
def fmt_const(rr):
    return ";".join(f"{days[a]}..{days[b]} len={n} val={v:.4f}" for a, b, n, v in rr) if rr else "none"

day_year = np.array([int(x[:4]) for x in days])
for i in frozen2:
    fc = finite_cells(i)
    any_fin = np.zeros(T, dtype=bool)
    for _, arr in FIELDS: any_fin |= np.isfinite(arr[:, i])
    finC = np.where(np.isfinite(C[:, i]))[0]
    a, b = int(finC[0]), int(finC[-1])
    print(f"\nTARGET {syms[i]} panel_rows={T} {days[0]}..{days[-1]}")
    print(f"  finite_cells={fc}")
    print(f"  missing_cells=" + str({k: T - v for k, v in fc.items()}))
    for name, arr in FIELDS:
        vals = arr[np.isfinite(arr[:, i]), i]
        print(f"  FIELD {name} finite={len(vals)} missing={T-len(vals)} "
              f"unique_finite={[round(float(x),4) for x in np.unique(vals)]} "
              f"span={(days[np.where(np.isfinite(arr[:,i]))[0][0]]+'..'+days[np.where(np.isfinite(arr[:,i]))[0][-1]]) if len(vals) else 'none'}")
    print(f"  any_field_finite_rows={int(any_fin.sum())} span={days[np.where(any_fin)[0][0]]}..{days[np.where(any_fin)[0][-1]]} "
          f"head_missing_rows={a} tail_missing_after_last_C={T-1-b} "
          f"tail_span={days[b+1] if b+1<T else 'none'}..{days[-1] if b+1<T else 'none'}")
    print(f"  C_finite_span={days[a]}..{days[b]} span_len={b-a+1} finite_C={len(finC)} "
          f"C_missing_inside_span={int((~np.isfinite(C[a:b+1,i])).sum())} "
          f"C_missing_inside_runs={fmt_runs(runs(np.concatenate([np.zeros(a,bool),~np.isfinite(C[a:b+1,i]),np.zeros(T-b-1,bool)])))}")
    print(f"  frozen_C_const_runs={fmt_const(const_runs(C[:, i]))}")
    print(f"  frozen_O_const_runs={fmt_const(const_runs(O[:, i]))}")
    print(f"  frozen_H_const_runs={fmt_const(const_runs(H[:, i]))}")
    print(f"  frozen_L_const_runs={fmt_const(const_runs(L[:, i]))}")
    print(f"  frozen_NOM_const_runs={fmt_const(const_runs(NOM[:, i]))}")
    vfin, vzero = np.isfinite(V[:, i]), np.isfinite(V[:, i]) & (V[:, i] == 0)
    vpos = np.isfinite(V[:, i]) & (V[:, i] > 0)
    print(f"  V finite={int(vfin.sum())} V_eq0={int(vzero.sum())} V_pos={int(vpos.sum())} V_missing={int((~vfin).sum())} "
          f"V_missing_inside_C_span={int((~vfin[a:b+1]).sum())}")
    print(f"  V_eq0_runs={fmt_runs(runs(vzero))}")
    print(f"  V_missing_runs={fmt_runs(runs(~vfin))}")
    afin = np.isfinite(AMT[:, i])
    print(f"  amt finite={int(afin.sum())} amt_eq0={int((afin&(AMT[:,i]==0)).sum())} "
          f"amt_pos={int((afin&(AMT[:,i]>0)).sum())} amt_missing={int((~afin).sum())} "
          f"amt_missing_inside_C_span={int((~afin[a:b+1]).sum())} "
          f"amt_unique_finite={[round(float(x),4) for x in np.unique(AMT[afin,i])]}")
    print(f"  amt_missing_runs={fmt_runs(runs(~afin))}")
    st = ISST[:, i]; cfin = np.isfinite(C[:, i])
    print(f"  isST True(1)={int(st.sum())} False(0)={int((~st).sum())} encoded_missing=0 "
          f"(bool no NaN encoding) False_with_finite_C={int(((~st)&cfin).sum())} "
          f"False_without_finite_C={int(((~st)&~cfin).sum())} "
          f"True_with_finite_C={int((st&cfin).sum())} True_without_finite_C={int((st&~cfin).sum())}")
    print(f"  isST_True_runs={fmt_runs(runs(st))}")
    print(f"  isST_False_runs={fmt_runs(runs(~st))}")
    trans = [(t, bool(st[t-1]), bool(st[t])) for t in range(1, T) if st[t] != st[t-1]]
    print(f"  isST_transitions={[(days[t], f'{int(x)}->{int(y)}') for t,x,y in trans]} n={len(trans)} "
          f"(panel starts isST={int(st[0])} on {days[0]}; no pre-panel value, UNVERIFIED)")
    # mutually exclusive row partition (sums to T)
    part = {
        "C_finite_V_eq0": int((cfin & vzero).sum()),
        "C_finite_V_missing": int((cfin & ~vfin).sum()),
        "C_finite_V_pos_normal_traded": int((cfin & vpos).sum()),
        "C_missing_any": int((~cfin).sum()),
    }
    assert sum(part.values()) == T
    print(f"  row_partition={part} sum={sum(part.values())} traded_Cfinite_Vpos={int(traded[:,i].sum())}")
    print(f"  cross_Cfinite_Veq0_isSTTrue={int((cfin&vzero&st).sum())} "
          f"Cfinite_Vmissing_isSTTrue={int((cfin&~vfin&st).sum())} "
          f"Cfinite_Vmissing_isSTFalse={int((cfin&~vfin&~st).sum())} "
          f"Cmissing_isSTTrue={int((~cfin&st).sum())} Cmissing_isSTFalse={int((~cfin&~st).sum())}")
    yearly = {int(y): (int((cfin & (day_year == y)).sum()), int((st & (day_year == y)).sum()),
                        int((vzero & (day_year == y)).sum()))
              for y in sorted(set(day_year.tolist()))}
    print(f"  yearly_(finiteC,isSTTrue,Veq0)={yearly}")

# ---------- other 75: missingness appearance ----------
print(f"\nREST75 n={len(rest75)} codes={[syms[i] for i in rest75]}")
for name, arr in FIELDS:
    per = np.isfinite(arr[:, rest75]).sum(0)
    print(f"  REST75 FIELD {name} stocks_with_finite={int((per>0).sum())}/75 finite_cells={int(per.sum())} "
          f"missing_cells={75*T-int(per.sum())}")
per_st = ISST[:, rest75].sum(0)
print(f"  REST75 isST True_stocks={int((per_st>0).sum())}/75 True_cells={int(per_st.sum())} "
      f"False_cells={75*T-int(per_st.sum())} encoded_missing=0 (bool; False w/o price row UNVERIFIED non-ST)")
n_fields_present = Counter()
for i in rest75:
    n_fields_present[sum(1 for v in finite_cells(i).values() if v > 0)] += 1
print(f"  REST75 n_numeric_fields_with_any_finite_per_stock={dict(sorted(n_fields_present.items()))} "
      f"all7_missing={n_fields_present.get(0,0)}/75 partial_missing={75-n_fields_present.get(0,0)}/75")
print(f"  REST75 traded_rows_total={int(traded[:,rest75].sum())} Vpos_cells={int((np.nan_to_num(V[:,rest75])>0).sum())}")
# 77 as a whole, for the normal-traded contrast
print(f"NEVER77 total finite_C_cells={int(np.isfinite(C[:,never77]).sum())} "
      f"Veq0_cells={int((np.isfinite(V[:,never77])&(V[:,never77]==0)).sum())} "
      f"Vpos_cells={int((np.nan_to_num(V[:,never77])>0).sum())} "
      f"traded_rows={int(traded[:,never77].sum())} isST_True_cells={int(ISST[:,never77].sum())} "
      f"amt_finite_cells={int(np.isfinite(AMT[:,never77]).sum())} "
      f"amt_missing_cells={77*T-int(np.isfinite(AMT[:,never77]).sum())}")
print("NOTE frozen price rows observed only; true suspension/delist/ST status and pre/post-panel "
      "history UNVERIFIED; 75 all-missing year/price/ST UNVERIFIED not 0/non-ST; "
      "isST False without finite price row is not verified non-ST")
print("formal_pass=0 (row-composition audit only, no filter, no frozen change, no threshold scan, no pass report)")
print("rolling_OOS=UNVERIFIED(not run; no true OOS, paper 0/30)")

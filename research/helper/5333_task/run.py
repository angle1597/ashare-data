#!/usr/bin/env python3
"""5333 V缺失段vm=1四只构成审计(续5328): vm=1的4只段前V=0编码段长与vm>1的40只对照. 5328主体原样复用, 文末增[5333]段. 只审计不立过滤、不改冻结、不扫阈值、不报过线; formal_pass=0.
复用5318口径: 截尾=末个有限C行在面板末日前; 同型44=末行V缺失且
isST前行True->末行False. V恒0段=末行紧邻之前连续(V有限且V==0)行数
(5318 run_before口径); 另报全程V=0格与全程最长V恒0段作补充.
records0/75只/两只冻结对账沿5318(19源SW映射+fetch_cache分类).
[5328] V缺失段=含末行连续V缺失行数(5323 Vmiss_run_incl_last口径);
末行前段长=含末行段长-1, 两者并报防口径混淆. 只审计不立过滤."""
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
TURN = np.load(f"{W}/turn_aligned_v2.npz", allow_pickle=True)["turn"].astype(float)
T, N = C.shape
code6 = [s[-6:] for s in syms]
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
print(f"panel T={T} N={N} {days[0]}..{days[-1]}")

# ---------- 5318 verbatim: SW map + fetch class (records0 reconciliation) ----------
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
for _f in sorted(glob.glob(f"{WS}/helper*/sw_rows_*.csv") +
                 glob.glob(f"{WS}/helper*/out/sw_rows_*.csv")):
    sw_sources.append((os.path.basename(_f), load_sw(_f)))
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

meta = {r["code"].replace(".", ""): r
        for r in csv.DictReader(open(f"{W}/data/meta.csv", encoding="utf-8"))}
print(f"meta rows={len(meta)} panel_syms_not_in_meta={sum(s not in meta for s in syms)} "
      f"(meta snapshot date UNVERIFIED)")

rec0 = [i for i in range(N) if cls[i] == "200_records0"]
never77 = [i for i in rec0 if not traded[:, i].any()]
FIELDS = [("O", O), ("C", C), ("H", H), ("L", L), ("V", V), ("NOM", NOM), ("amt", AMT), ("turn", TURN)]
def all_missing(i):
    return all(int(np.isfinite(a[:, i]).sum()) == 0 for _, a in FIELDS[:7]) and int(ISST[:, i].sum()) == 0
rest75 = [i for i in never77 if all_missing(i)]
frozen2 = [i for i in never77 if not all_missing(i)]
assert len(rec0) == 253 and len(never77) == 77 and len(rest75) == 75
assert [syms[i] for i in frozen2] == ["sh600485", "sh600677"]

last = np.full(N, -1); first = np.full(N, -1)
for j in range(N):
    f = np.where(np.isfinite(C[:, j]))[0]
    if len(f): first[j], last[j] = f[0], f[-1]
none75 = [j for j in range(N) if last[j] < 0]
ended = [j for j in range(N) if 0 <= last[j] < T - 1]
alive = [j for j in range(N) if last[j] == T - 1]
assert sorted(none75) == sorted(rest75)
assert (len(none75), len(ended), len(alive)) == (75, 179, 3192)
print(f"RECONCILE records0=253 never77=75_all_missing+2_frozen no_finite_C={len(none75)}(=rest75) "
      f"ended179={len(ended)} last_eq_panel_end={len(alive)} sum={len(none75)+len(ended)+len(alive)}")

def vclass(arr, t, j):
    x = arr[t, j]
    return "miss" if not np.isfinite(x) else ("zero" if x == 0 else "pos")
def out_rel(j):
    m = meta.get(syms[j])
    if m is None: return "no_meta"
    if not m["outDate"]: return "meta_no_outDate"
    if m["outDate"] == days[last[j]]: return "outDate_eq_last"
    return "outDate_after_last" if m["outDate"] > days[last[j]] else "outDate_before_last"

groups = {
    "pos108": [j for j in ended if vclass(V, last[j], j) == "pos"],
    "flip44": [j for j in ended if vclass(V, last[j], j) == "miss"
               and ISST[last[j]-1, j] and not ISST[last[j], j]],
    "stay27": [j for j in ended if vclass(V, last[j], j) == "miss" and ISST[last[j], j]],
}
assert [len(g) for g in groups.values()] == [108, 44, 27]
assert sum(len(g) for g in groups.values()) == 179
g44 = groups["flip44"]
other42 = [j for j in g44 if j not in frozen2]
assert len(other42) == 42 and all(j in g44 for j in frozen2)
print(f"RECONCILE ended179=pos108+flip44+stay27 flip44=other42+frozen2"
      f"({[syms[j] for j in frozen2]})")

def run_before(j, kind):
    b = int(last[j])
    if kind == "V0":
        k = b - 1
        while k >= 0 and np.isfinite(V[k, j]) and V[k, j] == 0: k -= 1
        return b - 1 - k
    if kind == "Cconst":
        k = b
        while k >= 0 and np.isfinite(C[k, j]) and C[k, j] == C[b, j]: k -= 1
        return b - k
    if kind == "isSTtrue":
        k = b - 1
        while k >= 0 and ISST[k, j]: k -= 1
        return b - 1 - k
    if kind == "Vmiss":
        k = b
        while k >= 0 and not np.isfinite(V[k, j]): k -= 1
        return b - k
    raise ValueError(kind)
def longest_run(mask_col):
    best = cur = 0
    for x in mask_col:
        cur = cur + 1 if x else 0
        best = max(best, cur)
    return best
def stats(vals):
    a = np.array(vals, dtype=float)
    return (f"n={len(a)} min={a.min():.4f} p10={np.percentile(a,10):.4f} "
            f"median={np.median(a):.4f} p90={np.percentile(a,90):.4f} max={a.max():.4f} "
            f"mean={a.mean():.4f}")
def stats_int(vals):
    a = np.array(vals, dtype=float)
    return (f"n={len(a)} min={int(a.min())} p10={np.percentile(a,10):.4f} "
            f"median={np.median(a):.4f} p90={np.percentile(a,90):.4f} max={int(a.max())} "
            f"mean={a.mean():.4f}")

# assertions vs 5318
v0 = {j: run_before(j, "V0") for j in g44}
assert (v0[frozen2[0]], v0[frozen2[1]]) == (160, 111)
assert max(v0[j] for j in other42) == 19
assert max(run_before(j, "Cconst") for j in other42) == 58
assert (run_before(frozen2[0], "Cconst"), run_before(frozen2[1], "Cconst")) == (161, 112)
print("RECONCILE frozen V0_run=160/111 other42 V0_max=19 Cconst_max=58 frozen Cconst=161/112 (same as 5318)")

for label, g in [("ALL44", g44), ("OTHER42", other42), ("FROZEN2", frozen2)]:
    yrs = Counter(days[last[j]][:4] for j in g)
    print(f"\n{label} n={len(g)} last_year={dict(sorted(yrs.items()))} "
          f"period2021-23={sum(2021<=int(days[last[j]][:4])<=2023 for j in g)} "
          f"period2024-26={sum(2024<=int(days[last[j]][:4])<=2026 for j in g)} "
          f"last_range={min(days[last[j]] for j in g)}..{max(days[last[j]] for j in g)}")
    print(f"{label} V0_run_before_last {stats_int([v0[j] for j in g])} "
          f"dist={dict(sorted(Counter(v0[j] for j in g).items()))}")
    print(f"{label} Cconst_run_incl_last {stats_int([run_before(j,'Cconst') for j in g])}")
    print(f"{label} isSTtrue_run_before_last {stats_int([run_before(j,'isSTtrue') for j in g])}")
    print(f"{label} Vmiss_run_incl_last {stats_int([run_before(j,'Vmiss') for j in g])}")
    print(f"{label} ever_traded={sum(bool(traded[:,j].any()) for j in g)}/{len(g)} "
          f"never={sum(not traded[:,j].any() for j in g)} "
          f"traded_days {stats_int([int(traded[:,j].sum()) for j in g])}")
    print(f"{label} finite_C_rows {stats_int([int(np.isfinite(C[:,j]).sum()) for j in g])} "
          f"first_at_panel_start={sum(first[j]==0 for j in g)}/{len(g)}")
    print(f"{label} lastC {stats([C[last[j],j] for j in g])} "
          f"lastC_lt1={sum(C[last[j],j]<1 for j in g)} lastC_lt3={sum(C[last[j],j]<3 for j in g)} "
          f"lastC_ge3={sum(C[last[j],j]>=3 for j in g)}")
    print(f"{label} lastNOM {stats([NOM[last[j],j] for j in g])} "
          f"lastNOM_lt1={sum(NOM[last[j],j]<1 for j in g)} lastNOM_lt3={sum(NOM[last[j],j]<3 for j in g)}")
    print(f"{label} lastrow V={dict(Counter(vclass(V,last[j],j) for j in g))} "
          f"amt={dict(Counter(vclass(AMT,last[j],j) for j in g))} "
          f"turn={dict(Counter(vclass(TURN,last[j],j) for j in g))} "
          f"OHL_NOM_finite={[sum(bool(np.isfinite(a[last[j],j])) for j in g) for a in (O,H,L,NOM)]} "
          f"isST_prev_last={dict(Counter((bool(ISST[last[j]-1,j]),bool(ISST[last[j],j])) for j in g))} "
          f"prevV={dict(Counter(vclass(V,last[j]-1,j) for j in g))} "
          f"lastC_eq_prevC={sum(C[last[j],j]==C[last[j]-1,j] for j in g)}/{len(g)} "
          f"last_OHLC_all_equal={sum(O[last[j],j]==C[last[j],j]==H[last[j],j]==L[last[j],j] for j in g)}/{len(g)}")
    print(f"{label} isST_True_cells {stats_int([int(ISST[:,j].sum()) for j in g])} "
          f"isST_True_share_of_finiteC {stats([ISST[:,j].sum()/max(np.isfinite(C[:,j]).sum(),1) for j in g])}")
    print(f"{label} total_Vzero_cells {stats_int([int((np.isfinite(V[:,j])&(V[:,j]==0)).sum()) for j in g])} "
          f"longest_V0_run_anywhere {stats_int([longest_run(np.isfinite(V[:,j])&(V[:,j]==0)) for j in g])} "
          f"total_Vmiss_cells {stats_int([int((~np.isfinite(V[:,j])).sum()) for j in g])}")
    print(f"{label} meta status={dict(Counter((meta.get(syms[j]) or {}).get('status','NO_META') for j in g))} "
          f"out_rel={dict(Counter(out_rel(j) for j in g))} "
          f"ST_in_meta_name={sum('ST' in (meta.get(syms[j]) or {}).get('name','') for j in g)}/{len(g)} "
          f"prefix={dict(sorted(Counter(code6[j][:3] for j in g).items()))} "
          f"exchange={dict(Counter(syms[j][:2] for j in g))} "
          f"fetch_class={dict(Counter(cls[j] for j in g))}")

# V0>0 members in detail (the only nonzero tail)
print("\nV0_POSITIVE members (all44):")
for j in sorted(g44, key=lambda j: -v0[j]):
    if v0[j] > 0:
        print(f"  {syms[j]} last={days[last[j]]} V0_run={v0[j]} Cconst={run_before(j,'Cconst')} "
              f"lastC={C[last[j],j]:.4f} lastNOM={NOM[last[j],j]:.4f} ever={bool(traded[:,j].any())} "
              f"traded_days={int(traded[:,j].sum())} isST_True={int(ISST[:,j].sum())} "
              f"meta_name={(meta.get(syms[j]) or {}).get('name')}")
print(f"V0_ZERO count all44={sum(v0[j]==0 for j in g44)} other42={sum(v0[j]==0 for j in other42)} "
      f"(prev row V missing, so run breaks immediately; not a filter)")

# gap from last traded day to last row (other42 all ever traded)
for label, g in [("OTHER42", other42), ("FROZEN2", frozen2)]:
    gaps = []
    for j in g:
        td = np.where(traded[:, j])[0]
        gaps.append(int(last[j] - td[-1]) if len(td) else None)
    finite_gaps = [x for x in gaps if x is not None]
    if finite_gaps:
        print(f"{label} lastrow_minus_last_traded_rows {stats_int(finite_gaps)} "
              f"dist_top={Counter(finite_gaps).most_common(5)}")
    else:
        print(f"{label} lastrow_minus_last_traded_rows UNVERIFIED(no traded day)")

print("\nALL44 per-stock (code last lastC lastNOM V0run Cconst isSTrun Vmissrun ever traded_days finiteC isSTTrue prevV fetch):")
for j in sorted(g44, key=lambda j: days[last[j]]):
    print(f"  {syms[j]} {days[last[j]]} C={C[last[j],j]:.4f} NOM={NOM[last[j],j]:.4f} "
          f"V0={v0[j]} Cconst={run_before(j,'Cconst')} isSTrun={run_before(j,'isSTtrue')} "
          f"Vmissrun={run_before(j,'Vmiss')} ever={int(bool(traded[:,j].any()))} "
          f"tdays={int(traded[:,j].sum())} finiteC={int(np.isfinite(C[:,j]).sum())} "
          f"isSTTrue={int(ISST[:,j].sum())} prevV={vclass(V,last[j]-1,j)} fetch={cls[j]} "
          f"name={(meta.get(syms[j]) or {}).get('name')}")

# 75 contrast (compact, same as 5318)
# ================= [5328] V缺失段构成审计(续5323) =================
# 口径: vm=含末行连续V缺失行数(5323 Vmiss_run_incl_last); 末行前=vm-1.
vm = {j: run_before(j, "Vmiss") for j in g44}
gt1_40 = [j for j in other42 if vm[j] > 1]
len1_other = [j for j in other42 if vm[j] == 1]
# 对账断言(与5323一致): 44=42+2, 中位25.0/25.5, 冻结各1
assert len(g44) == 44 and len(other42) == 42 and len(frozen2) == 2
assert float(np.median([vm[j] for j in g44])) == 25.0
assert float(np.median([vm[j] for j in other42])) == 25.5
assert [vm[j] for j in frozen2] == [1, 1]
assert len(gt1_40) == 40 and len(len1_other) == 2
assert sorted(syms[j] for j in len1_other) == ["sh600247", "sh600978"]
assert min(vm[j] for j in gt1_40) == 9 and max(vm[j] for j in g44) == 57
assert all(bool(traded[:, j].any()) for j in other42)
assert all(not traded[:, j].any() for j in frozen2)
print("\n[5328] RECONCILE 44=42ever_traded+2frozen vm_median44=25.0 vm_median42=25.5 "
      "frozen_vm=[1,1] other42=40(vm>1)+2(vm=1:sh600247/sh600978) vm_min_gt1=9 vm_max=57 (same as 5323)")

def vm_stats(label, g):
    a = np.array([vm[j] for j in g], dtype=float)
    bins = [(1, 1), (2, 9), (10, 19), (20, 29), (30, 39), (40, 49), (50, 10**9)]
    bin_str = {("1" if lo == hi else f"{lo}-{hi}" if hi < 10**9 else "50+"):
               int(sum(lo <= v <= hi for v in a)) for lo, hi in bins}
    print(f"[5328] {label} n={len(g)} vm_incl_last {stats_int([vm[j] for j in g])} "
          f"p25={np.percentile(a,25):.4f} p75={np.percentile(a,75):.4f} sd_pop={a.std():.4f}")
    print(f"[5328] {label} vm_before_last(=vm-1) median={np.median(a-1):.4f} "
          f"min={int((a-1).min())} max={int((a-1).max())} mean={(a-1).mean():.4f}")
    print(f"[5328] {label} vm_hist={dict(sorted(Counter(vm[j] for j in g).items()))} bins={bin_str} "
          f"sorted={sorted(vm[j] for j in g)}")
for _label, _g in [("ALL44", g44), ("OTHER42_ever", other42), ("GT1_40", gt1_40),
                   ("LEN1_OTHER2", len1_other), ("FROZEN2", frozen2)]:
    vm_stats(_label, _g)

# 段内构成: 段行=[last-vm+1, last]; 逐格样貌
for label, g in [("ALL44", g44), ("OTHER42_ever", other42), ("GT1_40", gt1_40),
                 ("LEN1_OTHER2", len1_other), ("FROZEN2", frozen2)]:
    seg = {j: slice(int(last[j]) - vm[j] + 1, int(last[j]) + 1) for j in g}
    rows = sum(vm[j] for j in g)
    def cnt(arr, fn, seg=seg, g=g):
        return int(sum(int(fn(arr[seg[j], j]).sum()) for j in g))
    ohlc_eq = int(sum(int(((O[seg[j], j] == C[seg[j], j]) & (H[seg[j], j] == C[seg[j], j])
                           & (L[seg[j], j] == C[seg[j], j])).sum()) for j in g))
    print(f"[5328] {label} seg_rows={rows} C_finite={cnt(C, np.isfinite)} O_finite={cnt(O, np.isfinite)} "
          f"NOM_finite={cnt(NOM, np.isfinite)} V_miss={cnt(V, lambda a: ~np.isfinite(a))} "
          f"amt_miss={cnt(AMT, lambda a: ~np.isfinite(a))} turn_miss={cnt(TURN, lambda a: ~np.isfinite(a))} "
          f"isST_True_cells={cnt(ISST, lambda a: a)} OHLC_all_eq_C={ohlc_eq} "
          f"segC_all_eq_lastC_stocks={sum(bool(np.all(C[seg[j], j] == C[last[j], j])) for j in g)}/{len(g)}")
    before = {j: int(last[j]) - vm[j] for j in g}
    assert all(before[j] >= 0 for j in g)
    print(f"[5328] {label} before_seg V={dict(Counter(vclass(V, before[j], j) for j in g))} "
          f"amt={dict(Counter(vclass(AMT, before[j], j) for j in g))} "
          f"turn={dict(Counter(vclass(TURN, before[j], j) for j in g))} "
          f"isST={dict(Counter(bool(ISST[before[j], j]) for j in g))} "
          f"C_finite={sum(bool(np.isfinite(C[before[j], j])) for j in g)}/{len(g)} "
          f"beforeC_eq_lastC={sum(C[before[j], j] == C[last[j], j] for j in g)}/{len(g)} "
          f"segstart_isST={dict(Counter(bool(ISST[before[j]+1, j]) for j in g))} "
          f"segstart_range={min(days[before[j]+1] for j in g)}..{max(days[before[j]+1] for j in g)} "
          f"segstart_year={dict(sorted(Counter(days[before[j]+1][:4] for j in g).items()))}")
assert sum(vm[j] for j in g44) == 1107 and sum(vm[j] for j in other42) == 1105
assert sum(int(ISST[int(last[j])-vm[j]+1:int(last[j])+1, j].sum()) for j in g44) == 1107 - 44
print("[5328] RECONCILE seg_rows44=1107 seg_rows42=1105 frozen_seg_rows=2 "
      "isST_True_in_seg44=1063(=1107-44, only last row False per stock)")

# 与末成交行距 / 价格恒定段的关系(恒等式核对, 非过滤)
for label, g in [("OTHER42_ever", other42), ("GT1_40", gt1_40), ("LEN1_OTHER2", len1_other), ("FROZEN2", frozen2)]:
    gap_minus_vm, cconst_minus_vm = [], []
    for j in g:
        td = np.where(traded[:, j])[0]
        gap_minus_vm.append(int(last[j] - td[-1]) - vm[j] if len(td) else None)
        cconst_minus_vm.append(run_before(j, "Cconst") - vm[j])
    print(f"[5328] {label} (lastrow_minus_last_traded)-vm dist="
          f"{dict(sorted(Counter(gap_minus_vm).items(), key=lambda kv: str(kv[0])))} "
          f"Cconst_minus_vm dist={dict(sorted(Counter(cconst_minus_vm).items()))}")
assert all(int(last[j] - np.where(traded[:, j])[0][-1]) == vm[j] for j in gt1_40)
assert all(run_before(j, "Cconst") - vm[j] == 1 for j in gt1_40)
print("[5328] RECONCILE GT1_40: lastrow-last_traded==vm for 40/40 (seg starts right after last traded row); "
      "Cconst==vm+1 for 40/40 (before-seg row C also equals lastC)")

# 末行年份分组(42只)与全程V缺失段背景(有限C跨度内)
for y in sorted(set(days[last[j]][:4] for j in other42)):
    vals = [vm[j] for j in other42 if days[last[j]][:4] == y]
    print(f"[5328] OTHER42 last_year={y} n={len(vals)} vm_sorted={sorted(vals)} median={np.median(vals):.4f}")
for label, g in [("ALL44", g44), ("OTHER42_ever", other42), ("FROZEN2", frozen2)]:
    nruns, tot, longest, term_is_longest, earlier_longer = [], [], [], 0, []
    for j in g:
        miss = ~np.isfinite(V[first[j]:last[j]+1, j])
        runs, cur = [], 0
        for x in miss:
            if x: cur += 1
            elif cur: runs.append(cur); cur = 0
        if cur: runs.append(cur)
        nruns.append(len(runs)); tot.append(int(miss.sum())); longest.append(max(runs))
        term_is_longest += int(max(runs) == vm[j])
        if max(runs) > vm[j]: earlier_longer.append((syms[j], vm[j], runs))
    print(f"[5328] {label} in_finiteC_span Vmiss_runs_per_stock={dict(sorted(Counter(nruns).items()))} "
          f"total_Vmiss_cells {stats_int(tot)} longest_Vmiss_run {stats_int(longest)} "
          f"terminal_seg_is_longest={term_is_longest}/{len(g)} earlier_run_longer={earlier_longer}")
print("[5328] NOTE vm bins/hist descriptive only; V-missing vs V=0 are encoding appearances, "
      "true suspension/delist/ST status UNVERIFIED; no filter/threshold from vm length.")


# ================= [5333] vm=1四只段前V=0编码段构成审计(续5328) =================
# 口径: vm=含末行连续V缺失行数; vm=1组4只(曾成交2+冻结2), 对照vm>1组40只(全曾成交).
# 段前V=0段长 = 紧邻V缺失段首行之前、连续(V有限且V==0)行数.
# 对vm=1者段首即末行, 该长即5323/5328的V0_run_before_last; 对vm>1者段前行为成交行, 该长应为0.
vm1_4 = [j for j in g44 if vm[j] == 1]
assert len(vm1_4) == 4 and len(gt1_40) == 40 and len(vm1_4) + len(gt1_40) == 44
assert sorted(syms[j] for j in vm1_4) == ["sh600247", "sh600485", "sh600677", "sh600978"]
assert sorted(v0[j] for j in vm1_4) == [17, 19, 111, 160]
assert all(v0[j] == 0 for j in gt1_40)
assert sum(bool(traded[:, j].any()) for j in vm1_4) == 2
assert all(bool(traded[:, j].any()) for j in gt1_40)
print("\n[5333] RECONCILE vm1_4=4(sh600247/sh600978 ever + sh600485/sh600677 frozen) gt1_40=40 4+40=44 "
      "vm1 V0_run_before_last sorted=[17,19,111,160] gt1 V0_run_before_last all 0 (same as 5328)")

def run_ending_at(j, end, kind):
    """连续段长, 以end行为末行; end<0返回0."""
    if end < 0: return 0
    k = end
    if kind == "V0":
        while k >= 0 and np.isfinite(V[k, j]) and V[k, j] == 0: k -= 1
    elif kind == "amt0":
        while k >= 0 and np.isfinite(AMT[k, j]) and AMT[k, j] == 0: k -= 1
    elif kind == "turnmiss":
        while k >= 0 and not np.isfinite(TURN[k, j]): k -= 1
    elif kind == "Vmiss":
        while k >= 0 and not np.isfinite(V[k, j]): k -= 1
    elif kind == "Cconst_last":
        while k >= 0 and np.isfinite(C[k, j]) and C[k, j] == C[last[j], j]: k -= 1
    elif kind == "isSTtrue":
        while k >= 0 and ISST[k, j]: k -= 1
    else: raise ValueError(kind)
    return end - k

def runs_in_span(j, mask):
    """有限C跨度[first,last]内mask连续段长列表(按时间序)."""
    runs, cur = [], 0
    for x in mask[first[j]:last[j]+1]:
        if x: cur += 1
        elif cur: runs.append(cur); cur = 0
    if cur: runs.append(cur)
    return runs

# 段前编码段长对照(核心): V0 / amt0 / turn缺失, 均以段前一行为末行计
for label, g in [("VM1_4", vm1_4), ("VM1_EVER2", len1_other), ("VM1_FROZEN2", frozen2), ("GT1_40", gt1_40)]:
    before = {j: int(last[j]) - vm[j] for j in g}  # V缺失段前一行
    v0pre = [run_ending_at(j, before[j], "V0") for j in g]
    amt0pre = [run_ending_at(j, before[j], "amt0") for j in g]
    turnmiss_pre = [run_ending_at(j, before[j], "turnmiss") for j in g]
    print(f"[5333] {label} n={len(g)} vm_sorted={sorted(vm[j] for j in g)} "
          f"pre_seg_V0_run {stats_int(v0pre)} sorted={sorted(v0pre)} "
          f"pre_seg_amt0_run sorted={sorted(amt0pre)} pre_seg_turnmiss_run sorted={sorted(turnmiss_pre)}")
    print(f"[5333] {label} pre_seg_row V={dict(Counter(vclass(V,before[j],j) for j in g))} "
          f"amt={dict(Counter(vclass(AMT,before[j],j) for j in g))} "
          f"turn={dict(Counter(vclass(TURN,before[j],j) for j in g))} "
          f"isST={dict(Counter(bool(ISST[before[j],j]) for j in g))} "
          f"C_eq_lastC={sum(C[before[j],j]==C[last[j],j] for j in g)}/{len(g)} "
          f"pre_seg_date_range={min(days[before[j]] for j in g)}..{max(days[before[j]] for j in g)} "
          f"last_range={min(days[last[j]] for j in g)}..{max(days[last[j]] for j in g)}")
assert [run_ending_at(j, int(last[j])-vm[j], "V0") for j in vm1_4] == [v0[j] for j in vm1_4]
assert all(run_ending_at(j, int(last[j])-vm[j], "V0") == 0 for j in gt1_40)
print("[5333] RECONCILE pre-seg V0 run == V0_run_before_last for vm1_4 (seg start is last row); ==0 for gt1_40/40")

# vm=1四只逐只: V=0段起止/段内逐格/段前一行/末成交
print("[5333] VM1_4 per-stock V0-segment detail:")
for j in sorted(vm1_4, key=lambda j: days[last[j]]):
    b = int(last[j]); L0 = v0[j]; s0 = b - L0  # V0段=[s0, b-1]
    seg = slice(s0, b)
    td = np.where(traded[:, j])[0]
    print(f"  {syms[j]} name={(meta.get(syms[j]) or {}).get('name')} ever={int(bool(traded[:,j].any()))} "
          f"last={days[b]} lastC={C[b,j]:.4f} vm=1 V0_run={L0} V0_seg={days[s0]}..{days[b-1]} "
          f"finiteC={int(np.isfinite(C[:,j]).sum())} first={days[first[j]]} "
          f"V0seg_share_finiteC={L0/int(np.isfinite(C[:,j]).sum()):.4f} "
          f"Cconst_incl_last={run_before(j,'Cconst')} isSTtrue_run_before_last={run_before(j,'isSTtrue')}")
    print(f"    V0seg cells={L0} C_finite={int(np.isfinite(C[seg,j]).sum())} O_finite={int(np.isfinite(O[seg,j]).sum())} "
          f"NOM_finite={int(np.isfinite(NOM[seg,j]).sum())} V_zero={int((np.isfinite(V[seg,j])&(V[seg,j]==0)).sum())} "
          f"amt_zero={int((np.isfinite(AMT[seg,j])&(AMT[seg,j]==0)).sum())} amt_miss={int((~np.isfinite(AMT[seg,j])).sum())} "
          f"turn_miss={int((~np.isfinite(TURN[seg,j])).sum())} turn_finite={int(np.isfinite(TURN[seg,j]).sum())} "
          f"isST_True={int(ISST[seg,j].sum())} OHLC_all_eq_C={int(((O[seg,j]==C[seg,j])&(H[seg,j]==C[seg,j])&(L[seg,j]==C[seg,j])).sum())} "
          f"C_all_eq_lastC={int(np.all(C[seg,j]==C[b,j]))} NOM_allclose_lastC={int(np.allclose(NOM[seg,j],C[b,j]))}")
    pb = s0 - 1  # V0段前一行
    if pb >= 0:
        print(f"    before_V0seg date={days[pb]} V={vclass(V,pb,j)} amt={vclass(AMT,pb,j)} turn={vclass(TURN,pb,j)} "
              f"isST={bool(ISST[pb,j])} C_finite={bool(np.isfinite(C[pb,j]))} "
              f"C={C[pb,j] if np.isfinite(C[pb,j]) else float('nan'):.4f} C_eq_lastC={bool(np.isfinite(C[pb,j]) and C[pb,j]==C[b,j])}")
    else:
        print(f"    before_V0seg NONE(V0 seg starts at panel row0={days[0]})")
    if len(td):
        print(f"    last_traded={days[td[-1]]} last_minus_last_traded={int(b-td[-1])} traded_days={len(td)} "
              f"gap_minus_vm={int(b-td[-1])-vm[j]} (=V0_run check {int(b-td[-1])-vm[j]==L0})")
    else:
        print(f"    last_traded NONE(never traded in panel) traded_days=0")

# 两组全程V=0背景(有限C跨度内): 总格/段数/各段长/最长段位置
for label, g in [("VM1_4", vm1_4), ("VM1_EVER2", len1_other), ("VM1_FROZEN2", frozen2), ("GT1_40", gt1_40)]:
    tot, nruns, longest, all_runs = [], [], [], []
    term_is_longest = 0
    for j in g:
        runs = runs_in_span(j, np.isfinite(V[:, j]) & (V[:, j] == 0))
        tot.append(sum(runs)); nruns.append(len(runs)); longest.append(max(runs) if runs else 0)
        all_runs += runs
        # 末尾V0段(紧邻末行/段前)是否为最长
        term_is_longest += int(bool(runs) and max(runs) == run_ending_at(j, int(last[j])-vm[j], "V0")
                               and run_ending_at(j, int(last[j])-vm[j], "V0") > 0)
    print(f"[5333] {label} in_finiteC_span V0_total_cells {stats_int(tot)} sorted={sorted(tot)} "
          f"V0_runs_per_stock={dict(sorted(Counter(nruns).items()))} "
          f"longest_V0_run {stats_int(longest)} sorted={sorted(longest)} "
          f"all_V0_run_lengths_hist={dict(sorted(Counter(all_runs).items()))} "
          f"pre_seg_V0_is_longest={term_is_longest}/{len(g)}")
    # amt=0 / turn缺失 背景(有限C跨度内总格)
    amt0_tot = [int((np.isfinite(AMT[first[j]:last[j]+1, j]) & (AMT[first[j]:last[j]+1, j] == 0)).sum()) for j in g]
    turnmiss_tot = [int((~np.isfinite(TURN[first[j]:last[j]+1, j])).sum()) for j in g]
    vmiss_tot = [int((~np.isfinite(V[first[j]:last[j]+1, j])).sum()) for j in g]
    print(f"[5333] {label} in_finiteC_span amt0_total sorted={sorted(amt0_tot)} "
          f"turnmiss_total {stats_int(turnmiss_tot)} Vmiss_total {stats_int(vmiss_tot)}")

# gt1_40逐只V0背景明细(供核对: 段前为成交行, V0只在更早出现)
print("[5333] GT1_40 per-stock V0 background (code last vm preV V0_total_in_span V0_runs longest_V0):")
for j in sorted(gt1_40, key=lambda j: days[last[j]]):
    runs = runs_in_span(j, np.isfinite(V[:, j]) & (V[:, j] == 0))
    print(f"  {syms[j]} {days[last[j]]} vm={vm[j]} preV={vclass(V,int(last[j])-vm[j],j)} "
          f"V0_total={sum(runs)} V0_runs={runs} longest_V0={max(runs) if runs else 0}")
print("[5333] VM1_4 per-stock V0 background (code last vm V0_total_in_span V0_runs longest_V0):")
for j in sorted(vm1_4, key=lambda j: days[last[j]]):
    runs = runs_in_span(j, np.isfinite(V[:, j]) & (V[:, j] == 0))
    print(f"  {syms[j]} {days[last[j]]} vm={vm[j]} V0_total={sum(runs)} V0_runs={runs} "
          f"longest_V0={max(runs) if runs else 0}")

# 价格恒定/isST/有限C/成交天数对照(构成, 非过滤)
for label, g in [("VM1_4", vm1_4), ("GT1_40", gt1_40)]:
    print(f"[5333] {label} Cconst_incl_last {stats_int([run_before(j,'Cconst') for j in g])} "
          f"sorted={sorted(run_before(j,'Cconst') for j in g)} "
          f"Cconst_minus_vm_sorted={sorted(run_before(j,'Cconst')-vm[j] for j in g)} "
          f"Cconst_minus_(vm+V0pre)_sorted={sorted(run_before(j,'Cconst')-vm[j]-run_ending_at(j,int(last[j])-vm[j],'V0') for j in g)}")
    print(f"[5333] {label} isSTtrue_run_before_last {stats_int([run_before(j,'isSTtrue') for j in g])} "
          f"finiteC {stats_int([int(np.isfinite(C[:,j]).sum()) for j in g])} "
          f"traded_days {stats_int([int(traded[:,j].sum()) for j in g])} "
          f"lastC {stats([C[last[j],j] for j in g])} last_year={dict(sorted(Counter(days[last[j]][:4] for j in g).items()))} "
          f"prefix={dict(sorted(Counter(code6[j][:3] for j in g).items()))} "
          f"exchange={dict(Counter(syms[j][:2] for j in g))}")
print("[5333] NOTE V=0 vs V-missing are encoding appearances; pre-seg V0 length is not true suspension length; "
      "true suspension/delist/ST status UNVERIFIED; descriptive only, no filter/threshold from vm or V0 length.")


print(f"\nREST75 n={len(rest75)} all_fields_finite_cells=0 isST_True_cells={int(ISST[:,rest75].sum())} "
      f"in_meta={sum(syms[j] in meta for j in rest75)} no_meta={sum(syms[j] not in meta for j in rest75)} "
      f"outDate_year={dict(sorted(Counter(meta[syms[j]]['outDate'][:4] for j in rest75 if syms[j] in meta).items()))}")
print("NOTE percentiles numpy linear interpolation. Last-row isST=False mechanism, meta snapshot/"
      "outDate semantics, true suspension/delist/ST status UNVERIFIED (5318). Descriptive bins only, no filter.")
print("formal_pass=0 (5333 vm=1 four-stock V=0 pre-segment composition audit only, no filter, no threshold scan, no pass report)")
print("rolling_OOS=UNVERIFIED(not run; no true OOS, paper 0/30)")

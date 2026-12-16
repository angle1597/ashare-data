#!/usr/bin/env python3
"""5339 退市股覆盖审计: 逐年退市/消失代理股在样本中的覆盖数与缺失清单.
只记录事实, formal_pass=0, 新增试验0, 不新造策略/过滤.
口径(沿5269/5276, 不猜):
  面板 = 18w-work/data/cache_full5_v2.npz (主板3446只, 2020-09-28..2026-12-08);
         traded = C有限且V>0.
  消失代理(5276) = 2026-11-30窗末20个交易日无成交, 共252只; 非官方退市名单.
  退市标记(5269) = 18w-work/data/meta.csv outDate非空(status=0), 共203只;
         meta无记录49只标未核实, 不判退市/未退市.
  官方退市名单本地无, 写未核实; 同时缺席面板与meta的退市股无法用本地文件自证, 未核实.
逐年: 按outDate年计覆盖(面板内曾成交/退市当年成交/从未成交),
      按最后成交年计消失代理与退市标记股分布, 按样本年计当年成交股构成.
缺失清单: A=outDate但面板从未成交; B=meta无记录(未核实); C=消失代理但无outDate;
          D=outDate但窗末20日仍成交(代理未捕获). 代码全列于output.txt.
"""
import os, csv, collections
import numpy as np

W = os.path.expanduser("~/workspace/18w-work")
meta = {}
for r in csv.DictReader(open(f"{W}/data/meta.csv")):
    meta[r["code"].replace(".", "")] = r
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
C, V = d["C"].astype(float), d["V"].astype(float)
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
pos = {s: i for i, s in enumerate(syms)}
main = [s[-6:][:3] in ("600", "601", "603", "605", "000", "001", "002", "003") for s in syms]
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
first, last, ntrade = {}, {}, {}
for i, s in enumerate(syms):
    idx = np.where(traded[:, i])[0]
    first[s] = days[idx[0]] if len(idx) else None
    last[s] = days[idx[-1]] if len(idx) else None
    ntrade[s] = len(idx)
e = max(i for i, x in enumerate(days) if x <= "2026-11-30")  # 5276窗末
surv = {syms[i] for i in np.where(traded[e - 19:e + 1].any(0))[0]}
gone = [s for s in syms if s not in surv]                    # 消失代理252
delisted = [s for s in syms if meta.get(s, {}).get("outDate")]
unknown = [s for s in syms if s not in meta]
never = [s for s in syms if not last[s]]

print(f"panel T={T} N={N} {days[0]}..{days[-1]} proxy_window_end={days[e]} "
      f"proxy_last20d={days[e-19]}..{days[e]}")
print(f"FUNNEL panel_syms={N} main_prefix={sum(main)} nonmain={N-sum(main)}")
print(f"FUNNEL meta_rows={len(meta)} meta_in_panel={sum(s in pos for s in meta)} "
      f"panel_meta_missing_unknown={len(unknown)}")
print(f"FUNNEL survivor_last20d_traded={len(surv)} disappeared_proxy={len(gone)} "
      f"(5276锚252, 窗末20日无成交代理, 非官方退市名单)")
print(f"FUNNEL outDate_delisted_mark={len(delisted)} (5269锚203) "
      f"ever_traded={sum(bool(last[s]) for s in delisted)} never_traded={sum(not last[s] for s in delisted)}")
print(f"FUNNEL never_traded_in_panel={len(never)} = outDate_never={sum(s in delisted for s in never)} "
      f"+ meta_unknown_never={sum(s in unknown for s in never)} "
      f"+ other_never={sum(s not in delisted and s not in unknown for s in never)}")
# 交叉对账: 消失代理 x 退市标记/meta
print(f"RECONCILE gone252 = outDate_gone={sum(s in delisted for s in gone)} "
      f"+ meta_unknown_gone={sum(s in unknown for s in gone)} "
      f"+ meta_known_no_outDate_gone={sum(s in meta and not meta[s]['outDate'] for s in gone)}")
print(f"RECONCILE outDate203 = gone={sum(s not in surv for s in delisted)} "
      f"+ survivor_proxy={sum(s in surv for s in delisted)}")
print(f"RECONCILE meta_status0={sum(r['status']=='0' for r in meta.values())} "
      f"status1={sum(r['status']=='1' for r in meta.values())} "
      f"outDate_eq_status0={all(bool(r['outDate']) == (r['status']=='0') for r in meta.values())}")
assert len(gone) == 252 and len(surv) == 3194          # 5276锚
assert len(delisted) == 203 and len(unknown) == 49    # 5269锚
assert sum(bool(last[s]) for s in delisted) == 175 and len(never) == 77

# ---- 逐年1: 按outDate年覆盖 ----
print("YEAR_OUTDATE year total ever_traded cov_ever_pct traded_in_outyear cov_inyear_pct never lasttrade_prev_year_or_earlier")
for y in sorted({meta[s]["outDate"][:4] for s in delisted}):
    ds = [s for s in delisted if meta[s]["outDate"].startswith(y)]
    ever = [s for s in ds if last[s]]
    iny = [s for s in ds if any(days[j].startswith(y) for j in np.where(traded[:, pos[s]])[0])]
    prev = [s for s in ever if last[s][:4] < y]
    print(f"YEAR_OUTDATE {y} total={len(ds)} ever_traded={len(ever)} "
          f"cov_ever={len(ever)/len(ds)*100:.1f}% traded_in_outyear={len(iny)} "
          f"cov_inyear={len(iny)/len(ds)*100:.1f}% never={len(ds)-len(ever)} "
          f"lasttrade_before_outyear={len(prev)}"
          + (f" prev_list={','.join(f'{s}(last{last[s]},out{meta[s]['outDate']})' for s in prev)}" if prev else ""))
print(f"YEAR_OUTDATE total={len(delisted)} ever_traded={sum(bool(last[s]) for s in delisted)} "
      f"cov_ever={sum(bool(last[s]) for s in delisted)/len(delisted)*100:.1f}% never={sum(not last[s] for s in delisted)}")

# ---- 逐年2: 最后成交年分布 ----
for tag, pool in [("gone252", gone), ("outDate203", delisted),
                  ("outDate_ever_traded175", [s for s in delisted if last[s]])]:
    dist = collections.Counter(last[s][:4] if last[s] else "never" for s in pool)
    print(f"YEAR_LASTTRADE {tag} n={len(pool)} " +
          " ".join(f"{y}={dist[y]}" for y in sorted(dist)))

# ---- 逐年3: 样本年当年成交股构成 (2020/2026为面板截断年) ----
print("YEAR_SAMPLE year panel_days traded_syms of_which_outDate_eventually of_which_gone252 of_which_meta_unknown")
for y in sorted({x[:4] for x in days}):
    rows = [i for i, x in enumerate(days) if x.startswith(y)]
    tr = {syms[i] for i in np.where(traded[rows].any(0))[0]}
    print(f"YEAR_SAMPLE {y} {days[rows[0]]}..{days[rows[-1]]} days={len(rows)} traded_syms={len(tr)} "
          f"outDate_eventually={sum(s in delisted for s in tr)} gone252={sum(s in gone for s in tr)} "
          f"meta_unknown={sum(s in unknown for s in tr)}")

# ---- 缺失/不一致清单 (全列) ----
A = sorted([s for s in delisted if not last[s]], key=lambda s: meta[s]["outDate"])
print(f"MISSING_A outDate_but_never_traded n={len(A)} outDate_range={meta[A[0]]['outDate']}..{meta[A[-1]]['outDate']} "
      f"out_before_panel_start={sum(meta[s]['outDate'] < days[0] for s in A)}")
print("MISSING_A list=" + ",".join(f"{s}(out{meta[s]['outDate']})" for s in A))
B = sorted(unknown)
print(f"MISSING_B meta_missing_unknown n={len(B)} never_traded={sum(not last[s] for s in B)} "
      f"prefix={dict(sorted(collections.Counter(s[:5] for s in B).items()))} (状态未核实, 不判退市)")
print("MISSING_B list=" + ",".join(B))
Cc = [s for s in gone if s in meta and not meta[s]["outDate"]]
print(f"MISSING_C gone_proxy_no_outDate n={len(Cc)} list=" +
      ",".join(f"{s}(name={meta[s]['name']},status={meta[s]['status']},last={last[s]})" for s in Cc))
D = [s for s in delisted if s in surv]
print(f"MISSING_D outDate_but_survivor_proxy n={len(D)} list=" +
      ",".join(f"{s}(name={meta[s]['name']},out{meta[s]['outDate']},last={last[s]})" for s in D))
print("CAVEAT 官方退市名单本地无=未核实; meta快照日期未核实; 同时缺席面板与meta的退市股数未核实(本地无法自证); "
      "消失代理含长期停牌/未上市交易等非退市情形, 非官方退市名单; 2020年面板自2020-09-28起、2026年至2026-12-08, "
      "代理窗末为2026-11-30(沿5276)")
print("formal_pass=0")

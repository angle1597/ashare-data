#!/usr/bin/env python3
"""4100 W4逐年拆分与最差年份回撤（含退市股核查，只诊断不升级，formal_pass=0）。

冻结中心格（4055/4057/4078口径，经4074复算代码同引擎）：
 t日涨停>=9.8%且前2日无涨停、rp60<=0.5、PIT非ST、价>=3、主板前缀，
 t+1开盘gap[-4%,-3%]买、t+2收盘卖（hold=1，T+1可执行），扣0.5%往返，
 单槽篮子复利（同入场日等权，下一入场日须>卖出日）。
本项只做逐年拆分/最差年份定位/退市样本核查，不调参、不选优；trials=1（冻结格）。
逐年口径：按入场日年份归年。净均值/胜率=该年全部中心格候选笔（与4074 stats同口径，
 非仅执行篮子成员）；终值贡献=全路径执行篮子log收益按入场年求和（各年之和=ln全期终值），
 另报各年重置1.0的独立单槽终值/回撤（与全路径贡献的差异只来自跨年占用跳过）。
退市口径：面板cache_full5_v2（3446只，2020-09-28..2026-12-08）+bs_aligned_v2 isST；
 28a manifest记v2相对stfiltered版新增223只（status0退市74、ST命名212）；
 本地delisted.json（203条，来源未核实）与面板/样本交叉核查，另以末次有限收盘日核查。
 注意幸存者残口：候选须t+2收盘有限才入池，入场后退市/无价者会被剔除——本项计数该剔除。
"""
import sys, os, time, pathlib, math, json, csv
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))
import numpy as np
from collections import defaultdict, Counter
t0 = time.time(); W = pathlib.Path.home() / "workspace"
d = np.load(W / "18w-work/data/cache_full5_v2.npz", allow_pickle=True)
bs = np.load(W / "18w-work/bs_aligned_v2.npz", allow_pickle=True)
days = [str(x)[:10] for x in d['days']]; syms = [str(s) for s in d['syms']]
assert days == [str(x)[:10] for x in bs['days']] and syms == [str(s) for s in bs['syms']]
O, C = d['O'].astype(float), d['C'].astype(float)
isST = bs['isST']
main = np.array([s[2:5] in ('600','601','603','605','000','001','002','003') for s in syms])
print(f"DATA T={len(days)} N={len(syms)} {days[0]}..{days[-1]} main_n={int(main.sum())}")
print("CENTER gap[-0.04,-0.03] rp60<=0.5 hold=1 cost=0.005 claimed_term=2.7015 (4057/4074)")

man = json.loads((W/"18w-work/28a_rebuild_manifest.json").read_text())
print(f"PANEL_MANIFEST new_cache_shape={man['new_cache']['shape']} added_codes={man['added_codes']} "
      f"old_stfiltered_shape={man['old_cache']['shape']}")
delisted = json.loads((W/"18w-work/delisted.json").read_text())
sym_set = set(syms)
dl_in_panel = [s for s in delisted if s in sym_set]
dl_main = [s for s in dl_in_panel if s[2:5] in ('600','601','603','605','000','001','002','003')]
print(f"DELISTED_LIST n={len(delisted)} in_panel={len(dl_in_panel)} in_panel_main={len(dl_main)} provenance=未核实")
# 末次有限收盘核查
last_idx = np.full(len(syms), -1)
for j in range(len(syms)):
    fin = np.where(np.isfinite(C[:, j]))[0]
    if len(fin): last_idx[j] = fin[-1]
stale = last_idx < len(days) - 1
print(f"PANEL_LAST_CLOSE at_end={int((last_idx==len(days)-1).sum())} before_end={int(stale.sum())} "
      f"never_finite={int((last_idx<0).sum())} main_before_end={int((stale&main).sum())}")
print("PANEL_LAST_YEAR_DIST " + " ".join(
    f"{y}:{n}" for y, n in sorted(Counter(days[i][:4] for i in last_idx[stale & (last_idx >= 0)]).items())))

# ---- 候选池：与4074完全同口径，另记中心格无离场价剔除 ----
ret = np.full_like(C, np.nan); ret[1:] = C[1:] / C[:-1] - 1
limit = ret >= 0.098
pool = []          # (t, entry, idx, rp, gap, gross_hold1)
center_no_exit = []  # 中心格但t+2收盘非有限（退市/停牌无价残口）
funnel = 0
for t in range(60, len(days) - 2):
    if days[t][:4] < "2021": continue
    cand = np.where(limit[t] & ~limit[t-1] & ~limit[t-2] & main)[0]
    funnel += len(cand)
    if len(cand) == 0: continue
    w = C[t-59:t+1][:, cand]; lo = np.nanmin(w, axis=0); hi = np.nanmax(w, axis=0)
    rp = (C[t, cand] - lo) / np.where(hi > lo, hi - lo, np.nan)
    gap = O[t+1, cand] / C[t, cand] - 1
    ok = (~isST[t, cand]) & (C[t, cand] >= 3) & np.isfinite(O[t+1, cand]) & (O[t+1, cand] > 0) \
         & np.isfinite(rp) & np.isfinite(gap)
    for j in np.where(ok)[0]:
        jj = int(cand[j])
        center = rp[j] <= 0.5 and -0.04 <= gap[j] <= -0.03
        ex = t + 2
        if ex < len(days) and np.isfinite(C[ex, jj]):
            if center: pool.append((t, t+1, jj, float(rp[j]), float(gap[j]), C[ex, jj]/O[t+1, jj]-1))
        elif center:
            center_no_exit.append((t, t+1, jj))
pool.sort(key=lambda x: (x[1], x[2]))
print(f"POOL limit_cand={funnel} center_trades={len(pool)} center_no_exit_close={len(center_no_exit)}")
for t, e, jj in center_no_exit:
    print(f"NO_EXIT sym={syms[jj]} signal={days[t]} entry={days[e]} in_delisted_list={syms[jj] in delisted}")

def execute(trs, cost=0.005):
    """单槽篮子复利；返回执行篮子列表与汇总。trs=(entry_idx, sym_idx, gross)。"""
    by_day = defaultdict(list)
    for et, jj, g in trs: by_day[et].append((jj, g - cost))
    eq = peak = 1.0; dd = 0.0; last_exit = -1; baskets = []
    peak_i = trough_i = -1; run_peak_i = -1
    for et in sorted(by_day):
        if et <= last_exit: continue
        r = float(np.mean([x[1] for x in by_day[et]]))
        eq *= (1 + r); last_exit = et + 1
        if eq >= peak: peak = eq; run_peak_i = et
        if eq/peak - 1 < dd: dd = eq/peak - 1; peak_i = run_peak_i; trough_i = et
        baskets.append(dict(entry=et, exit=et+1, members=[x[0] for x in by_day[et]],
                            net=r, eq=eq, dd_sofar=eq/peak-1))
    return baskets, eq, dd, peak_i, trough_i

trs = [(x[1], x[2], x[5]) for x in pool]
baskets, term, dd, peak_i, trough_i = execute(trs)
nets = np.array([g - 0.005 for _, _, g in trs])
brets = np.array([b['net'] for b in baskets])
bt = float(brets.mean()/(brets.std(ddof=1)/math.sqrt(len(brets))))
exec_trades = sum(len(b['members']) for b in baskets)
print(f"CENTER n={len(trs)} baskets={len(baskets)} exec_trades={exec_trades} "
      f"mean%={nets.mean()*100:+.3f} win%={(nets>0).mean()*100:.1f} term={term:.4f} dd={dd:.4f} "
      f"basket_mean%={brets.mean()*100:+.3f} basket_t={bt:+.3f} term_minus_claimed={term-2.7015:+.6f}")
print(f"FULL_DD peak_entry={days[peak_i] if peak_i>=0 else 'NA'} trough_entry={days[trough_i] if trough_i>=0 else 'NA'} dd={dd:.4f}")
for cost in (0.0025, 0.005, 0.01):
    _, tc, dc, _, _ = execute(trs, cost)
    print(f"COST roundtrip={cost*100:.2f}% term={tc:.4f} dd={dc:.4f}")
# 按周t：执行篮子按离场ISO周分组等权（同周篮子均值），t=均值/(sd/sqrt(n周))
import datetime
wk = defaultdict(list)
for b in baskets:
    y, w_, _ = datetime.date.fromisoformat(days[b['exit']]).isocalendar()
    wk[(y, w_)].append(b['net'])
wrets = np.array([np.mean(v) for v in wk.values()])
wt = float(wrets.mean()/(wrets.std(ddof=1)/math.sqrt(len(wrets))))
print(f"WEEKLY weeks={len(wrets)} week_mean%={wrets.mean()*100:+.3f} weekly_t={wt:+.3f} (篮子按离场ISO周分组)")

# ---- 逐年 ----
years = sorted(set(days[x[1]][:4] for x in pool))
total_log = math.log(term)
rows = []
# 全路径峰值跟踪（算年内全路径回撤）
peak = 1.0; b_by_year = defaultdict(list)
for b in baskets:
    peak = max(peak, b['eq']); b['full_dd'] = b['eq']/peak - 1
    b_by_year[days[b['entry']][:4]].append(b)
for y in years:
    ytrs = [(x[1], x[2], x[5]) for x in pool if days[x[1]][:4] == y]
    yn = np.array([g - 0.005 for _, _, g in ytrs])
    yb, yterm, ydd, ypk, ytr = execute(ytrs)
    fb = b_by_year.get(y, [])
    logc = sum(math.log1p(b['net']) for b in fb)
    rows.append(dict(year=y, n=len(ytrs), mean=float(yn.mean()), win=float((yn > 0).mean()),
                     baskets=len(fb), exec_trades=sum(len(b['members']) for b in fb),
                     basket_mean=float(np.mean([b['net'] for b in fb])) if fb else float('nan'),
                     log_contrib=logc, log_share=logc/total_log if total_log else float('nan'),
                     year_factor=math.exp(logc), reset_term=yterm, reset_dd=ydd,
                     reset_baskets=len(yb),
                     full_dd_in_year=min((b['full_dd'] for b in fb), default=0.0),
                     eq_end=fb[-1]['eq'] if fb else float('nan')))
    r = rows[-1]
    print(f"YEAR {y} n={r['n']} net_mean%={r['mean']*100:+.3f} win%={r['win']*100:.1f} "
          f"baskets={r['baskets']} exec_trades={r['exec_trades']} basket_mean%={r['basket_mean']*100:+.3f} "
          f"log_contrib={r['log_contrib']:+.4f} log_share%={r['log_share']*100:+.1f} year_factor={r['year_factor']:.4f} "
          f"reset_term={r['reset_term']:.4f} reset_dd={r['reset_dd']:.4f} reset_baskets={r['reset_baskets']} "
          f"full_dd_in_year={r['full_dd_in_year']:.4f} eq_end={r['eq_end']:.4f}")
print(f"LOG_CHECK sum_year_log={sum(r['log_contrib'] for r in rows):.6f} ln_term={total_log:.6f}")
worst_mean = min(rows, key=lambda r: r['mean']); worst_reset = min(rows, key=lambda r: r['reset_term'])
worst_dd = min(rows, key=lambda r: r['reset_dd']); worst_log = min(rows, key=lambda r: r['log_contrib'])
best_log = max(rows, key=lambda r: r['log_contrib'])
print(f"WORST by_net_mean={worst_mean['year']}({worst_mean['mean']*100:+.3f}%) "
      f"by_reset_term={worst_reset['year']}({worst_reset['reset_term']:.4f}) "
      f"by_reset_dd={worst_dd['year']}({worst_dd['reset_dd']:.4f}) "
      f"by_log_contrib={worst_log['year']}({worst_log['log_contrib']:+.4f}) "
      f"best_log={best_log['year']}({best_log['log_contrib']:+.4f},share%={best_log['log_share']*100:.1f})")
for name, ys in (("2021-23", ("2021","2022","2023")), ("2024-26", ("2024","2025","2026"))):
    strs = [(x[1], x[2], x[5]) for x in pool if days[x[1]][:4] in ys]
    sb, st_, sd_, _, _ = execute(strs)
    sn = np.array([g-0.005 for _, _, g in strs])
    print(f"SEGMENT_{name} n={len(strs)} baskets={len(sb)} mean%={sn.mean()*100:+.3f} "
          f"win%={(sn>0).mean()*100:.1f} reset_term={st_:.4f} dd={sd_:.4f}")

# ---- 退市股在样本核查 ----
cand_syms = [syms[x[2]] for x in pool]
exec_syms = [syms[jj] for b in baskets for jj in b['members']]
for tag, lst in (("CAND", cand_syms), ("EXEC", exec_syms)):
    dl = [s for s in lst if s in delisted]
    print(f"DELISTED_IN_{tag} trades={len(lst)} uniq_syms={len(set(lst))} "
          f"in_delisted_list_trades={len(dl)} uniq={len(set(dl))} syms={sorted(set(dl))}")
idx_of = {s: i for i, s in enumerate(syms)}
for tag, lst in (("CAND", cand_syms), ("EXEC", exec_syms)):
    st = [s for s in lst if last_idx[idx_of[s]] < len(days)-1]
    print(f"STALE_LAST_CLOSE_IN_{tag} trades={len(st)} uniq={len(set(st))} "
          f"detail={[(s, days[last_idx[idx_of[s]]]) for s in sorted(set(st))]}")
# 候选池漏斗层：涨停候选里退市股占比（信号可得性）
print("NOTE 退市股须在t日仍交易且过PIT非ST/价>=3/gap/rp60才入样本；t+2无收盘价者剔除见NO_EXIT计数")
print("TRIALS this_item=1 frozen center, yearly split only, no selection; background N>=15000未逐项核实")
print("formal_pass=0")
with open(pathlib.Path(__file__).parent/"yearly.csv", "w", newline="") as f:
    wtr = csv.DictWriter(f, fieldnames=list(rows[0].keys())); wtr.writeheader(); wtr.writerows(rows)
print(f"ELAPSED_SEC {time.time()-t0:.1f}")

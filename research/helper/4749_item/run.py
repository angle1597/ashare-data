#!/usr/bin/env python3
"""4749 事件研究: 主板首次涨停后5/10/20日收益(可成交口径,一字板剔除),含对照组与分段.
formal_pass=0 事件描述/复核,非买信号(涨停次日追买/接力已被LESSONS证伪),预注册一格不扫参.
冻结定义:
 涨停日: 收盘涨幅R>=9.5% 且 C>=0.999*H (R=Cf/Cf-1-1, Cf前填仅用于收益/涨幅基准)
 首次: 此前20个交易日无涨停日(纯价格定义,不带ST/价过滤)
 信号T收盘后可知; T+1开盘买入(原始O); 卖出=T+5/T+10/T+20收盘(买入日计第1日,持有5/10/20个交易日)
 T+1一字封涨停(开盘涨幅>=9.5%且H<=1.001*O且L>=0.999*O)剔除计数; T+1停牌/缺失(O非有限或V<=0)剔除计数
 卖出日跌停封板(R<=-9.5%且C<=1.001*L)或停牌/缺失 -> 顺延至下一可卖日,计数; 面板末截断剔除计数
 过滤: 主板,信号日点时非ST,信号日原始收盘价>=3,含退市; 信号日bad(|R|>25%)剔除; 持有窗内任一bad格剔除计数
 成本: 净收益=(1+毛收益)*(1-c)-1, c=0.25/0.5/1%往返近似; 对照组同扣c后配对差
 对照组: 同入场日全部主板非ST(入场日点时)开盘价>=3可成交(有成交,非一字封涨停)股,
         同持有期(各自顺延规则相同)等权平均,含事件股本身; 逐事件配对差=事件净-对照净
 样本: 信号日T in [2021-01-04,2026-11-30](同4745窗口),卖出可延至面板末2026-12-08
 面板 cache_full5_v2+bs_aligned_v2; 成交判定用原始O/C/H/L/V; 复权口径面板未标注,未核实."""
import os, datetime as dt
import numpy as np
from scipy import stats
W = os.path.expanduser("~/workspace/18w-work")
d = np.load(f"{W}/data/cache_full5_v2.npz", allow_pickle=True)
O, C, H, L, V = (d[k].astype(float) for k in "OCHLV")
days = [str(x)[:10] for x in d["days"]]; syms = [str(s) for s in d["syms"]]
T, N = C.shape
bs = np.load(f"{W}/bs_aligned_v2.npz", allow_pickle=True)
assert list(bs["days"]) == days and list(bs["syms"]) == syms
ISST = bs["isST"].astype(bool)
print(f"DATA T={T} N={N} {days[0]}..{days[-1]} isST_share={ISST.mean():.4f}")
main = np.array([s[-6:][:3] in ("600","601","603","605","000","001","002","003") for s in syms])
print(f"MAIN all={main.all()} n={main.sum()}")
traded = np.isfinite(C) & (np.nan_to_num(V) > 0)
Cf = C.copy()
for t in range(1, T): Cf[t] = np.where(np.isfinite(Cf[t]), Cf[t], Cf[t-1])
R = np.zeros_like(C); R[1:] = Cf[1:]/Cf[:-1] - 1; R[~np.isfinite(R)] = 0; R[0] = 0
bad = np.abs(R) > 0.25
print(f"BAD |R|>25% cells={bad.sum()}")
didx = {x: i for i, x in enumerate(days)}
s, e = didx["2021-01-04"], didx["2026-11-30"]
print(f"WINDOW signal {days[s]}..{days[e]} panel_end={days[-1]}")
yrs = np.array([int(x[:4]) for x in days])

# --- 涨停日与首次 ---
limit_up = traded & (R >= 0.095) & np.isfinite(H) & (C >= 0.999*H)
print(f"FUNNEL limit_up_cells_allpanel={int(limit_up.sum())}")
# 此前20日无涨停: 累计和差分
cs = np.vstack([np.zeros((1, N)), np.cumsum(limit_up, 0)])
prior20 = np.zeros_like(limit_up)
prior20[20:] = (cs[20:T] - cs[0:T-20]) > 0   # [t-20, t-1] 内有涨停
first_lu = limit_up & ~prior20
first_lu[:20] = False
print(f"FUNNEL first_limit_up_cells_allpanel={int(first_lu.sum())} (t<20不可判首次,置False)")
sig = first_lu.copy(); sig[:s] = False; sig[e+1:] = False
print(f"FUNNEL signal_in_window={int(sig.sum())}")
sig &= main[None, :];            print(f"FUNNEL after_main={int(sig.sum())}")
sig &= ~ISST;                    print(f"FUNNEL after_nonST_signalday={int(sig.sum())}")
sig &= np.isfinite(C) & (C >= 3); print(f"FUNNEL after_close>=3={int(sig.sum())}")
sig &= ~bad;                     print(f"FUNNEL after_not_bad_signalday={int(sig.sum())}")

ts, js = np.where(sig)
print(f"FUNNEL events_signal={len(ts)} unique_stocks={len(np.unique(js))} unique_signal_days={len(np.unique(ts))}")

# --- T+1 入场可成交判定 ---
entry = ts + 1
o_in = O[entry, js]; v_in = V[entry, js]; h_in = H[entry, js]; l_in = L[entry, js]
gap = o_in / Cf[ts, js] - 1
missing = ~np.isfinite(o_in) | ~(np.nan_to_num(v_in) > 0)
oneword = (~missing) & (gap >= 0.095) & (h_in <= 1.001*o_in) & (l_in >= 0.999*o_in)
print(f"FUNNEL entry_missing_or_suspended={int(missing.sum())} entry_oneword_sealed_up_excluded={int(oneword.sum())}")
keep = ~missing & ~oneword
ts, js, entry = ts[keep], js[keep], entry[keep]
print(f"FUNNEL events_buyable_entry={len(ts)} entry_gap_mean={gap[keep].mean():+.4f} median={np.median(gap[keep]):+.4f}")

# --- 可卖日: traded 且非跌停封板; next_sell[t,j]=>=t的第一个可卖日索引, 无则-1 ---
sealed_down = traded & (R <= -0.095) & np.isfinite(L) & (C <= 1.001*L)
sellable = traded & ~sealed_down
next_sell = np.full((T+1, N), -1, dtype=int)
nxt = np.full(N, -1, dtype=int)
for t in range(T-1, -1, -1):
    nxt = np.where(sellable[t], t, nxt); next_sell[t] = nxt
# bad累计(持有窗检查)
bad_cs = np.vstack([np.zeros((1, N), int), np.cumsum(bad, 0)])

# --- 对照组: 每入场日 x 持有期 等权平均毛收益 ---
entry_ok_ctrl = main[None, :] & ~ISST & np.isfinite(O) & (O >= 3) & (np.nan_to_num(V) > 0) & traded
gap_all = np.zeros_like(O); gap_all[1:] = O[1:]/Cf[:-1] - 1
oneword_all = (gap_all >= 0.095) & (H <= 1.001*O) & (L >= 0.999*O)
entry_ok_ctrl &= ~oneword_all
HORIZONS = (5, 10, 20)
ctrl_mean, ctrl_n = {}, {}
uniq_entry = np.unique(entry)
for h in HORIZONS:
    for en in uniq_entry:
        sell_t = en + h - 1            # T+h, 买入日T+1计第1日
        if sell_t >= T:
            ctrl_mean[(en, h)] = np.nan; ctrl_n[(en, h)] = 0; continue
        m = entry_ok_ctrl[en].copy()
        si = next_sell[sell_t]         # 每股顺延后卖出日
        m &= si >= 0
        jj = np.where(m)[0]
        # 持有窗bad剔除
        nb = bad_cs[si[jj]+1, jj] - bad_cs[en, jj]
        jj = jj[nb == 0]
        if len(jj) == 0:
            ctrl_mean[(en, h)] = np.nan; ctrl_n[(en, h)] = 0; continue
        r = Cf[si[jj], jj] / O[en, jj] - 1
        ctrl_mean[(en, h)] = float(r.mean()); ctrl_n[(en, h)] = len(jj)
print(f"CTRL entry_days={len(uniq_entry)} ctrl_n_median_10d={np.median([ctrl_n[(en,10)] for en in uniq_entry]):.0f}")

def desc(x):
    return (f"n={len(x)} mean={x.mean():+.4f} med={np.median(x):+.4f} "
            f"p10={np.percentile(x,10):+.4f} p90={np.percentile(x,90):+.4f} "
            f"win={(x>0).mean():.4f} hit50={(x>=0.5).mean():.4f} min={x.min():+.4f} max={x.max():+.4f}")

def weekly_t(entry_idx, vals):
    wk = {}
    for en, v in zip(entry_idx, vals):
        k = dt.date.fromisoformat(days[en]).isocalendar()[:2]
        wk.setdefault(k, []).append(v)
    wm = np.array([np.mean(v) for v in wk.values()])
    tt = stats.ttest_1samp(wm, 0)
    return len(wm), wm.mean(), tt.statistic, tt.pvalue

results = {}
for h in HORIZONS:
    sell_t = ts + h
    trunc = sell_t >= T
    si = np.where(trunc, -1, next_sell[np.minimum(sell_t, T-1), js])
    nosell = (~trunc) & (si < 0)
    ok = ~trunc & ~nosell
    nb = np.zeros(len(ts), int)
    nb[ok] = bad_cs[si[ok]+1, js[ok]] - bad_cs[entry[ok], js[ok]]
    badwin = ok & (nb > 0); ok &= ~badwin
    defer_days = si[ok] - sell_t[ok]
    print(f"\nH={h} FUNNEL trunc_panel_end={int(trunc.sum())} no_sellable_to_panel_end={int(nosell.sum())} "
          f"bad_in_window={int(badwin.sum())} final_n={int(ok.sum())} "
          f"deferred_events={int((defer_days>0).sum())} defer_days_total={int(defer_days.sum())} defer_max={int(defer_days.max()) if ok.any() else 0}")
    gross = Cf[si[ok], js[ok]] / O[entry[ok], js[ok]] - 1
    ctrl = np.array([ctrl_mean[(en, h)] for en in entry[ok]])
    assert np.isfinite(ctrl).all()
    sig_year = yrs[ts[ok]]; en_ok = entry[ok]
    print(f"H={h} GROSS {desc(gross)}")
    print(f"H={h} CTRL_GROSS mean={ctrl.mean():+.4f} med={np.median(ctrl):+.4f}")
    for c in (0.0025, 0.005, 0.01):
        net = (1+gross)*(1-c) - 1
        cnet = (1+ctrl)*(1-c) - 1
        diff = net - cnet
        print(f"H={h} cost={c:.4f} NET {desc(net)}")
        print(f"H={h} cost={c:.4f} PAIRED_DIFF mean={diff.mean():+.4f} med={np.median(diff):+.4f} "
              f"p10={np.percentile(diff,10):+.4f} p90={np.percentile(diff,90):+.4f} win={(diff>0).mean():.4f}")
    c = 0.005
    net = (1+gross)*(1-c) - 1; diff = net - ((1+ctrl)*(1-c) - 1)
    for lab, m in [("2021-23", sig_year <= 2023), ("2024-26", sig_year >= 2024)]:
        print(f"H={h} SEG {lab} NET {desc(net[m])} diff_mean={diff[m].mean():+.4f} diff_med={np.median(diff[m]):+.4f}")
    nw, wm, tstat, p = weekly_t(en_ok, net)
    nw2, wm2, tstat2, p2 = weekly_t(en_ok, diff)
    print(f"H={h} WEEKLY net weeks={nw} weekly_mean={wm:+.4f} t={tstat:.3f} p={p:.4f} | "
          f"diff weekly_mean={wm2:+.4f} t={tstat2:.3f} p={p2:.4f} (重叠持有期,周聚合仅部分去相关)")
    if h == 10:
        for y in range(2021, 2027):
            m = sig_year == y
            if m.any():
                print(f"H=10 YEAR {y} NET {desc(net[m])} diff_mean={diff[m].mean():+.4f}")
    results[h] = dict(n=int(ok.sum()), net_mean=float(net.mean()), net_med=float(np.median(net)),
                      diff_mean=float(diff.mean()), weekly_t_diff=float(tstat2), hit50=float((net>=0.5).mean()))
print("\nSUMMARY formal_pass=0 event_study_observation_not_buy_signal split_half=not_run "
      + " ".join(f"H{h}:n={r['n']},net05_mean={r['net_mean']:+.4f},net05_med={r['net_med']:+.4f},"
                 f"diff_mean={r['diff_mean']:+.4f},weekly_t_diff={r['weekly_t_diff']:.3f},hit50={r['hit50']:.4f}"
                 for h, r in results.items()))

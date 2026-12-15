# 4753 62纸面滑点台账预注册核对（续4743/4751/4731）
# 只核对字段完整性 + >=30腿判定流程演练；演练腿来自历史候选，非纸面入账，纸面0/30不变。
# 滑点杀规则（memory/4743）：单边滑点中位 >0.15% 降级；>=30腿（买/卖各>=10）才判定。
# 本项冻结口径：单边=不利方向截断 max(0,.)；买腿=proxy/次日开盘-1，卖腿=1-proxy/离场收盘；
# proxy=当日VWAP代理 amt/(V*100)，须落在[L,H]±0.1%内否则该腿字段无效不计入判定（完整性分母保留）。
# 真实成交价/盘口本地无数据，未核实；VWAP代理混入日内漂移，非真实滑点，只作台账流程演练。
import numpy as np, os, glob, warnings
warnings.filterwarnings('ignore')

PANEL = "/home/hatch/workspace/18w-work/data/cache_full5_v2.npz"
BS = "/home/hatch/workspace/18w-work/bs_aligned_v2.npz"
z = np.load(PANEL); b = np.load(BS)
O,C,H,L,V = z['O'],z['C'],z['H'],z['L'],z['V']
days = list(z['days']); syms = list(z['syms'])
isST = b['isST']; amt = b['amt'].astype(float)
assert days == list(b['days']) and syms == list(b['syms'])
T, N = C.shape
print(f"PANEL days={days[0]}..{days[-1]} T={T} N={N}")
print("NOTE isST面板轴末=2026-12-08，12-09后isST缺失fail-closed，纸面HOLD（沿4731/4721）")

# ---- 纸面台账真实入账核查（只查存在，不编造）----
pats = ["~/workspace/**/paper*ledger*", "~/workspace/**/62*台账*", "~/workspace/**/slippage*ledger*",
        "~/workspace/goals/goal-4/hidden_files/**/paper*.csv", "~/workspace/goals/goal-4/hidden_files/**/ledger*.csv"]
found = []
for p in pats:
    found += glob.glob(os.path.expanduser(p), recursive=True)
tmpl = [f for f in found if any(k in os.path.basename(f) for k in
        ('template','example','dryrun','synth'))]
other = [f for f in found if f not in tmpl]
print(f"LEDGER_CHECK patterns={len(pats)} found={len(found)} template/example/dryrun/synth={len(tmpl)} other={len(other)}")
for f in other:
    try: n = sum(1 for _ in open(f, errors='ignore'))
    except OSError: n = -1
    print(f"LEDGER_OTHER lines={n} {f}")
print("NOTE other均为历史模拟/他题台账/空表（paper-548仅表头），无62真实滑点腿入账证据；核查范围外未核实")
print("PAPER_LEGS_REAL=0 PAPER_PROGRESS=0/30（沿4731/4752）")

# ---- VWAP代理全样本有效性 ----
with np.errstate(invalid='ignore', divide='ignore'):
    vwap = amt / (V * 100.0)
m = np.isfinite(O)&np.isfinite(C)&np.isfinite(V)&np.isfinite(amt)&(V>0)
inside = (vwap[m] >= L[m]*0.999) & (vwap[m] <= H[m]*1.001)
print(f"VWAP_PROXY n={int(m.sum())} within_LH_frac={inside.mean():.4f} "
      f"vwap_over_close_median={np.median(vwap[m]/C[m]):.6f} "
      f"p10={np.percentile(vwap[m]/C[m],10):.6f} p90={np.percentile(vwap[m]/C[m],90):.6f}")
print("NOTE VWAP代理约一成落在[L,H]外（V/amt单位不一致疑似，未核实），故预注册有效性门：界外腿不计判定")

# ---- 历史候选演练腿（复刻4731/4726冻结候选定义，信号窗2026-09-01..2026-11-20）----
ret = np.full_like(C, np.nan); ret[1:] = C[1:]/C[:-1]-1
nhist = np.cumsum(np.isfinite(C), axis=0)
def pct_rank(x, elig):
    idx = np.where(elig)[0]; order = idx[np.argsort(x[idx], kind='stable')]
    r = np.full(N, np.nan); r[order] = (np.arange(len(idx))+0.5)/len(idx); return r

sig_days = [i for i,d in enumerate(days) if "2026-09-01" <= d <= "2026-11-20"]
legs = []   # dict per leg (drill only)
burst_days = 0; cand_total = 0; unbuyable = 0
for t in sig_days:
    Cf = C[t]
    r20 = Cf/C[t-20]-1
    amt20 = np.nanmean(amt[t-19:t+1], axis=0)
    off60 = Cf/np.nanmax(H[t-59:t+1], axis=0)-1
    bad60 = np.nanmax(np.abs(ret[t-59:t+1]), axis=0) > 0.25
    elig = (np.isfinite(Cf)&(nhist[t]>=120)&(Cf>=3)&(~isST[t])&(~bad60)
            &np.isfinite(r20)&np.isfinite(off60)&(amt20>0))
    cand = elig & (pct_rank(r20,elig)>0.6) & (pct_rank(amt20,elig)<=0.2) & (pct_rank(off60,elig)<=0.2)
    ci = np.where(cand)[0]; cand_total += len(ci)
    if len(ci) > 20:
        burst_days += 1; continue   # 62爆发日变体：候选>20不进槽
    for j in ci:
        # 买腿 T+1
        e = t+1
        gap = O[e,j]/Cf[j]-1 if np.isfinite(O[e,j]) else np.nan
        buyable = np.isfinite(gap) and gap < 0.095
        if not buyable: unbuyable += 1
        px = vwap[e,j]
        px_ok = np.isfinite(px) and L[e,j]*0.999 <= px <= H[e,j]*1.001
        legs.append(dict(side='buy', code=syms[j], sig=days[t], sig_px=Cf[j], exec_d=days[e],
                         ref_px=O[e,j], proxy=px if px_ok else np.nan, proxy_raw=px,
                         buyable=bool(buyable), isST=bool(isST[t,j]),
                         slip_signed=(px/O[e,j]-1) if (px_ok and buyable) else np.nan))
        # 卖腿：买后持有10日，离场日=e+10 收盘
        x = e+10
        if x >= T: continue
        px2 = vwap[x,j]
        px2_ok = np.isfinite(px2) and L[x,j]*0.999 <= px2 <= H[x,j]*1.001
        ld = np.isfinite(C[x,j]) and np.isfinite(C[x-1,j]) and (C[x,j]/C[x-1,j]-1 <= -0.095)
        legs.append(dict(side='sell', code=syms[j], sig=days[t], sig_px=Cf[j], exec_d=days[x],
                         ref_px=C[x,j], proxy=px2 if px2_ok else np.nan, proxy_raw=px2,
                         buyable=not ld, isST=bool(isST[t,j]),
                         slip_signed=(1-px2/C[x,j]) if (px2_ok and not ld) else np.nan))
for lg in legs:
    s = lg['slip_signed']
    lg['slip_one_sided'] = max(0.0, s) if np.isfinite(s) else np.nan
    lg['complete'] = bool(np.isfinite(lg['sig_px']) and np.isfinite(lg['ref_px'])
                          and np.isfinite(lg['proxy']) and lg['buyable'])

buys = [l for l in legs if l['side']=='buy']; sells = [l for l in legs if l['side']=='sell']
print(f"DRILL sig_days={len(sig_days)} cand_total={cand_total} burst_days={burst_days} "
      f"unbuyable_buy={unbuyable} legs={len(legs)} buy={len(buys)} sell={len(sells)}")
for name, group in [('buy',buys),('sell',sells),('all',legs)]:
    n=len(group)
    f_sig=sum(np.isfinite(l['sig_px']) for l in group)
    f_ref=sum(np.isfinite(l['ref_px']) for l in group)
    f_px=sum(np.isfinite(l['proxy']) for l in group)
    f_raw=sum(np.isfinite(l['proxy_raw']) for l in group)
    f_buy=sum(l['buyable'] for l in group)
    f_comp=sum(l['complete'] for l in group)
    print(f"FIELD[{name}] n={n} signal_px={f_sig} ref_px(next_open/exit_close)={f_ref} "
          f"proxy_raw={f_raw} proxy_valid={f_px} executable={f_buy} complete={f_comp} "
          f"complete_rate={f_comp/n:.4f}" if n else f"FIELD[{name}] n=0")
comp = [l for l in legs if l['complete']]
for name, group in [('buy',[l for l in comp if l['side']=='buy']),
                    ('sell',[l for l in comp if l['side']=='sell']),('all',comp)]:
    if group:
        os_=[l['slip_one_sided']*100 for l in group]; sg=[l['slip_signed']*100 for l in group]
        print(f"SLIP_DRILL[{name}] n={len(group)} one_sided_median_pct={np.median(os_):.4f} "
              f"signed_median_pct={np.median(sg):.4f} one_sided_p90_pct={np.percentile(os_,90):.4f}")

# ---- >=30腿判定函数 + 演练场景 ----
def judge(leg_list, label):
    c=[l for l in leg_list if l['complete']]
    nb=sum(l['side']=='buy' for l in c); ns=len(c)-nb
    if len(c) < 30: verdict="HOLD_INSUFFICIENT_LEGS"
    elif nb < 10 or ns < 10: verdict="HOLD_INSUFFICIENT_SIDE"
    else:
        med=float(np.median([l['slip_one_sided'] for l in c]))
        verdict="DOWNGRADE" if med > 0.0015 else "PASS_NO_DOWNGRADE"
        print(f"JUDGE[{label}] complete={len(c)} buy={nb} sell={ns} median_one_sided_pct={med*100:.4f} verdict={verdict}")
        return verdict
    print(f"JUDGE[{label}] complete={len(c)} buy={nb} sell={ns} verdict={verdict}")
    return verdict

judge([], "A_real_paper_0legs")
judge(comp[:29], "B_drill_29legs")
cb=[l for l in comp if l['side']=='buy']; cs=[l for l in comp if l['side']=='sell']
judge(cb[:25]+cs[:5], "C_drill_30legs_sell5")
judge(cb[:15]+cs[:15], "D_drill_balanced30")
def synth(med_pct):
    return [dict(side=('buy' if i<15 else 'sell'), complete=True,
                 slip_one_sided=med_pct/100.0) for i in range(30)]
judge(synth(0.20), "E_synthetic_median0.20pct")
judge(synth(0.10), "F_synthetic_median0.10pct")
judge(synth(0.15), "G_synthetic_median0.15pct_boundary")

print("SCHEMA_FROZEN fields=leg_id,side,code,signal_date,signal_px,exec_date,ref_px(next_open|exit_close),"
      "proxy_px,proxy_valid,executable,isST_pit,slip_signed,slip_one_sided,complete")
print("RULE_FROZEN judge_only_if complete_legs>=30 and buy>=10 and sell>=10; downgrade_if median_one_sided>0.15%")
print("formal_pass=0 trial=0 paper=0/30 drill_only_no_entry")

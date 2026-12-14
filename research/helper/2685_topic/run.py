import json, numpy as np, pathlib
base=pathlib.Path.home()/"workspace"
led=json.loads((base/"helper2650/results.json").read_text())
z=np.load(base/"helper2679/cache_full5_v2_plus_20261209_20261214.npz",allow_pickle=True)
A={k:z[k] for k in ['O','H','L','C','V']}; days=list(z['days']); syms=list(z['syms']); di={d:i for i,d in enumerate(days)}; si={s:i for i,s in enumerate(syms)}
def ohlcv(date,sym):
    i,j=di[date],si[sym]
    return [None if not np.isfinite(A[k][i,j]) else round(float(A[k][i,j]),4) for k in ['O','H','L','C','V']]
def prev_close(date,sym):
    i=di[date]-1
    while i>=0 and not np.isfinite(A['C'][i,si[sym]]): i-=1
    return (days[i], round(float(A['C'][i,si[sym]]),4)) if i>=0 else (None,None)
rows=[]
for r in led['recon_rows']:
    sym=r['sym']; ed=r['exec_date']
    e=ohlcv(ed,sym); pd,pc=prev_close(ed,sym); d14=ohlcv('2026-12-14',sym); _,pc14=prev_close('2026-12-14',sym)
    entry=e[0]
    # tradability at entry open: finite, vol>0, not sealed limit-up (O=H=L and >=+9.5% vs prev close; isST missing after 12-08, approx)
    if entry is None or e[4] in (None,0):
        exec_new="未核实/无行或零量"
    elif e[0]==e[1]==e[2] and pc and entry/pc-1>=0.095:
        exec_new="封死涨停不可成交(近似,isST缺失未核实)"
    else:
        exec_new=f"可成交(开盘{entry:.2f},较前收{pc:.2f} {entry/pc-1:+.2%},未封死)"
    mtm=None if (entry is None or d14[3] is None) else round(d14[3]/entry-1-0.005,6)
    # 12-14 sellability for positions entered before 12-14
    if ed<'2026-12-14':
        sell14="可卖" if d14[0] is not None and not (d14[0]==d14[1]==d14[2] and pc14 and d14[0]/pc14-1<=-0.095) else "未核实/封死跌停近似"
    else:
        sell14="T+1当日不可卖"
    rows.append({**r,"entry_open_panel":entry,"entry_ohlcv_panel":e,"prev_close":pc,"exec_2685":exec_new,
                 "ohlcv_1214":d14,"close_1214":d14[3],"mtm_1214_net_cost0p5":mtm,"sellable_1214":sell14,
                 "mtm_2650_net_cost0p5":r.get("mtm_net_cost0p5")})
    print(r['signal'],sym,"entry",ed,entry,exec_new,"1214",d14,"mtm1214",mtm,"sell14",sell14)
vals=[r['mtm_1214_net_cost0p5'] for r in rows if r['mtm_1214_net_cost0p5'] is not None]
old9=[r for r in rows if r['mtm_2650_net_cost0p5'] is not None]
formal=[]
for f in led['formal_0932']:
    if f['sym']:
        d14=ohlcv('2026-12-14',f['sym']); entry=f['day_ohlc'][0]
        mtm=round(d14[3]/entry-1-0.005,6)
        formal.append({**f,"ohlcv_1214_panel":d14,"mtm_1214_recheck":mtm})
        print("formal",f['sym'],d14,mtm)
    else:
        formal.append(f); print("formal",f['date'],f['kind'])
# benchmark EW 12-11->12-14 and cum extension
i0,i1=di['2026-12-11'],di['2026-12-14']
a,b=A['C'][i0],A['C'][i1]; m=np.isfinite(a)&np.isfinite(b)&(a>0)
ew14=float(np.mean(b[m]/a[m]-1)); cum_old=led['bench_mainboard_ew_1202_1211_cum_ret']
cum_new=(1+cum_old)*(1+ew14)-1
print(f"bench_1214 n={int(m.sum())} ew_ret={ew14:.6f} cum_1202_1214={cum_new:.6f}")
out={"topic":2685,"asof":"2026-12-14","source_ledger":"helper2650/results.json","source_panel":"helper2679/cache_full5_v2_plus_20261209_20261214.npz (1504x3446,至2026-12-14,finite1214=3191)",
"cost":0.005,"new_signal_1214":None,"new_signal_note":"无新信号:2650账本内正式09:32 12-14纸面空仓、冷门池成交0笔、对账信号止12-11,本项未见12-14新增信号行",
"recon_rows":rows,"recon_n":len(rows),
"exec_ok":sum(r['exec_2685'].startswith('可成交') for r in rows),
"exec_blocked":sum(r['exec_2685'].startswith('封死') for r in rows),
"exec_unverified":sum(r['exec_2685'].startswith('未核实') for r in rows),
"mtm_1214_n":len(vals),"mtm_1214_ew_mean_net_cost0p5":round(float(np.mean(vals)),6),
"mtm_1214_hit":sum(v>0 for v in vals),"mtm_1214_fail":sum(v<=0 for v in vals),
"mtm_old9_to1214_mean":round(float(np.mean([r['mtm_1214_net_cost0p5'] for r in old9])),6),
"mtm_old9_2650_mean":led['mtm_ew_mean_net_cost0p5'],
"formal_0932":formal,"realized_closed_trades":0,
"bench_1214":{"n":int(m.sum()),"ew_ret":round(ew14,6)},"bench_cum_1202_1214":round(cum_new,6),
"formal_passing_candidates":0,
"verdict":"见report"}
print(json.dumps({k:out[k] for k in ['exec_ok','exec_blocked','exec_unverified','mtm_1214_n','mtm_1214_ew_mean_net_cost0p5','mtm_1214_hit','mtm_1214_fail','mtm_old9_to1214_mean','mtm_old9_2650_mean']},ensure_ascii=False))
(pathlib.Path(__file__).parent/"results.json").write_text(json.dumps(out,ensure_ascii=False,indent=1))

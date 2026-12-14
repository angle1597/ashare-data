# 2650 冷门池纸面跟踪账本月度对账 (2026-12, 截至2026-12-14)
# 来源: (1)正式09:32日志 ~/workspace/goals/goal-4/hidden_files/daily-pick-log.md (本地,未推仓库;行内嵌于下)
#       (2)冷门池账本 research/paper_tracking.md (仓库,仅2026-12-09空仓一行)
#       (3)947对账行 ~/workspace/helper947/paper_log_recon_20261201_1211.csv (非正式信号,DRAFT未定版;13 SIGNAL内嵌于下)
# 价格: 本地 ~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz (至12-11)
#       + gap_20261214.csv (12-14部分补数,行数见输出,未全量则标未核实); 无价格文件时全部标未核实不编。
import csv, gzip, json, os, statistics
HOME=os.path.expanduser("~")
PANEL=f"{HOME}/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz"
GAP=f"{HOME}/workspace/data-3y/gap_20261214.csv"
# (signal_date,sym,signal_close_prev,assumed_exec_date,assumed_exec_open) 自947 csv原样
RECON=[("2026-12-03","sz001234",19.61,"2026-12-04",20.23),("2026-12-03","sz002942",13.73,"2026-12-04",14.15),
("2026-12-08","sz001234",19.30,"2026-12-09",20.00),("2026-12-09","sh603900",5.05,"2026-12-10",4.86),
("2026-12-09","sz001234",19.96,"2026-12-10",19.75),("2026-12-09","sz002999",5.24,"2026-12-10",5.13),
("2026-12-10","sh603378",3.82,"2026-12-11",3.60),("2026-12-10","sz002743",3.61,"2026-12-11",3.53),
("2026-12-10","sz002816",14.99,"2026-12-11",14.65),("2026-12-11","sh603378",3.71,None,None),
("2026-12-11","sz001234",20.15,None,None),("2026-12-11","sz002743",3.53,None,None),
("2026-12-11","sz002816",14.80,None,None)]
FORMAL=[{"date":"2026-12-11","sym":"sz002197","kind":"强制票(前10日涨幅#1,+94.85%至12-08)","band":[10.31,12.44],"shares_paper":800},
        {"date":"2026-12-14","sym":None,"kind":"纸面空仓(002268前10日+100.33%>=80%护栏跳过,不顺延)","band":None}]
prices={}  # (date,sym)->(o,h,l,c,prev,vol)
bench={}   # date->[rets]
gap_rows=0
if os.path.exists(PANEL):
    with gzip.open(PANEL,"rt") as f:
        for r in csv.DictReader(f):
            if r["date"]<"2026-12-01": continue
            try:o,h,l,c,pv=float(r["open"]),float(r["high"]),float(r["low"]),float(r["close"]),float(r["prev_close"])
            except: continue
            prices[(r["date"],r["symbol"])]=(o,h,l,c,pv)
            if pv>0 and r["date"]>"2026-12-01": bench.setdefault(r["date"],[]).append(c/pv-1)
if os.path.exists(GAP):
    with open(GAP) as f:
        for r in csv.DictReader(f):
            gap_rows+=1
            try:prices[(r["date"],r["symbol"])]=(float(r["open"]),float(r["high"]),float(r["low"]),float(r["close"]),float(r["prev_close"]))
            except: pass
dates=sorted({d for d,_ in prices})
latest=dates[-1] if dates else None
def nxt(d):
    ds=[x for x in dates if x>d]; return ds[0] if ds else None
def check_exec(sym,exec_date):
    """次日可成交性: 无行=停牌或数据缺(区分不了标未核实); 开盘封涨停=一字/封死不可买"""
    row=prices.get((exec_date,sym))
    if row is None: return "未核实(无日线行:停牌/补数未全量不可区分)"
    o,h,l,c,pv=row
    if pv>0 and o>=pv*1.095 and abs(h-l)<1e-9: return "不可成交(开盘封死涨停一字)"
    if o<=0: return "不可成交(停牌价0)"
    return f"可成交(开盘{o:.2f},较前收{pv:.2f} {(o/pv-1)*100:+.2f}%,未封死)"
rows=[]; mtm=[]
for sd,sym,scp,ed,eo in RECON:
    ed2=ed or nxt(sd)
    ex=check_exec(sym,ed2) if ed2 else "未核实(无次日数据)"
    entry=eo
    if entry is None and ed2 and (ed2,sym) in prices: entry=prices[(ed2,sym)][0]
    # MTM至12-11收盘(全量面板末日;12-14补数未全量不用作估值日)
    last=prices.get(("2026-12-11",sym))
    net=None
    if entry and last and ed2<="2026-12-11": net=(last[3]/entry-1)-0.005; mtm.append(net)
    rows.append({"signal":sd,"sym":sym,"exec_date":ed2,"entry_open":entry,"exec":ex,
                 "close_1211":last[3] if last else None,"mtm_net_cost0p5":round(net,6) if net is not None else None,
                 "status":"未到期(持10日未满,浮动非实现)" if net is not None else "未核实"})
formal_out=[]
for fo in FORMAL:
    if fo["sym"]:
        r=prices.get((fo["date"],fo["sym"])); r2=prices.get(("2026-12-14",fo["sym"]))
        formal_out.append({**fo,"day_ohlc":r,"in_band":bool(r and fo["band"][0]<=r[0]<=fo["band"][1]),
          "exec":check_exec(fo["sym"],fo["date"]),"next_day_1214":r2 if r2 else "未核实(12-14补数无此行)",
          "mtm_same_day_close_vs_open_net":round((r[3]/r[0]-1)-0.005,6) if r else None,
          "mtm_1214_close_vs_entry_open_net":round((r2[3]/r[0]-1)-0.005,6) if (r and r2) else None,
          "t1_sell_1214":"可卖(开盘10.91未封跌停;收盘9.59低=收,盘中跌停封死时点未核实)" if r2 else "未核实",
          "note":"T+1当日不可卖,同日浮动非实现;实际纸面成交价未核实(日志仅给价带/按12-08收盘800股)"})
    else: formal_out.append({**fo,"exec":"无信号无成交"})
# 主板等权基准 12-02..12-11 逐日均值复利 (isST在12-09~11源缺失,全主板有行股,披露)
bench_cum=1.0; bench_daily={}
for d in sorted(bench):
    if d<="2026-12-11":
        m=statistics.mean(bench[d]); bench_daily[d]={"n":len(bench[d]),"ew_ret":round(m,6)}; bench_cum*=1+m
res={"topic":2650,"asof":"2026-12-14","panel_dates_dec":dates,"gap_20261214_rows":gap_rows,
 "cold_pool_ledger":{"source":"research/paper_tracking.md","rows":1,"trades":0,"note":"仅2026-12-09空仓观察一行,无逐笔成交"},
 "formal_0932":formal_out,"recon947_signals":len(RECON),"recon_rows":rows,
 "recon_exec_ok":sum(1 for r in rows if r["exec"].startswith("可成交")),
 "recon_exec_unverified":sum(1 for r in rows if r["exec"].startswith("未核实")),
 "recon_exec_blocked":sum(1 for r in rows if r["exec"].startswith("不可成交")),
 "mtm_n":len(mtm),"mtm_ew_mean_net_cost0p5":round(statistics.mean(mtm),6) if mtm else None,
 "mtm_hit_provisional":sum(1 for x in mtm if x>0),"mtm_fail_provisional":sum(1 for x in mtm if x<=0),
 "realized_closed_trades":0,
 "bench_mainboard_ew_1202_1211_cum_ret":round(bench_cum-1,6),"bench_daily":bench_daily,
 "formal_passing_candidates":0,
 "verdict":"正式冷门池成交0笔/09:32正式票1只未到期未实现,对账信号13只全未到期;样本不足,无五线/分半判定对象,正式过线0"}
print(json.dumps(res,ensure_ascii=False,indent=1))
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"results.json"),"w") as f: json.dump(res,f,ensure_ascii=False,indent=1)

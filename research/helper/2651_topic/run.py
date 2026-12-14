#!/usr/bin/env python3
"""2651 涨停封死买不进比例逐年统计（诊断，非回测）
数据: ~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz
口径: 主板3446只v2宇宙(含退市,manifest口径;区间内有行3282只),2023-12-12..2026-12-11,
点时isST(2026-12-09..11新浪补数段isST/amount为空),prev_close=上一交易日close非官方preclose(除权差异未核实),不复权价。
定义(日线OHLC可复现):
 涨停价=round_half_up(prev_close*(1+板幅),2);板幅:主板非ST 10%,ST(isST=1) 5%(入场日isST,缺失用信号日,再缺失按10%并计数)
 开盘涨停: open>=涨停价-0.005
 一字封死(主判据,买不进代理): open/high/low/close均在涨停价+-0.005内
 开盘涨停后打开: 开盘涨停但low<涨停价-0.005
信号: A=全部股票日; B=信号日收盘涨停(close>=当日涨停价-0.005)。入场日=信号日后下一市场交易日;
 次日无行(停牌/退市等,逐只原因未核实)单列。市值字段缺失,用信号日成交额amount分档代理(非市值)。
"""
import csv, gzip, json, math, os, sys
from collections import defaultdict

SRC = sys.argv[1] if len(sys.argv)>1 else os.path.expanduser("~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz")
OUTDIR = os.path.dirname(os.path.abspath(__file__))

def fnum(x):
    try: return float(x) if x not in ("",None) else None
    except: return None
def limit_price(prev, lim):
    return math.floor(prev*(1+lim)*100+0.5)/100.0
def tier(amount):
    if amount is None: return "amount缺失"
    e=amount/1e8
    if e<0.5: return "<0.5亿"
    if e<1: return "0.5-1亿"
    if e<3: return "1-3亿"
    if e<10: return "3-10亿"
    return ">=10亿"
TIERS=["<0.5亿","0.5-1亿","1-3亿","3-10亿",">=10亿","amount缺失"]

rows_by_code=defaultdict(list); dates=set(); total=0
with gzip.open(SRC,"rt",newline="") as fh:
    for r in csv.DictReader(fh):
        total+=1; dates.add(r["date"])
        rows_by_code[r["code"]].append((r["date"],fnum(r["open"]),fnum(r["high"]),fnum(r["low"]),fnum(r["close"]),
                                        fnum(r["volume"]),fnum(r["amount"]),fnum(r["prev_close"]),
                                        (int(float(r["isST"])) if r["isST"] not in ("",None) else None)))
cal=sorted(dates); cal_idx={d:i for i,d in enumerate(cal)}
print(f"funnel rows={total} codes_with_rows={len(rows_by_code)} trading_days={len(cal)} range={cal[0]}..{cal[-1]}")

# aggregator: n, open_at, sealed, opened, ret_sum, ret_n, sealed_ret_sum, buyable_ret_sum, buyable_n
def newagg(): return dict(n=0,open_at=0,sealed=0,opened=0,ret_sum=0.0,ret_n=0,sealed_ret_sum=0.0,buy_ret_sum=0.0,buy_n=0,missing_next=0,signal_n=0)
agg=defaultdict(newagg)
cnt=defaultdict(int)
for code,rows in rows_by_code.items():
    rows.sort()
    for i,s in enumerate(rows):
        sdate,so,sh,sl,sc,sv,samt,sprev,sst=s
        ci=cal_idx[sdate]
        if ci+1>=len(cal): cnt["signal_last_day_excluded"]+=1; continue
        next_date=cal[ci+1]
        # signal B?
        is_B=False
        if sc is not None and sprev and sprev>0:
            slim=0.05 if sst==1 else 0.10
            is_B = sc >= limit_price(sprev,slim)-0.005
        entry = rows[i+1] if i+1<len(rows) and rows[i+1][0]==next_date else None
        for label in (["A_all"]+(["B_close_limitup"] if is_B else [])):
            for key in [(label,"ALL"),(label,"year:"+next_date[:4])]:
                agg[key]["signal_n"]+=1
                if entry is None: agg[key]["missing_next"]+=1
            if label=="B_close_limitup":
                for key in [(label,"tier:"+tier(samt)),(label,"year_tier:"+next_date[:4]+"|"+tier(samt)),
                            (label,"ST" if sst==1 else "nonST"),(label,"year_ST:"+next_date[:4]+"|"+("ST" if sst==1 else "nonST"))]:
                    agg[key]["signal_n"]+=1
                    if entry is None: agg[key]["missing_next"]+=1
            if label=="A_all":
                key=(label,"tier:"+tier(samt)); agg[key]["signal_n"]+=1
                if entry is None: agg[key]["missing_next"]+=1
        if entry is None:
            cnt["missing_next_A"]+=1
            if is_B: cnt["missing_next_B"]+=1
            continue
        edate,eo,eh,el,ec,ev,eamt,eprev,est=entry
        if eo is None or eprev is None or eprev<=0:
            cnt["entry_invalid"]+=1; continue
        if est is None:
            cnt["entry_isST_blank"]+=1
            est_eff=sst
        else: est_eff=est
        lim=0.05 if est_eff==1 else 0.10
        lp=limit_price(eprev,lim)
        open_at = eo>=lp-0.005
        sealed = bool(open_at and el is not None and eh is not None and ec is not None
                      and el>=lp-0.005 and eh<=lp+0.005 and ec>=lp-0.005)
        opened = bool(open_at and el is not None and el<lp-0.005)
        if eo/eprev-1 > lim+0.02: cnt["open_ret_above_limit_plus2pp_anomaly"]+=1
        ret = (ec/eprev-1) if ec is not None else None
        keys=[("A_all","ALL"),("A_all","year:"+edate[:4]),("A_all","tier:"+tier(samt))]
        if is_B:
            keys+=[("B_close_limitup","ALL"),("B_close_limitup","year:"+edate[:4]),
                   ("B_close_limitup","tier:"+tier(samt)),("B_close_limitup","year_tier:"+edate[:4]+"|"+tier(samt)),
                   ("B_close_limitup","ST" if sst==1 else "nonST"),
                   ("B_close_limitup","year_ST:"+edate[:4]+"|"+("ST" if sst==1 else "nonST"))]
        for key in keys:
            a=agg[key]; a["n"]+=1; a["open_at"]+=open_at; a["sealed"]+=sealed; a["opened"]+=opened
            if ret is not None:
                a["ret_sum"]+=ret; a["ret_n"]+=1
                if sealed: a["sealed_ret_sum"]+=ret
                else: a["buy_ret_sum"]+=ret; a["buy_n"]+=1

def fmt(label,key):
    a=agg[(label,key)]; n=a["n"]
    r=lambda x: round(x,6) if x is not None else None
    d=dict(signal_n=a["signal_n"],missing_next=a["missing_next"],
           missing_next_rate=r(a["missing_next"]/a["signal_n"]) if a["signal_n"] else None,
           entry_n=n,open_at_limit=a["open_at"],sealed_yizi=a["sealed"],open_at_then_opened=a["opened"],
           open_at_rate=r(a["open_at"]/n) if n else None,sealed_rate=r(a["sealed"]/n) if n else None,
           opened_share_of_open_at=r(a["opened"]/a["open_at"]) if a["open_at"] else None,
           mean_entry_close_ret_all=r(a["ret_sum"]/a["ret_n"]) if a["ret_n"] else None,
           mean_entry_close_ret_sealed=r(a["sealed_ret_sum"]/a["sealed"]) if a["sealed"] else None,
           mean_entry_close_ret_buyable=r(a["buy_ret_sum"]/a["buy_n"]) if a["buy_n"] else None)
    if d["mean_entry_close_ret_all"] is not None and d["mean_entry_close_ret_buyable"] is not None:
        d["optimism_bias_pp_per_signal"]=r((d["mean_entry_close_ret_all"]-d["mean_entry_close_ret_buyable"])*100)
    return d

years=sorted({d[:4] for d in cal})
res={"topic":2651,"formal_pass":0,"source":SRC,"range":[cal[0],cal[-1]],"trading_days":len(cal),
     "rows":total,"codes_with_rows":len(rows_by_code),"universe_manifest":3446,
     "counts":dict(cnt),
     "A_all":{"ALL":fmt("A_all","ALL"),"by_year":{y:fmt("A_all","year:"+y) for y in years},
              "by_amount_tier_proxy":{t:fmt("A_all","tier:"+t) for t in TIERS}},
     "B_close_limitup":{"ALL":fmt("B_close_limitup","ALL"),"by_year":{y:fmt("B_close_limitup","year:"+y) for y in years},
              "by_amount_tier_proxy":{t:fmt("B_close_limitup","tier:"+t) for t in TIERS},
              "by_ST":{k:fmt("B_close_limitup",k) for k in ["ST","nonST"]},
              "by_year_tier":{y:{t:fmt("B_close_limitup","year_tier:"+y+"|"+t) for t in TIERS} for y in years},
              "by_year_ST":{y:{k:fmt("B_close_limitup","year_ST:"+y+"|"+k) for k in ["ST","nonST"]} for y in years}}}

lines=[]
def show(title,d):
    lines.append(f"{title}: signal_n={d['signal_n']} missing_next={d['missing_next']}({d['missing_next_rate']}) entry_n={d['entry_n']} "
                 f"open_at={d['open_at_limit']}({d['open_at_rate']}) sealed={d['sealed_yizi']}({d['sealed_rate']}) "
                 f"opened={d['open_at_then_opened']} opened_share={d['opened_share_of_open_at']} "
                 f"ret_all={d['mean_entry_close_ret_all']} ret_sealed={d['mean_entry_close_ret_sealed']} ret_buyable={d['mean_entry_close_ret_buyable']} "
                 f"bias_pp={d.get('optimism_bias_pp_per_signal')}")
lines.append(f"2651 sealed-limitup diagnostic formal_pass=0 source={SRC}")
lines.append(f"range={cal[0]}..{cal[-1]} trading_days={len(cal)} rows={total} codes_with_rows={len(rows_by_code)} universe_manifest=3446 counts={dict(cnt)}")
show("A_all ALL",res["A_all"]["ALL"])
for y in years: show(f"A_all year={y}",res["A_all"]["by_year"][y])
for t in TIERS: show(f"A_all tier={t}",res["A_all"]["by_amount_tier_proxy"][t])
show("B_close_limitup ALL",res["B_close_limitup"]["ALL"])
for y in years: show(f"B year={y}",res["B_close_limitup"]["by_year"][y])
for t in TIERS: show(f"B tier={t}",res["B_close_limitup"]["by_amount_tier_proxy"][t])
for k in ["ST","nonST"]: show(f"B {k}",res["B_close_limitup"]["by_ST"][k])
for y in years:
    for t in TIERS: show(f"B year={y} tier={t}",res["B_close_limitup"]["by_year_tier"][y][t])
out="\n".join(lines)+"\n"
open(os.path.join(OUTDIR,"output.txt"),"w").write(out)
json.dump(res,open(os.path.join(OUTDIR,"results.json"),"w"),ensure_ascii=False,indent=1)
print(out)

# report.md generated from same numbers
A=res["A_all"]["ALL"]; B=res["B_close_limitup"]["ALL"]
def pct(x): return "未核实" if x is None else f"{x*100:.2f}%"
def tbl_year(label):
    s="| 入场年 | 信号数 | 次日无行 | 入场样本 | 开盘涨停 | 一字封死 | 封死率 | 开盘涨停后打开 |\n|---|---|---|---|---|---|---|---|\n"
    for y in years:
        d=res[label]["by_year"][y]
        s+=f"| {y} | {d['signal_n']} | {d['missing_next']}({pct(d['missing_next_rate'])}) | {d['entry_n']} | {d['open_at_limit']}({pct(d['open_at_rate'])}) | {d['sealed_yizi']} | {pct(d['sealed_rate'])} | {d['open_at_then_opened']} |\n"
    return s
def tbl_tier(label):
    s="| 信号日成交额档(市值代理,非市值) | 信号数 | 入场样本 | 开盘涨停率 | 一字封死 | 封死率 |\n|---|---|---|---|---|---|\n"
    for t in TIERS:
        d=res[label]["by_amount_tier_proxy"][t]
        s+=f"| {t} | {d['signal_n']} | {d['entry_n']} | {pct(d['open_at_rate'])} | {d['sealed_yizi']} | {pct(d['sealed_rate'])} |\n"
    return s
concl=(f"信号日收盘涨停后次日一字封死{B['sealed_yizi']}/{B['entry_n']}={pct(B['sealed_rate'])}"
       f"(开盘涨停{pct(B['open_at_rate'])}、次日无行{pct(B['missing_next_rate'])}),"
       f"全样本封死率仅{pct(A['sealed_rate'])};若回测按信号日收盘价记入场日收盘收益,每信号乐观偏差约{B.get('optimism_bias_pp_per_signal')}pp"
       f"(全样本均值{pct(B['mean_entry_close_ret_all'])} vs 可买子集{pct(B['mean_entry_close_ret_buyable'])}),只诊断正式过线0。")
report=f"""# 2651 涨停封死买不进比例逐年统计：主板含退市全样本信号日次日开盘封死比例与成交额分档（诊断非回测）

## P2固定表

| 项目 | 数值（全部从 output.txt 原样复制） |
|---|---|
| 样本数 | A全部信号{A['signal_n']}、入场{A['entry_n']}；B收盘涨停信号{B['signal_n']}、入场{B['entry_n']}；试验数=1个诊断配置，回测0、参数0 |
| 区间 | {cal[0]}..{cal[-1]}，{len(cal)}个交易日（2023仅12-12起、2026至12-11，两端为残年） |
| 宇宙与 ST/退市口径 | 主板3446只v2宇宙含退市（manifest口径），区间内有行{len(rows_by_code)}只、164只全程无行逐只原因未核实；点时isST，2026-12-09..11新浪补数段isST/amount为空（入场isST缺失{cnt.get('entry_isST_blank',0)}条用信号日isST兜底）；未用现名删史 |
| 入场与离场时点 | 信号日t、入场日=下一市场交易日开盘判定封死；次日无行单列（停牌/退市等未核实）；不产生持仓 |
| 成本 0.25%/0.5%/1% 三列 | 不适用（非回测） |
| 终值中位 p10 p90 | 不适用（非回测） |
| 最大回撤 | 不适用（非回测） |
| 两段（2021–23／2024–26） | 不适用（数据2023-12-12起）；逐年见下 |
| 逐年 | B封死率 """ + "、".join(f"{y}:{pct(res['B_close_limitup']['by_year'][y]['sealed_rate'])}" for y in years) + f""" |
| 按周等权 t 值 | 不适用（非回测） |
| 对照组及差值 t 值 | A全样本封死率{pct(A['sealed_rate'])}为基线对照；t值不适用 |
| 滚动样本外 | 未核实（本项未做） |
| 结论一句 | {concl} |

可复跑命令：`python3 run.py [主板日线csv.gz路径]`（同目录，默认`~/workspace/data-3y/ashare_mainboard_daily_20231212_20261211.csv.gz`；写output.txt/results.json/report.md）

## 定义（可复现）

- 涨停价=round_half_up(prev_close×(1+板幅),2)；板幅主板非ST 10%、ST(isST=1) 5%（入场日isST，缺失用信号日isST）。prev_close为上一交易日close、非官方preclose，除权除息日差异未核实；新股上市初期无涨跌幅等特殊情形日线无法识别、未核实（开盘涨幅超板幅+2pp异常{cnt.get('open_ret_above_limit_plus2pp_anomaly',0)}条，含除权口径差）。
- 开盘涨停：open≥涨停价-0.005；一字封死（买不进主判据）：open/high/low/close均在涨停价±0.005内；开盘涨停后打开：开盘涨停但low<涨停价-0.005（盘中可能买进，不计封死）。一字板仍可能有排队成交量，真实可买量未核实，故封死率是买不进的代理上界口径而非逐笔实测。
- 信号A=全部股票日（基线）；信号B=信号日收盘涨停（close≥当日涨停价-0.005），对应追涨停/涨停次日入场类策略的乐观偏差场景。市值字段缺失，用信号日成交额amount分档作代理并明示非市值；amount缺失单列。

## A 全样本逐年（基线）

{tbl_year("A_all")}
## B 信号日收盘涨停→次日逐年

{tbl_year("B_close_limitup")}
B分ST：ST信号{res['B_close_limitup']['by_ST']['ST']['signal_n']}、封死率{pct(res['B_close_limitup']['by_ST']['ST']['sealed_rate'])}；非ST信号{res['B_close_limitup']['by_ST']['nonST']['signal_n']}、封死率{pct(res['B_close_limitup']['by_ST']['nonST']['sealed_rate'])}（ST板幅5%封板更容易，两者不可直接比强弱）。

## 成交额分档（市值代理）

A全样本：

{tbl_tier("A_all")}
B收盘涨停信号：

{tbl_tier("B_close_limitup")}
## 乐观偏差量化（B）

- 入场日收盘相对prev_close均值：全部B信号{pct(B['mean_entry_close_ret_all'])}、一字封死子集{pct(B['mean_entry_close_ret_sealed'])}、可买（非封死）子集{pct(B['mean_entry_close_ret_buyable'])}。封死子集恰是最强的一批，按信号日收盘价/次日开盘价假设成交会把这批收益计入，每信号高估约{B.get('optimism_bias_pp_per_signal')}pp；另有次日无行{pct(B['missing_next_rate'])}同样不可成交，未计入上述偏差。
- 开盘涨停但盘中打开{B['open_at_then_opened']}条（占开盘涨停{pct(B['opened_share_of_open_at'])}）：只看开盘价会误判为买不进，实际盘中打开后可买（价格未核实）；反之只按开盘价成交假设对一字封死{B['sealed_yizi']}条完全不可执行。两类误差方向相反，须分开报、不可抵消。另开盘涨停但既非一字封死亦非盘中打开（high超涨停价等异常口径）B共{B['open_at_limit']-B['sealed_yizi']-B['open_at_then_opened']}条、A共{A['open_at_limit']-A['sealed_yizi']-A['open_at_then_opened']}条，逐条原因未核实。

## 边界

- 只做封死比例诊断，不扫阈值、不换分半、不升级任何策略；formal_pass=0，正式过线0，不报过线。未改HELPER_TODO.md与已有文件，只新增research/helper/2651_topic/。
- 2023/2026为残年，逐年比较以2024/2025完整年为主；含退市为manifest宇宙口径，164只全程无行与次日无行逐只原因未核实；数字不确定处已写未核实。
"""
open(os.path.join(OUTDIR,"report.md"),"w").write(report)
print("CONCL:",concl)

#!/usr/bin/env python3
"""340 纸面跟踪日志模板: 生成 research/helper/paper/README.md 内容并试填一日校验.

增量定位(避免与286/287重复):
- 286 = 可执行选股脚本, 输出 paper62_<信号日>_0932.log 文本日志(候选+暂定门), 无台账字段定义.
- 287 = 机器可读 CSV 模板(候选52字段+每日21字段)+校验器, 行级权威记录.
- 340(本项) = paper/ 目录的人读入口 README: 每日一页日志的字段定义/填写时序/状态机,
  与286日志、287 CSV 的字段映射, 并试填一日(2026-12-08信号日)做算术与状态校验.
本脚本不选股、不下单、不抓数据; 试填数字全部引286/287报告, 未到期字段留空=未核实.
用法: python3 run.py            # 写 paper_README.md(同目录) 并打印校验结果
      python3 run.py --check-only
"""
import argparse, os, sys

# 每日字段定义: (组, 字段, 类型/枚举, 填写时点, 来源/映射)
FIELDS = [
 # A 日头
 ("A日头","log_date","YYYY-MM-DD(信号日T)","T收盘后","287 signal_date"),
 ("A日头","data_asof","YYYY-MM-DD","T收盘后","286 PANEL data_asof; 287 data_asof"),
 ("A日头","strategy_version","文本(如62 D+门lag1冻结版)","T收盘后","口径变更须新开版本,旧行不改"),
 ("A日头","run_time","HH:MM(目标09:32记录/收盘后回填)","填写时","286 run_time_target"),
 ("A日头","paper_only","是(固定)","T收盘后","纸面only,不下单"),
 # B 门与漏斗
 ("B门与漏斗","gate_provisional","开/关/未核实(T收盘暂定)","T收盘后","286 GATE provisional_signal_close"),
 ("B门与漏斗","gate_provisional_margin_pct","%(等权净值/MA20-1)","T收盘后","286 +0.8871%示例"),
 ("B门与漏斗","gate_entry_confirmed","开/关/未核实(T+1收盘确认)","T+1收盘后","287 gate_entry; 与暂定不一致须记翻转"),
 ("B门与漏斗","funnel_counts","文本链(主板→…→候选)","T收盘后","286 FUNNEL; 287 daily漏斗列"),
 ("B门与漏斗","candidates_n","整数(过滤前)","T收盘后","287 candidates_n"),
 ("B门与漏斗","after_fin_filter_n","整数(epsTTM>=0后)","T收盘后","287 after_fin_filter_n"),
 ("B门与漏斗","selected_n","整数(<=空槽数)","T收盘后","287 selected_n; 超槽记seed"),
 ("B门与漏斗","zero_candidate_yn","是/否(零候选日也填本页)","T收盘后","287 zero_candidate_yn"),
 # C 候选行(每只一行,含被过滤者)
 ("C候选行","code_name","代码+名称","T收盘后","287 code/name"),
 ("C候选行","signal_close","元","T收盘后","287 signal_close; <3不合格"),
 ("C候选行","features_pct","r20/amt20/off60及分位","T收盘后","286 CAND; 287 ret20/amt20/dd60列"),
 ("C候选行","eps_ttm_disclose","epsTTM+披露日","T收盘后","287 eps_ttm/fin_disclose_date"),
 ("C候选行","eligible_selected","合格是/否+选中是/否+槽号","T收盘后","287 eligible_yn/selected_yn/slot_no"),
 ("C候选行","exclude_reason","枚举/空(财报亏损/ST/价<3/未选中…)","T收盘后","287 exclude_reason; 被过滤不补位"),
 # D 入场回填
 ("D入场","entry_date_planned_actual","计划T+1 / 实际(顺延填实际)","T+1收盘后","287 entry_date_planned/actual_entry_date"),
 ("D入场","entry_close_price","元(T+1收盘纸面买价)","T+1收盘后","287 entry_close/actual_entry_price"),
 ("D入场","buyable_yn_reason","是/否+原因(封涨停/停牌/ST/门关/无成交/价<3)","T+1收盘后","287 buyable_yn/unbuyable_reason"),
 ("D入场","slot_weight","1/8每槽(等权);现金槽单列","T+1收盘后","287 slot_no; 本项定权重口径"),
 # E 持仓与退出
 ("E退出","exit_date_planned","入场+10交易日","T+1收盘后","287 exit_date_planned"),
 ("E退出","exit_actual_price","实际卖出日+收盘价(封跌停/停牌顺延)","卖出日收盘后","287 actual_exit_date/price"),
 ("E退出","gross_ret","actual_exit/actual_entry-1","卖出日收盘后","287 gross_ret"),
 ("E退出","net_ret_cost005","(1+gross)*(1-0.005)-1","卖出日收盘后","287 net_ret_cost005; 固定扣0.5%"),
 ("E退出","benchmark_excess","主板等权同窗收益/超额","卖出日收盘后","287 benchmark_ret_same_window/excess_ret"),
 # F 异常与签核
 ("F签核","anomalies","文本(门翻转/顺延/数据缺口/未核实项)","当日","本项新增:异常集中一栏,不散落notes"),
 ("F签核","data_source","文本(脚本日志/CSV/报告路径)","当日","287 data_source"),
 ("F签核","backfill_verified","回填日+已核对是/否","回填时","287 backfill_date/verified_yn"),
]

# 试填一日: 2026-12-08 信号日 (数字引286 output.txt / 287 示例, 见 report.md)
TRIAL = {
 "log_date":"2026-12-08","data_asof":"2026-12-08","gate_provisional":"开",
 "gate_provisional_margin_pct":0.8871,"gate_entry_confirmed":"开",
 "funnel":"3446->3191->3182->3182->2904->2822->2822->2822->3",
 "candidates_n":3,"after_fin_filter_n":2,"selected_n":2,"slots_total":8,
 "entry_date":"2026-12-09","exit_date_planned":"2026-12-23",
 "rows":[
   dict(code="001234",name="泰慕士",signal_close=19.96,eps_ttm=0.4494,eligible="是",selected="是",entry_close=19.72,buyable="是",exclude=""),
   dict(code="002999",name="天禾股份",signal_close=5.24,eps_ttm=0.1744,eligible="是",selected="是",entry_close=5.11,buyable="是",exclude=""),
   dict(code="603900",name="莱绅通灵",signal_close=5.05,eps_ttm=-0.0393,eligible="否",selected="否",entry_close=None,buyable="否",exclude="财报亏损"),
 ],
}

def validate(t):
    errs=[]
    if t["selected_n"]>t["slots_total"]: errs.append("selected>slots")
    if t["after_fin_filter_n"]>t["candidates_n"]: errs.append("after_fin>candidates")
    if sum(1 for r in t["rows"] if r["selected"]=="是")!=t["selected_n"]: errs.append("selected行数不一致")
    for r in t["rows"]:
        if r["eps_ttm"]<0 and r["eligible"]=="是": errs.append(f"{r['code']} 亏损却合格")
        if r["signal_close"]<3 and r["eligible"]=="是": errs.append(f"{r['code']} 价<3却合格")
        if r["buyable"]=="是" and (r["entry_close"] is None or t["gate_entry_confirmed"]!="开"):
            errs.append(f"{r['code']} 可买但无入场价/门未开")
        if r["buyable"]=="否" and not r["exclude"]: errs.append(f"{r['code']} 不可买无原因")
    if not (t["log_date"]<t["entry_date"]<t["exit_date_planned"]): errs.append("日期序错误")
    return errs

def net_ret(entry, exit_):  # 扣0.5%净收益, 与287校验器同式
    return (exit_/entry)*(1-0.005)-1

README = """# research/helper/paper/ 纸面跟踪日志说明(第340项)

纸面 only,不下单、不动真钱。本目录是 62 策略(D+门 lag1 冻结口径)纸面跟踪的落点:
286 脚本的每日 `paper62_<信号日>_0932.log` 写到这里;287 的候选/每日 CSV 是行级权威记录;
本 README 定义**每日一页日志**的字段、填写时序与状态机,是人读入口,不替代 287 CSV。

## 与 286/287 的分工(增量说明)

| 项 | 交付 | 本 README 的增量 |
|---|---|---|
| 286 | 选股脚本+09:32 文本日志(候选+暂定门),无台账定义 | 定义日志页字段与门暂定→确认两段状态 |
| 287 | CSV 模板(候选52字段+每日21字段)+校验器 | 压缩为每日一页 31 字段(下表),逐字段映射回 287 列名;新增异常栏与槽位权重口径 |

## 每日字段定义(31 字段,六组)

{field_table}

## 填写时序(防事后改口)

1. **T 收盘后**:填 A/B/C 组。门只填暂定(`gate_provisional`),不得预填确认门与未来价格;被过滤/未选中者保留行、不补位;零候选日也填一页。
2. **T+1 收盘后**:回填 `gate_entry_confirmed` 与 D 组。暂定与确认不一致记入 `anomalies`(门翻转);买不进必须写原因枚举;封涨停顺延填实际入场日并注明顺延天数,连续涨停跳过该笔。
3. **卖出日(入场+10 交易日)收盘后**:填 E 组。封跌停/停牌顺延填实际值,计划日不改;净收益固定扣 0.5%:`net=(exit/entry)*(1-0.005)-1`。
4. 每页填 F 组;数字不确定留空并在 `anomalies` 写「未核实」,禁止手算组合终值(另项按 8 槽等权复算)。

## 状态机(每只候选)

`候选 -> 合格/被过滤(终) -> 选中/未选中(终) -> 可买入场/买不进(终,写原因) -> 持仓中 -> 已卖出结算(毛/扣0.5%净/超额)`
任一终态不得回改;纠错新开一行并在 `anomalies` 注明更正关系。

## 试填一日:2026-12-08 信号日(数字引 286/287,未到期留空)

- 日头:log_date=2026-12-08,data_asof=2026-12-08,strategy=62 D+门lag1冻结版,paper_only=是
- 门与漏斗:gate_provisional=开(+0.8871%),gate_entry_confirmed=开(2026-12-09);
  funnel=3446→3191→3182→3182→2904→2822→2822→2822→3;candidates_n=3,after_fin_filter_n=2,selected_n=2,zero_candidate=否
- 候选行:
  - 001234 泰慕士 signal_close=19.96 epsTTM=0.4494 合格=是 选中=是 entry(2026-12-09)=19.72 buyable=是 exit_planned=2026-12-23 net=未到期(未核实)
  - 002999 天禾股份 signal_close=5.24 epsTTM=0.1744 合格=是 选中=是 entry(2026-12-09)=5.11 buyable=是 exit_planned=2026-12-23 net=未到期(未核实)
  - 603900 莱绅通灵 signal_close=5.05 epsTTM=-0.0393 合格=否 选中=否 exclude=财报亏损(不补位)
- 槽位:2/8 槽已填,每槽权重 1/8,已投权重 25%,现金 6 槽 75%
- 异常:无;卖出未到期,结算字段留空=未核实。data_source=286日志+287示例CSV;backfill_verified=是(与286/287交叉核对)
"""

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--check-only",action="store_true"); a=ap.parse_args()
    groups={}
    for g,*_ in FIELDS: groups[g]=groups.get(g,0)+1
    errs=validate(TRIAL)
    # 公式自检(合成数,非真实收益): entry=10 exit=11 -> gross=+10% net=+9.45%
    formula_ok = abs(net_ret(10.0,11.0)-0.0945)<1e-12
    print("item=340 paper_log_template README+试填一日")
    print(f"daily_fields={len(FIELDS)} groups={groups}")
    print(f"trial log_date={TRIAL['log_date']} entry={TRIAL['entry_date']} exit_planned={TRIAL['exit_date_planned']}")
    print(f"trial candidates={TRIAL['candidates_n']} after_fin={TRIAL['after_fin_filter_n']} selected={TRIAL['selected_n']}/{TRIAL['slots_total']} slots cash_slots={TRIAL['slots_total']-TRIAL['selected_n']}")
    print(f"trial invested_weight={TRIAL['selected_n']/TRIAL['slots_total']:.2%} cash_weight={(TRIAL['slots_total']-TRIAL['selected_n'])/TRIAL['slots_total']:.2%}")
    print(f"trial gate_provisional={TRIAL['gate_provisional']} margin=+{TRIAL['gate_provisional_margin_pct']:.4f}% gate_entry_confirmed={TRIAL['gate_entry_confirmed']}")
    for r in TRIAL["rows"]:
        print(f"  row {r['code']} {r['name']} signal_close={r['signal_close']} eps_ttm={r['eps_ttm']} eligible={r['eligible']} selected={r['selected']} entry_close={r['entry_close']} buyable={r['buyable']} exclude={r['exclude'] or '-'} net_ret_cost005=未到期/未核实")
    print(f"formula_check net_ret(10->11)={net_ret(10.0,11.0):.4f} expect=0.0945 ok={formula_ok} (合成自检,非真实收益)")
    print(f"trial_errors={errs} errors_n={len(errs)}")
    if not a.check_only:
        table="| 组 | 字段 | 类型/枚举 | 填写时点 | 来源/映射 |\n|---|---|---|---|---|\n"+"\n".join(
            f"| {g} | `{f}` | {t} | {w} | {s} |" for g,f,t,w,s in FIELDS)
        out=os.path.join(os.path.dirname(os.path.abspath(__file__)),"paper_README.md")
        with open(out,"w",encoding="utf-8") as fh: fh.write(README.format(field_table=table))
        print(f"readme_written={out} bytes={os.path.getsize(out)}")
    print("backtest=无(模板项;P2回测格不适用/未核实) paper_only=是 不下单")
    return 1 if (errs or not formula_ok) else 0

if __name__=="__main__": sys.exit(main())

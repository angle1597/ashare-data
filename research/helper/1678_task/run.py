#!/usr/bin/env python3
"""1678 执行单(1668五时点)与滑点记录器(1672二十字段)映射校验。只记录不判定。
字段清单逐字摘自1668/1672/1665 report.md;分类:有对应/无对应/时点错位。
时点错位=有近似对应字段但时点或定义不一致,单列不并入有对应。"""
from collections import Counter

# 1672二十字段 -> (1668时点, 1668对应字段, 分类, 说明)
MAP20 = [
 ("trade_id","-","-","无对应","1668无往返编号字段"),
 ("leg_id","-","-","无对应","1668无逐腿编号;62槽位/W4单槽非leg_id"),
 ("strategy_id","盘前","62轨/W4轨(隐含分轨)","有对应","1668以62/W4分节,无同名字段,靠分节区分"),
 ("signal_date","盘前","t-1/前一交易日(隐含)","无对应","1668无同名字段,仅t-1记法"),
 ("leg_date","盘前/收盘后","12-14执行日/t/exit_date","有对应","日期隐含于时点与exit_date,无同名字段"),
 ("side","-","买入(t收盘买)/卖出(exit)隐含","无对应","1668无side字段,方向靠动作隐含"),
 ("code","盘前","candidate_codes/preselected标的","有对应","候选代码集对应单腿code,粒度不同(集vs单)"),
 ("signal_price","盘前","prev_close(非官方preclose)","时点错位","值同为前收,但1668prev_close服务W4限价,62入场为t收盘;且官方preclose本地无字段"),
 ("auction_price","09:25竞价","auction_open","有对应","同为09:25竞价价,命名不同;1668另有open_ratio/open_class"),
 ("auction_source","09:25竞价","记录所用source(降级动作)/snapshot_status","有对应","1668要求记source但无同名字段;快照状态另有snapshot_status"),
 ("first_min_price","09:32(含09:31)","first_min_price","时点错位","字段同名,但1668归入09:32时点、1672定义09:31首根bar收盘,标签差1分钟"),
 ("first_min_source","09:32(含09:31)","first_min_source(+first_min_time)","有对应","同名对应;1668另有first_min_time,1672无独立时间戳字段"),
 ("close_price","收盘后","62 t收盘买入场价/W4 exit_close","时点错位","单字段兼62入场价(当日)与W4离场价(次日),1668分属不同时点/动作"),
 ("price_source","-","-","无对应","1668无signal/close来源字段;仅竞价source与first_min_source"),
 ("dev_auction_signal_pct","09:25竞价","open_ratio(派生:open_ratio-1)","有对应","1668记比值,1672记偏差%,可派生非同名"),
 ("dev_close_first_pct","-","-","无对应","1668无收盘/首分钟偏差字段(snapshot_dev_pct为快照vs日线open,不同)"),
 ("slippage_pct","09:32/收盘后","print_slippage_pct(近似)","时点错位","1668为轨B print滑点,1672为竞价->首分钟;且62回测t收盘成交,晨间代理与收盘入场时点不一致(1665已声明局限)"),
 ("valid_flag","盘前/盘中","data_status/snapshot_status(近似)","无对应","1668状态字段不等于是否计入滑点中位,无同义字段"),
 ("missing_reason","盘前/盘中","missing_reason","有对应","同名;1668枚举未列全,1672枚举7值"),
 ("notes","盘前/盘中","notes","有对应","同名;两边均跨时点补记、无时间戳"),
]

# 1668字段(去重,盘中无新增只复用) -> (时点, 1672对应, 分类)
REV = [
 ("gate水平/MA20/above[t-1]","盘前","-","无对应"),
 ("n_elig/n_mask/n_candidates","盘前","-","无对应"),
 ("candidate_codes","盘前","code","有对应"),
 ("shuffle_order","盘前","-","无对应"),
 ("8槽空槽/每槽0.125","盘前","-","无对应"),
 ("candidate_frozen","盘前","-","无对应"),
 ("preselected_limit/preselect_hash","盘前","-","无对应"),
 ("slot_free_limit/slot_free_print","盘前","-","无对应"),
 ("prev_close","盘前","signal_price","时点错位"),
 ("limit_price=0.97x前收","盘前","-","无对应"),
 ("strict_flag/rp60/涨停标记","盘前","-","无对应"),
 ("data_status","盘前/盘中","valid_flag(近似)","无对应"),
 ("missing_reason","盘前/盘中","missing_reason","有对应"),
 ("notes","盘前/盘中","notes","有对应"),
 ("isST/amount/turnover","盘前","-","无对应"),
 ("name","盘前","-","无对应"),
 ("官方preclose","盘前","signal_price(非官方替代)","时点错位"),
 ("auction_open","09:25","auction_price","有对应"),
 ("open_ratio","09:25","dev_auction_signal_pct(派生)","有对应"),
 ("open_class三分类","09:25","-","无对应"),
 ("limit_event_fill/limit_fill_price","09:25","-","无对应"),
 ("print_inband/带内哈希预选","09:25","-","无对应"),
 ("snapshot_status","09:25/盘中","missing_reason(部分)","无对应"),
 ("first_min_price","09:32","first_min_price","时点错位"),
 ("first_min_time","09:32","-","无对应"),
 ("first_min_source","09:32","first_min_source","有对应"),
 ("print_event_fill/print_fill_price","09:32","-","无对应"),
 ("print_slippage_pct","09:32","slippage_pct(近似)","时点错位"),
 ("daily_open","收盘后","-","无对应"),
 ("snapshot_dev_pct/anomaly_count","收盘后","-","无对应"),
 ("daily_summary五计数","收盘后","-","无对应"),
 ("elig[12-14]复核","收盘后","-","无对应"),
 ("封死/替补pending_since/nosub/never_filled","收盘后","missing_reason=sealed_limit(部分)","无对应"),
 ("t收盘买原始+前复权入场价","收盘后","close_price(原始价部分)","时点错位"),
 ("计划离场日","收盘后","leg_date(卖腿,部分)","无对应"),
 ("三成本槽位资金/组合净值/等权基准","收盘后","-","无对应"),
 ("exit_date/exit_close/exit_delay_reason","收盘后","leg_date/close_price(部分)","时点错位"),
 ("gross_ret/net_ret三成本/cum_net05_factor","收盘后","-","无对应"),
 ("六源补齐复跑比对","收盘后","-","无对应"),
]

def main():
    c20 = Counter(m[3] for m in MAP20)
    crev = Counter(r[3] for r in REV)
    print("1678 映射校验(只记录不判定)")
    print(f"1672字段总数={len(MAP20)} 有对应={c20['有对应']} 无对应={c20['无对应']} 时点错位={c20['时点错位']}")
    for f,tp,corr,cat,note in MAP20:
        print(f"  [{cat}] {f} <- {tp}:{corr} | {note}")
    print(f"1668字段组总数={len(REV)} 有对应={crev['有对应']} 无对应={crev['无对应']} 时点错位={crev['时点错位']}")
    for f,tp,corr,cat in REV:
        print(f"  [{cat}] {tp}:{f} -> {corr}")
    by_tp = Counter(r[1] for r in REV)
    print("1668各时点字段组数:", dict(by_tp))
    print("五时点=盘前/09:25竞价/09:32(含09:31)/盘中(无新增)/收盘后")
    checks = [
        ("1672恰20字段", len(MAP20)==20),
        ("20字段分类和=20", sum(c20.values())==20),
        ("1668分类和=总数", sum(crev.values())==len(REV)),
        ("时点错位20侧=4", c20['时点错位']==4),
        ("无对应20侧=7", c20['无对应']==7),
        ("有对应20侧=9", c20['有对应']==9),
    ]
    for name,ok in checks: print(f"check {name}: {'PASS' if ok else 'FAIL'}")
    print(f"checks {sum(ok for _,ok in checks)}/{len(checks)} PASS")
    assert all(ok for _,ok in checks)

if __name__ == "__main__":
    main()

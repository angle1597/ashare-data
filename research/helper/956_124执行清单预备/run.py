# -*- coding: utf-8 -*-
"""956: 12-13 的124执行清单完整性自检。只计数/校验字段,不执行任何 dry-run、不联网、不下单。"""
# 每项: (编号, 链路, 标题, 命令, 预期输出, 失败判据)
ITEMS = [
 ("A1","候选生成","63冷门记录器 dry-run(信号日=最近交易日)","python3 research/helper/63_paper_track/paper_track.py --paper-dir research/helper/paper --seed-candidates <62_cold_final/candidates.csv>","退出码0;打印信号日/候选数/持仓数/纸面净值;paper/cold_<信号日>.json 更新","退出码非0;信号日不是最近交易日;候选数与漏斗末级不一致;净值缺失 -> 记原因,不改规则"),
 ("A2","候选生成","120 W4记录器 dry-run(入场日=12-14)","python3 research/helper/120_w4_paper/run.py --date 2026-12-14 --out-dir research/helper/paper","退出码0;打印漏斗 3446->...->候选数;生成 w4_2026-12-14.json 候选段(竞价段标未核实)","缓存止日<12-11导致T-1不是12-11;漏斗任一级为0且无说明;候选含ST/价<3 -> 记原因"),
 ("A3","候选生成","候选文件字段抽查","python3 -c \"import json;print(json.load(open('research/helper/paper/cold_<信号日>.json')).keys())\" 及 w4 同法","两文件可解析;含日期/候选列表/漏斗或计数段","JSON 解析失败;日期字段与文件名不一致;候选为空且无薄池说明"),
 ("B1","竞价快照","9:25竞价工作流存在性与触发方式核对(只读)","PAT get-file .github/workflows/crawl-auction.yml 与 auction-0930.yml;list-runs 看最近一次","两文件 status 200;最近一次 run 有结论(success/failure 均记录)","文件404;最近 run 无结论且超时;403/429 立即停并记录,不重试"),
 ("B2","竞价快照","crawl/auction.py 入口与产物名核对(只读,不运行采集)","PAT get-file crawl/auction.py 看头部说明","产物 auc_YYYYMM.parquet(09:25撮合价/量/笔数)与 aucseries_YYYYMM.parquet 说明在","脚本缺失或产物名变更未同步64的 --auction-parquet 参数 -> 记原因"),
 ("B3","竞价快照","64竞价接入 dry-run(无真实快照=开盘代理)","python3 research/helper/64_auction_paper/auction_paper.py --cold-json research/helper/paper/cold_<信号日>.json --daily-bs ~/workspace/18w-work/data/daily_bs.parquet --paper-dir research/helper/paper","退出码0;输出行数=候选+持仓;真实竞价行0时明确标代理/未核实;生成 cold_auction_<日期>.json/csv","把开盘价冒充9:25竞价;行数对不上候选+持仓;daily_bs 缺信号日 -> 记原因"),
 ("B4","竞价快照","64真实快照接入预演参数(12-14盘后才用,12-13只核对参数)","同 B3 加 --auction-parquet <auc_202612.parquet>","12-13只确认参数存在(--help 可见);不实际跑真实快照","参数不存在/拼写与脚本不一致 -> 记原因,12-14前修"),
 ("B5","竞价快照","120竞价带判定预演(样本价注入,不用真实竞价)","python3 research/helper/120_w4_paper/run.py --date 2026-12-14 --auction-json '{\"<候选代码>\":<前收*0.965>}' --auction-time 09:26 --out-dir /tmp/w4_dryrun","样本候选判落带[0.96,0.97];其余标未核实;产物只写 /tmp 不污染 paper/","落带判定与手算不一致;未注入者被默认判成交 -> 记原因"),
 ("C1","到期回填","63到期/持仓回填检查","同 A1 命令重跑后查 paper/cold_<信号日>.json 持仓段:首批2只到期日(12-23)与已持有天数","持仓2只在册;到期日/持有天数与交易日历一致;未到期不提前平仓记账","持仓丢失/重复;到期日算错;12-10/11收盘仍缺却已记收益 -> 标未核实"),
 ("C2","到期回填","120次日收盘回填检查","查 paper/w4_2026-12-09.json 结果段:竞价/次日收盘字段","无数据字段全标未核实;有日线后才填毛收益与净收益(毛-0.5%)","未核实字段被填0或估算值冒充 -> 记原因,不改规则"),
 ("C3","到期回填","64竞价表现回填检查","查 paper/cold_auction_<日期>.json:每行竞价/代理标记","每行标记真实竞价或开盘代理;缺口%可复算","标记缺失;缺口%与(开盘/昨收-1)对不上"),
 ("D1","汇总判定","三链路结论汇总写124报告","汇总 A/B/C 每项 pass/fail+证据路径,写 research/helper/124_*/report.md(P2表开头)","每项有结论与证据;失败项写原因不改规则;未核实不编","任一项无结论;失败被写成通过;数字无出处"),
 ("D2","汇总判定","12-14开盘前时序确认","核对:9:20前120候选/9:25竞价快照/9:26落带判定/15:30后63生成次日候选","时序表与63/64/120报告口径一致;冲突项列明","时序冲突未列明;把12-13(周日)dry-run误当真实竞价日"),
]
def main():
    groups={}
    bad=[]
    for it in ITEMS:
        groups[it[1]]=groups.get(it[1],0)+1
        if len(it)!=6 or any(not str(x).strip() for x in it): bad.append(it[0])
    print(f"items_total={len(ITEMS)}")
    for g in ("候选生成","竞价快照","到期回填","汇总判定"):
        print(f"group_{g}={groups.get(g,0)}")
    print(f"fields_per_item=6 (编号/链路/标题/命令/预期输出/失败判据)")
    print(f"incomplete_items={len(bad)} {bad}")
    print(f"ids_unique={len(set(i[0] for i in ITEMS))==len(ITEMS)}")
    print("dry_run_executed=0 (只预备不执行)")
    print("check_pass=" + str(len(bad)==0 and len(ITEMS)==13))
if __name__=="__main__": main()

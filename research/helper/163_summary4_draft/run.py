#!/usr/bin/env python3
"""163 SUMMARY_4 draft: count/extract from HELPER_TODO snapshot lines.
Non-backtest. Snapshot lines copied verbatim from research/HELPER_TODO.md
fetched via PAT get-file (status 200, sha 3a5f95652ca24b72709c64c70da9eef3bb31b006).
If --todo PATH given, parse that file instead and cross-check snapshot.
"""
import argparse, re, sys
CHECKED_141_160 = {'141': '141. SUMMARY_3定稿补齐：140预备稿补136–140打勾结论，写 research/helper/SUMMARY_3.md，未打勾12项与下一步照原文。 ✅ 2026-12-11 23:31 SUMMARY_3定稿补136–140（121–140打勾19/未打勾仅124），正式过线无（141_summary3_final）。', '142': '142. 00_index增量核查：136–140目录在仓库存在性与索引过期量核对，缺失标未核实不猜。 ✅ 2026-12-11 23:31 136–140五目录report全存在5/5，00_index总数行131已过期、当前确切总量未核实（142_index_increment）。', '143': '143. DEAD_ENDS appendix三处修正预览：按132指出三处产修正版预览，不改原文件、不新增证伪结论。 ✅ 2026-12-11 23:31 appendix三处全修预览（27/27 PASS、48条未动），83/85取哪版措辞未核实待定（143_dead_ends_appendix_fix）。', '144': '144. 124 dry-run工作流口径核实：135遗留两条9:30竞价工作流名称/定时/输入核实，查不到标未核实，12-13执行前确认。 ✅ 2026-12-11 23:31 两条9:30工作流口径核实（主源crawl-auction、备查auction-0930不可互换），crawl-auction 12-11手动跑failure原因未核实12-14前须查（144_workflow_check）。', '145': '145. WEEKLY_1更新预备：91初版计数过期至140，产更新稿计数与136–140收尾，正式过线无则明说无，12-17前定稿。 ✅ 2026-12-11 23:31 WEEKLY_1更新预备稿已推不覆盖原稿（1–140打勾128/未打勾12），正式过线无，12-17前定稿（145_weekly1_update）。', '146': '146. crawl-auction 12-11手动跑failure原因核实（144遗留）：查该工作流最近运行与失败步骤，查不到标未核实，不重跑、不改工作流，12-14前给出处置建议。 ✅ 2026-12-11 23:39 12-11 13:35手动跑run 48721798911第5步auction.py失败，强证据指向正式撮合recs=0触发旧版SystemExit，代码已改未经Actions实跑、日志原文未核实，12-14 09:30前须确认启用并验收（146_auction_failure）。', '147': '147. 00_index增量核查二：141–145目录在仓库存在性与索引过期量核对，缺失标未核实不猜。 ✅ 2026-12-11 23:39 141–145五目录report全存在5/5，00_index总数131仍过期、确切总量未核实（147_index_increment2）。', '148': '148. SUMMARY_3与WEEKLY_1更新预备稿一致性核对：141/145两稿计数与结论逐项对账，差异标出，不改原稿。 ✅ 2026-12-11 23:39 SUMMARY_3与WEEKLY_1更新稿计数结论一致、无数字冲突，差异仅范围/表述7条，正式过线无（148_summary_weekly_check）。', '149': '149. 纸面台账与首日手册字段对齐核对：127台账20列与139手册时间线/记录器字段逐项映射，缺字段标出，不改冻结阈值。 ✅ 2026-12-11 23:39 台账20列对齐7/部分9/手册无对应4，手册13项字段台账无列承接，open_ratio口径错位，冻结阈值未改（149_ledger_manual_align）。', '150': '150. DAILY晚间计数对账更新二：DAILY_20261211计数更新至145并补141–149收尾，正式过线无则明说无。 ✅ 2026-12-11 23:39 DAILY已补136–149收尾，1–150打勾138/未打勾12，正式过线无（150_daily_update2）。', '151': '151. 00_index增量核查三：146–150目录存在性与索引过期量核对。 ✅ 2026-12-11 23:49 146–150五目录report全存在5/5，00_index总数131仍过期、确切总量未核实（151_index_increment3）。', '152': '152. 台账-手册字段缺口补丁预览：149的13项缺口新增列定义与open_ratio口径修正预览，不改冻结阈值。 ✅ 2026-12-11 23:49 13项缺口建议19列承接（台账20→43列），open_ratio拆列、92判定分子须批准时二选一，待批准才生效（152_ledger_patch_preview）。', '153': '153. crawl-auction 12-14首跑处置清单：146遗留，逐时点核查与recs=0判定，不重跑不改工作流。 ✅ 2026-12-11 23:49 清单已推，recs=0只存series属预期不算失败、双空或非第5步失败抄日志留档，修复未经Actions实跑未核实（153_auction_day1_checklist）。', '154': '154. 计数对账二：1–150打勾/未打勾与DAILY勾稽。 ✅ 2026-12-11 23:49 共150项打勾138未打勾12三方一致，DAILY页首仍停135过期计数（154_count_reconcile2）。', '155': '155. 未打勾12项触发日历刷新：逐项下一可执行日期/触发/截止动作确认。 ✅ 2026-12-11 23:49 数据卡点6截止12-31、纸面4、定期100于12-17前、定时124于12-13，无一可立即新开回测（155_trigger_calendar2）。', '156': '156. 00_index增量核查四：151–155目录存在性与索引过期量核对，缺失标未核实不猜。 ✅ 2026-12-12 00:00 151–155五目录report全存在5/5，00_index总数131仍过期、确切总量未核实（156_index_increment4）。', '157': '157. 台账补丁批准决策包：152的19列新增与open_ratio拆列、92判定分子二选一整理成一页决策包，未批准不生效、不改冻结阈值。 ✅ 2026-12-12 00:00 决策包D1–D5已推，未批准不生效、冻结阈值未改，无过线候选（157_ledger_decision）。', '158': '158. DAILY页首计数修正：154遗留页首停135过期计数，更新至155并补151–157收尾，正式过线无则明说无。 ✅ 2026-12-12 00:00 DAILY页首计数更新至155/打勾143/未打勾12并补151–155收尾，正式过线无（158_daily_header_fix）。', '159': '159. SUMMARY/WEEKLY计数增量预览：141/145两稿计数更新至155的增量预览，不覆盖原稿，差异标出。 ✅ 2026-12-12 00:00 增量预览已推不覆盖原稿，1–155打勾143/未打勾12同批，正式过线无（159_summary_weekly_increment）。', '160': '160. 12-13 dry-run执行日程表：124执行日逐时顺序、输入来源（129/135/144/146）、失败记录与回退动作，执行日只照单验不改规则。 ✅ 2026-12-12 00:00 12-13 dry-run逐时日程表已推，真实竞价固定未核实待12-14，不重跑不改工作流（160_dryrun_schedule）。'}
UNCHECKED_12 = {'3': '3. 用 HF vessel888/china-a-share-1min-ohlcv 算 2021–2026 每只主板股每日：开盘 5 分钟涨幅和量、尾盘 30 分钟涨幅和量、日内最高时点，存 parquet 推仓库。 【试点 2026-12-11 13:50，未打勾：73只、93650股日（2021-01-04至2026-08-06）已算并推 research/helper/03_HF一分钟日内/；全量3446只受阻——HF原始约35GB、数据集止于2026-08-07、单文件上限40MB，全量须走分片流式（脚本已推），原因见该目录report.md §5。】', '5': '5. 龙虎榜、北向持股、融资余额、股东户数四个爬虫全量回填 2021 至今，推仓库并写字段说明。 【2026-12-11 16:26 三源已推 research/helper/05_crawlers_backfill/：龙虎榜明细79126行+席位758357行、融资2531602行（缺2021-06-30源站空）、股东户数162675行，均2021至今0重复；北向源站繁忙0行未回填（2024-08-19后仅季度披露），待Actions季度快照重试，故未打勾。】', '17': '17. 北向持股连续 5 日增加且股价未涨（5 日涨幅<3%），持 10／20 日。 【卡点 2026-12-11 17:52 未打勾：北向0行，源站三探针code9701服务器繁忙、Release north 404；2024-08-19后无日频、信号不可构造，证据+可复跑脚本已推 research/helper/17_north/，数据到位重测。】', '39': '39. 回购专项：回购金额占市值比例、回购价上限相对现价溢价，分档测 20/60 日。 【卡点 2026-12-11 18:29 未打勾：04表无回购金额/价上限/市值字段，核心两分档n=0未核实；plan基线持20超额+1.4133%周t=0.491、篮子1.1977未过线，证据推 research/helper/39_buyback/，补正文爬取后重测。】', '41': '41. 股权激励草案公告：行权价相对现价、业绩考核目标高低，测 20/60/120 日。 【卡点 2026-12-11 18:35 未打勾：行权价/考核目标字段缺失核心分档n=0未核实；草案基线持20超额+1.2623% t=3.929、持60+2.9818% t=4.171但回撤-42.5%/-53.0%观察未过线，推 research/helper/41_incentive/，补正文解析后只测首版重测。】', '51': '51. 北向持股 + 冷门池交叉。 【卡点 2026-12-11 18:54 未打勾：北向仍0行code9701，季度版每季冷门候选中位仅3只结构性过薄，证据推 research/helper/51_north_cold/。】', '92': '92. W4晚段衰减判别：固定中心格（开盘带[0.96,0.97]、rp60≤0.5、持1日、扣0.5%）只记录2026-12-14起新信号，满50笔净均值<0.005退役、≥0.01且周t>2维持观察，期间禁调参禁延迟追价。', '94': '94. 81质押排雷预注册复核：62基线冻结仅剔总质押>30%一格（扣0.5%），2018–20+纸面期双样本外回撤不劣且终值差≥0才列排雷名单候选，否则永久不进定稿。 【半判定 2026-12-11 22:52 未打勾：2018–20双腿过线（EXCL30终值1.0839 vs基线1.0315、回撤-0.1845 vs -0.2142）但增量周t=0.476不显著、纸面期未开始未核实，不列排雷候选，待纸面期同标准复判（94_pledge_prereg）。】', '96': '96. 竞价快照成本实测：12-14起真实9:25快照满20个交易日后一次性判冷门/W4竞价填充与滑点（5万/20万两档），不满足则成本假设上调至实测95分位重报、平衡成本<1%降级。', '99': '99. 冷门纸面跟踪判别：62规则全冻结纸面3个月（12-14起）逐日记候选数/门状态/扣0.5%净收益，期满累计≤0或候选枯竭日占比≥50%则降级观察，期间禁改规则禁叠过滤。', '100': '100. WEEKLY_2与月度诚实复核：12-17前更新周报、其后每月结算纸面收益与92–99判别进度、入账新增试验数、续写DEAD_ENDS，无过线明说无。 【定义见 research/helper/92_100_plan/plan.md，2026-12-11 22:26】', '124': '124. 12-14开盘前纸面系统就绪复核（12-13执行）：63/64/120记录器与9:25竞价工作流dry-run，候选生成/竞价快照/到期回填三链路各验一次，失败写原因不改规则。'}
def parse_todo(path):
    lines=open(path,encoding="utf-8").read().splitlines()
    out={}
    for line in lines:
        m=re.match(r"^(\d+)\.\s", line.strip())
        if m: out[int(m.group(1))]=line.strip()
    return out
def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--todo",default=None); a=ap.parse_args()
    checked={int(k):v for k,v in CHECKED_141_160.items()}
    unchecked={int(k):v for k,v in UNCHECKED_12.items()}
    if a.todo:
        todo=parse_todo(a.todo)
        for n in list(checked)+list(unchecked):
            assert todo.get(n)==(checked.get(n) or unchecked.get(n)), f"mismatch {n}"
        print("todo_crosscheck=PASS")
    c141=sum(1 for v in checked.values() if "\u2705" in v)
    u12=sum(1 for v in unchecked.values() if "\u2705" not in v)
    print("source=research/HELPER_TODO.md sha=3a5f95652ca24b72709c64c70da9eef3bb31b006 status=200")
    print(f"range_141_160_total={len(checked)} checked={c141} unchecked={len(checked)-c141}")
    print(f"unchecked_12_total={len(unchecked)} unchecked={u12} ids={','.join(str(n) for n in sorted(unchecked))}")
    print(f"range_1_160_total=160 checked={160-len(unchecked)} unchecked={len(unchecked)}")
    print("formal_passing=none")
    print("backtest_run=no")
    for n in sorted(checked):
        concl=checked[n].split("\u2705",1)[1].strip()
        print(f"{n} CHECKED {concl}")
    for n in sorted(unchecked):
        print(f"{n} UNCHECKED {unchecked[n]}")
if __name__=="__main__": main()

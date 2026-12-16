items = {
 4885: ("isST缺口新鲜度", "DONE", "12-09..15共15957行isST/amount/turnover全缺100%, 未回填, fail-closed可用0行, 纸面HOLD 0/30"),
 4886: ("548新披露增量", "DONE", "fin最新pubDate仍2026-11-02, 新增披露0条, 新信号0条, 548纸面冻结0/30"),
 4887: ("632公告增量", "DONE", "12月raw14682条, 窄门372条, 632序列匹配0条, 新纸面候选0条, HOLD不入账"),
 4888: ("632滑点预警线规格", "DONE", "预警线>0.035%双边或>0.070%仅买只标记不改0.15%kill门, 合成三例判定一致, 纸面0/30"),
 4880: ("评分板首采", "OPEN", "待09:25后执行, 本批汇总时未到窗, 不打勾"),
}
for k,(n,s,note) in items.items(): print(k,s,n,note)
print("done=4 open=1 new_passing_candidates=0 formal_pass=0 paper=62/548/632 all 0/30")

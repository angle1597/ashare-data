# 4884 本批汇总: 状态取自 2026-12-16 07:34 拉取的 HELPER_TODO.md (sha 89c96c65)
items = {
 4880: ("评分板首采窗后执行", "OPEN", "待09:25后执行, 未到窗不打勾"),
 4881: ("公告窄门3组纸面规格冻结", "DONE", "三组规格冻结(入场2026-12-08/持有10日/26字段), 113组HOLD不入样本, 只建规格不入账"),
 4882: ("top20赢家事前门与冷门池反富集对照", "DONE", "事前门命中0.15%, 冷门池富集0.2221反富集, 追涨证伪不作买信号"),
 4883: ("62/548/632滑点kill对齐", "DONE", "632临界0.070%/往返<0.15%kill门太迟, 548临界0.866%门先触发, 纸面0/30"),
}
done = [k for k,v in items.items() if v[1]=="DONE"]
open_ = [k for k,v in items.items() if v[1]=="OPEN"]
for k,(name,st,note) in items.items():
    print(f"{k} {st} {name}: {note}")
print(f"done={len(done)} open={len(open_)} open_items={open_}")
print("new_passing_candidates=0 formal_pass=0 paper=62/548/632 all 0/30")
print("next_batch=4885-4889 appended (isST新鲜度/548增量/632增量/632滑点预警线/本批汇总)")

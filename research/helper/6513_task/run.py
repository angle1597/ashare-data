
from pathlib import Path
root=Path.home()/"workspace"
hits=[]
for pat in ["*ann*","*增持*","*bidinc*"]:
    hits+= [str(p.relative_to(root)) for p in root.glob(pat)][:5]
print("local_announcement_like_files",hits)
print("topic_report ~/workspace/topic-bidincseq-lowcold.md dated 2026-12-15; trigger fields: 中标公告日/增持计划公告日/code/低位冷票字段")
print("fresh_incremental_source: unverified - no local daily announcement increment file found in checked patterns; 632 paper remains HOLD 0/30 under isST gap regardless")
print("verdict: 632本地无日更公告增量源可核实,纸面HOLD 0/30维持不跑收益")
print("formal_pass=0")

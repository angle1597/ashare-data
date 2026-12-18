lines=[
"6540 aucseries设计为追加upsert非逐日覆盖,fetch下载失败静默吞掉可抹历史,修复清单已列,formal_pass=0",
"6541 W4触发清单冻结首个可判日未触发n=0/50,formal_pass=0",
"6542 未到16:40只报未到真账本7行哈希未变C1-C8不判定,formal_pass=0",
"6543 评分榜12-21二情形dry-run守卫全过真账本哈希不变,formal_pass=0",
"new_passing_candidate=none paper_62_548_632=HOLD_0/30 formal_pass_all=0",
]
print("\n".join(lines))
open(__import__("os").path.join(__import__("os").path.dirname(__file__),"output.txt"),"w").write("\n".join(lines)+"\n")

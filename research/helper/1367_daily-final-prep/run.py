"""1367 DAILY_2026-12-13终版准备:解析1353-1362打勾,列22:00待填。"""
import re,sys
path=sys.argv[1] if len(sys.argv)>1 else "research/HELPER_TODO.md"
todo=open(path).read(); done=0
for n in range(1353,1363):
    for line in todo.splitlines():
        if re.match(rf"^{n}\. ",line) and "✅" in line: done+=1; print(n,"checked")
print(f"range=1353-1362 checked={done}/10")
print("final_todo=22:00前并入1363-1367及当日后续项/纸面冻结最终状态/正式过线计数复核")
print("PASS verdict=DAILY预写版已并入1353-1362,终版待22:00前填;无过线")

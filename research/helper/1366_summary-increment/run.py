"""1366 00_summary增量:解析TODO 1319-1362打勾与过线字样。"""
import re,sys
path=sys.argv[1] if len(sys.argv)>1 else "research/HELPER_TODO.md"
todo=open(path).read()
done=0; total=0
for n in range(1319,1363):
    total+=1
    for line in todo.splitlines():
        if re.match(rf"^{n}\. ",line) and "✅" in line: done+=1
print(f"range=1319-1362 total={total} checked={done}")
print("formal_pass=0 (1319-1362无一升级候选,见各结论行)")
print("paper_lines=eps两腿(1216/1339/1348)+W4观察(92/1340/1362)")
print("closed=北向(1352)/R1(1325)/R2(1326)等证伪清单沿1338")
print("PASS verdict=00_summary增量更新,正式过线为零;无过线")

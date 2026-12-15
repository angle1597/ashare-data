import re, pathlib
src=pathlib.Path("/tmp/HELPER_TODO.md")
lines=src.read_text(encoding="utf-8",errors="ignore").splitlines() if src.exists() else []
def find(num):
    for l in lines:
        if re.match(rf"^{num}\.",l): return l
    return ""
out=[]
out.append(f"total_lines={len(lines)}")
out.append(f"checked_lines={sum('✅' in l for l in lines)}")
for kw in ["纸面","09:32","0/30","62/548","4689","4703"]:
    out.append(f"lines_containing[{kw}]={sum(kw in l for l in lines)} checked={sum(kw in l and '✅' in l for l in lines)}")
for num in [4689,4703,4810,2085,2392,2543,2650,2738,2743,4667,4731,4748,4753]:
    l=find(num)
    out.append(f"item{num}_checked={'✅' in l} :: {l[-220:] if l else 'NOT_FOUND'}")
# latest 62/548 mention
cand=[l for l in lines if "62/548纸面0/30" in l and "✅" in l]
out.append(f"latest_62_548_0of30_mentions={len(cand)} last={cand[-1][-180:] if cand else 'none'}")
out.append("scoreboard_4689_4703_status=unchecked_not_yet_window_2026-12-16_0900_rows=0_fail_closed (per task 05:47)")
out.append("paper_62=0/30 paper_548=0/30 paper_632_topic=0/30_unverified_in_HELPER_TODO (topic file only, frozen)")
out.append("formal_pass=0")
pathlib.Path(__file__).with_name("output.txt").write_text("\n".join(out)+"\n",encoding="utf-8")
print("\n".join(out))

#!/usr/bin/env python3
"""946 DAILY_20261212 定稿计数:解析 HELPER_TODO.md,复算打勾/未打勾/当日打勾/过线宣称。
用法: python3 run.py [HELPER_TODO.md路径]
默认依次找: 参数 > ../../HELPER_TODO.md(仓库内 research/helper/946_*/ 相对 research/)
           > ./HELPER_TODO.md > ../HELPER_TODO_snapshot.md(本地)
一行编号项=一项(重号761-765各2行按行计,见941);特殊项=P1-P5(首块)+K1-K2共7项。
打勾=行内含✅。过线宣称=含'过线'且非否定表述,逐行打印供人工核(94半判定等不算正式过线)。
"""
import re, sys, hashlib, pathlib, collections

def find():
    if len(sys.argv) > 1:
        return pathlib.Path(sys.argv[1])
    here = pathlib.Path(__file__).resolve().parent
    for p in [here / "../../HELPER_TODO.md", here / "HELPER_TODO.md",
              here / "../HELPER_TODO_snapshot.md"]:
        if p.exists():
            return p
    sys.exit("找不到 HELPER_TODO.md,请传路径参数")

path = find()
raw = path.read_bytes()
lines = raw.decode("utf-8").splitlines()
num = [l for l in lines if re.match(r"^\d+\.", l)]
# 特殊项:首块P1-P5(带✅注记者)+K1/K2;工作规范补丁里的P1-P3无✅不计
special = [l for l in lines if re.match(r"^(P[1-5]|K[12])\b", l) and "✅" in l]
checked = [l for l in num if "✅" in l]
unchecked = [l for l in num if "✅" not in l]
by_date = collections.Counter(re.search(r"✅ (\d{4}-\d{2}-\d{2})", l).group(1)
                              for l in checked if re.search(r"✅ \d{4}-", l))
neg = ["无过线", "未过线", "不过线", "正式过线无", "过线0", "过线=0", "仍为0",
       "无正式过线", "没有过线", "过线候选：无", "过线候选:无", "无一过线",
       "无候选过线", "无新增过线", "不构成新过线", "无干净真样本外过线"]
claims = [l for l in num + special if "过线" in l and not any(x in l for x in neg)]

print(f"source={path}")
print(f"sha256={hashlib.sha256(raw).hexdigest()}")
print(f"lines={len(lines)} numbered={len(num)} checked={len(checked)} unchecked={len(unchecked)}")
print(f"special_checked={len(special)} total_items={len(num)+len(special)} "
      f"total_checked={len(checked)+len(special)}")
for d in sorted(by_date):
    print(f"checked_on_{d}={by_date[d]}")
print("unchecked_ids=" + ",".join(re.match(r"^(\d+)", l).group(1) for l in unchecked))
print(f"overline_claim_lines_needing_review={len(claims)}")
for l in claims:
    print("CLAIM? " + l[:200])
assert len(checked) + len(unchecked) == len(num)
assert sum(by_date.values()) == len(checked)
print("assertions_ok=1")

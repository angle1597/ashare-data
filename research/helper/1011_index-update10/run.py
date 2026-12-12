# 1011 索引增量更新十: 1002-1006并入00_index, 正式过线复核
# 可复跑: python3 run.py  (读同目录00_index.md, 仓库内则读 ../00_index.md)
import re, pathlib, collections, hashlib
NEW_ROWS = ['| 1002 | 冷门suppressed排序带构成 | 待定 | 未过线 | 2026-12-12 20:46 top5后rank6-18连续带合计91占0.2339间隔最大5,带内仅6/13段全门关,只描述无过线（1002_cold-suppressed-rank-band）。 |', '| 1003 | 恐慌最差五批持有6-10日差形成构成 | 待定 | 未过线 | 2026-12-12 20:46 最差五批d6-d10增量合计-0.2409占最终差92.95%,d9+d10占80.10%,只描述无过线（1003_panic-worst5-gap-path）。 |', '| 1004 | 恐慌价步分位与篮子收益全期关系 | 待定 | 未过线 | 2026-12-12 20:46 分位三组高组独正net05+0.0289低/中同负非单调,含月内未来信息不可作过滤,原因未核实无过线（1004_panic-px-pct-basket-relation）。 |', '| 1005 | 三腿2026-08 W4腿次大队列8-26构成 | 待定 | 未过线 | 2026-12-12 20:46 8-26队列+0.0638单信号全种子同票,仅8-05的0.3508,只描述无过线（1005_three-leg-2026aug-w4-0826）。 |', '| 1006 | 索引增量更新九 | 待定 | 未过线 | 2026-12-12 20:46 992-1001共10行并入00_index.md旧条目零改动,正式过线复核仍0（1006_index-update9）。 |']
INC = '1011增量(2026-12-12): 1002-1006共5行并入,正式过线计数复核仍为0。'
BEFORE_SHA256 = 'f10c4d7effca27d756cd015900d82eb6f578c3281cd9ebe06e8f621f7ba53899'
here = pathlib.Path(__file__).parent
src = here / "00_index.md"
if not src.exists():
    src = here.parent / "00_index.md"
out = src.read_text()
for r in NEW_ROWS:
    assert out.count(r) == 1, r
assert out.count(INC) == 1
# 旧条目零改动: 剔除新增5行与增量注记后须逐字还原并入前索引(哈希比对)
recon = out.replace("\n" + "\n".join(NEW_ROWS) + "\n", "", 1)
assert recon.endswith("\n\n" + INC + "\n")
recon = recon[:-(len(INC) + 3)] + "\n"
assert hashlib.sha256(recon.encode()).hexdigest() == BEFORE_SHA256, "old entries changed"
rows = [int(m.group(1)) for m in re.finditer(r"^\| (\d+) \|", out, re.M)]
assert len(rows) == len(set(rows)), "duplicate row numbers"
status = collections.Counter(); klass = collections.Counter()
for l in out.splitlines():
    if re.match(r"\| \d+ \|", l):
        p = [x.strip() for x in l.strip().strip("|").split("|")]
        if len(p) >= 4:
            klass[p[2]] += 1; status[p[3]] += 1
formal_pass = klass.get("通过", 0)
assert formal_pass == 0
print(f"rows_before={len(rows)-len(NEW_ROWS)} added={len(NEW_ROWS)} rows_after={len(rows)} max={max(rows)} missing={[i for i in range(1002,1007) if i not in rows]}")
print("status_dist=" + str(dict(status)))
print("class_dist=" + str(dict(klass)))
print(f"formal_pass={formal_pass}")
print("old_entries_unchanged=OK")

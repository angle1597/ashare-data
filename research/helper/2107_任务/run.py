#!/usr/bin/env python3
"""2107 自查: 分类 2000 号以后 HELPER_TODO 条目 (只描述/审计/决策相关实证).

分类口径 (主分类, 互斥, 按题面+结论句人工编码于 OVERRIDE, 其余按链默认):
- 决策相关实证: 结果能改变去留/仓位/时点/成本容忍/是否过线 (含分半/随机对照/
  滑点/容量/持仓数/衰减体检等带判定或备选动作的检验).
- 审计: 核数据/计数/口径正确性 (ST/退市/数据质量/去重/复核), 能推翻数字但不选策略.
- 只描述: 分解/分布/形态/逐月逐周逐日构成, 题面明示只描述/不改规则/不设规则,
  或无预设阈值与备选动作; 结论再精确也不改变任何动作.
材料: ../HELPER_TODO_new2.md 中编号>=2000 的条目; 已完成=含✅, 待做=2103-2108.
"""
import re
from collections import Counter
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent / "HELPER_TODO_new2.md"

DECISION = {2001,2002,2003,2011,2012,2013,2015,2016,2017,2019,2020,2022,2028,
            2032,2085,2086,2087,2089,2090,2091,2092,2093,2094,2095,2096,2097,
            2101,2102,2103,2104,2106}
AUDIT = {2000,2004,2005,2006,2014,2018,2021,2023,2026,2029,2034,
         2063,2068,2073,2078,2074,2079,2088,2098,2099,2100,2107,2108}
# 其余 (2007-2010,2024,2025,2027,2030,2031,2033,2035-2062,2064-2067,2069-2072,
# 2075-2077,2080-2084,2105) 默认只描述; 2105 组合化与2019重复且无新判定, 归只描述.

def classify(n):
    if n in DECISION: return "决策相关实证"
    if n in AUDIT: return "审计"
    return "只描述"

# 2024-2084 五条递归分解链 (每5号一轮, 按编号步进核对)
CHAINS = {
    "W4暴增/r_low/W42链": list(range(2025, 2085, 5)),
    "现金拖累/恐慌缺席链": list(range(2031, 2085, 5)),
    "62门fwd链": list(range(2032, 2085, 5)),
    "双偏热镜像链": list(range(2033, 2085, 5)),
    "退市形态/回收链": list(range(2029, 2085, 5)),
}
# 重复题 (同问题重跑, 后者边际决策价值低)
DUP_GROUPS = [(2001,2096),(2003,2101),(2012,2095),(2011,2089),(2004,2088),
              (2005,2098),(2019,2105),(2013,2103)]
# 对决策无用举例 (编号: 原因码) 原因: A明示只描述无动作 B递归分解深度>=2 C重复题
USELESS = {2024:"A",2030:"B",2035:"B",2040:"B",2045:"B",2050:"B",2055:"B",
           2060:"B",2065:"B",2070:"B",2075:"B",2080:"B",
           2041:"B",2046:"B",2051:"B",2056:"B",2061:"B",2066:"B",2071:"B",
           2076:"B",2081:"B",2042:"B",2047:"B",2052:"B",2057:"B",2062:"B",
           2067:"B",2072:"B",2077:"B",2082:"B",2038:"A",2043:"A",2048:"B",
           2053:"B",2058:"B",2063:"B",2068:"B",2073:"B",2078:"B",2083:"B",
           2039:"B",2044:"B",2049:"B",2054:"B",2059:"B",2064:"B",2069:"B",
           2074:"B",2079:"B",2084:"B",2095:"C",2096:"C",2101:"C"}

def main():
    items = {}
    for line in SRC.read_text(encoding="utf-8", errors="ignore").splitlines():
        m = re.match(r"\s*(\d{3,4})[\.、]\s*(.*)", line)
        if m and int(m.group(1)) >= 2000:
            n = int(m.group(1))
            items[n] = {"done": "✅" in line, "text": line.strip()}
    done = sorted(n for n, v in items.items() if v["done"])
    pending = sorted(n for n, v in items.items() if not v["done"])
    print(f"SOURCE {SRC.name} items_ge2000={len(items)} range={min(items)}-{max(items)}")
    print(f"COMPLETED n={len(done)} range={done[0]}-{done[-1]}")
    print(f"PENDING n={len(pending)} ids={pending}")
    for label, ids in [("completed", done), ("pending", pending), ("all", sorted(items))]:
        c = Counter(classify(n) for n in ids)
        for k in ["只描述", "审计", "决策相关实证"]:
            print(f"CLASS {label} {k} n={c[k]} share={c[k]/len(ids):.4f}")
    # 分段: 2000-2023 / 2024-2084(链期) / 2085-2102
    for lo, hi in [(2000,2023),(2024,2084),(2085,2102)]:
        ids = [n for n in done if lo <= n <= hi]
        c = Counter(classify(n) for n in ids)
        print(f"SEGMENT {lo}-{hi} n={len(ids)} desc={c['只描述']} audit={c['审计']} "
              f"decision={c['决策相关实证']} desc_share={c['只描述']/len(ids):.4f}")
    chain_all = sorted({n for v in CHAINS.values() for n in v})
    for name, ids in CHAINS.items():
        c = Counter(classify(n) for n in ids if n in items)
        print(f"CHAIN {name} n={len(ids)} ids={ids[0]}..{ids[-1]} desc={c['只描述']} audit={c['审计']}")
    print(f"CHAIN_ALL unique={len(chain_all)} desc={sum(classify(n)=='只描述' for n in chain_all)} "
          f"audit={sum(classify(n)=='审计' for n in chain_all)} "
          f"share_of_completed={len(chain_all)/len(done):.4f}")
    explicit = [n for n in done if "只描述" in items[n]["text"].split("✅")[0]]
    print(f"EXPLICIT_ONLY_DESC_IN_TITLE n={len(explicit)} ids={explicit}")
    print(f"DUP_GROUPS n={len(DUP_GROUPS)} pairs={DUP_GROUPS}")
    print(f"USELESS_EXAMPLES n={len(USELESS)} by_code={dict(Counter(USELESS.values()))} "
          f"ids={sorted(USELESS)}")
    # checks
    checks = []
    c = Counter(classify(n) for n in done)
    checks.append(("completed_sum", sum(c.values()) == len(done)))
    checks.append(("completed_plus_pending", len(done) + len(pending) == len(items)))
    checks.append(("completed_contiguous_2000_2102", done == list(range(2000, 2103))))
    checks.append(("pending_2103_2108", pending == list(range(2103, 2109))))
    checks.append(("chains_disjoint", sum(len(v) for v in CHAINS.values()) == len(chain_all)))
    checks.append(("useless_subset_completed", set(USELESS) <= set(done)))
    checks.append(("dup_ids_exist", all(a in items and b in items for a, b in DUP_GROUPS)))
    for name, ok in checks:
        print(f"CHECK {name} {'PASS' if ok else 'FAIL'}")
    print(f"CHECKS {sum(ok for _, ok in checks)}/{len(checks)} PASS")
    for n in sorted(items):
        print(f"ITEM {n} {'done' if items[n]['done'] else 'pending'} {classify(n)}")

if __name__ == "__main__":
    main()

import pathlib
lines = pathlib.Path(__file__).with_name("dead_ends_snapshot.md").read_text().splitlines()
def has(*ks): return any(all(k in l for k in ks) for l in lines)
checks = {
 "83_互动易关闭": has("83", "关闭"),
 "85_新闻情绪关闭": has("85", "关闭"),
 "93_恐慌腿降级": has("恐慌腿"),
 "95_解禁只作风险提示": has("风险提示"),
 "98_平衡成本": has("平衡成本"),
 "125_不得升级": has("125", "不得升级"),
}
for k, v in checks.items(): print(k, "FOUND" if v else "MISSING")
print("missing", sum(1 for v in checks.values() if not v), "/", len(checks))

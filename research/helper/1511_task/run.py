# 1511 冷门Q1老段age宽度比与diff单调构成登记
# 输入原样继承 1501_task/output.txt 与 1506_task/output.txt（已实拉核对）：
# inside_len=19；快上 group_len=17 inter=16 union=20；慢下 20/19/20；慢上 6/6/19。
# 只登记不升级、无过线、新参数0。seed非独立（同年末）。
from fractions import Fraction

INSIDE_LEN = 19
# (组名, n, range, group_len, inter, union, 继承宽度比, 继承diff)
GROUPS = [
    ("带外慢上", 3, (199, 205), 6, 6, 19, "0.3158", "0.6842"),
    ("带外快上", 4, (202, 219), 17, 16, 20, "0.8947", "0.1412"),
    ("带外慢下", 16, (199, 219), 20, 19, 20, "1.0526", "0.0500"),
]

rows = []
for name, n, rng, glen, inter, union, exp_ratio, exp_diff in GROUPS:
    assert glen == rng[1] - rng[0]
    assert union == INSIDE_LEN + glen - inter
    ratio = Fraction(glen, INSIDE_LEN)
    overlap = Fraction(inter, min(INSIDE_LEN, glen))
    jaccard = Fraction(inter, union)
    diff = overlap - jaccard
    assert f"{float(ratio):.4f}" == exp_ratio, (name, ratio)
    assert f"{float(diff):.4f}" == exp_diff, (name, diff)
    rows.append(dict(name=name, n=n, rng=rng, glen=glen, inter=inter, union=union,
                     ratio=ratio, overlap=overlap, jaccard=jaccard, diff=diff,
                     dev=abs(ratio - 1)))

# 按宽度比升序（输入已按此序，断言之）
assert [r["ratio"] for r in rows] == sorted(r["ratio"] for r in rows)
assert all(rows[i]["ratio"] < rows[i+1]["ratio"] for i in range(2))
assert all(rows[i]["diff"] > rows[i+1]["diff"] for i in range(2))
assert all(rows[i]["dev"] > rows[i+1]["dev"] for i in range(2))

def f(x): return f"{float(x):.4f}"

print("1511 冷门Q1老段age宽度比与diff单调构成登记")
print("来源: 1501_task/output.txt + 1506_task/output.txt 原样继承并断言; inside_len=19; 只登记不升级; 新参数=0")
print()
print("按宽度比 group/inside 升序三组:")
print("序 | 组 | n | range | group_len | inter | union | 宽度比 | overlap | jaccard | diff=overlap-jaccard | |宽度比-1|")
for i, r in enumerate(rows, 1):
    print(f"{i} | {r['name']} | n={r['n']} | [{r['rng'][0]},{r['rng'][1]}] | group_len={r['glen']} | inter={r['inter']} | union={r['union']} | 宽度比={r['glen']}/19={f(r['ratio'])} | overlap={f(r['overlap'])} | jaccard={f(r['jaccard'])} | diff={f(r['diff'])} | |宽度比-1|={f(r['dev'])}")
print()
print("单调对应（仅此三组描述性登记）:")
print("宽度比升序: 0.3158 < 0.8947 < 1.0526（慢上 < 快上 < 慢下）")
print("diff降序:   0.6842 > 0.1412 > 0.0500（慢上 > 快上 > 慢下）")
print("|宽度比-1|降序: " + " > ".join(f(r["dev"]) for r in rows))
print("秩对应: 宽度比秩(1,2,3) 与 diff秩(3,2,1) 完全反序, Spearman=-1.0000（n=3, 描述性, 不作显著性推断）")
print()
print("相邻差值算术:")
for i in range(2):
    a, b = rows[i], rows[i+1]
    dr = b["ratio"] - a["ratio"]
    dd = a["diff"] - b["diff"]  # diff下降量
    print(f"{a['name']}->{b['name']}: 宽度比增量={f(b['ratio'])}-{f(a['ratio'])}={f(dr)}; diff下降量={f(a['diff'])}-{f(b['diff'])}={f(dd)}; 下降量/增量={f(dd/dr)}")
dr_all = rows[2]["ratio"] - rows[0]["ratio"]
dd_all = rows[0]["diff"] - rows[2]["diff"]
print(f"首尾 慢上->慢下: 宽度比增量={f(rows[2]['ratio'])}-{f(rows[0]['ratio'])}={f(dr_all)}; diff下降量={f(rows[0]['diff'])}-{f(rows[2]['diff'])}={f(dd_all)}; 下降量/增量={f(dd_all/dr_all)}")
print()
print("比值算术:")
for i in range(2):
    a, b = rows[i], rows[i+1]
    print(f"{b['name']}/{a['name']}: 宽度比之比={f(b['ratio']/a['ratio'])}; diff之比={f(b['diff']/a['diff'])}")
print(f"慢下/慢上: 宽度比之比={f(rows[2]['ratio']/rows[0]['ratio'])}; diff之比={f(rows[2]['diff']/rows[0]['diff'])}")
print()
print("构成注记:")
print("慢上全含于间隙内(inter=group_len=6, union=inside_len=19): diff=1-6/19=0.6842, 与|宽度比-1|=0.6842 数值相等, 系全含算术结果。")
print("快上两侧多出(inside多出3+组多出1): diff=0.1412 > |宽度比-1|=0.1053。")
print("慢下间隙全含于组内(inter=inside_len=19, union=group_len=20): diff=1-19/20=0.0500 < |宽度比-1|=0.0526。")
print("diff由inter/min与inter/union共同决定, 不只由宽度比决定; 三组反序只是本样本构成登记, 不升级为单调规律/筛选条件。")
print("注: seed非独立(同年末), 不作独立证据计数; 只登记不升级, 无过线候选, 新参数=0, parameter_sets_tried=1。")

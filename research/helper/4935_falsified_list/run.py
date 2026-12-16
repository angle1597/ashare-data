#!/usr/bin/env python3
"""4935 证伪方向清单抽取。只读 HELPER_TODO.md 已打勾结论，不推仓库、不改 TODO。
规则（明示）：
- 编号项：行首正则 ^\\d+\\. ；已打勾：行内含 ✅；结论=✅之后文本。
- 证伪类关键词只查结论（不查工单正文，避免正文模板 formal_pass=0 误计）：
  强：证伪/不成立/无效/全灭/跑输；弱：未过线/formal_pass=0/降级。
  任一命中即入池；逐关键词计数可重叠，入池数按并集去重（一行一项）。
- 方向归类：按下方 DIRECTIONS 顺序对整行（标题+结论）做子串匹配，首个命中归该方向，
  每项只归一类；皆不中归「其他未分类」。W4/评分/月线金叉等专名优先于涨停/首板等泛词。
- 每方向代表证据：按（结论含「证伪」、方向词出现在✅前标题）降序、编号升序取首项；
  证据句=该项结论原文截前140字（关键数字在原文内，不改写）。
- 脚本路径：先抽结论末尾括号内目录名（全角/半角括号，含下划线或斜杠），
  拼 research/helper/<目录名>/run.py（路径为按交付惯例推定，仓库存在性未核实）；
  抽不到再抽整行 research/helper/... 路径；仍抽不到标「未核实」。
- formal_pass=0 的审计/台账/计数项不等于策略方向被证伪，单列方向并注明。
输出 stdout（tee output.txt）并写同目录 falsified.md 草稿（待推 research/helper/falsified.md）。
"""
import re, sys
from collections import Counter, OrderedDict
from pathlib import Path

HERE = Path(__file__).resolve().parent
TODO = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parent / "HELPER_TODO.md"

STRONG = ["证伪", "不成立", "无效", "全灭", "跑输"]
WEAK = ["未过线", "formal_pass=0", "降级"]
KEYWORDS = STRONG + WEAK

# 顺序即优先级；子串匹配整行
DIRECTIONS = [
    ("W4首板低开", ["W4"]),
    ("评分买信号/评分板", ["评分", "打分", "scoreboard"]),
    ("月线金叉", ["月线金叉", "月线MACD", "月线"]),
    ("竞价高开/集合竞价", ["竞价高开", "集合竞价", "竞价"]),
    ("追涨停/接力/龙头", ["追涨停", "涨停接力", "接力", "龙头", "连板", "涨停追", "追高"]),
    ("首板", ["首板", "第一板", "首涨停"]),
    ("涨停/低开(泛)", ["涨停", "低开", "封板", "炸板"]),
    ("板块/行业轮动", ["板块轮动", "行业轮动", "轮动", "板块", "行业动量"]),
    ("择时/恐慌日", ["择时", "恐慌日", "恐慌腿", "大盘状态"]),
    ("冷门池/冷门指标变体", ["冷门", "冷票", "低位冷", "熵", "Hurst", "hurst"]),
    ("公告催化", ["公告", "业绩预增", "控股权", "增持", "回购", "中标", "重大合同", "重组"]),
    ("龙虎榜/资金流", ["龙虎榜", "北向", "融资余额", "主力资金", "资金流", "游资", "机构净买"]),
    ("技术形态/指标", ["MACD", "金叉", "均线", "RSI", "放量", "突破", "尾盘", "量比", "形态"]),
    ("基本面/财务筛选", ["股东户数", "市盈", "估值", "财报", "季报", "eps", "ROE", "基本面", "筛选"]),
    ("数据/审计/台账计数(非策略方向)", ["审计", "台账", "覆盖", "缺口", "isST", "首采", "汇总", "索引", "清单", "数据"]),
]

def script_path(line, concl):
    # 结论括号内目录名：取最后一个含 _ 或 / 的括号内容
    cands = re.findall(r"[（(]([^（）()]{2,80})[）)]", concl)
    for c in reversed(cands):
        c = c.strip()
        if ("_" in c or "/" in c) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_\-./]*", c):
            if c.endswith(".md"):
                return c if c.startswith("research/helper/") else f"research/helper/{c}"
            if c.startswith("research/helper/"):
                return c.rstrip("/") + "/run.py"
            return f"research/helper/{c.rstrip('/')}/run.py"
    m = re.search(r"research/helper/[^\s）)（(，。；、]+", line)
    if m:
        p = m.group(0).rstrip("/.")
        return p if p.endswith(".md") else p + "/run.py"
    return "未核实"

def main():
    lines = TODO.read_text(errors="replace").splitlines()
    items = []
    for ln in lines:
        m = re.match(r"^(\d+)\.", ln)
        if m:
            items.append((int(m.group(1)), ln))
    checked = [(n, ln) for n, ln in items if "✅" in ln]
    pool = []  # (num, line, concl, hits)
    kw_counter = Counter()
    for n, ln in checked:
        concl = ln.split("✅", 1)[1].strip()
        hits = [k for k in KEYWORDS if k in concl]
        for k in hits:
            kw_counter[k] += 1
        if hits:
            pool.append((n, ln, concl, hits))
    strong_pool = [x for x in pool if any(k in STRONG for k in x[3])]

    by_dir = OrderedDict((name, []) for name, _ in DIRECTIONS)
    by_dir["其他未分类"] = []
    for entry in pool:
        n, ln, concl, hits = entry
        for name, kws in DIRECTIONS:
            if any(k in ln for k in kws):
                by_dir[name].append(entry)
                break
        else:
            by_dir["其他未分类"].append(entry)

    print(f"INPUT4935 todo={TODO.name} lines={len(lines)} numbered_items={len(items)} checked={len(checked)} unchecked={len(items)-len(checked)}")
    print("KEYWORDS4935 " + " ".join(f"{k}={kw_counter[k]}" for k in KEYWORDS))
    print(f"POOL4935 falsified_union={len(pool)} strong_any={len(strong_pool)} weak_only={len(pool)-len(strong_pool)}")
    rows = []
    for name, entries in by_dir.items():
        if not entries:
            print(f"DIR4935 {name} count=0")
            continue
        strong_n = sum(1 for e in entries if any(k in STRONG for k in e[3]))
        dir_kws = dict(DIRECTIONS).get(name, [])
        rep = sorted(entries, key=lambda e: (0 if "证伪" in e[2] else 1,
                     1 if any(k in e[1].split("✅", 1)[0] for k in ("汇总", "清单", "索引")) else 0,
                     0 if any(k in e[1].split("✅", 1)[0] for k in dir_kws) else 1, e[0]))[0]
        n, ln, concl, hits = rep
        evidence = concl[:140].replace("|", "/")
        path = script_path(ln, concl)
        rows.append((name, len(entries), strong_n, n, evidence, path))
        print(f"DIR4935 {name} count={len(entries)} strong={strong_n} rep_no={n} rep_path={path}")
    total_dir = sum(r[1] for r in rows)
    print(f"CHECK4935 dir_sum={total_dir} pool={len(pool)} match={int(total_dir == len(pool))} directions_nonempty={len(rows)}")
    print("NOTE4935 formal_pass=0含审计/台账/计数项,不等于策略方向证伪;代表证据为结论原文截取,脚本路径按交付目录名推定,仓库存在性未核实。")
    print("formal_pass=0")

    md = ["# 已被证伪方向清单（falsified.md 草稿，待推 research/helper/falsified.md）", "",
          f"来源：HELPER_TODO.md 已打勾结论脚本抽取（编号项 {len(items)}、已打勾 {len(checked)}、证伪类并集 {len(pool)}、强证伪 {len(strong_pool)}）。",
          "规则：关键词只查 ✅ 后结论（强：证伪/不成立/无效/全灭/跑输；弱：未过线/formal_pass=0/降级）；方向按脚本内有序子串规则首命中归一类。",
          "每方向一行：计数＋代表证据（编号＋结论原文截前140字）＋脚本路径（结论括号目录名推定，仓库存在性未核实；抽不到标未核实）。",
          "注：formal_pass=0 含审计/台账/计数项，不等于策略方向被证伪，已单列。只列有证据的，不编。", "",
          "| 方向 | 入池项数 | 强证伪项数 | 代表证据（编号+结论原文） | 脚本路径 |",
          "|---|---:|---:|---|---|"]
    for name, cnt, strong_n, n, evidence, path in rows:
        md.append(f"| {name} | {cnt} | {strong_n} | #{n} {evidence} | {path} |")
    md += ["", "formal_pass=0（本清单为文本抽取，无新回测、无过线候选）。"]
    (HERE / "falsified.md").write_text("\n".join(md) + "\n")
    print(f"WROTE4935 falsified.md rows={len(rows)}")

if __name__ == "__main__":
    main()

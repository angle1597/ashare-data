#!/usr/bin/env python3
"""1652: 62候选试次账本 — HELPER_TODO.md 机械计数（只数已有记录，不跑回测、不编新检验）。

取数: 优先 argv[1] 本地文件; 否则用 gh_pat 拉 angle1597/ashare-data research/HELPER_TODO.md。
口径(写死, 不事后改):
- 编号项 = 行首 ^<数字>. 的行 (含重复号/缺号, 单独打印)。
- 62关键词 = 独立 token 62 (?<![0-9])62(?![0-9]); 裸子串 '62' 另列对照(含1629/2.62等误报)。
- 冷门/W4 = 子串命中。并集 = token62|冷门|W4。
- ✅项 = 编号行含 ✅。
- 过线宣称 = 编号行含「过线候选」且不含否定式(无过线/不报过线/过线候选无/降级/未过线/不过线);
  含「过线候选」总数与含「过线」总数另列。宣称项逐号打印供人工复核。
"""
import json, re, subprocess, sys, collections
from pathlib import Path

def load():
    if len(sys.argv) > 1:
        p = Path(sys.argv[1]); return p.read_text(encoding="utf-8"), f"local:{p}", "未核实(本地文件无sha)"
    gh = Path.home() / "workspace/custom-connectors/custom.github-pat/bin/gh_pat.py"
    out = subprocess.run([sys.executable, str(gh), "get-file", "angle1597", "ashare-data",
                          "research/HELPER_TODO.md"], capture_output=True, text=True, check=True)
    d = json.loads(out.stdout)
    return d["content"], "gh_pat angle1597/ashare-data research/HELPER_TODO.md", d.get("sha", "未核实")

def main():
    text, src, sha = load()
    lines = text.splitlines()
    items = [(int(m.group(1)), l.strip()) for l in lines
             if (m := re.match(r"^(\d+)\.\s*", l.strip()))]
    nums = [n for n, _ in items]
    dup = sorted(n for n, k in collections.Counter(nums).items() if k > 1)
    missing = [n for n in range(1, max(nums) + 1) if n not in set(nums)]

    def sel(pat):
        return [(n, l) for n, l in items if re.search(pat, l)]
    tok62 = sel(r"(?<![0-9])62(?![0-9])")
    raw62 = sel(r"62")
    cold  = sel(r"冷门")
    w4    = sel(r"W4")
    union = sel(r"(?<![0-9])62(?![0-9])|冷门|W4")
    checked = [(n, l) for n, l in items if "✅" in l]
    unchecked = [n for n, l in items if "✅" not in l]
    neg = re.compile(r"无过线|不报过线|过线候选无|降级|未过线|不过线")
    claim_all = sel(r"过线候选")
    claim = [(n, l) for n, l in claim_all if not neg.search(l)]
    claim62 = [(n, l) for n, l in claim if re.search(r"(?<![0-9])62(?![0-9])|冷门", l)]

    print("=== 1652 62候选试次账本: HELPER_TODO 机械计数 (只用已有记录, 无新回测/无新检验) ===")
    print(f"SOURCE {src} sha={sha} chars={len(text)} lines={len(lines)}")
    print("--- 漏斗 ---")
    print(f"FUNNEL 编号项 total_numbered={len(items)} max_no={max(nums)} dup_nos={dup} missing_nos={missing}")
    print(f"FUNNEL 含62 token62={len(tok62)} (裸子串raw62={len(raw62)}, 差={len(raw62)-len(tok62)} 为1629/小数等误报)")
    print(f"FUNNEL 含冷门 cold={len(cold)} 含W4 w4={len(w4)} 并集union_62coldW4={len(union)}")
    print(f"FUNNEL ✅项 checked={len(checked)} 未✅ unchecked={len(unchecked)} unchecked_nos={unchecked}")
    print(f"FUNNEL 并集内✅ union_checked={sum('✅' in l for _, l in union)}/{len(union)} "
          f"token62内✅={sum('✅' in l for _, l in tok62)}/{len(tok62)} "
          f"冷门内✅={sum('✅' in l for _, l in cold)}/{len(cold)} W4内✅={sum('✅' in l for _, l in w4)}/{len(w4)}")
    print(f"FUNNEL 含「过线」={len(sel(r'过线'))} 含「过线候选」={len(claim_all)} "
          f"过线宣称(去否定式)={len(claim)} 其中62/冷门相关={len(claim62)}")
    print(f"CLAIM_NOS 过线宣称项号={[n for n, _ in claim]}")
    for n, l in claim:
        print(f"CLAIM {n}: {l[:300]}")
    print("--- 1614/1644 已有数字抽取 (口径核对) ---")
    for tag in ("1614", "1644"):
        hit = [l for n, l in items if n == int(tag)]
        for l in hit:
            print(f"ITEM{tag} {l[:400]}")
        m = re.search(r"0/19", hit[0]) if hit else None
        print(f"CHECK item{tag}_has_0of19={'PASS' if m else 'FAIL'}")
    print("NOTE 计数对象=TODO编号行(任务条目), 非独立试验/参数集; 一项可含多参多变体, 多项也可复测同一规则, 两者不可直接换算(未核实换算关系)")
    print("NOTE 1614的0/19分母=最优19个统计量, 试次基数=已测方向估计15000~18723(1614勾选行), 与本账本条目数口径不同, 不可混用")
    print("DONE")

if __name__ == "__main__":
    main()

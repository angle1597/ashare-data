#!/usr/bin/env python3
"""5622 预备汇总（只汇总 5601-5620；5621/5622 待父级补）。
可复算：读 ~/workspace/<n>_task/{report.md,run.py,output.txt} 存在性与
report 原文 formal_pass / 结论一句，并 assert 关键数在各 report 原文中出现
（数字引原文、不编）。不联网、不读 HELPER_TODO 远端（打勾以本地三件套齐全为
代理，远端 ✅ 待父级核对——见 report.md）。"""
import pathlib, re, sys

WS = pathlib.Path.home() / "workspace"
RANGE = range(5601, 5621)

# 关键数表：(编号, 标签, 须在该编号 report.md 原文中逐字出现的子串)
KEYS = [
    (5601, "逐年年末净值中位@0.5%", "1.1985/1.4057/1.5217/1.7323/2.9994/2.7307"),
    (5601, "三档成本终值中位", "3.5975/2.7307/1.5725"),
    (5601, "2026子乘积/回撤", "0.9298"),
    (5602, "逐年测试段子乘积", "1.1086/1.0450/1.0980/1.7009/0.8502"),
    (5603, "八槽5%容量中位(万)", "1,224.6"),
    (5604, "滑点+0.5%终值", "1.4851"),
    (5604, "滑点+1%终值", "0.8501"),
    (5604, "滑点+2%终值", "0.2802"),
    (5605, "冻结格终值/邻域峰", "2.8909"),
    (5606, "PIT等权净@0.5%", "1.2569"),
    (5607, "小盘段占比", "87.1%"),
    (5608, "10月均值", "+4.10%"),
    (5609, "线上线下差pp", "+0.5149pp"),
    (5610, "加过滤@0.5%差", "+0.0195"),
    (5611, "纸面账本候选", "sz001234"),
    (5612, "已记账持仓", "0 笔"),
    (5613, "消失股只数", "175 只"),
    (5614, "ST泄漏笔数", "0 笔"),
    (5615, "同收盘重筛剔除", "129/6,387=2.02%"),
    (5616, "随机对照分位", "99.75"),
    (5616, "超越次数", "25/10000"),
    (5617, "Bonferroni/BH校正", "1.0000"),
    (5617, "经验p", "p=0.0040"),
    (5618, "top10占池净收益", "12.29%"),
    (5619, "最大回撤中位", "−0.2797"),
    (5620, "R2 A终值@0.5%", "0.0484x"),
    (5620, "R2 B终值@0.5%", "0.3710x"),
    (5620, "R2五线", "五线 A 0/5、B 0/5"),
]

def main():
    rows, texts = [], {}
    for n in RANGE:
        d = WS / f"{n}_task"
        files = {f: (d / f).exists() for f in ("report.md", "run.py", "output.txt")}
        txt = (d / "report.md").read_text(errors="ignore") if files["report.md"] else ""
        texts[n] = txt
        fps = re.findall(r"formal_pass\s*=\s*([01])", txt)
        title = txt.strip().splitlines()[0].lstrip("# ").strip() if txt.strip() else "MISSING"
        m = re.search(r"\| 结论一句 \| (.+?) \|", txt, re.S)
        concl = m.group(1).strip().replace("\n", " ") if m else "NO_CONCLUSION"
        rows.append((n, files, fps, title, concl))
        print(f"TASK {n} files={''.join('1' if files[f] else '0' for f in files)} "
              f"formal_pass_values={','.join(fps) or 'NONE'} title={title}")
    complete = sum(1 for _, f, *_ in rows if all(f.values()))
    any_pass = [n for n, _, fps, *_ in rows if "1" in fps]
    all_zero = all(fps and set(fps) == {"0"} for _, _, fps, *_ in rows)
    print(f"SUMMARY range=5601-5620 n={len(rows)} three_files_complete={complete}/{len(rows)} "
          f"all_formal_pass_zero={all_zero} any_formal_pass_1={any_pass or 'none'}")
    assert complete == 20, "5601-5620 三件套不齐"
    assert all_zero and not any_pass, "出现 formal_pass=1，须按报告门槛先分半再报"
    for n, label, needle in KEYS:
        ok = needle in texts[n]
        print(f"KEY {n} {label} = {needle} in_report={ok}")
        assert ok, f"{n} report 原文未找到 {needle!r}"
    for n, *_, concl in rows:
        print(f"CONCL {n} {concl[:220]}")
    print("PENDING 5621 待父级补（尚在跑，本项未汇总）")
    print("PENDING 5622 本项为预备汇总，待父级补 5621 后定稿/打勾")
    print("CANDIDATE none（5601-5620 无 formal_pass=1，无过线候选）")
    print("formal_pass=0")
    print("DONE 5622")
    return 0

if __name__ == "__main__":
    sys.exit(main())

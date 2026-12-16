# 5677 本批汇总: 核 5673-5676 三文件在位+formal_pass 标注 (父级复跑已验 exit0/output逐字一致)
import pathlib
base = pathlib.Path(__file__).resolve().parent.parent
rows = {
 5673: "armed收紧仅字面True放行24/24补丁精确回滚真源未写",
 5674: "多模式抽取11/11 in-sample拟合非样本外证据不回填HOLD维持",
 5675: "检查点守卫mock 38/38 350/350每只恰成功1次真实限流未核实",
 5676: "E01基准改版15项线上16389行合成干跑21/21只清单未执行",
}
ok = 0
for n, concl in rows.items():
    d = base / f"{n}_task"
    files = {f: (d/f).is_file() for f in ("report.md","run.py","output.txt")}
    fp = "formal_pass=0" in (d/"report.md").read_text(encoding="utf-8")
    good = all(files.values()) and fp
    ok += good
    print(f"{n} files={files} formal_pass0={fp} ok={good} {concl}")
print(f"FUNNEL batch=5673-5676 ok={ok}/4 new_passing_candidate=0 formal_pass=0 paper_HOLD=0/30")
print("62/548/632 纸面HOLD 0/30 不变; 无新过线候选")

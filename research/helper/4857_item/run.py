# 4857 本批汇总核对：4854-4856 交付文件存在性 + 结论行
import os
base=os.path.join(os.path.dirname(os.path.abspath(__file__)),"..")
items={
4854:"isST可补0/113组,fail-closed保持通过仍3组,formal_pass=0",
4855:"右左差两段同号10/12,逐年同号22/36,全同号仅2/12,只记录不作买信号,formal_pass=0",
4856:"20字段对28列覆盖11/20与11/28,缺口27项,只核对纸面0/30,formal_pass=0",
}
for n,concl in items.items():
    for f in ("report.md","run.py","output.txt"):
        p=os.path.join(base,f"{n}_item",f)
        assert os.path.isfile(p) and os.path.getsize(p)>0, p
        print(f"{n} {f} bytes={os.path.getsize(p)}")
    print(f"{n} conclusion={concl}")
print("4853 scoreboard=HOLD_PRE_0925 not_ticked")
print("4689/4703/4848 scoreboard=HOLD_PRE_0925")
print("new_passing_candidate=0 formal_pass=0 paper_62_548_632=0/30")
print("ALL_ASSERTIONS=PASS")

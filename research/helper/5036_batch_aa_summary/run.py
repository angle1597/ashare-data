# 5036 本批汇总：核对5032-5035本地report存在与formal_pass标注
import pathlib
base=pathlib.Path(__file__).resolve().parent.parent
for n in (5032,5033,5034,5035):
    r=list((base/str(n)).glob("report.md"))
    txt=r[0].read_text() if r else ""
    print(n, "report_exists", bool(r), "formal_pass=0" , "formal_pass=0" in txt or "formal_pass = 0" in txt)
print("new_passing_candidate: none")
print("paper: 62/548/632 HOLD 0/30")

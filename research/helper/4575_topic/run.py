import pathlib
items=[(4571,"isST缺口未关闭(缺12-09至12-15共5日15957行、今日0/3191、npz止12-08)五门1/5与4566 unchanged HOLD纸面0/30"),
(4572,"评分板12-16首采窗未到TARGET_WINDOW_NOT_YET_OPEN fail-closed 0行不采过期版"),
(4573,"公告窄门新已分类样本0(止202611、12月未分类10日窗未成熟)HOLD"),
(4574,"top20最新日12-15与4564/4569一致20/20(top1 000721 +80.62%门槛+32.42%)H1-H4同日一致4/4样本外可判定0/4")]
for n,s in items:
    p=pathlib.Path.home()/f"workspace/{n}_task/output.txt"
    print(n, s, "output_exists=",p.exists(), "formal_pass0_in_output=", "formal_pass=0" in p.read_text() if p.exists() else False)
print("formal_pass=0")

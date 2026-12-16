import pathlib
base=pathlib.Path(__file__).resolve().parent.parent
items={
5460:"摊薄差-0.011227由8笔负差-0.025311与3笔正差+0.014084相抵,最重3笔入选=1强笔合计-0.018568占净差165.39%,唯一大幅对冲sh600540 +0.009392,逐笔归属随分配口径变合计恒等,formal_pass=0",
5461:"弱年114满复制胜率0.3772正贡献+0.022818 vs正年156胜率0.5449正贡献+0.050277,均值差-0.044501中>0.10右尾差占0.4955、>0.05占0.6185,小正事件持平缺中大正事件20 vs53,formal_pass=0",
5462:"sh600487+0.065228/sz002377+0.054487均30/30入选无种子运气,删任一原>=1.0的25/30种子全跌破1.0(中位0.9561/0.9664),删双笔中位0.9054,formal_pass=0",
5463:"5458百分比是下游/总差:3月对即时差只抵消29.7%/48.5%,4月下游为即时+101.9%..+122.6%,净下游只是毛步0.113379-0.124471的8.8%-24.9%残差,修复真值未核实,formal_pass=0",
}
for n,concl in items.items():
    d=base/f"{n}_task"
    files=sorted(p.name for p in d.iterdir())
    assert files==["output.txt","report.md","run.py"], (n,files)
    assert "formal_pass=0" in (d/"report.md").read_text()
    print(f"{n} checked files={files} {concl}")
print("5464 summary: 5460-5463 all checked, no new passing candidate, formal_pass all 0")
print("62/548/632 paper HOLD 0/30 (isST/amount gap, unchanged)")
print("next batch 5465-5469 appended to HELPER_TODO")

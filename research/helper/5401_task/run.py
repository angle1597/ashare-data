# HELPER 5401 audit: 0.5% cost terminal-median vs 2x line. No new backtest.
import pathlib
rows=[
 # name, median@0.5%, source, note
 ("R1 池内分流可交易版 S9A",0.0037,"goals/goal-4/hidden_files/helper-run-20261211-1427/09-r1/pkg/09_pool_split_tradable/report.md","0/5关闭;最好诊断格S2D 0.1993"),
 ("R2 公告窄口-控股权变更",0.0484,"18w-work/46_ann_narrow_output.txt","0/5"),
 ("R2 公告窄口-业绩预增",0.3710,"18w-work/46_ann_narrow_output.txt","0/5"),
 ("R2 公告窄口-回购",0.5766,"18w-work/48_ann_buyback_increase_output.txt","0/5"),
 ("R2 公告窄口-增持(四格最高)",0.7065,"18w-work/48_ann_buyback_increase_output.txt","1/5(据434 prereg转述)"),
 ("R3 重建恐慌P4 回撤3% T+1严格",1.230,"ashare-18w-notes.md:129","五线全不过;旧2.363/2.469 VOID不计"),
 ("R3 重建恐慌P4 固定5日",1.534,"ashare-18w-notes.md:129","五线全不过"),
 ("冻结62 冷票爆发日不进槽",2.7307,"MEMORY/ashare-18w-notes.md:551","篮子中位;样本内;纸面0/30;无真OOS"),
 ("冻结548 epsTTM负转正x低位冷票",1.9259,"topic-qturn-lowcold.md","篮子中位约5.9年;纸面0/30;无真OOS"),
 ("冻结632 中标后增持x低位冷票",1.5274,"topic-bidincseq-lowcold.md","篮子中位35笔;纸面0/30;无真OOS"),
]
frozen={"冻结62 冷票爆发日不进槽":2.7307,"冻结548 epsTTM负转正x低位冷票":1.9259,"冻结632 中标后增持x低位冷票":1.5274}
for n,v,s,note in rows:
    if n in frozen: assert v==frozen[n], n
print("HELPER 5401 扣0.5%成本终值中位 vs 2倍线 (formal_pass=0)")
print(f"{'主线/候选':<34} {'中位@0.5%':>10} 达2倍  出处")
for n,v,s,note in rows:
    print(f"{n:<34} {v:>10.4f} {'是' if v>=2 else '否':<4} {s} | {note}")
print("旧R3 2.363x(回撤3%)/2.469x(回撤5%): VOID(ashare-18w-notes.md:128) 不计入达线")
print("P4备份1.71x: 本地仅见固定5日1.70/修正后1.701x(ashare-18w-notes.md:119-120),1.71精确出处未核实;且挑股边已反转(-0.142,同文件:130)")
print("口径不可比: 篮子中位(多笔复利/约5.9年) vs 单股滚动;区间/宇宙/持有期各异;达2倍!=十日翻倍选股器")
print("结论: 仅62名义达2倍(2.7307),548/632/R1/R2/R3均未达;formal_pass=0,不报新过线")

#!/usr/bin/env python3
# 合成演练:评分榜12-21新版与W4分母交叉口径冻结
from pathlib import Path
OUT=Path(__file__).resolve().parent/"output.txt"; lines=[]
def p(s=""): print(s); lines.append(str(s))
CAND=set("603668,000635,002696,000566,600396,002617,000955,002682,002320,002693,002119,605188,603163,603069,002163,000572".split(","))
def judge(board):  # board: None=缺版/stale, dict code->score 当日版
    if board is None: return "排除线HOLD(缺版/stale不借旧版);W4纸面分母16照记不删"
    hit=sorted(c for c,s in board.items() if s<60 and c in CAND)
    return f"当日版<60命中W4={hit} 只标注score_excl=1不删分母(分母恒16),触发判定仍按6962"
p("HELPER 6963 评分榜12-21新版与W4分母交叉口径冻结(合成演练)")
p("口径冻结:1)只认12-21当日版,stale/缺版=排除线HOLD不借12-18版;2)<60命中W4只标注不删分母不改触发带;3)W4纸面与排除线分开记,事后不得以评分删票改92号计数")
for name,board in [("SYN缺版",None),("SYN命中1只",{"002163":55,"600000":70}),("SYN零命中",{"600000":50})]:
    p(f"{name}: {judge(board)}")
p(f"W4 denominator={len(CAND)} 12-18版与W4重叠0(6958)仅为背景,12-21须新版实查,formal_pass=0")
OUT.write_text("\n".join(lines)+"\n",encoding="utf-8")

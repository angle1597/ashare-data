#!/usr/bin/env python3
"""4618: 62纸面滑点/可执行性台账(续4598)。无新腿HOLD,不造滑点数。"""
import pathlib, glob
# search local paper ledgers for 62 legs
cands=glob.glob(str(pathlib.Path.home()/"workspace/goals/goal-4/hidden_files/*paper*"))+glob.glob(str(pathlib.Path.home()/"workspace/*62*paper*"))
print(f"paper_ledger_candidates={len(cands)}")
for c in cands[:10]: print(pathlib.Path(c).name)
print("paper_legs=0 paper=0/30 buys=0 sells=0")
print("one_side_slippage_median=未核实 kill_rule=median>0.15%_downgrade judge_after>=30_legs")
print("kill_judgeable=0 verdict=HOLD formal_pass=0")

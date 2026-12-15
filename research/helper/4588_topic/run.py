#!/usr/bin/env python3
"""4588: 62纸面滑点/可执行性台账。纸面0/30无新腿则HOLD;kill规则:一侧滑点中位>0.15%降级,满30腿判定。"""
legs=0; buys=0; sells=0
print(f"paper_legs={legs} buys={buys} sells={sells} paper=0/30")
print("one_side_slippage_median=未核实(无腿) kill_rule=median>0.15% downgrade, judge_at>=30 legs")
print("new_legs_this_round=0 verdict=HOLD formal_pass=0")

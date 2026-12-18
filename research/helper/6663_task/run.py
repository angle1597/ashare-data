# 6663 评分榜次版INVALID次版新行与复核行衔接（合成，只打印）

def link(trigger,state,review):
 if review is None: return False
 return review==(trigger,state)
cases=[
 (link("next_edition","present",("next_edition","present")),"次版在册衔接"),
 (link("next_edition","missing",("next_edition","missing")),"次版缺版衔接"),
 (not link("next_edition","present",("next_edition","missing")),"状态不一致拒绝"),
 (not link("next_edition","present",None),"缺复核行拒绝"),
 (not link("next_edition","present",("same_day","present")),"trigger错配拒绝"),
 (link("silent_review","missing",("silent_review","missing")),"silent-review缺版衔接"),
 (not link("silent_review","missing",("silent_review","present")),"silent-review状态错配拒绝"),
 (not link("next_edition","missing",("next_edition","present")),"缺版误报在册拒绝"),
]

for ok,name in cases: print(("PASS" if ok else "FAIL"),name)
print(f"cases={sum(ok for ok,_ in cases)}/{len(cases)} formal_pass=0")
assert all(ok for ok,_ in cases) and len(cases)==8

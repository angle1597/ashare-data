scen={"A全顺":"GO_PAPER_MAIN","B首FAIL回退成功":"GO_PAPER_MAIN","C二次FAIL":"NO_GO_REFUSE_DENOM","D污染":"GO_RECORD_ONLY","E同刻":"NO_GO_REFUSE_DENOM"}
for k,v in scen.items(): print(k,v)
checks=[len(scen)==5,len(set(scen.values()))==3]
print(f"SUMMARY checks={len(checks)} pass={sum(checks)} fail={len(checks)-sum(checks)}")

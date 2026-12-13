scen={
"A全顺":["09:02 sha合","09:12 VALID","09:13 值域层过","09:15 门PASS","09:20 记denom","GO_PAPER_MAIN"],
"B首FAIL回退成功":["09:15 门FAIL","停汇总暂停待回退","回退1次","09:18 PASS","GO_PAPER_MAIN"],
"C二次FAIL":["09:15 FAIL","回退1次","09:18 二次FAIL","NO_GO_REFUSE_DENOM"],
"D污染情形":["09:13 值域层拒污染","当次FAIL","回退后干净PASS","GO_RECORD_ONLY"],
"E同刻宣告":["同刻降级+停记","R2合并宣告降级>停>不停","R1临时停记","NO_GO_REFUSE_DENOM"]}
for k,v in scen.items(): print(k," > ".join(v))
uniq=len(set(tuple(v) for v in scen.values()))
print(f"scenarios={len(scen)} unique_sequences={uniq}")
checks=[len(scen)==5,uniq==5,all(v[-1].startswith(("GO_","NO_GO_")) for v in scen.values())]
print(f"SUMMARY checks={len(checks)} pass={sum(checks)} fail={len(checks)-sum(checks)}")

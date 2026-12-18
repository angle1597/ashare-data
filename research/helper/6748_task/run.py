# 机制: 6707 P1/P2/P5阻断次交易日前只读复核,授权未到不落行
print("P1单写者授权 未满足(无新授权证据)")
print("P2追加接线dry-run 未满足")
print("P5当日isST齐备 未满足(isST缺口25526行,6730 amount/turnover/isST全空)")
print("append_allowed=0 blockers=P1,P2,P5 只留痕不落行不回填 formal_pass=0")

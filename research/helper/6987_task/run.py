# 合成演练：<60集合与W4 16只求交，只标注不删分母
w4=[f"C{i:02d}" for i in range(16)]
low60={'C01','C05','X99'}  # 合成，非真实评分榜
rows=[{'code':c,'excluded_flag':c in low60} for c in w4]
overlap=sum(r['excluded_flag'] for r in rows)
assert len(rows)==16 and overlap==2
print(f"denominator=16 rows={len(rows)} overlap_flagged={overlap} denominator_unchanged=16")
print("rule flag_only_no_delete synthetic_only_no_collection formal_pass=0")

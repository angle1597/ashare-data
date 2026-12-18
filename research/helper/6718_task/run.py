# 6718 aucseries第3日(12-21)完整性判定规格冻结: 合成校验判定函数
def judge(open_rows, close_rows, prev_open=143175):
    # 冻结口径: 开盘段>=100000行且收盘段>0为完整日; 开盘达标收盘0为开盘口径可计/收盘残缺; 开盘<100000不计
    if open_rows>=100000 and close_rows>0: return "完整日计入20日"
    if open_rows>=100000 and close_rows==0: return "开盘口径计入,收盘残缺留痕"
    return "不计入,只留痕"
cases=[(143175,79158,"完整日计入20日"),(143175,0,"开盘口径计入,收盘残缺留痕"),(50000,30000,"不计入,只留痕"),(0,0,"不计入,只留痕")]
ok=0
for o,c,exp in cases:
    got=judge(o,c); print(o,c,got,"OK" if got==exp else "MISMATCH"); ok+=got==exp
print(f"synthetic {ok}/{len(cases)}")
print("threshold_open_rows 100000 (12-17开盘132363/12-18开盘143175为参照,冻结后不事后改)")
print("formal_pass=0")

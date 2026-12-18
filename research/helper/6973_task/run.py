# 三步:开盘段行数阈值判定 -> 收盘段单列 -> 计日更新;缺资产HOLD不计日
def judge(open_rows,close_present,prev_count=2):
    if open_rows is None: return ("HOLD_missing_open_asset",prev_count)
    # 阈值沿用既有规格占位:行数>0才计日,具体阈值未核实不新设
    counted = open_rows>0
    return (f"counted={counted} close_listed_separately={close_present}", prev_count+(1 if counted else 0))
cases=[(None,False,2),(100,True,3),(100,False,3),(0,True,2)]
for o,c,exp in cases:
    msg,n=judge(o,c); assert n==exp,(o,c,n); print(f"open_rows={o} close={c} -> {msg} count={n}/20")
print("steps=open_threshold>close_separate>count_update synthetic=4/4 formal_pass=0")

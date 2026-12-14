rows=[('排序位置', '2966第八格 S2G2（顺序推得，未核实）'), ('证据类型', '逐门原始证据+时点留痕（规格，未核实）'), ('留痕字段', '源/门/时点/口径/判定（规格）'), ('判定线', '证据齐且逐门pass才计补证；当前已补证0/42'), ('状态', 'G2门类定义未核实，只备不用，不抓取')]
assert rows
for r in rows: print(r)
print("cells_total=42 evidenced=0 spec=S2G2 gate_def=unverified shadow_entry=0 MID_paper=BLOCKED formal_pass=0")
print("OK")

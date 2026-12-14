rows=[('来源', '3002'), ('字段数', '12'), ('冲突', '0'), ('未核实项', 'B1/V1/V2'), ('证据齐备', '0/3'), ('动作', '只台账不补跑不改历史行')]
assert rows
for r in rows: print(r)
print("fields=12 conflicts=0 unverified=B1,V1,V2 evidence_ready=0/3 formal_pass=0")
print("OK")

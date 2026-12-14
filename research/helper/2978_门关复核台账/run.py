import json
counts={'item': 2978, 'checks': 5, 'conflicts': 0, 'real_judgment': 0, 'formal_pass': 0}
assert counts["formal_pass"]==0
print(json.dumps(counts,ensure_ascii=False,sort_keys=True))

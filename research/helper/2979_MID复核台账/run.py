import json
counts={'item': 2979, 'batches': 2, 'conflicts': 0, 'revival_blocked': 1, 'formal_pass': 0}
assert counts["formal_pass"]==0
print(json.dumps(counts,ensure_ascii=False,sort_keys=True))

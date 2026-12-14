import json
counts={'item': 2980, 'today_checked': 80, 'formal_pass': 0, 'paper': '0/30'}
assert counts["formal_pass"]==0
print(json.dumps(counts,ensure_ascii=False,sort_keys=True))

import json
counts={'item': 2975, 'today_checked': 75, 'formal_pass': 0, 'paper': '0/30'}
assert counts["formal_pass"]==0
print(json.dumps(counts,ensure_ascii=False,sort_keys=True))

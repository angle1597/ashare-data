import json
counts={'item': 2973, 'ledger_groups': 6, 'fail_trigger': '4/4', 'real_judgment': 0, 'conflicts': 0, 'formal_pass': 0}
assert counts["formal_pass"]==0
print(json.dumps(counts,ensure_ascii=False,sort_keys=True))

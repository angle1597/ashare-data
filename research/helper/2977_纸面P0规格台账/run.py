import json
counts={'item': 2977, 'ledger_items': 3, 'evidence_present': 0, 'unverified': 3, 'formal_pass': 0}
assert counts["formal_pass"]==0
print(json.dumps(counts,ensure_ascii=False,sort_keys=True))

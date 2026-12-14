import json
counts={'item': 2971, 'cell': 'S1G1', 'evidence_spec': 1, 'evidence_present': 0, 'unverified': 1, 'formal_pass': 0}
assert counts["formal_pass"]==0
print(json.dumps(counts,ensure_ascii=False,sort_keys=True))

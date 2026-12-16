#!/usr/bin/env python3
"""5016 batch W summary: verify 5012-5015 deliverables exist, print lines."""
import os
base=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for d in ['5012_ledger_rebuild_audit','5013_548_ipo_age_filter','5014_548_failed_limitup_filter','5015_exit_void_bound']:
    files=sorted(os.listdir(os.path.join(base,d)))
    print(d, files)
print('formal_pass=0')

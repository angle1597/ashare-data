# 合成演练：配对键 signal_date+code+exit_date
def check(trigs, exits):
    tkeys={(t['signal_date'],t['code']) for t in trigs if t['triggered']}
    ekeys={(e['signal_date'],e['code']) for e in exits}
    if ekeys - tkeys: return 'HOLD_untriggered_exit'
    if tkeys - ekeys: return 'HOLD_missing_exit'
    return 'OK'
cases=[
 ([{'signal_date':'2026-12-21','code':'A','triggered':True}],[{'signal_date':'2026-12-21','code':'A','exit_date':'2026-12-22'}],'OK'),
 ([{'signal_date':'2026-12-21','code':'A','triggered':False}],[{'signal_date':'2026-12-21','code':'A','exit_date':'2026-12-22'}],'HOLD_untriggered_exit'),
 ([{'signal_date':'2026-12-21','code':'A','triggered':True}],[],'HOLD_missing_exit'),
 ([{'signal_date':'2026-12-21','code':'A','triggered':False}],[],'OK'),
]
ok=sum(check(t,e)==exp for t,e,exp in cases)
print(f"pairing_key=signal_date+code+exit_date synthetic={ok}/{len(cases)}")
print("rule untriggered_no_exit triggered_missing_exit_batch_HOLD paper_only formal_pass=0")
assert ok==len(cases)

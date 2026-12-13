# 2321 2316旧版本引用判据 SYNTHETIC 合成验证，只判据不下单
# 重冻结后仍引用旧版本清单处置：引用旧版维持 fail-closed
def judge(refs,new_ver,old_ver,old_void_logged,rerun_complete,versions_verified):
    if not versions_verified or not refs or any(r is None for r in refs):
        return False,"VERSION_UNVERIFIED_FAIL_CLOSED"
    if new_ver is None or old_ver is None or new_ver<=old_ver:
        return False,"VERSION_NOT_INCREASED_FAIL_CLOSED"
    if any(r!=new_ver or r<=old_ver for r in refs):
        return False,"OLD_VERSION_REF_FAIL_CLOSED"
    if not old_void_logged:
        return False,"OLD_VOID_TRACE_MISSING_FAIL_CLOSED"
    if not rerun_complete:
        return False,"RERUN_INCOMPLETE_FAIL_CLOSED"
    return True,"ENABLED_NEW_VERSION_ONLY"

CASES=[
 ('all_ok',{'refs':[3,3,3],'new_ver':3,'old_ver':2,'old_void_logged':True,'rerun_complete':True,'versions_verified':True},True,'ENABLED'),
 ('one_old_ref',{'refs':[3,2,3],'new_ver':3,'old_ver':2,'old_void_logged':True,'rerun_complete':True,'versions_verified':True},False,'OLD_VERSION_REF'),
 ('all_old_ref',{'refs':[2,2],'new_ver':3,'old_ver':2,'old_void_logged':True,'rerun_complete':True,'versions_verified':True},False,'OLD_VERSION_REF'),
 ('version_not_increased',{'refs':[2,2],'new_ver':2,'old_ver':2,'old_void_logged':True,'rerun_complete':True,'versions_verified':True},False,'VERSION_NOT_INCREASED'),
 ('version_unverified',{'refs':[3,3],'new_ver':3,'old_ver':2,'old_void_logged':True,'rerun_complete':True,'versions_verified':False},False,'VERSION_UNVERIFIED'),
 ('empty_refs',{'refs':[],'new_ver':3,'old_ver':2,'old_void_logged':True,'rerun_complete':True,'versions_verified':True},False,'VERSION_UNVERIFIED'),
 ('old_void_trace_missing',{'refs':[3,3],'new_ver':3,'old_ver':2,'old_void_logged':False,'rerun_complete':True,'versions_verified':True},False,'OLD_VOID_TRACE_MISSING'),
 ('rerun_incomplete',{'refs':[3,3],'new_ver':3,'old_ver':2,'old_void_logged':True,'rerun_complete':False,'versions_verified':True},False,'RERUN_INCOMPLETE'),
]
def main():
    passed=0
    for name,kw,exp_enabled,exp_sub in CASES:
        enabled,verdict=judge(**kw)
        ok=(enabled==exp_enabled and exp_sub in verdict)
        passed+=ok
        print(f"{name} enabled={enabled} verdict={verdict} expected_enabled={exp_enabled} {'OK' if ok else 'FAIL'}")
    print(f"CHECKS {passed}/{len(CASES)} {'PASS' if passed==len(CASES) else 'FAIL'}")
    print("FORMAL_PASS_CANDIDATES 0")
if __name__=="__main__": main()

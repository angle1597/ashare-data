import re, os
base=os.path.dirname(os.path.abspath(__file__))
root=os.path.dirname(base)
todo=open(os.path.join(root,'HELPER_TODO2.md')).read().splitlines()
def status(n):
    for l in todo:
        if re.match(rf'^{n}\.\s',l):
            return 'checked' if '✅' in l else 'unchecked'
    return 'missing'
for n in list(range(4930,4938))+list(range(4943,4948)):
    print(n, status(n))
for d in ['4943_w4_rolling_oos','4944_candidate_ledger_audit','4945_scoreboard_ledger_continuity','4946_548_632_freshness']:
    p=os.path.join(root,d)
    print(d, sorted(os.listdir(p)) if os.path.isdir(p) else 'MISSING',
          'formal_pass=0' in open(os.path.join(p,'report.md')).read() if os.path.isfile(os.path.join(p,'report.md')) else False)
print('passing_candidates_new=0')
print('formal_pass=0')

import base64,json,subprocess,os
repo='angle1597/ashare-data'
def api(m,p,d=None):
    c=['curl','-s','-H','User-Agent: x','-X',m,f'https://api.github.com/repos/{repo}/contents/{p}']
    if d:c+=['--data-binary','@-']
    return json.loads(subprocess.run(c,capture_output=True,text=True,input=json.dumps(d) if d else None).stdout or '{}')
fs=[(f,'research/'+f) for f in ['strategy.md','research_log.md','plan_1209.md','paper_tracking.md','performance.md','book_cyq_notes.md','insights.md'] if os.path.exists(f)]
fs+=[('t33.py','research/scripts/t33.py')]
for l,r in fs:
    cur=api('GET',r);sha=cur.get('sha') if isinstance(cur,dict) else None
    d={'message':'backup '+r,'content':base64.b64encode(open(l,'rb').read()).decode()}
    if sha:d['sha']=sha
    print(r,'ok' if 'content' in api('PUT',r,d) else 'fail')

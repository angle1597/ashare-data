import base64,json,subprocess,os
repo='angle1597/ashare-data'
def api(m,p,d=None):
    c=['curl','-s','-H','User-Agent: a','-X',m,f'https://api.github.com/repos/{repo}/contents/{p}']
    if d:c+=['--data-binary','@-']
    return json.loads(subprocess.run(c,capture_output=True,text=True,input=json.dumps(d) if d else None).stdout or '{}')
fs={f:'research/'+f for f in ['strategy.md','research_log.md','plan_1209.md','paper_tracking.md','performance.md','book_cyq_notes.md','insights.md']}
fs['t30.py']='research/scripts/t30.py'
for f,p in fs.items():
    cur=api('GET',p);sha=cur.get('sha')
    d={'message':'update '+p,'content':base64.b64encode(open(f,'rb').read()).decode()}
    if sha:d['sha']=sha
    print(p,'ok' if 'content' in api('PUT',p,d) else 'fail')

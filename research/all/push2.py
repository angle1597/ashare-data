import base64,json,subprocess
R='angle1597/ashare-data'
def api(m,p,d=None):
    c=['curl','-s','-H','User-Agent: x','-X',m,f'https://api.github.com/repos/{R}/contents/{p}']
    if d:c+=['--data-binary','@-']
    return json.loads(subprocess.run(c,capture_output=True,text=True,input=json.dumps(d) if d else None).stdout or '{}')
for f,p in [(x,'research/'+x) for x in['strategy.md','research_log.md','plan_1209.md','paper_tracking.md','performance.md','book_cyq_notes.md','insights.md']]+[('film26.py','research/scripts/film26.py')]:
    s=api('GET',p).get('sha');d={'message':'update '+p,'content':base64.b64encode(open(f,'rb').read()).decode()}
    if s:d['sha']=s
    print(p,'ok' if 'content' in api('PUT',p,d) else 'fail')

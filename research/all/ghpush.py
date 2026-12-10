import base64,json,subprocess,sys,os
repo=sys.argv[1]; files=sys.argv[2:]
def api(method,path,data=None):
    cmd=['curl','-s','-X',method,f'https://api.github.com/repos/{repo}/contents/{path}']
    inp=None
    if data: cmd+=['--data-binary','@-']; inp=json.dumps(data)
    return json.loads(subprocess.run(cmd,capture_output=True,text=True,input=inp).stdout or '{}')
for f in files:
    cur=api('GET',f); sha=cur.get('sha') if isinstance(cur,dict) else None
    d={'message':f"update {f}",'content':base64.b64encode(open(f,'rb').read()).decode()}
    if sha: d['sha']=sha
    r=api('PUT',f,d); print(f, 'ok' if 'content' in r else r.get('message'))

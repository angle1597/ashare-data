import pickle,glob,pandas as pd,datetime as dt
old=pickle.load(open('cache/events.pkl','rb'));out=list(old);n=0
for f in sorted(glob.glob('cache/ev/*.pkl')):
    day=f[-12:-4]
    if day>='20230103':continue
    d=pd.read_pickle(f)
    ts=int((dt.datetime.strptime(day,'%Y%m%d')-dt.timedelta(hours=8)).timestamp()*1000)
    for c,t,ty in zip(d['代码'],d['公告标题'],d['公告类型']):
        k=None
        if ('回购' in t and ('方案' in t or '预案' in t)) or ty=='回购报告书': k='buyback'
        elif ty=='股东/实际控制人股份增持' or ('增持' in t and '减持' not in t and ('计划' in t or '拟' in t)): k='zengchi'
        if k: out.append((c,t.split(':')[0],ts,k,t));n+=1
pickle.dump(out,open('cache/events5.pkl','wb'));print('added',n,'total',len(out))

# 诊断：按得分十分位的下周收益（周五版，样本外），看IC来自多头还是空头端；特征重要性
import numpy as np,pandas as pd,json
b=np.load('base.npz',allow_pickle=True);Rc=b['Rc'].astype(float);buy=b['buy'];days=b['days']
CL=np.cumsum(np.log1p(np.nan_to_num(Rc)),0);fwd=lambda t,e:np.exp(CL[e]-CL[t])-1
w=np.load('scores_weekly.npz');wt=w['t'];we=w['e']
oos=[i for i in range(len(wt)) if np.isfinite(w['A'][i]).any() and we[i]>=0]
out={}
for m in 'ABC':
    rows=[]
    for i in oos:
        t,e=wt[i],we[i];idx=np.where(buy[t]&np.isfinite(w[m][i]))[0];f=fwd(t,e)[idx];s=w[m][i,idx]
        q=np.floor(pd.Series(s).rank(pct=True).values*10-1e-9).astype(int);ex=f-f.mean()
        rows.append([ex[q==k].mean() for k in range(10)]+[ex[np.argsort(-s)[:10]].mean(),ex[np.argsort(-s)[:30]].mean(),ex[np.argsort(-s)[:100]].mean(),
                     (f[np.argsort(-s)[:10]]).std(), f.std(),days[t][:4]])
    df=pd.DataFrame(rows,columns=[f'D{k+1}' for k in range(10)]+['top10','top30','top100','sd_top10','sd_all','yr'])
    out[m]=dict(mean_excess_pct=(df.iloc[:,:13].mean()*100).round(3).to_dict(),
                top_decile_by_year=(df.groupby('yr')['D10'].mean()*100).round(3).to_dict(),
                top10_by_year=(df.groupby('yr')['top10'].mean()*100).round(3).to_dict(),
                sd_top10=round(df.sd_top10.mean()*100,2),sd_all=round(df.sd_all.mean()*100,2))
# 特征重要性：系数在各次重训中的均值与同号比例
c=pd.read_csv('coefs_weekly.csv');names=[x[2:] for x in c.columns if x.startswith('A_')]
imp=pd.DataFrame({'A_ridge(×1e3)':[c['A_'+n].mean()*1e3 for n in names],'A_same_sign':[(np.sign(c['A_'+n])==np.sign(c['A_'+n].mean())).mean() for n in names],
   'B_top':[c['T_'+n].mean() for n in names],'B_bot':[c['B_'+n].mean() for n in names],'C_IC':[c['C_'+n].mean() for n in names]},index=names).round(3)
imp=imp.reindex(imp['C_IC'].abs().sort_values(ascending=False).index)
out['importance']=imp.to_dict(orient='index')
json.dump(out,open('diag.json','w'),ensure_ascii=False,indent=1,default=float)
for m in 'ABC': print(m,out[m])
print(imp.to_string())

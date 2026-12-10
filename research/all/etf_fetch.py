import json,os,urllib.request,time
from concurrent.futures import ThreadPoolExecutor
E={"sh510300":"沪深300","sh512480":"半导体","sh512880":"证券","sh512800":"银行","sh512170":"医疗","sh512010":"医药","sh512690":"酒","sh512660":"军工","sh515030":"新能源车","sh515790":"光伏","sh515220":"煤炭","sh512400":"有色金属","sh515210":"钢铁","sh512200":"房地产","sh512720":"计算机","sh512980":"传媒","sh515880":"通信","sz159996":"家电","sz159865":"养殖","sz159870":"化工","sz159745":"建材","sh516950":"基建","sz159928":"消费","sz159611":"电力","sz159869":"游戏","sh515070":"人工智能","sz159995":"芯片","sh516780":"稀土","sh510880":"红利","sh562500":"机器人","sz159992":"创新药","sz159855":"影视","sh518880":"黄金","sh512000":"券商","sh515000":"科技","sh512070":"非银","sh516160":"新能源","sh159766":"旅游","sz159766":"旅游","sh512580":"环保","sz159825":"农业","sh515170":"食品饮料","sh516110":"汽车","sh512710":"军工龙头"}
def g(sym,a,b):
    for t in range(3):
        try:
            u=f"https://web.ifzq.gtimg.cn/appstock/app/fqkline/get?param={sym},day,{a},{b},800,qfq"
            d=json.loads(urllib.request.urlopen(u,timeout=15).read())['data'][sym]
            return d.get('qfqday') or d.get('day') or []
        except Exception: time.sleep(1)
    return []
def f(sym):
    m={}
    for a,b in [('2019-01-01','2021-12-31'),('2021-10-01','2024-06-30'),('2024-05-01','2026-12-31')]:
        for x in g(sym,a,b): m[x[0]]={"d":x[0],"o":float(x[1]),"c":float(x[2]),"v":float(x[5])}
    json.dump([m[d] for d in sorted(m)],open(f"cache/etf/{sym}.json",'w'))
    return sym,len(m),(min(m) if m else None)
with ThreadPoolExecutor(12) as ex:
    for r in ex.map(f,E): print(r,E[r[0]])
json.dump(E,open('cache/etf/names.json','w'),ensure_ascii=False)

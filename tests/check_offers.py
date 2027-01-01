"""The verdict on two offers and the valuation planner against the separate calculation."""
import json,random
from helpers import *
from independent import rnd,table,exits
copy=lambda s:json.loads(json.dumps(s))
def make(r):
    s=rnd(r);s.pop('exits');last=s['rounds'][-1]['pre'] if s['rounds'] else 10
    for a in s['advisors']:a['at']=min(a['at'],len(s['rounds']))
    offer=lambda k:OFF(investor='New '+k,pre=round(last*r.uniform(1,4),1),inv=round(last*r.uniform(.1,.6),1),pool=r.choice([0,10,15]),lp=r.choice([0,1,1,1.5,2]),part=r.random()<.3)
    s.update(exit=10,cmp={'at':0,'A':offer('A'),'B':offer('B')},plan={'raise':round(last*r.uniform(.1,.8),2),'keep':'','pool':r.choice([0,8,12])});return s
def nxt(s,pre,pool,lp,part,name,amt):
    t=copy(s);t['rounds'].append({'name':'NX','pre':pre,'pool':pool,'lp':lp,'part':part,'investors':[{'name':name,'amt':amt}]});return t
def run(B,n=150):
    r=random.Random(77);pg=B.page();bad=[];pairs=twice=0
    for _ in range(n):
        s=make(r);j=pg.evaluate("s=>window.__ev(`(()=>{S=${JSON.stringify(s)};const C=compareOffers(S);return C.ok?{parts:C.parts,max:C.max,sales:C.sales}:null})()`)",s)
        if not j:continue
        pairs+=1;out={}
        for k in 'AB':
            o=s['cmp'][k];t=nxt(s,o['pre'],o['pool'],o['lp'],o['part'],o['investor'],o['inv']);out[k]=(t,)+table(t)[:3]
        f=lambda k,E:sum(v for q,v in exits(*out[k],E).items() if q[0]=='f')
        for x in j['sales']:
            if any(abs(f(k,x['E'])-x[k.lower()])>1e-6*max(1,x['E']) for k in 'AB'):bad.append(f'sale table {x}')
        P=j['parts'];twice+=len(P)>2
        for q in range(14):
            E=j['max']*(r.uniform(.02,1) if q<11 else r.uniform(1,40));a,b=f('A',E),f('B',E)
            if abs(a-b)<=3e-4*max(a,b,1e-6) or min((abs(E-p['from'])/E for p in P),default=1)<.004:continue
            seg=[p for p in P if p['from']<=E]
            if not seg or seg[-1]['s']!=(1 if a>b else -1):bad.append(f'verdict wrong at a sale of {E}: {a} against {b}, {P}')
    asked=no=0
    for _ in range(n):
        s=make(r);keep=r.uniform(.05,.8);x=pg.evaluate("([s,k])=>window.__ev(`(()=>{S=${JSON.stringify(s)};return compute().error?null:preNeeded(S,S.plan.raise,${k},S.plan.pool)})()`)",[s,keep])
        if x is None:continue
        asked+=1
        def share(pre):
            own,pool,_,_,err=table(nxt(s,pre,s['plan']['pool'],1,False,'zz',s['plan']['raise']));return 0 if err else sum(v for q,v in own.items() if q[0]=='f')/(sum(own.values())+pool)
        if 'pre' not in x:
            no+=1
            if share(s['plan']['raise']*1e8)>keep+1e-6:bad.append(f'planner called {keep} impossible')
        elif abs(share(x['pre'])-keep)>1e-6 and not (share(x['pre'])>=keep>share(x['pre']*.999)):bad.append(f'planner gave {x["pre"]}, which keeps {share(x["pre"])} and not {keep}')
    return bad,f'{pairs} pairs of offers ({twice} change sides more than once), {asked} planner questions ({no} impossible)'

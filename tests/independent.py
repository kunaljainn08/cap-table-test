# an independent calculation: prices by bisection, exits by trying every combination of choices
def rnd(r,notes=True):
    n=r.randint(0,5);f=r.randint(1,3);names=['Alpha','Beta','Gamma','Delta','Eps','Zeta']
    rounds=[];v=r.uniform(3,20)
    for i in range(n):
        v*=r.uniform(.6,4);k=r.choice([1,1,1,2,3])
        rounds.append({'name':f'R{i}','pre':round(v,2),'pool':r.choice([0,5,8,10,15]),'lp':r.choice([0,1,1,1,1,1.5,2]),'part':r.random()<.2,'investors':[{'name':r.choice(names+['']),'amt':round(v*r.uniform(.03,.35)/k,2)} for _ in range(k)]})
    conv=[]
    if notes:
        for j in range(r.choice([0,0,1,1,2,3,5])):
            a=round(r.uniform(.05,1.2),2);conv.append({'type':r.choice(['safe','note']),'name':r.choice(names+[f'Angel {j}','']),'amt':a,'cap':r.choice(['',round(a*r.uniform(3,40),1)]),'capType':r.choice(['pre','post']),'disc':r.choice(['',10,20,25]),'rate':r.choice(['',8,12]),'months':r.choice(['',12,18]),'at':r.randint(1,n+1)})
    return {'company':'T','founders':[{'name':f'F{i}','shares':r.choice([1000,2500,6000,123457])} for i in range(f)],'advisors':[{'name':f'M{i}','pct':r.choice([.25,1,2.5,19]),'at':r.randint(0,n)} for i in range(r.randint(0,2))],'pool0':r.choice([0,0,5,12]),'seniority':r.choice(['stacked','pari']),'poolUsed':r.choice([100,100,50,0,'']),'conv':conv,'rounds':rounds,'exits':[0,round(r.uniform(.1,5),2),round(v*r.uniform(.1,.6),2),round(v*r.uniform(.6,2),2),round(v*r.uniform(2,9),2)]}
f=lambda v:float(v) if v not in ('',None) else 0.0
def solve(S,pool,pre,post,P,cv):
    def at(p):
        tot=post/p;X=max(0,P*tot-pool);C=0
        for _ in range(20000):
            sh=[max(a/(p*(1-d)),(a/cap*((S+C) if pm else (S+X))) if cap>0 else 0) for a,cap,pm,d in cv];c2=sum(sh)
            if abs(c2-C)<=1e-15*max(1,c2):break
            C=c2
            if C>1e18:return None
        return X,sh
    def g(p):
        q=at(p)
        return float('inf') if q is None else p*(S+q[0]+sum(q[1]))-pre
    lo,hi=pre/S*1e-7,pre/S
    if g(lo)>0:return None
    for _ in range(200):
        m=(lo+hi)/2
        if g(m)>0:hi=m
        else:lo=m
    p=(lo+hi)/2;X,sh=at(p);return p,X,sh
def table(st):
    H=[];nm=lambda s:s.strip().lower()
    tot=sum(f(x['shares']) for x in st['founders'])
    own={('f',i):f(x['shares']) for i,x in enumerate(st['founders'])}
    p0=f(st['pool0'])/100;pool=p0*tot/(1-p0) if p0 else 0;lots=[];stages=[]
    def grant(at):
        for j,a in enumerate(st['advisors']):
            if a['at']==at:
                T=sum(own.values())+pool;p=min(20,f(a['pct']))/100;own[('a',j)]=p*T/(1-p)
    grant(0);prices=[];err=False
    for i,r in enumerate(st['rounds']):
        before=dict(own);grant(i+1);S=sum(own.values())+pool;inv=[(v['name'].strip() or (f"{r['name']} investor {j+1}" if j else f"{r['name']} investor"),f(v['amt'])) for j,v in enumerate(r['investors'])];pre=f(r['pre']);post=pre+sum(a for _,a in inv)
        cv=[(j,c) for j,c in enumerate(st['conv']) if c['at']==i+1 and f(c['amt'])>0]
        T=[((f(c['amt'])*(1+(f(c['rate'])/100*f(c['months'])/12 if c['type']=='note' else 0))),f(c['cap']),c['capType']!='pre',f(c['disc'])/100) for j,c in cv]
        s=solve(S,pool,pre,post,f(r['pool'])/100,T)
        if s is None:own=before;err=True;break  # a refused round takes its mentor grants with it
        p,X,sh=s;pool+=X;prices.append((p*1e7,X))
        for nme,a in inv:k=('i',nm(nme));own[k]=own.get(k,0)+a/p;lots.append((nm(nme),i,a/p,a,f(r['lp']),r['part']))
        for (j,c),t,x in zip(cv,T,sh):
            nme=c['name'].strip() or f"{'Note' if c['type']=='note' else 'SAFE'} holder {j+1}";k=('i',nm(nme));own[k]=own.get(k,0)+x;lots.append((nm(nme),i,x,t[0],f(r['lp']),r['part']))
    return own,pool,lots,prices,err
def exits(st,own,pool,lots,E):
    use=1 if st['poolUsed'] in ('',None) else f(st['poolUsed'])/100
    base={k:v for k,v in own.items() if k[0]!='i'};base['pool']=pool*use
    np=[i for i,l in enumerate(lots) if not l[5]]
    def pay(cv):
        got=[0]*len(lots);rem=E;pf=[i for i in range(len(lots)) if lots[i][5] or i not in cv]
        tiers=[pf] if st['seniority']=='pari' else [[i for i in pf if lots[i][1]==c] for c in sorted({lots[i][1] for i in pf},reverse=True)]
        for t in tiers:
            c=sum(lots[i][3]*lots[i][4] for i in t)
            if c<=0:continue
            pd=min(rem,c)
            for i in t:got[i]+=pd*lots[i][3]*lots[i][4]/c
            rem-=pd
        sh=[i for i in range(len(lots)) if lots[i][5] or i in cv];T=sum(base.values())+sum(lots[i][2] for i in sh);e=rem/T if T>0 else 0
        for i in sh:got[i]+=e*lots[i][2]
        return got,{k:v*e for k,v in base.items()}
    # keep switching any single block that gains until none does: an equilibrium reached without using the closed form
    cv=set()
    for _ in range(2000):
        g,_b=pay(cv);mv=None
        for i in np:
            o=cv^{i};g2,_=pay(o)
            if g2[i]>g[i]+1e-10*max(1,E):mv=o;break
        if mv is None:break
        cv=mv
    else:raise SystemExit('no equilibrium')
    g,b=pay(cv);out=dict(b)
    for i,l in enumerate(lots):out[('i',l[0])]=out.get(('i',l[0]),0)+g[i]
    return out

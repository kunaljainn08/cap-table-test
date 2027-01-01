"""Random companies: CapView's cap table, prices and payouts against the separate calculation in independent.py."""
import json,random
from helpers import *
from independent import rnd,table,exits
JS="""ss=>window.__ev(`(()=>${JSON.stringify(ss)}.map(s=>{const M=compute(s);return {err:M.error,holders:M.holders.map(h=>[h.key,h.name,h.type,h.shares]),rounds:M.rounds.map(r=>[r.price,r.X,r.conv.length]),w:s.exits.map(E=>waterfall(M,E).out)}}))()`)"""
close=lambda a,b:abs(a-b)<=1e-7*max(1,abs(a),abs(b))
def extreme(r):
    # very large SAFEs, caps just above the money, big pools: some of these rounds are impossible and must be refused
    s=rnd(r)
    for c in s['conv']:
        c['amt']=round(r.uniform(.5,9),2)
        if c['cap']!='':c['cap']=round(c['amt']*r.uniform(1.05,6),1)
    for x in s['rounds']:x['pool']=r.choice([0,10,30,45])
    return s
def run(B,n=900):
    r=random.Random(11);cases=[rnd(r) for _ in range(n)]+[extreme(r) for _ in range(n//3)];pg=B.page();res=[]
    for i in range(0,len(cases),100):res+=pg.evaluate(JS,cases[i:i+100])
    bad=[];refused=conv=0
    for i,(st,o) in enumerate(zip(cases,res)):
        own,pool,lots,prices,err=table(st);refused+=err;conv+=sum(x[2] for x in o['rounds'])
        if err!=bool(o['err']):bad.append(f'{i}: refused {err} against {o["err"]}');continue
        for (p,X),q in zip(prices,o['rounds']):
            if not close(p,q[0]) or not close(X,q[1]):bad.append(f'{i}: price {p} against {q[0]}')
        mine={('pool' if t=='pool' else (k[0],int(k[1:])) if t!='investor' else ('i',nm.strip().lower())):(sh,k) for k,nm,t,sh in o['holders']}
        for k,v in list(own.items())+[('pool',pool)]:
            if not close(v,mine.get(k,(0,))[0]):bad.append(f'{i}: shares of {k} {v} against {mine.get(k)}')
        for E,w in zip(st['exits'],o['w']):
            if abs(sum(w.values())-E)>1e-6*max(1,E):bad.append(f'{i}: paid {sum(w.values())} of {E}')
            for k,v in exits(st,own,pool,lots,E).items():
                if k in mine and abs(v-w[mine[k][1]])>1e-6*max(1,E):bad.append(f'{i}: sale of {E}, {k} {v} against {w[mine[k][1]]}')
    return bad,f'{len(cases)} companies, {conv} SAFEs and notes converted, {refused} impossible rounds refused'

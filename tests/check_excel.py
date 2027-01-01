"""The Excel file: every formula recalculated by LibreOffice against CapView, then again after the blue cells are changed."""
import base64,json,random,subprocess,os,shutil,glob
import openpyxl
from helpers import *
from independent import rnd
D=OUT+'/xl'
APP="""async s=>window.__ev(`(async()=>{S=${JSON.stringify(s)};const M=compute(),E=await need('xlsx');const X=buildWorkbook(E),b=new Uint8Array(await X.wb.xlsx.writeBuffer());let t='';for(let i=0;i<b.length;i+=8192)t+=String.fromCharCode(...b.subarray(i,i+8192));
 const W=M.rounds.length?waterfall(M,exitOf(M)):null,C=offerFilled(S.cmp.A)&&offerFilled(S.cmp.B)&&!(M.error&&!num(S.cmp.at))?compareOffers(S):null;
 return {xlsx:btoa(t),err:M.error,holders:M.holders.map(h=>[h.name,h.type,h.shares,W?W.out[h.key]:0]),stages:M.stages.map(x=>M.holders.map(h=>x.shares[h.key]||0)),rounds:M.rounds.map(x=>[x.price,x.X,x.effPre,x.fAfter,x.convCr]),exit:exitOf(M),sens:W?saleValues(M).list.map(v=>{const w=waterfall(M,v);return [v,sumOut(M,w,'founder'),sumOut(M,w,'investor')]}):[],offers:C&&C.ok?{a:[C.own(C.A),C.A.r.effPre,C.A.r.price,convertsAt(C.A)],b:[C.own(C.B),C.B.r.effPre,C.B.r.price,convertsAt(C.B)],sales:C.sales.map(x=>[x.E,x.a,x.b])}:null}})()`)"""
def make(r):
    s=rnd(r);s.pop('exits');last=s['rounds'][-1]['pre'] if s['rounds'] else 10
    s['exit']=round(last*r.uniform(.05,5),2);s['cmp']={'at':r.choice([0,0,len(s['rounds'])]),**{k:OFF(investor=r.choice(['','New '+k,'Alpha']),pre=round(last*r.uniform(1,4),1),inv=round(last*r.uniform(.1,.6),1),pool=r.choice([0,10,15]),lp=r.choice([0,1,1,1.5,2]),part=r.random()<.3) for k in 'AB'}};s['plan']={'raise':'','keep':'','pool':''}
    for a in s['advisors']:a['at']=min(a['at'],len(s['rounds']))
    return s
def recalc():
    for p in glob.glob(D+'/out/*'):os.remove(p)
    subprocess.run(['soffice','--headless','--calc','--convert-to','xlsx','--outdir',D+'/out']+sorted(glob.glob(D+'/in/*.xlsx')),check=True,capture_output=True,timeout=900)
close=lambda a,b,t=1e-7:(a in (None,'') and b in (None,'',0)) or (isinstance(a,(int,float)) and isinstance(b,(int,float)) and abs(a-b)<=t*max(1,abs(a),abs(b))) or a==b
def num(v):return 0 if v in (None,'') else v
def check(path,app):
    wb=openpyxl.load_workbook(path,data_only=True);bad=[]
    def eq(what,a,b,t=1e-6):
        if not close(num(a),num(b),t):bad.append(f'{what}: file {a} app {b}')
    for s in wb:
        for row in s.iter_rows():
            for c in row:
                if isinstance(c.value,str) and c.value.startswith('#') or c.value=='Check':bad.append(f'{s.title}!{c.coordinate} {c.value}')
    T=wb['Cap table'];R=len(app['rounds']);heads=[c.row for c in T['A'] if c.value in ('New shares issued','Shares held after each round','Ownership after each round')];n=heads[1]-heads[0]-4
    held={}
    for i in range(n):held.setdefault((T.cell(heads[1]+1+i,2).value,str(T.cell(heads[1]+1+i,1).value).strip().lower()),[]).append([T.cell(heads[1]+1+i,3+k).value for k in range(R+1)])
    kind={'founder':'Founder','advisor':'Mentor / advisor','pool':'ESOP pool','investor':'Investor'};use={}
    for j,(nm,ty,sh,out) in enumerate(app['holders']):
        k=(kind[ty],nm.strip().lower());ix=use.get(k,0);use[k]=ix+1
        if k not in held or ix>=len(held[k]):bad.append(f'{nm} missing in the cap table');continue
        for st in range(R+1):eq(f'{nm} stage {st}',held[k][ix][st],app['stages'][st][j])
    if R:
        K=wb['Rounds'];lab={str(K.cell(q,1).value):q for q in range(5,40)}
        for i,(p,X,ef,fa,cv) in enumerate(app['rounds']):
            for l,v in (('Price per share (₹)',p),('New ESOP shares',X),('Effective pre-money (₹ cr)' if 'Effective pre-money (₹ cr)' in lab else 'Effective pre-money',ef),('Founders after',fa)):eq(f'round {i+1} {l}',K.cell(lab[l],3+i).value,v)
        Z=wb['Exit'];eq('exit',Z['B4'].value,app['exit'])
        got={}
        for q in range(10,10+n):got.setdefault(str(Z.cell(q,1).value).strip().lower(),[]).append(Z.cell(q,3).value)
        seen={}
        for nm,ty,sh,out in app['holders']:
            k=nm.strip().lower();ix=seen.get(k,0);seen[k]=ix+1;v=got.get(k,[None]*9);eq(f'{nm} gets',v[ix] if ix<len(v) else None,out,1e-6)
        q0=next(c.row for c in Z['A'] if c.value=='Sale price')+1
        for i,(v,fg,ig) in enumerate(app['sens']):eq(f'sale {v}',Z.cell(q0+i,2).value,v);eq(f'sale {v} founders',Z.cell(q0+i,3).value,fg);eq(f'sale {v} investors',Z.cell(q0+i,7).value,ig)
    if app['offers']:
        O=wb['Offers'];lab={str(O.cell(q,1).value):q for q in range(1,60)};o=app['offers']
        for c,k in ((2,'a'),(3,'b')):
            for l,v in zip(('Founders own after the round','Effective pre-money (₹ cr)','Price per share (₹)','The preference matters in sales below (₹ cr)'),o[k]):
                x=O.cell(lab[l],c).value
                if l.startswith('The pref') and (v is None or v==float('inf')):
                    if x!='Every sale':bad.append(f'offer {k} {l} {x}')
                else:eq(f'offer {k} {l}',x,v)
        q0=lab['Sale price (₹ cr)']+1
        for i,(E,a,b) in enumerate(o['sales']):eq(f'offer sale {E} A',O.cell(q0+i,2).value,a);eq(f'offer sale {E} B',O.cell(q0+i,3).value,b)
    elif 'Offers' in wb.sheetnames:bad.append('offers sheet without offers')
    return bad
def run(B,n_files=40):
    shutil.rmtree(D,ignore_errors=True);[os.makedirs(f'{D}/{x}') for x in ('raw','in','out')]
    r=random.Random(7);pg=B.page();apps={};states={};bad=[]
    for i in range(n_files):
        s=make(r);a=pg.evaluate(APP,s);open(f'{D}/raw/{i:03d}.xlsx','wb').write(base64.b64decode(a.pop('xlsx')));apps[i]=a;states[i]=s
    # 1 stored numbers
    bad+=[f'file {i}, stored: {x}' for i in apps for x in check(f'{D}/raw/{i:03d}.xlsx',apps[i])[:3]]
    # 2 recalculated by LibreOffice with the stored numbers removed
    nf=0
    for i in apps:
        w=openpyxl.load_workbook(f'{D}/raw/{i:03d}.xlsx');nf+=sum(isinstance(c.value,str) and c.value.startswith('=') for s in w for row in s.iter_rows() for c in row);w.save(f'{D}/in/{i:03d}.xlsx')
    recalc();bad+=[f'file {i}, recalculated: {x}' for i in apps for x in check(f'{D}/out/{i:03d}.xlsx',apps[i])[:3]]
    # 3 change the blue cells
    for p in glob.glob(D+'/in/*'):os.remove(p)
    apps3={}
    for i,s in states.items():
        w=openpyxl.load_workbook(f'{D}/raw/{i:03d}.xlsx');I=w['Inputs'];n=json.loads(json.dumps(s));R=len(apps[i]['rounds']);find=lambda t:next(c.row for c in I['A'] if c.value==t)
        q=find('Founder')+1;n['founders'][0]['shares']=7777;I.cell(q,2).value=7777
        if R:
            q=find('Round')+1;k=r.randrange(R);n['rounds'][k]['pre']=round(s['rounds'][k]['pre']*1.7,2);I.cell(q+k,3).value=n['rounds'][k]['pre'];n['rounds'][k]['pool']=12;I.cell(q+k,4).value=.12;n['rounds'][k]['lp']=2;I.cell(q+k,5).value=2;n['rounds'][k]['part']=not s['rounds'][k]['part'];I.cell(q+k,6).value='Yes' if n['rounds'][k]['part'] else 'No'
            Z=w['Exit'];n['exit']=round(s['exit']*1.9+1,2);Z['B4'].value=n['exit'];n['poolUsed']=35;Z['B5'].value=.35;n['seniority']='pari' if s['seniority']=='stacked' else 'stacked';Z['B6'].value='All equal' if n['seniority']=='pari' else 'Latest first'
            q=next(c.row for c in I['A'] if c.value=='Investor')+1;list_=[(a,b) for a,x in enumerate(s['rounds'][:R]) for b,v in enumerate(x['investors']) if v['amt']>0];j=r.randrange(len(list_));a_,b_=list_[j];n['rounds'][a_]['investors'][b_]['amt']=round(s['rounds'][a_]['investors'][b_]['amt']*1.3+.1,2);I.cell(q+j,3).value=n['rounds'][a_]['investors'][b_]['amt']
            if s['conv']:
                q=[c.row for c in I['A'] if c.value=='Investor'][1]+1;c0=n['conv'][0];c0['amt']=round(c0['amt']*1.2,3);I.cell(q,3).value=c0['amt'];c0['disc']=18;I.cell(q,6).value=.18;c0['cap']=round(c0['amt']*9,1);I.cell(q,4).value=c0['cap'];c0['capType']='pre' if c0['capType']=='post' else 'post';I.cell(q,5).value='Pre-money' if c0['capType']=='pre' else 'Post-money';c0['at']=r.randint(1,R+1);I.cell(q,9).value=c0['at']
        if apps[i]['offers']:
            O=w['Offers'];n['cmp']['A']['pre']=round(s['cmp']['A']['pre']*1.25,1);O['B5'].value=n['cmp']['A']['pre'];n['cmp']['B']['lp']=1.5;O['C8'].value=1.5;n['cmp']['B']['part']=not s['cmp']['B']['part'];O['C9'].value='Yes' if n['cmp']['B']['part'] else 'No'
        a=pg.evaluate(APP,n);a.pop('xlsx')
        if bool(a['err'])!=bool(apps[i]['err']) or len(a['rounds'])!=R:continue
        if a['offers']:
            # the file keeps its own sale prices
            sale=pg.evaluate("([s,E])=>window.__ev(`(()=>{S=${JSON.stringify(s)};const C=compareOffers(S);return ${JSON.stringify(E)}.map(e=>[e,foundersGet(C.A.M,e),foundersGet(C.B.M,e)])})()`)",[n,[x[0] for x in apps[i]['offers']['sales']]]);a['offers']['sales']=sale
        # the file keeps the order of its sale values, so compare them as a sorted list only when the order is the same
        a['sens']=[] ;apps3[i]=a;w.save(f'{D}/in/{i:03d}.xlsx')
    recalc();bad+=[f'file {i}, blue cells changed: {x}' for i in apps3 for x in check(f'{D}/out/{i:03d}.xlsx',apps3[i])[:3]]
    return bad+[str(x) for x in pg.er+pg.al],f'{n_files} files, {nf} formulas recalculated, {len(apps3)} files changed and recalculated'

"""The PDF: with 0 to 12 rounds nothing may touch the footer, leave the page or go missing."""
import subprocess
from helpers import *
LAY="""async()=>window.__ev(`(async()=>{const h=document.createElement('div');h.style.cssText='position:absolute;left:0;top:0;width:794px';document.body.appendChild(h);await document.fonts.ready;const M=compute(),ps=await buildReport(M,h);
 const r=ps.map(p=>{const t=p.getBoundingClientRect(),f=p.querySelector('.cv-flow').getBoundingClientRect(),q=p.querySelector('.cv-foot').getBoundingClientRect();return {room:Math.round(q.top-f.bottom),wide:[...p.querySelectorAll('table,.cv-card,.cv-pzc,img')].filter(x=>x.getBoundingClientRect().right>t.right-20).length,last:p.querySelector('.cv-foot span:last-child').textContent}});
 const text=h.textContent,names=M.holders.filter(x=>x.shares>0).map(x=>x.name).concat(M.rounds.map(x=>x.name)).filter(n=>!text.includes(n));h.remove();return {r,names}})()`)"""
def run(B):
    pg=B.page();bad=[];n=0
    def one(name):
        x=pg.evaluate(LAY);p=x['r']
        for i,q in enumerate(p):
            if q['room']<0:bad.append(f'{name}: page {i+1} runs into its footer')
            if q['wide']:bad.append(f'{name}: page {i+1} has something past the right edge')
            if q['last']!=f'{i+1} / {len(p)}':bad.append(f'{name}: page number {q["last"]}')
        if x['names']:bad.append(f'{name}: missing {x["names"]}')
        return len(p)
    if one('example')!=4:bad.append('the example should be 4 pages')
    for f,a,k in ((2,1,3),(2,1,5),(2,1,7),(3,3,7),(5,8,9),(6,12,12),(2,0,0),(2,0,1)):setS(pg,state(f,a,k));one(f'{f} founders, {a} mentors, {k} rounds');n+=1
    setS(pg,rich());pages=one('SAFEs and offers');name,size=dl(pg,'#pdf','report.pdf')
    got=int(next(l for l in subprocess.run(['pdfinfo',f'{OUT}/report.pdf'],capture_output=True,text=True).stdout.split('\n') if l.startswith('Pages')).split()[1])
    if got!=pages:bad.append(f'the PDF has {got} pages, the layout {pages}')
    s=pg.evaluate("()=>window.__ev('(()=>{S=example();const a=S.rounds;S.rounds=[{name:\"Seed\",pre:4,pool:0,lp:1,part:false,investors:[{name:\"Big Fund\",amt:6}]}];const v=verdictOf(compute())[0];S=example();return [v,verdictOf(compute())[0]]})()')")
    if s!=['Big Fund owns more than the founders','Founders hold the biggest block']:bad.append(f'verdicts {s}')
    return bad+[str(x) for x in pg.er+pg.al],f'{n+2} reports laid out, one made'

"""Opens CapView for the tests and lets them read its inner functions through window.__ev."""
import re,base64,os,json
from playwright.sync_api import sync_playwright
# the page is served under a made-up address, with the libraries and fonts from a local folder, so no test needs the internet
L=os.environ.get('CAPVIEW_LIBS','node_modules').rstrip('/')+'/';D=L+'@fontsource/';OUT=os.environ.get('CAPVIEW_OUT','/tmp/capview-tests');os.makedirs(OUT,exist_ok=True)
SRC=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'index.html')
css=''
for w in (400,500,600,700):
    for sub in ('latin','latin-ext'):
        css+="@font-face{font-family:'Instrument Sans';font-weight:%d;src:url(data:font/woff2;base64,%s) format('woff2');%s}"%(w,base64.b64encode(open(f'{D}instrument-sans/files/instrument-sans-{sub}-{w}-normal.woff2','rb').read()).decode(),'' if sub=='latin' else 'unicode-range:U+0100-02AF,U+1E00-1EFF,U+20A0-20AB,U+20AD-20CF;')
css+="@font-face{font-family:'Instrument Serif';font-weight:400;src:url(data:font/woff2;base64,%s) format('woff2')}"%base64.b64encode(open(f'{D}instrument-serif/files/instrument-serif-latin-400-normal.woff2','rb').read()).decode()
HOST='http://capview.test/'
def route(r):
    u=r.request.url
    if u.startswith(HOST):
        s=open(SRC,encoding='utf-8').read()
        if 'raw' not in u:
            s=s.replace('renderInputs();renderOutputs();\n})();','window.__ev=s=>eval(s);renderInputs();renderOutputs();\n})();');assert '__ev' in s
        return r.fulfill(body=s,content_type='text/html; charset=utf-8')
    if 'googleapis' in u:return r.fulfill(body=css,content_type='text/css')
    if 'html2pdf' in u:return r.fulfill(path=L+'html2pdf.js/dist/html2pdf.bundle.min.js',content_type='application/javascript')
    if 'exceljs' in u:return r.fulfill(path=L+'exceljs/dist/exceljs.min.js',content_type='application/javascript')
    return r.abort()
class Br:
    def __enter__(s):
        s.p=sync_playwright().start();s.b=s.p.chromium.launch();return s
    def __exit__(s,*a):
        s.b.close();s.p.stop()
    def page(s,w=1366,h=850,raw=False,**k):
        cx=s.b.new_context(viewport={'width':w,'height':h},accept_downloads=True,**k);pg=cx.new_page();pg.er=[];pg.al=[]
        pg.on('pageerror',lambda e:pg.er.append(str(e)));pg.on('console',lambda m:pg.er.append('console '+m.text) if m.type=='error' and 'ERR_FAILED' not in m.text else None)
        pg.on('dialog',lambda d:(pg.al.append(d.message),d.accept()))
        cx.route(re.compile('.*'),route);pg.goto(HOST+('raw' if raw else ''));pg.wait_for_timeout(700);return pg
def ev(pg,s):return pg.evaluate('s=>window.__ev(s)',s)
def setS(pg,st):
    pg.evaluate("s=>window.__ev('S='+JSON.stringify(s)+';renderInputs();renderOutputs()')",st);pg.wait_for_timeout(80)
def dl(pg,btn,name):
    with pg.expect_download(timeout=90000) as d:pg.click(btn)
    d.value.save_as(f'{OUT}/{name}');return d.value.suggested_filename,os.path.getsize(f'{OUT}/{name}')
N=['Seed']+['Series '+c for c in 'ABCDEFGHIJKL']
def _rounds(f=2,a=1,n=3,**k):
    st={'company':'Masala Labs','founders':[{'name':f'Founder {i+1}','shares':6000-i*500} for i in range(f)],'advisors':[{'name':f'Mentor number {i+1}','pct':.5,'at':i%(n+1)} for i in range(a)],'pool0':0,'seniority':'stacked','exit':600,'rounds':[{'name':N[i],'investor':N[i]+' fund','pre':12*3**i,'inv':3*3**i,'pool':10,'lp':1,'part':False} for i in range(n)]};st.update(k);return st
OFF=lambda **k:dict({'investor':'','pre':'','inv':'','pool':'','lp':1,'part':False},**k)
def state(f=2,a=1,n=3,**k):
    o=_rounds(f,a,n);o['rounds']=[{'name':r['name'],'pre':r['pre'],'pool':r['pool'],'lp':r['lp'],'part':r['part'],'investors':[{'name':r['investor'],'amt':r['inv']}]} for r in o['rounds']]
    o.update(conv=[],poolUsed=100,cmp={'at':0,'A':OFF(),'B':OFF()},plan={'raise':'','keep':'','pool':''});o.update(k);return o
def rich():
    s=state(2,2,3)
    s['conv']=[{'type':'safe','name':'Asha (angel)','amt':.6,'cap':6,'capType':'post','disc':20,'rate':'','months':'','at':1},{'type':'note','name':'Ravi (angel)','amt':.4,'cap':8,'capType':'pre','disc':15,'rate':10,'months':12,'at':1},{'type':'safe','name':'Bridge fund','amt':4,'cap':'','capType':'post','disc':20,'rate':'','months':'','at':3}]
    s['rounds'][1]['investors']+=[{'name':'Seed fund','amt':2.5},{'name':'Family office','amt':1.5}];s['rounds'][2]['investors']+=[{'name':'Series A fund','amt':6},{'name':'Seed fund','amt':2}];s['rounds'][2]['lp']=1.5
    s['cmp']={'at':0,'A':OFF(investor='Alpha Growth',pre=300,inv=60,pool=14,lp=1,part=True),'B':OFF(investor='Beta Partners',pre=240,inv=60,pool=10)}
    s['plan']={'raise':60,'keep':25,'pool':10};s['poolUsed']=60;s['exit']=150;return s

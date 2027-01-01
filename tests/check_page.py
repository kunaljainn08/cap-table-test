"""Uses the page the way a person does, and checks what it says back."""
from helpers import *
def run(B):
    bad=[];ok=[0]
    def want(what,got,exp):
        if callable(got):pg.wait_for_timeout(190);got=got()
        if got==exp or (callable(exp) and exp(got)):ok[0]+=1
        else:bad.append(f'{what}: {got!r}'+('' if callable(exp) else f', wanted {exp!r}'))
    pg=B.page();K=lambda:pg.inner_text('#kpis').replace('\n',' ');W=lambda:pg.wait_for_timeout(190);V=lambda:(W(),pg.inner_text('.verdict p'))[1]
    want('example founders',K(),lambda s:'41.7%' in s);want('example verdict',V(),'Founders get more with Offer B if the company is sold for less than ₹1,212 cr. Above that, Offer A pays them more.')
    want('planner',pg.inner_text('.need b'),'₹850 cr');want('still example',ev(pg,'S.isExample'),True)
    # start from nothing
    pg.click('#clear');want('blank verdict',lambda:pg.inner_text('#cmpOut'),lambda s:'Nothing to Compare Yet' in s and 'founder’s shares' in s);want('blank planner',lambda:pg.inner_text('#planOut'),lambda s:'founder’s shares' in s)
    want('blank mini',pg.inner_text('#mini') if pg.is_visible('#mini') else ev(pg,'$("mini").textContent'),lambda s:'shares to start' in s)
    pg.fill('#company','Chai Stack');pg.fill('[data-f="0"][data-k="name"]','Asha');pg.fill('[data-f="0"][data-k="shares"]','7000');pg.fill('[data-f="1"][data-k="shares"]','3000')
    want('title',pg.inner_text('#simTitle'),'Chai Stack');want('founders 100%',K(),lambda s:'100%' in s);want('no error',pg.er,[])
    # two offers with no round yet: the next round is Seed
    want('first round name',pg.inner_text('#cmpAt option:checked'),'Seed, your first round')
    for k,(pre,inv,pool) in {'A':(20,5,15),'B':(16,4,8)}.items():
        pg.fill(f'[data-o="{k}"][data-k="pre"]',str(pre));pg.fill(f'[data-o="{k}"][data-k="inv"]',str(inv));pg.fill(f'[data-o="{k}"][data-k="pool"]',str(pool))
    want('verdict first round',V(),lambda s:len(s)>20);pg.select_option('[data-o="A"][data-k="lp"]','2');pg.check('[data-o="A"][data-k="part"]');want('flags',lambda:pg.inner_text('.flags'),lambda s:'Participating' in s and '2x preference' in s)
    want('tag',lambda:pg.inner_text('#cmpTag'),'Your numbers')
    # a SAFE that waits for the next round
    pg.click('#addConv');pg.fill('[data-c="0"][data-k="name"]','Angel One');pg.fill('[data-c="0"][data-k="amt"]','1');pg.fill('[data-c="0"][data-k="cap"]','10')
    want('waiting message',pg.inner_text('#convMsg'),lambda s:'turns into shares in your next round' in s);want('raised',K(),lambda s:'₹1 cr' in s and '1 SAFE' in s)
    want('SAFE is in the offer',ev(pg,'compareOffers(S).A.r.conv.length'),1)
    a=ev(pg,'compareOffers(S).A.M.holders.find(h=>h.name==="Angel One").shares/compareOffers(S).A.M.total');want('SAFE owns something after A',a,lambda x:.05<x<.1)
    # use offer B: it becomes the Seed round and the comparison moves to "in place of"
    pg.click('[data-use="B"]');pg.wait_for_timeout(900);want('round added',pg.input_value('[data-r="0"][data-k="name"]'),'Seed');want('round money',pg.input_value('[data-r="0"][data-v="0"][data-k="amt"]'),'4')
    want('comparison now in place of Seed',pg.inner_text('#cmpAt option:checked'),'Seed, in place of the numbers above');want('same verdict base',V(),lambda s:len(s)>20);want('SAFE converted',pg.inner_text('#convMsg'),'')
    pg.click('[data-tab="rounds"]');want('conversion table',pg.inner_text('#tab-rounds'),lambda s:'How the SAFEs and Notes Converted' in s and 'Angel One' in s and '₹10 cr cap' in s)
    # note: type switch shows interest and months
    pg.click('#addConv');pg.select_option('[data-c="1"][data-k="type"]','note');want('interest field',pg.query_selector('[data-c="1"][data-k="rate"]') is not None,True);want('focus stays on type',pg.evaluate('document.activeElement.dataset.k'),'type')
    pg.fill('[data-c="1"][data-k="amt"]','0.2');want('25 lakh message',pg.inner_text('#convMsg'),lambda s:'₹25 lakh' in s);pg.fill('[data-c="1"][data-k="amt"]','0.5');pg.fill('[data-c="1"][data-k="rate"]','12');pg.fill('[data-c="1"][data-k="months"]','12');pg.fill('[data-c="1"][data-k="disc"]','20')
    want('note interest',ev(pg,'Math.round(compute().conv[1].A*1e6)/1e6'),.56)
    # another investor, and an earlier one again
    pg.click('#addRound');want('next name',pg.input_value('[data-r="1"][data-k="name"]'),'Series A');pg.fill('[data-r="1"][data-k="pre"]','60');pg.fill('[data-r="1"][data-v="0"][data-k="name"]','Big Fund');pg.fill('[data-r="1"][data-v="0"][data-k="amt"]','12');pg.fill('[data-r="1"][data-k="pool"]','10')
    pg.click('[data-addv="1"]');pg.fill('[data-r="1"][data-v="1"][data-k="name"]','angel one ');pg.fill('[data-r="1"][data-v="1"][data-k="amt"]','3')
    want('pro rata line',pg.inner_text('#pr1'),lambda s:'Round total: ₹15 cr' in s and 'already owned' in s);want('one holder for the same name',ev(pg,'compute().holders.filter(h=>/angel one/i.test(h.name)).length'),1)
    want('datalist',pg.evaluate("document.querySelectorAll('#investorNames option').length"),4)
    # exit: unused options
    pg.click('[data-tab="exit"]');pg.fill('#exit','40');a=ev(pg,'sumOut(compute(),waterfall(compute(),40),"founder")');pg.fill('#poolUsed','50');b=ev(pg,'sumOut(compute(),waterfall(compute(),40),"founder")');want('unused options help founders',b>a,True);want('unused message',pg.inner_text('#exitOut'),lambda s:'cancelled' in s and '50% of the pool given out' in s)
    # saved and loaded
    before=ev(pg,'JSON.stringify([compute().holders.map(h=>[h.name,h.shares]),S.cmp,S.plan,S.exit,S.poolUsed])');pg.reload();pg.wait_for_timeout(600);want('same after reload',ev(pg,'JSON.stringify([compute().holders.map(h=>[h.name,h.shares]),S.cmp,S.plan,S.exit,S.poolUsed])'),before)
    # removing the first round moves everything that pointed past it
    pg.select_option('[data-c="1"][data-k="at"]','2');pg.click('#addAdvisor');pg.fill('[data-a="0"][data-k="pct"]','1');pg.select_option('[data-a="0"][data-k="at"]','2');pg.click('[data-rmr="0"]')
    want('after removing Seed',ev(pg,'JSON.stringify([S.rounds.length,S.conv.map(c=>c.at),S.advisors.map(a=>a.at),S.cmp.at])'),'[1,[1,1],[1],1]');want('errors',pg.er,[])
    # an incomplete round stops the sums but not the page
    pg.click('#addRound');want('incomplete message',pg.inner_text('#roundErr'),lambda s:'Enter the pre-money and investment for Series B' in s);pg.select_option('#cmpAt','0');want('offers wait for it',lambda:pg.inner_text('#cmpOut'),lambda s:'Series B' in s)
    # names are text, never code
    pg.fill('[data-r="0"][data-v="0"][data-k="name"]','<img src=x onerror=window.hacked=1>');pg.fill('#company','<b>x</b>');pg.fill('[data-o="A"][data-k="investor"]','"><script>window.hacked=1</script>');pg.select_option('#cmpAt','1')
    for t in ('own','rounds','exit'):pg.click(f'[data-tab="{t}"]')
    pg.wait_for_timeout(200);want('names stay text',pg.evaluate('window.hacked===undefined&&!document.querySelector("#tab-own img,#offers script,#simTitle b")'),True)
    # the chart reads out with mouse and keys
    pg.click('[data-rmr="1"]');W();pg.evaluate("document.querySelector('#cmpChart').scrollIntoView({block:'center'})");b=pg.query_selector('#cmpChart svg').bounding_box();pg.mouse.move(b['x']+b['width']*.5,b['y']+b['height']*.4);pg.wait_for_timeout(80);want('hover',lambda:pg.inner_text('.ctip'),lambda s:'Sold for' in s and 'Offer A' in s and 'Offer B' in s);pg.mouse.move(5,5);pg.wait_for_timeout(80);want('hover ends',pg.is_visible('.ctip'),False)
    W();pg.focus('#cmpChart');x=pg.inner_text('.ctip');pg.keyboard.press('ArrowRight');want('arrow keys',lambda:pg.inner_text('.ctip')!=x,True)
    # planner: impossible and possible
    pg.fill('[data-p="raise"]','10');pg.fill('[data-p="keep"]','99');want('impossible',lambda:pg.inner_text('#planOut'),lambda s:'No valuation gets you there' in s);pg.fill('[data-p="keep"]','40');pg.fill('[data-p="pool"]','10')
    p=ev(pg,'preNeeded(S,10,.4,10).pre');q=ev(pg,f'(()=>{{const M=compute({{...S,rounds:[...S.rounds,{{name:"n",pre:{p},pool:10,lp:1,part:false,investors:[{{name:"zz",amt:10}}]}}]}});return founderShare(M,M.stages[M.stages.length-1])}})()');want('planner is exact',round(q,6),.4)
    W();want('errors at the end',(pg.er,pg.al),([],[]))
    more(B,want)
    return bad,f'{ok[0]} checks'

TABLES="()=>[...document.querySelectorAll('.tabpanel:not([hidden]) .tbl,#offers .tbl')].filter(t=>t.offsetParent&&!t.classList.contains('pin')&&t.scrollWidth>t.clientWidth+1).length"
def more(B,want):
    # asking before clearing
    pg=B.page();pg.fill('#company','Masala Labs');pg.click('#clear');want('asks first',pg.inner_text('#askTitle'),'Clear your numbers?');pg.click('#ask [value=no]');want('keeps',pg.input_value('#company'),'Masala Labs')
    pg.click('#clear');pg.keyboard.press('Escape');pg.wait_for_timeout(60);want('Escape keeps',pg.input_value('#company'),'Masala Labs');pg.click('#reset');pg.click('#askYes');want('back to the example',pg.inner_text('#simTitle'),lambda s:s.startswith('Example'));pg.click('#clear');want('the example needs no question',pg.evaluate("document.querySelector('#ask').open"),False)
    # round names never repeat
    for _ in range(3):pg.click('#addRound')
    pg.click('[data-rmr="0"]');pg.click('#addRound');want('round names',[pg.input_value(f'[data-r="{i}"][data-k="name"]') for i in range(3)],['Series A','Series B','Series C'])
    # limits are said, and a down round is called one
    pg.click('#reset');pg.click('#askYes');pg.fill('[data-a="0"][data-k="pct"]','35');pg.fill('[data-r="2"][data-k="pool"]','70');want('mentor limit',pg.inner_text('#advisorMsg'),lambda s:'20% is used' in s);want('pool limit',pg.inner_text('#roundErr'),lambda s:'60% is used' in s)
    s=state(2,0,3);s['rounds'][2]['pre']=20;s['rounds'][2]['investors'][0]['amt']=5;setS(pg,s);pg.click('[data-tab="own"]');want('down round',pg.inner_text('#tab-own .quip'),lambda t:'down round' in t and 'bigger' not in t)
    # every table that should fit does, and the page never scrolls sideways
    for name,st in (('example',None),('SAFEs and offers',rich()),('five rounds',state(3,2,5))):
        if st:setS(pg,st)
        else:ev(pg,'S=example();renderInputs();renderOutputs()')
        for w in (360,390,768,1024,1366,1920):
            pg.set_viewport_size({'width':w,'height':850});pg.wait_for_timeout(230)
            for t in ('own','rounds','exit'):pg.click(f'[data-tab="{t}"]');want(f'{name} at {w}px, {t}: tables that do not fit',pg.evaluate(TABLES),0)
            want(f'{name} at {w}px: page width',pg.evaluate('document.documentElement.scrollWidth'),lambda x,w=w:x<=w)
    pg.set_viewport_size({'width':390,'height':844});pg.evaluate("document.querySelector('[data-r=\"1\"][data-k=\"pre\"]').scrollIntoView({block:'center'})");pg.wait_for_timeout(200);want('the bar stays in view on a phone',pg.evaluate("(()=>{const r=document.querySelector('#mini').getBoundingClientRect();return r.top>=0&&r.top<90&&r.height<50})()"),True)
    want('no errors',(pg.er,pg.al),([],[]))
    # a damaged or blocked copy never breaks the page
    for x in ('{"founders":5}','not json','{"founders":[null,{"name":{"a":1},"shares":"x<img src=x onerror=alert(1)>"}],"rounds":[{"name":"<b>A</b>","pre":"5","inv":5}],"advisors":"x","cmp":7}','null','[]','{"founders":[],"rounds":[{"investors":"no"}],"conv":[{"at":99}],"cmp":{"at":-4,"A":null}}'):
        pg.evaluate("v=>localStorage.setItem('capview-numbers-v1',v)",x);pg.reload();pg.wait_for_timeout(350);want('damaged copy '+x[:20],(pg.er,pg.al,len(pg.inner_text('#kpis'))>20),([],[],True))
    p2=B.page(raw=True);p2.add_init_script("Object.defineProperty(window,'localStorage',{get(){throw new Error('blocked')}})");p2.reload();p2.wait_for_timeout(400);p2.fill('#company','X');want('blocked storage',(p2.inner_text('#saveNote')[:35],p2.er),lambda t:t[0].startswith('This browser') and not t[1])

"""python modes.py          short-term and long-term mode with real stocks, February 2001 to November 2026, and the odds for every length of time
   python modes.py stops    what stop-losses and cashing out early would have done
   python modes.py save     write the odds into ../starter_brain.json for the app
Short-term: once a month, the biggest company in each of the 3 hottest industries plus 2 big winners. 5 equal slots.
Long-term: half the Rider (5 industries plus 5 winners), half the analysts (price clues only here)."""
import bz2,csv,json,os,sys,numpy as np
from paths import p
import getdata
HERE=os.path.dirname(os.path.abspath(__file__));SIDE=.001;DAYS=(0,5,10,15);MODES={'short':(3,2),'rider':(5,5)};LAST='2026-11-19'
ERAS=(('2001-2012','old','2001-01-01','2012-12-31'),('2013-2020','old','2012-12-28','2020-11-05'),('2021-Nov 2026','new','2020-12-28',LAST))
def clean():
    """2018 to 2026 prices, with fixed rules for bad prints, written before any result was computed."""
    root=p('new','us_stock');days=np.array([l.strip() for l in open(os.path.join(root,'calendars','day.txt')) if l.strip()]);T=len(days);mem={r['symbol']:r for r in csv.DictReader(open(os.path.join(HERE,'members_2026.csv')))};names=sorted(n for n in os.listdir(os.path.join(root,'features')) if not n.startswith('.'));key=lambda a:a.lower().replace('.','-').replace('_','-')
    def read(n,f): x=np.fromfile(os.path.join(root,'features',n,f+'.day.bin'),'<f4');v=np.full(T,np.nan);s=int(x[0]);e=min(T,s+len(x)-1);v[s:e]=x[1:1+e-s];return v
    A={f:np.stack([read(n,f) for n in names],1) for f in ('open','high','low','close','volume','factor')};c=A['close'];raw=c/A['factor'];C=c.copy();fixed=0
    for n in range(len(names)):
        g=np.where(np.isfinite(c[:,n]))[0];r=np.zeros(len(g));r[1:]=c[g[1:],n]/c[g[:-1],n]-1;q=np.zeros(len(g));q[1:]=raw[g[1:],n]/raw[g[:-1],n]-1;f=A['factor'][g,n];V=A['volume'][g,n]*f
        for i in range(1,len(g)):
            if abs(f[i]/f[i-1]-1)>1e-4 and abs(r[i])>.12 and abs(r[i])>abs(q[i])+.05: r[i]=q[i];fixed+=1                      # a wrong split or dividend adjustment made a small move look big
            elif abs(r[i])>.4 and V[i]<3*np.nanmedian(V[max(0,i-60):i]): r[i]=0;fixed+=1                                       # a jump over 40% without extra trading
        for i in range(1,len(g)-1):                                                                                             # a jump over 40% that reverses within 3 days
            for k in (1,2,3):
                if abs(r[i])>.4 and i+k<len(g) and abs(np.prod(1+r[i:i+k+1])-1)<.12: r[i]=np.prod(1+r[i:i+k+1])-1;r[i+1:i+k+1]=0;fixed+=1;break
        x=np.cumprod(1+r);C[g,n]=x/x[-1]*c[g[-1],n]
    for f in ('open','high','low'): x=A[f]/c;x[~(np.abs(x-1)<.4)]=1;A[f]=x*C
    spy={r['date']:float(r['SPY']) for r in csv.DictReader(open(p('funds.csv'))) if r['SPY']};k=[key(n) for n in names]
    np.savez(p('new.npz'),days=days,names=np.array(k),o=A['open'],h=A['high'],l=A['low'],c=C,dv=c*A['volume'],inn=np.stack([days>=(mem.get(n,{}).get('joined') or '1900') for n in k],1),spy=np.array([spy.get(d,0.) for d in days]),sec=np.array([mem.get(n,{}).get('sector','') for n in k]));print('new prices cleaned:',fixed,'bad prints fixed')
class Stocks:
    """S&P 500 members on each date. Decide on a closing price, trade at the next day's average price. Companies that left the index are missing from both sets, so compare with random pickers too."""
    def __init__(s,which):
        z=np.load(p('inputs.npz' if which=='old' else 'new.npz'));s.z=z;s.days=z['days'];s.names=[str(x) for x in z['names']];c=z['c'];s.dv=z['dv'];s.inn=z['inn'];T,s.N=c.shape;s.T=T;need=set(s.names);d={}
        if which=='old': s.spc,s.spa=z['spy'][3],z['spy'].mean(0)
        else: s.spc=np.exp(np.cumsum(z['spy']));s.spa=np.r_[s.spc[:1],np.sqrt(s.spc[1:]*s.spc[:-1])]
        for r in csv.DictReader(bz2.open(p('eq.bz2'),'rt',encoding='utf-8')):
            q=(r.get('symbol') or '').lower()
            if q in need and r.get('industry'): d[q]=r['industry']
        lab=[d.get(a,'') for a in s.names];s.lab=sorted(set(lab)-{''});s.ind=np.array([s.lab.index(a) if a else -1 for a in lab]);s.f=c.copy();s.b=(z['o']+z['h']+z['l']+z['c'])/4;s.live=np.isfinite(c);s.mem={}
        for t in range(1,T): q=~np.isfinite(s.f[t]);s.f[t,q]=s.f[t-1,q];q=~np.isfinite(s.b[t]);s.b[t,q]=s.f[t,q]
        x=np.vstack([np.zeros(s.N),np.cumsum(np.nan_to_num(s.dv),0)]);n=np.vstack([np.zeros(s.N),np.cumsum(np.isfinite(s.dv),0)]);a=np.arange(62,T);s.size=np.full((T,s.N),np.nan)
        with np.errstate(all='ignore'): s.size[a]=(x[a+1]-x[a-62])/(n[a+1]-n[a-62])              # dollars traded a day over 63 days
    def months(s,a,b,late=0): k=np.array([d[:7] for d in s.days]);e=np.where(k[1:]!=k[:-1])[0]+late;d=s.days[np.minimum(e,s.T-1)];return e[(e>=273)&(d>=a)&(d<=b)&(e+1<s.T)]
    def lists(s,t):              # the biggest company of each hot industry, hottest first, and the strongest 10% of stocks, biggest first
        if t not in s.mem:
            ok=s.inn[t]&s.live[t]&s.live[t-252]&np.isfinite(s.size[t]);r=s.f[t]/s.f[t-252]-1;r11=s.f[t-21]/s.f[t-252]-1;then=s.size[t-252];heat={}
            for i in range(len(s.lab)):
                q=np.where(ok&(s.ind==i)&np.isfinite(then))[0]
                if len(q)>=3: heat[i]=np.average(r[q],weights=then[q])
            big=lambda q:q[np.argsort(-s.size[t][q],kind='stable')];q=np.where(ok)[0];s.mem[t]=([int(big(np.where(ok&(s.ind==i))[0])[0]) for i in sorted(heat,key=heat.get,reverse=True)[:8]],[int(x) for x in big(q[r11[q]>=np.quantile(r11[q],.9)])[:16]])
        return s.mem[t]
    def picks(s,t,hot,win): a,b=s.lists(t);return a[:hot]+[x for x in b if x not in a[:hot]][:win]
    def wait(s,t): return s.spc[t]<s.spc[max(0,t-504)]                                             # the fund is lower than 24 months ago
    def run(s,w,hot,win,side=SIDE,stop=None,take=None):
        out=[];h={};first=True;s.tickets=0
        for t,u in zip(w[:-1],w[1:]):
            new={'F':1.} if s.wait(t) else {i:1/(hot+win) for i in s.picks(t,hot,win)};turn=1 if first else sum(abs(new.get(i,0)-h.get(i,0)) for i in set(new)|set(h));s.tickets+=len((set(new)^set(h))-{'F'});h={};first=False
            for i,x in new.items():
                if i=='F': h['F']=h.get('F',0)+x*s.spa[u+1]/s.spa[t+1];continue
                path=s.f[t+1:u,i]/s.b[t+1,i];j=np.where((path<=1-(stop or 9))|(path>=1+(take or 9e9)))[0]
                if len(j): k=t+2+j[0];h['F']=h.get('F',0)+x*float(s.b[k,i]/s.b[t+1,i])*(1-2*side)*s.spa[u+1]/s.spa[k]     # sold early, waits in the fund
                else: h[i]=x*float(np.nan_to_num(s.b[u+1,i]/s.b[t+1,i],nan=1.))
            v=sum(h.values());out.append(v-1-side*turn);h={i:x/v for i,x in h.items()}
        s.tickets/=len(w)-1;return np.array(out)
    def fund(s,w): return s.spa[w[1:]+1]/s.spa[w[:-1]+1]-1
    def random(s,w,n,P=2000,seed=3):
        rng=np.random.default_rng(seed);R=np.ones(P)
        for g,(t,u) in enumerate(zip(w[:-1],w[1:])):
            if g%12==0: q=np.where(s.inn[t]&s.live[t]&s.live[t-252])[0];pk=q[np.argsort(rng.random((P,len(q))),1)[:,:n]]
            R*=1+np.nan_to_num(s.b[u+1]/s.b[t+1]-1)[pk].mean(1)
        return R
def drop(x): c=np.r_[1,np.cumprod(1+x)];return 100*(1-c/np.maximum.accumulate(c)).max()
def analysts(S):
    """Daily value of the analysts' practice account on both price sets, price clues only."""
    import run,signals as g,learn
    from engine import Market,cfg
    z,b,A,_,_=run.load();F=g.forward(z,b,run.H);s,T,*_=learn.learn(A,b,F);old=Market(z,b).run(s,T,cfg())[0];n=S['new'];q=n.z;e=int(np.searchsorted(n.days,LAST))+2;c=q['c'][:e];L=sorted(set(q['sec']));vx={r['DATE']:float(r['CLOSE']) for r in csv.DictReader(open(p('vix.csv')))}
    z=dict(o=q['o'][:e],h=q['h'][:e],l=q['l'][:e],c=c,v=q['dv'][:e]/c,raw=c,dv=q['dv'][:e],inn=q['inn'][:e]&np.isfinite(c),sec=np.array([L.index(x) for x in q['sec']]),spy=np.stack([2*n.spa-n.spc,n.spa,n.spa,n.spc])[:,:e],days=q['days'][:e],vix=np.array([vx.get(d,np.nan) for d in q['days'][:e]]))
    b=g.build(z);A=g.analysts(b['S']);F=g.forward(z,b,run.H);k=int(np.where(z['days'][b['W']]>='2020-12-28')[0][0]);s,T,*_=learn.learn(A,b,F,votes0=(18,0,0));return dict(old=(old,0),new=(Market(z,b).run(s,T,cfg(),k)[0],int(b['W'][k])))
def joined(S,V,mode,late):
    D=[]
    for which,a,b in (('old','2001-01-01','2020-11-05'),('new','2020-10-28',LAST)):
        s=S[which];w=s.months(a,b,late);f=s.fund(w);x=s.run(w,*MODES['short' if mode=='short' else 'rider'])
        if mode=='long': v,lo=V[which];x=(x+np.array([v[u+1]/v[t+1]-1 if t>=lo and v[t+1]>0 else y for t,u,y in zip(w[:-1],w[1:],f)]))/2
        D.append((s.days[w[:-1]+1],x,f))
    d,x,f=(np.concatenate(q) for q in zip(*D));k=np.r_[True,d[1:]>d[:-1]];return x[k],f[k]
def odds(S,V):
    out={}
    for mode in ('short','long'):
        P=[joined(S,V,mode,k) for k in DAYS];out[mode]={};print(f'\n{mode}-term mode, February 2001 to November 2026. $20,000 became',', '.join(f'${20000*np.prod(1+x):,.0f}' for x,_ in P),'(4 start days). Fund:',', '.join(f'${20000*np.prod(1+f):,.0f}' for _,f in P),f'| worst drop {max(drop(x) for x,_ in P):.0f}%, fund {max(drop(f) for _,f in P):.0f}%')
        for lab,L in (('1 month',1),('3 months',3),('6 months',6),('1 year',12),('3 years',36),('5 years',60),('10 years',120)):
            g=lambda q:np.concatenate([np.expm1((c:=np.r_[0,np.cumsum(np.log1p(x))])[L:]-c[:-L]) for x in q])*100;a,b=g([x for x,_ in P]),g([f for _,f in P]);r=dict(beats_fund=int(round(100*(a>b).mean())),loses_money=int(round(100*(a<0).mean())),fund_loses_money=int(round(100*(b<0).mean())),average=round(float(a.mean()),1),fund_average=round(float(b.mean()),1),bad_case=int(round(np.quantile(a,.05))),fund_bad_case=int(round(np.quantile(b,.05))),good_case=int(round(np.quantile(a,.95))),fund_good_case=int(round(np.quantile(b,.95))));out[mode][lab]=r;print(f"  {lab:<9} beats the fund {r['beats_fund']}% | loses money {r['loses_money']}% (fund {r['fund_loses_money']}%) | average {r['average']:+}% (fund {r['fund_average']:+}%) | 1 in 20 is worse than {r['bad_case']:+}% (fund {r['fund_bad_case']:+}%) | 1 in 20 is better than {r['good_case']:+}% (fund {r['fund_good_case']:+}%)")
    return out
def main():
    getdata.main()
    if not os.path.exists(p('inputs.npz')): import prep;prep.main()
    if not os.path.exists(p('new.npz')): clean()
    S={k:Stocks(k) for k in ('old','new')}
    if 'stops' in sys.argv:
        for lab,kw in (('nothing',{}),('sell at -10%',dict(stop=.10)),('sell at -15%',dict(stop=.15)),('sell at -20%',dict(stop=.20)),('cash out at +10%',dict(take=.10)),('cash out at +20%',dict(take=.20))): print(f'  short-term mode, {lab:<17}',' | '.join(f"{e}: {np.exp(np.mean([np.log(np.prod(1+S[k].run(w,3,2,**kw))/np.prod(1+S[k].fund(w))) for d in DAYS for w in [S[k].months(a,b,d)]])):.2f} times the fund" for e,k,a,b in ERAS))
        return
    print("\nMoney compared with the S&P 500 fund's (1.00 = same), 4 start days")
    for lab,(h,n) in (('short-term: 3 industries + 2 winners',(3,2)),('the Rider: 5 + 5',(5,5))):
        for e,k,a,b in ERAS:
            m,q,t,dr=[],[],[],[]
            for d in DAYS: s=S[k];w=s.months(a,b,d);x=np.prod(1+s.run(w,h,n));f=np.prod(1+s.fund(w));R=s.random(w,h+n,seed=d);m.append(x/f);q.append(100*(R<x).mean());t.append(np.median(R)/f)
            print(f"  {lab:<38}{e:<14} {np.exp(np.mean(np.log(m))):.2f} (from {min(m):.2f} to {max(m):.2f}) | beats {min(q):.0f}% to {max(q):.0f}% of random pickers | typical random {np.mean(t):.2f} | {S[k].tickets:.0f} tickets a month")
    o=odds(S,analysts(S))
    if 'save' in sys.argv: f=os.path.join(HERE,'..','starter_brain.json');b=json.load(open(f));b['odds_by_time']=dict(source='past-data test with real S&P 500 stocks, February 2001 to November 2026, four start days a month, in percent. Companies that left the index are missing',**o);json.dump(b,open(f,'w'),indent=2)
if __name__=='__main__': main()

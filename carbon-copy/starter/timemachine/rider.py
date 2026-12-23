"""python rider.py          ride the winners: 81 years on big groups of stocks (dead companies included), then 20 years with 10 real stocks
   python rider.py groups   only the first part, which needs under 1 MB of downloads
   The rule: once a month, half the money goes to the 5 industries that rose most over 12 months, half to the strongest 10% of stocks.
   If the market is lower than it was 24 months ago, wait in the S&P 500 fund, because beaten-down stocks bounce the most after a crash."""
import bz2,csv,itertools,sys,numpy as np
from paths import p
from cleandata import table,A
F3='https://raw.githubusercontent.com/FuZhiyu/superRA/HEAD/superRA/showcase-analysis/data/raw/{}.csv'
START=20000;SIDE=.001;WAIT=24            # pretend dollars; cost of each buy or sell; months to look back before riding
def lead(x,m):                   # yearly lead over the market in points, t-value, and final money
    a,b=np.log1p(x),np.log1p(m);e=a-b;y=len(e)/12;return 100*(np.exp(a.sum()/y)-np.exp(b.sum()/y)),e.mean()/e.std(ddof=1)*np.sqrt(len(e)),START*np.exp(a.sum())
def hottest(R,k,back,side=SIDE):
    """Every month hold the k groups with the best return over the last `back` months. R: months x groups, as fractions."""
    T,N=R.shape;out=np.full(T,np.nan);w=np.zeros(N)
    for t in range(back,T):
        past=R[t-back:t];s=np.where(np.isfinite(past).all(0)&np.isfinite(R[t]),np.nan_to_num(np.log1p(past)).sum(0),-np.inf);new=np.zeros(N);new[np.argsort(-s,kind='stable')[:k]]=1/k
        out[t]=new@np.nan_to_num(R[t])-side*np.abs(new-w).sum();w=new*(1+np.nan_to_num(R[t]));w/=w.sum()
    return out
def groups(side=SIDE,quiet=False):
    d,ind=table('49_Industry_Portfolios',A);dw,win=table('10_Portfolios_Prior_12_2',A);d3,f3=table('F-F_Research_Data_Factors',F3);d5,f5=table('F-F_Research_Data_5_Factors_2x3',A)
    M=dict(zip(d3,(f3[:,0]+f3[:,3])/100));M.update(zip(d5,(f5[:,0]+f5[:,5])/100));top=dict(zip(dw,win[:,9]/100-side));tenth=dict(zip(dw,win/100));R=ind/100;mk=np.array([M.get(q,np.nan) for q in d]);W=np.array([top.get(q,np.nan) for q in d]);menu={}
    for k,back in itertools.product((1,2,3,4,5,7,10),(3,6,9,12,18,24)): h=hottest(R,k,back,side);menu['hot',k,back]=h;menu['half',k,back]=(h+W)/2
    menu['winners',]=W;c=np.r_[0,np.cumsum(np.log1p(np.nan_to_num(mk)))];wait=np.array([t>=WAIT and c[t]<c[t-WAIT] for t in range(len(d))]);swap=np.r_[0,wait[1:]!=wait[:-1]]*2*side
    for n in menu: menu[n]=np.where(wait,mk,menu[n])-swap
    names=list(menu);Q=np.array([menu[n] for n in names]).T;E=np.log1p(Q)-np.log1p(mk)[:,None];self_taught=np.full(len(d),np.nan)
    for t in np.where(d>=194501)[0]:                   # every January, pick the 10 steadiest recipes using only the years before
        if d[t]%100==1: x=E[:t][d[:t]>=192801];z=x.mean(0)/x.std(0,ddof=1);best=np.argsort(-z,kind='stable')[:10]
        self_taught[t]=Q[t,best].mean()
    if quiet: return d,mk,self_taught,menu
    rng=np.random.default_rng(7);P=5000;rnd=np.zeros((len(d),P))                      # random pickers: half a random tenth of all stocks, half 5 random industries, new ones each January, no costs
    for t in np.where(d>=194501)[0]:
        if d[t]%100==1: good=np.where(np.isfinite(R[t]))[0];pk=good[np.argsort(rng.random((P,len(good))),1)[:,:5]];q=rng.integers(0,10,P)
        rnd[t]=(np.nan_to_num(R[t])[pk].mean(1)+tenth[d[t]][q])/2
    print('RIDING WINNERS IN BIG GROUPS OF STOCKS, dead companies included. Rules picked every January from the past only.')
    for lo,hi in ((194501,196306),(196307,201212),(201301,d[-1]),(194501,d[-1]),(200807,d[-1])):
        o=(d>=lo)&(d<=hi)&np.isfinite(mk);G=START*np.prod(1+rnd[o],0);a,b=lead(self_taught[o],mk[o]),lead(menu['half',5,12][o],mk[o]);print(f"  {lo} to {d[o][-1]}: self-taught ${a[2]:,.0f} ({a[0]:+.1f} points a year, t {a[1]:+.1f}, beats {100*(G<a[2]).mean():.1f}% of random) | the rule above ${b[2]:,.0f} ({b[0]:+.1f}, t {b[1]:+.1f}, beats {100*(G<b[2]).mean():.1f}%) | market ${START*np.prod(1+mk[o]):,.0f} | typical random ${np.median(G):,.0f}")
    o=(d>=194501)&np.isfinite(mk);c=np.cumsum(np.log1p(self_taught[o])-np.log1p(mk[o]));print(f"  furthest behind the market from its best point: {100*(1-np.exp((c-np.maximum.accumulate(np.r_[0,c])[1:]).min())):.0f}%")
    return d,mk,self_taught,menu
class Stocks:
    """S&P 500 members as they were on each date, 2001 to November 2020. Most companies that died are missing, so compare with random pickers too."""
    def __init__(s,late=0):
        z=np.load(p('inputs.npz'));s.days,s.names,c,s.dv,s.inn=z['days'],[str(x) for x in z['names']],z['c'],z['dv'],z['inn'];T,s.N=c.shape;need=set(s.names);ind={}
        for r in csv.DictReader(bz2.open(p('eq.bz2'),'rt',encoding='utf-8')):
            q=(r.get('symbol') or '').lower()
            if q in need and r.get('industry'): ind[q]=r['industry']
        s.labels=sorted(set(ind.values()));s.ind=np.array([s.labels.index(ind[a]) if a in ind else -1 for a in s.names]);f=c.copy();avg=(z['o']+z['h']+z['l']+z['c'])/4;b=avg.copy()
        for t in range(1,T): q=~np.isfinite(f[t]);f[t,q]=f[t-1,q];q=~np.isfinite(b[t]);b[t,q]=f[t,q]
        s.f,s.live=f,np.isfinite(c);last=np.array([a[:7]!=n[:7] for a,n in zip(s.days[:-1],s.days[1:])]);e=np.where(last)[0]+late;s.when=e[(e>=273)&(s.days[np.minimum(e,T-1)]>='2001-01-01')&(e+1<T)]
        w=s.when;s.ret=b[w[1:]+1]/b[w[:-1]+1]-1;s.spy=z['spy'][3];sp=z['spy'].mean(0);s.fund=sp[w[1:]+1]/sp[w[:-1]+1]-1;s.year=np.array([int(s.days[t+1][:4]) for t in w[:-1]])
    def picks(s,t,hot=5,win=5):
        """Decided with prices up to the close of day t. Bought at the average price of day t+1."""
        ok=s.inn[t]&s.live[t]&s.live[t-252];size=lambda a:np.nanmean(np.where(s.live[a-62:a+1],s.dv[a-62:a+1],np.nan),0);now,then=size(t),size(t-252);r12=s.f[t]/s.f[t-252]-1;r11=s.f[t-21]/s.f[t-252]-1;heat={}
        for i in range(len(s.labels)):
            q=np.where(ok&(s.ind==i)&np.isfinite(then))[0]
            if len(q)>=3: heat[i]=np.average(r12[q],weights=then[q])
        big=lambda q:q[np.argsort(-now[q],kind='stable')];a=[int(big(np.where(ok&(s.ind==i))[0])[0]) for i in sorted(heat,key=heat.get,reverse=True)[:hot]];q=np.where(ok)[0];q=q[r11[q]>=np.quantile(r11[q],.9)];return a,[int(x) for x in big(q) if x not in a][:win]
    def run(s,hot=5,win=5,side=SIDE):
        out=[];w=np.zeros(s.N);tickets=[]
        for g,t in enumerate(s.when[:-1]):
            a,b=s.picks(t,hot,win);new=np.zeros(s.N);new[a+b]=1/len(a+b);r=np.nan_to_num(s.ret[g]);tickets.append(int(((new>0)!=(w>0)).sum()));out.append(new@r-side*np.abs(new-w).sum());w=new*(1+r);w/=w.sum()
        s.tickets=np.mean(tickets[1:]);x=np.array(out);wait=np.array([s.spy[t]<s.spy[max(0,t-21*WAIT)] for t in s.when[:-1]]);return np.where(wait,s.fund,x)-np.r_[0,wait[1:]!=wait[:-1]]*2*side
    def random(s,n=10,P=3000,seed=3):
        rng=np.random.default_rng(seed);R=np.zeros((len(s.ret),P))
        for g,t in enumerate(s.when[:-1]):
            if g%12==0: q=np.where(s.inn[t]&s.live[t]&s.live[t-252])[0];pk=q[np.argsort(rng.random((P,len(q))),1)[:,:n]]
            R[g]=np.nan_to_num(s.ret[g])[pk].mean(1)
        return R
def main():
    groups()
    if 'groups' in sys.argv: return
    print('\nWITH 10 REAL STOCKS, monthly, bought the day after deciding')
    for late in (0,5,10,15):
        s=Stocks(late);x=s.run();R=s.random();tx=f'  deciding {late:>2} trading days after the month ends:'
        for lab,o in (('2001-2012',s.year<=2012),('2013-2020',s.year>=2013),('all',s.year>0)): a=lead(x[o],s.fund[o]);G=START*np.prod(1+R[o],0);tx+=f" {lab} ${a[2]:,.0f} vs fund ${START*np.prod(1+s.fund[o]):,.0f}, typical random ${np.median(G):,.0f}, beats {100*(G<a[2]).mean():.0f}% |"
        print(tx,f'{s.tickets:.0f} tickets a month')
    s=Stocks();a,b=s.picks(s.when[-1]);print('  example, decided',s.days[s.when[-1]],'hot industries:',[s.names[i] for i in a],'winners:',[s.names[i] for i in b])
if __name__=='__main__': main()

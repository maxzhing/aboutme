"""python run.py all       download the data, prove nothing can peek, then run the blind test and both sealed exams
   python run.py train     refit the price brain on all of the past and write ../starter_brain.json (do this after the exams, never before)
   Add --quick to use 100 random pickers in place of 1,000."""
import sys,os,csv,gzip,json,numpy as np
import getdata,prep,signals as g,clues,learn,train as tr,rider
from engine import Market,cfg
from paths import p
H=63;COVER=dict(zip(range(2001,2021),(.69,.70,.70,.72,.72,.73,.74,.76,.76,.77,.78,.83,.85,.86,.89,.93,.96,.97,.98,1.)))   # share of the real S&P 500 that has prices here
def scramble(z,cut,keys,rng):
    q={k:(v.copy() if isinstance(v,np.ndarray) else v) for k,v in z.items()}
    for f in keys: q[f][cut+1:]=q[f][cut+1:]*rng.uniform(.5,2,q[f][cut+1:].shape)
    q['spy'][:,cut+1:]*=rng.uniform(.5,2,q['spy'][:,cut+1:].shape);return q
def monkeys(m,ok,T,k0,n,e):
    phi=.5**(5/60);out=[]
    for s in range(n):
        r=np.random.default_rng(s);x=r.normal(size=m.N);M=np.full(ok.shape,np.nan)
        for k in range(k0,len(ok)): x=phi*x+np.sqrt(1-phi**2)*r.normal(size=m.N);M[k]=g.std(np.where(ok[k],x,np.nan))
        out.append(m.run(M,T,cfg(),k0)[0][e])
    return np.array(out)
def trust_from(S,F,vol,ok,W,k0,mu=.02,tau=.03):
    iS=np.array([g.ic(S[k],F[k]/vol[k],ok[k]) if k>=k0 else np.nan for k in range(len(W))]);T=np.full(len(W),mu);t=mu;p0=1/tau**2
    for k in range(k0,len(W)):
        if (k-k0)%4==0:
            x=iS[k0:k][W[k0:k]+H<=W[k]];x=x[np.isfinite(x)]
            if len(x)>1: q=len(x)*5/H/max(x.std(),.10)**2;t=(mu*p0+x.mean()*q)/(p0+q)
        T[k]=t
    return T
def load():
    getdata.main()
    if not os.path.exists(p('inputs.npz')): prep.main()
    z=dict(np.load(p('inputs.npz')));b=g.build(z);cn,X2=clues.more(z,b);return z,b,g.analysts(b['S']),b['names']+cn,np.concatenate([b['S'],X2])
def year_weight(y): return np.array([max(0,(COVER[q]-.6)/.4) for q in y])      # early years count less: more dead companies are missing
def fit(X,Y,ok,wt,al=2e4):
    G=np.zeros((len(X),len(X)));v=np.zeros(len(X));n=0
    for k in range(len(Y)):
        M=ok[k]&np.isfinite(Y[k])
        if M.any(): a=np.nan_to_num(X[:,k][:,M]).astype(float);G+=wt[k]*a@a.T;v+=wt[k]*a@Y[k,M];n+=int(M.sum())
    return np.linalg.solve(G+al*np.eye(len(X)),v),n
def second_exam(z,X,names,Y,ok,wt):
    """1,455 Nasdaq stocks, closing prices only. The trained recipe is fixed by fit() before this data is opened."""
    use=[i for i,q in enumerate(names) if q not in ('illiq','candle','trade_up','overnight','intraday','bigday','leaders','sector_mom')];w,_=fit(X[use],Y,ok,wt)
    rd=list(csv.reader(gzip.open(p('nasdaq.csv.gz'),'rt')));d=np.array([r[0][:10] for r in rd[1:]]);P=np.array([[float(x) if x else np.nan for x in r[1:]] for r in rd[1:]]);T,N=P.shape;R=np.zeros_like(P);R[1:]=P[1:]/P[:-1]-1;R=np.where(np.abs(R)>1.5,0,R);P=P[0]*np.cumprod(1+R,0);mk=np.cumprod(1+np.nan_to_num(np.nanmean(R,1)))
    q=dict(o=P,h=P,l=P,c=P,v=np.ones_like(P),raw=np.full_like(P,100.),dv=np.ones_like(P),inn=np.isfinite(P),sec=np.full(N,-1),spy=np.stack([mk]*4),days=d,vix=np.full(T,15.));b=g.build(q);b['ok']&=np.stack([R[t-62:t+1].std(0)*np.sqrt(252) for t in b['W']])<.80
    A=g.analysts(b['S']);XX=np.concatenate([b['S'],clues.more(q,b)[1]]);F=g.forward(q,b,H);W=b['W'];nw=len(W);su=np.stack([g.std(np.where(b['ok'][k],20*np.nan_to_num(A[0,k])+6*np.nan_to_num(A[1,k]),np.nan)) for k in range(nw)]);st=np.stack([g.std(np.where(b['ok'][k],np.nan_to_num(XX[use][:,k]).T@w,np.nan)) for k in range(nw)])
    ks=[k for k in range(nw) if d[W[k]]>='2021' and W[k]+H<T];print(f"\nSECOND EXAM {d[W[ks[0]]]} to {d[-1]}, stocks and years never used before")
    for lab,S in (('untrained votes',su),('trained',st)): c=tr.score(S,F,b['vol'],b['ok'],ks,H);print(f"  {lab:<28} score {c[0]:+.4f} (t {c[2]:+.2f})")
def train_final():
    z,b,A,names,X=load();W,ok,vol=b['W'],b['ok'],b['vol'];y=np.array([int(z['days'][t][:4]) for t in W]);wt=year_weight(y);odds={}
    for h in (21,63,252):
        F=g.forward(z,b,h);k=np.where(y>=2013)[0];q=(F[k]/(vol[k]*np.sqrt(h/252)))[ok[k]&np.isfinite(F[k])];u,d=float((q>.5).mean()),float((q<-.5).mean());odds[str(h)]=dict(buy=round(u,3),hold=round(1-u-d,3),sell=round(d,3))
    F=g.forward(z,b,H);iA=learn.learn(A,b,F,freeze=True)[3];start=dict(trend=20,growth=18,quality=17,value=12,owners=10,ripple=6,stability=6,news=6,boom=3,crowd=1,candles=1);guess={a:.07*v/100 for a,v in start.items()};seen={}
    for a,i in (('trend',0),('stability',1),('candles',2)):
        f=np.isfinite(iA[i]);w=wt[f];m=float((w*iA[i][f]).sum()/w.sum());sd=float(iA[i][f].std());n=.5*w.sum()*5/H;p0=1/.03**2;p1=n/max(sd,.10)**2;guess[a]=(guess[a]*p0+m*p1)/(p0+p1);seen[a]=dict(average_ic=round(m,4),swing=round(sd,3),separate_quarters=round(float(n),1))
    pos={a:max(v,0) for a,v in guess.items()};t=sum(pos.values());ex={a:100*v/t for a,v in pos.items()};votes={a:int(v) for a,v in ex.items()}
    for a in sorted(ex,key=lambda a:ex[a]-votes[a],reverse=True)[:100-sum(votes.values())]: votes[a]+=1      # round so they add to 100
    ix=[i for i,q in enumerate(names) if q!='illiq'];w,n=fit(X[ix],tr.target(F,vol,ok,H),ok,wt);out=dict(made_from=f"{n:,} stock-weeks, {z['days'][W[0]]} to {z['days'][-1]}, S&P 500 members as they were on each date",votes=votes,learned_from=seen,votes_note='Only trend, stability and candles have been tested on real prices. The others are still starting guesses.',normal_odds=odds,trust=dict(prior_mean=.02,prior_sd=.03),challenger=dict(role='shadow only: it scored below the simple votes on 2021-2023 data neither had seen',kind='ridge on z-scored clues from signals.py and clues.py, order as listed',weights={names[i]:round(float(v),5) for i,v in zip(ix,w)}))
    f=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','starter_brain.json')
    if os.path.exists(f):
        old=json.load(open(f))
        if 'edge_over_random_picker' in old.get('learned_from',{}): out.update({k:old[k] for k in ('votes','learned_from','votes_note','rider','short_term','sealed_exam','odds_by_time') if k in old})      # votes from cleandata.py are better, because that data keeps the dead companies
    json.dump(out,open(f,'w'),indent=2);print(json.dumps(out,indent=2)[:1500])
def main():
    if 'train' in sys.argv: return train_final()
    n=100 if '--quick' in sys.argv else 1000
    z,b,A,names,X=load();X2=X[len(b['names']):];W,ok,vol,days=b['W'],b['ok'],b['vol'],z['days'];y=np.array([int(days[t][:4]) for t in W]);rng=np.random.default_rng(0)
    for cut in (1500,3600):
        z2=scramble(z,cut,('o','h','l','c','v','dv','raw'),rng);b2=g.build(z2);k=W<=cut;assert np.array_equal(b['S'][:,k],b2['S'][:,k],equal_nan=True) and np.array_equal(X2[:,k],clues.more(z2,b2)[1][:,k],equal_nan=True),'A clue can see the future'
    print('no peeking: passed');F=g.forward(z,b,H);m=Market(z,b);t0,e=W[0],m.T-1
    V,_=m.run(np.zeros(ok.shape),np.full(len(W),.02),cfg(econ=0));assert abs(V[-1]/20000-m.sC[-1]/m.sC[t0])<1e-6;print('no picks equals the S&P 500 fund: passed')
    S,T,VP,iA,iS=learn.learn(A,b,F);V,s=m.run(S,T,cfg());R=monkeys(m,ok,T,0,n,e);fund=20000*m.sC[e]/m.sC[t0]
    print(f"\nBLIND TEST {days[t0]} to {days[e]}, price clues only\n  $20,000 became: machine ${V[e]:,.0f} | S&P 500 fund ${fund:,.0f} | typical random picker ${np.median(R):,.0f}\n  the machine beat {100*(R<V[e]).mean():.0f}% of random pickers. Random pickers that beat the fund: {100*(R>fund).mean():.0f}% (dead companies are missing, so everyone looks good)")
    r=rider.Stocks();x=r.run();w=r.when;half=(x+V[w[1:]+1]/V[w[:-1]+1]-1)/2
    for lab,o in ((f'{days[w[0]+1]} to {days[w[-1]+1]}',r.year>0),('2013 to 2020 only',r.year>=2013)): print(f"  the whole machine, half Rider and half analysts, {lab}: ${20000*np.prod(1+half[o]):,.0f} | S&P 500 fund ${20000*np.prod(1+r.fund[o]):,.0f} | typical random 10 stocks ${np.median(20000*np.prod(1+r.random()[o],0)):,.0f}")
    Y=tr.target(F,vol,ok,H);k0=int(np.where(y==2013)[0][0]);ks=[k for k in range(k0,len(W)) if W[k]+H<m.T];ex={'untrained votes':learn.learn(A,b,F,freeze=True)[0]};fund=20000*m.sC[e]/m.sC[W[k0]]
    for lab,ix in (('trained with the size clue',list(range(len(names)))),('trained without it',[i for i,q in enumerate(names) if q!='illiq'])):
        P,_=tr.walk(X[ix],Y,W,days,ok,range(2005,2021),H,['ridge']);pr=[k for k in range(len(W)) if 2005<=y[k]<=2012 and W[k]+H<=W[k0-1]];print(f"  {lab}: practice years 2005-2012 score {tr.score(P['ridge'],F,vol,ok,pr,H)[0]:+.4f}");ex[lab]=P['ridge']
    print(f"\nSEALED EXAM {days[W[k0]]} to {days[e]}, fund ${fund:,.0f}")
    for lab,S in ex.items():
        T=trust_from(S,F,vol,ok,W,k0);V,s=m.run(S,T,cfg(),k0);R=monkeys(m,ok,T,k0,n,e);sc=tr.score(S,F,vol,ok,ks,H);print(f"  {lab:<28} score {sc[0]:+.4f} (t {sc[2]:+.2f}) | ${V[e]:,.0f} | beat {100*(R<V[e]).mean():.0f}% of random pickers")
    second_exam(z,X,names,Y,ok,year_weight(y))
if __name__=='__main__': main()

"""Fourteen more price and volume clues. Each uses rows up to t only."""
import numpy as np,signals as g
def more(z,b):
    o,h,l,c,v,dv,inn,sec=(z[k] for k in ('o','h','l','c','v','dv','inn','sec'));c=b['c'];R=b['R'];W=b['W'];ok=b['ok'];T,N=c.shape;M=b['M'];days=z['days']
    names=['r1m','r3m','rev3y','season','volchg','trade_up','illiq','skew','overnight','intraday','low52','sector_mom','bigday','leaders'];X=np.full((len(names),len(W),N),np.nan,np.float32)
    with np.errstate(all='ignore'):
        on=np.zeros((T,N));on[1:]=o[1:]/c[:-1]-1;idy=c/o-1;on=np.where(np.abs(on)<.5,on,0);idy=np.where(np.abs(idy)<.5,idy,0)
        ad=dv.copy();cs=np.cumsum(np.nan_to_num(ad),0);mv=lambda t,n:(cs[t]-cs[t-n])/n
        mon=np.array([int(d[5:7]) for d in days]);yr=np.array([int(d[:4]) for d in days])
        me={}
        for t in range(1,T):
            if mon[t]!=mon[t-1]: me[(yr[t-1],mon[t-1])]=t-1
        keys=sorted(me);mr={};
        for i in range(1,len(keys)): mr[keys[i]]=c[me[keys[i]]]/c[me[keys[i-1]]]-1
        for k,t in enumerate(W):
            gd=ok[k];x=[]
            x.append(-(c[t]/c[t-21]-1));x.append(c[t]/c[t-63]-1);x.append(-(c[t-252]/c[t-756]-1) if t>=757 else np.full(N,np.nan))
            tm=t+21;nm=(mon[t]%12)+1;ny=yr[t]+(1 if mon[t]==12 else 0);past=[mr[(ny-q,nm)] for q in range(1,6) if (ny-q,nm) in mr];x.append(np.nanmean(np.stack(past),0) if len(past)>=2 else np.full(N,np.nan))
            s1=R[t-20:t+1].std(0);s12=R[t-251:t+1].std(0);x.append(-s1/s12);x.append(mv(t,21)/mv(t,252));x.append(np.log(np.nanmean(np.abs(R[t-62:t+1])/np.where(dv[t-62:t+1]>0,dv[t-62:t+1],np.nan),0)))
            q=R[t-251:t+1];qq=q-q.mean(0);x.append(-(qq**3).mean(0)/q.std(0)**3);x.append(on[t-20:t+1].sum(0));x.append(-idy[t-20:t+1].sum(0));x.append(-(c[t]/c[t-251:t+1].min(0)-1))
            r6=c[t-21]/c[t-126]-1;sm=np.full(N,np.nan);ld=np.full(N,np.nan);d63=mv(t,63);r5=c[t]/c[t-5]-1
            for s in np.unique(sec[gd]) if gd.any() else []:
                a=gd&(sec==s)
                if s>=0 and a.sum()>=8: sm[a]=r6[a].mean();i=np.where(a)[0];top=i[np.argsort(-d63[i])[:max(2,len(i)//5)]];ld[a]=r5[top].mean()-r5[a]
            x.append(sm)
            e=R[t-62:t+1]-M[t-62:t+1,None];vv=v[t-62:t+1];base=np.nanmean(v[t-251:t+1],0);big=vv>2.5*base;x.append(np.where(big.any(0),(np.where(big,e,0)).sum(0),0));x.append(ld)
            for q,xx in enumerate(x): X[q,k]=(g.zrank(xx,gd,sec) if names[q]!='sector_mom' else g.zrank(xx,gd,np.full(N,-1)))
    return names,X

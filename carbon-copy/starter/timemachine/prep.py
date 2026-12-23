"""Turn the raw files into point-in-time inputs. Broken series are removed by fixed rules, before any result is computed."""
import os,csv,bz2,numpy as np
from paths import p
def main():
    root=p('us');days=np.array([l.strip() for l in open(os.path.join(root,'calendars','day.txt')) if l.strip()]);T=len(days)
    mem=[l.strip().split('\t') for l in open(os.path.join(root,'instruments','sp500.txt'))];key=lambda a:a.lower().replace('.','-')
    have=set(os.listdir(os.path.join(root,'features')));keep=sorted({key(a) for a,_,_ in mem if key(a) in have});N=len(keep)
    def read(n,f):
        x=np.fromfile(os.path.join(root,'features',n,f+'.day.bin'),'<f4');v=np.full(T,np.nan);s=int(x[0]);e=min(T,s+len(x)-1);v[s:e]=x[1:1+e-s];return v
    A={f:np.stack([read(n,f) for n in keep],1) for f in ('open','high','low','close','volume','factor')};S=np.stack([read('spy',f) for f in ('open','high','low','close')])
    sec={}
    for r in csv.DictReader(bz2.open(p('eq.bz2'),'rt',encoding='utf-8')):
        n=(r.get('symbol') or '').lower()
        if n in have and r.get('sector'): sec[n]=r['sector']
    L=sorted(set(sec.values()));inn=np.zeros((T,N),bool);pos={a:i for i,a in enumerate(keep)}
    for a,s0,e0 in mem:
        if key(a) in pos: inn[(days>=s0)&(days<=e0),pos[key(a)]]=True
    c=A['close'];raw=c/A['factor'];dv=c*A['volume'];r=np.zeros_like(c)
    with np.errstate(all='ignore'): r[1:]=c[1:]/c[:-1]-1
    rep=np.zeros(N,int)
    for n in range(N):
        for t in np.where(np.abs(r[1:-1,n])>.4)[0]+1:      # a jump over 40% that reverses the next day is a bad print
            if np.isfinite(r[t+1,n]) and r[t,n]*r[t+1,n]<0 and abs((1+r[t,n])*(1+r[t+1,n])-1)<.12:
                for f in ('open','high','low','close'): A[f][t,n]=c[t-1,n]
                rep[n]+=1
    m=inn&np.isfinite(r);frozen=np.array([(np.abs(r[:,n])<1e-9)[m[:,n]].mean() if m[:,n].sum()>100 else 0 for n in range(N)]);med=np.array([np.nanmedian(dv[m[:,n],n]) if m[:,n].any() else np.nan for n in range(N)])
    bad=(rep>3)|(frozen>.12)|(med<2e6)|np.array([k=='chk' for k in keep]);inn[:,bad]=False      # chk: a fake jump on every dividend date
    for k,d in (('jci','2007-07-02'),('wy','2010-07-20')):  # a spin-off and a giant one-time dividend that the data shows as crashes
        n=keep.index(k);t=int(np.searchsorted(days,d));q=A['close'][t,n]/A['close'][t-1,n]
        for f in ('open','high','low','close'): A[f][:t,n]*=q
    vx={r['DATE']:float(r['CLOSE']) for r in csv.DictReader(open(p('vix.csv')))};vix=np.array([vx.get(d,np.nan) for d in days])
    np.savez(p('inputs.npz'),days=days,names=np.array(keep),o=A['open'],h=A['high'],l=A['low'],c=A['close'],v=A['volume'],raw=raw,dv=dv,inn=inn,sec=np.array([L.index(sec[a]) if a in sec else -1 for a in keep]),secn=np.array(L),spy=S,vix=vix)
    print('stocks',N,'| broken series removed',int(bad.sum()),'| usable S&P 500 members in 2001, 2010, 2020:',[int((inn[i]&np.isfinite(A['close'][i])).sum()) for i in (np.searchsorted(days,x) for x in ('2001-06-30','2010-06-30','2020-06-30'))])
if __name__=='__main__': main()

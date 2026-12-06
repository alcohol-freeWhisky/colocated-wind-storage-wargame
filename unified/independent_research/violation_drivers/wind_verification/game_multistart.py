"""Independent weighted water-filling game: exact LP best responses, original physical realization.
For fixed rival requests, water filling x_i=min(q_i,cap_i). Every feasible realized
own dispatch below cap_i is attainable by submitting it directly; thus an LP gives
an upper AND attainable lower bound, regardless of absorption/priority.
"""
from audit import *
import sys
from scipy.sparse import csr_matrix
from scipy.optimize import linprog
TOL=1e-7

def caps(q,ke,weights):
    """Exact cap against fixed rivals, vectorized sorted breakpoints."""
    T,n=q.shape; ans=np.zeros_like(q)
    for i in range(n):
        ix=np.arange(n)!=i
        rivals=q[:,ix]; w=weights[ix]; ratio=rivals/w
        order=np.argsort(ratio,axis=1); sr=np.take_along_axis(rivals,order,axis=1); sw=w[order];
        rem=ke-np.concatenate([np.zeros((T,1)),np.cumsum(sr,axis=1)],axis=1)
        active=weights.sum()-np.concatenate([np.zeros((T,1)),np.cumsum(sw,axis=1)],axis=1)
        theta=np.max(rem/active,axis=1) # max of piecewise-linear inverse candidates (check below)
        ans[:,i]=np.maximum(0,theta*weights[i])
    return ans

def allocation(q,ke,weights,rule):
    if rule=='C1':return np.minimum(q,caps(q,ke,weights))
    if rule=='PR':return q*np.minimum(1,ke/np.maximum(q.sum(1),1e-12))[:,None]
    if rule=='C0':return np.minimum(q,ke*weights/weights.sum())
    if rule=='NC':return q.copy()
    raise ValueError(rule)

def request(W,a):return W-a[0]-a[2]+a[1]
def engine(W,p,P,E,H,ke,w,a,rule='C1',priority=1,absorb=True):
    T,n=W.shape;c,d,r=a; q=request(W,a); assert np.min(q)>-1e-6
    q=np.maximum(q,0);x=allocation(q,ke,w,rule); s=.5*E.copy();sc=s.copy()
    C=np.zeros_like(W);D=np.zeros_like(W);R=np.zeros_like(W);S=np.zeros_like(W)
    for t in range(T):
        cc=np.minimum(c[t],np.maximum(0,(E-s)/eta)); rr=r[t]+c[t]-cc; ww=np.maximum(0,W[t]-cc-rr)
        dd=np.minimum(d[t],x[t]) if priority==1 else np.maximum(0,x[t]-ww)
        rt=np.maximum(0,W[t]-cc-x[t]+dd)
        if absorb:
            extra=np.where(dd<1e-8,np.minimum.reduce([np.maximum(0,rt-rr),np.maximum(0,P-cc),np.maximum(0,(E-s)/eta-cc)]),0)
            cc+=extra;rt-=extra
        s=s+eta*cc-dd/eta;sc=sc+eta*c[t]-d[t]/eta
        assert np.min(s)>-1e-6 and np.max(s-E)<1e-6 and np.min(s-sc)>-1e-6
        C[t]=cc;D[t]=dd;R[t]=rt;S[t]=s
    assert np.max(np.abs(W-C-R+D-x))<1e-6 and np.max(np.minimum(C,D))<1e-6
    assert np.max(D+H-P)<1e-6 and np.max(C-P)<1e-6 and np.min(S[-1]-.5*E)>-1e-6
    assert rule=='NC' or np.max(x.sum(1)-ke)<1e-6
    u=(p[:,None]*x-wear*D).sum(0)
    return dict(c=C,d=D,r=R,s=S,x=x,q=q,u=u,J=u.sum())

class OwnerLP:
    def __init__(self,W,p,P,E,H):
        self.W=W;self.p=p;self.P=P;self.E=E;self.H=H;T=len(W);self.T=T
        I=np.eye(T);Z=np.zeros_like(I); A=np.hstack([I,Z,I,Z]); L=np.hstack([-I,I,-I,Z]);self.A=csr_matrix(np.vstack([A,L]));
        shift=I-np.eye(T,k=-1);self.Aeq=csr_matrix(np.hstack([-eta*I,I/eta,Z,shift]));self.b_eq=np.r_[.5*E,np.zeros(T-1)];self.cost=np.r_[p,wear-p,p,np.zeros(T)]
    def solve(self,cap,floor):
        T=self.T; b=np.r_[self.W,np.broadcast_to(cap,(T,))-self.W];lo=np.r_[np.zeros(3*T),np.full(T,floor)];lo[-1]=max(floor,.5*self.E);up=np.r_[np.full(T,self.P),np.full(T,self.P-self.H),np.full(T,np.inf),np.full(T,self.E)]
        res=linprog(self.cost,A_ub=self.A,b_ub=b,A_eq=self.Aeq,b_eq=self.b_eq,bounds=np.column_stack([lo,up]),method='highs');assert res.success,res.message
        ar=res.x.reshape(4,T)[:3];val=float(self.p@self.W-res.fun);return ar,val

def getplan(a):return np.stack([a['c'],a['d'],a['r']])

def eq(W,p,H,ke,owners,a,floors,active,priority,maxsweeps=40,tol=0.02):
    a=a.copy();a[np.abs(a)<1e-10]=0
    for sweep in range(maxsweeps+1):
        o=engine(W,p,P,E,H,ke,N,a,priority=priority)
        caps_now=caps(o['q'],ke,N); gains=[];br=[]
        for i in active:
            ai,v=owners[i].solve(caps_now[:,i],floors[i]);gains.append(v-o['u'][i]);br.append(ai)
        maxgain=max(gains,default=0)
        if maxgain<=tol:return a,o,maxgain,sweep,True
        if sweep==maxsweeps:break
        # sequential exact BR, only improve strictly (payoff ties keep schedule)
        for i in active:
            o=engine(W,p,P,E,H,ke,N,a,priority=priority); cap=caps(o['q'],ke,N)[:,i]
            ai,v=owners[i].solve(cap,floors[i]);
            if v-o['u'][i]>tol:
                a[:,:,i]=ai
                oo=engine(W,p,P,E,H,ke,N,a,priority=priority)
                assert abs(oo['u'][i]-v)<1e-5,(i,oo['u'][i],v)
    return a,o,maxgain,sweep,False

def metrics(o,B,ke):
    return dict(J=o['J'],export=o['x'].sum(),curt=o['r'].sum(),discharge=o['d'].sum(),deficit=np.maximum(B-o['s'],0).sum(),binding=(o['x'].sum(1)>=ke-1e-6).sum(),discharge_curtail=((o['d'].sum(1)>1e-6)&(o['r'].sum(1)>1e-6)).sum(),rejected=(o['q']-o['x']).sum())

def validate():
    rng=np.random.default_rng(6674)
    for _ in range(10000):
        n=5;q=rng.uniform(0,100,(1,n));w=rng.uniform(1,100,n);K1=rng.uniform(0,q.sum()*1.5);x=allocation(q,K1,w,'C1');assert abs(x.sum()-min(K1,q.sum()))<1e-7
        k=rng.integers(n);q2=q.copy();q2[0,k]+=100; assert abs(allocation(q2,K1,w,'C1')[0,k]-min(q2[0,k],caps(q,K1,w)[0,k]))<1e-7
    print('10,000 allocation and cap-invariance tests passed',flush=True)
    # Random feasible multi-hour requests (independent LP plans under random prices/limits)
    for _ in range(30):
        W=rng.uniform(0,N,(4,5));p=rng.uniform(-30,150,4);H=.2*P;B=H/eta;ke=rng.uniform(.35,.75)*N.sum()-H.sum();a=getplan(lp(W,p,P,E,None,H,B))
        for rule in ['C1','PR','C0','NC']:
         for pr in [1,2]:
          o=engine(W,p,P,E,H,ke,N,a,rule=rule,priority=pr);assert (o['s']>=B-1e-7).all()
    print('240 multi-hour engine tests passed',flush=True)

def run():
    validate();data=pd.read_csv(D/'anchor_hourly.csv');out=[];dev=[];pair=[]
    for k,(date,f) in enumerate(data.groupby('date')):
        W=f.iloc[:,2:7].to_numpy();p=f.RT.to_numpy()
        for rho in [0,.2]:
            H=rho*P;B=H/eta;ke=K-H.sum();owners=[OwnerLP(W[:,i],p,P[i],E[i],H[i]) for i in range(5)];sopl=getplan(lp(W,p,P,E,ke,H,B));c0=getplan(lp(W,p,P,E,None,H,B,ke*N/N.sum()));maxwind=np.zeros_like(sopl); # request all wind, no storage
            for pr in [1,2]:
              sols=[]
              for start,a in [('SO',sopl),('C0',c0),('wind',maxwind)]:
                b,o,g,s,ok=eq(W,p,H,ke,owners,a,B,range(5),pr)
                out.append(dict(date=date,rho=rho,priority=pr,start=start,gap=g,sweeps=s,certified=ok,**metrics(o,B,ke)))
                if ok:sols.append((start,b,o,g))
              if rho==0 or not sols:continue
              # Select highest collective value among certified equilibria, then fixed start order
              start,b,o,g=max(sols,key=lambda s:s[2]['J']); one={}
              for i in range(5):
                cap=caps(o['q'],ke,N)[:,i]; ac,v0=owners[i].solve(cap,B[i]); ar,v1=owners[i].solve(cap,0)
                bb=b.copy();bb[:,:,i]=ar;oo=engine(W,p,P,E,H,ke,N,bb,priority=pr);assert abs(oo['u'][i]-v1)<1e-5
                one[i]=(bb,oo,v1-o['u'][i]);dev.append(dict(date=date,priority=pr,start=start,i=i,baseline=o['u'][i],compliant_BR=v0,relaxed=v1,flex=0.,viol_gain=v1-v0,gain=v1-o['u'][i],deficit_i=np.maximum(B[i]-oo['s'][:,i],0).sum(),viol_hours=(oo['s'][:,i]<B[i]-1e-6).sum(),rival_gain=oo['u'].sum()-o['u'].sum()-(oo['u'][i]-o['u'][i]),**metrics(oo,B,ke)))
              for i,j in combinations(range(5),2):
                fl=B.copy();fl[[i,j]]=0
                for pstart,bb in [('legal',b),('i_first',one[i][0]),('j_first',one[j][0])]:
                 cc,oo,g,s,ok=eq(W,p,H,ke,owners,bb,fl,[i,j],pr)
                 pair.append(dict(date=date,priority=pr,start=start,pair=f'{i},{j}',pstart=pstart,gap=g,certified=ok,sweeps=s,gain_i=oo['u'][i]-o['u'][i],gain_j=oo['u'][j]-o['u'][j],interaction=oo['u'][i]-o['u'][i]+oo['u'][j]-o['u'][j]-one[i][2]-one[j][2],**metrics(oo,B,ke)))
        if (k+1)%5==0:
            for name,arr in [('c1_equilibria',out),('c1_deviations',dev),('c1_pairs_multistart',pair)]:pd.DataFrame(arr).to_csv(D/(name+'.csv'),index=False)
            print('completed day',k+1,flush=True)
    for name,arr in [('c1_equilibria',out),('c1_deviations',dev),('c1_pairs_multistart',pair)]:pd.DataFrame(arr).to_csv(D/(name+'.csv'),index=False)
if __name__=='__main__':run()

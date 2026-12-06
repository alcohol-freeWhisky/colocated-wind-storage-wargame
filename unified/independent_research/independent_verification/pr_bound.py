"""PR outer MILP bounds for exact best responses; graph of rationing enclosed by
secants (lower) and tangents (upper). Candidate plans evaluated on exact rules.
Zero-discharge branch allows no absorption at zero in outer model only; exact
candidate evaluation resolves it. No claim that MILP incumbent itself is exact.
"""
import numpy as np,pandas as pd
from scipy.optimize import milp, Bounds, LinearConstraint
from scipy.sparse import coo_matrix
from audit import N,P,E,K,eta,wear,D,lp
from game import engine,getplan,request,OwnerLP
import time

def f(q,S,ke):return q if q+S<=ke else ke*q/(q+S)
def slope(q,S,ke):return 1. if q+S<=ke else ke*S/(q+S)**2
class Model:
 def __init__(self): self.lb=[];self.ub=[];self.it=[];self.obj=[];self.ri=[];self.ci=[];self.data=[];self.lo=[];self.hi=[]
 def v(self,l=0.,u=np.inf,b=False,c=0.):
  k=len(self.lb);self.lb.append(l);self.ub.append(u);self.it.append(int(b));self.obj.append(c);return k
 def row(self,d,l=-np.inf,u=np.inf):
  j=len(self.lo);self.lo.append(l);self.hi.append(u)
  for k,v in d.items():
   if v!=0:self.ri.append(j);self.ci.append(k);self.data.append(v)
 def le(self,d,u):self.row(d,u=u)
 def eq(self,d,u):self.row(d,l=u,u=u)
 def solve(self,sec):
  A=coo_matrix((self.data,(self.ri,self.ci)),shape=(len(self.lo),len(self.lb))).tocsc()
  return milp(self.obj,integrality=self.it,bounds=Bounds(self.lb,self.ub),constraints=LinearConstraint(A,self.lo,self.hi),options={'time_limit':sec,'mip_rel_gap':1e-6})

def evaluate(W,p,P,E,H,ke,S,plan,priority,eta_=eta,sinit=None,term=None):
 c,d,r=plan;T=len(W);q=np.maximum(0,W-c-r+d);x=np.array([f(q[t],S[t],ke) for t in range(T)]);s=E*.5 if sinit is None else sinit;sp=s;Sact=[];Sp=[];ds=[];cs=[];rs=[]
 for t in range(T):
  w=W[t]-c[t]-r[t];dd=min(d[t],x[t]) if priority==1 else max(0,x[t]-w)
  cc=min(c[t],max(0,(E-s)/eta_));rr=r[t]+c[t]-cc
  rejected=max(0,w-x[t]+dd)
  if dd<=1e-8:cc+=min(rejected,max(0,P-cc),max(0,(E-s)/eta_-cc))
  rt=W[t]-cc+dd-x[t];s+=eta_*cc-dd/eta_;sp+=eta_*c[t]-d[t]/eta_
  Sact.append(s);Sp.append(sp);ds.append(dd);cs.append(cc);rs.append(rt)
 Sact=np.array(Sact);Sp=np.array(Sp);ds=np.array(ds);cs=np.array(cs);rs=np.array(rs)
 physical=(min(c.min(),d.min(),r.min(),rs.min(),Sp.min(),Sact.min())>=-1e-6 and max((c+r-W).max(),c.max()-P,d.max()+H-P,Sp.max()-E,Sact.max()-E,np.minimum(c,d).max(),np.minimum(cs,ds).max())<=1e-6 and min(Sp[-1],Sact[-1])>=(E*.5 if term is None else term)-1e-6)
 return dict(value=float(p@x-wear*ds.sum()),s=Sact,sp=Sp,d=ds,c=cs,r=rs,x=x,q=q,physical=physical)

def outer(W,p,P,E,H,ke,S,B,mode,priority,grids,sec=3.,eta_=eta,sinit=None,term=None):
 T=len(W);M=Model();sinit=.5*E if sinit is None else sinit;term=.5*E if term is None else term
 cap=P-H;ps=[];ss=[];qs=[];plans=[]
 for t in range(T):
  U=W[t]+cap;big=4*(U+E/eta_+ke+P+1);plfloor=B if mode=='planned' else 0.;acfloor=B if mode in ('planned','actual') else 0.;
  c=M.v(0,P);d=M.v(0,cap);r=M.v(0,W[t]);sp=M.v(max(plfloor,term if t==T-1 else 0),E);q=M.v(0,U);x=M.v(0,min(ke,U),c=-p[t]);dd=M.v(0,cap,c=wear);C=M.v(0,P);s=M.v(max(acfloor,term if t==T-1 else 0),E)
  y=M.v(0,1,True);k=M.v(0,1,True);z=M.v(0,1,True);m=[M.v(0,1,True) for _ in range(3)];
  M.le({c:1,y:-P},0);M.le({d:1,y:cap},cap);M.le({c:1,r:1},W[t]);M.eq({q:1,c:1,r:1,d:-1},W[t]);M.le({x:1,q:-1},0)
  st={sp:1,c:-eta_,d:1/eta_};at={s:1,C:-eta_,dd:1/eta_}
  if t:st[ps[-1]]=-1;at[ss[-1]]=-1
  M.eq(st,0 if t else sinit);M.eq(at,0 if t else sinit)
  M.le({sp:1,s:-1},0)
  # exact min or max for executed discharge
  if priority==1:
   M.le({dd:1,d:-1},0);M.le({dd:1,x:-1},0);M.le({d:1,dd:-1,k:-big},0);M.le({x:1,dd:-1,k:big},big)
  else:
   M.le({x:1,q:-1,d:1,dd:-1},0);M.le({dd:1,x:-1,q:1,d:-1,k:-big},0);M.le({dd:1,k:cap},cap)
  M.le({dd:1,z:-cap},0);M.le({C:1,z:P},P)
  # actual c = min(W-r-x,P,remaining SOC room) if dd=0. Outer admits z=1 at dd=0.
  M.le({C:1,r:1,x:1,z:-big},W[t]);room={C:1};roomrhs=(E-sinit)/eta_ if not t else E/eta_
  if t:room[ss[-1]]=1/eta_
  M.le(room,roomrhs);M.eq({j:1 for j in m},1)
  M.le({C:-1,r:-1,x:-1,m[0]:big,z:-big},big-W[t]);M.le({C:-1,m[1]:big,z:-big},big-P)
  zrow={k:-v for k,v in room.items()};zrow[m[2]]=big;zrow[z]=-big;M.le(zrow,big-roomrhs)
  # exact allocation graph enclosed by global tangent cuts and local chords
  g=np.unique(np.clip(grids[t],0,U));
  if U<1e-9:M.eq({x:1},0)
  else:
   for a in g:
    fa=f(a,S[t],ke);sl=slope(a,S[t],ke);M.le({x:1,q:-sl},fa-sl*a)
   seg=[M.v(0,1,True) for _ in range(len(g)-1)];M.eq({j:1 for j in seg},1)
   M.le({q:-1,**{j:g[k] for k,j in enumerate(seg)}},0);M.le({q:1,**{j:-g[k+1] for k,j in enumerate(seg)}},0)
   for j,l,u in zip(seg,g[:-1],g[1:]):
    a=(f(u,S[t],ke)-f(l,S[t],ke))/(u-l);b=f(l,S[t],ke)-a*l;M.le({q:a,x:-1,j:big},big-b)
  ps.append(sp);ss.append(s);qs.append(q);plans.append([c,d,r])
 res=M.solve(sec); ub=-getattr(res,'mip_dual_bound',np.inf) if getattr(res,'mip_dual_bound',None) is not None else np.inf
 if res.x is None:return None,ub,res.status
 a=np.array(res.x[np.array(plans)]).T;return a,ub,res.status

def solve_br(W,p,P,E,H,ke,S,B,mode,priority,base,eta_=eta,sinit=None,term=None,sec=2.,rounds=4,target=1.):
 T=len(W);grids=[]
 for t in range(T):
  u=W[t]+P-H;g=list(np.linspace(0,u,7));g.append(np.clip(ke-S[t],0,u));grids.append(g)
 ev=evaluate(W,p,P,E,H,ke,S,base,priority,eta_,sinit,term);floorok=lambda ev: ev['physical'] and (mode!='planned' or ev['sp'].min()>=B-1e-6) and (mode=='none' or ev['s'].min()>=B-1e-6)
 best=base.copy();lb=ev['value'] if floorok(ev) else -np.inf;ub=np.inf;status=[]
 for k in range(rounds):
  a,ub1,st=outer(W,p,P,E,H,ke,S,B,mode,priority,grids,sec,eta_,sinit,term);ub=min(ub,ub1);status.append(st)
  if a is None:break
  ea=evaluate(W,p,P,E,H,ke,S,a,priority,eta_,sinit,term)
  if floorok(ea) and ea['value']>lb:best=a;lb=ea['value']
  if ub-lb<=target:break
  for t in range(T):grids[t].append(float(ea['q'][t]))
 if np.isfinite(lb) and np.isfinite(ub): assert ub>=lb-1e-4,(ub,lb)
 return best,lb,ub,len(status),status

def tests():
 # exact two-hour example, with no rivals, 4 MWh initial and terminal; no absorption needed
 W=np.array([0.,10.]);p=np.array([100.,20.]);P=5.;E=10.;H=2.;ke=100.;S=np.zeros(2);base=np.array([[0.,0.],[0.,0.],[0.,0.]])
 for ee in [1.,.922]:
  B=H/ee
  aa,l,u,_,st=solve_br(W,p,P,E,H,ke,S,B,'planned',1,base,ee,4,4,sec=3,rounds=3,target=1e-4)
  ab,l2,u2,_,st2=solve_br(W,p,P,E,H,ke,S,B,'none',1,aa,ee,4,4,sec=3,rounds=3,target=1e-4)
  print('toy',ee,l,u,l2,u2,'gain',l2-l,flush=True);assert abs(l2-l-(70 if ee==1 else 87.2124622))<1e-4
 # Verify bound against feasible random plans, both priority conventions; optimized on short horizon
 rng=np.random.default_rng(223)
 for pr in [1,2]:
  for j in range(6):
   W=rng.uniform(0,12,3);p=rng.uniform(-30,150,3);S=rng.uniform(0,20,3);P=4.;E=6.;H=.8;B=H/eta;ke=13.;base=np.zeros((3,3));
   for mode in ['planned','none']:
    a,l,u,n,st=solve_br(W,p,P,E,H,ke,S,B,mode,pr,base,sec=2,rounds=4,target=.1)
    for k in range(20):
     # independent feasible plans from random linear prices and imposed caps
     sol=OwnerLP(W,rng.uniform(-30,150,3),P,E,H).solve(rng.uniform(0,15,3),B if mode=='planned' else 0.)[0]
     e=evaluate(W,p,P,E,H,ke,S,sol,pr)
     assert e['value']<=u+1e-4,(e['value'],u)
    print('random',pr,j,mode,l,u,'gap',u-l,flush=True)
if __name__=='__main__':tests()

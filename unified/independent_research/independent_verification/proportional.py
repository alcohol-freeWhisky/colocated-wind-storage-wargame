"""Certified outer-relaxation best responses for proportional request allocation.
PWL chords and tangents enclose the true concave graph; MILP dual bound is an
upper bound. Returned schedule is evaluated under the original nonlinear rule.
For actual-only reserve compliance, allow optional absorption in the relaxation:
full automatic absorption weakly increases SOC for fixed request/executed discharge.
No claims of global equilibrium if the certified residual exceeds tolerance.
"""
from audit import *
from scipy.optimize import milp, Bounds, LinearConstraint
from scipy.sparse import coo_matrix
import time, sys

class M:
 def __init__(self):self.lo=[];self.hi=[];self.cost=[];self.int=[];self.rr=[];self.cc=[];self.vv=[];self.l=[];self.u=[]
 def var(self,lo,hi,c=0,bin=False):
  i=len(self.lo);self.lo.append(lo);self.hi.append(hi);self.cost.append(c);self.int.append(int(bin));return i
 def row(self,terms,l=-np.inf,u=np.inf):
  k=len(self.l);self.l.append(l);self.u.append(u)
  for i,v in terms.items():
   if v:self.rr.append(k);self.cc.append(i);self.vv.append(v)
 def solve(self,seconds):
  mat=coo_matrix((self.vv,(self.rr,self.cc)),shape=(len(self.l),len(self.lo))).tocsc()
  return milp(self.cost,integrality=self.int,bounds=Bounds(self.lo,self.hi),constraints=LinearConstraint(mat,self.l,self.u),options={'time_limit':seconds,'mip_rel_gap':1e-8})

def f(q,S,K):
 return q if q+S<=K else K*q/(q+S)
def slope(q,S,K):
 return 1. if q+S<=K else K*S/(q+S)**2

def evaluate(w,p,plan,S,ke,P,E,H,priority,absorb=True,initial=None):
 c,d,r=plan;q=w-c-r+d;x=np.array([f(max(0,a),b,ke) for a,b in zip(q,S)]);wd=w-c-r
 dd=np.minimum(d,x) if priority==1 else np.maximum(x-wd,0)
 s=.5*E if initial is None else initial; sp=s;states=[];cp=[];spv=[];rr=[]
 for t in range(len(w)):
  ch=min(c[t],max((E-s)/eta,0));rej=max(wd[t]-(x[t]-dd[t]),0)
  ext=min(rej,max(P-ch,0),max((E-s)/eta-ch,0)) if dd[t]<1e-8 and absorb else 0
  ca=ch+ext;s+=eta*ca-dd[t]/eta;sp+=eta*c[t]-d[t]/eta;states.append(s);spv.append(sp);cp.append(ca);rr.append(w[t]-ca+dd[t]-x[t])
 assert min(states)>=-1e-5 and max(states)<=E+1e-5 and min(np.array(states)-spv)>=-1e-5
 assert min(rr)>=-1e-5 and np.max(np.minimum(cp,dd))<1e-5
 return dict(U=float(p@x-wear*dd.sum()),x=x,d=dd,c=np.array(cp),r=np.array(rr),s=np.array(states),sp=np.array(spv),q=q)

def solve_outer(w,p,S,ke,P,E,H,mode='planned',priority=1,nseg=4,seconds=2,initial=None,target=None,absorb=True):
 T=len(w);s0=.5*E if initial is None else initial;target=s0 if target is None else target;B=H/eta;mod=M();vars=[]
 for t in range(T):
  W=w[t];qmax=W+P-H; xmax=min(ke,qmax); big=max(qmax,P,E/eta,1)+1e-5
  c=mod.var(0,min(P,W));d=mod.var(0,P-H);r=mod.var(0,W);sp=mod.var(max(B if mode=='planned' else 0,target if t==T-1 else 0),E);q=mod.var(0,qmax);x=mod.var(0,xmax,-p[t]);da=mod.var(0,min(P-H,xmax),wear);y=mod.var(0,1,bin=True);z=mod.var(0,1,bin=True)
  mod.row({c:1,r:1},u=W);mod.row({c:1,y:-P},u=0);mod.row({d:1,y:P-H},u=P-H);mod.row({q:1,c:1,r:1,d:-1},W,W)
  terms={sp:1,c:-eta,d:1/eta};rhs=s0
  if t:terms[vars[-1][3]]=-1;rhs=0
  mod.row(terms,rhs,rhs)
  mod.row({x:1,q:-1},u=0)
  # Graph outer envelope: exact uncongested line and rational chords/tangents.
  kink=np.clip(ke-S[t],0,qmax); grid=np.unique(np.r_[0,kink,np.linspace(kink,qmax,nseg+1)])
  if qmax<1e-10:mod.row({x:1},0,0)
  elif len(grid)==2 and (kink==qmax or S[t]<1e-10):
   a,b=grid;m=(f(b,S[t],ke)-f(a,S[t],ke))/(b-a);mod.row({x:1,q:-m},0,0)
  else:
   # For all knots, tangent from left or right; q<=kink has x=q.
   for a in grid:
    k=slope(a,S[t],ke);mod.row({x:1,q:-k},u=f(a,S[t],ke)-k*a)
   seg=[]
   for a,b in zip(grid[:-1],grid[1:]):
    if b-a<1e-12:continue
    v=mod.var(0,1,bin=True);m=(f(b,S[t],ke)-f(a,S[t],ke))/(b-a);inter=f(a,S[t],ke)-m*a
    # M large enough for any feasible q (m<=1, inter>=0, and line<=qmax+ke).
    mm=qmax+ke+1
    mod.row({x:1,q:-m,v:-mm},l=inter-mm);seg.append((v,a,b))
   mod.row({v:1 for v,a,b in seg},1,1);mod.row({q:1,**{v:-a for v,a,b in seg}},l=0);mod.row({q:1,**{v:-b for v,a,b in seg}},u=0)
  if priority==1:
   mod.row({da:1,d:-1},u=0);mod.row({da:1,x:-1},u=0)
   mod.row({da:1,d:-1,z:-big},l=-big);mod.row({da:1,x:-1,z:big},l=0)
  else:
   # da=max(0,x-W+c+r); z=1 selects positive branch.
   mod.row({da:1,x:-1,c:-1,r:-1},l=-W);mod.row({da:1,z:-(P-H)},u=0)
   mod.row({da:1,x:-1,c:-1,r:-1,z:big},u=big-W)
  sa=ca=None
  if mode=='actual':
   sa=mod.var(max(B,target if t==T-1 else 0),E);ca=mod.var(0,P);a=mod.var(0,1,bin=True)
   mod.row({da:1,a:-(P-H)},u=0);mod.row({ca:1,a:P},u=P)
   # ca <= planned charge + involuntarily rejected wind; optional clipping/absorption is an outer relaxation
   mod.row({ca:1,r:1,x:1,da:-1},u=W)
   if not absorb:mod.row({ca:1,c:-1},u=0)
   terms={sa:1,ca:-eta,da:1/eta};room={ca:eta};rhs=s0;cap=E-s0
   if t:terms[vars[-1][9]]=-1;room[vars[-1][9]]=1;rhs=0;cap=E
   mod.row(terms,rhs,rhs);mod.row(room,u=cap)
  vars.append((c,d,r,sp,q,x,da,y,z,sa,ca))
 res=mod.solve(seconds);up=-getattr(res,'mip_dual_bound',np.inf) if getattr(res,'mip_dual_bound',None) is not None else np.inf
 if res.x is None:return None,up,res.status,mod
 arr=np.array([[res.x[v[j]] for v in vars] for j in range(3)]);arr[np.abs(arr)<1e-9]=0
 return arr,up,res.status,mod

def best(w,p,S,ke,P,E,H,mode,priority,base=None,seconds=2,segments=(3,6,12),tol=1.,initial=None,target=None,absorb=True):
 s0=.5*E if initial is None else initial;target=s0 if target is None else target;B=H/eta;lb=-np.inf;ub=np.inf;bestplan=None;last=None;attempts=0
 def try_plan(a):
  nonlocal lb,bestplan,last
  if a is None:return
  try:o=evaluate(w,p,a,S,ke,P,E,H,priority,absorb,initial)
  except AssertionError:return
  if min(o['sp']) < (B if mode=='planned' else 0)-1e-5 or o['sp'][-1]<target-1e-5 or (mode=='actual' and min(o['s'])<B-1e-5):return
  if o['U']>lb:lb=o['U'];bestplan=a;last=o
 try_plan(base)
 if base is None:
  try_plan(np.array([np.zeros(len(w)),np.zeros(len(w)),w.copy()]))
 for n in segments:
  a,u,status,mod=solve_outer(w,p,S,ke,P,E,H,mode,priority,n,seconds,initial,target,absorb);attempts+=1
  ub=min(ub,u);try_plan(a)
  if np.isfinite(lb) and ub-lb<=tol:break
 # numerical tolerances
 assert lb<=ub+1e-3,(lb,ub,mode,priority)
 return bestplan,last,lb,max(ub,lb),attempts

if __name__=='__main__':
 # Toy one hour with no terminal restoration, both R1 and R2. 2h realistic toy and 4h comparison.
 for priority in [1,2]:
  for mode in ['planned','actual','relaxed']:
   start=time.time();a,o,l,u,n=best(np.array([10.,8.,3.,10.]),np.array([30.,100.,-20.,20.]),np.array([10.,10.,3.,9.]),10,5,7.5,1,mode,priority,seconds=5,segments=(4,8,16));print('toy',priority,mode,l,u,u-l,n,'sec',time.time()-start,flush=True)
 # selected real historical best responses, fixed centralized reference rivals; report not equilibrium.
 df=pd.read_csv(D/'anchor_hourly.csv'); rows=[]
 for date in ['2025-03-01','2025-03-29','2025-04-07']:
  f0=df[df.date==date];w=f0.iloc[:,2:7].to_numpy();p=f0.RT.to_numpy();H=.2*P;B=H/eta;ke=K-H.sum();pl=lp(w,p,P,E,ke,H,B);q=pl['x'];
  for priority in [1,2]:
   for i in range(5):
    base=np.stack([pl[k][:,i] for k in ['c','d','r']]);S=q.sum(1)-q[:,i]
    for mode in ['planned','actual','relaxed']:
     start=time.time();a,o,l,u,n=best(w[:,i],p,S,ke,P[i],E[i],H[i],mode,priority,base=base,seconds=2,segments=(3,6,12),tol=1.)
     rec=dict(date=date,i=i+1,priority=priority,mode=mode,lower=l,upper=u,gap=u-l,deficit=np.maximum(B[i]-o['s'],0).sum() if o is not None else np.nan,viol_hours=(o['s']<B[i]-1e-6).sum() if o is not None else np.nan,attempts=n,seconds=time.time()-start)
     rows.append(rec);print(rec,flush=True);pd.DataFrame(rows).to_csv(D/'pr_br_pilot.csv',index=False)

"""Exact LP best responses under weighted water-filling; full-acceptance request plans.
Uses actual wind/price from audit.py. Fixed weights are net energy entitlements.
An exact BR can submit its executed schedule (q<=cap), so rationing/absorption is
unnecessary for that owner. Rival requests remain fixed; actual dispatch is recomputed.
"""
from audit import lp,N,P,E,K,eta,wear,D
import pandas as pd,numpy as np,itertools,time,sys
from pathlib import Path
TOL=1e-6; EPS=.01

def allocate(q,ke,wt,rule='C1'):
    q=np.maximum(q,0.)
    if rule=='C0':return np.minimum(q,wt)
    if q.sum()<=ke:return q.copy()
    if rule=='PR':return q*ke/q.sum()
    order=np.argsort(q/wt); left=ke; rem=wt.sum(); out=np.zeros_like(q)
    for k,j in enumerate(order):
      level=left/rem
      if q[j]<=level*wt[j]+1e-12:out[j]=q[j];left-=q[j];rem-=wt[j]
      else:out[order[k:]]=level*wt[order[k:]];break
    return out

def cap_against(q,i,ke,wt):
    # The target's request >= total line capacity attains its maximum allocation.
    v=q.copy();v[:,i]=ke
    return np.array([allocate(row,ke,wt)[i] for row in v])

def plans(a):return {k:a[k].copy() for k in ['c','d','r']}
def replace(pl,i,a):
    b=plans(pl)
    for k in b:b[k][:,i]=a[k][:,0]
    return b

def realize(w,pl,H,ke,wt,rule='C1',priority=1,absorb=True,P_=P,E_=E,s0=None,terminal=True):
    c,d,r=[pl[k] for k in ['c','d','r']];q=w-c-r+d;nt,n=q.shape;s=.5*E_ if s0 is None else np.array(s0).copy(); sp=s.copy();hist=[]
    for h in range(nt):
      # q remains unchanged if actual SOC higher and scheduled charging clips at E.
      wd=w[h]-c[h]-r[h]; ch=np.minimum(c[h],np.maximum(E_-s,0)/eta);x=allocate(q[h],ke,wt,rule)
      dd=np.minimum(d[h],x) if priority==1 else np.maximum(x-wd,0)
      rejected=np.maximum(wd-(x-dd),0)
      extra=np.where(dd<1e-9,np.minimum.reduce([rejected,np.maximum(P_-ch,0),np.maximum((E_-s)/eta-ch,0)]),0) if absorb else np.zeros(n)
      cc=ch+extra;rr=w[h]-cc+dd-x;s=s+eta*cc-dd/eta;sp=sp+eta*c[h]-d[h]/eta
      assert np.min(rr)>-TOL and np.min(s)>-TOL and np.max(s-E_)<TOL and np.max(np.minimum(cc,dd))<TOL
      assert np.max(x-q[h])<TOL and np.sum(x)<=ke+TOL and np.min(x)>-TOL and np.max(dd+H-P_)<TOL
      assert np.min(s-sp)>-TOL and np.min(sp)>-TOL and np.max(sp-E_)<TOL
      hist.append([cc,dd,rr,s.copy(),x,q[h]-x,sp.copy()])
    if terminal:assert np.min(s-.5*E_)>-TOL and np.min(sp-.5*E_)>-TOL
    out=dict(zip(['c','d','r','s','x','reject','sp'],np.array(hist).transpose(1,0,2)));out['qplan']=q
    return out

def calc(w,p,pl,H,ke,wt,rule='C1',priority=1,absorb=True):
    out=realize(w,pl,H,ke,wt,rule,priority,absorb);out['u']=(p[:,None]*out['x']-wear*out['d']).sum(0);out['J']=out['u'].sum();return out

def br(w,p,pl,i,H,ke,wt,relax=False):
    q=w-pl['c']-pl['r']+pl['d'];cap=cap_against(q,i,ke,wt);f=np.zeros(1) if relax else H[[i]]/eta
    return lp(w[:,[i]],p,P[[i]],E[[i]],cap,H[[i]],f)

def eq(w,p,H,ke,wt,initial,relax=(),active=tuple(range(5)),max_sweeps=40,eps=EPS,priority=1):
    pl=plans(initial);last=1e30
    for sweep in range(max_sweeps+1):
      out=calc(w,p,pl,H,ke,wt,priority=priority);g=[]
      for i in active:g.append(br(w,p,pl,i,H,ke,wt,i in relax)['J']-out['u'][i])
      gap=max(0,max(g));
      if gap<=eps or sweep==max_sweeps:break
      for i in active:
        out=calc(w,p,pl,H,ke,wt,priority=priority);a=br(w,p,pl,i,H,ke,wt,i in relax)
        if a['J']-out['u'][i]>eps:pl=replace(pl,i,a)
    out=calc(w,p,pl,H,ke,wt,priority=priority)
    for i in range(5):
      if i not in relax:assert np.min(out['sp'][:,i]-H[i]/eta)>=-TOL
    return pl,out,gap,sweep

def tests():
    rng=np.random.default_rng(416); n=0
    for _ in range(10000):
      w=rng.uniform(0,100,5);ke=rng.uniform(1,300);wt=rng.uniform(1,100,5);H=rng.uniform(0,.3,5)*P;s=rng.uniform(.4,.9,5)*E
      c=np.minimum.reduce([w,P,(E-s)/eta])*rng.uniform(0,1,5);d=np.minimum(P-H,eta*s)*rng.uniform(0,1,5);mode=rng.random(5)<.5;c*=mode;d*=~mode;r=(w-c)*rng.uniform(0,1,5);pl=dict(c=c[None,:],d=d[None,:],r=r[None,:]);q=w-c-r+d
      for rule in ['PR','C1']:
        x=allocate(q,ke,wt,rule);assert np.all(x<=q+1e-8) and abs(x.sum()-min(ke,q.sum()))<1e-7
        if rule=='C1':
          i=rng.integers(5);cap=cap_against(q[None,:],i,ke,wt)[0];assert abs(x[i]-min(cap,q[i]))<1e-7
        for priority in [1,2]:realize(w[None,:],pl,H,ke,wt,rule,priority,s0=s,terminal=False);n+=1
    print('passed',n,'random realization cases',flush=True)
    w=np.array([[10.,10.]]);pl=dict(c=np.zeros((1,2)),d=np.array([[3.,0.]]),r=np.zeros((1,2)))
    for priority in [1,2]:
      out=realize(w,pl,np.zeros(2),10,np.ones(2),'PR',priority,False,P_=np.array([5.,5.]),E_=np.array([10.,10.]),terminal=False)
      print('toy',priority,out['x'].tolist(),out['d'].tolist(),out['r'].sum(),flush=True)
    # Exact two-hour reserve example with perfect and calibrated efficiencies, using analytic check.
    for e in [1.,.922]:
      compliant=min(3,(4-2/e)*e);viol=min(3,4*e);gain=(viol-compliant)*(100-10-20/e**2);print('reserve example',e,gain,flush=True)

def run():
    tests();data=pd.read_csv(D/'anchor_hourly.csv');rows=[];agents=[];pairs=[];tracks=[]
    for rho in [0,.2]:
      H=rho*P;B=H/eta;ke=K-H.sum();wt=ke*N/N.sum()
      for k,(date,f) in enumerate(data.groupby('date')):
        w=f.iloc[:,2:7].to_numpy();p=f.RT.to_numpy();opt=lp(w,p,P,E,ke,H,B);fixed=lp(w,p,P,E,None,H,B,wt);nc=lp(w,p,P,E,None,H,B)
        for rule,ref in [('C0',fixed),('NC',nc)]:
          indiv=[lp(w[:,[i]],p,P[[i]],E[[i]],wt[i] if rule=='C0' else None,H[[i]],B[[i]]) for i in range(5)];assert abs(sum(a['J'] for a in indiv)-ref['J'])<1e-5
          rows.append(dict(day=date,rho=rho,rule=rule,start='independent',J=ref['J'],Jopt=opt['J'] if rule=='C0' else nc['J'],gap=0,sweeps=0,curtail=ref['r'].sum(),discharge=ref['d'].sum(),reject=0,waste_hours=((ref['r'].sum(1)>1e-6)&(ref['d'].sum(1)>1e-6)).sum()))
        pure={'c':np.zeros_like(w),'d':np.zeros_like(w),'r':np.zeros_like(w)}
        for start,initial in [('planner',opt),('fixed',fixed),('wind_only',pure)]:
          pl,out,gap,sweep=eq(w,p,H,ke,wt,initial);assert out['J']<=opt['J']+1e-5
          rows.append(dict(day=date,rho=rho,rule='C1',start=start,J=out['J'],Jopt=opt['J'],gap=gap,sweeps=sweep,curtail=out['r'].sum(),discharge=out['d'].sum(),reject=out['reject'].sum(),waste_hours=((out['r'].sum(1)>1e-6)&(out['d'].sum(1)>1e-6)).sum()))
          if rho!=.2 or start!='fixed' or gap>EPS+1e-7:continue
          # All five focal players, all ten pairs, fixed compliant baseline. C1 exact LP even actual-only: actual outcome can be submitted directly, q<=cap.
          for i in range(5):
            a=br(w,p,pl,i,H,ke,wt,True);b=br(w,p,pl,i,H,ke,wt,False);dp=replace(pl,i,a);v=calc(w,p,dp,H,ke,wt);fl=B.copy();fl[i]=0;matched=lp(w,p,P,E,ke,H,fl)
            assert v['J']<=matched['J']+1e-5 and a['J']-b['J']>=-1e-6 and abs(a['J']-v['u'][i])<1e-5
            deficit=np.maximum(B[i]-v['s'][:,i],0)
            agents.append(dict(day=date,i=i+1,rule='C1',gain=a['J']-b['J'],baseline_gain=v['u'][i]-out['u'][i],flex=0,J=v['J'],Jbase=out['J'],Jmatched=matched['J'],rival_change=v['J']-out['J']-(v['u'][i]-out['u'][i]),deficit=deficit.sum(),viol_hours=(deficit>1e-6).sum(),max_deficit=deficit.max()))
            for h in range(24):tracks.append(dict(day=date,i=i+1,hour=h,price=p[h],deficit=deficit[h],binding=v['x'][h].sum()>=ke-1e-6,rawcong=w[h].sum()>ke,extra_d=v['d'][h,i]-out['d'][h,i],delta_x=v['x'][h,i]-out['x'][h,i],delta_rivals_x=(v['x'][h]-out['x'][h]).sum()-(v['x'][h,i]-out['x'][h,i]),curtail=v['r'][h].sum()))
          for i,j in itertools.combinations(range(5),2):
            dp,v,g,s=eq(w,p,H,ke,wt,pl,relax=(i,j),active=(i,j));fl=B.copy();fl[[i,j]]=0;matched=lp(w,p,P,E,ke,H,fl);assert v['J']<=matched['J']+1e-5
            g1=[next(z['baseline_gain'] for z in reversed(agents) if z['day']==date and z['i']==l+1) for l in (i,j)]
            pairs.append(dict(day=date,i=i+1,j=j+1,rule='C1',gap=g,sweeps=s,gain_i=v['u'][i]-out['u'][i],gain_j=v['u'][j]-out['u'][j],interaction=(v['u'][i]+v['u'][j]-out['u'][i]-out['u'][j])-sum(g1),J=v['J'],Jbase=out['J'],Jmatched=matched['J'],deficit=np.maximum(B-v['s'],0).sum()))
        if k%10==0:print('game',rho,k,flush=True)
        pd.DataFrame(rows).to_csv(D/'game_daily.csv',index=False);pd.DataFrame(agents).to_csv(D/'c1_unilateral.csv',index=False);pd.DataFrame(pairs).to_csv(D/'c1_pairs.csv',index=False);pd.DataFrame(tracks).to_csv(D/'c1_hourly.csv',index=False)
    print(pd.DataFrame(rows).groupby(['rho','rule','start']).agg(J=('J','mean'),gap=('gap','max'),sweeps=('sweeps','mean')).to_string(),flush=True)
if __name__=='__main__':run()

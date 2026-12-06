"""Joint participant-count and permitted-window experiment; predetermined systematic sample.
Selected agents reoptimize, other submitted strategies fixed. No market-manipulation claim.
"""
from pathlib import Path
import os,sys,itertools,pandas as pd,numpy as np
from count_windows import WindowLP,drv,caps,engine,getplan
D=Path(__file__).resolve().parent;R=Path(os.environ.get('RESEARCH_INPUT',str(D.parent/'violation_drivers')))
def main():
 N=drv.N0;P=.29*N;E=1.5*P;H=.2*P;B=H/drv.ETA;K=.6*N.sum();ke=K-H.sum();n=len(N);rows=[];data=pd.read_csv(R/'wind_verification/anchor_hourly.csv')
 for date,f in list(data.groupby('date'))[::5]:
  W=f[[f'W{i+1}' for i in range(n)]].to_numpy();p=f.RT.to_numpy();so=drv.solve(W,p,P,E,H,cap=ke);a0,o0,gg,_=drv.eq_c1(W,p,N,P,E,H,K,B,getplan(so));assert gg<=.020001
  owner=[WindowLP(W[:,i],p,P[i],E[i],H[i]) for i in range(n)];order=sorted(range(24),key=lambda t:(abs(t-int(np.argmax(p))),t))
  for L in [1,4,8,24]:
   floor=np.broadcast_to(B,(24,n)).copy();floor[order[:L],:]=0
   for m in range(1,n+1):
    for S in itertools.combinations(range(n),m):
     a=a0.copy()
     for sweep in range(51):
      o=engine(W,p,P,E,H,ke,N,a);cc=caps(o['q'],ke,N);br=[owner[i].solve(cc[:,i],floor[:,i]) for i in S];gap=max(0,max(v-o['u'][i] for i,(_,v) in zip(S,br)))
      if gap<.02:break
      for i in S:
       o=engine(W,p,P,E,H,ke,N,a);cc=caps(o['q'],ke,N);ar,v=owner[i].solve(cc[:,i],floor[:,i]);
       if v-o['u'][i]>.02:a[:,:,i]=ar
     o=engine(W,p,P,E,H,ke,N,a);cc=caps(o['q'],ke,N);gap=max(0,max(owner[i].solve(cc[:,i],floor[:,i])[1]-o['u'][i] for i in S));defi=np.maximum(B-o['s'],0);nonselected=[i for i in range(n) if i not in S];assert np.max(defi[np.setdiff1d(np.arange(24),order[:L]),: ],initial=0)<1e-5 and np.max(defi[:,nonselected],initial=0)<1e-5
     diff=o['u']-o0['u'];rows.append(dict(date=date,L=L,m=m,S=','.join(str(i+1) for i in S),certified=gap<=.020001,gap=gap,gain_members=diff[list(S)].sum(),gain_all=diff.sum(),n_deficient=int((defi>1e-5).any(0).sum()),max_concurrent=int((defi>1e-5).sum(1).max()),shortfall_mwh=drv.ETA*defi.sum(),min_member_gain=diff[list(S)].min(),**{f'gain{i+1}':diff[i] for i in range(n)}))
  print(date,flush=True)
 pd.DataFrame(rows).to_csv(D/'joint_count_window.csv',index=False)
if __name__=='__main__':main()

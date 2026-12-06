"""Price foresight ablation with actual wind: DA-informed fixed-rights schedules valued at RT prices."""
from strategic import *
rows=[]; da={d:np.array([int(v,36) for v in s.split()])/100 for d,s in (l.split(' ',1) for l in (D/'da_inputs.txt').read_text().splitlines())}
for line in (D/'inputs.txt').read_text().splitlines():
 date,raw=line.split(' ',1);arr=np.array([[int(v,36) for v in r.split()] for r in raw.split(';')],float)/np.array([40]*5+[100]);W=arr[:,:5];rt=arr[:,5]
 for kappa in [.4,.6,1.2]:
  for i,N in enumerate(N0):
   w=W[:,i];cap=(kappa-.2*.29)*N;P=.29*N;E=1.5*P;B=.2*P/ETA
   for mode,prices in [('RT',rt),('DA',da[date])]:
    a0,_=solve(w,prices,N,cap,True,0);a1,_=solve(w,prices,N,cap,False,0)
    def evaluate(a):
     c,d,r=a;s=.5*E+np.cumsum(ETA*c-d/ETA);x=w-c-r+d;assert s.min()>-1e-6 and s.max()<=E+1e-6 and s[-1]>=.5*E-1e-6 and x.max()<=cap+1e-6 and x.min()>=-1e-6
     return rt@x-10*d.sum(),ETA*np.maximum(B-s,0).sum()
    g0,_=evaluate(a0);g1,defi=evaluate(a1);rows.append(dict(date=date,kappa=kappa,operator=i+1,mode=mode,realized_gain=g1-g0,deficit=defi))
d=pd.DataFrame(rows);assert len(d)==390;d.to_csv(D/'forecast_results.csv',index=False);print(d.groupby(['kappa','mode'])[['realized_gain','deficit']].mean());print('negative',d.groupby('mode').realized_gain.apply(lambda x:(x<-1e-5).sum()));print('minus Apr7',d.query('date!="2025-04-07"').groupby('mode').realized_gain.mean())

from audit import *
from game import engine,getplan,request
from pr_bound import solve_br,evaluate
import time

def run():
 data=pd.read_csv(D/'anchor_hourly.csv');out=[];de=[];allbr=[]
 for date in ['2025-03-29','2025-04-07']:
  f=data[data.date==date];W=f.iloc[:,2:7].to_numpy();p=f.RT.to_numpy();H=.2*P;B=H/eta;ke=K-H.sum();base=getplan(lp(W,p,P,E,ke,H,B))
  for pr in [1,2]:
   a=base.copy();last=[]
   for sweep in range(5):
    for i in range(5):
     o=engine(W,p,P,E,H,ke,N,a,rule='PR',priority=pr);S=o['q'].sum(1)-o['q'][:,i]
     aa,l,u,n,st=solve_br(W[:,i],p,P[i],E[i],H[i],ke,S,B[i],'planned',pr,a[:,:,i],sec=1.5,rounds=2,target=.5)
     allbr.append(dict(date=date,priority=pr,sweep=sweep,i=i,lower=l,upper=u,old=o['u'][i],status=str(st)))
     if l-o['u'][i]>1e-5:
      a[:,:,i]=aa;oo=engine(W,p,P,E,H,ke,N,a,rule='PR',priority=pr);assert abs(oo['u'][i]-l)<1e-4
    o=engine(W,p,P,E,H,ke,N,a,rule='PR',priority=pr);last=[]
    # Certification against the SAME final profile, not the moving sweep
    for i in range(5):
     S=o['q'].sum(1)-o['q'][:,i];aa,l,u,n,st=solve_br(W[:,i],p,P[i],E[i],H[i],ke,S,B[i],'planned',pr,a[:,:,i],sec=1.5,rounds=2,target=.5)
     last.append((l-o['u'][i],u-o['u'][i]));allbr.append(dict(date=date,priority=pr,sweep=sweep,i=i,lower=l,upper=u,old=o['u'][i],status=str(st),cert_check=True))
    print(date,pr,'sweep',sweep,'J',o['J'],'deviation bounds',np.round(np.max(last,axis=0),3),flush=True)
    if max(x[1] for x in last)<=1.:break
   maxlb,maxub=np.max(last,axis=0);out.append(dict(date=date,priority=pr,sweeps=sweep+1,J=o['J'],J_SO=lp(W,p,P,E,ke,H,B)['J'],max_gain_lower=maxlb,max_gain_upper=maxub,certified=maxub<=1.,curt=o['r'].sum(),discharge=o['d'].sum(),rejected=(o['q']-o['x']).sum(),waste_hours=((o['d'].sum(1)>1e-6)&(o['r'].sum(1)>1e-6)).sum()))
   # Even if equilibrium is not certified, report V0, V1, V2 relative to fixed opponent schedules, as bounded BR values.
   for i in range(5):
    S=o['q'].sum(1)-o['q'][:,i];prev=a[:,:,i];vals=[];plans=[]
    for m in ['planned','actual','none']:
     aa,l,u,n,st=solve_br(W[:,i],p,P[i],E[i],H[i],ke,S,B[i],m,pr,prev,sec=2.,rounds=3,target=.5)
     vals.append((l,u));plans.append(aa);prev=aa
    oo=evaluate(W[:,i],p,P[i],E[i],H[i],ke,S,plans[-1],pr)
    # nesting gives rigorous difference intervals (clipped at zero)
    de.append(dict(date=date,priority=pr,i=i,eq_certified=maxub<=1.,planned_lower=vals[0][0],planned_upper=vals[0][1],actual_lower=vals[1][0],actual_upper=vals[1][1],relaxed_lower=vals[2][0],relaxed_upper=vals[2][1],flex_lower=max(0,vals[1][0]-vals[0][1]),flex_upper=max(0,vals[1][1]-vals[0][0]),viol_lower=max(0,vals[2][0]-vals[1][1]),viol_upper=max(0,vals[2][1]-vals[1][0]),deficit=np.maximum(0,B[i]-oo['s']).sum()))
    print('deviation',date,pr,i,vals,flush=True)
   pd.DataFrame(out).to_csv(D/'pr_pilot_eq.csv',index=False);pd.DataFrame(de).to_csv(D/'pr_pilot_dev.csv',index=False);pd.DataFrame(allbr).to_csv(D/'pr_pilot_br.csv',index=False)
if __name__=='__main__':run()

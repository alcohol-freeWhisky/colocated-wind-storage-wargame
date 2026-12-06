from run import *
rows=[]
for site,date,N,P,E,w,p,da in inputs():
 for grid in [False,True]:
  for rate in [5,20]:
   a=np.full(T,rate);K=.6*N
   n=solve(w,p,np.zeros(T),P,E,K,cap=0,grid=grid)
   for energy in ['floor','activation']:
    for line in ['net','resource']:
     c=solve(w,p,a,P,E,K,policy='compliant',grid=grid,energy_mode=energy,line_mode=line)
     f=solve(w,p,a,P,E,K,policy='compliant',fixed=np.full(T,.2*P),grid=grid,energy_mode=energy,line_mode=line)
     assert c and f
     rows.append(dict(site=site,date=date,grid=grid,rate=rate,energy_mode=energy,line_mode=line,flex_gain=c['net']-n['net'],fixed_cost=n['energy']-f['energy'],flex_award=c['award'],flex_poi_reliable=c['poi_reliable'],fixed_poi_reliable=f['poi_reliable']))
pd.DataFrame(rows).to_csv(D/'physical.csv',index=False)
rows=[]
for site,date,N,P,E,w,p,da in inputs():
 for rate in [5,20]:
  a=np.full(T,rate);K=.6*N;j=solve(w,p,a,P,E,K,grid=True,policy='compliant')
  for share in [.1,.2,.4]:
   f=solve(w,p,a,P,E,K,grid=True,policy='compliant',share=share)
   assert f and j['net']>=f['net']-1e-4
   wg=j['windprofit']-f['windprofit']; bg=j['batteryprofit']-f['batteryprofit'];assert abs(wg+bg-j['net']+f['net'])<1e-5
   rows.append(dict(site=site,date=date,rate=rate,share=share,joint=j['net'],quota=f['net'],joint_award=j['award'],quota_award=f['award'],wind_change=wg,battery_change=bg,surplus=wg+bg,lower_transfer=-bg,upper_transfer=wg,needs_transfer=wg<-1e-5 or bg<-1e-5))
pd.DataFrame(rows).to_csv(D/'allocation.csv',index=False)

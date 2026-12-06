from pathlib import Path
import base64,pandas as pd,numpy as np
D=Path(__file__).parent
res=[]
for row in (D/'europe_packed.txt').read_text().splitlines():
 country,month,h,s=row.split();expected=int(h);b=base64.b64decode(s+'='*((-len(s))%4));v=k=0;z=[];last=[0,0];h=2166136261
 for t in b:
  v+=(t&127)<<k;k+=7
  if not t&128:
   j=len(z)%2;last[j]+= -(v+1)//2 if v%2 else v//2;z.append(last[j]);h=((h^last[j])*16777619)&0xffffffff;v=k=0
 assert len(z)==672 and h==expected,(country,month,len(z),h,expected)
 x=np.array(z).reshape(-1,2);d=pd.DataFrame({'country':country,'timestamp':pd.date_range(f'2024-{month.zfill(2)}-01',periods=336,freq='h',tz='UTC'),'wind_proxy_100MW':x[:,0]/10,'price_eur':x[:,1]/100});res.append(d)
 print(country,month,d.wind_proxy_100MW.mean(),d.price_eur.mean())
pd.concat(res).to_csv(D/'europe_hourly.csv',index=False)

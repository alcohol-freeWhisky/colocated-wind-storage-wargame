import numpy as np, base64, pathlib, pandas as pd
p=pathlib.Path(__file__).parent
hashes=[1693209465,1416727533,3136200693,316175089,1439506849,4113156521]
rows=[]
for k,s in enumerate((p/'packed.txt').read_text().splitlines()):
 a=base64.b64decode(s+'='*((-len(s))%4)); it=iter(a); prev=[0]*7; h=2166136261; out=[]
 def get():
  n=0; b=0
  while True:
   v=next(it);n|=(v&127)<<b;b+=7
   if v<128:return n
 def unzz(n):return (n//2) if n%2==0 else -(n+1)//2
 for t in range(240):
  row=[]
  for i in range(7):
   z=get();base=prev[i]+unzz(z//2);rest=unzz(get()) if z%2 else 0
   v=base*(300 if i<5 else 100)+rest;prev[i]=base;h=((h^(v&0xffffffff))*16777619)&0xffffffff
   row.append(v/(12000 if i<5 else 40000))
  out.append(row)
 assert h==hashes[k],(k,h,hashes[k]);assert next(it,None) is None
 rows+=out
 print('verified chunk',k,'hash',h)
 dates=pd.date_range('2025-03-01','2025-04-30',freq='D').difference(pd.DatetimeIndex(['2025-03-09']))
arr=np.array(rows); df=pd.DataFrame(arr,columns=['W1','W2','W3','W4','W5','RT','DA']); df.insert(0,'hour',np.tile(np.arange(24),len(rows)//24));df.insert(0,'date',np.repeat(dates[:len(rows)//24].strftime('%Y-%m-%d'),24));df.to_csv(p/'anchor_hourly.csv',index=False)
print(df.shape)

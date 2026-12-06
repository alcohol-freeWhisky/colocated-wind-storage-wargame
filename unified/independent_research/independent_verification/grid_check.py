"""Independent enumerative toy check of the PR best-response bounds.
Integer/quarter-MW schedules are only a subset of the true continuous action space.
"""
import itertools,numpy as np
from proportional import best,evaluate
from audit import eta
W=np.array([2.,2.]); p=np.array([15.,100.]); S=np.array([2.,3.]); P=2.;E=3.;H=.4;K=3.; B=H/eta
choices=[]
for w in W:
    choices.append([(c,d,r) for c,d,r in itertools.product(np.arange(0,P+.001,.25),np.arange(0,P-H+.001,.25),np.arange(0,w+.001,.25)) if c+r<=w+1e-9 and c*d<1e-9])
for pr,mode in itertools.product([1,2],['planned','actual','relaxed']):
    v=-np.inf;count=0
    for aa in itertools.product(*choices):
        a=np.array(aa).T;c,d,r=a;sp=.5*E+np.cumsum(eta*c-d/eta)
        if min(sp)<-1e-8 or max(sp)>E+1e-8 or sp[-1]<.5*E-1e-8 or (mode=='planned' and min(sp)<B-1e-8):continue
        o=evaluate(W,p,a,S,K,P,E,H,pr)
        if mode=='actual' and min(o['s'])<B-1e-8:continue
        count+=1;v=max(v,o['U'])
    a,o,L,U,_=best(W,p,S,K,P,E,H,mode,pr,seconds=2,segments=(4,12,32),tol=.02)
    assert v<=U+1e-5 and L<=U+1e-5
    print(pr,mode,'grid_n',count,'grid_best',round(v,6),'continuous_L/U',round(L,6),round(U,6),flush=True)

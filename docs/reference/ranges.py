import numpy as np, json
N=400000
F={
'Unilateral takeover':[('P1',15,3,45,'cap'),('P2',20,3,60,'mis'),('C1',60,30,90,None),('C2',60,30,90,None),('C3',40,10,80,'cor'),('C4',50,15,85,None)],
'Dispersed takeover':[('P1',80,50,95,'dep'),('P2',10,2,40,'mis2'),('C1',10,2,35,None),('C2',30,10,70,'cor')],
'Coordinated takeover':[('P1',80,50,95,'dep'),('P2',10,2,40,'mis2'),('P3',50,20,80,None),('C1',12,2,40,None),('C2',35,10,75,'cor')],
'Incremental handover':[('P1',70,40,95,'dep'),('C1',35,10,70,None),('C2',1.5,0.2,10,'cor')],
'Entrenched totalitarianism':[('P1',15,3,40,'cap'),('C1',20,5,50,None),('C2',10,2,35,None),('C3',50,20,80,None)],
'Economic stratification':[('P1',50,25,80,'cap'),('C1',8,2,25,None),('C2',25,8,60,None),('C3',10,2,35,None)],
'Catastrophic invention':[('P1',70,40,95,'cap'),('C1',5,1,20,None),('C2',10,2,35,None),('C3',20,5,50,None)],
'Automated warfare':[('P1',70,50,90,None),('P2',25,8,60,None),('P3',40,15,75,'cap'),('C1',3,0.5,15,None),('C2',10,2,30,None)],
}
lg=lambda p:np.log(p/(1-p))
def run(rho,seed=7):
    rng=np.random.default_rng(seed)
    common={}
    out={}; tot=np.ones(N)
    for k,v in F.items():
        p=np.ones(N)
        for (_,b,l,h,g) in v:
            z=rng.standard_normal(N)
            if rho>0 and g:
                if g in('dep','mis2'):   # same premise in several families: one draw
                    if g not in common: common[g]=rng.standard_normal(N)
                    if g=='mis2':
                        if 'mis' not in common: common['mis']=rng.standard_normal(N)
                        # identical across dispersed/coordinated, correlated with unilateral P2
                        z=common[g]*np.sqrt(1-rho)+common['mis']*np.sqrt(rho)
                    else: z=common[g]
                else:
                    if g not in common: common[g]=rng.standard_normal(N)
                    z=np.sqrt(rho)*common[g]+np.sqrt(1-rho)*z
            b_,l_,h_=b/100,l/100,h/100
            s=np.where(z<0,(lg(b_)-lg(l_))/1.645,(lg(h_)-lg(b_))/1.645)
            p*=1/(1+np.exp(-(lg(b_)+z*s)))
        out[k]=p; tot*=1-p
    out['TOTAL']=1-tot
    return out
def stats(x):
    q=np.percentile(x,[5,25,50,75,95])*100
    return dict(lo=round(q[0],4),q25=round(q[1],4),mid=round(q[2],4),q75=round(q[3],4),hi=round(q[4],4),mean=round(x.mean()*100,4))
for rho in (0,0.7):
    o=run(rho)
    print('rho',rho)
    for k,x in o.items(): print(f"  {k:28s}",stats(x))
# stability across seeds for total
for s in (1,2,3):
    print(s, stats(run(0.7,s)['TOTAL']), stats(run(0,s)['TOTAL']))

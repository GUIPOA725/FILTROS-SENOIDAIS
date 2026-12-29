import math,csv,numpy as np, py_dss_interface as pd
d=pd.DSS(); X=np.load('C:/ATP/work/cabo_nativo/dss_in.npy'); H=[1,5,7,11,13,17,19,23,25,29,31,35,37,41,43,47,49]
c=lambda s:d.text(s)
def run(xr):
    r=6/math.sqrt(1+xr*xr); x=r*xr; err=[]
    L=['clear','set datapath=C:/ATP/work/cabo_nativo','new circuit.f basekv=13.8 pu=1.0 phases=3 bus1=mt mvasc3=100000 mvasc1=100000','set defaultbasefrequency=60',
    f'new transformer.t1 phases=3 windings=2 buses=(mt,bt.1.2.3.0) conns=(delta,wye) kvs=(13.8,0.38) kvas=(2000,2000) xhl={x} %loadloss={r} %noloadloss=0 %imag=0']
    for k,n in zip(range(3),(1,2,3)):
        I=X[k,0]; a0,g0=I[0]
        L+=[f'new spectrum.s{n} numharm={len(H)} harmonic=({" ".join(map(str,H))}) %mag=({" ".join(f"{100*a/a0:.6f}" for a,_ in I)}) angle=({" ".join(f"{g:.4f}" for _,g in I)})',
            f'new isource.i{n} bus1=bt.{n} phases=1 amps={a0/2**.5} angle={g0+180} frequency=60 spectrum=s{n}']
    L+=['new monitor.m element=transformer.t1 terminal=2 mode=0','set voltagebases=[13.8 0.38]','calcvoltagebases','solve','solve mode=harmonics']
    for l in L:
        e=c(l)
        if e: err.append((l[:50],e))
    f=c('export monitors m'); return f,err
for xr in (8,):
    f,err=run(xr); print(f,err); R=list(csv.reader(open(f.strip()))); print(R[0][:9]); print(len(R)-1)
    T={}
    for w in R[1:]: T[round(float(w[1]) if float(w[0])<=1.01 and float(w[1])>1 else float(w[1]))]=[float(z) for z in w[2:8]]
    print(list(T)[:20])
    print('h   ATP(V)A  DSS(V)A  dif%')
    for i,h in enumerate(H):
        k=next((q for q in T if q in(h,60*h)),None)
        if k is None: continue
        a=X[0,1][i][0]/2**.5; b=T[k][0]; print(h,round(a,3),round(b,3),round(100*(b/a-1),2))

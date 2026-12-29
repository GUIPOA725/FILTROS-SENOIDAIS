import csv,math,py_dss_interface as pd
d=pd.DSS(); SP={1:(100,-31.788),5:(37.66,107.4),7:(12.55,-126.9),11:(7.11,-93.2),13:(3.35,-50.2),17:(2.93,15.9),19:(1.67,45.)}
R3,X3=0.2217,3.326                                             # pu em 100 MVA (relatorio do PTW)
def roda(amp,cap):
    va={'b3':-60.,'b4':-30.}
    for it in range(12):
        L=['clear','set datapath=C:/ATP/work/cabo_nativo',f'new circuit.p basekv=13.8 pu=1 phases=3 bus1=b1 basemva=100 r1={R3*1.9044} x1={X3*1.9044} r0={R3*1.9044} x0={X3*1.9044}','set defaultbasefrequency=60',
        'new transformer.tm phases=3 windings=2 buses=(b1,b2.1.2.3.0) conns=(delta,wye) kvs=(13.8,4.16) kvas=(5000,5000) xhl=6.93 %loadloss=1.0 %noloadloss=0 %imag=0',
        'new transformer.t1 phases=3 windings=2 buses=(b2,b3.1.2.3.0) conns=(delta,wye) kvs=(4.16,0.48) kvas=(750,750) xhl=4.90 %loadloss=1.0 %noloadloss=0 %imag=0',
        'new transformer.t2 phases=3 windings=2 buses=(b2,b4) conns=(delta,delta) kvs=(4.16,0.48) kvas=(750,750) xhl=4.90 %loadloss=1.0 %noloadloss=0 %imag=0',
        'new spectrum.s6 numharm=7 harmonic=(%s) %%mag=(%s) angle=(%s)'%(' '.join(map(str,SP)),' '.join(str(a) for a,_ in SP.values()),' '.join(str(b) for _,b in SP.values()))]
        if cap: L.append(f'new capacitor.c bus1=b2 phases=3 kvar={cap} kv=4.16')
        for b in va:
            for n in (1,2,3): L.append(f'new isource.{b}{n} bus1={b}.{n} phases=1 amps={amp} angle={va[b]-31.788-120*(n-1)+180} frequency=60 spectrum=s6')
        for b,e,w in(('b1','tm',1),('b2','tm',2),('b3','t1',2),('b4','t2',2)): L.append(f'new monitor.{b} element=transformer.{e} terminal={w} mode=0')
        L+=['new monitor.itm element=transformer.tm terminal=1 mode=0','set voltagebases=[13.8 4.16 0.48]','calcvoltagebases','solve']
        for l in L:
            e=d.text(l)
            if e: print(l[:60],e)
        n=0
        for b in va:
            d.circuit.set_active_bus(b); x=d.bus.vmag_angle; new=x[1]; n=max(n,abs((new-va[b]+180)%360-180)); va[b]=new
        if n<1e-6: break
    d.text('solve mode=harmonics'); o={}
    for b in('b1','b2','b3','b4'):
        r=list(csv.reader(open(d.text(f'export monitors {b}').strip()))); T={round(float(w[1])):float(w[2]) for w in r[1:]}
        o[b]=(T,100*math.sqrt(sum(v*v for h,v in T.items() if h>1))/T[1])
    r=list(csv.reader(open(d.text('export monitors itm').strip()))); j=[c.strip() for c in r[0]].index('I1'); T={round(float(w[1])):float(w[j]) for w in r[1:]}
    o['itm']=(T,100*math.sqrt(sum(v*v for h,v in T.items() if h>1))/T[1]); return o
P={'C1/C2 com capacitor':(624.3,400,dict(b1=2.2372,b2=3.1829,b3=7.6350,b4=7.6348,itm=6.75)),'C3 sem capacitor':(637.4,0,dict(b1=3.2268,b2=4.6179,b3=11.2813,b4=11.2814,itm=7.86))}
for k,(a,c,ref) in P.items():
    o=roda(a,c); print(k)
    for b,v in ref.items(): print(f'  {b}: PTW {v:.3f} OpenDSS {o[b][1]:.3f} dif {100*(o[b][1]/v-1):+.1f}% | V1/I1 {o[b][0][1]*(3**.5 if b!="itm" else 1):.1f}')
    print('  B2 h11,h13 (V fase-fase):',[round(o['b2'][0][h]*3**.5,2) for h in(5,7,11,13,17,19)])

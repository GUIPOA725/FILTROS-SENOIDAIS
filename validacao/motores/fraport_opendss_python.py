import re
s=open('C:/PlataformaFILTROS/validacao/motores/fraport_opendss.py').read()
s=s.replace("X=np.load('C:/ATP/work/cabo_nativo/dss_in.npy');","X=np.load('C:/ATP/work/cabo_nativo/dss_in.npy'); RP=None;")
# mesma rede, com o resistor de 40X em paralelo com a dispersao (nas duas pontas do trafo, como no deck do ATP)
s=s.split('for xr in (8,):')[0]+'''
import math
# correcao do instante de referencia: tensao da fase A do ATP -> -30 graus menos a queda
th=X[0,1][0][1]; 
Z=0.38**2/2*0.06; s8=math.sqrt(65); R=Z/s8; Xl=Z*8/s8; src=1.9e-3*(0.38/13.8)**2
print('h  ATP  DSS  dif% | Python com 40X  dif%')
f,err=run(8); Rr=list(csv.reader(open(f.strip()))); T={round(float(w[1])):float(w[2]) for w in Rr[1:]}
sa=sd=sp=0
for i,h in enumerate(H[1:],1):
    a=X[0,1][i][0]/2**.5; I=X[0,0][i][0]/2**.5; z=R+1j*h*Xl; zp=1/(1/z+1/(40*Xl))+1j*h*src; p=abs(zp)*I; b=T[h]; sa+=a*a; sd+=b*b; sp+=p*p
    print(h,round(a,3),round(b,3),round(100*(b/a-1),1),'|',round(p,3),round(100*(p/a-1),1))
v=X[0,1][0][0]/2**.5; print('THDv ATP %.2f DSS %.2f Python-40X %.2f'%tuple(100*q**.5/v for q in(sa,sd,sp)))
'''
exec(s)

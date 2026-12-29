import sys,re,os,json;sys.path.insert(0,'C:/PlataformaFILTROS');sys.path.insert(0,'C:/PlataformaFILTROS/validacao/casan_erab'); os.chdir('C:/PlataformaFILTROS')
import numpy as np
from fsen import atp, atp_ativo as aa
G='C:/PlataformaFILTROS/gestao/saida/casan_erab/conf_v164/'; W='C:/ATP/work/cabo_nativo/'
s=open(G+'S0_C200_0.atp','rb').read(); n,k=re.subn(rb'/VDX(\d)',b'/493.3',s); open(W+'cvdx.atp','wb').write(n)
q=atp.rodar_atp(W+'cvdx.atp'); print('trocas',k,q['ok'])
a=json.load(open('validacao/casan_erab/alvo_medido.json')); m=next(a[k] for k in a if k.endswith('3inv'))
hs=(5,7,11,13,17,19,23,25,29,31,35,37); R={}
for nome,arq in(('atual',G+'S0_C200_0.pl4'),('ajuste',q['pl4'])):
    p=atp.ler_pl4(arq);D=p['dados'];r=R[nome]={}
    v=(np.array(D['V:DCQ1'],float)-np.array(D['V:DCN1'],float))[-200000:]; print(nome,'Vcc',v.mean().round(1),'pp',np.ptp(v).round(1))
    for f in 'ABC':
        x=[]
        for c in(f'V:BUS{f}',f'I:TR{f}-BUS{f}'):
            y=np.array(aa._ser(D,c),float)[-200000:]; x.append(np.abs(np.fft.rfft(y))*2/200000)
        V,I=x; o=lambda A,h:A[12*h]
        r[f]=(100*sum(o(V,h)**2 for h in range(2,51))**.5/o(V,1),100*sum(o(I,h)**2 for h in range(2,51))**.5/o(I,1),{h:o(I,h)/2**.5 for h in hs},{h:100*o(V,h)/o(V,1) for h in hs})
        l=[]
        for lo in(1500,2000,2500): l.append(round(float(np.sqrt(sum(V[int(lo/5):int((lo+500)/5)]**2)/2)),2))
        if f=='A': print('  bandas A 1,5/2/2,5 kHz',l,'medido 6.1/7.4/6.8')
        print('  ',f,'THDv %.2f (med %.2f) THDi %.2f (med %.2f)'%(r[f][0],m[f]['THDv'],r[f][1],m[f]['THDi']))
print('media das 3 fases: ordem | I medido atual ajuste | V%% medido atual ajuste'.replace('%%','%'))
for h in hs:
    g=lambda j,w:np.mean([R[w][f][j][h] for f in 'ABC']); mm=lambda c:np.mean([m[f][c][str(h)] for f in 'ABC'])
    print(h,*[round(z,2) for z in(mm('Ih'),g(2,'atual'),g(2,'ajuste'))],'|',*[round(z,2) for z in(mm('Vh'),g(3,'atual'),g(3,'ajuste'))])

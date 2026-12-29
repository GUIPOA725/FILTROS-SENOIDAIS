import sys,pickle;sys.path.insert(0,'C:/PlataformaFILTROS')
import numpy as np
from fsen import atp, atp_ativo as aa
def spec(y,fs,f1=60.):
    n=int(round(4*fs/f1)); out=[]
    for k in range(0,len(y)-n+1,n):
        A=np.abs(np.fft.rfft(y[k:k+n]))*2/n; out.append(A)
    return np.array(out)     # passo 15 Hz: indice 4 = 60 Hz
def res(nome,L):
    L=np.array(L); r=100*L/L[:,[4]]
    inter=[5,6,7,9,10,11,13,14,15,17,18,19]; tot=np.sqrt((r[:,inter]**2).sum(1)); th=np.sqrt((r[:,8:201:4]**2).sum(1))
    print(nome,'n',len(r),'| entre harmonicas 75-285 Hz, %% da fund: mediana %.2f (5%% %.2f, 95%% %.2f)'%(np.median(tot),*np.percentile(tot,[5,95])),'| THD mediana %.1f (5%% %.1f, 95%% %.1f)'%(np.median(th),*np.percentile(th,[5,95])),'I1',np.round(np.percentile(L[:,4],[5,50,95])/2**.5))
W='C:/ATP/work/cabo_nativo/'
for n,a in(('ATP atual ','C:/PlataformaFILTROS/gestao/saida/casan_erab/conf_v164/S0_C200_0.pl4'),('ATP ajuste',W+'cvdx.pl4')):
    D=atp.ler_pl4(a)['dados']
    for c in('I:TRA-BUSA','V:BUSA'):
        y=np.array(aa._ser(D,c),float)[-200000:]; m=200000//3; y=y[:m*3]
        res(n+' '+c,spec(y,1e6))
for q in('dj_geral_casan','inversor_500cv'):
    z=pickle.load(open('C:/PlataformaFILTROS/validacao/casan_erab/_dados/'+q+'.pkl','rb'))['W']; fs=z['fs']; caps=z['caps']; c0=caps[0]
    print(q,fs,z['spc'],len(caps),type(c0),(list(c0)[:12] if isinstance(c0,dict) else ''),{k:(np.shape(v) if not np.isscalar(v) else v) for k,v in list(c0.items())[:10]} if isinstance(c0,dict) else '')
    pickle.dump
    def canais(c):
        for k,v in c.items():
            if isinstance(v,dict):
                for kk,vv in v.items(): yield f'{k}.{kk}',vv
            else: yield k,v
    nomes=[k for k,v in canais(c0) if np.ndim(v)==1 and len(v)>200]
    print(nomes)
    for k in nomes:
        L=[]
        for c in caps:
            v=dict(canais(c)).get(k)
            if v is not None and len(v)>=4*z['spc']: L+=list(spec(np.array(v,float),z['spc']*60.))
        L=[x for x in L if x[4]>0]
        if L: res(q+' '+k,L)

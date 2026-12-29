import sys,json,time,shutil,os
sys.path.insert(0,"C:/PlataformaFILTROS"); os.chdir("C:/PlataformaFILTROS")
from fsen import casos_campo as cc, estudo_calibracao as ec
S="C:/Users/guila/AppData/Local/Temp/claude/s/418759187581/scratchpad/"
c=cc.carregar("casan_erab_chapeco"); out=[]
for rp in (100.,200.,400.):
    for cm in (100.,150.,200.):
        t0=time.time(); r=ec.varrer(c,{"C_mt_nf":[cm],"Rp_tr_fator":[rp]},S+"cal_rp",log=lambda *a:None)
        x=r[0]; out.append(x); json.dump(out,open(S+"rp_casan.json","w",encoding="utf-8"),default=str)
        d=x["detalhe"]; b={k:v for k,v in d.items() if k.startswith("banda")}; n=[abs(v) for k,v in d.items() if not k.startswith("banda")]
        print(rp,cm,"erro",x["erro_pct"],"THDv",x["THDv"],"baixa",round(sum(n)/len(n),1),b,round(time.time()-t0),"s",flush=True)
# Fraport sem filtro: troca so o resistor em paralelo com a dispersao
from fsen import atp, atp_ativo as aa
import numpy as np
W="C:/ATP/work/cabo_nativo/"; s=open(W+"base.atp","rb").read()
def med(p):
    q=atp.ler_pl4(p); t,D=q["t"],q["dados"]; o=[]
    for n in ("V:BUSA","I:BUSA-FDA"):
        f,A,_=aa.espectro_rms(t,aa._ser(D,n),60.); df=f[1]-f[0]; a=lambda h:A[int(round(60*h/df))]; o.append(100*sum(a(h)**2 for h in range(2,51))**.5/a(1))
    return o
print("Fraport 40",med(W+"base.pl4"),flush=True)
old=b"0.1713647752538"; assert s.count(old)==3
for rp in (100,200,400):
    new=("%.10f"%(0.1713647752538*rp/40)).encode().rjust(len(old))[:len(old)]
    open(W+f"rp{rp}.atp","wb").write(s.replace(old,new)); q=atp.rodar_atp(W+f"rp{rp}.atp"); print("Fraport",rp,q["ok"],med(q["pl4"]),flush=True)

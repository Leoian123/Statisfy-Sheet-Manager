# Le prove di scontro: abilità ed equipaggiamento insieme, senza la fortuna del dado

Documento vivo, aperto il 25/12/2026. Raccoglie scopo, metodo e risultati delle prove di bilanciamento fatte simulando scontri. Non decide regole:
**[A]** = parole dell'autore, **[I]** = proposta da confermare. **Finora lo scontro non è stato simulato**: le prove fatte (§6) guardano solo l'arma.

## 1. Lo scopo

**[A]** (25/12)
- «il fine non è distillare armi che rompono il gioco, ma armi che rendono gli scontri efficaci».
- «un'arma è solo uno dei tanti fattori, ci sono le abilità, le situazioni ed il dado».
- «Togliamo il dado dal calcolo, teniamo solo l'inferenza di abilità e equipaggiamento».

Che cosa ne segue **[I]**:
- **Si giudica lo scontro, non l'arma.** Non si cerca la combinazione con più danno: si cerca quali combinazioni danno uno scontro buono.
- **Un'arma non ha una resa da sola**: ha una resa in mano a qualcuno, con le sue abilità, contro qualcuno.
- **Le combinazioni estreme servono come allarme** per il Master, non come risultato da proporre.
- **Le situazioni che si sanno descrivere diventano scenari fissi** (§5): si prova tutto in ognuno e si guarda **dove** un'arma va bene, senza fonderli in un
  voto solo. **Quelle che non si prevedono**, come le trovate dei giocatori, restano fuori e si dichiarano: le giudica il Master (D10).

## 2. Che cos'è uno scontro efficace

**Ipotesi di lavoro**, che l'autore ha detto di usare per le prove (25/12: «Usa la tua ipotesi di scontro efficace»): **dura 4–6 turni, chi vince ha rischiato
davvero, e scegliere bene la mossa conta più dell'arma.** Non è una regola del gioco: si rivede con i risultati.

Per leggerla nei numeri **[I]**, soglie di partenza che si possono cambiare (D26): rischio = chi vince finisce fra il 20% e il 60% della vita; scelta contro arma =
passare dal ripetere un solo colpo allo scegliere bene toglie più turni che passare dall'arma tipica a quella in prova.

Che cosa misurare **[I]**:

| Misura | Che cosa dice | Segnale cattivo |
|---|---|---|
| Durata | quanti turni dura | finisce al primo turno, o non finisce |
| Rischio | quanta vita resta a chi vince | nessuno rischia, o chi perde non ha mai avuto speranza |
| Peso della scelta | la mossa migliore contro ripetere sempre la stessa | ripetere un solo colpo rende quanto scegliere bene |
| Contributo | quanto fa ciascuno del gruppo | uno fa tutto, gli altri guardano |
| Peso dell'arma | la stessa persona con l'arma tipica e con quella in prova | l'arma decide da sola, o non cambia niente |

L'ultima riga è la **forbice letta nello scontro**: oggi si legge solo dal danno (ALGORITMI, A20) e vale solo per le armi.

## 3. Togliere il dado: si mette la media al suo posto

Corretto il 25/12, con l'ok dell'autore: prima la strada principale era cancellare il dado, e la media stava accanto.

**Cancellare il dado toglie la fortuna, ma anche delle caratteristiche del personaggio.** Precisione, evasione, critico e blocco si vedono solo nei tiri: se si
colpisce sempre e non c'è critico valgono zero, e il conto pende sempre contro chi è agile. Fare più prove non lo corregge.

| Esempio, numeri inventati | Danno | Colpisce | Critico (× 2) | Dado cancellato | Alla media |
|---|---|---|---|---|---|
| Forte | 100 | 70% | 5% | 100 | 73,5 |
| Agile | 80 | 90% | 25% | 80 | 90 |

| Passo | Che cosa si fa | A che serve |
|---|---|---|
| **1. Alla media (il conto principale)** | ogni esito pesa per la sua probabilità; non si tira niente, il risultato è sempre uguale | confrontare tante combinazioni |
| 2. Con il dado, alla fine, solo sui casi sospetti | lo scontro si ripete molte volte e si guarda quanto cambia | trovare ciò che la media nasconde, come un colpo che uccide una volta su dieci |

Nel passo 2 l'arma tipica e quella in prova ricevono **gli stessi tiri**: la differenza viene dall'arma, non dalla fortuna.

**La media si fa sul danno arrivato, non prima della difesa.** La difesa si sottrae dopo il critico, con un minimo di 1 (`engine.deal`):

`danno medio = colpire × (1 − blocco) × [(1 − critico) × arrivato(danno) + critico × arrivato(2 × danno)]`

Con 20 danni, difesa 18 e critico 25%: giusto è 0,75 × 2 + 0,25 × 22 = 7. Fare prima la media (25) e poi togliere 18 dà ancora 7, ma con difesa 30 il giusto è
0,75 × 1 + 0,25 × 10 = 3,25 e l'altro conto dà 1. Lo sbaglio cresce contro chi è corazzato.

Nel motore i modi sono `real`, `min` e `max`: **un modo «medio» non c'è**. `engine.preview` (`backend/app/engine.py:3169`) risolve al minimo e al massimo, e in
quei modi il colpo va a segno senza critico né blocco (`Ctx.check`, `engine.py:263`): da solo è il dado cancellato. `rules.difficulty` conta già la probabilità di
colpire (D502). **La media c'è già**: `engine.atteso` dà il danno medio di un colpo a segno, con
critici prima della difesa e blocchi (scelta 5957; prima la stima sbagliava), e `gesto.stima` lo moltiplica per la probabilità di colpire.
Per far avanzare lo scontro turno per turno serve ancora altro: togliere quel danno medio alla vita fuori dal motore, o dare i tiri a mano ad `act` (`tiri`) e pesare gli esiti.
Gli effetti con una probabilità propria si trattano allo stesso modo; lo status che entra solo a volte va seguito nei due casi, o dichiarato.

## 4. Che cosa c'è già nel programma

| Pezzo | Dove | A che serve |
|---|---|---|
| Risolvere un'azione vera | `engine.act` (`engine.py:3077`), `engine.new_state`, `engine.start` | le abilità agiscono con le regole vere: niente formule ricopiate |
| Stima senza tirare | `engine.preview`; `gesto.stima` (`backend/app/gesto.py:433`) confronta ogni abilità sugli stessi bersagli | scegliere la mossa |
| Un colpo con l'arma | `engine.basic_attack` (`engine.py:2698`) | la mossa di confronto |
| L'ordine del danno | `engine.deal` (`engine.py:1495`) | bonus di chi colpisce, critico, marchio e vulnerabilità, resistenza, blocco, **difesa sottratta** (minimo 1), scudi |
| Avversari per livello | `rules.scala_del_livello` (`backend/app/rules.py:1225`), `rules.creature` | vita, danno, precisione ed evasione tipici |
| Difficoltà di un incontro | `rules.difficulty` (`rules.py:1461`) e le fasce `difficolta_…_max` | un metro già scritto: vita × danno di una parte contro l'altra |
| Le abilità | `backend/app/seme/catalogo.json`; le statistiche derivate sono dati | da contare quante hanno una meccanica utilizzabile |

Numeri del seme che servono: danno di una creatura = (10 + 6 × livello) × rarità; vita = (40 + 20 × livello) × rarità × taglia; critico × 2; colpire fra 5 e
95; turno di 6 secondi. Fasce: Banale sotto 0,1, Facile 0,3, Equilibrato 0,7, Difficile 1,5, Mortale 4.
Statistiche derivate: molt. fisico = 1 + Forza/100; difesa = Vitalità/10 + armatura × (1 + Vitalità/100); precisione = 70 + Destrezza/10;
evasione = Destrezza/20; critico = 5 + Destrezza/40, massimo 75.

**Da ricordare:** la difesa si **sottrae**, quindi tanti colpi piccoli e un colpo grosso non si equivalgono anche a pari danno totale.

## 5. Il metodo proposto [I]

1. **Personaggi**: 3–5 profili scritti a mano (guerriero, agile, mago, chi cura) a tre livelli, per esempio 10, 60 e 200. I punti da A19.
2. **Equipaggiamento**: l'arma tipica della fascia (A8, A12) e quella in prova; poi armatura e pozione, con lo stesso metro.
3. **Abilità**: poche per profilo, prese dal catalogo e risolte dal motore, con costi e ricariche veri.
4. **Scenari fissi**, con avversari dalla scala del livello: uno contro uno; un gruppo di deboli; uno con molta difesa, perché la difesa si sottrae; un turno di
   sorpresa. Ogni scenario ha il suo risultato.
5. **Chi sceglie la mossa**: ogni turno quella che rende di più fra quelle pagabili. È una regola semplice, non un giocatore bravo: le combinazioni che si
   preparano in più turni verranno sottovalutate, e va detto nel risultato.
6. **Una riga per prova**: scenario, profilo, livello, arma, requisiti, abilità, avversario, mosse fatte, turni, vita rimasta, danno di ciascuno.
7. **Togliere un pezzo alla volta**: tutto; senza l'arma in prova; senza una abilità. La differenza dice quanto pesa ciascuno, e quanto pesano **insieme**.
8. **Il dado solo alla fine**, sui casi sospetti (§3).

**Si parte in piccolo**: un livello, due profili, un avversario, arma tipica contro arma in prova. Si allarga solo se i numeri hanno senso a leggerli.

**Quando una prova è credibile**: due esecuzioni danno lo stesso risultato; un turno rifatto a mano torna; lo scontro tipico cade nella fascia
«Equilibrato»; un'arma più forte non accorcia mai la vita di chi la usa.

**Regole**: mai `backend/statisfy.db`; un DB di prova con `STATISFY_DB_URL` fuori da `backend/`, o nessun DB; nessuna modifica al motore per far tornare
una prova. I dati li produce il motore, non un modello linguistico. I dati di altri giochi (Wynncraft) non hanno una licenza chiara: non servono.

## 6. Le prove già fatte (25/12), solo sull'arma

Formule in [ALGORITMI.md](ALGORITMI.md) (A20, A21, A32), modello in [STUDIO_MATERIALI.md](STUDIO_MATERIALI.md), ricerca in
[STUDIO_FORBICE.md](STUDIO_FORBICE.md). Decisione: D678. Spada da 20 danni, Forza 15.

- **Senza un'ancora fra danni e requisiti**, tre materiali scritti male facevano salire il danno di chi è forte da 34 a 46 aggiungendo parti (da 2 a 8).
  I tre dell'autore (ferro, stagno, argento) erano già ancorati.
- **Con la forbice nella difficoltà**, gli stessi materiali si fermano a 33 fino a sei parti, per un grado IV che voglia riuscire almeno una volta su due.
- **La maestria va applicata sul totale del pezzo**: applicata riga per riga rompe l'ancora.
- **Limite di queste prove**: cercavano l'arma con più danno. Dicono che il sistema non esplode, **non** che gli scontri siano buoni.

## 7. Aperto

1. ~~Che cos'è uno scontro efficace?~~ Si prova con l'ipotesi del §2 (25/12); l'autore la conferma o la cambia davanti ai risultati.
2. ~~Precisione ed evasione, senza dado, non valgono nulla: va bene così?~~ Chiusa il 25/12: il conto è alla media, quindi valgono (§3).
3. Da verificare prima di partire: quante abilità del seme hanno una meccanica completa, e se `act` si può usare senza DB,
   con i tiri dati a mano.

## 8. Da dove riprendere

1. Fatto: l'ipotesi del §2. 2. Le due verifiche del punto 3. 3. La prova piccola del §5, in uno script fuori dal programma. 4. Risultati qui, nel §6, con la
data. 5. Solo dopo, tarare A20, A21 e A32: sono ancora **proposte**.

## 9. Gli script delle prove sull'arma

Stavano in una cartella temporanea: qui per poterli rifare. Vanno salvati uno accanto all'altro, fuori da `backend/`, e lanciati dalla radice del
progetto. Non aprono nessun DB.

`ancora.py`: `backend/.venv/Scripts/python -X utf8 <cartella>/ancora.py backend`

```python
import sys,itertools
sys.path.insert(0,sys.argv[1])
from app.calcolo import calcola
# (danno, FOR, DES, dur); i primi tre sono dell'autore
A={'Ferro':(5,10,0,0),'Stagno':(-10,-7,2,0),'Argento':(0,0,30,-2)}
B={**A,'Rame':(3,4,0,-2),'Osso':(2,-4,0,-5),'Legno nero':(-5,-6,0,2),'Ossidiana':(9,0,10,-6),'Cuoio':(-4,0,-5,2)}
V={**A,'Rame':(3,2,0,-2),'Osso':(2,-4,0,-4),'Legno nero':(-4,-6,0,4),'Ossidiana':(9,0,8,-5),'Cuoio':(-3,0,-10,2)}
PG={'forte':(40,10),'medio':(25,25),'agile':(15,45),'debole':(15,12)}
perd=lambda M:10/(9+M)
def somma(mx,mat): return [sum(mat[m][i] for m in mx) for i in range(4)]
def esito(mx,mat,M,modo):
    if modo=='riga': d,f,e,u=[sum((lambda v:v*perd(M) if ((v>0)==(i in(1,2)) and v) else v)(mat[m][i]) for m in mx) for i in range(4)]
    else:
        d,f,e,u=somma(mx,mat)
        if modo=='lenisce': f,e=[x*perd(M) if x>0 else x for x in(f,e)]
        if modo=='potenzia' and d>0: d=d/perd(M)
    return 20+d,max(0,15+f),max(0,e),10+u
def best(mat,M,modo,K,fd):
    b=(20,())
    for k in range(1,K+1):
        for mx in itertools.combinations_with_replacement(mat,k):
            d,f,e,u=esito(mx,mat,M,modo)
            if f<=fd[0]+1e-9 and e<=fd[1]+1e-9 and u>=5 and d>b[0]+1e-9: b=(round(d,1),mx)
    return b
short=lambda mx:'+'.join(f'{mx.count(m)} {m}' for m in dict.fromkeys(mx))
print("== solo i tre dell'autore",{n:[best(A,1,'netto',K,fd)[0] for K in(2,4,8,14)] for n,fd in PG.items()})
print('== miei vecchi, non ancorati',{n:[best(V,1,'netto',K,fd)[0] for K in(2,4,6,8)] for n,fd in PG.items()})
print('== ancorati, grado I',{n:[best(B,1,'netto',K,fd)[0] for K in(1,2,3,4,6,8)] for n,fd in PG.items()})
for n,fd in PG.items(): print('  ',n,'limite teorico',20+.5*(fd[0]-15)+.4*fd[1]+5,short(best(B,1,'netto',6,fd)[1]))
for M in(4,10):
    print('grado',M,'sconto su ogni riga',{n:[best(B,M,'riga',K,fd)[0] for K in(2,4,6,8)] for n,fd in PG.items()})
    for modo in('lenisce','potenzia'): print('grado',M,modo,{n:[best(B,M,modo,K,fd)[0] for K in(2,4,6,8)] for n,fd in PG.items()})
# ancora: danno - .5 FOR - .4 DES + 1 dur <= 0
for nome,mat in(('vecchi',V),('nuovi',B)): print(nome,{m:round(v[0]-.5*v[1]-.4*v[2]+v[3],1) for m,v in mat.items()})
r=lambda i,mx:[dict(tipo='somma',valore=B[m][i]) for m in mx]
mx=('Ferro','Ferro','Rame');print('calcolo vero',[calcola(b,r(i,mx))['valore'] for i,b in enumerate((20,15,0,10))],esito(mx,B,1,'netto'))
```

`forbice.py`: `backend/.venv/Scripts/python -X utf8 <cartella>/forbice.py`

```python
import math,itertools,random
LV=[1,25,60,120,200,300,400,500]
def liv(g):
    g=max(1,min(8,g));i=min(6,int(g)-1);return LV[i]+(LV[i+1]-LV[i])*(g-1-i)
def grad_liv(L):
    for i in range(7):
        if L<=LV[i+1]: return i+1+(L-LV[i])/(LV[i+1]-LV[i])
    return 8
g_rende=lambda d:max(0,1+math.log2(max(d,.01)/15))           # A8: il danno raddoppia a ogni rarita'
rende=lambda d:liv(g_rende(d))
def chiede(*req):                                       # A20 con il 40% dei punti liberi
    L=1
    while sum(max(0,r-(9+L)) for r in req)>.4*(20+10*(L-1)) and L<2000: L+=1
    return L
print('A12 rifatto dalla formula',[(r,chiede(r)) for r in(10,125,300,600,1000,1500,2000)])
print('danno->livello a cui rende',[(d,round(rende(d))) for d in(15,20,25,30,60,120,240,480,1000)])
for d,q in((1000,'livello 10'),(1000,'livello 100')): pass
def tiro(M,d,cache={}):
    k=(M,round(d))
    if k in cache: return cache[k]
    rnd=random.Random(7);n=0
    lo,hi=-max(0,40-4*M),20+max(0,20-2*M)
    for _ in range(1500):
        p=0
        while -3<p<3:
            m=20+35*math.sqrt(M)+rnd.uniform(lo,hi)-d
            if m<=-40: p=-3;break
            q=1 if abs(m)<20 else 2 if abs(m)<40 else 3
            p+=q if m>=0 else -q
        n+=p>=3
    cache[k]=n/1500;return n/1500
def diff(d,*req):
    a=max(1,g_rende(d));u=grad_liv(chiede(*req));return 30+20*a+20*max(0,a-u)
def riga(n,d,*req):
    D=diff(d,*req);print(f'{n:34} danno {d:5} req {str(req):12} rende {rende(d):4.0f} chiede {chiede(*req):4} forbice {rende(d)-chiede(*req):+5.0f} diff {D:4.0f} riesce I {tiro(1,D):.0%} IV {tiro(4,D):.0%} X {tiro(10,D):.0%}')
riga('nuda',20,15)
for n in(1,2,3,5,8): riga(f'{n} ferro',20+5*n,15+10*n)
riga("lega dell'autore",15,18,32)
riga('Unica tipica',240,1000);riga('Unica per Forza 300',240,300);riga('1000 danni, liv 10',1000,59);riga('1000 danni, liv 100',1000,500)
import re
src=open(__file__.replace('forbice.py','ancora.py'),encoding='utf8').read()
ns={};exec('\n'.join(l for l in src.split('\n') if l.startswith(('A=','B=','V='))),ns)
def cerca(mat,M,K,fd):
    b=(0,)
    for k in range(0,K+1):
        for mx in itertools.combinations_with_replacement(mat,k):
            d,f,e,u=[sum(mat[m][i] for m in mx) for i in range(4)]
            d+=20;f=max(0,15+f);e=max(0,e);u+=10
            if d<=0 or u<5 or f>fd[0] or e>fd[1] or d<=b[0]: continue
            if tiro(M,diff(d,f,e))>=.5: b=(d,f,e,k,'+'.join(f'{mx.count(x)} {x}' for x in dict.fromkeys(mx)))
    return b
for nome,mat in(('ANCORATI',ns['B']),('NON ancorati',ns['V'])):
    for M in(1,4):
        print(nome,'grado',M,{n:[cerca(mat,M,K,fd)[0] for K in(2,4,6)] for n,fd in(('forte',(40,10)),('debole',(15,12)))})
# maestria: le due strade su 2 ferro
for M in(1,4,10):
    q=10/(9+M);riga(f'2 ferro grado {M} alleggerisce',30,round(15+20*q));riga(f'2 ferro grado {M} potenzia',round(20+10/q),35)
```

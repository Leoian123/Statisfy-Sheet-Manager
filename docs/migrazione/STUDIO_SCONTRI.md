# Le prove di scontro: abilità ed equipaggiamento insieme, senza la fortuna del dado

Documento vivo, aperto il 25/12/2026. Raccoglie scopo, metodo e risultati delle prove di bilanciamento fatte simulando scontri. Non decide regole:
**[A]** = parole dell'autore, **[I]** = proposta da confermare. La prima prova di uno
scontro intero è del 25/12 (§6).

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

## 6. Le prove già fatte

### La prima prova di scontro (25/12)

Uno contro uno, alla media, con il motore vero e senza database. Script `scontro.py` (§9), circa 20 secondi.

**Chi**: due personaggi di livello 10, con 70 dei 110 punti liberi nella statistica principale e 40 in Vitalità: il **forte** (Forza 89, Destrezza 19) e l'**agile**
(Forza 19, Destrezza 89), 985 di vita, senza armatura. **Contro**: un nemico della scala del livello 10, 240 di vita, danno 56–84. **Armi**: tipica 20 danni
(la Spada di Ferro del seme), in prova 30 (due parti di ferro, A32). La spada in prova chiede Forza 35: l'agile non potrebbe usarla, quindi per lui si suppone
un'arma uguale che chiede Destrezza. **Mossa**: quella che rende di più fra le pagabili.

| Turni per vincere (vita rimasta) | Arma tipica | Arma in prova |
|---|---|---|
| **Forte**, ripete il colpo d'arma | 9,2 (54%) | 6,1 (70%) |
| Forte, sceglie: anche Attacco Possente | 7,7 (64%) | **5,1** (75%) |
| Forte, sceglie: anche Dardo arcano | 7,3 (64%) | 5,1 (75%) |
| **Agile**, ripete il colpo d'arma | 12,9 (42%) | 8,6 (61%) |
| Agile, sceglie: anche Colpo Furtivo | 12,9 (42%) | 8,6 (61%) |
| Agile, sceglie: anche Dardo arcano | 8,4 (61%) | 8,4 (61%) |

**Contro l'ipotesi del §2, oggi lo scontro non è efficace:**

| Ipotesi | Che cosa esce |
|---|---|
| Dura 4–6 turni | solo il forte con l'arma in prova che sceglie bene (5,1); gli altri da 6,1 a 12,9 |
| Chi vince ha rischiato (resta il 20–60% della vita) | solo i due che ripetono il colpo con l'arma tipica; chi gioca meglio rischia meno. L'agile al 61% è al limite |
| Scegliere conta più dell'arma | **no** per il forte: scegliere toglie 1,5 turni, l'arma 3,1. Per l'agile l'abilità di classe toglie zero |

**Perché:**
1. **Le mosse sono poche.** Di 32 abilità del seme 8 hanno una meccanica, 4 fanno danno e 2 curano. Scegliere vuol dire «usa l'Attacco Possente quando è pronto».
2. **Colpo Furtivo da solo non dà niente**: senza Invisibile è un colpo d'arma che costa Stamina, e nessuna delle 8 abilità rende invisibili.
3. **La Destrezza non aggiunge danno.** Il danno dell'arma cresce solo con la Forza. Gli «Attacchi per turno» (1 + Destrezza × 0,005) sono sulla scheda e nella
   stima della difficoltà (`rules.pg_power`), ma il motore non li legge: ognuno ha un'azione principale. Se contassero, i turni con l'arma tipica
   sarebbero circa 8,4 per il forte e 8,9 per l'agile (diviso a mano, non simulato).
4. **Il Dardo arcano ignora l'arma**: all'agile rende quanto l'arma in prova, e con il Dardo cambiare arma non serve più.

**Arma e abilità insieme** (forte): l'arma toglie 3,1 turni, la scelta 1,5, insieme 4,1. Meno della somma: si coprono a vicenda.

**La scala dei nemici ha un gradino al livello 25.** Colpo d'arma soltanto, arma tipica della rarità (il punto medio del seme), un nemico solo:

| Livello | Turni per vincere, forte / agile | Turni per cadere, forte / agile |
|---|---|---|
| 1 | 3,1 / 3,4 | 31 / 32 |
| 10 | 8,1 / 11,5 | 20 / 21 |
| 24 | 11,3 / 19,3 | 18 / 20 |
| **25** | **45,7 / 78,5** | **2,1 / 2,3** |
| 60 | 94 / 200 | 0,6 / 0,8 |

Al 25 il nemico tipico passa da Comune a Non comune, e vita e danno si moltiplicano per 8 (`esponente_rarita` 3); l'arma tipica solo per 2. Armature, abilità e gruppo
non sono contati e aiutano, ma non colmano un fattore così. Il numero lo cambia il Master (D506).

**Controlli**: due esecuzioni danno lo stesso risultato; un turno rifatto a mano torna (26,27 contro 26,20: la stima arrotonda le probabilità al punto intero);
con il dado vero, 200 scontri per caso, i turni medi distano al più 0,4 dal conto alla media contato a turni interi, tranne l'agile con
l'arma tipica (14,4 contro 13); e l'unico rischio di perdere è l'agile con l'arma tipica (2%). Un'arma più forte non accorcia mai la vita di chi la usa. A mano, la difficoltà del forte con l'arma tipica viene 0,51 e
quella dell'agile 0,69: «Equilibrato» per il programma, se non si contano gli attacchi per turno.

**Limiti**: un livello, un nemico, nessuna armatura, cura, pozione o compagno; la mossa si sceglie turno per turno; il danno della sfera Vis è trattato come magico
generico; i profili li ho scritti io. Dice dove guardare, **non** quali numeri mettere: A20, A21 e A32 non sono state toccate.

### Gli attacchi per turno (25/12)

Dopo D679. Stesse condizioni della prima prova, più un **misto** che divide i 70 punti fra Forza e Destrezza. Script `attacchi.py` (§9). Il colpo in più è solo un
colpo d'arma **[I]**. Turni per vincere con l'arma tipica, scegliendo fra le abilità di classe:

| | Attacchi | Oggi | Solo gli attacchi interi | **La parte che avanza si somma al turno dopo** |
|---|---|---|---|---|
| Forte | 1,09 | 7,7 | 7,7 | 7,7 |
| Agile | 1,45 | 12,9 | 12,9 | **9,0** |
| Misto | 1,27 | 9,1 | 9,1 | 7,6 |

- **Solo gli interi non cambia niente** fino a Destrezza 200: a livello 10 nessuno ci arriva.
- **Sommare al turno dopo** dà all'agile un secondo attacco due turni ogni cinque circa (al 3º, 5º, 7º, 9º…). Non si tira niente e si sa prima quando arriva.
- **Tirare a sorte** la parte che avanza dà quasi lo stesso con il dado vero (agile 9,2 turni contro 9,5), ma è un tiro in più ogni turno.
- **Contro un nemico corazzato** (difesa 10) l'agile resta indietro: 15,1 turni contro 9,7 del forte, perché la difesa si toglie a ogni colpo. È una differenza
  di stile, non un errore: l'arma in prova lo porta a 8,3.

**Ai livelli alti la formula del seme scappa** (danno a turno del solo colpo d'arma, in multipli del danno base):

| Livello | Forte | Agile | Misto | Attacchi dell'agile |
|---|---|---|---|---|
| 10 | 1,4 | 1,3 | 1,4 | 1,4 |
| 60 | 5,3 | 6,1 | 8,0 | 3,3 |
| 200 | 23,7 | 35,3 | **59,9** | 8,5 |

Forza e Destrezza si moltiplicano fra loro: al 200 chi divide i punti fa due volte e mezzo il danno del forte, e otto attacchi a turno al tavolo sono lenti. La derivata ha
già un **tetto** fra i suoi dati, come il critico: basta un numero, che il Master cambia (D26).

**Costruito il 25/12** (D680, scelte 5958–5960): la parte che avanza si somma, il massimo è 3. Rifatta con il motore vero, la prova dà gli stessi numeri del
prototipo: forte 7,7 turni, agile 9,0, misto 7,6 (con l'arma in prova 5,1, 6,3 e 5,1). Le tabelle qui sopra e quella della prima prova sono di prima.

**Corretto lo stesso giorno da D681: nessun massimo, si tara la Destrezza.** Turni per vincere a livello 10 (fra parentesi con l'arma in prova), con il motore vero,
secondo quanta Destrezza vale un attacco in più. Il forte resta a 7,7 (5,1).

| Destrezza per un attacco in più | Agile | Misto | Attacchi dell'agile ai livelli 10 / 60 / 100 / 200 | Misto contro forte al 200 |
|---|---|---|---|---|
| 200 (prima) | 9,0 (6,3) | 7,6 (5,1) | 1,4 / 3,3 / 4,8 / 8,5 | 2,5 volte il danno |
| 300 | 10,5 (6,8) | 8,2 (5,6) | 1,3 / 2,4 / 3,3 / 5,5 | 2,2 |
| **500 (nel seme, provvisorio)** | 11,5 (7,6) | 9,1 (6,1) | 1,2 / 1,9 / 2,5 / 4,0 | 1,9 |
| 1000 | 12,0 (8,6) | 9,1 (6,1) | 1,1 / 1,5 / 1,8 / 2,5 | 1,6 |

- **Un numero solo non sistema tutti i livelli**: ciò che calma i livelli alti toglie all'agile quasi tutto l'aiuto al 10.
- **Il misto resta avanti ai livelli alti anche senza attacchi in più** (1,25 volte al 200): viene da Forza, precisione e critico che si moltiplicano, non dagli attacchi.
- **[I]** Una formula che rallenta da sola (per esempio con la radice della Destrezza) terrebbe insieme i due estremi; il programma oggi non la sa scrivere.

### Con più mosse fra cui scegliere (26/12)

Stessi personaggi di livello 10, forte e agile, con la taratura di D681. Script `mosse.py` (§9). **Cinque mosse uguali per tutti**, tre o quattro turni di ricarica; quattro sono
**inventate solo per la prova** e non stanno nel seme: Attacco Possente (del seme, danno × 1,5); **Veleno** (15 danni a turno per 3 turni, ignora la difesa); **Affondo** (un colpo, doppio
su chi è avvelenato); **Stordire** (il nemico salta un turno, nessun danno); **Scudo** (assorbe 80).

**Il metodo cambia**: veleno, stordimento e scudo non si pesano con una formula alla media. Qui il motore tira davvero, ogni caso si rifà 200 volte e si fa la media. I turni sono interi
(circa mezzo in più rispetto alle tabelle sopra). «Sceglie» = l'ordine di preferenza che vince prima, fra i 326 possibili, cercato su certi tiri e misurato su altri. Precisione: circa
3 punti sulle vittorie, qualche decimo sui turni.

Turni per vincere; fra parentesi quante volte vince, se non è sempre:

| Situazione | Chi | Ripete, arma tipica | **Sceglie**, arma tipica | Ripete, **arma in prova** | Sceglie, arma in prova |
|---|---|---|---|---|---|
| Uno contro uno | forte | 10,3 | 7,9 | 7,2 | 5,8 |
| | agile | 12,6 (99%) | 8,4 | 8,1 | 6,9 |
| Corazzato (difesa 10) | forte | 13,1 (96%) | 8,9 | 8,5 | 6,4 |
| | agile | 17,8 (70%) | 10,1 | 11,0 | 7,7 |
| Tre deboli (un terzo di vita e danno) | forte | 13,1 | 10,4 | 8,7 | 6,9 |
| | agile | 14,0 | 10,6 | 10,6 | 8,2 |
| Pericoloso (danno doppio) | forte | 8,9 (54%) | 7,9 (80%) | 6,7 (85%) | 6,0 (94%) |
| | agile | 11,2 (34%) | 8,2 (82%) | 7,7 (83%) | 6,7 (96%) |
| **Corto e duro** (due terzi di vita, danno doppio) | forte | 6,7 (85%) | **5,5 (94%)** | 4,2 (98%) | 4,1 (99%) |
| | agile | 7,7 (83%) | **6,0 (98%)** | 6,0 (96%) | 5,0 (100%) |

- **Scegliere ora pesa quasi quanto l'arma, ma non di più.** Per l'agile la pareggia, e contro il corazzato la supera; per il forte resta un po' sotto. L'arma in prova fa il 50% di danno
  in più: è un salto grande.
- **Le mosse nuove servono soprattutto all'agile** (da 10,6 a 8,4 turni rispetto ad avere solo l'Attacco Possente; il forte da 8,4 a 7,9): il veleno non dipende dalla Forza.
- **Scegliere male costa**: con mosse a caso si va più piano che ripetendo il colpo (forte 12,0 contro 10,3), anche se si resta un po' più sani.
- **Stordire e Scudo allungano lo scontro**: contro il nemico normale tolgono 2–4 turni di velocità per pochi punti di vita. Servono quando si rischia davvero.
- **La durata e il rischio dipendono dal nemico più che dalle mosse.** Il nemico tipico del livello 10 ha troppa vita e picchia poco. «Corto e duro» è la sola situazione in cui, con l'arma
  tipica, chi sceglie finisce in 4–6 turni e rischia (vince il 94–98% e gli resta metà della vita).
- **[I]** Per l'ipotesi del §2 conviene quindi muovere prima la scala dei nemici (`creatura_vita_…`, `creatura_danno_…`), poi le armi. Non è stata toccata.

**Limiti**: un livello solo; le mosse e i loro numeri li ho scritti io, e un veleno più forte sposta tutto; chi sceglie segue un ordine fisso, non ragiona; nessun compagno né sorpresa.

**Trovato durante la prova, e corretto**: se il primo colpo di un'abilità abbatteva il bersaglio, il motore rifiutava tutta l'abilità (scelta 5961).

### I nemici ai vari livelli (26/12)

Domanda: quanta vita e quanto danno deve avere un nemico perché uno scontro uno contro uno duri 5 turni e resti metà della vita? Personaggi forte, agile e misto, arma tipica della rarità del
livello, le mosse della prova sopra (il veleno cresce con l'arma). Script `nemici.py`, `scala_nuova.py`, `gruppo.py` (§9). Il programma non è stato cambiato.

| Livello | Vita oggi | Vita che serve (forte / agile / misto) | Danno oggi | Danno che serve (forte / agile / misto) |
|---|---|---|---|---|
| 1 | 60 | 109 / 101 / 105 | 16 | 58 / 59 / 58 |
| 10 | 240 | 166 / 133 / 139 | 70 | 172 / 172 / 175 |
| 24 | 520 | 254 / 207 / 241 | 154 | 340 / 379 / 322 |
| **25** | **4.320** | 520 / 434 / 491 | **1.280** | 353 / 408 / 334 |
| 60 | 33.480 | 1.912 / 1.861 / 2.620 | 9.990 | 789 / 997 / 911 |
| 120 | 156.160 | 7.438 / 8.036 / 13.760 | 46.720 | 1.640 / 3.554 / 2.226 |
| 200 | 505.000 | 28.876 / 32.745 / 55.485 | 151.250 | 2.553 / 27.938 / 6.055 |

- **La vita giusta raddoppia a ogni rarità, come l'arma. Il danno giusto no**: cresce col livello, come la vita dei personaggi. Oggi un numero solo (`esponente_rarita`, 3) moltiplica tutti
  e due per 8, 27, 64, 125: nessun valore di quel numero li sistema insieme.
- **Oggi fino al 24 si vince sempre (al 10 in circa 7 turni con il 70% della vita, al 24 in circa 10 con metà), dal 25 da soli è impossibile** (0 vittorie su 200 fino al 120; al 200 solo l'agile, 2%).
- **Nemmeno il gruppo basta**: quattro personaggi contro un nemico solo della scala di oggi vincono il 43% delle volte al 25 (3 caduti su 4), il 50% al 40, mai al 60 e al 120, il 23% al 200.
  Al 24 lo stesso gruppo vince sempre, in due o tre round, senza caduti.

**Scala candidata [I]**: vita = (90 + 7,5 × livello) × 2^(grado della rarità − 1); danno = 45 + 12,5 × livello, senza rarità. Scontri interi, scegliendo bene, arma tipica
(vittorie, turni, vita rimasta contando 0 chi perde):

| Livello | Forte | Agile | Misto |
|---|---|---|---|
| 1 | 98%, 4,7, 55% | 97%, 4,7, 56% | 99%, 4,6, 56% |
| 10 | 94%, 4,7, 51% | 95%, 5,8, 43% | 93%, 5,4, 44% |
| 25 | 90%, 5,4, 44% | 96%, 5,6, 47% | 92%, 5,3, 43% |
| 60 | 90%, 5,6, 40% | 100%, 5,5, 60% | 98%, 4,5, 62% |
| 120 | 96%, 4,9, 51% | 100%, 5,0, 81% | 100%, 3,2, 82% |
| 200 | 96%, 4,4, 58% | 100%, 4,1, 96% | 100%, 3,0, 89% |

- **Fino al 60 circa tiene per tutti e tre**: 4,5–5,8 turni e un rischio vero. Il salto al 25 sparisce.
- **Oltre, agile e misto rischiano poco.** La precisione dei nemici è fissa (75) mentre l'evasione cresce con la Destrezza: al 200 l'agile viene colpito solo il 5% delle volte, il minimo.
  Alzare il danno non lo risolve: servirebbe una precisione che cresce col livello. Il misto resta il più forte perché Forza e Destrezza si moltiplicano.
- **Ripetere un colpo solo ora si paga**: fra i livelli 10 e 40 chi ripete vince il 59–91% delle volte, chi sceglie l'86–100%.

**Limiti**: nessuna armatura (il programma non ha un'armatura tipica per rarità; con l'armatura serve più danno); un nemico solo; il gruppo contro la scala candidata non è provato; la rarità è
quella tipica del livello: con la candidata un nemico più raro dello stesso livello avrebbe più vita ma non più danno.

### Solo sull'arma (25/12)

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
3. ~~Quante abilità sono utilizzabili, e `act` va senza DB?~~ Verificato il 25/12: 8 su 32 hanno una meccanica; il motore gira senza DB, con i valori di partenza
   delle regole e i tiri dati a mano.
4. ~~Gli «Attacchi per turno» devono contare in combattimento?~~ Sì (D679). La parte che avanza si somma al turno dopo, il di più
   è solo un colpo d'arma (D680); senza massimo, si tara la Destrezza (D681).
5. **I nemici tipici devono avere meno vita e picchiare di più?** *Provato a tutti i livelli il 26/12 (§6): fino al 24 meno vita dal 10 in su e più
   danno, dal 25 molto meno di entrambi. Da decidere: la rarità di un nemico moltiplica anche il danno, o solo la vita? Per separarle serve un numero in più nelle regole.*
6. **Il gradino del livello 25 è voluto?** *L'ipotesi «è per un gruppo» non regge: quattro personaggi perdono più di una volta su due (§6).*
7. **La precisione dei nemici deve crescere col livello?** *Oggi è fissa e ai livelli alti chi è agile non viene quasi mai colpito (§6).*

## 8. Da dove riprendere

1. Fatto: gli attacchi per turno sono nel motore (D680, D681). 2. Fatto: la prova con cinque mosse e cinque situazioni (§6); manca
la sorpresa. 3. Fatto: i nemici ai vari livelli e il gruppo contro la scala di
oggi. 4. Se l'autore l'accetta, la scala nuova; poi armatura e gruppo. 5. Solo dopo, tarare
A20, A21 e A32: sono ancora **proposte**.

## 9. Gli script delle prove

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

`scontro.py`: da `backend/`, `.venv/Scripts/python -X utf8 <cartella>/scontro.py`. Il DB che nomina non viene mai creato.

```python
"""Prova di scontro alla media, senza DB: si lancia da backend/ con .venv/Scripts/python -X utf8 <cartella>/scontro.py"""
import copy,json,os,random,re,sys
os.environ['STATISFY_DB_URL']='sqlite:///'+os.path.join(os.path.dirname(os.path.abspath(__file__)),'mai_creato.db').replace('\\','/')
sys.path.insert(0,os.getcwd())
from app import engine as E, mech as MECH, rules as R
voci=json.load(open('app/seme/catalogo.json',encoding='utf8'))['voci']
def abil(nome,grado=1):
    """La meccanica del seme; le risorse per codice, la sfera Vis come danno magico."""
    t=next(v for v in voci if v['tipo']=='abilita' and v['nome']==nome)['dati']['mech']
    def giro(x):
        if isinstance(x,dict):
            if '$voce' in x: return {'Mana':'MP','Stamina':'SP'}.get(x['$voce']['nome'],'magico')
            return {k:giro(v) for k,v in x.items()}
        return [giro(y) for y in x] if isinstance(x,list) else x
    t=giro(t); t['etichette']=[]
    m,err=MECH.parse(t); assert not err,err
    return {'nome':nome,'grado':grado,'efficacia':grado,'mech':MECH.dump(m)}
def derivate(st,arm):
    F,D,V,I=(st[k] for k in('FOR','DES','VIT','INT'))
    return {'hp':100+15*V,'mp':50+10*I,'sp':50+5*F+5*D,'arm':arm,'stat':{'precisione':70+D/10,'evasione':D/20,'critico':min(75,5+D/40),
      'moltFis':1+F/100,'moltMag':1+I/100,'difesa':V/10+arm*(1+V/100),'difesaMag':I/10,'blocco':0,'iniziativa':10+D/10}}
def profilo(chi,L,quota=.64):
    b=9+L; liberi=20+10*(L-1); a=round(liberi*quota)
    st=dict(FOR=b,DES=b,VIT=b+liberi-a,INT=b); st['FOR' if chi=='forte' else 'DES']+=a; return st
def stato(st,arma,kit,L,nem=None,arm=0):
    d=derivate(st,arm); k=nem or R.scala_del_livello(L)
    pg=E.combatant('pg','PG','alleati',d['hp'],mp=d['mp'],sp=d['sp'],arma=[arma,arma],stat_vals=d['stat'],abilita=[abil("Colpo d'arma"),*map(abil,kit)],attacco_base=False)
    n=E.combatant('n','Nemico','nemici',k['hp'],arma=k['arma'],stat_vals=k['stat_vals'])
    s=E.new_state([pg,n]); E.start(s,random.Random(1),tiri={'ini:pg':50,'ini:n':1}); assert E.current(s)['id']=='pg'; return s
def valori(s,memo=None):
    # memo: il valore di una mossa qui non cambia fra un turno e l'altro (niente status, niente effetti sulla vita)
    memo={} if memo is None else memo; c=E.current(s); b='n' if c['id']=='pg' else 'pg'; out=[]
    for ab in c['abilita']:
        az={'attore':c['id'],'abilita':E.kid(ab),'bersagli':[b]}
        if E.can_use(s,c,ab,E.mech_of(ab),False,False): continue
        k=(c['id'],az['abilita'])
        if k in memo: out.append((memo[k],ab['nome'],az)); continue
        p=E.preview(s,az)
        p_col=next((r['soglia'] for r in p['richieste'] if r['key'].startswith('colpo:')),100)
        memo[k]=E.atteso(s,az,p['richieste']).get(b,{}).get('danno',0)*max(0,min(100,p_col))/100
        out.append((memo[k],ab['nome'],az))
    return c,b,out
def scontro(s,sempre=None,dado=None,limite=60,memo=None):
    """Alla media se `dado` è None, altrimenti con i tiri di quel generatore. sempre = l'unica mossa usata."""
    s=copy.deepcopy(s); mosse=[]; memo={} if memo is None else memo
    while s['round']<=limite:
        c=E.current(s)
        s['registro'].clear(); c,b,v=valori(s,memo)
        v=[x for x in v if c['id']!='pg' or sempre in(None,x[1])]
        att,nome,az=max(v,key=lambda x:x[0]); t=s['combattenti'][b]; prima=t['hp']
        E.act(s,az,dado or random.Random(1),reactions=False,tiri=None if dado else {f'colpo:{b}':100})
        if dado is None: t['hp']=max(0,prima-att); t['vivo']=t['hp']>0
        if c['id']=='pg': mosse.append(nome); ultima=(prima/att if att else 1)
        if t['hp']<=0: 
            pg=s['combattenti']['pg']
            return dict(vince=c['id']=='pg',turni=s['round']-1+(min(1,ultima) if c['id']=='pg' else 1),interi=s['round'],vita=pg['hp']/pg['hp_max'],mosse=mosse,resta_n=s['combattenti']['n']['hp']/s['combattenti']['n']['hp_max'])
        E.next_turn(s,random.Random(1))
    return dict(vince=False,turni=limite,interi=limite,vita=1,mosse=mosse,resta_n=1)
def dice(s,sempre,n=200):
    memo={}; r=[scontro(s,sempre,random.Random(i),memo=memo) for i in range(n)]
    w=[x for x in r if x['vince']]
    return f"vince {len(w)/n:.0%} turni {sum(x['interi'] for x in w)/max(1,len(w)):.1f} ({sorted(x['interi'] for x in w)[len(w)//10] if w else '-'}–{sorted(x['interi'] for x in w)[len(w)*9//10] if w else '-'}) vita di chi vince {sum(x['vita'] for x in w)/max(1,len(w)):.0%}"
if __name__=='__main__':
    # controllo a mano di un turno
    s=stato(profilo('forte',10),20,['Attacco Possente'],10); _,_,v=valori(s); d=derivate(profilo('forte',10),0)['stat']
    mano=20*d['moltFis']*(d['precisione']-6)/100*(1+d['critico']/100); assert abs(v[0][0]-mano)<.01*mano,(v[0],mano); print('un turno a mano',round(mano,2),'motore',round(v[0][0],2))
    KIT={'forte':['Attacco Possente'],'agile':['Colpo Furtivo']}
    L=10
    for chi in('forte','agile'):
        st=profilo(chi,L); print('\n==',chi,st,{k:round(x,1) for k,x in derivate(st,0)['stat'].items()},'vita',derivate(st,0)['hp'])
        for arma,nome in((20,'tipica'),(30,'in prova')):
            for et,kit,sempre in(("solo colpo d'arma",KIT[chi],"Colpo d'arma"),('sceglie, abilità di classe',KIT[chi],None),('sceglie, più Dardo arcano',KIT[chi]+['Dardo arcano'],None)):
                s=stato(st,arma,kit,L); r=scontro(s,sempre); assert r==scontro(s,sempre)
                from collections import Counter
                print(f"{nome:9}{et:28} vince {r['vince']!s:5} turni {r['turni']:.1f} vita {r['vita']:.0%} {dict(Counter(r['mosse']))} | dado: {dice(s,sempre)}")
    print('\n== la scala dei nemici: colpi per abbattere e per cadere (senza abilità, arma tipica della rarità)')
    for L in(1,5,10,15,20,24,25,60,120,200):
        k=R.scala_del_livello(L); arma=R.weapon_base_mid(R.rarity_for_level(L)); o=[]
        for chi in('forte','agile'):
            s=stato(profilo(chi,L),arma,[],L); _,_,v=valori(s); E.next_turn(s,random.Random(1)); _,_,w=valori(s)
            o.append((round(k['hp']/v[0][0],1),round(s['combattenti']['pg']['hp_max']/w[0][0],2)))
        print(L,'nemico vita',k['hp'],'danno',k['arma'],'arma PG',arma,'(turni per vincere, per cadere) forte',o[0],'agile',o[1])
```

`attacchi.py`: accanto a `scontro.py`, si lancia allo stesso modo.

```python
"""Gli «Attacchi per turno» in combattimento: tre modi, sopra scontro.py. Si lancia da backend/ come scontro.py"""
import copy,random,sys,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from scontro import *
def misto(L,q=.64):
    b=9+L;lib=20+10*(L-1);a=round(lib*q); return dict(FOR=b+a//2,DES=b+a-a//2,VIT=b+lib-a,INT=b)
def prof(chi,L): return misto(L) if chi=='misto' else profilo(chi,L)
def lotta(s,att,modo,sempre=None,dado=None,memo=None,limite=80):
    """modo: 'no' | 'interi' (solo la parte intera) | 'conto' (la parte che avanza si somma al turno dopo) | 'dado' (la parte che avanza è una probabilità).
    Il colpo in più è solo un colpo d'arma."""
    s=copy.deepcopy(s); memo={} if memo is None else memo; avanza=0; colpi=0
    while s['round']<=limite:
        s['registro'].clear(); c=E.current(s); pg=c['id']=='pg'; giri=1
        if pg and modo!='no':
            avanza=(avanza if modo=='conto' else 0)+att-1+1e-9; extra=int(avanza); avanza-=extra
            if modo=='dado' and (dado or random).random()<avanza: extra+=1
            giri+=extra; c['azioni']['principale']=giri
        for g in range(giri):
            c,b,v=valori(s,memo)
            if pg: v=[x for x in v if (g==0 and sempre in(None,x[1])) or x[1]=="Colpo d'arma"]
            a,_,az=max(v,key=lambda x:x[0]); t=s['combattenti'][b]; prima=t['hp']
            E.act(s,az,dado or random.Random(1),reactions=False,tiri=None if dado else {f'colpo:{b}':100})
            if dado is None: t['hp']=max(0,prima-a); t['vivo']=t['hp']>0
            colpi+=pg
            if t['hp']<=0:
                q=s['combattenti']['pg']; f=(g+min(1,prima/a))/giri if a else 1
                return dict(vince=pg,turni=s['round']-1+(f if pg else 1),vita=q['hp']/q['hp_max'],colpi=colpi)
        E.next_turn(s,random.Random(1))
    return dict(vince=False,turni=limite,vita=1,colpi=colpi)
if __name__=='__main__':
    KIT={'forte':['Attacco Possente'],'agile':['Colpo Furtivo'],'misto':['Attacco Possente']}
    A=lambda st:1+st['DES']*.005
    for dif in(0,10):
        print('\nlivello 10, difesa del nemico',dif)
        nem=copy.deepcopy(R.scala_del_livello(10)); nem['stat_vals']['difesa']=dif
        for chi in KIT:
            st=prof(chi,10)
            for arma in(20,30):
                s=stato(st,arma,KIT[chi],10,nem); r=[]
                for m in('no','interi','conto'):
                    for et,se in(('ripete',"Colpo d'arma"),('sceglie',None)): x=lotta(s,A(st),m,se); r.append(f"{m} {et} {x['turni']:.1f} ({x['vita']:.0%})")
                print(f'{chi:6} arma {arma} attacchi {A(st):.2f}',' | '.join(r))
    print('\ncontrollo: con il dado vero, arma 20, sceglie')
    for chi in KIT:
        st=prof(chi,10); s=stato(st,20,KIT[chi],10); print(chi,end=' ')
        for m in('conto','dado'):
            memo={}; x=[lotta(s,A(st),m,None,random.Random(i),memo) for i in range(100)]; print(m,f"turni {sum(y['turni'] for y in x)/100:.1f} vince {sum(y['vince'] for y in x)}%",end=' | ')
        print()
    print('\ndanno medio a turno del solo colpo d\'arma, diviso per il danno base (niente difesa)')
    for L in(1,10,25,60,120,200,400):
        o=[]
        for chi in KIT:
            st=prof(chi,L); _,_,v=valori(stato(st,1000,[],L)); u=v[0][0]/1000; o.append(f"{chi}: {A(st):.1f} attacchi, senza {u:.1f}, con {u*A(st):.1f}")
        print(L,' | '.join(o))
```

`dopo.py`: la stessa prova con i colpi in più dati dal motore. Per rifarla servono gli altri due accanto.

```python
"""La prova di scontro con gli attacchi in più dati dal motore (D679, D681). Accanto a scontro.py e attacchi.py, da backend/."""
import copy,random,sys,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from scontro import *
from attacchi import prof
KIT={'forte':['Attacco Possente'],'agile':['Colpo Furtivo'],'misto':['Attacco Possente']}
def lotta(s,limite=80):
    s=copy.deepcopy(s); memo={}
    while s['round']<=limite:
        s['registro'].clear(); c=E.current(s); pg=c['id']=='pg'; g=0; n=1+c['azioni'].get('attacco',0)
        while True:
            c,b,v=valori(s,memo)
            if not v or (not pg and g): break
            a,_,az=max(v,key=lambda x:x[0]); t=s['combattenti'][b]; prima=t['hp']
            E.act(s,az,random.Random(1),reactions=False,tiri={f'colpo:{b}':100}); t['hp']=max(0,prima-a); t['vivo']=t['hp']>0
            if t['hp']<=0:
                q=s['combattenti']['pg']; return pg,s['round']-1+((g+min(1,prima/a))/n if pg else 1),q['hp']/q['hp_max']
            g+=1
        E.next_turn(s,random.Random(1))
OGNI=float(sys.argv[1]) if len(sys.argv)>1 else 500  # quanta Destrezza vale un attacco in più (D681)
for chi in KIT:
    for arma in(20,30):
        st=prof(chi,10); s=stato(st,arma,KIT[chi],10); s0=s['combattenti']['pg']; s0['stat']['attacchi']=1+st['DES']/OGNI
        E.start(s,random.Random(1),tiri={'ini:pg':50,'ini:n':1}); v,t,h=lotta(s); print(chi,arma,v,round(t,1),f'{h:.0%}')
```

`status_prova.py`, poi `mosse.py`: la prova con cinque mosse, circa cinque minuti (`mosse.py 10 200`, e volendo i nomi delle situazioni). Il primo legge gli status di partenza con il
database temporaneo dei test e li salva accanto.

```python
"""Una volta sola, da backend/: legge gli status di partenza come i test (DB temporaneo) e li salva accanto, per mosse.py."""
import os,pickle,sys
sys.path[:0]=[os.getcwd(),os.path.join(os.getcwd(),'tests')]
from conftest import status_seed
pickle.dump(status_seed(),open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'status.pkl'),'wb'))
```

```python
"""La prova di scontro con più abilità, scritte solo per la prova. Il motore vero, con il dado, ogni scontro rifatto molte volte e poi la media.
Accanto a scontro.py e attacchi.py, dopo status_prova.py; si lancia da backend/. Le abilità e i numeri sono inventati per la prova: non stanno nel seme."""
import copy,itertools,os,pickle,random,sys
from concurrent.futures import ProcessPoolExecutor
QUI=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,QUI)
from scontro import E,MECH,R,abil,derivate
from attacchi import prof
from app.mech_templates import E as Ef,F,M
STATUS=pickle.load(open(os.path.join(QUI,'status.pkl'),'rb')); ARMA="Colpo d'arma"; OGNI=500
def ab(nome,m):
    x,err=MECH.parse(m); assert not err,(nome,err); return {'nome':nome,'grado':1,'efficacia':1,'mech':MECH.dump(x)}
cd=lambda n:{'valore':n,'unita':'turni'}
def mosse():
    return [abil('Attacco Possente'),
     ab('Veleno',M(Ef('status_applica',F('fissa',min=15,tipo='Veleno'),status='Veleno',stack=1,turni=3),tipo='skill',mp=10,cooldown=cd(3),tiro_colpire=True)),
     ab('Affondo',M(Ef('danno',F('arma',tipo='fisico'),scaling=[{'da':'stack','status':'Veleno','passo':100,'max':100}]),tipo='skill',mp=15,cooldown=cd(3),tiro_colpire=True)),
     ab('Stordire',M(Ef('status_applica',status='Stordito',turni=1),tipo='skill',mp=15,cooldown=cd(4),tiro_colpire=True)),
     ab('Scudo',M(Ef('scudo',F('fissa',min=80),lato='se',turni=3),tipo='skill',mp=15,cooldown=cd(4),tiro_colpire=False))]
NOMI=[a['nome'] for a in mosse()]
SCEN={'normale':(1,1,1,0),'corazzato':(1,1,1,10),'tre deboli':(3,1/3,1/3,0),'pericoloso':(1,1,2,0),'corto e duro':(1,2/3,2,0)}  # quanti, vita, danno, difesa
def stato(chi,arma,sc,L=10):
    st=prof(chi,L); d=derivate(st,0); d['stat']['attacchi']=1+st['DES']/OGNI; n,v,dan,dif=SCEN[sc]; k=R.scala_del_livello(L)
    pg=E.combatant('pg','PG','alleati',d['hp'],mp=d['mp'],sp=d['sp'],arma=[arma,arma],stat_vals=d['stat'],abilita=[abil(ARMA),*mosse()],attacco_base=False)
    nem=[E.combatant(f'n{i}',f'Nemico {i}','nemici',k['hp']*v,arma=[x*dan for x in k['arma']],stat_vals={**k['stat_vals'],'difesa':dif}) for i in range(n)]
    s=E.new_state([pg,*nem],status=STATUS); E.start(s,random.Random(1),tiri={'ini:pg':50,**{f'ini:n{i}':1 for i in range(n)}}); assert E.current(s)['id']=='pg'; return s
def ha(c,nome): return any(x['nome']==nome for x in c['status'])
def utile(nome,c,t):
    """Non si rimette ciò che c'è già; l'affondo si tiene per chi è avvelenato."""
    return {'Veleno':not ha(t,'Veleno'),'Scudo':not ha(c,'Scudo'),'Affondo':ha(t,'Veleno'),'Stordire':not ha(t,'Stordito')}.get(nome,True)
def scontro(s0,ordine,seme,limite=60,conta=None):
    """ordine = le mosse in ordine di preferenza (poi il colpo d'arma); 'caso' = una qualsiasi fra quelle pagabili."""
    s=copy.deepcopy(s0); rnd=random.Random(seme); P=s['combattenti']['pg']; ABI={a['nome']:a for a in P['abilita']}
    while s['round']<=limite:
        s['registro'].clear(); c=E.current(s)
        for _ in range(12):
            vivi=[x for x in s['combattenti'].values() if x['lato']=='nemici' and x['vivo']]
            if not vivi or not P['vivo']: break
            if c['id']!='pg':
                if _: break
                E.act(s,{'attore':c['id'],'abilita':E.kid(c['abilita'][0]),'bersagli':['pg']},rnd,reactions=False); continue
            t=vivi[0]; lista=[ARMA]+NOMI if ordine=='caso' else [*ordine,ARMA]
            ok=[n for n in lista if (ordine=='caso' or utile(n,c,t)) and not E.can_use(s,c,ABI[n],E.mech_of(ABI[n]),False,False)]
            if not ok: break
            n=rnd.choice(ok) if ordine=='caso' else ok[0]
            if conta is not None: conta[n]=conta.get(n,0)+1
            E.act(s,{'attore':'pg','abilita':E.kid(ABI[n]),'bersagli':['pg' if n=='Scudo' else t['id']]},rnd,reactions=False)
        if not P['vivo'] or not any(x['vivo'] for x in s['combattenti'].values() if x['lato']=='nemici'): break
        E.next_turn(s,rnd)
        if not P['vivo'] or not any(x['vivo'] for x in s['combattenti'].values() if x['lato']=='nemici'): break
    return P['vivo'] and s['round']<=limite,s['round'],max(0,P['hp'])/P['hp_max']
def media(s,ordine,semi):
    """vittorie, turni (chi perde conta come una sconfitta: turni solo di chi vince), vita rimasta (0 a chi perde)"""
    r=[scontro(s,ordine,i) for i in semi]; w=[x for x in r if x[0]]
    return len(w)/len(r),sum(x[1] for x in w)/max(1,len(w)),sum(x[2] for x in w)/len(r)
ORDINI=[o for n in range(6) for o in itertools.permutations(NOMI,n)]
def caso(a):
    chi,arma,sc,semi1,semi2=a; s=stato(chi,arma,sc); prove=range(10**6,10**6+semi1); fine=range(semi2)
    # si sceglie l'ordine su certi dadi e lo si misura su altri: così non vince il più fortunato
    v=[(o,media(s,o,prove)) for o in ORDINI]
    def meglio(k): return max([o for o,_ in sorted(v,key=lambda x:k(x[1]),reverse=True)[:12]]+[('Attacco Possente',)],key=lambda o:k(media(s,o,range(2*10**6,2*10**6+semi1*5))))
    out={'ripete':((),media(s,(),fine)),'solo Possente':(('Attacco Possente',),media(s,('Attacco Possente',),fine)),'a caso':('caso',media(s,'caso',fine))}
    for et,k in(('sceglie: presto',lambda m:(round(m[0],1),-m[1])),('sceglie: illeso',lambda m:m[2])):
        o=meglio(k); out[et]=(o,media(s,o,fine))
    return chi,arma,sc,out
if __name__=='__main__':
    import time; t=time.time(); s1,s2=(int(x) for x in(sys.argv[1:3] or(12,300)))
    casi=[(c,a,sc,s1,s2) for sc in(sys.argv[3:] or SCEN) for c in('forte','agile') for a in(20,30)]
    with ProcessPoolExecutor(max(1,min(8,(os.cpu_count() or 4)-2))) as ex:
        for chi,arma,sc,out in ex.map(caso,casi):
            print(f'\n{sc} | {chi} | arma {arma}')
            for k,(o,m) in out.items(): print(f'  {k:16} vince {m[0]:4.0%}  turni {m[1]:4.1f}  vita {m[2]:4.0%}  {"" if o in((),"caso") else " > ".join(o)}')
    print(round(time.time()-t),'s')
```

`nemici.py`, `scala_nuova.py` e `gruppo.py`: i nemici ai vari livelli, circa un minuto ciascuno.

```python
"""Quanta vita e quanto danno deve avere un nemico, livello per livello, perché uno scontro uno contro uno duri 5 turni e a chi vince resti metà
della vita. Accanto a mosse.py; da backend/. Il veleno cresce con l'arma: metà del colpo medio fra forte e agile, come a livello 10."""
import sys,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import mosse as X
from mosse import *
MEGLIO={'forte':('Attacco Possente','Veleno','Affondo'),'agile':('Veleno','Attacco Possente','Affondo'),'misto':('Attacco Possente','Veleno','Affondo')}
def arma_di(L): return R.weapon_base_mid(R.rarity_for_level(L))
def crea(chi,L,vita,danno,arma=None):
    """danno = la media dell'arma del nemico; le altre statistiche sono quelle della scala di oggi."""
    st=prof(chi,L); d=derivate(st,0); d['stat']['attacchi']=1+st['DES']/OGNI; base=arma_di(L); arma=arma or base; k=R.scala_del_livello(L)
    vel=.5*base*sum(derivate(prof(c,L),0)['stat']['moltFis'] for c in('forte','agile'))/2
    m=mosse(); m[1]=ab('Veleno',M(Ef('status_applica',F('fissa',min=round(vel,1),tipo='Veleno'),status='Veleno',stack=1,turni=3),tipo='skill',mp=10,cooldown=cd(3),tiro_colpire=True))
    pg=E.combatant('pg','PG','alleati',d['hp'],mp=d['mp'],sp=d['sp'],arma=[arma,arma],stat_vals=d['stat'],abilita=[abil(ARMA),*m[:3]],attacco_base=False)
    n=E.combatant('n0','Nemico','nemici',vita,arma=[danno*.8,danno*1.2],stat_vals=k['stat_vals'])
    s=E.new_state([pg,n],status=STATUS); E.start(s,random.Random(1),tiri={'ini:pg':50,'ini:n0':1}); return s
def bisez(f,a,b,giri):
    """f cresce; a e b sono gli estremi, si cerca in scala logaritmica."""
    for _ in range(giri):
        m=(a*b)**.5
        if f(m)<0: a=m
        else: b=m
    return (a*b)**.5
def giusto(chi,L,n=80):
    s=crea(chi,L,1,1); P=s['combattenti']['pg']; colpo=arma_di(L)*P['stat']['moltFis']; semi=range(n)
    v=bisez(lambda x:media(crea(chi,L,x,0.001),MEGLIO[chi],semi)[1]-5,colpo,colpo*30,8)
    d=bisez(lambda x:.5-media(crea(chi,L,v,x),MEGLIO[chi],semi)[2],P['hp_max']*.02,P['hp_max']*2,8)
    return v,d
def riga(a):
    L,chi=a; return L,chi,*giusto(chi,L)
if __name__=='__main__':
    LIV=(1,5,10,20,24,25,40,60,100,119,120,200); casi=[(L,c) for L in LIV for c in('forte','agile','misto')]
    with ProcessPoolExecutor(8) as ex: r={(L,c):(v,d) for L,c,v,d in ex.map(riga,casi)}
    for L in LIV:
        k=R.scala_del_livello(L); od=sum(k['arma'])/2
        print(f"L{L:3} oggi vita {k['hp']:7} danno {od:7.0f} |"," | ".join(f"{c}: vita {r[L,c][0]:6.0f} (×{r[L,c][0]/k['hp']:.2f}) danno {r[L,c][1]:5.0f} (×{r[L,c][1]/od:.2f})" for c in('forte','agile','misto')),flush=True)
```

```python
"""La scala dei nemici di oggi e quella candidata, con gli scontri interi. Accanto a nemici.py; da backend/."""
import sys,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from nemici import *
def oggi(L): k=R.scala_del_livello(L); return k['hp'],sum(k['arma'])/2
def candidata(L): return (90+7.5*L)*2**(R.rarity_info(R.rarity_for_level(L))['grade']-1),45+12.5*L
def riga(a):
    L,chi=a; out=[]
    for et,f,o,m in(('oggi',oggi,MEGLIO[chi],1),('ripete',candidata,(),1),('sceglie',candidata,MEGLIO[chi],1),('ripete arma+50%',candidata,(),1.5),('sceglie arma+50%',candidata,MEGLIO[chi],1.5)):
        v,d=f(L); x=media(crea(chi,L,v,d,arma_di(L)*m),o,range(200)); out.append(f'{et}: {x[0]:4.0%} {x[1]:4.1f}t {x[2]:3.0%}')
    return f'L{L:3} {chi:5} '+' | '.join(out)
if __name__=='__main__':
    print('vince, turni di chi vince, vita rimasta (0 a chi perde)')
    with ProcessPoolExecutor(8) as ex:
        for r in ex.map(riga,[(L,c) for L in(1,5,10,24,25,40,60,119,120,200) for c in('forte','agile','misto')]): print(r,flush=True)
```

```python
"""Quattro personaggi (due forti, un agile, un misto) contro un nemico solo della scala di oggi. Accanto a nemici.py; da backend/."""
import sys,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from nemici import *
def uno(L,seme,s0,chi):
    s=copy.deepcopy(s0); rnd=random.Random(seme); C=s['combattenti']; n=C['n0']
    vivi=lambda:[c for k,c in C.items() if k!='n0' and c['vivo']]
    while s['round']<=60 and n['vivo'] and vivi():
        s['registro'].clear(); c=E.current(s)
        if c is n: E.act(s,{'attore':'n0','abilita':E.kid(n['abilita'][0]),'bersagli':[rnd.choice(vivi())['id']]},rnd,reactions=False)
        else:
            A={a['nome']:a for a in c['abilita']}
            for _ in range(8):
                ok=[x for x in(*MEGLIO[chi[c['id']]],ARMA) if utile(x,c,n) and not E.can_use(s,c,A[x],E.mech_of(A[x]),False,False)]
                if not ok or not n['vivo']: break
                E.act(s,{'attore':c['id'],'abilita':E.kid(A[ok[0]]),'bersagli':['n0']},rnd,reactions=False)
        if n['vivo'] and vivi(): E.next_turn(s,rnd)
    return not n['vivo'],s['round'],4-len(vivi()),n['hp']/n['hp_max']
def riga(L):
    k=R.scala_del_livello(L); chi={}; cs=[]
    for i,x in enumerate(('forte','forte','agile','misto')):
        c=copy.deepcopy(crea(x,L,1,1)['combattenti']['pg']); c.update(id=f'p{i}',nome=f'P{i}',rif=f'p{i}'); c.pop('ini',None); chi[c['id']]=x; cs.append(c)
    n=E.combatant('n0','Nemico','nemici',k['hp'],arma=k['arma'],stat_vals=k['stat_vals']); s=E.new_state([*cs,n],status=STATUS)
    E.start(s,random.Random(1),tiri={'ini:n0':1,**{f'ini:p{i}':50 for i in range(4)}}); r=[uno(L,i,s,chi) for i in range(100)]
    return f"L{L:3} vince il gruppo {sum(x[0] for x in r)}% round {sum(x[1] for x in r)/100:.1f} caduti {sum(x[2] for x in r)/100:.1f} su 4, vita rimasta al nemico {sum(x[3] for x in r)/100:.0%}"
if __name__=='__main__':
    with ProcessPoolExecutor(7) as ex:
        for x in ex.map(riga,(10,24,25,40,60,120,200)): print(x,flush=True)
```

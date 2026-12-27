# Tre abilità nuove: coprire, trattenere, avvelenare

Proposta da importare: `abilita.json` (3 abilità e i 3 status che usano). Sono valori di partenza (D26).
Le prove passano dalle rotte vere su DB temporanei, con PG del seme: Deniel per la skill, Eric per l'incantesimo e il miracolo, contro creature di livello 1, 110 e 200 o 400, ai gradi I, V e X.

## 1. Coprire di spalla (skill, Difesa): protezione

**Che cos'è.** Una reazione: chi la usa si mette davanti a un compagno e prende il colpo al suo posto. Fino alla fine del suo prossimo turno è Resistente ai danni fisici.

**Numeri.** 15 Stamina, ricarica 2 turni. Resistenza 15 × (1 + 10% per grado): 16,5% al I, 22,5% al V, 30% al X.

**Da dove viene.** Proteggere è un'abilità, una reazione con «reindirizza» (D547). La Stamina è quella di Attacco Possente (`backend/app/seme/catalogo.json:5501`, 15 SP e ricarica 3); lo status è Resistente del seme (`catalogo.json:8250`). Luogo: Fjordi del Crepuscolo, `statisfy/Ambientazione.txt:48`.

**Prove.**

| Colpo più forte del nemico | Compagno | Chi copre, senza resistenza | grado I | V | X |
|---|---|---|---|---|---|
| liv. 1: 19 | 0 | 1 | 1 | 1 | 1 |
| liv. 110: 804 | 0 | 753 | 620 | 572 | 512 |
| liv. 200: 1452 | 0 | 1401 | 1161 | 1074 | 965 |

- Per confronto, con gli stessi 15 SP Attacco Possente di Deniel aggiunge 375 danni (752 → 1127).
- Il secondo nemico dello stesso round non apre la finestra. Quando torna pronta la resistenza è già scaduta, quindi le due non si sommano.
- Rifiutata al proprio turno; con 14 Stamina la finestra non si apre.
- Casi limite: un'area nemica su due compagni finisce tutta su chi copre. Si può usare anche quando il bersaglio è chi la usa, e allora vale come parata.
- La finestra si apre anche su una cura nemica: coprendola, la cura è tornata a chi l'ha lanciata (50 HP) e chi copre non ha guadagnato nulla.

**Cambiato dopo le prove.** I numeri no. La descrizione ora dice che si prende tutto il colpo, anche ad area, e che «vale anche se il colpo era già diretto a te».

## 2. Fango che trattiene (incantesimo, Aqua + Terra, livello 2): controllo

**Che cos'è.** Fino a tre nemici vicini finiscono nel fango per 3 turni: non si spostano, non schivano e perdono precisione. Possono agire. Quando il fango finisce da sé lascia «Fango asciutto» per 3 turni, e in quel tempo l'incantesimo non fa presa.

**Numeri.** 90 Mana, ricarica 1 turno e lancio in 2 turni, tutti dalla regola (D465, D395). Precisione −11 al grado I, −15 al V, −20 al X.

**Da dove viene.** `statisfy/Magic.txt.txt:539`: «Aqua + Terra: fango che imprigiona (livello 2)». «Impantanato» deriva da Immobilizzato (`catalogo.json:7595`) ma dura 18 secondi invece di 12. Luogo: Paludi di Mistral, `Ambientazione.txt:35`.

**Prove.**

| Bersaglio | Evasione | Kelvin lo colpisce | Lui colpisce Kelvin: prima → I / V / X |
|---|---|---|---|
| liv. 1 | 5 → 0 | 95% → 95% | 50% → 39 / 35 / 30% |
| liv. 110 | 16 → 0 | 95% → 95% | 50% → 39 / 35 / 30% |
| liv. 400 | 40 → 0 | 79% → 95% | 50% → 39 / 35 / 30% |

- Su quattro bersagli indicati ne prende al massimo tre. Il tiro per colpire resta: contro il livello 400 a volte sono serviti da 2 a 4 lanci per prendere il nemico osservato.
- L'effetto arriva alla fine del turno successivo a quello del lancio e dura 3 turni del bersaglio.
- Rifiutato in ricarica e sotto i 90 Mana.
- Con le sfere al grado I si lancia lo stesso, a 30 Mana e in overcast. In una prova con la bozza l'intensità è uscita dimezzata (5,5 invece di 11).
- Interruzione a metà del lancio (D433, D454): il Mana si paga quando il lancio comincia e, se si interrompe, non torna; nessuno status.
  - Un colpo a chi lancia non interrompe: Eric ha perso 571 HP e il fango è arrivato lo stesso.
  - Interrompono il Master («interrompi»), un'abilità che stordisce e una con l'effetto «interrompi»: niente fango, 90 Mana persi. Le ultime due sono abilità di sola prova, perché il seme non ne ha.
  - La ricarica di 1 turno parte con il lancio e finisce con quel turno: chi è interrotto può ricominciare al suo primo turno libero.
  - Chi cade a 0 HP non completa il lancio.
- Indicando un compagno come bersaglio, il programma non rifiuta: il fango è andato sull'unico nemico.

**Cambiato dopo le prove.**
- **Fango asciutto.** Prima: rilanciandolo di continuo un nemico restava nel fango 19 turni su 20. Dopo, con il fango a 2 turni: 6 o 7 su 20. Era un blocco senza fine per 90 Mana a volta.
- **Durata del fango: 2 → 3 turni.** Chi lancia spende 2 turni. Nelle prove d'insieme il gruppo perdeva il 33% della vita con il fango a 2 turni e il 29% con quello a 3; i round restano 9,2. Rilanciato di continuo tiene un nemico 10 turni su 20, metà esatta: oltre non si va senza allungare Fango asciutto.
- **Dosi di Impantanato.** Prima senza tetto, ora al massimo una.

## 3. Dose lenta (miracolo di Venenum): danno nel tempo

**Che cos'è.** Un veleno che non fa nulla subito e poi danneggia a ogni inizio turno per 4 turni.

**Numeri.** 25 Mana, ricarica 2 turni. Potenza a 25, b 0,05, c 1: 25 a turno al grado I, 125 al V, 250 al X. Con 200 di Fede 35 al grado I.

**Da dove viene.** Costo di Cura Minore (`catalogo.json:3585`, 40–60 HP per 25 MP). Il rapporto fra a, b e c è quello di Cura (`catalogo.json:3473`, 50 / 0,1 / 1): con 200 di Fede salgono tutte e due di 1,4 volte. Lo status deriva da Veleno (`catalogo.json:8832`). Venenum: `Ambientazione.txt:186`. Mysteria: `statisfy/Supplemento.txt:752`.

**Prove.**

| Grado | Danno totale in 4 turni | Quota della vita, liv. 110 (2240) | Quota, liv. 400 (8040) |
|---|---|---|---|
| I | 100 | 4% | 1% |
| V | 500 | 22% | 6% |
| X | 1000 | 45% | 12% |

- Un nemico di livello 1 (60 HP) muore al terzo scatto al grado I, al primo dal V. Il Dardo arcano di Eric lo uccide subito, già al grado I.
- Il Dardo arcano di Eric fa 231–463 al grado I con 20 Mana. La differenza viene dal suo moltiplicatore magico (15,42), che i miracoli non usano: Cura Minore resta il metro del costo.
- La stima del programma non dà un numero per gli status («Nessun numero: effetto di status o di controllo»): i valori qui sopra sono misurati in scontro.
- Rifiutata in ricarica e sotto i 25 Mana. Un secondo tiro mancato non aggiunge veleno.

**Cambiato dopo le prove.** Una dose sola invece delle 10 ereditate da Veleno. Prima, rilanciandola per 20 round si arrivava a 10 dosi insieme: 150 a turno al grado I, e al X fino a 1050 a turno, abbastanza da uccidere un livello 400. Dopo resta una dose: rilanciata per 20 round lo scatto massimo è 25 al grado I e 250 al X.

**Potenza: a 15 → 25, b 0,03 → 0,05.** Valeva meno di un attacco base. Valore di un'azione di Eric contro un Lupo di prateria (25 tiri, potenza vecchia):

| Livello | Attacco base | Dose V | Dose X |
|---|---|---|---|
| 60 | 410 | 243 | non misurata |
| 120 | 1430 | 276 | 552 |

Con la Dose nuova, misurato: 405 a livello 60 (grado V), 460 (V) e 920 (X) a livello 120. È alla pari con l'attacco base a 60 (410), sotto a 120 (1.430).

## In uno scontro vero

Prove d'insieme: 4 PG a livello 60 contro Annegato, 2 Iene e Grumo, 12 scontri per caso, scarto ±2-3 punti. La Dose è misurata con la potenza vecchia (15) e con quella finale (25).

| Caso | Round | Vita persa dal gruppo |
|---|---|---|
| solo equipaggiamento nuovo | 7,5 | 24% |
| con Fango a 2 turni | 9,2 | 33% |
| con Fango a 3 turni | 9,2 | 29% |
| con Dose lenta (a 15) | 9,4 | 33% |
| con Dose lenta (a 25, quella finale) | 9,4 | 36% |
| con tutte e tre, valori finali | 10,2 | 32% |
| solo equipaggiamento del seme | 10,0 | 34% |
| con Coprire di spalla | 8,3 | 30% |

- In uno scontro breve il controllo e la protezione costano turni e non battono l'attacco puro: nessuna delle tre migliora il risultato del solo equipaggiamento.
- Coprire di spalla sceglie chi prende il danno, non lo riduce per il gruppo.
- Un nemico che provoca, come l'Annegato di torba, attira su di sé la Dose, ed è immune.

## Gli status a scontro chiuso

Scontro chiuso con gli status addosso a Kelvin, Deniel e Connor, poi tempo fatto passare dalla rotta del Master (`/api/tempo/avanza`), un secondo alla volta.

| Status | Secondi rimasti alla chiusura | Scaduto al secondo |
|---|---|---|
| Resistente | 6 | 6 |
| Impantanato | 12 | 12, e lascia Fango asciutto |
| Fango asciutto, nato fuori dallo scontro | 18 dalla nascita | 30 |
| Fango asciutto, già addosso | 18 | 18 |
| Veleno a lento rilascio, grado X | 24 | 24 |

- Il veleno scatta ai secondi 6, 12, 18 e 24, 250 per volta: 1000 in tutto. Un'ora passata in un colpo solo dà gli stessi 1000 e non lascia nulla addosso.
- Due scatti in scontro e due fuori: sempre 1000.
- Non è servita nessuna correzione.

## Pezzi che il motore non ha

- La durata di uno status e il numero dei bersagli non crescono con il grado: cresce solo l'intensità. Nessuna delle tre lo promette.
- Una reazione non può dire «solo se il colpo è diretto a un altro» o «solo contro un attacco». Per questo Coprire di spalla vale anche come parata e si apre anche su una cura.

## Difetti del programma incontrati

- La finestra di reazione mandata al client non è fatta come il suo modello: `backend/app/engine.py:3183` manda `uso` nullo, `stordire` e `tiri` e non manda `interrompibile`; il modello è in `backend/app/risposte/scontri.py:368-385`. Il controllo gira solo nei test. Nello script delle prove questa sola differenza è taciuta, altrimenti ogni reazione si fermerebbe lì.
- La «Res. veleni» della scheda (`catalogo.json:673`) non riduce il danno da Veleno: Connor ha 179% e ha subito 250 su 250. La chiave non compare in nessun file Python di `backend/app`.

- Stordito messo a mano dal Master (`backend/app/routers/scontri.py:1382`) non interrompe un lancio in corso: Eric ha saltato il turno e il fango è arrivato lo stesso. Lo stesso status messo da un'abilità lo interrompe (`backend/app/engine.py:1906`).
- «Concentrazione spezzata» (`catalogo.json:7016`) dice «Il lancio è stato interrotto», ma nessuna interruzione la applica: è giusto per D454, e il testo può trarre in inganno. `REGOLE/abilita.md` non dice che cosa interrompe un lancio né che il Mana si perde: la regola sta solo in D433 e D454.

## Non provato

- La Fede nel seme non c'è: per la prova la statistica è stata creata nel DB temporaneo.

## Da confermare

1. Coprire di spalla: 30% di resistenza al grado X con ricarica 2, e che valga anche come parata.
2. Fango che trattiene: 3 turni di Fango asciutto, cioè al più metà dei turni nel fango.
3. Dose lenta: la potenza (a 25, b 0,05). Al grado X toglie 1000 HP per 25 Mana, il 45% di una creatura di livello 110.
4. I legami con i luoghi: le fonti nominano i Fjordi, le Paludi, Venenum e Mysteria, ma non dicono che queste abilità vengano da lì.

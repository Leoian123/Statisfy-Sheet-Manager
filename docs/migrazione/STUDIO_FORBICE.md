# La forbice fra potenza e requisiti: che cosa esiste già

Ricerca del 24/12/2026, portata nel progetto il 25/12. Non decide nulla: le proposte in fondo sono per l'autore. «A20» qui è quella del
24/12, che misurava il primo livello possibile; quella di oggi è in [ALGORITMI.md](ALGORITMI.md).

## Che cosa ne resta nella misura proposta il 25/12

| Lo studio dice | La misura in livelli (A20) |
|---|---|
| nessuno ha una misura fra potenza e requisiti | resta una cosa nostra, da provare al tavolo |
| le coppie di A12 chiedono circa il 40% dei punti liberi | il 40% viene da lì: ritrovare i livelli di A12 è un controllo, non una prova |
| se la curva viene dagli oggetti che si giudicano, la forbice dice solo quanto uno si scosta dagli altri | è così: «rende» si legge sulla nostra scala delle rarità, quindi dice quanto un'arma si scosta da quella tipica |
| mostrare più numeri: primo livello possibile, livello di ogni classe, quota di punti | la fascia è una (D657), e gli altri numeri le stanno accanto |
| misurare la resa in uno scontro di riferimento, per arma, armatura e pozione | **manca**: oggi si legge solo il danno |
| tenerla come informazione, non ricavarne i requisiti | i requisiti restano scelti da chi crea; la forbice decide quanto è difficile il lavoro (D658, D678) |

**Come leggere le fonti.** **[V]** = ho aperto io la pagina e controllato il punto citato (non tutta la pagina).
**[S]** = l'ha letta solo un subagente. **[E]** = solo estratto o sintesi di un motore di ricerca. **[I]** = deduzione o conto mio.

## Risposta diretta: risolto in parte

- **Risolto: dalla potenza a un livello.** Alcuni giochi riducono le proprietà di un oggetto a un numero e lo legano a un livello.
- **Risolto: «questa build può usarlo? qual è la migliore?»** È un calcolo, e i giocatori hanno programmi che lo fanno.
- **Non trovato: una misura del rapporto fra potenza e requisiti** su personaggi che dividono in modo diverso lo stesso
  bilancio. Non ho trovato nemmeno il «primo livello possibile» di A20 o la forbice in livelli.

«Non trovato» vale per circa 50 ricerche, in inglese, su articoli accademici, blog di progettisti, wiki, forum e GitHub.
Due articoli vicini al tema non si sono aperti (in fondo): potrebbero cambiare il quadro.

## 1. C'è un metodo per dare un costo ai requisiti?

Ce ne sono quattro, e nessuno risolve il caso intero.

| Metodo | Che cosa fa | Che cosa manca |
|---|---|---|
| **Sconto fisso** ([Pathfinder 1](https://legacy.aonprd.com/coreRulebook/magicItems/magicItemCreation.html)) [V] | chiedere una skill toglie circa il 10% al prezzo, chiedere una classe o un allineamento il 30% | sconto uguale per tutti, senza spiegare da dove viene |
| **Curva dei costi** ([Schreiber, lezione 3](https://gamebalanceconcepts.wordpress.com/2010/07/21/level-3-transitive-mechanics-and-cost-curves/)) [V] | ogni limite è un costo, anche «solo certe classi»; si ricava confrontando oggetti uguali in tutto tranne una cosa | non dice che cosa fare se il limite pesa solo ad alcuni |
| **Budget dell'oggetto** ([WoW, ricostruito dai giocatori](https://everquest.allakhazam.com/wiki/Itemization_Formulas_(WoW))) [V] | punti da spendere secondo livello, qualità e posto; per molti oggetti bassi il livello dell'oggetto è quello richiesto + 5 | il conto non contiene requisiti di statistica; la pagina stessa dubita dei suoi valori |
| **Prezzo dentro un ottimizzatore** ([Wynncraft, programma di un giocatore](https://github.com/szVM3K/builderwynncraft)) [V] | mentre cerca la build migliore, dà un prezzo ai requisiti di ogni oggetto secondo i punti che restano | il prezzo vale per quella build e quell'obiettivo: serve a cercare, non a dire se l'oggetto è equo |

**Wynncraft è il parente più vicino.** Dà [2 punti liberi a livello, fino a 200, su cinque
abilità](https://wynncraft.wiki.gg/wiki/Skill_Points) [V], e gli oggetti chiedono punti in quelle abilità. Il programma
scarta un oggetto solo se un altro rende almeno uguale, **non chiede di più** e non dà meno punti [V]. È ciò che dice il
README: il codice non l'ho letto.

Altri due indizi:
- Old School RuneScape nel 2021 ammise che molti requisiti non rispecchiavano la forza degli oggetti e li corresse
  [a giudizio, senza formula](https://oldschool.runescape.wiki/w/Update:Equipment_Rebalancing) [S].
- Nel gioco da tavolo HERO vale il principio che [un limite che non ti limita non vale
  punti](https://www.herogames.com/forums/topic/104116-conditional-power-limitation-question/) [E]. È il problema del
  guerriero che «paga» con la Forza, e lì lo risolve il giudizio del Master.

## 2. Come si confrontano oggetti di tipo diverso?

- **Punti di budget**: WoW usa un moltiplicatore per posto (petto 1; collo 0,55) [V]. Danno dell'arma e armatura seguono però
  [formule a parte](https://warcraft.wiki.gg/wiki/Stat_budget) [V].
- **Prezzo in monete**: Pathfinder 1 mette tutto in oro [S]. È una convenzione, non una misura.
- **Quanto migliora il risultato**: si prova lo stesso personaggio con e senza l'oggetto. Raidbots, uno strumento per WoW,
  avverte che i [pesi fissi per statistica](https://support.raidbots.com/article/66-beware-of-stat-weights) cambiano appena
  cambia l'equipaggiamento e ignorano gli effetti speciali: meglio provare l'oggetto vero [S].

La terza è l'unica scala che vale davvero per ogni tipo **[I]**: turni per vincere o per cadere, in uno scontro di riferimento.
Per una pozione bisogna anche dire quante se ne usano a scontro.

## 3. Come si modella la ripartizione dei punti?

**Non con una gaussiana sul totale**, che è uguale per tutti. Nemmeno con una gaussiana per statistica: la somma è fissa,
quindi se una sale un'altra scende **[I]**.

- **Archetipi, la prova più diretta.** [Lim e Harrell, 2015](https://people.csail.mit.edu/culim/lim2015revealing.pdf) [V]:
  190 giocatori dividono 27 punti fra 6 attributi. Bastano tre archetipi (chierico intelligente, combattente fisico, ladro
  carismatico), e ogni personaggio è una miscela dei tre. Limiti: solo creazione, niente livelli né oggetti.
- **Gruppi.** Uno studio su The Division 2 trova [nove build](https://www.aminer.cn/pub/5ff882f691e011c832671381/categorical-clustering-applied-to-the-discovery-of-character-builds-in-tctd-the) [E].
- **Dirichlet**, la distribuzione classica per quote che sommano a 1: nessun uso trovato sui punti di un personaggio. Nella
  forma semplice non descrive bene due statistiche che salgono insieme **[I]**.

L'idea dell'autore di una ripartizione tipica per classe è quindi la più sostenuta. La distribuzione può servire dopo,
**attorno** a ogni profilo.

## 4. Dataset

Nessuno scaricato. Nessuno contiene insieme oggetti, requisiti, build e risultati degli scontri.

| Dataset | Contenuto e dimensione | Licenza e condizioni | Che cosa misurerebbe |
|---|---|---|---|
| [Wynncraft, oggetti](https://docs.wynncraft.com/modules/item-recipe/list-items.md) [V] | livello, classe, 5 requisiti, danno medio, bonus; 5.468 oggetti secondo il programma citato | nessuna licenza sui dati; valgono i [termini dell'API](https://wynncraft.com/api-terms) [V] | **il più adatto**: quanto rende contro quanto chiede |
| [Wynncraft, personaggi](https://docs.wynncraft.com/modules/player/get-player-character.md) [S] | livello, classe, punti assegnati (a volte assenti); niente equipaggiamento | come sopra; dati di persone: chi li chiude va rispettato, e le copie cancellate o rese anonime [V] | come si dividono davvero i punti |
| [Elden Ring Ultimate](https://www.kaggle.com/datasets/robikscube/elden-ring-ultimate-dataset) [V] | 15 file (armi, armature, scudi…), 1,2 MB; colonne dei requisiti non verificate | CC0 dichiarata da chi l'ha caricato; i dati vengono da un'API non ufficiale | danno contro requisito |
| [RePoE, Path of Exile](https://github.com/brather1ng/RePoE) [V] | oggetti base con requisiti e proprietà; numero non indicato | file di licenza presente, non letto; secondo il README i dati sono dell'editore [S] | requisito contro livello |
| [Personaggi D&D](https://github.com/oganm/dnddata) [V] | 7.946 personaggi: classe, livello, modificatori delle caratteristiche | MIT; campione non casuale; contiene codici ricavati dagli IP | ripartizione tipica per classe |

## 5. Che cosa si trasferisce a un tavolo?

| Vale con 3–5 giocatori e un Master | Vale solo con grandi numeri |
|---|---|
| calcolare da che livello un profilo può usare l'oggetto | tassi di vittoria per oggetto |
| confrontare coppie di oggetti quasi uguali | scoprire le build dai dati di gioco |
| provare l'oggetto su pochi profili in uno scontro tipo | prezzi di mercato |
| il Master che guarda **chi** lo userà | stimare quanto «vale» ogni requisito dai risultati |

Le sessioni possono far notare un oggetto fuori scala, non tarare una formula **[I]**.

## Che cosa dice tutto questo di A19 e A20

**A19 regge come conto.** Non dice però come le persone dividono i punti: quello va osservato.

**A20 è calcolabile e coerente, ma misura l'estremo**: chi mette tutto dove serve. Per un requisito solo equivale quasi a
dividere per 11. Diventa utile con più requisiti insieme.

**A12 e A20 non si contraddicono** **[I]**. Ho rifatto i conti: le coppie suggerite in A12 chiedono sempre circa la stessa fetta
dei punti liberi, dal Non comune al Mitico (il Comune, 10 a livello 1, non chiede nulla).

| A12: statistica e livello | Primo livello (A20) | Chi mette il 60% | Chi mette il 25% | Chi non ci mette nulla | Punti liberi chiesti al livello di A12 |
|---|---|---|---|---|---|
| 125, livello 25 | 10 | 16 | 33 | 116 | 35% |
| 300, livello 60 | 26 | 41 | 83 | 291 | 38% |
| 600, livello 120 | 53 | 84 | 169 | 591 | 39% |
| 1.000, livello 200 | 90 | 141 | 283 | 991 | 39% |
| 2.000, livello 400 | 181 | 284 | 569 | 1.991 | 40% |

Quindi 90 e 200 rispondono a due domande: «chi può arrivarci per primo?» e «quando costa circa il 40% dei punti liberi?».

| | Lo confermerebbe | Lo smentirebbe |
|---|---|---|
| **A19** | nelle schede vere, senza oggetti né titoli, i totali tornano | totali diversi a pari livello |
| **Profili per classe** | personaggi della stessa classe con quote simili | quote tanto diverse dentro una classe quanto fra classi |
| **A20** | il Master ordina una decina di oggetti per «quanto chiedono» e l'ordine somiglia a quello di A20 | l'ordine somiglia di più a quello dei profili |
| **Forbice** | a pari forbice, oggetti diversi spostano lo scontro in modo simile | a pari forbice uno è inutile e l'altro decisivo |

Due punti deboli:
- Gli oggetti indossati alzano le statistiche e abbassano il livello vero di accesso. A20 non li conta.
- «Il livello a cui l'oggetto rende» non è ancora definito. Se la curva si ricava dagli stessi oggetti che si giudicano, la forbice dice solo quanto uno si scosta dagli altri.

## Che cosa proporre all'autore

1. **Mostrare più numeri invece di uno**: il primo livello possibile, il livello per ogni profilo di classe e la quota di punti
   liberi richiesta. Così «fantastica ma inutile al guerriero» si vede subito.
2. **Tenere la forbice come informazione**, non come regola che ricava i requisiti dalla potenza: rispetta ciò che ha già detto.
3. **Partire da 3–5 profili** scritti a mano, da correggere con le schede vere. La distribuzione può aspettare.
4. **Misurare la resa in uno scontro di riferimento** per arma, armatura e pozione.
5. **Usare il confronto di Wynncraft come avviso**: se un oggetto rende almeno quanto un altro, chiede uguale o meno, e in
   qualcosa è migliore, il secondo è superato.

**Deciso dall'autore (24/12/2026):** la fascia della forbice è **una sola per oggetto**, generale; i profili di classe si mostrano
come **informazione**. Riportato in FLUSSO_CRAFTING e in ALGORITMI (A20).
Restano aperti: come si calcola la fascia generale (A20 è ancora una proposta) e che cosa vuol dire «il livello a cui l'oggetto rende».

**Se si vuole un dataset**, il primo da valutare è quello degli oggetti di Wynncraft: mostrerebbe come un altro gioco lega resa
e requisiti, **non** quale rapporto sia giusto qui.

## Che cosa non si è potuto verificare

- [Beyerl, sull'equilibrio negli action RPG](https://faculty.uca.edu/jbeyerl/Papers/ARPG_Balance.pdf): il sito non risponde. Dagli
  estratti misura l'equilibrio come differenza fra i tempi con cui le build finiscono uno scontro [E]. Se tratta i requisiti non si sa.
- L'[articolo su The Division 2](https://ieee-cog.org/2020/papers/paper_58.pdf): errore di certificato del sito.
- Una tesi di Aalborg sul bilanciamento dell'equipaggiamento: file troppo grande per lo strumento.
- Ricerche a vuoto: costo di un requisito, regressione del danno sul requisito, Dirichlet sulle build, teoria della risposta
  agli item applicata all'equipaggiamento, un intervento GDC sul prezzo dei requisiti.

# Studio — i materiali: segreti, leghe, equilibrio (25/12)

Stato: **chiuso il 28/12** con D724: righe, «solo se», effetti, luoghi e vendita del sapere sono nel programma; tempra, peso, indizio e misura
della forbice non si fanno. Resta come storia. **[A]** l'ha detto l'autore il 25/12, **[I]** è
un'ipotesi. La formula è A30 in [ALGORITMI.md](ALGORITMI.md).

## Che cosa ha chiesto l'autore

- **[A]** Un materiale ha un campo segreto, nascosto alla visione, con il suo bonus: «sta anche al giocatore capire il come ed
  il dove».
- **[A]** Il segreto ha condizioni sui materiali: «Ferro: se una o più promesse si compongono con il ferro allora x».
- **[A]** «I materiali da soli sono quasi sempre dannosi. Quindi il cuore sta nel rendere quasi obbligatorio nelle promesse
  bilanciare i materiali».
- **[A]** L'equilibrio non è la normalità: rende il materiale più adatto alla situazione. Più rari vuol dire statistiche migliori; più
  materiali costano di più, ma quando rendono davvero?

## Il modello a terra: righe, inneschi, forbice

**[A]** (D677) Un segreto è una passiva del materiale, fatta di componenti, e i componenti si sommano. **[I]** Il resto. È la forma concreta di
ciò che segue: se passa, i due assi (tempra e peso) non servono più.

### Un componente

| Quando | Se | Che cosa | Come | Quanto |
|---|---|---|---|---|
| la promessa riesce | | danni base | somma | +5 |
| la promessa riesce | nel pezzo c'è ferro | danni base | somma | +8 |
| l'opera si usa | | esegue «Tossina» | al grado | VI |

- **«Come» esiste già**: `imposta`, `somma`, `aumenta`, `tetto` (D17). La funzione che somma le righe dei personaggi
  (`backend/app/calcolo.py`) ha dato il risultato dell'autore senza essere toccata.
- **«Che cosa» è da aggiungere**: oggi una riga cambia un personaggio, non un oggetto. Servono danni base, un requisito, durabilità, valore, peso.
- **«Se» conta cose del lavoro**: quali materiali e quante parti, quale abilità, quale fascia, quanta maestria.

### Gli inneschi del crafting (proposta: il minimo)

| Innesco | Serve per |
|---|---|
| Quando un passaggio si tira | un materiale docile o ribelle: cambia il tiro, non l'opera |
| Quando la promessa riesce | quasi tutto: le righe che si sommano |
| Quando nasce un difetto | un materiale che si guasta in un modo suo |
| Quando l'opera si usa | veleni e medicine; l'uso c'è già (D166) |

### L'ancora è la forbice

**[A]** (D678) Nessun tetto alle parti: danni e requisiti sono ancorati. **[I]** La misura.

**La forbice è il livello a cui l'arma rende meno il livello a cui si può usare** (ALGORITMI, A20; la ricerca è in
[STUDIO_FORBICE.md](STUDIO_FORBICE.md)). Un'arma tipica sta a zero. Più è larga, più
il lavoro è difficile (A21): ciò che le righe allargano, lo deve reggere la maestria.

| Un materiale… | La forbice | Il lavoro |
|---|---|---|
| alza danni e requisiti insieme | resta uguale, l'arma passa a una fascia più alta | più difficile per la potenza |
| alza i danni più dei requisiti | si allarga | più difficile due volte |
| abbassa i requisiti più dei danni | si allarga | più difficile perché va in mano a chi sta più in basso |
| abbassa i danni e alza i requisiti | si stringe: è un cattivo affare | |

- **Le due qualità di un materiale (D659) sono i due lati della forbice**: potente alza dove rende, lavorabile abbassa da dove si usa.
- **Aggiungere ferro si ferma da sé**: a un grado IV due parti riescono 87 volte su 100, tre 49, cinque 4 (tabella in A32).
- **Un materiale scritto male non rompe niente.** Tre dei materiali inventati per la prova toglievano requisiti quasi gratis. Con il solo limite di chi
  usa l'arma il danno saliva da 34 a 46 aggiungendo parti; con la forbice si ferma a 33, fino a sei parti, per un grado IV che voglia riuscire almeno una
  volta su due.
- **La lega dell'autore** (ferro, stagno, argento) dà forbice −4: un'arma peggiore, ma vale cinque volte tanto. È un oggetto da vendere.

- **Il controllo per il Master** viene dallo stesso studio: se un materiale dà almeno quanto un altro, chiede uguale o meno e in qualcosa è
  migliore, il secondo è superato, e il programma lo segnala. Non serve dare un prezzo a ogni riga.

### Una passiva non piatta

**[A]** (D678) La maestria alleggerisce i requisiti, aumenta i danni o aggiunge funzioni. Un esempio **[I]**, con numeri a caso:

| Ferro: quando | Se | Che cosa fa |
|---|---|---|
| la promessa riesce | | +5 danni base, +10 al requisito di Forza |
| la promessa riesce | maestria IV o più | chi lavora sceglie: requisiti più leggeri, o danni più alti |
| la promessa riesce | nel pezzo c'è carbone | durabilità in più: è acciaio |
| l'opera colpisce | maestria VIII o più | Sanguinamento I |

La scelta, su due parti di ferro (danno 30, Forza 35) di un grado X: **alleggerire** dà danno 30 e Forza 26, **potenziare** danno 39 e Forza 35.
Potenziare allarga la forbice da +20 a +33, alleggerire a +22. Le righe con una condizione contano una volta per pezzo, non una per parte.

### Come fanno gli altri

| Fonte | Che cosa se ne prende |
|---|---|
| [Tinkers' Construct](https://slimeknights.github.io/docs/json/stat-types) | la testa dell'attrezzo dà i numeri, il manico solo percentuali sommate fra loro, la legatura solo il suo tratto |
| [Evil Islands](https://www.gamedeveloper.com/design/farlands-systemic-crafting-of-evil-islands) | il progetto dà la base e il materiale la moltiplica; più materiale protegge di più e pesa di più |
| [Diablo 4, dal forum](https://us.forums.blizzard.com/en/d4/t/this-is-why-your-damage-sucks%E2%80%94a-psa-on-damage-modifiers/58203) | le percentuali che si sommano rendono sempre meno, quelle che si moltiplicano esplodono: perciò si sommano |

## Il modello [I]

1. **Un materiale spinge su due assi.** Tempra: molle ↔ fragile. Peso: leggero ↔ pesante. Sono numeri da −3 a +3.
2. **Un pezzo è una lega**: fino a 4 parti, di cui almeno metà di un materiale che fa da **corpo** (ferro, osso, legno). Carbone e
   stagno correggono, non fanno da corpo.
3. **La promessa sposta il punto d'equilibrio di un passo.** «Taglia» vuole un po' di durezza, «regge» un po' di elasticità. Il
   verso lo propone chi crea e lo conferma il Master, come l'abilità (D664): il programma non legge la frase.
4. **L'equilibrio decide quanto rende la lega** (A30), non quanto è difficile il lavoro. Contano le proporzioni, non le quantità. La
   difficoltà resta della maestria (D659).
5. **Ogni prova lascia un indizio**: «troppo molle», «troppo pesante». Mai di quanto.
6. **Ciò che avanza dice quale difetto rischia**: una lega fragile che va male lascia un difetto di fragilità (D647).
7. **Sopra l'equilibrio stanno i segreti**: passive del materiale con una condizione fatta di cose che si contano (quali materiali ci
   sono, quale abilità, quale fascia, quante promesse). Sono pochi, e si aggiungono alla resa. Il giocatore
   ne vede l'effetto quando si manifesta, mai la causa.

Una spada vera è già così: filo duro e fragile, anima morbida. Sono due pezzi (D669) con due leghe, perché le due promesse
tirano in versi opposti.

## La prova

Otto materiali d'esempio, 288 mischie possibili, cinque promesse. I valori sono un catalogo trovato a macchina, non un consiglio.

| Materiale | Tempra | Peso | | Materiale | Tempra | Peso |
|---|---|---|---|---|---|---|
| Ferro | −3 | +1 | | Legno nero | −2 | −1 |
| Rame | −2 | +1 | | Ossidiana | +3 | 0 |
| Argento | −1 | +2 | | Carbone (corregge) | +2 | 0 |
| Osso | +3 | −3 | | Stagno (corregge) | +1 | −3 |

| Domanda | Risultato |
|---|---|
| Un materiale basta da solo? | Quasi mai: rende in media 0,44, contro 1,5 di una lega perfetta |
| Mischiando a caso? | Una lega buona (squilibrio fino a 0,5) 5 volte su 100 |
| C'è una lega buona per tutto? | No: nessuna serve a più di due promesse su cinque |
| C'è un materiale che serve sempre? | No: il più usato sta nel 38% delle leghe buone |
| Quanto si prova per capire? | Con l'indizio 6 leghe per la prima promessa, 3 per la seconda, 2 per la terza. Senza indizio 18 ogni volta |

**Si imparano i materiali, non la ricetta.** Le prove sono di un giocatore che ragiona senza sbagliare e trova sempre i materiali: al
tavolo saranno di più.

## Dove l'abilità tocca i materiali

**[A]** (25/12) Buone materie prime sfruttate male danno un risultato «comunque buono»; se le si rovina, «non importa quanto sono
buoni». Un buon cuoco tira fuori il meglio anche da materie discutibili. Quale vince dipende dal materiale e dalla differenza di abilità.

**[I]** Il materiale dice **quanto c'è**, la lega **quanto è adatto**, la maestria **quanto se ne tira fuori**. Entra in due punti:

1. **Sfruttare il raro.** Un grado I ne prende un quinto, un grado V tutto. Non scende mai sotto un materiale comune.
2. **Perdonare gli errori.** Ogni passo di squilibrio costa il 30% a un grado I, il 16% a un X, l'8% a un XXX.

**Rovinare è un'altra cosa**: è un segreto con un effetto negativo (vedi sotto), e né il raro né la maestria lo salvano.

Danno con la stessa statistica (100), una promessa a qualità base:

| Chi | Comune, lega sbagliata | Comune, lega giusta | Raro, lega sbagliata | Raro, lega giusta |
|---|---|---|---|---|
| Grado I | 30 | 46 | 35 | 54 |
| Grado IV | 62 | 85 | 94 | 128 |
| Grado X | 104 | 127 | 167 | 205 |

- Il raro usato male perde contro il comune usato bene solo in mano a un principiante: 35 contro 46. Dal grado IV vince.
- Il grado X con materiali comuni e una lega sbagliata (104) batte il grado I con il raro usato benissimo (54).
- Un raro rovinato in mano a un grado X vale 76: meno del suo comune sbagliato.
- Il rischio: più la maestria perdona, meno conta conoscere le leghe. Fra giusta e sbagliata un grado I guadagna il 70% di danno, un X
  il 29%, un XXX il 13%.

## Quando un materiale in più rende davvero

Danno della migliore lega possibile, in media sui sei corpi e le cinque promesse. Prezzi: 10 corone una parte comune, 250 una rara.

| Chi | 1 parte | fino a 2 | fino a 3 | fino a 4 |
|---|---|---|---|---|
| Grado I | × 1 | × 1,50 | × 1,52 | × 1,56 |
| Grado IV | × 1 | × 1,36 | × 1,37 | × 1,40 |
| Grado X | × 1 | × 1,23 | × 1,24 | × 1,25 |

| Rispetto a due parti comuni (20 corone) | Raro da solo (250) | Raro e comune (260) | Due rare (500) |
|---|---|---|---|
| Grado I | × 0,77 | × 1,08 | × 1,16 |
| Grado IV | × 1,11 | × 1,30 | × 1,51 |
| Grado X | × 1,31 | × 1,38 | × 1,61 |

1. **La seconda parte vale quasi sempre; dalla terza in poi si rifinisce.** Il prezzo cresce uguale, il danno no.
2. **Un raro da solo in mano a un grado I è buttato**: rende meno di due comuni. Per un X è già una scelta sensata.
3. **Correggere un raro con un comune è l'affare migliore**: 10 corone in più.
4. **Il raro si ripaga solo da un certo *grado × statistica***, con due parti in equilibrio: a un grado IV da 307, a un X da 210. A un
   grado I servirebbe 1.710, cioè una statistica di 1.710.
5. **Oltre il limite dell'opera non rende niente** (A3): per usare il raro bisogna puntare più in alto.

## I segreti che fanno male

**[A]** (D673) Li ha tutto ciò che si usa nel crafting, e certi sono mortali. **[I]** Il resto.

| | Che cosa fa | Esempio | Quando agisce |
|---|---|---|---|
| **Rovina** | la resa scende a un decimo | sabbia nella malta di un filtro | al lavoro |
| **Fa male** | l'opera riesce, ma dà uno status a chi la usa | il fungo nella zuppa | all'uso |
| **Passa ad altro** | segna ciò che l'opera tocca o produce | la padella di piombo e ciò che ci si cuoce | a ogni uso, si accumula |

1. **La condizione guarda che cosa succede, non che cos'è l'oggetto** (D112, D159). Mangiare è l'uso della zuppa, che c'è già (D166):
   il segreto aggiunge lì il suo effetto. Così lo stesso fungo su una freccia o in un veleno è un pregio.
2. **Si scrive con i pezzi [A]** (D675), come qui sotto.
3. **Nessun avviso [A]** (D674). Con un ingrediente mortale su venti e tre presi a caso, si rischia il 14% a zuppa e il 79% in dieci
   zuppe: è il prezzo di chi non chiede.

**Fungo grigio: Tossina VI.** Mangiarlo infligge 150 HP al secondo per 24 ore e blocca la rigenerazione **[A]**. Con ciò che c'è già:

| Parte | Come si scrive | C'è? |
|---|---|---|
| Mangiarlo | l'uso del fungo esegue l'abilità «Tossina» e consuma una copia (D166) | sì |
| VI | il grado a cui l'oggetto la esegue, chiunque lo mangi (D174, D183) | sì |
| 150 HP al secondo | danno a turno di uno status, 900 ogni turno di 6 secondi (D48) | sì |
| 24 ore | la durata dello status, 86.400 secondi (D15) | sì |
| Blocca la rigenerazione | un modificatore `imposta` 0 sulla rigenerazione della Vita (D476, D17) | sì |
| Passa dal fungo alla zuppa | mangiare l'opera esegue anche i segreti dei suoi ingredienti | **no** |
| È nascosto | la visione, ma sull'effetto e non su un testo | **no** |

Letto nel codice, non provato. **«VI» è il grado, e i numeri crescono con il grado [A]** (D676): la curva è A31. Un grado I uccide in una decina
di minuti chi ha 400 Vita, un VI subito: **anche una tossina debole uccide, ma lascia il tempo di cercare aiuto**.

**Quanto è mortale.** Vita massima = 100 + 15 × VIT. Con VIT 100 (1.600) si muore al secondo turno, con VIT 1.000 (15.100) al
diciassettesimo. In 24 ore fa quasi 13 milioni di danni: **la durata dice che non si aspetta che passi**, serve qualcuno che lo tolga, e
chi cura deve reggere 900 a turno finché non arriva. La rigenerazione naturale della Vita oggi è VIT ÷ 10 al minuto e non c'è in
scontro: bloccarla pesa solo contro chi ne ha di grandi. Lo status «Rigenerazione» e le cure non sono toccati: per fermarli serve
anche «Cure ricevute −100%».

## Come passa un'informazione

**[A]** Gli umani se le sono sempre scambiate (D674). **[I]** Il giro, quasi tutto con ciò che c'è già:

1. **Si vede l'effetto, non la causa.** Un pregio della lama si vede al lavoro, un veleno quando qualcuno mangia. Con tre ingredienti
   nella zuppa si sa che uno uccide, non quale (D596).
2. **Ciò che si è visto resta come ricordo** (D587), anche a chi era lì e non ha mangiato.
3. **Si racconta** a un altro PG o a un PNG, **e si può mentire** (D591). Chi ascolta sa chi gliel'ha detto, non se è vero.
4. **Un'organizzazione lo tiene in archivio** (D593): il libro di una gilda di erboristi vale perché altri sono morti al posto tuo.
5. **Chi vive dove quella cosa abbonda di solito la conosce**: il Master glielo rivela come notizia (D592).

Così un segreto ha tre prezzi: rischiare, chiedere, o fidarsi.

**Il pezzo è la visione** (D354), l'ha notato l'autore (25/12). Ha già i gradi che servono, «esiste» compreso, e la legge chi ha l'abilità
giusta o chi riceve una rivelazione, come per le parti nascoste del testo di un oggetto (D507). Ma ciò che si nasconde è l'effetto, non un testo:
nell'elenco delle cose che si possono vedere va aggiunto «il segreto di un oggetto». La frase che si legge la compone il programma
dai pezzi, così non può dire una cosa diversa da ciò che succede.

## La zona

**[A]** L'autore ha chiesto se l'abbondanza di materie prime può condizionare materiali e oggetti che si trovano in un posto. **[I]** Sì,
con le righe che ci sono già: **un regno «produce» o «cerca»** un oggetto o una categoria (D299), e un evento fa lo stesso su un luogo
finché dura (D641). Oggi muovono solo il prezzo. La proposta è leggere la stessa riga in quattro posti:

| Dove si legge | Che cosa succede | Oggi |
|---|---|---|
| Il prezzo | ciò che si produce costa il 20% in meno, ciò che si cerca il 25% in più | c'è già |
| Ciò che si raccoglie | si trova il triplo più spesso, o un terzo | da fare |
| Il tesoro (A24, D662) | a parità di rarità pesca più spesso oggetti di lì, o fatti con materiali di lì | da fare |
| Chi conosce i segreti | la gente del posto sa che cosa fa ciò che lì abbonda | da fare |

- **L'abbondanza cambia quanto spesso, mai quanto è raro.** Prima si tira la rarità, poi si sceglie fra ciò che ha quella rarità.
- **Esempio**, dieci cose possibili di cui due prodotte lì e due cercate: le prime passano dal 20 al 56% dei ritrovamenti, le seconde
  dal 20 al 6%.
- **Serve una riga anche sul singolo luogo**: oggi «produce» è del regno intero, e una miniera non è tutto il regno.
- **«Fatti con materiali di lì» si legge dalla ricetta** (D670). Un oggetto senza ricetta conta solo per la sua categoria.
- Il legame funziona da sé con gli eventi: una frana alla miniera è un evento che «cerca» ferro, e rincara e dirada tutto insieme.

**La prova.** Con quattro materiali su otto a portata, in tutte le 70 zone possibili, un grado IV arriva in media al 95% del danno che avrebbe
con tutti; nel caso peggiore al 67%. Ma solo una zona su cinque (14 su 70) va bene per tutte e cinque le promesse. Dunque **a casa si lavora
bene, e per certe promesse bisogna viaggiare o comprare**. Portare una merce da dove abbonda a dove manca vale il 56% in più, prima
dello scarto e del mercato che si muove.

## Che cosa non regge

- **Scrivere i materiali a occhio non funziona.** Su 82.000 cataloghi inventati a caso (contati con le somme, da rifare con le
  proporzioni), il 7% permette ogni promessa e non ha un
  materiale che basta da solo; meno del 2% è anche vario. Serve un controllo che avvisi il Master mentre scrive (D10).
- **Tre assi con l'equilibrio esatto** sono caduti: quasi nessun catalogo funzionava. Anche **sommare le spinte** è caduto: la terza e
  la quarta parte non convenivano mai.
- **Se il calcolo del tiro mostra i numeri** (D499), il segreto finisce alla prima prova: si mostra il totale e l'indizio.
- **Un giocatore può tenersi la lista**, e va bene: è conoscenza guadagnata. Un personaggio nuovo però non la conosce.
- **Una volta raccontato a voce fra giocatori, un segreto è di tutti**, e va bene: è ciò che succede davvero. Il programma non lo blocca
  (D587). Il dubbio resta su chi l'ha detto.
- **Il costo delle prove**: ogni lega sbagliata consuma materiali. Va visto al tavolo se frena o annoia.

## Le tracce

| Fonte | Che cosa se ne prende |
|---|---|
| [TerraFirmaCraft](https://terrafirmacraft.github.io/Field-Guide/20/en_us/getting_started/primitive_alloys.html) (letto in un estratto) | il bronzo esiste solo fra 88 e 92% di rame e 8 e 12% di stagno: lega come intervallo, da cui la tolleranza |
| [Star Wars Galaxies](https://swgr.org/wiki/crafting) | la stessa risorsa vale per uno schema e non per un altro |
| [Alchemists](https://lehi-innovation.github.io/boardgame-rules/rules/alchemists/) | otto ingredienti con assi a segno opposto, dedotti provando |
| [Evil Islands](https://www.gamedeveloper.com/design/farlands-systemic-crafting-of-evil-islands) | il limite dichiarato è non poter mischiare i materiali |
| [La lama giapponese](https://www.metmuseum.org/essays/the-japanese-blade-technology-and-manufacture) (letto in un estratto) | poco carbonio molle, troppo fragile |

## Che cosa servirebbe al programma

- **C'è già:** le passive con condizione, la visione (D354), le richieste, le versioni che chiedono una scoperta (D671).
- **Pezzi nuovi, da approvare prima del codice:** gli assi, come voci del catalogo che il Master può cambiare; i valori di un
  materiale sugli assi; se fa da corpo; le righe «produce» e «cerca» di un luogo; un segreto che aggiunge un effetto
  all'uso dell'opera, o a ciò che l'opera produce; il verso di una promessa; condizioni che leggono il lavoro. La visione guarda anche il segreto
  di un oggetto (D354).

## Domande per l'autore

1. Le righe «produce» e «cerca» decidono anche che cosa si trova, e valgono pure per un singolo luogo? *Ipotesi: sì.*
2. Un'informazione si può mettere in un'offerta, come una merce? *Ipotesi: sì.* Oggi si racconta gratis, o ci si fida.
3. L'indizio sull'equilibrio dice il verso («troppo molle») ma non di quanto? *Ipotesi: sì.*
4. La forbice si misura in livelli, quello a cui l'oggetto rende meno quello a cui si usa? *Ipotesi: sì.*
5. Bastano i quattro inneschi del crafting proposti? *Ipotesi: sì, per cominciare.*
6. Se passano le righe, i due assi tempra e peso spariscono? *Ipotesi: sì: l'equilibrio è far tornare i conti fra pregi e difetti.*

# Studio — il crafting e le professioni: trasformare una cosa in un'altra (23/12)

Stato: **aperto**. Nessuna decisione è presa qui e nessun codice è scritto: le domande per l'autore sono nel §6.
> **Superato in parte (23/12).** La proposta (§3, §5) e le domande (§6) sono sostituite da
> [FLUSSO_CRAFTING.md](FLUSSO_CRAFTING.md), che raccoglie la discussione con l'autore, registrata in D643–D667. Restano validi §1 e §4.

Nasce da D632 («No, con il crafting»): il motore economico è pronto, ma un oggetto forgiato costa ancora quanto vale.
Riferimenti: D6, D10, D13, D15, D30, D60, D112, D113, D119, D159, D161–D170, D179, D181, D224, D381, D401, D404, D447,
D499, D515, D605–D613, D632. Il canone è in `statisfy/Crafting and Equip system.txt` (qui «il regolamento») e
`statisfy/claude/Zona_Alba_Chiara.txt`.

**In breve.** Forgiare, cucinare, distillare, smontare, riparare e incantare sono lo stesso gesto: *delle cose entrano,
una cosa esce oppure cambia, qualcuno ci lavora per un certo tempo*. Al gioco manca questo gesto e poco altro. Le
professioni ci sono già: sono skill. La proposta è costruire prima il gesto da solo, senza ricette, perché basta a
dare al fabbro il suo guadagno vero.

---

## 1. Che cosa c'è già

### 1.1 Deciso e nel programma

| Pezzo | Fonte | Che cosa dà al crafting |
|---|---|---|
| **Le famiglie di oggetti** Materiali, Reagenti, Strumenti, e i consumabili (pozioni, cibo, tinture) | D159, D162; `backend/app/seme/catalogo.json` | Le categorie ci sono. **Di materiali veri ci sono solo quattro resti di animali** (pelle di lupo, pelle e dente di topo, zanna di cinghiale): nessun lingotto, nessun reagente |
| **Il mestiere è una skill** con il suo grado, nella categoria «Artigianato» | D60, D515 (risposta 3 dello [studio dei preset](STUDIO_PRESET_PNG.md) §8) | C'è «Forgia» (`catalogo.json:4131`), che i fabbri generati hanno. Il resto del mestiere (imparare, crescere, rami, specializzazioni) è quello di ogni skill |
| **Come si impara il primo grado** | testo del Master sulla categoria (`catalogo.json:9563`) | «Dopo un lavoro completo fatto sotto la guida di un PNG che pratica il mestiere» |
| **Il tiro con la soglia e il margine**, a cui si allegano skill e oggetti posseduti con un bonus | D499; `backend/app/esito_tiro.py:22`, `:30` | L'esito di un lavoro difficile, e lo strumento buono che aiuta |
| **Il tempo che passa per alcuni e non per altri**, in un'attività | D15; `backend/app/tempo.py:256` | Kelvin forgia otto ore mentre gli altri esplorano. Manca solo la voce «Lavoro» fra le attività, che il Master può creare |
| **Le routine**: un passo usa un'abilità, può avere un oggetto come fonte, e dura | D381, D390; `backend/app/models.py:4090`, `backend/app/recupero.py:164` | Il lavoro ripetuto dei tempi morti. Un passo oggi non produce né consuma oggetti |
| **Il registro**: niente nasce o sparisce senza una riga che dice perché | D609; `backend/app/registro.py:184` | I materiali che spariscono e la spada che nasce |
| **Il costo di ciò che si ha** e le voci del guadagno | D610, D632; `backend/app/guadagno.py:151` | Dove deve arrivare il costo della spada |
| **Lo scambio**, fra due parti, tutto o niente | D500, D605 | La commissione: il cliente dà lingotti e corone, il fabbro dà la spada |
| **Creare un oggetto nuovo sul momento** | D6, D13; il wizard Oggetto (`backend/app/forge.py:1319`) e la richiesta di una voce del catalogo (`backend/app/richieste_catalogo.py:454`) | Il Master lo crea; il giocatore lo propone. Nessuno dei due consuma materiali |

### 1.2 Solo contratto

| Contratto | Fonte | Oggi nel programma |
|---|---|---|
| L'uso di Materiali, Reagenti e Strumenti | D162 | Si possiedono e basta |
| La copia incantata: nome dato dal giocatore, rarità e potenziamenti propri | D163 | La copia ha solo quantità, durabilità, dove sta e cariche (`backend/app/models.py:1479`) |
| Quanto vale una copia incantata o rovinata | D181 | Vale quanto la sua definizione |
| La durabilità che scende, e che cosa succede a zero | D167 | Una copia nuova parte dalla massima (`backend/app/oggetti.py:685`) e nessuno la abbassa. **Nessuno dei 30 oggetti di partenza ha una durabilità** |
| Il costo di ciò che si forgia | D610, D632 | Vedi il §4 |

### 1.3 Ciò che il regolamento chiede

- **Due vie**: le ricette codificate (prevedibili) e il crafting libero (imprevedibile, può fallire).
- **Due assi**: la rarità dell'oggetto e la **qualità** della fattura (da «difettoso» a «mitico»). Tre nomi, Comune,
  Leggendario e Mitico, stanno in tutti e due.
- **Le ricette si imparano**: da un maestro, da un tomo, smontando un oggetto, da una gilda, da una missione.
- **Le classi di produzione** (forgiatori, alchimisti, tessitori arcani, ingegneri) si sbloccano giocando.
- **Alba Chiara** dà le misure di partenza: una spada di ferro 80 corone, una riparazione 5–20, la giornata di un
  contadino 3–5, e una durabilità di 60 che regge «circa quindici scontri prima di una riparazione da Bram».
- **Gli oggetti evolutivi**, che crescono con chi li porta: sono «impossibili da replicare attraverso crafting».

---

## 2. I casi al tavolo

Il controllo è: quale pezzo di oggi basta, e che cosa resta fuori.

| Caso | Esempio | Entra | Esce | Che cosa manca oggi |
|---|---|---|---|---|
| **Forgiare** | Bram fa una Spada di Ferro | 3 lingotti, 1 manico | la spada | il gesto che lega ciò che entra a ciò che esce |
| **Alchimia** | Nessa distilla due pozioni minori | 4 erbe, 1 fiala | 2 pozioni | lo stesso |
| **Cucina** | Marta fa uno stufato da carne e verdure | carne, verdure | 6 porzioni | lo stesso |
| **Smontare** | Kelvin fonde una spada rotta | la spada | 2 lingotti | lo stesso, con più cose che escono |
| **Raccogliere** | un'ora in miniera | niente | minerale | lo stesso, senza nulla che entra |
| **Riparare** | Bram rimette a posto l'armatura di Kelvin | 1 lingotto, 15 corone | **la stessa armatura**, sana | una copia che cambia; una durabilità che scende |
| **Incantare** | Eric infonde Ignis nella spada di Kelvin | polvere arcana, essenza | **la stessa spada**, che ora brucia | una copia con qualcosa di suo (D163) |
| **Inventare sul momento** | nel bosco, un arco da un ramo di tasso e dei tendini | ramo, tendini, resina | un arco che non era nel catalogo | la voce nasce già; manca il legame con i materiali |

Le altre domande del tavolo hanno quasi tutte già una risposta:

| Domanda | Risposta con i pezzi di oggi |
|---|---|
| **Chi lo fa** | Un PG o un PNG: chiunque abbia una borsa (D522). La bottega è il PNG che ci lavora: un luogo non ha una borsa sua (D612). |
| **Con quale bravura** | Il grado della skill, mostrato. Nessuna soglia vieta (D10, D30): un novizio può provarci, e il Master giudica. |
| **Con che strumenti** | Un oggetto che si possiede, allegato al tiro con il suo bonus (D499). Chi non lo ha lo racconta, e il Master alza la soglia. |
| **In che luogo** | Un luogo scritto sul lavoro, che si mostra e non vieta. Un luogo può già concedere abilità a chi ci si trova (D515), ma oggi solo ai PNG: un PG non ha un «si trova a» (`backend/app/fonti_mondo.py:21`). |
| **In quanto tempo** | Lo dice il lavoro, in secondi (D15). Lo vive chi lavora. |
| **Riesce o fallisce** | Se il Master vuole un tiro lo chiede; il margine è già calcolato (D499). Un lavoro ordinario di un fabbro non lo chiede. |
| **Che cosa si perde fallendo** | Lo scrive il Master chiudendo il lavoro: tutto, una parte, niente. È un lavoro da cui escono meno cose, o nessuna: non serve una regola (D119). |
| **Che rarità ha** | Quella dell'oggetto che nasce. La rarità resta una condizione, non una valuta (D18). |
| **Di che qualità è** | Oggi non si può dire: è la domanda 5. |

---

## 3. Le tensioni e come si sciolgono

### Risultato finale ideale

> **Chi crea dice che cosa mette e che cosa ne esce; il resto viene da sé.** I materiali spariscono, l'oggetto nasce, il
> tempo passa per chi ci lavora, il costo segue le cose. Nessun mestiere ha regole sue, e nessun freno è scritto apposta
> contro chi vuole arricchirsi: a frenare sono il tempo, i materiali e il mercato, che ci sono già.

### T1. Sette mestieri diversi, un sistema solo
*Unire (5), universalità (6).* Fucina, pentola e alambicco cambiano il racconto, non ciò che succede. Un solo gesto, la
**lavorazione**: ha chi lavora, le cose che entrano, le cose che escono o la copia che cambia, il tempo, il luogo e
un compenso. Una regola «per la forgia» o «per le pozioni» sarebbe un'eccezione (D112).

**Perché non basta lo scambio con «nessuno»** (dai i lingotti al mondo, ricevi la spada). Per il motore cedere una cosa e
riceverne un'altra è un baratto, cioè una vendita e un acquisto (D632). L'ho provato sulla lettura di oggi, e
al fabbro risulterebbero 36 corone incassate che nessuno gli ha dato (§4). Inoltre un'offerta chiede sempre due
parti vere (`backend/app/models.py:4195`, `:4199`). Trasformare è un fatto diverso da scambiare.

### T2. La ricetta deve essere precisa, ma si deve poter inventare
*Azione preliminare (10), separare nel tempo.* La magia l'ha già risolto: l'incantesimo conosciuto e quello
improvvisato passano dalle stesse funzioni (D401), e l'improvvisato si può consolidare (D404). Qui è uguale:
- **senza ricetta**: ciò che entra e ciò che esce si scrivono al momento;
- **con la ricetta**: è già scritto, e si preme un pulsante;
- **un lavoro riuscito può diventare una ricetta**, con una richiesta (D13).

Una ricetta è una cosa che si usa: per D113 agisce, quindi è un'**abilità attiva**. Così impararla, riceverla da un tomo,
da un maestro, da una gilda o da una classe, e metterla in una routine funzionano senza scrivere nulla di nuovo.
Le mancano due pezzi, che servono anche altrove:
- un **costo in oggetti**: oggi un'abilità costa solo risorse, stack e cariche (`backend/app/mech.py:126`). Serve anche alle
  munizioni e al rituale che brucia gemme ([STUDIO_DENARO.md](STUDIO_DENARO.md) §3, riga 9);
- un effetto **«trasforma»**: oggi fra ciò che un'abilità sa fare non c'è nulla che crei un oggetto
  (`backend/app/mech.py:58`).

L'alternativa è una voce nuova del catalogo, «ricetta»: un elenco a parte più ordinato, ma con le sue vie da
costruire per impararla, concederla, vederla e ripeterla (domanda 2).

### T3. La qualità dipende da otto cose, ma al tavolo deve costare un gesto
*Qualità locale (3), «fare un po' meno» (16).* Il regolamento elenca abilità, materiali, strumenti, tempo, ambiente, stato
d'animo, innovazione e fortuna. Una formula con otto voci sarebbe finta precisione. Sono già le ragioni di un tiro:
il grado e gli strumenti si allegano, il resto è la soglia del Master. **Il programma mostra il margine, il Master dice
come è venuto** (D10, D30).

### T4. Una spada eccellente e una spada incantata sono diverse dalle altre, ma il catalogo non deve riempirsi
*Universalità (6), segmentazione (1).* Una voce per ogni variante («Spada di Ferro eccellente», «difettosa», «che brucia»)
moltiplica il catalogo. Il contratto D163 dà la strada: **la copia ha qualcosa di suo**. Qualità e incantesimo sono lo
stesso pezzo: la copia diventa una **fonte** (D113) che concede un'abilità passiva a chi la indossa («Fattura
eccellente», «Lama ardente»), come già fanno la definizione, un luogo e un rango (D515). Un pezzo solo, e ci entrano anche
i difetti e le rune.

### T5. Le cose devono consumarsi, ma nessuno vuole contare i colpi
*Azione periodica (19), separare nel tempo.* Se la durabilità scendesse a ogni colpo sarebbe un conto continuo; se non
scendesse mai, Bram non avrebbe niente da riparare. Lo scontro ha già un momento di chiusura, con EXP e bottino (D408):
**scende lì, una volta, per ciò che si indossa**. Con i numeri di Alba Chiara sono 4 punti a scontro (60 in quindici).
Un oggetto senza durabilità scritta non si consuma (D6): nessuno di quelli di oggi cambia finché il Master non lo vuole.

### T6. Il fabbro deve guadagnare, ma la fucina non deve stampare corone
*Self-service (25), retroazione (23).* Il freno c'è già: vendere dieci spade ad Alba Chiara abbassa il prezzo delle armi
lì, comprare tutto il ferro lo alza (D607, D637), ogni scambio ha il suo scarto (D606) e il tempo è finito (D15). Per le
routine c'è in più il rendimento decrescente, deciso ma da costruire (D381). Nessun tetto alla produzione. Vale per gli
scambi con un prezzo: un prezzo scritto a mano dalle parti non muove il mercato.

### T7. Il lavoro dura ore o giorni, e il tavolo non aspetta
*Separare nello spazio.* Il tempo passa solo per chi lavora (D15), quindi il suo presente va avanti rispetto agli altri
(D540). Per il lavoro ripetuto c'è la routine. Una bottega di un PNG **non** produce da sola: il mondo che commercia è già
dentro il giro d'affari del luogo, senza mercanti simulati (D607). Bram lavora quando al tavolo serve.

### Che cosa manca davvero

| | Pezzo nuovo | Copre | Domanda |
|---|---|---|---|
| **P1** | **La lavorazione**: cose che entrano, cose che escono, chi lavora, tempo, compenso, tutto o niente | forgiare, alchimia, cucina, smontare, raccogliere, inventare, il costo | 1, 3, 4 |
| **P2** | **Il costo in oggetti e l'effetto «trasforma»** di un'abilità | le ricette, le routine di lavoro; più avanti munizioni e rituali | 2 |
| **P3** | **La copia come fonte**, con nome e valore suoi | qualità, incantamento, rune, difetti | 5 |
| **P4** | **La durabilità che scende**, e la copia rotta | riparare | 6 |

**Non servono**: una scheda «professione» (è una skill, e le classi di produzione sono classi), un elenco chiuso di mestieri,
i livelli dell'artigiano (sono i gradi), un banco da lavoro come entità, la purezza dei materiali (un lingotto migliore è un
altro oggetto), una regola del fallimento, un tetto alla produzione.

**Fuori da questo lavoro**: gli oggetti evolutivi (per il regolamento non si creano; si appoggeranno a P3), i tornei
artigianali, le aste, la regola del carico (D167).

---

## 4. Il costo di ciò che si forgia

### Che cosa succede oggi

Bram compra 3 lingotti a 10 corone l'uno, ne fa una spada che vale 80 e la vende a 80. I lingotti sul mercato ne valgono 12.
I numeri vengono dalla funzione che legge il registro (`backend/app/guadagno.py:151`), provata in memoria senza database.

| Come si registra la forgiatura | Costo della spada | Guadagno sulla spada | Che cosa va storto |
|---|---|---|---|
| **Oggi**: il Master toglie i lingotti e dà la spada | 80 | **0** | Le 30 corone dei lingotti spariscono dal conto, e nel Reddito di Bram entrano 80 corone che nessuno gli ha dato (`guadagno.py:188`) |
| **Uno scambio con «nessuno»** | 36 | 44 | La spada costa ciò che i lingotti *valgono*, non ciò che sono *costati*; e risulta una vendita da 36 mai avvenuta (`guadagno.py:186`) |
| **La lavorazione** (proposta) | **30** | **50** | Niente: il costo passa dai lingotti alla spada |

Un fatto da sapere: la «Spada di Ferro» del catalogo di partenza **non ha né valore né rarità** (`catalogo.json:12267`), quindi
oggi venderla non conta nemmeno come vendita (D632). Il regolamento dice 80. È un contenuto da scrivere con la prima
tappa, come il prezzo dei lingotti (semi provvisori, D26).

### La regola proposta, una sola per ogni lavorazione

> **Il costo di ciò che esce è il costo di ciò che è entrato, più il compenso di chi ha lavorato.**

- **Le materie prime**: contano per quanto sono costate a chi le possiede. Il minerale raccolto o trovato costa il suo
  valore, come ogni dono e bottino (D610).
- **La manodopera**: è ciò che si paga a chi lavora. Per chi paga è una spesa ed entra nel costo della cosa; per chi lavora è
  un reddito. Se Bram si fa aiutare da un garzone per 5 corone, la spada costa 35 e Bram guadagna 45. Il tempo di chi
  lavora per sé è la domanda 4.
- **Più cose che escono** (smontare, sei porzioni di stufato): il costo si divide secondo il loro valore, come fa già un
  acquisto di più oggetti insieme (`guadagno.py:123`).
- **Una copia che cambia** (riparare, incantare): la spesa si aggiunge al suo costo. Chi compra una spada rotta a 20, la fa
  riparare per 15 e la vende a 80, guadagna 45.
- **Un costo che non si conosce resta non definito** (D6): non si inventa.
- **Un lavoro fallito** non lascia niente a cui attaccare il costo. I materiali escono dal conto e il «Guadagno del
  mercante» non li vede; l'«Utile di bottega» sì, perché conta tutto ciò che si è speso.
- **Trasformare non è comprare né vendere**: non muove il mercato e non fa scattare «alla conclusione di uno scambio»
  (D611). Lo fanno l'acquisto dei lingotti e la vendita della spada.

**La commissione** non chiede altro. Se Kelvin porta i suoi lingotti e paga 20 corone, il lavoro è di Kelvin: chi lavora
è Bram, il compenso è 20, e la spada nasce nella borsa di Kelvin al costo dei lingotti più 20. Se invece Kelvin
compra una spada fatta con il ferro di Bram, è una lavorazione di Bram e poi uno scambio normale.

**Conseguenza da ricordare con P3**: oggi il costo e il valore si tengono per tipo di oggetto, non per copia
(`backend/app/models.py:4424`). Con una spada comune e una incantata nella stessa borsa, il costo sarebbe la media delle
due. Quando arriva la copia con qualcosa di suo, costo e valore devono poter essere suoi (chiude D181).

---

## 5. Il nucleo minimo e le tappe

### Tappa 1 — La lavorazione, senza ricette

Il più piccolo passo che chiude D632 e serve subito al tavolo.
- Il Master sceglie **di chi sono le cose**, **chi lavora** e con quale skill (il grado si legge), che cosa **entra**, che
  cosa **esce** (un oggetto del catalogo, uno creato in quel momento, o niente), quanto dura, il luogo e il compenso se ci
  sono, un tiro se l'ha chiesto.
- **L'anteprima** dice quanto costerà, quanto vale e quale margine resta. Poi tutto avviene insieme, o niente.
- Il tempo passa per chi lavora; l'uso della skill si conta (D66: il progresso lo dà il Master).
- Il giocatore la propone per il suo PG con una richiesta (D13), come un incantesimo improvvisato (D543).
- Resta scritta come fatto, con chi, che cosa, dove e quando. Si annulla come uno scambio: solo l'ultima.
- **Contenuti**, tutti semi provvisori (D26): lingotti, legno, erbe, fiale con il loro valore; il valore della Spada di
  Ferro; l'attività «Lavoro»; le skill Alchimia, Cucina e Incantamento accanto a Forgia.

Copre: forgiare, alchimia, cucina, smontare, raccogliere, inventare. **Si prova al tavolo prima di proseguire** (come D613).

### Le tappe dopo

| Tappa | Che cosa | Peso | Aspetta |
|---|---|---|---|
| 2 | **La durabilità e la riparazione** (P4): scende alla chiusura dello scontro, la copia rotta, la lavorazione su una copia | piccolo | domanda 6 |
| 3 | **Le ricette** (P2): si imparano, si usano, si consolidano da un lavoro riuscito; il giocatore le usa da sé | medio | domande 2 e 3 |
| 4 | **La copia con qualcosa di suo** (P3): qualità, incantamento, nome, valore e costo della copia | grande: tocca le pile, il registro e il guadagno | domanda 5 |
| 5 | **Il lavoro nelle routine**: il passo che produce, con il rendimento decrescente | medio | tappa 3, e R-3 e R-5 delle [routine](STUDIO_ROUTINE.md) |

La tappa 2 viene prima delle ricette perché è piccola e dà a Bram il mestiere che il canone gli assegna. Le tappe 3 e 4
non dipendono l'una dall'altra: l'ordine lo può scegliere l'autore.

Due dettagli si chiederanno alla tappa 3, perché prima non cambiano nulla: se una ricetta può chiedere «un metallo
qualsiasi» (una categoria per id, come «produce» e «cerca» di un regno, D299) invece di quel lingotto, e se smontare un
oggetto insegna la sua ricetta.

---

## 6. Domande per l'autore

Per partire con la tappa 1 bastano la **1**, la **3** e la **4**. Le altre servono prima della loro tappa. I numeri
(prezzi, durabilità persa, tempi) non sono qui: sono valori di partenza che il Master cambia (D26).

**1. Un gesto solo per tutti i mestieri?**
Forgiare, cucinare, distillare, smontare e raccogliere diventano una cosa sola, la «lavorazione»: che cosa entra, che cosa
esce, chi lavora, per quanto tempo. È un pezzo nuovo del modello.
- *Al tavolo*: Marta che fa lo stufato e Bram che fa la spada usano la stessa finestra. Mentre Bram lavora otto ore, il
  tempo passa per lui e non per gli altri.
- *Ipotesi senza risposta*: sì.
- *Difficile da disfare*: le lavorazioni registrate restano come storia; dividerle dopo per mestiere sarebbe lungo.

**2. Una ricetta è un'abilità o una cosa a sé?**
- *Al tavolo*: **come abilità**, «Forgiare una spada di ferro» compare fra ciò che Kelvin sa fare; la impara da Bram, da un
  tomo o da una gilda come ogni altra abilità, e può metterla in una routine. **Come voce a sé**, c'è un ricettario separato
  dalle abilità, più ordinato, ma tutto ciò che serve per impararla e usarla va costruito.
- *Ipotesi*: un'abilità, mostrata in un gruppo suo («Ricette») per non affollare la scheda.
- *Difficile da disfare*: passare dall'una all'altra dopo vuol dire spostare tutte le ricette scritte.

**3. Che cosa può creare un giocatore senza chiedere al Master?**
- *Al tavolo*: Kelvin sa forgiare la spada di ferro e ha tre lingotti. Può farla da solo, la sera, o deve aspettare che il
  Master accetti?
- *Ipotesi*: con una **ricetta che conosce** e i materiali in borsa fa da sé, perché la ricetta è già stata approvata, come
  una routine (D381). **Senza ricetta** è una richiesta, come un incantesimo improvvisato (D543). Finché le ricette
  non ci sono, ogni lavoro di un giocatore è una richiesta.

**4. Il tempo di chi lavora per sé è un costo?**
D610 dice che il fabbro valuta il guadagno «sul costo delle materie prime e della manodopera».
- *Al tavolo*: Bram compra 30 corone di ferro, lavora un giorno da solo e vende la spada a 80. Ha guadagnato **50**, cioè la
  sua giornata è il guadagno? Oppure la giornata vale, per esempio, 5 corone, la spada è costata 35 e il guadagno è **45**?
- *Ipotesi*: conta solo la manodopera pagata a qualcuno, quindi 50. Il costo resta denaro uscito davvero, e l'anteprima mostra
  accanto quanto rende ogni ora di lavoro.
- *Se scegli l'altra*: serve una tariffa del lavoro, una per tutti o per ciascun artigiano, che il Master scrive.

**5. La qualità è una scala, o basta dire che cosa quella copia ha di speciale?**
In tutti e due i casi è la singola copia ad avere qualcosa di suo, e l'incantesimo usa lo stesso pezzo.
- *Al tavolo*: **con la scala**, Bram fa un lavoro ottimo e la spada diventa «Spada di Ferro, eccellente»: colpisce un po' di
  più e vale di più, da sé, ogni volta. **Senza scala**, il Master scrive caso per caso «Lama ben bilanciata: +5%» e
  il valore.
- *Ipotesi*: la scala del regolamento, otto gradini che il Master può cambiare, ognuno con ciò che dà e quanto cambia il
  valore. Sceglie il gradino il Master, guardando il margine del tiro. Tre nomi si confondono con le rarità (Comune,
  Leggendario, Mitico): propongo «ordinaria», «da leggenda» e «oltre la materia», ma i nomi sono tuoi.
- *Finché non arriva*: ogni oggetto creato è uguale agli altri del suo tipo.

**6. Quando si rovina un oggetto, e che cosa succede a zero?**
- *Al tavolo*: l'armatura di Kelvin ha 60 punti. **Alla fine di ogni scontro** ne perde 4: dopo quindici scontri è a zero.
  A quel punto **è rotta**: resta sua, ma non dà più nulla e non si usa finché qualcuno non la ripara.
- *Ipotesi*: così. Si consuma solo ciò che si indossa e ha una durabilità scritta; ciò che succede fuori dagli scontri
  non conta, e il Master può sempre correggerla.
- *Le alternative*: a zero l'oggetto si distrugge (più duro: si può perdere la spada del nonno), oppure peggiora un po' alla
  volta (più realistico, ma i numeri della scheda cambiano di continuo).

# Prova al tavolo: le regole in profondità (5 dicembre)

Data: 5 dicembre 2026. Ramo `Post_Migrazione_1`, HEAD `820a243`, revisione 0101.
Prova fatta sull'API vera (uvicorn su `127.0.0.1:8761`) con un DB nuovo nella cartella di lavoro:
`STATISFY_DB_URL=sqlite:///C:/Users/giuse/AppData/Local/Temp/claude/s/637024191879/scratchpad/prova2_regole/regole.db`,
creato con `python -m app.seed --reset`. Il DB vero e i file del repository non sono stati toccati (questo rapporto a parte).
Ogni chiamata è nel registro `C:\Users\giuse\AppData\Local\Temp\claude\s\637024191879\scratchpad\prova2_regole\log.txt`:
`C<n>` qui sotto è il numero della chiamata nel registro. Gli script sono nella stessa cartella (`s0.py` … `s7.py`).
Il server è stato fermato alla fine; nel suo log non ci sono errori 500.

Utenti: `master` e `giocatore1`…`giocatore5`.

---

## 1. Le scene giocate

**Scena 1 — un PG per classe (D397, D407).** I giocatori creano Selvaggia (Mago, INT 26), Brando (Guerriero), Ombra
(Ladra), Ilaria (Chierica), tutti dell'Accademia di Traysimos (C5–C8). Ognuno nasce con la sua abilità di partenza e la
usa al primo turno dello scontro: Dardo arcano (colpisce sempre, 20 MP, ricarica 1), Attacco Possente, Colpo Furtivo,
Cura Minore (40–60 HP). La Maga ha anche Vis I, «Incantatore» e il Grimorio Basilare con 2 slot liberi (C322).

**Scena 2 — la Valle (D400, D399, D406, D408).** Il Master dà alla specie «Lupo capobranco» l'abilità «Morso del
capobranco» (C15, C17), apre la sessione 16 con i quattro presenti (C18) e lo scontro contro un capobranco e due lupi di
prateria (C19). Il capobranco morde Ilaria con l'abilità della specie (C42, 118 danni con il critico) e la ricarica di 3
turni resta sull'esemplare. Selvaggia va a terra (C81); Ilaria la cura e lei **si rialza** (C104: «Selvaggia si rialza.
HP 53»). Il Master segna la morte di Ombra (C110) e prova la cura su di lei (vedi B1). A scontro chiuso, EXP e bottino
(C171–C179): 6% dal capobranco di livello 5 e 4% da ogni lupo di livello 3 per un PG di livello 1, come il canone; con
`exp_pari_livello` portata a 3 a scontro aperto la stima diventa subito 7% e 5% (C173–C174). Le ricompense prima della
chiusura sono rifiutate (C176), la seconda volta 409 (C179).

**Scena 3 — la magia libera (D391, D394, D395, D396, D398).** Selvaggia, con Vis I, Ignis I e Spatium 0, improvvisa la
bomba termobarica (Vis + Spatium + Ignis, livello 7). La stima del giocatore è aperta, l'applicazione è del Master (C185,
403). Tutte e cinque le fasce, con il d100 dato a mano:
- **Grave** (Spatium 0): 9 punti, 90%, gravità 23; l'incantesimo fallisce, 69 danni a chi lancia, status «Backlash
  grave» perenne; Mana pagato 30, non 840 (C186).
- **Esempio del canone** (con Spatium I): 8 punti, 80%, gravità 22, al decimale (C201).
- **Minore** (Vis + Ignis, livello 3): gravità 8, va a segno, status 10 minuti (C203).
- **Moderato** (livello 4): gravità 11, va a segno a metà (12 contro 30 senza backlash), 11 danni a chi lancia, status
  24 ore (C209, C211).
- **Catastrofico** (livello 10, 11 punti): gravità 31, l'incantesimo fallisce, chi lancia va a terra (C217).
- **Correzione del Master** (C188–C194): togliere l'overcast cambia la fascia da grave a maggiore e sostituisce lo
  status; «non avvenuto» lo toglie; rimettere tutto lo riporta. Il giocatore riceve 403 (C196).
- **Apoteosi** (tetto 0) con «Concentrazione spezzata» (+3): probabilità 0 sulla bomba (C234).
- **Fattori situazionali e protezione**: la «Protezione dal backlash» concessa da un titolo con intensità 3 vale −3
  (C265); con Concentrazione spezzata, Fatica magica, Turbamento emotivo e Zona antimagia il Dardo arriva a 4 punti, 40%
  (C282).
- **Nucleo magico** (C290–C297): il moltiplicatore magico passa da 1,26 a 1,371 con il nucleo al grado 3 (divisore 70);
  con la regola `magia_divisore_base` a 50 diventa 2,3; con `magia_divisore_minimo` a 40 diventa 1,65. Tutto senza
  riavvio.
- **La teoria al Grado X** (C299–C308): Vis portata a X, la specializzazione crea «Vis: Impeto» sotto Vis; un
  incantesimo di livello 10 lanciato con la teoria ha grado 11 e nessun overcast.

**Scena 4 — fondere, consolidare, varianti (D402, D404, D405).** Fusione di Dardo arcano e Fiammella (C321: Vis + Ignis,
due effetti, livello da confermare). Il Master la lancia; il giocatore la scrive nel Grimorio (C324: Grado I, 1%, uno
slot in meno). Una seconda fusione a livello 3 si consolida con la pratica: richiesta, contesto con costo e ricarica,
accettazione (C326–C329). «Dardo arcano» proposto con Ignis diventa «Dardo arcano (Selvaggia)», collegato all'originale
che non cambia (C333–C335); «Fiammella» identica è riconosciuta come «stessa» (C339).

**Scena 5 — duello con un PNG mago (D395 reazioni, D403, D401 nello scontro).** Fra' Teodoro con Vis I e
«Deflettore» (Vis + Spatium, livello 5, reazione). Selvaggia lancia il Dardo, si apre la finestra, Teodoro reagisce: il
backlash si tira anche sulla reazione (C373: 70%, gravità 17, maggiore, il Deflettore fallisce, 34 danni a Teodoro, il
Dardo arriva). Visti: Ilaria e Selvaggia ricevono i visti degli incantesimi lanciati nel turno (C396–C399). Improvvisato
nello scontro: anteprima al giocatore, azione al Master (C408–C411, C435).

**Scena 6 — le regole come dati (D410–D413) e «niente limiti di sistema».**
- `magia_costo_coefficiente` 10 → 1: un incantesimo di livello 10 costa 110 invece di 1100 (C305–C308).
- Import JSON del Master (C-IMPORT nel registro): una rarità nuova «Arcano» e la precisione 50 + DEX/10. La precisione
  di Ombra passa da 72,4 a 52,4 alla lettura dopo; «Arcano» è subito in `/api/rules` e nei candidati; un topo «arcano»
  ha 30.000 HP e dà EXP × 1000 (C453–C461).
- `creazione_punti_bonus` 20 → 30: la creazione chiede esattamente 30 punti (C497–C499). `morte_livello_protetto` 2 → 0:
  Brando di livello 3 perde 1,5 livelli (C503).
- **Una concessione batte un default**: la passiva «Furia» (flag `azioni_extra`, da un titolo) dà a Brando due azioni
  principali, e le usa tutte e due (C477–C486). La passiva «Figlio dello spazio» (rischio −2, vale usando Spatium) toglie
  2 punti alla bomba e niente alla lancia senza Spatium (C490–C493): il canone «Spatium non si piega prima del Grado V…
  una concessione che dica altrimenti vince» si scrive con i pezzi che ci sono.

**Scena 7 — il racconto della sessione (D409).** La sessione 16 elenca presenti, gesti e scontri; il giocatore di Ombra
vede gli scontri ma non i gesti di altri (C494–C495).

---

## 2. Che cosa ha funzionato

Le classi si giocano subito; D399 rialza; D400 carica e salva le ricariche dell'esemplare; EXP e bottino seguono il
canone e le regole; le cinque fasce, il Mana sul grado, l'Apoteosi con il tetto, la protezione per intensità, la
correzione del Master sullo status e il backlash delle reazioni fanno esattamente ciò che dicono D391–D395; la teoria vale
grado + 1; il divisore del nucleo segue le tre regole; fusione, grimorio, pratica e variante collegata funzionano; le
regole cambiate valgono dalla richiesta dopo; rarità e derivate importate valgono subito. Due concessioni contro un
default (azioni extra, rischio condizionato a una sfera) funzionano senza codice.

---

## 3. Che cosa non va: la tabella

Gravità: alta = cambia l'esito al tavolo senza che nessuno se ne accorga; media = una regola o un dato non vale dove
dovrebbe; bassa = fastidio o lettura sbagliata.

| id | tipo | gravità | cosa | prova | proposta |
|---|---|---|---|---|---|
| B1 | BUG | alta | Un PG che è morto ed è tornato resta «morto» nello scontro strutturato. `death` è l'esito dell'ultima morte (si toglie solo all'azione successiva dalla plancia o dal gesto), ma il motore lo legge come «è morto adesso» (D399). Ombra, rinata con 1 HP, combatte con `morto: true`; quando cade di nuovo la cura è rifiutata («è a terra: non può essere scelto»), mentre Brando, mai morto, a terra si cura. Agire nello scontro non toglie `death`. | C110, C116, C124, C127, C141–C143 | «È morto adesso» come status del catalogo trovato dal suo flag (lo mette la morte, lo toglie il respawn o una rianimazione), non un campo: è anche il pezzo per il contratto futuro di D399 sulla rianimazione. Subito: `morto()` vero solo se `death` c'è **e** gli HP sono a 0. |
| B2 | BUG | media | Il livello massimo di lancio è una regola (`magia_livello_massimo`, D410) ma il catalogo e le richieste lo bloccano a 10. Con la regola a 12 l'improvvisato di livello 11 passa (chiede 1.100 MP), l'incantesimo del catalogo di livello 11 no («deve essere al massimo 10»). Con la regola a 8 l'improvvisato di livello 9 è rifiutato: lì la regola vale. | C441–C445 | Togliere `le=10` dagli schemi e lasciare il controllo a `abilita._livello` (che legge già la regola). |
| B3 | BUG | media | Le creature entrano nello scontro con numeri scritti nel codice invece delle regole `scala_*` (D410): arma × 0,8 / × 1,2, precisione 75, evasione 5 + liv/10 fino a 40, critico 5, iniziativa 10 + liv/10. Con `scala_precisione` 60 e `scala_arma` 0,5/1,5 il topo entra con precisione 75 e arma [13, 19]; dopo un'azione la precisione diventa 60 (rilettura), l'arma resta [13, 19]. | C466–C468 | Costruire il combattente dalla funzione che già legge le regole (`rules.scala_del_livello`, `rules.creature`), anche per l'arma. |
| B4 | BUG | bassa | Le abilità della specie (D400) non ci sono quando l'esemplare entra: il capobranco ha solo «Attacco» finché qualcuno non agisce; dopo la prima azione compare «Morso del capobranco». Il Master che guarda lo scontro all'inizio (o fa un'anteprima) non le vede. | C19 contro C23 | Lo stesso punto di B3: caricare l'esemplare con il nucleo (`PM.carica`) quando nasce nello scontro. |
| B5 | BUG | media | Un incantesimo lanciato come reazione non lascia il «visto» (D403). Selvaggia vede Teodoro lanciare il Deflettore e non ne tiene nulla; lo stesso turno dopo, il suo «Lampo nudo» lanciato nel turno sì. | C373, C376 contro C396, C398 | Chiamare `IMP.registra_lancio` anche nella rotta della reazione, come nell'azione. |
| B6 | BUG | bassa | Il Master dà 200 MP a un PNG nello scontro: risposta 200, il valore resta 0, nessun messaggio (il valore è tagliato al massimo, che è 0). | C348 | Un 422 come le rettifiche («non possiede la risorsa»), o un avviso nel registro. |
| B7 | BUG | bassa | La bozza da un visto senza sfere riconosciute ha `sfere: []`, e la definizione la rifiuta con un messaggio tecnico («List should have at least 1 item»). Ilaria non può imitare ciò che ha visto senza aggiungere da sé le sfere, e non sa quali. | C401, C402 | Vedi T5 e Q3: o le sfere non riconosciute entrano a grado 0, o il messaggio dice «scegli almeno una sfera». |
| T1 | TENSIONE | alta | L'improvvisato non ha ricarica né tempo di lancio: lo stesso incantesimo di livello 4 si improvvisa due volte di fila fuori scontro e in due turni di fila nello scontro, mentre la stessa idea consolidata ha 2 turni di ricarica. Improvvisare conviene più che consolidare. | C316–C317, C411, C435 | Vedi §4. |
| T2 | TENSIONE | media | Costo e ricarica sono congelati nella meccanica di ogni incantesimo del catalogo. Con `magia_costo_coefficiente` a 1 il Dardo costa ancora 20; con `magia_ricarica_divisore` a 1 «Dardo di brace» ha ancora 2 turni. La scheda e l'elenco delle abilità mostrano 180 MP, chi lancia ne paga 30 (D395 parla solo di Forgia e anteprima). | C309, C332, C331, s6g (ultima riga) | Vedi §4. |
| T3 | TENSIONE | alta | Un PNG o un esemplare senza scheda ha 0 MP: non può pagare nessun incantesimo con un costo, nemmeno improvvisato (il Mana sul grado costa almeno il livello 1), e `forza` del Master non basta. Teodoro (livello 40) lancia solo ciò che ha costo vuoto; un incantesimo del catalogo con `costi: []` è gratis anche per un PG. | C383, C388, C396 | Vedi §4. |
| T4 | TENSIONE | media | Il tetto dell'effetto dello scarto (D391) vale solo per le formule che usano l'efficacia. La bomba con formula «fissa» 100 fa 100 anche al grado 1 (efficacia 7 → 1 scritta nel registro, ma senza effetto). La libertà della meccanica scavalca il tetto. | C183 | Vedi §4. |
| T5 | TENSIONE | media | Il visto tiene l'effetto e solo le sfere riconosciute (D403), ma l'effetto dice la sfera: Ilaria, che non conosce Vis, legge «molt. magico Vis» nella bozza. O la sfera è riconosciuta, o l'effetto la nasconde. | C401 | Vedi §4. |
| T6 | TENSIONE | media | Una rarità nuova vale subito (D413), ma la sua crescita no: `crescita_arcano` non esiste e non si può creare (404 «Rarità non trovata»), perché l'elenco delle regole è nel codice. | C452 | Vedi §4. |
| T7 | TENSIONE | bassa | La correzione del Master sistema lo status della fascia (D395) ma non il danno né l'esito dell'incantesimo: dopo «non avvenuto» Selvaggia resta a 0 HP e la bomba resta fallita. È scritto (API.md), ma al tavolo il Master deve ricordarsi una rettifica a parte. | C188–C194 | Vedi §4. |
| T8 | TENSIONE | bassa | La stima del gesto non dice ciò che conta per la magia: mostra «Manichino subisce 100 danni» con il 90% di backlash grave (che fa fallire l'incantesimo), e rifiuta con 422 la stima di un incantesimo che chi lancia non può pagare. | C183, C302 | Vedi §4. |
| D1 | DOC | bassa | API.md, il gesto: «con `livello` una creatura della scala; senza `hp` non muore». Con `hp: 5000` e `livello: 5` il manichino ha la vita della scala (HP 111): quale vince non è scritto. | C201 | Scrivere che `livello` sostituisce `hp`, o farlo valere al contrario. |
| D2 | DOC | bassa | API.md, `POST /{id}/combattenti/{cid}`: non dice che `hp`/`mp`/`sp` sono tagliati al massimo e che `hp: 0` lascia il combattente in piedi (serve anche `vivo: false`). | C116, C120, C348 | Una riga in API.md (o vedi Q5). |
| Q1 | DOMANDA | — | Il canone (Magic, «Creare è libero») dice che una concessione può dare il **frazionamento** (dividere il grado di Vis in tre principi). Non c'è un pezzo per farlo: manca un pezzo? | — | Se sì, un flag di passiva «frazionamento» con il numero di parti come dato. |
| Q2 | DOMANDA | — | Si può improvvisare una reazione? La rotta della reazione non ha `improvvisato` e rifiuta la chiave `imp:` («si usa una volta»). | codice di `reaction()` | — |
| Q3 | DOMANDA | — | D403 dice «solo le sfere che riconosce» e anche «le sfere che non conosce entrano al grado 0». Il codice le toglie dal visto (bozza senza sfere). Quale lettura vale? E un PG a terra vede lanciare? (Ilaria a terra riceve visti, C399.) Ogni lancio è un visto nuovo (Ilaria ha 4 visti dello stesso Dardo): va bene così? | C377, C399, C401 | — |
| Q4 | DOMANDA | — | Il tempo di lancio del canone (L/3 turni, +50% se combinato; regole `magia_lancio_divisore`, `magia_combinazione_tempo`) non si vede in nessun lancio, né improvvisato né del catalogo. È un dato per dopo? | C326, C411 | — |
| Q5 | DOMANDA | — | Il Master che porta un combattente a 0 HP lo lascia «vivo» (agisce ancora). È voluto (il Master decide a parte chi cade) o 0 HP deve voler dire a terra? | C116, C120 | — |

---

## 4. Le tensioni come contraddizioni TRIZ

**T1 — Improvvisare contro consolidare.**
Migliora: la libertà (un incantesimo senza definizione, D401). Peggiora: il valore del consolidamento e il prezzo «nel
tempo» che il canone dà alla magia (ricarica L/2, tempo di lancio).
- *Principio 3, qualità locale, + 24, intermediario*: la ricarica di un improvvisato va sulle **sfere** che usa (una
  ricarica con la chiave della sfera, durata dalla stessa regola `magia_ricarica_divisore`). Un incantesimo consolidato
  ha la sua ricarica, un improvvisato blocca le sue sfere: chi improvvisa sempre con Vis resta senza Vis. Solo dati:
  una regola sì/no «l'improvvisato ricarica le sfere».
- *Principio 22, trasformare il danno in vantaggio*: improvvisare applica uno status del catalogo trovato da un flag
  (per esempio «Fatica magica», +1 al rischio, dura un turno per livello). Chi improvvisa di continuo accumula rischio;
  consolidare è il modo per non pagarlo. Il Master cambia lo status, non il codice.

**T2 — Il numero sulla voce contro la regola globale.**
Migliora: ogni incantesimo è un dato suo (il Master ne tara uno). Peggiora: una regola cambiata non arriva agli
incantesimi che ci sono, e la scheda mostra un costo che nessuno paga.
- *Principio 2, estrazione, + 35, cambio di parametro*: la meccanica di un incantesimo tiene il costo come **riferimento
  alla formula** (come le derivate di D412: un albero, non un numero), e un numero solo quando il Master scrive
  un'eccezione. Il seme dei 20 MP del Dardo coincide con la formula, quindi si converte senza cambiare nulla al tavolo.
- *Principio 23, retroazione*: almeno la scheda e l'elenco delle abilità mostrano il costo calcolato con il Mana sul
  grado («30 MP (180 al livello richiesto)»).

**T3 — Il PNG leggero contro il PNG mago.**
Migliora: un PNG o un esemplare senza scheda costa poco al Master (statistiche dalla scala, D205). Peggiora: nessuno di
loro lancia magia con un costo, e il canone ha maghi fra i PNG.
- *Principio 26, copia*: la scala del livello dà anche il Mana, come dà già la vita (due regole nuove,
  `scala_mana_base` e `scala_mana_per_livello`). Chi ha una scheda resta com'è.
- *Principio 6, universalità*: il Mana è una risorsa concessa: la passiva «Incantatore» (che il Mago ha già) o una
  razza o specie concede la risorsa «Mana» con il suo massimo come parametro. Chi la riceve paga; chi non la riceve non
  lancia. È «descrivere, non elencare» (D119).

**T4 — La meccanica libera contro il tetto dell'effetto.**
Migliora: ogni effetto si scrive come si vuole (fissa, intervallo, dadi). Peggiora: lo scarto non ferma un effetto con
un numero fisso, quindi l'overcast conviene se il danno è scritto fisso.
- *Principio 17, un'altra dimensione*: il motore applica a ogni valore di un incantesimo il rapporto grado/richiesto
  (lo stesso che oggi cambia l'efficacia), qualunque sia la base della formula. Una regola sì/no
  «il tetto vale su ogni formula», sì nel seme.
- *Principio 10, azione preliminare*: la validazione dell'incantesimo segnala (non rifiuta) una formula fissa senza
  efficacia: il Master la vede alla conferma del livello.

**T5 — L'effetto visto contro la sfera non riconosciuta.**
Migliora: chi vede tiene ciò che l'incantesimo fa (D403). Peggiora: l'effetto porta il tipo di danno, cioè la sfera.
- *Principio 1, segmentazione*: nel visto il tipo di danno di una sfera non riconosciuta diventa «magico» (la visione
  sceglie che cosa resta, D354). Imitando, il PG sceglie lui la sfera e la paga a grado 0.
- *Principio 13, l'inverso*: la sfera non riconosciuta resta nel visto come «sfera ignota» a grado 0 (la seconda
  lettura di D403): l'imitazione si lancia subito, con lo scarto pieno su quella sfera.

**T6 — La regola validata contro la regola nuova.**
Migliora: ogni regola ha limiti e descrizione nel codice (`NUMERI_DEL_GIOCO`). Peggiora: il Master non può creare la
regola di una rarità che ha appena creato.
- *Principio 5, unione*: la crescita delle specie diventa una colonna della rarità, come `molt_creatura` (D413). Una
  rarità nuova porta da sé il suo numero.
- *Principio 15, dinamicità*: le regole «per rarità» (o per ogni voce di una tabella) si generano dalla tabella: una
  famiglia di regole con un prefisso e il limite comune, invece di un elenco fisso.

**T7 — Correggere lo status contro correggere tutto.**
Migliora: una chiamata sola per la fascia (D395). Peggiora: danno ed esito restano, il Master deve rettificare a mano.
- *Principio 11, cuscino preventivo*: il danno del backlash si registra nell'uso come una rettifica con il suo valore;
  la correzione lo restituisce (una rettifica inversa), senza rifare il lancio.
- *Principio 34, scarto e recupero*: la risposta della correzione propone le rettifiche da fare (HP da restituire,
  incantesimo da applicare) e il Master conferma con un clic.

**T8 — La stima precisa contro la stima utile.**
Migliora: la stima è il motore stesso (una funzione sola). Peggiora: non dice probabilità, gravità ed esito del
backlash, e non si può stimare ciò che non si può pagare.
- *Principio 23, retroazione*: la stima porta il blocco `backlash` (punti, probabilità, gravità, fascia, che cosa
  succede all'incantesimo), come l'uso registrato.
- *Principio 1, separazione nel tempo*: «MP insufficienti» è un avviso nella stima e un rifiuto solo in `applica`.

---

## 5. Le note di contorno

- I visti si accumulano: uno per lancio (Ilaria ha quattro visti dello stesso Dardo).
- `GET /api/improvvisati/pg` mostra il Grimorio Basilare con `scritti: []`: il Dardo arcano del canone non è uno slot
  (D397 lo dice: «solo l'oggetto e il suo testo»).
- «Protezione dal backlash» compare fra le abilità del combattente nello scontro con `azione: principale`: è una
  passiva, non si usa.
- Il contesto «Fuori combattimento» non rigenera il Mana: è una regola di contesto, non l'ho cambiata.

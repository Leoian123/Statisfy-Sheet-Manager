# Algoritmi

Le formule del gioco **ancora in prova**, una per voce, da ritoccare qui. Nato il 24/12/2026 dal
[flusso del crafting](FLUSSO_CRAFTING.md): l'autore le prende così per ora, e la matematica si rivedrà.

**Come si usa.**
- Una formula in prova ha la sua fonte **qui**: gli altri documenti la citano con il numero (A1, A2…). Se dicono altro,
  vale questo file. Il numero non cambia e non si riusa.
- **[A]** l'ha detto l'autore (D643–D678); **[I]** è un'ipotesi. Tutti i **valori** sono [I] e, nel programma, dati che il Master cambia
  (D26): righe di `regola` o voci del catalogo, mai costanti.
- Chi cambia una formula aggiorna l'esempio, guarda «Se cambia» e aggiunge una riga in fondo.
- **Nel programma** ci sono A1–A5, A7–A11, A13, A18, A16, A20–A23, A25–A29, A33 e A34: stanno in
  `backend/app/conti_lavoro.py`, e i loro numeri sono le regole `lavoro_*`. C'è anche A35, in `backend/app/studio.py` con le regole `studio_*`. La scala di A6 è nel catalogo (Qualità), i livelli di A12 nella scala delle
  rarità. Oggi il materiale vale sempre 1 in A7, e gli sconti di A21 non ci sono. Le altre voci non sono nel programma.
- Fuori da qui: le formule che il programma usa già stanno in [REGOLE/](REGOLE/) e nel catalogo.

## Come si legano

```mermaid
flowchart LR
    A1[A1 Maestria] --> A2[A2 Tiro]
    A3[A3 Difficoltà] --> A2
    A20[A20 Livello del requisito] --> A21[A21 Fascia di chi lo usa]
    A21 --> A3
    A2 --> A4[A4 Punti]
    A4 --> A5[A5 Difetto]
    A4 --> A6[A6 Qualità]
    A5 --> A6
    A1 --> A7[A7 Potenza]
    A6 --> A7
    A7 --> A8[A8 Danno]
    A7 --> A9[A9 Effetti]
    A8 --> A10[A10 Punti a una statistica]
    A8 --> A11[A11 Rarità]
    A9 --> A11
    A5 --> A11
    A11 --> A12[A12 Requisiti suggeriti]
    A14[A14 Influsso] --> A11
    A1 --> A15[A15 Nascere evolutivo]
    A11 --> A16[A16 Requisito di una ricetta]
    A3 --> A16
```

## Il lavoro

### A1. Maestria

`M = grado principale + 0,20 × 1ª ausiliaria + 0,10 × 2ª + 0,05 × 3ª`

- L'abilità principale più piccoli bonus dalle ausiliarie **[A]**; le quote **[I]**. Valgono da subito, a
  qualunque grado, ma solo quelle che c'entrano **[A]**.
- Esempio: grado X con tre ausiliarie a X → 10 × 1,35 = 13,5.
- Se cambia: A2 e A7. Le quote insieme restano sotto 1 **[A]** (D664), o un maestro d'altro batte lo specialista.

### A2. Tiro di un passaggio

`risultato = 20 + 35 × √M + dado`; `margine = risultato − difficoltà`

`dado = numero a caso fra −max(0, 40 − 4M) e 20 + max(0, 20 − 2M)`

- La parte di caso va da −x a +x e la maestria la riduce, fino a farne solo un bonus **[A]**; radice e numeri **[I]**.

| M | Parte fissa | Dado |
|---|---|---|
| 1 | 55 | da −36 a +38 |
| 4 | 90 | da −24 a +32 |
| 6 | 105,7 | da −16 a +28 |
| 10 | 130,7 | da 0 a +20 |

- Se cambia: tutte le percentuali di riuscita, di difetto e di pezzo perso scritte nel flusso, passo 4.

### A3. Ambizione e difficoltà

`ambizione = gradino (A9) della somma delle potenze di tutte le promesse, a qualità di base, con chi lavora`, da 1 (Comune) a 8 (Divino)

`difficoltà = 30 + 20 × ambizione`: Comune 50, Raro 90, Unico 130, Leggendario 150, e i valori in mezzo

- L'ambizione non si sceglie, si calcola, e la difficoltà la segue **[A]** (D708); i numeri, e che stia anche fra due gradini, **[I]**. Nessun limite alla potenza **[A]**.
- **Tre promesse uguali invece di una** alzano l'ambizione di 0,68 gradini, cioè la difficoltà di 14. È così che si paga una promessa in più.
- **Il freno [A]**: chi lavora può dare a una promessa meno forza di quella che sa dare, prima del primo pezzo. La qualità moltiplica la forza frenata **[I]**.
- In una rielaborazione si sommano anche le promesse che l'oggetto ha già **[I]**. I materiali non contano mai qui **[I]**: svelerebbero quelli che non si conoscono.

Quante volte su 100 una promessa sola riesce a mano, insistendo, per chi userà un oggetto della sua fascia:

| Grado | statistica 10 | 60 | 150 | 400 | 1.000 |
|---|---|---|---|---|---|
| I | 72 | 4 | 0 | 0 | 0 |
| III | 99 | 39 | 3 | 0 | 0 |
| V | 100 | 96 | 47 | 2 | 0 |
| VII | 100 | 100 | 99 | 47 | 1 |
| X | 100 | 100 | 100 | 100 | 96 |

- **Chi è molto forte e poco pratico deve frenarsi**: a grado I con statistica 60 dà 60 di forza e riesce 4 volte su 100; fermandosi a 10 riesce 72 volte. È voluto: la forza senza mestiere rovina il pezzo.
- È la difficoltà di un oggetto fatto per la sua fascia. Per chi sta più in basso si aggiunge A21.
- Se cambia: A7, A21 e la rapidità dei maestri (flusso, §7).

### A4. Punti, avvisi, pezzo perso

| Margine | Punti |
|---|---|
| da 0, sotto 20 | +1 |
| da 20, sotto 40 | +2 |
| da 40 | +3 |
| negativo | gli stessi, tolti |

- Con almeno un passaggio la promessa c'è, alla qualità dei suoi punti (A6). Sotto zero c'è l'avviso: chi lavora si ferma o insiste **[A]**.
  Sotto il gradino più basso, cioè da −3, il pezzo si rompe e gli altri restano **[A]** (D669, D687). Ogni tentativo perso aiuta il prossimo (A27). Un margine di −40 o peggio è un critico negativo: perso subito, senza scelta **[A]**; la soglia **[I]**.

### A5. Difetto

`possibilità del difetto = 100%, modificata da passive e attive, fra 0 e 100`

- Si tira a fine lavoro, solo se si è scesi sotto zero almeno una volta, uno per ogni promessa andata male **[A]** (D663).
- Modificatori nell'ordine di sempre: `imposta`, `somma`, `aumenta` (D17).
- Esempio: un talento da −40 → 60%.

### A6. Qualità

| Punti | Qualità | Moltiplicatore |
|---|---|---|
| −2 | scadente | × 0,6 |
| 0 | povero | × 0,8 |
| 3 | base | × 1 |
| 6 | buono | × 1,1 |
| 9 | eccelso | × 1,25 |
| 12 | capolavoro | × 1,5 |

- I nomi sono **[A]** (D687); punti e moltiplicatori **[I]**.
- Un difetto fa scendere di un gradino la promessa che ha guastato; sotto scadente si rompe **[A]** (D687). L'oggetto porta il nome della
  qualità più bassa fra le sue promesse **[A]** (D665).

### A13. Passaggi al giorno e stanchezza

`passaggi al giorno = (4 + 2 × log₂(Vitalità ÷ 10)) × bottega`, con `bottega` = 1 normale, 1,25 buona, 1,5 eccellente

`malus al tiro = (passaggi oltre il limite) × malus di stanchezza`, dove `malus di stanchezza = 10`, modificabile

- La Vitalità decide i passaggi, si può insistere oltre il limite con un malus che cresce **[A]**; la curva e il 10 **[I]**. Vitalità 10 → 4, 100 → circa 11, 1.000 → circa 17.
- La bottega dà tempo e non facilità **[A]** (D659). Nel programma non è un fattore a parte: è ciò che il luogo dà a chi ci lavora, di solito Velocità e Tenuta
  nel lavoro (D704, A34). I valori **[I]**. Vitalità 100: 11 passaggi, 16 in una bottega eccellente.
- **Il 10 si tratta con un talento o con una statistica [A].** È un valore derivato del catalogo, come la precisione
  (D412): i talenti lo cambiano con i modificatori (D17), e una statistica entra nella sua formula come dato, senza codice
  **[I]**.
- Per una futura **Forza di volontà**, che oggi non esiste fra le statistiche: `malus = 10 × 100 ÷ (100 + Volontà)`. Cala
  sempre e non arriva mai a zero; toglierlo del tutto resta a un talento **[I]**.

| Volontà | Malus per passaggio | Al 3º passaggio in più |
|---|---|---|
| nessuna, o 0 | 10 | −30 |
| 50 | 6,7 | −20 |
| 100 | 5 | −15 |
| 300 | 2,5 | −8 |
| 1.000 | 0,9 | −3 |

## L'oggetto

### A7. Potenza di una promessa

`P = M × statistica × materiale × qualità × (1 + 0,05 × (grado nella promessa − 1))`; la somma delle P di un'opera dà l'ambizione (A3) e la rarità (A11)

- Materiale, cioè quanto è potente (la lavorabilità sta in A21): comune × 1, buono × 1,5, raro × 3. Il dono di un talento non conta nell'ambizione **[I]**; alzare di una rarità
  vale × 5 **[I]**, ed è roba da talenti Unici in su **[A]**.
- Che la maestria in quella promessa la renda più forte è **[A]** (D712); il 5% per grado **[I]**, regola `lavoro_maestria_forza`. Al X è × 1,45: il danno sale di circa il 17% (A8). Come la
  qualità, conta in ciò che esce e nella rarità, non nella difficoltà (A3) né nella fatica (A26) **[I]**.
- Una potenza per promessa, statistica senza tetto **[A]**; il prodotto **[I]**, sul modello dei miracoli (D67).
- Esempio: M 6, statistica 250, capolavoro, materiale comune → 2.250.
- Se cambia: A8, A9, A10, A11, e il giro dell'artigiano che indossa le sue opere.

### A8. Danno dalla potenza

`danno = 15 × (P ÷ 10)^0,4307` (l'esponente è log₅ 2: potenza × 5, danno × 2). Al contrario: `P = 10 × 5^log₂(danno ÷ 15)`

- Esempio: P 2.250 → 155. Danno 310 → P circa 11.300.
- **Più pezzi sullo stesso numero** sommano la P, e il numero si calcola una volta sola **[A]** (D701): 500 + 500 → 109, non 162. Vale anche per A22 e A33.
- Se cambia l'esponente: **resti sotto 1**, o il giro dell'artigiano non si ferma più.

### A9. Numero di un effetto

`gradino = 1 + log₅(P ÷ 10)`; `numero = passo × gradino`. Al contrario: `P = 10 × 5^(numero ÷ passo − 1)`

| Effetto | Passo |
|---|---|
| danno in più al primo colpo | 8% |
| soglia di vita sotto cui scatta | 3% |
| bonus a una prova in un certo contesto | 3 |

- Il programma propone il numero **[A]**; i passi **[I]**, tarati su un solo oggetto.
- Esempio: P 11.250 → gradino 5,4 → +43% al primo colpo.

### A10. Punti a una statistica

`punti = danno equivalente (A8) ÷ 6`: Comune 2,5, Non comune 5, Raro 10, Epico 20, Unico 40, Leggendario 80, Mitico 160, Divino 320

- In punti, mai in percentuale **[A]**; il ÷ 6 **[I]**. I valori sono quelli dell'inizio di ogni rarità.

### A11. Rarità

`forza = somma delle potenze dei pregi`; poi ogni difetto toglie un gradino di rarità **[A]** (D687), mai sotto la più bassa

| Forza da | 10 | 50 | 250 | 1.250 | 6.250 | 31.250 | 156.250 | 781.250 |
|---|---|---|---|---|---|---|---|---|
| Rarità | Comune | Non comune | Raro | Epico | Unico | Leggendario | Mitico | Divino |

- Vale per ciò che si crea; il bottino ha un calcolo a sé **[A]** (A24).
- Un braccio di ferro fra pregi e difetti **[A]**; la formula **[I]**, presa così per ora dall'autore (24/12).
- Un'abilità vale la soglia della rarità che ha detto il Master, chiunque la metta **[A]** (D697): Rara = 250.
- Danno ed effetti si riportano a potenza con le formule al contrario di A8 e A9. Per un'abilità senza numeri, chi approva
  dice a quale rarità vale. I requisiti non contano: chiedere poco è l'obiettivo, non un pregio **[A]** (D658). Il Master conferma (D10).
- Esempio: «La Promessa di Thanatos», 11.300 + 3 × 6.250 = circa 30.000 → Unico; con un difetto → Epico.

### A12. Requisiti suggeriti

| Rarità | Comune | Non comune | Raro | Epico | Unico | Leggendario | Mitico | Divino |
|---|---|---|---|---|---|---|---|---|
| Statistica | 10 | 125 | 300 | 600 | 1.000 | 1.500 | 2.000 | non definito |
| Livello | 1 | 25 | 60 | 120 | 200 | 300 | 400 | 500 |

- Solo un suggerimento, da ignorare liberamente: requisiti e potere sono legati solo debolmente **[A]**.

### A14. Influsso

`possibilità = 0,1% per ogni influsso, se il fatto è successo più di una volta nel lavoro`

- Mai a caso, sempre da qualcosa che è entrato nel lavoro **[A]**; 0,1% e «più di una volta» sono l'esempio dell'autore. Un
  tiro per influsso, a fine lavoro **[I]**. Per ciò che non si ripete (il giorno, una statistica) basta esserci.
- Possibilità, volte e statistica minima le scrive il Master su ogni influsso (D723). Nessun modificatore le ritocca.
- Quanto è raro: possibilità di vederne almeno uno.

| Lavori fatti | 1 influsso per lavoro | 3 | 10 |
|---|---|---|---|
| 100 | 10% | 26% | 63% |
| 300 | 26% | 59% | 95% |

### A15. Nascere evolutivo

`possibilità = 0 sotto M 10; 1% da M 10 in su`

- Serve una certa maestria **[A]**; soglia e numero **[I]**. Contratto: vedi [flusso](FLUSSO_CRAFTING.md) §12.

### A16. Requisito suggerito di una ricetta

`rarità di riferimento = la più alta fra quella del valore in corone (D521) e quella della forza (A11) di ciò che ne è già uscito`; vuota finché non ne è uscito niente (D708)

| Riferimento | Comune | Non comune | Raro | Epico | Unico | Leggendario | Mitico | Divino |
|---|---|---|---|---|---|---|---|---|
| Grado nel mestiere | II | III | V | VII | IX | X con tre ausiliarie a X | XX | XXX |

- Il requisito sale con il valore dell'oggetto, in preziosi o in potenza **[A]**. Corone e forza hanno le stesse soglie,
  quindi si confrontano da sole: un anello d'oro inutile in battaglia chiede comunque un buon orafo.
- Il grado è il primo con cui il lavoro a mano, insistendo, riesce almeno 85 volte su 100 **[I]**. Nel programma si calcola da A1–A4 e dalla scala delle
  qualità: dà gli stessi gradi fino a Unico; sopra conta l'abilità da sola e consiglia XIII, XVII e XXII.
- È un suggerimento: la ricetta può chiedere altro (una classe, una statistica, un livello) o niente.
- Se cambia A1, A2 o A3, va ricalcolato. Vale per un oggetto della sua fascia: se ne serve chi sta più in basso, il grado
  sale con A21.

### A17. Quanto insegna un lavoro

`punti = fatica × 0,9 × (10 − grado nella promessa) ÷ 9`: il 90% alla promessa, il 10% al mestiere, che nel lavoro in cui una promessa
riesce per la prima volta ne prende una volta e mezza

- Che si impari secondo il tempo e la fatica, quasi tutto la promessa e un poco il mestiere, che la promessa si esaurisca e che una nuova premi il mestiere è
  **[A]** (D712); i numeri **[I]**, regole `lavoro_impara_*`. La fatica è quella pagata, dopo gli sconti (A34): per questo né gli attrezzi né la maestria accorciano i giorni
  qui sotto, solo la giornata più lunga di chi regge di più (A13). Nessun conto delle ripetizioni.
- Giorni pieni di lavoro, senza il premio (un anno di gioco ne ha 360). «Largo» = 81 promesse portate al II, la strada più corta; «stretto» = 9 promesse portate al X.

| Chi | Promessa al II | al V | al X | Mestiere al X, largo | stretto |
|---|---|---|---|---|---|
| Vitalità 10 (4 di fatica al giorno) | 31 | 151 | 786 | 2.500 | 7.072 |
| Kelvin (12) | 10 | 50 | 262 | 833 | 2.358 |
| Vitalità 1000 (17) | 8 | 36 | 184 | 588 | 1.664 |

- **Almeno un anno e mezzo [A]** (D712), 540 giorni. Con un premio in ogni singolo lavoro, cioè solo promesse mai fatte, Kelvin ne impiega 555; solo chi ha Vitalità
  1000 scenderebbe sotto, a 392.
- La ricetta insegna quanto un solo passaggio **[A]**. «Ricetta» qui è il bottone: chi rifà a mano un'opera di cui ha la
  ricetta impara da ogni passaggio, perché è un lavoro a mano **[A]** (D663).
- `scomporre = 10 × 2^(gradino della rarità − 1) passaggi`: Comune 10, Raro 40, Leggendario 320, Divino 1.280. Che un capolavoro
  scomposto faccia fare un balzo è **[A]** (D666); la curva **[I]**. Un Leggendario vale circa un mese di lavoro a mano di chi ha
  Vitalità 100 (A13).
- **Nel programma** (D718): `lavoro_smonta_fatica × lavoro_smonta_passo^(gradino − 1)`, solo per una base nuova o più pregevole; si divide come ogni lavoro, e al mestiere va
  il suo 10% con il premio. Un Leggendario gli dà 43 punti **[I]**.

### A18. Compatibilità fra abilità

| Legame | Trasferimento |
|---|---|
| gemelle | 80% |
| compatibili | 60% |
| diverse | 30% |

- I tre gradini e le percentuali li ha detti l'autore **[A]**, sul principio di Pareto.

`grado per il modificatore = il più alto fra M (A1) e trasferimento × min(grado dell'altra abilità, 10)`

- **Si trasferisce solo il modificatore del tiro [A]**, cioè la parte fissa di A2 (20 + 35 × √grado), e solo le basi: oltre
  il grado X non passa niente **[A]**. Un fabbro XXX, con mestieri compatibili, tira come un orafo VI.
- Non si trasferisce il resto **[I]**: la parte di caso (il dado di A2), la potenza (A7) e il requisito di una ricetta (A16)
  usano il grado proprio. Chi non ha affatto l'abilità conta 1 nella potenza, o farebbe oggetti che valgono zero.
- Due abilità senza un legame scritto: nessun trasferimento **[A]** (D664).

| Anello, difficoltà 90 (Raro), insistendo | Pulito | Con difetto | Perso |
|---|---|---|---|
| Orafo VI | 99% | 1% | 0% |
| Fabbro XXX, Oreficeria I | 68% | 28% | 4% |
| Orafo I | 0% | 0% | 100% |

- La potenza del fabbro resta un sesto di quella dell'orafo VI: a parità di statistica, meno di metà nei punti (A8, A10).

### A19. Bilancio di punti di un personaggio

`bilancio(L) = 60 + 14 × (L − 1)`: 4 statistiche da 10 e 20 punti liberi alla creazione, poi +1 a ognuna e 10 liberi a livello **[A]**

- Una statistica in più dà +1 a livello da quando si sblocca **[A]**. I numeri vengono dalle regole del programma.
- Una statistica sola: al minimo `9 + L`, senza investirci; al massimo `30 + 11 × (L − 1)`.

| Livello | Bilancio | Una statistica, minimo | Massimo | Quinta statistica dal livello 1 |
|---|---|---|---|---|
| 1 | 60 | 10 | 30 | — |
| 50 | 746 | 59 | 569 | +49 (7%) |
| 100 | 1.446 | 109 | 1.119 | +99 (7%) |
| 200 | 2.846 | 209 | 2.219 | +199 (7%) |

- Non conta oggetti, titoli e status. Il totale a parità di livello è uguale per tutti: a distinguere le persone è **come lo
  dividono**. Il profilo tipico di una classe è quindi una ripartizione dei punti liberi (per esempio Forza 60%, Vitalità 25%,
  Destrezza 15%), non una media di totali **[I]**.

### A20. Livello di un requisito, e la forbice

`forbice = livello a cui l'oggetto rende − livello a cui si usa`

`livello a cui rende`: dal danno (A8), letto sui livelli di A12. 15 → 1, 30 → 25, 60 → 60, 120 → 120, 240 → 200, 480 → 300, 960 → 400

`livello a cui si usa`: il più piccolo L con `somma di max(0, requisito − (9 + L)) ≤ 40% × (20 + 10 × (L − 1))`

- La forbice fra efficienza e requisiti è dell'autore **[A]** (D654); misurarla così, in livelli, è una **proposta [I]** del 25/12, che riempie il
  «livello a cui rende» rimasto vuoto. Decide quanto è difficile il lavoro (A21), non che cosa si trova (D662), e non vieta niente (D649).
- **Il 40% viene da A12** (lo aveva trovato [STUDIO_FORBICE.md](STUDIO_FORBICE.md)): Forza 125 → 23, 300 → 58, 600 → 118, 1.000 → 198,
  2.000 → 398. Un oggetto tipico ha forbice circa zero per costruzione: **la forbice dice quanto un'arma si scosta da quella tipica**, non se è giusta.
- Accanto alla fascia si leggono il primo livello possibile e quello di ogni classe (D657). Gli oggetti indossati non contano.
- Esempio dell'autore, una spada da 1.000 danni: usabile al livello 10 ha forbice +396, al livello 100 ha +308.
- Con il 100% al posto del 40% si ha il primo livello possibile, quello di uno specialista puro: è la colonna «al minimo» qui sotto.
- La fascia è una sola per oggetto **[A]** (D657). Accanto, come informazione, lo stesso conto con il profilo di una classe
  dice da che livello **quella** classe lo usa; i profili **[I]**:

| Requisito | Chiunque, al minimo | Guerriero (60% Forza) | Mago (70% Intelligenza) |
|---|---|---|---|
| Forza 1.000 | 90 | 141 | 991 |
| Forza 500 e Destrezza 500 | 81 | 196 | 491 |
| Forza 500 e Intelligenza 500 | 81 | 491 | 491 |
| Intelligenza 1.000 | 90 | 991 | 123 |

- La somma dei requisiti non basta: quattro casi da 1.000 in tutto, e livelli molto diversi.
- Un requisito fisso si consuma da solo: Intelligenza 50 ferma un guerriero solo fino al livello 41.
- A12 e questo conto non si contraddicono: rispondono a due domande. Un requisito di 1.000 lo raggiunge per primo uno
  specialista al livello 90; al livello 200, quello suggerito, costa il 39% dei punti liberi. Dal Non comune al Mitico i
  suggerimenti di A12 ne chiedono sempre fra il 35 e il 40%.
- Limiti: descrive solo chi mette tutto dove serve, e non conta gli oggetti indossati. Il livello a cui rende è
  tarato sulle armi: per armature e pozioni lo studio propone uno scontro di
  riferimento, cioè quanti turni in meno per vincere o in più per cadere. Non è ancora costruito: il metodo è in
  [STUDIO_SCONTRI.md](STUDIO_SCONTRI.md).

### A21. Difficoltà secondo chi userà l'oggetto

`difficoltà = A3 + peso × max(0, ambizione − gradino di chi lo usa)`, con `peso = 20`, scontabile

- Il gradino di chi lo usa viene dal livello del requisito, sui livelli di A12, anche a metà strada: livello 1 → 1, 10 → 1,4,
  60 → 3, 200 → 5, 400 → 7. Senza requisito è 1.
- Che la difficoltà guardi alla fascia di chi lo userà è **[A]** (D658); la formula e i numeri **[I]**. Chi sta più in alto non
  rende il lavoro più facile: c'è solo il sovrappiù.
- **Lo sconto [A]**: tecnica, materiale e processo migliori tolgono 2 al peso ciascuno, quindi da 20 fino a 14 **[I]**. Sconta
  solo il sovrappiù: la base la affronta la maestria **[A]** (D659). È un valore modificabile da passive e attive (D17), come il malus di A13:
  nel programma è la derivata «Sovrappiù nel lavoro» (D704).
- Il «livello del requisito» qui è quello suggerito da A12 (circa il 40% dei punti liberi) **[I]**, non il primo possibile.

| Opera | Per chi | Difficoltà | Con tutti gli sconti | Chi ci riesce |
|---|---|---|---|---|
| Rara | livello 60 | 90 | 90 | grado IV, 3 volte su 4 |
| Rara | livello 10 | 122 | 113 | grado X; con gli sconti il VI, 2 volte su 5 |
| Epica | livello 50 | 136 | 128 | grado X |
| Epica | livello 10 | 162 | 147 | grado XX; con gli sconti il X con tre ausiliarie a X |
| Unica | livello 200 | 130 | 130 | grado X |
| Unica | livello 50 | 176 | 162 | grado XX |
| Mitica (danno circa 1.000) | livello 400 | 170 | 170 | grado XX |
| Mitica | livello 10 | 282 | 249 | nessuno; con gli sconti solo un XXX con tre ausiliarie a XXX |

- 6.000 prove per caso, insistendo sempre. Resta il confine netto di A3.
- Del materiale qui conta solo quanto è **lavorabile**; quanto è potente sta in A7 **[A]** (D659). Sono due valori separati, e un
  materiale che non li ha scritti è normale: × 1 di potenza, nessuno sconto **[I]**.
- Se cambia: A16 e le percentuali del flusso per oggetti fuori fascia.

### A22. Durabilità e usura

`durabilità massima = 60 × 2^(gradino della tenuta − 1)`, con il gradino di A9; `usura = 4 per scontro`

| Tenuta | Comune | Non comune | Raro | Epico | Unico | Leggendario | Mitico | Divino |
|---|---|---|---|---|---|---|---|---|
| Durabilità | 60 | 120 | 240 | 480 | 960 | 1.920 | 3.840 | 7.680 |
| Scontri | 15 | 30 | 60 | 120 | 240 | 480 | 960 | 1.920 |

- **Nel programma** (D716): i 4 accumuli li scrive lo status «In uso», non una regola.
- L'usura è lo status «Usura», 4 accumuli a scontro, e la durabilità è la sua soglia **[A]** (D661; il giro è nel flusso, fine
  del §2).
- Che si consumi a scontro e che venga dalla tenuta è **[A]** (D660). 60 e 15 scontri vengono da `statisfy/claude/Zona_Alba_Chiara.txt`; la curva,
  la stessa del danno, è **[I]**.
- Esempio: «La Promessa di Thanatos» ha 890, appena sotto un'Unica. Il regolamento dice «infinita» per un Mitico: basta non
  scriverla.

### A23. Quanto si raccoglie, quanto si recupera

`pezzi raccolti = punti ÷ 3`, con la difficoltà di A3 secondo la rarità del materiale; `recuperato smontando = 50% dei materiali`

- **Nel programma** (D716): `trovati = max(1, somma dei punti ÷ lavoro_raccolta_punti)` per difetto, per quanti ne dà il progetto; la regola vale 3. Con somma zero non si trova niente.
- **Nel programma** (D718): `tornano = quantità × lavoro_smonta_resa × media dei pezzi di min(1, punti ÷ punti della qualità di base)`, per difetto, materiale per materiale.
- Che i punti dicano quanto si trova, e che smontando torni solo una parte, è **[A]** (D660); i numeri **[I]**.

### A24. Il tesoro tirato a sorte

`rarità di partenza = la più alta fra quella di chi lo lascia e quella tipica del suo livello`

Un d100 sul profilo (Avaro, Normale, Generoso, Tesoro) dà un gradino in più, la stessa rarità, uno in meno, o niente. Poi si pesca a
caso fra gli oggetti del catalogo di quella rarità e di quella categoria, con il livello del requisito (A20) entro
±10 livelli da quello di chi lascia il tesoro. Un oggetto senza requisiti può uscire sempre.

- Che peschi oggetti già scritti, senza modificarli, è **[A]** (D662); rarità di partenza, ±10 e il resto del conto **[I]**. Il
  profilo e il d100 sono quelli che la Forgia usa già.
- Se non trova nulla, dice rarità e categoria e il Master decide **[A]** (D662).
- Esempio: un nemico Comune di livello 150 parte da Epico, non da Comune.

### A25. La base che si impara scomponendo

`base del preset = la base di un oggetto una rarità sotto quella dell'oggetto scomposto` (Comune resta Comune)

- Che un oggetto più forte insegni una base migliore è **[A]** (D665); una rarità sotto **[I]**.
- Esempio: da una lancia Leggendaria si impara una lancia con il danno di un'Unica (da 250), senza i suoi pregi.
- La base non passa dalle promesse, quindi non ha una difficoltà: la frena il grado che il preset chiede **[A]** (D666), quello di
  A16 per il valore della base.
- **Nel programma** (D718): danno, durabilità ed effetto d'uso si dividono per `lavoro_numero_passo`, mai sotto quelli dell'oggetto da cui era partito.

### A26. Quanto dura un lavoro

`fatica di un passaggio = 2^(gradino della forza del pezzo − 1)`, al gradino intero: Comune 1, Non comune 2, Raro 4, Epico 8, Unico 16, Leggendario 32,
Mitico 64, Divino 128. I «passaggi al giorno» di A13 sono la fatica che si regge in un giorno.

**Il gradino è quello della forza del pezzo a qualità base** **[A]** (D697, D708); se il pezzo non ha una forza, quello dell'ambizione **[I]**.
Chi lavora poi lo divide con A34.

`tempo del bottone = passaggi medi a mano per arrivare a 3 punti, con il grado di chi lavora × fatica`, per ogni promessa

| Opera, una promessa | Grado (A16) | Passaggi | Fatica in tutto | Giorni, a 8 al giorno |
|---|---|---|---|---|
| Comune | II | 2,5 | 3 | 0,3 |
| Non comune | III | 3,5 | 7 | 0,9 |
| Raro | V | 3,6 | 14 | 1,8 |
| Epico | VII | 4,2 | 33 | 4 |
| Unico | IX | 7,3 | 117 | 15 |
| Leggendario | X con tre ausiliarie a X | 3,5 | 112 | 14 |
| Mitico | XX | 2,5 | 157 | 20 |
| Divino | XXX | 1,9 | 244 | 31 |

- Che un'opera più rara duri di più, e che il bottone duri quanto la mano, è **[A]** (D668); il raddoppio e il conto **[I]**.
- Un passaggio che non sta nella giornata continua il giorno dopo. Chi insiste paga il malus di A13 per ogni punto di fatica oltre
  il limite **[I]**. Col bottone non si insiste **[A]**.
- In A17 un passaggio insegna quanto la sua fatica **[I]**: altrimenti le opere rare, più lunghe, insegnerebbero meno di chiodi.
- Vale anche per raccogliere (A23), che è un lavoro.
- Se cambia A2, A3 o A16, la tabella va rifatta.

### A27. Quanto insegna un tentativo perso

`difficoltà del pezzo = A3 (più A21) − 5 × tentativi già persi su quel pezzo, al massimo −10`

- Che ogni tentativo perso aiuti il prossimo, fino a un tetto, è **[A]** (D670); i numeri **[I]**. Vale per lo stesso pezzo dello
  stesso progetto, e per chi l'ha provato **[I]**.
- Un tentativo è perso a −3 o con un critico negativo. Chi si ferma prima non ha perso niente e non impara questo sconto **[I]**.

| Grado, ambizione | Riesce al primo | Tentativi, senza sconto | Con −5, tetto 10 | Con −5, tetto 20 |
|---|---|---|---|---|
| I, Non comune | 7% | 13,9 | 4,0 | 3,5 |
| III, Raro | 21% | 4,8 | 2,5 | 2,4 |
| IV, Raro | 73% | 1,4 | 1,3 | 1,3 |
| IV, Epico | 1% | 42 | 7,6 | 4,3 |
| VI, Unico | 0% | mai o quasi | 18 | 5,0 |
| X, Leggendario | 0% | mai | 3,6 | 3,3 |

- Il tetto è mezzo gradino di ambizione: con 20 la costanza varrebbe un gradino intero, e un grado VI farebbe Unici in cinque prove.
- Il confine netto fra «sempre» e «mai» (flusso, §7) diventa una salita: si paga in materiali e giorni.
- Se cambia A2 o A3, la tabella va rifatta.

### A28. Un pezzo pronto in un'opera nuova

`potenza = quella del pezzo a qualità base (D644), finché una versione non la alza (A29); tempo = A26; tiri = nessuno`

- Riusarlo senza tirare è **[A]** (D670). Conta nell'ambizione come gli altri (A3).
- **Vale in ogni opera [A]** (D688), qualunque sia l'ambizione a cui è stato risolto. Conseguenza da tenere d'occhio: tre pezzi Non comuni pronti
  sommano 747, cioè un Raro senza nessun rischio.
- Chi l'ha risolto lo può sempre rifare **[I]**; chi ne ha solo la ricetta deve essere del mestiere, cioè sopra il grado III **[A]** (D688).

### A29. Le versioni di una ricetta

| Voce | Se sale di un passo | Se scende di un passo |
|---|---|---|
| Tempo | −25% | +33% |
| Materiali | −25% | +33% |
| Grado richiesto | un grado in meno | un grado in più |
| Requisiti dell'oggetto | −20% | +25% |
| Qualità | un gradino in più | un gradino in meno |

- Una voce sale e una scende **[A]** (D671); i passi, e il massimo di due per voce rispetto all'originale, **[I]**.
- Una versione nuova si ottiene lavorando il pezzo a mano, alla sua difficoltà **[I]**. Se va male si perdono i materiali; la
  versione di prima resta.
- La qualità sale solo fin dove si è già arrivati a mano **[A]**.
- Un grado peggiorato vale per tutti, anche per chi ha trovato il pezzo **[I]**.
- **Nel programma** (D718): regole `lavoro_versione_*`. Peggiorare è il contrario esatto di migliorare. Si arrotonda all'intero, e un passo che non cambia nessun numero non si può fare.

### A30. Resa di una lega (caduta)

Caduta con D724: il lavoro dei due assi lo fanno le righe dei materiali (D705). Resta come storia.

`squilibrio = |tempra media − quella voluta| + |peso medio − quello voluto|`, in media sulle parti della lega

`idoneità = 1,5 × (1 − perdita)^squilibrio`, con `perdita = 3 ÷ (9 + M)`: grado I 30%, IV 23%, X 16%, XXX 8%

`potenza di una parte = 1 + (3^(gradino della rarità ÷ 2) − 1) × min(1, M ÷ grado)`, con Comune = 0 e il grado di A16 (Raro V, Unico IX).
Sfruttata tutta: Comune 1, Non comune 1,7, Raro 3, Epico 5,2, Unico 9

`materiale di A7 = potenza media delle parti × idoneità`, e × 0,1 se nella lega c'è qualcosa che la rovina

| Squilibrio | 0 | 0,5 | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|---|---|
| Idoneità, grado I | 1,5 | 1,25 | 1,05 | 0,73 | 0,51 | 0,36 | 0,25 |

- Che l'equilibrio alzi la resa, che un materiale da solo sia quasi sempre dannoso e che il più raro dia di più è **[A]** (D672).
  Assi, curva e numeri **[I]**: vedi [STUDIO_MATERIALI.md](STUDIO_MATERIALI.md).
- La maestria entra qui in due punti: sfrutta il raro, e fa perdere meno a una lega imperfetta. Che debba pesare sul materiale è
  **[A]** (25/12); dove e quanto **[I]**.
- Da 1 a 4 parti, almeno metà di un materiale che fa da corpo. La promessa sposta il punto voluto di un passo.
- Esempio, «regge» (−1, 0): ferro (−3, +1) da solo → 3, cioè × 0,51. Con una parte di carbone (+2, 0) → media (−0,5, +0,5),
  squilibrio 1, × 1,05: danno +36% (grado I).
- La difficoltà non cambia: una lega sbagliata riesce lo stesso, e rende poco. Così D659 resta com'è.
- Se cambia: A8, A11, e il prezzo a cui conviene un materiale raro.

### A31. Quanto cresce un segreto con il grado (proposta)

`danno a turno = danno al grado VI × (grado ÷ 6)³`

| Tossina | I | II | III | VI | X |
|---|---|---|---|---|---|
| Danno a turno | 4 | 33 | 112 | 900 | 4.167 |
| Turni per uccidere chi ha 400 Vita (VIT 20) | 97 | 13 | 4 | 1 | 1 |
| Turni per uccidere chi ne ha 15.100 (VIT 1.000) | 3.625 | 454 | 135 | 17 | 4 |

- Che i numeri crescano con il grado è **[A]** (D676), e il grado VI da 150 al secondo pure (D675). La curva è **[I]**: l'esponente 3 è lo
  stesso della rarità delle creature (D506).
- In linea retta il grado I farebbe già 150 a turno, e ucciderebbe chi ha 400 Vita in 3 turni.
- Oggi il motore fa crescere un effetto con il grado solo in linea retta: per la curva manca l'esponente.

### A32. Le righe dei materiali (superata)

**Nel programma** (D705, D724): una riga semplice conta `valore × unità ÷ copie`, una con un «solo se» `valore ÷ copie` per ogni pezzo in cui scatta; si sommano dopo i numeri
dei pezzi. Le percentuali valgono solo per il prezzo. Ciò che segue era la proposta con la forbice.

`proprietà = (base + somma delle righe «somma») × (1 + somma delle righe «aumenta»)`, su tutte le parti del pezzo

`difficoltà = 30 + 20 × gradino a cui rende + 20 × max(0, gradino a cui rende − gradino a cui si usa)`: è A21 letta con la forbice di A20

`maestria, a scelta: requisiti in più × 10 ÷ (9 + M)`, oppure `danni in più × (9 + M) ÷ 10`, sul totale del pezzo

- Che le righe si sommino se la promessa va bene è **[A]** (D677); che l'ancora sia la forbice, senza un tetto alle parti, e che la maestria
  alleggerisca o potenzi pure **[A]** (D678). Formule e numeri **[I]**. L'ordine è quello di D17: «× 5» è `aumenta` +400%.
- La maestria agisce sul **totale**, non su ogni riga: riga per riga i difetti si annullano da soli, e aggiungere parti rende sempre.
- Ogni riga è una quota della base della sua fascia **[I]**: +5 su un'arma Comune da 20 è il 25%, e resta il 25% su una Divina.
- Il gradino qui va a metà strada (danno 20 → 1,4), mentre A3 usa gradini interi: da mettere d'accordo se passa.

| Spada da 20 danni, Forza 15 | Danno, Forza | Rende al | Si usa dal | Forbice | Riesce un grado IV | Un X |
|---|---|---|---|---|---|---|
| nuda | 20, 15 | 11 | 1 | +10 | 100% | 100% |
| 1 ferro | 25, 25 | 19 | 3 | +16 | 99% | 100% |
| 2 ferro | 30, 35 | 25 | 5 | +20 | 87% | 100% |
| 3 ferro | 35, 45 | 33 | 7 | +26 | 49% | 100% |
| 5 ferro | 45, 65 | 45 | 11 | +34 | 4% | 100% |

- Se passa: cadono A30 e il materiale di A7.

### A33. Quanto fa quando lo si usa

`effetto = 30 × 2^(gradino − 1)`, con il gradino di A9: Comune 30, Non comune 60, Raro 120, Epico 240, Unico 480. Al contrario: `P = 10 × 5^log₂(effetto ÷ 30)`

- Che la bravura conti quando si mangia o si beve è **[A]** (D694); la curva è quella di A8, e il 30, cioè il doppio del danno, **[I]**.
- Esempio: M 6, statistica 100, base → P 600 → 175.
- Se cambia: quanto vale una pozione rispetto a un colpo della stessa rarità.

### A34. Quanto si risparmia di tempo e fatica

`fatica = A26 ÷ grado nella promessa ÷ (tenuta ÷ 100)`; `tempo = A26 ÷ grado nella promessa ÷ (velocità ÷ 100)`

`velocità = «Velocità nel lavoro» + statistica del pezzo ÷ 20`; `tenuta = «Tenuta nel lavoro»`; tutte e due partono da 100

- Al X un decimo del tempo è **[A]** (D696); la divisione per il grado in mezzo, e che valga anche per la fatica, proposte e approvate **[A]**. Il 20 **[I]**.
- Gli aumenti si **sommano** fra loro e poi dividono: +100 dimezza, +300 lascia un quarto. Il tempo non arriva mai a zero.
- Esempio: grado X, statistica 1.000 (+50), attrezzi e talento +50 → tempo ÷ 20.
- Conseguenza da tenere d'occhio: un maestro fa in un giorno dieci volte tanto, quindi anche dieci volte il guadagno (A19).
- Se cambia: A13, A26 e quanto rende un mestiere.

### A35. Quanto si impara studiando

`Comprensione = INT ÷ 10 + 10 × grado nell'abilità + ciò che danno abilità, talenti e status`

`capito = Comprensione ÷ difficoltà del libro`, al più 1; `nuovo = (grado massimo − grado) ÷ (grado massimo − 1)`, fra 0 e 1

`punti = ore di studio × 1 × capito × nuovo`

- Che contino Intelligenza, grado, talenti e difficoltà è **[A]** (D702); la forma e i numeri sono **[I]**.
- Esempio: INT 200 e grado II fanno 40. Un libro di difficoltà 40 si capisce tutto, uno da 80 a metà. Se arriva al III, al grado II c'è metà del nuovo:
  8 ore danno 4 punti sul primo e 2 sul secondo.
- `nuovo` cala a gradini, a ogni grado, non a ogni punto. Con un libro che insegna solo fino al I resta 1 finché non lo si ha.
- Con statistiche alte l'Intelligenza pesa molto più del grado: INT 1.000 vale dieci gradi.
- Se cambia: quanto rende una routine di studio (D381).

## Punti deboli da guardare quando si rifà la matematica

1. **La forza cresce più in fretta del mestiere.** La statistica alza la difficoltà senza alzare la bravura: chi ne ha molta e ha un grado basso deve frenarsi (A3).
2. **I pezzi già pronti non rischiano mai**: tre pezzi pronti fanno un'opera forte senza un tiro (A28), e adesso nessun limite li ferma.
3. **I passi di A9 sono tarati su un oggetto solo**, lo stesso usato per provare A11.
4. **La scala degli oggetti indossati**: 15 pezzi sulla stessa statistica portano da 560 ai Divini, se non c'è un requisito
   di livello (flusso, §8).
5. **Non coperti**: armature, magie, abilità di classe.
6. **Dividere rende ancora un po'.** Per A8 e A9 un quinto della potenza vale metà del danno: chi divide la stessa forza in tre ha più effetti
   in tutto, ognuno più debole. È la scelta fra specialista e versatile; se al tavolo nessuno fa mai una promessa sola, va
   rivista (prova su carta, [A016](../artefatti/A016_prova_su_carta_crafting.html)).

7. **Il sacrificio che non costa (A29).** Un maestro peggiora sempre il grado richiesto, che lui ha già. Il massimo di due passi
   lo contiene; se al tavolo si sceglie sempre quello, il grado esce dalle voci che si possono peggiorare.

## Storia

| Data | Formula | Che cosa è cambiato |
|---|---|---|
| 28/12/2026 | A30, A32 | cade la resa di una lega; una riga con un «solo se» conta una volta per pezzo (D724) |
| 27/12/2026 | A14 | possibilità, volte e statistica minima si scrivono su ogni influsso (D723) |
| 27/12/2026 | A7 | la maestria in una promessa la rende più forte (D712) |
| 27/12/2026 | A17 | punti secondo la fatica, fra promessa e mestiere; la promessa si esaurisce; un anno e mezzo almeno per il X (D712) |
| 27/12/2026 | A3, A7, A16, A26, A27 | l'ambizione si calcola dalla forza delle promesse, la difficoltà la segue, il limite non c'è più (D708) |
| 27/12/2026 | A35 | nuova: quanto si impara studiando (D702) |
| 27/12/2026 | A8, A22, A33, A21 | i pezzi sullo stesso numero sommano la potenza (D701); un pezzo può togliere una parte di un requisito (D700) |
| 27/12/2026 | A13, A21 | nel programma: il peso del sovrappiù è una derivata, la bottega è ciò che il luogo dà (D704) |
| 27/12/2026 | A34, A26, A11 | nuova: gli sconti di tempo e fatica (D696); un passaggio costa secondo la forza del pezzo, e un'abilità ha un posto fisso (D697) |
| 27/12/2026 | A33 | nuova: quanto fa un oggetto quando lo si usa (D694) |
| 26/12/2026 | A4, A6, A11 | sei qualità, da −2 punti; sotto scadente si rompe; un difetto toglie un gradino di rarità invece di dimezzare la potenza (D687) |
| 24/12/2026 | A1–A13 | raccolte qui dal flusso del crafting |
| 24/12/2026 | A14, A15 | nuove: influssi ed evolutivi |
| 25/12/2026 | A20, A32 | la forbice ha una misura (proposta), ed è l'ancora delle righe dei materiali: niente tetto alle parti |
| 25/12/2026 | A32 | nuova, proposta: le righe dei materiali, a tre dosi per pezzo |
| 25/12/2026 | A31 | nuova, proposta: quanto cresce un segreto con il grado |
| 25/12/2026 | A30 | la maestria sfrutta il raro e perdona lo squilibrio; ciò che rovina una lega |
| 25/12/2026 | A30 | l'equilibrio alza la resa, non abbassa più la difficoltà; proporzioni al posto delle somme |
| 25/12/2026 | A30 | nuova, proposta: equilibrio di una lega |
| 24/12/2026 | A27, A28, A29 | nuove: tentativi persi, pezzi pronti, versioni di una ricetta |
| 24/12/2026 | A4 | a −3 si perde il pezzo, non l'opera |
| 24/12/2026 | A26 | nuova: quanto dura un lavoro, a mano e col bottone |
| 24/12/2026 | A3, A7 | il limite vale per la somma delle promesse, non per ognuna |
| 24/12/2026 | A17, A25 | scomporre insegna il mestiere; il preset chiede un grado |
| 24/12/2026 | A25 | nuova: la base che si impara scomponendo |
| 24/12/2026 | A5 | un difetto per ogni promessa andata male, non uno per lavoro |
| 24/12/2026 | A24 | nuova: il tesoro tirato a sorte |
| 27/12/2026 | A22, A23 | nel programma: usura e raccolta (D716) |
| 27/12/2026 | A17, A23, A25, A29 | nel programma: smontare e le versioni di una ricetta (D718) |
| 24/12/2026 | A22, A23 | nuove: durabilità, usura, raccolta e recupero |
| 24/12/2026 | A7, A13, A21 | separati la maestria e i mezzi: sconto solo sul sovrappiù, bottega sul tempo, materiale potente o lavorabile |
| 24/12/2026 | A21, A3 | nuova: la difficoltà guarda alla fascia di chi userà l'oggetto |
| 24/12/2026 | A19, A20 | nuove: bilancio di punti, livello di un requisito |
| 24/12/2026 | A18 | nuova: compatibilità fra abilità, sul modificatore del tiro |
| 24/12/2026 | A17 | nuova: quanto insegna un lavoro |
| 24/12/2026 | A16 | nuova: requisito di una ricetta |
| 24/12/2026 | A13 | il malus di stanchezza è modificabile da talenti e da una statistica |
| 24/12/2026 | A20 | una sola fascia della forbice per oggetto; i profili di classe sono informazione |

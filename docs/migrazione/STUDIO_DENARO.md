# Studio — dove si spende denaro nel gioco: la mappa dei contratti

Stato: **chiuso il 21/12/2026**. Le domande hanno risposta (D605–D613) e il motore economico è costruito (D614–D641): come
funziona oggi sta in [REGOLE/oggetti.md](REGOLE/oggetti.md). Ciò che segue è la mappa del 04/12, di prima del codice. Nasce da D375: la stalla per ora non costa nulla, ma l'autore vuole sapere
dove il denaro servirà. Riferimenti: D18, D161, D162, D168, D169, D180, D194, D251, D252, D293, D295, D299, D311, D312, D323, D375.
Nessuna decisione è presa qui: le domande sono in fondo (§4).

---

## 1. Che cosa c'è già

| Pezzo | Dove | Oggi |
|---|---|---|
| **Il denaro è un oggetto con una quantità** (monete, lingotti, voucher…) | D161 | Si porta, si dà, si scambia, si butta come ogni oggetto (D168, D180). Nessuna colonna «corone» sulla scheda. |
| **Il valore** di un oggetto, in moneta di conto | D161, D194 | Si scrive sulla definizione (`oggetto.valore`), **il programma non lo legge**. |
| **La moneta di conto** (oggi la corona), scelta per id | D323 (rev. 0069) | Cambiarla riscala valori e cambi. Una moneta non definita vale lei (D311). |
| **I cambi fra monete** di un regno, il baratto | D299, D311, D312 | Dati del regno; **la simulazione del mercato e dei prezzi è contratto**. |
| **Cosa produce e cosa cerca** un regno | D299 | Dati; nessun prezzo ne esce ancora. |
| **Le ricompense** delle missioni (anche oggetti, quindi monete) | D251, D252 | Si danno: è denaro che entra, con lo stesso pezzo «dare un oggetto». |
| **Le misure di un possedimento** (abitanti, produzione, ricchezza…) | D295 | Numeri del catalogo; la ricchezza non è un portafoglio. |

**Pagare, oggi, vuol dire che il Master toglie a mano la quantità di monete** (D161). Non c'è un totale della borsa,
né il resto, né il pagamento in monete diverse.

## 2. Il pezzo che manca, uno solo

Ogni spesa della lista sotto è lo stesso gesto: **chi paga, a chi, quanto** (in moneta di conto), **con quali
monete**, e il **resto**. Come per il gesto unico dello scontro (D224) e per la visione (D354), conviene un nucleo solo
(senza interfaccia propria, riusabile), e ogni sistema lo chiama con il suo prezzo:

- **Il valore della borsa**: la somma, in moneta di conto, delle monete (e degli oggetti di valore) di un portatore.
- **Il pagamento**: scegliere le monete, toglierle a chi paga, darle a chi riceve, dare il resto. Rifiuta se non basta.
- **Il cambio**: quanto vale una moneta in un'altra, dai cambi del regno (D299).
- **Il prezzo** lo porta chi chiama (la stalla, il negozio, il servizio): il nucleo non decide i casi (D119).

Chi riceve deve poter tenere denaro: oggi lo tengono PG, PNG ed esemplari. **Possedimenti, organizzazioni e regni non
hanno un inventario**: D162 lo prevede come contratto («un portatore che non è un personaggio: casa, sede di gilda»).

## 3. Le spese, una per una

Ogni riga è un **contratto**: si fissa chi paga, chi riceve e da dove viene il prezzo; si costruisce quando si fa il
nucleo del §2. «Dichiarata» = c'è già una decisione che la nomina; «ipotesi» = la propongo io, da confermare.

| # | Spesa | Chi paga → chi riceve | Il prezzo viene da | Oggi | Fonte |
|---|---|---|---|---|---|
| 1 | **Stalla**: affidare un pet, tenerlo nel tempo | il PG → il titolare del possedimento | la stalla del possedimento (per posto, una volta o per periodo sull'orologio) | gratis | D375 (dichiarata) |
| 2 | **Negozio**: comprare e vendere oggetti | il PG ↔ un PNG, un possedimento o un regno | il valore dell'oggetto, il cambio, cosa il regno produce e cerca | a mano | D168, D299 (dichiarata) |
| 3 | **Cambiavalute** | il PG ↔ un PNG o un regno | i cambi del regno, più un aggio | a mano | D299, D311 (dichiarata) |
| 4 | **Bottino e ricompense** (denaro che entra) | un esemplare, un PNG, una missione → il PG | il drop dell'incontro, la ricompensa | il Master dà le monete | D168, D251 (dichiarata); il drop dell'incontro è una proposta già decisa ([PROPOSTE.md](../PROPOSTE.md) n. 29) |
| 5 | **Servizi**: cure, resurrezione (anche dei pet, D375), addestramento, alloggio | il PG → un PNG o un possedimento | un listino del PNG o del possedimento | a mano | ipotesi |
| 6 | **Informazioni**: comprare un segreto, una mappa, una visione | il PG → un PNG | il PNG; il pagamento dà una notizia, cioè un ricordo («Glielo dici», D592) | non c'è | ipotesi |
| 7 | **Organizzazioni**: quota d'ingresso, contributo, cassa comune del party o della gilda | il PG ↔ l'organizzazione | l'organizzazione | non c'è | ipotesi (serve il portatore del §2) |
| 8 | **Possedimenti e regni**: tasse, tributi del vassallaggio, mantenimento | il possedimento → il signore; il regno → il seggio | le misure del possedimento (D295), il vassallaggio (D293) | non c'è | ipotesi (contratto dei regni) |
| 9 | **Abilità e oggetti che costano denaro** (un rituale che brucia gemme, un'arma che spara monete) | chi usa → nessuno (consumato) | l'abilità: un costo «consuma oggetti» che può essere una moneta | non c'è: le munizioni sono solo una categoria (D169), nessuna abilità consuma oggetti | ipotesi |
| 10 | **Multe, riscatti, corruzione** | il PG ↔ un PNG, un regno | il Master, al momento | a mano | ipotesi |

Restano fuori, di proposito: **i punti talento** (D18: il «mercato» dei talenti non usa denaro, la rarità non è una
valuta) e **il crafting** (materiali e reagenti, D162: consumano oggetti, non pagano).

## 4. Domande per l'autore

> **Chiuse il 21/12/2026** con D605–D613 (schema [A011](../artefatti/A011_economia_schema.html)): la 1 e la 3 con D605 e D607 (nessun listino, il mercato si muove da solo), la 2 con D612 (la cassa è la borsa dell'amministratore), la 4 con D613 (prima il nucleo).

1. **Le spese giuste**: la lista del §3 è completa? Ne togli o ne aggiungi qualcuna?
2. **Chi tiene il denaro**: possedimenti, organizzazioni e regni devono avere una loro borsa (un inventario come quello
   di un PG), o il denaro che ricevono va al loro titolare?
3. **I prezzi**: fissi (il valore dell'oggetto, un listino scritto dal Master) o che si muovono (domanda e offerta del
   regno, D299)? Il secondo è la simulazione del mercato, già contratto.
4. **Quando**: si costruisce il nucleo del pagamento (§2) prima del passo 2 dei famigli, così la stalla nasce con il
   suo prezzo, o dopo, lasciando la stalla gratis per ora?

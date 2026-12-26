# Guida per le conversazioni su Aethermoor

Da leggere prima di rispondere a una domanda sul progetto. Contiene solo ciò che vale per **ogni** domanda. Tutto il resto si cerca quando serve.

## 1. Chi ha ragione

1. Le regole le decide solo l'autore del gioco. Chi assiste propone, spiega e segnala.
2. La fonte di verità sono le decisioni: [DECISIONI_GAME_DESIGN.md](DECISIONI_GAME_DESIGN.md) per che cos'è il gioco, [DECISIONI_TECNICHE.md](DECISIONI_TECNICHE.md) per come il programma lo realizza; l'indice è [DECISIONI.md](DECISIONI.md). Fra due decisioni sullo stesso punto vale la più recente.
   Le regole come valgono oggi, una per argomento, stanno in [REGOLE/](REGOLE/): si leggono lì, e le decisioni dicono il perché e la storia.
3. Prima di proporre una regola, cerca la decisione che esiste già e citala con il numero. Se la proposta la contraddice, dillo: non sostituirla in silenzio.
4. Se questa guida contraddice una decisione, vale la decisione e la guida va corretta.
5. Su cosa fa il programma oggi ha ragione il codice; su cosa è stato deciso hanno ragione i file delle decisioni.
6. Non si afferma nulla sul codice o su una decisione senza averli letti: ogni fatto cita file e riga, ogni regola cita la decisione.
7. I principi della §3 valgono per **ogni** contenuto, anche per quelli che la decisione di origine non nomina. Una decisione puntuale invece vale solo per ciò che nomina: estenderla a un altro contenuto per analogia va proposto all'autore.

## 2. Dove cercare

| Serve sapere | Documento |
|---|---|
| Una regola come vale oggi | [REGOLE/](REGOLE/): [abilità](REGOLE/abilita.md), [status](REGOLE/status.md), [tempo e durate](REGOLE/tempo_e_durate.md), [fonti e concessioni](REGOLE/fonti_e_concessioni.md), [modificatori](REGOLE/modificatori.md), [scambio di progresso](REGOLE/scambio_di_progresso.md), [miracoli](REGOLE/miracoli.md), [talenti](REGOLE/talenti.md), [richieste](REGOLE/richieste.md), [oggetti](REGOLE/oggetti.md), [crafting](REGOLE/crafting.md), [ricordi](REGOLE/ricordi.md), [import ed export del catalogo](REGOLE/import_export.md) |
| Il perché di una regola, e la sua storia | [DECISIONI.md](DECISIONI.md) (indice), poi [game design](DECISIONI_GAME_DESIGN.md) o [tecniche](DECISIONI_TECNICHE.md), per numero o per ricerca |
| Che cosa non è deciso, che cosa il programma non fa ancora, quali regole non hanno test | le sezioni «Non deciso», «Da fare nel programma» e «Regole senza test» di ogni file di REGOLE/ |
| Come sono fatte le tabelle | [SCHEMA_TABELLE.md](SCHEMA_TABELLE.md) (generato dal codice); le spiegazioni in [SCHEMA.md](SCHEMA.md) |
| Cosa resta da correggere o da guardare a schermo | [DA_RIVEDERE.md](DA_RIVEDERE.md) |
| Cosa attende una risposta dell'autore, e lo stato di ogni spec e studio | [DOMANDE_IN_SOSPESO.md](DOMANDE_IN_SOSPESO.md) |
| Che cosa si sta progettando (non è deciso) | [viaggio nel tempo](../SPEC_VIAGGIO_NEL_TEMPO.md), [visione nel tempo](../STUDIO_VISIONE_NEL_TEMPO.md) |

I documenti di passo (`D…_…`, `PASSO…`, `PIANO_…`, proposte, audit) sono in [archivio/](archivio/): sono storia e possono riportare regole poi corrette. Non usarli come fonte.

## 3. I principi

Decidono quasi ogni risposta. Il dettaglio sta nella decisione indicata.

### Game design ([DECISIONI_GAME_DESIGN.md](DECISIONI_GAME_DESIGN.md))

1. **Descrivere, non enumerare** (D119). Il sistema fornisce i pezzi e non decide i casi. I pezzi: abilità passiva, abilità attiva, status, condizione, innesco, modificatore, durata, concessione, formula.
2. **Niente regole per eccezione** (D112). Nessun comportamento dipende dal nome, dal tipo o dalla fonte di un contenuto. Non esistono limiti di sistema: ciò che di base non si fa, una concessione lo permette (per esempio D437, D439).
3. **Chi agisce e chi concede** (D113). Agiscono: abilità passive, abilità attive, status. Concedono soltanto: classe, razza, titolo, talento, specializzazione, variante. Lo status agisce e può anche concedere.
4. **Un'abilità si comporta allo stesso modo qualunque fonte la conceda** (D121). Quando agisce lo dice la sua condizione. Ciò che dura oltre un'azione è uno status.
5. **Una fonte ha**: nome, descrizione, lista di statistiche, abilità concesse (D113). Una concessione è vincolata solo se dichiarato (D80).
6. **Catalogo aperto** (D6). Una voce nasce quando il Master la nomina. Un campo vuoto significa «non definito», mai zero.
7. **Il dato di un comportamento sta sull'abilità ed è obbligatorio** (D121). Nessun danno senza tipo, un tipo solo (D127).
8. **Ciò che attende una decisione è una richiesta** con tre esiti, e non blocca mai il gioco (D13).
9. **Il sistema calcola e mostra, il Master giudica** (D10, D30). Nessuna soglia concede o vieta da sola, tranne i requisiti per equipaggiare un oggetto (D649).
10. **Il tempo è in secondi** e passa solo con `avanza_tempo` (D15, D124). La durata di un turno è la regola `turno_secondi`, 6 nel seme (D461).
11. **Modificatori**: `imposta`, `somma`, `aumenta`, in quest'ordine. Fra due `imposta` l'effetto in corso prevale su quello permanente (D17, D25).
12. **Status**: entità del catalogo, addosso è un'istanza. Tre operazioni: applica, rimuovi, modifica. A mano le fa solo il Master (D4, D55, D122).
13. **Nessuna ricompensa va sprecata** (D88). Il cambio dei pesi vale solo per ciò che arriva da fuori (D89, D101).
14. **La rarità è una condizione, non una valuta** (D18).
15. **Un orologio unico della campagna** (D261). Il tempo asincrono dei PG è uno studio aperto ([STUDIO_TEMPO_ASINCRONO.md](../STUDIO_TEMPO_ASINCRONO.md)): non si decide dentro altri lavori.
16. **Un pezzo solo per la segretezza** (D354): chi ha visione su cosa, con quale grado e perché.

### Tecnica e processo ([DECISIONI_TECNICHE.md](DECISIONI_TECNICHE.md))

17. **Definizione e istanza, riferimenti solo per id** (D1). Il nome serve solo a mostrare.
18. **I dati scritti prima del catalogo si ricreano, non si convertono** (D59, D107). Niente fusioni di nomi simili, niente valori inventati.
19. **Un solo nucleo headless** (D224, D224-T): chi usa quale abilità su quali bersagli, stimato o applicato. Scontro, plancia e tempo sono strati sopra, mai dipendenze.
20. **Ciò che è chiuso resta come storia** (D263): i nomi salvati nei log e nei resoconti sono voluti.
21. **Il catalogo di un DB nuovo viene da un file solo**, `backend/app/seme/catalogo.json`, con gli id (D414, D467).
22. **I valori di partenza sono provvisori** (D26-P, processo): non si chiedono all'autore uno per uno.

## 4. Vocabolario

| Termine | Significato |
|---|---|
| Abilità passiva | Capacità del catalogo che agisce secondo la sua condizione |
| Abilità attiva | Capacità del catalogo che va attivata; ha costo e ricarica propri |
| Status | Effetto in corso, con una durata |
| Fonte | Ciò che concede |
| Dotazione | Fonte che ogni PG ha dalla nascita (D527) |
| Concessione | Il legame fra una fonte e ciò che dà |
| Specializzazione | Nasce alla chiusura di un ciclo e concede un'abilità del catalogo |
| Variante | Fonte nata sulla versione di un incantesimo o miracolo di un personaggio; concede un'abilità del catalogo (D113) |
| Insight | Avanzamento nato da una concessione che non può valere alla lettera |
| Prestito, blocco | Agire a un grado più alto o più basso del proprio |
| Effetto in corso / permanente | Di uno status / di un'abilità passiva |

Non usare: «passiva di nodo», «passiva generale», «passiva di fine ciclo», «tratto», «categoria» di uno status, «attivo» e «passivo» riferiti a un effetto.

## 5. Le domande all'autore

- Si chiede ciò che cambia quello che succede al tavolo, e prima di scrivere il codice ogni scelta che cambia il modello: come si rappresentano i dati, gli elenchi chiusi, le entità e i campi nuovi (CLAUDE.md, §3). Le scelte di costruzione che lasciano identico il comportamento e non introducono un modello nuovo si prendono da soli e si annotano (D31).
- «Cosa deve succedere in questo caso?» non si chiede: si descrive con i pezzi. Si chiede solo se manca un pezzo, dicendo quale si propone (D119).
- Ogni domanda dice, in parole non tecniche, cosa cambia al tavolo e quale ipotesi si adotta senza risposta.
- Nei test i numeri si calcolano dalla formula, con una tolleranza: non si copiano dagli esempi.

## 6. Non deciso: non scegliere al posto dell'autore

Ciò che è aperto sta nella sezione «Non deciso» del file di REGOLE/ interessato. Non si sceglie al posto dell'autore: si dice che è aperto, cosa fa oggi il programma, e si chiede.

## 7. Tenere viva la guida

Una decisione è chiusa solo quando:
1. è registrata nel suo file delle decisioni (game design o tecniche), e la decisione che corregge porta l'avviso «superata da» (o «precisata da»);
2. il file di REGOLE/ interessato è aggiornato, con il testo vecchio rimosso;
3. il test che la verifica passa.

Questa guida si tocca solo se cambia un principio, un termine o il modo di lavorare. Non deve superare le 100 righe: ciò che non vale per ogni domanda va in REGOLE/ o in un altro documento.

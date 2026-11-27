# Guida per le conversazioni su Aethermoor

Da leggere prima di rispondere a una domanda sul progetto. Contiene solo ciò che vale per **ogni** domanda. Tutto il resto si cerca quando serve.

## 1. Chi ha ragione

1. Le regole le decide solo l'autore del gioco. Chi assiste propone, spiega e segnala.
2. La fonte di verità è [DECISIONI.md](DECISIONI.md). Fra due decisioni sullo stesso punto vale la più recente.
3. Prima di proporre una regola, cerca la decisione che esiste già e citala con il numero. Se la proposta la contraddice, dillo: non sostituirla in silenzio.
4. Se questa guida contraddice DECISIONI, vale DECISIONI e la guida va corretta.
5. Su cosa fa il programma oggi ha ragione il codice; su cosa è stato deciso ha ragione DECISIONI.md.
6. Non si afferma nulla sul codice o su una decisione senza averli letti: ogni fatto cita file e riga, ogni regola cita la decisione.
7. I principi della §3 valgono per **ogni** contenuto, anche per quelli che la decisione di origine non nomina. Una decisione puntuale invece vale solo per ciò che nomina: estenderla a un altro contenuto per analogia va proposto all'autore.

## 2. Dove cercare

| Serve sapere | Documento |
|---|---|
| Una regola e il suo perché | [DECISIONI.md](DECISIONI.md), per numero o per ricerca |
| Come sono fatte le tabelle | [SCHEMA.md](SCHEMA.md) |
| Cosa non è ancora stato provato | [DA_RIVEDERE.md](DA_RIVEDERE.md) |
| Cosa attende una risposta dell'autore | [DOMANDE_IN_SOSPESO.md](DOMANDE_IN_SOSPESO.md) |
| Oggetti: cosa è deciso, cosa fa il codice, cosa è aperto | [OGGETTI_PREMESSE.md](OGGETTI_PREMESSE.md) |

I documenti di passo (`D…_…`, `PASSO…`, `PIANO_…`) sono storia: possono riportare regole poi corrette. Non usarli come fonte.

## 3. I principi

Decidono quasi ogni risposta. Il dettaglio sta nella decisione indicata.

1. **Descrivere, non enumerare** (D119). Il sistema fornisce i pezzi e non decide i casi. I pezzi: abilità passiva, abilità attiva, status, condizione, innesco, modificatore, durata, concessione, formula.
2. **Niente regole per eccezione** (D112). Nessun comportamento dipende dal nome, dal tipo o dalla fonte di un contenuto.
3. **Chi agisce e chi concede** (D113). Agiscono: abilità passive, abilità attive, status. Concedono soltanto: classe, razza, titolo, talento, specializzazione, variante. Lo status agisce e può anche concedere.
4. **Un'abilità si comporta allo stesso modo qualunque fonte la conceda** (D121). Quando agisce lo dice la sua condizione. Ciò che dura oltre un'azione è uno status.
5. **Una fonte ha**: nome, descrizione, lista di statistiche, abilità concesse (D113). Una concessione è vincolata solo se dichiarato (D80).
6. **Definizione e istanza, riferimenti solo per id** (D1). Il nome serve solo a mostrare.
7. **Catalogo aperto** (D6). Una voce nasce quando il Master la nomina. Un campo vuoto significa «non definito», mai zero.
8. **I dati scritti prima del catalogo si ricreano, non si convertono** (D59, D107). Niente fusioni di nomi simili, niente valori inventati.
9. **Il dato di un comportamento sta sull'abilità ed è obbligatorio** (D121). Nessun danno senza tipo, un tipo solo (D127).
10. **Ciò che attende una decisione è una richiesta** con tre esiti, e non blocca mai il gioco (D13).
11. **Il sistema calcola e mostra, il Master giudica** (D10, D30). Nessuna soglia concede o vieta da sola.
12. **Il tempo è in secondi**, un turno ne vale 6, e passa solo con `avanza_tempo` (D15, D124).
13. **Modificatori**: `imposta`, `somma`, `aumenta`, in quest'ordine. Fra due `imposta` l'effetto in corso prevale su quello permanente (D17, D25).
14. **Status**: entità del catalogo, addosso è un'istanza. Tre operazioni: applica, rimuovi, modifica. A mano le fa solo il Master (D4, D55, D122).
15. **Nessuna ricompensa va sprecata** (D88). Il cambio dei pesi vale solo per ciò che arriva da fuori (D89, D101).
16. **La rarità è una condizione, non una valuta** (D18).
17. **I valori di partenza sono provvisori** (D26): non si chiedono all'autore uno per uno.

## 4. Vocabolario

| Termine | Significato |
|---|---|
| Abilità passiva | Capacità del catalogo che agisce secondo la sua condizione |
| Abilità attiva | Capacità del catalogo che va attivata; ha costo e ricarica propri |
| Status | Effetto in corso, con una durata |
| Fonte | Ciò che concede |
| Concessione | Il legame fra una fonte e ciò che dà |
| Specializzazione | Nasce alla chiusura di un ciclo e concede un'abilità del catalogo |
| Variante | Ciò che un personaggio aggiunge alla sua versione di un incantesimo o miracolo |
| Insight | Avanzamento nato da una concessione che non può valere alla lettera |
| Prestito, blocco | Agire a un grado più alto o più basso del proprio |
| Effetto in corso / permanente | Di uno status / di un'abilità passiva |

Non usare: «passiva di nodo», «passiva generale», «passiva di fine ciclo», «tratto», «dotazione», «categoria» di uno status, «attivo» e «passivo» riferiti a un effetto.

## 5. Le domande all'autore

- Si chiede solo ciò che cambia quello che succede al tavolo. Le scelte di costruzione si prendono da soli e si annotano (D31).
- «Cosa deve succedere in questo caso?» non si chiede: si descrive con i pezzi. Si chiede solo se manca un pezzo, dicendo quale si propone (D119).
- Ogni domanda dice, in parole non tecniche, cosa cambia al tavolo e quale ipotesi si adotta senza risposta.
- Nei test i numeri si calcolano dalla formula, con una tolleranza: non si copiano dagli esempi.

## 6. Non deciso: non scegliere al posto dell'autore

- Se «Invulnerabile» debba fermare l'esecuzione (D130).
- Se serva un pezzo per tenere spenta una passiva «sempre» (DA_RIVEDERE).

## 7. Tenere viva la guida

Una decisione è chiusa quando è in DECISIONI, il testo che corregge porta l'avviso «superata da», e il test passa. Questa guida si tocca solo se cambia un principio, un termine o un punto della sezione 6. Non deve superare le 100 righe: ciò che non vale per ogni domanda va in un altro documento.

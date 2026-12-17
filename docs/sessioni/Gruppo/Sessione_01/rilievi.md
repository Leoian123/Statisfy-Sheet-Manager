# Sessione 01 (Gruppo): i rilievi

Su questi 100 turni ci sono quattro punti di vista: tre giocatori, il Ron nerd, lo Steve jock e la Mey support; e il Master agente. Il Supervisor li ha misurati due volte:
- al turno 50: [supervisor-punto-50.md](supervisor-punto-50.md);
- a fine partita: [supervisor-fine-100.md](supervisor-fine-100.md).

Questo file ne riassume i risultati. In più contiene:
- i difetti che il regista ha verificato nel codice;
- gli errori del banco;
- le domande per l'autore.

Ogni affermazione cita il turno del registro (`reports/Tavolo/2026-12-16 Gruppo/registro.md`). Il blocco «Turno n» contiene le risposte del turno n−1.

## Le misure

| Misura | Turni 0–50 | Turni 51–100 | Partita intera |
|---|---|---|---|
| Fatica media / massima, Ron | 2,3 / 4 | 1,95 / 4 (T77, T83) | circa 2,1 / 4 |
| Fatica media / massima, Steve | 2,3 / 4 | 2,2 / 4 (T93) | circa 2,25 / 4 |
| Fatica media / massima, Mey | 2,5 / 5 (T36) | 1,85 / 3 | circa 2,2 / 5 |
| Fatica media del Master | circa 2,8 | circa 2,6 (dato dal Master; manca il valore turno per turno) | circa 2,7 / 4 |
| Aiuti chiesti al Master | Ron 4 · Steve 6 · Mey 18 | Ron 2 · Steve 4 · Mey 6 | Ron 6 · Steve 10 · Mey 24 |

I livelli:
- Lv 16 al turno 47;
- Lv 17 al turno 62, Lv 19 al turno 75, Lv 21 al turno 79, Lv 25 al turno 88;
- Lv 30 al turno 93, per tutti e tre.

Nella seconda metà i salti vengono quasi tutti da «Dai EXP» del Master, con percentuali dal 90% al 500%. L'EXP di uno scontro vale il 4–15% di un livello. Il ritmo «un livello ogni pochi turni» l'ha tenuto il Master a mano, non il programma.

### Che cosa pesa a ciascuno

- **Ron (nerd): il programma non dice né il perché né il numero.**
  - Comandi grigi senza motivo: con il Silenzio (T77), «Lancia» dell'Improvvisa (T83).
  - Gli esiti dei dardi si leggono solo nel Registro (T54).
  - Gli HP dei nemici non sono mai un numero (T57, T74, T81).
  - I talenti dicono «Nessun effetto descritto» (T91).
- **Steve (jock): il pulsante non risponde, o non c'è.**
  - «Passa» non arriva al server, 6 volte (T54–T81).
  - Il primo clic va a vuoto perché la pagina slitta.
  - Non c'è un comando per proteggere un compagno (T83, T95).
  - Il Diario non salva senza titolo e non dice perché (T93, fatica 4).
- **Mey (support): non può rialzare il compagno caduto.**
  - È il difetto 1 qui sotto (T85–T87).
  - La sua difficoltà della prima metà, vedere la vita dei compagni, si è chiusa al T53 creando il Gruppo.
  - Il prezzo del sangue (10 PF a ogni cura) non si può scrivere: lo segna il Master a mano (T88, T96).
- **Master: il programma accetta il nome ma non il dato, e le correzioni non hanno una causa.**
  - Talenti, razza e amuleto restano abbozzi.
  - «Imposta HP» scrive un valore assoluto, senza motivo.
  - I mostri hanno solo Attacca e Passa.
  - Ogni cosa per il gruppo va fatta tre volte: Dai EXP, offerte, spunte.

## Classifica dei rilievi

L'ordine è per gravità, poi per frequenza. Le prove complete, con le citazioni, sono nella tabella «Rilievi» del rapporto finale del Supervisor.

| # | Rilievo | Turni | Gravità |
|---|---|---|---|
| 1 | **Difetto, contro D399:** un alleato a terra non si può scegliere come bersaglio di una cura, nemmeno con «Mano che Rialza». Cliccarlo apre la sua scheda. Il motore lo accetterebbe. Vedi sotto. | T85–T87 | blocca |
| 2 | **Improvvisa del giocatore:** il giocatore compila il modulo, ma «Lancia» per lui è spento e al Master non arriva nessuna richiesta. Il Master la rifà da zero: 11 azioni, con il default «Danno/Nemico» da correggere; non costa PM e non resta nel catalogo. | T77, T83, T84 | blocca |
| 3 | **«Passa» non registrato** (difetto probabile, causa non trovata). | T54–T81, 6 volte | blocca il turno |
| 4 | **Effetti scritti che non diventano numeri:** talenti in bozza, una razza senza resistenza al fuoco, un amuleto senza slot né effetto. Mancano tre pezzi: un bonus % su una derivata, un costo in PF «a ogni cura», una resistenza per tipo di danno (anche per razza e oggetto). | T88–T93 | rallenta |
| 5 | **Il layout slitta di 15–40 px:** registro, chip, avvisi e il toast «Ricevuto» coprono i «+» e i comandi, e il primo clic va perso. | T57–T96, oltre 15 volte | rallenta |
| 6 | **Status, scudi e ricariche non sono sulla lista dello scontro:** si vedono solo nella scheda aperta col clic. | T53–T96 | rallenta |
| 7 | **I mostri non hanno abilità né status propri.** La Forgia, al passo dell'incontro, non ha campi per darglieli: il Master li mette a mano con Correggi. | T81 | rallenta |
| 8 | **Le correzioni del Master finiscono nel Registro dei giocatori:** «Master: Fiamma minore B — HP 230», «ultima azione annullata». Rivelano gli HP dei nemici e l'Annulla. | T85–T88 | fuga di informazioni |
| 9 | **Chiusura dello scontro:** non si chiude da solo quando un lato non ha più nessuno; «Sì, chiudi» è coperto dalla barra (si raggiunge con Tab×5); il bottino scritto nell'incontro non arriva; senza un esito l'EXP è 0. | T62, T75, T79, T88, T96 | rallenta |
| 10 | **Tempo asincrono:** ognuno vede solo la sua data. «+N g» non dice rispetto a che cosa. «Recupera» compare solo per chi è indietro rispetto all'orologio. La missione chiusa porta la data del mondo (6 Quinto) mentre i PG vivono il 18. | T64–T69, T89–T90 | rallenta |
| 11 | **Missioni:** «Solo o gruppo» va scelto prima di sapere che cosa cambia; un PG si ritrova accettato due volte; le offerte aperte non si chiudono con la missione; un passo rinominato non cambia le partecipazioni aperte; il giocatore non spunta i passi; «0 di 0» a una chiusura; una missione con tutti i passi fatti resta aperta. | T51, T67, T88, T90, T98 | rallenta |
| 12 | **Valute come oggetti:** la quantità di Aurum non si vede in Gioca, e «vale 16,5» confonde con il prezzo. | T68, T90, T92 | fastidio |
| 13 | **Talenti:** «Nuovo talento disponibile — scelto dal Master» non ha un pulsante; «Dai» senza scrivere assegna un talento suggerito; il valore iniziale è +5; il talento di Steve non gli compare. | T76, T89–T93 | rallenta |
| 14 | **Cambio di razza:** si fa a mano dalla scheda. La razza vecchia non lascia storia, e il giocatore non vede la descrizione: sta solo nel `title`, `ClassiRazzaPersonaggio.tsx:120`. Una razza non si può offrire: Mey ha accettato un'offerta che dava un Simbolo Sacro. | T63, T87, T90–T91 | rallenta |
| 15 | **Bilanciamento:** le cure fanno 41–66 contro colpi da 450–950 (la Fede del Chierico resta 0). Uno scontro «Equilibrato» dura 10 round. Le scale Non comune ed Epico obbligano a dare a Vis un livello finto (Lv 9). | T62, T79, T82–T85 | rallenta |
| 16 | **Nessun comando per proteggere, provocare o intercettare.** La provocazione è stata decisa a voce. | T64, T83, T95 | rallenta |
| 17 | **Una correzione non ha causa:** «Imposta HP» è assoluto e non scrive un motivo né una riga «si rialza» (la Rettifica che ha rialzato Ron). | T69, T87, T88, T96 | rallenta |
| 18 | **PNG:** un PNG non ha PF fuori dallo scontro (curare Aldo fa 0 ma spende i PM), e i PNG incontrati non compaiono nei Legami. | T66, T69, T90 | fastidio |
| 19 | **Diario:** senza titolo il salvataggio fallisce in silenzio, e il fumetto si vede solo scorrendo. La pagina del gruppo risulta «vuota» fino a quando si ricarica. | T92–T94 | rallenta |
| 20 | **Il Level up non dà conferma dopo «Conferma distribuzione»** (a volte sì, a volte no). Durante uno scontro non si raggiunge. | T76, T84, T89 | fastidio |

Altri rilievi minori, nel rapporto finale:
- l'anteprima non conta i critici (Vis 950 contro un'anteprima di 342–546), e la percentuale a volte manca;
- la ricarica passa da uno scontro all'altro;
- gli status restano dopo la chiusura;
- gli status di «Metti uno» partono nascosti;
- le tendine native non si aprono al clic;
- «Il tempo passa» non ha un campo per il motivo, e riaccende ogni volta i PG del seme.

**Da non toccare**, perché lodato dai giocatori:
- il Gruppo, che mostra gli HP esatti dei compagni;
- il Coro su più bersagli, con una percentuale per ciascuno;
- «Dai EXP» con l'anteprima del livello;
- il Level up con le derivate prima e dopo;
- un talento con una statistica, che entra subito nel calcolo (INT +10 → MP 2079);
- il tempo che scorre per ciascun PG, con le ricariche;
- il Silenzio, e la sua rimozione con un clic;
- la Pozione che usa un'abilità;
- la Novità quando un passo viene spuntato.

## Difetti verificati nel codice dal regista

1. **Alleato a terra non bersagliabile (contro D399).**
   - Il frontend non lo offre: `frontend/src/components/combat/ActionPanel.tsx:59` costruisce `targetPool` filtrando `x.vivo`, quindi chi è a terra non è mai un bersaglio. Un clic su di lui apre la sua scheda (`BattleB1.tsx:127-131`).
   - Il motore invece lo accetta: aggiunge gli alleati `rialzabile` al bersaglio di una cura (`backend/app/engine.py:2173-2175`; `rialzabile` a `:1602`; `heal(..., rialza=True)` a `:1617-1632`).
   - Correggere vuol dire usare nel frontend la stessa regola del motore.
2. **L'Improvvisa del giocatore non diventa una richiesta.**
   - Il pulsante «Lancia» si disattiva per chi non è Master (`frontend/src/components/combat/BattleB1.tsx:292-295`, `disabled={… || !battle.master …}`; anche `Gesto.tsx:288,293`).
   - Il testo dice «chiedigli di lanciarlo», ma nessun invio arriva in `/richieste` (T83: «la coda è vuota»). Manca il collegamento con D13.
3. **Non sono difetti** («3618 PF», «1204 su 1595»).
   - Lo scontro 12 del DB del tavolo ha Selene a hp 3010/3010.
   - `vitaTesto` (`frontend/src/api/scontri.ts:50`) scrive correttamente HP/HP max.
   - Sono letture sbagliate degli screenshot da parte degli agenti.
4. **Da riprodurre.** Il Supervisor ha controllato due affermazioni del Master:
   - «Correggi grigio su un PG a terra»: nel codice non è spento, e offre «Rialza» (`CombatantCard.tsx:143-153`, `Scontro.tsx:184`).
   - «Visibile al giocatore spento»: la casella si chiama «nascosto» e parte spenta (`CombatantCard.tsx:184, 231`).

   Probabilmente sono letture sbagliate.

## Le situazioni avanzate

La tabella completa, con i passi e la fatica, è nel rapporto finale. In breve:

| Situazione | Turni | Esito |
|---|---|---|
| Scontro finale con Vis e due Fiamme | T79–T88, 8 round | Giocato. I giocatori agiscono da soli. Il Master lavora molto: status a mano, Improvvisa, «Imposta HP», «A terra», chiusura con Tab |
| PG a 0 e rialzo | T84–T87 | Mey non riesce a rialzarlo (difetto 1). Il Master lo rialza dalla Plancia con Rettifica HP 665. La caduta è stata forzata con Annulla |
| Cambio di razza | T63, T87, T90 | Fatto a mano. Vantaggio e prezzo restano solo nella descrizione |
| Improvvisa del giocatore | T77, T83, T84 | Il giocatore non ci arriva. Il Master la lancia lui |
| Status del Master sui mostri | T70–T82 | Funzionano (Cenere calda, Silenzio). I mostri non li hanno di loro |
| Talenti | T76–T96 | Solo il Master li assegna. Funzionano soltanto con una statistica base |
| Economia con l'Aurum | T66–T92 | Offerte di Marta in Aurum, scalate correttamente. Non c'è un saldo, e l'amuleto non ha effetto |
| Missione di regno e passi | T66–T99 | Funziona dal lato Master. Il giocatore non spunta nulla, e la missione resta aperta senza finale |
| Tempo asincrono | T64–T69, T89–T90 | Funziona per ciascun PG. Nessuno vede dove si trova un compagno nel tempo |
| Allenamento | T93–T96 | Fatto con uno scontro. Alla chiusura non c'è un esito «allenamento» e l'EXP è 0 |
| Diario ed epilogo | T92–T94 | Funziona. Steve fallisce il primo salvataggio |

Non toccati:
- nemici a fasce veri;
- Lumen nello scontro finale;
- un evento di contatto del tempo asincrono;
- un'organizzazione con gradi;
- uno scambio fra PG nella seconda metà.

## I dadi da verificare

Il programma non salva i d100 dello scontro, quindi questi casi non si possono controllare:
- Steve ha fatto 1 su 7 al 66% (circa lo 0,8%), e 3 su 11 al 65%;
- il Coro di Ron ha fatto 0 su 3 al 71%;
- Ron ha mancato 6 volte di fila al 71% circa;
- Vis ha mancato 5 volte su 8 al 71–74%;
- Lumen ha fatto 2 su 6 al 68%.

Ai giocatori sembra un dado truccato. Proposta: salvare il d100 di ogni tiro e mostrarlo nel Registro.

## Errori del banco (regista, Master, agenti)

**Il limite del metodo.** Gli agenti leggono i numeri da screenshot ridotti. Il Master ha letto male tre volte:
- «3618» PF di Selene, che erano 3010;
- «+4,88%» di EXP di Steve, che era +4,08%;
- «3198» invece di 3190.

Al T94 il regista ha girato il «3618» a Mey, che lo ha ripetuto: le sue risposte dei T95–T96 su quel numero non valgono. Per i numeri, la prossima volta vanno usati zoom o `read_page`.

**Interventi di regia sulle misure:**
- La caduta di Ron è stata forzata. Il Master ha usato «Annulla ultima azione» per ritirare un colpo mancato di Vis (T84), dopo una richiesta di «colpi veri» del regista. Il difetto 1 resta valido.
- Tre scontri su quattro sono stati chiusi mettendo i nemici «A terra» per scelta di ritmo (T75, T79, T88), e Vis e le Fiamme sono stati dimezzati con «Imposta HP» (T87). Durata e bilanciamento dello scontro finale sono quindi numeri di regia.
- Tutte le situazioni avanzate della seconda metà sono nate da ordini del regista. Per il Master «arrivato da solo» non vale.
- Le narrazioni del Master non sono nel registro dal T14 al T98, e dal T88 le risposte sono sintesi del regista. Gli aiuti dati e A↔N non si possono contare.

**Errori del Master:**
- un `type` finito nella scheda di Mey (T66);
- `javascript_tool`, che era vietato (T75);
- un talento dato per errore (T48, T90);
- la missione non offerta (T49);
- l'attacco di una Fiamma narrato prima di farlo (T85);
- il registro rimandato (T81).

Nessuno di questi ha avuto effetti dichiarati sui dati.

**Errori del regista:**
- il «Scudo di gruppo pronto», che non lo era (T59–T60);
- l'eco del 3618 (T94).

**Artefatti del banco:**
- il layout a telefono di Steve (T93–T96);
- le tendine native;
- i clic a coordinate fisse.

## Domande per l'autore

Sono pezzi che mancano. Per ognuno c'è l'ipotesi che vale finché non risponde (D119: si chiede il pezzo, non il caso).

1. **Abilità e status dei mostri.** Ogni creatura della Forgia può avere le sue abilità e i suoi status, da usare in scontro? Senza risposta, il Master li applica a mano a nome del mostro.
2. **Proteggere, provocare, intercettare.** Serve un'azione di difesa verso un alleato (devia o assorbe il prossimo colpo), e un nemico può ignorarla? Senza risposta, si decide a voce.
3. **Costo ricorrente.** Un costo in risorsa legato a un uso, come «10 PF a ogni cura» di Figlia della Fiamma: è un pezzo dell'abilità o della razza? Senza risposta, il Master lo segna a mano.
4. **Correzione con causa.** «Togli/aggiungi N, con motivo» che resta nel Registro, al posto di «Imposta HP» assoluto. Il motivo lo vedono i giocatori? Senza risposta, resta l'Imposta di oggi, che però rivela gli HP dei nemici.
5. **Bonus percentuale a una derivata** («MP max +10%») per talenti e concessioni. Senza risposta, i talenti danno solo statistiche base.
6. **Resistenza a un tipo di danno** data da una razza o da un oggetto (amuleto). Il comportamento «Subisce −valore%» oggi non permette di impostare la percentuale. Senza risposta, la resistenza resta solo nella descrizione.
7. **Storia della razza.** Un cambio di razza deve lasciare la razza vecchia nello storico del PG? E si può offrire una razza come esito di un'offerta o di una richiesta «Scelta»? Senza risposta, il cambio è a mano e senza storia.
8. **Esito di un'offerta: «Rimanda».** Oltre ad accetta e rifiuta? Senza risposta, solo due esiti.
9. **Esito della chiusura di uno scontro.** Allenamento, resa, fuga: con quale EXP? E lo scontro deve chiudersi da solo quando un lato non ha più nessuno in piedi? Senza risposta, il Master spunta i nemici per dare l'EXP.
10. **L'Improvvisa del giocatore diventa una richiesta** (D13) che il Master lancia con un clic? Senza risposta, il giocatore la chiede a voce.
11. **«Annulla ultima azione».** Deve rifare lo stesso tiro o ritirarlo? E il Master può usarlo contro i giocatori? Senza risposta, oggi ritira.
12. **Talenti.** Ogni quanti livelli arrivano, e chi li sceglie? Senza risposta, li sceglie il Master, che però deve contarli lui.
13. **La Fede del Chierico.** Come cresce la cura oltre il Lv 20 se la Fede resta 0?
14. **Ricariche e status oltre lo scontro.** Una ricarica passa da uno scontro all'altro? Gli status di scontro restano dopo la chiusura?
15. **Una missione con tutti i passi compiuti e senza finale.** Chi la chiude? E i passi li può spuntare il giocatore?

Le altre domande del Supervisor (scudo, posizione, round di sorpresa, MP del Guerriero, razza Umano, valore dell'Aurum) sono nel rapporto finale.

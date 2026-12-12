# Punti aperti dopo la prima serata (aggiornato l'8 dicembre)

Fonti: panoramica dei turni 0–141, rapporto del Supervisor al turno 150 (`supervisor-punto-150.md`), registro dei turni
151–165 (compresi i giudizi di Steve al Master vero, turni 164–165).

La partita gira sul codice di `Post_Migrazione_1`: ciò che è «fatto» qui sotto sta nei worktree, non ancora unito, e
Steve non l'ha visto. Ordine di unione a fine partita: `scheda-oggetto`, `tiro-matematica`, `offerta`,
`layout-stabile`, `lato-master`.

## Fatto (D497–D502)

| Rilievo | Dove | Stato |
|---|---|---|
| Butta che si chiude, scheda vecchia, doppi clic, segno d'attesa | 7747b4d | unito; confermato ai turni 145–165 |
| N6/N32 avvisi | D497 Novità, 8784d64 | unito; funziona da solo (T153, T155, T161) |
| N26 testo degli oggetti | D498 «Leggi» | ramo `scheda-oggetto` |
| N36 tiro: soglia, esito, oggetti e derivate allegati, rettifica | D499 | ramo `tiro-matematica` |
| N28 dare e scambiare con i PNG | D500 offerta | ramo `offerta` |
| N37 primo clic perso, «Risposta inviata», campi che saltano | D501 | ramo `layout-stabile` |
| N27 (in parte) status dallo scontro, N39 EXP con anteprima, N44 libreria e gruppo, B5 stima con la probabilità | D502 | ramo `lato-master` |

## Difetti da correggere (nessuna domanda)

1. **Lo scontro mostra risorse vecchie** (N27, T108, T117, T134). Il nucleo rilegge le tabelle prima di ogni azione
   (D226), ma la vista dello scontro no: fra due azioni mostra la copia vecchia. La vista deve rileggere.
2. **Durata dello status**: il registro dice «600 turni», la plancia «60 min» (T152). Una sola unità.
3. **Effetto dello status invisibile**: il −5 DEX del Torpore non si legge; «Status finito» non dice che cosa torna;
   il testo è troncato (T152, T155).
4. **«Overcast» su un attacco con la daga** (T158).
5. **Il combattente uscito resta sulla plancia** (T159–160, N41).
6. **«Gioca» mostra «Combattimento · Turno 2» senza uno scontro aperto** (T152).
7. **Due ore diverse** nelle schermate del Master: Plancia 12:02, Tavolo 11:02 (ordine 97).
8. **Anteprima del level up senza i bonus degli oggetti** (N31).
9. **«Prossimamente» mostra la scadenza di un finale raggiunto** (N33).
10. **«A chi» di «Passa» elenca PG che il PG non conosce** (N29): va letto dalla visione.
11. **Novità**: il pannello non si chiude dopo «Segna lette» e copre la scheda (T153, T156); l'EXP non dice da dove
    viene (T161); l'ingresso in un'organizzazione e gli obiettivi spuntati non arrivano.
12. **Conferme del Master con `confirm()` del browser**: vanno dentro la pagina; «Passa» non lascia riga nel registro.
13. **Quantità di «Butta» e «Togli» che parte dal massimo** (N14): parte da 1.
14. **Pagina bianca senza «Ricarica»** (N42): un confine d'errore.
15. Piccoli: nome dell'organizzazione troncato; «Iniziativa 12,4» della scheda contro «Vesper 25» dell'ordine; la
    scheda che si riapre già scorsa; nuovi oggetti in fondo alla borsa; il pannello «Usa» sotto la lista; il nome del
    mondo («Aethermoor») che il programma non mostra da nessuna parte; in «Il tempo passa» i chip non dicono se sono
    accesi e l'ora di partenza non si vede; i due pulsanti «Scontro» e «Avvia» sulla riga dell'incontro.

## Punti che chiedono una scelta (le domande)

- **Scontro**: colpo non letale, gesti fisici liberi, resa e cattura con la loro EXP, che cosa vede il giocatore dei
  nemici (HP, probabilità di colpire), gli oggetti come comando e il loro costo.
- **Oggetti**: effetto proprio (cura fissa), Difesa, testo per gradi e nota segreta, che cosa è «in vista».
- **Persone e mondo**: stato di una persona (in custodia, in arresto, fuggita), più nomi, esemplare che diventa PNG e
  PNG come combattente, organizzazione con sede, regno e capo, livelli dei PNG generati per ruolo.
- **Missioni e tempo**: EXP come ricompensa vera, missione proposta da un PNG fra le Offerte, obiettivo aperto a
  missione riuscita, obiettivo facoltativo, chi propone «Il tempo passa», luna e viaggio come dati.
- **Bilanciamento**: rarità ×grado³, level up che riempie le risorse, reputazione per atto, ricarica di Silenzio,
  riposo, prezzi e margine.
- **Accesso**: la sessione che scade dopo 12 ore a metà scontro, il rientro senza «Password dimenticata».
- **Tiro di statistica**: come la Destrezza 24 entra in un d100 (T151).

## Risposte dell'8 dicembre

**Scontro**
- **Colpo non letale.** Ogni attacco si può dichiarare «per stordire». Un colpo che porterebbe a 0 lascia il
  bersaglio a terra, privo di sensi, invece di ucciderlo. Non servono numeri nuovi.
- **Gesti liberi** (afferrare, disarmare, proteggere…). Il giocatore li propone a voce e il Master dichiara la prova.
  Se il d100 riesce, il Master può creargli una skill apposita. Non serve un pezzo nuovo nello scontro: bastano la
  richiesta di tiro (D499) e la Forgia.
- **EXP di un nemico.** Catturato o arreso vale come abbattuto. Chi fugge non dà EXP.
- **Che cosa vede il giocatore.** La probabilità di colpire accanto al danno. La Vita del nemico come barra e stato
  (Illeso, Ferito, Grave). Le cifre solo con Analisi o se il Master le rivela.

**Oggetti**
- **In scontro** si usano dal comando «Oggetti». Costa l'azione e la copia, non Mana. Un costo c'è solo se l'Uso lo
  dice.
- **L'effetto è dell'oggetto.** L'Uso può essere un numero fisso («cura 80») o una formula su chi lo usa.
- **Niente «Difesa».** Le armature danno bonus a statistiche che il motore già conosce, e la parola sparisce dai testi.
- **Testo a parti.** Una parte si legge a una condizione: un'abilità posseduta, oppure una rivelazione del Master.
  Esempio: un messaggio cifrato si legge di nuovo dopo aver preso la skill, e il testo cambia. Lo stesso vale per più
  analisi di uno stesso oggetto.

**Persone e mondo**
- **Destino delle persone.** «In custodia», «In arresto» e «Fuggito» sono status del catalogo dati al PNG. Il luogo
  è un possedimento.
- **Alias.** Un PNG ha più nomi e ognuno ha chi lo conosce (visione). Rivelare un alias è un «Rivela a…».
- **PNG in scontro.**
  - Un PNG dell'archivio entra in un incontro come combattente.
  - Un esemplare dell'incontro si promuove a PNG.
  - Una volta PNG, si riusa negli incontri successivi.
- **Preset dei PNG.** Vanno ripensati sul modello a entità, che è venuto dopo la migrazione. Devono generare anche
  skill di contesto: un capo delle guardie ha autodifesa a un certo livello, o diplomazia. È uno studio a sé.
- **Organizzazioni.** Si aggiungono come dati per id:
  - la sede, che è un possedimento;
  - il regno di appartenenza;
  - il rango che la guida.

**Missioni e tempo**
- **EXP della missione.** È un dato del finale, in % di livello, data da sola alla chiusura con il level up.
- **Missione offerta da un PNG.** Arriva fra le Offerte con il datore e con «Accetta» / «Rifiuta».
- **Obiettivi aperti.** Alla chiusura di una missione il Master decide che cosa succede a ognuno.
- **«Il tempo passa»** parte con i presenti al tavolo, e i chip dicono se sono accesi.
- **Nuovi dati del mondo:** fasi della luna nel calendario, distanze fra possedimenti, attività di veglia e di
  viaggio. Questi dati saranno anche contratti della mappa (punto aperto grande): non vanno resi vincolanti, devono
  restare aperti a un incapsulamento futuro.
- **Ora mostrata.** Novità e registri mostrano l'ora del mondo; l'ora vera compare al passaggio del mouse.

**Bilanciamento**
- **Rarità.** Per ora resta grado³. L'esponente diventa configurabile dal Master in una scheda dedicata: un punto
  solo, non correzioni sparse.
- **Level up.** Riempie Vita, Mana e Stamina. È la regola.
- **Reputazione.** Nessun limite per atto: decide il Master.
- **Ricariche e riposo.** Vanno bene così.
- **Prezzi.** L'offerta mostra il valore dell'oggetto come riferimento. Il prezzo lo decidono le parti, senza margine
  fisso.

**Accesso e tiri**
- **Sessione.** Si rinnova da sola finché l'utente è attivo, con un avviso prima della scadenza. Per rientrare il
  Master genera un link monouso con scadenza, come l'invito di D487, senza dettare password.
- **Tiro di una statistica.** La soglia la decide il Master guardando la scheda. La statistica non si somma.

## Dettagli decisi l'8 dicembre (seconda tornata)

**Scontro**
- **«Per stordire».** Vale per armi e magie. Un bersaglio che arriva a 0 riceve lo status del catalogo «Privo di
  sensi», che dura fino alla fine dello scontro o finché il Master lo toglie.
- **Catturato.** Alla chiusura chi è privo di sensi parte già segnato «catturato». Il Master può cambiarlo.
- **Fasce della Vita.** Sono dati, con nomi e soglie che il Master può cambiare. Le fasce non possono sovrapporsi: è
  un controllo quando si scrivono.
- **Cifre e probabilità.** Il giocatore vede la Vita in cifre solo quando il Master gliela rivela, o con un'abilità
  che concede la visione, come Analisi. La probabilità di colpire si vede sempre.

**Oggetti**
- **Comando «Oggetti».** Occupa l'azione del turno. Il bersaglio è chi l'Uso permette, anche un alleato.
- **Effetti fissi.** Sono gli stessi delle abilità (danno, cura, risorse, status), con un numero al posto della
  formula.
- **«Difesa N» nel testo.** Tolgo la parola dai testi del seme ed elenco gli oggetti toccati. I bonus li riscrive il
  Master.
- **Testo a parti.** Una parte si sblocca con un'abilità a un grado minimo o con una rivelazione del Master. Ogni
  parte dice se sostituisce quella di prima o si aggiunge.

**Persone**
- **Status di prigionia.** Gli effetti sono quelli che lo status dichiara. Il luogo si scrive in «Si trova a», che è
  separato da «Vive a».
- **Alias.** Il giocatore vede «Merrow (Merren)»: il nome rivelato per ultimo davanti, gli altri nomi che conosce fra
  parentesi.
- **PNG in scontro.** Combatte con la sua scheda, come un portatore. Vita, risorse e status restano su di lui dopo lo
  scontro.
- **Promozione a PNG.** Passa tutto: nome, livello, statistiche e abilità, ferite e status. La specie diventa razza se
  esiste come razza. L'esemplare lascia l'incontro.
- **Organizzazioni.** Uno o più ranghi di guida. Al massimo un regno, facoltativo. Una sede facoltativa, che è un
  possedimento.

**Missioni e tempo**
- **EXP del finale.** Arriva intera a ogni partecipante.
- **Missione offerta da un PNG.** È uno stato della missione: «offerta a», con il PNG che la offre. Rifiutarla la
  toglie dalle Offerte del giocatore; il Master vede il rifiuto e può offrirla di nuovo.
- **Obiettivi aperti alla chiusura.** Il Master li segna non fatti o fatti, oppure li sposta in una missione nuova.
- **Luna.** Il calendario ha un ciclo lunare: durata in giorni e fase al giorno zero.
- **Distanze.** Fra due possedimenti, in ore per mezzo di trasporto. Le regole non hanno velocità.
- **Veglia e viaggio.** Sono attività come il Riposo, con i loro moltiplicatori di rigenerazione.

**Bilanciamento e accesso**
- **Scheda «Bilanciamento».** Sta nelle regole del Master e raccoglie l'esponente della rarità, le fasce della Vita,
  i limiti per colpire e gli altri numeri del combattimento.
- **Sessione.** Scade dopo 7 giorni senza uso, con un avviso 10 minuti prima. Il link di rientro si usa una volta,
  vale 24 ore e chiede una password nuova.

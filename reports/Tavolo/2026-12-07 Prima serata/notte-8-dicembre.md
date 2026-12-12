# La notte dell'8 dicembre: che cosa è fatto e che cosa resta da confermare

Tutto sta sul ramo `dopo-tavolo` (worktree in `.claude/worktrees/statisfy-notte`), che contiene già `scheda-oggetto`, `tiro-matematica`, `offerta`, `layout-stabile`
e `lato-master`. Non è unito in `Post_Migrazione_1` e niente è pushato. Nessun DB vero è stato toccato. Il ramo
porta le revisioni da 0117 a 0127 (contando i rami della giornata e i preset): quando lo unisci, il DB del tavolo migra all'avvio del server, con un backup.

Verifiche:
- backend: suite completa verde, 2083 test;
- frontend: `tsc` pulito e 363 test verdi;
- prova nel browser su un DB di prova: «Per stordire» lascia il lupo privo di sensi; alla chiusura dello scontro
  parte «Catturato»; l'anteprima mostra la probabilità di colpire; la chiusura chiede conferma dentro la pagina; il
  nome della campagna compare sotto il logo; fasce della Vita, luna, mezzi di viaggio e attività rispondono.

## I commit

| Decisione | Che cosa | Revisione |
|---|---|---|
| D505 | La sessione si rinnova (7 giorni senza uso, avviso 10 minuti prima); il link di rientro (24 ore, una volta, password nuova), in Amministrazione › Account | 0119 |
| D503 | Difetti dello scontro: la vista rilegge le tabelle; durata dello status in un'unità sola; effetti dello status leggibili; niente «Overcast» sulla daga; chi esce sparisce dalla plancia; «Turno 2» solo in scontro; «Passa» scrive nel registro; conferme dentro la pagina; il tiro d'iniziativa spiegato | — |
| D504 | Difetti fuori dallo scontro: due ore diverse (vedi sotto); anteprima del level up con gli oggetti; «Prossimamente» senza finali raggiunti; «A chi» solo i PG conosciuti; le Novità si chiudono, dicono da dove viene l'EXP, segnalano obiettivi e organizzazioni, mostrano l'ora del mondo; «Butta» parte da 1; confine d'errore con «Ricarica»; nome della campagna in testata; piccoli ritocchi | 0120 |
| D506 | «Per stordire» e «Privo di sensi»; esiti alla chiusura (catturato, arreso, fuggito); probabilità di colpire; Vita del nemico a fasce (dati); comando «Oggetti» senza Mana; numero fisso nell'Uso; scheda «Bilanciamento» con l'esponente della rarità | 0121 |
| D507 | Testo dell'oggetto a parti (abilità a un grado, o «Rivela a…»; sostituisce o aggiunge); «Difesa» tolta dal seme | 0122 |
| D509 | EXP del finale data alla chiusura; missione offerta da un PNG con Accetta e Rifiuta; obiettivi aperti alla chiusura; «Chi la fa?» al posto della casella; il datore nella riga | 0123 |
| D510 | «Il tempo passa» parte dai presenti; luna nel calendario; distanze in ore per mezzo; attività Veglia e Viaggio | 0124 |
| D508 | Status della sorte con «Si trova a»; alias con «Rivela a…»; PNG dell'archivio come combattente; esemplare che diventa PNG; sede, regno e ranghi di guida delle organizzazioni | 0125 |

## Da confermare

Le scelte non coperte dalle tue risposte, decise con la regola TRIZ: un precedente se c'è, altrimenti un dato, altrimenti
l'opzione più facile da annullare. Ognuna è anche nella sua sezione di DECISIONI, con l'alternativa e il costo per
cambiarla. Nessuna richiede una migrazione per essere cambiata, salvo dove indicato.

**D503 — Scontro**
- **Durata dello status:** turni sotto i 2 minuti, poi minuti, ore, giorni. Le soglie sono copiate dal client.
- **Costo della rilettura:** la vista dello scontro rilegge le tabelle a ogni polling (ogni 3 secondi), senza averne
  misurato il costo.
- **Chi esce dallo scontro:** sparisce anche dall'ordine dei turni.
- **La riga di «Passa»:** va nel registro, non nel toast.

**D504 — Fuori dallo scontro**
- **Le due ore della Plancia e del Tavolo:** non era un errore. Sono il presente del PG (D472) e l'orologio del mondo
  (D468). Ora si vedono entrambe quando differiscono; l'alternativa è mostrare solo l'orologio del mondo.
- **Chi conosce un PG:** compagni di gruppo, legami visibili e visione. Il livello di visione di partenza non conta.
- **Ora di una novità:** è il presente del PG, non l'orologio del mondo.
- **Interfaccia:**
  - la Borsa mostra prima gli oggetti più nuovi;
  - ogni cambio di pagina riporta in cima;
  - in testata c'è il nome della campagna: «Aethermoor» esiste solo nel nome del calendario.

**D505 — Accesso**
- **Che cosa conta come attività:** solo i gesti dell'utente, con al più un rinnovo all'ora.
- **Il token vecchio:** resta valido fino alla sua scadenza.
- **Ultimo accesso:** il rinnovo aggiorna `last_login_at`.
- **Link di rientro:**
  - uno nuovo ritira quello ancora aperto;
  - crearlo non chiude le sessioni, usarlo sì;
  - non si crea per il proprio account né per un account disattivato.
- **Dove stanno 7 giorni e 24 ore:** in `config.py`, non nelle regole.

**D506 — Scontro dopo il tavolo**
- **Nomi delle fasce della Vita:** quelli di D371 («Gravemente ferito»). La barra del giocatore mostra il mezzo della
  fascia, non la frazione vera.
- **Costo di un oggetto:** l'uso costa l'azione della sua abilità.
- **Oggetti già esistenti:** dopo la revisione non pagano più Mana; quelli che devono pagarlo vanno spuntati a mano.
- **Esponente della rarità:** cambiarlo riscrive i moltiplicatori scritti a mano.
- **Numero fisso:** uno solo per tutti gli effetti dell'Uso.
- **«Per stordire»:** non vale su se stessi.
- **Il seme:** è rigenerato e alcune voci hanno cambiato id (lo status «Privo di sensi» ha l'id 298).

**D507 — Testo dell'oggetto a parti**
- **A chi va una rivelazione:** al PG, non alla copia. Chi riceve la copia dopo non legge la parte. Una rivelazione
  per copia chiederebbe una migrazione additiva.
- **Chi legge:** chi tiene la copia, anche un PNG o una creatura.
- **Il «non lo sa» del Master:** nasconde la parte anche a chi ha l'abilità.
- **Che cosa sostituisce «sostituisce»:** tutto il testo letto fin lì, descrizione compresa.
- **Vesti Sacre:** contate fra gli oggetti con la «Difesa». Le due armature restano senza descrizione finché non le
  riscrivi.
- **Novità:** una parte nuova da leggere non arriva fra le Novità.

**D509 — Missioni**
- **Obiettivi spostati:** vanno tutti in una sola missione nuova, che si apre subito per lo stesso titolare e nasce
  senza finali.
- **EXP alla chiusura:** quella scelta in chiusura vince su quella del finale.
- **Un'offerta aperta:** fa conoscere la missione anche contro un «non conosce».
- **Il rifiuto:** si vede solo nell'editor della missione.

**D510 — Tempo**
- **Veglia e Viaggio:** hanno gli stessi moltiplicatori di «Fuori combattimento». Sono numeri di regola: decidili tu.
- **Le distanze:** valgono anche al ritorno finché non scrivi la riga del ritorno.
- **«Ore di un viaggio…»:** sempre disponibile, non solo con l'attività Viaggio.
- **Senza presenza dichiarata:** propone i PG del gruppo che contano.
- **Il giorno zero della luna:** è l'ora zero dell'orologio.
- **I mezzi di viaggio:** non viaggiano nell'export del catalogo.

**D508 — Persone**
- **Status della sorte:** non hanno effetti né flag. «Non entra in scontro» non esiste ancora.
- **I nomi:** il nome principale lo conoscono tutti; gli alias partono nascosti; l'ordine segue la data della
  rivelazione.
- **L'esemplare promosso:** resta come guscio non vivo. «Annulla» nello scontro non torna indietro oltre la
  promozione.
- **La rarità della specie:** non passa al PNG.
- **Guida e capo:** «guida» è separata da «capo», che resta uno solo.

## La mattina dell'8 dicembre: gli altri punti aperti

Uniti in `dopo-tavolo`, senza migrazioni nuove.

| Decisione | Che cosa |
|---|---|
| D511 | Il nome noto al giocatore arriva in scontro, gesto, diario, novità e pagine dei regni; «Status finito» dice che cosa non fa più («non più: DEX −5, Salta il turno»); le righe dello scontro nel Registro mostrano l'ora del mondo, l'ora vera al passaggio del mouse |
| D512 | Il wizard Incontro ha «PNG dell'archivio»: ricerca anche per alias, la parte (nemici o alleati), e la difficoltà li conta |
| D513 | Le 55 conferme del browser rimaste sono domande dentro la pagina (in basso al centro, fuoco su «No», Esc annulla) |
| D514 | Studio: `docs/migrazione/STUDIO_PRESET_PNG.md`, con 12 domande. Nessun codice |

**Da confermare**
- **D511:**
  - i nomi dentro i testi già scritti si cambiano a parole intere;
  - il Master vede il nome principale;
  - le righe della plancia sono una fotografia del nome al momento in cui sono scritte;
  - «non più: …» elenca gli effetti com'erano, invece di dire che cosa torna;
  - l'ora del mondo di una riga è il presente del PG al momento del salvataggio.
- **D512:**
  - l'EXP stimata non conta i PNG nemici;
  - le armi indossate dal PNG non entrano nella stima;
  - la parte di partenza è «nemici»;
  - sono proposti anche i PNG «In custodia».
- **D513:**
  - la domanda è una barra comune in basso, non al posto del bottone;
  - i bottoni dicono sempre «Sì» e «No»;
  - una domanda nuova annulla quella aperta.

**Resta**
- Le righe che lo scontro scrive nella plancia non passano dal nome noto.
- I testi già salvati restano con il nome di allora.
- Le 12 domande dello studio dei preset aspettano una risposta.

## I preset dei PNG sul modello a entità (D515)

Le risposte dell'8 dicembre sono nella §8 di `STUDIO_PRESET_PNG.md`. Il lavoro è in tre blocchi, sul ramo `preset-entita`, unito in avanti in `dopo-tavolo` (HEAD 36724bb). Le revisioni sono la 0126 e la 0127.

**Blocco 1.** I preset sono voci del catalogo: 57 preset e 318 spunti raggiungibili per id. In più:
- la skill «Forgia», categoria Craft;
- il gruppo «Veterano», vuoto;
- 38 regole `png_…`.

Il motore legge i preset dal DB: 18.312 composizioni sono identiche a quelle che uscivano dai file YAML. Il PNG nato tiene per id razza, preset, spunti e mestiere.

**Blocco 2.** Organizzazione, rango, possedimento, tipo di possedimento e contesto concedono abilità con una fonte generica, cioè tipo + id. C'è «Proponi un ramo», con il contratto strutturato per un LLM, e una richiesta di decisione `ramo`.

**Blocco 3.** L'editor dei preset è in Mondo › Catalogo › Preset. Rotte e schermo lavorano per id. Altre novità:
- i file YAML sono tolti;
- la richiesta `ramo` in Richieste si legge come un modulo;
- chi riceve un'abilità lo vede in un avviso a comparsa.

**Prove.** Le suite dei blocchi sono verdi: 2118 test del backend e 382 del frontend. Nel browser, su un DB di prova:
- l'editor mostra il Fabbro con «Forgia» VI–IX;
- un fabbro nano di Frostland nasce con 10 preset, 8 spunti e «Forgia» al grado X, perché la variante nano sposta la fascia di uno;
- il contratto LLM in prova propone «Forgia: Tempra nel gelo» concessa da Frostland.

**Da confermare.** L'elenco completo è in D515. I punti principali:
- una fascia scritta per un preset vale anche per chi ne eredita. È l'unico cambio di comportamento: il «Cittadino» in metropoli, livelli 25–120, ora vale anche per contadino e guardia;
- i PG non hanno ancora «Vive a» e «Si trova a», quindi la fonte luogo vale solo per i PNG;
- il mestiere resta un'abilità pescata, non una concessione, perché il suo grado varia;
- solo «Forgia» è diventata una skill: gli altri mestieri restano testo;
- l'errore «scegli il regno» elenca le chiavi tecniche, per esempio «frostland», invece dei nomi.

## Non ancora fatto
- **Unione dei rami:** unire `dopo-tavolo` in `Post_Migrazione_1` a fine partita, con il tuo via e d'accordo con la
  sessione del tavolo.

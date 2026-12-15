# Piano: prima dell'hosting (D415)

L'autore (04/12), dal rapporto TRIZ (C5b, C6): prima dell'hosting **una revisione base unica** e **una tabella
`portatore` unica**.

> **Realizzato (11/12/2026).** La tabella `portatore` è D522-T; la revisione base unica è la 0136 (D539). Il testo qui
> sotto resta come storia del piano: quello che vale oggi sta nelle due decisioni. Tutte e due si fanno **prima** dell'hosting
perché D59 azzera i dati: dopo, ogni cambio dovrebbe portarsi dietro dei dati veri, e costerebbe molto di più.

L'ordine proposto: prima la tabella `portatore` (è una revisione come le altre, provata avanti e indietro); poi, per
ultima, la compressione delle revisioni, che parte da uno schema già definitivo.

---

## 1. La tabella `portatore` unica (C6)

### Che cosa c'è oggi

- Un portatore (chi ha abilità, status, oggetti, concessioni, modificatori, reputazione…) è un PG (`characters`), un
  PNG (`npcs`), un esemplare di creatura (`creatura_istanza`); per alcuni sistemi anche un regno o
  un'organizzazione (`regno`).
- Ogni tabella di possesso ha **una colonna per tipo**: in `app/models.py` ci sono 31 colonne `pg_id`, 28 `npc_id`, 17
  `regno_id`, più le colonne dell'esemplare. Ogni tabella ha un CHECK «esattamente uno fra…».
- Il passaggio «tipo → modello» è scritto in molti posti: il rapporto TRIZ ne conta almeno 12 (`gesto.ENTITA`,
  `oggetti.TIPI_PORTATORE`, `pg_abilita.TIPI`, `status_istanze.TIPI`, quattro in `missioni.py`, `regni.TITOLARI` e
  gli altri due, `reputazione.TIPI`, `visione.py`). Il vocabolario non è uniforme: la visione dice «png», gli altri
  «npc». Nel codice ci sono 10 alias `Portatore = Character | Npc | …`.
- Dare a un tipo una capacità nuova costa una revisione: D282, titoli e classi ai PNG, è stata la 0066.

### Il modello

- **`portatore`**: `id` (chiave surrogata, AUTOINCREMENT), `tipo` (`pg`, `npc`, `creatura`, `regno`, … CHECK su un
  vocabolario del telaio), `creato_at`. Una riga per ogni entità che può portare qualcosa.
- **Le tabelle delle entità** (`characters`, `npcs`, `creatura_istanza`, `regno`) hanno `portatore_id` NOT NULL
  UNIQUE, FK verso `portatore.id`, con ON DELETE CASCADE dal portatore all'entità (o il contrario: da decidere,
  vedi le domande).
- **Le tabelle di possesso** perdono le colonne per tipo e il CHECK «esattamente uno», e ricevono una colonna sola,
  `portatore_id` NOT NULL, FK verso `portatore.id`, ON DELETE CASCADE. Gli indici e i vincoli UNIQUE che oggi
  comprendono `pg_id` o `npc_id` diventano indici su `portatore_id`.
- **Le tabelle che indicano un portatore come altro** (chi ha dato una ricompensa, il titolare di un regno, il bersaglio
  di un gesto) fanno lo stesso: una colonna `<ruolo>_portatore_id`.
- **Il registro dei tipi** (`app/entita.py`, la proposta minima di C6): `tipo → (modello, nome mostrato, rotta)`. È il
  solo posto in cui si passa dal tipo al modello. Ogni sistema dichiara quali tipi ammette come **dato del registro**,
  non con un dizionario suo. Un tipo nuovo (organizzazione, famiglio, luogo) è una riga del registro, non una
  revisione per tabella.
- **Il tempo asincrono** (la domanda aperta del 04/12): il «presente» di ciascun giocatore potrebbe stare sul
  portatore. Questo piano non lo decide; tiene solo il posto libero.

### I passi

1. **Il registro** `app/entita.py`, senza cambiare lo schema: i 12 dizionari si leggono dal registro, e «png» diventa
   «npc» anche nella visione, con un alias in lettura. È il passo a basso rischio, e si può fare anche da solo.
2. **La revisione dello schema**: crea `portatore`, ne dà uno a ogni PG, PNG, esemplare e regno che c'è, riempie
   `portatore_id` in ogni tabella di possesso dalle colonne vecchie, ricostruisce le tabelle senza le colonne per tipo
   (`_Ricostruita`, che tiene `sqlite_sequence`). La discesa fa il contrario e rimette i CHECK. Su DB vecchi: avanti e
   indietro.
3. **Il codice**: gli alias `Portatore = …` diventano il modello `Portatore`. Le funzioni che oggi ricevono
   `(tipo, id)` ricevono `portatore_id`, e le query «where pg_id == … or npc_id == …» diventano una sola.
4. **L'API**: le rotte tengono `/api/characters/{id}`, `/api/npcs/{id}` e il resto, e le risposte aggiungono
   `portatore_id`. Le rotte generiche (`/api/portatori/{id}/…`) sono una scelta successiva.
5. **Le prove**: una per ogni tabella di possesso (un PNG, un esemplare e un regno ricevono la stessa cosa del PG),
   più la revisione avanti e indietro.

### Sforzo e rischio

Sono 15–25 ore (stima del rapporto TRIZ, in tempo di sessione), con rischio alto: tocca una trentina di tabelle (quelle con `pg_id` o `npc_id`) e la maggior
parte dei moduli. Il passo 1 vale anche da solo (3–4 ore, rischio basso).

### Domande per l'autore

1. Quali tipi sono portatori: anche il regno e l'organizzazione (oggi solo per alcuni sistemi), un luogo, un oggetto
   senziente?
2. Cancellare un PG cancella il suo portatore e tutto ciò che ha (come oggi), o il portatore resta come storia
   (racconto, ricompense date)?
3. Il «presente» del tempo asincrono sta sul portatore?

---

## 2. La revisione base unica (C5b)

### Che cosa c'è oggi

In `backend/migrations/versions` ci sono 101 revisioni (0001–0101). Le prove di quelle già passate dal DB vero
(fino a `ULTIMA_REVISIONE_STORICA = 94`) girano solo con `-m storico`. Ogni revisione nuova ha avanti, indietro e il seme.

### Il piano

1. **Il momento**: subito prima dell'hosting, dopo la tabella `portatore`, quando lo schema è quello definitivo e
   D59 sta per azzerare i dati. Prima di allora, comprimere farebbe perdere la conversione dei dati veri (la 0094 e
   le altre portano il DB vero da una revisione all'altra).
2. **Il DB vero di sviluppo** si porta prima alla testa con `python -m migrations` (con la copia datata). Il suo
   catalogo si esporta con l'import/export JSON (D355). Il file del seme (`app/seme/catalogo.json`, D414) si confronta
   con quell'export: le voci scritte a mano dal Master che si vogliono tenere entrano nel file o nel primo import
   dell'hosting.
3. **La revisione base** `0001_base` si genera dai modelli: `create_all` sulla metadata di `app/models.py` tradotto in
   operazioni Alembic esplicite (D5, D23: nessun SQL testuale), con i nomi dei vincoli di oggi. Ha
   `down_revision = None`; la sua discesa toglie tutto.
4. **Il seme della base** non è nella revisione: lo dà il file del seme (D414), che il seed importa. Così le revisioni
   dopo la base portano solo i cambi di schema e i dati che servono ai DB già ospitati.
5. **Le revisioni vecchie** vanno in `migrations/archivio/` (fuori dalla catena di Alembic), con le loro prove
   segnate `storico`, per chi deve ancora convertire un DB vecchio. Oppure si tolgono, e la conversione di un DB
   vecchio passa da un tag git: da decidere.
6. **La verifica**: un DB nuovo nato dalla base e uno nato dalla catena vecchia fino alla testa danno lo stesso schema
   (`migrations.runner.verifica` e il confronto di `SCHEMA_TABELLE.md`) e lo stesso catalogo (`catalogo_json.uguali`).
   Si fa una volta, prima di togliere la catena.
7. **Dopo l'hosting** ogni revisione nuova torna ad avere avanti e indietro. Il rapporto TRIZ propone di smettere di
   scrivere la discesa dei semi: è una domanda per l'autore.

### Sforzo e rischio

Sono 2–3 ore, con rischio medio: la base deve dare esattamente lo schema di oggi, e la verifica del passo 6 lo
prova.

### Domande per l'autore

1. Le revisioni vecchie si archiviano nel repository o restano solo nella storia di git?
2. Dopo l'hosting, le revisioni continuano a scrivere la discesa del seme?

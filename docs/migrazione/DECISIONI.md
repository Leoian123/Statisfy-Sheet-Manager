# Migrazione a entità: decisioni prese

Le decisioni sono del Master/autore del progetto (24/11/2026) e rispondono alle domande di [ANALISI.md](archivio/ANALISI.md) §6. Sono vincolanti per lo schema e per il codice.
**Regola generale: nessun codice finché lo schema delle tabelle e l'elenco delle domande aperte non sono stati approvati.**

---

## D1 — Incantesimi, miracoli e skill: tre livelli

1. **Definizione base** (catalogo, una sola per tutti).
   - "Dardo Arcano" esiste una volta sola, con id, nome, sfere e meccanica base.
   - Funziona come un'interfaccia: tutti i PG che lo conoscono condividono questa definizione.
   - Se il Master la modifica, la modifica vale per tutti.
2. **Istanza del PG.**
   - Dice "questo PG conosce quella definizione" e contiene solo i dati suoi: grado/ciclo, percentuale, usi.
   - Ha sempre un riferimento obbligatorio per id alla definizione.
   - Non copia mai né il nome né la meccanica.
3. **Particolarità** (variante o specializzazione).
   - Appartiene a un'istanza, non al catalogo.
   - Aggiunge qualcosa alla base: non la sostituisce e non la modifica.
   - Registra il tipo, chi l'ha concessa e a quale grado è nata.

L'abilità effettiva di un PG **si calcola in lettura** (base + particolarità dell'istanza) e non viene mai salvata come copia.

| Tipo | Variante | Specializzazione |
|---|---|---|
| Incantesimo | Sì, la crea il giocatore con l'uso | Al grado X |
| Miracolo | Sì, ma la concede solo il Master (è il dio a donarla) | Al grado X |
| Skill | No: sotto il grado X sono identiche per tutti | Al grado X |

**Invarianti, da far rispettare nel codice e nei test:**
- Due PG con lo stesso incantesimo hanno lo stesso `definition_id`.
- Ogni riferimento (evoluzioni, cooldown, fusioni, trigger, ticket, diario) usa un id, mai il nome. Il nome serve solo a mostrare.
- Una skill sotto il grado X non ha particolarità.
- Una specializzazione richiede grado ≥ X.
- Una variante di miracolo può crearla solo un utente Master.
- Nessuna particolarità può togliere o riscrivere campi della base.

**Migrazione:**
- Le copie attuali in `active_skills` e `skills` diventano istanze collegate a una definizione.
- Gli accorpamenti (es. "Dardo Magico" e "Dardo Arcano") vanno proposti in un **file di mappatura approvato dall'autore**. Nessuna fusione automatica per somiglianza di nome.
- Le differenze fra una copia e la sua base diventano particolarità, da elencare per la revisione.
- Le passive in `evoluzioni[]` diventano specializzazioni dell'istanza.

## D2 — Cicli, passive ed evoluzioni

> **Precisata da D144.** Il Master può anche scrivere direttamente rami, specializzazioni e varianti, senza richiesta.

**Ciclo**
- Ogni istanza (incantesimo, miracolo, skill) sale di grado fino a X. Arrivare a X chiude un ciclo.
- I cicli possono ripetersi: nessun numero massimo.

**Passiva** (vale per tutti e tre i tipi)
- Nasce alla chiusura di un ciclo. Un'istanza può averne N.
- È un bonus sempre attivo, legato all'istanza di quel PG. È **personale** e non sta nel catalogo.
- La definisce il Master in base a come il giocatore ha usato l'abilità durante il ciclo. Non la sceglie il giocatore e non è calcolata.
- È una feature meccanica strutturata, non testo libero. Riusa il modello `Mech` (trigger, condizione, effetto), con ogni riferimento per id. Esempi:
  - "Ogni incantesimo della sfera Vis fa partire un Dardo Arcano di livello 1": il trigger punta alla sfera per id, l'effetto all'abilità per id.
  - "Il primo attacco su un nuovo bersaglio è doppio."
- Miracoli: identico. Il rapporto con il dio è un contesto facoltativo che il Master può considerare, non una formula. Va previsto il campo, non la logica.

**Evoluzione delle skill** (solo skill)
- Alla chiusura del ciclo il giocatore propone la skill successiva e il Master approva: Spada → Spada: Iaido → Spada Iaido: Fulmine.
- È un **albero per PG**. Per aprire un secondo ramo il PG ricomincia il ciclo della skill madre: Spada → Spada: Scherma → …
- Ogni nodo ha `parent_id`, grado e cicli propri, passive proprie.
- La skill base è uguale per tutti; i PG si diversificano nei rami.

**Contratto aperto** (per una futura generazione assistita)
- Passive ed evoluzioni seguono sempre lo stesso percorso: proposta → validazione con lo schema → approvazione del Master → attivazione. Nessuna scrittura diretta.
- Ogni proposta registra:
  - l'autore (`giocatore`, `master`, più avanti `modello`);
  - lo stato (`bozza`, `approvata`, `rifiutata`);
  - la motivazione.
- Serve uno **storico d'uso per istanza** (quando, su chi, insieme a cosa, con che esito), ricavato dallo storico degli scontri. È il materiale su cui il Master, o un modello, costruisce la passiva.
- Lo schema della passiva ha una **versione**, così può cambiare senza rompere quelle già assegnate.

## D3 — Sfere della magia

**Il grado in una sfera resta una skill**, collegata alla sfera per id.

**Modello**
1. **Sfera** (catalogo): l'aspetto della realtà (Vis, Aqua, Ignis…).
   - Ha id, nome, tipo di danno, sfera analoga e sfera opposta.
   - È l'**unica fonte** per tipi di danno ed etichette (`#Vis`).
   - Può avere un testo libero facoltativo sul significato dei gradi, senza modellarlo oltre.
2. **Conoscenza della sfera**: una definizione di skill con il campo `sphere_id`.
   - Ne esiste una per sfera.
   - Rappresenta la teoria: quanto il personaggio comprende quell'aspetto della realtà.

**Grado di un PG in una sfera**
- È il grado della sua istanza di quella skill, cercata per `sphere_id`. Mai per nome e mai cercando "knowledge" nel tipo.
- Come ogni skill, segue le regole di tutte le altre: cicli, passive, evoluzioni.
- Un ramo evoluto eredita lo `sphere_id` della radice.

**Conoscere non è saper lanciare**
- La conoscenza di una sfera è indipendente dalla capacità di lanciare. Un fabbro che ha lavorato il fuoco tutta la vita può avere Ignis più alto di un mago alle prime armi: sa riconoscere e distinguere, non manipolare.
- La capacità di lanciare viene dal possedere incantesimi e dai flag della classe, non dal grado nella sfera.
- Nessuna regola deve dare per scontato "ha la sfera, quindi è un mago".
- Le prove di conoscenza, riconoscimento e analisi usano il grado nella sfera, anche per chi non ha incantesimi.

**Incantesimi come applicazione pratica**
- **Schema:**
  - Tabella di relazione `(incantesimo_id, sfera_id, grado_richiesto)`.
  - `grado_richiesto` è nullable e oggi resta sempre NULL. NULL significa "non stimato", non "zero": nessun controllo.
- **Regole:**
  - Il motore usa la relazione solo per l'appartenenza: etichette, tipi di danno, ricerche per sfera e per intersezione di sfere.
  - Le etichette e i tipi di danno di un incantesimo **si derivano dalle sue sfere**, non si scrivono a mano.
  - Niente stime, formule o valori predefiniti per `grado_richiesto`, e i form della Forgia non lo chiedono.
  - "Questo PG può comprendere questo incantesimo?" passa da un'unica funzione. Oggi restituisce sempre vero quando il grado è NULL.
  - Gli incantesimi sono definizioni di catalogo: il motore verifica i requisiti, non compone mai effetti a partire dalle sfere.

**Migrazione**
- Le skill che rappresentano una sfera si collegano alla definizione giusta tramite il **file di mappatura** ("Acqua" → Aqua).
- "Acqua: Flusso" e "Mens — Sesto Senso" vanno proposti come **rami evoluti** della skill di sfera, non come sfere nuove.
- "Gravità" non è nel catalogo: va segnalata, non indovinata.
- `spheres: ["Vis"]` sugli incantesimi diventa righe della tabella di relazione, con `grado_richiesto` NULL.
- **Test:** dopo la migrazione Eric non deve più risultare a grado 0 nelle sue sfere.

**Aperto:** se una skill ha rami evoluti, qual è il grado del PG? → vedi domanda aperta A1.

## D4 — Status

**Niente status liberi.** Ogni status è una definizione del catalogo, creata deliberatamente. Ciò che un portatore ha addosso è un'istanza di quella definizione.

Lo status è un'entità del mondo, come una malattia: più veicoli diversi possono trasmetterla. Prende l'idea del componente ECS (dato piccolo e componibile, comportamento nel motore), non l'architettura: niente librerie ECS e nessuna riscrittura di Character o degli oggetti.

**Tre forme**
1. **Definizione** (catalogo, nel DB): id, nome, descrizione, categoria facoltativa (es. `forma`), flag di comportamento, `parent_id` facoltativo, durata suggerita facoltativa.
2. **Applicazione** (dentro un veicolo): un unico oggetto valore validato con Pydantic, `{status_id, durata?, stack?, probabilita?}`. Ha la stessa forma in incantesimi, skill, armi, rivestimenti e passive.
3. **Istanza** (sul portatore):
   - ha un proprio id ed è collegata alla definizione (`status_id`) e al portatore (PG, PNG o creatura);
   - i suoi dati sono propri e modificabili: durata, stack, origine;
   - modificarla non tocca mai la definizione né le altre istanze.

**Creazione**
- Uno status si crea solo nel suo editor di catalogo, con un atto deliberato del Master. *(Precisata da D356: il Master lo crea anche dall'editor delle meccaniche, abbozzo con nome e polarità.)*
- Gli altri editor (incantesimi, oggetti…) possono solo scegliere uno status esistente: niente testo libero e niente creazione al volo. *(Precisata da D356.)*
- **Test:** non può esistere un "veleno" dentro un incantesimo che non sia lo status Veleno del catalogo.

**Derivazione**
- "Veleno forte" deriva da "Veleno" (`parent_id`). Eredita i flag del genitore, può aggiungerne o rafforzarne i valori e salva solo le differenze.
- Per il motore un derivato è anche il suo genitore. Il controllo risale la catena dei `parent_id` in un'unica funzione.
- Creare un derivato è l'unico modo corretto per avere una variante. Non si altera l'applicazione dentro l'incantesimo.

**Veicolo facoltativo**
- Uno status può arrivare da un veicolo (incantesimo, skill, arma, rivestimento) oppure dal Master direttamente, in qualunque momento, dentro o fuori da uno scontro.
- L'origine è un dato facoltativo (`origine_tipo`, `origine_id`). Nell'applicazione diretta vale `origine_tipo = master`. *(Rappresentazione: scelta tecnica 11, la voce che l'ha causato oppure vuota per il Master.)*
- Nessun controllo deve richiedere che un'istanza abbia un'origine.
- Anche nell'applicazione diretta lo status si sceglie dal catalogo.

**Durata e persistenza** — *le durate in turni sono superate da D15: le durate si salvano in secondi e scalano in ogni contesto.*
- La durata è un numero di turni oppure perenne (resta finché qualcuno non la rimuove).
- La decide chi applica; la definizione può solo suggerire un valore predefinito.
- Le istanze sono salvate **sul portatore**, non nello stato dello scontro: restano anche fuori dai combattimenti.
- I turni scorrono solo durante uno scontro.

**Operazioni**
- Le sole vie di scrittura sono tre: **applica**, **rimuovi**, **modifica** (allunga, accorcia, rendi perenne, cambia gli stack).
- Il Master può eseguirle tutte, su qualsiasi portatore.

**Tutto il resto è incapsulamento**
- Scadenze, cure, immunità e trasformazioni sono funzioni scritte sopra le tre operazioni, senza campi nuovi nello schema. Se una regola sembra richiedere una modifica al modello: fermarsi e chiedere.
- Cure e immunità seguono la derivazione, con un'unica funzione e senza eccezioni modellate.
- Trasformazioni (Bagnato + Gelo → Congelato): prima va verificato come funziona oggi `diventa` e proposta una soluzione → vedi domanda aperta A3.

**Comportamento dai flag**
- Ogni controllo per nome del motore ("Invisibile", "Salvavita", "Legame", "Spine", "Rivelato", prefisso "Forma: ") diventa un flag o una categoria.
- Si parte solo dai flag che sostituiscono questi controlli.
- Gli effetti numerici stanno in una `Mech`, non in campi ad hoc.

**Transizione**
- I campi della `Mech` (`status`, `costi.status`, `diventa`) restano dove sono; cambia solo il contenuto, da nome a id.
- Le API accettano ancora il nome e lo risolvono in id in **un unico punto**. Nel motore circolano solo id.

**Migrazione**
- `STATUS` di `status_catalog.py` diventa il seed del catalogo.
- Gli status liberi trovati nei dati vanno **elencati**. Per ciascuno l'autore decide se è uno status esistente, un derivato, uno nuovo oppure va tolto.
- I nomi che differiscono per maiuscole o grafia vanno nel file di mappatura, non fusi in automatico.
- **Gli scontri vanno chiusi prima della migrazione**: lo storico resta un'istantanea.

Lo status **non** è l'etichetta `#Vis`: le etichette derivano dalle sfere, gli status sono condizioni su un portatore.

## D5 — Database

**SQLite + Alembic. Postgres è rimandato e fuori da questa migrazione.**

**Impostazione**
- Alembic con `render_as_batch=True`.
- Una convenzione di nomi per i vincoli sulla `MetaData`.
- `PRAGMA foreign_keys=ON` su ogni connessione, tramite un listener sull'engine e con un test.
- Una revisione iniziale che fotografa lo schema attuale; i database esistenti si marcano con `alembic stamp`.
- `ensure_columns` e `create_all` all'avvio vengono **rimossi**: lo schema cambia solo tramite revisioni.

**Ogni migrazione**
- Una revisione per entità, in tre tempi:
  1. **espandi**: tabelle nuove accanto ai JSON;
  2. **trasforma**: riempi le tabelle nuove dai dati esistenti;
  3. **contrai**: togli le colonne vecchie, in una revisione successiva e solo dopo conferma.
- La trasformazione usa tabelle definite dentro la revisione, mai i modelli dell'app. Deve essere idempotente e partire dalla logica di `seed.migrate()`.
- Durante la ricostruzione di una tabella le foreign key sono disattivate. Alla fine `PRAGMA foreign_key_check` deve risultare vuoto, altrimenti la migrazione fallisce.

**Sicurezza dei dati**
- Prima di ogni migrazione si fa una copia datata di `statisfy.db`.
- Ogni revisione va provata su una copia del DB reale, non solo sul seed.
- Il verificatore di integrità deve passare prima e dopo.

**Vincoli**
- `test_security.py` vieta l'SQL grezzo: si usano le operazioni di Alembic e SQLAlchemy Core. Un'eventuale eccezione vale solo per la cartella delle migrazioni e va proposta.
- Niente funzioni specifiche di SQLite nel codice applicativo.

## D6 — Classi, razze e ogni contenuto del mondo: catalogo aperto

**Il mondo si scopre, non si progetta. Lo decide sempre il Master.**

**Esistenza delle voci**
- Non esiste un elenco chiuso di classi, razze, skill o titoli. Una voce nasce quando il Master la nomina per la prima volta, e da quel momento vale come se fosse sempre esistita.
- Il sistema non chiede mai di definire qualcosa in anticipo per poter giocare. Funziona come una wiki: un link a una pagina che non c'è crea un abbozzo.

**Definizione minima**
- Bastano id e nome. Un campo vuoto significa "non ancora definito", non "nessun effetto".
- Il motore funziona con definizioni incomplete e ignora ciò che manca senza dare errori.
- Il Master ha una vista delle voci abbozzate: è un promemoria, non un blocco.

**Creazione nel flusso di gioco**
- Il Master crea una voce con un solo gesto, nel punto in cui gli serve. Esempio: scrive "Monaco" nella classe di un PG, la voce viene creata e assegnata.
- Prima di creare, il campo cerca fra le voci esistenti e i loro alias.
- Solo il Master crea; i giocatori scelgono o propongono.
- Una proposta di un giocatore resta in attesa finché il Master la approva, la collega a una voce esistente o la rifiuta.

**Retroattività**
- Tutto punta per id, quindi completare una definizione vale subito per chi la possiede.
- Distinzione:
  - **tratti**: derivano dalla definizione e si calcolano in lettura (bonus di razza, flag di classe), quindi sono retroattivi;
  - **dotazioni**: si ricevono una volta all'acquisizione (abilità ed equipaggiamento iniziali) e non si riassegnano in automatico.

**Alias**
- Una definizione ha un nome e un elenco di alias ("Umano", "Umana", "Umani"; "Dragonide", "Dragonborn") con un solo id.
- Gli alias servono alla ricerca, non al motore.

**Niente elenchi nel codice**
- `rules.CLASSES`, `RACE_TEMPLATES`, `RACES_KNOWN` e i preset YAML diventano dati iniziali, non l'autorità su cosa esiste.
- Niente Literal o enum per questi contenuti in `schemas.py` e `types.ts`: il frontend li legge dalle API.
- Il comportamento viene da flag facoltativi sulla definizione, mai da controlli come `"chieric" in classe`.
- Restano chiusi solo i vocabolari da cui dipende il motore: risorse, slot e le quattro statistiche di sistema.

**Statistiche**
- **Quattro chiuse**: STR, DEX, VIT, INT.
  - Sono marcate `di_sistema`: esistono su ogni PG, non si possono eliminare e il codice non è modificabile.
  - I codici si prendono dai dati attuali, senza rinominarli.
  - Sono le uniche a cui il motore può riferirsi direttamente.
- **Tutte le altre sono emergenti**: catalogo aperto, id e nome bastano.
  - Un PG ha solo quelle che gli sono state assegnate: l'assenza è normale.
  - Nome e codice sono modificabili.
- **Formule derivate**
  - Restano funzioni Python e possono leggere direttamente solo le quattro chiuse.
  - Una statistica emergente si cerca per id o per flag con un'unica funzione, che restituisce "assente" quando il PG non ce l'ha. La formula gestisce l'assenza senza errori.
  - `char_fede` usa un flag. La regex con l'elenco dei codici va eliminata.
- **Riferimenti**: bonus dei titoli, requisiti e bonus degli oggetti, effetti di status e famigli puntano alla statistica per id.

**Migrazione**
- Le voci fuori catalogo ("Faro della Civiltà", "Domatore", "Monaco") vanno **elencate**; l'autore decide se sono nuove, alias o da correggere.
- Le varianti di una razza vanno nel file di mappatura come alias.
- `Character.classe` e `profile.razza` diventano id solo dopo la decisione. Finché una voce è in attesa, il dato originale resta intatto e leggibile.

**Prima di implementare:** elencare tutte le formule derivate e i punti del motore che usano statistiche diverse dalle quattro chiuse (FIN, AUT, FED, KI…). Per ciascuno l'autore decide se diventa un flag, una dipendenza facoltativa o va rimosso → [INVENTARI.md](INVENTARI.md).

## D7 — Import Excel: rimosso

- **Rimosso e non riscritto.** Si eliminano la rotta, il codice di importazione e i componenti frontend che lo usano.
- I test che dipendono dai `.xlsx` reali vanno **elencati prima di toccarli**, perché alcuni potrebbero verificare anche altro → [INVENTARI.md](INVENTARI.md).
- Nessuna funzione sostituisce più per intero le liste di un PG. Il PATCH completo del Master è l'unico punto con questo rischio e va corretto perché conservi gli id.

## D8 — Grado X che chiude un ciclo

**Per definizione.** Ogni definizione di catalogo ha il suo X, con un valore predefinito.

## D9 — Statistiche emergenti, risorse, Fede, modificatori e titoli

Le decisioni riga per riga sono in [INVENTARI.md](INVENTARI.md) §0–§3 e valgono come queste. In sintesi:

- **Risorse.** HP, MP e SP sono di sistema: esistono su ogni PG e non si eliminano, ma la formula del massimo è configurabile. KI e ogni risorsa futura sono voci di catalogo che il Master crea e assegna. Nessun elenco fisso di risorse nel codice.
- **Formule come dato.** Massimi e rigenerazioni hanno la forma "base + termini (statistica per id × moltiplicatore)". Sono validate e mai interpretate come stringhe. Un termine su una statistica assente vale zero.
- **Correzione a D6.** Restano chiusi solo gli slot, le quattro statistiche di sistema e le tre risorse di sistema.
- **Fede.** È una statistica emergente con flag `fede`. Si possiede, non si spende. Non è un costo né un requisito: determina la potenza del miracolo (D16).
- **Fortuna.** È una statistica emergente con flag `fortuna`. Bonus Fortuna `LCK / 100`, Evasione `(DEX + LCK) / 20` con la Fortuna e `DEX / 20` senza.
- **Modificatori sulle derivate.** Titoli, passive e status possono modificare il valore di una derivata, anche il suo divisore. Non ci sono tetti né normalizzazioni.
- **Titoli.** Un titolo può concedere passive e attive per id. Sono tratti: chi perde il titolo le perde. Un titolo `unico` ha un solo possessore.
- **"Re dei Giochi"** è un titolo unico. La passiva porta il Bonus Fortuna a `LCK / 50`. L'attiva "All In" è uno status su se stessi di 10 turni che porta il divisore a 1 e sostituisce quello della passiva. Alla scadenza il Master riceve un avviso.
- **Statistiche emergenti** (FIN, AUT, CHA, WIS, SHA, LCK, KI, Fede): nessun trattamento speciale nel codice. La Forgia propone le quattro di sistema più tutte quelle del catalogo.
- **Import Excel.** I test sostitutivi si scrivono prima di eliminare quelli vecchi. I due `.xlsx` reali si cancellano.

---

## D10 — Grado con rami evoluti (risposta ad A1)

**Non esiste "il grado" unico.** Esistono due letture distinte, e chi chiama deve dire quale gli serve. La regola vale per le sfere e per ogni skill (Spada e i suoi rami).

1. **Grado complessivo (ampiezza).**
   - È la somma del grado della radice e dei gradi di tutti i rami, a qualsiasi profondità. Esempi: Aqua X con due specializzazioni a VI → 22; Spada III con trenta specializzazioni a II → 63.
   - Può superare X senza limite. Misura quanto si è studiata la disciplina, non quanto la si padroneggia.
   - Non è mai un criterio automatico di accesso a qualcosa.
2. **Paradigma scelto all'uso.**
   - Quando usa un incantesimo o una skill, il giocatore sceglie con quale nodo dell'albero lo esegue: la radice ("Vis") o una specializzazione ("Vis: Fisica quantica"). Il grado usato è quello del nodo scelto.
   - Più nodi (specializzazione e sotto-specializzazione) si combinano solo se ciascuno è a grado X; in quel caso i gradi si sommano.
   - La scelta si registra con l'azione (tiro, uso dell'abilità), per id dei nodi.

**Padronanza.** Un nodo è padroneggiato quando è a grado X. È l'unica condizione usata dalle regole (combinare nodi, chiudere un ciclo).

**Nessuna soglia decide da sola.** Il sistema calcola e mostra questi numeri; non concede né vieta nulla in base a essi. Giudica il Master. `grado_richiesto` resta NULL e "può comprendere questo incantesimo?" risponde sempre vero.

**Nel codice.** Tre funzioni separate: grado complessivo di una radice, grado di un nodo, verifica di padronanza. Prima di implementare vanno elencati tutti i punti che chiamano `sphere_grade`, con la lettura proposta per ciascuno: decide l'autore → [SCHEMA.md](SCHEMA.md) §7.

## D11 — X predefinito (risposta ad A2)

X è il numero romano: **10**.

## D12 — Combinazioni fra status (risposta ad A3)

**Le combinazioni sono proposte, gestite dal sistema delle richieste. Il sistema le riconosce e le suggerisce; non le applica mai da solo.**

- **Regole**: dati di catalogo creati dal Master, `(status_a_id, status_b_id, risultato_id)`. L'ordine non conta; il risultato è uno status del catalogo. Una regola vale anche per i derivati (stessa funzione che risale i `parent_id`). L'elenco parte vuoto.
- **Flusso**:
  - quando a un portatore si applica uno status che con uno già presente corrisponde a una regola, si crea una richiesta `combinazione_status`, chiunque abbia applicato lo status;
  - lo status si applica subito: la trasformazione è un passo successivo e non blocca mai lo scontro;
  - il Master vede la proposta ("Bagnato + Gelo → Congelato"); se le combinazioni possibili sono più di una, le vede tutte e ne sceglie al massimo una;
  - accettare esegue la trasformazione con le operazioni di base (rimuovi i due, applica il risultato); rifiutare chiude la richiesta e non succede altro.
- **Cosa non cambia**: il Master può sempre ottenere lo stesso effetto a mano; le abilità che consumano uno status restano costi della `Mech`; la soglia sullo stesso status (3 Gelo → Congelato) resta automatica. Nessun campo nuovo su definizione o istanza dello status, solo la tabella delle regole.

## D13 — Principio: proposta e decisione

**Oggi lo strumento è un assistente da tavolo: propone, e decide il Master. In futuro il decisore potrebbe essere un modello, un programma separato con le sue rotte. Il cambio non deve richiedere di riscrivere nulla.**

- **Il sistema delle richieste (`Ticket`) è il canale unico** per tutto ciò che attende una decisione: combinazioni fra status, passive ed evoluzioni di fine ciclo, voci di catalogo proposte dai giocatori. Niente meccanismi paralleli. È l'interfaccia stabile fra il gioco e chi decide.
- **Ogni richiesta garantisce**:
  - un tipo esplicito da un elenco chiuso (`combinazione_status`, `evoluzione`, `passiva`, `voce_catalogo`, `miracolo` (D16), `class_up` (D18)…). Con D32 `passiva` coincide con `specializzazione`;
  - un contenuto strutturato e validato per tipo, con ogni riferimento per id (oggi `meta.skill` contiene un nome: va corretto);
  - tutto il contesto per decidere senza guardare lo schermo: chi, cosa, su quale portatore, quali alternative;
  - uno stato (in attesa, accettata, rifiutata) e un esito strutturato: la decisione e chi l'ha presa. Il decisore può anche **accettare modificata** la proposta (D16);
  - risolvere la richiesta è l'unica via per applicarne l'effetto.
- **Vincoli**: una richiesta non blocca mai il gioco; nessuna logica di conferma nei componenti del frontend (la finestra del Master è un client di queste rotte); nessuna autenticazione, rotta o integrazione per un modello ora: basta il contratto.

## D14 — Ordine di rilascio (risposta ad A4)

- **Un'entità alla volta, seguendo le dipendenze.** Non si implementa mai qualcosa che non ha già ciò di cui ha bisogno.
- Unica eccezione: le integrazioni con un modello linguistico verranno in futuro. Per ora esiste solo il contratto, e il programma non deve averne bisogno per funzionare.
- Statisfy Sheet Manager deve gestire il gioco con un Master umano, che abbia o no un agente a disposizione.

## D15 — Tempo e rigenerazione (risposta ad A5)

**Il tempo è una grandezza del sistema, misurata in secondi. Esiste una sola operazione che lo fa avanzare, e tutto ciò che dipende dal tempo reagisce a quella.**

- **Operazione unica**: `avanza_tempo(personaggi, durata, contesto)`.
  - `durata` è in secondi.
  - `contesto` dice cosa fanno i personaggi in quel tempo (combattimento, riposo, studio, meditazione, caccia…).
  - Si applica a un insieme di personaggi, non al mondo: due personaggi possono passare lo stesso tempo in contesti diversi.
  - È l'unico punto del sistema in cui il tempo passa.
- **Chi la chiama**:
  - il motore di combattimento, a fine turno: 6 secondi, contesto `combattimento`. La durata del turno è una costante definita in un solo punto;
  - il Master fuori dal combattimento, scegliendo personaggi, durata e contesto.
  - Nessun timer, nessun processo in background, nessun uso dell'ora reale.
- **Contesti**: voci di dati che il Master può creare. Il motore non ne tratta nessuno in modo speciale: `combattimento` è solo il contesto che passa quando chiama l'operazione.
- **Reazioni al tempo**: ogni reazione è una funzione separata, registrata sull'operazione.
  - Ora se ne implementano due: rigenerazione delle risorse; durata degli status (scala e, a zero, lo status scade).
  - Si devono poter aggiungere senza toccare l'operazione, ma non ora: avanzamento delle abilità (farming, studio), scontri ripetuti nei campi di caccia, effetti del riposo.
- **Rigenerazione**:
  - sta nella definizione della risorsa, una regola per contesto: `{contesto, formula, ogni: secondi}`;
  - seed di KI: `VIT / 30` ogni 6 s in `combattimento`; `VIT / 15` ogni 60 s in `fuori`; `VIT / 5` ogni 60 s in `meditazione`;
  - senza una regola per il contesto in corso la risorsa non si rigenera;
  - la rigenerazione non supera mai il massimo.
- **Durate**:
  - ogni durata si salva in secondi; in combattimento si mostra in turni (secondi / 6);
  - **sostituisce D4**: uno status a tempo scala ogni volta che per il suo portatore passa del tempo, in qualsiasi contesto. "Perenne" resta com'era.

## D16 — Miracoli e Fede (risposta ad A6)

> **Completata da D137.** Il dio è una fonte: concede a chi gli è devoto.

**Un miracolo è strutturalmente un incantesimo, con due differenze: lo concede il dio, e la sua potenza dipende dalla Fede di chi lo invoca. La Fede non è un costo e non è un requisito.**

- **Uguale agli incantesimi**: definizione di catalogo, istanza del personaggio, cicli fino a X, passive definite dal Master, stessa `Mech`. La definizione punta al dio per id.
- **Differenza 1: chi lo concede.**
  - Una definizione di miracolo o una sua variante entra nel catalogo solo per decisione del Master.
  - I giocatori possono proporre un miracolo (preghiera, studio teologico, qualunque via il narrato permetta) con una richiesta di tipo `miracolo`. Il wizard della Forgia resta disponibile ai giocatori, ma produce una richiesta, non una definizione.
  - La richiesta contiene la bozza, il dio per id e la motivazione narrativa del giocatore.
  - Il decisore può accettarla, rifiutarla o **accettarla modificata** (è il dio a confezionare il miracolo). Questo terzo esito vale per **tutti** i tipi di richiesta.
  - Se il sistema non sa valutare se una via narrativa è legittima, non ci prova: giudica il decisore.
- **Differenza 2: potenza = `a + b × Fede`.**
  - `a` è ciò che il miracolo fa senza Fede; `b` quanto aggiunge ogni punto di Fede.
  - Si decidono alla creazione e appartengono alla definizione. Nessun valore predefinito né preset. "Standardizzato" (a alto, b basso) o "speciale" (a basso, b alto) sono conseguenze dei valori, non categorie nel codice.
  - Senza Fede la potenza è `a`. Nessun tetto. La Fede si legge dalla statistica con flag `fede`.
  - Gli incantesimi non hanno questa scala.
  - Seed, un solo miracolo: Cura, `a = 50`, `b = 0,1`.
- **Valori provvisori, da tarare giocando.**
  - Il Master li modifica dall'editor del miracolo, con effetto immediato su chi lo possiede, senza migrazioni né rilasci.
  - L'editor mostra un'anteprima della potenza per alcuni valori di Fede (0, 100, 500, 1000).
  - I test verificano la formula con valori definiti nel test, non i numeri del seed: Fede assente → `a`; Fede 0 → `a`; Fede 1000 con `a = 50`, `b = 0,1` → 150.
- **Cosa sparisce**: "FEDE 30" come costo nel modello della Forgia; FEDE da ogni elenco di risorse e costi. Il costo di un miracolo si imposta alla creazione (una risorsa qualsiasi o nessuna); il modello predefinito non ha costo. Si aggiunge `miracolo` ai tipi di richiesta.
- **Favore del dio**: contesto facoltativo che il decisore considera, **non entra nella formula**. Il dio si raggiunge per id.
- **Prima di implementare**: mostrare come `char_fede` è usata oggi e proporre a quale valore della `Mech` corrisponde la potenza, anche per un miracolo con più effetti numerici → [SCHEMA.md](SCHEMA.md) §9.

## D17 — Precedenza fra modificatori (risposta ad A7)

> **Rivista da D113.** Per l'origine di un modificatore non si dice più «attiva» o «passiva», parole che si confondono
> con i tipi di abilità: si dice **effetto in corso** (una riga di uno status) ed **effetto permanente** (una riga di
> un'abilità passiva o della lista di statistiche di una fonte). Lo decide ciò che porta la riga: la colonna
> `modificatore.fonte` non c'è più (revisione `0037`). Fra due `imposta` prevale l'effetto in corso; fra due dello
> stesso tipo vince l'ultimo attivato. I test qui sotto restano veri con le parole nuove (scelte 2520–2523).

**Ogni modificatore ha un tipo (`imposta` o `aumenta`) e una fonte (`passiva` o `attiva`).**

- `imposta` fissa un valore o un parametro della formula (per esempio il divisore del Bonus Fortuna) e sovrascrive la base. `aumenta` aggiunge un bonus percentuale.
- Fonte `passiva`: effetti sempre attivi (passive di titoli, passive dei cicli). Fonte `attiva`: effetti in corso con una durata (status, abilità attive).
- **Ordine di calcolo**:
  1. valore base dalla formula;
  2. se c'è almeno un `imposta`, il suo valore sostituisce la base. Un attivo prevale su un passivo; fra due della stessa fonte vince l'ultimo attivato;
  3. tutte le percentuali `aumenta`, passive e attive, si **sommano** e si applicano una sola volta al valore del passo 2 (+20% e +30% danno +50%).
- Un `imposta` non annulla i bonus percentuali: è il punto di partenza su cui si applicano.
- Tipo e fonte sono dati del modificatore; nessun caso speciale per nome. Ogni modificatore attivo registra il momento di attivazione.
- Un'unica funzione per tutte le derivate. `explain` elenca i modificatori applicati e quelli scartati, con il motivo. Nessun tetto.
- **Test** (LCK 1500, base `LCK / 100`):
  - nessun modificatore → 15;
  - passiva "Re dei Giochi" (`imposta` divisore 50) → 30;
  - più "All In" (`imposta` divisore 1, attivo) → 1500, con la passiva scartata;
  - "All In" scade → 30;
  - passiva più due status +20% e +30% → 45;
  - "All In" più un +50% → 2250;
  - due status attivi che impostano il divisore a 1 e poi a 10 → vince il secondo: 150.

## D18 — Talenti, classi, concessioni e rarità (risposta ad A8)

**Un talento è un'entità di catalogo a sé (definizione più istanza). Ora si migra solo l'esistente e si prepara lo schema. Punti talento, mercato, evoluzione e class up sono sviluppo futuro: vanno previsti nel contratto, non implementati.**

### Da fare adesso
- **Talenti**:
  - definizione nel catalogo aperto: id, nome, descrizione, rarità facoltativa;
  - istanza sul personaggio: punta alla definizione e registra la rarità a cui il personaggio lo possiede;
  - i talenti esistenti (Corax, Kelvin, Deniel) non si convertono in automatico: si elencano e decide l'autore. Casi noti: "Ispeziona" è sia skill sia talento; "Underdog" è sia titolo sia talento; "Re dei Giochi" diventa un titolo;
  - non si deduce nulla dal nome ("Finesse I" non implica un grado);
  - gli effetti restano testo descrittivo; nessun riconoscimento per nome nel motore.
- **Classi (solo schema)**:
  - la definizione ha `parent_id` e rarità facoltativi: stesso schema ad albero di skill e status;
  - il personaggio non ha una stringa "classe" ma un elenco di classi acquisite, ciascuna per id con il livello a cui l'ha ottenuta; la classe attuale è l'ultima.
- **Concessioni**: il meccanismo dei titoli che concedono abilità va costruito in modo generico. Una concessione è `{tipo di entità, id, parametri}` e distingue il tratto (vale finché si possiede la fonte) dalla dotazione (ricevuta una volta). I talenti useranno la stessa struttura: niente secondo meccanismo.
- **Rarità**: scala chiusa e ordinata a otto livelli (Comune, Non comune, Raro, Epico, Unico, Leggendario, Mitico, Divino), con chiave stabile distinta dal nome mostrato. Confronto con `RARITY_SCALE` → [SCHEMA.md](SCHEMA.md) §10.
- **Da non fare adesso**: punti talento, mercato, assegnazione per livello, class up, libri abilità, effetti meccanici dei talenti.

### Il modello a cui tendere (solo contratto)
- **Cos'è un talento**: un contenitore finito e raro di concessioni, anche lo strumento con cui il Master prepara e concede oggetti, classi, razze e abilità degne di nota. Esempi:
  - Comune: "Scudo" sblocca l'incantesimo Scudo; "Wealthy" dà 500 corone;
  - Non comune: "Berserker Rage" (abilità attiva); bonus all'apprendimento degli incantesimi elementali;
  - Raro: "Schermidore" sblocca Spada al grado 3;
  - Epico: "Bevisangue", 1,5% di vita sul danno fisico;
  - Unico: "Memoria Eidetica";
  - Leggendario: "Saggio", discendenza da un personaggio noto;
  - Mitico: accesso alle classi Mitiche, immunità di una stirpe, "Lingua di Verità";
  - Divino: non dovrebbe esistere; è ciò che il Master concede quando qualcosa è fuori dal mondo.
- **La rarità è una condizione, non una valuta**:
  - un punto talento ha una rarità e si spende solo per un talento o un'evoluzione della stessa identica rarità;
  - nessun cambio, conversione o somma fra rarità; niente saldo numerico unico. Sono punti distinti, ciascuno con rarità e origine (livello, libro abilità, concessione del Master);
  - un punto si può conservare e spendere più avanti, anche per un cambio di classe.
- **Evoluzione di un talento**: sale di rarità spendendo un punto della rarità successiva; la definizione elenca cosa concede a ogni rarità. Esempio, "Scudo" sblocca l'incantesimo Scudo al grado: Comune 1, Non comune 3, Raro 6, Epico 9, Unico 15, Leggendario 30, Mitico 60, Divino 100. Per questo l'istanza registra già la rarità posseduta.
- **Mercato**:
  - non è uguale per tutti: un talento diventa disponibile a un personaggio quando ne sblocca le condizioni, narrative e valutate dal decisore. Nel modello è un'offerta resa disponibile a quel personaggio, per id;
  - un punto ha due usi, entrambi alla sua esatta rarità: un talento nuovo fra quelli disponibili, o l'evoluzione di uno posseduto;
  - se nessuna strada è aperta il punto resta in attesa. Nessun rimborso, conversione o alternativa automatica.
- **Livelli e punti**: livelli da 1 senza massimo. Punti per livello (scala attuale):

  | Livello | Rarità | Livello | Rarità |
  |---|---|---|---|
  | Libro Abilità | Comune | 40 | Non comune |
  | 5 | Comune | 45 | Comune |
  | 10 | Comune | 50 | Epico |
  | 15 | Non comune | 55 | Non comune |
  | 20 | Comune | 60 | Raro |
  | 25 | Raro | 65 | Raro |
  | 30 | Comune | 70 | Comune |
  | 35 | Non comune | 75 | Non comune |

  - Al livello 100: Unico, che il Master può alzare.
  - La scala è incompleta di proposito: 80–95 e oltre il 100 non sono definiti, e oltre il 100 non ripete i primi cento. Non si estrapola: un livello senza voce non dà punti.
  - È una tabella di dati, una riga per livello, senza formula.
- **Class up**:
  - ogni 100 livelli (100, 200, 300…): per la classe equivale a portare una skill a X;
  - il personaggio sceglie una specializzazione della propria classe (un Guerriero al 100: Berserker, Cavaliere, Spadaccino). È una classe figlia di rarità superiore, che eredita i tratti della madre e ne aggiunge;
  - in quelle soglie il Master concede anche punti talento eccezionali, da Unico in su; alcune classi possono fare eccezione;
  - non è automatico: alla soglia si crea una richiesta `class_up`, risolta dal decisore;
  - il cambio verso un altro albero è un'aggiunta all'elenco delle classi acquisite.
- **Il vantaggio è una conseguenza**: chi cambia classe prima del 100, o conserva il punto giusto, parte da una classe Non comune e sale da lì. Lo scarto di potenza deve emergere dal modello; nessuna regola lo produce o lo limita.
- **Libri abilità**: oggetti che danno un punto talento. Sono ricompense molto più rare della loro rarità nominale (un libro Comune vale come ricompensa Epica). Leggendari, Mitici e Divini sono eventi di campagna.

## D19 — Creature (risposta ad A9)

Per il momento si crea il **contratto delle creature come entità**: definizione nel catalogo (il bestiario) e istanza, così che anche una creatura sia un portatore di status come PG e PNG. Il contratto è lo schema ([SCHEMA.md](SCHEMA.md) §4.6b); l'uso nello scontro arriva quando lo si implementa.

## D20 — Rami condivisi (risposta ad A10)

Una sola definizione: "Spada: Iaido" è una voce di catalogo che deriva da Spada. Gli alberi restano personali tramite l'istanza, e le passive restano dell'istanza.

## D21 — Colonna `titoli` delle statistiche (risposta ad A11)

**La verità del dato sta nelle entità.** Le schede verranno rigenerate: la colonna `titoli` non si ricostruisce né si riconcilia. Il contributo dei titoli si calcola dai titoli posseduti; se un valore di oggi non torna, vale quello calcolato.

## D22 — Storico d'uso (risposta ad A12)

Parte vuoto dalla migrazione. Gli scontri passati restano consultabili come istantanee ma non alimentano le passive.

## D23 — SQL nelle migrazioni (risposta ad A13)

Eccezione unica a "niente SQL grezzo": istruzioni **PRAGMA** (attivare le FK, `foreign_key_check`), solo nella cartella delle migrazioni e nel listener delle FK. `test_security.py` la verifica; qualunque altro SQL grezzo resta vietato.

## D24 — Stati delle richieste di decisione (risposta ad A14)

Si riusano gli stati esistenti: in attesa = `aperta` o `in_esame`; accettata e accettata modificata = `risolta`, distinte dall'esito strutturato; rifiutata = `respinta`. `ritirata` vale solo per le richieste scritte da un giocatore, non per quelle del sistema.

## D25 — Bonus fissi (risposta ad A15)

Terzo tipo di modificatore, **`somma`**. Ordine di calcolo, che completa D17: base → `imposta` → `+ somma` dei bonus fissi → `× (1 + Σ aumenta)`. Un solo meccanismo per titoli, oggetti, passive e status.

## D26 — Valori di seed (risposta ad A16) e regola per le domande

- La rigenerazione degli HP **non è una decisione di schema, è un dato di seed**: `VIT / 10` ogni 60 s, nel contesto in cui vale oggi. Il Master la corregge dall'editor.
- "Nessuna rigenerazione in combattimento o in meditazione" non si decide né si scrive: è l'assenza di una regola per quel contesto.
- I contesti sono voci di dati aperte, non un elenco chiuso. Ogni elenco fisso nello schema (enum, Literal, costanti) va segnalato.
- **Regola generale**: se la risposta è un valore che il Master può cambiare dopo dall'interfaccia, non si chiede. Si usa il valore attuale, si annota come **seed provvisorio** e si va avanti. Si chiede solo ciò che cambia lo schema o il comportamento del motore.

## D27 — Potenza dei miracoli nella meccanica (risposta ad A17)

- Una coppia `a`, `b` per miracolo. Ogni effetto numerico può usare la base `potenza` con una percentuale; gli effetti che non la usano hanno un valore fisso.
- Nessun `moltMag` né altri moltiplicatori generici di chi lancia.
- Restano i modificatori di D17/D25: passive dell'istanza del miracolo, status e titoli possono agire sulla potenza con `imposta`, `somma` e `aumenta`.
- Il favore del dio esce dalla formula e non si calcola. Può essere espresso solo come modificatore `aumenta` sulla potenza, applicato dal decisore.
- I modificatori del bersaglio (resistenze, difese) si applicano come per ogni altro effetto.
- La base `potenza` è ammessa solo nei miracoli.
- **Conversione dei miracoli esistenti, senza cambiarne l'effetto**:
  - valore principale `V` → `a = V`, `b = V / 100`, effetto al 100% (riproduce il vecchio `× (1 + Fede / 100)`);
  - ogni altro valore numerico `Vi` → percentuale `Vi / V`;
  - durate e conteggi non si convertono: restano fissi. I casi in cui oggi la Fede scala qualcosa che non è danno o cura sono in [SCHEMA.md](SCHEMA.md) §9.

## D28 — Formule con il massimo di una risorsa (risposta ad A19)

Un termine di formula può riferirsi al massimo di una risorsa invece che a una statistica (MP = MP max × 15 / 100). La formula del massimo di una risorsa non può riferirsi al proprio massimo né creare riferimenti circolari fra risorse: questi casi si rifiutano con un errore chiaro.

## D29 — Chi rigenera (risposta ad A20)

Ogni portatore che possiede la risorsa: PG, PNG e creature. Cambia rispetto a oggi, dove MP e SP si rigenerano solo per i PG.

## D30 — Soglie sul grado delle sfere (risposta ad A21)

- Si tolgono il blocco al Grado I e l'opzione "forza": si può possedere un incantesimo senza conoscerne la sfera.
- La Forgia mostra il grado e il confronto con il livello di lancio, solo come informazione.
- **L'overcast resta automatico.** Non è un permesso, è una conseguenza: non rientra in "nessuna soglia decide da sola".
  - Si calcola **al momento del lancio**, sul grado del nodo scelto come paradigma, non all'assegnazione.
  - Il Master può toglierlo o modificarlo a mano dopo il lancio.
- **Grado VII per gli incantesimi combinati (A23)**: non è più un requisito. Si può lanciare un incantesimo combinato anche sotto il Grado VII in una sfera: conta come overcast, come per ogni incantesimo.

## D31 — Come si pongono le domande

- Si chiedono solo le **regole del gioco**: ciò che cambia quello che succede al tavolo, o che richiede di sapere come funziona il mondo.
- Le **scelte di costruzione** le prende chi implementa: quando il gioco fa già una cosa e si tratta solo di rappresentarla, si adotta l'opzione consigliata, purché il comportamento attuale resti identico. Ognuna si annota in una riga in "Scelte tecniche" qui sotto, in linguaggio non tecnico.
- Nel dubbio si chiede, descrivendo cosa cambierebbe al tavolo, non nello schema.
- I valori che il Master può cambiare dall'interfaccia non si chiedono: sono seed provvisori (D26).

## D32 — La passiva di fine ciclo è la specializzazione

Le particolarità sono due:
- **variante**: cambia come il personaggio usa la sua versione dell'abilità, prima della chiusura del ciclo (incantesimi: il giocatore con l'uso; miracoli: solo il Master; skill: nessuna);
- **specializzazione**: il bonus sempre attivo assegnato dal Master alla chiusura di un ciclo. È la "passiva" di D2.

Il ramo evoluto ("Spada: Iaido") non è una particolarità: è un nodo nuovo dell'albero.

## D33 — Le specializzazioni agiscono con i modificatori

Una specializzazione può agire su statistiche, derivate, risorse e potenza con le regole di D17 e D25, passando dalla stessa funzione unica di tutti gli altri modificatori. Fonte `passiva`.

## D34 — Nomi uguali fra tipi di abilità diversi

Un miracolo e un incantesimo con lo stesso nome devono poter coesistere. L'unicità del nome vale dentro lo stesso tipo di abilità. Il dio non conta: due miracoli di dei diversi non possono avere lo stesso nome.

## D35 — Nei primi passi del rilascio

- Il PATCH completo del Master deve conservare gli id.
- La visibilità delle quest non deve dipendere dal nome del PG cercato in un testo (`journal.py:216`).

## D36 — «Gravità» è Spatium

La skill di sfera «Gravità» di Eric è Spatium, scritta male. Al passo 7 si collega alla conoscenza della sfera Spatium.

## D37 — Statistica e risorsa KI vanno insieme

L'una senza l'altra non ha senso. Quando il Master assegna la statistica KI assegna anche la risorsa KI, e viceversa; togliendone una si toglie anche l'altra. Vale per ogni risorsa che segue una statistica.

## D38 — Rigenerazione esatta, arrotondata solo a schermo

- Si calcola sul tempo trascorso, non a scatti: il risultato non dipende da come il tempo viene diviso (60 minuti in una volta = un minuto per 60 volte).
- Il valore della risorsa si conserva esatto, con i decimali; si arrotonda solo nella visualizzazione.
- La stessa regola vale a fine turno negli scontri: un solo modo di calcolare.
- Test con VIT 4. Ogni numero che cambia rispetto a oggi va elencato in «Cosa cambia al tavolo».

## D39 — Il tempo consuma effetti e ricariche, e gli effetti agiscono

Quando il Master fa passare il tempo, ricariche e durate scalano e gli effetti per turno agiscono per il tempo trascorso (danni o cure a ogni turno), fino alla scadenza. Con D52 gli effetti della plancia diventano status.

## D40 — Sfere: niente analoga e opposta

Le colonne `analoga_id` e `opposta_id` di `sfera` si tolgono.

## D41 — Tipi di danno (corregge D3)

> **Precisata da D200.** In un miracolo i tipi ammessi sono quelli di sistema, le sfere, il dominio del dio e il suo ramo.

**La sfera non è l'unica fonte dei tipi di danno.** Un tipo di danno è sempre un riferimento per id all'entità da cui nasce, oppure uno dei tre tipi di sistema. Non esiste un elenco libero di nomi.

| Origine | Esempi | Da dove viene |
|---|---|---|
| Sistema | fisico, magico, puro | vocabolario chiuso del motore |
| Sfera | le dieci sfere | la sfera (D3) |
| Dominio divino | Luce, Ombra | il dominio del dio che concede il miracolo |
| Status | Veleno | lo status che infligge il danno |

- **Dominio divino**: è il contraltare divino della sfera, l'aspetto della realtà che appartiene a una divinità invece che alla magia. Luce e Ombra sono domini, non sfere. Il tipo di danno di un miracolo deriva dal dominio, non si scrive a mano.
- **Danno di status**: Veleno non è un tipo di danno a sé, è il danno inflitto dallo status Veleno e ne porta l'identità. Vale la derivazione: il danno di «Veleno forte» è anche danno da Veleno. Chi è immune allo status Veleno è immune al suo danno.
- **Resistenze e debolezze** puntano al tipo di danno con lo stesso riferimento: sfera, dominio, status o tipo di sistema.
- Verificato il 24/11/2026: nessuna meccanica fa oggi danno Luce o Ombra diretto; l'unico Veleno è il modello della Forgia che applica lo status Veleno; nessuna abilità salvata li usa.

## D42 — «Bagnato» è uno status nuovo

Status negativo del catalogo, senza meccanica propria. È quello della regola d'esempio «Bagnato + Gelo → Congelato».

## D43 — Le cariche sono risorse emergenti, non status

- Un contatore che si accumula e si spende è una risorsa del catalogo, creata dal Master con il suo significato (es. «Furia»). Non esiste una risorsa generica «Carica».
- Il massimo è la formula della risorsa, anche un numero fisso. Si accumula con gli effetti che ripristinano una risorsa e si spende come costo, sempre per id.
- Può non avere rigenerazione; una rigenerazione può essere negativa (cariche che si disperdono). Una risorsa non scende mai sotto zero.
- Campo facoltativo di sola presentazione: barra oppure contatore a tacche.
- «Carica» non entra nel catalogo degli status. Il modello 47 della Forgia («costo alternativo») diventa un costo in una risorsa scelta dal catalogo; i test che usano «Carica» si riscrivono su una risorsa di prova. `costi.status` resta per pagare consumando gli stack di uno status addosso.
- Azzerare le cariche a fine scontro o farle decadere sono regole costruite sulle operazioni di base, senza campi nuovi.

## D44 — Grafie diverse dello stesso status

«veleno» scritto minuscolo è il Veleno del catalogo: i nomi scritti da ora in poi si confrontano ignorando maiuscole, accenti e spazi doppi.

## D45 — Durata del risultato di una combinazione

La durata suggerita dello status risultante, altrimenti un turno; il Master la cambia accettando con modifiche.

## D46 — Una sola forma per volta

Una trasformazione toglie ogni status di categoria `forma`, comunque sia arrivato.

## D47 — Durate suggerite proposte

Gli status di partenza ricevono durate suggerite proposte da chi implementa (seed provvisorio, D26), modificabili dall'editor.

## D48 — Danno e cura a turno anche fuori dagli scontri

> **Estesa da D198.** Anche l'effetto a turno di una passiva agisce per il tempo trascorso.

Veleno, Bruciatura, Sanguinamento e Rigenerazione agiscono per il tempo trascorso, fino alla scadenza (3 turni rimasti = 3 scatti).

## D49 — Gli status di controllo restano dopo lo scontro

Stordito, Sonno, Congelato, Silenzio, Provocato… restano addosso; il Master fa passare il tempo o li toglie a mano.

## D50 — Morte e rinascita

- Alla morte il portatore perde gli status che ha addosso, tranne quelli con il flag `persiste_alla_morte` (maledizioni e simili), che lo decide chi definisce lo status. Il flag si eredita per derivazione. Vale per benefici e dannosi: lo Scudo sparisce come il Veleno.
- È una funzione costruita sulle operazioni di base (`rimuovi` per ogni status senza il flag). Il Master può sempre correggere a mano.
- «Nuovo scontro» non tocca gli status: vivono sul portatore e scadono con il tempo.
- **Penalità**: il malus «−10% a tutte le statistiche per 1 ora» e il bonus «+50% EXP per 30 minuti», oggi solo testo, diventano due status del catalogo applicati dopo la pulizia (non ai livelli protetti). Agiscono sui numeri quando arrivano i modificatori (passo 8).

## D51 — Legame e Provocato finiscono con lo scontro

Hanno senso solo fra i due combattenti che li hanno creati: alla chiusura dello scontro si tolgono.

## D52 — Un solo elenco di status

- Le abilità usate fuori dallo scontro applicano status sul portatore con la stessa operazione `applica` degli scontri. L'elenco separato degli «effetti» della plancia sparisce.
- Uno status applicato dalla plancia vale anche nello scontro successivo, se non è scaduto. Le durate sono in secondi; fuori dallo scontro scalano solo quando il Master fa avanzare il tempo.
- All'avvio di uno scontro il Master vede gli status già presenti sui partecipanti, con la durata residua. Solo informazione: nessuna rimozione automatica.
- «Aggiungi effetto» a mano diventa «Applica status»: si sceglie dal catalogo, con intensità e durata (un'emorragia diventa Sanguinamento con valore 3, un assorbimento diventa Scudo). Se manca, il Master lo crea nel catalogo.
- Verificato il 24/11/2026: nei dati reali nessuna plancia ha effetti, quindi non c'è niente da convertire.

## D53 — Status nascosti

Quando il Master applica uno status sceglie se il giocatore lo vede. Lo status agisce comunque.
- **Visione** (D354): è un caso del pezzo unico «chi ha visione su cosa, e perché».

## D54 — Le risorse si mostrano per difetto

Con i valori esatti (D38) una barra arrotonda verso il basso: 99,6 si mostra 99. Quello che si vede è sempre quello che si può spendere; il costo resta confrontato con il valore esatto.

## D55 — Chi tocca gli status

- `applica`, `rimuovi` e `modifica` usate a mano, senza un veicolo, sono **solo del Master**, per qualsiasi portatore. Il giocatore vede gli status del proprio PG ma dalla plancia non li aggiunge, non li toglie e non li cambia.
- Un giocatore agisce sugli status **solo attraverso le proprie abilità**: usando una skill o un incantesimo può applicarli al proprio PG o ad altri portatori (PG, PNG, creature), dentro e fuori dagli scontri. Fa solo ciò che la meccanica prevede: status, durata e status rimossi sono quelli scritti nella `Mech`, non scelti al momento.
- L'istanza registra l'origine: l'abilità usata e chi l'ha usata.
- Il permesso si verifica nelle rotte del server, non solo nascondendo i pulsanti. Un giocatore usa solo le abilità che il suo PG possiede. Un test verifica che un giocatore che chiama direttamente le operazioni sugli status riceve un rifiuto.

## D56 — Il riposo del gruppo fa passare il tempo

1. Chiama `avanza_tempo` per i personaggi del gruppo, nel contesto `riposo`, per la durata del riposo: ne derivano senza altro codice la rigenerazione (con le regole di quel contesto, come dati) e lo scorrere delle durate degli status, che scadono se arrivano a zero.
2. Poi rimuove gli status la cui definizione ha il flag `rimosso_dal_riposo` (es. Fatica). Il flag si eredita per derivazione.
- Non toglie gli altri status: un PG avvelenato resta avvelenato, a meno che il Veleno non scada durante il riposo. Nessun elenco di status «curati dal riposo» nel codice: decide il flag.
- La durata del riposo la indica il Master; il valore proposto è un seed provvisorio. È una funzione costruita sul tempo e su `rimuovi`, nessun campo nuovo sulle istanze.

## D57 — Morire di nuovo con le penalità di morte addosso

Si sommano: due morti in un'ora danno −20%.

## D58 — Il bonus EXP della morte si rinnova

Lo «Slancio di rinascita» non si somma: chi muore di nuovo mentre ce l'ha addosso lo tiene una volta sola (+50%) e torna alla durata piena. Si sommano solo il malus (D57).

## D59 — Le abilità di oggi non si convertono

I dati dei personaggi verranno azzerati quando il programma sarà ospitato su un server. Quindi:
- le 139 abilità scritte oggi sulle schede (93 skill e 46 attive o incantesimi, su Kelvin, Eric, Corax, Kyle e Lock) **non si convertono** e non si ricreano: nessuna proposta di conversione, nessun file di mappatura;
- un'abilità che non è nel catalogo nuovo **non si usa**: né in scontro né da «Usa abilità». Quelle vecchie restano al più leggibili sulla scheda finché le colonne non si contraggono;
- vale lo stesso principio per i passi successivi (titoli, talenti, classi, razze): si costruisce il catalogo e l'editor, i dati di oggi non si trasformano.

## D60 — Le categorie delle skill sono un elenco del catalogo

La categoria di una skill («Generale», «Lingua», «Craft»…) diventa un'entità del catalogo, con un elenco curato dal Master (i doppioni come «Combat» e «Marziale» si accorpano). Serve a raggruppare e filtrare; non ha effetti sulle regole.

## D61 — «Cura» è un miracolo di Luxor

Il miracolo di partenza «Cura» (D16: 50 senza Fede, più 0,1 per punto di Fede) lo concede **Luxor**. Il dominio, e quindi il tipo di danno, viene da lui. Risponde alla domanda 1 del passo 7a.

## D62 — Chiuso un ciclo, l'abilità resta a X; si riapprende con una nuova istanza

> **Superata in parte da D100.** Resta che il ciclo non riporta indietro e che si riapprende con una nuova istanza.
> Cambia «Il grado di un'abilità con più istanze»: le istanze padroneggiate si fondono in un solo nodo (X + X = XX), e il
> grado è quello del nodo padroneggiato, o dell'istanza più alta se non c'è. La somma delle istanze a X non vale più.

Risponde alla domanda 1 del passo 7b. Vale per ogni abilità: skill, conoscenze di sfera, incantesimi e miracoli, senza distinzioni per tipo.

**Il ciclo non riporta indietro.**
- Alla chiusura del ciclo il nodo resta al grado X, padroneggiato per sempre. Il ritorno al grado I e allo 0% si toglie.
- Il grado di un'istanza non scende mai per effetto di un ciclo.

**Riapprendere.**
- Per aprire un nuovo ciclo il giocatore sceglie di tornare ai fondamentali: nasce una **nuova istanza** della stessa abilità, al grado iniziale. L'istanza di prima resta a X con ciò che ha prodotto.
- Un personaggio può quindi avere più istanze della stessa abilità: il vincolo di unicità su portatore e abilità si toglie.
- La nuova istanza non ha una destinazione decisa in anticipo: ramo e passiva nascono alla sua chiusura, dallo storico d'uso di quella sola istanza. Ogni istanza ha la sua passiva.
- È permesso senza limiti né penalità.

**Il grado di un'abilità con più istanze.**
- Si sommano i gradi delle istanze a X. Se nessuna è a X vale la più alta. I rami non entrano in questo calcolo.
- Il grado complessivo usa questo valore per l'abilità di base e poi aggiunge i rami.

| Istanze possedute | Grado di Spada all'uso |
|---|---|
| Spada IV, Spada III | IV |
| Spada X, Spada: Iaido II, Spada V | X |
| Spada X, Spada: Iaido V, Spada X | 20 |

Vale anche per gli incantesimi: due Dardo Arcano a X valgono Dardo Arcano 20.

## D63 — Il grado nella sfera è una base delle formule, non una regola del motore

Risponde alla domanda 1 del passo 7c.
- Il grado del nodo scelto nella sfera diventa una **base disponibile per le formule numeriche della meccanica**, accanto a quelle che ci sono (valore fisso, grado dell'istanza…).
- Chi progetta l'incantesimo decide se usarla e quanto: un effetto può avere un danno fisso oppure un danno che cresce con il grado nella sfera.
- Nessun effetto implicito: se la formula non cita il grado del nodo, il nodo scelto non tocca la potenza. Continua a servire per l'overcast.
- Il valore letto è quello del paradigma scelto al lancio: il grado del nodo, oppure la somma dei nodi combinati se ciascuno è a X.
- In un incantesimo con più sfere, la formula indica a quale sfera si riferisce (per id).
- Gli incantesimi che esistono non cambiano: le loro formule non citano questa base.

## D64 — Una specializzazione vale anche come la disciplina da cui deriva

Risponde alla domanda 2 del passo 7c. La regola che conta è l'ereditarietà fra i nodi; quale nodo è già scelto quando si apre la scelta è un dettaglio d'interfaccia.

**Sostituibilità.**
- Una specializzazione è anche la disciplina da cui deriva: «Vis: Fisica quantica» è Vis.
- Dove un incantesimo o un'azione richiede un nodo, valgono quel nodo e ogni suo discendente. Un incantesimo di Vis si lancia con Vis o con una qualsiasi specializzazione di Vis.
- Non vale il contrario: ciò che richiede una specializzazione non si esegue con la sola disciplina madre.
- È la stessa funzione che risale i genitori già prevista per gli status derivati.

**Che cosa decide il nodo scelto.**
- Il grado usato, le passive applicate e il nodo su cui si registra l'uso.
- Con una specializzazione si applicano le sue passive, se ne ha; con la radice solo quelle della radice.

**Scelta proposta all'apertura.** Resta quella di oggi: il ramo se l'abilità usata è un ramo, la radice della sfera per un incantesimo. Il giocatore la cambia sempre fra i nodi validi.

## D65 — A un tiro si allegano abilità di alberi diversi

Risponde alla domanda 3 del passo 7c. Resta com'è: «Atletica» e «Spada» sullo stesso tiro vanno bene. Due nodi dello **stesso** albero si allegano insieme solo se ciascuno è padroneggiato. Il vincolo «un solo albero» di SCHEMA vale per i nodi di una stessa abilità, non per il tiro intero.

## D66 — L'uso non fa crescere un'abilità

> **Estesa da D139.** La richiesta di specializzazione si apre anche quando un'istanza arriva a X con un insight o una salita.

Risponde alla domanda 4 del passo 7c. Usare un'abilità ne conta le volte e basta: percentuale e grado li cambia il Master. La richiesta di specializzazione si apre quando il Master porta l'abilità al grado X.

## D67 — Il grado di un miracolo moltiplica la sua potenza

Risponde alla domanda 1 del passo 7d. Corregge D16 e D27 su questo punto: il grado del miracolo non è uno dei moltiplicatori di chi invoca che vengono tolti.
- `potenza = (1 + c × (grado − 1)) × (a + b × Fede)`.
- `c` è un terzo coefficiente di ogni miracolo, accanto ad `a` e `b`. L'editor propone 1 (grado I → ×1, grado X → ×10). Con `c = 0` il grado non conta.
- Il grado è quello dell'istanza usata, con la somma delle istanze padroneggiate di D62.
- «Cura» parte da `a = 50`, `b = 0,1`, `c = 1`: valori provvisori (D26).
- L'anteprima dell'editor mostra la potenza anche per grado, oltre che per Fede.
- Test con valori scritti nel test: grado I e Fede 0 → `a`; grado X, Fede 1.000, `a = 50`, `b = 0,1`, `c = 1` → 1.500.

## D68 — Il Bestiario propone livello e rarità all'incontro

Risponde alla domanda dell'editor del catalogo. Quando aggiungi una creatura a un incontro, il livello di base e la rarità della specie arrivano già scritti nella riga; li puoi cambiare e valgono per quell'esemplare.

## D69 — Il tetto del 75% su critico e blocco lo cambia solo un talento

Risponde alla domanda 1 del passo 8.

> **Rivista da D116.** Il tetto resta un parametro della derivata, e lo cambia solo una riga che punta a quel parametro.
> Non c'è più alcun controllo sulla fonte: un'abilità che modifica il tetto vale allo stesso modo chiunque la conceda
> (talento, titolo, classe, status, specializzazione…). Riservarlo ai talenti è un'indicazione di design del Master,
> non una regola del codice. L'editor avvisa «questa abilità supera un limite del gioco»; non blocca (scelte 2533–2535).

**Regola.**
- Critico e blocco hanno un tetto del 75%, applicato come ultimo passo del calcolo, dopo status, specializzazioni, oggetti e ogni altro modificatore. Nessun modificatore sul valore lo supera: ciò che eccede si perde.

**Eccezione.**
- Il tetto è un parametro della derivata (`tetto`, predefinito 75), come il divisore del Bonus Fortuna.
- Solo un modificatore che punta a quel parametro lo cambia: può alzarlo o toglierlo.
- Un modificatore sul parametro `tetto` è ammesso solo se la sua fonte è un **talento**. Ogni altra fonte (titolo, status, passiva, oggetto, classe, razza) è rifiutata.
- Al parametro valgono le regole di D17: `imposta` e `aumenta`, con le stesse precedenze.

**Ambito.**
- Solo critico e blocco. Le altre derivate restano senza tetto (D9, D17), per esempio il Bonus Fortuna.
- La spiegazione mostra quando il tetto ha tagliato il valore e, se il tetto è cambiato, quale talento lo ha cambiato.

**Nota.** Per D18 i talenti hanno effetti descrittivi; questo è il primo caso in cui un talento porta un modificatore. Il passo 10 lo permette già (scelta 802); qui si usa solo per il tetto, senza attivare il resto del sistema dei talenti.

**Test.** Critico 90% senza talento → 75%. Critico 90% con un talento che porta il tetto a 100 → 90%. Uno status che prova a cambiare il tetto → rifiutato.

## D70 — Un massimo che scende porta giù il valore; i punti persi non tornano

Risponde alla domanda 2 del passo 8.
- Quando un massimo scende sotto il valore attuale, il valore scende al nuovo massimo. Vale per ogni causa (status, oggetti, qualsiasi modificatore): una sola regola.
- Quando il massimo risale, il valore attuale non cambia: i punti persi tornano solo con cure e rigenerazione.
- Il programma non tiene memoria dei punti persi.
- Il danno inflitto da uno status è danno vero: togliere lo status non lo restituisce.
- Se uno status deve restituire qualcosa quando finisce, o una cura deve ridare vita, è un effetto scritto nella meccanica di quello status o di quell'abilità, non una regola generale.

## D71 — Il +50% EXP della morte si somma al Bonus EXP

Risponde alla domanda 3 del passo 8. Lo «Slancio di rinascita» aggiunge 50 punti percentuali al Bonus EXP: con INT 200 il Bonus EXP passa da 10% a 60%. Resta com'è.

## D72 — La debolezza della morte abbassa tutte le statistiche

Risponde alla domanda 4 del passo 8. «Tutte le statistiche» sono tutte quelle del catalogo: anche Fede, Fortuna, KI e Carisma. Resta com'è.

## D73 — «All In» si ricarica in un giorno; le ricariche possono durare mesi o anni

Risponde alla domanda 1 del passo 9.
- L'attiva «All In» ha una ricarica di **un giorno** di tempo di gioco. Senza costo.
- In generale la ricarica di un'abilità può essere molto lunga, anche mesi o anni: il programma deve poterla scrivere e contare sul tempo di gioco (D15), non solo in turni di scontro.

## D74 — «All In» si può dissolvere

Risponde alla domanda 2 del passo 9. Resta com'è: un «Dissolvi» lo toglie prima dei 10 turni. L'avviso al Master arriva alla scadenza.

## D75 — I talenti li crea il Master dall'editor

Risponde alla domanda 1 del passo 10. Il catalogo dei talenti parte vuoto e resta senza seed: il Master li crea uno per uno da Mondo → Catalogo → Talenti. I talenti scritti oggi sulle schede non si convertono (D59).

## D76 — Un talento si riceve alla rarità della sua definizione, mai sotto

Risponde alla domanda 2 del passo 10.
- La rarità della definizione è la rarità **minima** a cui il talento esiste e si acquista: un personaggio lo riceve lì.
- Da lì può salire con l'evoluzione, mai scendere sotto.
- Il Master può darlo direttamente a una rarità superiore e cambiarla dopo, sempre non sotto quella della definizione.
- Se la definizione non ha rarità (voce abbozzata), il Master la indica quando lo assegna.

## D77 — Un talento di rarità Unico non ha limite di possessori

Risponde alla domanda 3 del passo 10. «Unico» per un talento è solo una rarità: lo possono avere quanti personaggi vuoi. Il vincolo di un solo possessore vale solo per i titoli segnati «unico».

## D78 — Le abilità iniziali delle classi le crea il Master

Risponde alla domanda 1 del passo 11. «Attacco Possente», «Dardo Magico», «Colpo Furtivo» e «Cura Minore» non entrano nel seed. Il Master le crea in Mondo → Abilità e le aggiunge alla classe in «Che cosa concede», «una volta». Finché non lo fa le classi non concedono nulla.

## D79 — Contano tutte le classi acquisite

Risponde alla domanda 2 del passo 11. Chi cambia classe tiene bonus e abilità di ogni classe acquisita, con le loro madri, ognuna una volta. Resta com'è. **Precisata da D80**: contano le concessioni non vincolate; quelle vincolate valgono solo per la classe attuale.

## D80 — Una fonte dà solo ciò che concede, e ogni concessione è vincolata o no

> **Precisata da D135 e D136.** Una concessione aggiunta alla fonte vale per tutti i suoi possessori; un'abilità vincolata
> non si toglie a mano lasciando la fonte.
>
> **Precisata da D172.** Per le concessioni di un oggetto l'editor propone «vincolata».

Risponde alla domanda 3 del passo 11 («no, solo i tratti») e precisa D79.

**Che cosa dà una classe.**
- Acquisendo una classe si riceve solo ciò che quella classe concede: i suoi tratti e le sue dotazioni.
- Non si riceve nulla del percorso che di solito porta a quella classe: né le dotazioni della madre, né abilità, gradi o conoscenze che «un membro tipico» avrebbe. Non si compensa in automatico: l'assenza dei fondamentali per chi salta la madre è voluta.
- Una specializzazione eredita i **tratti** della madre, perché fanno parte di ciò che è. Le **dotazioni** della madre no.

**Nessuna conoscenza implicita.** Una classe non comporta abilità o conoscenze che non conceda esplicitamente. Chi diventa «Discendente di Brombran, arcimago» non capisce per questo la magia: se la classe non la concede, la impara da zero. Nessuna regola deduce abilità, sfere o gradi dalla classe.

**Che cosa sono i tratti.**
- Un tratto di classe non è un concetto a sé: è un'abilità passiva o attiva concessa dalla classe. Un bonus di classe è una passiva che porta un modificatore.
- «Tratto» e «dotazione» dicono solo come arriva la cosa: legata alla definizione della fonte (e quindi aggiornata con essa) oppure consegnata una volta.

**Vincolata o non vincolata.** Ogni concessione è segnata, quando la si crea, come vincolata alla fonte oppure no.
- **Vincolata**: vale solo finché il personaggio ha quella fonte. Esempio: i doni di un demone al suo vicario.
- **Non vincolata**: una volta ottenuta resta, anche se la fonte se ne va. Esempio: ciò che un guerriero ha imparato.
- Lo decide chi crea o modifica la fonte, per ogni concessione: non è una regola del motore.
- Predefinito: **non vincolata**. Una concessione è vincolata solo se lo si dichiara. Le concessioni che esistono diventano tutte non vincolate, tranne le abilità di «Re dei Giochi», che sono vincolate al titolo.

**Che cosa vuol dire «avere la classe».**
- Una concessione vincolata di una classe vale finché la classe **attuale** del personaggio è quella classe o una sua specializzazione: un Berserker è ancora un Guerriero e tiene i tratti vincolati del Guerriero.
- Passando a una classe di un altro albero, le concessioni vincolate della classe lasciata smettono di valere. Non si cancellano: si calcolano in lettura, e tornano se il personaggio torna a quella classe.

**Che cosa resta sempre.**
- Abilità, gradi, cicli e passive che il personaggio ha sviluppato, e le dotazioni già ricevute. Un cambio di classe non le toglie e non le azzera.
- Le classi acquisite restano nell'elenco: dicono che cosa il personaggio è stato.
- Il Master può dare o togliere a mano qualsiasi cosa.

**Ambito.** Lo stesso campo «vincolata» vale per ogni fonte che concede qualcosa: classi, titoli, razze, talenti. È un campo sulla concessione; nessun'altra modifica allo schema.

## D81 — Cambiare razza non toglie le dotazioni; il progresso su un'abilità concessa resta al personaggio

Risponde alla domanda 4 del passo 11.

**Regola.**
- Come per le classi: una dotazione ricevuta è del personaggio e un cambio di razza non la toglie.
- Le concessioni vincolate della razza lasciata smettono di valere (D80). Non si cancellano: si calcolano in lettura.
- Nessuna rimozione automatica. Il Master toglie a mano ciò che non ha più senso.

**Indicazione per chi crea una razza.**
- Ciò che è natura della razza (caratteristiche fisiche, immunità di stirpe) va dichiarato come concessione **vincolata**.
- Ciò che è bagaglio di chi è cresciuto in quella razza (una lingua, un'abilità appresa) va come dotazione, e resta.
- Il predefinito è «non vincolata»: per le razze va segnato esplicitamente ciò che dipende dal corpo.

**Il progresso maturato su un'abilità concessa.** Quando una concessione vincolata finisce, il personaggio perde l'accesso che gli dava, ma tiene il progresso che ha maturato da sé.
- Una fonte temporanea o vincolata (uno status, una classe, un titolo, una razza) può dare accesso a un'abilità.
- Usandola, il personaggio matura un progresso proprio, che appartiene a lui e non alla concessione.
- Quando la fonte cessa: se non ha maturato nulla, l'abilità sparisce; se ha maturato anche solo l'1%, gli resta un'istanza propria a quel progresso, e nient'altro.

**Come si realizza.**
- Livello concesso e progresso personale sono due dati distinti. Il progresso personale parte da zero e si registra su un'istanza del personaggio, creata al primo avanzamento.
- Finché la concessione vale, l'abilità si usa al livello concesso. Lo storico d'uso si registra sull'istanza personale.
- Alla fine della concessione non si cancella nulla: l'istanza personale resta com'è.

**Ambito.** Vale per ogni fonte, compresi gli status: uno status può concedere un'abilità per la sua durata. Lo status entra fra le fonti ammesse delle concessioni.

**Istanza al primo uso** (precisazione dell'autore).
- Al primo uso di un'abilità concessa nasce l'istanza personale del personaggio, allo 0%. Da lì raccoglie lo storico d'uso.
- Il progresso maturato è ciò che il Master alza su quell'istanza (percentuale e grado). L'uso da solo non fa crescere nulla (D66).
- Il confine è netto: il livello concesso è della fonte, l'istanza personale è del personaggio. Finché la concessione vale, l'abilità si usa al livello concesso.
- Alla fine della concessione: se l'istanza personale ha almeno l'1% resta, con il suo storico; se è ancora allo 0% si toglie insieme al suo storico.

## D82 — Una fonte non porta modificatori diretti: un bonus è una passiva concessa

Precisa D80 (dubbio sulla risposta alla domanda 3 del passo 11).

> **Rivista da D113.** Su un punto: titolo, talento, classe e razza possono dare **bonus fissi alle statistiche** come
> lista propria, «Statistiche che dà» (statistica per id, valore, vincolata o no), senza passare da un'abilità passiva
> (tabella `fonte_statistica`, revisione `0038`, scelte 2540–2559). Tutto ciò che ha una condizione, un innesco o
> modifica qualcosa che non è una statistica resta un'abilità passiva concessa; ogni altro modificatore diretto su una
> fonte resta vietato. Lo status non è più fra le fonti che concedono soltanto: agisce in proprio, con i suoi
> modificatori e i suoi comportamenti, e può anche concedere abilità (D113 §1).

**Un solo meccanismo.**
- Una fonte (classe, razza, titolo, talento, status) non porta modificatori diretti. Tutto ciò che dà è una concessione di un'entità del catalogo.
- Un bonus è un'abilità passiva che porta il modificatore, concessa dalla fonte. Ha un id e un nome come ogni altra abilità.
- Ogni concessione, di qualunque tipo, è vincolata oppure no; predefinito non vincolata. Non ci sono categorie di concessioni con regole diverse.

**Perché.** Ogni bonus che un personaggio riceve dev'essere tracciabile: identificabile, elencato sotto la fonte che lo dà, spiegato nella spiegazione del numero con il suo nome. Nessun dato deve richiedere interpretazione per sapere che cosa rappresenta.

**Migrazione.**
- I modificatori diretti che esistono su classi, razze, titoli e talenti diventano passive concesse. I nomi generati vanno proposti all'autore, che li rivede.
- I modificatori restano agganciati solo a ciò che agisce: abilità passive e status.

**Comodità.** Nell'editor di una fonte, scrivere un bonus semplice («+5 Forza») può creare la passiva e la concessione in un solo gesto. È un'agevolazione dell'interfaccia: nel modello esiste solo la passiva.

**Tratto e dotazione.** L'autore chiede di tenere un solo campo se «tratto/dotazione» coincide con «vincolata/non vincolata». La risposta è nella scelta tecnica 1000.

## D83 — Le fonti non hanno flag: «Incantatore» è una passiva concessa

Risponde alla domanda 1 di «Dopo D61–D82». La domanda cade: le classi non hanno flag.

> **Rivista da D113.** La regola generale ha un'eccezione: classi, razze, titoli e talenti possono dare bonus fissi
> alle statistiche come lista propria (vedi D82). I flag restano fuori dalle fonti: «Incantatore» resta una passiva
> concessa.
- «Incantatore» non è un flag della classe: è un'abilità passiva del catalogo, che la classe concede come ogni altra cosa.
- Il flag che serve al motore sta sulla passiva. Il motore chiede «il personaggio possiede un'abilità con il flag `incantatore`?», non «la sua classe ha il flag?».
- Se resta dopo un cambio di classe lo decide la concessione, vincolata o no, come per tutto il resto.
- **Regola generale**: classi, razze, titoli e talenti non portano né flag né modificatori propri. Concedono entità. Flag e modificatori stanno solo su ciò che agisce: abilità e status.
- Migrazione: il flag `incantatore` che oggi sta sulle classi diventa la concessione della passiva «Incantatore» da parte di quelle classi.
- **Chiarimento: `scelta_creazione` resta sulla classe.** È un'impostazione del catalogo, non un effetto sul personaggio: non sta fra i flag di comportamento ma è una proprietà della definizione, come la rarità. Criterio generale: se un dato descrive come la voce si mostra o si propone nel catalogo, resta sulla voce; se descrive che cosa succede a chi la possiede, è una concessione.

## D84 — Usando un nodo valgono anche le passive dei suoi antenati

> **Rivista da D428 (05/12).** Il grado: un nodo non padroneggiato usa il grado dell'antenato padroneggiato più
> alto (Vis a X + «Vis: Fisica quantica» al II → X, non II); si somma solo quando anche il nodo è al X. Le passive
> degli antenati valgono come prima.

Risponde alla domanda 2 (parte B) di «Dopo D61–D82». Precisa D64.

> **Rivista da D112.** Non è più una regola a parte. Un'abilità passiva dice da sé quando vale, con la sua condizione
> d'uso: «usando Vis o un suo discendente» è vera anche usando «Vis: Fisica quantica». Una passiva senza condizione
> d'uso vale sempre. Il test qui sotto resta vero, con la passiva che dice «usando Vis».

- Usando un nodo si applicano le sue passive e quelle di tutti i suoi antenati, lungo l'intera catena.
- Non si applicano le passive dei rami fratelli né dei discendenti.
- Se il personaggio ha più istanze padroneggiate di una disciplina antenata, valgono le passive di tutte.
- L'uso si registra solo sul nodo scelto: gli antenati non ricevono storico.
- Combinare due nodi a X resta una cosa distinta: aggiunge la somma dei gradi.
- Conflitti fra passive: regole di D17.
- Test: «Vis» a X con una passiva, «Vis: Fisica quantica» al grado II senza passive. Lanciando con la specializzazione vale la passiva di Vis e il grado usato è II.

## D85 — Un mese di gioco ha 30 giorni, un anno 365

Risponde alla domanda 3 (parte B) di «Dopo D61–D82». Resta com'è: servono a contare le ricariche scritte in mesi o anni (D73).

## D86 — La ricarica è dell'abilità, non dell'istanza

Risponde alla domanda 4 (parte B) di «Dopo D61–D82».

**Regola.**
- Tutte le istanze della stessa abilità che un personaggio possiede condividono una sola ricarica. Usarne una mette in ricarica l'abilità, qualunque istanza si scelga dopo.
- Vale per ogni contatore legato all'uso: ricarica, usi, cariche.
- Riapprendere un'abilità non aumenta mai quante volte si può usare.

**Eccezione.**
- Il numero di usi disponibili per ricarica è un parametro dell'abilità, predefinito 1.
- Lo cambia solo qualcosa che lo dichiara: una passiva (anche concessa da un talento, D82) o uno status. Si applica con le regole dei modificatori (D17).
- Nessun caso speciale nel codice: senza un modificatore il valore è 1.

**Test.** Due istanze di Dardo Arcano: dopo un lancio nessuna delle due si usa fino alla fine della ricarica. Con una passiva che porta gli usi a 2: due lanci, poi ricarica.

## D87 — Attive e passive concesse non lasciano progresso

Risponde alla domanda 1 (parte D81) di «Dopo D61–D82». Resta com'è.
- Il progresso maturato (D81) riguarda solo le abilità che crescono: incantesimi, miracoli e skill.
- Attive e passive concesse non hanno grado né percentuale: non c'è un'istanza personale da tenere.
- Se restano dipende solo dalla concessione: vincolata → persa la fonte, l'abilità sparisce con i suoi usi e le sue ricariche; non vincolata → resta.
- «All In» è vincolata al titolo «Re dei Giochi»: chi perde il titolo la perde, senza residui.

## D88 — Nessuna ricompensa va sprecata: una concessione più bassa diventa insight

Risponde alla domanda 2 (parte D81) di «Dopo D61–D82». Precisa D81 e fa un'eccezione a D66.

**Principio.**
- Un giocatore non dev'essere mai penalizzato, né perdere qualcosa, perché il programma non sa come applicare ciò che ha ricevuto.
- Quando una concessione non può valere alla lettera (un'abilità già posseduta più in alto, un doppione) se ne converte il valore in qualcosa di utile.
- Se emerge un altro caso in cui una ricompensa andrebbe persa o peggiorerebbe il personaggio: non scartarla e non applicarla comunque, **va segnalato all'autore**.

**Quale grado si usa.**
- Una concessione non abbassa mai un'abilità. Se il personaggio l'ha già più alta per conto suo, usa il proprio grado.
- Se la concessione è più alta, usa il livello concesso finché vale (D81).

**Insight.**
- Ricevere un'abilità che si ha già a un grado superiore è un *insight*: non aggiunge un grado, ma fa avanzare l'istanza personale di una percentuale, ridotta secondo il rapporto fra i gradi.
- L'insight è avanzamento del personaggio: resta anche se la fonte della concessione si perde.

**Scala di conversione.**
- Ogni grado ha un peso: `peso(g) = 1,6 ^ (g − 1)`.
- Avanzamento = valore del grado concesso ÷ peso del grado attuale del personaggio, in percentuale.
- Verifica: grado I ricevuto al grado V → 15%; al grado IX → 2%.
- Il rapporto 1,6 è un seed provvisorio (D26): un dato modificabile, non una costante nel codice. Il calcolo sta in un'unica funzione.

**Chi lo applica.**
- L'insight si applica da solo quando la concessione viene ricevuta. È l'unica eccezione alla regola per cui la percentuale la alza solo il Master (D66).
- Il Master ne riceve notizia e può modificarlo o annullarlo.

**Valore dell'insight** (chiarimento dell'autore, al posto dell'ipotesi della somma dei pesi).
- `avanzamento = peso(G) / peso(grado personale)`, con G il grado concesso. Stesso grado → +100% (un grado); grado più basso → sempre meno di un grado; IV su VI → +39%.
- È lo stesso rapporto di prestito e blocco (D89): una sola funzione, senza casi distinti. Restano i valori di riferimento: I ricevuto al V → 15%; al IX → 2%.

**Ipotesi adottata** (isolata, si corregge in un punto solo).
- Il giocatore può scegliere di usare ciò che riceve per riapprendere l'abilità da zero come nuova istanza (D62). In quel caso non c'è insight.

## D89 — Prestito e blocco: il progresso si matura al grado a cui si agisce

Risponde alla domanda 3 (parte D81) di «Dopo D61–D82». Sostituisce in D81 il progresso che partiva da zero sull'istanza personale e la regola «resta solo se ha almeno l'1%».

**Principio.** Il progresso si matura sempre al grado a cui il personaggio agisce, e si scrive sul suo grado reale con un cambio fra i due. Chi agisce da maestro apprende da maestro; chi è costretto ad agire da novizio apprende da novizio. Prestito e blocco sono lo stesso meccanismo nei due versi.

**Un solo dato reale.**
- L'istanza personale è l'unico dato di progresso. Non c'è un progresso separato «al grado concesso» o «al grado bloccato» da convertire dopo.
- Finché vale un prestito o un blocco, la scheda mostra il grado a cui il personaggio agisce. La barra personale esiste e avanza, ma non si vede.
- Finito il prestito o il blocco, la barra personale torna visibile com'è. Nessuna conversione finale.

**Regola unica del cambio.**
- Ogni avanzamento dato dal Master si applica all'istanza personale moltiplicato per `peso(grado agito) / peso(grado personale attuale)`, con `peso(g) = 1,6 ^ (g − 1)`.
- Il cambio si ricalcola a ogni grado raggiunto: superato un grado, la parte che resta vale secondo il peso del grado dopo.
- Sopra il proprio grado il progresso è amplificato, sotto è ridotto.
- È la stessa funzione dell'insight (D88): una sola funzione per tutti e tre i casi. Il rapporto 1,6 è un seed provvisorio, un dato modificabile.

Valore di 1% maturato, secondo il grado personale:

| Grado personale | Agendo al grado X | Agendo al grado III |
|---|---|---|
| I | 69% | — |
| II | 43% | — |
| III | 27% | 1% |
| IV | 17% | 0,63% |
| V | 10% | 0,39% |
| VI | 7% | 0,24% |
| VII | 4% | 0,15% |
| VIII | 3% | 0,10% |
| IX | 2% | 0,06% |
| X | 1% | 0,04% |

**Prestito (grado concesso sopra il proprio).**
- Il personaggio usa l'abilità al grado concesso finché la concessione vale (D81).
- Se durante il prestito l'istanza personale arriva a X, niente di speciale: resta a X, e finita la concessione il personaggio ha la maestria per conto suo. Da lì chiude il ciclo come chiunque.

**Blocco (grado limitato sotto il proprio).**
- Il Master può limitare un'abilità di un personaggio a un grado più basso del suo; finché il limite vale, la usa a quel grado.
- Il limite è uno **status** applicato dal Master, con la sua durata, che imposta il grado usabile. Non è una concessione: «una concessione non abbassa mai un'abilità» (D88) resta valida.
- L'istanza personale non si tocca: tiene grado, percentuale e cicli. Le passive dell'abilità restano attive durante il blocco.

**Blocco di un'abilità già a X.**
- Sull'abilità stessa non c'è progresso da ridurre; l'effetto può estendersi ai rami che ne discendono, a qualsiasi profondità.
- Lo decide il Master quando applica il malus: nessun effetto, una riduzione a sua scelta, o blocco totale. È un moltiplicatore del progresso dei rami salvato sull'istanza dello status: 1 = nessun effetto, 0 = bloccato. Nessuna formula automatica.
- Se il Master dà progresso a un ramo bloccato, l'avanzamento non produce nulla e il Master viene avvisato.

**Specializzazioni e varianti.**
- Nascono solo sull'istanza personale; sono vietate sulla riga del livello concesso.
- Un livello concesso non chiude cicli: il ciclo si chiude quando l'istanza personale arriva a X.
- Migrazione: se oggi ci sono specializzazioni o varianti agganciate a un livello concesso, vanno elencate all'autore, non spostate in automatico.

**L'istanza nata dal prestito** (chiarimento dell'autore; corregge sopra «la regola dell'1% non serve più»).
- L'istanza personale aperta durante un prestito è un contenitore: se alla fine della concessione è ancora al grado I, 0%, si toglie con il suo storico d'uso. Resta se contiene un qualsiasi progresso dato dal Master.
- Vale solo per le istanze nate dal prestito. Un'abilità che il personaggio aveva già prima non si toglie mai, a qualunque percentuale.

**Test.**
- Prestito: Spada reale II 0%, concessa a X. Dato 5% → III, 72%. Poi dato 1% → III, 99%.
- Blocco: Spada reale VIII 0%, bloccata a III. Dato 10% → VIII, 0,95%. Spada reale V 20%, bloccata a III, dato 50% → V, 39,5%. Per 1% reale al grado VIII agendo al III servono 10,5 punti.
- Rami di un'abilità a X bloccata: Spada reale X bloccata a III, rami rallentati a 0,5. Su «Spada: Iaido» al grado IV, dato 10% → vale 5%. Con rami bloccati (0): nessun avanzamento, avviso al Master.

## D90 — Uno status riapplicato consegna di nuovo, salvo un limite dichiarato

> **Precisata da D173.** Per un oggetto la concessione non vincolata si consegna una volta sola per definizione.

Risponde alla domanda 4 (parte D81) di «Dopo D61–D82».

**Regola.** Ogni volta che uno status arriva su un portatore che non lo aveva, consegna ciò che concede «una volta» (non vincolato): una nuova applicazione è un evento nuovo. Predefinito: nessun limite.

**Limite esplicito.**
- Chi crea lo status può dichiarare un numero massimo di consegne per personaggio; raggiunto il limite, le applicazioni dopo non consegnano più nulla.
- Il limite si dichiara sulla singola concessione: uno status può consegnare una cosa ogni volta e un'altra una volta sola.
- Vuoto vuol dire «senza limite», non zero.
- Il programma conta le consegne ricevute da ciascun personaggio per ciascuna concessione.

**Cosa non cambia.** Un'abilità già posseduta resta com'è; se viene consegnata di nuovo a un grado più basso vale l'insight (D88). Nessun limite automatico sull'insight: lo governa il limite di consegne.

**Avviso nell'editor.** Uno status che consegna un'abilità senza limite di consegne viene segnalato: ogni riapplicazione potrà dare un insight. Solo un avviso, non un blocco.

**Test.** «Morso del serpente» consegna «Veleno», senza limite: applicato, curato il Veleno, riapplicato → il Veleno torna. «Trance» consegna un'abilità con limite 1: alla seconda applicazione nessuna consegna e nessun insight.

## D91 — Consegnata più in alto: si sale, e il proprio percorso diventa insight

Risponde alla domanda 1 (parte D88–D90) di «Dopo D83–D90». Estende D88 ai due versi.

**Regola.** Quando un personaggio riceve con una concessione non vincolata un'abilità che ha già:
- vale il grado più alto fra il proprio e quello consegnato;
- il più basso dei due si converte in avanzamento su quel grado, con la funzione di cambio dei pesi (D88, D89).

**Casi.**
- Proprio più alto del consegnato: resta al suo grado e riceve l'insight (D88, invariato).
- Proprio più basso del consegnato: sale al grado consegnato, e il grado che aveva diventa insight. Conta anche la percentuale già maturata in quel grado.
- Uguali: +100%, cioè un grado (D88).

**Perché.** Chi aveva già l'abilità non deve mai finire più in basso, né alla pari, di chi non l'aveva. Nessuna ricompensa e nessun percorso vanno sprecati.

**Test** (valori dalla formula, con tolleranza).
- Spada II 0%, consegnata al V → V, 24,4%.
- Nessuna Spada, consegnata al V → V, 0%.
- Spada VI, consegnata al IV → VI, +39% (invariato).

**Ipotesi di chi implementa** (isolata): la percentuale già maturata si somma come frazione del peso del suo grado, cioè valore del proprio percorso = `peso(g) × (1 + pct)`, convertito sul grado consegnato. Spada II 50% consegnata al V → V, 36,6%.

## D92 — Un insight a chi ha l'abilità a X va su un nuovo percorso

Risponde alla domanda 2 (parte D88–D90) di «Dopo D83–D90».
- Un insight ricevuto da chi ha l'abilità solo a X diventa avanzamento verso un nuovo percorso.
- Se il personaggio ha già un'istanza della stessa abilità sotto X, l'insight va a quella; se ne ha più di una, alla più alta.
- Se non ne ha, nasce una nuova istanza (D62) e l'insight va lì.
- Il valore si calcola con la stessa funzione di cambio, rispetto al grado dell'istanza che lo riceve; per un'istanza appena nata, il grado I.
- Nessun avviso «insight non applicato»: resta la normale notizia al Master, che può correggere.
- La nuova istanza non ha una destinazione: è il percorso a fare la skill, come per ogni riapprendimento.

**Test** (dalla formula, con tolleranza).
- Spada X, insight di grado I → nuova Spada al grado II, 0%.
- Spada X e Spada IV al 10%, insight di grado I → nessuna nuova istanza; la Spada IV sale di circa 24 punti.

## D93 — Il progresso oltre X passa al percorso successivo

> **Superata in parte da D101.** Resta che il progresso oltre X non si perde e passa all'istanza in apprendimento, o a
> una nuova. Cambia la conversione: il progresso assegnato passa uno a uno; il cambio dei pesi resta solo per l'insight
> (D92).

Risponde alla domanda 3 (parte D88–D90) di «Dopo D83–D90». Unifica con D92: una sola regola per «progresso destinato a un'istanza che è già a X», qualunque sia l'origine.
- L'avanzamento oltre il 100% del grado X non si perde: passa all'istanza più alta della stessa abilità sotto X, o a una nuova istanza se non c'è (come D92).
- ~~Si converte con la funzione di cambio: i punti in eccesso sono punti di grado X, riportati al grado dell'istanza che li riceve.~~ **Corretto da D101:** il progresso assegnato passa uno a uno; il cambio dei pesi resta solo per l'insight (D92).
- L'istanza a X resta a X, 100%.
- Il Master riceve notizia di dove è finito l'eccesso e può correggere.

## D94 — Riapprendere matura uno a uno

Risponde alla domanda 4 (parte D88–D90) di «Dopo D83–D90». Precisa D89.
- Il progresso dato a un'istanza in riapprendimento vale uno a uno, come la prima volta. Avere già la stessa abilità a X non lo amplifica.
- Il cambio fra gradi si applica solo quando il personaggio agisce a un grado che non è suo: un prestito (concessione) o un blocco (status del Master). Le altre istanze proprie della stessa abilità non contano come «grado a cui agisce» per il progresso.
- Resta D62: all'uso la Spada vale X. Riguarda la potenza dell'azione, non la velocità con cui cresce la nuova istanza.
- Effetto voluto: il secondo percorso è lungo quanto il primo e non dà nulla finché non arriva a X.
- Test: Spada X e nuova Spada al grado I, 0%. Dato 10% → grado I, 10%.

## D95 — Una concessione vincolata dà l'insight una volta sola, la prima volta che vale

Risponde alla domanda 5 (parte D88–D90) di «Dopo D83–D90».
- Un personaggio riceve l'insight di una concessione vincolata una sola volta: la prima volta che quella concessione vale per lui. Di norma è l'arrivo della fonte (titolo dato, classe acquisita, status applicato).
- Se il Master aggiunge una concessione a una fonte che il personaggio ha già, l'insight arriva in quel momento: una voce completata dopo vale come se fosse sempre esistita.
- Se la concessione smette di valere e poi riprende (classe lasciata e ripresa), non dà un nuovo insight: è la stessa relazione che continua, non un evento nuovo.
- Il programma ricorda, per personaggio e per concessione, che l'insight è già stato dato.
- Differenza dagli status (D90): una nuova applicazione di uno status è un evento nuovo e riconsegna, salvo limite. Qui non c'è una nuova consegna.
- Test: Guerriero con Spada VI; il Master aggiunge alla classe la concessione vincolata «Spada III» → insight una volta. Lascia la classe e la riprende → nessun nuovo insight.

## D96 — Con più usi, la ricarica parte dal primo uso

Risponde alla domanda 1 (parte D84–D86) di «Dopo D83–D90». Precisa D86.
- La ricarica parte al primo uso fatto quando gli usi sono tutti disponibili. Gli altri restano disponibili mentre scorre; alla fine tornano tutti.
- Effetto voluto: chi tiene un uso fino a ridosso della fine della ricarica può concatenare più lanci del normale (fino a 2N − 1). È una scelta tattica con un costo, non un errore: non va corretta né limitata.
- Con un solo uso per ricarica l'effetto non esiste: è il modo per fare abilità che non si concatenano mai.
- La scheda mostra la ricarica che resta, così la scelta è consapevole.
- Test: 2 usi, ricarica di un giorno. Lancio alle 0:00 e alle 23:59; alle 0:00 del giorno dopo ci sono 2 usi.

## D97 — La ricarica resta al personaggio anche se perde l'abilità

Risponde alla domanda 2 (parte D84–D86) di «Dopo D83–D90». Resta com'è (scelta 1518).
- La ricarica di un'abilità è del personaggio: non si azzera se l'abilità si perde e poi si riprende, e continua a scorrere con il tempo anche mentre non la ha. Vale anche per gli usi spesi.
- Togliere e riapplicare la fonte di un'abilità non deve mai accorciarne la ricarica.
- Test: abilità concessa da uno status, ricarica di un giorno. Usata, status tolto e riapplicato subito → ancora in ricarica. Riapplicato dopo più di un giorno → pronta.

## D98 — Una specializzazione può alzare gli usi per ricarica, se il Master lo decide

Risponde alla domanda 3 (parte D84–D86) di «Dopo D83–D90». Corregge la scelta 1510.
- Una specializzazione è una passiva come le altre: può portare qualsiasi modificatore, compreso quello sugli usi per ricarica. Lo decide il Master quando la definisce; mai in automatico.
- Resta D86: avere una seconda istanza, o chiudere un ciclo, di per sé non aumenta gli usi. Li aumenta solo un modificatore dichiarato.
- Nessuna differenza di regole fra passive del catalogo, passive di fine ciclo e status.
- Test: due istanze di Dardo Arcano a X senza modificatori → 1 uso; una specializzazione con «usi per ricarica = 2» → 2 usi.

## D99 — La sintesi di due rami (solo contratto)

Dall'autore, insieme alla domanda 4 (parte D84–D86) di «Dopo D83–D90». **Non si implementa ora**: si prepara solo lo schema.

**Regola.**
- Un personaggio che ha due rami diversi entrambi a X può proporne la sintesi: una nuova disciplina con un nome proprio.
- È una richiesta di evoluzione, decisa dal Master. Mai automatica, a differenza della somma delle istanze della stessa abilità (D62).
- La sintesi è una nuova definizione del catalogo con **due genitori**. Vale come ciascuno dei due: si usa dove è richiesto l'uno o l'altro (D64), ed eredita le passive di entrambi e dei loro antenati (D84).
- Il grado di partenza è la somma dei due rami.
- È una voce del catalogo: altri personaggi possono impararla.

**Esempio.** Spada XX, con «Iaido» a X e «Scherma» a X → il giocatore propone una sintesi → Spada XX e la nuova disciplina a XX.

**Da fare adesso.** Solo lo schema: una definizione di abilità deve poter avere più di un genitore. Le funzioni che risalgono gli antenati devono reggere più rami senza contare due volte l'antenato comune.

## D100 — Le istanze padroneggiate si fondono; una passiva vale solo sotto il suo nodo

Risponde alla domanda 4 (parte D84–D86) di «Dopo D83–D90» («Sì, tace»). Rivede D62, D84 e D86.

> **Rivista da D112.** La fusione dei nodi resta com'è (X + X = XX, i percorsi, i rami). Cambia la parte «Passive:
> valgono sotto il loro nodo»: una passiva non appartiene più a un nodo. Ogni percorso ha la sua specializzazione, e
> ogni specializzazione concede un'abilità del catalogo, che il personaggio possiede. Quando quell'abilità vale lo
> dice la sua condizione d'uso («usando Spada o un suo discendente»), non il nodo da cui viene. Senza condizione
> d'uso vale sempre, anche con un ramo fratello e anche sulla scheda.


**Regola.**
- Per la stessa abilità un personaggio può avere al massimo **un nodo padroneggiato** e le istanze ancora in apprendimento.
- Quando un'istanza in apprendimento arriva a X, si fonde con il nodo padroneggiato della stessa abilità: X + X = XX. Il grado del nodo è la somma.
- Il nodo fuso porta le passive di tutti i percorsi che lo compongono e ha come figli tutti i rami nati da quei percorsi.
- Ogni passiva ricorda il ciclo da cui è nata. Lo storico d'uso dei percorsi fusi si conserva.

**Passive: valgono sotto il loro nodo.**
- Una passiva appartiene al suo nodo e vale usando quel nodo o un suo discendente. Vale sia per le passive che agiscono in un'azione sia per i **bonus alla scheda**: quelli di un ramo fratello tacciono (risposta alla domanda 4). Corregge la scelta 1503.
- Le passive di un nodo fuso valgono per tutti i rami sotto di esso, qualunque sia il percorso da cui ciascun ramo è nato.

**Cosa diventa più semplice.**
- Il «grado della skill di base» è il grado del nodo padroneggiato; se non c'è, quello dell'istanza più alta. Sostituisce la somma delle istanze a X di D62.
- L'ereditarietà delle passive (D84) non ha più il caso «più istanze dell'antenato».
- Ricarica e usi sono del nodo (D86).

**Cosa non cambia.**
- Riapprendere crea una nuova istanza che avanza uno a uno e non dà nulla finché non arriva a X (D94).
- Un insight o un eccesso di progresso su un nodo padroneggiato va all'istanza in apprendimento, o ne crea una (D92, D93).

**Test.**
- Spada X (passiva A, ramo Iaido) e Spada X (passiva B, ramo Scherma) → un solo nodo Spada XX con passive A e B, e due rami.
- Usando Iaido valgono A e B, più le passive di Iaido.
- Spada X e Spada V → restano due: nodo a X e istanza al V.

## D101 — Il progresso assegnato oltre X passa uno a uno; l'insight no

Risponde alla domanda 1 (parte D91–D95) di «Dopo D91–D100» («Eccesso uno a uno»). Corregge D93; D92 resta com'è.

**Progresso assegnato.**
- Il progresso assegnato dal Master che supera il 100% del grado X passa alla nuova istanza **uno a uno**, come ogni progresso dato a chi riapprende (D94).
- Vale sia per l'avanzamento che porta l'istanza a X sia per i punti dati a un'istanza già piena. Nessun cambio dei pesi in nessuno dei due casi.
- Dare punti all'abilità padroneggiata o direttamente alla nuova istanza produce lo stesso risultato.

**Insight (D92, invariato).**
- L'insight ricevuto da chi ha l'abilità a X continua a convertirsi con il peso del grado concesso, sulla nuova istanza.
- Non è progresso assegnato: è il valore di una concessione ricevuta.

**Principio.** Il cambio dei pesi si applica solo a ciò che arriva da fuori: un prestito, un blocco, una concessione. Mai al progresso che il personaggio matura sulle proprie istanze.

**Test.**
- Spada X al 100% e nessun'altra istanza. Assegnato 10% → nuova Spada al grado I, 10%.
- Portare la nuova istanza da I a X richiede 900 punti, assegnati all'una o all'altra.
- Spada X, ricevuta al V → nuova istanza al IV, 34% (invariato).

## D102 — L'occasione di una concessione vincolata si consuma la prima volta che vale

Risponde alla domanda 2 (parte D91–D95) di «Dopo D91–D100» («Prima volta che vale»). Conferma e precisa D95.

**Regola.**
- Una concessione vincolata consuma la sua occasione la prima volta che vale per il personaggio, qualunque forma prenda il beneficio: insight se l'abilità era già più alta, prestito se era più bassa o assente.
- Lasciare e riprendere la fonte non riapre l'occasione, anche se nel frattempo il personaggio ha superato il grado concesso.
- Il prestito è già il beneficio della concessione: non c'è nulla di sprecato da recuperare con un insight successivo.

**Test.** Guerriero senza Spada, classe che concede Spada III vincolata. Impara fino al VI, lascia la classe e la riprende → nessun insight.

## D103 — Ricevendo più in alto si può scegliere di tenere separate le istanze

Risponde alla domanda 3 (parte D91–D95) di «Dopo D91–D100» («Nuova istanza», come scelta). Estende D91.

**Regola.**
- Predefinito invariato (D91): chi riceve un'abilità che ha già a un grado più basso sale al grado consegnato, e il suo percorso diventa insight.
- In alternativa il giocatore può scegliere di **tenerle separate**: conserva la propria istanza com'era e riceve quella consegnata come istanza distinta, al grado consegnato, 0%.
- Scegliendo la separazione non c'è insight: nessuna delle due viene convertita.
- La scelta si fa quando l'abilità viene ricevuta. Se non viene fatta vale il predefinito. Il Master può correggere in seguito.
- Le due istanze seguono le regole normali: all'uso vale la più alta, avanzano uno a uno, e si fondono quando entrambe sono a X (D100).

**Test.** Spada II 50%, consegnata al V.
- Predefinito → una Spada al V, 36,6%.
- Separazione → Spada II 50% e Spada V 0%.

## D104 — Gli usi disponibili si calcolano sul momento

Risponde alla domanda 1 (parte D96–D98) di «Dopo D91–D100» («Subito»). Precisa D96.

**Regola.**
- Gli usi disponibili si calcolano sempre sul momento: usi per ricarica attuali, meno quelli già spesi in questa ricarica.
- Se gli usi per ricarica aumentano mentre una ricarica è in corso, l'uso in più è disponibile subito. La ricarica non riparte e non si allunga.
- Se diminuiscono (lo status finisce), vale lo stesso calcolo: gli usi disponibili non scendono mai sotto zero e non si restituisce nulla.
- Alla fine della ricarica tornano tutti gli usi che il personaggio ha in quel momento.

**Test.** Dardo Arcano, 1 uso, ricarica di un giorno.
- Lanciato, poi status che porta gli usi a 2 → 1 uso disponibile subito, ricarica invariata.
- Lanciato anche quello, poi lo status finisce → 0 usi disponibili fino alla fine della ricarica.

## D105 — Una specializzazione non porta bonus a statistiche, massimi o difese

Risponde alla domanda 1 (parte D99–D100) di «Dopo D91–D100» («Vietati», con una via alternativa). Precisa D100.

> **Superata da D112.** Una specializzazione non porta più nulla di suo: concede un'abilità del catalogo, e
> quell'abilità può portare qualsiasi cosa, anche bonus a statistiche, massimi e difese. L'editor non rifiuta più
> nulla «perché è una specializzazione». La «passiva generale» non è più un caso a parte: è un'abilità passiva senza
> condizione d'uso. L'elenco di migrazione chiesto qui non serve: nei dati veri non c'è nessuna specializzazione, e
> la revisione 0034 converte quelle dei database di prova.


**Regola.**
- Una specializzazione (passiva di un nodo) può modificare solo ciò che un'azione legge per chi agisce con quel nodo: precisione, critico, danno, costi, usi e simili.
- Non può portare bonus a statistiche, massimi di risorsa o difese. L'editor li rifiuta, spiegando l'alternativa.

**Alternativa: la passiva generale.**
- Un miglioramento generale del personaggio si esprime con una **passiva generale**: un'abilità passiva del catalogo, posseduta dal personaggio, sempre attiva.
- Il Master può concederla in qualsiasi momento, anche alla chiusura di un ciclo, insieme alla specializzazione o al suo posto.
- Segue le regole di ogni concessione (vincolata o no) e dei modificatori (D17).

**Migrazione.** Elencare all'autore le specializzazioni esistenti che portano bonus a statistiche, massimi o difese, proponendo per ciascuna la passiva generale equivalente, con un nome. Decide l'autore: il programma non converte nulla da solo.

**Test.**
- L'editor rifiuta «+20 PF massimi» su una specializzazione.
- Una passiva generale «+5% blocco» vale qualunque nodo si usi, e anche quando il personaggio viene attaccato.

## D106 — Fuori dalle proprie azioni valgono solo le passive generali

Risponde alla domanda 2 (parte D99–D100) di «Dopo D91–D100» («Nessuna»). Precisa D100.

> **Superata da D112.** Non c'è più una regola a parte per «fuori dalle proprie azioni». Un'abilità passiva con una
> condizione d'uso vale solo durante un'azione compiuta con quell'abilità o con un suo discendente; una senza
> condizione d'uso vale sempre, attacco base compreso. Restano veri i tre test, detti con le parole di D112: il
> contrattacco «usando Scherma» non scatta se il personaggio non sta agendo con Scherma; il riflesso senza condizione
> d'uso scatta sempre; lo Scudo che riflette è uno status che concede la passiva del riflesso a chi lo porta. Le
> posture restano non fatte.


**Regola.**
- Fuori dalle proprie azioni (quando il personaggio viene colpito, a inizio turno, in ogni momento in cui non sta usando un nodo) non vale nessuna passiva di nodo. Valgono solo le passive generali (D105).
- Anche l'attacco base, che non usa nessun nodo, riceve solo le passive generali.
- Regola unica, insieme a D105: la specializzazione di un nodo agisce solo sulle azioni compiute con quel nodo o un discendente; tutto il resto è una passiva generale.

**Ciò che un'azione produce.**
- Una specializzazione agisce sull'azione e su tutto ciò che l'azione crea. Gli status che l'azione applica portano gli effetti della specializzazione e li mantengono per tutta la loro durata, anche quando il personaggio non sta agendo.
- Esempio: specializzazione di «Scudo» che fa riflettere il 10% del danno fisico. Lanciato lo Scudo, lo status riflette finché dura.

**Reazioni ed effetti permanenti.**
- Una reazione come «quando vieni colpito, contrattacca», o un riflesso del danno che deve valere sempre senza lanciare nulla, è una passiva generale del personaggio.
- Il Master la concede quando vuole, per esempio alla chiusura di un ciclo, insieme alla specializzazione o al suo posto.

| Dove sta l'effetto | Vale quando il personaggio è colpito? |
|---|---|
| Passiva generale del personaggio | Sì, sempre |
| Specializzazione che potenzia lo status creato dall'abilità | Sì, finché lo status dura |
| Passiva di un nodo, senza aver agito con quel nodo | No |

**Migrazione.** Elencare all'autore le specializzazioni esistenti con effetti che scattano fuori dalle azioni del personaggio (quando è colpito, a inizio turno, sull'attacco base), proponendo per ciascuna la forma corretta: passiva generale, oppure effetto dello status creato dall'abilità. Decide l'autore.

**Non ora.** Le posture («vale il nodo usato per ultimo») sono una possibile estensione futura. Non si implementano e non si predispone nulla.

**Test.**
- Passiva del nodo «Scherma» di tipo «quando vieni colpito»: il personaggio viene colpito senza aver agito con Scherma → non scatta.
- Passiva generale «riflette 10% del danno fisico» → scatta sempre.
- Scudo lanciato con la specializzazione «riflette 10%»: il personaggio viene colpito nel turno di un avversario → il danno viene riflesso.

## D107 — Contrazione: i dati scritti prima del catalogo si buttano

Risposta dell'autore del 26/11/2026, dopo il censimento del codice. Chiude SCHEMA §4.9 e completa D5 e D59.

**Le vecchie skill si buttano del tutto.**
- `characters.skills` e `characters.active_skills` (skill, skill attive, incantesimi e miracoli scritti sulla scheda) spariscono: dallo schema, dalle API, dalla scheda e da ogni punto che li legge (allegati del diario, contesto della Forgia, controlli delle regole, PATCH del Master).
- Ciò che serviva di loro si fa con il catalogo: gli allegati del diario scelgono fra le abilità e i titoli del catalogo che il personaggio possiede, per id.

**Si tolgono adesso anche:**
- `characters.stats` e `characters.resources`: nessuno le legge più, i valori stanno in `pg_statistica` e `pg_risorsa`;
- `characters.titles` e `characters.talents`: titoli e talenti si ricreano dal catalogo;
- il testo `characters.classe`, il testo `npcs.race` e la razza scritta in `characters.profile`: classe e razza si assegnano dal catalogo. Finché non le assegni, la scheda resta senza.

**Restano** (fuori da questa migrazione, SCHEMA §5): inventario, famigli, maledizioni, missioni, reputazione, gilda. `npcs.scheda` non contiene abilità né status: non c'è nulla da contrarre.

**Come.** Una revisione sola, con la copia automatica del database prima della migrazione. Il ritorno indietro ricrea le colonne vuote: i dati non tornano.

**Aggiunta: anche il numero «Titoli» scritto a mano** (unione di D112, stesso principio). `pg_statistica.titoli` era il numero che la colonna «Titoli» della scheda aveva prima del catalogo dei titoli. Dal passo 9 la colonna si calcola dai titoli posseduti (D21) e quel numero non contava più: è un dato scritto prima del catalogo, e si butta. Revisione `0035`; scelte 2225–2228. La scheda non lo mostra più.

## D108 — Lo status creato da una specializzazione agisce su chiunque lo porti

Risponde alla domanda 1 di «Dopo D101–D106». Precisa D106.

> **Rivista da D112.** L'intento resta e i due test passano, ma senza un legame fra lo status e la specializzazione.
> Si ottiene con due cose: l'abilità concessa cambia lo status mentre nasce (ne aggiunge uno con un effetto «al
> lancio», oppure ne alza l'intensità con il modificatore «intensità di uno status applicato»); poi lo status agisce
> per chi lo porta, con le abilità passive che concede. Chiunque lo porti: chi l'ha lanciato, un alleato, un nemico.


- Gli effetti che una specializzazione dà allo status creato dalla sua abilità valgono su chiunque porti quello status: chi l'ha lanciato, un alleato, un nemico.
- L'effetto è dello status e agisce per chi lo porta. Nessuna distinzione fra alleati e nemici.
- L'istanza conserva l'origine: l'abilità e chi l'ha usata.

**Test.**
- Dardo Velenoso con la specializzazione «+20% danno del veleno», su un nemico → il veleno fa il 20% in più.
- Scudo riflettente su un alleato → l'alleato riflette.

## D109 — Una specializzazione modifica ciò che si legge durante un'azione col suo nodo

Risponde alla domanda 2 di «Dopo D101–D106». Precisa D105.

> **Superata da D112.** Non c'è più un elenco di ciò che una specializzazione può modificare: può ciò che può
> l'abilità che concede. L'elenco dei valori che un'azione legge resta solo come informazione: l'editor avvisa, senza
> rifiutare, quando un'abilità con una condizione d'uso cambia un valore che nessuna azione legge (iniziativa,
> PF massimi, Bonus Fortuna).


- Criterio: un valore è modificabile da una specializzazione se viene letto durante un'azione compiuta con il nodo.
- Bonus Fortuna: sì, legato al nodo come il critico.
- Iniziativa e attacchi per turno: no. Sono del personaggio e si modificano con una passiva generale.
- Lo stesso criterio vale per ogni altro valore dubbio, senza chiedere all'autore: la scelta si registra fra le scelte tecniche.

## D110 — Il modificatore «costo dell'azione»

Risponde alla domanda 3 di «Dopo D101–D106».

> **Rivista da D112.** Il bersaglio «costo dell'azione» esiste, con le regole di D17 e mai sotto zero. Non è più
> «del nodo che lo porta»: lo porta un'abilità passiva, e su quali azioni vale lo dice la sua condizione d'uso.
> Con «usando Dardo Arcano» vale per Dardo Arcano e i suoi discendenti; senza condizione d'uso vale per ogni azione.


- Nuovo bersaglio dei modificatori: «costo dell'azione». Vale per le azioni compiute con il nodo che lo porta e con i suoi discendenti.
- Segue le regole di D17 (`imposta`, `somma`, `aumenta`).
- Un costo non scende mai sotto zero.

**Test.** Specializzazione «Dardo Arcano costa 10 MP in meno».

## D111 — Una specializzazione non risponde mai a «quando vieni colpito»

Risponde alla domanda 4 di «Dopo D101–D106». Precisa D106.

> **Superata da D112.** Un contrattacco è un'abilità passiva con l'innesco «quando vieni colpito», qualunque fonte la
> conceda, anche una specializzazione. Senza condizione d'uso scatta sempre. L'editor non rifiuta più quell'innesco;
> avvisa soltanto quando è unito a una condizione d'uso, perché scatterebbe di rado.


- Una specializzazione non risponde mai a «quando vieni colpito», nemmeno durante un'azione compiuta con il suo nodo.
- L'editor rifiuta quell'innesco su una specializzazione e indica le due forme corrette: passiva generale, oppure effetto dello status creato dall'abilità.
- **Migrazione:** elencare all'autore le specializzazioni esistenti con questo innesco.

## D112 — Ogni variazione è un'abilità concessa da una fonte; la specializzazione è una fonte

Chiarimento dell'autore del 26/11/2026 sul vocabolario. Principio: **niente design per eccezioni**. Rivede D84, D100, D105, D106 e supera D109, D110, D111 così come erano scritte.

> **Rivista da D113 e D122.** Lo status agisce di nuovo in proprio: comportamenti e modificatori stanno sullo status,
> non in abilità passive che concede (la revisione `0036` disfa ciò che aveva fatto la `0033`). Uno status può ancora
> concedere abilità, con le regole di ogni concessione. Agiscono abilità passive, abilità attive e status; classe,
> razza, titolo, talento, specializzazione e variante concedono soltanto. Le categorie degli status non ci sono più:
> se due status possono stare insieme lo dice la regola di ramo (D122).

**Vocabolario.** Esistono solo:
- **abilità passiva**: un'entità del catalogo, con un nome, posseduta dal personaggio. Agisce secondo la sua condizione (sempre, «quando vieni colpito», «a inizio turno», «usando Dardo Arcano»…). Porta bonus a statistiche, massimi e difese, effetti, modifiche a numeri, costo e usi;
- **abilità attiva**: un'entità del catalogo che il personaggio sceglie di usare, con costo e ricarica propri («All In»);
- **specializzazione**: la particolarità di un'istanza, nata alla chiusura di un ciclo.

Non si usano «passiva di nodo», «passiva generale», «passiva di fine ciclo».

**Regola.**
- Ogni cosa che applica una variazione (specializzazione, talento, titolo, classe, razza, status, nodo) ha un'entità di riferimento e un'abilità passiva o attiva di riferimento. È una **fonte** che **concede** quell'abilità (D82).
- Una specializzazione non contiene effetti né modificatori propri: fa riferimento a un'abilità del catalogo e la concede.
- L'abilità concessa può fare tutto ciò che può un'abilità: aggiungere effetti, modificare numeri, costo e usi, avere inneschi.
- **Quando agisce lo dice la condizione dell'abilità**, non chi la concede. «+5 danni da fuoco al bersaglio colpito da Dardo Arcano» e «+5 danni da fuoco quando colpisci con qualunque azione» sono due abilità passive che differiscono solo per la condizione.
- Un contrattacco è un'abilità passiva con la sua condizione di innesco, non un comportamento previsto solo da un nodo.
- Non c'è un elenco di cose che «una specializzazione può fare»: può ciò che può l'abilità che concede.

**Com'è stato fatto.** Piano in [PIANO_D112.md](archivio/PIANO_D112.md). Scelte tecniche 2300–2419, qui sotto nel blocco «D112». Revisioni `0032`, `0033`, `0034`. Le domande rimaste sono in [DOMANDE_IN_SOSPESO.md](DOMANDE_IN_SOSPESO.md), «Dopo D107–D112».

**Corretta da D113** per gli status: uno status agisce anche in proprio, non è soltanto una fonte.

## D113 — Lo status agisce in proprio; precedenza fra effetti in corso e permanenti; anatomia di una fonte; Re dei Giochi

Risponde alla domanda 1 di «Dopo D107–D112» e corregge un errore della migrazione di D112 (pacchetto C, revisione `0033`): uno status non è soltanto una fonte.

**1. Cosa agisce e cosa concede.**
- **Agiscono:** abilità passive, abilità attive, status.
- **Concedono soltanto:** classe, razza, titolo, talento, specializzazione, variante.
- *Abilità passiva*: capacità del personaggio sempre attiva, con le proprie condizioni e i propri inneschi. *Abilità attiva*: capacità che va attivata per dare i suoi effetti; può applicare uno status. *Status*: effetto in corso, con una durata, che agisce finché dura.
- **Lo status ha due ruoli, entrambi validi:**
  1. agisce in proprio: gli effetti che valgono per il solo fatto di avere lo status (modificatori, danno a turno, comportamenti) stanno sullo status;
  2. può concedere abilità, anche più di una. Esempio: lo status «Campione degli Dei» concede l'abilità attiva «Smite», che moltiplica il danno fisico per il valore di Fede.
- **Criterio:** ciò che accade da solo a chi porta lo status è un effetto dello status; ciò che il personaggio possiede o usa è un'abilità concessa.
- Le concessioni da status seguono le regole di ogni concessione: vincolata o no, limite di consegne (D90), progresso maturato (D89).

**Correzioni alla migrazione.**
- Gli effetti degli status non si spostano dentro abilità passive concesse. «Debolezza post-mortem», «Slancio di rinascita» e «All In» tengono i loro modificatori sullo status; lo status «Modifica» tiene il valore sull'istanza. I comportamenti tornano sullo status.
- La revisione `0030` si rivaluta: l'effetto in più di uno status creato da un'abilità sta **sull'istanza dello status** e vale per chi lo porta.

**2. Precedenza fra modificatori (riscrive D17).**
- Per le fonti dei modificatori non si usano «attiva» e «passiva», che si confondono con i tipi di abilità: si dice **effetto in corso** (uno status) ed **effetto permanente** (un'abilità passiva).
- Fra due `imposta`, quello di un effetto in corso prevale su quello di un effetto permanente. Fra due dello stesso tipo vince l'ultimo attivato.
- Quindi «All In» prevale su «Re dei Giochi»: è uno status in corso contro un'abilità passiva.

**3. Anatomia di una fonte (titolo, classe, razza, talento).**
- Nome e descrizione; **statistiche che dà**: lista di righe (statistica del catalogo per id, valore), solo bonus fissi senza condizioni; abilità passive concesse (zero o più); abilità attive concesse (zero o più).
- Tutto ciò che ha una condizione, un innesco o modifica qualcosa che non è una statistica è un'abilità, non una riga della lista.
- Righe e concessioni seguono la stessa regola vincolata/non vincolata.
- **Rivede D82/D83** su un punto: una fonte può portare bonus fissi alle statistiche come lista propria. Resta vietato ogni altro modificatore diretto.

**4. Re dei Giochi (titolo unico).**
- Descrizione: il testo del titolo, così com'è. Statistiche: +10 Fortuna.
- Abilità passiva «Re dei Giochi»: il contributo della Fortuna vale il doppio, ovunque.
- Abilità attiva «All In», ricarica 24 ore: applica lo status «All In», durata 60 secondi: il contributo della Fortuna è integrale (il valore pieno, senza divisore).
- Alla scadenza dello status «All In» si applica lo status «Sfortuna», durata 24 ore: il contributo della Fortuna è il valore pieno con il segno invertito. Il personaggio restituisce l'intero prestito.
- Corregge la decisione precedente: la conseguenza di «All In» non è più un evento narrativo, è lo status «Sfortuna».

**5. Il contributo di una statistica.**
- Gli effetti agiscono sul **contributo** della statistica in ogni formula che la legge, non su una formula in particolare. Oggi per la Fortuna sono il Bonus Fortuna e l'Evasione; vale per qualsiasi derivata futura.
- In ogni formula il contributo è il valore della statistica diviso per il divisore di quella formula (100 nel Bonus Fortuna, 20 nell'Evasione).
- Nell'Evasione il termine della Fortuna va separato da quello della Destrezza, così può essere modificato da solo.
- Il modificatore punta alla statistica, non a una singola derivata, e deve valere per qualunque statistica.
- Nessun tetto e nessun valore minimo: i risultati negativi fuori scala sono voluti. Il sistema non uccide il personaggio e non genera eventi: applica i numeri. Le conseguenze narrative restano al Master.

**6. Proprietà nuova sugli status: «Alla scadenza applica»** — uno status del catalogo e la sua durata.

**7. Test** (calcolati con la formula, con tolleranza). Fortuna 1500, più 10 dal titolo:

| Stato | Bonus Fortuna | Termine di Fortuna nell'Evasione |
|---|---|---|
| Senza titolo (1500) | 15 | 75 |
| Con il titolo | 30,2 | 151 |
| «All In» attivo | 1510 | 1510 |
| «Sfortuna» (dopo la scadenza) | −1510 | −1510 |
| Dopo 24 ore | 30,2 | 151 |

- Alla scadenza di «All In» lo status «Sfortuna» viene applicato da solo.
- «All In» usato di nuovo durante la «Sfortuna»: vince l'ultimo status attivato, poi parte una nuova «Sfortuna».

**Non ora.** Nessuna predisposizione per classi o abilità future che agiscano sulla Sfortuna.

**Proposte di costruzione** (chieste dall'autore; **confermate da D134**):
- *Contributo.* Un bersaglio nuovo dei modificatori, «contributo di una statistica» (`statistica_id`, FK), con due parametri: `fattore` (moltiplica il contributo; base 1) e `divisore` (sostituisce il divisore della formula; vuoto = quello della formula). Contributo = valore × fattore / divisore. «Re dei Giochi»: `imposta fattore = 2`. Status «All In»: `imposta divisore = 1` e `imposta fattore = 1` (in corso, prevale sul fattore 2 permanente). Status «Sfortuna»: `imposta divisore = 1` e `imposta fattore = −1`. Ogni formula dichiara per ogni termine la statistica e il suo divisore (`formula_termine`), quindi vale per qualunque statistica e derivata.
- *Alla scadenza applica.* Due colonne sullo status: `alla_scadenza_status_id` (FK a uno status del catalogo) e `alla_scadenza_secondi`. Quando un'istanza **scade** per durata, lo stesso portatore riceve il nuovo status con quella durata. Rimossa prima del tempo (a mano, dissolta) non applica nulla.

**Cadono con D113** le domande 4, 5, 6 e 11 di «Dopo D107–D112» (presupponevano gli effetti degli status dentro abilità concesse). La 3 è chiusa dalla lista delle fonti: anche la **variante** concede.

## D114 — Uno status potenziato resta com'è nato

Risponde alla domanda 2 di «Dopo D107–D112». L'intensità di uno status si fissa quando nasce e resta sull'istanza: se chi l'ha lanciato perde poi l'abilità che lo potenziava, lo status già applicato non cambia.

## D115 — «Al lancio» su una passiva senza condizione: ogni azione, con avviso

Risponde alla domanda 7 di «Dopo D107–D112».
- Un effetto «al lancio» su un'abilità passiva senza condizione d'uso si aggiunge a ogni azione di chi la possiede, attacco base compreso: senza condizione, un'abilità passiva vale sempre.
- Quando si salva una passiva così, l'editor avvisa in chiaro: «questo effetto si aggiungerà a ogni azione del personaggio». Avviso, non blocco.
- Creando l'abilità come ricompensa di un ciclo, l'editor propone già selezionata la condizione «usando questa abilità o un suo discendente», modificabile e rimovibile.

## D116 — Il tetto di critico e blocco non guarda la fonte

Risponde alla domanda 8 di «Dopo D107–D112». Corregge D69 su un punto.
- Il tetto del 75% su critico e blocco resta un parametro della derivata, modificabile solo da un'abilità che punta a quel parametro (D69).
- Non esiste più alcun controllo sul tipo di fonte: un'abilità che modifica il tetto funziona allo stesso modo chiunque la conceda (D112). Riservarlo ai talenti è un'indicazione di design del Master, non una regola del codice.
- Salvando un'abilità che modifica il tetto, l'editor avvisa: «questa abilità supera un limite del gioco». Avviso, non blocco.
- Il test «uno status che prova a modificare il tetto → rifiutato» si toglie.

## D117 — Il Bonus Fortuna entra nei tiri di chi agisce

Risponde alla domanda 9 di «Dopo D107–D112».
- In scontro il Bonus Fortuna si somma al tiro per colpire e al tiro del critico di chi agisce: è un bonus a ogni prova del personaggio.
- Sul critico resta l'ultimo passo del tetto al 75% (D69). Sul tiro per colpire non c'è tetto.
- Vale con il segno: durante la «Sfortuna» il bonus è negativo.
- È un cambiamento di comportamento (oggi il motore non lo legge): va in «Cosa cambia al tavolo», con l'effetto sui personaggi che hanno la Fortuna.

**Test**, con Fortuna 1510 e il titolo: tiro per colpire +30,2; con «All In» +1510; con «Sfortuna» −1510; critico con «All In»: si ferma al 75%.

## D118 — Un campo tolto risponde 422 a tutti

Risponde alla domanda 10 di «Dopo D107–D112». Come oggi: 422 per giocatore e Master, con il messaggio che dice dove si fa ora la stessa cosa.

## D119 — Descrivere, non enumerare

Risponde alla domanda 12 di «Dopo D107–D112» e chiude la 13: non esiste una regola generale, dipende da come è scritta l'abilità. Il sistema fornisce i pezzi, non decide i casi.

**Sulla domanda.**
- Se e quanto a lungo un'abilità continua ad agire dopo essere stata usata è scritto nella meccanica di quella abilità. Lo decide chi la crea, per ogni skill, incantesimo o miracolo.
- Una condizione d'uso («usando X») è vera durante l'azione compiuta con X. È la definizione della condizione, non una regola su cosa le abilità possono fare.
- Lo stesso concetto si descrive in modi diversi, tutti validi. Uno scudo può essere un effetto istantaneo (uno status che dura un turno), uno scudo che rimane (uno status con la sua durata e una passiva), oppure «Scudi» come abilità (una skill il cui grado alza il blocco). Il sistema non sceglie fra questi modi e non ne impone uno.

**Principio.** Il mondo di gioco è emergente e i suoi contenuti sono infiniti: il sistema non può prevedere i casi, deve fornire i pezzi con cui descriverli.
- **I pezzi:** abilità passiva, abilità attiva, status, condizione, innesco, modificatore, durata, concessione, formula. Ogni contenuto del gioco è una combinazione di questi.
- Nessun comportamento dipende dal nome, dal tipo o dalla categoria di un contenuto. Non esiste una regola «per gli scudi», «per i miracoli di cura», «per le specializzazioni». Non si deduce né si impone nulla dal nome o dal tipo di un'abilità.

**Prima di fare una domanda all'autore.**
1. «Cosa deve succedere in questo caso?» → non si chiede: il caso si descrive con i pezzi esistenti, e come descriverlo lo decide chi crea quel contenuto.
2. «Manca un pezzo per poter descrivere questo?» → si chiede, indicando cosa non si riesce a esprimere e quale pezzo si propone.

Solo le domande del secondo tipo riguardano il sistema. La domanda 13 (quando si ricaricano scudo e salvavita dati da una passiva) è del primo tipo: lo dice la meccanica di quell'abilità (durata, ricarica, usi).

## D120 — Il pezzo «effetto aggiunto» sull'istanza di uno status

Risponde al pezzo 1 di [PIANO_D113.md](archivio/PIANO_D113.md) §15 («Sì, il pezzo»). Completa D113 §1.
- Un'abilità passiva può dire: «quando applico lo status X, l'istanza porta anche ciò che fa lo status Y, con questa intensità».
- Si scrive sull'istanza **una volta, alla nascita** (come D114), con la condizione d'uso della passiva; vale per chi porta l'istanza e finisce con lei (scade, si dissolve, si toglie insieme).
- Per id, con chiavi esterne. Schema proposto in PIANO_D113 §4.6 (tabelle `aggiunta_status` e `status_istanza_aggiunta`).

## D121 — Il dato di un comportamento sta sull'abilità, è una lista ed è obbligatorio

Risponde al pezzo 2 di PIANO_D113 §15 («Sull'abilità»).

**Dove sta il dato.**
- Il dato che un comportamento richiede (tipo di danno, statistica) fa parte dell'abilità, per id. «Resistenza al Fuoco» e «Resistenza al Gelo» sono due abilità distinte del catalogo.
- Criterio: ciò che determina **cosa fa** l'abilità sta sull'abilità; ciò che determina **come arriva** al personaggio (grado di partenza, vincolo, limite di consegne) sta sulla concessione.
- Un'abilità si comporta allo stesso modo qualunque fonte la conceda.

**Il dato è una lista.**
- Una lista di riferimenti per id, con almeno un elemento. Una resistenza accetta uno o più tipi di danno; «Statistica modificata» una o più statistiche.
- Regola generale: ogni comportamento che chiede un dato accetta una lista. Non esistono una versione «singola» e una «multipla».
- Vale la derivazione: resistere a un tipo significa resistere anche a ciò che ne deriva (un danno da «Veleno forte» è danno da «Veleno»).

**Resistenza a tutto.** Per la resistenza esiste in più il valore esplicito «ogni tipo di danno», che comprende anche i tipi creati in futuro. Va scelto deliberatamente: non è mai il valore predefinito.

**Dato obbligatorio.**
- Un comportamento che richiede un dato non può essere salvato senza quel dato. L'editor chiede il dato insieme al comportamento e rifiuta il salvataggio se la lista è vuota.
- Resta lecita la voce abbozzata: un'abilità con il solo nome e nessun comportamento.
- Si toglie il comportamento provvisorio («vale per ogni tipo», «non fa nulla»).

**Editor.** Un'abilità di questo tipo si crea in un gesto, scegliendo il comportamento e il dato, anche derivandola da un'abilità esistente.

**Danno «puro».** Oggi non ha un significato definito rispetto alle resistenze: non gliene si attribuisce uno (né «le ignora» né «le subisce»). Si mantiene il comportamento attuale, qualunque sia, e lo si riferisce all'autore. La decisione «questo tipo di danno è coperto da questa resistenza?» sta in un'unica funzione; un'eventuale regola futura sul danno puro si aggiungerà lì.

**Migrazione.** Se nei dati esistono abilità con un comportamento privo del dato richiesto, si elencano all'autore. Non si completano e non restano attive.

## D122 — Status che si escludono: la regola di ramo

Risponde al pezzo 3 di PIANO_D113 §15. Niente categoria: la famiglia è l'albero di derivazione, e se due status possono stare insieme lo decide il ramo da cui entrambi discendono. Simulazione dell'autore: [allegati/simulazione_unibile.py](allegati/simulazione_unibile.py).

**Regola di ramo.**
- Ogni status ha `unibile` (sì/no): dice se gli status che discendono da lui possono stare insieme sullo stesso portatore.
- Se non dichiarato si eredita dal genitore. Un capostipite che non dichiara nulla vale «no».
- Per due status si risale al primo antenato in comune e si applica il suo valore. Uno status e un suo discendente hanno come antenato comune lo status stesso.
- «Sì» → convivono. «No» → ne resta uno solo.
- Due status senza antenati in comune convivono sempre.
- Con più antenati comuni alla stessa distanza (status con due genitori) vale «no» se anche uno solo lo dice.
- Il motore non guarda il nome di nessuno status o famiglia.

**Chi resta quando non possono convivere.**
1. Il derivato, se uno dei due discende dall'altro.
2. Altrimenti quello con la priorità più alta.
3. A parità, il nuovo arrivato.

L'altro viene tolto con l'operazione `rimuovi`.

**Priorità ed eccezione.**
- Ogni status ha una `priorità` (intero, predefinito 1): numero più basso, precedenza più alta. Si eredita come `unibile`.
- La regola di ramo ha priorità 1.
- Uno status può dichiarare l'eccezione «si unisce comunque», con una priorità propria. Se è più alta di quella della regola, convive anche dove il ramo dice «no». A parità vince «no».
- Un'abilità passiva può dare la stessa eccezione agli status applicati da chi la possiede. Il valore sta sull'istanza.
- Non esiste l'eccezione opposta («non si unisce mai»).

**Stesso status riapplicato.** Non passa dalla regola di ramo: segue la logica degli stack esistente.

**Status che si contraddicono.**
- Due status di rami diversi che insieme producono un altro effetto si descrivono con una regola di combinazione (D12): «Assiderato» + «Scottato» → «Ustione da freddo».
- Estensione a D12: il risultato può essere vuoto. Accettata la combinazione, i due status vengono rimossi e non nasce nulla.
- Le combinazioni restano proposte tramite richiesta, non automatiche.
- Regola di ramo e combinazioni sono indipendenti. Nessuna incompatibilità automatica fra status «opposti».

**Migrazione.**
- Il campo categoria sparisce: ogni categoria diventa uno status capostipite e i suoi status ne diventano derivati. «Forma» vale «no». **La conversione si propone all'autore prima di eseguirla.**
- Si elencano all'autore gli alberi di status esistenti e, per ciascuno, se con queste regole il comportamento cambia rispetto a oggi.
- **Conversione confermata dall'autore il 26/11/2026**: [PROPOSTA_D122.md](archivio/PROPOSTA_D122.md). Il campo `categoria` sparisce; «Forma» dichiara `unibile` = no; l'operazione `trasforma` sparisce (una trasformazione è l'applicazione di uno status derivato da «Forma»); gli status possono avere più genitori (`status_genitore`).

**Test.** La simulazione dell'autore, aggiornata con la regola «chi resta», diventa test. Albero di riferimento:
- Afflizione (sì) → Veleno (no) → Veleno debole, Veleno forte
- Afflizione (sì) → Tossina (no) → Tossina nera
- Forma (no) → Lupo, Drago, Rana
- Ustione da freddo ← Assiderato, Scottato (due genitori)

| Caso | Atteso |
|---|---|
| Veleno debole, poi Veleno forte | resta il forte |
| Veleno forte, poi Veleno (genitore) | resta il forte |
| Veleno forte, poi Veleno debole, stessa priorità | resta il debole |
| Stesso caso, forte con priorità più alta | resta il forte |
| Veleno forte, poi Tossina nera | convivono |
| Veleno, poi Veleno | logica degli stack |
| Lupo, poi Drago | resta il Drago |
| Lupo e Drago resi unibili a priorità 0 | convivono |
| Tossina, poi status del ramo con eccezione a priorità 0 | convivono |
| Stessa eccezione a priorità 1 | resta il nuovo |
| Assiderato, poi Scottato | convivono; richiesta di combinazione |
| Assiderato e Scottato, poi Ustione da freddo | resta l'ustione |
| Ustione da freddo, poi Assiderato | resta l'ustione |
| Due genitori discordi (uno «sì», uno «no») | ne resta uno |

## D123 — «Provocazione» e «Legame» restano status; il «chi» non serve sulle passive

Risponde alla domanda 1 di DOMANDE_IN_SOSPESO «Dopo D113–D122» («No, resta com'è»).
- «Provocazione» e «Legame» descrivono una relazione nel tempo fra due creature: sono status, e il «chi» sta sull'istanza (chi l'ha applicato).
- Un'abilità passiva può farli scattare, non contenerli. «Guardiano» = passiva con innesco «quando vieni colpito» che applica «Provocazione» a chi ha colpito.
- Un legame permanente (famiglio ed evocatore) è uno status applicato quando la relazione nasce.
- Il rifiuto dell'editor resta, come caso della regola generale di D121: un comportamento che richiede un dato non si salva senza.
- **Aura.** È un'abilità passiva di chi la possiede. Agli altri arriva uno status che porta i bonus e ricorda la sua origine (D55). I compagni non possiedono la passiva: portano lo status.
- Pezzi verificati nel codice il 27/11: «chi mi ha colpito» esiste (con l'innesco «quando viene colpito» un effetto a bersaglio singolo va su chi ha colpito, e lo status ha per fonte il proprietario della passiva); «me e i miei alleati» esiste solo in scontro (lato alleato, forma tutti); la durata legata all'origine non esiste. I pezzi mancanti sono D124–D126.

**Test.**
- «Guardiano»: il personaggio viene colpito → chi l'ha colpito riceve «Provocazione» rivolta verso di lui.
- Un paladino con «Aura» e due compagni → i tre hanno lo status. Il paladino cade → lo status sparisce dai compagni.
- Una passiva con comportamento «Provocazione» o «Legame» → l'editor la rifiuta e indica lo status.

## D124 — Durata «finché l'origine lo mantiene»

> **Precisata da D190 e D192.** Ciò che applica una passiva non si smette; uno in scontro e l'altro no non sono insieme.

Pezzo nuovo, chiesto da D123.
- Terzo tipo di durata, accanto a «secondi» e «perenne».
- Si sceglie quando lo status viene applicato, non sul catalogo. La definizione può suggerirla come valore predefinito.
- L'istanza ricorda la propria origine (D55).

**Quando si toglie.** Da solo, con l'operazione `rimuovi`, quando l'origine:
- muore;
- perde l'abilità che lo mantiene;
- smette volontariamente di mantenerlo;
- non è più insieme al portatore (D126).

**Precisazioni.**
- La fine di uno scontro non toglie nulla di per sé: se origine e portatore restano insieme, lo status continua (D126).
- Il tempo che passa non lo fa scadere.
- Il Master può sempre toglierlo o cambiarne la durata a mano, come per ogni status.
- Morte e riposo del portatore valgono come per gli altri status.

**Test.**
- Paladino con «Aura» e due compagni: lo scontro finisce → lo status resta sui tre.
- Il paladino cade → lo status sparisce dai compagni.
- Il paladino perde l'abilità «Aura» → lo status sparisce da tutti.

## D125 — Il gruppo

Pezzo nuovo, chiesto da D123.
- Entità «gruppo»: l'elenco di chi viaggia insieme. Lo compone e lo modifica il Master.
- Possono farne parte tutti i portatori: PG, PNG e creature (un famiglio, un alleato di passaggio).
- Un portatore sta in un solo gruppo alla volta, oppure in nessuno.
- Non ha altre proprietà: niente inventario comune, gerarchie o regole proprie.

**A cosa serve.**
- Fuori dagli scontri, «alleati» sono i membri del proprio gruppo. In scontro resta il lato alleato, come oggi.
- «Insieme al portatore» per D124 (vedi D126). Chi esce dal gruppo smette di mantenere gli status che vi aveva portato e perde quelli mantenuti dagli altri.
- Il riposo del gruppo e la scelta dei personaggi per `avanza_tempo` propongono i membri del gruppo, modificabili.

**In scontro.** Un'abilità passiva senza innesco («sempre») raggiunge anche gli alleati che entrano nello scontro dopo il suo inizio.

**Migrazione.** Un gruppo iniziale, «Gruppo di Alba Chiara», con gli 8 PG (Kelvin, Eric, Corax, Deniel, Connor, Dante, Kyle, Lock), senza PNG. Modificabile. (Confermato dall'autore il 27/11/2026: oggi nessun dato lega i PG a una campagna, e la campagna è una sola.)

**Test.**
- Paladino con «Aura» e due compagni nello stesso gruppo, fuori dallo scontro → i tre hanno lo status.
- Un compagno viene tolto dal gruppo → perde lo status.
- Un alleato entra nello scontro al terzo turno → riceve lo status.

## D126 — Che cosa vuol dire «insieme»

> **Precisata da D192.** Uno in scontro e l'altro no non sono insieme; la portata è un pezzo del bersaglio.

> **Precisata da D133.** La frase sulla chiusura dello scontro riguarda il meccanismo di D124: la chiusura non toglie
> uno status per la sua durata o per chi l'ha applicato. Uno status con il comportamento «finisce con lo scontro» (D51) si
> toglie comunque.

- Fuori dagli scontri: due portatori sono insieme se sono nello stesso gruppo. Ognuno è insieme a sé stesso.
- In scontro: sono insieme finché nessuno dei due esce.
- Nuova azione del Master: «esce dallo scontro» (fuga o uscita). Oggi non c'è: l'unico modo di lasciare uno scontro è andare a terra.
- **Chiusura di uno scontro.** Riguarda solo gli status con durata «finché l'origine lo mantiene» (D124): restano quelli la cui origine è nello stesso gruppo del portatore, gli altri si tolgono. Gli status con durata in secondi o perenni non vengono mai toccati dalla chiusura di uno scontro, chiunque li abbia applicati.

**Test.**
- Fine scontro: l'aura mantenuta dal paladino del gruppo resta.
- Fine scontro: un'aura mantenuta da un nemico sparisce.
- Fine scontro: un veleno da 60 secondi applicato da un nemico resta.
- Un combattente «esce dallo scontro»: gli status che manteneva sugli altri spariscono.

## D127 — Nessun danno senza tipo

Risponde alla domanda 2 di DOMANDE_IN_SOSPESO «Dopo D113–D122» («Sì, dato obbligatorio»).
- Il comportamento «danno a turno» richiede il tipo di danno, come ogni altro danno. Senza, non si salva.
- Il tipo è un riferimento per id: una sfera, un dominio, uno status, oppure un tipo di sistema (fisico, magico, puro).
- Il danno puro è una scelta esplicita di chi crea l'abilità, mai il valore usato quando il dato manca. Lo stesso per «magico»: oggi è il valore che un effetto «danno» prende se nessuno sceglie il tipo, e smette di esserlo.
- Le resistenze si applicano secondo il tipo dichiarato.
- Vale per ogni comportamento che infligge danno, su abilità passive, attive e status.
- **Un tipo solo (eccezione a D121, «il dato è una lista»).** Verificato nel codice il 27/11: un danno ha sempre un tipo solo (la formula ne porta uno, `deal` ne riceve uno). Non si introduce il danno a più tipi. Le resistenze restano liste.
- Dati veri: nessuna abilità salvata infligge danno; i tre status con danno a turno (Veleno, Bruciatura, Sanguinamento) hanno già il tipo. Nulla da convertire.

**Test.** «Aura bruciante» (10 danni da fuoco a turno) su un bersaglio con resistenza al fuoco → danno ridotto. Stessa aura con tipo «puro» → danno pieno.

## D128 — Il danno riflesso ha un tipo, come dato del comportamento

- Chi crea lo status o la passiva con «danno riflesso» sceglie il tipo, obbligatorio come per il danno a turno (D127).
- Le resistenze di chi colpisce si applicano a quel tipo.
- Oggi il riflesso toglie vita direttamente, senza tipo, resistenze né scudi: smette di farlo.

## D129 — La quota del legame conserva il tipo del colpo

- La quota di danno che passa al legato conserva il tipo del colpo originale. Le resistenze del legato vi si applicano.
- La quota si calcola come oggi, dopo le resistenze del bersaglio. L'effetto combinato delle due riduzioni è voluto.
- Se il colpo è puro, anche la quota lo è.
- Il danno arrivato tramite un legame non viene mai trasferito di nuovo da un altro legame: nessun ciclo fra legami reciproci o in catena.
- La quota trasferita è danno subìto, non un colpo: non fa scattare gli inneschi «quando vieni colpito» di chi la riceve.

**Test** (colpo da 100 di fuoco, legame 30%):
- bersaglio e legato con resistenza al fuoco 50% → 35 e 7,5;
- legato immune al fuoco → 35 e 0;
- A legato a B e B legato ad A → il danno passa una sola volta e il calcolo termina.

## D130 — L'esecuzione non è un danno

- Sotto la soglia, l'esecuzione porta la vita del bersaglio a zero. Non infligge danno e non ha un tipo.
- Si toglie dal codice il valore fisso «vita + 1 di danno puro».
- Non essendo un danno: le resistenze non si applicano, nessuna quota passa tramite «Legame», non scattano gli inneschi legati al danno subìto.
- Restano gli effetti che agiscono sulla morte. **Salvavita**: oggi ferma l'esecuzione (il bersaglio resta a 1 HP e lo status si consuma); si mantiene. Restano anche gli inneschi della morte («quando muore», «quando uccide», «quando muore un alleato»).
- Chi vuole un colpo che le resistenze possono ridurre lo descrive come un danno con il suo tipo, non come un'esecuzione.
- Conseguenza da rivedere: oggi «Invulnerabile» (non subisce danni) ferma l'esecuzione, perché passa dal danno. Con D130 non la ferma più.

**Test.** Bersaglio sotto la soglia con resistenza totale a ogni tipo di danno → l'esecuzione lo porta a zero.

## D131 — «Alla scadenza applica» contiene un'applicazione di status completa

Risponde alla domanda 3 di DOMANDE_IN_SOSPESO «Dopo D113–D122» («Sì», con la forma che esiste già).
- «Alla scadenza applica» contiene un'applicazione di status completa, la stessa forma di ogni altro veicolo (D4): status, durata, stack, intensità, probabilità.
- Non si aggiungono i campi uno alla volta e non si crea una forma ridotta per questo caso.
- I campi vuoti si comportano come oggi: lo status arriva con uno stack e intensità 0. «All In → Sfortuna» resta invariato.
- La durata può essere di tutti e tre i tipi: secondi, perenne, finché l'origine lo mantiene (D124).
- L'origine dello status che arriva è la stessa dello status scaduto.

**Test.** «Veleno» che alla scadenza applica «Debolezza», intensità 20%, durata un'ora → alla fine del veleno il portatore ha Debolezza al 20% per un'ora.

## D132 — Un effetto aggiunto non porta le concessioni

Risponde alla domanda 4 di DOMANDE_IN_SOSPESO «Dopo D113–D122» («No, per ora no»).
- Un effetto aggiunto (D120) porta sull'istanza solo ciò che lo status aggiunto fa da sé: comportamenti e modificatori.
- Non porta ciò che quello status concede (D81). Chi vuole anche le concessioni applica lo status vero e proprio, come secondo status.
- Nessuna opzione «porta anche le sue concessioni».
- **Editor.** Quando si aggiunge come effetto uno status che ha concessioni, un avviso lo segnala: «le abilità concesse da questo status non verranno trasmesse».


## D133 — Ciò che finisce con lo scontro si toglie alla chiusura, qualunque sia la durata

Risposta dell'autore del 27/11/2026, al conflitto fra D51 e D126 emerso riscrivendo le regole degli status (`REGOLE/status.md`).
- Vale D51: uno status con il comportamento «finisce con lo scontro» (oggi Legame e Provocato, e ciò che ne deriva) si toglie alla chiusura dello scontro, anche se la sua durata è in secondi o perenne.
- D126 resta per il resto: la chiusura non toglie uno status per la sua durata o per chi l'ha applicato; tocca gli status «finché l'origine lo mantiene» come dice D126.
- È un comportamento dello status, non un'eccezione per nome (D119).

**Test.** «Provocato a morte» (derivato di Provocato) dato per 600 secondi → alla chiusura dello scontro si toglie; «Sonno» per 600 secondi resta.

## D134 — Confermate le proposte di costruzione di D113

Risposta dell'autore del 27/11/2026 («Confermo»), emersa riscrivendo le regole dei modificatori (`REGOLE/modificatori.md`).
- **Contributo di una statistica**: bersaglio dei modificatori con due parametri, `fattore` (moltiplica il contributo; base 1) e `divisore` (sostituisce il divisore della formula; vuoto = quello della formula). Contributo = valore × fattore / divisore.
- **Alla scadenza applica**: si applica solo quando un'istanza scade per durata. Tolta prima del tempo (a mano, dissolta) non applica nulla. La forma dell'applicazione è quella di D131.

**Test.** Re dei Giochi raddoppia il contributo della Fortuna, All In lo rende integrale, Sfortuna lo rovescia; «All In» tolto prima del tempo non dà la Sfortuna, dentro e fuori dagli scontri.

## D135 — Cambiare una fonte vale per tutti; un premio a uno solo si dà a lui

Risposta dell'autore del 27/11/2026 alla domanda 1 del riordino delle regole.
- Una concessione aggiunta a una fonte (la classe Guerriero ora dà anche «Spada» al grado II) vale per chiunque abbia quella fonte, anche per chi la aveva già: è la fonte che cambia.
- Un premio per un solo personaggio («Kelvin ha giocato bene») non si scrive sulla fonte: si dà a quel personaggio direttamente.
- Precisa D6 («non si riassegna in automatico») e D80.

## D136 — Un'abilità vincolata va e viene con la sua fonte

Risposta alla domanda 2 del riordino.
- Il Master non toglie a mano un'abilità vincolata lasciando la fonte: per toglierla si toglie la fonte, o si cambia la concessione sulla fonte (D135).
- Precisa D80 («il Master può dare o togliere a mano qualsiasi cosa»): vale per ciò che non è vincolato.

## D137 — Il dio è una fonte; la devozione

Risposta alla domanda 3 del riordino.
- Il dio è una fonte, come una classe: ha le sue concessioni (miracoli, abilità, status), vincolate o no.
- Pezzo nuovo, **devozione**: il Master rende un PG o un PNG devoto di un dio, come assegna un titolo. Un personaggio può essere devoto di più dei. Finché è devoto riceve le concessioni del dio, con le regole di ogni concessione.
- Completa D16 («lo concede il dio») e la lista delle fonti di D113.

## D138 — Il blocco non riduce ciò che passa oltre X

Risposta alla domanda 4 del riordino. Conferma il comportamento del programma (scelta 2002).
- Con l'abilità padroneggiata bloccata, i punti che passano oltre X pesano su chi li riceve come se fossero dati a lui. Spada X bloccata al III, +10 → nuova Spada al I, 10%.

## D139 — Arrivare a X apre la richiesta di specializzazione, qualunque sia la via

> **Precisata da D149 e D150.** Una richiesta alla volta per istanza; un insight annullato chiude la sua richiesta.

Risposta alla domanda 5 del riordino. Estende D66.
- La richiesta di specializzazione si apre quando un'istanza arriva a X: portata dal Master, con un insight o con la salita.

## D140 — La Fede data dagli oggetti conta nella potenza

Risposta alla domanda 7 del riordino.
- La Fede è una statistica come le altre: nella potenza di un miracolo conta tutta, oggetti compresi.

## D141 — Un dio senza dominio prende «Luce»

> **Rivista da D152.** Ogni dio ha un dominio suo, derivato da un altro: un dio nuovo nasce con un dominio suo derivato da Luce, non nel dominio «Luce».

Risposta alla domanda 8 del riordino.
- Ogni dio ha un dominio, e lo assegna il Master. Un dio creato senza dominio prende «Luce»; il Master lo cambia.
- Dati veri del 27/11/2026: tutti gli 8 dei hanno un dominio («Luce» o «Ombra»).

## D142 — I modificatori della potenza agiscono dopo il grado

Risposta alla domanda 9 del riordino. Conferma il comportamento del programma (scelta 1129).
- Potenza = (1 + c × (grado − 1)) × (a + b × Fede); i modificatori della potenza agiscono sul risultato. Un «+50 potenza» vale +50 a ogni grado.

## D143 — Anche i PNG hanno talenti

Risposta alla domanda 10 del riordino.
- Un PNG può avere talenti, con le stesse regole dei PG. Le creature no.

## D144 — Il Master può scrivere direttamente rami, specializzazioni e varianti

Risposta alla domanda 11 del riordino. Precisa D2 («nessuna scrittura diretta»).
- La richiesta è la via normale perché nascano un ramo, una specializzazione o una variante; il Master può anche scriverli direttamente, senza richiesta.

**Domanda 6 del riordino** (moltiplicatore dei rami per un'abilità bloccata sotto X): il caso non esiste. Un ramo nasce solo alla chiusura di un ciclo, a X (D2).

## D145 — Un dio può concedere il miracolo di un altro dio

Risposta dell'autore del 28/11/2026 ai punti da rivedere di D135–D144 (punto 1).
- Ciò che un dio concede non ha limiti: anche il miracolo di un altro dio (D119).

## D146 — La devozione la assegna il Master

Punto 2. Nessuna richiesta di devozione: la assegna e la toglie solo il Master.

## D147 — Devozione e favore del dio sono separati

Punto 3. Un personaggio può servire un dio con cui ha un rapporto conflittuale: la devozione (ciò che il dio concede) e il favore (la reputazione con il dio) restano due cose distinte.

## D148 — Gli dei li gestisce il Master; il giocatore vede le devozioni del suo PG

Punto 4. Dei e devozioni (anche dei PNG) li gestisce solo il Master. Il giocatore vede a chi è devoto il suo PG, senza poterlo cambiare.

## D149 — A X si ha diritto alla specializzazione, una richiesta alla volta

Punto 5. Precisa D139.
- Un'istanza personale a X ha diritto alla specializzazione: la richiesta si apre.
- Se una richiesta di specializzazione per quell'istanza è in attesa, non se ne crea un'altra.
- Dopo un rifiuto l'istanza, ancora a X, ne ha di nuovo diritto: alla scrittura successiva del suo grado la richiesta si riapre.

## D150 — Un insight annullato chiude la sua richiesta

> **Estesa da D154.** Ogni ritorno sotto X chiude la richiesta, anche quando il Master abbassa il grado a mano.

Punto 6. Se si annulla un insight che aveva portato un'istanza a X e l'istanza torna sotto X, la richiesta di specializzazione aperta per lei si chiude. Se l'istanza tornerà a X se ne aprirà una nuova (D149).

## D151 — A chi è intestata una richiesta aperta da sola

Punto 7.
- Una richiesta che il programma apre da solo (D139) è intestata, in mancanza d'altro, al primo Master.
- Chi la apre può indicare un altro Master: la richiesta eredita l'id di quel Master.

## D152 — Il dominio: un albero come le sfere, un dominio per dio

> **Precisata da D155, D156, D157 e D158.** Niente flag «originario»; archiviazione separata con avviso; genitore di partenza; nome del dominio obbligatorio.

Punto 8. Rivede D141.
- Il dominio è una voce del catalogo con un genitore, come una sfera: forma un albero. Ogni dominio appartiene a un solo dio, e ogni dio ha il suo dominio.
- «Luce» è il dominio di Luxor, «Ombra» quello di Umbranis. Gli altri dei sono loro figli e hanno domini derivati: Solaria «Sole», Verdania «Natura», Ferrum «Forgia» (da Luce); Morteus «Morte», Tempestus «Tempesta», Venenum «Sussurro» (da Ombra). I nomi vengono dagli epiteti e sono valori di partenza: il Master li rinomina. «Sussurro» e non «Veleno», per non avere due tipi di danno con lo stesso nome dello status «Veleno».
- Vale la derivazione (D41): il danno del dominio di Solaria è anche danno di Luce, e una resistenza alla Luce lo riduce.
- Un dio nuovo nasce con un dominio suo, derivato da Luce; il Master cambia da chi deriva e il nome. Il dominio di un dio non si toglie (D141).

## D153 — Una richiesta che non ha più motivo si chiude come «ritirata»

Risposta dell'autore del 28/11/2026 ai punti da rivedere di D145–D152 (punto 1). Precisa D24.
- «Ritirata» vale anche per una richiesta che si chiude da sola perché il suo motivo non c'è più (D150), chiunque l'abbia aperta.

## D154 — Sotto X la richiesta di specializzazione si chiude, per qualunque via

Punto 2. Estende D150.
- Quando un'istanza torna sotto X, per qualunque via (insight annullato, il Master che abbassa il grado a mano), la sua richiesta di specializzazione aperta si chiude.

## D155 — Il flag «originario» dei dei si toglie

Punto 3. È originario il dio il cui dominio non ha genitore: lo dice l'albero dei domini (D152). Il campo `originario` si toglie.

## D156 — Dio e dominio si archiviano separati, con avviso e proposta

Punto 4.
- Dio e dominio si archiviano e si ripristinano separatamente.
- Archiviando o ripristinando un dio, l'editor avvisa e propone di fare lo stesso con il suo dominio; e viceversa. Decide il Master.

## D157 — Da quale dominio deriva un dio nuovo

Punto 5. Precisa D152.
- Un dio nuovo deriva da «Luce» se c'è e non è archiviato; altrimenti da un altro dominio radice (senza genitore) non archiviato. Il Master cambia il genitore.

## D158 — Senza dominio non esiste il dio

> **Rivista da D466** (05/12): il dio nasce dal solo nome; senza dominio finché il Master non lo scrive.
> **Torna in vigore con D475** (05/12, dopo il blocco 3): ogni dio ha il suo dominio, obbligatorio alla creazione.

Punto 6. Precisa D152.
- Creando un dio, il nome del suo dominio è obbligatorio: senza, il dio non si salva. Nessun nome di partenza.

## D159 — Le categorie degli oggetti classificano soltanto

> **Completata da D169.** Munizioni sotto Equipaggiamento; nuova macro categoria Libri.

Risposta dell'autore del 28/11/2026 all'analisi della sua tassonomia degli oggetti (decisione 1 di 4).
- Le categorie degli oggetti sono un albero di voci del catalogo, aperto e curato dal Master: macro categoria → sotto categoria → definizione dell'oggetto → istanza (D1, D6).
- Servono a classificare, raggruppare e filtrare. Nessun comportamento dipende dalla categoria: quali slot occupa un oggetto, se si consuma, se è denaro lo dicono pezzi dell'oggetto, mai il nome della categoria (D112, D119).
- Tassonomia di partenza dell'autore (seed, modificabile):
  - **Equipaggiamento** → Armi (a una mano, a due mani, ad asta, da tiro, da lancio, magiche); Armature (leggere, medie, pesanti); Scudi; Accessori (anelli, collane, amuleti, bracciali, cinture, orecchini, talismani, mantelli, spille).
  - **Consumabili** → pozioni, cibo e bevande, pergamene magiche, consumabili utilitari, tinture alchemiche.
  - **Materiali** → risorse grezze, materiali raffinati, componenti di creature, componenti arcane.
  - **Reagenti** → catalizzatori, polveri arcane, essenze elementali, incensi rituali, sigilli magici.
  - **Strumenti** → strumenti di raccolta, strumenti di lavorazione.
  - **Reliquie** → chiavi, sigilli, mappe, artefatti antichi.
  - **Valori** → monete, lingotti monetari, voucher, contratti, licenze.
  - **Arredi** → mobili, decorazioni, trofei, illuminazione, tappeti, librerie.
  - **Pet Items** → uova, sigilli di evocazione, equipaggiamento per pet, cibo per pet, armature per mount.

## D160 — Una voce può stare sotto più categorie

Decisione 2 di 4.
- Una categoria o un oggetto può avere più genitori, come abilità e status (D99, D122). Una spada magica a una mano sta sia in «Armi a una mano» sia in «Armi magiche»: «magica» è una natura, non una forma.

## D161 — Il denaro è un oggetto con quantità; il valore è un pezzo, per ora solo contratto

Decisione 3 di 4.
- Le monete sono oggetti del catalogo (categoria Valori → Monete) con una quantità. Si portano, si scambiano, si perdono e si consumano come ogni oggetto.
- Le colonne `corone` e `scellini` della scheda spariscono. Gli inventari di oggi non si allineano: si azzerano con il resto dei dati dei personaggi (D59).
- Un oggetto non è denaro perché sta nella categoria Monete: la categoria classifica soltanto (D119, D159).
- **Il valore** (pezzo nuovo, solo contratto). Senza sapere quanto vale un oggetto non si fa il totale della borsa, non si dà il resto, non si paga con monete diverse.
  - Il valore è una proprietà della definizione dell'oggetto: un numero in un'unità di conto. Vale per qualsiasi oggetto, non solo per le monete (un lingotto, una gemma).
  - Unità di conto: per ora la corona. Una Corona vale 1; uno Scellino vale la frazione di corona che il Master gli scrive.
  - Contratto, da non costruire ora: si fissano nome e significato del campo, così che oggetti e prezzi scritti da adesso siano già compatibili. Niente calcoli, totali, resto o pagamenti finché il passo degli oggetti non li chiede.
  - Intanto il valore si può scrivere sulla definizione ma il programma non lo legge. Pagare vuol dire consumare a mano la quantità di monete.
  - Da decidere quando si costruisce: se l'unità di conto resta fissa o diventa una voce del catalogo (valute di regni diversi); se un'istanza può valere diversamente dalla sua definizione (una moneta antica, un oggetto danneggiato).

## D162 — Tutte le famiglie entrano nel catalogo; il loro uso arriva con i loro sistemi

Decisione 4 di 4.
- Tutte le macro categorie di D159 si creano subito: i loro oggetti si catalogano e si possiedono.
- Il loro uso arriva con i rispettivi sistemi, come contratto: Materiali, Reagenti e Strumenti con il crafting e le professioni; Arredi con un portatore che non è un personaggio (casa, sede di gilda); Pet Items con famigli e cavalcature come entità.

## D163 — Definizione e istanza di un oggetto

Risposta dell'autore del 28/11/2026, punto 1 degli oggetti.
- **Definizione** (uguale per tutte le copie): nome, descrizione, categorie, slot che occupa, ciò che concede, requisiti, valore, peso, durabilità massima, se si impila.
- **Istanza** (la copia di un portatore): chi la porta, quantità, durabilità attuale, se è indossata e in quale slot.
- **Contratto, da costruire con l'incantamento:** una copia può avere un nome dato dal giocatore, una rarità propria e potenziamenti propri. Si incanta l'istanza, non la definizione.

## D164 — Quando vale ciò che un oggetto concede

Punto 2 degli oggetti.
- Ogni concessione di un oggetto dichiara quando vale: **mentre è indossato** oppure **mentre è posseduto**. L'editor propone «indossato»; «posseduto» è una scelta esplicita, e l'editor avvisa che l'abilità vale anche dalla borsa.
- La condizione decide quando l'istanza dell'abilità esiste, come per le altre concessioni. Il motore non chiede da dove viene.
- La stessa abilità concessa da più oggetti è una sola istanza: nessun accumulo dalle copie. Abilità diverse da oggetti diversi si sommano, sotto il tetto (D116).
- Ciò che si usa e si consuma (una pozione) non è una concessione: è l'uso dell'oggetto, scritto sulla definizione (D166).

## D165 — L'arma in scontro

> **Completata da D175.** Con un'arma pronta l'attacco base sparisce.

Punto 3 degli oggetti.
- L'attacco con un'arma è l'uso dell'arma, scritto sulla sua definizione come una meccanica: formula di danno e tipo di danno, obbligatorio (D127).
- Chi impugna due armi ha due attacchi da scegliere, uno per arma. Quanto vale la seconda mano lo dice un'abilità (per esempio un talento «Doppia impugnatura»), non una regola.
- Senza armi resta l'attacco base.

## D166 — L'uso di un oggetto e il consumo

> **Completata da D174.** L'uso può essere un incantesimo, al grado scritto sull'oggetto.

Punto 4 degli oggetti.
- L'uso di un oggetto (bere una pozione, leggere una pergamena, colpire con un'arma) è scritto sulla definizione, come una meccanica, e segue le regole di ogni azione: tipo di azione, ricarica, bersagli.
- L'uso dichiara quanto consuma: «consuma 1» oppure niente. Arrivata a zero la quantità, l'istanza sparisce.
- Le cariche (una bacchetta da 5 usi) sono la quantità dell'istanza, oppure una carica sull'istanza che si ricarica come ogni ricarica (D73).

## D167 — Durabilità e peso: contratto

Punto 5 degli oggetti.
- La durabilità resta un dato mostrato: quando scende e che cosa succede a zero si decide con riparazione e crafting.
- Il peso resta un dato: la regola del carico si decide in seguito.

## D168 — Dare e scambiare oggetti

> **Completata da D180.** Il giocatore passa ad altri PG e butta gli oggetti del suo personaggio.

Punto 6 degli oggetti.
- Con la migrazione degli oggetti: il Master dà un oggetto del catalogo a un portatore, e un'istanza passa da un portatore a un altro (scambio, furto, bottino raccolto).
- Contratto, dopo: il bottino tirato che produce oggetti veri, e i negozi.

## D169 — Munizioni e libri nella tassonomia

Punti 7 e 9 degli oggetti. Completa D159.
- Munizioni: sotto categoria di Equipaggiamento.
- Libri: nuova macro categoria (libri abilità, grimori, tomi, diari). I libri abilità restano il contratto di D18.

## D170 — Una fonte può concedere oggetti; l'equipaggiamento iniziale è una concessione

Punto 8 degli oggetti.
- Una fonte (classe, razza, titolo, dio…) può concedere oggetti: una concessione non vincolata, consegnata una volta quando si riceve la fonte (D80), con la quantità.
- L'equipaggiamento iniziale della classe non è più un campo a sé: è una concessione di oggetti, scritta nello stesso editor delle altre concessioni.
- Completa il punto «una fonte che concede un'altra fonte» per gli oggetti.

## D171 — La difesa dell'armatura è un parametro delle formule

Domanda 1 sugli oggetti (DA_RIVEDERE «Oggetti»).
- Difesa, Difesa magica e Blocco hanno un parametro «dell'armatura»: difesa dell'armatura, difesa magica dell'armatura, blocco dello scudo. Vale 0 se nessuna fonte lo dà.
- Le passive di un'armatura o di uno scudo fanno `somma` su quel parametro, non sul valore finale.
- Le formule fanno crescere il parametro come prima: Difesa = VIT/10 + difesa dell'armatura × (1 + VIT/100); Difesa magica = INT/10 + difesa magica dell'armatura × (1 + INT/100); Blocco = blocco dello scudo + STR/40, solo se il blocco dello scudo è più di 0. Restano il tetto e l'ordine dei modificatori.
- Supera la scelta 3140 (la somma fissa sul valore).

## D172 — Per un oggetto l'editor propone «vincolata»

Domanda 2 sugli oggetti. Precisa D80 per gli oggetti.
- Le concessioni di abilità e status di un oggetto partono da «vincolata»: tolto l'oggetto (o non più posseduto), ciò che concede sparisce.
- Il Master può sempre scegliere «non vincolata». Le altre fonti restano come sono (D80).
- Le concessioni di oggetti restano mai vincolate (D170).

## D173 — Una concessione non vincolata di un oggetto si consegna una volta sola per tipo di oggetto

> **Precisata da D184 e D185.** Un limite scritto vale al posto di «una volta»; vale anche per le «Statistiche che dà».

Domanda 3 sugli oggetti. Precisa D90 per gli oggetti.
- Una concessione non vincolata di un oggetto si consegna solo la prima volta che il personaggio entra nello stato dichiarato (indossato o posseduto) con un oggetto di quella definizione.
- Togliere e rimettere l'oggetto, o indossare un'altra copia della stessa definizione, non consegna di nuovo.
- Supera la scelta 3104.

## D174 — L'uso di un oggetto può essere un incantesimo, al grado scritto sull'oggetto

> **Completata da D182 e D183.** Anche un miracolo, con la Fede di chi lo usa; niente overcast da un oggetto.

Domanda 4 sugli oggetti. Completa D166.
- L'uso di un oggetto può essere qualunque abilità del catalogo che si usa, incantesimi compresi: una pergamena lancia proprio quell'incantesimo.
- La definizione dell'oggetto dice a che grado lancia l'incantesimo. Il grado di chi la usa non conta: anche chi non ha la sfera la può usare.
- Supera in parte la scelta 3150 (solo attive).

## D175 — Con un'arma pronta l'attacco base sparisce

Domanda 5 sugli oggetti. Completa D165.
- Chi ha un'arma pronta attacca con l'arma; l'attacco base resta solo senza armi.
- Chi vuole anche un altro attacco (un pugno) lo riceve da un'abilità.

## D176 — Due oggetti con lo stesso uso condividono la ricarica

Domanda 6 sugli oggetti. Conferma D86 per gli oggetti.
- La ricarica è dell'abilità: due oggetti che hanno come uso la stessa abilità vanno in ricarica insieme.
- Chi vuole ricariche separate scrive due abilità.

## D177 — I requisiti di un oggetto si controllano senza ciò che l'oggetto stesso dà

> **Precisata da D186.** Ciò che l'oggetto ha già consegnato per sempre conta.

Domanda 7 sugli oggetti.
- Il confronto con i requisiti usa i valori del personaggio senza i contributi dell'oggetto di cui si guardano i requisiti.
- I requisiti restano mostrati e non vietano nulla.

## D178 — La categoria di un oggetto è facoltativa

Domanda 8 sugli oggetti. Conferma D6 e D159.
- Un oggetto si salva anche senza categorie: bastano id e nome.

## D179 — Si impilano solo copie con la stessa durabilità

Domanda 9 sugli oggetti. Conferma la scelta 3022.
- Copie di un oggetto impilabile con durabilità attuale diversa restano in pile separate.

## D180 — Il giocatore passa e butta i suoi oggetti

Domanda 10 sugli oggetti. Completa D168.
- Indossare e togliere: il giocatore del personaggio o il Master.
- Il giocatore può passare un oggetto del suo personaggio (o una parte della pila) a un altro PG, e buttarlo (toglierlo dall'inventario).
- Dare un oggetto dal catalogo, e spostare o togliere oggetti di altri portatori, resta del Master.

## D181 — Il valore della copia è contratto

Domanda 11 sugli oggetti. Completa D161 e D163.
- Per ora una copia vale quanto la sua definizione. Se una copia incantata o rovinata vale diversamente si decide con l'incantamento.

## D182 — Un miracolo può essere l'uso di un oggetto, con la Fede di chi lo usa

Scelta 1 nata implementando D171–D180 (DA_RIVEDERE «Oggetti»). Completa D174.
- L'uso di un oggetto può essere anche un miracolo. La sua potenza viene dalla Fede del personaggio che usa l'oggetto, con i suoi modificatori sulla potenza, come se lo invocasse lui; il grado è quello scritto sull'oggetto (D174).
- Chi usa l'oggetto non deve conoscere il miracolo né essere devoto al suo dio.

## D183 — Il grado scritto sull'oggetto vale per ogni uso; niente overcast da un oggetto

Scelta 2. Conferma.
- Il grado dell'uso vale per ogni abilità usata da un oggetto, non solo per gli incantesimi; vuoto vale 1.
- Un incantesimo lanciato da un oggetto non va mai in overcast.

## D184 — Un limite di consegne scritto sostituisce la consegna unica

Scelta 3. Precisa D173.
- Per un oggetto «una volta sola» è il predefinito; se il Master scrive sulla concessione un limite di consegne, vale quello.

## D185 — La consegna unica vale anche per le «Statistiche che dà»

Scelta 4. Precisa D173.
- Una riga di statistica non vincolata di un oggetto si dona una volta sola per definizione, come le concessioni.

## D186 — Per i requisiti conta ciò che l'oggetto ha già consegnato per sempre

Scelta 5. Precisa D177.
- Dal confronto con i requisiti si toglie solo ciò che vale finché si ha l'oggetto (le righe vincolate). Ciò che l'oggetto ha consegnato per sempre è del personaggio e conta.

## D187 — Un bonus scritto nell'editor di un oggetto nasce vincolato

Scelta 6. Precisa D172.
- Il bonus al volo («+5 Forza») di un oggetto è una passiva che l'oggetto concede: nasce vincolato, e il Master può scegliere «non vincolato».

## D188 — Si passa un oggetto a qualunque altro PG

Scelta 7. Precisa D180.
- Il giocatore può passare un oggetto del suo PG a qualunque altro PG, anche fuori dal gruppo.

## D189 — «Invulnerabile» ferma solo i danni

Punto non deciso di status (DA_RIVEDERE «D123–D132»). Conferma D130.
- Il comportamento «invulnerabile» vuol dire «non subisce danni». L'esecuzione non è un danno e non la ferma; la ferma il Salvavita.

## D190 — Ciò che applica una passiva non si smette

Punto non deciso di abilità, status e tempo (DA_RIVEDERE «D123–D132», punto 8). Precisa D124.
- «Smette volontariamente di mantenerlo» vale per ciò che mantiene un'abilità attiva (prolungata). Una passiva che si può spegnere è un'attiva prolungata: non sono la stessa cosa.
- Ciò che applica una passiva (un'aura) si toglie solo negli altri casi di D124 (l'origine muore, perde l'abilità, non è più insieme al portatore) o a mano dal Master.

## D191 — Il danno puro ignora ogni riduzione

Punto non deciso di modificatori (D121). Conferma il programma.
- Nessuna resistenza riduce il danno puro, nemmeno «ogni tipo di danno» né quelle fisse della scheda; ignora scudi, blocco e difesa.
- Ciò che lo aumenta vale: vulnerabilità e Marchio.

## D192 — Uno in scontro e l'altro no non sono insieme; la portata è un pezzo del bersaglio

Punto non deciso di tempo e durate (DA_RIVEDERE «D123–D132», punto 9). Precisa D126.
- Se uno dei due è in uno scontro e l'altro no, non sono insieme: uno status «finché l'origine lo mantiene» si toglie (D124).
- Pezzo nuovo, la **portata**: una passiva del portatore indica per id le abilità che lo raggiungono ovunque si trovi, anche quando non è insieme a chi le usa. Esempio: un PG diventa re e nomina cavalieri gli altri; il re ha l'abilità «Invoca», che una volta a settimana porta a sé i suoi cavalieri; i cavalieri hanno, dal titolo, la passiva «Convocabile», che indica «Invoca».
- La portata la porta il bersaglio, non l'abilità, e viene da una fonte come ogni passiva (D112).

## D193 — La formula di un effetto può leggere una statistica di chi lo usa

Punto non deciso di miracoli. Completa D113 («Smite»).
- Una formula di un effetto di qualunque abilità può leggere una statistica di chi la usa, indicata per id (Fede, Forza…), con un coefficiente. «Smite» è un'attiva il cui danno fisico cresce con la Fede.

## D194 — L'unità di conto resta la corona

Punto non deciso di oggetti (D161).
- Il valore di ogni oggetto è in corone; le altre monete hanno il loro valore in corone.

## D195 — Una richiesta che non si può più eseguire resta al Master

Punto non deciso di richieste. Conferma il programma.
- Se ciò su cui la richiesta agisce cambia o sparisce, la richiesta resta aperta e nulla cambia; il Master la rifiuta o l'accetta con modifiche. Le chiusure da sole restano quelle di D153 e D154.

## D196 — Chi vede una richiesta

Punto non deciso di richieste. Conferma il programma.
- La richiesta di specializzazione è indirizzata al giocatore del PG; chi ha scritto una richiesta la ritrova da leggere quando cambia; il Master vede tutte le richieste aperte. Nessun altro avviso.

## D197 — Richieste uguali e tetti

Punto non deciso di richieste. Conferma il programma.
- Una combinazione identica ancora in attesa non si ripete; una sola proposta di evoluzione in attesa per abilità; ogni giocatore ha un tetto di richieste aperte e giornaliere.

## D198 — L'effetto a turno di una passiva agisce anche fuori dagli scontri

Punto non deciso di tempo e durate (DA_RIVEDERE «D112», punto 19). Estende D48 alle passive.
- Quando il Master fa passare il tempo fuori dagli scontri, l'effetto a turno di una passiva (danno o cura) scatta per il tempo trascorso, un turno alla volta, come per gli status: tanti scatti quanti turni ci stanno.
- Una passiva non scade: scatta finché il portatore la ha.

## D199 — Un effetto aggiunto a un miracolo può usare la potenza di quel miracolo

Domanda nata implementando D113 (varianti come fonti).
- Un effetto che un'abilità passiva aggiunge a un miracolo in uso (una variante, o qualunque passiva che aggiunge effetti) può avere come base la potenza di quel miracolo.

## D200 — I tipi di danno ammessi in un miracolo

Domanda nata implementando D113. Precisa D41.
- Il tipo di danno di un miracolo, e degli effetti che le sue varianti aggiungono, si sceglie quando lo si scrive e resta quello scritto.
- Si sceglie solo fra i tipi ammessi dal dio del miracolo: i tipi di sistema (fisico, magico, puro), le sfere, il dominio del dio e tutto il ramo che ne deriva. Non i domini fratelli né ciò che deriva da loro.
- Esempio: un dio della luce concede danno di luce e dei domini derivati dalla luce, non di un dominio fratello.

## D201 — L'immunità è un comportamento di una passiva

Domanda 1 del pacchetto A (DA_RIVEDERE «Già deciso, pacchetto A»). Conferma la scelta 3303.
- L'immunità a uno status si scrive come un'abilità passiva con l'elenco degli status.
- Uno status che rende immuni lo fa concedendo quella passiva. Uno status non porta un'immunità sua.

## D202 — Fuori dagli scontri agiscono tutte le passive del portatore

Domanda 2 del pacchetto A. Completa D198.
- Quando uno status si applica fuori da uno scontro (a mano, da una concessione, alla scadenza) o il tempo fa scattare un danno o una cura a turno, agiscono tutte le passive del portatore, come in scontro: resistenze, riduzioni, immunità e le altre.
- Supera la scelta 3303 nella parte «fuori da uno scontro solo l'immunità».

## D203 — Diventare immuni toglie lo status che si ha già

Domanda 3 del pacchetto A. Completa D4 e D41.
- Chi diventa immune a uno status se lo vede togliere, con i suoi derivati, appena l'immunità comincia a valere.

## D204 — Le cariche si contano copia per copia

Domanda 4 del pacchetto B. Precisa D166 e D179.
- Un oggetto con cariche sull'istanza non si impila: ogni copia è un'istanza con le sue cariche.

## D205 — Una creatura guarisce da sola, con i dati della sua specie

Domanda 5 del pacchetto B. Precisa D15 e D29.
- Ogni esemplare vivo vive il tempo che passa e rigenera da sé, anche fuori dal gruppo dei PG e senza che il Master lo scelga. Un boss lasciato a metà non resta a metà.
- Massimi e rigenerazione vengono dai dati della specie nel bestiario, con le formule di tutti, non dall'ultimo scontro.
- **Da progettare**: oggi la specie ha solo livello e rarità (D68). Quali dati ha la specie (statistiche o massimi) e come crescono con livello e rarità si decide in un passo suo. Fino ad allora vale la scelta 3352 (il massimo dell'ultimo scontro).

## D206 — Una voce che non si dà a un personaggio si propone per il catalogo

Domanda 6 del pacchetto B. Conferma la scelta 3381.
- Un giocatore può proporre al Master una voce che non si dà a un personaggio (una specie, una sfera, un contesto, una categoria) senza indicare un suo PG.

## D207 — La statistica di chi usa è un moltiplicatore

Domanda 1 del pacchetto C. Conferma D193.
- Valore × coefficiente × statistica. Con la statistica a 0 l'effetto vale 0.

## D208 — La statistica moltiplica anche le basi «arma» e «incantesimo»

Domanda 2 del pacchetto C. Completa D193.
- Il moltiplicatore della statistica si può aggiungere anche alle basi «arma» e «incantesimo», sopra il loro moltiplicatore fisico o magico.

## D209 — Miracoli analoghi: contratto

Domanda 3 del pacchetto C. Completa D200.
- I miracoli sono esclusivi di un dio; dei diversi hanno miracoli simili, che fanno la stessa cosa per vie diverse (per esempio le cure).
- **Contratto**: un legame fra miracoli analoghi di dei diversi. Cambiando il dio, il miracolo diventerà il suo analogo dell'altro dio. Chi assegna i legami (il Master o un assistente) si decide dopo.
- Fino ad allora vale la scelta 3481: cambiare il dio di un miracolo con uno che non ammette il suo tipo di danno è rifiutato.

## D210 — La potenza del miracolo va solo agli effetti aggiunti

Domanda 4 del pacchetto C. Conferma D199.
- Hanno la potenza del miracolo in uso gli effetti che una passiva aggiunge alla sua azione («al lancio», rider, «dopo un'abilità»). Un innesco («quando vieni colpito», «a inizio turno») no: lì l'effetto con base potenza vale 0.

## D211 — Una variante che concede un'abilità già nel catalogo non si ricontrolla

Domanda 5 del pacchetto C. Precisa D200.
- Il controllo dei tipi di danno del dio vale per ciò che la variante di un miracolo scrive. Se il Master le fa concedere un'abilità già nel catalogo, è una sua scelta e non si ricontrolla.

## D212 — Insieme e portata non decidono i bersagli

Domanda 6 del pacchetto C. Conferma D192.
- «Insieme» e la portata decidono solo se ciò che un'abilità mantiene resta. Non limitano né aprono i bersagli.

## D213 — Una passiva con condizione d'uso agisce solo usando

Domanda 7 del pacchetto C. Conferma D112.
- Una passiva con una condizione d'uso non dà portata e, fuori da un'azione, non fa scattare danni o cure a turno.

## D214 — Fuori dagli scontri scattano anche gli inneschi delle passive

Domanda 1 del pacchetto D (DA_RIVEDERE «Già deciso, pacchetto D»). Completa D202.
- Fuori dagli scontri (uno status applicato a mano o da una concessione, alla scadenza, il tempo che fa scattare un danno o una cura a turno) scattano anche gli inneschi delle passive del portatore, come in scontro: «quando vieni colpito», una soglia di vita e gli altri.

## D215 — Lo scudo di una passiva speso fuori dagli scontri resta speso

Domanda 2 del pacchetto D. Completa D202.
- Ciò che una passiva consuma fuori dagli scontri (uno scudo, un uso) si salva come in scontro, e torna solo con la sua ricarica.

## D216 — Un'immunità con condizione d'uso toglie lo status mentre vale

Domanda 3 del pacchetto D. Completa D203 e D213.
- Un'immunità data da una passiva con una condizione d'uso, mentre vale (durante l'azione), toglie lo status già addosso e i suoi derivati, come ogni immunità (D203).

## D217 — Uno status che è un tratto resta, anche diventando immuni

Domanda 4 del pacchetto D. Precisa D203.
- Uno status legato a una fonte (un tratto) resta finché si ha la fonte, anche se il portatore diventa immune; l'immunità ne ferma gli effetti, compreso il danno.

## D218 — Le copie di una pila divisa partono con tutte le cariche

Domanda 5 del pacchetto D. Precisa D204.
- Quando una pila si divide in copie perché l'oggetto riceve cariche, ogni copia parte con tutte le sue cariche.

## D219 — Lo scudo di una passiva è uno solo, in scontro e fuori

Domanda 1 del pacchetto E (DA_RIVEDERE «Già deciso, pacchetto E»). Completa D215.
- Uno scontro comincia con lo scudo che resta, speso fuori compreso, e salva ciò che spende. Lo scudo torna solo con la sua ricarica.

## D220 — Il danno di uno status senza autore fa scattare solo «quando vieni colpito»

Domanda 2 del pacchetto E. Precisa D214.
- Quando non si sa chi ha messo uno status, il suo danno fa scattare solo gli inneschi di chi lo subisce («quando vieni colpito», soglia di vita). Il portatore non conta come chi colpisce: niente «quando colpisci».

## D221 — «Inizio turno» e «fine turno» solo in scontro

Domanda 3 del pacchetto E. Conferma.
- Gli inneschi «a inizio turno» e «a fine turno» scattano solo in scontro, dove ci sono turni; il tempo che passa fuori dagli scontri non li fa scattare.

## D222 — Senza autore nessuno uccide

Domanda 1 del pacchetto F (DA_RIVEDERE «Già deciso, pacchetto F»). Conferma la scelta 3611; precisa D220.
- Se uno status di cui non si sa chi l'ha messo uccide il portatore, nessuno ha ucciso: «quando uccidi» non scatta.

## D223 — Uno status applicato a chi lo ha come tratto vive a parte

Domanda 2 del pacchetto F. Conferma la scelta 3631.
- Lo stesso status applicato a chi lo ha già come tratto nasce come istanza a parte: il tratto resta com'è, l'altro vive e scade per conto suo, e agiscono tutti e due. Esempio: un troll con «Rigenerazione» di razza riceve «Rigenerazione» da un chierico per un minuto; per quel minuto curano tutte e due.

## D224 — Un solo gesto: chi usa quale abilità su quali bersagli, stimato o applicato

Richiesta dell'autore dopo l'analisi del nucleo del motore ([NUCLEO_MOTORE.md](NUCLEO_MOTORE.md)).
- Esiste un'operazione sola, senza interfaccia: *chi* usa *quale abilità* su *uno o più bersagli*, con un interruttore **stima / applica**. Applicata, calcola il danno e applica ai bersagli status e difese.
- Il Simulatore di oggi è la stima di questa operazione; «Usa abilità» della plancia e l'uso di un oggetto sono la sua applicazione.
- Chi agisce e i bersagli sono voci di un'unica lista di entità: PG, PNG, esemplari di creature, bersagli «a voce».
- Il Master vede tutto il catalogo e può far agire chiunque; un giocatore vede la lista del suo PG e agisce con lui. È un filtro della stessa lista, non una strada a parte.
- Lo scontro strutturato (turni, più combattenti, storico, «Annulla») è uno strato facoltativo sopra l'operazione, mai un requisito.

## D225 — Le rettifiche dirette sono solo del Master, e provvisorie

Richiesta dell'autore dopo l'analisi del nucleo del motore.
- Dare o togliere in modo piatto punti di qualsiasi risorsa è una **rettifica**: solo il Master, senza regole in mezzo (né scudi né difese: il numero è quello deciso al tavolo), scritta nel registro come rettifica del Master.
- I pulsanti «Danno», «Cura» e «Spendi» della plancia spariscono: un colpo si dà con un'abilità (D224), un numero con la rettifica. Il giocatore non cambia a mano le sue risorse.
- Quando il sistema sarà blindato la rettifica si toglierà.

## D226 — La ricarica è una sola, dentro e fuori dallo scontro

Domanda 2 dell'analisi del nucleo. Completa D219.
- Lo scontro non tiene una copia delle ricariche: le rilegge a ogni azione e scrive ciò che cambia. Il tempo passato fuori e una ricarica finita fuori valgono anche nello scontro aperto.
- «Nuovo scontro» e la morte azzerano ancora le ricariche a turni, come oggi.

## D227 — La posizione cambiata da un'abilità torna sulla plancia

Domanda 3 dell'analisi del nucleo.
- La posizione è del personaggio: la sceglie la plancia e la cambia anche un'abilità; ciò che il motore cambia torna sulla plancia.

## D228 — «Annulla» riporta tutto com'era

Domanda 6 dell'analisi del nucleo.
- «Annulla» nello scontro restituisce anche le ricariche lunghe partite con l'azione, gli oggetti consumati e le cariche spese.

---
## D229 — Una ricarica a turni conta il turno in cui si usa

Domanda 1 del nucleo.
- «Ricarica 2 turni» = l'abilità è di nuovo pronta al 3° turno di chi l'ha usata, dentro e fuori dagli scontri (conferma la scelta 3652).

---
## D230 — Avviare uno scontro non azzera le ricariche a turni

Domanda 2 del nucleo.
- Chi entra in uno scontro strutturato nuovo porta le ricariche a turni che ha, come chi entra a scontro aperto. Supera la scelta 3660.
- «Nuovo scontro» sulla plancia e la morte le azzerano ancora (D226).

---
## D231 — Il giocatore ha anche i PNG fra i bersagli

Domanda 3 del nucleo.
- Nella lista delle entità il giocatore può scegliere come bersagli anche i PNG. Ne vede solo il nome: le schede dei PNG restano del Master. Supera la scelta 3655 per i bersagli.
- **Visione** (D354): è un caso del pezzo unico «chi ha visione su cosa, e perché».

---
## D232 — «Annulla» riporta l'istante prima dell'azione

Domanda 4 del nucleo.
- Le ricariche tornano come erano prima dell'azione annullata, anche una nata fuori dallo scontro nel frattempo; le copie di oggetti arrivate dopo restano (conferma la scelta 3663).

---
## D233 — Un PNG senza statistiche ha i numeri del suo livello

Prova al tavolo dell'01/12: i PNG scritti a mano prima della sezione PNG hanno un livello ma nessuna statistica, quindi 0 HP su 0.
- Chi non ha statistiche ha i numeri di una creatura della scala del suo livello: vita, danno, precisione, evasione, critico e iniziativa, con la rarità del livello e taglia normale.
- La vita ha quel massimo anche fuori dagli scontri: si colpisce, agisce, e la rettifica del Master la porta fino a lì.

---
## D234 — «Avvia» un incontro fa nascere un esemplare per creatura

Prossima mossa dopo il nucleo (01/12): le creature dell'incontro diventano entità senza aprire uno scontro.
- «Avvia» sulla Forgia crea un esemplare salvato per ogni creatura delle righe dell'incontro (una riga «4 Goblin» dà Goblin A–D), ognuno con la sua vita, come fa già lo scontro.
- Gli esemplari sono bersagli del gesto e della rettifica come ogni entità (D224, D225). La vita per riga dell'incontro e i suoi ± spariscono.

---
## D235 — Al tavolo solo gli esemplari di un incontro in corso

- Un incontro sospeso toglie i suoi esemplari dalla lista delle entità; alla ripresa tornano con le stesse ferite.
- Un incontro chiuso li toglie per sempre: restano salvati come storia, ma non sono più bersagli.

---
## D236 — Uno scontro da un incontro avviato usa i suoi esemplari

- Uno scontro strutturato aperto da un incontro già avviato fa entrare gli esemplari dell'incontro, con le ferite che hanno: nessun doppione.

---
## D237 — «Turno successivo» dell'incontro fa passare 6 secondi

- Per tutti quelli al tavolo dell'incontro (i PG del gruppo e gli esemplari): status a turni, danni e cure a turno, ricariche. È il tempo che passa che esiste già, nessun conto a parte.

---
## D238 — Anche un esemplare ha i numeri della scala del suo livello

Domanda 4 degli esemplari dell'incontro.
- Come D233: un esemplare non ha statistiche, quindi precisione, evasione, critico, iniziativa e danno sono quelli della scala del suo livello, anche fuori dallo scontro. La vita resta la sua.

---
## D239 — Uno scontro da un incontro mai avviato lo avvia

Domanda 1. Conferma la scelta 3757: l'incontro diventa quello in corso e le creature nascono come con «Avvia».

---
## D240 — Con uno scontro aperto dall'incontro, il suo «Turno successivo» è rifiutato

Domanda 2. Conferma la scelta 3759: il tempo passa da una sola parte, i turni dello scontro.

---
## D241 — Il turno dell'incontro non fa scattare «inizio turno» e «fine turno»

Domanda 3. Conferma D221: quegli inneschi scattano solo in uno scontro strutturato.

---
## D242 — La rettifica tocca solo chi è al tavolo

Domanda 5. Conferma la scelta 3754: un esemplare di un incontro sospeso o chiuso non si rettifica; per correggerlo il Master riprende l'incontro.

---
## D243 — Dell'avversario il giocatore vede il nome e la fascia di livello

Prova al tavolo degli esemplari: il giocatore vedeva la vita esatta delle creature.
- Senza percezione, di un PNG o di una creatura il giocatore vede il nome e un livello plausibile: la fascia della scala in cui cade il suo livello (1–24, 25–59, 60–119, 120–199, 200–299, 300–399, 400–499, 500+). Livello vero, vita e ruolo restano del Master.
- Più avanti certe abilità daranno una **percezione graduale** dell'avversario, fino a leggerne la scheda (da progettare, DA_RIVEDERE «Percezione dell'avversario»).
- **Visione** (D354): è un caso del pezzo unico «chi ha visione su cosa, e perché».

---
## D244 — Che cos'è una missione

Disegno delle missioni con l'autore (01/12), passato al vaglio con domande TRIZ e prove sotto stress. Fonti: Overgeared, Dungeon Crawler Carl.
- Una missione è lo strumento narrativo con cui il Master (o in futuro un LLM) risponde a un giocatore e ne indirizza gli sforzi. Nasce in modo emergente: un PNG dà un incarico, il PG se lo prende, o il Mondo (il Master) ne apre una sul momento. Deve però sembrare strutturata: ha una trama e uno scopo.
- Ha un titolo, una difficoltà sulle 8 rarità con un livello consigliato, una descrizione (con o senza consigli), degli allegati (PNG, luoghi, oggetti… per id), gli obiettivi, i finali.
- È una **definizione**; ogni titolare che la prende ha la sua **partecipazione**, con i suoi obiettivi spuntati, il suo tempo e il suo finale (come oggetto e copia). Una missione emergente e unica ha una sola partecipazione.
- Due limiti: quante partecipazioni diverse si possono chiudere, e quante volte lo stesso titolare. La taglia (una sola) e la chiamata alle armi (innesco noto, non si rifà) sono valori di questi limiti.
- Il titolare è un giocatore, un party (il gruppo, D125), una gilda o un regno. Gilde e regni arrivano con le loro entità.
- Lo stesso disegno servirà in parte ai dungeon (in futuro).

---
## D245 — Obiettivi e due avanzamenti

- L'avanzamento di una missione sono i suoi **obiettivi**, che si aggiungono in corso d'opera man mano che la trama avanza; un obiettivo segreto è un risvolto inatteso, nascosto finché il Master non lo rivela.
- Il **tempo** è un avanzamento a parte: un limite in tempo di gioco, che scorre con il tempo che passa.
- **Visione** (D354): è un caso del pezzo unico «chi ha visione su cosa, e perché».

---
## D246 — Il Master ha lo strumento, il committente giudica

- Il Master, voce narrante, tiene lo strumento: apre, aggiunge e rivela obiettivi e finali, spunta, chiude.
- Il **committente** è chi nel mondo giudica l'operato del giocatore (un PNG, un regno, una gilda, il Mondo; nessuno per un incarico preso da sé). Il giocatore gli dà conto con le sue azioni.

---
## D247 — Più finali, ognuno con il suo committente

- Una missione può avere più **finali**, alternativi: ognuno ha le sue condizioni di conclusione (spuntate, la chiudono), il suo committente (di solito chi l'ha data), le sue ricompense probabili, ed è visibile o nascosto come gli obiettivi.
- Anche il **fallimento è un finale**, con il suo committente e le sue ricompense probabili, anche negative (reputazione persa, uno status).
- Un finale può aprire una **missione successiva** (missioni a catena).
- **Visione** (D354): è un caso del pezzo unico «chi ha visione su cosa, e perché».

---
## D248 — Il tempo è di un finale

- Ogni finale può avere una scadenza in tempo di gioco. Quando scade si chiude solo quel finale («scaduto»); niente fallisce da solo.
- Il Master viene avvisato; se non resta nessun finale aperto, l'avviso è più evidente. Lui aggiunge un finale o fa fallire la missione.

---
## D249 — Il committente che muore

- Se muore il committente di un finale, il Master viene avvisato e sceglie se quel finale lo eredita qualcuno o se fallisce.

---
## D250 — Chi conosce una missione

- Una missione, un obiettivo e un finale hanno l'elenco di **chi li conosce**; di partenza tutti i titolari. La taglia di regno su un PG la conoscono tutti tranne lui.

---
## D251 — Chi incassa

- Incassa il titolare: il singolo per sé, tutto il party, tutta la gilda; per un regno lo dice la missione. La taglia la incassa chi la chiude.
- Se il party cambia durante la missione, il Master sceglie se incassano i membri all'apertura o quelli alla chiusura (anche per i dungeon, in futuro).
- Ogni ricompensa dice se è **per ciascuno** o **una sola**: una ricompensa specifica (una spada, un titolo unico) va al **capogruppo**, che poi la divide. Il gruppo ha quindi un capogruppo.

---
## D252 — Le ricompense: indizi e valutazione

- Le ricompense di un finale sono probabili: un indizio, sulle 8 rarità come oggetti e talenti, e possono essere di ogni tipo. Dare una ricompensa è una concessione da una fonte (D112).
- Quella vera dipende da come il giocatore ha giocato (anche più grande, se rivela i segreti). La valutazione degli sforzi è emergente (Master, poi LLM): **contratto**. Alla chiusura il Master sceglie; il programma registra obiettivi fatti, segreti rivelati, finali scaduti e tempo impiegato, perché la valutazione abbia i dati.
- Facoltativo, dopo: una base suggerita (rarità e esperienza con le formule che esistono).

---
## D253 — Concessioni temporanee

- Finché è aperta, una missione può concedere passive o condizioni a chi vi partecipa (la durata «finché l'origine lo mantiene», D124).

---
## D254 — Chi propone una missione

- Il giocatore che si prende un incarico lo propone con una richiesta; il Master la accetta e la struttura.
- **Contratto**: l'innesco unico di una missione segreta (un dato tempo narrativo, un dato PNG).

---
## D255 — Promemoria e diario

- Sulla plancia del Master un promemoria discreto delle missioni aperte, con gli obiettivi da spuntare.
- Diario e missioni sono legati ma non esclusivi: nel diario il giocatore scrive quello che vuole; un rimando a una missione è per id, mai per nome.

---
## D256 — Il fallimento non consuma una missione

Domande del passo 1 delle missioni (01/12).
- Il limite delle chiusure conta solo i finali riusciti: chi fallisce la taglia la lascia agli altri. Il limite per lo stesso titolare conta tutte le sue partecipazioni, anche fallite (la chiamata alle armi non si rifà).

---
## D257 — Chiude il Master

- Spuntata l'ultima condizione di un finale, il finale è «pronto»; chiude il Master, che alla chiusura sceglie le ricompense vere.

---
## D258 — Il conteggio pieno spunta l'obiettivo

- Un obiettivo con conteggio arrivato al numero («3 di 3») è fatto; il Master può sempre togliere la spunta.

---
## D259 — La missione successiva la conferma il Master

- Chiuso un finale che apre la missione successiva, il promemoria la propone; il Master la apre, anche dopo averla ritoccata.

---
## D260 — Un obiettivo nuovo della definizione va solo alle partecipazioni nuove

- Chi ha già la missione tiene i suoi obiettivi; per aggiungerne uno a lui il Master lo aggiunge alla sua partecipazione.

---
## D261 — Un orologio unico della campagna

- La campagna ha un'ora di gioco; le scadenze dei finali si leggono da lì, uguali per tutti.
- **Contratto**: un calendario unico (giorni, mesi, stagioni).

---
## D262 — Le ricompense si consegnano

- Alla chiusura le ricompense vere arrivano davvero: a ciascuno di chi incassa, e quelle «una sola» al capogruppo.

---
## D263 — Le partecipazioni chiuse restano come storia

- Eliminato un PG, un gruppo o una missione, le partecipazioni chiuse e i loro resoconti restano.

---
## D264 — Una concessione può venire da una fonte fuori dal catalogo

- Le concessioni accettano una fonte che non è una voce del catalogo: una missione (D253), domani un dungeon o un evento.

---
## D265 — I PG non muoiono per sempre (per ora)

- È un gioco in stile MMORPG: un PG non muore per sempre. **Contratto**: la morte definitiva va prevista (avvisi, missioni, legami), senza farla adesso.

---
## D266 — Una missione si fa conoscere anche a un gruppo

- Oltre ai titolari, a «pubblica» e ai singoli PG, una missione (un obiettivo, un finale) si fa conoscere ai membri di un gruppo; domani di una gilda o di un regno.

---
## D267 — Un giocatore condivide una missione con un altro

- Un giocatore può condividere una missione che ha con il PG di un altro giocatore: l'altro riceve l'offerta, la accetta e ha la sua partecipazione (suoi obiettivi, suo finale), entro i limiti della missione.
- Si condivide solo ciò che chi condivide conosce: obiettivi e finali segreti non ancora rivelati a lui restano nascosti anche all'altro.
- **Visione** (D354): è un caso del pezzo unico «chi ha visione su cosa, e perché».

---
## D268 — Il tempo per qualcuno senza muovere il mondo

Domande del passo 1b delle missioni (01/12).
- Quando fa passare il tempo, il Master sceglie se si muove anche l'orologio della campagna o solo il tempo dei portatori scelti (uno che dorme mentre gli altri combattono).

---
## D269 — L'orologio parte dall'apertura dell'MMO

- Lo zero dell'orologio della campagna è l'apertura dell'MMO nella finzione; oggi si è al giorno 100 circa. Il Master può regolarlo, con un avviso sulle scadenze che sposta. Il calendario (D261, contratto) leggerà da qui.

---
## D270 — «Annulla» riporta indietro anche l'orologio

- Coerente con D228: annullare un'azione dello scontro riporta l'ora del mondo com'era (e riapre un finale scaduto in quel round). Premere «Annulla» più volte non porta oltre ciò che la storia dello scontro tiene (caso negativo con un test).

---
## D271 — Le missioni sono degli immortali

- Le missioni sono un sistema di meta-gioco: le vedono e le incassano solo gli **immortali**, cioè i giocatori dell'MMO (i PG; in futuro anche un PNG che è un giocatore). Per un PNG del mondo (il Re di Valeria, il contadino di Alba Chiara) sono semplici incarichi con un mandato e nulla più.
- **Contratto**: il PNG immortale. Per ora le ricompense vanno solo ai PG.

---
## D272 — Uno status dato come ricompensa dura quanto dice lo status

- Una ricompensa-status ha la durata suggerita dallo status del catalogo (o quella che indica la ricompensa), non è perenne d'ufficio.

---
## D273 — Una concessione anche per una sola partecipazione

- Ciò che una missione concede sta sulla missione (vale per tutte le sue partecipazioni) oppure su una partecipazione sola (per esempio chi ha scoperto il segreto).

---
## D274 — Condividere: chi, e con quale progresso

- Può condividere chiunque abbia accesso alla missione: il titolare, ma anche il committente (un mandante sospettoso ingaggia un secondo per la stessa missione).
- Chi condivide sceglie se condividere il suo progresso: chi riceve parte dagli obiettivi già spuntati, oppure da capo. Due titolari arrivati alla stessa missione per strade diverse hanno ciascuno il suo progresso.
- Un obiettivo segreto non ancora rivelato è solo una questione di accesso: si condivide come gli altri, e resta nascosto a chi non lo conosce.
- Si condivide con il PG di un altro giocatore o con un gruppo. **Contratto**: con un PNG immortale (D271), e con un regno da chi ne ha la facoltà (un giocatore conte, duca, re o funzionario estende il mandato all'ambito su cui ha potere).
- **Visione** (D354): è un caso del pezzo unico «chi ha visione su cosa, e perché».

---
## D275 — La rarità di una missione è necessaria

Domande del passo 2 delle missioni (01/12); le altre quattro ipotesi dell'agente vanno bene (editor in Campagna, promemoria in «Altro» sul telefono, ricompense fra le voci che si danno, orologio «Giorno N» con lo zero all'apertura).
- Una missione nasce con la sua rarità: il modulo «Nuova» la chiede, e non esiste più una missione «da stimare». Supera D244 su questo punto.

---
## D276 — L'orologio che torna indietro riapre i finali

Domande dei passi 1c, 3 e del giro TRIZ (02/12). Le altre ipotesi degli agenti restano come sono (regolare l'orologio non è tempo vissuto; un segreto che chi condivide conosce arriva segreto e rivelato; le concessioni escludono i PNG del mondo, D271; il giocatore riceve l'ora della campagna; «pronto» solo per un finale con condizioni che non è un fallimento).
- Riportando indietro l'orologio, un finale scaduto la cui scadenza torna nel futuro si riapre da solo, nelle partecipazioni ancora aperte (conferma la scelta 3899).

---
## D277 — «Annulla» toglie solo il tempo dello scontro

- Il tempo fatto passare fuori dallo scontro nel frattempo resta (conferma la scelta 3901).

---
## D278 — Un'offerta a un gruppo la decide il capogruppo

- Accetta o rifiuta il capogruppo; un gruppo senza capogruppo la decide qualunque membro.

---
## D279 — Il committente sa solo ciò che gli viene riferito

- Il PG committente di un finale non vede le spunte della partecipazione che giudica: vede i **report** che il titolare gli manda (le spunte di quel momento e una nota).
- Se condivide «con il progresso», passa quello dell'ultimo report ricevuto.

---
## D280 — Una missione conosciuta si può prendere da sé

- Il giocatore apre la sua partecipazione a una missione che conosce (una taglia pubblica), se i limiti della missione lo permettono.

---
## D281 — Per condividere si vedono tutti i giocatori

- È un MMO: i nomi dei PG degli altri giocatori e dei gruppi sono pubblici (conferma l'ipotesi del passo 3).

---
## D282 — Anche un PNG può avere titoli e classi

- Titoli e classi si danno a un PNG come a un PG, come già devozioni e talenti.

---
## D283 — La tab delle missioni ha le sue sezioni

- Nella tab «Missioni» della scheda: una sezione per le aperte, una per le chiuse e una per le offerte, ognuna con il suo numero.

---
## D284 — Una ricompensa non dura «finché l'origine lo mantiene»

- Uno status che ha come durata suggerita «finché l'origine lo mantiene» non si dà come ricompensa di una missione così com'è: al Master si chiede una durata.

---
## D285 — Il report: si sceglie che cosa riferire

Domande dopo D276–D284 (02/12).
- Il titolare sceglie quali obiettivi riferire, fra quelli che conosce; può tacere, non mentire (le spunte riferite sono quelle vere). Ciò che tace il committente lo sa solo da un report di prima: per ogni obiettivo vale l'ultimo report che ne parla.

---
## D286 — «Me la prendo» per il PG o per il gruppo

- Il giocatore sceglie se la missione è del suo PG o del suo gruppo; per il gruppo decide chi decide le offerte (D278).

---
## D287 — Un capogruppo PNG non decide le offerte

- Le missioni sono degli immortali (D271): con un capogruppo PNG del mondo, un'offerta al gruppo la decide qualunque membro, come in un gruppo senza capogruppo.

---
## D288 — Il report si manda solo a missione aperta

- A missione chiusa il committente giudica dal finale.

---
## D289 — Che cos'è un regno

Disegno dei regni con l'autore (02/12). I regni del mondo: Valeria (regno feudale, re, corone, capitale Lumengarde), Frostland (confederazione di clan umani, città naniche, clan di orchi, congreghe di streghe; baratto; nemici naturali di Valeria, alleati temporanei di Qadesh), Qadesh (impero, corte dell'imperatrice a Solaris Magna, manifestazione di Solaria; solari 1:1 con la corona; occupa Tilea, strappata a Valeria), Mysteria (città-stato dei Metadrakon, 12 famiglie; corone e ogni moneta; il più grande deposito bancario del continente occidentale), Boudicca (città-stato di una gilda mercantile, nata su una nave che si sposta lungo la costa), Libertaria (federazione piratesca di navi che si scompongono e ricompongono, re dei pirati eletto), Eldermoor (la grande foresta degli elfi), Valheim (città-stato dell'alchimia nei Liberi Confini, consiglio dei 7, aurum, neutralità perenne), Abyssos (regno in fondo al mare), Raijin (isola oltre il mare delle nebbie, shogunato), l'Impero Celeste (continente orientale, wuxia), l'Accademia di Traysimos (accademia volante di tre arcimaghi), i Liberi Confini (terre di nessuno).
- Un regno ha un governo proprio, regnanti, moneta, culto maggioritario, popoli, alleanze e guerre, vicini, territorio (province, città, paesi, zone di interesse), un mercato. Tutto può cambiare, anche i confini.
- Un regno **non contiene dati: è una composizione di pezzi** (forma di governo, seggi, culto, moneta, popoli, relazioni, mercato, territorio facoltativo), ognuno un'entità per id; ciò che fa emerge dai pezzi. Modificare Valeria è cambiare un pezzo, senza smontare il sistema; un khanato mobile è un'altra composizione, senza geografia.
- In futuro: una simulazione geopolitica e di mercato per le trame di gilda e di regno (un giocatore che diventa re), e una **mappa emergente e modificabile** (contratti).

---
## D290 — La forma di governo agisce sul regno, non sui PG

- Le forme di governo (Corte Regia, Corte Imperiale, Consiglio, Tirannide…) danno bonus e malus al regno. Sul PG l'impatto è il sottotesto narrativo (a Mysteria sviluppi più facilmente skill da ladro e meno da chierico perché è così la vita lì), non un bonus del programma.

---
## D291 — Il regno di partenza è un'indicazione

- Alla creazione il giocatore sceglie il regno da cui parte in base alle opportunità che descrive (uno start semplice e frugale: Valeria; essere buttato nella mischia: Mysteria; terre sconfinate ed esotiche: Qadesh; il wuxia: l'Impero Celeste). Nessun bonus o malus.

---
## D292 — Le statistiche di un regno sono emergenti, dai possedimenti

- Un regno ha statistiche, che emergono dai suoi pezzi e dai suoi **possedimenti**. Lo stesso pezzo vale in piccolo per un PG: i possedimenti terrieri di un PG (chi controlla 5 o 6 città ha una provincia).

---
## D293 — Il possedimento, la stessa entità per tutti, e il vassallaggio

- Un **possedimento** (città, paese, castello, miniera, porto, zona di interesse, una nave, un'orda…) lo tiene chiunque: un PG, un PNG, un regno, domani una gilda. Il dominio di chi lo tiene, e le sue statistiche, emergono dalla somma dei suoi possedimenti più i modificatori dei suoi pezzi: lo stesso calcolo per un barone e per un impero.
- **Vassallaggio**: un possedimento ha un titolare diretto; il titolare può essere vassallo di qualcuno (un barone del re). Conta per il titolare e, lungo la catena, per chi sta sopra. Un confine cambia quando un vassallaggio si rompe o un possedimento cambia mano.

---
## D294 — Le province: emergenti e con un nome

- Una provincia emerge dal numero di città tenute (5 o 6 città fanno una provincia: la soglia è un dato del catalogo, non una regola del codice) e può anche essere un possedimento con un nome e una storia (Tilea, occupata da Qadesh e rivendicata da Valeria).

---
## D295 — Un possedimento ha un tipo, i suoi numeri, un contenitore, e una posizione che cambia

- I tipi di possedimento stanno in un catalogo (nessun elenco chiuso nel codice); ognuno ha i suoi numeri (abitanti, produzione, ricchezza…), da cui emergono le statistiche di chi lo tiene; un possedimento può stare dentro un altro (il quartiere nella città, la città nella provincia).
- La **posizione** di un possedimento (per la mappa emergente, contratto) può cambiare nel tempo: un'orda, una nave. Si muove sull'orologio della campagna.

---
## D296 — Relazioni e passaggi di mano hanno una storia

- Ogni relazione fra regni (alleanza, guerra, neutralità, occupazione… un catalogo, non un elenco nel codice) e ogni passaggio di mano di un possedimento ha un inizio ed eventualmente una fine sull'orologio della campagna (D261).

---
## D297 — Chi governa: seggi e titoli

- Il governo di un regno ha dei **seggi** (re, imperatrice, capofamiglia, arcimago…), occupati da PNG o PG. Occupare un seggio è un **titolo** che dà autorità sul regno, e da lì le facoltà (per esempio estendere il mandato di una missione, D274). Cambiare re è cambiare chi siede.

---
## D298 — Un PG appartiene a un regno, e può cambiarlo

- Oltre al regno di partenza (D291) un PG ha una cittadinanza: un regno, o nessuno, che può cambiare. Conta per reputazione, missioni di regno e vassallaggio.

---
## D299 — Mercato: i dati adesso, la simulazione dopo

- Un regno elenca cosa produce e cosa cerca (oggetti o categorie del catalogo) e i cambi fra monete (il solare 1:1 con la corona, l'aurum un po' di più, il baratto delle Frostland). **Contratto**: la simulazione del mercato e dei prezzi.

---
## D300 — Mandato e legge di successione dei seggi

Stress test dei regni (02/12), in stile Crusader Kings ma molto meno dettagliato.
- Ogni seggio ha un **mandato** (una durata sull'orologio della campagna: 7 anni per gli arcialchimisti di Valheim; senza mandato, a vita) e una **legge di successione** (un pezzo del catalogo: chi può succedere e chi sceglie). Il calendario resta un contratto (D261).
- Valheim: ogni torre elegge il **suo** arcialchimista, che siede nel consiglio dei 7; un arcialchimista per torre. Chi sceglie, per una legge elettiva, può essere chi fa parte di un'entità (la torre), non solo altri seggi.

---
## D301 — La successione la propone il programma, la decide il Master

- Allo scadere di un mandato o alla morte di chi siede, il programma propone (avviso con candidati ed elettori secondo la legge) e il Master decide chi siede, o lascia scegliere i giocatori se un PG è fra gli elettori. L'usurpazione è sempre possibile: il Master mette chi vuole nel seggio, e la storia lo registra.

---
## D302 — Gli inneschi: un nucleo comune, flussi separati

- Regni e missioni hanno i loro inneschi (a un'ora, a ricorrenza, «ogni 7 anni», a evento: un mandato che scade, una guerra che inizia), che propongono al Master una missione, una successione, un avviso. Il codice è comune (un nucleo riusato), ma i flussi e le rotte sono separati: uno tocca l'altro solo per decisione del Master.

---
## D303 — Il casato (contratto) e la mappa dei legami fra PNG

- La parentela e le dinastie (le 12 famiglie dei Metadrakon) sono un'entità **casato**, rappresentata sulla mappa relazionale. **Contratto** per ora.
- **Contratto**: i legami visibili al Master devono poter essere anche fra PNG, senza coinvolgere un PG (perché un LLM possa gestirli con rotte sue e perché il Master veda come i PNG si conoscono fra loro).

---
## D304 — Un territorio senza governo si può conquistare

- Quando un regno perde un pezzo, un possedimento senza il suo governo è terra di nessuno e può essere conquistato (un passaggio di mano, con la sua storia, D296). Un regno che sparisce non si cancella: si archivia, e la sua storia resta.

---
## D305 — Le rivendicazioni (contratto)

- **Contratto**: chi tiene un possedimento e chi lo rivendica sono due cose diverse (Tilea, tenuta da Qadesh, rivendicata da Valeria). Le rivendicazioni sono i casus belli che si possono richiedere senza scatenare l'ira delle nazioni vicine (il paradosso della sicurezza).

---
## D306 — Il contratto di vassallaggio

- Un regnante stipula con un vassallo un **contratto di vassallaggio**: che cosa deve dare, quanto e ogni quanto. Quanto si deve si calcola sulle risorse della provincia del vassallo, prima di passare a chi sta sopra. La ricorrenza («ogni quanto») è un innesco a ricorrenza (D302).

---
## D307 — Titolare e amministratore

- Un possedimento ha un titolare e, se vuole, un amministratore (un PNG, un PG, un seggio): il re tiene la città, il governatore la amministra.

---
## D308 — Che cosa sa un giocatore di un altro regno

- Lo mostrano gradualmente le sue abilità (politica, diplomazia, analisi economica), come la percezione dell'avversario (D243): un solo pezzo di «percezione graduale» per avversari e regni (da progettare). Il Master può sempre rivelare un'informazione a un giocatore se ritiene che possa saperla.
- **Visione** (D354): è un caso del pezzo unico «chi ha visione su cosa, e perché».

---
## D309 — Le torri di Valheim

Domande del passo 1 dei regni (02/12).
- Una torre di Valheim è un possedimento e una gilda (non una gilda di giocatori) con un numero di elementi prodotti al giorno per Valheim. Nome, immagine e storia attuale delle torri li dà l'autore quando si strutturano i dati minimi dei regni.

---
## D310 — La missione di un regno

- Una missione tenuta da un regno la conoscono i suoi cittadini; incassa chi la chiude.

---
## D311 — Moneta: baratto e non definita

- Il baratto è una scelta del regno; una moneta non specificata è un'altra cosa, e vale la corona di Valeria.

---
## D312 — Mysteria usa la corona di Valeria

- La «Corona di Mysteria» non esiste: Mysteria usa la corona di Valeria e commercia in ogni moneta.

---
## D313 — L'aurum vale 1,1 corone

---
## D314 — Un regno ha più culti, con la loro quota

- Come i popoli: ogni culto con la sua quota; il maggioritario è quello con la quota più alta.

---
## D315 — L'anno di gioco ha 360 giorni

- Dodici mesi da 30 giorni (il calendario completo resta un contratto, D261).

---
## D316 — Senza titolare è terra di nessuno, anche dentro una provincia

- Un possedimento senza titolare resta terra di nessuno e conquistabile anche se sta dentro un possedimento che ha un titolare.

---
## D317 — Le casate di Mysteria

- I seggi del consiglio di Mysteria sono delle casate draconiche, non numerati: Nocturn, Argentum, Carmesinus (i Tre Supremi), Viridian, Nix, Electrum, Obsidian, e la casata in esilio Aureus (testo dell'autore in [allegati/mysteria_casate.md](allegati/mysteria_casate.md)). Mancano i nomi di 4 casate su 12.

---
## D318 — I regnanti li insedia il Master

- Il seme lascia vuoti i seggi e non inventa posizioni sulla mappa: i regnanti li crea e li insedia il Master.

---
## D319 — Due culti alla pari: nessun maggioritario

Domande dopo D309–D318 (02/12).

---
## D320 — La missione di un regno concede a chi partecipa

- Ciò che concede una missione tenuta da un regno (D253) va a chi la sta facendo, non a tutti i cittadini.

---
## D321 — La missione di un regno la può chiudere chiunque

- Anche un PG straniero: una taglia la incassa chi porta la testa.

---
## D322 — Estendere una missione al regno è una facoltà del seggio

- Non basta sedere in un seggio qualunque: serve un seggio che ha quella facoltà (il Re sì, un funzionario forse no), un dato del seggio.

---
## D323 — La moneta di conto è una scelta della campagna

- Le monete sono oggetti della categoria Valori → Monete (D161). La **moneta di conto** (oggi la corona) si sceglie per id fra le monete esistenti; i valori degli oggetti e i cambi sono espressi in essa. Cambiarla (Valheim conquista il continente: l'aurum purificato diventa la moneta di base) riscala valori e cambi. Una moneta non definita (D311) vale la moneta di conto.

---
## D324 — In un consiglio ogni seggio estende da solo

Domande dopo D319–D323 (02/12).
- Un membro di un consiglio (una casata di Mysteria, un arcialchimista, un arcimago) estende da solo una missione al regno, come un re (conferma).

---
## D325 — Una valuta è un oggetto della categoria Valori

- La moneta di un regno, le monete dei cambi e la moneta di conto stanno nella categoria **Valori** (o in una sua sotto-categoria), non solo fra le Monete: anche i preziosi possono diventare valuta (il cambio all'oro).

---
## D326 — La moneta di conto vale 1

- La moneta di conto è l'unità: vale sempre 1 e non si scrive a mano; le altre valute si ricalcolano dai tassi di cambio. Per cambiare unità si cambia la moneta di conto (D323).

## D327 — I menu propongono solo le valute

- Dove si sceglie una moneta (la moneta di un regno, le due monete di un cambio, la moneta di conto) il menu propone solo gli oggetti della categoria Valori e delle sue sotto categorie (D325), non tutto il catalogo.

## D328 — Il proprio dominio si legge; quello degli altri con le abilità

- Il giocatore legge le statistiche del dominio del proprio PG. Leggere i domini degli altri (regni, PG, PNG) verrà più avanti da abilità di lettura, dentro la percezione graduale (D243, D308): contratto.

Disegno di reputazione e gilde con l'autore (02/12), con una mossa TRIZ (unire). L'autore: «Che cosa sono gli Stati se non delle grandi bande di ladri? Perché anche le bande dei briganti che cosa sono se non dei piccoli Stati?» (Agostino).
- **Visione** (D354): è un caso del pezzo unico «chi ha visione su cosa, e perché».

## D329 — Una sola entità per regni, associazioni, casati e party

- Un regno, una gilda (un'associazione), un casato e un party sono la **stessa entità** con un **tipo**. I pezzi valgono per tutte: seggi e chi sceglie, possedimenti, relazioni, inneschi, storia, titolare e destinatario di missioni, reputazione verso di lei. Ciò che un tipo non ha è un pezzo che manca (un'associazione non ha popoli né culti; un party non ha seggi), non un caso speciale (D112, D119).

## D330 — Le associazioni e i loro ranghi

- Le gilde si chiamano **associazioni**. Un PG o un PNG può stare in più associazioni; in ognuna ha un **rango**, che è un pezzo dell'associazione (Apprendista, Membro, Maestro…). I ranghi più alti possono essere seggi (il Capo della gilda). Una gilda di giocatori è esclusiva per i giocatori; una gilda mercantile di Valheim può non esserlo (D331).

## D331 — I limiti li imposta il Master

- Su un'associazione, o sul suo tipo, il Master imposta: **esclusiva per tipo** (si sta in una sola associazione di quel tipo, nelle altre sì), **requisiti d'ingresso** (cittadinanza, razza, livello minimo, un titolo, una classe; il Master può forzare l'ingresso), **numero di membri**, anche per rango (un solo Gran Maestro, dieci Maestri).

## D332 — Il party è un'associazione

- Il party (il gruppo D125, chi viaggia insieme) è un'associazione di un tipo esclusivo, con il capogruppo (D251) come rango. Tutto ciò che oggi accetta un gruppo (titolare e conoscenza delle missioni, chi elegge un seggio, alleati e «insieme» fuori dagli scontri) accetta un'associazione.

## D333 — Reputazione di un PG verso un'entità

- La reputazione è di un PG verso un'entità, per id: un regno o un'altra associazione, un PNG, un dio. Il «tipo» di oggi (Regionale, Gruppo, PNG, Cosmica) non si scrive: viene da chi è il bersaglio.

## D334 — Scala e fasce per tipo di bersaglio

- La portata e le fasce con il loro nome (Ostile, Neutrale, Amico, Venerato…) sono un pezzo del catalogo per tipo di bersaglio; l'etichetta emerge dal valore. Il Master cambia le fasce, non la riga.

## D335 — Da dove cambia la reputazione

- La reputazione cambia per **rettifica del Master** (con il motivo, e ne resta la storia), per **ricompensa di missione** (un finale o un obiettivo dà o toglie reputazione verso il committente o un'altra entità) e per **inneschi**. Non per effetto di un'abilità.

## D336 — Il giocatore vede fascia e numero

- Della propria reputazione il giocatore vede la fascia e il valore esatto.

Dall'Eclissi, la gilda di Eric (02/12, [allegati/eclissi.md](allegati/eclissi.md)):
- **Visione** (D354): è un caso del pezzo unico «chi ha visione su cosa, e perché».

## D337 — Un'organizzazione può stare dentro un'altra

- Un'organizzazione ha un **contenitore** facoltativo, un'altra organizzazione, come un possedimento dentro una città: i party dei capi party dentro l'Eclissi, una gilda dentro un regno. È un pezzo, valido per ogni tipo (D329, D119).

## D338 — Il rango in un'altra organizzazione si dà a mano

- Far parte di un'organizzazione non dà da solo un rango in un'altra: i «Gentili dell'Eclissi» sono un rango di Mysteria che il Master assegna membro per membro.

## D339 — «Lanterne di Valeria» e «Gilda dei Conciatori» non valgono più

- I due gruppi scritti a mano sulle schede non sono più validi: la gilda di Eric e la reputazione di Kelvin verso di loro si tolgono, dai dati veri e da quelli di esempio (dove Eric è il Capo dell'Eclissi).

Disegno delle maledizioni con l'autore (02/12). L'autore: «Una maledizione è generalmente uno status negativo che concede anche dei bonus inaspettati. […] non sono soggette alla dipendenza da sfere o da domini divini, essendo in qualche modo figlie di qualcosa di più antico. […] nel gergo comune è maleficio tutto ciò che arreca danno magico e la cui origine non può essere ricollegata a sfere o domini.»

## D340 — Il Maleficium, un dominio senza dio

- **Maleficium** è un dominio radice, fuori dall'albero degli dei: nessun dio lo ha e non deriva da nessun dominio. Avere un dio è un pezzo che a un dominio può mancare (D119), non un'eccezione. È l'origine dei malefici: il danno magico che non viene da una sfera né da un dominio divino (le streghe, alcuni incantatori) è danno del Maleficium.

## D341 — Una maledizione è uno status che nasce dal Maleficium

- Una maledizione è uno **status** del ramo «Maledizione», che nasce dal Maleficium. Come ogni status può essere nascosto (D53), dare modificatori e abilità (D113): generalmente fa male, ma concede anche bonus inaspettati. Non dipende da sfere né da domini divini. La tab Maledizioni della scheda mostra gli status di quel ramo che il PG ha addosso.

## D342 — Una maledizione resta finché non la toglie chi toglie le maledizioni

- È un male (polarità cattiva), ma persistente: **non scade, non la toglie il riposo né la morte, e non la toglie un «dissolvi» generico**. La toglie solo ciò che toglie le maledizioni: il Master a mano, un'abilità o un miracolo che rimuove il ramo Maledizione (la Purificazione), una missione (un finale o un obiettivo che toglie uno status). Sono flag del ramo, che ogni maledizione eredita.

## D343 — Bonus e malus di oggi diventano descrizione

- Le maledizioni scritte sulle schede diventano status del ramo; nome, descrizione, bonus e malus vanno nella descrizione. I modificatori e le abilità concesse il Master li aggiunge a mano quando vuole che il programma li applichi.

Disegno di specie e famigli con l'autore (02/12). Completa D205.

## D344 — Un famiglio è un esemplare legato

- Un famiglio è un **esemplare** di una specie del bestiario, come le creature degli scontri, legato al PG dallo status permanente «Legame» (D123). Può stare nel party (D332). Nessuna entità nuova.
- Anche **cavalcature** ed **evocazioni** sono esemplari legati: «cavalcabile» è un pezzo della specie; un'evocazione vive finché dura l'evocazione.

## D345 — La specie ha statistiche base e crescita

- Una specie ha le **statistiche** a un livello di riferimento e **quanto crescono per livello**. HP, MP, SP e rigenerazione dell'esemplare escono dalle formule di tutti, come per un PG (risponde a D205: niente più massimo dell'ultimo scontro).
- La **rarità moltiplica la crescita**: ogni rarità ha un moltiplicatore nel catalogo, che il Master cambia.

## D346 — Le abilità di un famiglio

- Un esemplare riceve le abilità della specie e può **possedere abilità sue** che crescono di livello come quelle di un PG (un pezzo che oggi alle creature manca; supera la scelta 213).

## D347 — Il famiglio sale di livello da sé

- Un esemplare legato ha la sua **esperienza** e sale di livello da sé; il Master può rettificare.

## D348 — In scontro lo muove il giocatore del padrone

- Il famiglio entra nello scontro con il PG ed è il giocatore del padrone a dargli gli ordini; il Master può sempre intervenire.

## D349 — I famigli di oggi diventano esemplari

- Specie e abilità scritte sulle schede nascono come **abbozzi** (D6) con il loro nome; i famigli diventano esemplari legati al PG, con livello e abilità (grado e avanzamento) di oggi. Le passive scritte vanno in descrizione.

L'autore (02/12): «immaginalo proprio come un sistema di pet monster in stile Pokémon […] per evitare il flood di entità in uno scontro lo ancoriamo in maniera emergente a stats di controllo».

## D350 — Quanti pet controlla un PG: un valore del PG

- Il numero massimo di pet legati è un **valore del PG** (il controllo), non una regola fissa: di base 1; l'Allevatore parte da 6; cresce con le statistiche (Autorità, empatia animale…) o con la passiva di un'abilità. Emerge da formule e modificatori come ogni valore derivato (D112, D119): nessun caso speciale per classe.
- È lo stesso limite per possedere e per controllare: così il numero di entità in uno scontro è ancorato al controllo di chi le porta.

## D351 — I pet agiscono nel turno, sotto il comando del giocatore

- Un pet è un'entità a tutti gli effetti: agisce nel suo turno sotto il comando del giocatore del padrone (D348). Abilità come «Comando: Attacca» danno al pet bonus di coordinamento con il padrone: sono abilità del padrone che hanno per bersaglio i propri pet.

## D352 — Le stalle: affidare un pet

- Un pet si può **affidare** a una stalla (o simile): mentre è affidato non conta nel controllo; per **reclamarlo** il padrone deve avere posto.

## D353 — Il legame è una risorsa che vede il Master

- Ogni pet ha il suo **legame** con il padrone: una risorsa. La vede solo il Master, salvo abilità specialistiche che ne permettono la visione (percezione graduale, D243, D308).
- Un legame alto può rendere un pet **permanente anche oltre il limite** di controllo.

- **Visione** (D354): è un caso del pezzo unico «chi ha visione su cosa, e perché».

## D354 — Un pezzo solo: chi ha visione su cosa, e perché

L'autore (02/12): «Ricollega fra loro i contratti, fanno tutti riferimento a un unico pezzo che sono chi ha visione su cosa e perché, servirà anche per i PNG e per i legami.»

- La segretezza è **un pezzo solo**, la **visione**: *chi* (un PG, un PNG, una creatura) ha visione su *cosa* (un dato indicato per id: un'entità, una sua risorsa, statistica, status, un obiettivo o un finale, un segreto di un legame, il dominio di un regno…), *con quale grado* (dalla scala minima, per esempio la fascia di livello, fino al valore esatto o alla scheda intera) e *perché* (la fonte).
- **Le fonti**, tutte uguali per il programma:
  - il **Master rivela** (una riga, che resta finché non la toglie);
  - un'**abilità o uno status percepisce**: un effetto passivo che dà visione su un dato per id, con un tipo di bersaglio e un grado (Empatia animale: il legame dei propri pet; Analisi: gli HP esatti di un avversario; Diplomazia: il dominio di un altro regno);
  - **esserne parte**: il proprio PG, la propria partecipazione, la propria organizzazione;
  - **saperlo da un altro**: una condivisione, un report, un PNG che racconta.
- **I due lati.** Ogni entità ha **gradi di lettura** (quanto vede degli altri) e **gradi di furtività** (quanto si nasconde, anche per singolo dato: il proprio livello, un proprio status, il proprio legame). La visione di un dato **emerge dal confronto** fra la lettura di chi guarda e la furtività di chi è guardato, con le stesse formule e gli stessi modificatori di tutto il resto: abilità, status e statistiche alzano l'una o l'altra. Il Master che rivela vale sempre.
- Senza visione un dato è segreto, o si mostra alla scala minima. Il programma non decide i casi: guarda solo le visioni (D112, D119).
- **Sono casi di questo pezzo**, e da qui si progettano insieme: status nascosti (D53), le schede dei PNG fra i bersagli (D231), la percezione dell'avversario (D243), obiettivi e finali segreti e chi conosce una missione (D245, D247, D274), condividere solo ciò che si conosce (D267, D274), che cosa sa un giocatore di un altro regno (D308), i domini degli altri (D328), la storia della reputazione (D336), il legame dei pet (D353), i segreti della mappa dei legami (`segreto_legame.rivelato_a`, `visibile_a`: colonne JSON da convertire), ciò che sa un PNG.
- **Contratto**: si progetta in un passo suo, dopo le maledizioni e prima del passo 2 dei famigli (il legame ne ha bisogno).

## D355 — Import ed export JSON del catalogo

L'autore (02/12, al ritorno, sulle domande dello studio dell'inserimento): sì, import ed export.

- Il catalogo si **esporta** in un file JSON e si **importa** da un file JSON. L'import fa prima una **prova a secco** (che cosa crea, che cosa cambia, che cosa non trova), risolve i nomi in id e crea come **abbozzi** (D6) le voci a cui si rimanda e che mancano.
- Serve a inserire i dati in blocco (anche con un agente) e a portare sul server il catalogo inserito in sviluppo, che D59 azzera al rilascio. D7 resta: riguardava l'Excel delle schede.
- Regole in [REGOLE/import_export.md](REGOLE/import_export.md); scelte tecniche 4500–4513.

## D356 — Uno status si crea al volo dall'editor delle meccaniche

- Come classi, razze e specie: scrivendo un nome che non esiste nell'editor delle meccaniche nasce uno status **abbozzo** con nome e polarità, che si completa poi nel catalogo. Sostituisce l'obbligo di D4 di crearlo prima nel catalogo.

## D357 — La Forgia chiede solo il nome

- I wizard Classe, Razza e Titolo chiedono solo il nome, come il Catalogo (D6); gli altri campi sono facoltativi. L'abilità iniziale di una classe diventa una **concessione** vera, non testo.

## D358 — Un innesco solo per tutti i sistemi

- Un'unica tabella di inneschi (quando scatta, ogni quanto) con un **effetto che è un'azione verso un'entità per id**: cambia una reputazione, cambia una statistica di regno, applica uno status, apre una missione, … `innesco_regno` e `innesco_reputazione` si convertono. I sistemi nuovi (missioni segrete, maledizioni, pet) non aggiungono tabelle: aggiungono azioni.

## D359 — Sciogliere un party lo archivia

- Come ogni organizzazione: un party sciolto si **archivia** (esce dagli elenchi, la storia e i membri passati restano), non si cancella.

## D360 — Un elenco unico «Da completare» per il Master

- Oltre al contatore di ogni elenco del catalogo, una pagina unica raccoglie tutto ciò che aspetta: gli abbozzi di ogni tipo e le descrizioni che aspettano i loro pezzi (bonus e malus delle maledizioni, D343; passive dei pet, D349). Ogni riga apre la voce nel suo editor.

## D361 — Togliere una maledizione sola

- Un'abilità o un miracolo può togliere il **ramo** intero («Maledizione», tutte) oppure **una maledizione precisa**, scelta per id. Nessun caso speciale: è lo stesso pezzo «rimuovi status» con un bersaglio più stretto.

## D362 — Le maledizioni di PNG e creature

- La stessa vista della tab «Maledizioni» del PG (dai, visibile o nascosta, ✕ con conferma) si riusa nella scheda del PNG e dell'esemplare.

## D363 — Il Maleficium è un dominio come gli altri

- Nessuna regola sua: resistenze e chi lo infligge si danno con i pezzi di sempre (modificatori, abilità, status).

## D364 — Il controllo dei pet cresce con l'Autorità e con i pezzi dati

- Il controllo (D350) ha una **formula** che lo fa crescere con l'**Autorità** (regola del Master, modificabile come le altre formule), più i modificatori dati da classi, passive, titoli (l'Allevatore parte da 6). Nessuna formula sul livello.

## D365 — Il pet in combattimento sta nel passo 2

- D348 (il pet agisce nel suo turno sotto il comando del giocatore del padrone) si fa nel passo 2 dei famigli, con stalle, comandi e legame, dopo il pezzo visione (D354).

## D366 — Il giocatore rinomina il suo pet

- Il giocatore cambia **solo il nome** dei propri esemplari legati; livello, EXP e abilità restano al Master.

## D367 — La memoria del catalogo vale anche fra le richieste

- La memoria delle definizioni del catalogo (giro TRIZ 5) resta fra una richiesta e l'altra, con un controllo che la butta quando il DB cambia da fuori dall'app (`PRAGMA data_version` per connessione, oltre al contatore delle scritture del catalogo). Le risposte devono restare identiche.

## D368 — Le etichette sono voci del catalogo, e l'editor delle meccaniche sceglie ogni voce per id

- Un'**etichetta** («Proiettile», «Fuoco») è una voce del catalogo con id, nome e altri nomi, come gli status: nell'editor si sceglie dall'elenco o si crea al volo come abbozzo (D6). Rider e «dopo un'abilità con #etichetta» la confrontano per id. Un'etichetta che è una sfera o un dio resta quella voce, come oggi.
- Nell'editor delle meccaniche si scelgono per id, con lo stesso campo di ricerca degli status (D356), anche il tipo di danno, la statistica, la sfera, la risorsa, le abilità citate (dopo quale abilità, combo, fusione) e la specie evocata. Le condizioni «è del tipo» e «è della taglia» restano testo (4660).

## D369 — I dadi del tavolo dei giocatori sono una regola del Master

- Un giocatore può dare i propri tiri (i dadi veri del tavolo) solo se il Master lo permette: la regola sì/no «Dadi del tavolo dei giocatori» (`dadi_del_tavolo`), seed **sì**, così il tavolo non cambia. Con «no» i tiri li fa il server e un giocatore che li manda riceve un rifiuto. Il Master può sempre dare i tiri. Vale per il gesto, «Usa» di un'abilità o di un oggetto, l'azione e la reazione dello scontro.
- Ogni tiro dato a mano resta segnato nel registro («Tiri dati a mano: …»), del Master come del giocatore, così si vede quali risultati vengono dal tavolo.
- Nato dal giro TRIZ del 03/12/2026 sull'harness per l'LLM: un client (anche un LLM che agisce per un giocatore) non deve potersi scegliere il tiro massimo, se il Master non lo vuole. Scelte tecniche 4900–4909.

## D370 — Un legame è di chi lo prova

L'autore (03/12, guardando la mappa dei legami di un giocatore): «Lock così come qualsiasi altro PG non deve poter vedere i legami altrui; la tab completa dei legami deve poterla vedere solo il Master.»

- Un legame lo vedono **solo chi l'ha scritto** (il PG nella cui mappa sta) **e il Master**. Vale anche per i legami del Master e anche quando il legame punta al PG di un altro giocatore: Lock non sa che Eric lo odia.
- Il Master può **rivelare** un legame a PG scelti (è la fonte «il Master rivela» di D354); a tutti insieme no. Spariscono «visibile a tutti» e l'impostazione di chi vede i legami nuovi.
- La mappa completa è solo del Master; il giocatore vede la mappa del proprio PG.
- È un caso di D354: quando la visione sarà un pezzo solo, `visibile_a` diventa una sua riga. Scelte tecniche 4910–4914.

## D371 — La visione: lettura contro furtività, compagni, alleati, organizzazioni

L'autore (03/12), sullo studio di D354 ([STUDIO_VISIONE.md](STUDIO_VISIONE.md)): si fa D354 **intero**.

- Senza visione, di un PNG o di una creatura il giocatore vede la vita come **stato a parole** (Illeso, Ferito, Gravemente ferito, A terra), mai il numero; nel pannello «Come è calcolato» i **passi suoi**, quelli che nominano valori del bersaglio senza numeri; nel registro **il danno o la cura che ha fatto** resta.
- **Soglia fissa**: lettura e furtività sono due derivate di ogni portatore; se la lettura di chi guarda è almeno la furtività di chi è guardato, la percezione dà il suo grado pieno, altrimenti un grado sotto. Niente dadi.
- **Compagni del gruppo** (D125): se ne vedono le risorse esatte, non statistiche né scheda. Degli altri PG il minimo (nome, fascia, stato a parole). Un PNG o un esemplare nel gruppo vale come un compagno; il proprio famiglio si vede per intero.
- **Chi guarda è un PG** (o un PNG, un esemplare): un giocatore con più PG non somma ciò che sanno.
- **Un'organizzazione è un osservatore**: una visione data a lei vale per ogni membro finché ne fa parte.

## D372 — Percepire, celare, Analisi: le formule e i casi della visione

L'autore (03/12), sul passo 3 di D354:

- **Lettura = 10 + INT/10, furtività = 10 + DEX/10**: due derivate di ogni portatore, con i valori di partenza (10 e 10) che il Master cambia come quelli di ogni derivata.
- **Celare abbassa la partenza**: chi ha la passiva fissa con che grado gli altri vedono quel suo dato; chi lo percepisce con lettura pari o superiore alla sua furtività lo vede lo stesso; il Master sempre.
- **Analisi rivela solo a chi la usa**: chi la lancia vede intero il bersaglio finché dura lo status «Rivelato»; nessun altro. Il registro dice solo che è analizzato.
- **Gli status nascosti (D53) restano del Master**: nessuna percezione li scopre; si mostrano come oggi.

## D373 — Il narrativo nella visione: legami, missioni, regni

L'autore (04/12), sul passo 4 di D354:

- **Ciò che è pubblico è il grado di partenza del dato**: una missione pubblica (D250) e una relazione fra regni pubblica (D308) le sanno tutti; il Master può negarle a un PG o a un'organizzazione («tutti tranne lui») o rivelarne una segreta a chi sceglie, con la visione.
- **Le copie della condivisione restano** (D267, D274): la copia di obiettivi e finali è lo stato della nuova partecipazione, non conoscenza; un elemento che chi condivide non conosce arriva ancora come segreto. Solo «chi conosce cosa» passa alla visione.
- **Si guarda con un PG scelto** (D371): la pagina delle missioni e quella dei regni guardano con un PG; senza PG indicato il server usa il primo PG del giocatore, mai l'unione di ciò che sanno i suoi PG.

## D374 — L'interfaccia del Master sulla visione: «rivela a…», «guarda come»

L'autore (04/12), sul passo 5 di D354:

- **Una pagina e dei pulsanti**: la pagina «Visione» (Mondo) elenca tutte le righe scritte, con i filtri, e permette di aggiungerle, cambiarle, toglierle e chiedere «Perché vede così?». Accanto a PNG, combattenti, legami, missioni e relazioni fra regni un pulsante «Rivela a…» apre la stessa finestra, già sul dato.
- **Un solo «guarda come»**: un selettore di PG nella barra del Master, con un avviso sempre visibile («Guardi come Kelvin»), vale per ogni pagina che lo sa fare (scontro e gesto, legami, missioni, regni) e si toglie con un clic.
- **Le spunte di oggi restano** («Alcuni» sui legami, rivela/nascondi i segreti, «chi conosce» nelle missioni, «pubblica» sulle relazioni): scrivono le stesse righe, che la pagina «Visione» mostra.

## D375 — I famigli, passo 2: in campo, stalle, legame, morte

L'autore (04/12), sul passo 2 dei famigli (D348, D351–D353, D365):

- **In campo li chiama il giocatore**: durante lo scontro, nel turno del suo PG, chiamare o ritirare un pet costa **l'azione bonus**; il pet entra nell'ordine dopo il padrone e agisce dal suo turno, comandato dal giocatore (il Master può sempre). Nessun pet entra da solo.
- **Uno alla volta**: quanti pet un PG può avere in campo insieme è un **valore del PG**, di base 1, che le abilità (attive o passive, es. «Comando Incrociato») alzano come ogni valore modificabile. Il controllo (D350) resta il limite dei legami.
- **La stalla è un luogo del mondo**: è una possibilità di un **possedimento** (se la sede dell'Eclissi ha una stalla, può tenere dei pet). Il giocatore affida e reclama i pet del suo PG, per ora senza costo (il prezzo è un contratto della mappa del denaro, [STUDIO_DENARO.md](STUDIO_DENARO.md)); il Master può sempre. Affidato, il pet non conta nel controllo; per reclamarlo serve posto.
- **Il legame è una risorsa 0–100** (D353): parte da un valore di partenza e la cambiano il Master, le abilità e gli status, come ogni risorsa; nessun aumento automatico. Sopra una soglia il pet non conta nel controllo. Partenza e soglia sono regole del Master.
- **A 0 HP il pet muore**, subito (non va a terra come un PG), e **resta legato** finché il Master non scioglie il legame; si può resuscitare.

## D376 — I famigli, passo 2: il modello

L'autore (04/12), sulle scelte di modello di D375:

- **La stalla è una misura**: una misura del catalogo con il flag «posti per pet»; un possedimento con quella misura sopra 0 è una stalla con quei posti. I modificatori delle misure la danno o la alzano, come ogni misura.
- **Qualunque stalla con posto**: il giocatore affida a una stalla qualsiasi con posti liberi; chi tiene il possedimento non deve acconsentire (il prezzo arriverà con il denaro).
- **Il legame non lo vede nemmeno il padrone**: è un dato della visione con partenza «niente» per tutti; lo mostrano un'abilità che percepisce o il Master che rivela.
- **Tre passi**: (1) il pet in campo e la morte, (2) le stalle, (3) il legame.

## D377 — Il legame: una risorsa che solo il percepire e il Master mostrano

L'autore (04/12), sul terzo passo di D376:

- **Il legame è una risorsa del catalogo** («Legame», massimo 100, nessuna rigenerazione) che ogni pet legato possiede come HP e MP: abilità, status e Master la cambiano con i pezzi che ci sono già; sciolto il legame, la riga si toglie.
- **Il campo «legame» della visione**, con partenza nulla: lo coprono solo un'abilità che percepisce quel campo, il Master che rivela e saperlo da un altro. Né l'essere padrone (il famiglio «intero», D371), né i compagni di gruppo, né Analisi lo mostrano.

## D378 — Le abilità di comando: il bersaglio «i propri pet»

L'autore (04/12), su D351:

- Un effetto può avere per bersaglio **i propri pet**: solo gli esemplari legati a chi usa l'abilità. In scontro quelli in campo; fuori dallo scontro quelli che sono con il padrone (non affidati a una stalla).
- **Senza pet raggiungibili l'abilità si rifiuta** («nessun pet da comandare»): non si usa e non costa.
- **Le evocazioni non sono pet**, ma un **talento** può estendere le abilità di comando anche alle evocazioni (una classe fra evocatore e domatore): è un comportamento di un'abilità passiva, «comanda le evocazioni».

---

## D379 — Il calendario: una lettura dell'orologio, eventi, porzioni, il tempo per tutti

L'autore (04/12), sullo studio del calendario ([STUDIO_CALENDARIO.md](STUDIO_CALENDARIO.md)); chiude il contratto di D261 e il residuo di D205:

- Il calendario è **una lettura dell'orologio della campagna** che raccoglie i fatti datati dei sistemi (scadenze, inneschi, mandati, storie), con la data detta da un calendario che è un dato del Master (seed: dodici mesi da 30, D315). Passato e futuro sullo stesso asse.
- **Solo tempo di gioco**: gli appuntamenti e i conti alla rovescia dei giocatori sono sull'orologio della campagna, non in date reali.
- **Gli eventi del Master** sono nascosti finché non li rivela a PG scelti (la visione, D354). **Il giocatore** si segna eventi personali, che vedono solo lui e il Master, e può **proporre** un evento del mondo con una richiesta, che il Master accetta.
- **L'analisi differenziale** è il confronto delle voci: una porzione (una finestra di tempo e un filtro) mostra che cosa è successo per entità, due porzioni si confrontano con i delta che i sistemi conoscono. Com'era lo stato del mondo a una data resta fuori.
- **Il tempo per tutti** (D205): una creatura o un PNG lontani dal gruppo vivono il tempo che manca loro quando qualcuno li legge di nuovo, come se avessero riposato. Nessun processo in background.

---

## D380 — Due calendari, i cicli che concedono status, le sessioni con l'ora di gioco

L'autore (04/12), sulla seconda stesura dello studio del calendario ([STUDIO_CALENDARIO.md](STUDIO_CALENDARIO.md) §7):

- **Due calendari sullo stesso orologio**: quello di Aethermoor (le ere, l'anno 1844) e quello del mondo reale della finzione, dove i personaggi giocano all'MMO (un'ora reale vale tre ore di gioco). Ogni data si legge in tutti e due; un calendario è un dato del Master, non codice.
- **I cicli hanno risvolti meccanici**: un ciclo del tempo (luna piena, notte, stagioni magiche, eclissi) o un evento che dura è una fonte che **concede uno status** finché dura (D112, D113); il motore lo applica come ogni status. Quali cicli ci sono e che cosa danno lo decide il Master.
- **Una sessione del tavolo ricorda l'ora di gioco** a cui è cominciata: «che cosa è successo dall'ultima sessione» è una porzione, e le pagine del diario hanno la data di gioco.
- **Si parte dai calendari** (passo 1 dello studio), base di tutto il resto.

---

## D381 — Le routine: abitudini che occupano il tempo e lo fanno contare

L'autore (04/12), sullo studio delle routine ([STUDIO_ROUTINE.md](STUDIO_ROUTINE.md)):

- Una **routine** è un ciclo di gesti (D224) in un contesto, con una durata, che occupa l'agenda del PG sul calendario (D379): una tantum (una macro) o ricorrente. Il giocatore la imposta nei tempi morti; si risolve quando l'orologio passa sopra di lei o quando il PG si legge di nuovo.
- **Il Master approva il modello di una routine la prima volta**, poi le ripetizioni non chiedono più. Tempo, risorse spese, usi contati, esperienza e bottino si applicano da soli; il **progresso delle abilità resta una proposta** che il Master accetta in blocco (D66).
- **Il rendimento decrescente si conta sulla fonte**: quel manuale, quella specie di mob (poi quel luogo). Cambiare preda o libro lo ripristina.
- **Il combattimento si risolve a quanti**: un mob alla volta, esemplare vero della sua specie, con i dadi del server, esperienza e bottino al momento in cui è sconfitto, risorse che restano spese; condizioni di stop prima della morte.
- **Una routine si può scoprire**: è un fatto del PG nella visione (D354), con partenza nulla; la scoprono le abilità che percepiscono, il Master che rivela, saperlo da un altro.

## D382 — Il calendario, passo 2: che cosa vede un PG del tempo

L'autore (04/12), sul passo 2 dello studio del calendario ([STUDIO_CALENDARIO.md](STUDIO_CALENDARIO.md)):

- **La visione si estende**: gli inneschi, i seggi (il mandato), i vassallaggi, gli eventi della storia dei regni, gli eventi della reputazione e le posizioni dei possedimenti diventano dati del narrativo (D373), sì/no come missioni e relazioni. Il Master ne rivela o ne nega uno alla volta; il resto lo dice il grado di partenza.
- **Un PG sa da sé ciò di cui è parte**: i suoi vassallaggi (da signore o da vassallo) e i loro contratti, il seggio in cui siede, gli spostamenti dei suoi possedimenti e la storia che li tocca, i cambi della sua reputazione; e **gli inneschi del suo PG**.
- **Tutto il resto parte nascosto**: la fine dei mandati degli altri, la storia del suo regno, gli inneschi del Master. Il Master li rivela quando vuole.

## D383 — Il calendario, passo 3: gli eventi

L'autore (04/12), sul passo 3 dello studio del calendario ([STUDIO_CALENDARIO.md](STUDIO_CALENDARIO.md)):

- **Un evento è un innesco** (D358) con l'azione «evento»: ora, ricorrenza, visione e calendario sono quelli dell'innesco. Ha in più **una durata** facoltativa (dura dal… al…) e può essere **del mondo**, senza un proprietario (la Guerra della Primavera, un festival).
- **Quando l'orologio passa sopra un evento non succede niente**: è una nota sul calendario, che diventa passata o in corso. Il Master può segnare un suo evento **«avvisami»**: allora scattato è un avviso da registrare, come gli altri inneschi.
- **Il giocatore propone un evento del mondo** con una richiesta; accettata, l'evento nasce del mondo e **il PG che l'ha proposto lo conosce**. Agli altri lo rivela il Master.
- **Un evento del Master può essere pubblico**: come una relazione pubblica (D308) lo sanno tutti; il Master può negarlo a qualcuno.

## D384 — Il calendario, passo 4: la vista

L'autore (04/12), sul passo 4 dello studio del calendario ([STUDIO_CALENDARIO.md](STUDIO_CALENDARIO.md)):

- **Una pagina e un riquadro**: la pagina «Calendario» con mese, settimana e agenda (per il Master in Campagna, per il giocatore nel Diario, con un suo PG), e sulla plancia del Master e su quella del PG un riquadro compatto «Prossimamente» con le prossime voci e il conto alla rovescia, che apre la pagina.
- **La settimana è quella del calendario mostrato**; un calendario senza giorni della settimana (Aethermoor oggi) la conta di 7 giorni dal primo del mese (1–7, 8–14…, l'ultima più corta), e il suo mese si dispone su 7 colonne.

## D385 — Il calendario, passo 5: i cicli che concedono

L'autore (04/12), sul passo 5 dello studio del calendario ([STUDIO_CALENDARIO.md](STUDIO_CALENDARIO.md)):

- **Un ciclo è un evento che ricorre e dura** (la luna piena: ogni 29 giorni, per una notte). Nessuna entità nuova: un evento, che ricorra o no, se ha una durata può concedere status e abilità mentre dura, e solo mentre dura.
- **A chi lo dice chi lo possiede**: un evento del mondo concede a tutti (i PG e i PNG), di un'organizzazione ai suoi membri, di un PG a lui.

## D386 — Il calendario, passo 5: gli eventi concedono anche agli esemplari

L'autore (04/12), sull'estensione agli esemplari di D385:

- **Un evento del mondo** concede a tutti gli esemplari **vivi**: i pet legati e anche i nemici nati da uno scontro o da un incontro della Forgia.
- **Ai pet arriva ciò che concede un evento di un'organizzazione o del PG** solo se il padrone ha **una passiva che lo estende**: un comportamento delle passive, «estende ai pet», da qualunque fonte (D112). Vale per gli eventi delle sue organizzazioni e per i suoi, e solo per i pet **che sono con lui** (non affidati a una stalla).
- **Le passive di un esemplare contano sulle sue statistiche**, concesse o sue.
- **Un esemplare riceve l'insight come un PG** la prima volta che una concessione vale per lui (D88, D95).

## D387 — Il calendario, passo 6: le porzioni e il confronto

L'autore (04/12), sul passo 6 dello studio del calendario ([STUDIO_CALENDARIO.md](STUDIO_CALENDARIO.md)):

- **La finestra di una porzione è fissa o relativa all'adesso**: dal giorno X al giorno Y, oppure «gli ultimi N giorni e i prossimi M», che seguono l'orologio. «Dall'ultima sessione» verrà con il passo 8.
- **Il confronto è un riepilogo per entità**: per ogni entità, affiancate le due porzioni, quante voci per genere e i delta che le fonti conoscono (la reputazione, i possedimenti passati di mano, le missioni aperte e chiuse), con la differenza.
- **Un obiettivo spuntato ricorda l'ora di gioco della spunta**, da adesso in poi: diventa una voce del calendario e conta nel confronto. Quelli già spuntati restano senza.
- **Porzioni e confronto sono solo del Master**, che può guardare anche come un PG (ciò che il PG sa).

## D388 — Il calendario, passo 7: il tempo pigro

L'autore (04/12), sul passo 7 dello studio del calendario ([STUDIO_CALENDARIO.md](STUDIO_CALENDARIO.md)); chiude il residuo di D205 con D379:

- **Recupera chiunque sia rimasto indietro**: ogni PNG ed esemplare vivo che non ha vissuto il tempo del mondo lo vive riposando quando qualcuno lo legge, anche un membro del gruppo che il Master non ha scelto. Chi quel tempo l'ha già vissuto (scelto quando il tempo passa, o in uno scontro) non lo rivive. I PG restano come prima: vivono il tempo che il Master fa passare per loro.

---

## D389 — Il calendario, passo 8: le sessioni con l'ora di gioco, il diario datato

L'autore (04/12), sul passo 8 dello studio del calendario ([STUDIO_CALENDARIO.md](STUDIO_CALENDARIO.md)); C11, D380:

- **Una porzione può essere una sessione del tavolo**, scelta per numero, oppure **«l'ultima»**, che segue sempre la sessione in corso: dall'ora di gioco a cui è cominciata all'inizio della successiva (o ad adesso).
- **La data di gioco di una pagina del diario** è l'ora di adesso quando la si scrive, e **l'autore la può correggere** (per raccontare un giorno passato).
- **L'inizio di ogni sessione è una voce del calendario**, vista da tutti, Master e giocatori.
- **Le sessioni già giocate**: quella in corso prende l'ora di adesso; **il Master può scrivere o correggere l'ora d'inizio di ogni sessione**, anche passata.

---

## D390 — Le routine, passo R-1: che cosa torna in approvazione, i blocchi che si sovrappongono, il livello delle prede

L'autore (04/12), sul passo R-1 dello studio delle routine ([STUDIO_ROUTINE.md](STUDIO_ROUTINE.md)):

- **Torna in approvazione solo ciò che rende**: il contesto, i passi del ciclo (abilità, prede, fonti) e le condizioni di stop. Il nome, l'orario, la ricorrenza e la durata del blocco il giocatore li cambia libero.
- **Due blocchi dello stesso PG che si sovrappongono**: si avvisa il giocatore della routine già presente e si fa scegliere quale prevale. Una routine una tantum che prevale vale solo in quel blocco; una routine ricorrente che prevale vale su tutte le istanze che si sovrappongono, e l'avviso lo dice.
- **Finché non c'è la mappa dei luoghi, il livello delle prede lo scrive la routine** (la specie e il livello), e il Master lo vede quando approva.

---

## D391 — Il backlash dai dati: il livello richiesto, lo scarto, i modificatori, il d100 e le fasce come status

L'autore (04/12). Sostituisce la scelta tecnica 252 (il «+2 al backlash» solo informazione, il contraccolpo deciso dal Master) e in parte la 269 (l'overcast «Sì/No» della Forgia):

- **Il livello di lancio è il livello richiesto** dall'effetto. Chi lancia lancia sempre con il grado pieno del paradigma: non si sceglie un livello più basso.
- **Lo scarto**: per ogni sfera, quanto il grado è sotto il richiesto (mai sotto 0). Il rischio conta lo scarto peggiore, per il suo peso. Se il Master toglie l'overcast, lo scarto conta 0.
- **I pesi sono regole** della campagna: lo scarto 1, una sfera pura 2, una coppia pericolosa 2, una coppia debole 1.
- **I fattori situazionali sono modificatori**: un bersaglio nuovo, «Rischio di backlash», su status e passive. Il seme: «Fatica magica» +1, «Turbamento emotivo» +1, «Concentrazione spezzata» +3, «Zona antimagia» +2; la passiva «Protezione dal backlash» −1. Nella Forgia non ci sono più caselle con un numero: si scelgono gli status e le passive del catalogo che portano la riga.
- **Probabilità** = punti × la percentuale per punto (regola, 10) + il rischio della meccanica, fra 0 e 100. **Gravità** = la base × il moltiplicatore (regola, 2) + i punti, mai sotto 0. La base è una regola a scala: il livello richiesto o il grado.
- **Un d100 al lancio**, con una funzione sola che usano il motore e la stima della Forgia.
- **Le fasce**: le soglie sono regole (8, 15, 20, 25; sopra, catastrofico); ogni fascia è uno status del catalogo, trovato dal suo flag. Se il backlash avviene, chi lancia prende lo status della fascia, con l'uso come fonte.
- **L'uso registra il backlash** (probabilità, gravità, fascia, tiro, se è avvenuto); il Master può correggere «avvenuto».

## D392 — Il Grado X di una sfera porta a una teoria magica, non a una sfera nuova

L'autore (04/12). Corregge la Progressione («al Grado X il giocatore crea la propria sfera»):

- Al Grado X di una sfera nasce una **teoria magica**: un'applicazione specifica della materia (Aqua X → «Aqua: Flusso», tutto ciò che scorre, anche la magia). Nel programma è la specializzazione di fine ciclo (D32), con i suoi gradi.
- **Una teoria non avanza da sola**: il giocatore spiega il concetto dentro la sfera, ne ricava incantesimi o teorie e convince il Master, che concede gli avanzamenti (coerente con D66). Progettare il percorso di studio è parte del gioco.
- Il principio: la magia è libertà, le sfere si comportano come insiemi intersecabili.

## D393 — L'astrazione: un contratto di fine gioco, la memoria dei progenitori

L'autore (04/12):

- **Una sfera nuova nasce solo per astrazione.** Chi porta più sfere a convergere su un concetto (per ora almeno 3 o 4 teorie o specializzazioni sullo stesso tema, per esempio l'elettricità) può astrarsi e diventare quella sfera.
- **Il rituale non è definito**: c'è solo il contratto. Entra: la convergenza e i requisiti (da definire quando servirà). Esce, senza ritorno: la sfera nuova; chi si astrae sparisce dalla storia e dai ricordi dei mortali; le leggi del mondo cambiano retroattivamente.
- **I possessori**: diventa possessore della sfera nuova chi era investito nei suoi concetti, con un grado proporzionale all'investimento (come la crittografia, capita da chi conosceva i teoremi applicati).
- **La compatibilità** della sfera nuova: Forte con le sfere da cui è nata, Neutra con le altre finché il Master non decide.
- **La memoria**: nessun mortale ricorda un progenitore; lo si conosce solo studiando fonti e testimonianze, senza poterlo provare del tutto. Le divinità e le entità di scala mitica sono fuori dal ciclo e ricordano. Niente echi, coscienze residue o influenze della personalità dei progenitori.
- Spatium e Tempus hanno progenitori fuori dall'universo (Padre Tempo e Madre Spazio): conoscenza dell'autore, non del mondo.
- Nel programma, oggi, niente: l'astrazione non si costruisce finché non capita.

## D394 — L'apoteosi: il fine gioco orizzontale, lo stato di Apoteosi

L'autore (04/12). L'apoteosi non è più un incantesimo a dieci sfere:

- **Due fini gioco simmetrici.** Astrazione: verticale, si dà sé stessi e si diventa una sfera (codice aperto). Apoteosi: orizzontale, maestria ampia su molte sfere, si resta sé stessi e si sale a scala mitica o divina (codice di un'azienda, come i domini). Il «Grado Celestiale» della Progressione ne è l'aggancio.
- **Lo stato di Apoteosi** è il sintomo: uno status del catalogo, temporaneo, che il Master concede; mentre dura il backlash non può avvenire, perché porta i punti di rischio a 0. Nessuna regola speciale nel motore: è un modificatore come gli altri.
- **Niente tetto alle sfere di un incantesimo** (la libertà di D392): un incantesimo ha quante sfere vuole.
- *Come è fatto (revisione 0096).* Il tetto di tre era solo nel programma (Forgia, richiesta, router delle abilità): nessuno schema cambia. Il rischio % della meccanica entra nei punti del backlash come fattore «meccanica» (rischio / percentuale per punto) prima dei modificatori, così un modificatore vale su tutto il rischio e «imposta 0» lo azzera senza un caso a parte nel motore; effetto voluto (stessi punti, D391): la gravità cresce di rischio / percentuale.
- *Punto aperto per l'autore.* Per D17 le `somma` si applicano dopo l'`imposta`: Apoteosi con «Concentrazione spezzata» (+3) dà 3 punti, il 30%. Se il backlash deve essere impossibile in ogni caso serve una regola in più.

## D395 — Il Mana sul grado, l'esito deciso dalla fascia, il tetto

L'autore (04/12). Chiude il punto aperto di D394 e sostituisce la scelta tecnica 5115 (la correzione del Master non metteva né toglieva lo status) e la 5114 (le reazioni senza backlash):

- **Il Mana si paga sul grado.** Il costo è la formula del costo dell'incantesimo al livello efficace = il più basso fra il livello richiesto e il grado minore del paradigma fra le sfere dell'incantesimo, minimo 1. Il livello richiesto decide ancora il backlash e il tetto dell'effetto. La bomba termobarica (Vis + Spatium + Ignis, richiesto 7) lanciata al Grado I costa come un incantesimo combinato di livello 1 (30), non 840. La Forgia e l'anteprima mostrano il costo che paga chi lancia.
- **La fascia decide l'esito dell'incantesimo**, come dato dello status della fascia: minore va a segno; moderato va a segno ridotto (seme ×0,5); maggiore, grave e catastrofico falliscono (nessun effetto sui bersagli). Il tiro del backlash si risolve prima degli effetti.
- **Gli effetti minimi delle fasce sono dati** che il Master cambia: minore un piccolo malus; moderato danno a chi lancia = gravità, più un malus; maggiore danno = gravità × 2 e un malus più lungo; grave danno = gravità × 3 e una cicatrice permanente (nessuna durata); catastrofico chi lancia va a terra. Il moltiplicatore del danno è un dato dello status; le durate restano quelle di prima.
- **Un'operazione nuova dei modificatori, il «tetto»**, nel calcolo unico (D17): si applica per ultima, vale per ogni bersaglio. Apoteosi usa «tetto 0» invece di «imposta 0»: il backlash non avviene nemmeno con «Concentrazione spezzata».
- **La protezione scala con l'intensità**: «Protezione dal backlash» toglie un punto per ogni intensità della sua concessione o istanza, con un fattore sulla riga (−1 × intensità), senza un caso a parte.
- **La correzione del Master corregge anche lo status**: cambiare «avvenuto» o togliere l'overcast mette, toglie o sostituisce lo status della fascia in una chiamata sola.
- **Anche le reazioni tirano il backlash**, con la stessa funzione.
- *Come è fatto (revisione 0097).* Scelte tecniche 5130–5146.

## D396 — La teoria al Grado X è un nodo dell'albero della sfera, con i suoi gradi

> **Rivista da D428 e D429 (05/12).** La teoria non somma il suo grado a quello della sfera madre: lo prende in
> prestito (sfera X + teoria I → X) e si somma solo quando arriva anch'essa al X (XX); sfera XX fusa + teoria IV → XX.
> E il nodo concesso dalla specializzazione va via quando la specializzazione si toglie.

L'autore (04/12). Precisa D392 e D32:

- **La specializzazione di fine ciclo può concedere, in una richiesta sola, un nodo dell'albero dell'abilità che chiude il ciclo**: una skill che ne deriva (la teoria «Aqua: Flusso» sotto la conoscenza di Aqua), già del catalogo o creata lì, con i suoi gradi I–X. Nasce al grado I sotto l'istanza che chiude il ciclo ed è del personaggio: sale con i gradi che il Master concede (D66). È il ramo di quel ciclo (un ramo per ciclo).
- **Lanciando con la teoria, il suo grado è il grado padroneggiato della sfera madre più i gradi della teoria**: una teoria al Grado I sotto una sfera a X vale 11, e non dà overcast su un incantesimo di livello 10. Con il nodo fuso di D100 (due cicli, XX) la teoria al Grado I vale 21.
- Nessun caso per nome: vale per ogni nodo di un albero di sfera scelto nel paradigma (D10), con gli antenati padroneggiati.
- *Come è fatto (revisione 0098).* Scelte tecniche 5150–5155.

## D397 — Il Mago nasce con Vis e il Dardo arcano

L'autore (04/12):

- **La classe «Mago» concede alla creazione**, con concessioni come le altre (D80, non vincolate): la conoscenza di **Vis al Grado I**, l'incantesimo **«Dardo arcano»** (Vis, 20 MP, ricarica 1 turno, colpisce sempre) e l'oggetto **«Grimorio Basilare»** (il Dardo e 2 slot liberi: solo l'oggetto e il suo testo). Un Mago nuovo lancia subito il Dardo.
- **Il nome è «Dardo arcano» ovunque** (codice, seme, testi, DB esistenti): la migrazione rinomina per id; il nome di prima resta un altro nome.
- *Come è fatto (revisione 0098).* Scelte tecniche 5156–5160.

## D398 — Il nucleo magico è una skill del catalogo con i suoi gradi

L'autore (04/12). Sostituisce i campi `magia.nucleo` e `magia.talenti` scritti a mano:

- **«Nucleo magico» è una skill del catalogo con i suoi gradi**, riconosciuta da un flag (`nucleo_magico`), mai dal nome. Il suo grado, più i gradi che un talento affine concede o aggiunge (una concessione dell'abilità, oppure un modificatore sui gradi del nucleo), abbassa il divisore del moltiplicatore magico: `max(minimo, base − passo × gradi)`.
- **I numeri della formula sono regole** (D26): base 100, passo 10, minimo 10.
- I valori scritti a mano si convertono fedelmente (D59): nucleo + talenti diventano il grado del nucleo magico del personaggio. I campi spariscono da schema e interfaccia.
- *Come è fatto (revisione 0098).* Scelte tecniche 5161–5164.

## D399 — Una cura rialza un alleato a terra

L'autore (04/12). Supera la correzione della prova «Serata» (B1, commit 71da5bb), che rifiutava la cura su un alleato a terra:

- **Una cura su un alleato a terra, non morto, lo rialza** con gli HP che gli dà. Su un alleato morto (la morte segnata dal Master, un esemplare non più vivo) si rifiuta, come prima.
- **Contratto futuro**, senza codice per ora: «skill di rianimazione che annullano il conto alla rovescia dopo la morte e riportano nello scontro».
- *Come è fatto.* Scelte tecniche 5165–5167.

## D400 — Un esemplare usa in combattimento le abilità della sua specie

L'autore (04/12). Completa D346 (e le scelte tecniche 3650, 4325, 4326):

- **Il motore carica le abilità di un esemplare**: quelle che la sua specie concede e le sue, come per un personaggio. Le statistiche restano quelle della scala del livello (D205).
- **Ricariche e storico d'uso stanno sull'esemplare**, come su un PG o un PNG.
- *Come è fatto (revisione 0098).* Scelte tecniche 5168–5174.

## D401 — Un incantesimo si usa senza definizione

L'autore (04/12). Risponde a B3 della prova «Magia» (l'origine «improvvisato» diventava una skill):

- **Nello scontro e nel gesto un PG lancia un incantesimo dato al momento**: descrizione, sfere, meccanica (lo schema delle meccaniche, validato, con i modelli che ci sono) e livello richiesto, che il Master fissa o conferma.
- **Passa dalle stesse funzioni di ogni lancio**: gradi del paradigma, scarto, Mana sul grado (D395), backlash, tetto dell'effetto (D391), visione.
- **Si registra un uso con la definizione in linea**; nessuna abilità nasce, né nel catalogo né sul PG. Le conoscenze delle sfere contano l'uso come per ogni incantesimo.
- **L'origine «improvvisato» di una richiesta non produce più una skill**: la proposta si rifiuta (si usa «Improvvisa»).
- *Come è fatto (revisione 0099).* Scelte tecniche 5200–5209.

## D402 — La fusione di incantesimi conosciuti

> **Rivista da D446 (05/12).** Per ogni parte componibile il giocatore sceglie da quale fonte prenderla; il valore di
> partenza è il più favorevole (livello e rischio: il più alto). Due fonti di base, di più con una capacità concessa.

L'autore (04/12):

- **Da due o più incantesimi del PG nasce un improvvisato** con l'unione delle sfere e degli effetti. Il Master conferma o fissa il livello.
- **Si usa come uso improvvisato** (D401) **oppure come proposta di incantesimo permanente** (una richiesta, D13).
- *Come è fatto.* Scelte tecniche 5210–5212.

## D403 — Ciò che un PG ha visto lanciare è un dato

> **Precisata da D440 (05/12).** Il visto nasconde le sfere che chi guarda non conosce, anche se il danno le
> tradirebbe; chi è a terra non riceve visti.

L'autore (04/12):

- **Ciò che un PG ha visto lanciare, filtrato dalla visione (D354), diventa un record citabile per imitare.**
- **Il record tiene l'effetto e solo le sfere che il PG riconosce**, cioè quelle che ha studiato. Le sfere che non conosce entrano al grado 0.
- *Come è fatto (revisione 0099).* Scelte tecniche 5213–5217.

## D404 — Consolidare un improvvisato, con la pratica o nel grimorio

> **Rivista da D447 (05/12).** Il grimorio è lo strumento che insegna a creare un incantesimo: il giocatore lo descrive
> a parole, il Master lo contestualizza e lo approva (una richiesta). Anche scrivere un improvvisato in uno slot passa
> da quella richiesta. Il «Grimorio Basilare» è Epico.

L'autore (04/12):

- **Con la pratica**: una richiesta (D13); accettata, il PG conosce l'incantesimo al Grado I, 1%.
- **Subito, in uno slot del grimorio**: gli slot sono un numero sulla definizione dell'oggetto; gli slot pieni indicano l'incantesimo per id. Il «Grimorio Basilare» ha 2 slot liberi (D397).
- *Come è fatto (revisione 0099).* Scelte tecniche 5218–5223.

## D405 — Stesso nome, altra idea: una variante collegata

L'autore (04/12). Risponde a B4 della prova «Magia» e precisa D1:

- **Una proposta con lo stesso nome ma sfere o meccanica diverse crea una variante collegata**, non una sostituzione: l'originale resta com'è.
- **Nella decisione il Master vede il confronto** fra l'originale e la proposta.
- Con lo stesso nome e la stessa idea vale ancora la definizione che c'è già (D1).
- *Come è fatto (revisione 0099).* Scelte tecniche 5224–5228.

## D406 — La sessione sa chi è al tavolo

L'autore (04/12), dal backlog di dicembre (i pezzi del tavolo):

- **Una sessione sa quali PG sono presenti**: si segna aprendo la sessione e si cambia durante.
- **Le azioni di gruppo toccano solo i presenti**: il riposo del gruppo, lo scontro «di tutti», il bottino.
- Resta l'orologio unico: i presenti di ogni PG (il tempo asincrono) non sono questo pezzo, e questo pezzo non li chiude.
- *Come è fatto (revisione 0100).* Scelte tecniche 5250–5253.

## D407 — Il contenuto di partenza si gioca

L'autore (04/12):

- **Le classi concedono la loro abilità di partenza con le concessioni** (D80), come il Mago: Guerriero «Attacco Possente», Ladro «Colpo Furtivo», Chierico «Cura Minore» (Creazione personaggio).
- **Un bestiario minimo del canone**: le creature della Valle (Zona Alba Chiara), con livello, rarità, taglia proposta e ciò che lasciano come concessioni di oggetti della specie.
- Il seme dei DB nuovi e la migrazione dei DB esistenti sono lo stesso.
- *Come è fatto (revisione 0100).* Scelte tecniche 5254–5258.

## D408 — Lo scontro si chiude con l'EXP e il bottino

L'autore (04/12):

- **L'EXP è un dato**: la regola del canone (Progressione §2) con i numeri nella tabella `regola`: 2% a pari livello, ±1 per livello di differenza, fra 0 e 10%; metà contro un bersaglio inerme o inattivo; dal livello 10 metà, dal 50 un quarto; × grado³ della rarità.
- **Il bottino sono oggetti e monete** dati ai PG presenti (D406).
- Vale per lo scontro strutturato (la plancia) e per quello diretto (l'incontro della Forgia).
- *Come è fatto (revisione 0100).* Scelte tecniche 5259–5265.

## D409 — Il racconto della sessione

> **Completata da D450 (05/12).** Il racconto dice anche cadute e rialzi, improvvisati e backlash; una pagina del
> diario sta nella sessione della sua data di gioco.

L'autore (04/12):

- **Una lettura della sessione racconta la serata**: i gesti, gli scontri con l'esito, il tempo passato, le pagine del diario, l'EXP e il bottino.
- **Per un giocatore passa dalla visione** (D354): ciò che riguarda i suoi PG, e chi il PG non conosce resta «qualcuno».
- *Come è fatto (revisione 0100).* Scelte tecniche 5266–5270.

## D410 — I numeri del gioco sono regole

L'autore (04/12), dal rapporto TRIZ (C2):

- **Ogni numero di regola ancora scritto nel codice diventa una riga di `regola`** (D26), letta mentre il programma gira. Il valore di partenza è quello di oggi: nulla cambia al tavolo finché il Master non lo cambia.
- Sono 47 regole nuove: il costo, il tempo e la ricarica degli incantesimi, il livello massimo di lancio, la metamagia per sfera e la sintonia delle zone; il costo e il grado dei miracoli; la morte (livello protetto, livelli persi, con la tracotanza); la creazione e il level up; il danno e la vita delle creature, le taglie; la scala del livello di chi non ha statistiche; le fasce di difficoltà e i tiri del bottino della Forgia; il critico e i limiti del colpire del motore, il danno di un incantesimo senza formula.
- *Rivista da D461–D463: durata del turno, tabelle di nomi e valori del motore sono dati.* **Restano nel codice**, perché non sono numeri di una regola ma il telaio o un vocabolario: la durata del turno (l'impalcatura del tempo, D15), i limiti di lunghezza del nome e i tetti tecnici, le tabelle di nomi (gradi di potere, profili di bottino, zone magiche, linee di potere, metamagie, scala del favore), i valori predefiniti del motore. Restano domande per l'autore.
- *Come è fatto (revisione 0101).* Scelte tecniche 5300–5309.

## D411 — Via il mock del frontend

L'autore (04/12), dal rapporto TRIZ (C3):

- **Il frontend parla solo con il backend**: tolti `src/api/mock.ts`, `.env.mock` e `npm run dev:mock`. Il mockup resta come archivio di riferimento visivo.
- *Come è fatto.* Scelta tecnica 5305.

## D412 — Le derivate sono catalogo

L'autore (04/12), dal rapporto TRIZ (C1):

- **Le statistiche derivate** (carico, evasione, precisione, difesa, critico, lettura, furtività…) **sono voci di un catalogo**, `derivata`, con la formula come dato: un albero di espressione, mai testo eseguito.
- Il seme riscrive le 20 derivate di prima con gli stessi numeri e gli stessi testi.
- Il Master aggiunge o cambia una derivata scrivendo il catalogo (l'import JSON, D355): vale da subito.
- *Come è fatto (revisione 0101).* Scelte tecniche 5310–5319.

## D413 — Le rarità sono catalogo

L'autore (04/12), dal rapporto TRIZ (C9):

- **La scala delle rarità è una tabella**, `rarita`: chiave, nome, ordine e i numeri che porta (danno base delle armi, moltiplicatore delle creature, ultimo livello per cui è la rarità tipica di un'arma).
- Le colonne `rarita` delle altre tabelle la indicano. Una rarità nuova vale subito ovunque.
- Il seme sono gli otto gradini di oggi.
- *Come è fatto (revisione 0101).* Scelte tecniche 5320–5325.

## D414 — Il seme è un catalogo JSON

> **Completata da D467** (05/12): il seed di un DB nuovo importa le voci dal file, con i loro id.

L'autore (04/12), dal rapporto TRIZ (C4):

- **Il catalogo di partenza di un DB nuovo è un file solo**, `backend/app/seme/catalogo.json`, nel formato dell'import JSON (D355): voci, combinazioni fra status, regole, rarità, derivate.
- Il seed di un DB nuovo e la revisione 0101 leggono da lì regole nuove, rarità e derivate. Un test prova che il seed di un DB nuovo coincide con il file.
- Il file serve anche all'hosting (D59): si importa su un DB vuoto.
- *Come è fatto.* Scelte tecniche 5330–5334.

## D415 — Prima dell'hosting: una revisione unica e il portatore unico

L'autore (04/12), dal rapporto TRIZ (C5b, C6):

- **Prima dell'hosting le revisioni si comprimono in una revisione base unica**: D59 azzera i dati, e una catena di cento revisioni non serve a nessun DB.
- **Prima dell'hosting nasce una tabella `portatore` unica**: un id per ogni PG, PNG, esemplare, regno e organizzazione. Le tabelle di possesso lo indicano, invece di una colonna per tipo.
- Per ora è un piano, senza codice: [PIANO_PRIMA_DELL_HOSTING.md](PIANO_PRIMA_DELL_HOSTING.md).
- *Come è fatto.* Scelta tecnica 5340.

## D416 — L'improvvisato ha i tempi di un incantesimo del suo livello

L'autore (05/12) — da prova al tavolo («Regole 5 dicembre», TRIZ T1):

- **Un incantesimo improvvisato ha la ricarica delle regole del suo livello** (`magia_ricarica_*`, D410), come un incantesimo del catalogo dello stesso livello. Il tempo di lancio è lo stesso calcolo, ma oggi nessun lancio lo applica (domanda Q4 del rapporto).
- La ricarica è **dell'idea** (sfere più effetti, l'identità di D405), non del nome: la stessa idea con un altro nome resta in ricarica; un'altra idea no.
- *Come è fatto.* Scelta tecnica 5370.

## D417 — Il livello di lancio non ha tetto nello schema

L'autore (05/12) — da prova al tavolo («Regole 5 dicembre», B2; applica D410):

- **Il livello di lancio più alto è la regola `magia_livello_massimo`**, non un 10 scritto nello schema o nelle richieste. Il Master che porta la regola a 12 crea incantesimi di livello 12.
- *Come è fatto (revisione 0102).* Scelta tecnica 5371.

## D418 — Costo e ricarica seguono le regole, finché il Master non ne scrive uno

L'autore (05/12) — da prova al tavolo («Regole 5 dicembre», TRIZ T2: «il costo o la ricarica che scrivi tu restano i tuoi»):

- **Il costo in Mana e la ricarica di un incantesimo del catalogo seguono le regole della magia** del suo livello: cambiata la regola, cambiano anche loro.
- **Un valore scritto dal Master resta suo**: un costo o una ricarica diversi da quelli della regola non si ricalcolano.
- **La scheda mostra ciò che si paga davvero**: il costo sul grado (D395).
- *Come è fatto (revisione 0102).* Scelte tecniche 5372–5374.

## D419 — Ogni cambio di regola lascia la sua traccia

L'autore (05/12) — da prova al tavolo («Serata 5 dicembre», attrito sulle regole):

- **Ogni cambio di regola si registra**: quale regola, il valore di prima e quello dopo, chi, quando, in quale sessione e a quale ora di gioco.
- Il Master legge la traccia, e il racconto della sessione (D409) gliela mostra. Il giocatore no.
- **Cambiare una regola ritorna solo quella regola**, non l'elenco intero.
- *Come è fatto (revisione 0102).* Scelta tecnica 5375.

## D420 — Una rarità nuova ha la sua regola di crescita

> **Rivista da D478** (05/12): la crescita della rarità nuova non nasce neutra, si copia dalla precedente.

L'autore (05/12) — da prova al tavolo («Regole 5 dicembre», TRIZ T6; applica D345 e D413):

- **La crescita delle specie di una rarità aggiunta al catalogo è una regola come le altre**: nasce come dato e il Master la cambia. Prima la rarità nuova dava «regola non trovata».
- *Come è fatto.* Scelta tecnica 5376.

## D421 — La correzione del backlash allinea anche l'esito

L'autore (05/12) — da prova al tavolo («Regole 5 dicembre», TRIZ T7; completa D395):

- **Quando il Master corregge «il backlash è avvenuto», cambia anche la vita di chi ha lanciato**, non solo lo status della fascia. Non avvenuto: gli si restituisce la vita che il backlash gli aveva tolto. Avvenuto: la perde ora, e con «a terra» va a 0.
- **Gli effetti sui bersagli non si rifanno da soli**: la correzione lo dice al Master, che li sistema a mano.
- *Come è fatto.* Scelta tecnica 5377.

## D422 — La stima non rifiuta, avvisa

L'autore (05/12) — da prova al tavolo («Regole 5 dicembre», TRIZ T8):

- **La stima e l'anteprima calcolano anche un'abilità che chi agisce oggi non può pagare o che è in ricarica**: dicono il perché in un avviso. Applicarla resta impossibile.
- **Per un incantesimo la stima dice il backlash che rischia**: probabilità, gravità, fascia e ciò che fa.
- *Come è fatto.* Scelta tecnica 5378.

## D423 — Il racconto di chi era al tavolo

L'autore (05/12) — da prova al tavolo («Serata 5 dicembre», TRIZ T4; completa D409):

- **Il giocatore legge anche ciò che è successo al tavolo mentre un suo PG c'era**: i gesti degli altri presenti, dei PNG e delle creature, e gli scontri della sessione.
- Passa sempre dalla visione (D354): i nomi e le abilità li legge solo se il suo PG li vede, e l'esito dei gesti altrui non lo legge.
- Se la sessione non dice chi era al tavolo, vale ciò che valeva prima.
- *Come è fatto.* Scelta tecnica 5379.

## D424 — Il giocatore sale di livello con l'EXP

L'autore (05/12) — da prova al tavolo («Serata 5 dicembre», B1; applica Progressione §2, «Ogni livello vale 100%»):

- **Un giocatore fa salire di livello il suo PG solo con l'EXP che basta** (100%). **Il Master sempre.**
- Che cosa succede all'EXP in più quando il Master fa salire un PG resta come oggi (va a 0): è una domanda per l'autore. *Rivista da D431: l'avanzo resta, convertito al livello nuovo, e le risorse sono piene.*
- *Come è fatto.* Scelta tecnica 5380.

## D425 — Il Master che porta la vita a 0 fa cadere il combattente

L'autore (05/12) — da prova al tavolo («Regole 5 dicembre», Q5):

- **Quando il Master porta a 0 la vita di un combattente, il combattente cade come quando lo abbatte un colpo**: passa dalla stessa via del motore (salvavita, morte, registro).
- *Come è fatto.* Scelta tecnica 5381.

## D426 — Una voce nuova nasce con il nome e le poche scelte che la definiscono

L'autore (04/12) — «con le nuove regole un giro di semplificazione della creazione delle entità di catalogo»:

- **Una sola via per creare una voce del catalogo**, per ogni tipo (abilità e incantesimi, oggetti, creature, classi, razze, talenti, titoli, status, rarità, derivate, statistiche, risorse, sfere, dei, domini, etichette): il tipo, il nome e le poche scelte che la definiscono. Tutto il resto ha il suo valore di partenza.
- **Le voci si indicano e si salvano per id.** Per comodità di chi scrive a mano, su questa via un nome (o un altro nome) può stare al posto di un id: diventa l'id prima di arrivare al catalogo. Un nome che non indica nulla, o che indica più voci, è un errore che le elenca. Nessun nome si salva.
- **La risposta è la voce creata**, con i valori che vengono dalle regole già mostrati.
- **Un oggetto nasce in un solo gesto** con ciò che fa (statistiche, concessioni, bonus, uso).
- Le vie di prima (gli editor, la Forgia, le richieste, l'import) restano come sono.
- *Come è fatto.* Scelte tecniche 5400–5409.

## D427 — Ciò che una regola sa calcolare non si scrive

L'autore (04/12), applica D418 e D112 alla creazione (D426):

- **Un campo che una regola sa calcolare è facoltativo**: scritto, è del Master; non scritto, vale ciò che la regola calcola adesso.
- **Un incantesimo nuovo** con un livello di lancio, senza costo in Mana o senza ricarica scritti, prende quelli delle regole della magia e li segue quando la regola cambia (D418). Un valore scritto, anche 0, resta del Master.
- **Una specie mostra i numeri della scala** (vita, danno, arma) che i suoi esemplari ricevono entrando in uno scontro, e dice quali vengono da ciò che la specie non scrive.
- **Una rarità nuova** ha la chiave dal nome e l'ordine dopo l'ultima, se non li scrive il Master; i suoi numeri (armi, creature) restano da scrivere. La sua crescita è la regola di D420. **Una derivata nuova** ha la chiave dal nome.
- Le voci che esistono già si leggono come prima.
- *Come è fatto.* Scelte tecniche 5410–5419.

## D428 — Il grado si eredita dagli antenati padroneggiati

L'autore (05/12), corregge D396 e il test di D84; vale per ogni albero, abilità e sfere:

- **Un nodo non padroneggiato prende in prestito il grado dell'antenato padroneggiato più alto**: Spada X + Iaido I → Iaido si usa al X.
- **Si somma solo quando anche il nodo arriva al X**: Spada X + Iaido X → XX. Spada XX (fusa) + Iaido IV → XX.
- **I rami fratelli non si sommano fra loro**: il prestito viene solo dalla catena degli antenati.
- Ciò che vale davvero del X è la concessione unica o la passiva della specializzazione (D32), che il giocatore propone al Master.
- Il grado ereditato entra anche nello scambio di D89: un ramo sotto un antenato padroneggiato progredisce come al grado che usa.
- *Come è fatto (revisione 0103).* Scelte tecniche 5420–5422.

## D429 — Il nodo concesso dalla specializzazione se ne va con lei

L'autore (05/12): se la specializzazione (la particolarità del X) si toglie, il nodo che ha portato va via con i suoi rami.

- Si tolgono solo le istanze personali dell'abilità della specializzazione nate sotto l'istanza che si chiudeva (o sotto un suo percorso), senza una concessione o una particolarità che le tenga.
- *Come è fatto.* Scelta tecnica 5423.

## D430 — Un nemico fuggito dà una parte dell'EXP

L'autore (05/12): un nemico fuggito dà una parte dell'EXP; la parte è una regola (`exp_fuggiti_fattore`, partenza 0,5).

- Chi fugge si conta fra i nemici dello scontro; il Master può dire a mano chi è fuggito. L'anteprima dell'EXP lo scrive «(fuggito)».
- *Come è fatto (revisione 0103).* Scelte tecniche 5424–5425.

## D431 — Salendo di livello si tiene l'avanzo e le risorse sono piene

L'autore (05/12), rivede la riga dell'avanzo di D424:

- **L'avanzo di EXP resta**, ricontestualizzato al livello nuovo: la parte in più si converte nella scala del livello successivo (la sua percentuale scalata per il fattore dello scalino). Più livelli in un colpo si salgono uno dopo l'altro.
- **Le risorse si riempiono** al massimo nuovo (Vita, Mana, ogni risorsa).
- *Come è fatto.* Scelta tecnica 5426. *Estesa da D452 ai famigli.*

## D432 — Una regola cambiata a metà scontro vale subito

L'autore (05/12): una regola cambiata vale subito per tutti, anche per chi è già in campo.

- L'arma di un esemplare che la riga non scrive torna dalla regola a ogni lettura; il nucleo rilegge le regole a ogni gesto.
- *Come è fatto.* Scelta tecnica 5427.

## D433 — Il tempo di lancio in scontro è una canalizzazione

L'autore (05/12): un incantesimo con un tempo di lancio di più turni, in scontro, impegna chi lancia per quei turni; l'effetto arriva alla fine; il lancio si può interrompere.

- Il tempo di lancio è un dato del portatore (modificatore `tempo_lancio`, in turni; partenza 1 = istantaneo). Una passiva «lancio istantaneo» è una riga `imposta 1`.
- Fuori dallo scontro un gesto si risolve subito.
- *Come è fatto (revisione 0103).* Scelte tecniche 5428–5431.

## D434 — Chi combatte prende EXP e bottino

L'autore (05/12): un PG messo in campo anche se non è fra i presenti della sessione prende EXP e bottino.

- I destinatari sono i presenti più chi ha combattuto.
- *Come è fatto.* Scelta tecnica 5432.

## D435 — Il Mana di PNG ed esemplari viene dal livello

L'autore (05/12): il Mana di un PNG o di un esemplare si calcola dal livello con le derivate, salvo un valore scritto.

- *Come è fatto.* Scelta tecnica 5433.

## D436 — Lo scarto fa da tetto anche al danno fisso

L'autore (05/12): sì, il danno fisso di chi lancia sotto il livello richiesto si riduce in proporzione (grado / livello richiesto), come gli altri numeri.

- *Come è fatto.* Scelta tecnica 5434.

## D437 — Il frazionamento del grado è una capacità concessa

L'autore (05/12): scegliere il grado a cui lanciare, fino al proprio, è una capacità che una fonte concede (passiva, talento). Senza, si lancia al proprio grado.

- *Come è fatto.* Scelte tecniche 5435–5436.

## D438 — Il Master corregge il livello di un improvvisato

L'autore (05/12): l'improvvisato lo applica il Master, che può correggerne il livello dopo il lancio; la correzione rifà scarto e backlash come la rettifica (D421).

- *Come è fatto.* Scelta tecnica 5437. *Completata da D451: anche il Mana si ricalcola.*

## D439 — Improvvisare una reazione è una concessione

L'autore (05/12): di base non si improvvisa una reazione; si può con una concessione.

- *Come è fatto.* Scelta tecnica 5438.

## D440 — Il visto nasconde le sfere ignote e non arriva a chi è a terra

L'autore (05/12): chi vede un incantesimo improvvisato non vede le sfere che non conosce, anche se il danno le tradirebbe; chi è a terra non riceve visti.

- *Come è fatto.* Scelta tecnica 5439.

## D441 — Un pet a 0 HP è a terra

L'autore (05/12): un pet a 0 HP è a terra, non morto; una cura lo rialza come un PG.

- *Come è fatto.* Scelta tecnica 5440.

## D442 — La correzione rifà i bersagli; la ricarica dell'idea scorre col vissuto

L'autore (05/12):

- **La correzione del backlash** (D421) rifà da sola anche gli effetti sui bersagli: la vita tolta o data a ciascuno si riscala sul lancio corretto.
- **La ricarica di un improvvisato** scorre con ogni tempo vissuto, non solo con l'orologio del mondo.
- *Come è fatto.* Scelte tecniche 5441–5443.

## D443 — Una concessione senza intensità vale 1

L'autore (05/12): una protezione dal backlash (e ogni passiva) data senza intensità vale 1; il valore è una regola (`intensita_partenza`, partenza 1). L'editor delle fasce è D449.

- *Come è fatto (revisione 0103).* Scelta tecnica 5444.

## D444 — Chi è al tavolo: «nessuno» è uno stato a sé

L'autore (05/12):

- **Un PG creato a sessione aperta entra fra i presenti.**
- **«Nessuno al tavolo» è uno stato a sé**; «tutti» vale solo se la presenza non è mai stata dichiarata.
- *Come è fatto (revisione 0103).* Scelte tecniche 5445–5446.

## D445 — Le conferme del 5 dicembre

L'autore (05/12), senza codice nuovo:

- **«Cura Minore» è di Luxor.**
- **Il Dardo arcano segue la regola del costo** (D418, D427): il costo non scritto è quello della regola.
- L'ereditarietà di D428 è confermata così come è scritta.
- Le risposte su equipaggiamento, grimorio, fusione, racconto, «dalla regola» ovunque, default, portatori e tempo asincrono non sono di questo blocco: si registrano nel rapporto e si fanno nei loro passi.

## D446 — La fusione si compone parte per parte, fra i valori delle fonti

L'autore (05/12), rivede D402:

- **Per ogni parte componibile dell'incantesimo il giocatore sceglie da quale fonte prenderla**, prima di accettare la
  bozza: le sfere, ogni effetto e il suo bersaglio (forma, area, portata), la durata, l'azione, il livello richiesto,
  il rischio, le etichette, colpire, le interazioni e le aggiunte (le parti dello schema delle meccaniche).
- **Il valore di partenza di ogni parte è il più favorevole fra le fonti**; per il livello e il rischio è il più
  alto (il massimale).
- **Si sceglie solo fra i valori delle fonti**: nessun dato si inventa, e il programma controlla ogni scelta.
- **Le fonti sono due di base** (una regola); di più solo con una capacità che una fonte concede, come le altre
  capacità (D437, D439): nessun limite di sistema.
- *Come è fatto (revisione 0104).* Scelte tecniche 5460–5469.

## D447 — Il grimorio insegna a creare un incantesimo

L'autore (05/12), rivede D404:

- **Il grimorio è lo strumento che insegna a creare un incantesimo**: il giocatore lo descrive a parole, il Master lo
  contestualizza (lo traduce in una definizione: sfere, meccanica, livello richiesto) cercando di accontentarlo, e lo
  approva. È così che nasce un incantesimo nuovo da una descrizione.
- **È una richiesta** (D13) con l'origine «grimorio»: le parole del giocatore e la copia del grimorio; accettata, il PG
  conosce l'incantesimo al Grado I, 1%, e l'incantesimo occupa uno slot di quella copia.
- **Consolidare un improvvisato nel grimorio passa dalla stessa richiesta**: l'uso improvvisato ne scrive già la
  definizione, che il Master conferma o corregge.
- **Si dà a inizio gioco** (il Mago, D397), **poi si trova difficilmente**: il «Grimorio Basilare» ha una rarità alta,
  Epica. Gli oggetti hanno una rarità del catalogo.
- *Come è fatto (revisione 0104).* Scelte tecniche 5470–5479.

## D448 — Al X il giocatore propone la sua specializzazione

L'autore (05/12), precisa D2, D32 e D428:

- **Ciò che vale davvero del X è la concessione unica o la passiva** (la specializzazione), **e la propone il
  giocatore**: «Proponi la tua specializzazione» su un'istanza al X che non l'ha ancora.
- **Il giocatore la descrive a parole; il Master la contestualizza** in un'abilità o una passiva del catalogo (o in un
  nodo dell'albero, una teoria: D396, D428) **e la approva.** Accettata, la concede la specializzazione come sempre.
- *Come è fatto.* Scelte tecniche 5480–5484.

## D449 — L'editor delle fasce del backlash

L'autore (05/12): «serve un editor delle fasce» (completa D391, D395 e D443).

- **Il Master cambia ciò che fa ogni fascia del backlash da una schermata sua**: la soglia di gravità (la regola della
  fascia) e l'effetto quando il backlash avviene — il lancio (1 va a segno, 0 fallisce, in mezzo va a segno ridotto),
  il danno a chi lancia (× la gravità), se chi lancia va a terra.
- **Nessun dato nuovo**: sono il valore del flag della fascia sul suo status (D395) e le regole
  `backlash_fascia_<fascia>_max` (D391). Il motore legge gli stessi dati.
- **Si controlla tutto prima di scrivere**: il lancio fra 0 e 1, il danno da 0 in su, «a terra» sì o no, le soglie che
  salgono lungo la scala; l'ultima fascia (catastrofico) non ha soglia. Un errore non scrive nulla a metà.
- Una soglia cambiata lascia la sua traccia come ogni regola (D419).
- *Come è fatto.* Scelte tecniche 5485–5489.

## D450 — Il racconto dice cadute e rialzi, improvvisati e backlash; il diario sta nella sessione della sua data

L'autore (05/12), completa D409 e D423:

- **Il racconto della sessione dice chi è andato a terra e chi lo ha rialzato** negli scontri (e, se si sa, chi lo ha
  fatto cadere).
- **Dice gli incantesimi improvvisati** lanciati e **i backlash avvenuti**, con la loro fascia.
- **Una pagina del diario sta nella sessione della sua data di gioco**, non in quella in cui è stata scritta; senza
  data (o con una data che nessuna sessione contiene) resta dove è stata scritta.
- Per il giocatore passa dalla visione come il resto (D354, D423).
- Riposi e cambi di regola: no (non scelti dall'autore; i cambi di regola restano solo per il Master, D419).
- *Come è fatto.* Scelte tecniche 5490–5498.

## D451 — Il livello corretto di un improvvisato ricalcola il Mana

L'autore (05/12), dopo il blocco 1, completa D438:

- **Quando il Master corregge il livello di un incantesimo improvvisato, il costo in Mana si ricalcola sul grado
  corretto**: la differenza si restituisce a chi ha lanciato (livello più basso) o gli si toglie (più alto).
- Il costo segue la regola se era quello della regola (D418); un costo che il Master ha scritto resta suo. Si paga
  sempre sul grado (D395).
- *Come è fatto.* Scelte tecniche 5500–5502.

## D452 — Il famiglio sale di livello come un PG

L'autore (05/12), dopo il blocco 1, estende D431 ai famigli:

- **Un famiglio che sale di livello con l'EXP tiene l'avanzo**, ricontestualizzato al livello nuovo, **e ha le
  risorse piene** al massimo nuovo.
- *Come è fatto.* Scelta tecnica 5503.

## D453 — L'intensità 1 vale per ogni passiva concessa senza un valore

L'autore (05/12), dopo il blocco 1, completa D443:

- **Ogni passiva concessa senza un'intensità vale la regola `intensita_partenza`** (partenza 1), da qualunque fonte:
  le righe dei suoi modificatori (già D443), i suoi comportamenti (uno scudo, una resistenza, un furto di vita) e la
  «Statistica modificata». Prima i comportamenti e la statistica modificata valevano 0.
- *Come è fatto.* Scelta tecnica 5504.

## D454 — Le conferme dopo il blocco 1

L'autore (05/12), senza codice nuovo nel motore:

- **Un lancio canalizzato interrotto fa perdere il Mana speso**, senza status (D433): il Mana si paga quando il lancio
  comincia e non torna.
- **Le reazioni restano istantanee**: il tempo di lancio non vale per loro.
- **La ricarica di un'idea improvvisata conta il più lungo fra l'orologio del mondo e il tempo vissuto**, non la
  somma (D442).
- *Come è fatto.* Scelta tecnica 5505.
## D455 — La dotazione di partenza dà ciò che promette, mentre si indossa

L'autore (05/12): l'equipaggiamento iniziale deve dare ciò che la sua descrizione promette (completa D164, D170, D172).

- **Ogni numero che una protezione o un'arma delle classi promette vale mentre è indossata**: «Difesa +5» (Armatura di
  Cuoio Rinforzato), «Difesa Magica +5» (Vesti Sacre), «Blocco +20%» (Scudo di Legno), «Evasione +10%» (Armatura di
  Cuoio Morbido), «Critico +5%» (Daga Affilata), «+10% Mana» (Bastone di Frassino).
- **Nessun pezzo nuovo**: è il «bonus» di D82, una passiva con il nome dell'oggetto e la concessione vincolata che la
  dà mentre l'oggetto è indossato, come lo scrive l'editor delle fonti. Il Master lo cambia da lì.
- **Ciò che i pezzi non sanno dire resta una domanda** (D119): «+3 Regen Mana» (Vesti di Stoffa), «+10% vs non-morti»
  (Mazza Benedetta), «Focus divino» (Simbolo Sacro). Non si inventa nulla.
- Dove nasce la dotazione (indossata o nella borsa) **non cambia** (domanda aperta dell'autore).
- *Come è fatto (revisione 0105).* Scelte tecniche 5520–5524.

## D456 — L'arma colpisce con il suo danno base; senza, con quello della sua rarità

L'autore (05/12) chiede di verificare il sospetto che le armi di partenza non servano (D175).

- **Il sospetto è vero a metà**: chi impugnava la Spada di Ferro attaccava, ma con l'attacco base e l'arma della regola
  del livello (una Comune, 15–30), non con la sua «Base 20». L'arma non aveva un uso, quindi non contava.
- **Un'arma ha il suo danno base** (`oggetto.danno_base`, «Base 20»), e il suo uso è l'attiva «Colpo d'arma»: l'attacco
  con la formula «arma» (il danno base × il molt. fisico), mentre è indossata. Con un'arma pronta il suo attacco prende
  il posto dell'attacco base (D165, D175), sulla scheda e negli scontri.
- **Le quattro armi delle classi** (Spada di Ferro 20, Bastone di Frassino 18, Daga Affilata 15, Mazza Benedetta 20)
  hanno il loro danno base e l'uso.
- **Non scritto, il danno base è quello della rarità dell'oggetto** (D447: gli oggetti hanno una rarità; D413:
  `arma_base_min/max`), con il meccanismo «scritto, oppure dalla regola» di D427: la scheda dice `dalla_regola`.
  Senza rarità resta l'arma della regola di chi colpisce.
- *Come è fatto (revisione 0105).* Scelte tecniche 5525–5529.

## D457 — Il valore di un oggetto viene dalla sua rarità

L'autore (05/12): il valore base di un oggetto deriva dalla rarità se non è scritto.

- **Ogni rarità può dire il valore, in corone, di un suo oggetto** (`rarita.valore_oggetto`); un oggetto che non scrive
  il suo vale quello, e la scheda lo dice «dalla rarità» (D427).
- **Il seme lo lascia vuoto**: il canone non dice quanto vale un oggetto di una rarità. Lo scrive l'autore (domanda).
- *Come è fatto (revisione 0105).* Scelte tecniche 5525–5529.

## D458 — Monete a caso e drop rari sono concessioni della specie

L'autore (05/12): monete a caso e drop rari come concessioni del catalogo.

- **Una concessione di un oggetto può dare una quantità a caso** fra due numeri (`quantita`–`quantita_max`) e **uscire
  solo a volte** (`probabilita`, in %): nessun pezzo nuovo, due parametri della concessione di oggetti (D170).
- **Il bestiario li usa**: il Goblin esploratore lascia 2–6 corone (canone: «monete») e qualche freccia; il Topo
  gigante, raramente, un dente. Le quantità e le probabilità che il canone non dice sono provvisorie (domanda).
- Il tiro si fa alla consegna; un drop non uscito è consegnato lo stesso (non si ritira).
- *Come è fatto (revisione 0105).* Scelte tecniche 5530–5534.

## D459 — Il kit comune

L'autore (05/12): «kit comune (20 corone, frecce)», sul canone «Dotazione comune a tutti».

- **Ogni classe di partenza consegna alla nascita, oltre alla sua dotazione**, 20 corone, una borsa da cintura, una
  borraccia, 2 razioni, i vestiti di Valeria e 20 frecce. Sono concessioni di oggetti della classe (D170), che il
  Master cambia dal catalogo.
- Le «3 notti alla locanda» del canone non sono un oggetto: non si scrivono (domanda).
- Quante frecce è provvisorio (il canone non le elenca; domanda).
- *Come è fatto (revisione 0105).* Scelte tecniche 5530–5534.

## D460 — Ciò che resta all'autore

- Dove nasce la dotazione (indossata o nella borsa): invariato, domanda aperta (D455).
- Il valore degli oggetti per rarità (D457), le frecce del kit e dei goblin, la probabilità del dente (D458, D459).
- «+3 Regen Mana», «+10% vs non-morti», «Focus divino»: manca un pezzo, o restano testo (D455). Le Vesti di Stoffa
  dicono «+3 Regen Mana», le regole di partenza (`rules.CLASSES`) «Difesa magica 2»: quale vale?
- *Elenco completo.* Scelte tecniche 5540–5549.
## D461 — La durata del turno e i valori del motore sono regole

L'autore (05/12) — «durata del turno, tabelle di nomi e predefiniti del motore come dati»; rivede la riga «Restano nel
codice» di D410:

- **La durata di un turno di scontro è una regola**, `turno_secondi` (6 secondi nel seme): le durate e le ricariche in
  turni, la rigenerazione di un turno, l'orologio che avanza con i round la leggono. Cambiata, vale da subito.
- **I valori di un combattente che non li scrive sono regole**: precisione 75, evasione 10, critico 5, blocco, difesa
  e difesa magica 0, moltiplicatori 1, iniziativa 10, e l'arma di chi non ne ha (10–10).
- **Il grado X di una voce che non ne indica uno** (D11, 10) **e gli usi per ricarica di ogni abilità** (D86, 1) sono
  regole.
- I valori di partenza sono quelli di prima: nulla cambia al tavolo finché il Master non li cambia.
- *Come è fatto (revisione 0106).* Scelte tecniche 5550–5555.

## D462 — Le tabelle di nomi sono catalogo

L'autore (05/12), stessa risposta di D461:

- **I gradi di potere, i profili del bottino, le zone magiche, le linee di potere, le metamagie e la scala del
  favore** sono elenchi del catalogo, ognuno con la sua chiave, il suo nome e le sue righe in ordine.
- Il Master li cambia scrivendo il catalogo (l'import JSON, D355): valgono da subito. L'import non toglie mai un
  elenco.
- Il seme sono gli elenchi di prima, uguali.
- *Come è fatto (revisione 0106).* Scelte tecniche 5556–5562.

## D463 — Nel codice resta il telaio

L'autore (05/12), applica D461 e D462 («ogni numero di regola è un dato, mai una costante nel codice»):

- **Restano nel codice solo i nomi delle cose che il programma sa fare**: le chiavi delle tabelle e i campi delle loro
  righe, le statistiche di combattimento che il motore tiene, i campi delle meccaniche, le unità del tempo.
- **I numeri che quei pezzi usano sono dati**: una regola o una riga del catalogo.
- **I testi d'aiuto che citano un numero di regola lo leggono dalla regola**: la Forgia della magia dice il tempo di
  lancio, la ricarica, la metamagia di sfera e la sintonia con i numeri della campagna.
- *Come è fatto.* Scelte tecniche 5563–5569.

## D464 — La rarità si indica per id

L'autore (05/12) — «rarità per id»; risponde alla domanda della scelta 5321 (D3, «entità, non stringhe»):

- **Ogni rarità scritta su un pezzo è un riferimento per id** alla scala delle rarità: specie, titoli, concessioni,
  talenti (anche quello posseduto), classi, missioni e loro ricompense, oggetti.
- La chiave della rarità («epico») resta il suo nome stabile: le regole della crescita (`crescita_<chiave>`), il file
  del catalogo e i testi la usano.
- **Alla soglia** (le richieste dell'editor, la creazione unica, l'import) si può scrivere l'id, la chiave o il nome
  della rarità; un valore che non indica nessuna rarità è rifiutato con l'elenco di quelle che ci sono. Le risposte
  danno la chiave (`rarita`) e l'id (`rarita_id`).
- I dati di prima si convertono: ogni chiave diventa l'id della sua rarità.
- *Come è fatto (revisione 0107).* Scelte tecniche 5570–5575.

## D465 — «Dalla regola» da ogni via

L'autore (05/12) — «"dalla regola" ovunque (editor abilità, Forgia, richieste): non scritto = dalla regola, gratis = 0
scritto»; estende D427 a tutte le vie (risponde alla domanda della scelta 5411):

- **Un incantesimo con un livello di lancio che nasce senza un costo in Mana o senza una ricarica li prende dalla
  regola** (D410), da qualunque via nasca: l'editor delle abilità, la creazione unica, la Forgia, le richieste dei
  giocatori, l'import del catalogo. Presi dalla regola, la seguono quando cambia (D418).
- **Quando il Master riscrive la meccanica e toglie il costo o la ricarica**, tornano dalla regola.
- **«Gratis» è uno 0 scritto**: un costo o una ricarica scritti, anche 0, restano del Master.
- Un meccanismo solo per tutte le vie.
- *Come è fatto.* Scelte tecniche 5576–5579.

## D466 — Predefiniti che il Master corregge

> **Rivista da D475 e D478** (05/12, dopo il blocco 3): il dio senza dominio non c'è più (ogni dio ha il suo, D158
> torna); la rarità nuova copia anche la crescita delle sue specie. Gli altri predefiniti restano.

L'autore (05/12) — «default sensati correggibili: specie senza rarità → rarità tipica del livello; rarità nuova →
copia i numeri della precedente; status → neutro; dio → nessun dominio finché non scritto»:

- **Una specie senza rarità ha la rarità tipica del suo livello** (la scala delle armi, D413), per le sue scale e per
  il bottino; il Master gliene scrive una quando vuole. La riga della specie resta vuota: il predefinito si legge.
- **Una rarità nuova copia i numeri della precedente** nella scala (danno base delle armi, moltiplicatore delle
  creature, valore degli oggetti), quelli che il Master non scrive. Scritto il minimo del danno base, il massimo non si
  copia: resta aperto in alto. Non si copia il livello fino a cui è la rarità tipica (è il suo posto nella scala).
- **Uno status senza polarità né genitore è neutro**: né beneficio né danno. La polarità «neutro» si aggiunge a
  «buono» e «cattivo». Con un genitore, la polarità è la sua (come prima).
- **Un dio senza dominio non ne ha finché il Master non lo scrive** (rivede D158): il dio nasce dal solo nome, nessun
  nome di dominio si inventa; il Master glielo scrive dopo, per nome o scegliendone uno di nessuno. Un dominio, una
  volta suo, resta suo (D152).
- *Come è fatto (revisione 0107).* Scelte tecniche 5580–5586.

## D467 — Il seed legge il catalogo dal file del seme

L'autore (05/12) — «seme letto dal JSON (import che conserva gli id)»; rivede D414 (risponde alla domanda della scelta
5332):

- **Il catalogo di un DB nuovo viene da `app/seme/catalogo.json`**, importato con gli id che le voci hanno nel file:
  le prove e i dati di esempio che nominano un id lo ritrovano.
- I passi del seed che non sono catalogo restano quelli di prima: utenti, PG e PNG di esempio, gruppo, campagna,
  missioni, il mondo dei regni.
- Il file si rigenera dai passi del codice (`python -m scripts.seme_json`), e un test controlla che le due vie diano lo
  stesso DB.
- *Come è fatto.* Scelte tecniche 5587–5595.

## D468 — Un presente per ogni portatore attivo

L'autore (05/12), sullo studio del tempo asincrono ([STUDIO_TEMPO_ASINCRONO.md](../STUDIO_TEMPO_ASINCRONO.md), domande
1, 2 e 17; rivede D261 e D388 per i PG):

- **L'orologio della campagna resta «l'ora del mondo»**, che il Master muove per gli eventi del mondo.
- **Ogni portatore attivo ha un presente**: fino a che ora ha vissuto. Un gruppo che gioca insieme lo condivide.
- **PNG ed esemplari restano pigri** (D388) e vivono fino al presente di chi li legge.
- Il presente nasce all'ora di adesso: finché nessuno diverge, il programma si comporta come prima.
- Si parte dal primo passo dello studio (§5), con le risposte che seguono; poi riparte R-2.
- *Come è fatto (revisione 0108).* Scelte tecniche 5600–5606.

## D469 — Vivere il tempo muove solo quel presente

L'autore (05/12), domande 1, 8 e 15:

- **Il tempo che passa per qualcuno muove solo il suo presente**: il Master che lo fa passare per un PG o un gruppo,
  uno scontro (solo i presenti di chi partecipa), un riposo, una routine. Le azioni di gruppo sui PG al tavolo (D406)
  muovono i loro presenti.
- **«Annulla» (D270) riporta indietro solo i presenti di chi era nello scontro.**
- *Come è fatto.* Scelte tecniche 5607–5612.

## D470 — La frontiera e chi conta

L'autore (05/12), domande 11 e 16:

- **La frontiera è il minimo dei presenti** di chi conta: sotto, la storia è fissata; sopra, è ancora in movimento.
- **Nessuna regola da sé per chi è assente a lungo**: il Master toglie facilmente qualcuno dalla conta del tempo, e lo
  rimette.
- La plancia del Master mostra la frontiera e tutti i presenti come cursori sullo stesso asse del calendario.
- *Come è fatto.* Scelte tecniche 5613–5616.

## D471 — Il fermo nel tempo

L'autore (05/12), domanda 10 (D112, D113):

- **Il fermo è uno status concesso** («Fermo nel tempo»): chi lo porta non vive tempo. Scrive il diario e il forum,
  imposta le routine.
- **Scatta a mano, o da sé oltre uno scarto massimo** dalla frontiera, che è una regola della campagna.
- *Come è fatto (revisione 0108).* Scelte tecniche 5617–5621.

## D472 — Il PG legge il suo presente

L'autore (05/12), domanda 17 (il §5 dello studio, punto 4):

- **Gli inneschi, il calendario, i conti alla rovescia e il diario di un PG leggono il suo presente**: il suo
  innesco scatta nel suo giorno, il suo calendario dice «adesso» al suo presente, la sua pagina del diario prende la sua
  data.
- *Come è fatto.* Scelte tecniche 5622–5625.

## D473 — Il contatto è solo un avviso

L'autore (05/12), domande 3, 4, 5 e 14:

- **Un contatto** è un PG al presente T che agisce su un'entità condivisa (un PNG, un esemplare, un oggetto, un regno,
  un luogo) che un altro ha già vissuto più avanti di T. Il Master riceve un avviso con i due presenti.
- **Senza la mappa ogni entità condivisa toccata conta**; con la mappa la distanza allargherà il margine.
- **Mai vietare l'azione di un giocatore.** Il Master sceglie fra accettare la contraddizione nel canone, creare un
  paradosso, attivare un backlash di Tempus di cui orienta il grado.
- Si fissa solo ciò che è osservato (visto o toccato): il registro delle osservazioni è il passo dopo.
- *Come è fatto (revisione 0108).* Scelte tecniche 5626–5634.

## D474 — Gli eventi del mondo reale avvisano

L'autore (05/12), domanda 13 (D380, D383):

- **Gli eventi del mondo reale** (i campionati, le Guild Wars) **sono inneschi di avvertimento**: un evento dichiara
  chi partecipa. Quando il presente di un partecipante arriva alle soglie dell'evento e un altro è ancora indietro, il
  Master riceve un avviso che lo invita a fermare chi è avanti e a mettere in pari chi è indietro.
- **Chi non partecipa non conta per la frontiera durante l'evento** (Kelvin che indaga sulla Morpheus Corp durante il
  campionato).
- *Come è fatto (revisione 0108).* Scelte tecniche 5635–5640.

## D475 — Ogni dio ha il suo dominio; il dominio figlio risponde al dio del padre

L'autore (05/12), dopo il blocco 3 — «in assenza di un dio specifico vince il dio del dominio padre tipo luxor»;
rivede D466, D158 torna in vigore:

- **Ogni dio ha il suo dominio**: alla creazione il nome del dominio è obbligatorio, come in D158. Un dio rimasto senza
  dominio dopo D466 ne riceve uno con il suo nome (revisione 0109).
- **Un dominio figlio senza un dio suo risponde al dio del dominio padre** (per esempio Luxor), per i miracoli e per la
  devozione; se neanche il padre ha un dio, si risale l'albero. Un dominio senza dio in tutta la sua catena non risponde
  a nessuno.
- *Come è fatto (revisione 0109).* Scelte tecniche 5650–5653.

## D476 — La rigenerazione è un bersaglio dei modificatori

L'autore (05/12), dopo il blocco 3 — «+3 Regen Mana»:

- **La rigenerazione di una risorsa si cambia con un modificatore**, come il suo massimo: «+3 Regen Mana» rende 3 in
  più a ogni scatto della regola di rigenerazione di quella risorsa, nel contesto in cui il portatore si trova.
- Le Vesti di Stoffa del seme lo danno mentre sono indossate.
- *Come è fatto (revisione 0109).* Scelte tecniche 5654–5657.

## D477 — Un bonus che vale contro un'etichetta

L'autore (05/12), dopo il blocco 3 — «+10% contro i non-morti»:

- **Una riga di modificatore può valere solo contro un bersaglio che porta un'etichetta** del catalogo (D368).
  Senza etichetta vale contro chiunque, come prima.
- Un bersaglio porta le etichette della sua specie o della sua razza e quelle degli status che ha addosso.
- La Mazza Benedetta del seme dà +10% al moltiplicatore fisico contro i non-morti; il Custode d'ossa è un non-morto.
- *Come è fatto (revisione 0109).* Scelte tecniche 5658–5664.

## D478 — La rarità nuova copia anche la crescita

L'autore (05/12), dopo il blocco 3 (rivede D420 e D466):

- **Una rarità nuova copia dalla precedente anche la crescita delle sue specie**, come i numeri che porta. Il Master la
  corregge quando vuole; scritta alla creazione, vale quella.
- *Come è fatto.* Scelta tecnica 5665.

## D479 — Lo status nato al volo è neutro

L'autore (05/12), dopo il blocco 3 (applica D466 a D356):

- **Uno status creato al volo dall'editor delle meccaniche nasce neutro** (e abbozzo): il Master ne corregge la
  polarità nel catalogo.
- *Come è fatto.* Scelta tecnica 5666.

## D480 — Entrare in un gruppo a un presente diverso

L'autore (05/12), dopo il blocco 4 (completa D468):

- **Un PG che entra in un gruppo indietro rispetto al presente del gruppo lo raggiunge.**
- **Un PG che entra avanti resta dov'è: decide il Master**, che riceve un avviso.
- *Come è fatto.* Scelte tecniche 5667–5669.

## D481 — I contatti da regni, luoghi, oggetti passati e letture

L'autore (05/12), dopo il blocco 4 (completa D473):

- **Il contatto nasce anche dai regni e dai luoghi toccati, dal passaggio di un oggetto e dalle letture** (le
  osservazioni): chi guarda al suo presente ciò che un altro ha già cambiato più avanti riceve, per il Master, lo
  stesso avviso di chi lo tocca.
- *Come è fatto (revisione 0109).* Scelte tecniche 5670–5675.

## D482 — Le scadenze delle missioni leggono il presente del PG

L'autore (05/12), dopo il blocco 4 (completa D472; rivede D261 per i PG):

- **La scadenza di una missione presa da un PG si conta sul suo presente**: parte dal suo presente, scade quando il suo
  presente ci arriva. Quella di un gruppo o di un regno resta sull'orologio della campagna.
- *Come è fatto.* Scelte tecniche 5676–5678.

## D483 — Il fermo non ferma uno scontro aperto

L'autore (05/12), dopo il blocco 4 (completa D471):

- **Chi riceve «Fermo nel tempo» durante uno scontro lo finisce**: i round dello scontro muovono il suo presente.
- *Come è fatto.* Scelta tecnica 5679.

## D484 — L'orologio, gli eventi e lo scarto massimo

L'autore (05/12), dopo il blocco 4 (conferma D469, D471 e D474):

- **Correggere l'orologio muove solo i presenti che erano all'ora dell'orologio**, non quelli già diversi (come D469).
- **Chi non partecipa a un evento ed è indietro rispetto al suo inizio conta per la frontiera** finché non lo
  raggiunge (come D474).
- **Lo scarto massimo del fermo automatico è 0**: mai da sé, decide il Master (il valore di partenza della regola).
- *Come è fatto.* Scelta tecnica 5680.

## D485 — La dotazione di partenza nasce indossata

L'autore (05/12), dopo il blocco 3 (completa D455–D460; risponde alla domanda aperta di D9 sulla dotazione):

- **Il PG creato riceve la dotazione della sua classe già indossata**, negli slot giusti, non in borsa: valgono
  subito i modificatori di quando è indossata (difesa, blocco, evasione, critico, Mana, il Colpo d'arma).
- Ciò che non si indossa (il kit comune, le monete) resta in borsa.
- *Come è fatto.* Scelte tecniche 5682–5684.

## D486 — Come una classe si presenta a chi la sceglie, e l'anteprima che è il PG che nasce

L'autore (05/12), dopo la partita di prova con un giocatore LLM («Steve»): sceglie la proposta «A+» per il passo 2
della creazione (le carte affiancate, con l'illustrazione della classe scelta, la riga «Adatto a» e i dettagli a
richiesta), e i campi nuovi nella classe invece dei testi fissi nel programma:

- **Una classe ha come si presenta**: un **ruolo** (due o tre parole, «Cura e supporto»), una **frase d'atmosfera**,
  **«Adatto a»** (per chi è), un **colore** e un'**icona** fra quelle che il programma disegna. Il Master li scrive
  nell'editor delle classi, anche per le classi nuove; vuoti = non ancora scritti (la carta mostra l'iniziale del
  nome e la descrizione al posto della frase). Dicono come la classe si mostra, non che cosa dà.
- **Il passo 2**: le classi come carte 2×2 (colore, icona, nome, ruolo); sotto, la classe scelta con l'illustrazione,
  la frase, «Adatto a» e «Che cosa ricevi» (chiuso); il pulsante dice la scelta («Gioco da Chierico →»).
- **L'anteprima della creazione è il PG che nascerebbe** (completa D485): con la classe conta ciò che la classe
  concede e la dotazione indossata, e i numeri coincidono con quelli del PG creato.
- **Il regno di partenza non è preselezionato**: si sceglie, e senza non si conferma (dalla stessa prova).
- *Come è fatto.* Scelte tecniche 5700–5706.

## D487 — Si entra con un link d'invito

L'autore (07/12), dalla partita di prova («mi dai tu un account o lo creo io?»):

- **Per ora un giocatore nuovo entra con un link d'invito** che il Master genera: chi lo apre sceglie il suo nome
  utente e la sua password, e l'account nasce giocatore. Il Master può ancora creare un account a mano.
- **Il modulo di registrazione aperto verrà dopo** (non adesso).
- *Come è fatto (revisione 0111).* Scelte tecniche 5720–5732.

## D488 — Il profilo personale avrà un suo ramo di sviluppo

L'autore (07/12): l'aspetto scritto dal giocatore sì, «ma non solo». La sezione personale della scheda va ripensata
per intero, in un ramo di sviluppo suo, **«Profilo personale»**:

- il giocatore scrive la descrizione del suo PG e può mettere un'**immagine come prestavolto** e una **galleria**;
- una sezione propria che raccoglie il **diario**, la **descrizione**, gli **alberi delle abilità visti come grafi**
  (per capire dove va la build);
- una sezione **equipaggiamento** non rapida ma da organizzare, sul modello delle comunità di gioco di ruolo dei
  forum italiani (play by forum).
- Non si fa adesso: è un pezzo aperto, da studiare.

## D489 — Ogni regno: il Master decide se ci si può entrare, e una carta che racconta lo stile di gioco

L'autore (07/12), dalla mappa dei regni narrata alla prova:

- **Il Master decide per ogni regno se è possibile accedervi** alla creazione, con gli stati del tavolo: consigliato,
  aperto, visibile ma chiuso («solo ghiaccio»), nascosto («????»).
- **Ogni regno ha una carta** che dà un'idea dello stile di gioco (come le classi di D486).
- **Idea per il futuro**: una versione roguelike in cui la seconda o la terza run sbloccano cose in più (per esempio
  regni). Non si fa adesso.
- Il modello (campi, valori) è proposto all'autore prima di scriverlo.
- *Modello approvato dall'autore (07/12).* Ogni regno ha uno **stato d'accesso** alla creazione, che scrive il
  Master: `aperto` (si sceglie; il predefinito), `consigliato` (aperto e messo in evidenza), `chiuso` (visibile ma
  non sceglibile, con il **motivo** scritto dal Master, per esempio «solo ghiaccio») e `nascosto` (non sceglibile:
  sulla mappa resta un posto «????», senza nome né carta, come al tavolo). La **carta del regno** ha gli stessi
  campi d'aspetto delle classi (D486): colore, icona, stile di gioco (due o tre parole), una frase d'atmosfera,
  «Adatto a». Vuoti = non ancora scritti. Lo stato che dipende dalla run (roguelike) resta un'idea: non si fa ora.
- *Risposte dell'autore (07/12), dopo la revisione 0113.* I valori di partenza degli stati **li scrive il Master**:
  il seme lascia ogni regno aperto e la carta vuota. **Nemmeno il Master** crea un PG in un regno chiuso o nascosto:
  prima lo apre, oppure cambia il regno del PG dopo. **Un regno nascosto resta «????» per chi non ne conosce
  l'esistenza, anche fuori dalla creazione**; chi la conosce lo vede. Conoscerlo è la visione (D354, D373): il regno
  nascosto è un dato narrativo sì/no; lo conosce il PG che ne è parte (cittadino, possedimento, seggio) e quello a cui
  il Master l'ha rivelato o che l'ha saputo da un altro; il Master lo vede sempre.
- *Come è fatto (revisione 0113).* Scelte tecniche 5740–5749.
- *Come è fatto (revisione 0114).* Scelte tecniche 5760–5773 (partire da un regno nascosto basta a conoscerlo: 5773).

## D490 — Il Master scrive avvisi per le combinazioni poco adatte

L'autore (07/12), dall'avviso su Valheim per un Chierico:

- **Il Master può scrivere avvisi** per le combinazioni non ottimali per il gioco (per esempio una classe in un
  regno), che chi crea il PG legge prima di confermare. Un avviso non vieta.
- **Regola generale, per l'automazione**: tutto ciò che può fare il Master deve avere anche il contratto (le rotte
  delle API) per il modello linguistico che verrà inserito in futuro (D14).
- Il modello è proposto all'autore prima di scriverlo.
- *Modello approvato dall'autore (07/12).* Un **avviso** lega una combinazione di voci per id (per ora: una classe e
  un regno; ciascuna delle due può mancare, «qualunque») a un **testo** scritto dal Master. Nella creazione guidata
  gli avvisi che valgono per le scelte fatte compaiono prima della conferma; il giocatore può proseguire lo stesso.
  Il Master crea, modifica e toglie gli avvisi con le loro rotte (contratto per il modello linguistico).
- *Come è fatto (revisione 0113).* Scelte tecniche 5750–5758.

## D491 — Il primo dio del Chierico si guadagna

L'autore (07/12): **il Chierico non nasce con una riga di reputazione verso un dio**: sta a lui guadagnarsi il suo
primo dio. Il miracolo di partenza resta valido perché **Luxor concede il beneficio del dubbio**: è l'opzione
predefinita.

## D492 — La Cura Minore cura chiunque

L'autore (07/12): la Cura Minore cura **chi la lancia, un alleato o un nemico**. Nel seme il bersaglio è «qualsiasi»
e la descrizione lo dice. Nei database che esistono già la revisione 0112 porta bersaglio e descrizione ai valori
nuovi, solo se sono ancora quelli della 0100 (ciò che il Master ha già cambiato non si tocca).

## D493 — La scheda si apre su ciò che il PG può fare

L'autore (07/12): senza chat e senza un livello di gioco il programma è ancora un gestionale da affiancare al tavolo;
dopo la creazione **va bene aprire la scheda sulle abilità**. Senza un profilo scritto la scheda si apre su Abilità,
poi su Inventario se non ne ha, poi su Titoli.

## D494 — «Che cosa conta», dietro un pulsante

L'autore (07/12), dalla proposta di Steve: **un pulsante «Che cosa conta»** sotto le statistiche derivate apre un
pannello sopra di esse: per ogni oggetto indossato, i valori della scheda che cambia; un oggetto che non entra in
nessun valore lo dice. Chiuso finché non si preme.

## D495 — Modificare più cose insieme

L'autore (07/12), dalla proposta 2 del tavolo simulato (`reports/Tavolo/2026-12-07 Prima serata/proposta-2-modificare-insieme.md`):

- **Un cambio su più righe è tutto o niente**: se una riga è rifiutata, non cambia nessuna.
- **La modifica nella riga di un elenco si salva subito**, senza conferma.
- **Nella storia un cambio su più righe lascia un evento solo** («7 regni nascosti»), non uno per riga.
- **Prima la modifica nella riga e il «Salva» sempre visibile**; la scelta di più righe insieme viene dopo.

Fatto il 07/12: l'accesso nella riga di «Alla creazione»; `components/BarraSalva.tsx` nelle schede del regno, del
possedimento e dell'organizzazione; la scelta di più righe (`components/SceltaMultipla.tsx`) negli elenchi dei regni
(«Alla creazione»: accesso, archivio) e dei possedimenti (tipo, contenitore), con `PATCH /api/regni/in-blocco` e
`/api/regni/possedimenti/in-blocco`. L'evento in blocco usa il genere `registrazione` con `dati.in_blocco`: nessuna
revisione del DB. Poi (07/12) gli altri elenchi della proposta, in `app/in_blocco.py`: le voci del catalogo
(archiviare o riportare, da ogni pagina del catalogo tranne calendari e gruppi, che hanno la loro via), i PNG
dell'archivio (luogo, fiducia), i membri di un'organizzazione (rango). Ogni riga passa dalla funzione che la cambia
da sola, con i suoi rifiuti. **Un evento solo dove c'è una storia**: i membri nella storia dell'organizzazione; il
catalogo e l'archivio dei PNG non ne hanno una, e il cambio in blocco non ne crea.
Il pezzo D della proposta (07/12): ogni creazione e modifica del Master dice che cosa è successo. Corretti i punti
senza segno trovati schermata per schermata (seggi e ranghi delle organizzazioni, che ora elencano anche i seggi;
rinomine nella riga del catalogo; reputazione; backlash; famigli; oggetti).
Archiviare un'organizzazione passa sempre dalle sue regole (esclusiva dei membri, status mantenuti, D304, D359):
dalla sua scheda, dal cambio in blocco del catalogo e dalla scheda del regno (`regni.modifica`), che prima cambiava
solo lo stato della voce.

---

## Scelte tecniche

Prese da chi implementa secondo D31. Nessuna cambia ciò che succede al tavolo. Da rileggere tutte insieme alla fine.

**Numerazione.** Fino a 272 i numeri sono consecutivi. Dai lavori fatti in parallelo in poi ogni lavoro ha il suo blocco: 300 editor del catalogo, 400 passo 7d, 500 correzioni dell'audit, 600 passo 8, 700 passo 9, 800 passo 10, 900 passo 11. I numeri dentro un blocco possono lasciare buchi e non si rinumerano: codice, documenti e SCHEMA §12 li citano.

1. **Una scheda comune per ogni voce del mondo.** Statistiche, risorse, sfere, abilità, status, classi, razze, titoli… hanno tutti una "scheda base" comune (nome, descrizione, alias, abbozzo). Così ricerca, alias e voci da completare funzionano allo stesso modo per tutto.
2. **Le voci non si cancellano, si archiviano.** Una voce archiviata sparisce dalle ricerche ma chi la possiede la conserva: nessun riferimento resta mai rotto.
3. **Le proposte usano le richieste che esistono già.** Niente sistema nuovo: le richieste di oggi si allargano per contenere anche le decisioni (combinazioni di status, passive, miracoli…).
4. **Un titolo unico è protetto dal database stesso.** Se si prova ad assegnarlo a un secondo personaggio, il salvataggio fallisce, anche in caso di errore nel programma.
5. **Le formule sono numeri, non testo.** Ogni formula è "valore base + statistiche × moltiplicatore / divisore". Il divisore è separato per non perdere precisione con frazioni come 1/30.
6. **Il contesto "combattimento" si riconosce da un'etichetta interna, non dal nome.** Il Master può rinominarlo senza rompere nulla.
7. **Il paradigma usato in un tiro o in un uso si salva come elenco dei nodi**, collegati davvero all'albero del personaggio.
8. **Abilità, status, statistiche e risorse hanno lo stesso "portatore"** per PG, PNG e creature: le stesse regole valgono per tutti.
9. **Rarità con un codice fisso e un nome mostrato** (`non_comune` / "Non comune"). I dati con "Non Comune" si convertono. I numeri delle armi e delle creature legati alla rarità restano regole a parte.
10. **Elenchi chiusi**: restano chiusi solo gli elenchi a cui corrisponde un comportamento nel programma (tipi di voce, flag, tipi di abilità, tipi di richiesta, tipi di modificatore). L'elenco completo è in [SCHEMA.md](SCHEMA.md) §11.
11. **L'origine di uno status punta alla voce che l'ha causato** (un'abilità, un oggetto) oppure è vuota se l'ha applicato il Master, invece di un'etichetta "abilità/oggetto/master". Cambia solo il modo di salvarla.
12. **"Buono" o "cattivo" su uno status resta un campo proprio**, non un'etichetta interna: dissolvi, ruba buff e le cure lo usano già così e funzionano identici.
13. **La rigenerazione del 15% (MP) e del 25% (SP) diventa un dato della risorsa**, invece di essere scritta due volte nel programma.
14. **Le creature degli scontri diventano esemplari salvati già al passo 6** (id, PV e status). Così applicare, togliere e combinare status si scrive una volta sola per tutti, invece che due. Le evocazioni seguono al passo 7. Al tavolo non cambia nulla.
15. **Il tipo di abilità (incantesimo, miracolo, skill…) sta nella scheda comune della voce**, così il controllo "niente due incantesimi con lo stesso nome" può guardare anche il tipo (D34).
16. **Le specializzazioni usano la stessa tabella dei modificatori di titoli e status**, con un collegamento alla specializzazione invece che a una voce del catalogo (D33).
17. **Ogni elemento delle liste di una scheda ha un id stabile** anche prima di diventare un'entità, così il PATCH del Master non lo perde (D35).
18. **Gli id li assegna sempre il server, in un punto unico prima di ogni salvataggio**, chiunque abbia scritto la lista (Master, Forgia, level up, evoluzioni). Un elemento nuovo si manda senza id; un id inventato da chi chiama viene rifiutato, così non si confonde mai un elemento nuovo con uno esistente.
19. **I DB esistenti ricevono gli id all'avvio**, con la stessa migrazione dei dati che già dava gli id all'inventario. Si aggiunge solo il campo id: nessun altro dato cambia.
20. **Ogni quest della campagna ha un id e un elenco di PG assegnati, per id.** Il nome del PG nella tabella è solo mostrato.
21. **Le quest esistenti perdono il vecchio testo «a chi è assegnata» all'avvio**, come deciso: le riassegni dalla tabella "Quest aperte" dell'Area Master, spuntando i PG.
22. **La revisione iniziale adotta i DB già esistenti invece di marcarli soltanto**: su un DB completo non fa nulla (come `stamp`), su uno vecchio aggiunge solo le tabelle e le colonne che mancano, come faceva l'avvio finora. Così anche un DB di qualche versione fa si apre.
23. **Le migrazioni partono da sole all'avvio del server**, con la copia datata e i controlli prima e dopo; si possono lanciare anche a mano (`python -m migrations`). Se un controllo fallisce il server non parte.
24. **Tutte le revisioni di un avvio stanno in una sola transazione**: se una fallisce il DB resta com'era, senza revisioni a metà.
25. **Backup, istruzioni PRAGMA e verificatore stanno nella cartella delle migrazioni**, fuori dal codice dell'app; nell'app resta solo l'attivazione delle foreign key.
26. **Le colonne vecchie `segreto` e `rivelato_a` della tabella dei legami si tolgono** (revisione 0002), ma solo se sono vuote: nel DB reale lo sono. Rimaste dalla versione in cui i segreti stavano nel legame, impedivano di creare legami nuovi.
27. **Le voci confrontano i nomi senza maiuscole, accenti e spazi doppi** («Dàrdo  Arcano» = «dardo arcano»), sia per il nome sia per gli alias.
28. **Le richieste di decisione sono un tipo di richiesta («Decisione»)** nella stessa tabella delle altre; si chiudono solo con l'esito, mai con il «Risolvi» generico.
29. **Ogni tipo di decisione ha uno schema del contenuto e un esecutore registrati insieme** al codice che li usa: oggi nessuno è attivo. L'esecutore lavora nella stessa transazione della decisione: se fallisce, la richiesta resta aperta e non cambia nulla.
30. **Se lo schema di un tipo cambia mentre una proposta è in attesa**, la proposta non si può accettare così com'è: si accetta con modifiche, mandando il contenuto aggiornato.
31. **Autore, destinatario, PG, questione e decisore di una richiesta sono collegamenti veri** (foreign key). Eliminare un account toglie il destinatario dalle comunicazioni ricevute; un account che ha preso decisioni o creato voci del catalogo non si elimina, si disattiva (come già per chi ha scritto richieste).
32. **Ogni riga di statistica di una scheda porta con sé l'id della statistica e le sue etichette interne** («fortuna», «fede»). Le formule non interrogano il database: leggono l'etichetta dalla riga, con un'unica funzione che cerca per etichetta o per id e risponde «assente» se il personaggio non ha quella statistica. Questi due campi sono interni: le schede mostrate restano identiche.
33. **Una statistica nuova nasce già con la sua etichetta se ha il codice di sempre**: LCK nasce Fortuna, FED/FEDE (o il nome «Fede») nasce Fede. È un valore di partenza: come oggi, aggiungere LCK a una scheda dà Evasione e Bonus Fortuna. Dopo la nascita conta solo l'etichetta, e codice e nome si possono cambiare senza perdere nulla.
34. **Il nome di una statistica è quello del catalogo**: se il Master lo cambia su una scheda cambia su tutte. Nei dati di oggi ogni codice ha già lo stesso nome ovunque; se la migrazione ne trovasse due diversi terrebbe il primo e conserverebbe l'altro come alias per la ricerca.
35. **Le schede indicano ancora una statistica con il suo codice** (STR, CHA…) quando parlano con il programma, come oggi; il codice è unico nel catalogo e dietro ogni riga c'è l'id. Passerà agli id con l'editor delle statistiche.
36. **Le righe ricordano la loro posizione sulla scheda**, così l'ordine delle statistiche resta quello di oggi.
37. **Eliminato un personaggio, le sue righe di statistica spariscono con lui**: lo garantisce il database stesso. Le voci del catalogo restano.
38. **Modificare solo le statistiche fa avanzare la versione della scheda**, anche se ora stanno in una tabella a parte: due modifiche contemporanee danno ancora «la scheda è cambiata, ricarica».
39. **La vecchia colonna delle statistiche resta nel database com'era al momento della migrazione**, non più letta né aggiornata, finché non confermi di toglierla. I personaggi nuovi vi lasciano un elenco vuoto. Se si torna indietro di una revisione, viene riscritta dalle tabelle nuove.
40. **Le quattro statistiche di sistema nascono con la migrazione anche su un database vuoto**, così esistono sempre.
41. **I numeri delle statistiche escono come interi quando sono interi** (10, non 10.0). Le 42 celle di Corax salvate come «10.0» ora escono «10»: il valore è lo stesso.
42. **Le spiegazioni delle formule («100 + 186×15») sostituiscono solo i codici delle quattro statistiche di sistema**; le formule che usano una statistica emergente hanno la loro spiegazione. L'elenco fisso dei codici è stato tolto e i testi mostrati sono identici. Le formule del KI restano legate al codice KI fino al passo 4, quando il KI diventa una risorsa.
43. **Nel testo delle formule della Fortuna compare il codice che la statistica ha in quel momento** (oggi LCK): se il Master lo cambia, cambia anche lì.
44. **Una statistica creata dal Master nasce «definita», non «abbozzo»**: di una statistica non c'è altro da completare oltre a nome e codice.
45. **Se la migrazione trova due volte lo stesso codice sulla stessa scheda, o una riga senza codice, si ferma senza cambiare nulla** invece di scegliere quale tenere. Nei dati reali non succede.
46. **Le risorse attuali di ogni scheda stanno in righe proprie**, una per risorsa posseduta, e un solo punto del programma le legge e le scrive. Le schede mostrate e le risposte delle API restano identiche.
47. **Le schede indicano ancora una risorsa con il suo codice** (hp, mp, sp, ki) quando parlano con il programma, come oggi; dietro c'è l'id. Il codice è una sigla di lettere maiuscole e cifre, unica nel catalogo. Le azioni nuove «spendi» e «ripristina» usano già l'id; le forme di prima («spendi KI») valgono ancora.
48. **Una risorsa mai toccata vale il suo massimo.** Chi ottiene il KI parte dal KI pieno, come oggi; se nei dati vecchi un valore mancava o non era un numero, dopo la migrazione vale il massimo.
49. **Il KI segue ancora la statistica KI**: chi ha la statistica ha la barra, chi la perde la perde, come oggi. È un'etichetta interna sulla risorsa («segue la statistica»), non un controllo sul nome: togliendola, il KI diventerà una risorsa che il Master assegna a mano (vedi DOMANDE_IN_SOSPESO).
50. **Sulla scheda massimi e rigenerazioni compaiono dove sono sempre stati**: Vita, Mana e Stamina in cima, «Regen HP» al suo posto, il KI in fondo. Una risorsa nuova del catalogo compare in fondo, come il KI.
51. **Il testo delle formule («50 + (STR+DEX)×5») è scritto dal programma a partire dai numeri**, non salvato: se il Master cambia la formula cambia anche il testo. I testi di oggi escono identici.
52. **Ogni rigenerazione ricorda come compare sulla scheda** (chiave, etichetta, «al minuto» / «a turno») e ogni formula ricorda la sua fonte («Regole»). Sono quattro campi in più rispetto allo schema, serviti a lasciare la scheda identica; le rigenerazioni di MP e SP non hanno un'etichetta e quindi, come oggi, non compaiono fra i valori derivati.
53. **Il tempo scatta a passi interi.** Una regola «ogni 60 secondi» vale una volta per ogni minuto intero trascorso: 59 secondi non danno nulla, 150 secondi danno due scatti. Ogni scatto è arrotondato all'intero come oggi a fine turno, e i secondi avanzati non si accumulano. Così dieci fine turno e un minuto fatto passare tutto insieme danno lo stesso risultato.
54. **A fine turno il KI recupera un numero intero anche negli scontri** (VIT/30 arrotondato, es. +17), come già faceva sulla scheda. Prima lo scontro aggiungeva il valore con i decimali (+16,83): le due strade ora sono una sola.
55. **Nello scontro ogni combattente porta con sé l'elenco delle risorse che possiede.** Vita, Mana e Stamina restano dove sono; le altre (KI e future) stanno nell'elenco. La rigenerazione di fine turno è calcolata all'inizio dello scontro, come già i massimi, e vale per chiunque abbia la risorsa (D29). Le creature di oggi non ne hanno e non cambiano.
56. **Il costo di un'abilità indica una risorsa del catalogo.** Le meccaniche salvate non si riscrivono: tengono la sigla («MP», «KI») e il programma la traduce in un punto solo. Una sigla che non è nel catalogo viene rifiutata al salvataggio. La Fede non è più fra i costi e il modello predefinito dei miracoli non ha costo (D16).
57. **Anche il costo scritto a mano su una scheda («5 KI») vale per qualunque risorsa del catalogo**, non per un elenco fisso.
58. **I contesti di partenza si chiamano «Combattimento», «Fuori combattimento» e «Meditazione»** (il secondo si trova anche cercando «fuori»). Sono nomi: il Master li può cambiare. Quello del turno di scontro si riconosce dalla sua etichetta interna, e uno solo può averla.
59. **Il colore di una risorsa sta nella sua definizione** e per le quattro di oggi è il colore del tema («il rosso della Vita»), così tema chiaro e tema scuro restano com'erano. Una risorsa nuova può avere un colore suo.
60. **La vecchia colonna delle risorse resta nel database com'era al momento della migrazione**, non più letta né aggiornata, finché non confermi di toglierla. Se si torna indietro di una revisione viene riscritta dalle righe nuove.
61. **La migrazione crea la statistica KI nel catalogo anche se nessuno ce l'ha**, perché la formula del KI massimo la usa. Non la mette su nessuna scheda.
62. **Un PNG ha solo le risorse che gli sono state date**; un PG ha sempre Vita, Mana e Stamina. Oggi nessun PNG ne ha: le regole sono già pronte e uguali per tutti (D29).
63. **Quando il Master fa passare il tempo, ogni personaggio che recupera qualcosa riceve una riga nel registro** («Passano 1 h (Fuori combattimento): HP +1.140.»). Si può far passare al massimo un anno di gioco per volta.
64. **Il promemoria «A fine turno…» della plancia mostra i numeri del personaggio** («MP +137, SP +840») invece delle percentuali fisse: viene dalle regole della risorsa, quali che siano.
65. **Nello scontro la scheda di un combattente mostra una barra per ogni risorsa che possiede**: per chi ha il KI compare anche quella, che prima non c'era.
66. **Codici e chiavi non si sovrappongono**: una risorsa non può chiamarsi come un altro valore della scheda («carico») né «stack» o «cariche», che nelle meccaniche indicano altri tipi di costo.
67. **Sfere e dei sono voci del catalogo**, con una tabella propria ciascuno. Un solo punto del programma legge e scrive le sfere, un altro gli dei. La Forgia riceve gli stessi elenchi di prima, nello stesso ordine.
68. **Le bozze e le abilità salvate indicano ancora una sfera con il suo codice («Vis») e un dio con la sua chiave («luxor») o il suo nome**, come oggi; dietro c'è l'id e la traduzione avviene in un punto solo per le sfere e in uno per gli dei. Quei dati non si riscrivono adesso: diventano collegamenti veri al passo 7.
69. **Otto campi in più rispetto allo schema**, serviti a lasciare la Forgia identica. Sulla sfera: il codice, l'elemento («Fuoco»), il giudizio che dà a tutte le altre sfere, la nota sulle combinazioni, nome e testo della sua metamagia. Sul dio: la chiave, «originario», le nature di miracolo del suo dominio. Il campo di una sfera e ciò su cui regna un dio sono la descrizione della voce.
70. **La compatibilità fra sfere è una tabella a parte**: come una sfera giudica un'altra (Forte, Neutra, Debole, Pericolosa), più un giudizio valido per tutte le sfere senza una riga propria («Mens è forte con tutte», «Tempus è pericolosa con tutte tranne Spatium»). Una sfera nuova è così giudicata subito da tutte. I quattro giudizi sono un elenco chiuso perché il backlash li legge. Ogni coppia dà lo stesso risultato di prima.
71. **«Sfera pura» è un'etichetta interna sulla sfera**, non un controllo sul nome: oggi l'hanno Spatium e Tempus. Il testo «Sfera pura (Spatium/Tempus)» elenca le sfere che la hanno in quel momento.
72. **Sfera analoga, sfera opposta e note sui gradi nascono vuote**: nei dati di oggi non esistono e non le ho dedotte dalla compatibilità. Vuoto significa «non ancora definito» (vedi DOMANDE_IN_SOSPESO).
73. **Il tipo di danno di partenza di una sfera è il suo codice** (Ignis, Aqua…): sono i tipi che le meccaniche accettano già. Le meccaniche tengono ancora il loro elenco dei tipi di danno: passa alle sfere al passo 7, insieme alle abilità.
74. **La metamagia di sfera è un dato della sfera** (una per sfera, nome e testo). Che valga +2 livelli resta una regola unica per tutte.
75. **L'elemento di una sfera è anche un suo alias** («Fuoco» trova Ignis) e «Umbris» è un alias di Umbranis, come dice già il suo epiteto. Gli alias servono solo alla ricerca.
76. **Una sfera o un dio archiviati non si propongono più** nei wizard; chi ha già un incantesimo o un miracolo che li usa lo conserva.
77. **La migrazione non riscrive ciò che c'è già**: una sfera o un dio presenti (per codice o chiave) restano com'erano. Tornando indietro di una revisione le tabelle si tolgono ma le voci restano, e vengono riusate.
78. **Nel frontend il testo della regola del backlash nomina le sfere pure del catalogo** e i gruppi di dei si ricavano dai domini degli dei presenti. I titoli «Signori della Luce» e «Signori dell'Ombra» restano per i due domini di oggi; un dominio nuovo compare con un titolo generico.
79. **Nessun elenco di riserva nel programma**: senza le sfere e gli dei del catalogo i wizard non ne conoscono nessuno. Su un database vuoto li crea la migrazione.
80. **Gli status sono voci del catalogo**, con una tabella propria. Un solo punto del programma legge e scrive gli status e le regole di combinazione. L'editor delle meccaniche riceve lo stesso elenco di prima, nello stesso ordine.
81. **I comportamenti di uno status («salta il turno», «assorbe danni»…) sono etichette interne della sua voce.** Sono i 29 modificatori di prima, con lo stesso testo mostrato. Il programma non guarda più il nome di nessuno status: rinominare «Scudo» o «Invisibile» non rompe nulla.
82. **Due etichette interne nuove**, al posto di due controlli sul nome: «è un'invisibilità» (chi è rivelato non la riceve: oggi la ha solo Invisibile) e «il valore conta con il segno meno» (oggi Indebolito). Non compaiono fra i modificatori dell'editor.
83. **«Forma: …» è una categoria di status**, non un nome. Una trasformazione toglie la forma di prima riconoscendola dalla categoria. Unica differenza: toglie anche uno status «Forma» applicato direttamente da un'abilità, che prima restava (vedi DOMANDE_IN_SOSPESO).
84. **Gli status che il programma applica da solo** (lo scudo di una cura in eccesso, salvavita, legame, danno riflesso, «rivelato», la modifica di una statistica) **si trovano dall'etichetta interna**: è il primo status senza genitore che la possiede. Oggi sono Scudo, Salvavita, Legame, Spine, Rivelato e Modifica.
85. **«Forma: Lupo» e «Modifica: precisione» sono lo status Forma e lo status Modifica con un testo proprio** sull'istanza. Sono già status del catalogo: non servono voci nuove. Se positivi o negativi lo decide chi li applica, come prima.
86. **Le meccaniche salvate non si riscrivono**: indicano ancora uno status con il suo nome, e il programma lo traduce in un punto solo. Il nome si confronta come per ogni voce del catalogo (senza maiuscole, accenti e spazi doppi) e vale anche un alias: «veleno» scritto in un'abilità è il Veleno del catalogo (D4).
87. **Un nome che non è nel catalogo resta un'etichetta senza meccanica, come prima, e non diventa mai una voce.** Viene annotato nel registro del server. I due modelli della Forgia che ne usano uno («Carica», «Bagnato») funzionano come prima; l'elenco è in DOMANDE_IN_SOSPESO, dove decidi tu caso per caso.
88. **Uno status derivato eredita dal genitore le etichette interne e i campi lasciati vuoti** (categoria, durata suggerita, stack massimi, soglia, tipo di danno). Positivo/negativo e «si può dissolvere» sono sempre i suoi e nascono uguali a quelli del genitore. Una sola funzione risale la catena dei genitori, per tutto.
89. **Un campo in più rispetto allo schema**: il tipo di danno predefinito dello status (Veleno, Ignis, fisico per i tre danni a turno di oggi). Serviva a lasciare identici i danni a turno.
90. **Nessuno status di partenza ha una durata suggerita né effetti numerici propri**: l'elenco di oggi non ne aveva. La trasformazione a soglia (3 Gelo → Congelato) dura un turno, come prima.
91. **Lo scontro riceve il catalogo degli status prima di ogni azione**, insieme ai codici delle risorse, e ogni status addosso a un combattente porta l'id della sua definizione. Il catalogo non viene mandato alla plancia.
92. **Nell'elenco che l'editor delle meccaniche riceve, ogni status ha sempre l'elenco dei suoi modificatori, anche vuoto.** Prima Gelo non lo aveva e Forma lo aveva vuoto: è l'unica differenza nelle risposte del programma.
93. **Una richiesta di combinazione per ogni applicazione, con tutte le alternative.** Nasce quando lo scontro si salva; lo status è già applicato e lo scontro prosegue. Indica scontro, combattente e status con i loro id. Una richiesta identica ancora in attesa non si ripete. Nel registro dello scontro compare «combinazione possibile… (richiesta al Master)».
94. **Accettare una combinazione toglie i due status e applica il risultato** per la sua durata suggerita, oppure per un turno se non ne ha (come la trasformazione a soglia). Se le alternative sono più di una va accettata «con modifiche», indicando quale; con le modifiche il Master può anche cambiare risultato, durata e intensità. Si annulla con «Annulla» dello scontro.
95. **Una combinazione che non si può più fare non si esegue**: se il combattente non ha più i due status, è a terra o lo scontro è chiuso, la richiesta resta in attesa con il motivo e il Master la rifiuta.
96. **Le regole di combinazione hanno le loro rotte per il Master** (elenco degli status, crea e togli una regola), senza ancora una schermata. Creare uno status nuovo o derivato è pronto nel programma ma non ha né rotta né schermata: arriva con gli editor del catalogo.
97. **Fuori dagli scontri non nasce nessuna richiesta di combinazione**: usando un'abilità dalla scheda gli status diventano ancora «effetti» della plancia, come prima. Cambia al passo 6b, quando gli status staranno sul personaggio.
98. **Il «bonus ai danni» del simulatore è un modificatore di prova, non uno status del catalogo.** I numeri del simulatore sono identici.
99. **Un account che ha creato regole di combinazione non si elimina, si disattiva** (come per le voci del catalogo). Tornando indietro di una revisione le due tabelle si tolgono ma le voci degli status restano, e vengono riusate.
100. **Ogni status addosso a qualcuno è una riga salvata**, legata allo status del catalogo e a chi lo porta (PG, PNG o creatura). Un solo punto del programma la scrive, con tre operazioni: applica, rimuovi, modifica.
101. **Lo scontro lavora su una copia degli status**, tenuta nel suo stato, perché il motore non tocca il database. Prima di ogni azione la copia si rilegge dalle righe salvate, che sono la verità; dopo, le differenze si riportano sulle righe con le tre operazioni, nello stesso salvataggio dello scontro. È la stessa sincronizzazione che c'è già per le risorse dei PG (SCHEMA §4.6b). Ogni status della copia porta l'id della sua riga.
102. **Se due salvataggi dello scontro si accavallano non resta scritto nulla**, nemmeno sugli status: il secondo riceve «lo scontro è cambiato, ricarica», come oggi. La versione dello scontro avanza di uno per azione, come prima.
103. **Tre campi in più rispetto allo schema su ogni status addosso**, serviti a non perdere ciò che lo scontro sa: il testo mostrato quando non è il nome dello status («Forma: Lupo», «Modifica: precisione»), a cosa si riferisce (la statistica di combattimento modificata, il tipo di danno di un danno a turno o di una resistenza) e se è positivo o negativo quando lo decide chi applica. Il collegamento a una statistica del catalogo previsto dallo schema resta vuoto: le modifiche di oggi riguardano precisione, evasione e simili, che non sono statistiche del catalogo (passo 8).
104. **Chi ha causato uno status si ricorda solo dentro lo scontro in cui è nato.** È un combattente di quello scontro: fuori non esiste più. Uno status rimasto addosso entra nello scontro successivo senza un autore (vedi DOMANDE_IN_SOSPESO).
105. **Le durate si salvano in secondi; i turni sono solo ciò che si mostra** (secondi / 6, per eccesso: 8 secondi sono ancora 2 turni). Una sola funzione le fa scalare, e a zero lo status scade: la usano lo scontro a fine turno (6 secondi, alla fine del turno di chi porta lo status, come prima) e il tempo fatto passare fuori dagli scontri. «Perenne» è una durata vuota.
106. **Nello scontro il tempo di fine turno si applica sulla copia**, con la stessa funzione, e arriva sulle righe con il salvataggio dello scontro; non passa una seconda volta dall'operazione del tempo, altrimenti scalerebbe due volte. È come già la rigenerazione (scelta 55).
107. **Quando il Master dà uno status fuori da uno scontro valgono le regole dello scontro**, perché le applica lo stesso codice: gli stack si sommano fino al massimo, resta la durata più lunga, gli scudi si sommano, alla soglia Gelo diventa Congelato, chi è rivelato non diventa invisibile, e una combinazione riconosciuta apre la richiesta al Master.
108. **Uno status dato dal Master senza indicare la durata dura quanto suggerisce la sua definizione; se non suggerisce nulla resta finché non viene rimosso.** Oggi nessuno status ha una durata suggerita. Nella schermata il campo parte da «3 turni».
109. **Le etichette senza meccanica («Bagnato», «Carica») non diventano righe salvate**: non sono status del catalogo (D4). Restano nello scontro e spariscono alla chiusura, come prima.
110. **Ogni creatura che entra in uno scontro è un esemplare salvato di una voce del bestiario.** Il nome scritto nella riga dell'incontro (o a mano all'avvio) diventa una voce in un punto solo: prima si cerca per nome e alias, senza badare a maiuscole e spazi; se non c'è nasce come abbozzo (D6). Livello di base e rarità della voce restano vuoti: quelli della riga sono dell'esemplare.
111. **Sulla plancia una creatura resta «n1», «n2»…**, e porta con sé l'id del suo esemplare. I suoi PV stanno fra le risorse, come quelli di un PG, e si aggiornano a ogni azione; il massimo resta quello calcolato dallo scontro, perché una creatura non ha una formula. Il nome dell'esemplare («Lupo A») si salva solo se è diverso da quello della specie.
112. **Simulatore e «Usa abilità» dalla scheda non salvano creature**: lì sono solo numeri per un calcolo.
113. **Le evocazioni restano nello stato dello scontro, con i loro status**, fino al passo 7 (scelta 14).
114. **«Annulla» riporta anche le righe salvate a com'erano**: status e PV tornano quelli di prima e le creature aggiunte dopo vengono tolte. Uno status che torna dopo essere stato tolto riceve un id nuovo. Gli id non si riusano mai.
115. **La richiesta di combinazione indica chi porta gli status con il suo id** (PG, PNG o esemplare di creatura) **e la durata del risultato in secondi**; per un'evocazione indica ancora scontro e combattente. Sostituisce la forma del passo 6a (era «il combattente n1 dello scontro 3», con la durata in turni).
116. **Una combinazione può nascere anche fuori dagli scontri**, quando il Master dà uno status che corrisponde a una regola (aggiorna la scelta 97; usare un'abilità dalla scheda crea ancora «effetti» della plancia e non apre richieste). Accettata, se chi la porta è in uno scontro in corso la esegue lo scontro (compare nel registro e si annulla con «Annulla»); altrimenti si esegue direttamente su chi la porta. Per un PG si può accettare anche dopo la chiusura dello scontro, perché gli status gli sono rimasti addosso; per la creatura di uno scontro chiuso no.
117. **Gli status di un PG compaiono sulla sua scheda** (sezione «Status addosso» della plancia di gioco), visibili anche al giocatore; solo il Master li dà, li toglie o li modifica. Ogni gesto del Master lascia una riga nel registro del personaggio.
118. **Nello scontro il Master toglie uno status indicando la riga salvata**, non più il testo mostrato; il testo resta per le etichette senza meccanica e per le evocazioni.
119. **Quando uno status scade per il tempo che passa resta una riga**: nel registro del personaggio («status terminati: Veleno») e nel registro del server. È il punto a cui si aggancerà l'avviso al Master per gli status come «All In».
120. **Eliminato un PG o un PNG, i suoi status spariscono con lui; eliminato un account, gli status che aveva applicato restano**, senza più il nome di chi li ha applicati. Un account non diventa «non eliminabile» per aver applicato uno status.
121. **Le righe di statistica non hanno ancora il terzo portatore** (la creatura): le creature di oggi non hanno statistiche. Si aggiunge quando serviranno.
122. **La rigenerazione si calcola sul tempo trascorso** (D38; sostituisce le scelte 53 e 54). Una regola «tanto ogni 60 secondi» è un ritmo: in 90 secondi rende una volta e mezza, in 59 secondi quasi tutta. Niente più scatti interi né arrotondamento a ogni scatto. È lo stesso calcolo, in un punto solo, per la scheda, per il tempo che il Master fa passare e per la fine turno degli scontri.
123. **Dove si arrotonda.** Il programma salva e trasmette i valori delle risorse esatti (fino a dieci decimali). Li arrotonda all'intero solo chi li mostra: le schermate (barre, numeri, promemoria) e le righe dei registri scritte dal programma. A schermo i numeri sono interi come prima.
124. **Una variazione che c'è ma non arriva a mezzo punto si scrive «+<1»**, non «+0»: chi ha VIT 4 e aspetta un minuto legge «HP +<1».
125. **Anche lo scontro lascia sulla scheda valori esatti.** Prima li arrotondava ai centesimi quando li riportava sulla scheda: sarebbe stato un secondo modo di arrotondare.
126. **La finestra «Risorse» del Master mostra numeri interi e salva solo ciò che il Master cambia.** Così aprire e salvare senza toccare nulla non arrotonda i valori esatti.
127. **Statistica e risorsa che la segue: la regola sta in un punto solo** (D37; completa la scelta 49). Chi ha la statistica possiede la risorsa; ogni volta che le statistiche di qualcuno cambiano, le sue risorse si allineano subito. Dare o togliere la risorsa dà o toglie la statistica, e il resto segue da sé. Vale per ogni risorsa con l'etichetta «segue la statistica», per PG e PNG.
128. **La statistica che arriva insieme alla risorsa va in fondo alla scheda, con tutti i valori a zero.** Chi riceve il KI così parte da KI 100 (la base della formula).
129. **Le ricariche della plancia contano il tempo in secondi e mostrano i turni per eccesso** (D39), come le durate degli status (scelta 105): 8 secondi rimasti sono ancora 2 turni. Così 5 secondi più 5 secondi danno lo stesso risultato di 10. Una ricarica a turni interi resta scritta come prima.
130. **Le ricariche le fa scalare il tempo, non più la «Fine turno».** La fine turno è tempo che passa (6 secondi), quindi il risultato è quello di prima: un turno in meno e la riga «Di nuovo pronte». È la terza reazione al tempo, dopo rigenerazione e durate degli status.
131. **Le ricariche scalano in qualsiasi contesto**, come gli status: anche meditando o riposando. Quando il Master fa passare il tempo, il risultato e il registro dicono quali abilità sono tornate pronte.
132. **Sfera analoga e sfera opposta si tolgono solo se sono vuote** (D40). Se una sfera ne avesse una, la migrazione si fermerebbe senza cambiare nulla. Nei dati reali sono vuote.
133. **Un tipo di danno è un riferimento** (D41): uno dei tre di sistema (fisico, magico, puro) oppure la voce da cui nasce (una sfera, un dominio divino, uno status). Un solo punto del programma compone l'elenco a partire dal catalogo; i tre elenchi fissi di prima sono stati tolti. L'editor delle meccaniche riceve gli stessi sedici tipi, nello stesso ordine.
134. **Il tipo di danno di una sfera è la sfera stessa.** Il campo «tipo di danno» della sfera è stato tolto (era uguale al codice per tutte: scelta 73); se una sfera ne avesse uno diverso la migrazione si fermerebbe.
135. **Il dominio divino è una voce del catalogo senza altri campi**, e ogni dio è collegato al suo. Nasce quando serve: scrivendone il nome alla creazione di un dio. Il vecchio testo del dominio sul dio resta nel database com'era, non più letto (come per le scelte 39 e 60). La Forgia mostra gli dei come prima.
136. **Uno status che infligge un danno suo indica se stesso come tipo di danno**: oggi solo Veleno. Bruciatura indica la sfera Ignis, Sanguinamento è fisico. Un derivato che non indica nulla infligge il danno del genitore; se indica se stesso, il suo danno è anche quello del genitore (chi resiste al Veleno resiste al «Veleno forte», non il contrario).
137. **Le meccaniche salvate tengono il nome del tipo di danno** («Ignis», «Luce», «Veleno») e il programma lo traduce in un punto solo, senza badare a maiuscole e accenti. Passano agli id al passo 7, con le abilità (come le scelte 68 e 86).
138. **Che un tipo di danno esista si controlla dove c'è il catalogo**: quando si salva un'abilità, nella Forgia, nelle evoluzioni. È lo stesso schema del controllo sulle risorse (scelta 56). Lo scontro riceve i tipi di danno insieme agli status, prima di ogni azione.
139. **Su uno status addosso, il tipo di danno è un collegamento alla voce** (una resistenza al fuoco punta alla sfera Ignis): un campo in più su ogni status addosso. I tre tipi di sistema e le statistiche di combattimento («precisione») restano dov'erano. A schermo e nei registri si legge sempre il nome.
140. **La resistenza «a tutto» di un bersaglio di prova** (simulatore, «Usa abilità» su un bersaglio a voce) vale per ogni tipo di danno del catalogo tranne il puro, anche per quelli creati dopo.
141. **Tornando indietro di una revisione le voci dei domini restano**, come ogni voce del catalogo (scelta 2), e il database continua ad accettare il tipo «dominio».
142. **Il modello 47 «Costo alternativo» paga in mana una skill che di solito costa stamina**: una delle tre risorse di sistema, che esistono sempre. Quale risorsa usare davvero la sceglie chi adopera il modello, fra quelle del catalogo. Nessuna risorsa «Carica» e nessuna risorsa di prova è stata creata nel catalogo (D43).
143. **L'aspetto di una risorsa (barra o tacche) è un suo campo**, e per le quattro di oggi è «barra». Le tacche si mostrano quando il massimo è un numero intero fino a 20: una tacca per punto, piena se il punto c'è per intero. Oltre, la risorsa si mostra come barra.
144. **Una rigenerazione negativa è la stessa regola con un numero negativo**: nessun campo nuovo. La risorsa non scende mai sotto zero e non sale mai oltre il massimo.
145. **Ricostruendo la tabella degli status addosso il contatore degli id non riparte**: un id già usato non viene mai dato a un'altra riga (scelta 114).
146. **«Bagnato» è uno status del catalogo** (D42): negativo, senza effetti propri, serve alle combinazioni. Il modello 54 della Forgia e ogni abilità che lo nomina indicano ora quello. Dove un test aveva bisogno di un'etichetta senza meccanica usa un nome qualsiasi («Unto»).
147. **Durate suggerite di partenza** (D47): l'elenco è in [PASSO6C2.md](archivio/PASSO6C2.md). Sono valori provvisori che correggi dall'editor. Forma, Salvavita e Neutrale non ne hanno: restano finché non vengono rimossi. La migrazione scrive una durata solo dove era vuota.
148. **Dove vale la durata suggerita.** Quando il Master dà uno status senza indicarne una (nella schermata il campo parte da lì), per lo status che nasce da una combinazione accettata (D45) e per i due status della morte. Un'abilità continua a dire lei quanti turni dura ciò che applica.
149. **Fuori dagli scontri un danno o una cura a turno agisce una volta per ogni turno che gli resta** (D48): 3 turni rimasti = 3 scatti, l'ultimo insieme alla scadenza. I momenti si contano dalla durata rimasta: con 18 secondi scatta dopo 6, 12 e 18; cinque secondi non bastano, il sesto sì.
150. **Lo scatto è lo stesso calcolo dell'inizio turno in uno scontro**, scritto una volta sola: intensità × stack, resistenze, vulnerabilità e marchio, scudi che assorbono, cure ridotte da «Ferita grave», Salvavita. Niente difesa, blocco né critico, come sempre per i danni nel tempo.
151. **Rigenerazione e scatti si intrecciano nel tempo.** Quando passa un'ora per chi è avvelenato, il programma procede un turno alla volta: prima la rigenerazione fino a quel momento, poi lo scatto. Così il risultato non dipende da come il tempo viene diviso (D38): 18 secondi in una volta sono 6 secondi per tre volte, anche quando gli HP toccano il massimo o lo zero.
152. **Uno status perenne che agisce a ogni turno conta i secondi dal suo ultimo scatto**: un campo in più su ogni status addosso. Serve solo a questo: 5 secondi più 5 secondi fanno uno scatto, come 10 in una volta.
153. **A zero HP un danno o una cura a turno non agisce**, come in uno scontro, dove chi è a terra non ha turni. Fuori dagli scontri «a terra» è solo avere 0 HP: il registro scrive «HP a zero» e decide il Master. Se gli HP si rigenerano, il veleno toglie di nuovo ciò che è tornato.
154. **Un limite per volta.** Per ogni personaggio si calcolano uno per uno al massimo 20.000 scatti in una sola richiesta. Una situazione che non cambia più (a zero HP, o al massimo con una rigenerazione) si salta in un passo, quindi un anno non costa nulla. Oltre il limite il programma chiede di far passare il tempo in più volte: il risultato è lo stesso.
155. **Fuori da uno scontro uno status a turno non ha un autore** (scelta 104): il suo danno non «torna» a nessuno. Vale anche per uno status rimasto addosso che entra nello scontro successivo, com'era già.
156. **Legame e Provocato finiscono quando lo scontro si chiude** (D51): un'etichetta interna nuova, «finisce con lo scontro», che uno status derivato eredita. Vale per ogni status con quell'etichetta addosso a chi partecipa, anche se il Master lo aveva dato prima. Il registro dello scontro lo dice. Tutti gli altri status restano (D49).
157. **Alla morte si perde tutto ciò che non ha l'etichetta «resta addosso anche dopo la morte»** (D50): benefici e dannosi, visibili e nascosti. Un derivato eredita l'etichetta. Nessuno status di partenza la ha, tranne i due della morte.
158. **I due status della morte si chiamano «Debolezza post-mortem»** (−10% a tutte le statistiche, 1 ora) **e «Slancio di rinascita»** (+50% EXP, 30 minuti). Nomi, testi e durate sono valori di partenza: li cambi dall'editor. Il programma li trova da due etichette interne, non dal nome. Non si dissolvono, non si sommano e una seconda morte non li cancella: li riporta alla durata piena.
159. **I due status della morte non cambiano ancora i numeri** (arrivano con i modificatori, passo 8): fino ad allora si applicano a mano, come prima. Il messaggio della morte li mostra con il loro testo e la durata; il vecchio testo «malus» e «bonus» resta nella risposta, ricavato dai due status.
160. **Se archivi uno dei due status della morte, la morte non lo applica più**, senza errori.
161. **«Usa abilità» dalla scheda usa lo stesso meccanismo dello scontro** (D52): prima del calcolo legge gli status che chi usa e il PG bersaglio hanno addosso, dopo riporta le differenze. Quindi fuori dagli scontri gli stack si sommano, lo Scudo del bersaglio assorbe il colpo, chi è stordito o silenziato non usa l'abilità, e una combinazione riconosciuta apre la richiesta al Master (aggiorna le scelte 97 e 116).
162. **Il danno dato a mano consuma gli scudi**: gli status con l'etichetta «assorbe danni», nell'ordine in cui sono arrivati; quello esaurito si toglie. Non passa da resistenze e difese: è un numero che il Master ha già deciso, come prima.
163. **«Aggiungi effetto» non c'è più; «Applica status» è del Master**, com'è dal passo 6b (scelta 117). La rotta che creava un effetto a mano è stata tolta. Un giocatore non può più scriversi un effetto sulla plancia: vedi DOMANDE_IN_SOSPESO.
164. **Gli effetti scritti a mano rimasti nei dati non si convertono** (D52). Restano dove sono e non agiscono più; la plancia li elenca sotto «Effetti di prima» con la ✕ per toglierli, e la migrazione li scrive nel suo registro. Nei dati reali non ce ne sono.
165. **«Nuovo scontro» e «Riposo del gruppo» non toccano gli status.** Azzerano turno e ricariche, come prima; il riposo riporta le risorse al massimo. Per il riposo è il comportamento di oggi verso gli status: se deve toglierli lo decidi tu (DOMANDE_IN_SOSPESO).
166. **Prima di uno scontro il Master vede gli status già addosso ai personaggi**, con la durata che resta: un riquadro nella schermata di avvio, e sulla plancia di comando. È solo un'informazione (D52).
167. **Uno status nascosto è un campo in più su ogni status addosso** (D53): «visibile al giocatore», che parte da sì. Il Master lo sceglie quando applica e lo può cambiare dopo. Il programma non manda mai uno status nascosto a chi non è il Master: né sulla scheda, né nello scontro.
168. **Nei registri uno status nascosto non viene nominato a chi non è il Master.** Nello scontro la riga che lo nomina la legge solo il Master; i giocatori leggono la stessa notizia senza il nome quando riguarda ciò che vedono comunque («Kelvin subisce 5 danni», «Eric salta il turno»). Il registro della plancia di un PG è uno solo e lo leggono tutti e due: lì si scrive solo la forma senza nome («−5 HP», «Uno scudo assorbe 4 danni», «altro −15 HP»), e il Master trova il dettaglio nella risposta e nell'elenco degli status.
169. **Uno status nascosto resta nascosto quando cresce o si trasforma**: se un'abilità gli aggiunge uno stack, se arriva alla soglia (tre Gelo nascosti diventano un Congelato nascosto), se si combina (basta che uno dei due lo fosse). Il Master lo mostra quando vuole.
170. **Ciò che uno status nascosto fa ai numeri si vede**: gli HP scendono, il colpo fa meno danno o nessuno. Nei passi di calcolo di un'azione resta scritto «Resistenza 40%» senza dire da dove viene, e chi è silenziato legge «è silenziato».
171. **Il valore di una risorsa si scrive per difetto ovunque** (D54): barre, numeri, promemoria e righe dei registri. 99,6 si legge 99. Massimi, danni, cure, costi e variazioni («+17») restano arrotondati come prima. Il programma continua a salvare e a confrontare il valore esatto. Chiude la domanda del passo 6c-1.
172. **Ciò che il programma risponde è «per i giocatori» se nessuno dice altro.** La scheda di un PG e lo stato di uno scontro escono senza status nascosti, a meno che chi li chiede sia il Master. Una parte nuova del programma che se ne dimentica sbaglia dal lato sicuro.
173. **Tornando indietro di una revisione** i tre status nuovi restano nel catalogo (scelta 2), le quattro etichette interne nuove e le durate suggerite si tolgono, e ogni status addosso torna visibile: il programma di prima non conosceva gli status nascosti.
174. **L'origine di uno status sono tre campi in più su ogni status addosso** (D55): come è arrivato («a mano» dal Master, «da un'abilità», «dal programma» per una sua regola: morte, combinazione accettata, soglia), il nome dell'abilità usata e il PG che l'ha usata. L'utente che ha fatto la richiesta c'era già.
175. **Un'origine vuota non vuol dire più «applicato dal Master»** (corregge la scelta 11): lo dice il campo «come è arrivato», con il valore «a mano». Gli status addosso nati prima di questo passo non lo hanno: vuol dire «non registrato». Nei dati reali non ce ne sono.
176. **L'abilità usata si scrive con il suo nome, per ora.** Le abilità diventano voci del catalogo al passo 7: allora il nome diventa un riferimento alla voce e il campo di testo sparisce. È solo un'informazione da mostrare: il programma non lo usa mai per cercare qualcosa.
177. **«Chi l'ha usata» è il PG, non solo l'utente.** Se il Master usa un'abilità di Kelvin, lo status resta «di Kelvin». Per un'abilità usata da un PNG o da una creatura il PG è vuoto: si legge solo il nome dell'abilità.
178. **Che uno status nasce da un'abilità lo sa il motore**: tutti gli effetti di un'abilità passano da un solo punto, che segna quale abilità sta agendo. Vale per gli effetti ritardati, per le passive e per lo status che nasce da una soglia (tre Gelo → Congelato: l'abilità è quella del terzo Gelo, la voce d'origine è il Gelo). Uno status che si somma a uno già addosso tiene l'origine del primo.
179. **I due status della morte hanno origine «dal programma»**, anche quando la morte la segna il giocatore: non li sceglie lui. Lo stesso vale per ciò che il giocatore già faceva sulla propria plancia: il danno dato a mano che consuma uno Scudo, la fine turno che fa scadere uno status. Sono conseguenze di una regola, non operazioni sugli status.
180. **I permessi erano già giusti**: dare, togliere e modificare uno status a mano è solo del Master dal passo 6b, e «Usa abilità» e l'azione di scontro accettano solo l'abilità, il bersaglio e i tiri. Questo passo aggiunge le prove sul server: un giocatore che chiama quelle operazioni riceve un rifiuto, un campo in più nella richiesta è rifiutato, un tiro fuori dall'intervallo della meccanica vale il suo estremo.
181. **Il contesto del riposo si chiama «Riposo» e si riconosce da un'etichetta interna**, mai dal nome, come quello del turno di scontro. Lo crea la revisione 0012; se un contesto «Riposo» fatto a mano c'è già, viene riusato.
182. **La durata proposta per il riposo è 8 ore**: è scritta nel catalogo accanto al contesto, e il Master la cambia ogni volta nel modulo.
183. **Nel riposo ogni risorsa recupera un ottavo del suo massimo ogni ora** (valore di partenza): in 8 ore torna piena, come con il riposo di prima. La regola nasce per le risorse che esistono oggi (HP, MP, SP, KI). Una risorsa creata dopo non ne ha una finché non gliela dai.
184. **Il riposo non riporta più le risorse al massimo per conto suo e non azzera più le ricariche** (aggiorna la scelta 165): lo fa il tempo che passa. L'opzione «azzera gli effetti» della richiesta è stata tolta. Restano due gesti di plancia: il turno torna a 1 e l'esito della morte sparisce.
185. **«Al massimo» sulla scheda di un PG nella plancia del Master resta una correzione a mano**: scrive i massimi senza far passare il tempo. Non è più un riposo e non lascia una riga nel registro.
186. **Se il contesto del riposo viene archiviato, il riposo risponde con un errore** e dice di usare «Il tempo passa». Non ne sceglie un altro da solo.
187. **Nessuno status di partenza è «tolto dal riposo»**: nel catalogo non c'è una «Fatica», e non l'ho creata solo per portare l'etichetta. L'etichetta esiste e funziona, anche per derivazione: la riceverà il primo status che ne ha bisogno.
188. **Uno status nascosto tolto dal riposo non viene nominato nel registro del PG** (D53): il Master lo legge nella risposta.
189. **Il malus della morte non ha più un limite di stack** (D57): la revisione toglie il «massimo 1» dove è ancora quello di partenza. Quanti stack al massimo è un dato dello status: lo cambi dall'editor.
190. **Morendo di nuovo, tutti gli stack del malus tornano alla durata piena**: un'ora dall'ultima morte. È la regola di ogni status che si somma («resta la durata più lunga»): per la morte non ce n'è una scritta apposta.
191. **Il messaggio della morte dice quanti stack**: «−10% a tutte le statistiche (×2) per 1 ora». Il testo dello status resta «−10%»: il −20% si vedrà nei numeri con i modificatori (passo 8).
192. **Il bonus EXP della morte resta com'era**: uno stack, e una seconda morte lo riporta alla durata piena. Se debba sommarsi è in DOMANDE_IN_SOSPESO.
193. **Tornando indietro di una revisione** l'origine degli status si perde, il malus torna a un solo stack (anche su chi ne aveva di più) e le due etichette nuove si tolgono. Il contesto «Riposo» resta nel catalogo con le sue regole, come un contesto qualsiasi (scelta 2).
194. **Il catalogo delle abilità contiene solo le definizioni di base** (D1): nome, descrizione, tipo, grado X e meccanica; per i miracoli il dio e i due numeri della potenza, per gli incantesimi le sfere, per le skill la categoria, la sfera di cui sono la conoscenza e la skill da cui derivano. Un solo punto del programma lo legge e lo scrive, insieme alle categorie.
195. **Il tipo di un'abilità è scritto due volte, e il database garantisce che coincidano**: nella scheda comune della voce (scelta 15) e accanto all'abilità. Serve perché sia il database a far rispettare le regole di ogni tipo, anche se il programma sbagliasse: un miracolo ha sempre il suo dio e gli altri tipi non ne hanno, la potenza è solo dei miracoli, categoria, sfera e derivazione sono solo delle skill. È un campo in più rispetto allo schema, che teneva il tipo solo nella scheda comune.
196. **La categoria di una skill è una voce del catalogo senza altri campi** (D60), e la skill la indica per id. Sono una tabella e un campo in più rispetto allo schema, che D60 ha reso necessari.
197. **Dieci categorie di partenza**, ricavate dalle 29 categorie libere scritte sulle schede: Generale, Combattimento, Difesa, Artigianato, Raccolta, Conoscenza, Lingua, Sociale, Classe, Sfera della magia. I doppioni sono «altri nomi» della categoria: Utility e «Tecniche e utilità» di Generale, Combat e Marziale di Combattimento, Defense e «Resistenza e sopravvivenza» di Difesa, Craft, Gathering, Knowledge e «Percezione e conoscenza», Language, Social, «Passiva di classe». Restano fuori quelle che non erano un doppione evidente (Primaria, Arcana, Medica e alchemica, Ombre e dottrina, Mentale, Passiva, Supporto) e quelle che erano il nome di un percorso di un solo personaggio (Battojutsu, Arte dei Fili, Coltivazione…). È un seed provvisorio: il Master le cambia dall'editor.
198. **La conoscenza di ogni sfera nasce insieme al catalogo** (D3: ne esiste una per sfera): dieci skill con il nome della sfera, categoria «Sfera della magia», senza meccanica. «Gravità» è un altro nome della conoscenza di Spatium (D36): chi la cerca trova quella. Una sfera creata in futuro riceve la sua conoscenza dalla stessa funzione.
199. **Dentro la meccanica di un'abilità del catalogo, tipi di danno e status sono riferimenti** (D41): `fisico`, oppure la voce da cui nascono. I nomi si accettano solo dove una richiesta entra nel programma (l'editor, la Forgia) e diventano riferimenti in un punto solo; per mostrare la meccanica tornano i nomi. Aggiorna le scelte 86 e 137 per il catalogo. Le abilità scritte sulle schede restano con i nomi: non si convertono (D59).
200. **Uno status che non è nel catalogo resta un'etichetta anche nelle meccaniche del catalogo**, come dice la scelta 87: non diventa una voce e non è un errore.
201. **Dentro la meccanica restano scritti come prima** il codice della risorsa di un costo («MP»: è la chiave della risorsa nel catalogo, scelta 56), le etichette e le abilità citate per nome («dopo quale abilità», le fusioni). Si decidono al passo 7c, quando la meccanica del catalogo viene usata e c'è l'istanza del personaggio a cui riferirsi.
202. **Il motore capisce già una meccanica scritta con i riferimenti**: per i tipi di danno era già così, per gli status il punto unico che traduce un nome accetta ora anche il riferimento. Lo prova un test. I testi del registro che citano uno status per nome si sistemano al passo 7c.
203. **Un'abilità senza meccanica è valida**: la conoscenza di una sfera, una skill solo descrittiva. L'editor segnala «senza meccanica» un incantesimo o un miracolo che non ce l'ha. Lo stato «abbozzo» delle voci non è usato per le abilità.
204. **La Forgia scrive nel catalogo.** Una skill, un incantesimo o un miracolo salvati nella Forgia diventano anche una definizione: nome, effetto come descrizione, meccanica, sfere, dio, categoria (il tipo scelto nel wizard, riconosciuto fra gli altri nomi delle categorie). Tutto il resto del wizard (valori per grado, costo calcolato, voti e tabù, favore richiesto, origine) resta nella voce della libreria della Forgia, com'era. Una skill attiva o passiva della Forgia è sempre una «skill»: «passiva» e «attiva» come tipo sono solo le abilità concesse dai titoli.
205. **Un nome già nel catalogo ferma il wizard al passo del nome** (D34). Per incantesimi e miracoli prima un nome doppio nella libreria era solo un avviso.
206. **Una richiesta di incantesimo approvata scrive anch'essa nel catalogo.** Se la definizione con quel nome c'è già non è un errore e non nasce un doppione: la voce della libreria indica quella che c'è (D1: la definizione è una sola). Il giocatore che compone non viene fermato.
207. **«Assegna a un PG» nella Forgia fa quello che faceva prima**: scrive la copia dell'abilità sulla scheda. È la via più semplice finché non esiste l'istanza del personaggio (passo 7b), e lascia il tavolo identico. Quelle copie sono abilità «di oggi» (D59): non verranno convertite. Dal passo 7b l'assegnazione passa dal catalogo; dal 7c le copie sulle schede non si usano più.
208. **Togliere una voce dalla libreria della Forgia non tocca il catalogo.** La definizione resta e il suo nome resta occupato: si archivia dall'editor.
209. **Archiviare si può disfare.** Un'abilità o una categoria archiviata non si propone più e chi la usa la conserva; «Riporta nel catalogo» la rimette fra le scelte. Il nome di una voce archiviata resta occupato.
210. **La potenza di un miracolo si salva e si mostra, ma non agisce ancora**: nasce vuota (D16: nessun valore predefinito), l'editor ne mostra l'anteprima, il calcolo arriva al passo 7d. Il miracolo «Cura» di D16 non è fra i dati di partenza: manca il dio (vedi DOMANDE_IN_SOSPESO).
211. **L'editor è una scheda di «Mondo»**, fra Forgia e PNG: nessuna voce di menu nuova. Lo vede solo il Master.
212. **Tornando indietro di una revisione il catalogo delle abilità si perde**: le tre tabelle si tolgono, e con loro le voci delle abilità e delle categorie (qui non vale la scelta 2: senza la tabella del loro tipo non servirebbero a nulla e terrebbero occupato un nome). Le abilità sulle schede non si toccano. Rieseguendo la revisione rinascono i dati di partenza.
213. **Un'abilità la conosce un PG o un PNG, non una creatura.** L'istanza ha due portatori possibili, come dice lo schema (§4.3). Le abilità di una specie di creatura arriveranno con le concessioni (passo 9, §4.6b), non come istanze date a mano.
214. **Il database garantisce che un ramo e la sua skill madre siano dello stesso personaggio.** Servono due vincoli in più sulla tabella delle istanze, che lo schema non elencava. Che la definizione del ramo derivi da quella della madre lo garantisce invece il programma, nel solo punto che scrive le istanze, con un test: il database da solo non può guardare il catalogo.
215. **Il catalogo non lascia più cambiare «deriva da» a una skill che qualcuno conosce.** Sposterebbe un ramo nell'albero di quei personaggi. Si crea un ramo nuovo, oppure la si toglie prima a chi la conosce.
216. **Aprire un ramo è dare al personaggio la skill del catalogo che deriva da una che conosce.** Il posto nell'albero non lo sceglie chi la dà: lo decide il catalogo. Un ramo non si può dare a chi non conosce la skill madre. Non c'è un comando a parte.
217. **Il Master può aprire un ramo anche se la skill madre non è al grado X.** Il programma avvisa quando i rami sono più dei cicli chiusi, e lo apre lo stesso: decide il Master (D10, D13). Dal passo 7d la via normale sarà la richiesta di evoluzione.
218. **La specializzazione chiude il ciclo.** Nasce solo con l'abilità al grado X; nascendo, i cicli chiusi crescono di uno e l'abilità riparte dal grado I allo 0%. È quello che fa oggi «Definisci evoluzione». Vedi DOMANDE_IN_SOSPESO, «Passo 7b».
219. **Che cosa può aggiungere una particolarità**: effetti, interazioni con altre abilità, effetti agganciati a un'etichetta, etichette. Tutto il resto della meccanica (tipo, costi, ricarica, usi, momento, azione, durata, tiro per colpire, rischio, fusione) è della base: se la particolarità lo indica viene rifiutata, anche con lo stesso valore della base.
220. **Una variante si controlla insieme alla base**: è l'abilità intera, con l'aggiunta, a dover essere una meccanica valida (per esempio non più di otto effetti). Una specializzazione si controlla da sola, come una passiva.
221. **L'abilità effettiva è la base più le varianti; le specializzazioni stanno accanto, ognuna una passiva.** La variante cambia come si usa l'abilità, quindi entra nella sua meccanica; la specializzazione è un bonus sempre attivo e agirà con i modificatori (D33, passo 8). Nulla di questo si salva: si ricalcola a ogni lettura. Se la base cambia nel catalogo e la somma non è più valida, si mostra lo stesso, senza errori.
222. **Varianti e specializzazioni sono solo di incantesimi, miracoli e skill.** Una passiva o un'attiva di un titolo si può dare a mano a un personaggio, ma non ha cicli né particolarità.
223. **Il Master corregge a mano grado, percentuale e cicli chiusi.** Il grado va da I al grado X dell'abilità. I cicli chiusi non scendono sotto quello dell'ultima specializzazione. Togliere una particolarità non cambia grado né cicli: li corregge il Master, se serve.
224. **Togliere un'abilità a un personaggio la cancella davvero**, con le sue varianti e specializzazioni: è un dato del personaggio, non una voce del catalogo (la scelta 2 vale per il catalogo, e la definizione resta). Se ha dei rami il programma chiede conferma e toglie anche quelli.
225. **Un'abilità data nasce al grado I, 0%.** Il Master può indicare un altro grado. Dalla Forgia un incantesimo o un miracolo nascono all'1%, come prima.
226. **La Forgia assegna dando la definizione del catalogo.** Vale per «Assegna a un PG» nel wizard, per l'assegnazione dalla libreria e per le richieste di incantesimo approvate. Sulla scheda non si scrive più nessuna copia: aggiorna la scelta 207. Una voce della libreria salvata prima che esistesse il catalogo ci entra quando la assegni: se c'è già un'abilità dello stesso tipo con quel nome vale quella, altrimenti nasce.
227. **«La conosce già» si decide sulla definizione, non sul nome.** Un'abilità scritta sulla scheda prima del catalogo, anche con lo stesso nome, non blocca più né la Forgia né una richiesta di incantesimo.
228. **Le abilità di un PG arrivano con la sua scheda**, a chiunque possa leggerla (il Master e il proprietario). Quelle di un PNG si chiedono a parte, quando si apre il PNG.
229. **Le abilità vecchie sulla scheda si leggono soltanto** e sono segnate «vecchie» (D59). Il programma le usa ancora in scontro e da «Usa abilità» fino al passo 7c; quelle date dal catalogo si vedono ma non si usano ancora.
230. **Chi ha concesso una variante o una specializzazione non si elimina**: l'account si disattiva, come già per chi ha preso una decisione.
231. **L'editor di una particolarità è lo stesso delle meccaniche, ridotto**: mostra solo effetti ed etichette. Interazioni ed effetti agganciati a un'etichetta si salvano se arrivano dalle API, ma dall'editor non si scrivono (era già così per le abilità).
232. **Quante volte un'abilità è stata usata e la richiesta da cui nasce una particolarità hanno già il loro posto**, ma restano vuoti: li riempiono i passi 7c e 7d.
233. **Tornando indietro di una revisione** le abilità date ai personaggi e le loro particolarità si perdono. Il catalogo e le abilità scritte sulle schede restano.
234. **Si usa solo ciò che viene dal catalogo** (D59). Scontro, «Usa abilità», simulatore e tiri leggono le abilità che il personaggio conosce (le istanze) e nient'altro. Le abilità scritte sulle schede non vengono offerte e il server le rifiuta comunque le si indichi. Aggiorna la scelta 229.
235. **Un talento o un titolo porta nello scontro solo una passiva.** Finché talenti e titoli non sono voci del catalogo, la loro meccanica passiva scritta sulla scheda continua ad agire. Una loro meccanica che si lancia no: ciò che si usa è sempre un'abilità del catalogo.
236. **Nel motore di combattimento un'abilità si indica con l'id della sua istanza, mai con il nome.** Vale per l'azione, le ricariche, gli usi, i contatori, lo storico, ciò che è mantenuto o in attesa. Il nome serve solo al registro. L'attacco base e l'attacco di un'evocazione non sono abilità: restano indicati dentro lo scontro con il loro nome.
237. **Due abilità con lo stesso nome non si confondono più** (un miracolo «Cura» e un incantesimo «Cura», D34): ognuna ha la sua ricarica e i suoi usi.
238. **Lo scontro rilegge le abilità dal catalogo a ogni azione.** Una definizione cambiata, un'abilità data o tolta a scontro aperto valgono dalla prossima azione (D1).
239. **Dentro la meccanica del catalogo ogni entità è un riferimento.** Oltre a tipi di danno e status (scelta 199): la risorsa di un costo e dell'azione «risorsa», le etichette che sono una sfera, le abilità citate («dopo quale abilità», le combo, le fusioni). I nomi si accettano solo dall'editor e dalla Forgia, e diventano riferimenti nello stesso punto di prima. Chiude la scelta 201.
240. **Un'abilità citata che non è nel catalogo viene rifiutata**, con un messaggio che lo dice. Se il nome è di più abilità di tipo diverso il programma non sceglie: lo dice. L'attacco base si cita come `attacco`: è vocabolario del motore, come `fisico`.
241. **Un'etichetta che non è una sfera resta un testo libero** («Proiettile»). Serve solo ad agganciare effetti fra abilità dello stesso personaggio e non è un'entità.
242. **Le etichette di un incantesimo comprendono sempre le sue sfere** (D3): si derivano dalle sfere della definizione quando l'abilità si usa, anche se nessuno le ha scritte. Chiude il punto 9 di DA_RIVEDERE «Passo 7a».
243. **La specie di un'evocazione è una voce del bestiario, per id.** Il nome scritto nell'editor diventa la specie nel punto che lo fa già per le creature di un incontro: la trova, oppure nasce come abbozzo (D6). L'evocato porta l'id della specie; punti vita e danni restano quelli scritti nell'effetto. Anche **la statistica del catalogo modificata da un effetto** («+10% STR») è un riferimento, e lo status che ne nasce la salva con un riferimento vero. Le statistiche di combattimento (precisione, evasione, difesa…) restano il vocabolario chiuso del motore. Il nome di una forma o di un campo resta un testo: non indica una voce.
244. **Nel registro si leggono sempre i nomi.** Status, risorse e abilità citate si scrivono con il nome letto dal catalogo, mai con il riferimento. Chiude il punto 10 di DA_RIVEDERE «Passo 7a».
245. **L'albero in cui si sceglie il paradigma dipende dal tipo di abilità** (D10). Una skill: il suo albero (la radice e tutti i rami). Un incantesimo: per ogni sua sfera, l'albero della conoscenza di quella sfera. Un miracolo o un'abilità di un titolo: non hanno un albero, il nodo è l'abilità stessa.
246. **Il nodo predefinito**: per un incantesimo la radice della conoscenza di ogni sua sfera; per una skill la skill stessa che si sta usando. Usando un ramo («Spada: Iaido») il predefinito è quel ramo, non «Spada». Vedi DOMANDE_IN_SOSPESO, «Passo 7c».
247. **Chi non conosce una sfera lancia lo stesso** (D30): in quella sfera vale grado 0, senza nodi.
248. **«Nodi dello stesso albero» si verifica albero per albero.** Un incantesimo di due sfere ha due alberi e un paradigma per ciascuno. Un nodo che non appartiene a nessuno degli alberi dell'abilità è rifiutato.
249. **Con quale grado agisce l'abilità.** Una skill: con il grado del paradigma scelto (il nodo, o la somma dei nodi combinati). Un incantesimo o un miracolo: con il grado della sua istanza, com'era; il paradigma delle sfere serve a calcolare l'overcast. Vedi DOMANDE_IN_SOSPESO, «Passo 7c».
250. **L'efficacia è della definizione.** È il moltiplicatore delle formule «× efficacia». Prima stava solo nella copia scritta sulla scheda; ora è un campo dell'abilità del catalogo, che la Forgia riempie. Vuota = vale il grado con cui l'abilità viene usata, come prima. È un campo in più rispetto allo schema.
251. **Il livello di lancio è della definizione dell'incantesimo.** Serve all'overcast. La Forgia lo scrive, il Master lo cambia dall'editor. Vuoto = non stimato: nessun overcast. È un campo in più rispetto allo schema.
252. **L'overcast si calcola al lancio e non blocca nulla** (D30): il grado del paradigma di una sfera è sotto il livello di lancio. Il programma lo scrive nel registro e lo registra con l'uso. Non cambia nessun numero del lancio: il «+2 al backlash» è scritto come informazione, e il contraccolpo resta deciso dal Master.
253. **Il Master toglie o rimette l'overcast di un uso dopo il lancio.** Ciò che il programma aveva calcolato resta scritto accanto.
254. **Lo storico d'uso ha cinque campi in più rispetto allo schema**: il grado usato, il livello di lancio, l'overcast, l'overcast calcolato, chi ha fatto la richiesta.
255. **Un uso si registra quando l'azione viene accettata**, anche se apre una finestra di reazione: il costo è già pagato. L'esito si completa quando la finestra si chiude.
256. **«Annulla» toglie anche gli usi registrati dall'azione annullata**, e l'abilità conta un uso in meno.
257. **Il contatore degli usi conta l'abilità usata, non i nodi del paradigma.**
258. **Togliere un'abilità a un personaggio porta via il suo storico d'uso** e i nodi allegati ai suoi tiri. È un dato del personaggio (scelta 224). I tiri restano, senza quella voce.
259. **L'uso non fa crescere né la percentuale né il grado.** Nessuna regola lo dice. Il punto in cui succederà è già pronto: se un uso porta l'abilità al grado X nasce la richiesta di specializzazione. Vedi DOMANDE_IN_SOSPESO, «Passo 7c».
260. **Ogni abilità allegata a un tiro è un nodo**, con il suo bonus e la sua nota: due campi in più rispetto allo schema. Si allega con l'id dell'istanza. Le skill scritte sulla scheda non si allegano più.
261. **A un tiro si possono allegare abilità di alberi diversi**, com'è sempre stato; più nodi dello stesso albero solo se ciascuno è padroneggiato. Vedi DOMANDE_IN_SOSPESO, «Passo 7c».
262. **L'origine di uno status è l'istanza che l'ha causato**, con un riferimento vero. Se l'istanza viene tolta lo status resta e l'origine si svuota. La voce che l'ha causato è la definizione dell'abilità; se lo status nasce per soglia da un altro status (tre Gelo → Congelato) la voce resta quello status, e l'abilità si legge dall'istanza.
263. **I nomi scritti nell'origine prima di questo passo non si collegano a nulla**: erano di abilità delle schede, che non sono istanze (D59). Resta scritto che lo status viene da un'abilità.
264. **Uno status causato da ciò che non è un'abilità del catalogo** (l'attacco di una creatura, la passiva di un titolo) dice solo «da un'abilità», senza indicare quale.
265. **La ricarica nel pannello della plancia porta l'id dell'istanza.** Il nome accanto è ciò che si mostra. Una riga senza id (scritta a mano, o di prima) non blocca nulla.
266. **«Usa abilità» non offre più l'attacco base**: offre le abilità del catalogo. L'attacco base resta nello scontro.
267. **Un'abilità senza meccanica non si usa**: non c'è nulla da calcolare. Prima un'abilità «solo testo» pagava il costo e scriveva l'effetto nel registro.
268. **La padronanza è letterale e sta in un punto solo**: il grado di adesso è almeno X. La risposta alla domanda aperta del passo 7b si applica lì e in nessun altro punto. «Arrivare a X chiude un ciclo» resta un confronto a parte.
269. **Nella Forgia l'overcast «automatico» vuol dire «al lancio».** La stima del backlash del wizard lo conta solo se il Master sceglie «Sì».
270. **L'opzione «forza» resta nelle rotte**, ma per gli incantesimi non c'è più nulla da forzare. Serve ancora ai miracoli finché hanno avvisi propri.
271. **Un PNG usa le sue abilità con un uso registrato a mano dal Master**: paradigma, overcast e storico come per un PG, senza passare dal motore. I PNG non entrano ancora negli scontri come combattenti.
272. **Tornando indietro di una revisione** lo storico d'uso e i nodi dei tiri si perdono; le meccaniche tornano con nomi e codici; l'origine di uno status torna il nome dell'abilità.

300. **Negli editor uno status si sceglie, non si scrive** (D4). L'editor delle meccaniche mostra un elenco; il catalogo delle abilità, i wizard della Forgia e le richieste di incantesimo rifiutano uno status che non è nel catalogo. Corregge le scelte 87 e 200. Le abilità già scritte sulle schede non si toccano (D59): lì un'etichetta funziona come prima, fino ai passi 7b e 7c.
301. **Gli editor del catalogo sono una sola scheda di «Mondo», «Catalogo», con cinque sezioni**: Statistiche, Risorse, Magia, Status, Bestiario. Ognuna ha il suo indirizzo. Cinque schede in più avrebbero riempito il menu.
302. **Fede e Fortuna sono di una statistica sola ciascuna.** Le formule cercano «la statistica con quel flag»: con due, sceglierebbero a caso. L'editor rifiuta la seconda finché la prima lo tiene.
303. **Le quattro statistiche di sistema si rinominano soltanto.** Codice, flag e archivio no: ogni scheda le ha e il programma le chiama per codice.
304. **Si cambia il codice di una statistica emergente; non quello di una risorsa o di una sfera, né la chiave di un dio.** Questi sono ciò che meccaniche, bozze e abilità salvate scrivono. Il nome si cambia sempre. *(Corretta dalla scelta 505: neanche il codice di una statistica emergente si cambia più.)*
305. **I flag di nascita restano** (scelta 33) per una statistica che nasce da una scheda. Una statistica creata dall'editor ha solo i flag che il Master le dà.
306. **Il contesto del turno e quello del riposo sono uno solo ciascuno.** Darlo a un contesto lo toglie all'altro. Un contesto archiviato non ha ruoli; riportato nel catalogo li riprende solo se nel frattempo non li ha presi un altro.
307. **La chiave con cui una rigenerazione compare sulla scheda la sceglie il programma**, e resta quella finché la regola è mostrata. Il Master sceglie solo il nome e l'unità.
308. **L'editor delle risorse assegna la risorsa ai PG.** Chi la riceve parte dal massimo. Se la risorsa segue una statistica, si dà e si toglie anche quella (D37).
309. **Un tipo di danno non prende il nome di un altro.** Una sfera, un dominio o uno status che infligge un danno suo non possono chiamarsi come un tipo che c'è già: le meccaniche salvate che scrivono quel nome indicherebbero quello sbagliato.
310. **Rinominando un dio, un dominio o uno status, il nome di prima resta fra gli altri nomi.** Ciò che è stato salvato con il vecchio nome (un miracolo sulla scheda, un tipo di danno in una meccanica, uno status in un'abilità) continua a trovarlo.
311. **La chiave di un dio creato dall'editor nasce dal suo nome**, in minuscolo e senza spazi. Il Master non la vede.
312. **La categoria di uno status è un elenco chiuso**, oggi solo «forma». Come per i flag, una categoria senza codice che la legge non farebbe nulla.
313. **Lo status che il motore applica da solo per un flag** (scudo, salvavita…) resta il più vecchio fra quelli di base non archiviati (scelta 84). L'editor lo mostra; per cambiarlo si archivia il più vecchio. Nessun campo nuovo.
314. **Uno status che è un tipo di danno resta tale finché un altro status ne infligge il danno.**
315. **La rarità di una creatura è una di quelle del gioco**, scritta con il nome di oggi. La chiave stabile di D18 non è ancora stata introdotta.
316. **Un abbozzo modificato dal Master diventa una voce definita.**
317. **Una risorsa archiviata non compare più fra i costi dell'editor delle meccaniche.** Le meccaniche che la usano già restano valide.
318. **Nessuna revisione nuova.** Gli editor scrivono tabelle che esistevano. Ogni tabella è scritta solo dal suo servizio; le rotte traducono la richiesta.
319. **Un flag ereditato non si toglie dal derivato.** L'editor lo mostra spuntato e fermo: per toglierlo si toglie la derivazione, oppure lo si toglie al genitore.
320. **Una sfera creata dall'editor riceve subito la sua conoscenza** (scelta 198), con il suo nome.

400. **(Passo 7d.) Il passo 7d non aggiunge revisioni.** I quattro tipi di richiesta erano già nell'elenco chiuso (passo 2), i due numeri della potenza sul miracolo (7a), la richiesta di origine sulle particolarità (7b).
401. **Le quattro richieste sulle abilità stanno in un modulo solo** (`app/richieste_abilita.py`): lo schema del contenuto, chi può proporre, l'esecutore. Gli esecutori non scrivono tabelle: chiamano le funzioni che già lo fanno (catalogo delle abilità, abilità dei personaggi), nella transazione della decisione.
402. **Il contenuto di una richiesta si rende canonico due volte**: alla proposta e all'esecuzione. Dentro una meccanica i nomi dei tipi di danno e degli status diventano riferimenti; anche il contenuto finale di una «accettata con modifiche» si salva così. Per questo l'esecutore ora sa chi sta decidendo e può ritoccare il contenuto che esegue: due righe in più nel modulo delle decisioni.
403. **Chi ha proposto è chi «ha creato» la definizione; chi ha deciso è chi «ha concesso» la particolarità.** Una skill o un miracolo nati da una richiesta portano l'account di chi li ha proposti; una variante o una specializzazione portano quello del Master che ha accettato, e la richiesta da cui nascono.
404. **L'istanza nata da un'evoluzione o da un miracolo non porta la richiesta**: non c'è la colonna, e non ho aggiunto una revisione per questo. L'id dell'istanza è nell'esito della richiesta.
405. **Un ramo per ciclo si conta così**: cicli chiusi, più uno se la skill è al grado X, meno i rami che ha già. È la lettura di D2 («per aprire un secondo ramo il PG ricomincia il ciclo della skill madre»). Vale per proporre e per accettare.
406. **Il Master può ancora aprire un ramo a mano fuori da quel momento**, con l'avviso di prima (scelta 217). La richiesta è la via normale; la correzione a mano resta, come per grado e percentuale.
407. **Ramo e specializzazione nascono alla stessa chiusura, in qualsiasi ordine.** Se il Master chiude prima il ciclo, il giocatore può ancora proporre il ramo di quel ciclo: la skill è tornata al grado I ma ha un ciclo chiuso senza ramo.
408. **Una sola proposta di evoluzione e una sola specializzazione in attesa per abilità.** Le varianti in attesa possono essere più d'una: valgono i tetti di ogni richiesta del giocatore.
409. **La richiesta di specializzazione nasce da sola quando un'abilità arriva al grado X**: oggi quando il Master corregge il grado o dà un'abilità già al grado X; dal passo 7c anche quando il grado sale con l'uso (un aggancio di una riga). È intestata al Master e indirizzata al proprietario del PG, che la vede e ci scrive.
410. **La specializzazione nasce senza contenuto.** D2: non la sceglie il giocatore e non è calcolata. «Accetta» da sola è rifiutata: serve «accetta con modifiche» con ciò che aggiunge.
411. **Una skill nuova proposta dal giocatore ha solo nome e descrizione**: la meccanica la scrive il Master accettando con modifiche. Se il Master non indica la categoria vale quella della skill madre.
412. **Il wizard del miracolo del giocatore produce una richiesta di decisione**, non più una richiesta «incanto». La bozza si traduce nel contenuto: il dio e il PG per id, la definizione da creare e, a parte, ciò che del wizard non è della definizione (natura, livello, voti e tabù, che cosa succede contro la volontà del dio). Accettando, quest'ultima parte va nella libreria della Forgia, com'era.
413. **Un miracolo richiesto non si corregge: si ritira e si rimanda.** Per gli incantesimi resta «Modifica l'incantesimo».
414. **La base `potenza` della meccanica**: `pct% × (a + b × Fede)`, 100% se la percentuale manca. È ammessa solo se la meccanica è di un miracolo, e allora `a` e `b` sono obbligatori. Una specializzazione, che è una passiva a sé, non la usa.
415. **Un miracolo non usa le basi «incantesimo» e «arma» né i moltiplicatori magico e fisico** (D27): il validatore li rifiuta. Restano le percentuali della vita o del danno e la scala per grado, stack e simili, che non sono moltiplicatori di chi invoca.
416. **La potenza si calcola in un punto solo** (`rules.potenza_miracolo`): lo usano il motore, la scheda, la Forgia e il contesto delle richieste.
417. **La Fede è di chi invoca, PG o PNG**, letta dal flag della statistica. Un portatore senza statistiche ha Fede 0.
418. **Il favore come aumento o diminuzione è uno status** con il modificatore nuovo «potenza dei miracoli»: il suo valore è la percentuale, anche negativa, e più status si sommano. D27 dice che status, passive e titoli possono agire sulla potenza: lo status si può fare già oggi, il resto arriva con i modificatori (passo 8). Non ho creato uno status di partenza: lo crei tu in Mondo → Catalogo → Status.
419. **Il tipo di danno di un miracolo si impone due volte**: quando la meccanica si salva e quando si legge. Così se un dio cambia dominio i suoi miracoli lo seguono senza toccarli. Vale per ogni effetto che fa danno, anche quelli aggiunti da una variante. Un dio senza dominio lascia il tipo scritto.
420. **La conversione di un modello per un miracolo** (D27): il valore principale è il primo valore proprio del modello; un intervallo o dei dadi valgono la loro media; la base «incantesimo» vale 22,5; arma e percentuali restano com'erano; il costo del modello si toglie (D16). Un valore oltre dieci volte il principale resta fisso.
421. **`a` e `b` nel wizard non hanno suggerimento** (D16). Scegliendo un modello si riempiono con i numeri che lo riproducono, e si possono cambiare.
422. **Il costo di un miracolo può essere 0** (D16: «una risorsa qualsiasi o nessuna»). Il suggerimento per livello resta.
423. **Un miracolo scritto sulla scheda prima del catalogo** (D59) non ha `a` e `b`: i suoi valori restano fissi e la Fede non li moltiplica più. Nei dati reali non ce ne sono.
424. **Il seed di «Cura» è scritto ma non nasce**: manca il dio. Basta indicare la chiave del dio nell'elenco dei miracoli di partenza.
425. **Le vecchie richieste «evoluzione» e «comunicazione»** non nascono più. Quelle rimaste si leggono e si chiudono come una richiesta qualsiasi. Nei dati reali non ce ne sono.
426. **La schermata delle decisioni è una sola per tutti i tipi.** I quattro tipi sulle abilità hanno il loro modulo per le modifiche; gli altri (oggi la combinazione di status) si ritoccano scrivendo il contenuto.

### Correzioni dopo l'audit «entità, non stringhe» dei passi 7a–7d (500–516)

Che cosa ha trovato l'audit e che cosa è stato fatto: [AUDIT_7.md](archivio/AUDIT_7.md).

500. **Una voce della libreria che ha la sua definizione nel catalogo non ne tiene copia.** Nome, effetto, dio, dominio, sfere, categoria, potenza e meccanica si leggono dal catalogo ogni volta che la voce si mostra (`libreria_forgia.dati`). Anche il riepilogo si compone in quel momento: per queste voci la colonna `summary` resta vuota. Così una modifica dal catalogo si vede subito nella libreria.
501. **Le tre foreign key di `forge_entries`** (revisione 0016). `abilita_id` → `abilita.voce_id` senza `ondelete`: le abilità non si cancellano, si archiviano. `assigned_to` → `characters.id` e `npc_id` → `npcs.id` con `SET NULL`: la voce è della campagna e sopravvive al PG o al PNG. Un indice su ognuna. Un collegamento orfano viene svuotato e segnalato prima di creare il vincolo. Nei dati reali non ce n'erano: la libreria ha una sola voce, un titolo non assegnato.
502. **La bozza di un wizard manda ancora la chiave del dio e il codice della sfera.** Non cambiano mai (scelta 304), e diventano id appena la bozza entra nel programma (`forge.build`). Ciò che si salva sono id. Il tipo di una skill scelto nel wizard («Combat») è un elenco chiuso delle regole, perché decide la regola del Grado I: la categoria del catalogo che gli corrisponde si ricava una volta, per id (`categoria_id`).
503. **Un solo punto in cui il nome di un dio diventa un id**: `dei.per_nome`, con la ricerca del catalogo (forma di confronto e altri nomi). Lo usano solo le voci della libreria scritte prima (`libreria_forgia.riferimenti`) e le etichette scritte a mano in una meccanica. `rules.god_of` cerca solo per chiave.
504. **Il dio di un miracolo è un'etichetta derivata.** Chi usa un miracolo lo riceve con il riferimento del suo dio fra le etichette (`app/uso.py`), com'è per le sfere di un incantesimo. Il wizard non scrive più il nome del dio nella meccanica. Un'etichetta scritta a mano con il nome di un dio diventa il suo riferimento; la revisione 0016 converte quelle già salvate. Una regola come «ogni miracolo di Luxor» continua a funzionare, e sopravvive se il dio viene rinominato.
505. **Il codice di una statistica non cambia più, nemmeno per le emergenti.** Corregge la scelta 304. Lo scrivono ancora requisiti e bonus degli oggetti, bonus dei titoli, modificatori delle razze e statistiche chiave delle classi, che non sono ancora entità. Ho scartato «si cambia solo se nessuno la usa»: quei riferimenti stanno in JSON sparsi (borse, schede, libreria) e un controllo completo sarebbe fragile. Si cambia il nome, oppure si archivia la statistica e se ne crea un'altra.
506. **Il destinatario di una richiesta lo scrive `decisioni.proponi`** (`destinatario_id`). È il solo punto che scrive `tickets` per le decisioni.
507. **`app/libreria_forgia.py` è il solo modulo che legge e scrive `forge_entries`.** Le rotte decidono che cosa nasce (la definizione, l'istanza del PG, il PNG) e gli passano gli id. Nessun servizio importa una rotta. Quando un PG viene eliminato, il collegamento della voce lo toglie la foreign key e non più il programma.
508. **Lo storico delle assegnazioni di una voce tiene l'id del PG, senza il nome.** Il nome si legge quando si mostra. Per un PG che non esiste più compare «PG eliminato» (oppure il nome scritto a suo tempo, se la riga è di prima della revisione).
509. **Uno status «conteggio» si riconosce dai flag del catalogo** (`azioni_extra`, `reazioni_extra`), non dal nome, quando un modello viene convertito per un miracolo (scelta 420).
510. **Il tipo di danno di uno status si indica solo per riferimento nelle rotte.** Il servizio `status.crea` accetta ancora un nome, perché lo usano i valori di partenza: è la rotta a rifiutarlo.
511. **`mech_nelle_righe`**: è il server a dire alla schermata delle decisioni se la meccanica è già fra le righe mostrate. La schermata non guarda più il testo di un'etichetta.
512. **Tornando alla revisione 0015** i nomi si rileggono dal catalogo di adesso. Il riepilogo si ricompone in forma breve e la copia della meccanica nella voce non viene riscritta: il programma di prima la leggeva dal catalogo, per id.
513. **Le sfere di un incantesimo della libreria sono quelle della definizione.** Nella voce restano, per `sfera_id`, l'ordine, il ruolo e l'uso traverso scelti nel wizard. Una sfera aggiunta dal catalogo compare in fondo, senza ruolo.
514. **L'editor delle meccaniche manda ancora il nome dello status** (la parte facoltativa dell'audit). Mandando l'id, l'anteprima del wizard scriverebbe «voce:12» al posto del nome. Il nome diventa id in un punto solo (`abilita.mech_da_nomi`), che accetta già tutti e due.
515. **`sfere.per_codice` confronta nella forma del catalogo** (maiuscole e accenti non contano), e `sfere.crea` la usa per i doppioni.
516. **`abilita.py` non interroga più `dio` e `sfera`**: passa da `dei.per_id`, `sfere.per_id` e `sfere.definizioni`. `richieste_abilita` non interroga più `abilita` e `dio`: passa da `abilita.rami_di` e `dei.per_id`.

600. **(Passo 8.) Una riga, un bersaglio, per id.** Statistica, risorsa e miracolo sono riferimenti al catalogo. Una derivata si indica con la sua chiave e, se serve, con il parametro della formula: sono due elenchi chiusi scritti nel programma (`rules.DERIVATE`), non nel database. Aggiungere una derivata non richiede una revisione.
601. **La fonte la decide chi concede.** Uno status è un effetto in corso: `attiva`. Una specializzazione, e poi titoli, razza, classi e talenti: `passiva`. L'editor non la chiede.
602. **`aumenta` si scrive in punti percentuali**: −10 vuol dire −10%.
603. **Un valore scritto sulla riga vale per ogni stack** (`somma` e `aumenta`): due stack di −10% fanno −20% (D57). Un `imposta` non si moltiplica mai.
604. **Una riga di status può non avere un valore**: allora vale l'intensità con cui lo status è stato applicato, com'è, senza moltiplicarla per gli stack. È ciò che faceva il flag «potenza dei miracoli». Solo gli status: nient'altro ha un'istanza con un'intensità.
605. **Uno status derivato porta anche i modificatori del genitore**, come ne eredita i flag.
606. **«Tutte le statistiche» è una riga per statistica.** Una statistica creata dopo viene coperta da sola per le voci che modificano allo stesso modo tutte le altre.
607. **Sulla potenza, senza un miracolo indicato, la riga vale per tutti i miracoli del portatore.** Una specializzazione agisce solo sul miracolo della sua istanza: lo scrive il programma.
608. **I bonus fissi che la scheda porta già sono `somma`** (D25): le colonne «Titoli» e «Oggetti» delle statistiche e i bonus degli oggetti su derivate e massimi. Un `imposta` non li cancella. Senza `imposta` i numeri sono identici a prima.
609. **Il tetto di critico e blocco (75%) resta l'ultima cosa.** D17 dice «nessun tetto» dei modificatori; quel 75% è una regola delle due derivate. Vedi DOMANDE_IN_SOSPESO.
610. **Parametri dichiarati**: il divisore di Bonus Fortuna (100), Evasione (20), Bonus EXP (20), Res. veleni (5), Res. elementi (10). Le altre formule non ne hanno: per cambiarle si agisce sul valore finale.
611. **Un divisore portato a zero dà 0**, non un errore. L'editor rifiuta `imposta divisore = 0`.
612. **Il bonus EXP della morte è `somma +50` sulla derivata «Bonus EXP».** Quella derivata oggi si mostra e basta: l'EXP la assegni tu.
613. **Alla morte i massimi si leggono dopo aver applicato la penalità**: si rinasce con la metà dei massimi da indebolito.
614. **Lo status «Modifica» non è una riga**: che cosa modifica e di quanto lo decide chi lo applica, e sta sull'istanza. Entra nel calcolo come un `aumenta` attivo.
615. **Nello scontro il motore applica dal vivo** ciò che gli status fanno alle statistiche di combattimento e alla potenza, leggendo gli status che ha nello stato. Tutto il resto (statistiche, parametri, massimi, rigenerazione, Fede) arriva dalla scheda, riletta a ogni azione.
616. **Se la scheda ha già un modificatore su una statistica di combattimento**, lo scontro porta con sé la base e l'elenco, e il motore ricalcola tutto insieme: le percentuali si sommano una volta sola anche fra scheda e scontro.
617. **Uno status nascosto al giocatore**: nella spiegazione il giocatore legge «Effetto nascosto», senza nome (D53). Il numero cambia comunque.
618. **Una specializzazione può avere solo modificatori.** La meccanica resta vuota.
619. **Solo le specializzazioni portano modificatori**, non le varianti: una variante cambia come si usa l'abilità.
620. **Il flag «potenza dei miracoli» non esiste più.** La revisione lo trasforma; tornando indietro lo rimette.
621. **`status.mech` resta vuoto.** Gli effetti numerici di uno status sono le righe di `modificatore`.
622. **L'aggancio per i passi 9–11** è una funzione sola (`modificatori.registra_tratti`): chi sa quali voci un personaggio possiede le elenca, e i loro modificatori entrano come passivi. La funzione di calcolo non cambia.
623. **Salvando un editor le righe si mandano tutte.** Quelle indicate con il loro id restano le stesse righe.
624. **Chi è stato attivato per ultimo**: per gli status, il momento in cui sono stati applicati; nello scontro, l'ordine in cui sono arrivati; per le specializzazioni, l'ordine in cui sono nate.
625. **La Fede è un totale come gli altri**: «−10% a tutte le statistiche» abbassa anche la potenza dei miracoli.
626. **Un valore non si legge mai sopra il suo massimo.** Se uno status abbassa un massimo, la risorsa si legge entro il nuovo massimo, come già succede togliendo un oggetto. Vedi DOMANDE_IN_SOSPESO.
627. **L'anteprima della creazione e del level up non conta gli status**: lavora su righe scritte a mano, senza un personaggio.
628. **Modificando la scheda, i massimi con cui si controllano le risorse sono quelli di adesso**, status compresi.

700. **(Passo 9.) La rarità è un vocabolario chiuso del programma** (`rules.RARITA`): otto livelli in ordine, ognuno con una chiave stabile (`comune`, `non_comune` … `divino`) e un nome mostrato («Non comune»). Le tabelle salvano la chiave, con un vincolo CHECK (`titolo`, `concessione`, `creatura`). Danno base delle armi e moltiplicatore delle creature sono dati di regole indicizzati per chiave (`rules.RARITA_REGOLE`), fuori dal vocabolario.
701. **Un nome di rarità scritto prima si riconosce in un punto solo** (`rules.rarita_chiave`): «Non Comune», «Non comune» e `non_comune` sono la stessa rarità. Oggetti, missioni, incontri e titoli scritti sulle schede non sono ancora entità e tengono il nome di prima: `RARITY_SCALE` resta per loro, costruita dal vocabolario.
702. **La rarità di una specie del bestiario è la chiave.** Corregge la scelta 315. La revisione converte i nomi; nei dati reali non ci sono specie.
703. **Un'abilità concessa come tratto ha un'istanza** (`pg_abilita.concessione_id`). SCHEMA §3.7b dice «calcolato in lettura»: per gli status è così, per le abilità no, perché un'abilità si usa con la sua istanza (ricariche, storico d'uso, paradigma, diario hanno bisogno di un id). L'istanza non è una copia: non ha né nome né meccanica. Nasce e sparisce in un punto solo (`concessioni.allinea`), chiamato quando un titolo si dà, si toglie o cambia ciò che concede; se la concessione viene cancellata, il database toglie l'istanza (ON DELETE CASCADE). Perdendo il titolo si perdono anche lo storico d'uso e le specializzazioni di quell'istanza.
704. **Un'abilità che il personaggio conosce già per conto suo non diventa un tratto.** Resta sua: perdendo il titolo la tiene. Se due titoli concedono la stessa abilità vale il più vecchio; perdendone uno l'istanza passa all'altro.
705. **Uno status concesso come tratto non ha una riga** in `status_istanza`: si legge dalle concessioni ogni volta. È perenne, nello scontro non si dissolve, non si toglie a mano (si perde con il titolo). Si attiva quando il titolo è stato acquisito.
706. **Una dotazione arriva una volta, quando il titolo viene dato.** Una dotazione aggiunta dopo non arriva a chi il titolo lo ha già, e togliendo il titolo resta. Uno status in dotazione si applica con origine «sistema», con la durata scritta nella concessione o quella suggerita dallo status.
707. **I parametri di una concessione sono validati per tipo**: per un'abilità il grado di partenza (da 1 al grado che chiude il ciclo); per uno status stack e intensità, e la durata solo per una dotazione. Oggi si concedono abilità e status; un titolo che concede un altro titolo è nel contratto ma non è fatto.
708. **Cambiare ciò che un titolo concede vale subito per chi lo possiede** (D6): le abilità di tratto nuove arrivano, quelle tolte spariscono. Le dotazioni no.
709. **Una passiva del catalogo porta modificatori, e valgono per chi la conosce.** È così che la passiva «Re dei Giochi» porta il divisore del Bonus Fortuna a 50. Solo le passive: un'attiva cambia i numeri con lo status che applica, skill, incantesimi e miracoli con le loro specializzazioni (D33). L'editor delle abilità ha la sezione «Cosa cambia ai numeri» solo per le passive.
710. **La colonna «Titoli» è la somma dei bonus fissi (`somma`) che i titoli posseduti danno a quella statistica**, calcolata in lettura (D21). Un titolo che imposta un valore o dà una percentuale non sta in una colonna: si legge nella spiegazione del totale.
711. **Il valore salvato nella colonna `titoli` resta, e non conta.** Si chiama `titoli_vecchi`; la scheda lo mostra in grigio, solo se non è zero, con la spiegazione. Nessuno lo scrive più. Sui dati reali i totali scendono di quel valore (la STR di Eric perde 213): è D21 con D59. *Superata dalla scelta 2225: la colonna è stata tolta (revisione 0035) e la scheda non mostra più quel numero.*
712. **I titoli scritti sulle schede (`characters.titles`) sono un dato di prima, solo da leggere** (D59). La modifica della scheda li rifiuta, non si allegano più ai tiri, e nello scontro una loro passiva scritta sulla scheda non entra più.
713. **Un titolo unico ha un possessore solo, e lo garantisce il database** (`pg_titolo.unico_blocco`, SCHEMA §4.5). Il servizio lo dice prima con un messaggio; se due richieste arrivano insieme, la seconda la ferma il vincolo e si annulla solo quell'inserimento. Rendere unico un titolo che possiedono in due è rifiutato.
714. **I titoli sono solo dei PG.** `pg_titolo` punta a `characters`; i PNG non ne hanno.
715. **«Re dei Giochi» è fatto solo di ciò che c'è per tutti** (D9): lo status «All In» (stack 1, durata suggerita 60 secondi cioè 10 turni, buono, flag nuovo «avvisa alla scadenza», `imposta divisore = 1` sul Bonus Fortuna, fonte attiva), la passiva «Re dei Giochi» (`imposta divisore = 50`, fonte passiva), l'attiva «All In» (applica a sé lo status per 10 turni) e il titolo unico che le concede come tratti. Nessun punto del programma ne conosce i nomi. Rarità vuota (non definita). Non lo ha nessuno: lo dai tu (D59). In un database nuovo lo scrive il seed, in uno esistente la revisione 0018; se una voce con quel nome c'è già si usa com'è.
716. **L'attiva «All In» non ha costo né ricarica.** D9 non li dice. Vedi DOMANDE_IN_SOSPESO, «Passo 9».
717. **Alla scadenza di uno status con il flag «avvisa alla scadenza» il Master riceve un avviso**: una richiesta di tipo `avviso`, aperta dal programma, che si chiude come le altre. Vale fuori dagli scontri (il tempo che passa) e dentro (fine del turno). Non è una richiesta di decisione: non c'è nulla da eseguire.
718. **Un titolo della Forgia nasce nel catalogo dei titoli.** I bonus diventano righe `somma` per id; come si ottiene, l'effetto e ciò che sblocca vanno nella descrizione; la rarità diventa la chiave. Assegnarlo è dare quel titolo. L'evoluzione (`prev`, scelto per nome nel wizard) toglie il titolo precedente se il PG lo possiede. La voce della libreria indica il titolo per id (`forge_entries.titolo_id`) e ne mostra nome, rarità e bonus letti dal catalogo. Una voce salvata prima riceve il suo titolo quando la assegni.
719. **Un titolo allegato a un tiro si indica con il suo id** (`roll_titolo`, con foreign key), solo se il PG lo possiede; il nome si legge quando il tiro si mostra.
720. **I dati di esempio (sviluppo e test) danno ai PG di esempio i titoli scritti sulle loro schede**, creati nel catalogo con gli stessi bonus: i numeri restano quelli di prima. Non vale per un database reale.
721. **Tornando alla revisione 0017** spariscono titoli, concessioni, titoli posseduti e allegati ai tiri. Le istanze di abilità che un titolo concedeva restano al personaggio come abilità sue; le voci di «Re dei Giochi» restano nel catalogo; il flag «avvisa alla scadenza» si toglie; la rarità delle specie torna il nome.
722. **Un titolo archiviato non si dà più**; chi lo possiede lo conserva, con i suoi tratti.
723. **Gli allegati del diario restano fotografie**: un titolo allegato a un appunto è ancora scelto fra quelli scritti sulla scheda. Non è un riferimento letto dal programma.
800. **(Passo 10.) Il catalogo dei talenti nasce vuoto.** SCHEMA §8 dice «dopo l'elenco deciso dall'autore» e D18 «uno per uno»: nei documenti quell'elenco non c'è, quindi né la revisione né il programma creano talenti. Nessun talento scritto sulle schede diventa una voce (D59). Vedi DOMANDE_IN_SOSPESO, «Passo 10».
801. **Un talento è una voce con una rarità, e i suoi effetti sono la descrizione** (D18). `talento` ha solo `rarita`: una chiave del vocabolario chiuso, o vuota. Nessun punto del programma riconosce un talento dal nome o ne deduce qualcosa.
802. **Modificatori e concessioni di un talento usano i meccanismi dei titoli, e sono facoltativi.** `app/talenti.py` si registra con `modificatori.registra_tratti` e `concessioni.registra_fonte`, come `app/titoli.py`: nessuno dei due servizi sa che cos'è un talento. Un talento senza righe non fa nulla in automatico, com'era prima. È ciò che SCHEMA §3.7 e §3.8 e D18 («i talenti useranno la stessa struttura») chiedono; D18 mette però «effetti meccanici dei talenti» fra le cose da non fare adesso. Vedi DA_RIVEDERE, «Passo 10», punto 1.
803. **Il portatore di un talento è un PG o un PNG** (`pg_talento.pg_id` / `npc_id`, esattamente uno, con un vincolo CHECK), come per le abilità (scelta 213). Nessuna creatura. Il servizio vale per tutti e due; le rotte e la schermata, per ora, solo per i PG.
804. **La rarità a cui un personaggio possiede un talento parte da quella della definizione.** Il Master può indicarne un'altra quando lo dà e cambiarla dopo; vuota = non definita. Cambiare la rarità della definizione non tocca quella di chi lo possiede. Oggi quella rarità non decide nulla: serve all'evoluzione, che è nel contratto (D18).
805. **`concessione.rarita` resta vuota.** Ciò che un talento concede non dipende ancora dalla rarità a cui lo si possiede.
806. **Un talento non è mai «unico».** Lo stesso talento si dà a quanti personaggi si vuole, anche con rarità Unico; una riga per portatore (`UNIQUE(pg_id, talento_id)`, `UNIQUE(npc_id, talento_id)`). Vedi DOMANDE_IN_SOSPESO, «Passo 10».
807. **I talenti scritti sulle schede (`characters.talents`) sono un dato di prima, solo da leggere** (D18, D59). La modifica della scheda li rifiuta (422 al Master; 403 al giocatore, come ogni campo del Master), non si allegano più ai tiri e al diario, e in uno scontro una loro meccanica passiva non entra più. Nei dati reali nessun talento ha una meccanica.
808. **Un talento allegato a un tiro si indica con il suo id** (`roll_talento`, con foreign key), solo se il PG lo possiede; il nome si legge quando il tiro si mostra. Il valore suggerito è 0, per tutti.
809. **Il Bonus Fortuna è una voce del tiro a parte, sempre.** Prima, se sulla scheda c'era un talento che si chiamava «Re dei Giochi», il programma metteva il Bonus Fortuna su quel talento e nascondeva la voce a parte. Il riconoscimento per nome non c'è più. La voce «Fortuna» resta indicata con la sua etichetta fissa: è un valore derivato della scheda (`bonusFortuna`), non un'entità.
810. **Il diario allega un talento del catalogo che il PG possiede, per id.** L'allegato resta una fotografia (nome, rarità posseduta, effetto di quel momento). Corregge in parte la scelta 723: per i titoli il diario legge ancora quelli scritti sulla scheda.
811. **La colonna «Titoli» resta dei titoli.** Un bonus fisso che un talento dà a una statistica entra nel totale e si legge nella spiegazione del numero, non in una colonna.
812. **Un talento può chiamarsi come un titolo.** Il nome è unico fra le voci dello stesso tipo: «Re dei Giochi» talento e «Re dei Giochi» titolo sono due entità con due id.
813. **Un talento archiviato non si dà più**; chi lo possiede lo conserva, con ciò che fa.
814. **I dati di esempio (sviluppo e test) non hanno talenti nel catalogo.** Per i titoli la scelta 720 li creava perché cambiano i numeri; i talenti di esempio non ne cambiano nessuno, e il catalogo vuoto è ciò che avrà un database reale.
815. **Tornando alla revisione 0018** spariscono le tre tabelle, con i talenti dati e quelli allegati ai tiri. Le definizioni restano nel database come voci, con altri nomi, modificatori e concessioni: risalendo ritrovano la loro riga, senza la rarità. Le istanze di abilità che un talento concedeva come tratto restano al personaggio come abilità sue.

900. **(Passo 11.) Una classe e una razza sono voci del catalogo** con la loro tabella (`classe`, `razza`), scritte ognuna da un solo modulo (`app/classi.py`, `app/razze.py`). I loro tratti sono gli stessi dei titoli: righe di `modificatore` (fonte passiva) e di `concessione`, con lo stesso aggancio (`modificatori.registra_tratti`, `concessioni.registra_fonte`).
901. **Una specializzazione eredita tutti i tratti della madre** (D18): flag, modificatori, concessioni di tratto, risalendo l'albero. Chi ha madre e figlia li conta una volta sola. Le **dotazioni** no: arrivano solo dalla classe che viene data.
902. **Contano i tratti di tutte le classi acquisite**, non solo dell'attuale (SCHEMA §3.8 dice «classi»). Vedi DOMANDE_IN_SOSPESO, «Passo 11».
903. **La classe attuale è l'ultima riga di `pg_classe`**, per ordine di inserimento. Togliendo l'ultima, l'attuale torna la precedente.
904. **Una classe si acquisisce una volta sola**: `UNIQUE(pg_id, classe_id)`, che SCHEMA §4.5b non diceva.
905. **`livello_ottenuta` vale il livello di adesso se non lo indichi**, e il Master lo corregge dopo. Le classi sono solo dei PG: i PNG hanno il ruolo, che resta testo.
906. **L'albero non ha cicli**: lo rifiuta il servizio; il database rifiuta solo la classe madre di se stessa (CHECK).
907. **`classe.equip_iniziale` è una colonna in più**, non prevista da SCHEMA §3.7: gli oggetti con cui parte chi sceglie la classe alla creazione, in JSON come ogni oggetto finché gli oggetti non sono entità (§5). Per ora si legge e basta.
908. **Due flag nuovi, solo per le classi**: `scelta_creazione` (si può scegliere creando un personaggio) e `incantatore`. Il secondo sostituisce il controllo `"mago" in classe` della Forgia: oggi cambia solo la riga «✓ Mago» del wizard dell'incantesimo.
909. **I dati iniziali sono quelli che il programma già aveva** (D6): le quattro classi di `rules.CLASSES`, con il flag `scelta_creazione`, l'equipaggiamento e, per «Mago», `incantatore`; le razze di `rules.RACES_KNOWN` e dei preset dei PNG, con i soli altri nomi che D6 indica (Umana, Umani, Dragonborn). Nessun bonus, nessuna concessione, rarità vuota. In un database nuovo li scrive il seed, in uno esistente la revisione 0020. «Faro della Civiltà», «Domatore», «Monaco» non sono dati iniziali (§8b: li ricrei tu).
910. **I modelli di razza della Forgia (`RACE_TEMPLATES`) non sono razze del catalogo**: restano punti di partenza del wizard. «Elfi di Eldermoor» non è un altro nome di «Elfo» finché non lo decidi tu.
911. **`rules_config` non porta più `classes`**: la creazione legge `GET /api/classi/creazione` (D6: niente elenchi nel codice).
912. **L'abilità iniziale di una classe non si scrive più sulla scheda.** Era una copia per nome in `active_skills`, che dal passo 7c non si usa. Chi nasce riceve ciò che la classe concede come dotazione. Le quattro abilità iniziali restano scritte nella descrizione della classe: la loro definizione nel catalogo è una domanda (DOMANDE_IN_SOSPESO).
913. **Creazione al volo** (D6, §8b): chi assegna manda l'id oppure il nome. Il nome si cerca fra nomi e altri nomi; se non c'è, la voce nasce come **abbozzo** e viene assegnata nella stessa transazione. Se l'assegnazione fallisce non nasce nulla.
914. **La razza non ha una data di acquisizione**: i suoi modificatori si considerano attivati prima di ogni altra fonte.
915. **Cambiare razza** toglie i tratti di quella di prima; le sue dotazioni restano.
916. **I testi di prima non si scrivono più**: `characters.classe` e `npcs.race` nascono vuoti; `profile.razza` resta quello salvato qualunque profilo arrivi. `classe` è passato dai campi bloccati ai campi del Master, per dare 403 al giocatore e 422 al Master come per i titoli.
917. **Nelle risposte `classe` è il nome della classe attuale**, letto dal catalogo; `classe_vecchia` è il testo di prima. Per un PNG `race` è il nome della razza del catalogo e `race_vecchia` il testo di prima. Così gli elenchi restano come sono.
918. **La razza di un PNG nato dai preset** viene dalla chiave del suo preset (`umano`, `elementale_minore`), tradotta in un punto solo (`razze.per_preset`): è un nome arrivato da un file scritto a mano. Nella scheda resta la chiave, che è lo strato del preset. I preset non sono stati toccati.
919. **La richiesta `voce_catalogo` vale per classi e razze**, i due tipi che un giocatore sceglie per il suo personaggio. Il contenuto ha `voce_id` (una voce che c'è) oppure `nome` e `descrizione` (una voce da creare), `parent_id`, `pg_id`, `livello`.
920. **«La collega a una voce esistente» (D6) è «accetta con modifiche»** con `voce_id` al posto del nome.
921. **Un nome proposto che è già nel catalogo è rifiutato** quando si propone e quando si esegue: quella voce si sceglie.
922. **La voce nata da una richiesta** è definita se ha una descrizione, abbozzo altrimenti; l'ha creata chi l'ha proposta.
923. **Un giocatore propone solo per un suo personaggio**; il Master può proporre una voce per il solo catalogo.
924. **Una classe o una razza della Forgia nasce nel suo catalogo** (`forge_entries.classe_id`, `razza_id`). La classe di provenienza, scelta per nome nel wizard, diventa la madre in un punto solo (`classi.per_nome`). I modificatori di una razza diventano righe `somma`. Abilità iniziale, equipaggiamento, talenti razziali, lingue e rapporti restano testo della voce di libreria.
925. **Tornando alla revisione di prima** spariscono le tre tabelle e le quattro colonne. Le voci restano nel catalogo con i loro altri nomi; i loro modificatori e le loro concessioni si tolgono; le abilità che concedevano come tratto restano al personaggio come abilità sue; i due flag si tolgono.
926. **I dati di esempio (sviluppo e test)** danno ai PG la classe scritta nell'esempio, creata nel catalogo, e ai PNG la razza. Non vale per un database reale.

### Risposte del 25/11 (D61–D82)

1000. **Un solo campo: `vincolata`. «Tratto» e «dotazione» spariscono come modi della concessione** (D80, D82). La differenza che c'era fra i due si ottiene così:
   - **Vincolata** = si calcola in lettura finché il personaggio ha la fonte; segue la definizione della fonte (aggiungi una concessione → chi ha la fonte la riceve; la togli → sparisce).
   - **Non vincolata** = si consegna al personaggio quando riceve la fonte, e da lì è sua. Se il Master aggiunge dopo una concessione non vincolata a una fonte, la ricevono anche quelli che la hanno già (come oggi per i titoli, D6). Se la toglie dalla fonte, ciò che è già stato consegnato resta.
   - Il contenuto segue comunque il catalogo: una passiva concessa è un riferimento per id, quindi cambiare i numeri della passiva vale subito per tutti, vincolata o no.
   - Lo status concesso: vincolato = addosso finché c'è la fonte, senza durata; non vincolato = applicato una volta, con la durata scritta nella concessione (vuota = perenne).
   - Esempio: «Nano» concede «Scurovisione» vincolata (natura del corpo: cambiando razza la perde) e «Lingua nanica» non vincolata (bagaglio: resta). Non serve un terzo caso: per questo il secondo campo non si tiene.
1001. **(D80, D82; parte A.) Nessuna colonna oltre `vincolata`: da dove viene un'abilità consegnata si calcola in lettura.** Un'istanza vincolata viene dalla sua concessione (`pg_abilita.concessione_id`, che c'era già). Un'istanza del personaggio viene dalla fonte che detiene adesso e che la concede in modo non vincolato (`concessioni.provenienza`). Persa la fonte, l'abilità resta ed è solo sua: un bonus consegnato da un titolo resta nel totale ed esce dalla colonna «Titoli».
1002. **Un'abilità vincolata ha ancora un'istanza** (resta la scelta 703). `concessioni.allinea` è il solo punto che la crea e la toglie. Quando la concessione smette di valere l'istanza si toglie, con specializzazioni e storico, com'era dal passo 9; se torna a valere rinasce. D81 lo cambierà: l'aggancio è `allinea`.
1003. **Per le classi «detenere» e «essere vincolati» sono due cose.** Ogni fonte si registra con quattro funzioni (`concessioni.registra_fonte`): chi la detiene, che cosa detiene un portatore, per chi vincola, che cosa vincola un portatore. Per titoli, talenti e razza coincidono. Per una classe: la detiene chi l'ha acquisita; vincola chi l'ha come attuale, lei o una sua specializzazione.
1004. **Una specializzazione eredita le concessioni vincolate della madre, e i suoi flag.** Corregge la scelta 901. Le concessioni non vincolate della madre le riceve solo chi acquisisce la madre. I **flag** (`incantatore`) restano come al passo 11: di tutte le classi acquisite e delle loro madri. Vedi DOMANDE_IN_SOSPESO, «Dopo D61–D82».
1005. **Cambiare «vincolata» su una concessione che c'è già.** Da vincolata a non vincolata: è una consegna, l'istanza che il personaggio aveva diventa sua e uno status viene applicato una volta. Da non vincolata a vincolata: ciò che è già stato consegnato resta; da quel momento chi non l'ha la riceve vincolata.
1006. **Uno status non vincolato dura quanto è scritto nella concessione; vuoto = perenne.** Corregge la scelta 706, che usava la durata suggerita dello status.
1007. **Il bonus scritto nell'editor di una fonte è il campo `bonus`** dei corpi di titoli, talenti, classi e razze: `[{nome?, vincolata, modificatori}]`. Si **aggiunge** a ciò che la fonte concede. Nome proposto: quello della fonte; se è già di un'altra passiva, «Fonte: STR +5»; poi con un numero. Il campo `modificatori` è rifiutato (422) se non è vuoto. Dopo, i numeri si cambiano sulla passiva, da Mondo → Abilità.
1008. **La revisione 0021 fa una passiva per fonte**, con tutti i modificatori che la fonte aveva e il nome della fonte («Nome (bonus)» se è già di un'altra passiva). La concede **non vincolata** (D80 alla lettera) e la consegna a chi aveva la fonte; per una classe anche a chi ha una sua specializzazione, che fino a ieri ne ereditava i modificatori. Uno status concesso come `tratto` diventa non vincolato: la revisione lo scrive nel registro e non applica nulla.
1009. **I bonus dei titoli e delle razze della Forgia, e dei titoli di esempio, sono vincolati.** L'evoluzione di un titolo della Forgia toglie il precedente con i suoi bonus (scelta 718, D21); i modificatori di una razza sono natura del corpo (D81). Chi crea la fonte qui è il programma, e sceglie così. Vedi DA_RIVEDERE.
1010. **(D69.) Il tetto è il parametro `tetto` di critico e blocco** (`rules.DERIVATE`), calcolato con la funzione unica e applicato per ultimo. Vale anche nello scontro: il combattente porta `tetti`, e ciò che uno status aggiunge dal vivo non lo supera. Prima, in scontro, lo superava.
1011. **«Viene da un talento» vuol dire: una passiva concessa da un talento che il personaggio possiede adesso.** In scrittura sono rifiutati: uno status, una specializzazione, un bonus sul tetto in una fonte che non è un talento, una passiva che cambia il tetto concessa da un'altra fonte. Nel calcolo un modificatore sul tetto senza un talento dietro è scartato, con il motivo. Perso un talento non vincolato, la passiva resta e il tetto torna quello di tutti.
1012. **«Togliere il tetto» è portarlo a un valore che non taglia** (100 o più). `imposta tetto` a 0 o meno è rifiutato. Sul tetto vale anche `somma` (D25), oltre a `imposta` e `aumenta`.
1013. **(D76.) La rarità a cui si possiede un talento non è mai vuota né sotto quella della definizione.** Corregge la scelta 804. Non indicata = quella della definizione; se la definizione non ne ha una va indicata. Se la rarità della definizione **sale**, chi era sotto sale con lei; se scende non cambia nulla a nessuno.
1014. **Nelle risposte**: una fonte non ha più `modificatori`; ogni concessione porta i `modificatori` della passiva che concede; una classe sulla scheda dice di ogni concessione `ereditata` e `vale`; una voce della spiegazione porta `concessa_da`, `concessa_da_id`, `concessa_da_tipo`, `vincolata`; una derivata con il tetto porta `tetto`, e `cap` è il tetto che vale adesso. Uno status vincolato resta sotto la chiave `tratto` (risposte e stato dello scontro): è solo un nome.
1015. **Nei dati di esempio le passive dei titoli compaiono fra le abilità dei PG.** I test che contano le abilità partono senza i titoli di esempio (`senza_esempi`).

### D68 — Il Bestiario propone livello e rarità all'incontro (1200–1207)

1200. **La riga di un incontro indica la specie per id** (`creatura_id`), accanto al nome. Vale per le tre righe che il Master scrive: lo scontro al volo, le creature aggiunte a uno scontro in corso, le creature di un incontro della Forgia. L'esemplare che nasce è di quella specie; il nome della riga, se è diverso, è il nome dell'esemplare («Capobranco»). Le righe degli incontri stanno nei dati della voce di libreria, che non è una tabella: il vincolo vero resta `creatura_istanza.creatura_id`.
1201. **Un punto solo completa la riga**: `creature.riga_incontro`. Livello e rarità vuoti prendono quelli della specie; se la riga li porta, vince la riga. Lo zero è un livello scritto, non un campo vuoto. La specie non cambia mai da qui.
1202. **Senza id vale il nome**: se il nome (o un altro nome) è già di una specie, la riga propone come se l'avessi scelta. Un nome nuovo non crea nulla quando scrivi la riga: la specie nasce come abbozzo quando la creatura entra in uno scontro, come prima (D6).
1203. **Se la specie non ha livello o rarità** quel campo resta com'era: nello scontro al volo livello 1 e Comune, nella Forgia il livello del gruppo e Comune. Nella Forgia una riga senza livello resta un passo da completare.
1204. **La rarità di una riga si salva come chiave** (`raro`, `non_comune`). Le righe salvate prima, con il nome («Non Comune»), si leggono ancora: ogni calcolo riconosce la rarità con `rules.rarita_chiave`. Dove la rarità di una creatura esce come testo (EXP, materiali del bottino, incontro in corso sulla plancia) esce il nome.
1205. **L'esemplare non salva la rarità**: lo schema non ha la colonna. La rarità scelta nella riga decide Vita e Danno con cui l'esemplare nasce, e quelli restano suoi.
1206. **Nelle schermate la specie si sceglie scrivendo il nome**: il campo propone le specie del Bestiario (archiviate escluse). Scelta la specie, livello e rarità si scrivono nella riga; cambiarli dopo non li fa tornare indietro finché la specie è la stessa. Cambiare il nome in uno che non è di nessuna specie scioglie il legame.
1207. **Nessuna revisione del database.** Chi avvia gli scontri riceve il Bestiario in `GET /api/scontri/candidati` (`bestiario`, `rarita`) e la Forgia in `GET /api/forge/meta` (`bestiario`; `rarities[].chiave`).

### Parte B: istanze multiple, grado nella sfera, potenza dei miracoli, ricariche lunghe (D61–D64, D67, D73)

Riassunto in [D61_D73.md](archivio/D61_D73.md). Revisione `0022`.

**Più istanze della stessa abilità (D62)**

1100. **L'unicità su portatore e abilità sparisce dal database.** `dai` continua a rifiutare un'abilità che il personaggio conosce già: una seconda istanza nasce solo con `riapprendi`.
1101. **«Torna ai fondamentali» è un'azione diretta, non una richiesta.** D62 dice che lo sceglie il giocatore, senza limiti: nessuna approvazione. Il giocatore lo fa per il suo PG (`POST /api/characters/{id}/abilita/{istanza_id}/riapprendi`), il Master per chiunque (`POST /api/abilita/istanze/{id}/riapprendi`).
1102. **Nessuna condizione sul grado.** La tabella di D62 ha «Spada IV, Spada III»: si riapprende anche un'abilità che non è a X.
1103. **La nuova istanza nasce accanto a quella indicata**: stesso portatore, stessa abilità, stessa madre se è un ramo.
1104. **Un'istanza vincolata a una fonte non si riapprende** (`concessione_id`, D80): non è un ciclo del personaggio. Un'abilità ricevuta in modo non vincolato è sua e si riapprende. L'istanza personale di D81 (al primo uso di un'abilità concessa) è del passo successivo.
1105. **Solo incantesimi, miracoli e skill si riapprendono**: gli altri tipi non hanno cicli.
1106. **Un'istanza chiude un ciclo solo.** «Ciclo chiuso» = al grado X con almeno un ciclo chiuso. A ciclo chiuso una seconda specializzazione è rifiutata e la richiesta al Master non si riapre.
1107. **`cicli_chiusi` resta com'è.** Per le istanze nuove vale 0 o 1. Un'istanza di prima di D62 con più cicli chiusi e il grado sotto X può chiuderne ancora uno: la revisione non la tocca (D59).
1108. **Un ramo per istanza**: `max(cicli chiusi, 1 se è a X) − rami`. Prima era «cicli chiusi + 1 se è a X».
1109. **Il ramo nasce sotto l'istanza che chiude il ciclo.** L'evoluzione la indica (`madre_id`). Quando il Master dà un ramo a mano e la madre ha più istanze: la più vecchia che ha ancora un ramo da aprire, altrimenti l'ultima.
1110. **Le istanze della stessa abilità** sono quelle dello stesso portatore con la stessa definizione, qualunque madre abbiano.
1111. **Padroneggiata = almeno un'istanza a X.** È la condizione per combinare nodi. `grado_nodo` resta il grado di una sola istanza: lo usa `specializza`.
1112. **Il grado complessivo** è il grado dell'abilità di base più il grado di ogni ramo, ognuno contato come abilità con le sue istanze. *Precisata dalla scelta 1730 (D99): per definizione, ognuna una volta.*
1113. **Nel motore ogni istanza è una voce distinta**, con il suo id per ricariche e storico. Il nome dice quale: «Dardo Arcano (2ª istanza)». Il grado è quello dell'abilità. *Corretta dalla scelta 1507 (D86): la ricarica è dell'abilità; e dalla 1705 (D100): le istanze a X sono un nodo solo.*
1114. **Tutte le passive restano attive.** Sulla potenza di un miracolo valgono le specializzazioni di tutte le sue istanze. *Con D100 sono le passive dei percorsi del nodo.*
1115. **Nodo predefinito di un incantesimo quando la conoscenza ha più istanze**: la più recente. È quella che raccoglie lo storico per la passiva che deve ancora nascere.
1116. **Due istanze della stessa abilità scelte insieme non sono una combinazione**: il grado si conta una volta. Lo stesso per i nodi allegati a un tiro.

**Sostituibilità (D64)**

1117. **I nodi validi di una skill sono lei e i suoi discendenti.** Prima era tutto l'albero. `abilita.catena` risale i genitori con `status.catena_di`, la funzione degli status derivati.
1118. **Le passive applicate**: l'azione porta l'elenco dei nodi validi non scelti (`esclusi`). Le loro specializzazioni tacciono per quell'azione: rider, potenziamenti del grado, «dopo un'abilità», eventi scatenati dall'azione. *Sostituita dalle scelte 1500–1502 (D84): valgono anche le passive degli antenati.*
1119. **Restano sempre attive**: la specializzazione dell'incantesimo lanciato, e le specializzazioni fatte di modificatori (D33), che cambiano i numeri della scheda e non un'azione. *Corretta dalle scelte 1718–1722 (D100): un bonus alla scheda vale sotto il suo nodo.* *Superata da D112: una specializzazione non ha effetti né modificatori suoi; quando vale l'abilità che concede lo dice la sua condizione d'uso (scelte 2305, 2330).*
1120. **Dove l'uso si registra**: contano un uso i nodi scelti. Un incantesimo o un miracolo conta anche sé stesso. Una skill eseguita con una sua specializzazione conta sulla specializzazione e non su di sé. `uso_abilita.istanza_id` resta l'abilità usata; lo storico di un'istanza elenca gli usi registrati su di lei.
1121. **Chi cita un'abilità trova i suoi discendenti**: ogni abilità porta nel motore le definizioni da cui deriva (`antenati`). Vale per «dopo un'abilità», combo e fusione.

**Il grado nella sfera (D63)**

1122. **Due forme, nessuna base nuova**: moltiplicatore `grado_sfera` e scala `grado_sfera`, con il campo `sfera` sulla formula e sulla scala. «10 × grado nella sfera» e «+10% per grado» coprono ciò che D63 chiede.
1123. **La sfera è un riferimento** (`voce:<id>`). In ingresso vale anche il codice o il nome, tradotti nel punto unico (`abilita.mech_da_nomi`).
1124. **Sfera vuota = l'unica dell'incantesimo.** Con più sfere è obbligatoria; una sfera che l'incantesimo non ha è rifiutata, anche quando si cambiano le sfere.
1125. **Solo gli incantesimi.** Una variante sì (si valida con la base); una specializzazione no, perché è una passiva a sé.
1126. **Sfera non studiata = grado 0**: una formula che la moltiplica vale 0. È la scelta di chi scrive l'incantesimo.
1127. **Il motore riceve il grado di ogni sfera con l'azione** (`uso.sfere`). Senza una scelta vale il paradigma predefinito, preparato con l'abilità.

**Potenza dei miracoli (D67) e «Cura» (D61)**

1128. **`potenza_c` vuoto vale 1.** La revisione scrive 1 sui miracoli che hanno già la potenza. `c` non è mai negativo (CHECK).
1129. **I modificatori di D27 si applicano dopo il fattore del grado.**
1130. **Chi non indica il grado calcola al grado I**: le anteprime della Forgia e delle richieste, dove il miracolo non esiste ancora.
1131. **L'anteprima per grado** usa i gradi I, V e X e le Fedi 0, 100, 500, 1000. Sono costanti in un punto solo (`forge.GRADI_ANTEPRIMA`, `FEDE_ANTEPRIMA`).
1132. **«Cura»** nasce nella revisione (il dio si trova dalla chiave stabile `luxor`) e nel seed del programma. Un miracolo «Cura» che esiste già non si tocca.

**Ricariche lunghe (D73)**

1133. *Sostituita dalla scelta 1506 (D86): una riga per portatore e abilità.* **Tabella `ricarica`**: una riga per istanza, i secondi di tempo di gioco che mancano, `lunga`. Sostituisce le voci con `istanza_id` di `combat.cooldowns` e le ricariche «reali» di `combat.ricariche`, che erano per nome e sull'ora del mondo reale. Solo `app/ricariche.py` la scrive.
1134. **I promemoria scritti a mano** sulla plancia restano nel JSON: non indicano nessuna entità.
1135. **Unità**: turni, minuti, ore, giorni, settimane, mesi, anni. Un mese vale 30 giorni e un anno 365, scritti in un punto solo (`mech.CD_SECONDI`). *D315: un anno vale 360 giorni (scelta 4089).* Il valore arriva a 9.999.
1136. *(Superata da 3661: lo scontro rilegge le ricariche a ogni azione, D226.)* **Nello scontro** la ricarica lunga sta nello stato del motore (`ricarica_lunga`, in secondi), perde 6 secondi a ogni fine turno e chi salva lo scontro la riporta sul personaggio. A scontro aperto, per le ricariche che lo scontro conosce vale lo stato; una ricarica partita dalla scheda mentre lo scontro è aperto resta sul personaggio, ma lo scontro non la vede.
1137. **«Nuovo scontro» e la morte** svuotano le ricariche a turni, non quelle lunghe.
1138. **«All In»**: la ricarica di un giorno è nel seed (`titoli.SEED_RICARICA_ALL_IN`) e nella revisione, che la scrive solo se la ricarica è ancora zero.
1139. **L'editor della meccanica ha la ricarica.** Prima non c'era: la ricarica si scriveva solo nei wizard della Forgia, in turni. Nella Forgia vince quella della meccanica, se indicata.
1140. **Far passare il tempo** resta limitato a 366 giorni per volta: una ricarica di anni si consuma in più volte.

**La revisione**

1141. **Tornando indietro le istanze in più si uniscono alla più vecchia**: cicli chiusi e usi si sommano, grado e percentuale sono quelli della più recente, particolarità, rami, storico e nodi dei tiri passano a lei. Fra le loro ricariche resta la più lunga.
1142. **Tornando indietro** le ricariche dei PG tornano sulla plancia in turni; quelle dei PNG si perdono. La ricarica di «All In» torna a zero solo se è ancora quella della revisione.
1143. **Un'istanza vincolata e una personale della stessa abilità possono stare insieme** (D80, D81), ora che l'unicità non c'è più. Per il grado contano allo stesso modo: somma di quelle a X, altrimenti la più alta. Finché l'istanza personale è sotto il livello concesso, l'abilità si usa al livello concesso, come chiede D81; se entrambe sono a X si sommano. Perdendo la fonte sparisce solo quella vincolata. Oggi nessuna via del programma le crea insieme: `dai` e l'allineamento delle concessioni si fermano a «la conosce già»; lo farà l'istanza personale di D81.

### D81: istanza personale delle abilità concesse e status come fonte (1300–1322)

Riassunto in [D81.md](archivio/D81.md). Revisione `0023`.

**Livello concesso e progresso personale**

1300. **Il livello concesso non entra nella somma di D62.** Corregge la scelta 1143 («se entrambe sono a X si sommano»). Il grado con cui l'abilità si usa è il più alto fra il livello concesso e il grado delle istanze del personaggio (somma di quelle a X, altrimenti la più alta). D81 dice «finché la concessione vale, l'abilità si usa al livello concesso»; se il personaggio da sé è arrivato più in alto vale il suo, per non punirlo. Il calcolo sta in un punto solo (`pg_abilita._grado_gruppo`).
1301. **Due righe di `pg_abilita`, non due colonne.** Il livello concesso è l'istanza con `concessione_id` (c'era già, scelta 1002). Il progresso personale è un'istanza del personaggio della stessa abilità. Così storico, particolarità e rami hanno già la loro foreign key.
1302. **Una sola colonna nuova: `pg_abilita.provvisoria`.** Distingue l'istanza nata al primo uso da una che il personaggio aveva già o che il Master gli ha dato: solo la prima se ne va con la concessione quando è senza progresso.
1303. **L'istanza personale nasce al grado I e allo 0%.** Il grado iniziale di ogni istanza.
1304. **«Senza progresso»** = grado I, percentuale sotto 1, nessun ciclo chiuso. In più, per essere tolta, l'istanza non deve avere particolarità né rami sotto. La soglia è scritta in un punto solo (`pg_abilita.SOGLIA_PROGRESSO`).
1305. **Con un progresso l'istanza smette di essere provvisoria quando la concessione finisce.** Da lì è del personaggio per sempre: se riprende la fonte e la riperde, resta anche se il Master l'ha riportata a zero.
1306. **Il livello concesso nasce anche per chi conosce già l'abilità di suo.** Corregge la scelta 1002 («una che conosce già resta sua e non diventa vincolata»): senza, chi torna alla classe non riavrebbe l'accesso.
1307. **Il grado del livello concesso è quello della concessione**, e `allinea` lo tiene uguale. Il Master non lo corregge a mano (`PATCH` → 422): si cambia nella fonte.
1308. **Il Master apre l'istanza personale anche prima del primo uso** (`POST /api/abilita/istanze/{id}/personale`): nasce provvisoria, come al primo uso.
1309. **Dare l'abilità a chi ha solo l'istanza provvisoria la conferma**: non è più provvisoria, e sale al grado e alla percentuale indicati se sono più alti. Lo stesso per una consegna non vincolata.
1310. **Solo incantesimi, miracoli e skill hanno un'istanza personale** (`pg_abilita.matura_progresso`): i tipi con i cicli. Un'attiva o una passiva ha una sola istanza, concessa oppure sua. Darla a chi la ha per una concessione fa diventare sua quella che ha. Vedi DOMANDE_IN_SOSPESO.
1311. **L'uso si registra sull'istanza personale**: riga dello storico, nodi del paradigma, conto degli usi. Vale anche per un nodo concesso scelto come paradigma di un'altra abilità. La ricarica resta dell'istanza usata.
1312. **Lo storico chiesto dal livello concesso è quello dell'istanza personale.**
1313. **Nel motore l'istanza nata al primo uso non è una voce a sé** finché la concessione vale e non ha varianti: sarebbe la stessa abilità due volte. Un'istanza personale non provvisoria sì, e si chiama «Spada (personale)».
1314. **`istanze` e `istanza_n` contano solo le istanze del personaggio.** Il livello concesso porta 1 e 1.
1315. **Un ramo del personaggio sotto un livello concesso che finisce** passa sotto la sua istanza personale della skill madre, che nasce provvisoria se manca e resta perché regge il ramo.
1316. **Varianti e specializzazioni sul livello concesso restano possibili**, e se ne vanno con lui. Comportamento di prima. Vedi DOMANDE_IN_SOSPESO.

**Lo status come fonte**

1317. **Lo status si registra come fonte con le quattro funzioni di sempre** (`concessioni.registra_fonte`). Chi lo detiene: chi ne ha una riga in `status_istanza`. Lo dice `app/status_istanze.py`, il solo modulo che legge la tabella.
1318. **`applica` e `rimuovi` avvisano le concessioni.** Sono le sole due vie per cui uno status arriva o se ne va: così vale a mano, in scontro, per il tempo, alla morte, dopo il riposo. Se nessuno status del catalogo concede qualcosa costa una lettura.
1319. **Solo PG e PNG.** L'esemplare di una creatura non ha righe in `pg_abilita` (scelta 213): per lui uno status non concede nulla.
1320. **Non vincolata da uno status = consegnata una volta, quando lo status arriva** (scelta 1000). Un altro stack non consegna. Tolto e riapplicato, consegna di nuovo: un'abilità che ha già resta com'è, uno status concesso viene riapplicato.
1321. **Un derivato porta le concessioni dello status da cui deriva**, con `status.catena_di`. **Uno status avuto senza riga** per una concessione vincolata concede le sue vincolate; non consegna le sue non vincolate, che arrivano solo quando lo status viene applicato.
1322. **Uno status non ha `bonus`**: porta già i suoi modificatori (D82). **Il nome di uno status nascosto** non arriva al giocatore nemmeno come fonte: `concessa_da.fonte` = «un effetto nascosto», `fonte_id` vuoto.

### D88, D89, D90: insight, prestito e blocco, consegne degli status (1400–1426)

Riassunto in [D88_D90.md](archivio/D88_D90.md). Revisione `0024`.

**La conversione fra gradi**

1400. **Una sola funzione, in un file senza database**: `app/progresso.py` (`peso`, `cambio`, `avanza`). Insight, prestito e blocco sono la stessa chiamata: cambia solo il grado a cui si agisce.
1401. **Il rapporto 1,6 sta nella tabella `regola`** (`chiave`, `valore`), che solo `app/regole.py` legge e scrive. L'elenco delle regole è chiuso nel codice, con il valore di partenza e i limiti (da 1 a 10). La revisione e il seed scrivono la riga; il Master la cambia da `PUT /api/regole/{chiave}`. Cambiarla non ricalcola ciò che è già stato dato.
1402. **«Dare un avanzamento» è un'operazione nuova** (`POST /api/abilita/istanze/{id}/avanza`), in punti percentuali. `PATCH` resta la correzione a mano di grado e percentuale, senza cambio.
1403. **Il grado a cui si agisce, per il cambio**: il livello concesso se è sopra ciò che il personaggio ha da sé; altrimenti il grado dell'istanza che avanza; poi il blocco lo limita. Le altre istanze sue (D62) non amplificano: chi riapprende un'abilità che ha a X matura sulla nuova istanza al grado di quella. Vedi DOMANDE_IN_SOSPESO.
1404. **Il cambio si ricalcola a ogni grado**, e con lui il grado a cui si agisce: un prestito smette di amplificare quando il personaggio lo raggiunge.
1405. **Al grado X la percentuale si ferma al 100%.** I punti in più tornano nella risposta (`avanzo`) con un avviso al Master: non si applicano e non spariscono. Vedi DOMANDE_IN_SOSPESO.

**Il blocco**

1406. **Tre colonne su `status_istanza`**: `blocco_abilita_id` (FK `abilita`, ON DELETE CASCADE), `blocco_grado`, `blocco_rami`. Qualsiasi status del catalogo può fare da blocco: lo sceglie il Master. Nessuno status nuovo nel seed.
1407. **Un blocco si applica con `status_istanze.blocca`**, che non passa dalle regole degli stack: ogni blocco è un'istanza a sé, anche dello stesso status. Il personaggio deve conoscere l'abilità, che deve avere i gradi (incantesimo, miracolo, skill); il grado va da 1 a X.
1408. **Un blocco limita e basta** (`min`): sopra il grado del personaggio non fa nulla. Limita anche un livello concesso. Due blocchi sulla stessa abilità: il grado più basso e il moltiplicatore dei rami più basso.
1409. **Che cosa un blocco non tocca**: grado, percentuale e cicli dell'istanza; la padronanza; il grado complessivo dell'albero; le specializzazioni, che restano attive.
1410. **Il moltiplicatore dei rami vale per ogni discendente** dell'abilità bloccata (`abilita.catena`), a qualsiasi profondità, anche se l'abilità bloccata non è a X. Si applica ai punti prima del cambio. Con 0 nulla viene scritto e la risposta porta l'avviso (`avvisi`); non nasce una richiesta.
1411. **Nello scontro il blocco viaggia con l'istanza dello status** (`blocco` nello stato del motore): se un «Annulla» la ricrea, resta un blocco.

**La scheda**

1412. **`grado_abilita` è il grado a cui il personaggio agisce.** Campi nuovi di ogni abilità: `grado_proprio`, `prestito`, `blocco`, `progresso_rami`, `barra_nascosta`.
1413. **La barra nascosta la nasconde la schermata.** La risposta porta ancora grado e percentuale dell'istanza: servono al Master, e il giocatore li conosceva già.
1414. **«Senza progresso» = grado I, 0%, nessun ciclo chiuso** (`pg_abilita.senza_progresso`). Sostituisce la soglia dell'1% della scelta 1304.
1415. **Sul livello concesso varianti e specializzazioni sono rifiutate** (422). Corregge la scelta 1316. Un livello concesso a X non apre la richiesta di specializzazione e non propone l'evoluzione. Un ramo del personaggio sotto un livello concesso resta possibile (scelta 1315).

**L'insight**

1416. **Un insight è 100 punti maturati al grado ricevuto**, con la funzione unica: quindi anche lui ricalcola il cambio a ogni grado. Chi è al V, 30% e riceve il V arriva al VI, 18,75%, non al VI, 30%.
1417. **Quando una ricezione è un insight**: la consegna di una non vincolata a chi conosce già l'abilità; l'arrivo di una fonte che la concede in modo vincolato. Non lo è tornare a una classe lasciata, né una concessione vincolata aggiunta a una fonte che il personaggio ha già, né una concessione che da vincolata diventa non vincolata. Vedi DOMANDE_IN_SOSPESO.
1418. **«La ha già»** = ha un'istanza sua, compresa quella nata dal prestito se contiene un progresso. Il contenitore ancora vuoto non conta: la consegna lo conferma e basta.
1419. **Su quale istanza** (D62): quella di grado più alto fra le sue che sono almeno al grado ricevuto e non sono a X; a parità la più recente.
1420. **Se la ha solo a X** l'insight non si applica e non si scarta: nasce un avviso per il Master. Vedi DOMANDE_IN_SOSPESO.
1421. **Tabella `insight`**: l'istanza, l'abilità e la concessione per id, il grado ricevuto, i punti, l'istanza prima e dopo, lo stato (`applicato`, `annullato`, `riappreso`), l'avviso. Solo `app/insight.py`.
1422. **Cambiare, annullare e riapprendere valgono finché l'istanza è rimasta com'era dopo l'insight.** Altrimenti 409: la corregge il Master a mano.
1423. **Riapprendere al posto dell'insight** è un'azione del giocatore sul suo PG, senza approvazione, come «torna ai fondamentali» (scelta 1101). Per un PNG il Master annulla l'insight e riapprende a mano.

**Le consegne**

1424. **`concessione.limite_consegne`** (da 1 a 999, vuoto = senza limite) vale per ogni fonte, non solo per gli status. Il conto è nella tabella `consegna`, una riga per concessione e portatore; solo `app/consegne.py`.
1425. **Si conta ogni ricezione riuscita**: una consegna, un insight, l'arrivo di una fonte con una concessione vincolata. Per una concessione vincolata il limite ferma solo l'insight: l'accesso si calcola in lettura e resta. Cambiare il limite non consegna nulla. Il conto parte da zero con la revisione.
1426. **L'avviso dell'editor** lo calcola il server (`avviso` sulla concessione) e, prima di salvare, la schermata: solo per uno status che consegna un'abilità non vincolata senza limite.

### D84, D86: passive degli antenati e ricarica dell'abilità (1500–1523)

Riassunto in [D84_D86.md](archivio/D84_D86.md). Revisione `0025`.

**Le passive degli antenati (D84)**

1500. **Tacciono i nodi dello stesso albero che non sono né scelti né antenati di uno scelto**: rami fratelli e discendenti. Sostituisce la scelta 1118 («tacciono i nodi validi non scelti»). L'azione porta ancora l'elenco (`esclusi`); lo calcola `uso._esclusi`. *Estesa dalla scelta 1716 (D100): tacciono anche gli altri alberi.*
1501. **Si ragiona per definizione, non per istanza.** Del nodo scelto e di ogni disciplina da cui deriva valgono tutte le istanze che il personaggio ha: più istanze a X, il livello concesso e l'istanza personale (D81). La catena è `abilita.catena`, la stessa di D64. *Con D100 le istanze a X sono un nodo solo, con le passive di tutti i suoi percorsi.*
1502. **L'albero è quello intero della radice, non solo i nodi validi.** Eseguendo «Spada: Iaido» tace «Spada: Kendo». Prima non taceva: non era fra i nodi validi di Iaido, e la 1118 guardava solo quelli.
1503. **Che cosa tace non cambia**: rider, potenziamenti del grado, «dopo un'abilità», eventi scatenati dall'azione. **Resta la scelta 1119**: sono sempre attive la specializzazione dell'incantesimo lanciato e le specializzazioni fatte di modificatori (D33), che cambiano i numeri della scheda e non un'azione. Fra queste ultime i conflitti li risolve la funzione unica (D17). Vedi DOMANDE_IN_SOSPESO. *Corretta dalle scelte 1718–1722 (D100) e 2100–2112 (D105, D106).* *Superata da D112 (scelte 2305, 2330).*
1504. **Resta la scelta 1120**: l'uso conta sui nodi scelti e, se non è una skill, sull'abilità usata. Gli antenati non ricevono né il conto né lo storico.
1505. **Nodi combinati**: valgono le passive di ognuno e dei loro antenati; il grado è la somma, come prima.

**La ricarica dell'abilità (D86)**

1506. **`ricarica`: una riga per portatore e abilità.** `pg_id` oppure `npc_id`, più `abilita_id`, con foreign key vere e unicità su portatore e abilità. Sostituisce la scelta 1133 («una riga per istanza»). Solo `app/ricariche.py` la legge e la scrive.
1507. **Nel motore la chiave d'uso è il riferimento alla definizione** (`voce:<id>`, `engine.chiave_uso`). Corregge la scelta 1113: ogni istanza resta una voce distinta, con il suo `id` (`ist:<id>`) per indicarla nell'azione, nello storico, in ciò che mantiene; ricarica e contatori non sono più suoi. Una specializzazione e ciò che non viene dal catalogo tengono la chiave di prima.
1508. **«Ogni contatore legato all'uso»** sono cinque: ricarica a turni, ricarica lunga, usi per scontro o per turno della meccanica, cariche, e il conto dei lanci che leggono «dal N-esimo lancio» e «per ogni lancio».
1509. **Gli usi per ricarica sono un bersaglio nuovo dei modificatori**, `usi_ricarica`, con l'abilità indicata per id. La base, 1, è scritta in un punto solo (`calcolo.USI_PER_RICARICA`).
1510. **Lo porta una passiva o uno status. Una specializzazione no.** D86 nomina quei due; una specializzazione nasce chiudendo un ciclo, e «riapprendere non aumenta mai quante volte si può usare». La rifiutano il servizio e un vincolo del database. Vedi DOMANDE_IN_SOSPESO. *Superata da D112: gli usi per ricarica li porta l'abilità passiva che la specializzazione concede (scelta 2331); il vincolo del database è stato tolto dalla revisione 0034 (scelta 2340).*
1511. **Il valore è intero, per difetto, e mai meno di 1.** Un `imposta` sotto 1 è rifiutato. Per impedire l'uso di un'abilità ci sono gli status, non gli usi a zero.
1512. **L'abilità è obbligatoria**: non esiste «tutte le abilità». Non può essere una passiva.
1513. **La ricarica parte quando gli usi sono finiti**, e lì il conto torna a zero. È il test di D86 alla lettera: «due lanci, poi ricarica». Un uso fatto a metà non scade con il tempo. Vedi DOMANDE_IN_SOSPESO.
1514. **Se gli usi scendono a conto iniziato** (lo status finisce), il lancio successivo fa partire la ricarica. Nessuno resta bloccato con un conto che non si chiude.
1515. **Un'abilità senza ricarica non conta usi.**
1516. **Un calcolo solo** (`calcolo.usi_per_ricarica`). Come per la potenza: i modificatori delle passive arrivano al motore con l'abilità, quelli degli status li legge dallo stato, dal vivo.
1517. *(Superata da 3661, D226.)* **Nello scontro vale la scelta 1136, per abilità.** In più: gli usi già fatti di una ricarica lunga entrano nello scontro e chi lo salva li riporta sul personaggio. Quelli di una ricarica a turni restano nello scontro. «Nuovo scontro» e la morte svuotano le ricariche a turni con i loro usi contati (scelta 1137).
1518. **La riga resta al personaggio anche se perde l'abilità.** Prima spariva con l'istanza. Ora togliere un'istanza non può toglierla (ne restano altre), e togliere l'ultima non la toglie: altrimenti perdere e riprendere una fonte azzererebbe la ricarica. Non si mostra finché l'abilità manca; il tempo la consuma. Vedi DOMANDE_IN_SOSPESO.
1519. **Sulla plancia la ricarica porta `abilita_id`**, non più `istanza_id`. Nel pannello due istanze restano due voci, con la stessa ricarica. Ogni abilità dello scontro porta `uso`, la chiave con cui si leggono ricarica e usi.
1520. **Il pannello mostra due numeri**: `usi_per_ricarica` e `usi_fatti`. La spiegazione completa del calcolo non c'è ancora.

**La revisione**

1521. **`0025` segue `0023`**, per ora: la `0024` nasce in parallelo. Non tocca nulla di ciò che non le serve.
1522. **In avanti, fra più ricariche della stessa abilità resta la più lunga.** Negli scontri salvati le chiavi si riscrivono: la ricarica più lunga, la somma di usi e contatori, le cariche più basse.
1523. **Tornando indietro** la ricarica va sull'istanza più vecchia di quell'abilità; quella di un'abilità che il personaggio non ha più si perde, con gli usi contati e i modificatori sugli usi.

### D83: le fonti non hanno flag, «Incantatore» è una passiva (1600–1613)

Riassunto in [D83.md](archivio/D83.md). Revisione `0026_flag_classi.py`.

1600. **Un'abilità può portare un flag di comportamento, e lo porta solo una passiva.** Il vocabolario dei flag delle abilità è `catalogo.FLAG_PER_TIPO["abilita"]`, oggi il solo `incantatore`. Un flag dice che cosa è chi **possiede** l'abilità: una passiva vale sempre, quindi possederla basta. Su ogni altro tipo di abilità è rifiutato (422). Gli status tengono i loro flag, com'erano; `incantatore` non è fra quelli: «incantatore finché dura uno status» si ottiene facendo concedere la passiva allo status (D81).
1601. **La domanda del motore è `pg_abilita.ha_flag(db, portatore, flag)`**: il portatore ha adesso un'istanza di un'abilità che porta quel flag? Conta ogni istanza, sua o concessa; la provenienza non si guarda. Un'abilità vincolata a una fonte persa non ha più la sua istanza (scelta 1002), quindi smette di contare da sé. Un'abilità archiviata conta, come per tutto ciò che si possiede. Non risale le derivazioni: i flag stanno sulle passive, che non hanno rami. `classi.ha_flag` e `classi.pg_ha_flag` non esistono più.
1602. **«Mago» concede «Incantatore» non vincolata**, nel seed e nella revisione. È il predefinito di D80, e D80 dice che le concessioni che esistono diventano non vincolate; è anche ciò che ha fatto la 0021 con i bonus (scelta 1008). Rispetto a prima:
   - chi cambia classe **resta** incantatore, com'era (il flag valeva per ogni classe acquisita);
   - chi acquisisce **solo una specializzazione** di «Mago» non lo è più, mentre prima il flag si ereditava dalla madre. È la regola di D80: una specializzazione eredita le vincolate, non ciò che la madre consegna. Vedi DA_RIVEDERE.
1603. **La revisione consegna la passiva a chi era incantatore**: chi ha acquisito una classe con il flag, o una sua specializzazione. Nessuno perde nulla migrando. Chi la ha già non la riceve due volte.
1604. **Una sola passiva per tutto il catalogo.** La revisione usa, nell'ordine: un'abilità che ha già il flag; una passiva che si chiama «Incantatore» o ha quell'altro nome, a cui mette il flag (lo scrive nel registro); una passiva nuova. Il seed dell'app fa lo stesso con la prima e la terza via. Nome e descrizione sono valori di seed (D26).
1605. **`scelta_creazione` è la colonna `classe.scelta_creazione`**: vero o falso, non nulla, predefinito falso. Non si eredita dalla madre, come già il flag. Nelle API è il campo `scelta_creazione` della classe; `null` in una modifica è rifiutato (422).
1606. **Dove si rifiutano i flag sulle fonti.** Tre punti: il corpo di una classe (`flags` non vuoto → 422 con la spiegazione; vuoto è accettato, come `modificatori`); razze, titoli e talenti non hanno il campo (422); il servizio dei flag (`catalogo.imposta_flag`, `imposta_flags`) rifiuta ogni flag su una voce di tipo `classe`, `razza`, `titolo`, `talento` (`catalogo.TIPI_SENZA_FLAG`), da qualunque parte arrivi.
1607. **Nelle risposte**: una classe ha `scelta_creazione` e non ha più `flags`; `ereditati` è `{concessioni}`; il catalogo delle classi non ha più `flag`; `Character.classi[]` non ha più `flags`. Ogni abilità ha `flags`; il catalogo delle abilità ha `flag: [{v, nome}]`. `POST` e `PATCH /api/abilita` accettano `flags`.
1608. **Il vocabolario dei flag**: `scelta_creazione` non è più un flag. `incantatore` resta, con il testo «Chi la possiede è un incantatore». La revisione toglie anche ogni altro flag rimasto su una fonte (oggi nessuno).
1609. **Tornando alla revisione di prima**: le classi che concedono un'abilità con il flag riprendono il flag; il flag si toglie dalle abilità; `scelta_creazione` torna un flag e la colonna sparisce. La passiva, le concessioni e le istanze restano. Si perde chi era incantatore per una fonte che non è una classe.
1610. **Il wizard dell'incantesimo scrive «✓ Incantatore»**, dove scriveva «✓ Mago», accanto alla classe. Resta un'informazione: non blocca l'assegnazione.
1611. **`classi.SEED`** ha `scelta_creazione` e `concede_incantatore` al posto di `flags`. Un test prova che le revisioni 0020 e 0026 insieme scrivono gli stessi valori, e che un database nato dalle revisioni ha lo stesso catalogo di uno nato dal seed.
1612. **La passiva «Incantatore» compare fra le abilità del catalogo** in ogni database, anche in quelli di test. Nessun PG di esempio è «Mago», quindi nessuno la possiede in partenza.
1613. **La revisione è la 0026 e per ora segue la 0023.** Le 0024 e 0025 nascono in parallelo: la catena va ricucita. La 0026 inserisce righe in `abilita` e `pg_abilita` indicando solo le colonne che conosce.

### D99 (schema) e D100: più genitori, fusione dei nodi, passive sotto il loro nodo (1700–1731)

Riassunto in [D99_D100.md](archivio/D99_D100.md). Revisione `0027_fusione_nodi.py`.

**Il nodo padroneggiato e i suoi percorsi (D100)**

1700. **Una colonna sola: `pg_abilita.fuso_in_id`.** L'istanza che arriva a X resta una riga e indica il nodo con cui si è fusa: è un **percorso** del nodo. Così lo storico d'uso (`uso_abilita`, `uso_nodo`, `roll_nodo`) continua a indicare una riga vera, la passiva resta sulla riga del ciclo da cui è nata, e tornando indietro non si perde nulla. Scartata l'alternativa di unire le righe e ripuntare storico e particolarità: avrebbe chiesto una colonna di provenienza su quattro tabelle e una revisione che non si può disfare.
1701. **Il nodo è la prima istanza arrivata a X.** Quando un'altra lo raggiunge il nodo resta lo stesso, con il suo id. Nei dati che c'erano già, il nodo è l'istanza più vecchia fra quelle a X. Un percorso indica sempre un nodo, mai un altro percorso.
1702. **Il grado di una riga resta fra 1 e X.** Il grado del nodo non si scrive: è la somma dei gradi dei suoi percorsi, calcolata in lettura (`pg_abilita._grado_proprio`, il solo punto). `PATCH` corregge la riga indicata; un grado sopra X è rifiutato come prima.
1703. **Una funzione tiene vera la regola: `pg_abilita.riallinea`.** La chiama ogni funzione che scrive il grado di un'istanza del personaggio: `dai`, `imposta`, `avanza`, `insight_su`, `riporta`, `lega_concessione`, `rimuovi`. È idempotente. Chi un giorno scrivesse un grado da un altro punto deve chiamarla.
1704. **Un'istanza che scende sotto X torna in apprendimento**, con ciò che ha (passiva, rami, storico). Se era il nodo, il nodo diventa il più vecchio dei percorsi rimasti a X. Succede per una correzione del Master o per un insight annullato.
1705. **La scheda mostra il nodo come una voce sola.** I percorsi fusi non compaiono nell'elenco: stanno in `percorsi` del nodo. `grado_nodo` è la somma; `grado`, `pct` e `cicli_chiusi` restano quelli della riga del nodo, per le correzioni a mano; `usi` è la somma dei percorsi. `istanze` e `istanza_n` contano il nodo e le istanze in apprendimento. Corregge la scelta 1113 per le istanze a X.
1706. **Un ramo non si sposta.** `pg_abilita.parent_id` resta il percorso da cui il ramo è nato; il suo genitore nell'albero è il nodo di quel percorso. Nelle risposte `parent_id` è il nodo e `nato_da_id` il percorso. Resta la scelta 1108, riga per riga: un ramo per percorso.
1707. **Il percorso appena fuso chiude ancora il suo ciclo.** La specializzazione e il ramo nascono sulla sua riga, con le funzioni di sempre. Il nodo dice quale percorso aspetta: `chiudi_id` e `evolve_id`. `ciclo_chiuso` del nodo è vero quando lo è ogni percorso.
1708. **Ogni passiva ricorda il ciclo da cui è nata** con la riga a cui appartiene (`percorso_id`). `particolarita.ciclo` non cambia. Per mostrarla, `ciclo_nodo` conta i cicli dei percorsi in fila: la passiva del secondo percorso è «del ciclo 2».
1709. **Le varianti di tutti i percorsi entrano nella meccanica del nodo.** Prima ogni istanza era una voce con le sue. Vedi DA_RIVEDERE.
1710. **Lo storico del nodo è quello di tutti i suoi percorsi**; quello di un percorso è il suo solo. Gli usi nuovi si registrano sulla riga del nodo.
1711. **Chi indica un percorso fuso usa il nodo**: nell'azione, nel paradigma, nell'uso registrato a mano. Serve a una schermata rimasta indietro.
1712. **Togliere il nodo toglie tutti i suoi percorsi**, e chiede conferma per i rami di ognuno. Togliere un percorso toglie lui e i rami nati da lui. Un percorso che resterebbe senza nodo ne trova uno con `riallinea`. Le istanze in apprendimento non si toccano.
1713. **Il livello concesso non si fonde mai** (D81): lo vieta un vincolo del database. Resta la scelta 1300: vale il più alto fra il livello concesso e il nodo. Un'istanza nata dal prestito che arriva a X è del personaggio: si fonde.
1714. **`pg_abilita.istanza_in_apprendimento(db, portatore, abilita_id, crea=True)`** è il solo punto che dice dove va un progresso destinato a un nodo padroneggiato (D92, D93): l'istanza sua sotto X più alta (grado, poi percentuale, poi la più recente); se manca e `crea` è vero nasce accanto al nodo, al grado I. Per chi ha l'abilità solo per una concessione nasce l'istanza personale di D81. `avanza` non la usa ancora: al grado X vale la scelta 1405 finché non arriva D93 (costruita in parallelo).
1715. **Nel motore il nodo e un'istanza in apprendimento restano due voci**, «(1ª istanza)» e «(2ª istanza)». Agiscono tutte e due al grado del nodo, e ognuna raccoglie il suo storico. Il nodo fuso è una voce sola.

**Una passiva vale solo sotto il suo nodo (D100)**

1716. **Tacciono le specializzazioni di ogni abilità che non è in uso**, non solo quelle dello stesso albero. Corregge le scelte 1500 e 1502. In uso sono i nodi scelti con tutti i loro antenati (`uso.paradigma`, `attivi`); un incantesimo, un miracolo o un'attiva sono anche il proprio nodo. *Superata da D112: nessuna specializzazione «tace»; un'abilità passiva vale secondo la sua condizione d'uso (scelta 2330).*
1717. **`esclusi` elenca solo i nodi che hanno una specializzazione** (`pg_abilita.nodi_con_passive`). Un nodo senza passive non ha nulla da tacere. *Superata da D112: `esclusi` non c'è più, l'azione porta `attivi` (scelte 2330, 2337).*
1718. **Quali bonus alla scheda sono legati al nodo**: quelli a un valore che un'azione legge per chi agisce. Sono quattro: precisione, probabilità di critico, moltiplicatore del danno fisico e magico (`calcolo.DERIVATE_DI_AZIONE`, il solo punto), al valore o a un parametro della formula. Corregge le scelte 1119 e 1503. *Superata da D112: nessun bonus è «legato al nodo». `calcolo.DERIVATE_DI_AZIONE` resta solo come informazione per l'avviso dell'editor (scelta 2313).*
1719. **Sulla scheda quei bonus tacciono.** Non c'è un'azione, quindi nessun nodo è in uso: il numero è quello di base. Il modificatore resta nell'elenco con il motivo, e la spiegazione lo mostra fra gli scartati: «vale solo usando «Spada» o un suo ramo». Ogni riga di una specializzazione dice se è legata al nodo (`sotto_il_nodo`). *Superata da D112: sulla scheda tace una riga la cui abilità ha una condizione d'uso; il motivo è «vale solo usando «Spada» o un suo discendente». `sotto_il_nodo` non c'è più (scelta 2305).*
1720. **Un solo punto decide chi tace**: `calcolo.nel_contesto`, chiamata da `modificatori.del_portatore(…, in_uso=)`. La funzione unica (`calcolo.calcola`) scarta ciò che porta `tace`. *Rivista da D112: il punto unico è ancora `calcolo.nel_contesto`, ma legge la condizione d'uso dell'abilità, non il nodo (scelta 2305).*
1721. **Nell'azione i valori di chi agisce si ricalcolano sul server** con i nodi in uso e arrivano al motore con l'azione (`uso.valori`: gli stessi tre dati di `valori_scheda`). Il motore li usa solo per chi agisce (`engine.stat`). Se nessun bonus è legato ai nodi in uso non si aggiunge nulla. Restano con una finestra di reazione, che riprende la stessa azione; non escono mai verso un client (`engine.finestra_pubblica`), come già `calcolo` sul combattente. Non restano con un effetto mantenuto o a turni: nei turni dopo valgono i valori del combattente. *Corretta dalla scelta 2123 (D106): restano con tutto ciò che l'azione crea.* *Rivista da D112: i valori di chi agisce si ricalcolano quando c'è una riga la cui condizione d'uso è vera (scelta 2308).*
1722. **Gli altri bonus di una specializzazione restano sempre attivi**: statistiche, massimi delle risorse, difese, iniziativa e ogni altro valore derivato. Un'azione di chi li possiede non li leggerebbe mai, e il bonus andrebbe perso (D88). Vedi DOMANDE_IN_SOSPESO. *Superata da D105: una specializzazione non li porta (scelte 2100–2106).* *Superata anche da D112: l'abilità concessa porta qualsiasi bonus; senza condizione d'uso è sempre attivo.*
1723. **La potenza di un miracolo non cambia**: indica già il suo miracolo. **Gli usi per ricarica dati da una specializzazione (D98)** valgono se l'abilità indicata è il nodo della specializzazione o un suo discendente; per ogni altra abilità tacciono sempre (`modificatori.fuori_dal_nodo`). Oggi una specializzazione non può ancora portarli: la regola è pronta per quando D98 arriva. *D98 è arrivata: scelta 1957.* *Superata da D112: `modificatori.fuori_dal_nodo` non c'è più; gli usi per ricarica si leggono «usando quell'abilità» (scelta 2331).*
1724. **Chi non sta agendo ha tutte le sue passive**, come prima: quando viene colpito, a inizio turno, con l'attacco base. Vedi DOMANDE_IN_SOSPESO. *Superata da D106: fuori dalle proprie azioni valgono solo le passive generali (scelte 2113–2125).* *Superata anche da D112: chi non sta agendo ha tutte le sue abilità passive senza condizione d'uso (scelta 2330).*

**Più genitori (D99, solo schema)**

1725. **`abilita_genitore` tiene i genitori in più; `abilita.deriva_da_id` resta il primo.** Il primo è quello sotto cui sta l'istanza nell'albero del personaggio (`pg_abilita.parent_id` è uno solo): toglierlo avrebbe riscritto il catalogo, le richieste di evoluzione e le schermate senza nulla in cambio. Il primo genitore non si ripete nella tabella. Solo `app/abilita.py` la legge e la scrive (`genitori`, `altri_genitori`, `imposta_genitori`).
1726. **Regole verificate dal servizio**: solo una skill che ha già il primo genitore; ogni genitore è una skill del catalogo; mai sé stessa, mai un suo discendente per nessuna linea, mai il primo genitore due volte. Il database garantisce le foreign key e che genitore e figlia siano diversi.
1727. **Una sola funzione risale gli antenati, anche con più genitori**: `status.catena_di`, la stessa degli status derivati. Sale per livelli dal più vicino e conta una volta l'antenato comune. Con un genitore solo l'esito è quello di prima.
1728. **L'ultimo elemento di `abilita.catena` non è più «la radice»**: una sintesi può averne due. Chi la cercava usa `abilita.radici`.
1729. **I nodi validi (D64) comprendono le voci la cui definizione discende per un genitore in più.** Una sintesi sta sotto il primo genitore e compare anche dove è richiesto l'altro, una volta sola. Estende la scelta 1117.
1730. **Il grado complessivo si calcola per definizione**: la radice e ogni abilità che ne discende, ognuna una volta. Precisa la scelta 1112.
1731. **Nessuna rotta e nessuna schermata scrivono i genitori in più.** D99 chiede solo lo schema: `imposta_genitori` la usano i test e la userà la richiesta di sintesi. `rami` di una definizione conta i figli per ogni genitore; `genitori_ids` li elenca.

### D91–D95: insight in tutti i versi, progresso oltre X, riapprendere, insight una volta (1800–1819)

Riassunto in [D91_D95.md](archivio/D91_D95.md). Revisione `0028_insight_d91_d95.py`.

**Consegnata più in alto (D91)**

1800. **Il valore del proprio percorso sta in una funzione sola**: `progresso.punti_del_percorso(pct)` = 100 + la percentuale, in punti maturati al grado di prima. È l'ipotesi di D91 (`peso(g) × (1 + pct)`): si corregge lì e basta.
1801. **Salire è scrivere il grado consegnato allo 0% e poi avanzare** con quei punti, con la funzione unica (`pg_abilita.sale_a`). Nessuna formula nuova.
1802. **Sale l'istanza in apprendimento** (la più alta sotto X). Le altre istanze della stessa abilità non si toccano.
1803. **Il verso lo decide `pg_abilita.grado_proprio`**: sotto il grado consegnato si sale, altrimenti è l'insight di D88. Chi ha «Spada» X e «Spada» II e riceve la V ha già la X: è un insight, e va sulla II (D92).
1804. **Due colonne su `insight`**: `verso` (`ricevuto` | `percorso`) e `istanza_nata`. Senza `verso` non si può cambiare un insight con il conto giusto: i punti di una salita sono maturati al grado di prima, quelli di un insight al grado ricevuto.
1805. **Ciò che è maturato sull'istanza nata dal prestito è un percorso**: la consegna conferma l'istanza e poi vale la stessa regola. Prima la portava al grado consegnato allo 0%, e il percorso si perdeva.
1806. **Una concessione vincolata più alta non è un insight**: è un prestito (D89). D91 parla solo delle non vincolate.

**Un insight a chi ha l'abilità a X (D92)**

1807. **Una sola funzione decide dove va**: `pg_abilita.istanza_in_apprendimento(db, portatore, abilita_id, crea=True)`. Fra le istanze del personaggio, la più alta sotto X; a parità la più avanti, poi la più recente. Sostituisce le scelte 1419 e 1420. Stesso nome e stessa firma usati da D100.
1808. **La nuova istanza nasce con `riapprendi`**, accanto alla più recente: stessa madre, se è un ramo. Nessuna destinazione.
1809. **Annullato un insight scritto su un'istanza nata, l'istanza resta** al grado I e allo 0%. Non si cancella da sola: il registro degli insight sparirebbe con lei, e un percorso aperto è legittimo. «Riapprendi invece» su quell'insight lo toglie e lascia la stessa istanza.
1810. **«Riapprendi invece» è rifiutato per una salita** (409). Vedi DOMANDE_IN_SOSPESO. *Con D103 al suo posto c'è «Tieni separate» (scelte 2007–2011).*

**Il progresso oltre X (D93)**

1811. **I punti in eccesso diventano punti di grado X** (`avanzo × cambio(grado agito, X)`), poi si scrivono su chi li riceve con X come grado a cui si agisce (`pg_abilita.oltre_x`). Un blocco sull'istanza a X riduce anche l'eccesso.
1812. **`avanzo` resta nella risposta e vale sempre 0.** Dove sono finiti i punti lo dice `flusso`. Un tetto di 200 passaggi evita un ciclo senza fine; con il massimo di 10.000 punti non si raggiunge.
1813. **Cambiare i punti di un insight oltre X, 100% è rifiutato** (409 con il massimo ammesso). È un valore scelto dal Master, non una ricompensa: il resto lo dà come avanzamento.
1814. **La richiesta di specializzazione di chi riceve l'eccesso** nasce dalla rotta `avanza`, come per l'istanza indicata.

**Riapprendere (D94)**

1815. **Nessun cambiamento nel codice**: la scelta 1403 è confermata. Un test fissa il caso della decisione.

**L'insight di una vincolata, una volta sola (D95)**

1816. **Il momento è `concessioni.allinea`**, il solo punto che sa quando una concessione vincolata comincia a valere. Vale così per ogni fonte, anche per le vincolate della madre di una specializzazione acquisita da sola.
1817. **«Già dato» è la riga di `consegna`** di quel personaggio per quella concessione. Nessuna colonna nuova. Conseguenze:
   - la riga nasce la prima volta che la concessione vale, anche se non c'era un insight da dare. Vedi DOMANDE_IN_SOSPESO;
   - una non vincolata già consegnata che diventa vincolata non dà un insight: è la stessa relazione;
   - `limite_consegne` su una vincolata non ha più effetto;
   - chi aveva già la fonte prima di questa versione, senza riga, riceve l'insight al primo riallineamento: per lui la concessione vale per la prima volta.
1818. **Una riga di concessione che passa a concedere un'altra cosa riparte da zero**: il suo conto in `consegna` si cancella per tutti (`consegne.dimentica`). Vale per il limite di D90 e per «già valsa» di D95.
1819. **La revisione è la 0028 e per ora segue la 0026.** La 0027 nasce in parallelo: la catena va ricucita. *Ricucita: scelta 1950.*

### D96, D97, D98: ricarica dal primo uso, ricarica che resta, specializzazioni e usi (1900–1917)

Riassunto in [D96_D98.md](archivio/D96_D98.md). Revisione `0029`.

**La ricarica parte dal primo uso (D96)**

1900. **«Gli usi sono tutti disponibili» vuol dire «la ricarica non sta scorrendo».** Il primo uso fatto così la fa partire, intera; ogni altro uso si conta e basta. Una funzione sola (`calcolo.conta_uso`), per la scheda e per il motore. Sostituisce la scelta 1513.
1901. **`ricarica.usi` conta gli usi fatti da quando la ricarica è partita.** Stessa colonna, significato nuovo. Una riga esiste solo finché la ricarica scorre, e alla fine sparisce con il conto: gli usi tornano tutti. Il vincolo `secondi > 0 OR usi > 0` resta com'è, per non ricreare la tabella.
1902. **Un uso fatto mentre la ricarica scorre non la tocca.** Non riparte e non si allunga, nemmeno se nel frattempo la meccanica dell'abilità è cambiata.
1903. **Nessun limite alla concatenazione.** Fino a 2N − 1 usi di seguito, come dice D96. Con un uso la regola è quella di sempre.
1904. **Se gli usi per ricarica cambiano mentre scorre**, valgono quelli di adesso meno quelli già fatti. Se scendono, l'abilità resta ferma fino alla fine della ricarica e non oltre. Se salgono, l'uso in più c'è subito. Sostituisce la scelta 1514. Vedi DOMANDE_IN_SOSPESO.
1905. **Nel motore il conto vive con la ricarica.** `usi_ricarica{chiave}` si scrive a ogni uso di un'abilità che ha una ricarica, anche con un solo uso. Si toglie quando la ricarica finisce: a fine turno, o per un effetto che la accorcia.
1906. **Una ricarica in corso senza un conto vale come usi finiti; un conto senza ricarica non vale nulla.** È ciò che resta scritto da prima di D96, nel database e negli scontri salvati. Il primo uso riscrive il conto.
1907. **Gli scontri salvati non si riscrivono.** Si leggono con la regola 1906.
1908. **La revisione toglie i conti rimasti senza ricarica.** Quell'uso, fatto prima di D96, è condonato: non si sa quando è stato fatto, quindi non si può dire quanta ricarica resterebbe.
1909. **Il conto lo fa il server.** Ogni abilità con una ricarica porta `usi_per_ricarica` e `usi_disponibili`, nello scontro e nel pannello della scheda. Si calcolano sullo stato intero, status nascosti compresi. Il client li legge e non rifà il conto. `usi_fatti` resta, nel pannello.
1910. **Il registro parla degli usi solo se sono più di uno**: «uso 1 di 2, la ricarica parte», «uso 2 di 2 in questa ricarica».
1911. *(Superata da 3661, D226.)* **Nello scontro resta la scelta 1517**, con la regola nuova: la ricarica lunga entra con gli usi già fatti e chi salva lo scontro la riporta con il conto. Le ricariche a turni della scheda non entrano (scelta 1136).

**La ricarica resta al personaggio (D97)**

1912. **Resta la scelta 1518.** In `app/ricariche.py` nessuna funzione guarda se il portatore possiede l'abilità, tranne `di`, che decide solo che cosa mostrare. «Nuovo scontro» e la morte svuotano ancora le ricariche a turni (scelta 1137), anche di un'abilità persa.
1913. **Nello scontro gli usi di una ricarica lunga si leggono dalle ricariche, non dall'elenco delle abilità** (`engine.usi_lunghi`). Prima, persa l'abilità durante lo scontro, la ricarica tornava al personaggio senza i suoi usi.
1914. **La scheda del combattente non mostra la ricarica di un'abilità che non ha più.** Prima ne mostrava la chiave.

**Una specializzazione e gli usi per ricarica (D98)**

1915. **Tolti il rifiuto del servizio e il vincolo del database.** Sostituisce la scelta 1510. Una specializzazione può indicare qualunque abilità che si usa, non solo la sua: è una passiva come le altre. Restano le scelte 1511 e 1512. *Precisata dalla scelta 1957: fuori dal suo nodo tace.*
1916. **Anche una richiesta di specializzazione può portarlo.** La propone il giocatore, la decide il Master: è il «lo decide il Master» di D98. Nel contenuto della richiesta l'abilità scelta resta scritta (`modificatori.valide_per_istanza`); per la potenza no, è sempre il miracolo dell'istanza.
1917. **La revisione `0029` segue la `0026`, per ora**: le `0027` e `0028` nascono in parallelo. Ricrea `modificatore` solo se il vincolo è ancora quello di prima. Tornando indietro toglie i modificatori sugli usi delle specializzazioni e azzera il conto delle ricariche in corso, che per il programma di prima bloccano l'abilità. *Ricucita: scelta 1950.*

---

### Integrazione di D91–D98 con la fusione dei nodi (1950–1958)

Unione di D91–D95 e di D96–D98 sopra D99–D100. Riassunti in [D91_D95.md](archivio/D91_D95.md), [D96_D98.md](archivio/D96_D98.md) e [D99_D100.md](archivio/D99_D100.md).

1950. **La catena delle revisioni è 0026 → 0027 → 0028 → 0029.** Chiude le scelte 1819 e 1917. I test di ogni revisione verificano il proprio id; l'ultima è la `0029`.
1951. **`pg_abilita.istanza_in_apprendimento` è una sola: quella di D100.** La usano l'insight (D92), l'avanzamento oltre X (D93) e `oltre_x`. Rispetto a quella scritta con D91–D95:
  - la nuova istanza nasce accanto al nodo padroneggiato, non accanto all'istanza più recente;
  - chi non ha nessuna istanza sua riceve la sua istanza personale provvisoria (D81); `oltre_x` la conferma quando ci scrive un progresso;
  - per un'abilità che non matura progresso torna vuota, senza errore.
1952. **`sale_a` e `oltre_x` riallineano il nodo padroneggiato** (`riallinea`), come ogni funzione che scrive un grado. `avanza` riallinea l'istanza prima di passare l'eccesso. Completa l'elenco della scelta di D100: `dai`, `imposta`, `avanza`, `insight_su`, `sale_a`, `oltre_x`, `riporta`, `lega_concessione`, `rimuovi`.
1953. **«Oltre X» (D93) è oltre il 100% della riga indicata.** Il grado di un nodo fuso è la somma, ma ogni sua riga va da I a X. Un avanzamento dato al nodo riempie la riga del nodo; l'eccesso va all'istanza in apprendimento, o a una nuova accanto al nodo.
  - Un percorso fuso rimasto sotto il 100% non riceve l'eccesso del nodo: resta com'è. A X la percentuale non produce nulla.
  - Indicando un percorso fuso l'avanzamento si scrive sulla sua riga; oltre il suo 100% passa allo stesso modo.
1954. **Un avanzamento che attraversa più percorsi li fonde uno a uno.** Ogni istanza che arriva a X si fonde subito con il nodo; ciò che resta apre il percorso successivo accanto al nodo. I numeri di D93 non cambiano.
1955. **L'insight resta scritto sulla riga che l'ha ricevuto**, anche se quella riga si fonde. Annullato o cambiato, la riga torna al grado di prima: se scende sotto X torna in apprendimento.
1956. **Una salita (D91) incontra un nodo padroneggiato solo quando il Master cambia i punti dell'insight** dopo che un altro percorso è arrivato a X. Alla consegna non può succedere: chi ha già il nodo non è «più in basso». Il caso è coperto lo stesso.
1957. **Gli usi per ricarica dati da una specializzazione (D98) valgono solo sotto il suo nodo (D100).** È la scelta 1723, ora attiva. Precisa la scelta 1915: *Superata da D112: vale la condizione d'uso dell'abilità passiva che porta la riga (scelta 2331).*
  - valgono se l'abilità indicata è il nodo della specializzazione o un suo discendente;
  - una riga che indica un'altra abilità (la madre, un ramo fratello, un altro albero) è accettata, ma tace sempre (*corretta dalla scelta 2103: l'editor la rifiuta*);
  - la scheda lo dice: la riga porta `sotto_il_nodo`, come gli altri bonus legati al nodo.
1958. **Test adattati alla fusione, senza cambiare i numeri di una decisione**:
  - `test_d91_d95.py`: `stato` elenca le righe (i percorsi di un nodo fuso compresi); `voci` elenca le voci della scheda;
  - `test_d96_d98.py`: le due istanze a X di Dardo Arcano sono un nodo XX con due percorsi. Una terza, in apprendimento, prova che gli usi sono «per tutte le istanze»;
  - `test_d96_d98.py`: una specializzazione che indica un'abilità di un altro albero lascia quell'abilità a 1 uso (prima 3: valeva la scelta 1915 senza D100);
  - `test_d99_d100.py`: una concessione vincolata al grado X a chi ha già il nodo apre un nuovo percorso con il suo insight (D92, D95). Il livello concesso resta una riga a sé, e non si fonde.

### D101, D103: eccesso oltre X uno a uno, istanze tenute separate (2000–2013)

Riassunto in [D101_D103.md](archivio/D101_D103.md). Nessuna revisione dello schema.

**Il progresso assegnato oltre X (D101)**

2000. **Una sola funzione fa passare il progresso oltre X, e distingue i due casi dal grado**: `pg_abilita.oltre_x`. Senza `grado` è progresso assegnato dal Master, e passa uno a uno; con `grado` è un insight (D92), e resta il cambio dei pesi. Chi chiama non sceglie una formula: dice che cosa sta passando.
2001. **«Uno a uno» vuol dire «come dato a chi lo riceve»**: l'istanza che riceve l'eccesso avanza con il suo `stato_progresso`, lo stesso che userebbe se il Master le desse i punti direttamente. È ciò che rende vero «all'una o all'altra, lo stesso risultato» in ogni caso, non solo senza blocchi.
2002. **Un blocco (D89) vale su chi riceve, non due volte.** Prima l'eccesso di un'istanza a X bloccata al III veniva ridotto dal cambio del blocco e poi riconvertito. Ora i punti che l'istanza a X non usa passano com'erano, e il blocco pesa su chi li riceve come peserebbe dandoglieli: sotto il grado usabile nulla, sopra sì. Il blocco continua a rallentare il riempimento dell'istanza a X.
2003. **Il moltiplicatore dei rami di un'abilità bloccata si applica una volta sola**, all'ingresso, come prima: nodo e istanza in apprendimento sono la stessa abilità.
2004. **`flusso[].punti` sono i punti assegnati che sono passati**, non più punti di grado X. La somma di `flusso[].punti` più i punti usati dall'istanza indicata è l'avanzamento dato (per il moltiplicatore dei rami).
2005. **900 punti da I a X**: nove gradi interi. La nuova istanza arriva a X, 0% e lì si fonde con il nodo (D100). Lo verifica il test dando i punti al nodo, alla nuova istanza, e un po' all'uno e un po' all'altra.
2006. **Test di D93 riscritti con i numeri di D101** (`test_d91_d95.py`): X 90% + 30 → nuova al I, 20% (prima V, 68,5%); IX 50% + 100 → X, 50% (prima X, 68,75%); il test del blocco dice ora che pesa su chi riceve. I test dell'insight a X non sono cambiati.

**Tenere separate le istanze (D103)**

2007. **La scelta si fa sull'insight della salita, come «Riapprendi invece» di D88**: `insight.separa`, `POST /api/characters/{id}/insight/{insight_id}/separa`. La consegna arriva da sola (un titolo dato, una classe acquisita) e non può fermarsi ad aspettare una risposta: applica il predefinito, e la scelta lo sostituisce. «Se non viene fatta vale il predefinito» è vero senza un secondo meccanismo.
2008. **La scelta vale finché l'istanza è rimasta come la salita l'ha lasciata**, come ogni azione su un insight. Dopo un avanzamento o una correzione non si sa più che cosa separare: 409, e lo corregge il Master a mano.
2009. **Separare è due scritture già esistenti**: l'istanza torna al grado e alla percentuale di prima (`riporta`), e accanto nasce un'istanza al grado consegnato, 0% (`pg_abilita.ricevi_separata`, che usa `riapprendi` e scrive il grado). Stessa madre se è un ramo; non vincolata; non provvisoria.
2010. **Nessuno stato nuovo su `insight`**: fatta la scelta l'insight è `riappreso` e `nuova_istanza_id` è l'istanza consegnata. `verso` dice quale delle due scelte è stata (`ricevuto` = ha riappreso da zero, D88; `percorso` = le ha tenute separate, D103). Uno stato `separato` avrebbe chiesto di ricostruire la tabella per il CHECK: non serviva a nessuna lettura.
2011. **«Riapprendi invece» su una salita resta rifiutato** (409): un'istanza dal grado I al posto di una consegna al V non è ciò che D103 offre. Il messaggio ora dice che cosa si può scegliere. Chiude la scelta 1810.
2012. **Il Master ne ha notizia**: l'avviso della salita dice che il giocatore può tenerle separate, e la separazione apre un avviso suo («Istanze separate»). Il Master può fare la scelta al posto del giocatore (stessa rotta), e dopo corregge a mano: toglie un'istanza, ne cambia grado e percentuale.
2013. **Consegnata a X e tenuta separata, l'istanza consegnata è il nodo padroneggiato** (o si fonde con quello che c'è): è `riallinea` a deciderlo, come per ogni scrittura di un grado.

### D102, D104: occasione di una vincolata, usi calcolati sul momento (2050–2057)

Riassunto in [D102_D104.md](archivio/D102_D104.md). Nessuna revisione: lo schema non cambia. Il codice faceva già ciò che le due decisioni chiedono; sono stati aggiunti solo i test (`test_d102_d104.py`) e una nota in `ricariche.py`.

**L'occasione di una concessione vincolata (D102)**

2050. **L'occasione è la riga di `consegna` che `concessioni._prima_volta` scrive la prima volta che la concessione vale.** La scrive prima di decidere che cosa dare, quindi sempre: con l'insight, con il prestito, e anche quando non c'è nulla da dare (l'abilità non matura progresso). È la stessa riga di D95: nessuna colonna nuova per distinguere «ha dato un insight» da «ha dato un prestito».
2051. **Riprendere la fonte non guarda il grado di adesso.** `_prima_volta` salta ogni concessione già segnata senza confrontare i gradi: chi nel frattempo ha superato il grado concesso, o è sceso sotto, non riceve nulla. Vale per titoli, classi e status vincolanti allo stesso modo.
2052. **L'occasione è della concessione, non dell'abilità.** Una riga di concessione che cambia oggetto è una concessione nuova (scelta di D95, invariata), e un'altra fonte che concede la stessa abilità ha la sua occasione. D102 non lo cambia.
2053. **Imparare l'abilità mentre la fonte manca non riapre nulla.** È il caso già coperto da D95 («chi non la aveva quando la concessione è valsa la prima volta»): ora ha un test con il nome di D102.

**Gli usi disponibili sul momento (D104)**

2054. **La riga `ricarica` non ricorda gli usi per ricarica di quando è partita.** Tiene solo `secondi` e `usi` (quelli spesi). Gli usi disponibili li calcola chi legge, con `calcolo.usi_disponibili(spesi, usi di adesso, scorre)`: una funzione sola per la scheda, per l'elenco di «Usa abilità» e per il motore dello scontro. Non c'è nessun valore in cache da aggiornare.
2055. **Il conto degli spesi non si ritocca quando gli usi scendono.** Con 2 spesi e 1 uso per ricarica la riga resta a 2 e gli usi disponibili sono 0. Se lo status torna mentre la ricarica scorre, i due usi restano spesi: è «non si restituisce nulla».
2056. **`usi_fatti` nell'elenco di «Usa abilità» è «usi per ricarica meno disponibili»**, quindi non supera mai gli usi di adesso (nell'esempio dice 1 di 1, non 2 di 1). È un valore da mostrare; il conto vero è nella riga. Lasciato com'è.
2057. **Una ricarica in corso senza un conto (scritta prima di D96) vale come usi finiti**, anche se gli usi per ricarica poi salgono: non si sa quanti ne siano stati spesi (scelta di D96, invariata). Riguarda solo dati di prima di D96, che l'hosting azzera (D59).

### D105, D106: specializzazioni e passive generali (2100–2149)

Riassunto in [D105_D106.md](archivio/D105_D106.md). Revisione `0030_status_specializzazioni.py`. I numeri 2134–2149 sono liberi.

> **Tutto il blocco è superato da D112** (scelte 2100–2133). Restano scritte come storia. In breve:
> - i rifiuti di D105 (2100–2106, 2131, 2132) non ci sono più: una specializzazione concede un'abilità, e l'abilità
>   porta qualsiasi cosa (scelte 2320, 2321);
> - le righe e gli effetti «di prima» che **tacevano** (2107–2112) non esistono più come caso: la revisione 0034
>   converte ogni specializzazione di prima in un'abilità passiva con la condizione «usando l'abilità del ciclo»
>   (scelta 2339);
> - `Ctx.agisce`, `engine.tace`, `ascolta`, `portata` (2113–2118, 2121) sono sostituiti da `engine.vale` e da
>   `attivi` (scelta 2330);
> - la tabella `status_istanza_specializzazione` e il legame fra status e specializzazioni (2119, 2120, 2122, 2125,
>   2126, 2127) sono tolti dalla revisione 0034 (scelta 2340). L'effetto è scritto nello status quando nasce;
> - resta vera la 2123 (ciò che un'azione crea riapre la stessa azione), detta di nuovo nella 2336; resta vera la
>   2124 (i valori dell'azione non escono verso un client);
> - lo script degli elenchi e i nomi proposti (2128–2130) sono tolti: li sostituisce il registro della revisione 0034;
> - la 2133 è capovolta: alla chiusura di un ciclo c'è il gesto «crea e concedi» (scelta 2326).

**Che cosa può modificare una specializzazione (D105)**

2100. **L'insieme ammesso è scritto in un punto solo**: `calcolo.ammesso_su_specializzazione`. Una riga di modificatore su una specializzazione è ammessa se il bersaglio è: *Superata da D112.*
   - un valore derivato che il motore legge per chi agisce, al valore o a un parametro: `precisione`, `critico`, `moltFis`, `moltMag` (`calcolo.DERIVATE_DI_AZIONE`, invariato dalla scelta 1718);
   - la potenza del miracolo dell'istanza (`potenza`);
   - gli usi per ricarica di un'abilità (`usi_ricarica`), se l'abilità è il nodo o un suo ramo.
2101. **Tutto il resto è della scheda, ed è rifiutato**: ogni statistica, il massimo di ogni risorsa, e ogni altro valore derivato (difesa, difesa magica, blocco, iniziativa, attacchi per turno, velocità, resistenze, Bonus Fortuna, carico, Bonus EXP…). Il criterio è il codice, non un elenco di nomi: è ammesso solo ciò che `engine.stat` legge per `src` con i valori dell'azione. Vedi DOMANDE_IN_SOSPESO per i valori di confine. *Superata da D112.*
2102. **«Costi» non sono un bersaglio dei modificatori.** D105 li nomina fra ciò che un'azione legge. Oggi il costo di un'abilità sta nella sua meccanica e nessun modificatore lo cambia: non è stato aggiunto un bersaglio nuovo. Vedi DOMANDE_IN_SOSPESO. *Superata da D112.*
2103. **Gli usi per ricarica di un'abilità fuori dal nodo sono rifiutati** (la madre, un ramo fratello, un altro albero). Corregge la scelta 1957: prima erano accettati e tacevano. *Superata da D112.*
2104. **Il rifiuto è nel servizio** (`modificatori._riga`, con `nodo` = la definizione dell'istanza): vale per l'editor, per `PATCH` e per le richieste di specializzazione. Risposta 422 con il nome del bersaglio e l'alternativa (la passiva generale). Viene dopo i controlli sul bersaglio: una derivata inventata dà ancora «si sceglie dall'elenco». *Superata da D112.*
2105. **Nessun vincolo nuovo nel database.** Un CHECK avrebbe fatto fallire la revisione sui database che hanno righe di prima. Lo garantisce il servizio, che è il solo a scrivere `modificatore`. *Superata da D112.*
2106. **Un effetto «Sempre (passivo)» nella meccanica di una specializzazione è rifiutato** (`pg_abilita.aggiunta_valida`). Un effetto sempre attivo non è di nessuna azione: con D106 non scatterebbe mai. È lo stesso caso degli usi fuori dal nodo. Una variante lo può ancora avere: è l'abilità stessa. *Superata da D112.*

**Le righe di prima (D105)**

2107. **Restano nel database e tacciono sempre.** Una riga non ammessa su una specializzazione esistente non si toglie e non si converte: `modificatori._da_specializzazioni` la raccoglie con `tace` (il motivo) e `non_ammesso`, e la funzione unica la scarta. Nessun errore al caricamento. *Superata da D112.*
2108. **Si vede dove serve**: nella spiegazione del numero fra gli scartati, con il motivo; sulla specializzazione, riga per riga (`non_ammesso` = il motivo, vuoto se ammessa); nell'elenco di migrazione. *Superata da D112.*
2109. **Un solo punto dice perché una riga salvata non vale**: `modificatori.non_ammesso`. Due motivi: `calcolo.MOTIVO_NON_AMMESSO` e `calcolo.MOTIVO_FUORI_DAL_NODO`. *Superata da D112.*
2110. **Chi corregge una specializzazione di prima deve togliere le righe non ammesse**: `PATCH` valida tutte le righe mandate. Senza toccare i modificatori la specializzazione si salva com'è. *Superata da D112.*
2111. **Gli effetti «sempre» di prima tacciono**: la specializzazione li conserva e dice quanti sono (`fuori_dalle_azioni`). *Superata da D112.*
2112. **Tolto il ramo «bonus sempre attivi di una specializzazione»** (scelta 1722). Una riga di specializzazione ora è una di tre cose: legata al nodo, della potenza del suo miracolo, degli usi del suo nodo. Oppure tace. *Superata da D112.*

**Fuori dalle proprie azioni (D106)**

2113. **Chi sta agendo lo dice `Ctx.agisce`**, un blocco che si apre e si chiude. Dentro: l'azione di quel combattente (`{esclusi, istanza}`) e i suoi valori per l'azione. Fuori: nulla. Sostituisce `Ctx.esclusi`, che restava scritto fino alla fine della chiamata. *Superata da D112.*
2114. **`engine.tace` è il solo punto che decide.** Una specializzazione tace se chi la possiede non sta agendo, se agisce senza un nodo, o se il suo nodo è fra gli esclusi del paradigma. Una passiva generale (senza `particolarita_id`) non tace mai. *Superata da D112.*
2115. **Sono azioni del personaggio**: lanciare un'abilità (`cast`) e reagire con un'abilità (`react`). L'attacco base è un'azione senza nodo: nessuna specializzazione vale. *Superata da D112.*
2116. **Un'azione senza paradigma** (un'abilità del catalogo usata senza `uso`): vale solo la specializzazione dell'istanza usata. Non si sa quali altri nodi sono in uso, quindi non se ne assume nessuno. *Superata da D112.*
2117. **Un evento si serve con l'azione che era in corso quando è nato** (`Ctx.accoda`). Chi colpisce sta agendo: le passive dei suoi nodi in uso rispondono a «quando colpisce» e «quando uccide». Chi viene colpito no: rispondono le sue passive generali. *Superata da D112.*
2118. **Tacciono ora anche**: gli effetti «sempre» all'inizio dello scontro e all'ingresso di un combattente; «inizio turno» e «fine turno»; la soglia di vita. Prima valevano per ogni specializzazione. *Superata da D112.*

**Ciò che un'azione crea (D106)**

2119. **Uno status ricorda le specializzazioni dell'azione che lo ha creato**, per id: tabella `status_istanza_specializzazione` (`status_istanza_id`, `particolarita_id`), due foreign key vere, CASCADE da entrambe. Nello stato di uno scontro è `status.specializzazioni`. Solo `app/status_istanze.py` la legge e la scrive. *Superata da D112.*
2120. **Porta tutte le specializzazioni in effetto in quell'azione**: quelle del nodo scelto e dei suoi antenati, non quelle escluse. Riapplicato da un'altra azione, lo status porta anche le sue (unione). *Superata da D112.*
2121. **Finché lo status è addosso a chi possiede la specializzazione, i suoi effetti a evento valgono** (`engine.portata`, `engine.ascolta`): quando è colpito, a inizio e fine turno, sotto una soglia di vita, quando colpisce o uccide, alla morte. Non valgono ciò che modifica un'altra azione: rider, potenziamenti del grado, «dopo un'abilità», bonus alla scheda. Quelli restano legati al nodo in uso. *Superata da D112.*
2122. **Su un altro portatore il legame si scrive, ma non agisce.** Uno Scudo lanciato su un alleato ricorda la specializzazione; l'alleato colpito non riflette. Che cosa debba succedere è una regola: vedi DOMANDE_IN_SOSPESO. *Superata da D112.*
2123. **Anche ciò che non è uno status è «ciò che l'azione crea»**: un effetto mantenuto, una canalizzazione, una bomba, una trappola. Tengono l'uso dell'azione (`uso_di`: esclusi e valori) e quando scattano riaprono `Ctx.agisce`. Un effetto mantenuto tiene sveglia la specializzazione finché dura. Corregge la scelta 1721. *Resta vera con D112, detta di nuovo nella scelta 2336; non c'è più `Ctx.agisce`, l'uso tiene `attivi`.*
2124. **I valori dell'azione non escono mai verso un client**: `engine.senza_valori` li toglie dalle finestre in attesa e dagli effetti mantenuti. *Resta vera con D112.*
2125. **Uno status rubato non porta le specializzazioni** di chi lo aveva lanciato. Uno status che nasce per soglia da un altro (tre Gelo → Congelato) porta quelle dell'azione che ha fatto scattare la soglia. *Superata da D112.*

**La revisione 0030 e gli elenchi**

2126. **`0030` segue `0029`** (nata come `0032` in parallelo, rinumerata all'unione). Crea solo la tabella, vuota. Tornando indietro la tabella sparisce e i legami si perdono; gli status restano. *Superata da D112.*
2127. **Nulla da trasformare.** Gli status esistenti ricordano l'istanza dell'abilità (`origine_pg_abilita_id`), non le specializzazioni: non si ricostruisce. *Superata da D112.*
2128. **Gli elenchi di migrazione sono uno script di sola lettura**: `python -m scripts.d105_d106 --db <copia>`. `--db` è obbligatorio e un file SQLite si apre in sola lettura (`mode=ro`). Usa le stesse funzioni dell'app per dire che cosa non è ammesso. *Superata da D112.*
2129. **Il nome proposto per la passiva generale** è «Maestria di ‹abilità›», con il numero del ciclo dal secondo in poi e il nome del personaggio se il nome c'è già. È un valore di seed (D26): l'autore lo rivede. *Superata da D112.*
2130. **La forma proposta per un effetto fuori dalle azioni**: «passiva generale» se è «sempre» o sull'attacco base; «effetto dello status creato dall'abilità» se l'abilità del nodo lascia qualcosa che dura (uno status, un effetto mantenuto); altrimenti «passiva generale», perché così com'è non scatterebbe mai. *Superata da D112.*

**L'editor**

2131. **Il server dice all'editor che cosa proporre**: `GET /api/catalogo/modificatori` ha `specializzazione` (`bersagli`, `derivate`) e, per ogni abilità, `antenati`. Il frontend non ripete la regola: filtra. *Superata da D112.*
2132. **L'editor di una specializzazione non propone** statistiche, massimi, le derivate della scheda, le abilità fuori dal nodo, l'evento «Sempre». Una riga di prima resta visibile con la sua scelta, e l'errore sotto l'editor dice di toglierla. *Superata da D112.*
2133. **La passiva generale non ha una schermata nuova.** È un'abilità passiva del catalogo: si crea in Mondo → Abilità e si dà al personaggio come ogni altra, o la concede una fonte (D82). Non è stato aggiunto il gesto «crea la passiva e assegnala» dalla chiusura del ciclo. *Superata da D112.*

### D107: contrazione dei dati scritti prima del catalogo (2200–2249)

Riassunto in [D107.md](archivio/D107.md).

**La revisione 0031**

2200. **Una revisione sola, solo contrazione**: `0031_contrazione_dati_vecchi.py`, dopo `0030`. Toglie `characters.classe`, `stats`, `resources`, `titles`, `skills`, `active_skills`, `talents`, `npcs.race`, e la chiave `razza` da `characters.profile`. Nessuna tabella nuova.
2201. **Le colonne si tolgono ricostruendo la tabella** (batch di Alembic, tabella riflessa), come le revisioni `0020` e `0026`. Indici, foreign key e il blocco ottimistico (`version`) restano.
2202. **Idempotente per presenza**: toglie solo le colonne che ci sono, e la chiave `razza` solo dai profili che la hanno. Rieseguita non fa nulla.
2203. **Tornando indietro le colonne tornano vuote, con i vincoli di prima**: NOT NULL e nessun valore predefinito nel database. Il predefinito (`[]`, `{}`, testo vuoto) serve solo a riempire le righe esistenti e si toglie subito dopo. `profile.razza` non torna.
2204. **La revisione scrive nel registro quante righe avevano un valore** in ogni colonna tolta, e quanti profili avevano una razza scritta. Nessun dato viene copiato altrove: la copia è quella automatica del database (`…-pre-0031.db`).
2205. **`pg_statistica.titoli` resta.** È il numero che la colonna «Titoli» aveva prima del passo 9 (`titoli_vecchi` nel programma). D107 non la nomina: non è stata toccata. Vedi DA_RIVEDERE. *Superata dalla scelta 2225: tolta con la revisione 0035.*

**Le API**

2206. **Un `PATCH` con un campo tolto riceve 422 con un messaggio suo**, non il generico «campo non ammesso»: «Il campo «titles» non esiste più: i titoli si danno e si tolgono dal catalogo (Titoli, sulla scheda)». Vale per `titles`, `talents`, `skills`, `active_skills`, `classe`, anche dentro `rimossi`, e per `profile.razza`. L'elenco è `schemas.CAMPI_TOLTI`.
2207. **Il 422 vale per chiunque.** Prima un giocatore riceveva 403 («solo il Master») per questi campi. Ora il campo non esiste per nessuno: il controllo viene prima di quello sui campi del Master.
2208. **`profile.razza` è rifiutata anche vuota.** Prima era accettata se uguale a quella salvata, perché la scheda rimandava il profilo intero. Ora il profilo non ha quella chiave.
2209. **Le risposte non hanno più** `titles`, `skills`, `active_skills`, `talents`, `classe_vecchia` (scheda e riepilogo), `profile.razza`, `race_vecchia` (PNG). `classe` e `race` restano: sono i nomi letti dal catalogo, vuoti finché il Master non assegna.
2210. **`stats` e `resources` restano nelle API** come prima: erano già lette da `pg_statistica` e `pg_risorsa`. Sono sparite solo le colonne.
2211. **Tolto dal `PATCH` il controllo delle meccaniche sul catalogo** (codici delle risorse, tipi di danno, nomi di status liberi). Guardava solo `active_skills`, `skills`, `talents`, `titles`. Per le abilità del catalogo lo fanno già le loro rotte.
2212. **Tolti da `rules.sheet_errors`** i controlli su Gradi e cicli delle skill e sulla rarità dei talenti scritti. Restano quelli su oggetti, skill dei famigli, quest e reputazione.

**Il diario**

2213. **Il tipo dell'allegato di un'abilità resta `skill`**, per non cambiare gli allegati salvati. A schermo si chiama «Abilità».
2214. **Un'abilità si allega con l'id della sua istanza** (`pg_abilita`): è la voce che il personaggio vede nella tab «Abilità». Il dettaglio è «tipo · Grado a cui la usa (`grado_abilita`) · descrizione». Un titolo si allega con l'id del titolo, come un talento con l'id del talento.
2215. **Si propongono tutte le abilità che il personaggio conosce**, anche quelle concesse da una fonte: comprese le passive dei bonus dei titoli (D82), che hanno il nome del titolo. Nessun filtro per tipo: sarebbe stata una regola in più.
2216. **Un allegato già salvato resta com'era quando la pagina si modifica** (`journal._attachments`, `gia`). Se un titolo, un'abilità o un talento rimandato con lo stesso tipo e riferimento non si trova più fra ciò che il personaggio possiede, si tiene la fotografia salvata. Vale per gli allegati scritti per nome prima di D107 e per ciò che il personaggio ha perso. Aggiungerne uno nuovo che non si possiede resta 422. Prima, modificare una pagina con un talento tolto dava 422.

**La Forgia, i dati di esempio, le schermate**

2217. **`skills` e `active_skills` tolti dal contesto dei wizard senza sostituirli**: nessun wizard li leggeva. `PG_FIELDS` della rotta ora è `stats` e `inventory`: `titles` era la colonna vecchia e nessun `apply` la scriveva più.
2218. **I dati di esempio non hanno più skill, skill attive e talenti scritti.** Non sono stati ricreati nel catalogo: il catalogo delle abilità e dei talenti lo costruisce l'autore (D59). I titoli dell'esempio nascono nel catalogo come prima; la chiave `titles` del seed è solo l'elenco da cui nascono.
2219. **I promemoria di ricarica scritti a mano nell'esempio di Kelvin restano** («Comando: Battaglia», «Comando: Sottomissione»): sono testo in `combat.cooldowns`, non riferimenti a un'abilità.
2220. **`SheetLists.tsx` è stato eliminato**: serviva solo alle tab vecchie e agli elenchi «scritti prima». Con lui i tipi `Title`, `Skill`, `ActiveSkill`, `Talent`, il campo «Meccanica» dell'editor delle liste e la modifica di una parte di lista (`ListSubset`).
2221. **Senza classe la scheda dice «Senza classe»**; senza razza non mostra nulla. Nell'elenco del Master: «senza classe». Per un PNG senza razza: «—».
2222. **La modalità dimostrativa del frontend tiene la classe come testo**, come prima: non ha il catalogo delle classi. Ha perso titoli, skill e talenti scritti.

**I test**

2223. **I test delle revisioni vecchie che rileggevano le colonne tolte** ora guardano solo le tabelle nuove: dopo `0031` «la colonna vecchia è rimasta com'era» non si può più provare, perché la colonna non c'è.
2224. **Un test prova che nessun modulo dell'app nomina più i dati di prima** (`test_d107.py`, per testo): `stats_vecchie`, `classe_vecchia`, `race_vecchia`, `c.skills`…

**Aggiunta: il numero «Titoli» scritto a mano (revisione 0035)**

2225. **`pg_statistica.titoli` è tolta.** Era il numero che la colonna «Titoli» aveva prima del passo 9 (`titoli_vecchi` nel programma). Il programma la leggeva soltanto, per mostrarla in grigio; nessun calcolo la sommava e nessuno la scriveva. È un dato scritto prima del catalogo: per D107 si butta. Sostituisce le scelte 711 e 2205.
2226. **Revisione `0035_contrazione_titoli_scritti.py`, dopo `0034`.** Solo contrazione, come la `0031`: ricostruisce la tabella (batch di Alembic, tabella riflessa), è idempotente per presenza, non importa l'app, non ha SQL testuale. Scrive nel registro quante righe avevano un numero diverso da zero. Tornando indietro la colonna torna a 0 su ogni riga, NOT NULL con predefinito 0 come prima: i numeri non tornano.
2227. **`titoli_vecchi` è sparito da ogni punto**: modello, `statistiche.righe`, le righe della scheda nelle risposte, `StatRowEdit`, `IGNORATE` del `PATCH`; nel frontend il tipo, la riga grigia nella spiegazione di una statistica e «Titoli (prima)» nell'editor. Una riga di statistica inviata con `titoli_vecchi` riceve 422 (il campo non esiste), come gli altri campi tolti da D107. La scheda non lo manda: lo toglieva già prima di salvare.
2228. **Sulla copia dei dati veri la colonna non era vuota**: 21 righe su 41, di 4 personaggi su 8, avevano un numero (somma 3223). Non contavano nel totale dal passo 9. Restano leggibili solo nella copia del database fatta prima della migrazione. Vedi DA_RIVEDERE, «D112».

### D112: ogni variazione è un'abilità concessa da una fonte (2300–2419)

Piano in [PIANO_D112.md](archivio/PIANO_D112.md). Cinque pacchetti, ognuno con il suo file: [D112_A.md](archivio/D112_A.md) (fondamenta), [D112_B.md](archivio/D112_B.md) (la specializzazione come fonte e il motore), [D112_C.md](archivio/D112_C.md) (lo status come fonte), [D112_D.md](archivio/D112_D.md) (interfaccia e parole), [D112_E.md](archivio/D112_E.md) (i comportamenti da ogni fonte, **in scrittura**). Revisioni `0032` (A), `0033` (C), `0034` (B). I numeri 2344–2359 e 2387–2389 sono liberi.

In breve:
- una **specializzazione** indica un'abilità del catalogo e la concede; non ha effetti né modificatori suoi;
- uno **status** concede, vincolate, le abilità passive che portano i suoi comportamenti e i suoi numeri; *Superato da D113: lo status agisce in proprio e può anche concedere abilità (blocco «D113–D122»).*
- **quando un'abilità passiva vale** lo dice la sua condizione d'uso (`abilita.vale_usando_id`): «usando l'abilità X o un suo discendente». Vuota = sempre;
- due bersagli nuovi dei modificatori: `costo` e `intensita_status`;
- superate: le scelte 1119, 1503, 1510, 1716–1724, 1957 e il blocco 2100–2133 (segnate una per una).

Qui sotto le scelte sono in forma breve, con gli stessi numeri dei file dei pacchetti: il testo completo è lì.

**Pacchetto A — fondamenta: schema e condizione d'uso (2300–2319)**

2300. **La `0032` segue la `0031`.** Solo aggiunte. Non legge e non tocca `characters` e `npcs`.
2301. **La condizione d'uso è di ogni abilità passiva**, non di chi la concede. Vale per tutta l'abilità: ogni suo effetto e ogni sua riga di modificatore.
2302. **Il database garantisce due regole** (`ck_abilita_vale_usando`): solo su una passiva, mai verso sé stessa. Che l'abilità indicata esista lo garantisce la foreign key.
2303. **La condizione non indica un'altra abilità passiva**: una passiva non si usa. Lo rifiuta il servizio. Skill, incantesimi, miracoli e attive sono ammessi, anche archiviati.
2304. **Nessuna regola di cancellazione** su `vale_usando_id` e `particolarita.abilita_id`: un'abilità del catalogo si archivia, non si cancella.
2305. **Un solo punto decide se una riga vale**: `calcolo.nel_contesto`. Se l'abilità della condizione non è fra quelle in uso la riga tace, con il motivo «vale solo usando «X» o un suo discendente».
2306. **«Discendente» si legge dagli antenati dell'azione**: in uso sono le abilità usate con tutti i loro antenati (`attivi`). «Usando Spada» è vera usando Spada, Iaido o Scherma; «usando Iaido» è falsa usando Scherma.
2307. **Il test del «ramo fratello» è scritto con due condizioni**: il piano diceva che con Scherma in uso «usando Spada» tace, ma Scherma discende da Spada. Vale D112.
2308. **I valori di chi agisce si ricalcolano** anche per una riga con una condizione d'uso vera (`routers/scontri.uso_azione`).
2309. **Il bersaglio `costo`**: `risorsa_id` facoltativo (vuoto = ogni costo dell'azione). `calcolo.costo` applica D17 e ferma il risultato a zero.
2310. **Il bersaglio `intensita_status`**: colonna nuova `modificatore.status_id`, obbligatoria per questo bersaglio e vietata per gli altri. Vale anche per gli status che ne derivano.
2311. **I due bersagli stanno su ciò che porta modificatori**, come gli altri.
2312. **In `modificatori.py`** `status_id` è aggiunto in scrittura, lettura, nomi e testo. Nessun comportamento di prima cambia.
2313. **`in_azione` nel vocabolario dei modificatori**: i bersagli e le derivate che un'azione legge per chi agisce. Serve all'avviso dell'editor: nulla è rifiutato.
2314. **`pg_abilita` e `particolarita` si indicano a vicenda** (`use_alter` nel modello; l'avviso di SQLAlchemy sull'ordine è spento in `migrations/runner.py`).
2315. **Un'istanza ha al più una fonte che la tiene in vita** (`ck_pg_abilita_una_fonte`): `concessione_id` e `particolarita_id` mai insieme.
2316. **Gli id non si riusano**: la `0032` ricostruisce tre tabelle e riporta i contatori degli id al valore di prima.
2317. **Tornando indietro dalla `0032`** si perdono le righe con i due bersagli nuovi e le condizioni d'uso (quelle passive valgono sempre). Il registro dice quante.
2318. **Un test confronta tutto lo schema**, tabella per tabella, fra un database nato dalle revisioni e uno nato dai modelli: colonne, foreign key, indici, CHECK, unicità (`test_d112_a.py`).
2319. **I test che fissavano lo schema seguono le aggiunte**, senza cambiare ciò che provano.

**Pacchetto B — la specializzazione come fonte, e il motore (2320–2343)**

2320. **La specializzazione è una riga con un riferimento**: `particolarita.abilita_id`. La sua `mech` è sempre vuota. `ck_particolarita_abilita`: una specializzazione ha sempre l'abilità, una variante mai.
2321. **Che cosa si può concedere**: un'abilità passiva o attiva del catalogo, non archiviata. È il solo controllo. Resta D69, che vale per ogni fonte: il tetto di critico e blocco lo cambia solo ciò che concede un talento. *Superata da D116 (scelte 2533, 2534): nessun controllo sul tipo di fonte del tetto; l'abilità vale chiunque la conceda, e l'editor avvisa (2535).*
2322. **Due fonti, la stessa abilità: la regola delle concessioni.** Nessun rifiuto. Di una passiva o di un'attiva il personaggio ha una sola istanza. Se la ha già, la specializzazione nasce e il ciclo si chiude senza una seconda istanza. Finita la fonte che la teneva, l'istanza passa a un'altra fonte che la concede ancora; sparisce quando non la concede più nessuno.
2323. **Un solo punto crea le istanze concesse da una specializzazione**: `pg_abilita.allinea_specializzazioni`, idempotente.
2324. **Un'istanza concessa da una specializzazione non si toglie a mano**: si perde togliendo la specializzazione.
2325. **Non si fonde** (D100): è di un'abilità passiva o attiva, che non ha gradi né cicli.
2326. **«Crea e concedi» usa il corpo del catalogo** (`nuova` = il corpo di `POST /api/abilita`), in una sola transazione: se la specializzazione non può nascere, l'abilità non resta nel catalogo.
2327. **«Vale usando» non è della specializzazione.** Il server accetta qualsiasi valore, anche vuoto. Proporre l'abilità del ciclo è un aiuto dell'interfaccia.
2328. **Una specializzazione non si corregge**: si corregge l'abilità nel catalogo, oppure si toglie la specializzazione. `PATCH` resta per le varianti.
2329. **Una richiesta scritta prima di D112** (con `mech` e `modificatori`) si legge come «da definire».
2330. **`engine.vale` è il solo punto che decide** nel motore. L'azione porta `attivi`: l'abilità usata, i nodi del paradigma e i loro antenati. L'attacco base e le abilità delle creature non mettono in uso nulla. La regola è la stessa della scheda (`calcolo.condizione_vera`).
2331. **Usi per ricarica e potenza si leggono «usando quell'abilità»**: contano le righe la cui condizione è vera con l'abilità e i suoi antenati. I nodi di sfera scelti al lancio non si aggiungono.
2332. **Le righe di costo e intensità viaggiano con la passiva** verso il motore. Quelle di un'abilità avuta per uno status si leggono dallo stato, dal vivo: così non contano due volte.
2333. **Il costo** non scende mai sotto zero. Vale per i costi in una risorsa, al lancio e a turno; stack e cariche non cambiano.
2334. **L'intensità di uno status** cambia solo se chi lo causa sta compiendo un'azione. Applicato dal Master o da uno scatto non cambia. Il numero resta scritto sull'istanza.
2335. **Gli effetti «al lancio» di una passiva che vale si aggiungono all'azione**, sugli stessi bersagli e con lo stesso tiro. Anche per una passiva senza condizione d'uso: si aggiungono a ogni azione, attacco base compreso. Domanda in DOMANDE_IN_SOSPESO. *La domanda ha risposta in D115: vale per ogni azione, con un avviso nell'editor (scelta 2573).*
2336. **Ciò che un'azione crea riapre la stessa azione** (effetto mantenuto, canalizzazione, bomba, trappola). Uno status non tiene sveglia nessuna passiva fuori dalle azioni.
2337. **Gli scontri salvati prima di D112 si caricano senza errori**: `esclusi`, le voci `spec:` e `specializzazioni` su uno status si ignorano.
2338. **La `0034` segue la `0033`** (nata dopo la `0032`, ricucita all'unione).
2339. **La conversione.** Ogni specializzazione di prima diventa una passiva «‹Abilità›: maestria del ciclo ‹n›», con la meccanica e le righe di prima e la condizione «usando ‹l'abilità›». Il registro segna «DA RIVEDERE» quelle con bonus a statistiche, massimi o difese o con effetti «sempre»: con la condizione d'uso non agiscono.
2340. **Che cosa la `0034` toglie**: `modificatore.particolarita_id` con i suoi vincoli (`voce_id` diventa obbligatorio) e la tabella `status_istanza_specializzazione`. Tornando indietro tornano, vuote.
2341. **La provenienza** dice anche l'abilità avuta da una specializzazione: `fonte_tipo: "specializzazione"`, `fonte_id` vuoto.
2342. **Fuori dall'elenco dei file del pacchetto**: `calcolo.spiega` porta `condizione`; `modificatori.valide_per_nuova`; gli aiuti di due file di test.
2343. **Tornare indietro oltre la `0032` e poi avanti** dà alle specializzazioni un'abilità nuova, vuota. Succede solo nei test.

**Pacchetto C — lo status come fonte (2360–2386)**

*Superato in gran parte da D113: la `0036` (pacchetto A) rimette sugli status comportamenti e righe e toglie le passive e le concessioni della `0033`. Le scelte cambiate sono segnate una per una.*

2360. **La `0033` segue la `0032`.** Solo dati, più una colonna tolta (`status.mech`). *I dati che la `0033` ha spostato tornano sugli status con la `0036` (D113, scelte 2500–2508).*
2361. **Quali flag restano sullo status** (`status.FLAG_PROPRI`): `si_rompe_colpito`, `si_rompe_agisce`, `invisibilita`, `valore_negativo`, `termina_con_scontro`, `persiste_alla_morte`, `malus_morte`, `bonus_morte`, `rimosso_dal_riposo`, `avvisa_scadenza`. Gli altri 27 sono comportamenti e stanno sulle passive. *Superata da D113 (pacchetto A, scelta 2501): ogni flag di `status.FLAG_STATUS`, comportamenti compresi, sta di nuovo sullo status; `FLAG_PROPRI` è tolto.*
2362. **Una passiva per comportamento**: la più vecchia passiva non archiviata con quel flag. Il programma la cerca dal flag, mai dal nome. *Superata da D113 (scelte 2501, 2505): la `0036` toglie queste passive, riconosciute dalla forma.*
2363. **I nomi** sono quelli del piano. Se il nome c'è già nasce con « (passiva)» in coda: nei dati di partenza succede una volta, «Furto di vita (passiva)». *Superata da D113: quelle passive non esistono più (scelta 2501).*
2364. **Le tre passive dei modificatori**: «Corpo provato dalla morte» (lo status con `malus_morte`), «Esperienza della rinascita» (`bonus_morte`), «Tutto sul piatto» (lo status «All In»). Ogni altro status con righe proprie: «Effetto di ‹nome›». *Superata da D113: la `0036` riporta le righe sugli status e toglie le tre passive (scelta 2501); la `0039` riconosce «All In» dalla struttura, non dal nome (scelta 2576).*
2365. **`modificatore.fonte` sulle righe spostate diventa `passiva`.** Se la riga conta come attiva o passiva lo decide da dove il portatore ha l'abilità (2370). *Superata da D113 §2: la colonna `modificatore.fonte` non c'è più (`0037`, scelte 2520–2523); in corso o permanente lo decide chi porta la riga.*
2366. **La revisione non crea le istanze per chi ha già uno status addosso**: i numeri non ne hanno bisogno. Nei dati veri non c'è nessuno status addosso. *Superata da D113: non ci sono istanze da creare, lo status porta da sé ciò che fa (pacchetto A).*
2367. **Tornando indietro dalla `0033`** comportamenti e modificatori tornano sugli status. Passive e concessioni restano nel catalogo. *Vale ancora per la `0033`. Oggi è la `0036` a riportare tutto sugli status (scelta 2501), e la sua discesa rifà la `0033` (scelta 2508).*
2368. **`status.definizioni` ricompone** flag e righe dalle passive concesse in modo vincolato, proprie ed ereditate. Una concessione non vincolata non conta. *Superata da D113 (pacchetto A): `status.definizioni` non ricompone più nulla; legge flag e righe dello status, propri ed ereditati.*
2369. **Per i numeri vale la definizione, non l'istanza dell'abilità**: così una creatura, che non ha abilità del catalogo, e un personaggio leggono le stesse righe. *Superata da D113 (pacchetto A): il salto è tolto; una passiva concessa da uno status conta come ogni altra, effetto permanente, e non scala con gli stack (scelta 2512).*
2370. **Attivo o passivo (D17)**: una riga avuta per uno status addosso è `attiva`, attivata quando lo status è stato applicato. Domanda in DOMANDE_IN_SOSPESO. *Superata da D113 §2 (scelta 2520): una riga di uno status è un effetto in corso, una riga di un'abilità passiva un effetto permanente, chiunque la conceda. La domanda è chiusa.*
2371. **Il nome nella spiegazione** è quello dell'abilità; sotto, lo status con gli stack («da Debolezza post-mortem ×2»). Con uno status nascosto (D53) il giocatore non legge né l'uno né l'altro. *Superata da D113 (scelta 2518): le righe sono dello status, senza un'abilità in mezzo; con uno status nascosto portano solo `nascosto`.*
2372. **Lo status «Modifica»** legge ancora bersaglio e valore dall'istanza; nella spiegazione porta il nome della passiva «Statistica modificata». *Superata da D113 (pacchetto A): «Modifica» si riconosce dal flag `stat_mod` della definizione; la passiva «Statistica modificata» concessa dallo status non c'è più.*
2373. **Una passiva con una condizione d'uso concessa da uno status**: sulla scheda vale durante l'azione giusta; verso il motore le sue righe non viaggiano. Limite noto, da chiudere con il pacchetto E. *Superata da D113 (pacchetto A, scelta 2513): una passiva concessa da uno status è un'abilità come le altre e arriva al motore con `uso.per_motore`.*
2374. **Una riga senza valore su una passiva** è accettata: vale l'intensità di chi concede (l'istanza dello status, o `parametri.valore` della concessione). Senza un'intensità tace, e la spiegazione dice «manca l'intensità».
2375. **`parametri.valore` sulla concessione di un'abilità**: un numero, accanto a `grado`.
2376. **`imposta_di_voce` rifiuta uno status**, con il messaggio delle altre fonti (D82). *Superata da D113 (pacchetto A): `imposta_di_voce` accetta le righe di uno status; `/api/status` le scrive in `modificatori`.*
2377. **I due gesti rapidi** degli status (`comportamenti`, `bonus`) aggiungono concessioni e non tolgono mai. *Superata da D113 (scelta 2514): `comportamenti` e `bonus` su uno status rispondono 422 a tutti (D118).*
2378. **Un comportamento scritto in `flags` è rifiutato**, non tradotto in silenzio. *Superata da D113 (pacchetto A): `flags` accetta ogni flag di `FLAG_STATUS`, comportamenti compresi.*
2379. **Il bonus di uno status nasce vincolato.** *Superata da D113 (scelta 2515): ogni concessione nasce non vincolata se non è detto altrimenti, anche da uno status (D82).*
2380. **D53 e l'abilità concessa**: una passiva avuta per uno status nascosto non compare nella scheda del giocatore. Per un'attiva o una skill resta com'era. *Corretta da D113 (scelta 2513): un'abilità avuta per uno status nascosto si vede, passiva o attiva, senza il nome dello status.*
2381. **Stessa passiva da uno status e posseduta di suo**: contano entrambe. Domanda in DOMANDE_IN_SOSPESO.
2382. **Il seed** scrive lo stesso catalogo della revisione. Un test li confronta.
2383. **`Status.mech` tolta dal modello.**
2384. **`flags[].modificatore` in `/api/status`**: vero = è un comportamento; falso = è un flag dello status. *Rivista da D113 (pacchetto A): resta, per raggruppare i flag nell'editor; ma ogni flag, comportamento compreso, si scrive sullo status.*
2385. **`status` nel vocabolario dei modificatori**, per il bersaglio `intensita_status`.
2386. **I test che fissavano il catalogo** sono aggiornati dove leggevano righe o comportamenti sullo status.

**Pacchetto D — interfaccia e parole (2390–2399)**

2390. **«Vale usando» è un campo del modulo dell'abilità.** Da Mondo → Abilità parte vuoto; dalla chiusura di un ciclo parte sull'abilità del ciclo. Si cambia e si toglie.
2391. **Una sola forma per «scegli o crea l'abilità concessa»**, usata dalla scheda e dalla richiesta di specializzazione.
2392. **Una specializzazione non si riscrive: si toglie.** La matita resta per le varianti.
2393. **La provenienza sulla scheda** («dalla specializzazione di Dardo Arcano, ciclo 1») si ricava dai due id.
2394. **Un solo editor dei modificatori**, senza limiti per chi concede. L'editor delle concessioni ha il campo «intensità» anche per un'abilità passiva. *Corretta da D113 (scelta 2516): l'editor delle concessioni non ha più la proprietà `status`; il campo «intensità» c'è per ogni fonte.*
2395. **I due bersagli nuovi nell'editor**: «Costo dell'azione» (risorsa facoltativa) e «Intensità di uno status applicato» (status obbligatorio).
2396. **Gli avvisi non bloccano**: una riga con condizione d'uso su un valore che nessuna azione legge; l'effetto «quando vieni colpito» con una condizione d'uso. Si salva lo stesso.
2397. **Lo status nell'editor**: si scrivono le concessioni e i flag «quando finisce e altre regole»; comportamenti e numeri si leggono soltanto, ricomposti dal server. *Superata da D113 (pacchetto A, §4.5 del piano): comportamenti e righe dello status si scrivono di nuovo nel suo editor; le concessioni restano per ciò che lo status concede.*
2398. **L'interfaccia non afferma ciò che non sa**: senza `vale_usando` non scrive «vale sempre».
2399. **Il test sulle parole guarda i sorgenti del frontend**, commenti compresi.

**Pacchetto E — i comportamenti da ogni fonte (2400–2419)**

Dettagli in [D112_E.md](archivio/D112_E.md). Il motore legge i comportamenti da ogni abilità passiva posseduta, qualunque fonte la conceda (piano §10), rispettando la condizione d'uso e senza contare due volte ciò che arriva da uno status. Chiude i limiti della scelta 2373 e del punto 8 di §4.3 del piano. Nessuna revisione.

2400. **La via scelta: l'abilità passiva porta i suoi comportamenti, e `statuses`/`has` li leggono.**
2401. **La forma di ciò che `statuses` restituisce per una passiva.**
2402. **L'intensità di un comportamento di una passiva.**
2403. **Niente doppio conteggio: l'istanza avuta per uno status non porta comportamenti.** *Superata da D113 (pacchetto A): `uso._per_uno_status` è tolta; una passiva concessa da uno status porta i suoi comportamenti come ogni altra, e lo status porta i suoi.*
2404. **Due fonti diverse non sono un doppio conteggio.**
2405. **La condizione d'uso di un comportamento dato da uno status sta sull'istanza.** *Superata da D113 (scelta 2510): un comportamento proprio di uno status non ha condizione d'uso.*
2406. **Come `statuses` sa che cosa il combattente sta usando.**
2407. **Fuori dalle proprie azioni la condizione d'uso è falsa, anche per un comportamento.**
2408. **Le righe con una condizione d'uso di uno status viaggiano nella tabella del motore.** *Superata da D113 (scelta 2510): la tabella del motore non porta più condizioni sulle righe degli status.*
2409. **Nessun doppio conteggio fra scheda e motore per quelle righe.**
2410. **Lo status «Modifica» con una condizione d'uso.** *Superata da D113 (scelte 2510, 2561): niente condizione d'uso sullo status; `porta` legge solo vero o falso.*
2411. **Ciò che un comportamento consuma resta scritto sul combattente.** *Superata da D119 (PIANO_D113 §13.1, scelte 2564–2566): consumare lo scudo o il salvavita di una passiva è un uso, che la fa ricaricare come dice la sua meccanica; senza ricarica torna intero subito dopo.*
2412. **Danno e cura a turno di una passiva.**
2413. **Comportamenti che chiedono un dato dell'istanza.** *Superata da D121 (scelte 2610–2619): il dato sta sull'abilità, per id, è una lista ed è obbligatorio; senza il dato il comportamento non agisce (2614).*
2414. **`mod` di un'istanza già nello stato di uno scontro aperto non si ricompone.**

2415–2419 sono liberi.

**Unione**

- La catena delle revisioni è `0031` → `0032` → `0033` → `0034` → `0035`.
- **Il test sulle parole c'è anche per il backend**: `tests/test_d112_parole.py` cerca in tutta `backend/app` (codice, messaggi, documentazione nel codice), senza escludere nessun file, con la stessa regola del frontend (scelta 2399).
- L'aggiunta a D107 (la colonna `pg_statistica.titoli`, revisione `0035`) è nelle scelte 2225–2228.

### D113–D122 (2500–2649)

Piano in [PIANO_D113.md](archivio/PIANO_D113.md). Quattro pacchetti per D113–D119, ognuno con il suo file: [D113_A.md](archivio/D113_A.md) (lo status agisce in proprio), [D113_B.md](archivio/D113_B.md) (effetti in corso e permanenti, contributo di una statistica, tetto), [D113_C.md](archivio/D113_C.md) (anatomia di una fonte), [D113_D.md](archivio/D113_D.md) (Fortuna nei tiri, ricariche delle passive, «alla scadenza applica», Re dei Giochi); più [D120_D122.md](archivio/D120_D122.md) (effetto aggiunto, dato di un comportamento, regola di ramo). Revisioni `0036` (A), `0037` (B), `0038` (C), `0039` (D, fase 2), `0040` (D120), `0041` (D121), `0042` (D122). I numeri 2580–2599, 2607–2609 e 2635–2649 sono liberi.

In breve:
- uno **status** agisce in proprio: comportamenti e righe di modificatore stanno sullo status. Può anche concedere abilità, con le regole di ogni concessione;
- **effetto in corso** (una riga di uno status) ed **effetto permanente** (una riga di un'abilità passiva o della lista di una fonte) prendono il posto di «attiva» e «passiva». Lo decide chi porta la riga: la colonna `modificatore.fonte` sparisce;
- un bersaglio nuovo, il **contributo di una statistica** (`fattore`, `divisore`): vale in ogni formula che legge quella statistica. L'Evasione ha due termini;
- titolo, talento, classe e razza hanno la loro lista **«Statistiche che dà»** (`fonte_statistica`, più `dono_statistica` per i bonus non vincolati consegnati);
- il **Bonus Fortuna entra nei tiri** di chi agisce; **scudo e salvavita di una passiva** si ricaricano come dice la sua meccanica; ogni status può avere un **«alla scadenza applica»**; Re dei Giochi, All In e Sfortuna come in D113 §4;
- **il tetto non guarda la fonte** (D116): l'editor avvisa, non blocca;
- l'**effetto aggiunto** sull'istanza di uno status (D120), il **dato di un comportamento** sull'abilità (D121), la **regola di ramo** al posto della categoria (D122; via anche `trasforma`);
- superate o corrette, nel blocco D112: le scelte 2321, 2360–2373, 2376–2380, 2384, 2394, 2397, 2403, 2405, 2408, 2410, 2411, 2413 (segnate una per una).

Qui sotto le scelte sono in forma breve, con gli stessi numeri dei file dei pacchetti: il testo completo è lì.

**Pacchetto A — lo status agisce in proprio (2500–2519)**

2500. **La `0036` segue la `0035`.** È la prima della catena `0036` → `0037` → `0038`; all'unione non cambia.
2501. **Che cosa è «della `0033`» si riconosce dalla forma**, mai dal solo nome: nome e descrizione che la `0033` scrive, un solo flag oppure solo righe, nessuna condizione d'uso, mai modificata (`version` 1). La concessione: vincolata, senza parametri, rarità e limite.
2502. **Una concessione indicata da qualcosa non si tocca** (istanze, consegne, insight): la coppia status → passiva resta e il registro lo dice.
2503. **La passiva dei modificatori concessa anche da un'altra fonte non si tocca**: lo status continua a concederla. Il piano la toglieva e lasciava lo status senza numeri. Nei dati veri non succede.
2504. **Quando una passiva è «indicata»**: le foreign key lette con l'ispettore, più le scritture `voce:<id>` e `"abilita_id"` nei testi. Nel dubbio si tiene.
2505. **Si guardano solo le passive concesse da uno status** all'inizio della revisione; le altre sono abilità del catalogo come tutte.
2506. **Il registro** ripete gli avvisi («continua a concedere», «resta») a ogni esecuzione.
2507. **`voce` con AUTOINCREMENT**: il contatore si porta all'id più alto prima di cancellare. Sui dati veri la prossima voce è la 148.
2508. **Tornando indietro** la discesa rifà la trasformazione della `0033`, copiata nella revisione; le passive rinascono con id nuovi.
2509. **`flags_propri` resta dentro `status.definizioni`**, per il seed e i test; l'API non lo manda e l'editor lo ricava.
2510. **Nessuna condizione d'uso sullo status**: via `condizioni_di`, `mod_di` scrive solo vero, la tabella del motore non porta condizioni.
2511. **`FONTE_PER_TIPO` riprende `status`** finché la `0037` non toglie la colonna `fonte`; all'unione vince la versione del pacchetto B.
2512. **L'intensità di una passiva concessa da uno status**: `parametri.valore` della concessione, altrimenti l'intensità dell'istanza dello status. Non scala con gli stack: è un effetto permanente.
2513. **D53 e l'abilità concessa (correzione di 2380).** Un'abilità avuta per uno status nascosto si vede, passiva o attiva, con la fonte «un effetto nascosto»; la passiva arriva anche al motore.
2514. **`comportamenti` e `bonus` su `/api/status`: 422 per tutti** (D118), con il messaggio che dice di usare `flags` e `modificatori`.
2515. **`aggiungi_bonus` resta per ogni fonte**, senza `BONUS_VINCOLATO`: una concessione nasce non vincolata se non è detto altrimenti.
2516. **L'editor delle concessioni**: via la proprietà `status`; il campo «intensità» per ogni passiva concessa; l'avviso di D90 con la proprietà `riapplicabile`.
2517. **Il seed** scrive flag e righe sugli status, come la `0036`. Un test confronta i due cataloghi.
2518. **Le righe di uno status nascosto** portano nella spiegazione solo `nascosto`: non c'è più un'abilità in mezzo da mostrare.
2519. **I test**: `test_d113_a.py` nuovo, `test_d112_c.py` riscritto; gli altri tornano a scrivere comportamenti e righe sullo status.

**Pacchetto B — effetti in corso e permanenti, contributo, tetto (2520–2539)**

2520. **`effetto` su ogni modificatore raccolto** (`permanente` o `in_corso`). Fra due `imposta` prevale quello in corso, poi l'ultimo attivato. Senza `effetto` vale permanente.
2521. **Nella spiegazione il tipo è `effetto_tipo`**: la chiave `effetto` è già il testo da leggere («= 50»).
2522. **Le righe per gli editor dicono `effetto`**, deciso in un punto solo da chi porta la riga (`effetto_di`).
2523. **La `0037` toglie `fonte`.** Tornando indietro la colonna si riempie da chi porta la riga, poi diventa NOT NULL. Idempotente.
2524. **Il CHECK del contributo chiede `parametro IS NOT NULL`**: senza, una riga senza parametro passerebbe.
2525. **`rules.Contributi` legge ogni termine**: statistiche di sistema per codice, emergenti per flag, formule-dato per id.
2526. **Un termine senza id di statistica** vale valore × molt / divisore: nessun modificatore lo raggiunge.
2527. **Gli esiti dei contributi entrano nella spiegazione della derivata**, una volta per statistica e parametro, con il nome della passiva.
2528. **`derived[].contributi` senza nomi**: i nomi li porta la spiegazione, già filtrata per chi legge (D53).
2529. **Ogni derivata ha la sua `explain`, scritta con `k.testo`.** Il testo di prima resta uguale; con un contributo cambiato si legge «1333×2 / 20».
2530. **Evasione**: «DEX / 20 + LCK / 20 %». Il termine della Fortuna c'è solo se il personaggio ha la statistica.
2531. **Formule-dato**: ogni termine su una statistica si legge come contributo; un termine sul massimo di un'altra risorsa resta com'era.
2532. **Vocabolario**: il divisore ha predefinito vuoto (dipende dalla formula); `contributo` e `bonusFortuna` sono fra ciò che un'azione legge.
2533. **D116 nel calcolo**: via `FONTE_DEL_TETTO` e `MOTIVO_TETTO`; `tetto_esito` applica ogni riga sul tetto e dice chi l'ha cambiato.
2534. **D116 nella scrittura**: via ogni controllo sul tipo di fonte del tetto. Resta «un tetto è un numero maggiore di 0».
2535. **L'avviso del tetto** riconosce una riga sul parametro `tetto` di una derivata. Avviso, non errore.
2536. **Tipi del frontend**: `DerivedRow` riceve `contributi`; il tooltip ripete solo i termini cambiati.
2537. **Le parole**: i test cercano anche «effetto attivo/passivo» e «fonte attiva/passiva». Cambiati solo commenti ed etichette.
2538. **Aiuti dei test**: `senza_id_risorse` toglie anche `statistica_id` dai contributi.
2539. **`copri_statistica`** raggruppa le righe senza `fonte`.

**Pacchetto C — anatomia di una fonte (2540–2559)**

2540. **Un modulo solo per le due tabelle**: `app/statistiche_fonte.py`. Gli altri le toccano solo attraverso di lui; un test lo controlla.
2541. **`fonte_statistica`**: fonte, statistica, valore diverso da 0, vincolata (predefinito no); una riga per fonte e statistica. Solo titolo, talento, classe e razza: uno status agisce in proprio.
2542. **`dono_statistica`**: il bonus non vincolato consegnato a un PG o a un PNG. Tolta la riga dalla fonte, il dono resta e dice sempre da dove viene.
2543. **Le righe vincolate seguono le fonti delle concessioni vincolate** (`concessioni.vincolanti`): per le classi, l'attuale e le sue madri (D80).
2544. **Il dono nasce a ogni acquisizione della fonte**, per ogni riga non vincolata. Nessun limite di consegne.
2545. **Una riga aggiunta a una fonte già detenuta**, se non vincolata, si consegna subito ai detentori. Cambiarne il valore non tocca i doni già fatti.
2546. **Nel calcolo ogni riga è una `somma` permanente sulla statistica**: «Fortuna (titolo Re dei Giochi) +10», contata anche nella colonna «Titoli».
2547. **Il dono di una fonte persa** dice da dove viene, ma non conta più nella colonna «Titoli» (D21).
2548. **Righe e doni valgono per PG e PNG**; una creatura non ha fonti.
2549. **Le API delle quattro fonti**: `statistiche` sostituisce l'elenco intero. 422 per una statistica che non c'è, un valore 0 o non finito, una statistica ripetuta, più di 50 righe.
2550. **`modificatori` su una fonte resta rifiutato** (D82), con l'aiuto «per un bonus fisso usa «statistiche»». Il gesto `bonus` resta.
2551. **La Forgia** scrive i bonus di titoli e razze nella lista, vincolati come prima.
2552. **L'editor**, nell'ordine di D113 §3: nome e descrizione, «Statistiche che dà», abilità passive concesse, abilità attive concesse, altro che concede; poi il gesto «bonus».
2553. **Le funzioni pure** stanno in `frontend/src/lib/statisticheFonte.ts`, con i loro test.
2554. **Che cosa la `0038` converte**: solo una passiva di sole righe `statistica` + `somma`, concessa solo da fonti con la lista, mai del personaggio né indicata da altro. Altrimenti resta com'è.
2555. **Che cosa si toglie**: la concessione e le istanze vincolate; la passiva solo se nessuno la indica più.
2556. **Il registro** dice le passive convertite e quelle tenute; le altre non si nominano: sono abilità.
2557. **Prima e dopo l'unione** la `0038` scrive `fonte` solo se la colonna c'è.
2558. **Tornando indietro** ogni fonte con righe torna a concedere una passiva con quelle righe. Si perde un dono che la passiva non rappresenta, e il registro lo dice.
2559. **Sui dati veri** la `0038` crea le due tabelle vuote: nessuna conversione, nessun numero cambia. Il seed scrive i titoli di esempio con la lista.

**Pacchetto D — Fortuna nei tiri, ricariche delle passive, «alla scadenza applica», Re dei Giochi (2560–2579)**

2560. **Il Bonus Fortuna è un valore di combattimento** (`STAT_SCONTRO`), non in `DEFAULT_STATS`: chi non lo porta ha 0.
2561. **`porta` legge solo vero o falso.** La forma a elenco, tenuta finché il pacchetto A non era unito, è cancellata all'unione.
2562. **Tiro per colpire**: il Bonus Fortuna si somma dopo i limiti 5–95, senza altri limiti.
2563. **Tiro del critico**: tutto ciò che si aggiunge, Bonus Fortuna e «+N% critico» di un effetto, sta sotto il tetto.
2564. **Una passiva ha un uso** se la ricarica non scorre o le restano usi (`engine.disponibile`). Gli usi dati dal vivo da uno status non si leggono: limite noto. *Superato da 3301: lo scudo e il salvavita leggono anche gli usi che uno status dà dal vivo.*
2565. **Durante la ricarica sparisce solo ciò che si consuma** (scudo, salvavita); gli altri comportamenti della stessa passiva restano.
2566. **`segna_uso` è la parte di `pay` che conta l'uso**; la chiamano `pay` e `spendi`.
2567. **Gli usi per ricarica di una passiva si scrivono dall'editor**: all'unione è tolto `SENZA_USI`.
2568. **`status.alla_scadenza` sta in `status.py`**, dopo `passa`.
2569. **Il tempo oltre la scadenza.** Il nuovo status nasce con `secondi − oltre`; se basta a farlo scadere, scatta subito il suo seguito. Se lo status è già addosso si somma e la catena si ferma. Al più `MAX_SCADENZE` = 100 passaggi.
2570. **Chi applica lo status «alla scadenza»**: nessun combattente, veicolo `sistema`, stack 1. Nascosto se lo era lo status scaduto; si applica anche se archiviato.
2571. **In scontro scatta in `end_turn_of`**, dopo le reazioni al tempo.
2572. **Fuori dagli scontri, lo stesso `add_status`**, in `passa_tempo` e in `Scorrere`. Il racconto aggiunge «alla scadenza: …».
2573. **Gli avvisi dell'editor** (D115 e §13.1 del piano) stanno in `AvvisiCondizione`.
2574. **D114 era già vero**: solo il test.
2575. **«Alla scadenza applica» non indica lo status stesso.** Diversamente dal piano, lo rifiutavano il servizio (422) e il database (`ck_status_alla_scadenza_altro`); una catena fra status diversi restava possibile, fermata da `MAX_SCADENZE`. La coppia si eredita intera; i secondi sono un intero da 1 in su. *Rivista all'unione (D119): uno status può indicare sé stesso in «alla scadenza applica». Il servizio non lo rifiuta più e il vincolo `ck_status_alla_scadenza_altro` è tolto dalla stessa revisione `0039` (mai girata sui dati veri, che sono alla `0035`). Una catena che gira la ferma `MAX_SCADENZE`; un test prova uno status che si riapplica alla scadenza.*
2576. **La `0039` trova le voci per struttura, in coppie** (la passiva e il titolo che la concede, lo status, l'attiva), mai dal nome. Un pezzo che manca o è doppio non si tocca.
2577. **L'attiva non si tocca; le descrizioni cambiano solo se sono ancora quelle del seed.** Sulle voci cambiate `version` sale di uno.
2578. **La Sfortuna nasce una volta** e, tornando indietro, si cancella solo se nessuno la indica.
2579. **Il seed scrive lo stesso catalogo.** Se la Fortuna non c'è ancora, la fa nascere il seed dei titoli (e la `0039` su un database nuovo).

**D120, D121, D122 (2600–2634)**

2600. **Le due tabelle di PIANO_D113 §4.6**: `aggiunta_status` (passiva, status, status aggiunto, intensità facoltativa) e `status_istanza_aggiunta` (sull'istanza, CASCADE). Tutto per foreign key.
2601. **Sull'istanza l'intensità è già un numero**: quella vuota si risolve alla nascita (D114).
2602. **Solo quando chi applica sta agendo**, con la condizione d'uso della passiva. Uno status dato dal Master, per soglia, per combinazione o «alla scadenza» non riceve aggiunte.
2603. **Un'aggiunta porta ciò che lo status aggiunto fa da sé**, non ciò che concede.
2604. **Nel motore un'aggiunta non è uno status**: non si dissolve, non si ruba, non conta per regola di ramo, combinazioni e soglia. Finisce con l'istanza.
2605. **Uno scudo o un salvavita aggiunto si consuma sull'istanza**; l'istanza resta.
2606. **Fuori dagli scontri** la scheda legge le righe delle aggiunte e `status_istanze.di` le mostra.
2610. **`abilita_dato`: una riga per elemento della lista**, con uno solo fra ogni tipo, tipo di danno, statistica, derivata. Un solo modulo: `app/dati_comportamento.py`.
2611. **Il dato di «Statistica modificata»**: una statistica per id o una derivata per chiave. Sulla scheda una riga `aumenta` per elemento, effetto permanente.
2612. **Provocazione e legame su una passiva non si salvano**: il loro dato è un combattente, che solo l'istanza di uno status conosce.
2613. **Il danno a turno di una passiva resta com'era** (danno puro): non chiede un dato.
2614. **Senza dato non agisce**: non arriva al motore né alla scheda. Il flag resta sull'abilità e l'editor avvisa.
2615. **La lista da riferire**: la `0041` la scrive nel registro; il catalogo la manda in ogni momento (`senza_dato`).
2616. **Gli status non cambiano**: tengono il dato sull'istanza. D121 riguarda le abilità.
2617. **Modificare i comportamenti ricontrolla il dato**; un `PATCH` senza quei campi non tocca nulla.
2618. **«Crea e concedi» chiede lo stesso**: dato, aggiunte ed eccezioni come `POST /api/abilita`.
2619. **L'editor in un gesto**: «Su che cosa agisce» sotto il comportamento; «Crea una simile» parte da un'abilità esistente.
2620. **Colonne e tabelle**: su `status` `unibile`, `priorita`, `eccezione_priorita`; `status_genitore` come `abilita_genitore` (D99).
2621. **L'eredità con più genitori**: `unibile` vale «no» se un genitore lo dice; vale la priorità più alta; gli altri campi dal più vicino, a pari distanza dal primo genitore.
2622. **La regola in un punto solo**: `status.regola_di_ramo`, chiamata solo da `engine.add_status`, da cui passa ogni status applicato.
2623. **Chi perde.** Se il nuovo perde anche contro uno solo, non si applica; altrimenti si tolgono tutti quelli che perdono, con `rimuovi`.
2624. **Uno status posseduto come tratto non si toglie**: è il nuovo a non applicarsi.
2625. **Le eccezioni delle due istanze contano entrambe**; fra quella dello status e quella data da una passiva vale la più alta.
2626. **L'eccezione da una passiva** (`eccezione_status`) si scrive sull'istanza alla nascita, con la condizione d'uso della passiva.
2627. **Lo stesso status riapplicato** non passa dalla regola.
2628. **Combinazione con il risultato vuoto**: accettata, i due status si tolgono e non nasce nulla. Due regole uguali non si scrivono.
2629. **La conversione (PROPOSTA_D122)**: ogni categoria, riconosciuta dalla colonna, diventa un capostipite con `unibile` = no. Sui dati veri solo «Forma».
2630. **Via `trasforma`**: una trasformazione è l'applicazione di uno status derivato da «Forma». La revisione elenca le meccaniche che la usano (nessuna).
2631. **`categoria` nell'API: 422 per tutti** (D118), con il messaggio che dice come si fa ora.
2632. **Tornando indietro** `categoria` torna (`forma` per i capostipiti con «no»); le combinazioni vuote si tolgono.
2633. **Dove uno status si applica senza il motore** (consegna non vincolata, blocco di D89) passa dalla stessa regola.
2634. **I diciotto casi della simulazione sono test** (`test_d120_d122.py`); i casi 12 e 13 cambiano perché l'eccezione opposta non esiste.

**Unione**

- La catena delle revisioni è `0035` → `0036` → `0037` → `0038` → `0039` → `0040` → `0041` → `0042`.
- La `0040` è nata dopo la `0038`, mentre la `0039` nasceva in parallelo; all'unione è ricucita sulla `0039`.
- Sullo status restano i campi di tutti e due i lati: «alla scadenza applica» (`0039`) e la regola di ramo (`0042`: `unibile`, `priorita`, `eccezione_priorita`). `categoria` non c'è più.
- Fatto all'unione ciò che i pacchetti annunciavano: vince la versione di B senza `fonte` (2511), `porta` senza la forma a elenco (2561), via `SENZA_USI` (2567).
- **Correzione su 2575** (D119): uno status può indicare sé stesso in «alla scadenza applica». Tolto il rifiuto dal servizio e il vincolo `ck_status_alla_scadenza_altro` dalla `0039`; `MAX_SCADENZE` ferma una catena che gira; un test lo prova.

### D123–D132 (2700–2849)

Tre pacchetti, ognuno con il suo file: [D124_D126.md](archivio/D124_D126.md) (scelte 2700–2733), [D127_D130.md](archivio/D127_D130.md) (2750–2791), [D131_D132.md](archivio/D131_D132.md) (2800–2830). Revisioni `0043`, `0044`, `0045`.

In breve:
- una **durata nuova, «finché l'origine lo mantiene»** (`status_istanza.finche_origine`, `Azione.finche_origine` nelle meccaniche): l'istanza ricorda chi la mantiene (PG, PNG o esemplare) e con quale abilità. Un'unica funzione fuori dagli scontri (`status_istanze.controlla_mantenuti`) e il motore in scontro la tolgono con `rimuovi`;
- il **gruppo** (`gruppo`, `gruppo_membro`, scritti solo da `app/gruppi.py`), «Gruppo di Alba Chiara» con gli 8 PG; `gruppi.insieme` decide chi è insieme; l'azione del Master **«Esce dallo scontro»**; alla chiusura di uno scontro si toglie solo uno status mantenuto da un'origine fuori dal gruppo del portatore;
- **nessun danno senza tipo**: il tipo di una formula di danno è obbligatorio; il danno a turno e il danno riflesso di una passiva chiedono un solo tipo (`dati_comportamento.UN_SOLO`); uno status che infligge danno senza tipo non si salva. Riflesso e quota del legame passano dalla funzione del danno senza diventare colpi; l'esecuzione porta la vita a zero. «Spine» ha il tipo `fisico` (revisione `0044`; **confermato dall'autore il 27/11/2026**);
- **la forma dell'applicazione di uno status** (`app/applicazione.py`: `CampiApplicazione`, `Applicazione`), usata dall'applicazione a mano e da «alla scadenza applica» (tabella `status_alla_scadenza`). *Dalla 0052 anche le meccaniche delle abilità (scelte 3304–3307).*
- l'**avviso** dell'editor quando si aggiunge come effetto uno status che concede abilità (D132).

### D171–D180: le risposte sugli oggetti (3200–3219)

Revisione `0051`. Le regole sono in [REGOLE/oggetti.md](REGOLE/oggetti.md); i test in `test_oggetti_d.py`.

3200. **Il parametro dell'armatura (D171)** si chiama `armatura` per Difesa e Difesa magica e `scudo` per Blocco (`rules.PARAMETRO_ARMATURA`, `PARAMETRO_SCUDO`): è un parametro della formula come il divisore dell'evasione, e una passiva lo indica con `derivata` + `parametro`. Il termine VIT/100 (INT/100) entra fra i contributi della formula solo se il parametro non è 0, STR/40 solo se il blocco dello scudo è più di 0: senza armatura la spiegazione resta «VIT/10». Nessun dato da convertire: né il seed né i dati veri hanno un `somma` sul valore di queste derivate (la conversione della `0050` non portava i bonus).
3201. **La proposta «vincolata» (D172) è un dato del tipo di fonte** (`registra_fonte(..., vincolata_proposta=True)` per l'oggetto), non un caso degli oggetti: `RigaIn.vincolata` vuota prende la proposta della fonte, e un oggetto concesso resta non vincolato (D170). Vale anche per un bonus scritto nell'editor di un oggetto (la passiva è un'abilità che l'oggetto concede). L'editor riceve la proposta dal server (`vincolata_proposta` nella sezione del catalogo).
3202. **Una consegna sola (D173) è il limite di consegne di D90 che vale 1** quando la concessione non ne dichiara uno (`registra_fonte(..., una_consegna=True)`, `concessioni.limite_di`): il conto c'è già (`consegna`, per personaggio e per concessione, cioè per definizione). Un limite scritto sulla riga resta quello. Una consegna mancata per questo limite non dà note (rimettere un oggetto non è un errore). Le righe di statistica non vincolate seguono la stessa regola, con il registro che c'è già (`dono_statistica`): una riga già donata a quel personaggio non si dona più.
3203. **Il grado dell'uso (D174)** è `oggetto.uso_grado` (vuoto = 1, come prima), per ogni abilità d'uso e non solo per gli incantesimi. Il motore riceve quel grado come grado ed efficacia (l'efficacia della definizione, se c'è) e, per un incantesimo, come grado in ognuna delle sue sfere (`gradi_sfere`) e le sfere fra le etichette: il paradigma di chi lo usa non entra, quindi non c'è overcast. Le abilità che si usano sono attive, skill e incantesimi (`oggetti.TIPI_USO`), con una meccanica non passiva; un miracolo no (vedi DA_RIVEDERE, «Oggetti»).
3204. **I requisiti senza l'oggetto stesso (D177)** tolgono dal calcolo le righe vincolate la cui fonte è quell'oggetto (statistiche che dà, passive e status che concede finché lo ha). Ciò che l'oggetto ha già consegnato (non vincolato) è del personaggio (D80) e conta. Per saperlo, le righe di uno status concesso in modo vincolato portano ora in `origine` la fonte che lo concede (`fonte_id`, `vincolata`).
3205. **Passare e buttare (D180)** sono rotte della scheda (`/api/characters/{id}/oggetti/{istanza}/passa` e `/butta`), con gli stessi controlli di indossare (`get_char`: il giocatore del PG o il Master) e le stesse funzioni del Master (`oggetti.sposta`, `oggetti.togli`). Si passa a qualunque altro PG (`…/destinatari`: tutti gli altri, per id e nome, come i bersagli di «Usa abilità»).

### Pacchetto A del motore: D69, D86, D4, D41, D131 (3300–3349)

Revisione `0052`. Le regole sono in [REGOLE/status.md](REGOLE/status.md), [REGOLE/modificatori.md](REGOLE/modificatori.md) e [REGOLE/oggetti.md](REGOLE/oggetti.md); i test in `test_d69_d86.py` e `test_d4_d41_d131.py`.

3300. **Il tetto di chi non ha una scheda (D69)** si calcola nel motore con la funzione della scheda (`rules.tetti` → `rules.tetto_esito`): parte dal valore dichiarato della derivata e lo cambiano le righe sul parametro `tetto` che gli status addosso gli danno (`engine.tetto_di`, `tetti_vivi`). Un PG porta ancora i `tetti` calcolati dalla scheda, che già contengono le righe delle sue passive e dei suoi status: il motore non li ricalcola, così nulla conta due volte. Un combattente senza `tetti` (PNG, creatura, evocazione, uno stato salvato prima) passa sempre dal tetto, anche senza modificatori vivi.
3301. **Gli usi di una passiva per scudo e salvavita (D86)**: `disponibile`, `come_status` e `statuses` ricevono lo stato dello scontro (`s`) da chi consuma il comportamento (il danno, la morte), e gli usi si contano con `usi_disponibili(s, …)` come per ogni abilità. Chi legge un comportamento senza consumarlo non passa lo stato: per lui non cambia nulla.
3302. **Gli usi per ricarica dell'uso di un oggetto (D86)** passano da una funzione sola, `uso.usi_ricarica_per_motore`, per l'abilità conosciuta e per l'uso dell'oggetto (`oggetti.usi_per_motore`). L'uso di un oggetto porta ora anche `antenati` (D64): una riga «usando X» vale anche quando l'oggetto esegue un discendente di X, come per l'abilità conosciuta.
3303. *(Superata in parte da 3500: fuori da uno scontro agiscono tutte le passive.)* **L'immunità (D4, D41)** è il comportamento `immunita` di un'abilità passiva (`catalogo.IMMUNITA`, `COMPORTAMENTI_ABILITA`), con il dato «status» (`dati_comportamento.STATUS`, colonna `abilita_dato.status_id`, revisione `0052`). Non è fra i comportamenti degli status (`catalogo.COMPORTAMENTI`): uno status rende immuni concedendo la passiva (D113). Il motore la legge in un punto (`engine.immunita_di`): lo status si rifiuta in `add_status` (`status.immune`, con `e_un`), il danno in `deal` (`tipi_danno.coperto`, D121). Fuori da uno scontro lo stato di lavoro porta le passive del portatore che danno immunità (`status_istanze.abilita_immuni`, lette solo se ne ha una: `pg_abilita.ha_flag`); una concessione che consegna uno status e il blocco chiedono `status_istanze.immune`.
3304. **L'applicazione in una meccanica (D131)** è `Azione.applicazione` (`mech.ApplicazioneMech`, sottoclasse di `applicazione.Applicazione`): nel catalogo `status_id` è l'id, in ingresso anche il nome o `voce:<id>`, tradotti in `abilita.mech_da_nomi` (l'unico punto, D4 «Transizione»); `mech_con_nomi` la rimanda all'editor con il nome. Con un'applicazione l'azione non porta più status, stack, turni, «finché lo mantiene» e intensità, e l'effetto non porta una probabilità: `mech_errors` lo rifiuta.
3305. **La forma di prima si legge ancora** (`mech.applicazione_comune`, un `model_validator` dell'effetto): modelli della Forgia, meccaniche scritte a mano, stati degli scontri e contenuti delle richieste salvati prima. Turni N → `durata_s` = N × 6; **turni 0 → `perenne`** (prima voleva dire «finché non viene rimosso»: il comportamento resta lo stesso); «finché lo mantiene» resta tale; la probabilità dell'effetto passa nell'applicazione e l'effetto resta al 100%.
3306. **La probabilità dell'applicazione si tira dove si tirava quella dell'effetto** (`mech.probabilita_di`, la chiave `proc:`): prima del tiro per colpire, e se non riesce non scattano nemmeno gli effetti che stanno sotto. La durata vuota è quella suggerita dallo status, poi perenne (`applicazione.durata`), come per il Master.
3307. **La revisione 0052** converte `abilita.mech` e `particolarita.mech` (le sole tabelle con una meccanica salvata). Gli stati degli scontri e il contenuto delle richieste non si toccano: li legge 3305. Tornando indietro una durata in secondi diventa i turni per eccesso, la durata vuota diventa 0 turni con il registro, e il dato e il comportamento «immunità» si tolgono con il registro.

### Pacchetto B (flussi): tempo per ogni portatore, incantesimo fra le richieste, ogni voce del catalogo, varianti come fonti, carica sull'istanza (3350–3449)

Revisione `0053`. Le regole sono in REGOLE/[tempo e durate](REGOLE/tempo_e_durate.md), [richieste](REGOLE/richieste.md), [abilità](REGOLE/abilita.md), [fonti e concessioni](REGOLE/fonti_e_concessioni.md), [miracoli](REGOLE/miracoli.md), [oggetti](REGOLE/oggetti.md); i test in `test_pacchetto_b.py` e `test_incanti.py`.

3350. **Ogni portatore passa per `avanza_tempo`** (D15, D29, D125): `serialize.bearer_input` dà i dati per le regole anche di un esemplare di creatura (`creature_input`: nessuna statistica, le risorse delle sue righe, i modificatori degli status). La reazione «ricariche» salta le ricariche delle abilità per un esemplare (non ha abilità del catalogo). `POST /api/tempo/avanza` e il riposo accettano `portatori: [{tipo, id}]` accanto a `char_ids`; solo un PG ha la riga nel registro della plancia.
3351. **Chi si propone** (D125): tutti i membri del primo gruppo che ne ha (`gruppi.proposti_portatori`), non più solo i PG; `proposti` resta con gli id dei soli PG.
3352. **Il massimo di un esemplare** è scritto dallo scontro: `pg_risorsa.massimo` (solo per un esemplare, CHECK), scritto da `scontri.push` con il valore attuale. Un esemplare non ha statistiche, quindi la formula del massimo non sa dare il suo: senza questo dato il tempo taglierebbe i suoi PV al massimo della formula.
3353. **Un esemplare senza massimo scritto** (nato prima della 0053) vale il suo valore attuale: il tempo non lo porta oltre e non lo taglia. Mai toccato e senza massimo: la formula, come per ogni portatore.
3354. In scontro le creature non hanno le regole di rigenerazione (come prima): il pacchetto non cambia lo scontro.
3360. **La carica sull'istanza** (D166) è un dato dell'uso: `oggetto.uso_cariche` (quante ne ha ogni copia) e `oggetto.uso_ricarica_s` (in quanti secondi tornano; vuoto = non tornano con il tempo). La copia tiene `cariche_spese` e `ricarica_s` (quanto manca). È la regola di ogni ricarica (D73, D96, D104) applicata all'istanza: parte al primo uso fatto con tutte le cariche, le altre restano usabili, alla fine tornano tutte; le disponibili si calcolano sul momento. La fa scalare la reazione «ricariche» di `avanza_tempo` (`oggetti.passa_cariche`), e in scontro 6 secondi a ogni fine turno di chi la porta (`scontri._cariche_a_fine_turno`). Senza cariche l'uso è rifiutato prima dell'azione (scheda e scontro).
3361. *(Superata da 3520: un oggetto con cariche non si impila, D204.)* **Cariche e pile**: una copia con cariche spese non si unisce a una pila e una pila con cariche spese non riceve copie piene; una parte di una pila che si sposta porta con sé le cariche della pila. Domanda all'autore in DA_RIVEDERE.
3370. **L'incantesimo fra le richieste** (D6, D13): tipo di decisione `incantesimo` (CHECK di `tickets` nella 0053), registrato in app/richieste_abilita.py come il miracolo. Il contenuto viene dalla bozza del wizard con le sfere per id (`incanti.contenuto_incantesimo`); accettato, nasce la definizione (o vale quella con lo stesso nome, D1, come faceva l'approvazione), il PG la impara al grado I, 1%, e nasce la voce della libreria. Le rotte `/approva` e `PUT /incanti/{id}` non ci sono più; la 0053 chiude come `ritirata` le richieste `incanto` ancora attive (la bozza resta leggibile). Accettandolo con modifiche il Master cambia nome, effetto, meccanica e chi lo impara; le sfere e i numeri del wizard restano quelli proposti.
3380. **Ogni voce del catalogo si propone** (D6): `voce_catalogo` ha un registro di tipi (`richieste_catalogo.TIPI_VOCE`), ognuno con i suoi pezzi (come si crea con nome e descrizione, come si dà a un personaggio, se ha una madre, un codice, un livello). Il flusso guarda i pezzi, mai il nome del tipo; la voce scelta o nuova si cerca con la funzione unica del catalogo (`catalogo.trova`, nomi e altri nomi). Non si registrano le abilità (hanno le loro richieste), il dio (D158) e il dominio (D152). Il contenuto ha il campo `codice` (statistica, risorsa, sfera).
3381. **Una voce che non si dà a un personaggio** (una specie, una sfera, un contesto, una categoria) il giocatore la propone per il catalogo, senza un PG; quella che si dà la propone per un suo PG. Uno status proposto per un PG gli si applica con la durata suggerita.
3390. **La variante come fonte** (D113) ha la forma della specializzazione: `particolarita.abilita_id` e l'istanza concessa (`pg_abilita.particolarita_id`), con la stessa funzione che le allinea. Una variante concede un'abilità del catalogo (`abilita_id`), una da creare (`nuova`) oppure nasce da ciò che aggiunge (`mech`): allora nasce l'abilità passiva `nome` (vuoto: «‹Abilità›: variante di ‹personaggio›») con quella meccanica e la condizione d'uso «usando l'abilità della variante», come la 0034 fece con le specializzazioni. Il validatore che vieta di riscrivere la base resta.
3391. *(Superata da 3460.)* **La variante di un miracolo che usa la potenza o infligge danno resta sull'istanza** (`pg_abilita.resta_sull_istanza`) finché non arrivano D199 (la passiva può usare la potenza del miracolo in uso) e D200 (il tipo di danno si sceglie scrivendo la variante): oggi una passiva non usa la potenza e il suo danno non seguirebbe il dio. Il CHECK `abilita` di `particolarita` ora chiede l'abilità solo alla specializzazione.
3392. **La 0053 converte le varianti** già scritte (né il seed né i dati veri ne hanno: D59) e, tornando indietro, le riporta sull'istanza con la meccanica dell'abilità che concedevano.

### Pacchetto C: smettere, insieme e portata, statistica nella formula, scatti delle passive, varianti dei miracoli (3450–3499)

Revisione `0054`. Le regole sono in REGOLE/[status](REGOLE/status.md), [tempo e durate](REGOLE/tempo_e_durate.md), [abilità](REGOLE/abilita.md), [miracoli](REGOLE/miracoli.md), [fonti e concessioni](REGOLE/fonti_e_concessioni.md), [richieste](REGOLE/richieste.md); i test in `test_pacchetto_c.py`.

3450. **Smettere (D190)** si rifiuta per un'abilità passiva in un punto per lato: `status_istanze.smetti_di_mantenere` (fuori: 422 se `abilita_id` è una passiva, e senza `abilita_id` ciò che applicano le passive resta) e `engine.smetti_di_mantenere` (in scontro: `EngineError` se la chiave è di una passiva, dal tipo dell'abilità o della sua meccanica). La plancia non offre «smetti» per le passive (`Scontro.tsx`, `mantenuteDa`). «Passiva» è il tipo dell'abilità, il pezzo che D190 nomina: nessun nome, nessuna fonte.
3455. **Uno nello scontro e l'altro no (D192)** è `gruppi.insieme`: se uno dei due è un combattente dello scontro in corso e l'altro no, non sono insieme. Chi è uscito (`uscito`, D126) non vi è più: con chi è fuori decide il gruppo, come prima. Lo controlla `controlla_mantenuti` a ogni salvataggio dello scontro (`status_istanze.salva`), quindi già all'inizio: un compagno rimasto fuori perde l'aura, e la riceve di nuovo con il riallineamento del gruppo.
3456. **La portata (D192)** è il comportamento `portata` di un'abilità passiva (`catalogo.PORTATA`, `COMPORTAMENTI_ABILITA`) con il dato «abilità» (D121: `dati_comportamento.ABILITA`, colonna `abilita_dato.abilita_indicata_id`, revisione `0054`). Vale la derivazione delle abilità (D64): indicare «Invoca» comprende le sue specializzazioni. Una passiva con una condizione d'uso non dà portata fuori da un'azione (D112). Non è fra i comportamenti degli status: uno status la dà concedendo la passiva, come l'immunità (3303).
3457. **Dove la portata conta**: dove uno status «finché l'origine lo mantiene» finirebbe perché i due non sono più insieme. Fuori: `status_istanze.perche_finisce` (con `raggiunto_da`). In scontro: `engine.esce` (chi esce tiene ciò che lo raggiunge, e ciò che manteneva resta su chi ha la sua portata: `lascia_mantenuti(lontano=True)`, `raggiunge`). Alla chiusura: `routers/scontri._insieme_fuori`. Morte dell'origine, abilità persa e «smetti» non guardano la portata: non dipendono dall'essere insieme. Il bersaglio di un'abilità non è limitato da «insieme» né oggi né con la portata: la portata decide solo ciò che resta.
3460. **La variante di un miracolo è una fonte come le altre (D113 con D199, D200; supera 3391)**: `pg_abilita.aggiungi_variante` crea sempre l'abilità passiva (non c'è più `resta_sull_istanza`). Il tipo di danno di ciò che aggiunge passa da `_tipi_della_variante`: un danno senza tipo prende il dominio del dio del miracolo, uno scritto dev'essere fra quelli ammessi (3480). Si controlla ciò che la variante scrive (`mech`); un'abilità del catalogo concessa per id o creata con `nuova` è un'abilità come le altre e non si ricontrolla qui.
3461. **La revisione 0054** converte le varianti di miracoli rimaste sull'istanza come la 0053 ha convertito le altre; il tipo di danno dei loro danni diventa quello che la lettura dell'istanza dava (il dominio del dio), scritto sulla passiva. Tornando indietro le varianti di miracoli che concedono una passiva con la potenza o un danno tornano sull'istanza (com'era con la 0053); il dato e il comportamento «portata» si tolgono con il registro, poi le due colonne. Né il seed né i dati veri ne hanno (D59).
3465. **Una statistica di chi usa (D193)** è il moltiplicatore `statistica` della formula (`mech.STATISTICA`), con `stat` (`voce:<id>`, in ingresso il codice o il nome: `abilita.mech_da_nomi`) e `coeff` (1): il valore × `coeff` × la statistica. Solo una statistica del catalogo; *(superato da 3530)* non con le basi `incantesimo` e `arma`, che hanno già il loro moltiplicatore. `stat` e `coeff` si scrivono solo con quel moltiplicatore (`Formula._solo_se_c_e`): le altre formule restano identiche.
3466. **Il valore della statistica** arriva al motore con l'abilità (`ab["statistiche"]` = {id: totale}, letto da `pg_abilita.statistiche_di` con i modificatori del portatore, come la Fede): `uso.per_motore` e `oggetti.usi_per_motore`, solo se una formula ne cita una (`mech.statistiche_citate`). Chi non la ha (una creatura) la ha a 0 (`engine.statistica_di`).
3470. **Lo scatto di una passiva fuori dagli scontri (D198)** è nello stesso lavoro degli status (`status_istanze.Scorrere`): le passive del portatore con danno o cura a turno (`passive_a_turno`, la forma di `engine.come_status`, con l'intensità della fonte e il tipo del dato) scattano come uno status perenne, con `engine.scatto_status`, intrecciate con la rigenerazione (`tempo._con_scatti`). Una passiva con una condizione d'uso non scatta fuori da un'azione (D112).
3471. **I secondi dall'ultimo scatto** di una passiva stanno sulla sua istanza (`pg_abilita.scatto_s`, revisione `0054`), come `status_istanza.scatto_s` (D48): così il risultato non dipende da come si divide il tempo (D38). In scontro la passiva scatta a inizio turno, come prima.
3475. **La potenza negli effetti aggiunti (D199)**: l'effetto che una passiva aggiunge all'azione (effetti «al lancio», rider, effetti «dopo un'abilità») riceve il miracolo in uso (`engine.con_miracolo`, `_miracolo`): `potenza_effetto` usa la potenza, il grado e i modificatori di quel miracolo. `mech_errors` ammette la base `potenza` nelle passive. Fuori da un miracolo l'effetto vale 0 e il registro lo dice. Gli inneschi (quando colpito, a inizio turno…) non sono un'aggiunta all'azione: lì una passiva non ha una potenza.
3480. **I tipi ammessi in un miracolo (D200)** li dà una funzione sola, `tipi_danno.ammessi_miracolo`: i tre di sistema, le sfere, il dominio del dio e i domini la cui catena lo comprende. Li controlla `abilita.tipi_non_ammessi`, chiamata da `mech_di_miracolo_da_salvare` quando un miracolo si crea, si modifica, cambia dio, o arriva da una richiesta, e quando si scrive una variante. `mech_di_miracolo` non riscrive più un tipo scritto: dà il dominio solo al danno che non ne ha uno.
3481. **Cambiare il dio di un miracolo** con un tipo di danno che il nuovo dio non ammette è rifiutato (422): il tipo resta quello scritto (D200) e il Master lo cambia insieme al dio. Spostare un dominio nell'albero non ricontrolla i miracoli già scritti: il tipo resta (domanda in DA_RIVEDERE).

### Pacchetto D: tutte le passive fuori dagli scontri, l'immunità che toglie, le cariche copia per copia, la statistica sopra «arma» e «incantesimo» (3500–3549)

Revisione `0055`. Le regole sono in REGOLE/[status](REGOLE/status.md), [tempo e durate](REGOLE/tempo_e_durate.md), [oggetti](REGOLE/oggetti.md), [abilità](REGOLE/abilita.md), [miracoli](REGOLE/miracoli.md), [fonti e concessioni](REGOLE/fonti_e_concessioni.md), [richieste](REGOLE/richieste.md); i test in `test_pacchetto_d.py`.

3500. **Fuori dagli scontri lo stato di lavoro porta tutte le passive del portatore (D202; supera la 3303 nella parte «fuori da uno scontro solo l'immunità»)**: `status_istanze._stato_di` le legge con `passive_di`, cioè `uso.per_motore` (la via di uno scontro: condizione d'uso, dato dei comportamenti, intensità della fonte) limitato alle abilità passive. Lo usano tutti i percorsi fuori dagli scontri: il Master a mano (`applica_con_regole`), la combinazione accettata, «alla scadenza applica» e il tempo che fa scattare danni e cure a turno (`Scorrere`, che ora prende da lì anche le passive con l'effetto a turno, 3470). Le abilità attive no: D202 nomina le passive. Il percorso è quello del motore (`engine.add_status`, `engine.scatto_status`): nessun caso a parte.
3501. *(Superata in parte da 3554: lo scudo speso in parte si scrive e resta speso.)* **Ciò che una passiva consuma fuori da uno scontro è un uso** (D202 con §13.1 di D113): lo stato di lavoro riceve le ricariche che scorrono (`_ricariche_su`: a turni, lunghe, usi già fatti, come `routers/scontri.pg_combatant`), così il salvavita in ricarica non salva; gli usi che il motore conta (`segna_uso`) tornano sul portatore con la funzione delle ricariche (`ricariche.usa`, `_usi_delle_passive`), che fa partire la ricarica scritta nella meccanica. Lo scudo di una passiva assorbito in parte (`passive_spese`) vale dentro lo stesso passaggio di tempo e non si scrive: al passaggio dopo è intero, come all'inizio di uno scontro (domanda in DA_RIVEDERE). Gli usi per scontro o per giorno della meccanica (`usi`) non si contano fuori dagli scontri.
3502. *(Superata da 3550: gli inneschi scattano anche fuori dagli scontri, D214.)* **Gli inneschi delle passive fuori dagli scontri non scattano** (soglia di vita, «quando vieni colpito»…): lo stato di lavoro non serve la coda degli eventi, e il danno a turno non è un colpo. Agiscono i comportamenti (resistenze, riduzioni, immunità, invulnerabilità, scudi, anti-cura, salvavita, «rivelato»…). Domanda in DA_RIVEDERE.
3503. **Lo status che una concessione consegna passa da `applica_con_regole`** (D202), con `origine_voce_id` = la fonte della concessione (nuovo parametro, che arriva al motore come `origine`) e il veicolo `sistema`; il risultato dice `applicato`. Prima era `status_istanze.applica` dopo i controlli di immunità e regola di ramo: ora valgono tutte le regole di un'applicazione e tutte le passive. Conseguenza al tavolo: lo stesso status che il portatore ha già si somma alla sua istanza (stack, durata più lunga) invece di nascere a parte; uno status archiviato non si consegna più.
3504. **Riportare lo stato sulle tabelle mentre qualcosa toglie un'istanza**: una concessione o un'immunità che arrivano durante `sincronizza` possono togliere un'istanza che lo stato conosce ancora. `sincronizza` la riconosce (`_tolta`: già cancellata nella transazione) e non la riscrive né la ritocca.
3510. **Il solo punto in cui si osserva che le abilità di un portatore sono cambiate (D203)** è l'evento `after_flush` (`status_istanze._segna_immuni`, accanto a quello di D124): un'istanza di abilità nuova (`pg_abilita`) segna il suo portatore, qualunque via l'abbia creata (`concessioni.allinea` per un titolo, uno status, un oggetto indossato; `pg_abilita.dai`); un dato o un flag dell'immunità cambiati (`dati_comportamento.toccano`) o una definizione di abilità cambiata (la condizione d'uso) segnano tutti i portatori con uno status addosso. Prima del commit `togli_per_immunita` toglie con `rimuovi`, a ogni portatore segnato, gli status a cui è immune e i loro derivati (`engine.immune_allo_status`, la domanda del motore), con una riga nel registro del combattimento di un PG; il ciclo di `_prima_del_commit` ripete finché togliere non cambia altro (D81), e prima del primo giro scrive ciò che è in sospeso.
3511. *(Superata in parte da 3560: durante l'azione un'immunità con condizione d'uso toglie anche lo status che c'è, D216.)* **Perché la risposta sia già giusta** `togli_per_immunita` gira anche alla fine di `_esito` (il Master a mano, una combinazione, «alla scadenza») e del salvataggio di uno scontro (`status_istanze.salva`, che poi rilegge lo stato dalle tabelle con `carica_su`). Uno status posseduto come tratto non ha una riga e non si toglie (domanda in DA_RIVEDERE). Una passiva con una condizione d'uso vale solo durante un'azione (D112, D213): fuori da un'azione non toglie nulla, e durante l'azione il motore rifiuta solo gli status nuovi (domanda in DA_RIVEDERE).
3520. *(Superata in parte da 3580: le copie partono con tutte le cariche, D218.)* **Un oggetto con le cariche non si impila (D204)** è un dato: CHECK `impilabile_cariche` su `oggetto` (revisione 0055). Dare le cariche all'uso (`oggetti._imposta_uso`) rende l'oggetto non impilabile e divide le sue pile (`_dividi_pile`): ogni copia da 1 nasce nello stesso portatore, nella borsa (la copia indossata resta indossata), con le cariche spese e la ricarica della pila; ciò che l'oggetto concede non cambia (possesso e indosso restano). Rendere impilabile un oggetto con cariche è rifiutato (422). L'editor non offre «Si impila» per un oggetto con cariche. Supera la 3361: le pile non hanno più cariche, e `_pila` e `sposta` non le guardano più.
3521. **La revisione 0055** fa con i dati scritti la stessa cosa di `_dividi_pile` (né il seed né i dati veri ne hanno: D59) e aggiunge il CHECK; tornando indietro toglie il CHECK, e le copie restano separate e non impilabili, con il registro.
3530. **La statistica sopra «arma» e «incantesimo» (D208)**: `mech_errors` non rifiuta più il moltiplicatore `statistica` con quelle due basi, e `engine.amount` lo moltiplica sopra il molt. fisico o magico (base × molt. × coefficiente × statistica). Gli altri moltiplicatori con quelle due basi restano senza effetto, come prima: non diventano un errore, perché una meccanica salvata che ne ha uno non sparirebbe dal motore. Il testo della formula li dice in quest'ordine («base arma × molt. fisico × 2 × FED»). Nell'editor delle meccaniche, con quelle basi il campo «In più» offre solo la statistica di chi usa.
3540. **D205 e D209 restano da progettare / contratto**: REGOLE li descrive così (tempo e durate, miracoli); nel programma non cambia nulla (valgono le scelte 3352 e 3481).
3550. **Gli inneschi delle passive fuori dagli scontri (D214; supera la 3502)** passano dalla coda degli eventi del motore (`engine.drain`), la stessa di uno scontro: lo stato di lavoro fuori dagli scontri la serve dopo ogni operazione del motore (`applica_con_regole`, «alla scadenza applica», gli scatti di `Scorrere`), come lo scontro la serve dopo gli scatti di inizio turno (`engine.start_turn`). Nessun caso a parte: gli eventi sono quelli che il motore fa nascere (lo scatto di un danno a turno è un colpo, come in scontro: «quando vieni colpito», la soglia di vita, la morte). Gli HP che un innesco cambia tornano a chi fa passare il tempo con quelli degli scatti; gli status che applica e gli usi che conta si salvano come gli altri.
3551. **Un innesco senza un bersaglio valido non agisce** (D214): chi risponde a un evento non sceglie il bersaglio, e il motore, che per un'azione rifiuta la scelta («Scegli un bersaglio valido»), per un innesco scrive nel registro che l'effetto non agisce e prosegue. Vale anche in scontro, dove prima l'errore fermava l'azione intera. Fuori dagli scontri non c'è un nemico: «quando vieni colpito: danno al nemico» non agisce.
3552. *(Superata da 3610: senza un autore il portatore non conta come chi colpisce, D220.)* **Chi è «l'altro» di un evento fuori dagli scontri** è quello del motore: chi ha causato lo status che scatta se è nello stato, altrimenti il portatore stesso (come in scontro per uno status la cui fonte non è nello scontro). Fuori dagli scontri lo stato di lavoro ha solo il portatore: lo scatto del suo Veleno fa scattare anche il suo «quando colpisci» (domanda in DA_RIVEDERE).
3553. *(Superata da 3620: lo stato di lavoro porta tutte le risorse e le statistiche di combattimento.)* **Lo stato di lavoro fuori dagli scontri non ha le altre risorse né le statistiche di combattimento**: un innesco che dà o toglie MP, SP o un'altra risorsa non le cambia, e una formula che legge una statistica di chi agisce la legge come un combattente senza scheda. Da fare nel programma, in REGOLE «tempo e durate».
3554. **Lo scudo di una passiva speso fuori dagli scontri resta speso (D215; supera la 3501 nella parte sullo scudo)**: è una riga di `passiva_spesa` (revisione 0056) per portatore e abilità, come la ricarica (D86), con quanto è già stato assorbito. Lo stato di lavoro la legge (`_ricariche_su`: `passive_spese`, come il motore lo tiene in scontro) e la riscrive (`_usi_delle_passive`, con `ricariche.scrivi_spese`). Torna intero solo con la sua ricarica, come in scontro (`engine._ricarica_finita`): quando lo scudo si esaurisce è un uso, che fa partire la ricarica e toglie la riga; quando la ricarica di quell'abilità finisce (`ricariche.passa`, `azzera_turni`, `imposta` a zero) la riga si toglie con lei. Senza ricarica scritta, esaurito torna intero subito, come in scontro. Perdere e riprendere l'abilità non lo rende intero (come la ricarica, D97).
3555. **La situazione ferma del tempo che passa** (`tempo._con_scatti`, che salta i turni identici) guarda anche lo scudo speso delle passive e gli usi contati (`Scorrere.impronta`): uno scudo che cala a ogni scatto non è una situazione ferma.
3556. *(Superata da 3600: lo scudo è uno solo, D219.)* **Gli scontri non leggono lo scudo speso fuori** (D215 parla di fuori dagli scontri): uno scontro comincia con lo scudo intero e ciò che spende in parte non resta dopo, come prima. La riga resta e vale di nuovo fuori dallo scontro (domanda in DA_RIVEDERE).
3557. **La revisione 0056** crea la tabella `passiva_spesa`; non converte nulla (prima di D215 lo scudo speso non si scriveva). Tornando indietro la toglie, e gli scudi spesi tornano interi, con il registro.
3560. **Un'immunità con condizione d'uso toglie lo status mentre vale (D216; supera la 3511 nella parte «durante l'azione non toglie»)**: il punto in cui il motore fa valere le passive con una condizione d'uso è `Ctx.agisce` (chi comincia ad agire con un'abilità). Lì `engine.togli_per_immunita` toglie dallo stato gli status a cui il combattente è immune adesso, con i loro derivati (la domanda di sempre, `immune_allo_status`), con una riga nel registro; chi salva lo scontro li toglie dalle tabelle con `rimuovi` (`sincronizza`). Vale per ogni azione: un'abilità usata, una reazione, un effetto mantenuto, una canalizzazione, una bomba. Tolto, lo status non torna dopo l'azione. Uno status posseduto come tratto non si toglie (D217).
3570. **D217 è una conferma**: uno status posseduto come tratto non ha una riga e resta finché si ha la fonte, anche diventando immuni; l'immunità ne ferma il danno (`immune_al_danno`). Nessun cambiamento nel programma; il test lo prova in scontro e sulla scheda.
3580. **Le copie di una pila divisa partono piene (D218; supera la 3520 nella parte «con le cariche spese e la ricarica della pila»)**: `oggetti._dividi_pile` dà a ogni copia, anche a quella che resta dov'era, nessuna carica spesa e nessuna ricarica che scorre. La revisione 0055 resta com'è (divideva i dati scritti prima tenendo le cariche della pila): né il seed né i dati veri avevano pile con cariche (D59).
3600. **Lo scudo di una passiva è uno solo (D219; supera la 3556)**: è la riga di `passiva_spesa`, con lo stesso scrittore (`app/ricariche.py`). Un PG porta nello stato dello scontro lo scudo già speso quando entra (`routers/scontri.start`, `aggiungi`) e prima di ogni azione (`pull`, come gli status: le tabelle sono la verità), con `status_istanze.spese_su` (`ricariche.spese`); dopo ogni azione (`push`) lo stato lo riscrive con `status_istanze.scrivi_spese_da` (`ricariche.scrivi_spese`), la stessa funzione dello stato di lavoro fuori dagli scontri. «Annulla» riporta anche lo scudo com'era. Esaurito in scontro è un uso, che fa partire la ricarica e toglie la riga; una ricarica lunga resta al PG (D73), una a turni si svuota con lo scontro come ogni ricarica a turni, e lo scudo torna intero con lei (`engine._ricarica_finita`, `ricariche.azzera_turni`).
3601. *(Superata da 3668: «Usa abilità» passa dal nucleo e legge e salva lo scudo speso.)* **«Usa abilità» dalla plancia non legge né salva lo scudo speso**: lo stato di quell'azione (`routers/ability_use.stato_temporaneo`, con `pg_combatant`) non conta ciò che le passive consumano, né prima di D219 né ora (lo scudo vi è intero e ciò che spende non resta; anche il salvavita non vi è un uso). Fuori dal pacchetto F: segnato in REGOLE «tempo e durate», «Da fare nel programma».
3610. **Lo status senza autore (D220; supera la 3552)**: chi ha messo lo status è `engine.autore_di`: il combattente `fonte`, se è nello stato; altrimenti il combattente che è il portatore che l'istanza ricorda come chi l'ha causata (`usata_da_pg`, `usata_da`, chi lo mantiene), anche il portatore stesso; il danno o la cura a turno di una passiva sono del portatore. Altrimenti non si sa: il Master a mano, il programma, un tratto, chi non è nello stato (fuori dagli scontri lo stato ha solo il portatore). `engine.scatto_status` passa a `deal` e a `check_death` `autore` falso: niente storico «colpisce», furto di vita, riflesso, «quando colpisci», né storico ed evento «uccide»; «quando vieni colpito», la soglia di vita, «muore» e la morte sì. «L'altro» di «quando vieni colpito» resta il portatore, come prima: un effetto rivolto al nemico fuori dagli scontri non ha un bersaglio (3551). Conseguenza in scontro: lo scatto di uno status letto dalle tabelle trova anche l'autore che è nello scontro (prima contava solo `fonte`, vuota per una riga).
3611. **«Quando uccidi» è di chi colpisce** (D220 nomina solo «quando colpisci»): senza autore nessuno uccide. Domanda in DA_RIVEDERE.
3620. **Lo stato di lavoro fuori dagli scontri porta tutte le risorse e le statistiche di combattimento (supera la 3553)**: `status_istanze._stato_di` costruisce il portatore con `engine.combatant`, come uno scontro: le risorse possedute con i valori di adesso (`risorse.per_scontro`, i massimi della scheda), le statistiche di combattimento dalla funzione unica (`rules.valori_scheda`, spostata da `routers/scontri.py`, che la ri-esporta) per PG e PNG; un esemplare di creatura non ne ha (D205). Resta vivo anche a 0 HP («a terra» fuori da uno scontro è solo avere 0 HP). Le risorse cambiate tornano sul portatore: `_esito` (il Master a mano, una combinazione, «alla scadenza applica») le scrive con `risorse.scrivi`, solo quelle cambiate; il tempo che passa le dà a `Scorrere.passa` a ogni pezzo e le riceve indietro (prima solo gli HP), e `tempo._con_scatti` le scrive alla fine, come prima.
3630. **Gli status che sono un tratto, fuori dagli scontri**: lo stato di lavoro li porta come lo stato di uno scontro (`_tratto_per_motore`, come `carica_su`); `sincronizza` non li scrive mai. `scorrere` parte anche per chi ha solo un tratto. I secondi dall'ultimo scatto di un tratto a scatti stanno nella tabella `tratto_scatto` (revisione 0057), per portatore e status (il tratto si identifica con il suo status: `concessioni.status_vincolati` ne dà uno per status); solo `status_istanze` la scrive (`Scorrere.salva`).
3631. **Lo stesso status applicato a chi lo ha come tratto nasce accanto al tratto** (`engine.add_status`: il tratto non riceve stack): portando i tratti, lo stato di lavoro avrebbe sommato al tratto lo status dato a mano, e il tratto non ha una riga (l'aggiunta si perdeva, come già succedeva in scontro). Così fuori dagli scontri resta ciò che faceva prima (una riga accanto al tratto), e in scontro lo status applicato non si perde più. Domanda in DA_RIVEDERE.
3640. **Le righe degli inneschi tornano con il tempo che passa (D214)**: `Scorrere` raccoglie le righe che il registro di lavoro riceve mentre gli inneschi agiscono (`_drain`, dopo gli scatti e dopo «alla scadenza applica»; il resto del registro di lavoro si svuota), `passa_tempo` fa lo stesso per «alla scadenza applica» senza scatti; l'esito di `durata_status` porta `registro` (Master) e `registro_pubblico` (giocatore, D53), al massimo 100 righe più una che conta le altre (`righe_inneschi`). `POST /api/tempo/avanza` e il riposo del gruppo le danno nella voce di ogni portatore (`registro`), la fine turno sulla scheda le scrive nel registro della plancia nella forma per il giocatore. Nella finestra «Il tempo passa» una riga dice quanti inneschi, con il dettaglio nel tooltip; il messaggio del riposo le elenca. Quando il tempo salta una situazione ferma (3555) i turni saltati non ripetono le righe.
3641. **D221 è una conferma**: il tempo che passa fuori dagli scontri non serve gli inneschi «a inizio turno» e «a fine turno» (gli eventi nascono solo da `engine.start_turn` e dalla fine turno di uno scontro); il test lo prova.
3642. **La revisione 0057** crea la tabella `tratto_scatto`; non converte nulla (prima del pacchetto F un tratto non scattava fuori dagli scontri). Tornando indietro la toglie, con il registro dei secondi persi.

### D224–D228: il nucleo del motore, il gesto unico, le rettifiche (3650–3749)

Il piano e l'analisi sono in [NUCLEO_MOTORE.md](NUCLEO_MOTORE.md).

3650. **Un solo nucleo, `app/portatore_motore.py`**: `carica` costruisce il combattente di qualunque portatore (PG, PNG, esemplare) con tutto ciò che porta e una **foto** di ciò che ha letto; `rileggi` aggiorna un combattente in uno stato aperto; `salva` riscrive solo ciò che differisce dalla foto, con gli scrittori unici (`risorse`, `status_istanze`, `ricariche`, `creature`). Sostituisce i due costruttori di prima (`scontri.pg_combatant` con `pull`/`push`, `status_istanze._stato_di` con `_scrivi_risorse` e `_usi_delle_passive`): sono ora chiamate al nucleo. Le differenze volute sono parametri del contesto (`Pezzi`: solo le passive e «vivo a zero» fuori dagli scontri), mai del tipo di portatore; ciò che un portatore non ha (statistiche e abilità di un esemplare, una plancia) non c'è.
3651. **La foto delle risorse è quella delle tabelle** (non dello stato): così un esemplare appena entrato, che non ha ancora righe, riceve valori e massimo (D125), e ciò che è cambiato fuori a stato aperto non si sovrascrive se lo stato non lo ha toccato. Il massimo si scrive solo dove il portatore lo conserva sulla riga (l'esemplare: `risorse.dal_combattente`).
3652. **Le ricariche si scrivono dagli usi contati** (risposta tecnica 7): ogni uso che il motore conta dopo la foto (`contatori`) passa da `ricariche.usa`; per le chiavi che nessun uso ha toccato una ricarica lunga scrive i secondi che restano nello stato, una a turni scala di 6 secondi per ogni turno sceso (`ricariche.scala`). Conseguenza al tavolo: una ricarica di 2 turni usata in scontro dura 12 secondi e scala alla fine di ogni turno di chi l'ha usata, come fuori dagli scontri (prima lo stato contava un turno in più). Corregge anche un doppio conto: due istanze della stessa abilità non contano due volte lo stesso uso.
3653. **Il lato di un bersaglio** lo dice chi lo sceglie (`lato`: alleato o nemico); senza, quello dell'abilità («qualsiasi» = nemico). L'interfaccia propone: un PG con chi agisce, il resto contro, tutti alleati per un'abilità solo per alleati.
3654. **Il gesto unico è `app/gesto.py` con `POST /api/gesto`** (`modo` stima o applica). «Usa abilità» della plancia (`/api/characters/{id}/abilita`) e l'uso di un oggetto (`/oggetti/{id}/usa`) restano come **forme di richiesta** sopra il gesto (stessa operazione, nessuna strada a parte): l'interfaccia usa `/api/gesto`. La chiave dei combattenti resta «io» e «bersaglio» (poi «bersaglio2»…), così i tiri indicati per chiave valgono come prima.
3655. **La lista delle entità è un filtro**: il Master vede PG, PNG ed esemplari al tavolo e fa agire chiunque; un giocatore agisce con i suoi PG e ha come bersagli i PG e gli esemplari al tavolo, non i PNG. Superata per i bersagli da D231: anche i PNG, di cui il giocatore vede solo il nome.
3656. ~~**Esemplari al tavolo** = vivi, nello scontro in corso o in nessuno scontro.~~ Superata da D235 (scelta 3753).
3657. **Anche un'entità «a voce» agisce** (solo il Master, D224 la mette fra le voci della lista): con `livello` è una creatura della scala dell'incontro (vita, attacco, statistiche dal livello), altrimenti ha vita, difesa, evasione e resistenza indicate; senza vita indicata non muore e la sua vita non va nel registro.
3658. **Il Simulatore è `stima_tutte`**: la stima del gesto per ogni abilità di chi agisce, con le ipotesi (`grado`, `bonus_danni`, `risorse_piene`), solo del Master e solo per la stima. Ciò che si fa su di sé o su un alleato si stima su chi agisce, che con `risorse_piene` parte da 1 HP (si vede la cura intera), come faceva il Simulatore. `routers/simulatore.py` non c'è più.
3659. **La creatura dell'incontro della Forgia non è più un bersaglio di «Usa abilità»**: il bersaglio è un esemplare salvato (domanda 4 del nucleo). ~~L'incontro «in corso» della Forgia resta il contatore del Master (`live.hp`, con i suoi ±), che nessun'altra strada scrive più. Creare gli esemplari all'«Avvia» non è fatto (DA_RIVEDERE).~~ Superata da D234: le creature dell'incontro sono esemplari dall'«Avvia» (scelte 3750–3759).
3660. ~~**Uno scontro strutturato nuovo comincia senza ricariche a turni** per i PG e i PNG che entrano (`ricariche.azzera_turni`), come «Nuovo scontro» sulla plancia: prima, con la scelta 1136, le ricariche a turni della scheda non entravano nello scontro; ora che lo scontro le rilegge (D226) questo è il modo meno invasivo di tenere lo stesso inizio. Chi entra a scontro aperto (`aggiungi`) le tiene.~~ Superata da D230: chi entra porta le ricariche a turni che ha.
3661. **Lo scontro rilegge le ricariche a ogni azione (D226; supera 1136, 1517, 1911)**: a turni e lunghe, con gli usi fatti; `ricariche.dallo_scontro` non si usa più nello scontro.
3662. **La posizione (D227)** è quella della plancia (`characters.combat.position`): il nucleo la legge, e quella cambiata dal motore torna sulla plancia con una riga «Posizione: …» nel registro. Chi non ha una plancia (PNG, esemplare) non la conserva fuori dallo stato.
3663. **«Annulla» (D228)**: `pull` prende la foto delle tabelle che lo stato non tiene (`fotografa_tabelle`: ricariche, scudo speso, copie degli oggetti con quantità e cariche) e la storia la porta accanto allo stato (`{stato, tabelle}`; una voce di prima è solo lo stato). Annullare riscrive lo stato di prima sui portatori (senza riscrivere le ricariche dallo stato) e poi rimette la foto. Una copia di oggetto che la foto non conosce resta (un'azione non crea oggetti). Una ricarica nata dopo l'azione, anche fuori dallo scontro, se ne va con «Annulla».
3664. **I PNG entrano negli scontri** (`png`: [{id, lato}] in avvio e in `aggiungi`), con id «g<id>»; i giocatori non li controllano. L'interfaccia per sceglierli non è fatta.
3665. **La rettifica del Master (D225)** è `POST /api/rettifiche` {portatore, risorsa_id, valore}: il valore diventa quello (tra 0 e il massimo), con la funzione unica delle risorse, senza regole in mezzo; il registro della plancia (chi ce l'ha) e quello del server scrivono «Rettifica del Master». In uno scontro aperto vale dall'azione dopo (lo scontro rilegge). «Al massimo» del Master resta la modifica della scheda.
3666. **Il giocatore non cambia a mano le sue risorse (D225)**: `PATCH /api/characters/{id}` con `resources` è del Master.
3667. **Spariscono `POST /combat/action` (danno, cura, spendi, ripristina) e `DELETE /combat/effects`**, con `status_istanze.assorbi`; restano fine turno, «Nuovo scontro», morte e posizione. La revisione 0058 toglie dai dati le chiavi `cooldowns` ed `effects` di `characters.combat`, che nessuno legge più (D59: non si convertono; si scrive nel registro quante ne toglie).
3668. **«Usa abilità» dalla plancia passa dal nucleo (supera la 3601)**: legge e salva lo scudo speso dalle passive, conta gli usi delle passive (il salvavita, lo scudo esaurito), salva tutte le risorse di ogni bersaglio, gli status di un esemplare, la posizione. La ricarica non si conta più a parte.
3669. **Un PNG senza punti vita** entra nello stato «a terra» (non ha HP): per farlo agire o colpirlo il Master gli dà la risorsa. Nessun caso a parte.

### D234–D237: gli esemplari dell'incontro (3750–3849)

3750. **Un modulo, `app/incontri.py`**, lega l'incontro della Forgia al tavolo: `avvia`, `al_tavolo` / `esemplari_al_tavolo`, `per_lo_scontro`, `turno_successivo`. La rotta `POST /api/forge/encounters/{id}/live` e lo scontro (`routers/scontri.py`) lo chiamano; la voce della libreria la scrive ancora solo `libreria_forgia`.
3751. **Un esemplare nasce in un modo solo** (D234): `creature.fabbrica` (prima `scontri.esemplari`, che ora la chiama), usata da `portatore_motore.creature_da_righe` dallo scontro e dall'«Avvia». All'«Avvia» le righe diventano combattenti come nello scontro (vita, danno e statistiche dalla riga o dalla scala) e il nucleo scrive le risorse degli esemplari (`portatore_motore.salva`, con il massimo sulla riga: D125). Nessuna vita a parte: `live.hp` e le azioni `damage`/`heal` non ci sono più.
3752. **Il legame esemplare → incontro** è `creatura_istanza.incontro_id` (vuoto, foreign key su `forge_entries` con ON DELETE SET NULL: se l'incontro si toglie dalla libreria l'esemplare resta, senza incontro). Revisione `0059`. `scontro_id` diventa «l'ultimo scontro in cui è entrato» (`creature.entra_in_scontro` lo scrive sempre, non solo se è vuoto).
3753. **Al tavolo** (D235) = di un incontro in corso, oppure nello scontro in corso; mai di un incontro chiuso. La lista delle entità mostra quelli vivi (come prima). Un esemplare **senza incontro e fuori dallo scontro in corso non è al tavolo**: prima lo era se non era in nessuno scontro (scelta 3656), ma nessuna strada del programma crea un esemplare così, tranne lo scontro finito il cui id è stato tolto. Gli esemplari che sono membri di un gruppo (D125) non tornano al tavolo da soli: il tempo passa per loro dalle rotte del tempo, come prima.
3754. **Chi non è al tavolo non si sceglie** (D235: «non sono più bersagli»): `gesto.portatore` rifiuta (404 «… non è al tavolo») un esemplare che non è al tavolo, come chi agisce, come bersaglio e nella rettifica del Master, che passa dallo stesso punto. A terra (0 HP) no: si raggiunge ancora con il gesto e la rettifica se è al tavolo (la lista lo nasconde, come prima).
3755. **Sospendere** cambia solo `live.active`: gli esemplari restano con ciò che hanno (vita, status, oggetti). Alla ripresa l'«Avvia» li ritrova (nascono solo se l'incontro non ne ha). Avviare un altro incontro sospende quello in corso, come prima.
3756. **Lo scontro da un incontro** (D236) costruisce i combattenti dalle righe come per ogni creatura (statistiche e attacco della riga, con la scala) ma con l'id dell'esemplare che c'è già, nell'ordine in cui sono nati (le righe di un incontro salvato non cambiano); entrano solo i vivi. Poi il nucleo li **rilegge dalle tabelle** prima di avviare (`PM.rileggi`): la vita è quella dell'esemplare, non quella piena della riga, con status e massimo. In `aggiungi` con `encounter_id` entrano solo quelli che non sono già dentro.
3757. **Uno scontro da un incontro non avviato lo avvia** (risposta tecnica a D236): nascono gli esemplari come con «Avvia», l'incontro diventa quello in corso (e sospende l'altro), e lo scontro li usa. Così c'è una sola strada per far nascere le creature di un incontro. Uno scontro da un incontro sospeso lo riprende.
3758. **«Annulla» dopo aver aggiunto gli esemplari di un incontro** li fa uscire dallo scontro (`scontro_id` vuoto) senza cancellarli: esistevano prima dello scontro (`creature.togli_estranei`). Gli esemplari nati nello scontro da righe scritte a mano si cancellano come prima.
3759. **«Turno successivo»** (D237) chiama `tempo.avanza_tempo` con `rules.TURNO_SECONDI` nel contesto con il flag `turno_scontro` (`risorse.contesto_turno`; senza quel contesto: 409, come il riposo senza il suo) per i PG del gruppo dell'incontro (`data.party`) e i suoi esemplari vivi; la risposta e il registro di ogni PG sono quelli di «Il tempo passa» (`routers/tempo.racconta`). `live.turn` resta il contatore dell'incontro. Non è uno scontro: gli inneschi di inizio e fine turno non scattano (D221). Se è aperto uno scontro **da questo incontro**, «Turno successivo» è rifiutato (409): i turni li conta lo scontro, e i 6 secondi passerebbero due volte.
3760. ~~**Gli esemplari fuori dallo scontro agiscono come prima** (D205): il gesto li carica dal nucleo senza statistiche (i valori predefiniti del motore e l'attacco di base del loro livello), non con i numeri della riga, che valgono solo nello scontro strutturato. Vedi DA_RIVEDERE.~~ Superata da D238: hanno i numeri della scala del loro livello (`serialize.creature_input` porta `scala`, `portatore_motore._valori` e `carica` li danno).
3761. **I dati di prima** (D59): la revisione `0059` toglie la chiave `hp` da `data.live` degli incontri (la Vita per riga) e non la converte: un incontro che era in corso fa nascere i suoi esemplari, a vita piena, al prossimo «Avvia» (o al prossimo scontro). Tornando indietro la colonna si toglie e la Vita per riga non torna.
3762. **La plancia del Master**: nel pannello dell'incontro in corso ogni esemplare ha la sua barra di vita e la «Rettifica» (al posto di «− Vita» e «+ Vita» per riga); il colpo si dà con «Usa abilità» del gruppo, la cui lista si ricarica quando cambia chi è al tavolo. «Prossimo turno» si chiama «Turno successivo» e dice che cosa hanno fatto i 6 secondi (`lib/riposo.righeTurno`).

### D244–D284: le missioni (3850–3949)

Revisione `0060`, passo 1 (il programma, senza le schermate). Le regole sono in [REGOLE/missioni.md](REGOLE/missioni.md); i test in `test_missioni.py`. Domande e ipotesi in DA_RIVEDERE («Missioni (D244–D255), passo 1»).

3850. **Un modulo, `app/missioni.py`**, è il solo che legge e scrive le tabelle delle missioni; le rotte stanno in `routers/missioni.py` (`/api/missioni`). Il tempo (`app/tempo.py`), il diario (`routers/journal.py`) e le richieste (`app/decisioni.py`) passano da lui.
3851. **Le tabelle** (revisione `0060`): `missione` (la definizione), `missione_allegato`, `missione_partecipazione`, `missione_membro`, `missione_obiettivo`, `missione_finale`, `missione_condizione`, `missione_ricompensa`, `missione_conoscenza`. Tutto per id, con le foreign key; nessun nome indica un'entità.
3852. **Gli allegati** (D244) sono righe con un'entità sola fra un PG, un PNG, un esemplare di creatura e una **voce del catalogo** (una specie del Bestiario, un oggetto, un titolo, un dio: ogni voce è già un'entità con un tipo). Una volta per missione (vincoli unici). Tolto il PG, il PNG o l'esemplare, l'allegato se ne va con lui; le voci non si cancellano. **I luoghi non sono ancora entità**: avranno la loro colonna nello stesso vincolo.
3853. **L'origine** (D244) è un PG, un PNG o il Mondo (nessuno dei due); `origine_nome` tiene il nome di allora, così se il PG o il PNG si elimina (la colonna diventa vuota) la missione mostra «non c'è più» e non «il Mondo».
3854. **Obiettivi e finali stanno sulla definizione (modello) o su una partecipazione**, esattamente uno dei due (vincolo `proprietario`). All'apertura i modelli si **copiano** nella partecipazione, con le condizioni (riportate sugli obiettivi copiati), le ricompense probabili e la scadenza piena; da lì sono della partecipazione: aggiunte in corso d'opera (D245), spunte e rivelazioni non toccano il modello né le altre partecipazioni. Le righe di «chi conosce» del modello non si copiano.
3855. **Il titolare** (D244) è esattamente uno fra un PG e un gruppo (vincolo `titolare`); gilde e regni entreranno nello stesso vincolo con la loro colonna (nessuna tabella finta). Eliminato il PG o il gruppo, le sue partecipazioni se ne vanno con lui, anche quelle chiuse.
3856. **I due limiti** (D244): `max_chiusure` conta le partecipazioni chiuse con un finale **che non è un fallimento** (la taglia presa da uno che poi fugge resta libera); `max_per_titolare` conta **tutte** le partecipazioni di quel titolare, aperte e chiuse (la chiamata alle armi non si rifà, nemmeno dopo un fallimento). Aprirne una oltre un limite è rifiutato (409). Due partecipazioni aperte della stessa taglia: chiusa la prima con successo, la seconda si chiude solo con un fallimento (409 altrimenti).
3857. **Lo stato di una partecipazione** è aperta o chiusa; **il finale raggiunto** è `missione_finale.raggiunto_at` (una colonna «finale» sulla partecipazione farebbe una foreign key circolare). Il fallimento è un campo del finale (`fallimento`, D247), non uno stato.
3858. **Chiudere è del Master** (`POST …/partecipazioni/{id}/chiudi` con il finale): rifiutato (409) se una condizione non è spuntata, se il finale è scaduto, se la partecipazione è già chiusa. Spuntare l'ultima condizione **non chiude da sola**: alla chiusura il Master sceglie le ricompense vere (D252). Ogni finale dice se è `pronto` (aperto e con le condizioni spuntate). Un finale senza condizioni è sempre pronto (di solito il fallimento).
3859. **Il conteggio di un obiettivo è descrittivo**: arrivare a «3 di 3» non spunta; spunta il Master (D246).
3860. **Una partecipazione chiusa non cambia più** (409 su obiettivi e finali): il resoconto l'ha registrata.
3861. **La missione successiva** (D247): chiudendo con un finale che ne apre una, si apre per lo stesso titolare (un gruppo con la stessa scelta di chi incassa). Se un limite la impedisce, la chiusura resta e `note` dice perché la successiva non si è aperta.
3862. **Il committente** (D246) è un PG, un PNG, il Mondo (`committente_mondo`) o nessuno, con il nome di allora (`committente_nome`). Il Master lo cambia quando qualcuno eredita il finale (D249).
3863. **Il committente morto** (D249): un PNG è morto se la sua scheda (app/png) lo dice per la partita della campagna. Un PG non muore per sempre nel programma (la morte è un esito con i suoi status), quindi per un PG conta solo l'eliminazione. Un committente eliminato resta come nome («assente») e dà lo stesso avviso.
3864. **Il tempo di un finale** (D248). Non c'è un orologio di gioco globale: il tempo passa per i portatori (D15). Ogni finale con scadenza ha i suoi `secondi_rimasti`, e la partecipazione i suoi `secondi_trascorsi`. Una **reazione al passaggio**, nuova in `app/tempo.py` (`registra_passaggio`), scatta **una volta per chiamata** di `avanza_tempo`, dopo le reazioni dei portatori: ogni partecipazione aperta il cui titolare è fra chi il tempo lo passa (il PG stesso; per un gruppo, uno qualsiasi dei suoi membri adesso) aggiunge i secondi una volta sola, anche se passano sei membri, e i finali aperti scalano. A zero: `scaduto_at`, si chiude solo quel finale.
3865. **Quali passaggi contano**: ogni strada di `avanza_tempo` («Il tempo passa», il riposo, la fine turno sulla scheda, il «Turno successivo» dell'incontro). I turni dello scontro strutturato non passano da lì (il motore fa scalare in proprio) e non scalano le missioni; la fine turno sulla scheda è un passaggio per ogni PG che la preme (6 secondi a testa). Vedi DA_RIVEDERE.
3866. **Gli avvisi** (D248, D249) si calcolano in lettura (`GET /api/missioni/avvisi`, e in `GET /api/missioni` per il Master), per ogni partecipazione aperta: un finale scaduto finché il Master non lo segna visto (`scadenza_vista`); nessun finale aperto, **evidente** se c'erano finali e sono scaduti tutti (normale se la partecipazione non ne ha ancora); il committente di un finale aperto morto o sparito.
3867. **Ridare tempo**: il Master scrive `secondi_rimasti` (o una scadenza nuova, che riparte piena) e un finale scaduto torna aperto.
3868. **Chi conosce** (D250) si calcola con una regola di partenza; le righe di `missione_conoscenza` sono solo le **eccezioni**, per un PG: «conosce» (vero) o «non conosce» (falso); null le toglie. Una missione: i PG titolari di una sua partecipazione (il PG, o i PG membri del gruppo adesso), il PG che l'ha aperta, tutti se `pubblica`. Un obiettivo o un finale: chi conosce la missione e, se è di una partecipazione, ne è titolare; uno segreto non rivelato nessuno. Una riga vince sulla regola; per un obiettivo o un finale serve anche conoscere la missione. Chi conosce è sempre un PG: i giocatori vedono attraverso i loro PG.
3869. **Al giocatore** arriva solo ciò che i suoi PG conoscono: le missioni, i loro obiettivi e finali, e solo le partecipazioni di cui un suo PG è titolare; niente resoconto, niente righe di conoscenza; la missione successiva che non conosce non si nomina. Una missione che non conosce dà 404, come se non esistesse.
3870. **Il capogruppo** (D251) è un segno sulla riga del membro (`gruppo_membro.capogruppo`: vero o vuoto), non una colonna del gruppo che indica un membro (sarebbe una foreign key circolare). Il vincolo unico su (gruppo, capogruppo) ne ammette uno per gruppo; chi esce dal gruppo smette di esserlo perché la sua riga se ne va. Lo sceglie il Master (`PATCH /api/gruppi/{id}` `capogruppo`).
3871. **Chi incassa** (D251): all'apertura e alla chiusura si fotografano i membri del titolare (`missione_membro`, per id con il nome di allora). Per un gruppo il cui party è cambiato, chiudere senza la scelta (`incassano`: apertura o chiusura) è rifiutato (409); la scelta si dà all'apertura, dopo (PATCH) o alla chiusura. Un PG titolare incassa lui.
3872. **Le ricompense** (D251, D252) sono una tabella sola: le probabili di un finale e le vere di una partecipazione. Un testo e/o una voce del catalogo per id, la rarità, la quantità, «per ciascuno» o «una sola». **Che tipo di ricompensa è lo dice la voce** (o il testo): nessun elenco chiuso di tipi (D119).
3873. **Il resoconto** (D252) è scritto alla chiusura: finale, numero di obiettivi e quelli fatti, segreti e segreti rivelati (obiettivi e finali, per id), finali scaduti, secondi impiegati, chi incassa, capogruppo. È una fotografia; le righe restano nelle loro tabelle.
3874. **Le ricompense non si danno da sole** (D252: il Master sceglie): darle passa dalle rotte che ci sono (oggetti, titoli, talenti, status, abilità). Darle dalla chiusura chiederebbe un «dai» per ogni tipo di voce. Vedi DA_RIVEDERE.
3875. **D253 non è fatto**: una concessione ha per fonte una voce del catalogo (`concessione.fonte_id`) e una missione non lo è. Il punto di estensione è `missioni.titolari_aperti` (chi detiene una missione aperta: ciò che `concessioni.registra_fonte` chiede a una fonte). Domanda in DA_RIVEDERE.
3876. **La proposta del giocatore** (D254) è il tipo di decisione `missione` (vincolo di `tickets`, revisione `0060`), con il contenuto `{pg_id, titolo, descrizione, rarita, livello_consigliato}`. Si propone da `POST /api/missioni/proposte`, con i tetti delle richieste. Accettata, anche modificata: nasce la missione con origine il PG e una partecipazione aperta per lui; poi il Master la struttura.
3877. **Il diario** (D255): un allegato `quest` è l'id di una missione fra quelle che il PG della pagina conosce (senza PG: quelle che conosce uno dei PG dell'autore; il Master: tutte), con titolo e rarità di adesso. Un allegato già salvato, anche una quest per nome di prima, resta com'era (come titoli e oggetti).
3878. **Le quest di prima** (D59): la revisione `0060` toglie `characters.quests` e `campaigns.open_quests` senza convertirle; il registro dice quante se ne perdono. `quests` nel PATCH della scheda è un 422 «non esiste più»; `PATCH /api/campaign/quests/{id}` non c'è più; la campagna (anche nella plancia) non ha più `open_quests`. Tornando indietro le due colonne tornano vuote, le missioni si perdono (con il registro), le richieste `missione` diventano richieste di contenuto.
3879. **I dati di esempio**: tre missioni al posto delle quest di prima: «Il Wyrm che non brucia» presa da Kelvin (un obiettivo a conteggio 2 di 3, uno segreto, un finale con l'uovo come ricompensa probabile, committente Marta), «Ambasceria a Qadesh» presa da Eric, «Taglia su Dante» pubblica, una sola chiusura, scadenza di 24 ore, che Dante non conosce.
3880. **Eliminare una missione** toglie anche le sue partecipazioni, chiuse comprese; un finale di un'altra missione che la apriva non apre più nulla. **Annullare una partecipazione** (DELETE) la toglie con i suoi obiettivi e finali: serve a correggere un'apertura sbagliata.
3881. **Il frontend** compila con le modifiche minime: la tab «Quest» della scheda, la tabella «Quest aperte» dell'Area Master e il pannello «Quest aperte» della plancia sono tolti; negli allegati del diario la voce si chiama «Missioni». Le schermate delle missioni sono i passi 2 e 3.

Passo 1b (D256–D267), revisione `0061`; test in `test_missioni_1b.py` (e quelli di `test_missioni.py` riscritti, che lo dicono nel loro testo). Domande e ipotesi in DA_RIVEDERE («Missioni, passo 1b (D256–D267)»). Le scelte 3859, 3861, 3864, 3865, 3867, 3874, 3875 e la parte di 3855 e 3880 sulle partecipazioni chiuse sono superate da quelle qui sotto.

3882. **D256, D257 e D260 confermano il passo 1** (scelte 3856, 3858, 3854): nessun codice nuovo, un test per ognuna.
3883. **Il conteggio pieno spunta** (D258): in una partecipazione, quando il conteggio o il totale cambiano e l'obiettivo passa da non pieno a pieno, si spunta; anche un obiettivo aggiunto già pieno e quello copiato pieno all'apertura. Un obiettivo che era già pieno non si rispunta da solo: il Master che ha tolto la spunta la ritrova tolta finché il conteggio non torna a riempirsi; la spunta mandata nella stessa modifica vince sul conteggio. Il modello non si spunta.
3884. **La missione successiva la conferma il Master** (D259): chiudere non apre più nulla. La partecipazione chiusa ha `successiva` (vuota = da decidere, `aperta`, `scartata`); finché è vuota e il finale raggiunto apre una missione, c'è l'avviso `missione_successiva` («è pronta la missione successiva»). `POST …/partecipazioni/{pid}/successiva` la apre per lo stesso titolare, com'è adesso (il Master la ritocca prima con le rotte di sempre), o la scarta; i limiti valgono come per ogni apertura. Se il titolare non c'è più: 409.
3885. **L'orologio della campagna** (D261) è `campaigns.ora_gioco`, in secondi di gioco; lo legge e lo muove solo `app/tempo.py` (`ora_di_gioco`, `avanza_orologio`), e chi ne dipende si registra con `registra_orologio` (le missioni). **Chi lo muove** è chi tiene il tempo del tavolo: «Il tempo passa» del Master, il «Riposo del gruppo», il «Turno successivo» di un incontro (6 secondi), lo scontro strutturato (6 secondi per ogni round passato, contati dove si salva lo stato, così vale per ogni strada che fa passare i turni; «Annulla» non lo riporta indietro). **La fine turno sulla plancia di un PG non lo muove**: è il turno di un solo personaggio, che il giocatore preme per conto suo; sei giocatori che la premono nello stesso round farebbero passare al mondo 36 secondi invece di 6. `avanza_tempo` resta il tempo dei portatori e non lo muove: lo fa chi chiama. La reazione al passaggio della scelta 3864 non c'è più.
3886. **La scadenza è un'ora dell'orologio** (D261): `missione_finale.scade_a` al posto di `secondi_rimasti`; all'apertura è l'ora di allora più `scadenza_s`. `secondi_rimasti` si calcola in lettura. Ogni volta che l'orologio avanza (e quando il Master cambia una scadenza o apre una partecipazione) i finali aperti la cui ora è passata sono scaduti. Il Master che ridà tempo (`secondi_rimasti`, o una scadenza nuova) la fa partire da adesso; zero secondi = scade adesso.
3887. **Il tempo impiegato** (D252, D261) è `chiusa_ora − aperta_ora` (o adesso, se aperta): le due ore dell'orologio sulla partecipazione al posto di `secondi_trascorsi`.
3888. **Il calendario** (D261) è un contratto: `tempo.calendario(secondi)` è il solo punto che dirà che giorno è; oggi ritorna `{secondi}`, e le API lo mostrano accanto a ogni scadenza (`calendario`).
3889. **Le ricompense si consegnano** (D262) con `richieste_catalogo.dai_voce`: il `dai` che ogni tipo di voce registra per la richiesta di una voce del catalogo (la stessa strada di una richiesta accettata), più le abilità, che si danno ma non si propongono da lì (`SOLO_DAI`, `pg_abilita.dai`). Il tipo che si dà in più copie lo dichiara (`quantita`: l'oggetto); per gli altri la quantità non conta (nota). Ogni consegna è in un punto di salvataggio: se non si può dare (la ha già, il tipo non si dà a un personaggio) resta registrata con il motivo e la chiusura va avanti. Ricevono i PG: un PNG o un esemplare fra chi incassa ha una nota. «Una sola» va al capogruppo se è un PG, o al PG titolare; un gruppo senza capogruppo PG con una ricompensa «una sola» con una voce: 409. Il resoconto ha `consegne`. Chi la dà è il Master che agisce (D151).
3890. **La storia** (D263): `missione_partecipazione.missione_id`, `pg_id`, `gruppo_id` sono `SET NULL`, con il titolo e il nome di allora (`missione_titolo`, `titolare_nome`, scritti all'apertura e alla chiusura); i vincoli ammettono una partecipazione senza missione o senza titolare solo se è chiusa. **Il punto unico** è al salvataggio (`missioni._eliminati`, `before_flush`): chiunque elimini un PG, un gruppo o una missione, le partecipazioni aperte se ne vanno con lui e le chiuse prendono il nome; il database poi svuota le colonne. Eliminare un gruppo o una missione passa prima da `titolare_eliminato` ed `elimina`, che tolgono anche ciò che la missione concedeva ai membri. I membri fotografati (`missione_membro`) diventano `SET NULL` e restano con il nome. Le chiuse di una missione eliminata sono nello `storico` dell'elenco del Master.
3891. **Le fonti fuori dal catalogo** (D264): `concessione.missione_id` accanto a `fonte_id`, esattamente una (vincolo `fonte`). Un tipo di fonte si registra con la sua `colonna`, il suo `nome` e, se vale, `solo_vincolate`; il motore indica una fonte con `(colonna, id)` (`_chiave`, `_chiave_riga`, `_dove`) e non chiede mai quale sia. Scrivere le concessioni (`imposta`, `aggiungi_bonus`) accetta una `FonteEsterna` al posto della voce. Da dove viene un'abilità: `fonte_id` vuoto, `fonte_tipo` = `missione`, `fonte` = il titolo, `fonte_esterna` = {tipo, id}. **Un dungeon o un evento** saranno una colonna in più nel vincolo e una `registra_fonte`.
3892. **La missione come fonte** (D253): le concessioni stanno sulla definizione (una per missione, non per partecipazione). La detiene chi tiene una sua partecipazione aperta: il PG titolare, i PG e i PNG membri del gruppo titolare (un esemplare non ha abilità del catalogo). Sono sempre vincolate (D124: `solo_vincolate`, proposta vincolata; «non vincolata» è 422), quindi un oggetto non si concede (si darebbe per sempre: è una ricompensa). Gli status si leggono da sé; le abilità (le passive) hanno la loro istanza da `allinea`, chiamato all'apertura, alla chiusura, all'annullamento e quando qualcuno entra in un gruppo o ne esce (`gruppi._missioni_cambiate`). La rotta è `PUT /api/missioni/{id}/concessioni`.
3893. **D265 è un contratto** (nessun codice): la morte definitiva di un PG entrerà dove oggi entra la sua eliminazione. Per le missioni: il committente (`_committente_api`, oggi `vivo` è sempre vero per un PG presente) e le partecipazioni (`_eliminati`: un PG morto per sempre non si elimina, quindi le sue partecipazioni aperte diventeranno un avviso invece di sparire). Per i legami: la cancellazione di oggi è in `routers/characters.py` (`delete_character`).
3894. **Chi conosce può essere un gruppo** (D266): `missione_conoscenza.gruppo_id` accanto a `pg_id`, esattamente uno (vincolo `soggetto`), con i suoi vincoli unici. La riga vale per i membri PG del gruppo di adesso; la riga del PG vince su quella del suo gruppo. Gilde e regni avranno la loro colonna nello stesso vincolo.
3895. **Condividere** (D267) è una tabella sua, `missione_offerta`, e non una richiesta di decisione: le richieste vanno a chi decide (il Master, D13), qui decide il giocatore del PG che la riceve. Offre il giocatore di un PG che tiene la partecipazione aperta (titolare o membro del gruppo titolare), al PG di un altro giocatore che non la tiene già; una sola offerta aperta per partecipazione e PG. Accettata nasce la partecipazione del PG con `apri` (i limiti della missione valgono), **copiata da quella di chi la offre e non dal modello**: tutti gli obiettivi e i finali, ma quelli che chi la offre non conosce arrivano come segreti non rivelati (il Master li vede tutti e li rivela quando vuole), e quelli che conosce arrivano visibili; il progresso si rifà (niente spunte, conteggi a zero); le scadenze sono le stesse ore dell'orologio. Se intanto la partecipazione di chi la offre si è chiusa: 409.
3896. **La revisione 0061** porta i valori sull'orologio fermo a 0 (`scade_a` = i secondi che restavano, `aperta_ora` = meno i secondi trascorsi), così scadenze e tempo impiegato non cambiano. Tornando indietro si perde, con il registro, ciò che la 0060 non sa tenere (offerte, righe di gruppo, partecipazioni chiuse senza missione o titolare, concessioni delle missioni: le abilità che davano restano ai PG come loro).
3897. **Il frontend** non cambia: compila, e le schermate restano dei passi 2 e 3.

Passo 1c (D268–D274), revisioni `0062` (solo dati) e `0063`; test in `test_missioni_1c.py` (e quelli riscritti di `test_missioni.py`, `test_missioni_1b.py` e `test_d80_d82.py`, che lo dicono nel loro testo). Domande e ipotesi in DA_RIVEDERE («Missioni, passo 1c (D268–D274)»). La parte di 3885 su «Annulla», la parte di 3892 sui PNG membri, la parte di 3889 e 3895 superate da D271 e D274 sono sostituite da quelle qui sotto.

3898. **La reazione all'orologio guarda l'ora, nei due versi** (D248, D269, D270): `missioni._all_orologio` dice come stanno le scadenze a quell'ora. Un finale aperto la cui ora è passata scade; un finale scaduto la cui ora è tornata nel futuro (l'orologio è andato indietro) si riapre, con `scadenza_vista` da rifare. Solo nelle partecipazioni aperte e per i finali non raggiunti: ciò che il Master ha chiuso resta chiuso, in tutti e due i versi. Le reazioni ricevono solo l'ora nuova (`fn(db, ora)`), come prima; l'orologio va avanti con `avanza_orologio` e a un'ora qualsiasi con `imposta_orologio`, che passano entrambi da `tempo._sposta`.
3899. **«Annulla» e l'orologio** (D270): la voce della storia di uno scontro porta `orologio`, i secondi che l'azione ha fatto passare al mondo (6 per round, quando ne ha fatto passare); una voce senza tabelle e senza orologio resta lo stato nudo di prima. «Annulla» toglie quei secondi dall'ora di adesso (`imposta_orologio`, mai sotto 0), così la reazione riapre il finale scaduto in quel round. Toglie solo quelli: il tempo che il Master ha fatto passare fuori dallo scontro nel frattempo resta, e il tempo delle azioni uscite dalla storia (`HISTORY_MAX`, le ultime 10) resta passato. Finita la storia «Annulla» è 409 e l'orologio non si muove.
3900. **Lo zero è l'apertura dell'MMO** (D269): `tempo.ORA_DI_PARTENZA` = 100 × 86400 secondi; il seed crea la campagna lì. La revisione `0062` è solo dati: se l'orologio della prima campagna è a 0 lo porta al giorno 100 e sposta della stessa quantità `aperta_ora`, `chiusa_ora` e `scade_a` (le scadenze restano alla stessa distanza dall'adesso); le altre campagne a 0 vanno al giorno 100. Idempotente. Tornando indietro rimette tutto a 0 solo se l'orologio è ancora esattamente al giorno 100 e nessuna ora delle missioni è prima di quel giorno; altrimenti lo lascia (con il registro): per la 0061 è un numero qualunque.
3901. **Il tempo per qualcuno** (D268): `muove_orologio` (vero di partenza) nel corpo di `POST /api/tempo/avanza` e di `POST /api/forge/party/rest`; falso = `avanza_tempo` per i portatori scelti, e l'orologio resta. Il «Turno successivo» di un incontro e i round dello scontro non hanno la scelta: sono il tempo del tavolo.
3902. **Regolare l'orologio** (D269): `PUT /api/tempo/orologio` {ora_gioco, anteprima}, solo il Master (come tutte le rotte del tempo), fra 0 e `tempo.ORA_MAX` (mille anni). Non è tempo vissuto: nessun portatore rigenera o scala. Prima di cambiare calcola le scadenze attraversate (`missioni.scadenze_attraversate`: avanti quelle che scadono, indietro quelle che si riaprono, solo nelle partecipazioni aperte) e le rende con il testo dell'avviso (`avviso_scadenze`); con `anteprima` non cambia nulla.
3903. **Condividere** (D274). **Chi**: il PG del giocatore che ha accesso alla partecipazione aperta (`_Lettore.accede`): la tiene (titolare o membro del gruppo titolare) o è **committente** di un suo finale. Per avere quell'accesso il committente PG conosce la missione (un finale del modello o di una partecipazione lo nomina) e, della partecipazione che giudica, ciò che un titolare conosce (non i segreti non rivelati); la vede nella sua lista, senza poterla toccare. **A chi**: `missione_offerta.a_pg_id` oppure `a_gruppo_id` (vincolo `destinatario`); a un PG di un altro giocatore che non la tiene già, o a un gruppo che non ne è già il titolare (anche il gruppo di chi condivide). L'offerta a un gruppo la decide un qualsiasi giocatore che vi ha un PG (o il Master), e la partecipazione nata è del gruppo. `DESTINATARI` è il punto di estensione: il PNG immortale (D271) e il regno (chi ne ha la facoltà estende il mandato) sono contratti, ognuno con una colonna nel vincolo. **Il progresso**: `con_progresso` copia spunte e conteggi della partecipazione condivisa all'accettazione (poi ognuna va per conto suo); senza, da capo. **I segreti**: si copia tutto; un segreto resta segreto, rivelato per chi riceve solo se chi condivide lo conosce; ciò che chi condivide non conosce arriva segreto e non rivelato.
3904. **Gli immortali** (D271): `missioni.immortale(x)` è la sola domanda «le missioni sono sue?»; oggi vero per un PG. Lo chiedono chi incassa (alla chiusura: i membri all'apertura e adesso sono solo gli immortali, quindi un PNG che entra o esce non chiede la scelta di D251), chi detiene una missione o una partecipazione come fonte di concessioni (`_detenute`, `_detentori`, e le loro gemelle della partecipazione) e il giocatore, che legge solo attraverso i suoi PG. L'istantanea dei membri resta completa (è storia). **Contratto, il PNG immortale**: entrerà in `immortale` con il dato che lo dice (oggi nessuna colonna); chi lo chiede lo seguirà.
3905. **La durata di uno status dato** (D272): un tipo di voce dichiara `durata` (`TipoVoce`, lo status) e il suo `dai` accetta `durata_s`; `dai_voce` la passa. Senza, vale la durata suggerita dallo status del catalogo (ereditata, `applicazione.durata`), perenne solo se lo status non ne suggerisce una; una suggerita «finché l'origine lo mantiene» resta addosso (nessuno la mantiene), con una nota. È la stessa strada della richiesta di una voce accettata, che quindi cambia allo stesso modo. `missione_ricompensa.durata_s` (vuota = la suggerita) si accetta solo per una voce che dura (`richieste_catalogo.a_durata`), altrimenti 422; si copia dal finale modello alla partecipazione e arriva con la consegna.
3906. **La storia per il giocatore** (D263, decisa dall'autore come dettaglio): `GET /api/missioni` dà al giocatore `storico`, le partecipazioni chiuse rimaste senza missione di cui un suo PG era titolare (lui o il suo gruppo) o fra i membri all'apertura o alla chiusura. Ciò che conosce lo dice `_LettoreStorico`: la missione non c'è più, quindi vale la riga di chi conosce (del PG o del suo gruppo), altrimenti non segreto o rivelato. Senza il resoconto, che è del Master.
3907. **Una sola partecipazione come fonte** (D273): `concessione.partecipazione_id` accanto a `fonte_id` e `missione_id`, esattamente una (vincolo `fonte`), CASCADE con la partecipazione. Il tipo di fonte `partecipazione` si registra come la missione (`solo_vincolate`, proposta vincolata), con `nome` = «titolo (titolare)»; la detengono gli immortali titolari della partecipazione finché è aperta. La rotta è `PUT /api/missioni/partecipazioni/{pid}/concessioni` (409 su una chiusa); il Master la vede in `concessioni` della partecipazione. Chiusura, annullamento ed entrata o uscita da un gruppo riallineano come per la missione; l'annullamento chiede prima se la partecipazione concedeva, perché le sue concessioni se ne vanno con lei.
3908. **La revisione 0063** aggiunge `concessione.partecipazione_id`, `missione_ricompensa.durata_s`, `missione_offerta.a_gruppo_id` e `con_progresso` (`a_pg_id` diventa facoltativo); nessun dato si converte. Tornando indietro si perde, con il registro, ciò che la 0062 non sa tenere: le concessioni delle partecipazioni (le abilità che davano restano ai PG come loro, come nella 0061), le durate delle ricompense, le offerte a un gruppo, la scelta del progresso.
3909. **Il frontend** non cambia: compila, e le schermate restano dei passi 2 e 3.

Passo 2 (le schermate del Master), nessuna revisione; test in `frontend/tests/missioni.test.ts` e `backend/tests/test_missioni_2.py`. Domande e ipotesi in DA_RIVEDERE («Missioni, passo 2 (schermate del Master)»).

3910. **Le voci per l'editor**: `GET /api/missioni/voci` (Master) → `{voci: [{id, nome, tipo, tipo_nome, si_da, quantita, durata}], concedibili}`. Ogni voce non archiviata, con ciò che il suo tipo dichiara (`richieste_catalogo.si_da`, `a_quantita`, `a_durata`): nessun caso per tipo nello schermo. `tipo_nome` è il nome del modulo del tipo; le abilità, che non hanno un modulo fra le richieste di voci, hanno un'etichetta (`_NOMI_TIPO`). `concedibili` è quello di ogni editor di fonti (`concessioni.per_editor`). La rotta sta prima di `/{mid}`.
3911. **Le ricompense si scelgono fra le voci che si danno** (`si_da`), più quella già scelta; il resto è un testo. Quantità e durata compaiono solo se la voce le dichiara (un oggetto, uno status); la durata vuota è la suggerita (D272).
3912. **Il promemoria** (D255) è `components/missioni/Promemoria.tsx`, in cima alla colonna di destra della plancia (`data-sec="altro"` sul telefono, con il pallino sulla barra quando c'è un avviso `evidente`). Legge `GET /api/missioni` ogni 15 secondi (`usePolling`); una riga per partecipazione aperta, aperta una alla volta. Ogni modifica sostituisce la missione con quella della risposta e rilegge l'elenco (avvisi e orologio).
3913. **L'orologio sullo schermo** è «Giorno N · hh:mm»: N = secondi ÷ 86.400 (giorno 0 = l'apertura dell'MMO, D269), l'ora del giorno su 24 ore (`lib/missioni.ts`, `testoOrologio`, `secondiOrologio`). È solo come si legge: il calendario resta un contratto del server (D261). «Regola» chiama `PUT /api/tempo/orologio` con `anteprima`, mostra le scadenze attraversate, poi conferma con la stessa ora; cambiando giorno o ora l'anteprima si rifà.
3914. **Nuova missione in tre secondi** (D244): due chiamate, `POST /api/missioni` (titolo e origine) e `POST …/partecipazioni` (il titolare). Se la seconda è rifiutata la missione resta, senza partecipazioni, nell'editor. *Corretta da D275 (scelta 3936): il modulo chiede anche la rarità.*
3915. **L'editor** è la pagina `pages/Missioni.tsx`, rotta `/master/missioni`, scheda «Missioni» di Campagna. `?m=<id>` sceglie la missione, `&p=<id>` apre una sua partecipazione (dal promemoria, dagli avvisi e dalla richiesta accettata). Elenco e scheda sono quelli del catalogo (`Elenco`, `Scheda`).
3916. **Una partecipazione si mostra con un componente solo** (`PartecipazioneVista`), compatto sulla plancia e pieno nell'editor (modificare e togliere obiettivi e finali, chi incassa, concessioni della partecipazione, annullare).
3917. **«Pronto» è un quarto stato sullo schermo**: un finale `aperto` con `pronto` vero si mostra «pronto» (`statoVisto`); lo dice il server.
3918. **La chiusura** (D252, D257, D262) è una finestra (`Chiusura`, il `dialog` della chiusura dell'incontro): le ricompense vere partono dalle probabili (`ricompenseProposte`); per un gruppo «chi incassa» si chiede, obbligatorio se il party è cambiato secondo i PG (`partyCambiato`, D271), guardando i membri di adesso da `/api/gruppi`; il giudice resta il server (409). L'esito mostra `consegne` e il `resoconto` della partecipazione chiusa.
3919. **La scadenza nel modulo di un finale**: per il modello è la durata dall'apertura (`scadenza_s`); per un finale di una partecipazione che ha già una scadenza è «il tempo che resta» da adesso (`secondi_rimasti`), altrimenti una scadenza nuova (`scadenza_s`, che parte da adesso). Vuota = nessuna scadenza. Si manda solo se toccata.
3920. **Le concessioni di una missione e di una partecipazione** usano l'editor di ogni fonte (`ConcessioniEditor`) con le sole abilità e status (un oggetto si darebbe per sempre: è una ricompensa) e la proposta vincolata; una non vincolata è fermata dallo schermo prima del 422 del server.
3921. **Chi conosce** è un modulo solo: che cosa (la missione, gli obiettivi e i finali del modello e delle partecipazioni aperte), chi (un PG o un gruppo), conosce o no; «✕» su una riga torna alla regola di partenza (`conosce: null`).
3922. **Il capogruppo** (D251) si sceglie in Catalogo → Gruppi, solo per un gruppo già creato, fra i membri spuntati nel modulo (un non PG è segnato: non incassa); si manda solo se cambia, dopo i membri (come fa la rotta).
3923. **«Muove anche l'orologio del mondo»** (D268) è una casella in «Il tempo passa» e nel «Riposo del gruppo», spuntata di partenza (anche a ogni nuova apertura del riposo); tolta, il client manda `muove_orologio: false`.
3924. **La proposta di missione** (D254) nella pagina delle Richieste ha il suo riquadro (per chi, titolo, rarità, livello, descrizione) e il suo modulo di modifica (titolo, descrizione, rarità, livello: il resto del contenuto resta); dopo la decisione mostra il contenuto deciso e il collegamento all'editor.
3925. **Le classi CSS delle missioni** hanno il prefisso `mi-` (`styles/missioni.css`): `ms-` è già dell'Area Master.

Passo 3 (le schermate del giocatore e il diario; D275), revisione `0064`; test in `backend/tests/test_missioni_3.py` (e `test_missioni.py` riscritto, che lo dice nel suo testo) e `frontend/tests/missioni_giocatore.test.ts`. Domande e ipotesi in DA_RIVEDERE («Missioni, passo 3 (giocatore e diario)»). La scelta 3914 è corretta da D275.

3926. **La rarità è necessaria** (D275): creare una missione (`POST /api/missioni`) senza rarità, o toglierla (`PATCH` con `null`), è un 422 con il messaggio `RARITA_NECESSARIA`; lo schema (`MissioneIn`) la lascia facoltativa solo perché il rifiuto dica il motivo con parole sue. Proporre una missione senza rarità è un 422; accettarne una che non ce l'ha (una richiesta di prima, o ritoccata togliendola) è un 422 che dice di sceglierla con «Accetta con modifiche» (`_esegui_proposta`). `ContenutoMissione` la tiene facoltativa perché una richiesta di prima si legga ancora.
3927. **La revisione 0064**: una missione rimasta senza rarità prende «comune», la più bassa, con il registro (quante e quali, da riguardare); poi `missione.rarita` è NOT NULL e il vincolo `rarita` non ammette il vuoto. Idempotente; tornando indietro la colonna torna facoltativa e nulla si perde. I dati veri si cancellano all'hosting (D59); nella copia dei dati di oggi le missioni sono zero.
3928. **Le missioni di un PG**: `GET /api/missioni?pg_id=` dà ciò che conosce quel PG soltanto (le missioni, le sue offerte, la sua storia), con la stessa regola del giocatore (D250); il PG di un altro giocatore è un 404. Anche il Master lo chiede, dalla scheda del PG: vede come il giocatore, senza resoconti, chi conosce e avvisi.
3929. **A chi si offre**: `GET /api/missioni/destinatari` (ogni utente) dà i PG degli altri giocatori, con il nome del giocatore, e i gruppi: solo i nomi, il resto lo controlla `…/condividi`. Prima il giocatore non aveva un elenco dei PG degli altri.
3930. **L'orologio anche al giocatore**: `GET /api/missioni` dà `ora_gioco` a chiunque (D261: è la stessa per tutti); il giocatore leggeva già `scade_a` dei finali che conosce.
3931. **La tab «Missioni» della scheda** (`components/missioni/Giocatore.tsx`, `MissioniPg`): sopra le offerte da decidere («Accetta», «Rifiuta») e quelle fatte («Ritira»); poi «In corso», «Da committente» (D274, `ruoloDi`), «Conosciute» (missioni senza una partecipazione che il PG veda, una taglia affissa), «Storia» (le chiuse, anche delle missioni eliminate, dalla più recente; `vistaPg`). Una riga per partecipazione (titolo, rarità, chi la fa, obiettivi fatti, la scadenza più vicina: `prossimaScadenza`) che si apre su descrizione, committenti, obiettivi e finali con le loro ricompense probabili; il dettaglio nel tooltip. Il numero sulla tab sono le missioni in corso; le offerte da decidere sono un numero in evidenza (`TabDef.badge`). `?tab=missioni` apre la scheda su quella tab (la barra delle tab scorre fino a lei). Al giocatore «pronto» si dice solo di un finale con condizioni che non è un fallimento: un finale senza condizioni resta «aperto». Il Master la vede come il giocatore, con «Apri nell'editor» e senza i comandi del giocatore.
3932. **Sulla plancia del PG** una finestra «Missioni» (`MissioniPlancia`; sul telefono nella sezione «Tiro»): le missioni in corso con gli obiettivi fatti, in sola lettura, e quante offerte aspettano; il resto è nella scheda. Senza missioni in corso né offerte la finestra non c'è.
3933. **Proporre** (D254, D275): `ProponiMissione` (per quale PG, titolo, rarità, livello, descrizione, motivazione) dalla tab della scheda, per quel PG, e dalle Richieste («＋ Proponi una missione», accanto a «Proponi una voce del catalogo»).
3934. **Condividere** (D267, D274): «Condividi» su una partecipazione aperta, con un menu (i gruppi, tranne quello che la tiene; i PG degli altri giocatori, con il nome del giocatore) e «con il mio progresso»; offre il PG della scheda. Le regole (chi ha accesso, i limiti, i doppioni) restano del server.
3935. **Il diario** (D255) non cambia nel backend: gli allegati per id fra le missioni che il PG conosce ci sono dal passo 1 (scelta 3877). «Annota nel diario» da una missione apre il compositore con `?char=&missione=&titolo=` (`missioneDaQuery`): la missione allegata per id; il titolo serve solo a mostrarla prima della fotografia del server.
3936. **Le schermate del Master per D275**: «+ Nuova» del promemoria e l'editor chiedono la rarità (`SceltaRarita` senza voce vuota: «Scegli la rarità…», non sceglibile); le missioni non hanno più il segno «?». Una proposta senza rarità nelle Richieste si accetta solo con «Definisci e accetta».

Le risposte del 02/12 (D276–D284), revisioni `0065` e `0066`; test in `backend/tests/test_missioni_4.py` e `test_d282.py` (e quelli riscritti di `test_missioni_1c.py`, `test_missioni_3.py`, `test_corner_cases.py` e `test_passo9.py`, che lo dicono nel loro testo), `frontend/tests/missioni_d276_d284.test.ts`. Che cosa cambia al tavolo e le domande nuove in DA_RIVEDERE («Risposte del 02/12 (D276–D284)»). La parte di 3903 sul committente che vede le spunte e su chi decide un'offerta a un gruppo, la parte di 3905 su «finché l'origine lo mantiene» come ricompensa e la parte di 3961 sull'id assurdo sono sostituite da quelle qui sotto; 3931 (le sezioni della tab) è corretta da 3943, 3905 per le ricompense da 3946.

3937. **D276 e D277 confermano 3898 e 3899**: nessun codice nuovo, un test per ognuna (`test_d276_…`, `test_d277_…`).
3938. **Chi decide per un gruppo** (D278) è una funzione sola, `missioni.decidono_per_gruppo`: il giocatore del capogruppo se il capogruppo è un PG (un immortale, D271, con un giocatore); altrimenti, senza capogruppo o con un capogruppo PNG, ogni giocatore che vi ha un PG. La usano l'offerta a un gruppo (`_chi_decide`) e prendersi una missione per il gruppo (D280). Il Master decide sempre. L'offerta lo dice (`decide`: il capogruppo, o null); un membro che la vede ma non la decide riceve un 409 che nomina il capogruppo (chi non la vede: 404, come prima).
3939. **Il report** (D279) è una tabella sua, `missione_report` (revisione `0065`): la partecipazione (CASCADE), chi lo manda (`da_pg_id`, SET NULL con `da_nome`), il committente a cui va (`a_pg_id`, CASCADE), la fotografia `obiettivi` ([{id, testo, spuntato, conteggio, conteggio_totale, segreto}]), la `nota` (fino a 2000 caratteri), l'ora vera e quella dell'orologio (`ora`). È una fotografia: gli obiettivi cambiati o tolti dopo non la cambiano. Lo scrive solo `missioni.manda_report`: `POST /api/missioni/partecipazioni/{pid}/report` {da_pg_id, a_pg_id?, nota}. Lo manda il PG del giocatore che **tiene** la partecipazione aperta (il committente che non la tiene: 422; chi non ci ha accesso: 404; chiusa: 409), al PG committente di un finale che chi manda conosce (non a se stesso); senza `a_pg_id` va all'unico committente PG (più di uno: 422 che li nomina; nessuno: 409). Nella fotografia gli obiettivi che chi manda conosce adesso: un segreto che gli è stato rivelato c'è, uno che non conosce no.
3940. **Ciò che il committente vede** (D279): in `_partecipazione_api`, per i PG di chi guarda (`pgs`), se nessuno la tiene e uno ne è committente la partecipazione è `riferita`: gli obiettivi sono quelli che conosce (come prima) più quelli che l'ultimo report ricevuto gli ha detto, con lo stato del report (senza report: niente spuntato, conteggi a zero), e «pronto» dei finali si calcola da quegli stati. Un giocatore che ha anche un PG che la tiene la vede dal vivo. `report` della partecipazione: il Master tutti; il giocatore quelli mandati o ricevuti dai suoi PG. Il Master che guarda la scheda di un PG (`?pg_id=`) la vede come quel PG.
3941. **Il committente condivide il progresso del report** (D279): in `accetta_offerta`, se chi ha offerto non tiene la partecipazione e l'offerta è `con_progresso`, il progresso copiato è quello dell'ultimo report ricevuto da lui all'accettazione (`apri(..., progresso=…)`: spuntato e conteggio per obiettivo; un obiettivo che il report non nomina parte da zero); senza report, da capo. Il titolare che condivide dà il suo progresso di adesso, come prima.
3942. **Prendersi una missione** (D280): `POST /api/missioni/{mid}/prendi` {pg_id, per_gruppo} (ogni utente). Il PG è suo (404 altrimenti) e conosce la missione (404 altrimenti, come se non esistesse). Titolare: il PG o, con `per_gruppo`, il suo gruppo, se chi chiede decide per il gruppo (3938; altrimenti 409 che nomina il capogruppo). Il titolare non deve averne già una aperta (409); poi `apri`, con i limiti di sempre (D256: `max_chiusure` sulle riuscite, `max_per_titolare` su tutte). Nessuna richiesta al Master: la vede nel promemoria come ogni partecipazione aperta. Ipotesi adottata: il titolare è il PG o il gruppo, a scelta del giocatore (DA_RIVEDERE).
3943. **La tab «Missioni»** (D283, corregge 3931): sezioni «Offerte», «Aperte», «Chiuse» sempre, ognuna con il suo numero (anche zero, con una riga che dice che non c'è nulla); «Da committente» e «Conosciute» solo quando ce ne sono, con il loro numero. Il numero sulla tab resta quello delle aperte, le offerte da decidere il numero dorato.
3944. **Il giocatore e il report** (D279): su una partecipazione aperta che tiene, con un committente PG fra i finali che vede, «Manda un report» apre il modulo (a quale committente, se più di uno; una nota); sotto gli obiettivi i report mandati. Su una partecipazione `riferita` gli obiettivi si intitolano «come ti sono stati riferiti», con i report ricevuti, o una riga che dice che non ce ne sono ancora. Il Master li vede nella partecipazione (promemoria ed editor), dal più recente, con il dettaglio nel tooltip (`ReportElenco`). **«Me la prendo»** (D280) in «Conosciute»: un modulo con «per il mio gruppo» e il pulsante; i limiti e chi decide per il gruppo li dice il server. **Le offerte al gruppo** (D278): ai membri che non le decidono la riga dice «la decide il capogruppo, X» al posto di «Accetta» e «Rifiuta» (`decideIo`).
3945. **L'esito della chiusura resta in vista** (prova al tavolo del 01–02/12): la finestra della chiusura è dentro la riga della partecipazione, e il promemoria (che rilegge l'elenco ogni 15 secondi e mostra solo le aperte) la toglieva con la riga. Ora `Chiusura` avvisa subito chi sta sopra (`onChiusa`): il promemoria e l'editor tengono l'esito in un riquadro (`EsitiChiusure`) finché il Master non lo toglie, e compare anche un messaggio. L'esito dice sempre qualcosa: le consegne («consegnata» / «non consegnabile» con il motivo) o «Nessuna voce del catalogo da consegnare: le ricompense solo testo le dai tu, a voce».
3946. **La durata che una ricompensa deve dire** (D284, corregge 3905 per le ricompense): un tipo di voce che dura dichiara anche `durata_da_chiedere(db, voce_id)` → il motivo per cui la durata va scritta (`TipoVoce`, `richieste_catalogo.durata_da_chiedere`); lo status la registra per una durata suggerita «finché l'origine lo mantiene» (ereditata). Le missioni chiedono solo al tipo, mai «è uno status?» (D119): definire o chiudere una ricompensa con quella voce senza `durata_s` è un 422 con il motivo. `GET /api/missioni/voci` dà `durata_necessaria` per voce, e il modulo delle ricompense la chiede prima di mandare (`erroreDurata`). La richiesta di una voce accettata non cambia (resta la nota di 3905).
3947. **Un id fuori dagli interi di SQLite è un'entità che non c'è** (tecnica (a), corregge 3961): `accesso.per_id(db, modello, id)` risponde None per un id che non è un intero da 1 al più grande intero di SQLite; lo usano `pg_visibile`, `mio_pg`, `pg_esistente`, `png_esistente`, le rotte che leggevano il PG o il PNG da sé (amministrazione, Forgia, archivio dei PNG, razze, legami) e i getter delle missioni. Prima rispondeva 422 «numero fuori intervallo» (il gestore di `OverflowError` di `main.py`, che resta per gli altri numeri), non 500 come diceva la domanda del giro TRIZ; solo la mappa dei legami rispondeva 404. Il test di prima (`test_corner_cases.py`) è riscritto.

D282 (titoli e classi dei PNG), revisione `0066`, nello stesso giro:

3948. **Il possesso di un titolo e di una classe ha il portatore PG oppure PNG** (`pg_titolo.npc_id`, `pg_classe.npc_id`, CASCADE; `pg_id` facoltativo; vincolo `portatore`; unici per (npc_id, voce)), come talenti e devozione. **Il titolo unico** resta unico fra PG e PNG perché `UNIQUE(unico_blocco)` è sulla stessa tabella. `titoli` e `classi` scelgono la colonna dal tipo del portatore (`COLONNA`) e passano dal nucleo `possesso` come prima; le fonti registrate (`_posseduti`, `_detenute`, `_vincolanti`, `_detentori`, `_vincolati`, `_chi_possiede`) contano anche i PNG, così il motore (statistiche che danno, concessioni, passive) legge un PNG come un PG senza cambiare. I possessori del catalogo hanno `tipo` («pg» / «png»). `classi.nomi_attuali` resta dei PG (per id di PG); per un PNG `nome_attuale` legge la sua ultima classe. Il livello a cui un PNG ottiene una classe è il suo `level`.
3949. **Le rotte** sono quelle della devozione: `POST|DELETE /api/titoli/png/{npc_id}[/{titolo_id}]`, `POST /api/classi/png/{npc_id}`, `PATCH|DELETE /api/classi/png/{npc_id}/{classe_id}`, risposta {npc, note} (`rotte.png`, la stessa che ora usa anche la devozione). `npc_out` dà `titoli` e `classi` (come `titoli.di` e `classi.di`). Nell'archivio dei PNG (Area Master) il riquadro «Titoli e classi» accanto alla devozione (`TitoliClassiPng`). **La revisione 0066** ricostruisce le due tabelle tenendo il contatore degli id; idempotente. Tornando indietro si perdono, con il registro, i titoli e le classi dei PNG (ciò che era stato consegnato resta, D80).

### Ottimizzazione TRIZ, giro 2 (3950–3999)

Solo rifattorizzazioni e prestazioni, **nessun cambiamento al tavolo**: le stesse risposte, gli stessi codici di stato, gli stessi messaggi (la serie dei test è la stessa, più `test_memo.py`). Le misure e le domande sono in DA_RIVEDERE («Ottimizzazione TRIZ, giro 2»).

3950. **Una memoria per sessione, `app/memo.py`** (`di_sessione(db, chiave, calcola)`): ciò che si legge spesso e cambia solo quando qualcuno scrive si calcola una volta per sessione del database e si ricorda in `db.info`. È l'unico pezzo: le definizioni delle risorse, che lo facevano a mano (una chiave in `db.info` e sette `db.info.pop` sparsi nelle scritture), ora passano da lì.
3951. **Mai un dato vecchio a chi usa la stessa sessione.** La memoria si svuota a ogni `flush`, alla fine di ogni transazione (commit, rollback, savepoint, chiusura) e a ogni istruzione che non è una lettura (`update`/`delete` scritti a mano). Finché la sessione ha modifiche in sospeso (oggetti nuovi, cambiati o cancellati non ancora scritti: `autoflush=False`) la memoria non si usa e si ricalcola, come prima. Così le scritture del catalogo non devono più ricordarsi di svuotarla.
3952. **Copia o no.** Chi chiama riceve una copia profonda (`copia=True`, il default): può modificarla senza toccare la memoria né gli altri (`status.genitori` lo fa davvero: `modifica` prova una catena nuova sopra l'elenco). Senza copia solo due risultati grandi che nessun chiamante modifica, controllato chiamante per chiamante e scritto nella funzione: le definizioni delle risorse (già prima le stesse per tutti) e quelle degli status (copiarle costava quasi quanto calcolarle: ~2 ms contro ~17).
3953. **Cosa passa dalla memoria**: `status.definizioni` e `status.genitori`, `risorse.definizioni`, `classi._genitori` e `classi.nomi_attuali`; per ogni portatore (chiave con tipo e id) `concessioni.vincolanti` e `concessioni.status_vincolati`, che la scheda di un PG calcolava tre e due volte (statistiche date dalle fonti, modificatori degli status, status addosso). Un portatore non ancora scritto (senza id) non passa dalla memoria.
3954. **Il nome della classe attuale** ha una sola lettura: `classi.nome_attuale` legge da `nomi_attuali` (una query per tutti i PG, ricordata), e gli elenchi di PG (plancia del Master, opzioni della Forgia e dei wizard del giocatore, avvio di uno scontro, utenti dell'amministrazione) leggono una volta `nomi_attuali` invece di due query per PG.
3955. **Non fatto in questo giro**: dividere il carico della plancia (`GET /api/forge/board`, ogni 5 s) in una parte che cambia spesso (party, incontro attivo, registro) e una che cambia di rado (biblioteca, conteggi, PNG). Cambia ciò che il frontend chiede: è il passo successivo, in DA_RIVEDERE.

3960. **Chi può toccare quale personaggio, `app/accesso.py`** (non è una rotta): il predicato `vede(user, p)` (il Master ogni portatore, il giocatore solo i suoi PG) e `e_suo(user, c)`; `pg_visibile` (prima `routers/characters.get_char`, usato da sei moduli di rotte, e le sue copie in diario, incantesimi, richieste), `mio_pg` (prima in `routers/legami.py`), `pg_esistente`/`png_esistente` (le rotte del Master: prima `_pg`/`_png` copiati in classi, titoli, devozione, talenti, catalogo); gli elenchi `pg_visibili` (elenco dei PG, wizard del giocatore), `suoi_pg` (le missioni) e `ids_suoi` (tiri, richieste di tiro, combattenti di uno scontro). Le rotte importano da lì e non più l'una dall'altra per questo; le missioni, che hanno il loro rifiuto (`MissioneNonTrovata`, `NonPermesso`), ne usano i predicati.
3961. **Stessi codici e stesse parole**: 404 «Personaggio non trovato.» / «PNG non trovato.»; le rotte che rispondono con altre parole («Legame non trovato.», «Persona non trovata.», «Portatore non trovato.») le tengono e usano solo il predicato. Il controllo «un id fuori dagli interi di SQLite è un PG che non c'è» resta dove c'era (`mio_pg`): estenderlo agli altri cambierebbe un errore 500 in un 404 (DA_RIVEDERE). *Esteso a tutte le rotte di un PG o di un PNG (scelta 3947).*

3970. **Dare e togliere una fonte, `app/possesso.py`**: lo scheletro comune di `titoli.dai/togli`, `classi.dai/togli`, `devozione.dai/togli`, `talenti.dai/togli`. Dare: non archiviata → non già posseduta → i controlli del modulo e la riga nuova (`nuova_riga`: il titolo unico, il livello della classe, la rarità del talento) → l'inserimento in un savepoint, con il vincolo UNIQUE che ferma la seconda di due richieste insieme annullando solo lei → `concessioni.acquisita`. Togliere: posseduta → la riga se ne va → `concessioni.persa`. Ogni modulo dà le sue parole e la sua eccezione; l'ordine dei controlli e i messaggi sono quelli di prima.
3971. **Chi riceve che cosa non cambia**: titoli e classi solo un PG, devozione e talenti anche un PNG. Lo decide chi chiama `possesso`, non il nucleo (la domanda è in DA_RIVEDERE). *Superata da D282 (scelta 3948): anche titoli e classi a un PNG.*
3972. **I pezzi comuni alle rotte del catalogo, `app/rotte.py`**: `errore` (il rifiuto di un servizio come risposta: 404 se dice «… non trovata.» / «… non trovato.», altrimenti 422; prima cinque copie, quattro delle quali confrontavano il messaggio esatto del loro modulo: oggi è lo stesso, perché nei servizi di quei moduli l'unico messaggio che finisce così è quello), `fai` (chiama un servizio e traduce il rifiuto) e `scheda` (conferma e rimanda la scheda del PG con le note). La copia di `_fai` della devozione faceva anche `rollback` prima di rispondere: la sessione della richiesta si chiude subito dopo e annulla comunque, nessun ascoltatore guarda il rollback, quindi non cambia nulla.

3980. **Codice morto e doppioni piccoli**: tolti `serialize.maxes` e `serialize.resources` (nessuno li chiamava). Nelle missioni, la regola «la riga di chi conosce vince; senza riga un obiettivo o un finale segreto non rivelato non lo conosce nessuno» è una sola (`_Lettore.per_riga`), usata dalle domande della missione e da quelle dello storico (`_LettoreStorico`).

### D289–D328: i regni (4000–4099)

Revisione `0067`, passo 1 (il programma, senza le schermate); revisione `0068`, le risposte del 02/12 (D309–D318,
scelte 4082–4093); revisione `0069`, le risposte dopo (D319–D323, scelte 4094–4099); le risposte alle sue domande (D324–D326, scelte 4112–4114). Le regole sono in [REGOLE/regni.md](REGOLE/regni.md); i test in `test_regni.py` (e quelli riscritti elencati in DA_RIVEDERE). Domande e ipotesi in DA_RIVEDERE («Regni, passo 1 (D289–D308)»). Per ogni tensione sciolta con una mossa TRIZ la riga lo dice («TRIZ: …»).

4000. **Un modulo, `app/regni.py`**, è il solo che legge e scrive le tabelle dei regni; le rotte stanno in `routers/regni.py` (`/api/regni`: `pubblico` per ogni utente, `router` per il Master). La scheda del PG (`serialize`), la creazione e il PATCH del PG (`routers/characters.py`), la Forgia (le opzioni «origine») e il generatore dei PNG passano da lui.
4001. **Il regno è una voce del catalogo** (`voce.tipo = regno`, tabella `regno`) composta di pezzi per id: `forma_governo_id` (una voce `forma_governo`), `culto_id` (un dio; *D314: superato, i culti hanno la loro quota, scelta 4086*), `moneta_id` (un oggetto; vuota = baratto, D299; *D311: il baratto è una colonna sua, scelta 4087*). Popoli (`regno_popolo`: razza e quota su cento), mercato (`regno_mercato`: un oggetto o una categoria, «produce» o «cerca»), cambi (`regno_cambio`), relazioni, seggi e possedimenti sono tabelle sue. Identità: nome, descrizione e altri nomi della voce, `opportunita` (D291), `chiave` (per i file del generatore, 4060). Non si cancella: si archivia (D304, la voce). TRIZ, risorse che esistono già: il regno usa la voce del catalogo (nome unico, altri nomi, archiviazione, ricerca) invece di un'anagrafica nuova.
4002. **Il mondo di partenza è un dato solo, con un caricatore solo**: `MONDO` e `semina_mondo(conn)` stanno nella revisione `0067`; la revisione lo semina sui DB che hanno dati (un utente), l'app su un DB nuovo (`regni.assicura_seed`, che carica la revisione da file e chiama la stessa funzione sulla connessione della sessione). TRIZ, unire due pezzi che fanno lo stesso lavoro: senza, il seme dell'app e quello della revisione sarebbero due copie da tenere uguali. Il prezzo: l'app legge un file delle migrazioni (DA_RIVEDERE).
4003. **I Liberi Confini non sono un regno**: sono un possedimento di tipo «Regione» senza titolare, cioè terra di nessuno (D304); Valheim (la città) sta dentro di loro (contenitore) ed è tenuta dal regno di Valheim. TRIZ, separare nello spazio: «territorio» e «governo» sono due pezzi, e un territorio senza governo è solo un possedimento senza titolare; nessun «regno finto» né un flag «senza governo».
4004. **Boudicca e Libertaria hanno navi**: il loro possedimento-capitale è di tipo «Nave»; la posizione cambia nel tempo (4020). Il Khanato mobile di D289 è un regno con un'«Orda» e nessuna geografia fissa (test).
4005. **I pezzi del catalogo** sono voci (tipi nuovi di `voce.tipo`): `forma_governo`, `tipo_possedimento` (tabella sua: emergenza e portata), `tipo_relazione`, `legge_successione` (i flag `rieleggibile` e `candidati_elettori`, D300), `misura` (i numeri di un possedimento: abitanti, produzione, ricchezza, forza militare… nessun elenco chiuso), `piano` (la mappa). Si creano e si cambiano da `/api/regni/pezzi`. TRIZ, risorse che esistono già: le leggi di successione non hanno una tabella, usano `voce_flag` (`catalogo.FLAG_PER_TIPO["legge_successione"]`).
4006. **Il modificatore di un dominio** (D290, D292) è una riga di `misura_modificatore`: la fonte (una voce: oggi la forma di governo), la misura, `somma` o `aumenta` (in percentuale), il valore. Non è una riga di `modificatore`: quello cambia i numeri di un portatore (PG, PNG) e il suo vincolo `bersaglio_tipo` è un vocabolario del motore; qui il bersaglio è il dominio di un titolare. Domanda in DA_RIVEDERE.

Il possedimento, il dominio, il vassallaggio:

4010. **Il possedimento** (D293, D295, D307): `tipo_id`, `contenitore_id` (un altro possedimento; nessun ciclo), il **titolare** (`pg_id`, `npc_id`, `regno_id`: al più uno; vincolo `titolare`), l'**amministratore** (`amm_pg_id`, `amm_npc_id`, `amm_seggio_id`: al più uno), `capitale`, `portata`, i numeri in `possedimento_misura`. Gilde e gruppi entreranno con la loro colonna nello stesso vincolo (nessuna tabella finta). Eliminato il PG o il PNG titolare, la colonna diventa vuota: il possedimento è terra di nessuno.
4011. **Terra di nessuno** (D304) = nessun titolare, oppure un regno archiviato. Si conquista con un passaggio di mano. Un regno archiviato non riceve possedimenti (422).
4012. **Il passaggio di mano** (D293, D296, D304) è la sola strada per cambiare il titolare (`POST …/possedimenti/{pid}/passaggio`, con il motivo); scrive la storia (`regno_evento`, genere `passaggio`, con i nomi di allora). Il possedimento che passa smette di essere la capitale di chi lo teneva. Tenere di nuovo ciò che si tiene già è un 409.
4013. **Il dominio** (D292, D293) è una funzione sola, `regni.dominio(tipo, id)`: i possedimenti del titolare più, lungo la catena dei vassallaggi in corso, quelli dei vassalli; per ogni misura la **somma** dei numeri, poi i modificatori dei pezzi del titolare (prima le somme, poi gli aumenti in percentuale). La stessa funzione per un barone PG e per un impero. **I pezzi di un titolare** che agiscono sul dominio li dice `pezzi_del_titolare`: per un regno la sua forma di governo; per un PG o un PNG oggi nessuno (D290: sul PG nessun bonus del regno di cui è cittadino). È il punto in cui entreranno un titolo nobiliare o un casato.
4014. **Il contenitore è geografia, non possesso**: un possedimento senza titolare dentro uno con titolare resta terra di nessuno e non entra nel dominio di chi tiene il contenitore. Domanda in DA_RIVEDERE.
4015. **Le province** (D294): un tipo di possedimento può emergere da un altro (`tipo_possedimento.emerge_da_id`, `emerge_soglia`: «Provincia» emerge da 5 «Città», un dato del catalogo). Nel dominio: `province.emerse` (per ogni tipo che emerge: quante, cioè `conta // soglia` dei possedimenti **propri** del titolare di quel tipo) e `province.con_nome` (i suoi possedimenti di un tipo che emerge: Tilea). TRIZ, descrivere invece di elencare: nessun «se città ≥ 5 allora provincia» nel codice; il tipo dice da che cosa emerge.
4016. **Il vassallaggio** (D293, D306): `vassallaggio` con il vassallo e il signore (ognuno un PG, un PNG o un regno, esattamente uno), l'inizio e la fine sull'orologio. Un titolare ha un signore alla volta (409); la catena non torna su se stessa (422). Rompere (`…/rompi`) scrive la fine e ferma il contratto; le righe rotte sono la storia. TRIZ, separare nel tempo: presente e storia stanno nella stessa riga (`all_ora` vuoto = in corso), come le relazioni.
4017. **Il contratto di vassallaggio** (D306) sono gli inneschi del vassallaggio (`innesco_regno.vassallaggio_id`): la misura dovuta, la `percentuale` del dominio del vassallo **oppure** una `quantita` fissa, ogni quanto (`ogni_s`). Il dovuto si calcola sul dominio del vassallo (i suoi possedimenti e i suoi vassalli, con i suoi pezzi) prima di passare a chi sta sopra. TRIZ, unire due pezzi che fanno lo stesso lavoro: il contratto non ha una tabella, è un innesco a ricorrenza (D306 lo dice).
4018. **Nessun trasferimento automatico** (D306, D301: il Master decide): scattato il contratto è un avviso con il dovuto; il Master lo **registra** (`…/inneschi/{iid}/registra`), che scrive la storia con quanto si doveva e porta avanti la ricorrenza. Dare davvero (un oggetto, una moneta) resta un gesto del Master con le rotte di sempre.

La posizione e la mappa (D295; lo studio della mappa emergente):

4020. **La posizione con la storia** è `possedimento_posizione`: un piano del catalogo (`piano`: il continente occidentale, Abyssos sotto il mare, il cielo di Traysimos…), `x`, `y`, `da_ora`, `a_ora` (vuota = adesso). Spostare (`…/posizione`) chiude la riga di adesso all'ora dell'orologio e ne apre una nuova; due spostamenti alla stessa ora restano una riga. TRIZ, separare nel tempo: la stessa tabella è la posizione di adesso e la sua storia.
4021. **La portata** (quanto territorio un possedimento si prende attorno) è un numero del tipo (`tipo_possedimento.portata`) e, se il singolo la ha, del possedimento (`possedimento.portata`, vuota = quella del tipo). Nessun confine si calcola in questo passo: solo i dati. Il seme non scrive posizioni (nessuna geografia inventata): le mette il Master, o il passo della mappa.

Relazioni, seggi, successione:

4030. **Le relazioni** (D296): `regno_relazione` con due regni, un tipo del catalogo, l'inizio e la fine sull'orologio, `pubblica` (D308) e `vista` (l'avviso). Finire una relazione (`…/fine`) la lascia come storia.
4031. **Il seggio** (D297, D300): `seggio` del regno, con `titolo_id` (il titolo che sedervi dà), `legge_id`, `mandato_s` (vuoto = a vita), l'occupante (`pg_id` o `npc_id`, al più uno; tolto il PG o il PNG la colonna diventa vuota) e `insediato_ora`. **Sedere è possedere il titolo** (`titoli.dai`/`togli`, quindi `possesso` e le concessioni del titolo): il titolo «Re di Valeria» è unico e passa con il seggio. Chi siede in due seggi con lo stesso titolo (due torri) lo tiene finché ne occupa uno. TRIZ, risorse che esistono già: l'autorità e le facoltà sono quelle del titolo (concessioni), nessun «permesso del re» a parte.
4032. **Insediare** (D301: il Master decide) è `POST …/seggi/{sid}/insedia` con l'occupante (o nessuno) e il motivo: il titolo passa, il mandato riparte da adesso, la storia registra (genere `insediamento`, da chi a chi, il motivo). Nessuna regola lo impedisce: l'usurpazione è la stessa rotta con un altro motivo. Rimettere chi siede già è rinnovargli il mandato.
4033. **Chi sceglie** (D300) sono le righe di `seggio_elettore`: un altro seggio (chi vi siede) oppure i membri di un **gruppo** (la torre di Valheim). TRIZ, risorse che esistono già: la «torre come entità» di D300 è un gruppo (D125) finché non esiste una gilda; la gilda avrà la sua colonna nello stesso vincolo. *D309: la torre è anche un possedimento, scelta 4085.*
4034. **La proposta di successione** (D300, D301) è `regni.successione`: gli elettori (gli occupanti dei seggi elettori e i membri PG e PNG dei gruppi elettori) e i candidati secondo la legge (gli elettori stessi con `candidati_elettori`, chi sedeva con `rieleggibile`); senza elettori «sceglie il Master»; con un PG fra gli elettori la proposta lo dice (il Master può lasciar scegliere i giocatori). Il programma propone, nessuno vota nel programma.
4035. **L'autorità** di un portatore sui regni è `regni.autorita(p)`: i seggi in cui siede. È la domanda che faranno le facoltà (D274: estendere il mandato di una missione), oggi contratto (4071).

Gli inneschi (D302):

4040. **Il nucleo comune** è `app/inneschi.py`: funzioni pure del tempo dell'orologio (`rimasti`, `passata`, `fine`, `scatti`, `dopo`). Le missioni lo usano per i secondi che restano a una scadenza (`missioni._secondi_rimasti`); i regni per i mandati, le ricorrenze e i contratti. Flussi e rotte restano separati (`/api/regni/avvisi` e `/api/missioni/avvisi`; un avviso dei regni non è fra quelli delle missioni). TRIZ, unire due pezzi che fanno lo stesso lavoro: un solo modo di dire «quando scatta» per i due flussi; separare nello spazio: le loro decisioni restano nelle loro rotte.
4041. **Un innesco dei regni** è una riga di `innesco_regno`: di un regno o di un vassallaggio (esattamente uno), `prossima_ora`, `ogni_s` (vuota = una volta), il testo, e la missione da proporre (`missione_id`, facoltativa). **Scattato è un avviso calcolato in lettura** (quante volte è scattato fino ad adesso); il Master lo registra e la prossima ora va oltre adesso (uno che non ricorre si spegne). Nessuna reazione all'orologio, nessuna riga scritta quando l'orologio si muove: l'orologio che torna indietro rimette le cose come stavano. TRIZ, separare nel tempo e «self-service»: lo stato dice da sé se l'innesco è scattato, come gli avvisi delle missioni (scelta 3866).
4042. **Gli avvisi dei regni** (`GET /api/regni/avvisi`): `mandato_scaduto` (la fine del mandato è passata), `occupante_morto` (un PNG che siede è morto per la partita della campagna, lo stesso dato di D249), `seggio_vacante` (il seggio aveva qualcuno, che non c'è più: un PG eliminato), ognuno con la proposta di successione; `innesco` (con il dovuto, per un contratto, e la missione proposta); `relazione` (cominciata o finita, finché il Master non la segna vista). Un seggio mai occupato (il seme) non è un avviso; un regno archiviato non dà avvisi. Il calendario resta un contratto (D261): un anno di gioco qui vale 365 giorni (`ANNO` della revisione, il mandato di Valheim). *D315: 360 giorni, scelta 4089.*
4043. **Un innesco a evento apre una proposta, non una missione**: la missione da proporre è un id; aprirla resta un gesto del Master con le rotte delle missioni (D302: uno tocca l'altro solo per decisione del Master).

Cittadinanza, partenza, percezione, generatore:

4050. **`characters.regno` (un nome) non c'è più** (revisione `0067`): `regno_di_partenza_id` e `cittadinanza_id` (regni per id, SET NULL). Alla creazione `regno_id` è l'id di un regno non archiviato (`GET /api/regni/partenza`, con le opportunità): diventa la partenza e la prima cittadinanza (D291, D298). Il Master cambia l'una e l'altra con il PATCH della scheda (`cittadinanza_id`, `regno_di_partenza_id`, anche null); un regno archiviato non si sceglie (422); `regno` nel PATCH è un 422 «non esiste più» (come i campi di D107). La scheda dà `regno_di_partenza` e `cittadinanza` ({id, nome, archiviato}).
4051. **La revisione riconosce i nomi scritti** (D59 non chiede di convertire, ma è innocuo): il nome della scheda è il nome o un altro nome (unico) di un regno del seme; le schede prendono quel regno come partenza e cittadinanza; un nome che non si riconosce resta vuoto, con il registro. Sui dati veri: 6 «Valeria» e 2 «Qadesh», tutti riconosciuti. Tornando indietro `regno` torna con il nome della cittadinanza (o della partenza).
4052. **Ciò che un giocatore sa** (D308, per ora): `GET /api/regni/pubblici[/{id}]` dà identità, forma di governo, culto, moneta, popoli, chi siede (il nome) e le relazioni pubbliche in corso. Il dominio, i possedimenti, il mercato, la storia, le relazioni non pubbliche sono del Master (403). La percezione graduale e il Master che rivela sono un contratto (4072).
4053. **`rules.KINGDOMS` non c'è più**, e `GET /api/rules` non ha `kingdoms`. La Forgia dà le opzioni «origine» dai regni del catalogo (`regni.nomi`): le bozze della Forgia sono testi e tengono il nome.
4060. **Il generatore dei PNG legge l'identità dal database** (D289, una fonte sola): `regni.per_generatore(db)` → {chiave: {id, nome, capitale {nome, abitanti}, moneta, culto, popoli}} per i regni non archiviati con una chiave; `png.dati.catalogo(mondo)` li unisce a ciò che `preset/luoghi/regni.yaml` dice sotto la stessa chiave (solo conta, fasce, nomi: lo schema del file non ammette più nome, capitale, moneta, culto, popoli). Le rotte di `/api/png` passano il mondo (`_cat(db)`); senza (i controlli dei soli file) i regni hanno solo ciò che è del generatore. **La chiave** (`regno.chiave`) è il legame stabile fra il file e il regno, come `dio.chiave` per le bozze: un file non può conoscere gli id di un database. I popoli arrivano con la chiave del preset della razza (il nome con «_», come `razze.per_preset` al contrario). La moneta è il nome dell'oggetto (prima una chiave di `regole.valute`, che resta nel file ma non si controlla più contro i regni). La scheda di un PNG tiene il luogo come prima («valeria/villaggio»): è la provenienza del generatore.

Contratti (nessun codice in questo passo):

4070. **Rivendicazioni** (D305): saranno righe sue (chi rivendica quale possedimento, da quando), accanto al titolare e mai al suo posto; il casus belli è un dato della rivendicazione. Tilea ha nella descrizione che Valeria la rivendica.
4071. **Il regno come titolare di una missione e come destinatario di un'offerta** (D274). Il titolare: `missione_partecipazione` ha il vincolo `titolare` (PG o gruppo) e 37 punti di `missioni.py` leggono `gruppo_id`; il regno avrà la sua colonna nello stesso vincolo e la sua riga in `immortale`, `_titolare_api`, chi incassa e chi conosce. Il destinatario: `missioni.DESTINATARI` avrà `a_regno_id`, e chi decide sarà chi ha l'autorità (`regni.autorita`). Non piccolo: rimandato con le domande (chi incassa per un regno?) in DA_RIVEDERE. Un regno si può già **allegare** a una missione (è una voce del catalogo). *Fatto con D310: scelte 4090 e 4091.*
4072. **La percezione graduale** (D308, D243): un pezzo solo, da progettare, per avversari e regni; il punto è `regni.pubblico` (oggi la scala minima). Il Master che rivela un'informazione a un giocatore entrerà come una riga di «chi sa che cosa». Ora è il pezzo unico della visione (D354).
4073. **Casato e legami fra PNG** (D303): il casato sarà un'entità con i suoi membri; la successione ereditaria lo leggerà per i candidati (oggi la legge «Successione ereditaria» non propone candidati: sceglie il Master). I legami fra PNG senza un PG restano un contratto della mappa dei legami.
4074. **La mappa emergente e la simulazione** (D289, D299): i dati ci sono (piano, x, y, portata, storia delle posizioni; mercato e cambi); i confini, i prezzi e la simulazione geopolitica no.
4075. **Il calendario** (D261) resta un contratto: mandati e ricorrenze sono secondi di gioco; `tempo.calendario` li accompagna nelle risposte.

4080. **La revisione 0067**: il vincolo `voce.tipo` si ricostruisce (con il contatore degli id), nascono le quindici tabelle, il mondo si semina (solo con un utente e senza regni), `characters` si ricostruisce con le due colonne e senza `regno`. Idempotente. Tornando indietro: `regno` torna (nome della cittadinanza), le tabelle si tolgono con il registro (quanti regni, possedimenti, seggi, vassallaggi), le voci dei tipi nuovi si tolgono con i loro altri nomi, i flag e le righe di missioni che le nominano (allegati, ricompense). I titoli dei seggi e le monete nuove restano: sono titoli e oggetti come gli altri.
4081. **Il frontend** compila con le modifiche minime: la creazione del PG sceglie il regno di partenza fra quelli del server con le sue opportunità («È un'indicazione: nessun bonus né malus»); la scheda mostra la cittadinanza (la partenza nel suggerimento); il modulo del Master «Finestra di stato» cambia la cittadinanza. La modalità dimostrativa ha quattro regni. Le schermate dei regni sono il passo 2.

Le risposte del 02/12 (D309–D318), revisione `0068`:

4082. **La revisione 0068** fa tre cose. Lo schema: la tabella `regno_culto` (D314), `regno.baratto` (D311) al posto di
`regno.culto_id`, `missione_partecipazione.regno_id` (D310, nel vincolo `titolare`) e `missione_offerta.a_regno_id`
(D274, nel vincolo `destinatario`). I dati: il seme di prima diventa quello nuovo (4083). Tornando indietro: il culto
maggioritario torna in `culto_id` (gli altri si perdono, con il registro); il baratto torna a essere «nessuna moneta»
(un regno con la moneta non definita si leggerà come baratto, con il registro); le partecipazioni di un regno restano
con il solo nome (D263) e quelle aperte si chiudono senza finale; le offerte a un regno si tolgono. Il seme nuovo
resta: nomi dei seggi, torri, monete sono dati validi anche alla 0067. Idempotente.
4083. **Il seme di prima cambia solo dove è ancora quello di prima** (ciò che il Master ha cambiato resta): Mysteria
passa alla corona solo se ha ancora la «Corona di Mysteria», e il suo cambio a 2,3 si toglie solo se è ancora quello;
la «Corona di Mysteria» si **archivia** (non si cancella: un oggetto può essere in un inventario) solo se nessun regno
la usa più. Un seggio di Mysteria prende il nome della sua casata solo se si chiama ancora «Capofamiglia N» ed è
vuoto; il dodicesimo, vuoto e senza elettori né storia, si toglie (altrimenti resta, con il registro). Un mandato di
Valheim diventa di 7 × 360 giorni solo se è ancora esattamente 7 × 365. Le torri si seminano solo se Valheim non ha
nessun possedimento «Torre». Una moneta vuota resta baratto, tranne per i quattro regni del seme per cui l'autore non
ha detto baratto (Libertaria, Eldermoor, Raijin, Traysimos), che diventano «non definita». Il culto che c'era diventa
un culto con quota 100 (nessun testo dell'autore dà quote).
4084. **Un caricatore per due schemi**: `semina_mondo` (0067) scrive ciò che lo schema del momento sa tenere: alla
0067 il culto maggioritario in `culto_id`, dalla 0068 le righe di `regno_culto` e `baratto`. Le torri hanno la loro
funzione (`semina_torri`), che usano `semina_mondo` e la 0068 (che carica la 0067 da file, come l'app, scelta 4002).
TRIZ, unire due pezzi che fanno lo stesso lavoro: il seme resta un dato e un caricatore soli per il DB nuovo, per
quello migrato dalla 0066 oggi e per quello seminato ieri.
4085. **Le torri di Valheim** (D309): sette possedimenti di tipo «Torre» («Torre I»…«Torre VII»: nomi, immagini e
storia li darà l'autore), del regno di Valheim, dentro la città, ognuno **amministrato dal seggio del suo
arcialchimista** (D307), con la misura nuova «Produzione giornaliera» (0). Il legame con chi elegge passa dal
seggio: torre → seggio (amministratore) → elettori (il gruppo della torre, `seggio_elettore`). Nessuna colonna nuova.
TRIZ, risorse che esistono già: l'amministratore è già il legame fra un possedimento e un seggio, e gli elettori quello
fra un seggio e un gruppo. **Il punto di estensione della gilda**: quando la gilda esisterà, la comunità della torre
sarà una gilda: entrerà con la sua colonna nel vincolo di `seggio_elettore` (chi elegge) e, se la torre deve essere
della gilda e non del regno, nel vincolo `titolare` del possedimento (scelta 4010). Gli elementi prodotti al giorno
sono una misura del catalogo come le altre: il dominio di Valheim li somma; quali elementi (un oggetto, una
categoria) è un contratto, come la simulazione del mercato.
4086. **I culti** (D314): `regno_culto` (un dio e la sua quota su cento, somma ≤ 100, un dio una volta), come i
popoli; `PUT /api/regni/{id}/culti` con l'elenco intero. **Il maggioritario emerge** (`regni.culto_maggioritario`):
la quota più alta; con due culti alla pari in testa **nessuno** (domanda in DA_RIVEDERE). Le risposte hanno `culti` e
`culto` (il maggioritario, come prima); `culto_id` nel PATCH è un 422 (il campo non c'è più). Il generatore dei PNG
riceve il nome del maggioritario.
4087. **La moneta** (D311): `regno.baratto` è la scelta del baratto; una moneta e il baratto si escludono (scegliere
l'una toglie l'altro, tutte e due insieme sono un 422); né l'una né l'altro = **non definita**, che vale la corona di
Valeria. Le risposte hanno `moneta` (quella del regno; la corona se non definita; nessuna se baratta), `baratto` e
`moneta_definita`. **La corona** (`regni.corona`) è l'unità di conto del catalogo, la prima moneta che seminano gli
oggetti (`oggetti.MONETE`, D161): si trova per quel nome fra gli oggetti. È l'unico punto in cui i regni cercano una
voce per nome (domanda in DA_RIVEDERE). Il generatore dei PNG riceve la corona per una moneta non definita, nessuna
moneta per il baratto (come prima). *D323: la corona è la moneta di conto della campagna, per id; `regni.corona` non c'è più (scelta 4098).*
4088. **Mysteria** (D312, D317, D318): nel seme la corona, nessun cambio, nessuna «Corona di Mysteria» (tolta anche dal
file del generatore, `png/regole.yaml`, dove l'aurum diventa 1,1 come D313). I seggi del consiglio sono undici: le
sette casate con un nome (Nocturn, Argentum, Carmesinus, Viridian, Nix, Electrum, Obsidian, nell'ordine
dell'allegato) e quattro «Casata da nominare I–IV»; ognuno con una riga di descrizione presa dall'allegato (il testo
intero resta in `allegati/mysteria_casate.md`). Aureus, in esilio, non ha seggio: lo dice la descrizione del regno. Il
titolo resta «Capofamiglia di Mysteria» (non unico); la casata come entità resta un contratto (D303). Nessun seggio ha
un occupante: nessun PNG inventato (D318).
4089. **L'anno di 360 giorni** (D315): `mech.CD_SECONDI["anni"]` (le ricariche e le durate in anni),
`rules.durata_circa`, `durataCirca` del frontend e `ANNO` del seme (il mandato di Valheim). Una ricarica scritta «2
anni» ora dura 720 giorni (si ricalcola dall'unità). Restano com'erano i **tetti** scritti in anni da 365 giorni
(`missioni.SCADENZA_MAX`, `oggetti.RICARICA_MAX_S`, `tempo.ORA_MAX`): sono limiti, non anni da contare, e abbassarli
potrebbe rifiutare un dato già scritto. Il calendario (mesi, stagioni) resta un contratto (D261).
4090. **Il regno titolare di una missione** (D310): `missioni.TITOLARI` ({tipo: modello, colonna}) è il punto unico
dei titolari (titolare, apertura, limite per titolare, risposta, missione successiva, eliminazione); la gilda entrerà
con la sua riga. **I membri di un regno sono i PG suoi cittadini** (D298, `cittadini`): la conoscono
(`_Lettore.tiene`), si fotografano all'apertura e alla chiusura, e ricevono ciò che la missione concede finché è
aperta (`_detenute`, come per i membri di un gruppo: domanda in DA_RIVEDERE). **Incassa chi la chiude**: alla chiusura
il Master indica il PG (`chiude_pg_id`, necessario per un regno, rifiutato per gli altri titolari), che riceve ogni
ricompensa, «per ciascuno» e «una sola»; il resoconto lo scrive in `incassano` e in `chiusa_da`. Il PG che chiude non
deve essere un cittadino: lo sceglie il Master. TRIZ, separare nello spazio: chi conosce (i cittadini) e chi incassa
(chi chiude) sono due pezzi diversi dello stesso titolare.
4091. **Il regno destinatario di un'offerta** (D274): `missione_offerta.a_regno_id`. La offre solo un PG che siede in
un seggio del regno (`seduti`: l'autorità è sedere, D297; la facoltà specifica di un titolo resta un contratto; *D322: è un dato del seggio, scelta 4097*); la
decidono i giocatori dei PG che siedono nei suoi seggi (`decidono_per_regno`), anche chi l'ha offerta. `destinatari`
dà i regni in un cui seggio siede un PG del giocatore (il Master: tutti i non archiviati); il giocatore vede le offerte
ai regni in cui siede un suo PG. Accettata, nasce la partecipazione del regno (4090).
4092. **D316** non cambia codice: conferma la scelta 4014 (un possedimento senza titolare dentro uno tenuto resta terra
di nessuno e fuori dal dominio); il test lo nomina.
4093. **I test** delle risposte sono in `test_regni.py` (D309–D318 e la revisione 0068, che parte da un DB riportato a
mano al seme di prima). Riscritti: gli anni da 365 giorni in `test_d61_d73.py`, `test_d84_d86.py` e
`frontend/tests/format.test.ts` (D315).

4094. **D319** non cambia codice: conferma la scelta 4086 (con due culti alla pari in testa nessuno è maggioritario:
`culto` è null nelle risposte, nella vista del giocatore e per il generatore dei PNG); il test lo nomina.
4095. **Chi riceve ciò che concede la missione di un regno** (D320): chi la sta facendo, cioè chi ne tiene una
partecipazione aperta sua (un PG, i membri di un gruppo), anche straniero; un regno titolare non detiene e i suoi
cittadini nemmeno. Nel codice: `missioni.titolari_aperti` salta le partecipazioni di un regno (è chi detiene la
missione come fonte, D253); ciò che concede la sola partecipazione del regno (D273) va agli stessi che fanno la
missione (`_chi_riallineare`, `_detentori_partecipazione`, e in `_detenute_partecipazioni` le partecipazioni di un
regno della stessa missione di una partecipazione aperta del portatore); la cittadinanza non entra più in
`_detenute`. `_ha_concessioni` risponde sì anche quando una partecipazione aperta di un regno della stessa missione
concede: aprire o chiudere la propria partecipazione riallinea chi la fa. I cittadini restano i membri del regno
titolare per la conoscenza e per le istantanee (D310, scelta 4090). TRIZ, separare nello spazio: chi conosce (i
cittadini), chi riceve (chi la fa) e chi incassa (chi la chiude) sono tre pezzi diversi dello stesso titolare.
4096. **D321** non cambia codice: conferma la scelta 4090 (`chiude_pg_id` è un PG qualunque, non per forza un
cittadino); il test lo nomina con un PG straniero che chiude e incassa.
4097. **La facoltà del seggio** (D322): `seggio.facolta`, un elenco di codici del vocabolario `regni.FACOLTA` (oggi
uno: `estende_missioni`). L'elenco è chiuso perché a ogni codice corrisponde un comportamento del programma (scelta
10); quali seggi le hanno è un dato del seggio, che il Master scrive con il seggio (`POST …/seggi`, `PATCH
…/seggi/{sid}`; una facoltà sconosciuta è un 422; `GET /api/regni/pezzi` dà il vocabolario). Scartati: la facoltà sul
titolo (i titoli non portano flag di comportamento, `catalogo.TIPI_SENZA_FLAG`, e lo stesso titolo siede in più
seggi: «Capofamiglia di Mysteria») e una tabella nuova (più struttura per un elenco corto). TRIZ, risorse che
esistono già: il seggio è già l'autorità sul regno (D297), la facoltà ne è un dato. `regni.con_facolta` è la sola
domanda «chi ha questa facoltà»; `missioni.seduti`, `decidono_per_regno`, i destinatari e le offerte visibili al
giocatore passano da lì (offrire al regno e decidere l'offerta vogliono la stessa facoltà). `regni.autorita` dà anche
le facoltà di ogni seggio. **Il seme**: tutti i seggi del mondo di partenza la hanno: sono i regnanti (Re di Valeria,
Imperatrice di Qadesh, Capo dei clan, Capo della gilda, Re dei pirati, Gran druido, Sovrano, Shogun, Trono di Giada)
e i membri dei consigli che governano da soli (le casate di Mysteria, gli arcialchimisti di Valheim, gli arcimaghi di
Traysimos); nessun seggio del seme è un funzionario (domanda in DA_RIVEDERE). Un seggio creato dal Master nasce
senza facoltà.
4098. **La moneta di conto** (D323): due colonne della campagna, `campaigns.moneta_conto_id` (un oggetto) e
`campaigns.categoria_monete_id` (la categoria delle monete: la scelta si valida per id e non per il nome «Monete»; il
Master la indica con `categoria_id`). `oggetti.moneta_di_conto` la legge (una volta per sessione, app/memo.py);
`regni.moneta_api` la usa per la moneta non definita (D311): la funzione `regni.corona`, l'ultimo punto in cui i
regni cercavano una voce per nome, non c'è più (risponde alla domanda della scelta 4087). `GET|PUT
/api/catalogo/moneta-di-conto` (Master). La moneta scelta deve stare nella categoria delle monete o in una sua sotto
categoria (D160) e avere un valore maggiore di zero. **Il riscalamento**: con `f` il valore della nuova nella vecchia,
ogni valore si divide per `f` (la nuova vale 1) e i cambi dei regni espressi nella vecchia (`in_moneta_id`) si
esprimono nella nuova (`regni.riscala_cambi`, il solo che scrive i cambi): «X vale t vecchie» → «X vale t/f nuove»,
«la nuova vale t vecchie» → «la vecchia vale 1/t nuove»; un cambio fra due monete che non è nella moneta di conto è
un rapporto che non cambia, e resta. Se un regno ha già il cambio nella nuova resta il suo (con una nota). Nessun
arrotondamento: tornare alla moneta di prima rende i valori di prima (a meno dell'errore dei numeri con la virgola).
Senza una moneta di conto di prima non c'è nulla da riscalare. Il valore resta un contratto per tutto il resto
(D161): questo è il solo punto che lo legge. La categoria delle monete non dà comportamento agli oggetti (D119,
D159): dice solo fra quali si sceglie la moneta di conto.
4099. **La revisione 0069**: `seggio.facolta` (JSON, `[]`), `campaigns.moneta_conto_id` e
`campaigns.categoria_monete_id` (foreign key SET NULL). I dati: i seggi del seme senza facoltà ricevono
`estende_missioni` (`semina_facolta`: i seggi che il seme della 0067 nomina, per chiave del regno e nome del
seggio); la moneta di conto e la categoria, dove sono vuote, la Corona e la categoria «Monete» (`semina_moneta_di_conto`:
il seme è il solo punto che li cerca per nome). L'app su un DB nuovo usa le stesse due funzioni (caricando la
revisione da file, scelta 4002). Tornando indietro le tre colonne si tolgono, con il registro se si perdono una
moneta di conto diversa dalla Corona (i valori restano espressi in essa) o le facoltà di seggi creati dal Master.
Idempotente.

### Ottimizzazione, giro 3 (4100–4149)

Dopo i regni, passo 1. Solo rifattorizzazioni, prestazioni e igiene dei test, **nessun cambiamento al tavolo**: le stesse risposte, gli stessi codici di stato, gli stessi messaggi. Le risposte delle letture dei regni sono state confrontate prima e dopo (identiche); le misure e ciò che resta sono in DA_RIVEDERE («Ottimizzazione, giro 3»).

4100. **Da dove veniva il costo delle letture dei regni**: la sessione tiene le entità solo finché qualcuno le usa (mappa delle identità debole), quindi `db.get` di una voce, di un tipo di possedimento, di un PG o di un PNG (con statistiche e risorse: tre istruzioni) si ripeteva a ogni riga che li nomina; e il dominio di un vassallo si ricalcolava, catena compresa, per ogni contratto e per ogni livello sopra di lui. La cura è una sola: **`app/memo.py`** (scelta 3950), con le sue garanzie (mai un dato vecchio a chi usa la stessa sessione; con modifiche in sospeso non si usa).
4101. **L'adesso della campagna** (`tempo.ora_di_gioco`) passa dalla memoria: un seggio, un innesco, un finale lo chiedevano ognuno con una lettura. L'orologio si muove solo con `tempo._sposta`, che scrive (e quindi svuota la memoria). Vale per regni e missioni: il pezzo è uno.
4102. **«Il PNG è vivo?» è un pezzo solo, `png.archivio.vivo`** (D249), con `png.archivio.partita` (la partita della campagna, chiave dello stato nella scheda): prima due copie identiche in `missioni._png_vivo` (il committente) e `regni._png_vivo` (chi siede), e una terza lettura della partita in `routers/png._partita`. TRIZ, unire due pezzi che fanno lo stesso lavoro.
4103. **Il nome di una voce per id, `catalogo.nome`** (con `catalogo.nomi`, {id: nome} letto una volta per sessione): `regni.nome_regno` e `regni._voce_breve` lo usano. Con modifiche in sospeso legge dalla sessione come `db.get` (un nome cambiato e non ancora scritto è già quello nuovo). `memo.in_sospeso` è il solo punto che dice «la sessione ha modifiche non scritte».
4104. **Le entità e i pezzi dei regni letti una volta per sessione**: `regni._entita` (titolari, amministratori, occupanti, vassalli: il PG, il PNG, il regno, il seggio per id), `regni._tipi` (i tipi di possedimento, anche per le province), le righe degli elettori di tutti i seggi, i flag di una legge di successione. Un elenco di possedimenti legge i numeri e le posizioni di tutti in due istruzioni (`misure_di`, `_posizioni_di`) invece di due per possedimento; il dettaglio di un regno fa lo stesso per i suoi.
4105. **Il dominio di un titolare si ricorda per sessione** (`regni.dominio`): il dominio di un vassallo si calcola una volta anche se gli avvisi, il dettaglio e il dominio del signore lo chiedono più volte. Chi lo riceve ne ha una copia (`dominio_api` toglie una chiave). La difesa dai cicli resta quella di prima: chi chiede con dei titolari già visti riusa il ricordo solo se nessuno di quelli sta nel sottoalbero ricordato (e li aggiunge ai visti come avrebbe fatto il calcolo); altrimenti ricalcola come sempre.
4106. **Il rifiuto di un servizio come risposta è uno, `rotte.errore`/`rotte.fai`** (scelta 3972), con `conflitti`: le eccezioni che sono un 409. Le rotte dei regni avevano la loro copia (`_errore`, con il 409 di `Conflitto`); ora `_fai` è una riga sopra `rotte.fai`. Le missioni restano con la loro traduzione per tipo (`MissioneNonTrovata` → 404): i loro messaggi «non trovata» non finiscono tutti allo stesso modo, e unirle cambierebbe dei codici (DA_RIVEDERE).
4107. **Una riga che è presente e storia insieme finisce in un modo solo** (`regni._chiudi`): finire una relazione e rompere un vassallaggio (scelta 4016: `all_ora` vuota = in corso) scrivono la fine adesso, mai prima dell'inizio, e una seconda volta è un 409 con le loro parole.

4110. **Le prove storiche arrivano alla 0064** (`ULTIMA_REVISIONE_STORICA = 64`, il DB vero è alla 0064): passano fra le storiche `test_missioni_1b.py::test_revisione_0061_avanti_e_indietro` e `test_missioni_1c.py::test_revisioni_0062_e_0063_avanti_e_indietro` (~6 s di CPU). Restano nella serie normale le prove della 0060 e della 0064, che una regola cita (il meccanismo di sempre), e quelle delle revisioni più recenti (0065, 0066, 0067). Serie normale 1485, storiche 137.
4111. **Nessun test tolto.** Fra i test degli ultimi due giorni (missioni, regni, D282, memoria, esemplari, gesto) quelli delle missioni e dei regni sono citati da una regola come file intero (`REGOLE/missioni.md`, `REGOLE/regni.md`); dei non citati (`test_memo.py`, tre di `test_gesto.py`) nessuno è un doppione: `test_gesto.py::test_hypotheses_are_only_for_the_masters_estimate` tocca come `test_simulatore.py` il 403 del giocatore con le ipotesi, ma prova anche il 422 delle ipotesi in un'applicazione e il 200 della stima del Master. Nessuna preparazione ripetuta che costi: il tempo di quei file è dentro i test (le revisioni, gli scontri), non nelle fixture.

4112. **D324** non cambia codice: conferma la scelta 4097 (ogni seggio del seme ha la facoltà, anche in un consiglio). `test_regni.py::test_d324_in_un_consiglio_ogni_seggio_estende_da_solo` lo nomina.
4113. **Una valuta è di Valori** (D325): `oggetti.assicura_valuta` controlla che l'oggetto stia nella categoria delle monete della campagna (`campaigns.categoria_monete_id`) o in una sua sotto categoria; senza categoria scelta non controlla. Lo usano `regni.modifica` (moneta del regno), `regni.imposta_mercato` (le due monete di ogni cambio, 422 «non è una valuta…») e la moneta di conto (che già controllava la stessa categoria). Il valore di partenza della categoria passa da «Monete» a **«Valori»**: ho cambiato la revisione `0069` stessa (non è ancora sul DB vero, che è alla 0064) invece di aggiungere una 0070; resta idempotente (scrive solo dove la colonna è vuota) e il downgrade non cambia. Il seme (Corona, Scellino, Solare, Aurum, Perla di corrente, Tael) sta sotto «Monete», sotto «Valori»: non serve spostare nulla. `oggetti.CATEGORIA_MONETE` resta «Monete» (dove il seme mette le monete); `CATEGORIA_VALUTE` = «Valori».
4114. **La moneta di conto vale 1** (D326): `oggetti.modifica` rifiuta (422) un `valore` diverso da 1 sull'oggetto che è la moneta di conto («È la moneta di conto: vale sempre 1; per cambiare unità cambia la moneta di conto.»); riscrivere 1 passa. Il riscalamento di `imposta_moneta_di_conto` scrive il valore direttamente, quindi non è toccato, e la moneta di prima torna libera.

4120. **Il PG e i regni per il giocatore** (passo 2): `GET /api/regni/pg/{char_id}` nel router `pubblico`, con `accesso.pg_visibile` (il giocatore i suoi PG, il Master ognuno; un altro PG o un id assurdo 404, come ogni rotta di un PG). La lettura è `regni.del_pg`: cittadinanza e regno di partenza (`regno_breve`), i possedimenti di cui il PG è titolare (`possedimento_api` senza la storia: i passaggi di mano possono nominare altri), il dominio (`dominio`, la stessa funzione del Master) ridotto a statistiche (senza i modificatori), province e vassalli; **di un vassallo solo chi è e quanti possedimenti tiene, non le sue statistiche** (TRIZ: il giocatore deve vedere il suo dominio e non i numeri degli altri → la somma è sua, le parti restano del Master). Di un PNG (amministratore, vassallo, signore) il nome senza l'id, come chi siede in un seggio in `pubblico` (`_chi_pubblico`). Nessuna rotta nuova per il dettaglio di un regno: bastano `pubblici` e `pubblici/{id}`.
4121. **Le missioni del regno del PG** (D310) nella stessa risposta: le missioni con una partecipazione del regno di cui il PG è cittadino che il PG conosce (`missioni.conosce`, quindi anche le righe di conoscenza del Master), con `in_corso` se una di quelle partecipazioni è aperta; i campi della missione sono i soli di testa (titolo, rarità, livello, descrizione). Il dettaglio resta delle missioni (`/api/missioni`).
4122. **La pagina `/regni` del giocatore** è una sottoscheda del Diario («Pagine · Legami · Regni», `layout/nav.ts`: una funzione nuova entra come sottoscheda, non come voce nuova), con il client a parte `api/regniPubblici.ts` (le rotte del Master stanno in `api/regni.ts`). Il PG si sceglie con `?pg=` (dalla scheda: la cittadinanza è un collegamento) o è quello corrente; il regno mostrato è quello scelto dall'elenco, altrimenti la cittadinanza. Le parole («Baratto», «moneta di conto», i vassalli lungo la catena) sono in `lib/regni.ts`, con i test in `frontend/tests/regni_giocatore.test.ts`.
4123. **Le valute arrivano con la moneta di conto** (D327; TRIZ: usare una risorsa che c'è già, niente rotta nuova): `GET|PUT /api/catalogo/moneta-di-conto` dà anche `valute` ([{id, nome, valore}], gli oggetti non archiviati della categoria delle monete e sotto, per nome; senza categoria scelta tutti), `oggetti.valute`. Il frontend del Master la legge in `useDati` (e in `ricarica`, perché cambiare la categoria cambia l'elenco) e la usa nei tre menu. Il server continua a rifiutare il resto (D325). Test: `test_regni.py::test_d325_…`.

### D329–D336: una sola entità per le organizzazioni, la reputazione per id (4200–4249)

Passo 1a (D329–D332): revisione `0070_organizzazioni`. Codice in `app/organizzazioni.py` (nuovo, il solo modulo che scrive tipi, membri, ranghi e requisiti), `app/gruppi.py` (riscritto: una vista sulle organizzazioni), `app/regni.py`, `app/missioni.py`, `app/status_istanze.py`, `app/catalogo.py`, `app/models.py`; rotte nuove in `routers/organizzazioni.py`. Regole in [REGOLE/associazioni.md](REGOLE/associazioni.md), test in `test_d329_d332.py`.

4200. **L'organizzazione è la tabella `regno`**, non una tabella nuova: ogni pezzo la indica già per `regno_id` (possedimenti, seggi, relazioni, vassallaggi, inneschi, storia, missioni), quindi tenerla è il cambiamento con il rischio minore. Il nome della tabella e delle colonne resta (`regno_id` vuol dire «l'organizzazione»), le voci restano `voce.tipo = "regno"` (il nome è unico fra tutte le organizzazioni). Colonne nuove: `tipo_id` (obbligatoria), `max_membri`, `esclusiva` (D331).
4201. **Il tipo è una voce `tipo_organizzazione`** con i flag in `voce_flag` (`catalogo.FLAG_PER_TIPO`): `esclusiva`, `viaggiano_insieme`, `cittadinanza`, `incassa_chi_chiude`. Nessuna tabella per il tipo: i flag sono il pezzo (D112, D119). Il seme sta nella revisione (`semina_tipi`), che l'app legge da file su un DB nuovo (scelta 4002).
4202. **Nessun `if tipo == …`**: dove il programma prima distingueva un gruppo da un regno ora chiede un flag del tipo. «I regni» = le organizzazioni il cui tipo ha `cittadinanza` (elenco dei regni, cittadinanza, partenza, pubblici); «i gruppi» = quelle con `viaggiano_insieme` (`/api/gruppi`, «insieme» D126, riposo e tempo); `incassa_chi_chiude` prende il posto di «è un regno» nelle missioni (D310: incassa chi chiude; D320: le concessioni vanno a chi la fa); per tutte le altre i membri incassano come in un gruppo (D251, apertura o chiusura).
4203. **Le rotte di sempre creano del primo tipo adatto**: `POST /api/regni` crea un'organizzazione del primo tipo (per id) che dà la cittadinanza, `POST /api/gruppi` del primo che fa viaggiare insieme. Senza un tipo così, 422.
4204. **Le parole delle risposte restano «gruppo» e «regno»** (`organizzazioni.etichetta`): un'organizzazione titolare, destinataria o che conosce si chiama «regno» se il suo tipo dà la cittadinanza, «gruppo» altrimenti. `TITOLARI` e `DESTINATARI` delle missioni accettano entrambe le parole con la stessa colonna; i campi delle richieste (`gruppo_id`, `a_gruppo_id`, `a_regno_id`, `per_gruppo`) restano.
4205. **I membri stanno in `appartenenza`** (regno_id, pg_id | npc_id | creatura_id, rango_id, entrato_at): uno per organizzazione (unici `regno_id`+portatore). **L'esclusiva nel database**: `esclusiva_tipo_id` è il tipo dell'organizzazione quando il tipo è esclusivo, vuoto altrimenti; gli unici (portatore, `esclusiva_tipo_id`) ignorano i vuoti. `organizzazioni.riallinea_esclusive` la riscrive quando un tipo cambia i flag o un'organizzazione cambia tipo (409 se qualcuno è già in due). L'esclusiva della sola organizzazione (`regno.esclusiva`) la controlla il programma.
4206. **Il rango** (`rango`: nome unico nell'organizzazione, ordine, `max_membri`, `capo`, `seggio_id`). Il capo è al più uno per organizzazione (unico `regno_id`+`capo`, con `capo` vero o vuoto) e tenuto da uno solo (CHECK `capo IS NULL OR max_membri = 1`). Il capogruppo D251 è il rango di capo: `PATCH /api/gruppi/{id}` con `capogruppo` crea il rango «Capogruppo» (ordine 100) se manca.
4207. **Un rango che è un seggio insedia** chi lo riceve (`regni.insedia`, con il motivo «Rango … in …»); togliere il rango non toglie dal seggio (la successione è del seggio, D301).
4208. **I requisiti** (`requisito_ingresso`, di un'organizzazione o di un tipo): `cittadinanza` (un'organizzazione che dà la cittadinanza), `razza`, `livello` (minimo; un esemplare non ha livello e non lo soddisfa), `titolo` (uno dei titoli del portatore), `classe`. Si controllano all'ingresso, salvo `forza`; il Master che compone un party da `/api/gruppi` forza sempre (come prima: nessun requisito). Forzare non supera l'esclusiva né i numeri.
4209. **Chi fa parte di un'organizzazione** (`organizzazioni.partecipanti`): i membri, più i PG cittadini se il tipo dà la cittadinanza (D298, D310). Lo usano le missioni (i membri del titolare, la conoscenza) e gli elettori di un seggio.
4210. **Chi decide per un'organizzazione** (un'offerta, una missione da prendere, D278, D274, D322): il giocatore del capo, se il capo è un PG; altrimenti, se l'organizzazione ha seggi con la facoltà `estende_missioni`, i giocatori dei PG che vi siedono; altrimenti ogni giocatore che vi ha un PG. Estendere una missione a un'organizzazione richiede di sedere in un suo seggio con la facoltà solo se ne ha (un regno sì, un party no): `regni.ha_facolta`.
4211. **La conoscenza per organizzazione** (`missione_conoscenza.regno_id`): vale per ogni organizzazione del PG (di cui è membro o cittadino). La riga del PG vince; fra le righe delle sue organizzazioni basta che una dica «conosce».
4212. **Le colonne del gruppo passano all'organizzazione** (revisione 0070): `missione_partecipazione.gruppo_id` → `regno_id`, `missione_offerta.a_gruppo_id` → `a_regno_id` (colonne che c'erano già, D310), `missione_conoscenza.gruppo_id` → `regno_id` (nuova), `seggio_elettore.gruppo_id` → `elettore_regno_id` (nuova). Nessuna doppia colonna resta.
4213. **La conversione del gruppo**: una voce `regno` con il nome del gruppo (se il nome è già preso da un'organizzazione: «nome (gruppo N)»), la riga di `regno` del tipo Party, i membri in `appartenenza` con l'esclusiva del tipo, il capogruppo con il rango «Capogruppo». L'id del gruppo cambia: è quello della sua voce. Sui dati veri: 1 gruppo, 8 membri, nessun capogruppo, nessuna missione, conoscenza, offerta o elettore che lo indicava. La 0067 (`semina_mondo`) riceve il tipo dei regni quando la chiama l'app (`tipo_regno`), come la 0069 nella scelta 4113: non è ancora sul DB vero.
4214. **Indietro**: le organizzazioni dei tipi che fanno viaggiare insieme (e non danno la cittadinanza) tornano gruppi; quelle che danno la cittadinanza restano regni; le altre si tolgono con ciò che le indica (registro). Un portatore in più party resta nel primo.
4215. **Eliminare un gruppo** (`DELETE /api/gruppi/{id}`) toglie davvero l'organizzazione e la sua voce, come prima; le organizzazioni create da `/api/organizzazioni` si archiviano (`archiviata`), come i regni (D304).
4216. **Le rotte nuove** (`/api/organizzazioni`, Master): tipi (`GET|POST /tipi`, `PATCH /tipi/{id}`, `PUT /tipi/{id}/requisiti`), organizzazioni (`GET|POST ""`, `GET|PATCH /{id}`, `PUT /{id}/requisiti`), membri (`POST /{id}/membri` {tipo, id, rango_id?, forza?}, `PATCH /{id}/membri` per il rango, `POST /{id}/membri/esce`), ranghi (`POST /{id}/ranghi`, `PATCH|DELETE /ranghi/{id}`). Il giocatore: `GET /api/organizzazioni/pg/{char_id}` (le organizzazioni del suo PG con tipo e rango; `accesso.pg_visibile`). Errori: 404, 409 per un limite, 422 per un valore. Entrare o uscire fa ciò che faceva il gruppo: gli status mantenuti, le passive «sempre» se il tipo fa viaggiare insieme, le concessioni delle missioni aperte (D253).
4217. **I pezzi del regno per ogni organizzazione** si compongono con le rotte di sempre (`/api/regni/{id}/seggi`, `/relazioni`, `/api/regni/inneschi`…): `regni.regno` accetta ogni organizzazione. Solo gli elenchi e la cittadinanza filtrano per `cittadinanza`.
4218. **Le revisioni vecchie rieseguite dopo la 0070 non rifanno il gruppo**: le prove storiche rieseguono le revisioni su un database già in testa; la 0043 (tabelle `gruppo`, «Gruppo di Alba Chiara»), la 0061 (`missione_conoscenza.gruppo_id`) e la 0063 (`missione_offerta.a_gruppo_id`) non fanno nulla se c'è già la tabella `appartenenza` (il gruppo è un'organizzazione). Le altre si fermavano già da sole.

Passo 1b (D333–D336): revisione `0071_reputazione`. Codice in `app/reputazione.py` (nuovo, il solo modulo che scrive la reputazione), `routers/reputazione.py` (nuovo), `app/missioni.py` (la ricompensa), `app/serialize.py` (la forma di sempre); regole in [REGOLE/reputazione.md](REGOLE/reputazione.md); test in `test_d333_d336.py`.

4220. **Una riga per PG e bersaglio** (`reputazione`: `pg_id`, una sola fra `npc_id`, `dio_id`, `regno_id`, `valore` intero), uniche per coppia. Il bersaglio «organizzazione» è la colonna `regno_id` (scelta 4200). Il tipo che la scheda di prima scriveva («Regionale», «PNG»…) non si salva: le risposte danno come `scope` il nome del tipo dell'organizzazione, «PNG» o «Dio».
4221. **La scala è una voce `scala_reputazione`** (`bersaglio` png | dio | organizzazione, `tipo_organizzazione_id` facoltativo, `portata` ≥ 1) con le fasce in `fascia_reputazione` (`nome`, `da`: ogni fascia vale dal suo numero in su; la prima si estende anche sotto). Per un'organizzazione vale la scala del suo tipo, se c'è, altrimenti quella di tutte le organizzazioni. Il seme: PNG ±10, organizzazioni ±100, regni (tipo Regno) ±1000, dei ±100; fasce a −1, −0,6, −0,2, +0,2, +0,6 della portata (Ostile, Diffidente, Neutrale, Amico, Venerato; per i dei Blasfemo, Inviso, Ignoto, Gradito, Eletto).
4222. **Il valore resta nella portata**: ogni cambio lo ferma a ±portata (un bersaglio senza scala non ha limite). Le fasce nuove devono stare nella portata (422 altrimenti).
4223. **Ogni cambio va nella storia** (`reputazione_evento`: delta, valore dopo, motivo, origine master | missione | innesco | conversione, partecipazione, ora del gioco e ora vera, nome del bersaglio). Togliere una riga è un cambio a zero. La storia è del Master.
4224. **La ricompensa di una missione** (`missione_reputazione`, di un finale o di un obiettivo, del modello o della partecipazione, come le altre ricompense): verso il committente (`verso_committente`) o verso un PNG, un dio, un'organizzazione per id; `valore` ≠ 0. All'apertura si copia nella partecipazione; alla chiusura cambia per ognuno dei PG che incassano (il finale raggiunto e gli obiettivi spuntati), e il resoconto lo dice (`resoconto["reputazione"]`). «Verso il committente» vale se il committente del finale è un PNG; altrimenti non cambia e il resoconto lo annota.
4225. **Gli inneschi** (`innesco_reputazione`: PG, bersaglio, delta, prossima ora, ogni quanto, testo, attivo) sono avvisi come gli altri (`app/inneschi.py`): scattati, il Master li registra (`POST /api/reputazione/inneschi/{id}/registra`), il cambio è uno per ogni scatto e la prossima ora avanza.
4226. **Il giocatore** legge le righe del proprio PG (`GET /api/reputazione/pg/{id}`, con `pg_visibile`): bersaglio, valore, portata e fascia. Non la storia, non gli inneschi.
4227. **Rotte nuove** (`/api/reputazione`): Master `GET|POST /scale`, `PATCH /scale/{id}`; `GET /pg/{id}` (anche il giocatore); Master `POST /pg/{id}` (rettifica: `delta` o `valore`, uno solo, e il `motivo`), `DELETE /pg/{id}/{riga}`, `GET /pg/{id}/storia`, `GET|POST /inneschi`, `PATCH /inneschi/{id}`, `POST /inneschi/{id}/registra`. Le missioni accettano `reputazione` in obiettivi e finali (creare e modificare).
4228. **Compatibilità**: la scheda (`serialize`, anche la forgia) porta ancora `reputation` (righe con `scope`, `target`, `value`, `range`, `label`, più `bersaglio`, `valore`, `portata`, `fascia`) e `gilda` ({nome, ruolo}: la prima organizzazione del PG che non fa viaggiare insieme e non dà la cittadinanza, con il rango; «—» se non ne ha). Scriverle con `PATCH /api/characters/{id}` è un 422 che dice dove si cambiano (anche per il giocatore, prima 403). Nel frontend la gilda esce dall'editor dell'intestazione e la tab Reputazione non si modifica più: si legge.
4229. **La conversione** (revisione 0071): ogni reputazione della scheda si cerca per nome (e alias) fra PNG, dei e organizzazioni; l'ambito di prima («PNG», «Cosmica») dice dove cercare prima. Trovata una sola volta, diventa una riga (con un evento «conversione» che ricorda la riga di prima); altrimenti, o se è un doppione, resta nelle alleanze del profilo come «Reputazione (da collegare): …». La gilda si cerca per nome fra le organizzazioni: trovata, il PG ne diventa membro con il rango del ruolo; altrimenti «Gilda (da collegare): …». «—» e «Nessuna gilda» non sono gilde. La conversione non crea organizzazioni.
4230. **Indietro**: le righe tornano `reputation` (con la portata della scala e la fascia come etichetta), le annotazioni tornano righe e lasciano il profilo; la gilda è la prima organizzazione come in 4228. Le scale, la storia, le ricompense e gli inneschi si perdono (il programma di prima non li ha).
4231. **I dati di esempio** (`seed.semina_esempio`) fanno ciò che fa la revisione, ma creano ciò che manca: la gilda di Eric («Lanterne di Valeria», Gilda di giocatori, rango «Diplomatico») e la «Gilda dei Conciatori» (Associazione) bersaglio di Kelvin.
4232. **Nessuna regola della scheda sulla reputazione** (`rules.py`): il limite è la portata della scala, tenuto da `app/reputazione.py`.
4233. **Le colonne `characters.gilda` e `characters.reputation` se ne vanno** (ricostruzione della tabella senza AUTOINCREMENT, come era).
4234. **La reputazione non entra in nessun calcolo** (come prima, D147): né la devozione né i requisiti la leggono.
4235. **Le prove storiche non confrontano gilda e reputazione** (`conftest.senza_gilda_e_reputazione`, come gli oggetti per D59): un database riportato sotto la 0070 perde le gilde e le associazioni, e risalendo la 0071 le annota invece di ricrearle, mentre il seed le consegna. La conversione stessa la prova `test_d333_d336.py`.
4260. **La fascia successiva nella risposta** (passo 2 del giocatore): ogni riga di `GET /api/reputazione/pg/{id}` porta anche `prossima_fascia` ({nome, da} della prima fascia che comincia sopra il valore e non è quella di adesso; `null` in cima alla scala o senza scala), perché la scheda la mostri al passaggio del mouse senza leggere le scale (che restano del Master). È un campo in più, calcolato: nessuna revisione. Test: `test_d333_d336.py::test_d336_il_giocatore_vede_fascia_e_numero`.
4280. **Il dettaglio delle organizzazioni per il giocatore** (risposta del 02/12 alla domanda 2 del passo 2 del giocatore): `GET /api/organizzazioni/pg/{id}` porta per ogni organizzazione anche `descrizione` (testo, vuoto se manca), `capo` ({tipo, id, nome, rango} di chi tiene il rango `capo`, `null` se nessuno) e `membri` (gli altri membri, senza il PG stesso, con il rango: dal rango più alto per `ordine`, i senza rango in fondo, poi in ordine d'ingresso). Per i tipi con il flag `cittadinanza` `membri` è `null` (possono essere tanti e il regno ha la sua pagina): resta il flag a decidere, nessun «se è un regno». Stessa rotta, stessi permessi (`pg_visibile`: il giocatore solo i propri PG, 404 altrimenti); nessuna revisione. Nella pagina dei regni, «Le mie organizzazioni»: la riga resta compatta (nome, tipo, rango; tooltip con capo e numero dei membri), al clic si apre sotto la descrizione, il capo e gli altri membri (lista in `.scroll-y`, 160 px); senza nulla da aprire la riga non è un pulsante. La modalità demo risponde con gli stessi campi. Test: `test_d329_d332.py::test_d330_il_giocatore_vede_descrizione_capo_e_membri`, `organizzazioni_giocatore.test.ts`.
4281. **La reputazione nel riquadro «Che cosa è arrivato»** (risposta del 02/12 alla domanda 2 del passo 2 del Master): `POST /api/missioni/partecipazioni/{pid}/chiudi` porta anche `reputazione`, la stessa lista del resoconto (`{verso, da, valore, a: [{pg, bersaglio, valore, fascia}], note}`), perché la finestra della chiusura e gli esiti fuori dalla finestra la mostrino senza cercare la partecipazione. Il riquadro aggiunge sotto le consegne una riga per PG e bersaglio («reputazione»: chi → verso chi, di quanto, il valore nuovo e la fascia; da quale finale o obiettivo nel tooltip) e una riga «non cambiata» con le note quando non è arrivata a nessuno (committente non PNG, bersaglio sparito); le note già dette non si ripetono sotto. Il tooltip di una partecipazione chiusa (editor) le elenca con le consegne. Il giocatore non ha il riquadro (il resoconto è del Master). Test: `test_d333_d336.py::test_d335_rettifica_missione_e_inneschi`, `missioni.test.ts`.
4290. **La revisione 0072 toglie i gruppi non più validi** (D339): il DB vero era già alla 0071, che aveva annotato i due gruppi nelle alleanze del profilo come «(da collegare)»; la 0072 toglie le righe annotate il cui nome (prima di « — ») è in `SCARTATE`, confrontato con `norm`. Le altre annotazioni restano (l'«Eclipse» di Corax). Indietro non fa nulla. I dati di esempio (`seed.py`, `api/mock.ts`) non li hanno più: Eric è il Capo dell'Eclissi. Sulla copia dei dati veri: 2 annotazioni tolte, resta «Gilda (da collegare): Eclipse». Test: `test_d333_d336.py::test_revisione_0071_converte_la_scheda_e_torna_indietro`.
4282. **«1 membro», al singolare**: i messaggi del server sui numeri (organizzazione e rango, al massimo e «più di N» quando si abbassa il limite) dicono «1 membro», «N membri». Test: `test_d329_d332.py::test_d330_il_giocatore_vede_descrizione_capo_e_membri`.

4300. **Il Maleficium nasce nel catalogo dei domini, senza dio** (D340): `dei.crea_dominio` e `POST /api/catalogo/domini` (nome, descrizione, alias, `genitore_id`; vuoto = radice) creano un dominio che nessun dio ha, subito tipo di danno (D41), con lo stesso controllo dei nomi dei tipi di danno. `dio.dominio_id` resta NOT NULL UNIQUE: è il dominio che può non avere un dio, non il contrario. `dominio_di_partenza` (D157) salta i domini senza dio. Nell'editor Magia → Domini divini c'è «+ Dominio» (nome; il genitore si sceglie poi dalla riga). Test: `test_d340_d343.py::test_d340_il_maleficium_e_un_dominio_senza_dio`.
4301. **Il ramo si riconosce da un flag, non dal nome** (D119): lo status radice porta `maledizione`, che ogni derivato eredita (`status.FLAG_INTERNI`, `catalogo.FLAGS`); la tab, il seed e il frontend leggono il flag (`app/maledizioni.py`, `lib/maledizioni.ts`). Rinominare «Maledizione» non cambia nulla.
4302. **«Non dissolvibile» è un flag ereditato** (D342): la colonna `status.dispellabile` resta di ciascuno, ma la definizione la spegne se il flag `non_dissolvibile` è proprio o di un antenato; l'op `dispel` (e `ruba_buff`) del motore legge già `dispellabile` della definizione. Così una maledizione creata nel catalogo con la casella accesa resta non dissolvibile. Test: `test_d340_d343.py::test_d342_resta_alla_morte_al_riposo_e_al_dissolvi`.
4303. **La radice seminata**: «Maledizione», polarità cattiva, `dispellabile` falso, `unibile` vero (un PG porta più maledizioni insieme), nessuna durata suggerita, tipo di danno = il Maleficium, flag `maledizione`, `persiste_alla_morte`, `non_dissolvibile`; nessun `rimosso_dal_riposo`. Il seme è una funzione della revisione 0073 (`semina`), che il seed dei dati di esempio riusa (`maledizioni.assicura_seed`, caricando la revisione come la 0071 per le scale): un dato solo.
4304. **La conversione** (revisione 0073, D343): per ogni PG, per ordine di id, ogni maledizione con un nome (spazi ripuliti) diventa uno status derivato da «Maledizione» (polarità cattiva, `dispellabile` falso) e un'istanza addosso (perenne, visibile, `veicolo` = mano, stack 1). Stesso nome = stesso status: vale la descrizione del primo, e se un'altra è diversa il registro lo dice. Un nome già di uno status fuori dal ramo diventa «nome (maledizione)» (registro). La stessa maledizione due volte sullo stesso PG si mette una volta (registro). Quelle senza nome si saltano. Su un DB senza catalogo degli status la revisione toglie solo la colonna (il seed semina poi). Indietro: la colonna torna dalle istanze del ramo addosso ai PG (la descrizione si riapre in desc, bonus, malus; quelle su PNG e creature si perdono, registro), il ramo e il Maleficium si tolgono con ciò che li indicava (un tipo di danno Maleficium di uno status che resta diventa «magico»; una ricompensa che li indicava diventa testo), `toglie` si toglie (la ricompensa diventa «Toglie: nome»). Test: `test_d340_d343.py::test_revisione_0073_converte_le_maledizioni_e_torna_indietro`.
4305. **La ricompensa che toglie** (D342): `missione_ricompensa.toglie` (BOOL, default falso). Vale solo per una voce il cui tipo dichiara `togli` nel registro delle richieste del catalogo (`TipoVoce.togli`, oggi lo status: nessun caso per tipo); niente durata né quantità (422). Alla chiusura, a ciascuno di quelli che incassano (o a quello della «una sola», come per il dare), si tolgono le istanze dello status e dei suoi derivati (`status_istanze.togli_ramo`); gli status posseduti come tratto restano (si perdono con la fonte). La consegna porta `toglie: true` e le note («Tolto a Kelvin: «Braccio degli antichi».» o «non aveva addosso»). `GET /api/missioni/voci` dice `si_toglie`. L'editor delle ricompense mostra «dà / toglie» per una voce che si toglie e nasconde quantità e durata; il testo della ricompensa comincia con «toglie». Test: `test_d340_d343.py::test_d342_una_missione_toglie_la_maledizione`, `maledizioni.test.ts`.
4306. **La scheda porta `maledizioni`**: le righe di `status_istanze.di` (stessa forma degli status addosso, stessi permessi: le nascoste solo al Master, D53) degli status del ramo, più `effetti` (le righe di modificatore, ereditate e proprie, in testo) e `concede` (le concessioni della catena, in testo). Restano anche fra gli `status`. `curses` non c'è più: inviarlo è il 422 «non esiste più» con dove si cambia (`CAMPI_TOLTI`).
4307. **La tab Maledizioni** (frontend, `components/Maledizioni.tsx`): righe compatte (nome, prima riga della descrizione, «effetti» se ne ha) in `.scroll-y`; tooltip con descrizione intera, effetti, concessioni e «resta finché…». Il giocatore legge. Il Master: «+ Dai maledizione» sceglie fra gli status del catalogo con il flag `maledizione` (non archiviati, per nome), con «Visibile al giocatore», e la dà perenne (`POST /api/status/portatori/pg/{id}`); ✕ la toglie (`DELETE /api/status/istanze/{id}`); un link porta al catalogo degli status per crearne di nuove. L'editor delle liste non ha più le maledizioni. La modalità demo ha «Braccio degli antichi» fra le maledizioni e gli status di Kelvin. Test: `maledizioni.test.ts`.
4308. **I dati di esempio**: Kelvin ha «Braccio degli antichi» (con la descrizione di D343) addosso; il seed lo crea con la stessa descrizione della revisione (`maledizioni.semina_esempio`).
4309. **I test che usavano «Maledizione» come nome di uno status qualsiasi** (`test_d88_d90.py`, `test_passo6c2.py`) ora usano «Malocchio»: il nome è del seed. Quelli che provavano le liste della scheda sulle maledizioni le provano sui famigli. I test che contano gli status addosso ai PG di esempio li contano senza la maledizione di esempio (fixture `senza_maledizioni`, e `senza_esempi` la toglie con titoli, classi e razze; `conftest.senza_maledizioni_di_esempio`); quelli che elencano il catalogo contano anche il Maleficium fra i domini e i tipi di danno, e «Maledizione» e «Braccio degli antichi» fra gli status (`conftest.STATUS_MALEDIZIONI`). Nessun dato del seed cambia per i test.
4310. **Sulla copia dei dati veri** (dalla 0071): 1 maledizione convertita (Kelvin, «Braccio degli antichi»), 1 status nuovo nel ramo; Maleficium (id 320), «Maledizione» (321), «Braccio degli antichi» (322, figlio di 321); colonna `curses` tolta; `toglie` aggiunta; `python -m migrations verifica`: «Tutto a posto».

### Inserimento dei dati: piano A–E dello studio (4400–4449)

Solo processi di creazione, nessuna regola nuova e nessuna revisione: [STUDIO_INSERIMENTO.md](STUDIO_INSERIMENTO.md). Codice nuovo in `components/SceltaRicerca.tsx`, `components/RigheInBlocco.tsx`, `lib/scelta.ts`, `lib/righe.ts`, `lib/bozze.ts`; test in `scelta.test.ts` e `backend/tests/test_inserimento.py`.

4400. **Il menu con ricerca è uno solo** (`SceltaRicerca`, la logica pura in `lib/scelta.ts`): un campo di testo che filtra per nome e alias senza accenti né maiuscole (prima chi comincia così, poi chi lo contiene; al più 200 righe), con gruppi, frecce, Invio ed Esc. Il menu si apre **sotto il campo, nel flusso della pagina** (non sopra, non fuori dal riquadro): dentro le finestre e le liste che scorrono non viene tagliato e non fa nascere barre di scorrimento orizzontali; la lista ha `.scroll-y` e un'altezza massima.
4401. **«+ Crea "testo"» solo dove il server crea già con il solo nome**: concessioni (abilità passive e attive; oggetti), titoli e classi di un PNG, titoli e talenti della scheda, dei delle devozioni, committente PNG di una missione, tipo di un'organizzazione nuova, tipo di un possedimento nuovo. La riga compare solo se il testo non è già il nome di una voce del menu (stesso confronto della ricerca). Lo status al volo non c'è (D4, domanda 2 dello studio). Nessuna rotta nuova.
4402. **Al volo nasce un abbozzo dove la voce ha già lo stato**: `POST /api/titoli`, `POST /api/talenti` e `POST /api/oggetti` accettano `abbozzo` (falso di default: le chiamate di sempre non cambiano), che scrive `voce.stato = "abbozzo"`; `catalogo.definisci` lo porta a «definita» alla prima modifica, come per classi e razze. `abbozzo` non è un campo della modifica (PATCH lo ignora). `GET /api/oggetti/definizioni` porta `stato`. Abilità, dei, tipi di organizzazione, pezzi dei regni e PNG creati al volo nascono come prima (definiti, o senza stato): DA_RIVEDERE.
4403. **«Da completare» legge lo stato che c'è** (`voce.stato == "abbozzo"`, oppure il vecchio `abbozzo` delle risposte che lo portano): ogni elenco del catalogo (`catalogo/Comuni.tsx` → `Elenco`) mostra il contatore «N da completare» quando ce n'è almeno uno; il clic filtra l'elenco sui soli abbozzi e il secondo clic lo toglie. Nessuna tabella, nessuna rotta.
4404. **«Salva e nuova» è un secondo pulsante di invio** dello stesso modulo (`value="nuova"`, `vuoleNuova`): salva come «Salva», poi apre una voce nuova vuota invece di restare su quella salvata.
4405. **«Duplica» copia nel browser**: apre una voce nuova con i campi della voce aperta e il nome «… (copia)» (o «(copia 2)», … se il nome è preso); niente si scrive finché non si crea. Le concessioni, i modificatori e i comportamenti (dell'oggetto, salvati dopo la creazione con la rotta di sempre) si copiano senza gli id; i campi che devono essere unici (il codice di una sfera, il dominio di un dio) si lasciano vuoti, con una nota. Non c'è per le statistiche (flag esclusivi e codici), i gruppi e il bestiario (che non ho toccato: lo cura un'altra parte del lavoro).
4406. **Le bozze durature stanno nel `localStorage` del browser**, una per sezione e voce (`statisfy:bozza:<sezione>:<voce|nuova>`), scritte a ogni modifica, tolte al salvataggio o all'annulla, scadute dopo 30 giorni; ogni lettura e scrittura è in `try/catch` (in una finestra privata non si salva nulla e la pagina funziona). Riaprendo una voce con una bozza, l'editor la riprende e lo dice («ripresa la bozza non salvata»). Le bozze restano di quel browser: non arrivano agli altri né al server.
4407. **L'avviso sulle modifiche non salvate**: `beforeunload` mentre un editor è «sporco» e una conferma quando si cambia voce, tab o si apre «nuova» (`puoiLasciare`); la bozza resta comunque.
4408. **Le righe in blocco** (`RigheInBlocco`, la lettura in `lib/righe.ts`): un riquadro «uno per riga» che toglie puntini e numeri in testa, legge «×N» (o «xN») in fondo, scarta le righe vuote e i doppioni, e dice gli errori per riga prima di inviare. Le righe si aggiungono **una dopo l'altra con la rotta della riga singola**; alla prima che il server rifiuta si ferma e lascia nel campo le righe non aggiunte. Obiettivi: «×N» = conteggio, una casella «segreti» vale per tutte. Ranghi: «×N» = al più N membri; l'ordine lo danno le righe (la prima più in alto), sotto i ranghi che ci sono già; capo e seggio si danno poi con «Modifica».

### Ottimizzazione, giro 5: la memoria del catalogo (4450–4459)

TRIZ giro 4, tensione 10 (DA_RIVEDERE). Solo prestazioni, **nessun cambiamento al tavolo**: le risposte di 310 richieste (ogni `GET /api/…` senza parametri, la scheda, le abilità e gli oggetti di ogni PG, missioni, regni, status addosso, come Master e come i due giocatori, più scritture e riletture: status dati, level up, tempo che passa, abilità date e create) sono state confrontate prima e dopo: identiche byte per byte (`json.dumps(sort_keys=True)`, orari a parte). Le misure sono in DA_RIVEDERE («Ottimizzazione, giro 5»).

4450. **Da dove veniva il costo.** La memoria per sessione c'era già (D3950, scelte 4100–4105): nelle letture le istruzioni ripetute erano poche (la scheda di un PG: 89 istruzioni, quasi tutte diverse). Il costo stava nelle **scritture**: ogni `flush` svuotava tutta la memoria, e una richiesta che scrive a passi (il tempo che passa, uno status dato, un level up) rileggeva da capo le definizioni del catalogo dopo ogni passo (le risorse: 8 istruzioni, ripetute 7 volte in `POST /api/tempo/avanza`), anche se aveva scritto solo righe di un PG.
4451. **Una memoria del catalogo che resiste alle scritture dello stato** (`memo.di_catalogo`). Le tabelle dello **stato** (`memo.STATO`: utenti, campagna/orologio, PG, PNG, esemplari, ciò che hanno addosso, conoscono, usano, ricevono, appartenenze, reputazione, e il tavolo: scontri, tiri, diario, richieste, legami) non contengono definizioni; una tabella che non è elencata conta come catalogo. Un ricordo del catalogo vale finché **nessuno scrive una tabella del catalogo**: un contatore di processo avanza a ogni istruzione SQL che la scrive (riconosciuta dal testo: `INSERT`/`UPDATE`/`DELETE`/`REPLACE` sulla tabella; ogni altra scrittura conta come catalogo), da qualunque sessione o connessione, e di nuovo alla conferma o all'annullamento della transazione che l'ha scritta (gli altri la vedono da lì; un annullamento, anche di un savepoint, la toglie). Una cancellazione conta anche per le tabelle che le foreign key `ON DELETE` si portano dietro (cancellare un PG tocca missioni e possedimenti: conta come catalogo). Finché la sessione ha in sospeso oggetti del catalogo, il ricordo non si usa. `dimentica` svuota anche questa memoria. La memoria di sempre (`di_sessione`) non cambia.
4452. **Che cosa è una definizione del catalogo**: un calcolo che legge solo tabelle del catalogo, con istruzioni SQL o da oggetti del catalogo. Il calcolo **registra le tabelle che legge** (dal testo delle istruzioni): se ne legge una dello stato, o usa un ricordo di `di_sessione`, si ricorda come ogni altro (`di_sessione`) e chi lo usa dentro un'altra definizione la fa scendere allo stesso modo. Il limite, scritto nel modulo: il registro non vede un oggetto dello stato già caricato e letto senza SQL; per questo una definizione non riceve mai un portatore. Passano da `di_catalogo`: le definizioni degli status e i loro genitori, quelle delle risorse, i nomi delle voci, i genitori delle classi, i tipi di possedimento, i flag e i tipi delle organizzazioni (prima in `di_sessione`), e ora anche i flag di un gruppo di voci (`catalogo.flag_di`), le fonti esterne che concedono (`concessioni.esterne_che_concedono`), le concessioni di un gruppo di fonti (`concessioni._righe_di`, comune alle vincolanti e agli status vincolati), le righe vincolate e i nomi delle statistiche delle fonti (`statistiche_fonte`), la scala e le fasce della reputazione, il regno in breve della scheda (`regni.regno_breve`).
4453. **Tre letture del portatore passano dalla memoria di sempre** (`di_sessione`, svuotata a ogni scrittura): i modificatori di un portatore (`modificatori.del_portatore`, per portatore e abilità in uso: la scheda li chiedeva due volte), le istanze di status addosso (`status_istanze._righe`: quattro volte nella scheda) e le istanze di abilità (`pg_abilita._righe`). Come le fonti di un portatore (D3950) usano del portatore solo l'id. Gli oggetti restituiti sono quelli della sessione (come prima: una nuova lettura restituiva gli stessi oggetti dalla mappa delle identità); l'elenco è una copia.
4454. **Gli oggetti già caricati non cambiano con la memoria**: rileggere un oggetto della sessione dopo che un'altra sessione l'ha cambiato dà ancora il valore vecchio (la mappa delle identità di SQLAlchemy), con o senza memoria; le letture per colonne (`catalogo.nomi`) vedono il nuovo. È il comportamento di sempre, la prova lo usa così.
4455. **Le prove** (`tests/test_memo.py`, sei nuove): il catalogo resta lo stesso oggetto dopo una scrittura dello stato (in sospeso, flush, conferma); segue ogni sua scrittura (in sospeso, flush, `update` a mano, annullamento, conferma di un'altra sessione) e l'annullamento di un savepoint; un calcolo che legge lo stato (e chi lo usa) non resiste a un flush; quali istruzioni contano come scritture del catalogo; dare uno status e rileggere modificatori e numeri del PG nella stessa sessione, e la stessa cosa dalle rotte (status dato, scheda riletta).
4456. **Non fatto: una memoria fra richieste.** Il contatore di processo la renderebbe possibile (la scheda risparmierebbe ancora ~30 istruzioni su ~89), ma ogni scrittura fuori da SQLAlchemy la ingannerebbe: i test copiano il DB modello sopra quello dell'app con l'API di backup di SQLite, e un ripristino a mano farebbe lo stesso. Resta una proposta (DA_RIVEDERE). **Fatta poi con D367** (scelte 4750–4758), con il controllo di `PRAGMA data_version`.

### D344–D350: specie e famigli, passo 1 (4320–4339)

Revisione `0074_specie_e_famigli`; regole in [REGOLE/famigli.md](REGOLE/famigli.md); ipotesi e domande in [DA_RIVEDERE.md](DA_RIVEDERE.md). Stalle, comandi e visibilità del legame sono il passo 2 (dopo D354).

4320. **Le statistiche della specie sono righe** (D345): `specie_statistica(creatura_id FK creatura CASCADE, statistica_id FK statistica, base, crescita, UNIQUE(creatura_id, statistica_id))`. Una statistica del catalogo per riga, per id; `base` ≥ 0 e la crescita (anche negativa) li controlla `famigli.imposta_statistiche`, che sostituisce tutte le righe della specie (`[]` = nessuna). Una statistica sconosciuta o ripetuta: 422.
4321. **Il valore al livello** (D345): `max(0, base + crescita × moltiplicatore × (L − riferimento))`, riferimento = `creatura.livello_base` (vuoto = 1), moltiplicatore = quello della rarità della **specie** (`famigli.valore_al_livello`). Si calcola in lettura: l'esemplare non ha righe di statistica (`famigli.statistiche_esemplare` le costruisce nella forma di una scheda, con il valore nella colonna «iniziale», perché le formule le leggano come quelle di un PG).
4322. **La crescita per rarità è una regola del Master** (D345, D26): chiavi `crescita_<rarità>` in `regola` (`app/regole.py`, da 0,01 a 100), una per gradino della scala; partenza comune 1, +0,25 per gradino, divino 2,75 (`regole.CRESCITA_SEED`, scritta anche dalla revisione). `PUT /api/catalogo/creature/crescita/{rarita}`; il bestiario la porta in `crescita: [{chiave, valore}]`. Una specie senza rarità: 1.
4323. **Le risorse dell'esemplare vengono dalle formule di tutti** (D345): `famigli.scheda` dà `{stats, risorse}` con `rules.owned_resources(..., sistema=True)` (vita, mana, stamina e le risorse di cui l'esemplare ha una riga) e i modificatori che porta (`MOD.del_portatore`). `serialize.creature_input` la usa quando la specie ha statistiche; senza, resta la scala del livello (D233), come prima.
4324. **«Cavalcabile» è una colonna della specie** (D344): `creatura.cavalcabile BOOL NOT NULL DEFAULT 0`. Famiglio, cavalcatura ed evocazione non sono tipi: un esemplare legato è un pet, e ciò che la specie sa fare lo dicono i suoi pezzi (D112, D119).
4325. **La specie è una fonte di concessioni** (D346): `concessioni.registra_fonte("creatura", …, vincolata_proposta=True)`; le concessioni si scrivono con `CONC.imposta` (campo `concessioni` di `POST/PATCH /api/catalogo/creature`, `concedibili` nella sezione). Nessun PG o PNG detiene una specie: a loro non arriva nulla. All'esemplare arrivano in lettura le **abilità** concesse (`famigli.abilita_di`, `da: "specie"`, con il grado della concessione o 1), senza istanze.
4326. **Le abilità sue dell'esemplare sono istanze** (D346, supera la scelta 213): `pg_abilita.creatura_id` (FK creatura_istanza CASCADE), CHECK `portatore` = esattamente uno fra `pg_id`, `npc_id`, `creatura_id`; `UNIQUE(id, creatura_id)` e le FK composte di `parent_id` e `fuso_in_id` anche per la creatura. In `app/pg_abilita.py` `COLONNE_ISTANZA` ha i tre portatori, `COLONNA` resta quello di chi ha una scheda (PG e PNG: ricariche, insight, motore); `colonna_di(r)` dice il portatore di un'istanza (usato da `gruppo` e `uso.insieme_a`).
4327. **L'esperienza dell'esemplare** (D347): `creatura_istanza.exp_pct REAL NOT NULL DEFAULT 0` (CHECK 0 ≤ exp_pct < 100), `descrizione TEXT NULL`. `famigli.dai_exp` usa `rules.gain_exp` (ogni 100% un livello, fino a `creature.LIVELLO_MAX`); `famigli.rettifica` corregge nome (uguale alla specie = vuoto), descrizione, livello, esperienza.
4328. **Il legame è uno status** (D344, D123): «Legame permanente» (radice, polarità buona, `dispellabile` falso, non unibile, nessuna durata), flag `legame_permanente` (interno, `status.FLAG_INTERNI`), `persiste_alla_morte`, `non_dissolvibile`. Il nome non è «Legame» perché quello c'è già (lo status di scontro che divide il danno, id 66 sui dati veri); se il nome è preso da altro, «Legame permanente (famigli)». Il seme è una funzione della revisione (`semina`) che l'app riusa (`famigli.assicura_seed`), come per le maledizioni.
4329. **Chi è il padrone**: l'istanza di «Legame permanente» sta sull'esemplare (`status_istanza.creatura_id`) con `usata_da_pg_id` = il PG; perenne, visibile, `veicolo` = mano. Il ramo si riconosce dal flag (`famigli.ramo`), mai dal nome. Sciogliere toglie l'istanza; l'esemplare resta, con statistiche e abilità.
4330. **Il controllo è una derivata** (D350): `rules.DERIVED["controllo"]` («Controllo (pet)», parametro `base` = 1, formula «1»), con i modificatori come ogni derivata (bersaglio `derivata` `controllo`). `famigli.lega` conta gli esemplari legati e rifiuta oltre il valore (422 con il messaggio «oltre il limite»), salvo `oltre_il_limite`; chi ne ha già di più li tiene.
4331. **Le rotte** `/api/famigli/pg/{char_id}` (`routers/famigli.py`): `GET` per il giocatore del PG e il Master; lega, rettifica, exp, sciogli, abilità sue (dai, imposta, togli) solo Master. Ogni risposta è `famigli.per_scheda` (`{controllo, legati, esemplari}`), la stessa forma di `famigli` nella scheda. Un esemplare non legato a quel PG: 422.
4332. **La scheda porta `famigli`, non più `pets`** (D344, D349): `pets` e `rimossi` sono in `schemas.CAMPI_TOLTI` (422 «non esiste più», con dove si fa). Con `pets` se ne vanno le liste con id della scheda (D35): `rules.LIST_FIELDS`, `ensure_list_ids`, `new_item_id`, il controllo delle liste in `sheet_errors`, l'ascoltatore `_list_ids` dei modelli, `seed.migrate`, `merge_list` e `LIST_LABELS` della rotta.
4333. **La conversione** (revisione 0074, D349): per PG in ordine di id, ogni famiglio di `pets` diventa un esemplare (nome se diverso da quello della specie, livello, «Passiva: …» nella descrizione, esperienza 0) e un'istanza di «Legame permanente». La specie si cerca per nome e alias fra le creature del bestiario, se no nasce come abbozzo (e la riga `creatura` si crea se manca). Ogni abilità si cerca per nome fra le abilità (una: quella; più d'una: la skill, se no la prima, registro), se no nasce come abbozzo di skill; il grado resta entro 1..X (registro se cambia), «MAX» = 100%, una ripetuta si tiene una volta (registro). Un famiglio senza nome né specie si salta (registro). Su un DB senza catalogo degli status la colonna si toglie e basta (il seed semina poi). Poi `characters.pets` si toglie (ricostruzione senza AUTOINCREMENT, come era).
4334. **Indietro**: `pets` torna dagli esemplari legati ai PG (`{id: "el-fam<id>", name, species, lvl, passive (dalla descrizione «Passiva: …»), skills: [{name, lvl, pct}]}`); gli esemplari legati se ne vanno con ciò che li indicava; «Legame permanente» si toglie; le abilità sue di esemplari non legati si perdono (registro); `pg_abilita` torna a due portatori; `specie_statistica`, le colonne nuove e le regole `crescita_*` si tolgono. Specie e abilità nate come abbozzi restano (il programma di prima le conosce).
4335. **Il bestiario** (`routers/catalogo.py`): ogni specie porta `statistiche` ({statistica_id, codice, nome, base, crescita}), `cavalcabile`, `concessioni`; la sezione `crescita`, `statistiche` (quelle del catalogo fra cui scegliere) e `concedibili`. `POST`/`PATCH` accettano `statistiche`, `cavalcabile`, `concessioni` (il `PATCH` tocca solo i campi inviati) e rispondono con le `note` delle concessioni.
4336. **I dati di esempio non hanno pet legati**: il seed semina solo «Legame permanente» (`famigli.assicura_seed`) e non scrive più `pets`. Un esemplare legato è una `creatura_istanza` (id, status addosso) e una specie nel bestiario: nei dati di esempio cambierebbe gli id degli esemplari negli scontri e il bestiario di partenza su cui contano molti test, per un dato che il Master crea in un clic («+ Lega pet»). I famigli di Kelvin li porta la conversione dei dati veri; la modalità demo del frontend li mostra.
4337. **Il frontend**: la tab «Pet» della scheda (`components/Famigli.tsx`) ha righe compatte in `.scroll-y` (nome, livello, specie e statistiche; tooltip con tutto, `lib/famigli.ts`) e in cima «Controllo legati / controllo». Il Master: «+ Lega pet» (specie non archiviate del bestiario, nome, livello, «Oltre il limite» solo se serve), ✎ (correggi nome, livello, EXP; dai EXP; abilità sue: dai dal catalogo, ✕ toglie), ✕ scioglie (con conferma). L'editor delle liste non ha più i pet (resta la reputazione, che dalla 0071 non si modifica da lì). Il bestiario (`pages/catalogo/Bestiario.tsx`) ha «Cavalcabile», le righe «Statistiche» (statistica, base, crescita; tooltip con il valore a +10 e +50 livelli), «Che cosa concede» (`ConcessioniEditor`) e il pannello «Crescita per rarità». La modalità demo ha i due pet di Kelvin. Test: `famigli.test.ts`.
4338. **I test**: quelli che provavano le liste della scheda sui famigli (`test_master_edit.py`, `test_corner_cases.py`, `test_d107.py`) ora provano che `pets` e `rimossi` sono un 422; quelli che elencano gli status di partenza contano anche «Legame permanente» (`conftest.STATUS_FAMIGLI`, e `STATUS_AGGIUNTI` = maledizioni + famigli); `/api/regole` elenca anche le `crescita_*` (`test_d88_d90.py`); `pg_abilita` ha la colonna `creatura_id` e il vincolo `uq_pg_abilita_id_creatura_id` (`test_passo7b.py`, e nelle prove storiche `test_d81.py`, `test_d61_d73.py`); le prove storiche contano anche «Legame permanente» con i suoi tre flag (che scendendo sotto la 0074 se ne va) e la fonte `creatura`; le schede di un DB di prima risalito non confrontano `famigli` (`conftest.senza_id_risorse`, come gli oggetti): i pet scritti risalendo diventano esemplari, mentre i dati di esempio non ne hanno.
4339. **Sulla copia dei dati veri** (dalla 0071): 2 famigli convertiti (Celsius, Lv 56, e Fahrenheit, Lv 3, di Kelvin), 2 specie nuove come abbozzi (Topo dei Ghiacci, Wyrm del Fuoco), 3 abilità date, 2 nuove come abbozzi di skill (Morso glaciale, Mimetismo nella neve; «Ignis» è la skill già nel catalogo, id 88); «Legame permanente» = status 323; 8 regole `crescita_*`; colonna `pets` tolta; `python -m migrations verifica`: «Tutto a posto».

### D355: import ed export JSON del catalogo (4500–4513)

Nessuna revisione: solo lettura e scrittura delle tabelle che ci sono. Codice in `app/catalogo_json.py`, `routers/catalogo_json.py`, `frontend/src/pages/catalogo/ImportExport.tsx`, `lib/importExport.ts`, `api/catalogoJson.ts`; regole in [REGOLE/import_export.md](REGOLE/import_export.md); ipotesi in [DA_RIVEDERE.md](DA_RIVEDERE.md).

4500. **Il formato** (`formato: "statisfy-catalogo"`, `versione: 1`): `{voci: [{tipo, sottotipo?, nome, id?, descrizione, stato, x_ciclo, alias, dati?, righe?}], combinazioni_status: [...], regole: {chiave: valore}}`. `dati` = le colonne della tabella del tipo, `righe` = `{tabella: [righe]}` delle tabelle che appartengono alla voce. Le colonne hanno i nomi del DB: il file si scrive anche a mano o con un agente guardando un export. Un'altra versione del formato: 422 prima di guardare le voci.
4501. **Che cosa è catalogo lo dice un elenco** (`CATALOGO` e `FUORI` in `catalogo_json.py`): la voce, la tabella del tipo (18 tipi con tabella propria; gli altri, come i pezzi dei regni e i tipi di organizzazione, sono solo `voce`), 21 tabelle di righe con la colonna della voce a cui appartengono (`SATELLITI`: flag, rigenerazioni, compatibilità fra sfere, «alla scadenza», genitori, statistiche delle specie, categorie e slot e requisiti degli oggetti, sfere degli incantesimi, dati e aggiunte ed eccezioni delle abilità, modificatori, concessioni, statistiche di una fonte, modificatori delle misure, fasce di reputazione, requisiti d'ingresso di un tipo di organizzazione), gli alias, le formule, le combinazioni fra status, le regole. Tutto il resto è `FUORI`. Un test vuole che ogni tabella dei modelli stia in uno dei due: una tabella nuova (anche di un lavoro in parallelo) lo fa fallire finché non si sceglie. Le voci `regno` sono istanze (D329) e restano fuori; si possono indicare (un requisito «cittadinanza»), non nascono abbozzi.
4502. **Riferimenti per tipo e nome**: una colonna che punta a una voce (a `voce` o alla tabella di un tipo) vale `{tipo, sottotipo?, nome, id}`. L'import cerca il nome e poi gli alias di quel tipo (`catalogo.norm`, D6) e **non usa mai l'id**: in un altro DB lo stesso id è un'altra voce. Senza sottotipo un'abilità si trova se il nome è di una sola; per farla nascere abbozzo il sottotipo serve. Una colonna verso una tabella fuori dal catalogo (missione, utente) non viaggia, e le righe che la usano (la concessione di una missione, il requisito di un'organizzazione precisa) non sono catalogo. `creata_da` non viaggia: le voci nuove sono del Master che importa.
4503. **Le formule viaggiano dentro chi le usa** (`{base, fonte, termini}`): non hanno nome. All'aggiornamento si riscrive la formula che c'è (stesso id), non se ne crea un'altra.
4504. **Gli id dentro i campi JSON** (la meccanica di un'abilità): `voce:<id>` e `#voce:<id>` e un numero sotto `status_id` diventano `{"$voce": rif, "$forma": "voce:"}` (senza `$forma` = il numero); l'import li riporta agli id del DB. La meccanica si controlla con `mech.parse` come negli editor.
4505. **Prova a secco e applicazione sono lo stesso giro**: tutto in una transazione, ogni voce nel suo savepoint (un errore toglie solo ciò che quella voce aveva scritto, abbozzi compresi, e il rapporto lo dice); alla fine rollback, oppure commit se `applica` e nessun errore. Il driver di SQLite apre la transazione solo alla prima scrittura, e un SAVEPOINT arrivato prima ne apre una sua che il RELEASE conferma: l'import apre la transazione con una scrittura che non tocca nulla (`UPDATE regola … WHERE chiave IS NULL`) prima del primo savepoint. Le scritture passano da SQLAlchemy Core: la memoria del catalogo (scelte 4450–4456) le vede, e `voce.version` sale quando una voce cambia (un editor aperto prima riceve il 409 di sempre).
4506. **Il giro in tre passi**: (1) le voci nuove del file nascono con i soli campi obbligatori della loro tabella, prima i domini (un dio ne indica uno); (2) ogni voce scrive i suoi campi, gli alias e le righe, quando ormai tutte le voci del file esistono (riferimenti incrociati e cicli fra status non danno problemi); (3) le voci che c'erano si riesportano e si confrontano con il loro export di prima: «aggiorna» con l'elenco dei campi cambiati, oppure «invariata». Poi le combinazioni, le regole (`regole.imposta`, con i suoi limiti) e, per ogni statistica nuova, `modificatori.copri_statistica` come fa l'editor.
4507. **Gli abbozzi** nascono con il nome e i campi obbligatori: il codice di una statistica, di una risorsa o di una sfera e la chiave di un dio si ricavano dal nome (libero, con un numero se serve); una risorsa ha una formula vuota; un dio prende il dominio con il suo nome se è libero, se no ne nasce uno abbozzo («Dominio di …»). Una scala di reputazione non nasce abbozzo (bersaglio e portata non si inventano): errore.
4508. **Un campo assente non si tocca; un elenco di righe presente diventa quello del file.** Le righe si abbinano per il vincolo di unicità che comprende la voce (una concessione no, un modificatore no) o per la chiave primaria composta; dove non c'è, per posizione nell'ordine canonico dell'export: una riga uguale resta con il suo id (la concessione a cui punta una consegna), una riga in più si toglie. **L'import non tocca ciò che i personaggi hanno ricevuto**: una riga che una tabella fuori dal catalogo indica (una concessione con consegne o istanze vincolate, le statistiche di una fonte già donate) non si cambia né si toglie: la voce ha un errore e il messaggio manda al suo editor, che riallinea chi la possiede (`concessioni.imposta`). Senza questo controllo il CASCADE del database toglierebbe le istanze dei PG. Una concessione **nuova** invece si aggiunge senza consegnarla a chi detiene già la fonte (DA_RIVEDERE).
4509. **Le combinazioni fra status sono una sezione a sé** perché `status_a_id < status_b_id` dipende dagli id: si scrivono in ordine e si aggiungono se mancano, mai si tolgono.
4510. **I controlli dell'import** sono quelli del database (unicità, CHECK, foreign key: il messaggio dice quale), il tipo di ogni valore secondo la colonna (intero, numero, vero/falso, testo con la sua lunghezza), le colonne sconosciute, i flag sconosciuti o su una fonte che non ne porta (D83), il tipo di ogni riferimento, i doppioni nel file. I controlli degli editor che non sono vincoli del database non si ripetono (DA_RIVEDERE).
4511. **Le rotte**: `GET /api/catalogo/export` (allegato `catalogo-AAAA-MM-GG.json`) e `POST /api/catalogo/import` in multipart (`file`, `modo` = aggiorna | salta, `applica`), per stare nel limite di 6 MB invece di 1 (il JSON). `NaN` e `Infinity` nel file: 422, come per ogni JSON. Solo Master.
4512. **Il frontend**: Mondo → Catalogo → «Import/Export». «Scarica il catalogo»; «Importa»: si sceglie il file e il modo, la prova a secco parte da sola; contatori, poi un elenco in `.scroll-y` (errori, nuove, che cambiano, abbozzi; le uguali con una casella), una riga per voce con il dettaglio nel tooltip; «Applica (N modifiche)» con conferma, spento se ci sono errori o nulla da fare. Test: `import_export.test.ts`.
4513. **Sui dati veri** (copia della 0071 migrata alla 0074): export di 284 voci (73 categorie di oggetti, 43 status, 18 oggetti, 16 abilità, 13 titoli, 12 tipi di possedimento, 11 statistiche, …), 260 righe, 9 regole, 0 combinazioni, 107 KB, in 0,07 s. Prova a secco sul DB del seed: 4 nuove (2 abilità, 2 specie), 280 uguali, 0 abbozzi, 0 errori, 0,4 s. Applicato su un DB appena migrato senza seed: 66 nuove, 1 cambiata («Debolezza post-mortem»: le statistiche in più), 217 uguali; il nuovo export è uguale a quello dei dati veri salvo gli id, e reimportato dà 284 uguali.

### D358–D359: un innesco solo, il party sciolto si archivia (4550–4569)

4550. **Una tabella, un motore, una rotta** (D358): `innesco` (revisione 0075) è letta e scritta solo da `app/inneschi.py`, che tiene anche il nucleo del tempo di sempre (`rimasti`, `scatti`, `dopo`, `fine`, `passata`). Rotta unica `/api/inneschi` (`routers/inneschi.py`, solo Master); `/api/regni/inneschi` e `/api/reputazione/inneschi` non ci sono più. Il dettaglio di un regno (`inneschi`) e il contratto di un vassallaggio (`contratto`) sono le stesse righe filtrate (`inneschi.elenco`), con la stessa forma.
4551. **Chi lo possiede**: esattamente uno fra `regno_id` (un'organizzazione di qualunque tipo, D329), `vassallaggio_id`, `pg_id` (CHECK `proprietario`), CASCADE. Le rotte lo dicono `proprietario: {tipo: organizzazione | vassallaggio | pg, id}` («regno» e «gruppo» valgono «organizzazione», come per la reputazione, scelta 4204). Chi lo possiede non cambia dopo la creazione.
4552. **L'azione è un nome, senza CHECK** (D358: «i sistemi nuovi aggiungono azioni, non tabelle»): `azione TEXT(30)`, il nome di un tipo di azione registrato in `inneschi.AZIONI` con `nuova_azione(Azione(...))` dal modulo del suo sistema, all'import (`inneschi.azioni()` importa `regni` e `reputazione` per averle tutte). Un'`Azione` dice: di chi può essere (`proprietari`), quali dati usa (`dati`, fra `bersaglio`, `delta`, `misura_id`, `percentuale`, `quantita`), come si valida, il testo dell'avviso, che cosa fa alla registrazione (ritorna le chiavi dell'esito), ciò che aggiunge alla risposta (`extra`). Un dato che l'azione non usa è un 422; un'azione sconosciuta un 422.
4553. **I dati delle azioni sono colonne per id**, non JSON: il bersaglio `bersaglio_npc_id | bersaglio_dio_id | bersaglio_regno_id` (al più uno, CHECK `bersaglio`, CASCADE: tolto il bersaglio l'innesco se ne va, come prima), `delta` (vuoto o ≠ 0), `misura_id` (FK voce), `percentuale | quantita` (non insieme). Un'azione nuova che abbia bisogno di un'altra entità (uno status, una missione da aprire) aggiunge la sua colonna con una revisione: le chiavi esterne restano vere.
4554. **Le azioni di oggi**: `avviso` (di un'organizzazione, di un vassallaggio o di un PG; nessun dato; registrato va nella storia dei regni, `regno_evento` genere «registrazione», se non è di un PG), `dovuto` (di un vassallaggio; la misura e quanto; registrato scrive la storia con il dovuto e lo ritorna, nessun trasferimento: scelta 4041; in `app/regni.py`), `reputazione` (di un PG; bersaglio e delta; registrata chiama `reputazione.cambia(delta × scatti, origine «innesco», motivo = la nota o il testo)` e ritorna la `riga`; in `app/reputazione.py`). La missione da proporre (`missione_id`) vale per ogni azione e va nel testo dell'avviso.
4555. **Il motore**: scattato è un avviso calcolato in lettura (`inneschi.scattato`: 0 se fermo o se l'organizzazione che lo possiede è archiviata, D304, D359); `registra` fa l'azione una volta per tutti gli scatti, poi la prossima ora va oltre adesso o l'innesco si ferma (come prima). «Non ancora scattato» è 409 per tutti (la reputazione dava 422). `avvisi` = gli inneschi scattati con il testo dell'avviso (`avviso`). Gli avvisi dei regni (`GET /api/regni/avvisi`, tipo `innesco`) sono quelli che non sono di un PG, nella forma di prima.
4556. **«Il tempo passa» usa la tabella unica** (`POST /api/tempo/avanza`): conta gli scatti prima (`conta_scatti`) e dopo, e risponde `inneschi: [{id, azione, scatti, avviso}]` con quelli scattati (o scattati più volte) in quel passo. Non registra niente: lo fa il Master. Il frontend lo dice nel toast e in una riga del pannello «Il tempo passa».
4557. **La risposta** (`inneschi.api`) è una sola per ogni azione: `{id, azione, proprietario {tipo, id, nome}, regno_id, vassallaggio_id, pg, testo, prossima_ora, calendario, ogni_s, attivo, scattato, secondi_rimasti, missione, bersaglio, delta, misura, percentuale, quantita, dovuto}`; ciò che l'azione non usa è vuoto. Il nome di un vassallaggio è «vassallo → signore» (`regni.nome_vassallaggio`). `POST …/registra` → `{innesco, scatti, …esito}` (`dovuto` o `riga`).
4558. **La conversione** (revisione 0075): ogni riga di `innesco_regno` diventa un innesco con lo **stesso id** (così `regno_evento.innesco_id` resta giusto): `dovuto` se è di un vassallaggio (con misura e quanto), `avviso` se è di un regno (misura e quanto, che la 0067 non permetteva per un regno, restano vuoti). Ogni riga di `innesco_reputazione` diventa un `reputazione` del PG, con un id nuovo dopo quelli dei regni. `regno_evento` si ricostruisce con la chiave esterna verso `innesco`. Poi le due tabelle si tolgono. Idempotente (un id già presente non si copia due volte).
4559. **Indietro**: `avviso` e `dovuto` di un'organizzazione o di un vassallaggio tornano in `innesco_regno` con lo stesso id; `reputazione` in `innesco_reputazione`; gli altri (un `avviso` di un PG, azioni arrivate dopo) si perdono con una riga di registro ciascuno e il conto; la storia che indicava un innesco perso resta senza (`innesco_id` vuoto), poi torna la chiave verso `innesco_regno`.
4560. **Il frontend**: `api/inneschi.ts` (`inneschiApi`: `elenco(filtro)`, `crea`, `modifica`, `elimina`, `registra`; il tipo `Innesco` unico, riesportato da `api/regni.ts`). `components/regni/Inneschi.tsx` riceve `di = {tipo: organizzazione | vassallaggio, id}` e crea `avviso` o `dovuto`; gli avvisi dei regni registrano con la rotta unica; la vista «Inneschi di reputazione» (`components/organizzazioni/Reputazione.tsx`) chiede `azione=reputazione` e crea con `proprietario: {tipo: pg}`. Nessun cambio di schermata oltre alle rotte.
4561. **I test di prima** (`test_regni.py` d302/d306, `test_d333_d336.py` d335) usano la rotta unica; il «non ancora scattato» della reputazione è un 409. Le prove nuove in `test_d358_d359.py`; una registra per prova un tipo di azione che non esiste nell'app e lo toglie alla fine (`inneschi.AZIONI`).
4562. **Sulla copia dei dati veri** (dalla 0071, `?mode=ro` → scratchpad): `innesco_regno` e `innesco_reputazione` erano vuote: 0 inneschi di regni, 0 contratti, 0 di reputazione; `innesco` nasce vuota, `regno_evento.innesco_id` → `innesco` (SET NULL), le due tabelle tolte; `python -m migrations verifica`: «Tutto a posto».
4563. **Sciogliere un gruppo lo archivia** (D359): `POST /api/gruppi/{id}/sciogli` (non c'è più `DELETE /api/gruppi/{id}`) chiama `gruppi.sciogli` → `organizzazioni.modifica(archiviata=True)`, lo stesso gesto di ogni organizzazione (`PATCH /api/organizzazioni/{id}`), che fa lo stesso per tutte: nessun caso speciale del party. Le righe di `appartenenza` restano (i membri di allora); voce, ranghi, requisiti, alias e allegati restano.
4564. **Un'organizzazione archiviata non conta più per i suoi membri**, per ogni tipo: `riallinea_esclusive` scrive `esclusiva_tipo_id` vuoto sulle sue righe (il vincolo del database non le vede) e non le confronta; `_controlla_esclusiva` e lo spostamento fra party (`imposta_membri`) non la guardano (`organizzazioni.di(…, archiviate=False)`); per i party `gruppi.tutti`, `gruppo`, `gruppi_di` (e quindi «insieme», `gruppo_di`, i proposti del riposo) la saltano. Archiviare chiama `status_istanze.controlla_mantenuti` (chi manteneva uno status sui compagni smette). Nessuno entra in un'organizzazione archiviata (409).
4565. **Tornare fra gli attivi** (`archiviata: false`) riscrive l'esclusiva: 409 con i nomi se un membro di allora sta intanto in un'altra organizzazione dello stesso tipo esclusivo (il Master lo fa prima uscire).
4566. **Le missioni del party sciolto restano** (ipotesi, DA_RIVEDERE): la chiusa come storia, l'aperta aperta (prima, eliminando il gruppo, l'aperta se ne andava). Il Master la chiude o la annulla. `missioni.titolare_eliminato(gruppo=…)` resta per chi lo chiamasse, ma `gruppi` non lo usa più. Il frontend (`pages/catalogo/Gruppi.tsx`) dice «Sciogli» con la conferma che spiega l'archivio e un toast; il party sciolto si rivede in Mondo → Organizzazioni.

### D361–D364, D366: una maledizione sola, maledizioni di PNG ed esemplari, il controllo con l'Autorità, il nome del pet (4600–4619)

4600. **Togliere una maledizione sola (D361) non chiede codice nuovo.** Il pezzo «rimuovi status» (`status_rimuovi`) toglie lo status indicato **e i suoi derivati** (`engine.portati`, `ST.e_un`): indicare la radice «Maledizione» toglie il ramo, indicare una maledizione precisa toglie lei (e solo ciò che deriva da lei). Nessun caso speciale per le maledizioni: `non_dissolvibile` riguarda solo il «dissolvi» generico. L'editor delle meccaniche lo dice accanto alla scelta dello status («e i suoi derivati»). La meccanica indica lo status per nome, tradotto in id in un punto solo (`status.risolvi`), come ogni altro riferimento a status delle meccaniche: vedi DA_RIVEDERE.
4601. **Le maledizioni di PNG ed esemplari (D362)**: `maledizioni.di` vale per ogni portatore (PG, PNG, esemplare). L'esemplare le porta in `Esemplare.maledizioni` (le nascoste solo al Master: `famigli.per_scheda(master=…)`, e la risposta del giocatore che rinomina non le ha); il PNG le legge da `GET /api/status/portatori/{tipo}/{id}/maledizioni` (Master). Dare e togliere sono le rotte di sempre degli status addosso.
4602. **Un componente solo** (`components/Maledizioni.tsx`, `MaledizioniPortatore`): riceve il portatore (`{tipo, id}`) e la lista se chi lo mostra l'ha già (la scheda del PG, il pet), altrimenti la chiede da sé. `MaledizioniPersonaggio` resta come involucro della tab del PG. Nel PNG è una finestra «Maledizioni» dell'archivio (Mondo → PNG, non per le comparse); nell'esemplare è nel pannello del Master del pet (tab «Pet» della scheda), e la riga del pet mostra quante ne ha (i nomi nel tooltip).
4603. **Il Maleficium non ha codice suo (D363)**: verificato; nessun modulo dell'app né del frontend nomina il Maleficium in una stringa (un test lo controlla), è un tipo di danno come ogni dominio (una resistenza al Maleficium lo riduce, una alla Luce no). L'esclusione da `dei.dominio_di_partenza` riguarda ogni dominio senza dio (D340: avere un dio è un pezzo), non il Maleficium.
4604. **La formula del controllo (D364)** è quella della derivata `controllo` in `rules.DERIVED`, come le altre derivate: `base + ⌊Autorità / divisore⌋`, parametri `base` = 1 e `divisore` = 50 (valori provvisori, D26). Il Master la cambia come ogni formula delle derivate: un modificatore sul valore o su un parametro (`base`, `divisore`) dato da una fonte (classe, passiva, titolo, status), e il contributo dell'Autorità ha i suoi `fattore` e `divisore` (D113 §5). L'arrotondamento per difetto rende «+1 ogni 50». Nessun termine sul livello.
4605. **L'Autorità si riconosce per flag** (D6, come Fede e Fortuna): flag di statistica `autorita` (`catalogo.FLAGS`, `FLAG_PER_TIPO["statistica"]`), una statistica sola. Una statistica che nasce con il codice «AUT» lo riceve (`statistiche._flag_di_nascita`, come «LCK» → fortuna); poi conta solo il flag. Senza una statistica con il flag il controllo è la sola `base`.
4606. **Revisione 0076** (`0076_controllo_autorita.py`, precedente 0075): dà il flag `autorita` alla statistica con il codice «AUT» se nessuna lo ha già; indietro lo toglie. Nessuna tabella nuova.
4607. **Il giocatore rinomina il suo pet (D366)** con la stessa rotta della rettifica, `PATCH /api/famigli/pg/{char_id}/{esemplare_id}`: per chi non è Master vale solo `nome` (un altro campo: 403), solo per un esemplare legato al suo PG (altrimenti 403); un PG non suo è un 404 come ogni rotta (`accesso.pg_visibile`, D3960: ciò che il giocatore non può toccare per lui non esiste). Il Master cambia tutto come prima. Nel frontend il giocatore ha ✎ sulla riga del pet e un campo nome (`lib/famigli.nomePet`: vuoto = torna il nome della specie).
4608. **I test** sono in `backend/tests/test_d361_d366.py` e in `frontend/tests/famigli.test.ts`. `test_d350_chi_ne_ha_gia_di_piu_li_tiene` usa Eric (senza Autorità, controllo 1): Kelvin, con 62 di Autorità, ha ora controllo 2.

### D357, D360: la Forgia chiede solo il nome, l'elenco «Da completare» (4700–4709)

4700. **I controlli dei wizard Classe, Razza e Titolo** (`forge.class_check`, `race_check`, `title_check`) chiedono solo il nome (non vuoto, non già preso). Ciò che è scritto resta controllato se non ha senso (un livello minimo fuori da 1–999, un bonus che non è un intero, una rarità o un tipo fuori dal vocabolario, un titolo segreto senza il momento in cui si rivela, un'evoluzione che torna su sé stessa, un oggetto due volte nell'equipaggiamento). Le righe vuote (un bonus senza valore, una statistica a 0) si ignorano.
4701. **Ciò che ha un pezzo vero ci va, per id** (D357): l'**abilità iniziale** di una classe (`abId`), l'**equipaggiamento** (`equip: [{oggetto_id, qty}]`, concessioni di oggetti non vincolate con la quantità, D170), i **talenti razziali** e le **lingue** di una razza (`traitIds`, `langIds`), l'**abilità** di un titolo (`abId`) diventano righe di `concessione` della voce nata (`classi/razze/titoli.da_forgia`, con `crea(..., concessioni=…)`); il tipo «base» di una classe è `scelta_creazione`; i modificatori di una razza e i bonus di un titolo erano già la lista di statistiche. «Vincolata» non si indica: vale la proposta del tipo di fonte (D80). Un id che non è un'abilità o un oggetto del catalogo è rifiutato dalla concessione (422) e nulla nasce. Restano **nella descrizione**, perché non hanno un pezzo: classe — tipo avanzata o di produzione, focus, come si sblocca, chi la insegna, livello minimo, statistiche chiave, percorso dei talenti; razza — origine, come la ottiene un Immortale, durata della vita, rapporti con le altre razze; titolo — come si ottiene, ciò che sblocca, azione scatenante, contesto, testimoni, quando si rivela. Le incompatibilità e l'evoluzione di un titolo restano nella voce della libreria (per nome, come prima).
4702. **Le bozze di prima** (salvate nel browser con abilità, equipaggiamento, talenti, lingue ed effetto scritti come testo: `abMode`/`ab`, `equip[].name`, `traits`, `langs`, `effType`/`effText`) si salvano ancora: il loro testo va nella descrizione, e il wizard lo dice accanto al campo.
4703. **La scelta nel wizard** è `SceltaRicerca` (`forge/Concesse.tsx`: `ScegliConcessa`, `ScegliConcesse`; funzioni pure in `lib/forgiaConcessioni.ts`). «+ Crea» fa ciò che il server già permette: un'abilità passiva o attiva con il solo nome (`POST /api/abilita`), una lingua (una skill della categoria «Lingua», D60, se c'è), un oggetto **abbozzo** (`POST /api/catalogo/oggetti` con `abbozzo`). L'abilità creata al volo nasce «definita», non abbozzo: `POST /api/abilita` non ha un campo `abbozzo` e non l'ho aggiunto (vedi DA_RIVEDERE). Il nome della voce nata resta nella bozza (`_nuove`, che il server ignora) finché la Forgia non rilegge il catalogo. Le opzioni vengono da `GET /api/forge/meta` → `concedibili` (`{abilita: [{…, lingua}], oggetti, lingua}`: `concessioni.per_editor` più la categoria delle lingue).
4704. **«Da completare» sta nel Catalogo** (Mondo → Catalogo → «Da completare», `/master/catalogo/da-completare`): è lì che il Master cura le voci, e la pagina sta accanto ai loro editor. Una rotta sola, `GET /api/catalogo/da-completare` (solo Master, `app/da_completare.py`, sola lettura), restituisce le righe `{tipo, tipo_nome, sottotipo, id, nome, motivo, pg_id}`.
4705. **Il criterio** (D360): un **abbozzo** è ogni voce con `stato = 'abbozzo'`, di qualunque tipo (le archiviate no). Una **maledizione** (status con il flag `maledizione`, D343) ci sta se una riga della sua descrizione comincia con «Bonus:» o «Malus:» (il segno della revisione 0073) **e** non ha né modificatori né concessioni sue. Un **esemplare** (D349) ci sta se una riga della descrizione comincia con «Passiva:» (revisione 0074) **e** non ha nessuna abilità passiva sua. Messi i pezzi, la riga lascia l'elenco anche se il testo resta.
4706. **Ogni riga apre la voce nel suo editor** (`lib/daCompletare.indirizzoRiga`): le sezioni del catalogo con `?voce=<id>` (lo leggono `useScelta` per gli editor che lo usano, il Bestiario, gli Status e Mondo → Abilità; Magia apre la vista «Dei e domini» con `&vista=dei`); un esemplare apre la scheda del PG che lo ha legato (`?tab=pet`); i pezzi dei regni e i tipi di organizzazione aprono la loro pagina (senza la voce); una scala di reputazione non ha ancora un editor da aprire (la riga resta da leggere).
4707. **Rifiniture dalle prove al tavolo**: il «+ Lega pet» della scheda sceglie la specie con `SceltaRicerca` (nome, altri nomi, dettaglio al passaggio; nessuna specie scelta in partenza); il Bestiario usa `useScelta` e ha «Duplica» (stessi pezzi, senza gli altri nomi, con le concessioni senza id) e «Salva e nuova», come titoli e oggetti.
4708. **I test** sono in `backend/tests/test_d357_d360.py` e in `frontend/tests/forgia_d357.test.ts`.

### D367: la memoria del catalogo fra le richieste (4750–4759)

Solo prestazioni, **nessun cambiamento al tavolo**: le risposte delle stesse 313 richieste del giro 5 (script fuori dal repo, sul DB del seed) sono identiche byte per byte prima e dopo (`json.dumps(sort_keys=True)`, orari a parte). Misure in DA_RIVEDERE («Ottimizzazione, giro 6: D367»). Codice in `backend/app/memo.py` (in fondo, «fra le richieste») e `backend/app/db.py` (`data_version`).

4750. **Dove sta la memoria.** Oltre a quella della sessione (scelte 4450–4456, invariata), ogni definizione del catalogo che `di_catalogo` ricorda va anche in una memoria **di processo, una per engine** (`memo._processi`, un `WeakKeyDictionary` con l'engine come chiave: un altro DB, un altro URL, un engine di prova hanno la loro, e un engine buttato via se la porta con sé). Tiene solo i ricordi della generazione di adesso (alla prima scrittura dopo una nuova generazione si svuota) e al più 4096 voci (oltre si svuota: le chiavi con gruppi di id, come `catalogo.flag_di`, possono essere tante). Un lock la protegge: FastAPI esegue le rotte sync in un pool di thread.
4751. **Quando non vale più**: (a) la generazione avanza, come prima, a ogni scrittura del catalogo che passa da SQLAlchemy (qualunque sessione, connessione o engine del processo, migrazioni comprese) e alla sua conferma o al suo annullamento; (b) **il DB cambia da fuori dall'app**: la prima volta che una sessione usa questa memoria, `PRAGMA data_version` sulla sua connessione si confronta con quello che la stessa connessione aveva visto l'ultima volta (nella `info` della connessione, che vive quanto la connessione DBAPI). `data_version` cambia solo quando **un'altra** connessione conferma una scrittura: le scritture della connessione stessa le conta già la generazione. Se è cambiato, o la connessione è nuova (nessun valore visto: dopo un `engine.dispose()`, come fanno i test, o la prima volta), la generazione avanza e tutto si butta; (c) cambia l'engine: un'altra chiave.
4752. **Non si distingue fra fuori dall'app e un'altra connessione dell'app**: una scrittura dello **stato** confermata da un'altra connessione del pool cambia `data_version` come una scrittura da fuori, e la memoria si butta anche allora. È la scelta prudente e semplice (contare le conferme dell'app non basta: `data_version` dice «è cambiato», non di quanto). Con le richieste una dopo l'altra (i test, un tavolo tranquillo) il pool usa una connessione sola e la memoria resiste alle scritture dello stato; con richieste in parallelo su più connessioni si butta più spesso: si perde solo il risparmio, mai la correttezza.
4753. **Una volta per sessione.** Il controllo costa un'istruzione (`PRAGMA data_version`, nel conteggio) alla prima definizione che la sessione chiede alla memoria del processo; dopo vale per tutta la sessione, come la memoria della sessione già ignorava le scritture da fuori fatte mentre la richiesta era in corso. Il `PRAGMA` sta in `db.py` (`data_version`) accanto a quello delle foreign key: le sole istruzioni testuali dell'app, costanti (D23; `test_backend_has_no_textual_sql` lascia `db.py`).
4754. **Chi la usa.** Una sessione legge e scrive questa memoria solo se: il DB è SQLite (solo lui ha `data_version`; altrimenti resta la memoria della sessione); la sua connessione non ha scritture del catalogo non confermate (altrimenti riceverebbe definizioni che non le vedono); la sua **vista del catalogo è quella di adesso**: nessuna scrittura del catalogo da quando la sessione è cominciata (la generazione all'inizio della prima transazione, `after_begin`), oppure la sessione non tiene oggetti del catalogo. Con `expire_on_commit=False` un oggetto caricato prima della scrittura di un'altra sessione resta vecchio (scelta 4454): un calcolo che lo legge va bene per la sessione stessa, non per gli altri.
4755. **Solo valori semplici fra le richieste** (`memo._semplice`: numeri, testi, date, `None`, dizionari, elenchi, tuple, insiemi di questi). Un oggetto ORM è legato alla sessione che l'ha caricato e non passa mai a un'altra sessione o a un altro thread: il controllo è sul valore, ogni volta che lo si ricorda, quindi un calcolo che restituisce oggetti ORM resta nella sola memoria della sessione senza doverlo dichiarare. Oggi sono cinque, **esclusi**: `concessioni._righe_di` (righe di `Concessione`), `statistiche_fonte._vincolate` (righe di `FonteStatistica`), `regni._tipi` (`TipoPossedimento`), `reputazione.scala_di` (`ScalaReputazione`) e `reputazione.fasce` (`FasciaReputazione`). Passano fra le richieste: le definizioni degli status e i loro genitori, le definizioni delle risorse, i nomi delle voci, i flag di un gruppo di voci, i genitori delle classi, le fonti esterne che concedono, i nomi delle statistiche delle fonti, i flag e i tipi delle organizzazioni, il regno in breve. Tutti dizionari ed elenchi costruiti dal calcolo.
4756. **`copia=False` vale fra le richieste**: le definizioni degli status e delle risorse, i nomi delle voci, i nomi delle statistiche e i flag di un tipo di organizzazione sono lo stesso oggetto per ogni richiesta e ogni thread, come prima lo erano per ogni chiamata della stessa sessione. Nessuno li modifica (verificato per il giro 5 su ogni chiamante, scritto nelle funzioni); chi lo facesse ora sporcherebbe anche le richieste dopo. Le altre si copiano a ogni chiamata, come prima.
4757. **`memo.dimentica` resta della sessione**: svuota la sua memoria, non quella del processo. Le sue chiamate seguono scritture del catalogo che passano da SQLAlchemy (un seme sulla connessione della sessione, un flag cambiato), che la generazione conta già.
4758. **Le prove** (`tests/test_memo.py`, sette nuove): la stessa definizione (lo stesso oggetto) da una sessione alla dopo, anche dopo una scrittura dello stato confermata; una scrittura del catalogo da una rotta si vede alla richiesta dopo; una scrittura da un'altra connessione `sqlite3` grezza si vede alla richiesta dopo; il ripristino del file con l'API di backup (come `conftest`), senza chiudere le connessioni, si vede alla richiesta dopo; un altro engine (una copia del DB, poi cambiata) ha la sua memoria; gli oggetti ORM (le fasce della reputazione) restano della loro sessione; due thread leggono mentre un terzo scrive e conferma quindici volte, e chi legge senza conferme nel mezzo vede sempre l'ultima. Togliendo il controllo di `data_version` le tre prove «da fuori», «ripristino» e «altro DB» falliscono (verificato).

### D356: gli status nelle meccaniche per id, lo status abbozzo creato dall'editor delle meccaniche (4650–4669)

4650. **Che cosa era per nome.** Nelle meccaniche **salvate** gli status erano già riferimenti dal passo 7c (`voce:<id>` nei campi `status` e `consuma_status`, l'id in `azione.applicazione.status_id` dalla 0052): rinominare uno status non rompeva nessuna abilità salvata (e il nome di prima resta un alias). Il nome viaggiava invece **fra il server e l'editor**: `mech_nomi` traduceva gli status in nomi, il vocabolario `GET /api/forge/meta` → `mech.status.status` era indicizzato per nome, i modelli della Forgia li scrivevano per nome, e l'editor rimandava nomi che `abilita.mech_da_nomi` ritraduceva. Ora anche lì si va per id: il nome resta solo per mostrare e per cercare.
4651. **La forma per id nella meccanica non cambia**: `voce:<id>` nei campi `status` (azione «rimuovi» e «consuma», condizione, scaling, costo in stack) e `consuma_status` (combo); l'**id** intero nell'applicazione (D131). È la forma che la meccanica usa per ogni altra entità (risorse, sfere, statistiche, abilità citate, specie): nessun campo nuovo (`status_id` accanto a `status` avrebbe dato due forme per la stessa cosa), quindi `catalogo_json.py` (che traduce già `voce:<id>` e `status_id`) non cambia, e l'andata e ritorno dell'export resta identica (`test_d355.py`).
4652. **Le API accettano l'id** (`voce:<id>`, l'id, nell'applicazione anche l'intero) e, come prima, anche il nome, tradotto in un punto solo (`status.risolvi` dentro `abilita.mech_da_nomi`): le richieste scritte a mano, i test e i modelli restano validi. Un nome che non è nel catalogo è rifiutato come prima (D4).
4653. **`mech_nomi` tiene gli status per id** (`abilita.mech_con_nomi(…, status_per_id=True)`) in ogni risposta che lo porta: catalogo delle abilità, abilità del personaggio, particolarità, richieste (evoluzione, variante, specializzazione, miracolo, incantesimo). Le altre entità restano tradotte in nomi come prima (4660). `mech_testo` (il riepilogo) dice il nome. Dove la meccanica si mostra e basta (`uso`, `oggetti`: i costi in stack) gli status restano nomi.
4654. **Il vocabolario degli status è per id**: `status.per_forgia` → `{"<id>": {id, nome, alias?, abbozzo?, polarita, desc, …}}` (prima la chiave era il nome). Gli archiviati restano fuori.
4655. **I modelli della Forgia** (`mech_templates.py`, scritti con i nomi di partenza) arrivano all'editor con gli status per id (`abilita.status_per_riferimento`, in `GET /api/forge/meta` e quindi anche in `GET /api/incanti/meta`); un nome che il catalogo non ha resta testo e l'editor lo segna.
4656. **L'anteprima della Forgia** descrive la bozza con i nomi degli status: il contesto dei wizard porta `status_con_nomi` (`abilita.status_con_nomi`), che `forge.with_mech` usa prima di `mech.describe`.
4657. **D356, lo status abbozzo.** `POST /api/status` accetta `abbozzo: true` (solo alla creazione; in `PATCH` si ignora): la voce nasce con `stato = "abbozzo"` (D6), come classi, razze, specie, titoli e talenti nati al volo. Nessuna colonna nuova: lo stato è della voce e c'era già per ogni tipo. `status.definizioni` e `GET /api/status` portano `abbozzo`, così l'elenco del catalogo lo conta fra i «da completare» (`components/catalogo/Comuni.tsx`, `eAbbozzo`). **Qualunque modifica del Master** (`status.modifica`, anche solo delle concessioni) lo rende definito (`catalogo.definisci`), come per titoli e specie. Solo il Master crea uno status (la rotta è del Master: un giocatore riceve 403).
4658. **La polarità si sceglie nel momento** fra quelle del modello: positivo (`buono`) o negativo (`cattivo`). «Neutro» non esiste nel modello (`_POLARITA_STATUS`): non l'ho aggiunto (vedi DA_RIVEDERE). Gli altri campi restano vuoti (non definiti, D6).
4659. **L'editor delle meccaniche** (`components/mech/MechEditor.tsx`, `StatusSel`): il menu a tendina per nome diventa il menu con ricerca (`SceltaRicerca`), per id, con nomi e altri nomi, raggruppato per polarità. Per il Master (`useAuth`, ruolo `master`) un nome nuovo propone «+ Crea lo status «…»»: sotto il campo compare la scelta «positivo / negativo / Annulla»; scelta la polarità nasce l'abbozzo (`statusApi.creaAbbozzo`), entra nel vocabolario già caricato (`lib/statusMech.aggiungiAbbozzo`) e diventa la scelta, per id. Un abbozzo scelto ha l'etichetta «abbozzo». Il giocatore (che compone una variante o un incantesimo) sceglie soltanto. Un nome scritto prima che non è nel catalogo resta visibile («non è nel catalogo»), segnato, finché non lo si sostituisce.
4660. **Le altre entità indicate per nome nell'editor** (lavoro diverso, non fatto qui: ognuna chiede il suo menu per id): il tipo di danno (`formula.tipo`, un elenco di nomi), la statistica di «Modifica statistica» e della formula (`stat`, testo con suggerimenti), la sfera del grado nella sfera (`sfera`), l'abilità di «dopo un'abilità» e delle fusioni (`trigger.abilita`, `fusione`), le etichette, la specie evocata (`azione.nome`). Nel salvato sono già tutte riferimenti (passo 7c); viaggiano per nome solo fra server ed editor, come gli status prima di qui. Sono **testo** anche nel salvato le condizioni «è del tipo» e «è della taglia» (`condizioni.testo`, confrontate con il tipo e la taglia del combattente) e gli eventi dello storico: se tipo e taglia di una creatura diventano voci del catalogo, vanno portate agli id con la loro migrazione.
4661. **Il riepilogo compatto** (`components/mech/summary.ts`, senza vocabolario) dice il nome degli status registrati da chi ha caricato il vocabolario (`lib/statusMech.registraStatus`: l'editor e `MechField.loadVocab`); prima che il vocabolario arrivi mostra il riferimento.
4662. **Revisione 0077** (`0077_meccaniche_status_per_id.py`, precedente 0076): nelle meccaniche salvate (`abilita.mech`, `particolarita.mech`) un nome di status rimasto diventa `voce:<id>` (l'id intero nell'applicazione, anche da `voce:<id>`); il nome si cerca come in `status.risolvi` (forma di confronto, nomi poi altri nomi). Un nome che non si trova resta e va nel registro come avviso; nessuno status si inventa. Idempotente. All'indietro nulla da disfare (la forma per id è quella che la 0076 già legge e scrive). Le richieste aperte (`tickets`) e le voci della libreria non hanno meccaniche per nome: si rendono canoniche quando nascono.
4663. **Sulla copia dei dati veri** (dalla 0071, `?mode=ro` → scratchpad, migrata fino alla 0077): 40 status nel catalogo, 2 meccaniche salvate, nessuna da cambiare: 0 riferimenti convertiti, 0 nomi non trovati (l'unico status indicato, nell'applicazione di un'abilità, era già un id); `python -m migrations verifica`: «Tutto a posto».
4664. **I test** sono in `backend/tests/test_d356.py` e in `frontend/tests/d356.test.ts`. Cambiati perché il vocabolario e `mech_nomi` sono per id: `test_editor_catalogo.py` (archiviato fuori dal vocabolario, vocabolario uguale al catalogo, `mech_nomi` della condizione), `test_passo7d.py` (`mech_nomi` della variante), `test_scontri.py` e `test_status.py` (lo status nel vocabolario, cercato per nome), `test_passo7a.py` (`mech_nomi` dell'applicazione). `test_d361_d366.py::test_revisione_0076_…` scende ora a `0075` per nome (con la 0077 «-1» non arriva più sotto la 0076). Le prove storiche che confrontano il vocabolario fra due catalogi seminati (`test_status.py`, `test_passo6c1.py`) lo confrontano per nome con `status_per_nome` di `tests/conftest.py`: gli id degli status rinascono a ogni semina.

### Giro 6 di TRIZ e prove al tavolo della notte del 02–03/12 (scelte 4800–4803)

4800. **Un'abilità nata al volo è un abbozzo** (D6, come status, oggetti, titoli e specie). `POST /api/abilita` accetta `abbozzo: true` (solo alla creazione; `PATCH` lo rifiuta con 422): la voce nasce con `stato = "abbozzo"` e compare in «Da completare» (D360). Qualunque modifica del Master (`abilita.modifica`) la rende definita (`catalogo.definisci`). La usano `ConcessioniEditor` e la Forgia (`forge/Concesse.tsx`). **Una lingua no**: ha solo il nome, come una statistica (44), e nasce definita.
4801. **Il campo con ricerca in un contenitore a colonna** (`.field`, `.mc-f`) è alto quanto il suo contenuto: la base `flex: 1 1 160px` di `.sr` vale per le righe e in colonna diventava un'altezza di 160px (il buco sopra «Effetto» nell'editor delle meccaniche, e nel modulo «+ Lega pet»). Il chip «abbozzo» dello status non si allarga più a tutta la colonna.
4802. **Cambiando l'effetto, la formula d'ufficio non passa a un effetto che non la chiede.** Un effetto nuovo nasce «Danno» con la formula «Arma»; passando ad «Applica status» (o a un altro effetto fuori da `FORMULA_OPS`) la formula restava, la casella «Usa una formula» risultava spuntata e l'intensità dello status sarebbe stata il danno dell'arma senza che il Master l'avesse scelto. Ora si toglie; chi la vuole la rimette con la casella.
4803. **I test** sono in `backend/tests/test_abilita_abbozzo.py`. Le prove al tavolo sono in DA_RIVEDERE, «Prove al tavolo e TRIZ, giro 6».

### D368: le etichette sono voci del catalogo, l'editor delle meccaniche sceglie ogni voce per id (4850–4899)

4850. **Un'etichetta è una voce** (`voce.tipo = "etichetta"`, `app/etichette.py`): nome, altri nomi, descrizione, stato. Nessuna tabella nuova e nessun campo di comportamento: il motore la confronta e basta. Il vincolo `ck_voce_tipo` ammette il tipo nuovo (revisione 0078).
4851. **Nella meccanica salvata** un'etichetta è `voce:<id>` fra le `etichette` e nel `rider[].etichetta`, `#voce:<id>` dove è citata (`trigger.abilita` con `dopo_abilita`, `interazioni[].dopo`, `fusione`). È la stessa forma delle sfere e degli dei che facevano già da etichetta: nessun campo nuovo.
4852. **Un nome si risolve in un punto solo** (`abilita.mech_da_nomi`, chiusura `etichetta`): prima una sfera (codice o nome), poi un dio (nome o altro nome), poi un'etichetta che c'è (nome o altro nome, `etichette.trova`); se non c'è, l'etichetta **nasce abbozzo** (`etichette.trova_o_crea`). Le API accettano quindi ancora il nome (richieste scritte a mano, modelli, test). Un `voce:<id>` di un'altra voce (uno status, una classe) è rifiutato con 422.
4853. **Il motore confronta per id.** Lo scontro riceve `catalogo_status.etichette` = `{nome o altro nome in forma di confronto: id}` (`etichette.per_scontro`, archiviate comprese: una meccanica salvata può ancora indicarle). `engine.etichetta_di` porta un nome a `voce:<id>`; le etichette di chi lancia sono l'unione dei riferimenti e dei nomi così tradotti, e il rider confronta sia il suo testo sia il suo id. Serve per l'«Arma» che l'attacco base scrive per nome: se il catalogo ha l'etichetta «Arma» il rider per id la raggiunge; se non c'è, resta il nome come prima.
4854. **Nessuna etichetta seminata.** Il catalogo parte senza etichette: nascono dall'editor (abbozzo) o dal catalogo. L'«Arma» dell'attacco base trova la sua voce solo quando il Master la crea (vedi DA_RIVEDERE).
4855. **Rinominare non rompe nulla**: la meccanica tiene l'id; il nome di prima diventa un altro nome (`etichette.modifica`), così anche un vecchio testo lo ritrova. Qualunque modifica del Master la rende definita (`catalogo.definisci`).
4856. **Editor del catalogo**: Mondo → Catalogo → Etichette (`pages/catalogo/Etichette.tsx`), con nome, descrizione, altri nomi, archivia e ripristina, sulla traccia di Statistiche e Talenti. Rotte `GET/POST /api/catalogo/etichette`, `PATCH /api/catalogo/etichette/{id}`, `POST …/{id}/archivia|ripristina`, solo Master. Gli abbozzi compaiono in «Da completare» (`da_completare.NOMI_TIPO`, `lib/daCompletare.SEZIONE`).
4857. **`mech_nomi` è tutto per id** (`abilita.mech_con_nomi(…, per_id=True)`, che sostituisce `status_per_id`): non traduce più nulla. Il server e l'editor si scambiano la forma salvata; i nomi stanno nel vocabolario. `mech_testo` e `descrivi` dicono i nomi come prima; l'anteprima della Forgia traduce con `con_nomi` nel contesto dei wizard.
4858. **Il vocabolario delle voci** (`abilita.voci_editor`, in `GET /api/forge/meta` → `mech.voci`): per tipo una mappa `{riferimento: {nome, alias?, gruppo?, abbozzo?, desc?}}`. Tipi: `tipi_danno`, `statistiche`, `stat_combattimento` (le chiavi di `rules.DERIVED`), `sfere`, `risorse`, `abilita` (con l'attacco base), `specie`, `etichette` (con sfere e dei, nei gruppi «Sfere» e «Dei»). Gli archiviati restano fuori.
4859. **Un componente solo nell'editor** (`MechEditor.tsx`, `VoceSel` e `VociMulti`, sopra `SceltaRicerca`): si configura con il vocabolario del tipo e, se serve, con la funzione che crea. Lo usano «dopo un'abilità», «Modifica statistica» (tre vocabolari uniti: statistiche di combattimento, statistiche, tipi di danno), la specie evocata, la risorsa, la sfera e la statistica della formula, il tipo di danno (nel miracolo con la voce vuota «Il dominio del dio»), lo scaling, il costo in risorsa, le etichette e la fusione. `StatusSel` è ora `VoceSel` con i bottoni della polarità.
4860. **«+ Crea» solo per il Master e solo per etichetta e specie.** Una sfera, un tipo di danno, una statistica o una risorsa hanno regole che l'editor non sa scrivere: si creano nel loro catalogo. Etichetta e specie nascono abbozzo (`POST /api/catalogo/etichette` e `POST /api/catalogo/creature` con `abbozzo: true`), entrano nel vocabolario già caricato (`lib/vociMech.aggiungiVoce`) e diventano la scelta, per id.
4861. **Un nome scritto prima** (un modello della Forgia, una meccanica da una richiesta vecchia) si riconosce per nome o altro nome (`lib/vociMech.chiaveDi`); se non c'è resta visibile come «non è nel catalogo», segnato, finché non lo si sostituisce.
4862. **Il riepilogo compatto** (`components/mech/summary.ts`) dice il nome delle etichette registrate da chi ha caricato il vocabolario (`lib/vociMech.registraVoci`); prima mostra il riferimento, come per gli status (4661).
4863. **Revisione 0078** (`0078_etichette_voci.py`, precedente 0077): allarga il vincolo; nelle meccaniche salvate (`abilita.mech`, `particolarita.mech`) ogni etichetta testo diventa `voce:<id>` (il `#` resta), cercata come in 4852; un nome che non c'è nasce abbozzo, uno per nome; due nomi della stessa etichetta nello stesso elenco diventano uno. Il registro dice meccaniche lette e cambiate, riferimenti convertiti, etichette nate e riusate. Idempotente. All'indietro i riferimenti tornano nomi, le voci `etichetta` (con altri nomi e flag) si tolgono, il vincolo torna quello della 0077.
4864. **Sulla copia dei dati veri** (dalla 0071, `?mode=ro` → scratchpad, migrata fino alla 0078): 3 abilità con meccanica (2 non vuote), 0 particolarità; nessuna etichetta scritta: 0 convertite, 0 nate, 0 riusate. `python -m migrations verifica`: «Tutto a posto».
4865. **Le richieste aperte e gli scontri salvati** possono ancora avere etichette testo: le richieste si rendono canoniche all'approvazione (`mech_da_nomi`), gli scontri le confrontano per nome (4853). Nessuna conversione per loro.
4866. **Le condizioni «è del tipo» e «è della taglia»** restano testo (4660): non sono etichette.
4867. **I test** sono in `backend/tests/test_d368.py` e in `frontend/tests/d368.test.ts`; le regole in `REGOLE/etichette.md`. Cambiati perché `mech_nomi` è per id o perché un'etichetta libera è ora una voce: `test_passo7a.py`, `test_passo7b.py`, `test_passo7c.py`, `test_passo7d.py`, `test_editor_catalogo.py`, `test_audit7.py`, `test_d152.py`, `test_d61_d73.py`, `test_forge.py`, `test_pacchetto_c.py`, `test_scontri.py`; `test_d356.py` scende alla 0076 per nome (con la 0078 «-1» non basta più); la prova storica `test_d99_d100.py::test_revision_0027_back_and_forth` confronta l'albero senza `mech` e `mech_nomi` (le etichette rinascono alla 0078 con id nuovi; resta `mech_testo`, per nome). `SCHEMA_TABELLE.md` rigenerato.

### D369: i dadi del tavolo dei giocatori (4900–4909)

4900. **Una regola sì/no** è una regola di `app/regole.py` con `si_no: True`: vale solo 1 (sì) o 0 (no), `imposta` rifiuta il resto; `tutte` porta `si_no`. Non è un caso per nome: la finestra «Regole del tavolo» dell'Area Master (`pages/Master.tsx`, `RegoleWin`) mostra ogni regola `si_no` come una casella.
4901. **Revisione 0079** (`0079_regole_si_no.py`, precedente 0078): il vincolo `ck_regola_valore` passa da `valore > 0` a `valore >= 0` (la tabella si ricostruisce, le righe restano). La riga di `dadi_del_tavolo` la scrive `regole.semina` all'avvio. All'indietro le righe a 0 si tolgono. Provata sulla copia dei dati veri (0078 → 0079 → 0078 → 0079), `python -m migrations verifica`: «Tutto a posto».
4902. **Il controllo è in un punto per strada**: `regole.controlla_tiri(db, ruolo, tiri)` solleva `TiriNonAmmessi` (403 da un gestore unico in `main.py`). Lo chiamano `gesto.applica` (quindi gesto, «Usa abilità» e uso degli oggetti) e le rotte azione e reazione dello scontro. La stima non è toccata: non scrive nulla.
4903. **Il segno nel registro lo mette il motore** (`Ctx.a_mano`, `Ctx.segna_a_mano`): un tiro preso da `tiri` invece che dal generatore finisce in `tiri_a_mano` e in una riga «Tiri dati a mano: <nome del tiro> <valore>.» alla fine di `act` e `react`, con il nome della richiesta, mai la chiave. Le risposte portano `tiri_a_mano`.
4904. **Chi può dare i tiri** lo dice il server (`tiri_a_mano: bool` in `GET /api/gesto/entita` e nella risposta dello scontro): il giocatore non legge `/api/regole`. Il frontend nasconde «Tiro io i dadi» (`Gesto.tsx`) e «Dadi del tavolo» (`ActionPanel.tsx`).
4905. **I test** sono in `backend/tests/test_dadi_del_tavolo.py`; `test_d88_d90.py` conta la regola nuova.

### D370: un legame è di chi lo prova (4910–4914)

4910. **Niente «tutti»**: `visibilita` vale `nessuno` o `alcuni` (`routers/legami.py`, `Visibilita`); un `tutti` è un 422. `_vede`: il PG autore, oppure un PG in `visibile_a` di un legame «alcuni». Un legame nasce sempre `nessuno`, anche quello del Master (prima nasceva «tutti», `vis_master`).
4911. **Revisione 0080** (`0080_legami_senza_tutti.py`): i legami «tutti» tornano `nessuno` (sulla copia dei dati veri: 1, Eric → Elena la Saggia); `legami_impostazioni` perde `vis_master` e `vis_giocatori` e `PUT /api/legami/impostazioni` sparisce (405). All'indietro le colonne tornano con i valori di partenza; i legami convertiti restano `nessuno`.
4912. **Frontend**: l'editor del legame offre «Solo l'autore / Nessun giocatore» e «Rivela ad alcuni»; la finestra «Mappa dei legami» non ha più le due tendine.
4913. **I test** sono in `backend/tests/test_legami.py` e `test_legami_gestione.py` (`test_chi_vede_i_legami_nuovi`).

### D354, D371: la visione, passo 1 — il pezzo (4920–4927)

4920. **La tabella `visione`** (`models.Visione`, revisione 0081): chi guarda è esattamente uno fra `pg_id`, `npc_id`, `creatura_id`, `regno_id` (un'organizzazione); il dato esattamente uno fra `di_pg_id`, `di_npc_id`, `di_creatura_id`, `di_status_id`; `campo` è `""` (il portatore in sé) o uno fra vita, risorse, statistiche, livello, difese, status, abilita; `grado` 0–4; `fonte` `master` o `altri` (con `da_pg_id`/`da_npc_id`, SET NULL). Le FK sono CASCADE: un PG, un PNG, un esemplare, uno status o un'organizzazione che sparisce porta via le sue visioni. **L'unicità** è una colonna `chiave` scritta da `app/visione.py` (osservatore, dato, campo, fonte): SQLite non confronta i NULL nei vincoli di unicità su più colonne.
4921. **Revisione 0081** (`0081_visione.py`, precedente 0080): crea la tabella vuota, nessuna conversione (i casi di oggi si convertono nei passi 3 e 4). Idempotente; all'indietro la tabella si toglie. Provata sulla copia dei dati veri (0079 → 0081 → 0080 → 0081), `python -m migrations verifica`: «Tutto a posto».
4922. **L'unico lettore** è `app/visione.py`: `Lettore(db, osservatore, master)` legge una volta le righe dell'osservatore e delle sue organizzazioni (non archiviate); `grado(dato, campo)` e `fonti(dato, campo)`. `grado(db, oss, dato, campo)` e `spiega(...)` per una lettura sola. Il Master (`master=True`) vede tutto.
4923. **Chi vince**: una riga `master` vince su ogni altra fonte, anche se abbassa; quella dell'osservatore vince su quelle delle sue organizzazioni, fra queste la più alta; la riga sul campo vince su quella sul portatore in sé (`""`), che vale per ogni campo senza riga sua. Senza riga del Master vale il più alto fra: sé stesso e il proprio famiglio (`famigli.padrone_id`) interi; un compagno di gruppo (`gruppi.stesso_gruppo`) vita e risorse esatte; le righe `altri`; il grado di partenza.
4924. **Il grado di partenza è una regola del Master** per campo, `visione_partenza_<campo>` (`entita` per il campo vuoto) in `app/regole.py`, seed da D371: portatore, vita e livello `minimo`, status `esatto`, il resto `nulla`. È una regola **a scala** (`scala`: i nomi dei gradi; il valore è l'indice, `imposta` rifiuta i non interi); `GET /api/regole` porta `scala`. La finestra «Regole del tavolo» (`RegoleWin`) mostra ogni regola a scala come un menu, senza casi per nome.
4925. **Un'istanza di status** come dato ha solo il campo vuoto; finché il passo 3 non converte D53 il suo punto di partenza è `visibile_al_giocatore` (esatto o nulla), e il Master può mostrarla a un PG solo con una riga.
4926. **Le rotte** (`routers/visione.py`, solo Master): `GET /api/visione`, `PUT /api/visione`, `DELETE /api/visione/{id}`, `POST /api/visione/spiega`. Nessuna uscita del server usa ancora la visione: il passo 2 la mette nello scontro e nel gesto.
4927. **I test** sono in `backend/tests/test_visione.py`.

### D354, D371: la visione, passo 2 — scontro e gesto (4930–4939)

4930. **Il motore applica, non decide**: `engine.Vista` (gradi per combattente e campo, una partenza, i gradi delle istanze di status, la soglia della vita a parole) la calcola chi chiama (`visione.vista_scontro`); `None` = vede tutto (il Master, chi legge di sé). Il motore resta puro.
4931. **Chi guarda** (D371, risposta dell'autore del 03/12): un giocatore guarda con uno dei suoi PG nello scontro, quello che indica `come` (il combattente; la plancia manda chi sta per agire, un'azione usa il suo `attore`), altrimenti il primo; senza PG nello scontro, come uno spettatore (la partenza). Vede interi i combattenti che controlla (i suoi PG e le loro evocazioni). La risposta porta `come`.
4932. **Il combattente ridotto** (`engine.riduci`, in `public`): con la vita sotto «esatto» `hp`/`hp_max` sono `null` e, al minimo, c'è `stato_vita`; risorse sotto «esatto»: `mp`, `sp` e i loro massimi `null`, le altre risorse tolte; statistiche: restano solo le difese (evasione, blocco, difesa, difesaMag), `arma` e `iniziativa` `null`; difese: tolte anche quelle e le resistenze; status: lista vuota; abilità: abilità, ricariche, usi, mantenuti tolti. `vista` = i gradi per campo. Sostituisce il vecchio «niente abilità dei nemici» di `out()`: i compagni ora mostrano vita e risorse, non le abilità (D371).
4933. **La vita a parole** (`engine.stato_vita`): Illeso al massimo, A terra a zero, Gravemente ferito fino alla regola `stato_grave_sotto` (seed 50 %), Ferito sopra.
4934. **Il registro è strutturato e si legge al momento**: una riga che dice la vita di un combattente (danno, cura, ritorno in vita, danno e cura di uno status nascosto) porta `v` = {di, coda, hp, max} e finisce con la coda «HP n.»; una riga che dice un campo di più combattenti (l'ordine d'apertura e chi entra, con l'iniziativa) porta `ris` = {di, campo, alt}. `engine.testo_riga`/`righe`/`testi` la scrivono per chi legge; senza vista la riga è quella di sempre (il Master, e ogni lettore che non è un giocatore: inneschi, plance di PNG). Il registro dello scontro tiene le righe strutturate: una visione data dopo mostra anche le righe vecchie (lo prova un test). Le righe scritte prima di questa versione restano testo.
4935. **Il registro della plancia** (`PM.annota`) e lo storico degli usi (`USO.registra`) restano testo: si scrivono con la vista del PG che ha agito (li legge il suo giocatore). Una visione data dopo non li cambia (differenza voluta dallo studio: lì il lettore è sempre lo stesso PG).
4936. **I passi e le soglie**: `ctx.step(..., di=, campo=, alt=)` e `ctx.check(..., di=, alt=)` segnano i passi e i tiri che dicono un valore del bersaglio (difesa, resistenza, marchio/vulnerabilità, anti-cura; la soglia per colpire e il blocco). `engine.passi` e `engine.richieste` li scrivono per chi legge: il passo diventa il suo testo senza numeri, la soglia `null` e l'etichetta senza «≤ n». Anche la riga «Tiri dati a mano» usa l'etichetta senza soglia, per tutti.
4937. **Il gesto** (`gesto.entita`, `stima`, `applica`): un giocatore vede le voci come le vede il PG con cui guarda (`?come=`, altrimenti il suo primo PG): i suoi PG interi; degli altri il portatore in sé esatto o no (`sotto`), il livello o la fascia (D243), la vita esatta o a parole; una voce che non sa che esiste (il Master l'ha nascosta, grado nulla) non c'è. Chiude l'incoerenza del passo 1: un altro PG non è più esatto nel gesto. La stima non dice la soglia per colpire né i lanci per abbattere chi non si vede esatto; il minimo e il massimo del danno restano (sono il suo colpo, con le difese dentro).
4938. **Restano aperti** per il passo 3: l'operazione `rivela` (Analisi) scrive ancora vita e statistiche del bersaglio nel registro per tutti (diventerà una percezione); le finestre di reazione (`in_attesa`) non sono ridotte; il minimo e il massimo della stima possono far indovinare le difese.
4939. **I test** sono in `backend/tests/test_visione_scontro.py`; `test_gesto.py` (D243) e `test_d88_d90.py` (la regola nuova) aggiornati.

### D354, D372: la visione, passo 3 — percepire, celare, Analisi (4940–4949)

4940. **Lettura e furtività** sono due voci di `DERIVED` (app/rules.py) con i parametri `base` e `divisore` (D372): si cambiano e si modificano come ogni derivata (una «Statistica modificata» può indicarle). `visione.derivata` le legge dalla scheda del portatore (`serialize.bearer_input`, `rules.derivata_esito`); di un'organizzazione o di chi non è un portatore vale 0.
4941. **Percepire e celare sono comportamenti di un'abilità passiva** (`catalogo.PERCEPIRE`, `CELARE`, in `COMPORTAMENTI_ABILITA`) con un dato obbligatorio (D121): una lista di {campo della visione, grado} (`dati_comportamento.VISIONE`), un campo una volta sola; `""` = il portatore in sé, cioè ogni campo. Revisione 0082: `abilita_dato.campo_visione` e `grado_visione`, pieni insieme, contati nel CHECK `un_dato`. L'editor (`DatiComportamento`) propone campo × grado; il grado scelto dopo sostituisce il precedente. Vale solo una passiva senza condizione d'uso (come la portata, D112).
4942. **Le fonti calcolate** (`Lettore._calcolate`), dopo il Master, esserne parte e il compagno: **averlo analizzato** (`rivelato`: un'istanza di status con il flag «rivelato» il cui `usata_da_*` è chi guarda → intero); **percepire** (il grado più alto fra le passive di chi guarda sul campo o su `""`; un grado in meno se la lettura è sotto la furtività); la **partenza**, abbassata dal grado più basso fra le passive «celare» del portatore se nessuna percezione con lettura ≥ furtività la scopre. «Saperlo da un altro» resta una riga. `spiega` dice lettura e furtività confrontate.
4943. **Nello scontro** `vista_scontro` vede intero un combattente che porta uno status «rivelato» applicato da un combattente di chi guarda (la `fonte` dello status nello stato), anche senza un portatore salvato (una creatura senza esemplare). Il registro dell'operazione `rivela` è una riga riservata (`ris`, campo statistiche): chi non vede legge «‹chi› analizza ‹bersaglio›.». Chiude il primo punto aperto di 4938.
4944. **Le finestre di reazione** (`in_attesa`, `finestra_pubblica`) dicono chi sta per agire, con che abilità e su chi, senza i valori dell'azione (D100): è ciò che si vede accadere al tavolo, nessun dato del bersaglio. Restano come sono. Chiude il secondo punto di 4938.
4945. **Il minimo e il massimo della stima** restano: sono la previsione dell'azione di chi agisce (il suo danno, la sua probabilità) e la soglia per colpire e i lanci, che dicono le difese del bersaglio, sono già `null` a chi non le vede (4937). Chiude il terzo punto di 4938.
4946. **Gli status nascosti** (D53, D372): il punto di partenza di un'istanza resta `visibile_al_giocatore`; le passive «percepire» non toccano le istanze (solo i campi dei portatori).
4947. **I test** sono in `backend/tests/test_visione_percepire.py`.

### D354, D373: la visione, passo 4 — legami, missioni, regni (4950–4959)

4950. **Il narrativo è un dato della visione** (revisione 0083): `visione` ha sei colonne nuove (`di_legame_id`, `di_segreto_id`, `di_missione_id`, `di_obiettivo_id`, `di_finale_id`, `di_relazione_id`), ognuna con la sua FK in cascata, contate nel CHECK `dato`. È sì/no: grado 0 o 3, campo vuoto; percepire e celare non lo toccano.
4951. **Conversione**: `legami.visibile_a` (con «alcuni»), `segreti_legami.rivelato_a` e le righe di `missione_conoscenza` diventano righe del Master (esatto; «non conosce» = nulla), con lo stesso osservatore; un id di PG che non c'è più si perde. Poi spariscono `legami.visibilita`, `legami.visibile_a`, `segreti_legami.rivelato_a` e la tabella `missione_conoscenza`. All'indietro tornano dalle righe (quelle che prima non esistevano, come un'organizzazione su un legame o una relazione fra regni, si perdono con il registro). Rieseguite dopo la 0083, la 0060 non rifà `missione_conoscenza`, la 0070 non la cerca e la 0080 non tocca `legami.visibilita`.
4952. **Il lettore** (`visione.Lettore.fonti`): sul narrativo la riga del Master vince (la sua, poi la più alta delle sue organizzazioni: la stessa regola di prima per le missioni, D266); senza riga decide il modulo del dato (`_narrativo`): l'autore di un legame ne è parte; una missione, un obiettivo o un finale li conosce chi li conosce per la regola di partenza di app/missioni.py (`conosce_per_regola`: titolari, committente, origine, `pubblica`, segreti); una relazione `pubblica` ha partenza esatta; altrimenti nulla. «Saperlo da un altro» vale come sempre.
4953. **Le missioni** tengono la loro logica (`_Lettore`: la missione prima degli obiettivi, i segreti, le partecipazioni) e leggono le righe del Master dalla visione (`Lettore.del_master`); `PUT /api/missioni/conoscenza` scrive o toglie una riga di visione; `per_master` elenca le righe come prima (`conoscenza`, stessa forma).
4954. **I legami**: `Ctx.lettore`, `rivelati` e `rivela_a` (routers/legami.py); le rotte mantengono `visibilita`, `visibile_a` e `rivelato_a` nelle risposte del Master, ricavati dalle righe dei PG, e le scrivono come righe. Una riga a un'organizzazione si scrive con `PUT /api/visione` (il dato `legame` o `segreto`) e vale per i membri. Eliminato un PG, le sue righe se ne vanno con la FK (via la pulizia a mano in `characters.py`).
4955. **I regni**: `pubblico`, `pubblici` e le rotte `/api/regni/pubblici` ricevono il PG che guarda (`?pg_id=`; il giocatore senza: il suo primo PG; il Master senza: nessuno, cioè ciò che è pubblico); le relazioni passano dal lettore (`_relazioni(lettore=…)`).
4956. **Niente unione** (D371, D373): `missioni.pg_che_guarda` (il primo PG di chi chiede) sostituisce l'unione in `elenco`, `dettaglio`, `note` e `storico_per_giocatore`; `GET /api/missioni/{id}` accetta `?pg_id=`. Le offerte e i seggi restano di tutti i PG del giocatore: sono ciò che fanno, non ciò che sanno (`pg_dell_utente`). La pagina dei regni passa il PG scelto; quella delle missioni lo passava già.
4957. **I test** sono in `backend/tests/test_visione_narrativo.py` (con la revisione 0083 avanti e indietro); `test_legami.py` aggiornato (le righe che se ne vanno con il PG).

### D354, D374: la visione, passo 5 — l'interfaccia del Master (4960–4969)

4960. **Le scelte con i nomi**: `GET /api/visione/scelte` dà gli osservatori (PG, PNG, organizzazioni non archiviate) e i dati (PG, PNG, esemplari, legami, segreti, missioni, obiettivi, finali, relazioni) con un nome leggibile; `GET /api/visione` accetta `?dato_tipo=&dato_id=` (le righe su un dato, per la finestra «Rivela a…»). I nomi dei nodi dei legami vengono dalla mappa (`_nodo`).
4961. **«Guarda come» dello scontro**: `GET /api/scontri/attivo?guarda_pg=` (solo il Master; il giocatore lo ignora) calcola la vista di quel PG (`vista_scontro`, con i suoi combattenti interi se è nello scontro) e riduce stato, registro e passi come per il giocatore; `master` resta vero e i comandi restano del Master. La risposta dice `guarda_come` (`{id, nome}`).
4962. **«Guarda come» del gesto**: `GET /api/gesto/entita?come=` per il Master riduce i bersagli come li vede quel PG (interi i PG del suo giocatore); chi agisce resta chiunque. Il pannello delle abilità di un PG (`GET /api/characters/{id}/abilita`) passa quel PG come `come` solo per il giocatore: il Master lì vede tutto.
4963. **Nel browser** il PG scelto sta in `sessionStorage` (`lib/guardaCome.ts`, `useGuardaCome`): resta ricaricando, nella stessa scheda. Legami, missioni e regni usano le rotte del passo 4 (`?pg_id=`, la mappa di un PG); con un PG scelto missioni e regni mostrano la vista del giocatore al posto dell'editor. Il vecchio «Guarda come» dei legami è il selettore unico.
4964. **I test** sono in `backend/tests/test_visione_master.py`.

### D375, D376: i famigli, passo 2 — il pet in campo e la morte (4970–4979)

4970. **Un pet in campo è un combattente `f<id dell'esemplare>`**, caricato dal nucleo (`portatore_motore.carica`, come un PG o un PNG) con `padrone` (l'id del padrone nello stato) e `creatura_id`. Non riceve `scontro_id`: un esemplare legato esisteva prima dello scontro e non è un «estraneo» che «Annulla» cancella (`creature.togli_estranei`).
4971. **Il motore** (`engine.chiama_pet`, `engine.ritira_pet`): chiamare spende l'azione bonus del padrone, mette il pet dalla sua parte, subito dopo di lui nell'ordine (come un'evocazione), senza cambiare chi ha il turno; chi entra riceve le passive «sempre» sue e degli altri (`_passive_di_chi_entra`, lo stesso blocco di `add_combatants`). Ritirare spende l'azione bonus e fa `esce`: il pet resta nello stato `uscito` e si richiama senza ricaricarlo (riceve solo le passive degli altri).
4972. **«Pet in campo» è una derivata del codice** (`rules.DERIVED`, `pet_in_campo`, `base` 1), come il controllo: nessuna revisione. Contano i pet vivi in campo; uno morto in campo non occupa posto.
4973. **Il Master «può sempre»** (D375): fuori dal turno del padrone chiama e ritira senza costo; nel turno del padrone paga l'azione bonus se c'è, altrimenti niente; oltre il limite con `oltre`. Il giocatore: solo i PG suoi, nel loro turno, con l'azione bonus.
4974. **Il giocatore comanda i pet dei suoi PG** (`_mine`), e chi guarda con il padrone li vede interi (`_propri`, D354): sono suoi come le evocazioni. Lo scontro elenca i pet chiamabili (`pet` nella risposta, `pet_dei_pg`).
4975. **La morte**: a 0 HP il pet è a terra come ogni combattente e, salvato, l'esemplare è morto (`viva` falso, come ogni creatura): resta legato (lo status di legame persiste alla morte, D344). Fuori dallo scontro il Master lo riporta in vita con la rettifica (`viva`), con 1 HP se ne aveva 0; il resto lo rettifica lui. *Rivista da D441 per il pet: a 0 HP è a terra, non morto; una cura lo rialza.*
4976. **Nel campo di battaglia** un pet ritirato non ha il segnalino: si richiama dal comando «Pet» del padrone.
4977. **I test** sono in `backend/tests/test_famigli_campo.py`.

### D375, D376: i famigli, passo 2 — le stalle (4980–4989)

4980. **Revisione 0084**: `creatura_istanza.stalla_id` (FK a `possedimento`, SET NULL: tolto il possedimento, il pet torna al padrone) e la misura del catalogo «Posti per pet» con il flag `posti_pet` (nuovo in `catalogo.FLAGS`, ammesso sulle misure). La misura nasce solo se nessuna misura ha già il flag; su un DB nuovo la semina `famigli.assicura_posti` con la funzione della revisione.
4981. **I posti di una stalla** sono il valore delle misure con il flag `posti_pet` **del possedimento stesso** (`possedimento_misura`, sommate se più d'una), > 0. I modificatori delle misure (`MisuraModificatore`) agiscono sugli aggregati del dominio di un titolare, non su un singolo possedimento: per ora non toccano i posti (precisa D376: «i modificatori delle misure la danno o la alzano» resta da fare quando ci sarà un modificatore per possedimento).
4982. **L'affidato resta legato** (lo status di legame non cambia): non conta nel controllo (`con_padrone`, usato da `lega`, `reclama` e da `legati` della scheda; `affidati` li conta a parte), non compare fra i pet chiamabili dello scontro e chiamarlo dà 409.
4983. **Affidare**: a una stalla qualunque con un posto libero (D376, nessun consenso del titolare); un pet in campo nello scontro in corso no (409: prima si ritira); da una stalla a un'altra si sposta direttamente. **Reclamare**: se i pet con il PG sono meno del controllo; oltre solo il Master (`oltre_il_limite`, il giocatore → 403). Né l'uno né l'altro costano (STUDIO_DENARO, riga 1).
4984. **Chi**: il giocatore per i pet del suo PG (un PG non suo o un pet non suo: 404), il Master per tutti. `GET /api/famigli/stalle` lo leggono tutti: le stalle con nome e posti (i possedimenti non hanno ancora una visione propria).
4985. **Nella scheda** (tab «Pet»): «Affida»/«Sposta» apre la scelta fra le stalle con posti liberi; l'affidato ha il chip «stalla: …» e «Reclama»; in cima «Nelle stalle N». Il flag `posti_pet` su un'altra misura non ha ancora un editor: lo porta la misura seminata.
4986. **I test** sono in `backend/tests/test_famigli_stalle.py`.

### D375, D377: i famigli, passo 2 — il legame (4990–4999)

4990. **Revisione 0085**: la risorsa «Legame» (codice LEG, o LEGAME se LEG è preso; massimo fisso 100, colore oro) con il flag `legame_pet` (nuovo in `catalogo.FLAGS`, ammesso sulle risorse), nata solo se nessuna risorsa ha il flag (tornando avanti dopo un ritorno indietro riprende la stessa); una riga di `pg_risorsa` per ogni pet legato (ramo dello status con `legame_permanente`) al valore di `legame_partenza`; le regole `legame_partenza` (50), `legame_soglia` (80), `visione_partenza_legame` (nulla); i CHECK del campo della visione (`visione.campo`, `abilita_dato.campo_visione`) ammettono `legame`. Su un DB nuovo la risorsa la semina `famigli.assicura_legame` con la funzione della revisione.
4991. **Il pet si riconosce dal flag**, mai dal codice: `famigli.risorsa_legame`. La riga nasce con `lega` (al valore di partenza, con il massimo scritto, così vale anche per una specie senza statistiche) e si toglie con `sciogli` (`risorse.togli_esemplare`). Un esemplare senza la riga non ha legame (`legame` None) e conta nel controllo.
4992. **Il controllo** conta `nel_controllo`: i pet con il PG (non affidati) con il legame **non sopra** la soglia (`<=`: «sopra la soglia» di D375). `legati` della scheda è questo numero; `reclama` non chiede posto per un pet con il legame sopra la soglia. Il giocatore vede il controllo: dal conto può dedurre che un pet è oltre la soglia, senza il valore.
4993. **Una risorsa dice il suo campo della visione** (`vista` nelle definizioni: «legame» con il flag `legame_pet`, altrimenti «risorse»), e lo stato dello scontro lo porta sulla voce della risorsa. `engine.riduci` toglie una risorsa con il suo campo quando chi legge non lo vede esatto; `CAMPI_VISTA` ha `legame`. Nessun caso nel motore: il pezzo è «la risorsa segue il suo campo».
4994. **Il campo che solo il percepire mostra**: `visione.CAMPI_SOLO_PERCEPITI = ("legame",)`. Su quei campi le fonti calcolate sono solo percepire e la partenza (abbassata da celare); esserne parte, i compagni e averlo analizzato non valgono. La riga del Master (anche sul portatore in sé, `""`) e saperlo da un altro valgono come sempre. In scontro i propri combattenti e chi è analizzato sono interi tranne questi campi, che seguono il `Lettore`.
4995. **Fuori dallo scontro** `esemplare_out` toglie il legame dalle risorse e lo dà a parte (`legame_out`): il Master con `soglia` e `conta`; un altro (il padrone, nella sua scheda) solo con il campo «legame» almeno esatto, senza soglia.
4996. **Il Master lo corregge** con la rettifica (`legame`, da 0 al massimo della risorsa); il giocatore no (403, D366). Nella tab «Pet» il chip «Legame N» (verde se non conta nel controllo) e il campo nel pannello del pet.
4997. **I test** sono in `backend/tests/test_famigli_legame.py`.

### D351, D378: le abilità di comando (5000–5009)

5000. **Un lato nuovo del bersaglio**, `pet` («I propri pet», `mech.SIDES`): vale con ogni forma (singolo, tutti, area, catena, casuale). Nessuna revisione: la meccanica è un dato JSON.
5001. **Il motore** (`engine.propri_pet`): i combattenti vivi con `padrone` = chi agisce; con il comportamento passivo «comanda le evocazioni» anche quelli con `evocazione.fonte` = chi agisce. `pick_targets` sceglie solo lì: singolo = quello scelto, o l'unico; con più pet e nessuna scelta 422 («Scegli quale dei tuoi pet»). Un alleato scelto che non è suo pet non vale. Senza pet `EngineError` prima di ogni costo: lo scontro non cambia (versione e risorse). Un effetto reattivo con il lato `pet` non va sul bersaglio dell'evento.
5002. **«Comanda le evocazioni»** è un comportamento solo delle passive (`catalogo.COMPORTAMENTI_ABILITA`, come percepire e celare), senza dato: non è un modificatore di uno status, quindi il motore lo legge sull'abilità (`engine.passiva_con`, come `immunita_di`) con la sua condizione d'uso. Uno status che lo vuole dare concede la passiva (D113).
5003. **Fuori dallo scontro** (il gesto, `gesto._pet_del_pg`): se un effetto dell'abilità ha il lato `pet` e chi agisce è un PG, i suoi pet vivi con lui (`famigli.con_padrone`) entrano nello stato con `padrone` = chi agisce e dalla sua parte, anche se non scelti; quelli scelti lo diventano. Ciò che cambia su di loro si salva come per ogni bersaglio. Un pet affidato non c'è.
5004. **Nell'interfaccia** il pannello delle azioni dello scontro propone come bersagli i pet di chi agisce e le sue evocazioni (il motore decide se valgono); il gesto non chiede un bersaglio, come per un alleato.
5005. **I test** sono in `backend/tests/test_comandi_pet.py`.
5006. **Un difetto trovato strada facendo**: un pet di una specie senza statistiche proprie non ha la riga della vita e entrava in campo morto. Ora `risorse.dell_esemplare` gli dà la vita dalla scala del suo livello (`rules.scala_del_livello`), come a ogni creatura senza riga. — test: `test_famigli_campo.py::test_un_pet_senza_statistiche_entra_con_la_vita_della_scala`

### D380: il calendario, passo 1 — i calendari come dato (5010–5019)

5010. **Una voce del catalogo** di tipo `calendario` (revisione 0086) con le sue righe: `calendario` (rapporto num/den, la data all'apertura come anno, giorno dell'anno da 0 e secondi del giorno, lo scarto della settimana, `principale`), `calendario_mese` (ordine, nome, giorni), `calendario_giorno` (la settimana) e `calendario_era` (dall'anno, all'anno o in corso). La revisione semina Aethermoor (principale) e il mondo reale; `calendari.assicura_seed` usa la stessa funzione della revisione.
5011. **La lettura è una funzione pura su una definizione**, in due copie: `app/calendari.py` (`data`, `secondi`) e `frontend/src/lib/calendario.ts`. I casi comuni (`frontend/tests/calendario.casi.json`, 54 date e 66 inverse) li verificano tutte e due le suite: cambiarne una vuol dire cambiare l'altra e rigenerare i casi. Lo schermo scrive le date da sé, senza chiedere al server.
5012. **`tempo.calendario(db, secondi)`** ora è `calendari.leggi`: `{secondi, testo, date}`. Tutte le rotte che davano `calendario: {secondi}` danno questa forma (missioni, inneschi, regni, orologio); senza calendari il testo è «Giorno N · hh:mm» come prima.
5013. **Le righe tengono il loro id** quando il Master rinomina o riordina (`_sostituisci` passa per nomi e ordini provvisori per non urtare i vincoli unici): chi indicherà un mese o un'era per id (i cicli, passo 5) non si rompe.
5014. **La settimana si salva come scarto**, non come giorno dell'apertura: il Master indica il giorno della settimana all'apertura e il server calcola lo scarto; cambiando i giorni il giorno dell'apertura resta lo stesso, se c'è ancora.
5015. **Le definizioni si leggono una volta** (`memo.di_catalogo`) e lo schermo le scarica una volta all'avvio (`AppData`, `ricaricaCalendari` dopo un salvataggio dell'editor).
5016. **I moduli con una data** (promemoria e orologio delle missioni, inneschi di reputazione e dei regni) la scrivono nel calendario principale (`components/DataGioco.tsx`): giorno, mese, anno e ora; senza calendari giorno dall'apertura e ora.
5017. **L'editor** è in Catalogo → Calendari: rapporto, apertura, mesi, settimana con il giorno dell'apertura, ere, principale e archivio, con la lettura dell'apertura e di adesso prima di salvare. Il principale non si archivia né smette di esserlo da sé: lo diventa un altro.
5018. **I test** sono in `backend/tests/test_calendari.py` e `frontend/tests/calendario.test.ts`.
5019. **Un'era finisce nell'anno in cui comincia la dopo** (`all_anno` escluso), come scrive l'ambientazione («Genesi 0–500, Guerre Divine 500–800»): con la fine compresa le ere di partenza si sovrapponevano e il calendario non si poteva risalvare (trovato nella prova a schermo). Così l'Era dei Regni (1250–1847) non copre il 1847, l'anno della Guerra della Primavera. I calendari viaggiano nell'export del catalogo (D355) come la scala della reputazione: tipo con tabella propria, mesi, giorni ed ere come righe.

### D382: il calendario, passo 2 — la lettura unica e la visione dei fatti nel tempo (5020–5029)

5020. **Il registro delle fonti** (`app/calendario.py`): ogni sistema registra all'import una funzione `(db, finestra, lettore) -> voci`, come le reazioni all'orologio. Oggi: missioni (partecipazioni e scadenze dei finali, in app/missioni.py), inneschi (app/inneschi.py), mandati, vassallaggi, relazioni, storia dei regni e posizioni (app/regni.py), reputazione (app/reputazione.py). Nessuna tabella nuova: le voci si leggono dalle tabelle di sempre.
5021. **Una voce ha una forma sola** (`calendario.voce`): ora, fine, genere, il dato della visione, testo, entità per id con il nome, stato della fonte; la lettura aggiunge `quando` (passato, in corso, futuro) e la data nei calendari. Un intervallo senza fine è «in corso».
5022. **La finestra** di partenza va da un mese prima a tre mesi dopo l'adesso; al massimo 50 anni di gioco; un innesco ricorrente dà al massimo 1000 volte per finestra; la lettura si tronca a 3000 voci (`troncato`).
5023. **La visione dei fatti nel tempo** (revisione 0087): sei colonne nuove in `visione` (`di_innesco_id`, `di_seggio_id`, `di_vassallaggio_id`, `di_evento_id`, `di_reputazione_evento_id`, `di_posizione_id`), narrativo sì/no. Chi è parte lo dicono i moduli: `regni.parte_di` e `reputazione.parte_di`; il nome `regni.nome_nel_tempo` e `reputazione.nome_evento`.
5024. **Le missioni nel calendario di un PG** sono le partecipazioni di cui è titolare lui o una sua organizzazione, della missione che conosce; le scadenze, dei finali che conosce. Una partecipazione chiusa senza missione la vede solo il Master.
5025. **Chi guarda**: il Master senza `pg_id` vede tutto; con `pg_id` come quel PG. Il giocatore guarda con un suo PG, altrimenti il primo (D371: niente unione).
5026. **L'interfaccia della visione** conosce i tipi nuovi (`frontend/src/api/visione.ts`); il client della lettura è `frontend/src/api/calendario.ts`, per la vista del passo 4.
5027. **I test** sono in `backend/tests/test_calendario_lettura.py`.

**D383 — gli eventi (il calendario, passo 3; revisione 0088)**

5030. **Un evento è un innesco** con l'azione «evento» (`app/eventi.py`): nessuna tabella nuova. La tabella `innesco` ammette un proprietario al più (nessuno = del mondo: il tipo «mondo», senza id) e ha tre colonne nuove: `durata_s`, `pubblico`, `avvisa`.
5031. **Il mondo solo per gli eventi**: un'azione dice di chi può essere; «evento» è del mondo, di un'organizzazione o di un PG. La durata è un dato dell'azione «evento» (un'altra azione la rifiuta); al massimo cento anni di gioco.
5032. **«Avvisami» è di ogni innesco** (`avvisa`): un'azione dice il valore di partenza (l'evento no, le altre sì; gli inneschi di prima restano sì). Senza, scattato non è un avviso, «Il tempo passa» non lo nomina e registrarlo è un 409 («non c'è niente da registrare»).
5033. **Pubblico è di ogni innesco**: per la visione è un grado di partenza «lo sa», come una relazione pubblica.
5034. **Nel calendario** un evento ha il genere «evento» (lo dice l'azione); con una durata è un intervallo e compare anche se è cominciato prima della finestra e dura ancora. Un evento che non avvisa non è mai «scattato»: le sue volte passate restano nel calendario.
5035. **Gli eventi personali** li scrive il giocatore da `/api/calendario/eventi`: del suo PG, non avvisano, non pubblici; li cambia e li toglie solo lui (o il Master), e da lì non tocca gli inneschi che non sono eventi né «avvisa» e «pubblico».
5036. **La richiesta di un evento** è una decisione «evento» (`tickets.decisione_tipo` lo ammette): l'ora si fissa quando il giocatore la propone («fra 10 giorni» da allora, non da quando il Master decide). Accettata, l'evento nasce del mondo, non avvisa, e il PG che l'ha proposto lo sa (una visione del Master, con la nota).
5037. **Un evento del mondo con «avvisami»** compare fra gli avvisi dei regni senza regno (come un innesco di un vassallaggio senza regni); registrato non va in nessuna storia.
5038. **L'interfaccia** per ora conosce i tipi (`api/inneschi.ts`, `api/calendario.ts`, «Evento proposto» fra le richieste, il cui contenuto si mostra e si ritocca come testo); le maschere sono del passo 4. I test sono in `backend/tests/test_calendario_eventi.py`.

**D384 — la vista del calendario (il calendario, passo 4)**

5040. **La disposizione è una libreria pura** (`frontend/src/lib/vistaCalendario.ts`, provata in `tests/vistaCalendario.test.ts`): i giorni, la griglia del mese, la settimana, gli spostamenti, la finestra da chiedere al server, dove va ogni voce, il conto alla rovescia. Le date le legge `lib/calendario.ts`, chi vede che cosa il server: la vista non decide nessun caso.
5041. **Una voce che dura** sta nel giorno in cui comincia (▸) e in quello in cui finisce (◂); se finisce lo stesso giorno, una volta sola. Se è cominciata prima del periodo mostrato (una relazione, una missione in corso) sta sopra la griglia, «In corso», non su ogni giorno.
5042. **Il conto alla rovescia** è in tempo di gioco, con le due unità più grandi che ci stanno («fra 3 giorni e 4 ore», un anno = 360 giorni); si aggiorna quando l'orologio si muove (il riquadro rilegge ogni 30 secondi).
5043. **Il calendario della griglia** è il principale; se ce n'è più d'uno si sceglie. L'ora di una voce è letta in quello. Il dettaglio di una voce dice la data in tutti i calendari.
5044. **L'agenda** mostra 30 giorni dal giorno scelto, solo quelli con qualcosa (e l'adesso); un giorno del mese con più di tre voci dice «+N altre» e apre l'agenda su quel giorno.
5045. **Chi guarda**: il Master «Tutto» o «Come» un PG; il giocatore con un suo PG (se ne ha più d'uno sceglie). Il riquadro sulla plancia del PG guarda con quel PG.
5046. **Gli eventi dalla vista**: «Nuovo evento» (o doppio clic su un giorno) apre la maschera sul giorno scelto alle 08:00. Il Master sceglie di chi (il mondo, un'organizzazione, un PG), pubblico e «avvisami»; il giocatore un evento personale o la proposta al Master (pubblico e il perché). Un clic su un evento che chi guarda può cambiare (il Master tutti, il giocatore i suoi) dà «Cambia» ed «Elimina»; il Master ha anche il collegamento alla Visione per rivelarlo.
5047. **Il testo di un evento del mondo** nel calendario è il solo testo, senza «il mondo:» davanti.
5048. **Le rotte**: `/master/calendario` (Campagna → Calendario) e `/calendario` (Diario → Calendario), `?pg=` sceglie il PG.

**D385 — i cicli che concedono (il calendario, passo 5)**

5050. **Un evento è una fonte delle concessioni** come una missione: la colonna `concessione.innesco_id` (revisione 0089), sempre vincolata, nessun oggetto (si darebbe per sempre). Le regole e l'editor sono quelli delle missioni.
5051. **Quando dura**: senza durata mai; una volta sola, da `prossima_ora` per `durata_s`, se è attivo o registrato (registrato, `prossima_ora` resta la sua); se ricorre, la volta in corso (o quella prima, appena registrato), solo se attivo. Fermato dal Master non concede.
5052. **Gli status concessi si leggono all'ora del gioco**, senza righe: l'orologio indietro li toglie e li ridà da sé. Le abilità hanno le righe del motore: le riallinea l'orologio quando un evento passa da «dura» a «non dura» (o il contrario), nei due versi, e lo cambiano e lo tolgono anche il Master che sposta o elimina l'evento e un membro che entra o esce da un'organizzazione.
5053. **Chi tocca**: del mondo tutti i PG e i PNG; di un'organizzazione i membri (se non è archiviata), di un PG lui. Gli esemplari: D386 (scelte 5060–5066).
5054. **La rotta**: `PUT /api/inneschi/{id}/concessioni` (Master); un innesco che non è un evento: 422. L'evento letto dice `concessioni` e `dura`.
5055. **Nel calendario** il dettaglio di un evento, per il Master, ha «Concede mentre dura» (con «dura adesso»); un evento senza durata dice che è un istante.
5056. **La reazione all'orologio** riceve anche l'ora di prima (`registra_orologio(..., prima=True)`): serve a capire che cosa ha smesso o cominciato a durare.

**D386 — gli eventi concedono anche agli esemplari (il calendario, passo 5)**

5060. **L'esemplare è il terzo portatore del motore delle concessioni**: status vincolati letti all'ora del gioco, abilità vincolate come istanze con `creatura_id`, la prima volta e l'insight. `consegna` e `insight` hanno la colonna `creatura_id` (revisione 0090). Le altre fonti (titoli, classi, razze, talenti, oggetti, devozione, missioni, status) per un esemplare restano vuote: oggi gli concedono solo gli eventi.
5061. **Le passive di un esemplare contano** nei suoi modificatori (`COLONNA_ABILITA`): le sue e quelle concesse. Le abilità della specie restano lette dalla specie (`famigli.abilita_di`, D346), come prima.
5062. **Il comportamento «estende ai pet»** (`estende_ai_pet`) è di una passiva senza dato e senza condizione d'uso. Lo legge `eventi.estende_ai_pet`; un pet è toccato da un evento del PG o della sua organizzazione se è vivo, con il padrone e il padrone ha la passiva.
5063. **Quando si riallinea un esemplare**: quando nasce, muore o torna in vita (rettifica del Master), viene legato, sciolto, affidato o reclamato (`eventi.esemplare_cambiato`); quando il padrone entra o esce da un'organizzazione; quando le abilità del padrone si riallineano (`concessioni.registra_seguaci`: i suoi pet lo seguono) o il Master gli dà o toglie a mano una passiva «estende ai pet» (`pg_abilita.quando_cambiano`). Gli status non hanno bisogno di nulla: si leggono da sé.
5064. **Un esemplare morto in scontro** perde subito gli status concessi (si leggono da sé); le sue abilità concesse restano fino al prossimo riallineamento (l'orologio, una rettifica): morto non le usa.
5065. **Nella scheda del pet** un'abilità concessa ha `da` = `concessa` e il nome della fonte; non si toglie a mano.
5066. **Gli insight di un esemplare** hanno `creatura_id` e li vede il Master (nell'elenco di tutti); l'avviso non ha un PG.

**D387 — le porzioni e il confronto (il calendario, passo 6)**

5070. **Una porzione è una tabella** (`porzione`, revisione 0091): il nome (unico, senza badare alle maiuscole), la finestra (`da_ora`/`a_ora` o `prima_s`/`dopo_s`, un CHECK vuole una delle due), i generi e le entità come elenchi JSON di id (`{tipo, id}`: un filtro che tocca tipi diversi non ha una chiave esterna sola), il PG con cui guardare. Non è catalogo: non viaggia con l'esportazione.
5071. **La lettura di una porzione è la lettura unica** del calendario con la sua finestra, il suo filtro e la visione del suo PG; nessuna lettura nuova.
5072. **I delta li dice la fonte**, nella voce (`delta`): la reputazione dà il cambio verso il bersaglio, la storia dei regni dà −1 a chi perde un possedimento e +1 a chi lo prende. Un sistema nuovo aggiunge i suoi delta e il confronto li somma senza toccarlo; le misure di oggi sono `reputazione` e `possedimenti`.
5073. **Il riepilogo conta, non decide**: per entità e genere, le voci, quante cominciano e quante finiscono nella finestra (le missioni aperte e chiuse sono questo), e i delta sommati per misura e verso. Con un filtro di entità mostra solo quelle; le voci di nessuno (il mondo) stanno in fondo.
5074. **Il confronto** legge le due porzioni adesso e le affianca entità per entità, con la differenza B − A. Nell'interfaccia A è quella che comincia prima, così B − A dice che cosa è cambiato.
5075. **L'ora di gioco della spunta** (`missione_obiettivo.spuntato_ora`) si scrive dove si scrive la spunta (a mano, con il conteggio pieno, alla nascita); togliere la spunta la toglie; la copia di una partecipazione la copia se la spunta è la stessa. L'obiettivo spuntato è il genere `obiettivo` del calendario, con la visione dell'obiettivo.
5076. **Le rotte** sono sotto `/api/calendario` (`/porzioni`, `/porzioni/{id}/lettura`, `/confronto`), solo per il Master.
5077. **Nell'interfaccia** il Master ha in Campagna → Calendario la scheda «Porzioni» (`?vista=porzioni`): l'elenco a lato, il modulo (nome, la finestra, i generi, le entità scelte fra quelle che compaiono nel calendario, «Guarda come»), la lettura (il riepilogo e le voci) e «Confronta con».
5078. **Un conto senza inizio né fine nella finestra** (una relazione cominciata prima e ancora aperta) si scrive «in corso»; ▸ e ◂ compaiono solo se non sono zero.

**D388 — il tempo pigro (il calendario, passo 7)**

5080. **Fino a che ora ha vissuto** sta in una tabella sua (`tempo_vissuto`, revisione 0092), una riga per PNG o esemplare: recuperare il tempo non è cambiare il PNG, e la sua versione (il blocco ottimistico) resta quella. La riga nasce con il portatore, all'ora di gioco di allora; la revisione dà a quelli che c'erano l'ora di adesso (nessun tempo arretrato).
5081. **«Quando qualcuno lo legge»** è la lettura dei dati per le regole (`serialize.bearer_input`) e degli status addosso (`status_istanze`): ogni via che usa lo stato di un PNG o di un esemplare passa da lì, quindi chi scrive scrive sempre su uno stato in pari. Il conto si fa una volta per transazione.
5082. **Una lettura che non salva** (una scheda, un elenco) mostra lo stato in pari ma non lo scrive: alla prossima lettura il conto si rifà, uguale. Così due letture insieme non si pestano i piedi e non scrivono mai sopra una modifica fatta nel frattempo.
5083. **Il tempo che manca** si vive con `avanza_tempo` nel contesto del «Riposo del gruppo» (quello con il flag, mai per nome); senza quel contesto il portatore resta indietro finché il Master non ne indica uno.
5084. **Chi è scelto quando il tempo passa** (il Master, il riposo, il turno di un incontro) prima recupera, poi vive i secondi scelti; da lì ha vissuto fino all'ora nuova, anche oltre l'orologio se il Master non lo muove (D268).
5085. **In uno scontro** i combattenti vivono i turni nel motore: a ogni round che fa avanzare l'orologio hanno vissuto fino all'ora nuova. Finché lo scontro è aperto non recuperano a riposo il tempo che passa fuori (il Master che lo fa passare per un altro): il loro tempo è quello dello scontro. «Annulla» che riporta indietro l'orologio non rifà vivere nulla.
5086. **L'orologio indietro** (D269, D270) non toglie il tempo vissuto: chi ha vissuto oltre riprende a vivere quando l'orologio lo supera di nuovo.
5087. **Un esemplare morto** non vive, ma il tempo passa anche per lui: rianimato, non recupera il tempo da morto.

**D389 — le sessioni con l'ora di gioco, il diario datato (il calendario, passo 8)**

5090. **Le sessioni** stanno in una tabella loro (`sessione_tavolo`, revisione 0093): il numero e l'ora di gioco d'inizio (vuota: non si sa). Il contatore resta `Campaign.session`; «Nuova sessione» (`sessioni.apri`) lo fa crescere e scrive la riga all'ora di adesso. La revisione (e il seed) dà una riga a ogni sessione da 1 alla corrente: la corrente all'ora di adesso, le altre vuote.
5091. **Il Master scrive o toglie l'ora d'inizio** di una sessione già cominciata (`PATCH /api/calendario/sessioni/{numero}`); una sessione che non c'è ancora è 404. L'elenco lo leggono tutti.
5092. **Una sessione dura** dal suo inizio a un secondo prima dell'inizio della prima sessione dopo che ha un'ora; l'ultima fino ad adesso. Se l'orologio è tornato indietro la finestra non è mai più corta di un istante.
5093. **La porzione di sessione** è un terzo modo della finestra (`sessione_numero` o `sessione_ultima`; il vincolo della tabella dice i tre modi): mandarne uno toglie gli altri. Una sessione senza ora d'inizio ha la porzione ma non la finestra: la lettura (e il confronto) è 409 finché il Master non la scrive.
5094. **La voce del calendario** è «Sessione N» all'ora d'inizio, genere «sessione», di nessuna entità (il mondo), per tutti; il dato è la riga della sessione, per id.
5095. **La pagina del diario** ha `ora_gioco`: nuova, l'ora di adesso (o quella mandata); l'autore la cambia con `PATCH`. Le pagine di prima non l'hanno. L'API la dà già letta nei calendari (`data_gioco`); il raggruppamento per numero di sessione resta.
5096. **Le schermate**: sotto le porzioni, le sessioni dalla più recente con l'ora d'inizio e la matita per scriverla (`DataGioco`); il modulo della porzione ha il terzo modo con la scelta della sessione o dell'ultima. Nel diario la data di gioco è sulla riga della pagina; il compositore dice «adesso» (o la data della pagina) e «Un altro giorno» apre i campi della data.

### D381, D390: le routine, passo R-1 — il modello, l'approvazione, quando si fa (5100–5109)

5100. **Il modello** (revisione 0094): `routine` (il PG, il nome, il contesto, lo stato `proposta`/`approvata`/`rifiutata`, la priorità, gli stop `[{risorsa_id, sotto_pct}]`, l'innesco, la richiesta) e `routine_passo` (l'ordine, l'abilità, la preda `specie_id` + `livello`, la fonte `oggetto_id`, la durata). Tutto per id. Un passo senza preda ha una durata; una preda ha specie e livello insieme. Le due tabelle sono dello stato (`catalogo_json`), non del catalogo.
5101. **L'approvazione** è una richiesta di decisione «routine» (D13; `app/routine.py`): il contenuto è il modello, accettato anche ritoccato. Il Master scrive modelli già approvati. Cambiare contesto, passi o stop (D390) apre una richiesta nuova e ritira quella di prima (`decisioni.ritira`); decide solo l'ultima. Il Master che cambia un modello in attesa lo approva così (la richiesta si ritira). **Rifiutata** non ha un esecutore: lo stato `rifiutata` si legge dalla richiesta respinta.
5102. **Quando si fa** è un innesco «routine» del PG (D358), con la durata del blocco (al più un mese di gioco; una ricorrenza non più breve del blocco). Non avvisa il Master: il blocco si risolverà da sé (R-2). Un modello si pianifica anche prima dell'approvazione; i blocchi di un modello non approvato non si risolveranno. Togliere il modello toglie il blocco.
5103. **Prevale** (D390): pianificare un blocco che si sovrappone, entro un anno di gioco, a quelli di un'altra routine del PG risponde 409 con i conflitti (quale routine, se ricorre, quante volte, la prima); con `prevale` «questa» la routine va sopra tutte quelle in conflitto (`priorita` = la più alta + 1), con «altre» sotto. In ogni blocco vale la routine più alta (a parità, la più recente): una una tantum che prevale toglie un blocco solo, una ricorrente tutti quelli sovrapposti, senza scritture in più.
5104. **L'agenda** (`routine.agenda`, `GET /api/routine/agenda`) e il calendario: i blocchi con quello che li supera. Gli inneschi hanno un gancio nuovo, `Azione.stato`, con cui un'azione dice lo stato di una sua voce: per la routine «superata». Il genere «routine» è nuovo nel calendario; la visione è quella degli inneschi (il PG sa i suoi, gli altri no: D381).
5105. **I test** sono in `backend/tests/test_routine_modello.py`.

### D391: il backlash dai dati (5110–5121)

5110. **Una funzione sola** in `app/rules.py`: `backlash_fattori` (lo scarto peggiore, la sfera pura, la coppia peggiore, dai dati delle sfere) e `backlash_esito` (i punti con i modificatori via `calcolo.calcola`, la probabilità, la gravità, la fascia). La usano il motore al lancio (`engine._cast`), l'uso registrato a mano (`app/uso.py`) e la Forgia (`forge._backlash`). Nessun numero è nel codice: i pesi, la percentuale, il moltiplicatore, la base e le soglie sono regole (`regole.backlash`, prefisso `backlash_`, revisione 0095).
5111. **Le fasce si riconoscono per flag**, mai per nome: `backlash_minore` … `backlash_catastrofico` (`catalogo.FLAGS`, interni e di base come `malus_morte`). `backlash.regole_di` aggiunge a ogni fascia lo `status_id` dello status di base del flag. Una fascia senza status: il backlash avviene lo stesso, il registro lo dice.
5112. **Il bersaglio `rischio_backlash`** (`calcolo.RISCHIO_BACKLASH`) non ha oggetto (il CHECK `_BERSAGLIO_COERENTE` lo vuole senza statistica, risorsa, derivata, parametro, abilità) ed è letto in azione (`BERSAGLI_LETTI_IN_AZIONE`): conta solo quando si lancia. I modificatori `aumenta` e `imposta` valgono come in ogni altro calcolo.
5113. **Il motore senza database**: `uso.paradigma` porta `backlash` = {pezzi, regole con gli status delle fasce, rischio della meccanica}; il motore aggiunge i modificatori vivi di chi lancia e tira `ctx.check("backlash:<abilità>")` solo con probabilità > 0. Le anteprime e i tiri imposti dei test passano dallo stesso `check`.
5114. **Lo status della fascia** si applica a chi lancia con `add_status`, la durata suggerita dello status, e l'abilità dell'uso come origine (il veicolo «abilità»). Le reazioni non tirano il backlash di chi reagisce (come prima).
5115. **`uso_abilita.backlash`** (JSON, revisione 0095): l'esito, `tiro`, `avvenuto`, `calcolato` (ciò che ha deciso il programma) e gli ingressi del calcolo. Togliere l'overcast (`correggi_overcast`) rifà il conto con lo scarto a 0 dagli ingressi, lo stesso tiro. `PATCH /api/abilita/usi/{id}` accetta `backlash_avvenuto` (solo Master; 422 su un uso senza backlash): corregge il registro, non mette né toglie lo status.
5116. **Un uso registrato a mano** (fuori dallo scontro) ha il backlash calcolato ma nessun tiro (`avvenuto` vuoto): decide il Master.
5117. **Il seme** (revisione 0095, `semina`, riusata da `backlash.assicura_seed` come la 0073): le cinque fasce con i testi della tabella di Magic.txt e la durata più lunga del testo (10 minuti, un giorno, una settimana; grave e catastrofico senza durata), polarità cattiva, nessun modificatore; i quattro status situazionali; la passiva «Protezione dal backlash» con una riga −1 fissa (la riga senza valore varrebbe +intensità, non −). Idempotente; la discesa toglie le righe sul rischio (con un avviso), i flag e la colonna.
5118. **La Forgia** elenca le fonti dai dati (`backlash.fonti`: status e passive non archiviati con una riga sul rischio) e la bozza sceglie `risk.fonti` = [{tipo, id, n}] (status e voci hanno id da tabelle diverse): `rules.backlash_mods_ipotetici` le conta come `n` stack. Le vecchie chiavi `risk.overcast`, `protections`, `env.anti` si ignorano. Senza un PG lo scarto non si stima. `BACKLASH_BANDS` e le soglie scritte nel frontend non ci sono più.
5119. **Un'abilità che non è un incantesimo** (nessuna sfera) ha solo il rischio della meccanica; con base «livello richiesto» la sua base è 0.
5120. **L'etichetta della sfera pura** dice solo le sfere pure usate («Sfera pura (Tempus)»).
5121. **I test** sono in `backend/tests/test_backlash.py`.

### D395: il Mana sul grado, le fasce e il tetto (5130–5146)

5130. **Il livello del costo** (`rules.livello_del_costo`): il più basso fra il livello richiesto e i gradi del paradigma nelle sfere dell'incantesimo, minimo 1. `uso.paradigma` lo calcola con il fattore `costo_fattore` = costo al livello del costo / costo al livello richiesto (`rules.fattore_del_costo`, la formula di `spell_cost`); `per_azione` lo porta al motore (`_uso.costo_fattore`), `engine.costo_di` lo applica, `gesto.stima` e l'anteprima lo mostrano.
5131. **Un costo scritto dal Master** sulla definizione è il prezzo al livello richiesto: si paga in proporzione (× il fattore, arrotondato con `js_round`). Così un costo contrattato resta contrattato e il grado lo abbassa come la formula.
5132. **Scala ogni costo «al lancio»** dell'incantesimo (Mana o altra risorsa); i costi per turno, per stack e le cariche no.
5133. **La Forgia** dà `costo_grado` = {livello, valore}: quello che il PG pagherebbe oggi, con i gradi della radice (come `sphere_reqs`); senza un PG nulla. L'anteprima del gesto dà `costo` e `costo_valore`.
5134. **I parametri delle fasce** sono il valore del flag della fascia sullo status (`voce_flag.valore`, JSON `{lancio, danno, a_terra}`): `lancio` è il fattore degli effetti (1 va a segno, 0 fallisce, in mezzo ridotto), `danno` il moltiplicatore della gravità, `a_terra` se chi lancia va a terra. `rules.effetto_fascia` legge il dato (lancio fra 0 e 1, danno mai sotto 0); senza dato la fascia va a segno senza danno. `backlash.regole_di` lo aggiunge a ogni fascia; `rules.backlash_esito` dà `effetto` con `danno_valore` = gravità × danno.
5135. **Al lancio** (`engine.backlash_al_lancio`, prima degli effetti) si applicano lo status della fascia, il danno e la caduta; poi `lancio_dopo_backlash` dà l'abilità intera, ridotta (`_uso.lancio`, che `amount` moltiplica, con un passo nel registro) o nulla («fallisce: nessun effetto»). Il malus dello status vale già sui tiri dello stesso lancio. Un lancio fallito conta comunque come azione (Mana speso, ricarica, `enemy_acted`).
5136. **Il danno del backlash** è perdita diretta di PV: nessun tipo di danno, né resistenze né scudi; il salvavita vale come sempre (`check_death`). `a_terra` porta i PV a 0.
5137. **Ridotto** vale solo per gli effetti dell'incantesimo: le aggiunte (rider) e gli effetti delle passive di chi lancia no.
5138. **Il seme** (revisione 0097, `semina`, riusata da `backlash.assicura_seed`): i valori dei flag (minore {1, 0}, moderato {0,5, 1}, maggiore {0, 2}, grave {0, 3}, catastrofico {0, 0, a terra}), solo dove sono vuoti; i malus come righe `aumenta` sulla derivata `precisione` (minore −5%, moderato −10%, maggiore −15%, grave −20%; catastrofico nessuna), solo sulle fasce senza righe. La cicatrice del grave è lo status stesso (senza durata).
5139. **Il tipo `tetto`** in `calcolo.calcola`: dopo `aumenta`; con più tetti vale il più basso, gli altri vanno fra gli scartati («vale il tetto più basso»). Il risultato dice `tetto` e `prima_del_tetto`; il backlash mostra il tetto fra i fattori («Apoteosi (tetto 0)»). Il CHECK di `modificatore.tipo` lo ammette; la revisione 0097 cambia la riga di Apoteosi da imposta 0 a tetto 0.
5140. **Il fattore dell'intensità** è una colonna nuova, `modificatore.fattore_intensita` (vuota = 1), solo sulle righe senza valore (CHECK): la riga vale fattore × intensità (`calcolo.per_intensita`, usata da `da_status` e da `modificatori._da_abilita`). La riga di «Protezione dal backlash» diventa senza valore con fattore −1. L'editor dei modificatori lo scrive nella casella del valore quando «dalla fonte» è spuntato.
5141. **Una passiva data senza intensità** (nessuna concessione con intensità) vale 0 su una riga senza valore: la protezione serve concessa da una fonte con la sua intensità. *Rivista da D443: vale la regola `intensita_partenza` (1); con 0 resta muta.*
5142. **La correzione dello status** (`uso._allinea_fascia`, chiamata da `correggi_backlash` e `correggi_overcast`): la fascia voluta è quella dell'esito se avvenuto, nessuna altrimenti; se è diversa da quella messa, toglie l'istanza dello status messa da quest'uso (`origine_pg_abilita_id`, la più recente) e mette la nuova con la durata suggerita. `backlash.fascia_applicata` registra lo status messo. Il danno e la caduta non si rifanno né si restituiscono: li corregge il Master sui PV.
5143. **Le reazioni** tirano `backlash_al_lancio` con la chiave `backlash:<reazione>` e passano da `lancio_dopo_backlash`: una reazione fallita non ha effetti.
5144. **La discesa** della 0097: i tetti tornano imposta e le righe con un fattore tornano con valore = fattore (con un avviso); toglie la colonna e il CHECK. I valori dei flag restano (la colonna c'era già).
5145. **Il frontend**: `tetto` fra i tipi dell'editor dei modificatori («≤ N», ultimo nell'ordine del calcolo), i testi della Forgia (`forge/wizardsMagic.tsx`) con il costo sul grado e l'esito delle fasce.
5146. **I test** sono in `backend/tests/test_backlash_fasce.py` (e `test_backlash.py` aggiornato).

### D396–D400: la teoria come nodo, il Mago, il nucleo magico, la cura che rialza, le abilità degli esemplari (5150–5179)

5150. **Il nodo concesso** (`pg_abilita.concedibile(…, ramo_di=)`): oltre a una passiva o un'attiva, una skill del catalogo con `deriva_da_id` = l'abilità del ciclo. Creata lì (`nuova_valida`, `nuova_abilita` con `ramo_di`) nasce skill con `deriva_da_id` e la categoria dell'abilità del ciclo; non porta modificatori, flag, condizione d'uso, comportamenti, aggiunte né eccezioni (sono di una passiva).
5151. **Il nodo si consegna una volta**: `specializza` gli dà un'istanza personale al grado I sotto l'istanza che chiude il ciclo (`madre_id`), se il personaggio non lo conosce già. Non è tenuto in vita dalla specializzazione (non ha `particolarita_id`): togliere la specializzazione lascia il nodo, che è progresso (D89). `allinea_specializzazioni` salta le abilità che maturano progresso. *Rivista da D429: togliendo la specializzazione il nodo va via (5423).*
5152. **Il nodo è il ramo del ciclo**: con un nodo la chiusura richiede un ramo libero (`rami_liberi`), come un ramo aperto a mano.
5153. **Il grado nel paradigma** (`uso.paradigma`, `_antenati`): per un albero di sfera, gli antenati padroneggiati del nodo scelto (risalendo `parent_id`, attraverso il nodo fuso di D100) si aggiungono ai nodi combinati, e i gradi si sommano (la regola di D10 per la specializzazione padroneggiata). Gli alberi delle skill che non sono di una sfera restano come prima (D10: «il grado usato è quello del nodo scelto»): vedi la domanda aperta.
5154. **L'interfaccia**: la scelta dell'abilità concessa (`ScegliAbilitaConcessa`, `concedibiliDaSpecializzazione`) propone anche i rami dell'abilità del ciclo; il modulo della nuova abilità ammette il tipo «Ramo (skill con i suoi gradi)».
5155. **I test** di D396 sono in `backend/tests/test_d396_d400.py`.
5156. **Il seme del Mago** (revisione 0098, `semina`, riusata da `classi.assicura_mago` dopo le classi): «Dardo arcano» (incantesimo, livello di lancio 1, sfera Vis senza grado richiesto, mech v1 con 20 MP, ricarica 1 turno, danno di Vis «incantesimo» su un nemico a distanza, senza tiro per colpire, etichette Vis e «Proiettile»). L'etichetta «Proiettile» si trova per nome o altro nome; se manca nasce abbozzo, come `etichette.trova_o_crea`.
5157. **Il rinomina per id**: un incantesimo «Dardo Magico» si rinomina in «Dardo arcano» e tiene «Dardo Magico» come altro nome; se «Dardo arcano» c'è già non si tocca nulla. Il testo «Dardo Magico» nelle descrizioni del Mago e del Grimorio diventa «Dardo arcano».
5158. **Le concessioni del Mago**: conoscenza di Vis e Dardo arcano, non vincolate, `parametri` {grado: 1}. Chi ha già la classe le riceve nella migrazione come le darebbe `concessioni.imposta` (un'istanza sua al grado I, se non la conosce già di suo, e la consegna contata).
5159. **Il rinomina nel codice**: `rules.CLASSES`, `mech_templates.CLASS_MECH` (chiave «dardo arcano»), commenti, testi del frontend e del mockup. I test che creavano un incantesimo «Dardo Arcano» usano «Saetta Arcana» (il nome è ora del seme).
5160. **Il test del seme delle classi** (`test_passo11`) confronta la 0020 con il seme dell'app applicando il rinomina della 0098.
5161. **La skill «Nucleo magico»** (revisione 0098): flag `nucleo_magico` nel vocabolario chiuso, ammesso solo su una skill (`abilita.FLAG_DI_TIPO`; l'editor dei flag delle passive non lo propone). Categoria «Generale» se c'è. Se una skill ha già il flag, è lei.
5162. **Il grado letto** (`pg_abilita.grado_con_flag`, `serialize.magia_di`): il grado più alto fra le istanze del portatore (non fuse) di un'abilità con il flag, livello concesso compreso. I gradi in più di un talento affine sono il parametro `gradi_nucleo` della derivata `moltMag` (una passiva concessa che fa `somma` sul parametro). `rules.magic_divisor` legge le regole da `regole_magia` (`regole.magia`), con i valori di partenza se mancano.
5163. **La conversione** (revisione 0098): chi aveva nucleo + talenti > 0 riceve un'istanza sua di «Nucleo magico» a quel grado (al massimo X: il divisore è già al minimo al grado 9). La colonna `characters.magia` si toglie; la discesa la rimette con nucleo = il grado più alto, talenti 0. `PATCH` con `magia` risponde 422 con il motivo (`CAMPI_TOLTI`); `POST /api/rules/preview` accetta ancora `magia` {nucleo}.
5164. **Il seme di esempio**: Kelvin aveva nucleo 4 scritto a mano; i dati di esempio non si convertono (D59) e Kelvin nasce senza «Nucleo magico» (i test che lo vogliono senza abilità restano come sono). Un DB esistente invece si converte (5163).
5165. **Morto o a terra** (`portatore_motore.morto`): il nucleo segna `morto` sul combattente quando carica e rilegge: un PG o un PNG con `death`, un esemplare non più vivo (un pet muore a 0 HP, scelta 4975).
5166. **La cura che rialza** (`engine.rialzabile`, `heal(…, rialza=True)` solo dall'effetto `cura`): il bersaglio a terra, non morto e non uscito torna `vivo` con gli HP curati («si rialza»); una cura tutta assorbita lo lascia a terra. `pick_targets` aggiunge gli alleati rialzabili alla scelta di una cura (anche ad area); un alleato morto scelto si rifiuta con il messaggio di prima. `danno_e_cura` e le altre cure non rialzano.
5167. **Il contratto futuro** della rianimazione è scritto nella docstring di `engine.heal`.
5168. **La specie è una fonte che l'esemplare detiene e che lo vincola** (`famigli._specie_di`, `_esemplari_di`): le concessioni vincolate della specie diventano istanze vincolate dell'esemplare (`concessioni.allinea`), le non vincolate gli si consegnano quando nasce (`creature.nuovo_esemplare` chiama `concessioni.acquisita`). Una concessione cambiata della specie raggiunge i suoi esemplari (`_propaga`).
5169. **Il motore** (`portatore_motore`): `_ha_abilita` vale per PG, PNG ed esemplari (abilità, ricariche, scudo speso, «Annulla»), `_ha_scheda` solo per PG e PNG (le statistiche, e le righe condizionate del gesto).
5170. **Ricariche e scudo speso** (`ricarica`, `passiva_spesa`): colonna `creatura_id` (ON DELETE CASCADE), CHECK «esattamente un portatore» come `pg_abilita`, UNIQUE(creatura_id, abilita_id). `ricariche` usa `pg_abilita.COLONNE_ISTANZA`.
5171. **Lo storico d'uso** è già dell'istanza (`uso_abilita.istanza_id`): l'uso di un esemplare si registra sulla sua istanza personale (D81), che nasce al primo uso.
5172. **Gli esemplari che ci sono** (revisione 0098): ognuno riceve le istanze che l'app gli darebbe per le concessioni di abilità della sua specie. La discesa toglie le istanze vincolate alla specie.
5173. **La scheda dell'esemplare** (`famigli.abilita_di`): una riga «specie» per ogni concessione della specie, con l'id dell'istanza che la rappresenta; l'istanza non si ripete. Un'abilità consegnata che l'esemplare ha fatto salire si mostra come sua.
5174. **I test** di D397–D400 sono in `backend/tests/test_d396_d400.py` e `test_engine.py`.

### D401–D405: improvvisare, fondere, vedere, consolidare, la variante (5200–5249)

5200. **L'uso senza istanza** (`uso_abilita`, revisione 0099): `istanza_id` diventa facoltativo; colonne nuove `pg_id`, `npc_id`, `creatura_id` (ON DELETE CASCADE) e `definizione` (JSON). CHECK `improvvisato`: senza istanza c'è la definizione, e viceversa; CHECK `portatore`: senza istanza, esattamente un portatore. Le righe `uso_nodo` restano quelle di ogni uso.
5201. **La definizione** (`improvvisati.Definizione`, `valida`): nome, descrizione, sfere (id distinti del catalogo, almeno una), livello richiesto 1–10, meccanica (`mech_schema`, almeno un effetto), `fonti` (D402) e `visti` (D403). Il costo in Mana viene dalle regole al livello richiesto (`rules.spell_cost`) se la meccanica non ne ha, come la Forgia (`forge.mech_final`); i nomi diventano riferimenti per id (`abilita.mech_da_nomi`). Per l'uso improvvisato nessuna ricarica.
5202. **Il paradigma di un improvvisato** (`uso.paradigma_improvvisato`, sullo stesso `_paradigma` di ogni incantesimo): gli alberi delle sfere date (`alberi_sfere`), il grado richiesto = il livello, l'efficacia = il livello fermato dal tetto dello scarto (D391), il Mana sul grado (D395), i punti del backlash.
5203. **Solo il Master applica un improvvisato** (gesto e scontro: 403 per il giocatore, `improvvisati.puo_applicare`): il livello lo giudica lui (D401). Il giocatore ne vede la stima e l'anteprima. Vedi le domande aperte.
5204. **Nello scontro** (`routers/scontri._improvvisato`): l'azione e l'anteprima accettano `improvvisato` al posto di `abilita` (esattamente uno dei due). L'abilità entra nello stato di chi lancia con la chiave `imp:<n>` (`engine.new_id`), con `improvvisato` vero: `public` e i candidati alle reazioni la saltano, e un'azione con una chiave `imp:` si rifiuta (non si riusa). `portatore_motore.rileggi` la conserva.
5205. **Nel gesto** (`gesto.prepara(…, improvvisato=)`): la chiave è `imp:1`; per il resto il gesto passa dalle stesse funzioni.
5206. **La registrazione** (`uso.registra_improvvisato`): l'uso con portatore, definizione, livello, overcast, backlash; le righe `uso_nodo` e l'uso contato sui nodi del paradigma. «Annulla» lo toglie (`uso.annulla`), la correzione del backlash e dell'overcast vale come per ogni uso (`portatore_uso`).
5207. **L'uso esce** (`_uso_out`) con `improvvisato`, `definizione` e `portatore`; `GET /api/improvvisati/pg/{id}` dà gli usi improvvisati del PG (gli ultimi 50), i suoi grimori, le sfere non archiviate (con `studiata`) e gli incantesimi che conosce.
5208. **La richiesta con l'origine «improvvisato»** (`richieste_abilita.proponi_incantesimo`): rifiutata con il motivo; una già aperta, se eseguita, crea la definizione ma non dà l'istanza.
5209. **La discesa** della 0099 toglie gli usi improvvisati (e le loro righe `uso_nodo`) con un avviso nel log, poi rimette `istanza_id` obbligatorio.
5210. **La bozza della fusione** (`improvvisati.bozza`, `POST /api/improvvisati/bozza`): le fonti devono essere incantesimi che il PG conosce (al più 6). Le sfere sono l'unione nell'ordine delle fonti; gli effetti si accodano fino al massimo dello schema; etichette unite; colpire se una fonte colpisce; il rischio è il più alto; il resto della meccanica viene dalla prima fonte, senza costi, ricarica, rischio, usi e fusione (li ridanno le regole). Il nome unisce i nomi con « + ».
5211. **Il livello proposto** è il più alto fra le fonti, con `livello_da_confermare`: lo conferma o lo fissa il Master. Da soli visti non c'è livello proposto.
5212. **Proporre** (`POST /api/improvvisati/proposta`): la definizione diventa il contenuto di una richiesta di incantesimo (origine «pratica»), con costo e ricarica dalle regole come la Forgia.
5213. **Il visto** è una tabella (`incantesimo_visto`): PG che vede, quando, scontro e uso, chi lancia (`chi`, la chiave del portatore), l'incantesimo del catalogo se c'è, nome, descrizione, meccanica vista, sfere riconosciute.
5214. **Chi vede**: nello scontro tutti i PG combattenti, nel gesto i PG bersaglio; mai chi lancia. Si registra solo se chi lancia esiste per l'osservatore (`visione.grado` del portatore ≥ «esiste», D354); un combattente senza portatore si vede sempre.
5215. **Le sfere riconosciute** sono quelle di cui il PG conosce la skill di conoscenza (`sfera.conoscenza_id`); le altre non si registrano. Imitando, entrano nella bozza solo quelle; una sfera che il PG non conosce, se il Master la aggiunge, vale al grado 0 nel paradigma.
5216. **La meccanica vista** è quella dell'incantesimo senza costi, ricarica, rischio, usi e fusione.
5217. **I visti si leggono** con `GET /api/improvvisati/visti?pg_id=` (gli ultimi 100) e si citano nella bozza (`visti`): solo i propri.
5218. **Gli slot del grimorio** sono `oggetto.slot_incantesimi` (vuoto = nessuno, almeno 1), scritti dall'editor degli oggetti. Il seme (revisione 0099, `semina`, riusata da `classi.assicura_grimorio`) dà 2 slot al «Grimorio Basilare» (per nome o altro nome), solo se vuoto.
5219. **Gli slot sono per copia** (`slot_grimorio`: istanza dell'oggetto, incantesimo, uso da cui viene, data; UNIQUE per copia e incantesimo). Il Dardo arcano del Grimorio Basilare resta il testo dell'oggetto: i 2 slot sono quelli liberi.
5220. **Scrivere** (`POST /api/improvvisati/usi/{id}/consolida` con `modo` «grimorio»): la copia deve essere del PG che ha lanciato, con uno slot libero. La definizione nasce come per una richiesta accettata (stesso nome e stessa idea: quella che c'è; idea diversa: la variante, D405) e il PG la conosce al Grado I, 1%, come la pratica. Un incantesimo che il PG conosce già si rifiuta.
5221. **Con la pratica** (`modo` «pratica»): una richiesta di incantesimo con `uso_id` nel contenuto; il contesto della decisione mostra l'uso.
5222. **Chi consolida**: il proprietario del PG o il Master; un altro giocatore riceve 404.
5223. **Il frontend**: «Improvvisa» fra i comandi dello scontro (solo per un PG) e nel gesto (`ComponiImprovvisato`: sfere, con quelle non studiate segnate «0»; meccanica con l'editor e i suoi modelli; livello richiesto; fusione e visti come bozza); il pulsante del lancio è del Master. Nella scheda, scheda «Abilità», `MagiaImprovvisata`: gli usi da consolidare, i grimori con gli slot, i visti. L'editor degli oggetti scrive gli slot; la decisione mostra il confronto (D405).
5224. **La variante** è una colonna, `abilita.variante_di_id` (FK `abilita`, solo fra incantesimi, mai sé stessa: CHECK `variante_di`).
5225. **Diversa** (`richieste_abilita.diversa`): l'insieme delle sfere o gli effetti della meccanica (JSON ordinato) sono diversi. Livello, descrizione, costi e ricarica non contano.
5226. **Il nome della variante** è «Nome (PG)», poi «Nome (PG) 2» e così via, perché i nomi del catalogo sono unici (D1).
5227. **Il confronto** (`contesto` della richiesta, `confronto`): esito «variante» o «stessa», con nome, sfere, livello e testo della meccanica dell'originale e della proposta. Il catalogo dà `variante_di` {id, nome}.
5228. **I test** sono in `backend/tests/test_d401_d405.py`; `test_incanti`, `test_d356` e `test_d368` aggiornati (stessa idea per D1; letture per colonna sotto la 0099).

### D406–D409: la serata al tavolo — presenti, contenuto di partenza, chiusura dello scontro, racconto (5250–5279)

5250. **I presenti** sono una tabella, `sessione_presenza` (sessione, PG; UNIQUE; CASCADE). Nessuna riga = la sessione non lo dice, e tutto va come prima (tutti i PG, i membri del gruppo). `PUT /api/calendario/sessioni/{n}/presenti` li scrive (lista vuota: si toglie la dichiarazione).
5251. **La sessione nuova parte con i presenti di quella di prima**; `POST /api/campaign/session` con `presenti` li dice lei.
5252. **Il gruppo proposto** (`gruppi.proposti_portatori`, il riposo): i PG presenti più i membri non PG del gruppo, senza i pet di un PG assente. Lo scontro «di tutti» mette in campo i PG presenti; i candidati dello scontro, il tabellone della Forgia e le entità del gesto dicono `presente`.
5253. **Il frontend**: nella finestra della campagna del Master i PG al tavolo si accendono e si spengono con un clic; «Nuova sessione» tiene quelli di prima.
5254. **Le abilità di partenza** (revisione 0100, `semina`, riusata da `classi.assicura_partenza`): una voce del catalogo per nome (riusata se c'è già, dello stesso tipo), meccanica normalizzata: «Attacco Possente» +50% di danno fisico in mischia (scaling per grado); «Colpo Furtivo» con il critico certo se chi colpisce ha lo status Invisibile (trovato dal flag `invisibilita` o dal nome); «Cura Minore» 40–60 HP, miracolo di Luxor. Costi in SP per le skill e in MP per il miracolo, come il canone; ricariche 3, 2, 1 turni.
5255. **La concessione** è non vincolata al grado I, come il Mago (D397). La salita consegna l'abilità a chi ha già la classe (un'istanza al grado I, se non la conosce, e la consegna contata). Nel DB nuovo i PG di esempio con Guerriero o Ladro la ricevono come in un DB migrato.
5256. **La taglia proposta** è una colonna della specie, `creatura.taglia` (Fragile, Normale, Robusta: CHECK `taglia`, vuota = nessuna). La riga d'incontro la prende dalla specie se il Master non la scrive; vuota resta «Normale».
5257. **Il bestiario della Valle**: Topo gigante (1, Fragile), Lupo di prateria (3), Lupo capobranco (5, Robusta), Cinghiale (5, Robusta), Goblin esploratore (4, Fragile), Custode d'ossa (10); tutte Comuni. Ciò che lasciano (pelli, carne, zanna, mappa) sono oggetti del catalogo (impilabili) concessi dalla specie, una copia: l'esemplare nasce con la borsa (D80, `concessioni.acquisita`). Una specie che c'è già non si tocca.
5258. **I test esistenti** contano a parte le abilità di partenza e il bestiario (`ABILITA_PARTENZA`, `BESTIARIO_SEED` in `conftest`).
5259. **Le regole dell'EXP** sono nove righe di `regola` (`exp_pari_livello`, `exp_per_livello`, `exp_minimo`, `exp_massimo`, `exp_inermi_fattore`, `exp_scalino1_livello`/`_fattore`, `exp_scalino2_livello`/`_fattore`); `rules.exp_gain` e `exp_for` le leggono, con i valori del canone come partenza. La Forgia (anteprima, chiusura) le passa.
5260. **Le ricompense date** sono una tabella, `ricompensa`: una riga per l'EXP o per un oggetto dato a un PG (CHECK: o l'una o l'altro), con scontro o incontro, l'esemplare da cui viene, la sessione, l'ora di gioco, chi l'ha data. La Forgia chiusa scrive le sue righe di EXP.
5261. **Chiudere lo scontro con le ricompense**: `GET /api/scontri/{id}/ricompense` (anteprima) e `POST` (dà), solo il Master, a scontro chiuso, una volta (409). Senza scelta contano i nemici caduti (a terra, non usciti); il Master indica i nemici e gli inermi. L'EXP va ai PG che hanno combattuto (o a `pg_ids`), intera o divisa, con il level up come la Forgia.
5262. **Livello e rarità di un nemico** vengono dall'esemplare, dal PNG o dal combattente; la rarità entra nello stato del combattente (`rarita`).
5263. **Lo scontro nato da un incontro della Forgia**: se l'incontro è già chiuso l'EXP non si dà una seconda volta; se è aperto si chiude con lo stesso esito.
5264. **Il bottino**: un oggetto della borsa di un esemplare caduto (`istanza_id`, si sposta) o uno del catalogo (`oggetto_id`, si crea); il PG deve essere al tavolo se la sessione lo dice (422).
5265. **Il frontend**: chiudendo lo scontro il Master trova la finestra «Fine dello scontro» (modo dell'EXP, nemici contati e inermi, il bottino a chi). Gli oggetti del catalogo si danno dall'API; nell'interfaccia solo il bottino delle borse.
5266. **Lo scontro e l'uso sanno la sessione**: `scontri.sessione`, `ora_inizio`, `ora_fine`; `uso_abilita.sessione`, `ora_gioco`. Il racconto legge per sessione, non per finestra di tempo.
5267. **Il racconto** (`app/racconto.py`, `GET /api/calendario/sessioni/{n}/racconto?pg_id=`): presenti, tempo passato (dall'inizio alla sessione dopo), i gesti fuori dagli scontri, gli scontri con l'esito (vittoria: nessun nemico in piedi; sconfitta: nessun alleato in piedi; chiuso; in corso) e chi è caduto o fuggito, il diario, le ricompense.
5268. **Per il giocatore**: i gesti e gli scontri in cui c'è un suo PG, le ricompense dei suoi PG, le pagine del diario sue e del gruppo; un nome che il PG con cui guarda non conosce (grado della visione sotto «esiste») è «qualcuno». Il Master con `pg_id` guarda come quel PG.
5269. **Il frontend**: «Racconto della sessione» nell'area Master e nel diario del giocatore, con la scelta della sessione.
5270. **La discesa** della 0100 toglie `ricompensa` (con un avviso nel log: l'EXP e gli oggetti restano sulle schede) e `sessione_presenza`, le colonne nuove e le regole dell'EXP. Le abilità e le specie seminate restano.
5271. **I test** sono in `backend/tests/test_d406_d409.py`.

### D410–D415: le ottimizzazioni TRIZ — regole, derivate e rarità come dati, il seme JSON, il piano per l'hosting (5300–5359)

5300. **Il quadro della richiesta** (`app/quadro.py`). Le funzioni di `rules.py` e il motore sono pure, senza sessione. Ogni richiesta HTTP `/api/…` legge una volta regole, rarità e derivate dal suo DB, attraverso la memoria del catalogo (`memo.di_catalogo`: una scrittura del catalogo la rinnova). Poi le mette in una variabile di contesto (`contextvars`); il middleware `Quadro` sta in `main.py`. Così non serve passare `db` alle circa 40 chiamate. Fuori da una richiesta (seed, migrazioni, prove dirette) vale il seme. `quadro.con(db)` dà i valori veri a chi ha una sessione.
5301. **Le regole nuove** stanno in `regole.NUMERI_DEL_GIOCO` (chiave → seme, minimo, massimo, nome, descrizione), unito a `REGOLE`. Nell'elenco del Master vengono dopo quelle dell'EXP, e i nomi delle chiavi dicono il sistema (`magia_…`, `miracolo_…`, `morte_…`, `creazione_…`, `livello_…`, `creatura_…`, `taglia_…`, `scala_…`, `difficolta_…`, `bottino_…`, `critico_…`, `colpire_…`, `incantesimo_…`). `MAGIA_DIVISORE`, `EXP` e `CRESCITA_SEED` restano dove erano.
5302. **Le costanti diventano funzioni** che leggono il quadro: `rules.creation()`, `level_up()`, `scala_rarita()`, `rarita_chiavi()`, `rarity_scale()`, `rarities()`, `sizes()`, `difficulty_bands()`, `talent_levels()`, `spell_max_level()`, `sphere_meta_lv()`, `potenza_c()`, `derived_defs()`, `derived_keys()`, `derivate_vocabolario()`; `engine.con_tetto()` al posto di `CON_TETTO`. Sono tolti `CREATION`, `LEVEL`, `RARITA_*`, `RARITY_SCALE`, `RARITIES`, `SIZES`, `DIFFICULTY_BANDS`, `LEVEL_RARITY`, `DROP_MAX_ROLLS`, `SPHERE_META_LV`, `SPELL_MAX_LEVEL`, `POTENZA_C`, `TALENT_LEVELS`, `DERIVED`, `DERIVED_KEYS`, `DERIVATE`, `rules.MAGIA_DIVISORE`, `EXP_SEED`, `models._RARITA`, `abilita.LIVELLO_LANCIO_MAX`. `level` diventa `level_up()`, perché il nome è anche un parametro.
5303. **Un numero intero resta intero** nelle risposte (`rules.clean`): una regola è un `float` nel DB, ma `creation()` e i testi mostrano `20`, non `20.0`. Il critico nel registro dello scontro si scrive «Critico ×2».
5304. *Rivista da D461–D463 (scelte 5550–5569): la durata del turno, le sei tabelle di nomi, i valori del motore, il grado X di partenza, gli usi per ricarica e il testo d'aiuto della Forgia sono dati.* **Restano nel codice** (D410): `TURNO_SECONDI` (45 usi; è il telaio del tempo, e la domanda sul tempo asincrono lo riapre), `NOME_MIN`/`NOME_MAX` e i tetti tecnici (`VOCI_MAX`…), le tabelle di nomi (`POWER_RANKS`, `DROP_KINDS`, `MAGIC_ZONES`, `LEY_LINES`, `METAMAGIC`, `FAVOR_SCALE`), i predefiniti del motore (`DEFAULT_STATS`, i campi delle meccaniche, `basic_attack`), `abilita.*_PREDEFINITO`, `calcolo.USI_PER_RICARICA`. Il testo d'aiuto «⌈L/3⌉ turni; combinazione +50%» della Forgia della magia (frontend) resta scritto: se il Master cambia la regola, il testo non lo dice.
5305. **Il mock** (D411): tolti `frontend/src/api/mock.ts`, `.env.mock`, lo script `dev:mock`, `USE_MOCK` di `client.ts` (la chiamata va sempre al backend), il tipo `ClassDef` usato solo dal mock e le righe dei README. `vite-env.d.ts` resta il solo riferimento ai tipi di Vite.
5306. **Verifica di equivalenza** (una volta, fuori dal repository): il `rules.py` della 6cffa2e caricato accanto al nuovo, sugli stessi ingressi. Sono stati provati 1326 casi di derivate (i 6 PG di esempio, statistiche casuali, modificatori su ogni parametro), la scala del livello e la morte per i livelli 0–129, i costi e i tempi degli incantesimi, le creature per livello, rarità e taglia, 400 incontri casuali (difficoltà, bottino con lo stesso seme casuale, EXP), le zone, `rules_config` e `forge_config`. Nessuna differenza.
5307. **Le prove esistenti cambiate** sono solo quelle che leggevano le costanti tolte: `test_passo8`, `test_passo9`, `test_passo10`, `test_passo11`, `test_d61_d73`, `test_d68`, `test_d80_d82` (anche il CHECK `ck_concessione_rarita`, ora una foreign key), `test_d88_d90` (l'elenco delle regole cresce), `test_d113_b`, `test_visione_percepire` (la formula si legge da `formula_text`).
5310. **La tabella `derivata`**: chiave unica, nome, formato (CHECK sui sette di prima), fonte, ordine, `prima_delle_rigenerazioni` (il posto nella scheda: prima o dopo le rigenerazioni delle risorse, come prima), `solo_flag` (la derivata c'è solo se il portatore ha la statistica con quel flag), `parametri` (JSON), `tetto`, `formula` (JSON), `testo` (la formula da leggere scritta a mano, per le tre che citano l'armatura), `coda_formula`, `coda_spiegazione` (« %», « kg»…), `nota`.
5311. **La grammatica della formula** è chiusa e sta in `app/derivate.py`: numero, `parametro`, `stat`, `somma`, `per`, `giu`, `se`, `se_flag`, `divisore_magico`. Niente `eval`. `valida` rifiuta un nodo sconosciuto, un parametro non dichiarato, più di 12 livelli o più di 200 nodi.
5312. **La formula da leggere e la spiegazione si generano dall'albero**, con i valori di adesso dei parametri: le stesse stringhe di prima, carattere per carattere. Una `nota` può citare `{magia_base}`, `{magia_passo}`, `{magia_minimo}` e `{nucleo}`.
5313. **Il tetto** (D69) è una colonna: la derivata con un tetto lo dichiara anche come parametro `tetto`, che un modificatore cambia come prima.
5314. **Una derivata** si crea o si cambia con l'import JSON (sezione `derivate`, per chiave): l'import non la toglie mai. Una derivata nuova compare in tutte le schede.
5320. **La tabella `rarita`**: chiave unica (`[a-z][a-z0-9_]*`, al più 20), nome, ordine (non unico: due rarità possono stare allo stesso gradino), `arma_base_min`/`arma_base_max`, `molt_creatura`, `fino_al_livello` (vuoto = oltre l'ultimo).
5321. *Rivista da D464 (scelte 5570–5575): le colonne sono `rarita_id`, per id.* **Le otto colonne `rarita`** (`creatura`, `titolo`, `concessione`, `talento`, `pg_talento`, `classe`, `missione`, `missione_ricompensa`) **sono foreign key verso `rarita.chiave`**, non verso l'id. La chiave era già stabile, unica e in tutte le righe, e l'API la usa: passare a un id intero avrebbe cambiato le risposte e una dozzina di rotte. Resta una domanda per l'autore (D3: «entità, non stringhe»).
5322. **La crescita delle specie per rarità** resta una regola (`crescita_<chiave>`, D345). Una rarità nuova senza la sua regola cresce come scritto nel bestiario.
5323. **I nomi di prima** («Non Comune» con la C maiuscola nei testi che li usavano) vengono da `rules._NOMI_DI_PRIMA`. Il nome nuovo si legge dal catalogo.
5324. **La discesa** della 0101 rimette i CHECK delle otto chiavi di prima. Una rarità aggiunta diventa vuota, o «comune» dove la colonna è obbligatoria (`missione`), con un avviso nel log.
5330. **Il file del seme** (`app/seme/catalogo.json`) ha le sezioni dell'import JSON. `regole`, `rarita` e `derivate` sono la fonte: il seed e la 0101 le leggono, e il quadro fuori da una richiesta le usa. Le regole del file devono coincidere con i semi di `regole.REGOLE`, perché nome, minimo e massimo stanno nel codice; un test lo controlla.
5331. **Le voci e le combinazioni fra status del file sono uno specchio del seed del codice**: `python -m scripts.seme_json` le riscrive da un DB nuovo in una cartella temporanea (non apre mai un DB che c'è già). Un test (`catalogo_json.uguali`) fallisce se il file e il seed di oggi divergono.
5332. *Rivista da D467 (scelte 5587–5592): il seed importa le voci dal file, con i loro id.* **Il seed non importa ancora le voci dal file.** L'import crea le voci in un ordine suo (per tipo), quindi gli id cambierebbero, e le prove e i dati di esempio nominano gli id. In più il seed alterna voci del catalogo e dati di esempio (le abilità di partenza dopo i PG, le monete dopo la campagna). Rovesciare la fonte vuol dire o un import che conserva gli id, o prove senza id fissi. Domanda per l'autore.
5333. **L'import e l'export JSON** (D355) portano anche `rarita` e `derivate`, per chiave come le regole: le rarità per prime, perché le voci le indicano. Il formato resta alla versione 1, perché le sezioni nuove sono facoltative.
5334. **Il file intero si importa su un DB seminato senza cambiare nulla**: un test lo controlla.
5340. **Il piano per l'hosting** (D415) è in `docs/migrazione/PIANO_PRIMA_DELL_HOSTING.md`: la revisione base unica e la tabella `portatore`. Nessun codice.
5345. **La revisione 0101** legge il seme dal file dell'app, in sola lettura. È idempotente: una rarità, una derivata o una regola che c'è già non si riscrive. Le otto tabelle si ricostruiscono con `_Ricostruita`, che tiene `sqlite_sequence`.
5350. **La guardia del DB vero** (`config.proteggi_db_vero`). `python -m app.seed` (con o senza `--reset`), `seed.reset()`, `migrations.runner.svuota` e `azzera` si fermano prima di toccare qualsiasi cosa in due casi: se `STATISFY_DB_URL` non è impostato (andrebbero sul DB di default), o se l'URL è un file della cartella `backend` (il DB vero, le copie datate, i ripristini). Da terminale stampano un messaggio chiaro ed escono con il codice 2. Passano solo con il flag esplicito `--anche-il-db-vero`. L'avvio del server e `python -m migrations` non passano di qui: il primo semina solo un DB vuoto, le seconde fanno prima una copia datata. La guardia nasce da un incidente del 04/12 alle 23:59: un `python -m app.seed --reset` lanciato senza `STATISFY_DB_URL` ha svuotato e riseminato `backend/statisfy.db`.
5351. **I test** sono in `backend/tests/test_d410_d415.py` e `backend/tests/test_guardia_db_vero.py`.

### Le prove al tavolo del 5 dicembre: le correzioni e D416–D425 (5360–5399)

5360. **«Morto» è l'esito della morte e 0 HP** (Regole B1). `portatore_motore.morto` guarda tutti e due: chi è stato riportato in vita (la vita sopra 0, l'esito di morte ancora scritto) combatte. Ogni azione o reazione nello scontro cancella l'esito di prima (`_azione_fatta`), e una caduta nuova lo sostituisce (`salva`).
5361. **Le creature descritte a voce hanno i numeri della scala** (Regole B3, B4). `creature_da_righe` prende arma e statistiche dalle regole della scala (`rules.arma_della_scala`, `scala_del_livello`), non da numeri scritti lì. Gli esemplari che entrano in uno scontro (all'inizio, anche quelli scritti a mano, o aggiunti dopo) si rileggono dal nucleo: portano le abilità della loro specie.
5362. **La reazione si vede lanciare** (Regole B5). Una reazione chiama `improvvisati.registra_lancio` come un'azione: chi la vede tiene il suo visto (D403).
5363. **Gli MP a chi non ne ha** (Regole B6). Il Master che dà MP a un combattente con massimo 0 riceve un 422 chiaro. Sopra il massimo il valore si ferma al massimo, e il registro lo dice («chiesti N: il massimo è M»).
5364. **La bozza senza sfere** (Regole B7). Imitare un visto di cui il PG non riconosce nessuna sfera dà una bozza con `avviso`: «scegli almeno una sfera». La validazione dà lo stesso messaggio in italiano.
5365. **L'attacco base e l'uso di un oggetto entrano nel registro degli usi** (Serata B2). È una riga di `uso_abilita` senza istanza, con la definizione `{gesto: "attacco"|"oggetto", nome, oggetto_istanza_id?}` e grado 0: nessuna migrazione, la CHECK dell'uso improvvisato vale già. Così il racconto la legge. Nessun nodo conta un uso. Le letture distinguono un gesto da un improvvisato (`uso.e_improvvisato`).
5366. **Chi cade e poi esce resta sconfitto** (Serata B3). La chiusura (EXP, D408) e il racconto contano sconfitto chi non è in piedi, uscito o no; fuggito è solo chi esce in piedi. La nota sulla scheda del bersaglio di un gesto dice quanto ha ricevuto (Serata B4).
5367. **I messaggi 422 si leggono in italiano** (Serata). `errors.testo` traduce ogni errore di pydantic. I testi dei validatori restano i loro, e per un valore fuori elenco dice quelli ammessi.
5370. **D416: la ricarica dell'idea.** L'improvvisato riceve da `forge.mech_final` la ricarica `rules.spell_cd(L)`. La chiave d'uso è `idea:<sha1>` delle sfere ordinate e degli effetti (`uso.chiave_idea`). Il resto della ricarica si legge dal registro degli usi e dall'orologio di gioco (`uso.ricarica_improvvisata`), e il gesto e lo scontro lo mettono sul combattente. Approssimazione: un `tempo/avanza` che non muove l'orologio non accorcia questa ricarica. *Rivista da D442: la ricarica scorre anche con il tempo vissuto (5443).*
5371. **D417 (revisione 0102).** Il CHECK `livello_lancio` di `abilita` perde il tetto `<= 10`. Le richieste accettano un intero fino a un limite tecnico (10.000), e il controllo vero è `abilita._livello` sulla regola.
5372. **D418: i due flag.** `abilita.costo_dalla_regola` e `ricarica_dalla_regola` (revisione 0102). Si scrivono creando un incantesimo o cambiandone la meccanica (`abilita.alle_regole`). Un valore segue la regola se è quello delle regole di oggi per il suo livello, oppure se la seguiva già ed è il valore che la scheda mostrava prima del cambio: l'editor rimanda ciò che ha letto, e cambiare il livello non trasforma il costo della regola in un costo del Master.
5373. **D418: alla lettura** `abilita.definizioni` (e `mech_letta`, per un oggetto che lancia) ricalcola costo in Mana al lancio e ricarica in turni dove il flag è vero (`mech_alle_regole`). Il valore salvato resta quello scritto. La revisione 0102 e il seed di un DB nuovo (`classi.assicura_regole_magia`, la stessa funzione) mettono i flag confrontando la meccanica con le regole del DB: il Dardo arcano segue la regola.
5374. **D418: ciò che si paga.** La scheda (`pg_abilita.di`) dà `costo_pagato` e `livello_costo` agli incantesimi con un livello e un costo in Mana: il costo sul grado più basso fra le sfere (D395).
5375. **D419: `regola_cambio`** (revisione 0102). `regole.imposta(…, utente_id)` scrive una riga quando il valore cambia; la sessione e l'ora di gioco sono quelle di adesso. `GET /api/regole/storia` (Master, filtro `sessione`) e la sezione `regole` del racconto per il Master la leggono. La rotta del Master, la crescita del bestiario e l'import JSON passano chi cambia. Il seme delle regole non lascia traccia. Non è catalogo (non viaggia nell'import).
5376. **D420.** `crescita_<rarità>` di una rarità del catalogo che l'elenco del codice non ha si definisce al volo (`regole._definizione` con `db`): minimo 0,01, massimo 100. Il valore di partenza è 1 (`CRESCITA_NUOVA`): la specie cresce come scritta, finché il Master non dice altro. `tutte`, `tutte_crescite` e le due rotte la vedono.
5377. **D421.** Il motore scrive nel registro del backlash `danno_applicato` (la vita tolta, «a terra» compreso). Alla correzione (`uso._allinea_esito`, anche quando cambia l'overcast) la vita di chi ha lanciato si restituisce fino al massimo, o si toglie, passando dal nucleo del portatore. Il registro tiene `correzione` {vita, lancio, da_fare}. Un uso registrato prima di D421 non dice la vita tolta: vale il danno della fascia, se era avvenuto (l'«a terra» non si sa).
5378. **D422.** Se il motore rifiuta la stima o l'anteprima, si riprova su una copia dello stato in cui chi agisce ha risorse piene, nessuna ricarica e nessun uso contato (`gesto._senza_costi`). Se così passa, la risposta porta `avviso` con il motivo del rifiuto. Il backlash della stima è `uso._backlash_senza_tiro_di`, mostrato con `backlash_out` e `testo_effetto`.
5379. **D423.** Il racconto (`_Vista.al_tavolo`) usa la presenza della sessione (D406). Mostra a un giocatore i gesti di chi non è un PG assente e gli scontri senza PG o con un PG presente. Il nome dell'abilità passa dal campo «abilita» della visione: con il seme (nulla) si legge «un'abilità». I gesti visti così hanno `presente: true` ed esito vuoto.
5380. **D424.** `POST /characters/{id}/level-up`: un giocatore con meno di `rules.EXP_PER_LIVELLO` (100, la scala dell'EXP di Progressione §2, non un numero di regola) riceve 403. Le regole del level up (`GET /api/rules`) dicono `exp_per_level`, e la pagina Level up spegne il pulsante. L'EXP dopo il level up resta a 0 come prima (domanda Q1).
5381. **D425.** `POST /scontri/{sid}/combattenti/{cid}` con `hp` ≤ 0 e senza `vivo` fa passare il combattente da `engine.check_death` e `drain`, come un colpo. Con `vivo` esplicito vale ciò che dice il Master.
5382. **La risposta di `PUT /api/regole/{chiave}`** è `{regola}` (D419). Il frontend (pannello «Regole del tavolo») aggiorna solo quella riga.
5390. **I test** sono in `backend/tests/test_prove_05_12.py`. Aggiornati: `test_api` e `test_corner_cases` (il level up del giocatore), `test_passo6c2`, `test_d88_d90` e `test_dadi_del_tavolo` (la risposta di PUT regole), `test_d401_d405` (la ricarica dell'idea fra un lancio e l'altro), `test_d406_d409` (il racconto di chi era al tavolo).

### La creazione semplice delle voci del catalogo: D426–D427 (5400–5419)

5400. **`POST /api/catalogo/voci`** (`app/routers/voci.py`, solo Master) = {tipo, nome, …}. `TIPI` è una tabella: per ogni tipo il corpo e la rotta di sempre (`AbilitaIn` e `abilita.crea`, `CreaturaIn` e `crea_creatura`…), la sezione della risposta dove sta la voce, il tipo di voce per i riferimenti. La rotta valida il corpo con il modello della rotta del tipo (`errors.validate`, i 422 in italiano) e chiama la stessa funzione: le regole, i controlli e la conferma sono quelli di sempre. Nessun codice per tipo oltre alla tabella, salvo l'oggetto (5403) e le due voci con una chiave (5412).
5401. **I nomi alla soglia** (`app/riferimenti.py`). `CAMPI` dice quale tipo di voce indica un campo (`oggetto_id` = abilità, status o oggetto; `statistica_id`; `sfere`; `parent_id` = il tipo stesso…). `risolvi_corpo` percorre il corpo a ogni profondità (concessioni, requisiti, modificatori dei bonus, l'uso di un oggetto) e traduce un testo in id con il nome o un altro nome (`catalogo.norm`), preferendo le voci non archiviate. Un intero passa com'è. Nessuna voce: 422 con fino a cinque voci simili (per il testo e per le sue parole). Più voci (lo stesso nome in due tipi o in due sottotipi delle abilità): 422 che le elenca con tipo e id. La meccanica (`mech`) non passa di qui: ha il suo traduttore (`abilita.mech_da_nomi`).
5402. **La risposta** è {tipo, id, voce, note}: la voce presa dalla sezione che la rotta del tipo rimanda (per id). Per una rarità e una derivata `id` è la chiave.
5403. **L'oggetto in un gesto.** Con `statistiche`, `concessioni`, `bonus` o `uso` nel corpo, la definizione e `comportamenti` vanno nella stessa transazione: si conferma solo alla fine, e se ciò che fa non va (un'abilità d'uso che non c'è, una statistica a 0) non nasce nemmeno la definizione.
5404. *Rivista da D466: `chiede` è vuoto (lo status nasce neutro, il dio senza dominio).* **`GET /api/catalogo/voci/tipi`** dice per ogni tipo i campi obbligatori, i facoltativi e quelli che accettano un nome, letti dagli schemi dei modelli. `chiede` aggiunge ciò che il servizio vuole anche se il modello lo dice facoltativo: la polarità di uno status, il dominio di un dio (D158).
5405. Le rotte di sempre non cambiano: id soltanto, la sezione intera nella risposta. Il frontend le usa come prima.
5410. **`app/derivabili.py`, scritto oppure dalla regola.** `completa(scritti, regole)` = {valori, dalla_regola}: per ogni campo il valore scritto, oppure (None o testo vuoto) quello della funzione della regola, chiamata solo allora. È il solo meccanismo: lo usano l'incantesimo (5411), la specie (5413), la rarità e la derivata (5412).
5411. *Rivista da D465 (scelte 5576–5578): vale da ogni via.* **L'incantesimo alla nascita** (`abilita.regole_alla_nascita`). Sulla via unica, prima di `abilita.crea`, un incantesimo con un livello di lancio e una meccanica che non porta un costo in Mana al lancio (risorsa «MP» o il suo riferimento; vuota vale «MP») o non porta `cooldown` riceve `spell_cost`/`spell_cd` del suo livello. `alle_regole` (D418) li riconosce come valori della regola e mette i flag: la lettura li ricalcola quando la regola cambia. Un costo o una ricarica scritti, anche 0, restano del Master. Senza meccanica non si completa nulla (una meccanica vuole almeno un effetto). Le altre vie di creazione non passano di qui (domanda all'autore: estenderlo anche a loro).
5412. **Rarità e derivata** (`rarita.crea`, `derivate.crea`): la chiave dal nome (`rarita.chiave_da_nome`: minuscole senza accenti, cifre e _, 20 caratteri per una rarità e 40 per una derivata), l'ordine di una rarità dopo l'ultimo. Una chiave che c'è già è un 422: per cambiare una voce c'è l'import (D355). La risposta della rarità porta `crescita` (D420).
5413. **La scala della specie** (`creature.scala`, nelle definizioni del bestiario): {livello, rarita, taglia, vita, danno, arma, dalla_regola}. I valori sono quelli che `portatore_motore.creature_da_righe` dà oggi a un esemplare senza numeri nella riga: livello 0, la prima rarità della scala e taglia «Normale» per ciò che la specie non scrive. Solo lettura.
5414. **`regola` nelle definizioni delle abilità**: {costo, ricarica} delle regole della magia per un incantesimo con un livello; None altrimenti. L'editor lo mostra accanto ai flag di D418 (pagina Abilità), il Bestiario mostra la scala (`testoScala`).
5415. Nessuna revisione: lo schema e il seme non cambiano.
5419. **I test** sono in `backend/tests/test_creazione_semplice.py` e `frontend/tests/d427.test.ts`.

### Le risposte del 5 dicembre: D428–D445 (5420–5459)

5420. **Il grado ereditato** (`app/pg_abilita.py`): `antenati_padroneggiati` risale la catena dei parent; `grado_ereditato` è il grado più alto fra gli antenati padroneggiati (i gradi fusi contano come la loro somma); `grado_agito_nodo` = il proprio grado se il nodo è padroneggiato e un antenato lo è (somma), altrimenti il massimo fra il proprio e l'ereditato. I fratelli non entrano.
5421. **Il paradigma** (`app/uso.py`, `_nodo`) porta `grado_agito`; il grado di un albero è il massimo dei `grado_agito`. Il frontend (`ParadigmNode.grado_agito`) lo legge allo stesso modo.
5422. **D89 con il grado ereditato**: `stato_progresso` usa il grado agito nello scambio fra ramo e antenato. Domanda all'autore: se l'ereditarietà debba amplificare il progresso dei rami (oggi sì, come al grado che usa).
5423. **`nodo_della_specializzazione(db, part)`**: le istanze personali dell'abilità della particolarità il cui parent è l'istanza che si chiudeva o un suo percorso, solo se l'abilità matura progresso e nessuna concessione o particolarità le tiene. `rimuovi_particolarita` le raccoglie prima, toglie la particolarità, poi `rimuovi(con_rami=True)` e `_fonte_finita`.
5424. **La regola `exp_fuggiti_fattore`** (`app/regole.py`, sezione EXP): `rules.exp_gain(..., fuggito=True)` moltiplica per il fattore; `exp_for` scrive «(fuggito)».
5425. **Chi è fuggito** (`app/ricompense.py`, `_fuggito`): un combattente con `fuggito` nello stato dello scontro; il Master può passare `fuggito` nella richiesta. `_contati` conta i fuggiti con il fattore.
5426. **L'avanzo** (`rules.avanzo_al_livello`) = avanzo / f(L) × f(L+1), con f il fattore dello scalino (`rules.fattore_scalino`); `gain_exp` ripete finché l'EXP supera 100. Al level up (`ricompense.dai_exp`, `routers/characters.py`) `risorse.piene(c)` mette `attuale` a None = piena al massimo nuovo. I pet non passano di qui (domanda all'autore). *Rivista da D452: anche i famigli (5503).*
5427. **L'arma della regola** (`app/portatore_motore.py`): `creature_da_righe` segna `arma_regola` = {livello, rarita, taglia} quando la riga non scrive il danno; `_arma_su` (in `rileggi`) la ricalcola con le regole di adesso (`arma_della_regola`).
5428. **Il bersaglio `tempo_lancio`** del modificatore (`calcolo.TEMPO_LANCIO`, `modificatori.py`, `models.py`): nessuna colonna di bersaglio; i vincoli della tabella si riscrivono (revisione 0103).
5429. **La canalizzazione del lancio** (`app/engine.py`, `_cast`): se lo scontro è `strutturato` (lo mettono `start` e `pull`), il gesto non è una reazione e `tempo_di_lancio` > 1, il motore mette in attesa {tipo: canalizzazione, lancio: True, turni: tl−1, tempo_lancio} e scrive «comincia a lanciare». A ogni `start_turn` i turni scendono e l'azione principale è spesa; `end_turn_of` risolve a 0 (`completa_lancio`). `lanci_in_corso` li elenca.
5430. **Interrompere**: `POST /api/scontri/{sid}/combattenti/{cid}` con `interrompi: true` chiama `interrompi_lancio`; 409 se non c'è un lancio in corso. L'interruzione non applica «Concentrazione spezzata» (domanda all'autore). *Rivista da D454: nessuno status, il Mana speso è perso (5505).*
5431. Le reazioni non canalizzano (domanda all'autore: tempo di lancio anche sulle reazioni).
5432. **I destinatari** (`ricompense.destinatari`) = presenti ∪ partecipanti allo scontro; `_bottino` accetta i partecipanti e rifiuta gli altri con «non è al tavolo in questa sessione né ha combattuto».
5433. **Il Mana della scala** (`risorse.massimo_della_scala`): le statistiche implicite (valore di creazione + (L−1) × aumento automatico), la formula della derivata, × il moltiplicatore della rarità. `della_scala` lo dà a PNG ed esemplari; `dell_esemplare` lo aggiunge quando la riga manca o non ha né massimo né attuale.
5434. **Il tetto sul danno fisso** (`engine.amount`, «fissa»): con un fattore di scarto < 1 il danno è `max(1, min × sf)`. `uso_di` tiene `scarto_fattore`.
5435. **Il flag `frazionamento`** (`USO.FLAG_FRAZIONAMENTO`, catalogo): una fonte lo concede come le altre capacità; `_capacita_su` lo mette sul combattente.
5436. **`grado_lancio`** su azione, anteprima, reazione e gesto: con il flag si lancia al grado scelto (fino al proprio; uno più alto si ignora); senza, un 422 dice «frazionarlo». Il frontend mostra la scelta del grado nel pannello dell'azione quando l'attore ha `frazionamento`.
5437. **`PATCH /api/abilita/usi/{uid}` con `livello_lancio`** (solo improvvisati): `uso.correggi_livello` riscrive livello e pezzi (scarto = livello − grado, peso dalla regola), overcast, poi `backlash_ricalcola`, `_allinea_fascia`, `_allinea_esito`. Il costo in Mana non si riaggiusta (domanda all'autore). *Rivista da D451: si ricalcola (5500–5502).*
5438. **Il flag `reazione_improvvisata`**: con il flag il motore propone «Improvvisa» fra le reazioni.
5439. **Il visto** (`app/improvvisati.py`): `_mech_vista` toglie i riferimenti alle sfere che l'osservatore non conosce (anche la chiave del tipo di danno); `registra_lancio` salta chi è a terra (non vivo o HP ≤ 0).
5440. **Il pet a terra** (`portatore_motore._e_pet`): `salva` non segna morto un pet che cade.
5441. **`bersagli_vita`**: `routers/scontri._registra` scrive nel registro del backlash, per ogni bersaglio, la vita prima del gesto e il delta ({portatore, nome, vita}).
5442. **`_allinea_bersagli`**: la correzione riscala il delta di ciascun bersaglio sul rapporto fra lancio corretto e lancio di prima, attraverso il nucleo (`carica`/`salva`), e riscrive `bersagli_vita`: una seconda correzione parte dai numeri nuovi. `correzione.bersagli` lo dice; `da_fare` resta per ciò che non si rifà da solo (gli status).
5443. **Il vissuto** (`uso.VISSUTO`, `passa_idee`): `tempo._ricariche` aggiunge a ogni improvvisato il tempo vissuto; `_passato` = max(orologio, vissuto) (domanda all'autore: somma o massimo). *Confermata da D454: il massimo.*
5444. **La regola `intensita_partenza`** (`modificatori._da_abilita`): una riga senza valore e senza intensità della concessione prende la regola e lo segna (`origine.intensita_dalla_regola`); con 0 resta muta. *Completata da D453: anche comportamenti e statistica modificata (5504).*
5445. **`sessione_tavolo.presenza_dichiarata`** (revisione 0103): `presenza` dà None se non dichiarata, altrimenti la lista (anche vuota). `PUT /api/calendario/sessioni/{numero}/presenti` con `pg_ids: null` torna a «tutti», con `[]` dice «nessuno».
5446. **`sessioni.entra`**: la creazione di un PG con una sessione aperta e la presenza dichiarata lo aggiunge.
5447. **La revisione 0103**: i vincoli di `modificatore`, la colonna e il suo seme, le due regole. Indietro: si perdono le righe `tempo_lancio` e la colonna.
5459. **I test** sono in `backend/tests/test_risposte_05_12.py` e `frontend/tests/d433.test.ts`.

### Le risposte del 5 dicembre, blocco 2: D446–D450 (5460–5499)

5460. **Le parti** (`improvvisati._parti`): `sfere`, `livello`, `rischio`, `colpire`, `azione` (azione e momento),
  `durata`, per ogni gruppo di effetti `effetto:<op>` e `bersaglio:<op>` (gli effetti si raggruppano per l'operazione
  dell'azione; il secondo dello stesso tipo in una fonte è `<op>#1`), `etichette`, `interazioni`, `rider`. Ogni parte ha
  le sue opzioni [{valore, testo}]: `valore` è l'indice della fonte, oppure «tutte» dove la parte si unisce. Una parte
  che nessuna fonte ha non compare (il livello senza fonti conosciute: lo fissa il Master).
5461. **«Tutte»** (l'unione di D402) è il valore di partenza delle sfere, degli effetti dello stesso tipo, delle
  etichette, delle interazioni e delle aggiunte: è il più favorevole. Il bersaglio scelto per un gruppo vale per tutti
  gli effetti del gruppo. Al più `MECH.MAX_EFFECTS` gruppi; interazioni e aggiunte al più 6, etichette 12.
5462. **Il più favorevole** è un ordine scritto nel codice (domanda all'autore): l'azione che costa meno (libera, bonus,
  principale, reazione), colpire «colpisce sempre», la durata più lunga (istantaneo < turni o canalizzato < mantenuto,
  poi i turni), il bersaglio più ampio (forma singolo < catena < casuale < area < tutti, poi quanti, il raggio, la
  portata). Livello e rischio: il più alto.
5463. **Le scelte** (`bozza(…, scelte)`, `POST /api/improvvisati/bozza` con `scelte`): {parte: valore}. Una parte che non
  c'è, o un valore che non è fra le opzioni (anche «tutte» dove non si unisce), è un 422. Le parti non scelte prendono
  il valore di partenza. La risposta dice `sorgenti`, `parti` (con `default` e `scelta`), `scelte` e `fonti_massime`.
5464. Ciò che la definizione non prende dalle parti (costi, ricarica, usi, fusione) non passa, come prima: si rifanno
  dal livello.
5465. **Le fonti massime** (`improvvisati.fonti_massime`): la regola `fusione_fonti_base` (2, revisione 0104), oppure
  il flag `fusione_ampia` (catalogo, su un'abilità): con un numero come valore, quel numero; senza valore, nessun limite
  oltre il tetto tecnico (20, `FONTI_TECNICHE`, la lunghezza della richiesta). Con più abilità vale la più ampia. Il
  valore del flag oggi si scrive solo dall'import JSON (l'editor delle abilità scrive i flag senza valore).
5466. **L'interfaccia** (`ComponiImprovvisato`): dopo «Crea la bozza» una tendina per parte, con il valore di partenza
  segnato; cambiare una parte rifà la bozza dal server (le modifiche scritte a mano sotto si perdono, e lo dice).
5469. I test sono in `backend/tests/test_blocco2_05_12.py`; `test_d401_d405` resta valido (due effetti di danno uniti).
5470. **La richiesta del grimorio** è una richiesta `incantesimo` con `oggetto_istanza_id` (la copia). Le sfere possono
  mancare (le parole sole: `descrizione`); senza la copia ne serve almeno una (`ContenutoIncantesimo._sfere`). Il nome
  è facoltativo: senza, «Incantesimo di <PG>».
5471. **Lo slot è tenuto** mentre si decide: proponendo, la copia deve avere uno slot libero contando le richieste in
  attesa su di lei (`in_attesa_sul_grimorio`); eseguendo, contando solo gli slot scritti. `grimori_di` dà `in_attesa` e
  `liberi` senza gli slot tenuti.
5472. **Eseguendo** (`_controlla_grimorio(…, completa=True)`): servono sfere, livello e una meccanica con un effetto
  (422 «il grimorio chiede la definizione»: si accetta «con modifiche»). Costo e ricarica che il Master non scrive
  vengono dalla regola (`abilita.regole_alla_nascita`, D427), sulla meccanica com'è scritta. Poi l'incantesimo nasce
  (o vale quello che c'è, D1; o la variante, D405), il PG lo conosce al Grado I, 1%, e nasce la riga `slot_grimorio`
  (con l'uso, se viene da un improvvisato). Il risultato dice `grimorio`.
5473. **Consolidare nel grimorio** (`improvvisati.scrivi`) manda la richiesta con la definizione dell'uso e la voce
  della Forgia (origine «grimorio», come la pratica): `POST /api/improvvisati/usi/{id}/consolida` risponde sempre
  `{richiesta}`. Le parole sole: `POST /api/improvvisati/grimorio`.
5474. **La rarità degli oggetti** è una colonna, `oggetto.rarita` (foreign key `rarita.chiave`, come titoli e talenti;
  revisione 0104), scritta dall'editor degli oggetti. Il seme (`semina`, riusata da `classi.assicura_grimorio`) dà al
  «Grimorio Basilare» la rarità `epico`, se non ne ha una: la rarità alta che ho scelto (domanda all'autore). Il
  programma oggi non la legge (valore e danno dalla rarità sono un'altra risposta del 05/12).
5475. **Il Master contestualizza** nella decisione (`DecisioneBox`, `ModuloAbilita` dell'incantesimo): con il grimorio
  sceglie anche le sfere (il contesto dà `grimorio` e `sfere`) e il livello; le parole del giocatore sono una riga del
  contesto.
5479. I test sono in `backend/tests/test_blocco2_05_12.py`, `test_d401_d405` (aggiornato: lo slot passa dalla richiesta)
  e `frontend/tests/d446.test.ts`.
5480. **La proposta** è il campo `proposta` della richiesta `specializzazione`. Il giocatore (per un suo PG) la manda con
  le sole parole: con `abilita_id` o `nuova` è un 422 (l'abilità la sceglie o la crea il Master).
5481. **Una richiesta già aperta** per l'istanza (quella nata da sola al X) riceve la proposta: il contenuto prende
  `proposta`, un messaggio la ripete, e la rotta risponde con quella richiesta. Altrimenti ne nasce una con il giocatore
  come autore.
5482. `opzioni` dice `specializzazione.puo` anche al giocatore (al X, ciclo non chiuso) e `proposta` (ciò che ha già
  scritto). Il contesto mostra «La proposta del giocatore». Accettando con modifiche la proposta resta nel contenuto.
5483. **La scheda** (`AbilitaPersonaggio`): «Proponi la tua specializzazione» su una voce con `chiudi_id` (un percorso
  al X senza specializzazione); `ProponiAbilita` con il tipo «specializzazione».
5484. I test sono in `backend/tests/test_blocco2_05_12.py`; aggiornati `test_passo7d` e `test_d112_b`.
5485. **La lettura** (`app/backlash.py`, `fasce`): per ogni fascia di `regole_di` {chiave, status_id, status (il nome),
  soglia, soglia_regola, effetto, scritto}. `scritto` falso = il flag dello status non ha valore e vale il neutro
  (`rules.FASCIA_SENZA_EFFETTO`).
5486. **La scrittura** (`imposta_fasce`): prima controlla tutte le fasce chieste (con le soglie che non cambiano,
  l'ordine di `rules.BACKLASH_FASCE`, i limiti della regola), poi scrive. L'effetto si completa con quello di adesso
  (si può mandare solo `lancio`) e si salva intero nel flag (`catalogo.imposta_flag`), sempre come numeri e un booleano.
  Le soglie passano da `regole.imposta` con chi le cambia (D419). Una fascia senza status (nessuno status ha il suo
  flag) ha solo la soglia: cambiarne l'effetto è un 422 che lo dice.
5487. **Le rotte** (`app/routers/progresso.py`, accanto a `/api/regole`): `GET` e `PUT /api/backlash/fasce`, solo il
  Master (403). Il corpo è chiuso (`extra="forbid"`), l'effetto un dizionario che controlla il servizio, così i
  messaggi sono in italiano.
5488. **Il frontend**: `FasceBacklashWin` (`components/FasceBacklash.tsx`) nell'area Master sotto «Regole del tavolo»;
  salva solo le fasce cambiate. `lib/fasce.ts` (`sogliaFuoriOrdine`) ripete il controllo dell'ordine per spegnere
  «Salva».
5489. I test sono in `backend/tests/test_blocco2_fasce_racconto.py` e `frontend/tests/d449.test.ts`.
5490. **Le cadute** sono una lista nello stato dello scontro, `cadute` (`engine.segna_caduta`, al più 500): {r, ev
  «a_terra» o «rialzato», chi, da}. La scrivono `check_death` (da = chi colpisce, vuoto se non si sa o se è chi cade:
  il backlash, il Master che porta la vita a 0 con D425), la cura che rialza (D399, da = chi cura) e la resurrezione.
  Nessuna colonna: lo stato è JSON. Il registro del motore è testo che si accorcia e lo storico del combattente lo
  leggono le condizioni: per questo una lista a sé, che legge solo il racconto. Gli scontri giocati prima non l'hanno:
  il racconto non dice le loro cadute.
5491. **Il racconto** (`racconto._cadute`): le cadute degli scontri della sessione che chi legge vede (`_scontri`), con i
  nomi della visione; un id che non è più fra i combattenti è «qualcuno».
5492. **Improvvisati e backlash** (`racconto._usi_magici`): gli usi della sessione (anche negli scontri) che sono
  improvvisati (`uso.e_improvvisato`) o hanno un backlash avvenuto con una fascia (`uso_abilita.backlash`: `avvenuto` e
  `fascia_chiave`). Il nome della fascia è il nome del suo status. Chi legge li vede come i gesti: i suoi PG per intero
  (livello, gravità, tiro); quelli fuori dagli scontri fatti al tavolo mentre un suo PG c'era, di chi non è un PG
  assente; quelli negli scontri che vede. L'abilità altrui passa dalla visione.
5493. **Il diario** (`racconto._diario`, `_sessione_della_data`): una pagina con `ora_gioco` va alla sessione la cui
  finestra (`sessioni.finestra`) la contiene, la più recente se due si sovrappongono; altrimenti (o senza data) alla
  sessione in cui è stata scritta (`session`). La pagina porta `scritta_nella_sessione` se le due sono diverse. Una
  pagina nuova senza data esplicita prende l'ora di adesso (D389), quindi cade di solito nella sessione in corso.
5494. **Il frontend** (`RaccontoSessione.tsx`): tre sezioni nuove (Cadute e rialzi, Incantesimi improvvisati, Backlash)
  e la nota «scritta nella sessione N» sul diario.
5495. I test di D450 sono in `backend/tests/test_blocco2_fasce_racconto.py`.
5499. **La revisione 0104**: la colonna `oggetto.rarita`, il suo seme, la regola `fusione_fonti_base`. Indietro: si perde
  la rarità degli oggetti (il registro dice quanti); la regola resta. `app/seme/catalogo.json` rigenerato.

### Le risposte del 5 dicembre, blocco 3 — il motore: D451–D454 (5500–5519)

5500. **D451: `uso._allinea_mana`**, chiamata da `correggi_livello` quando il livello cambia. Per ogni costo al lancio
  della meccanica dell'improvvisato (non stack né cariche): se il valore scritto è `rules.spell_cost(livello di prima,
  combinato)` — come lo scrive `improvvisati.valida` (T1 del 05/12) — diventa quello del livello nuovo; altrimenti
  resta (D418). Il grado è quello dei pezzi del backlash registrati (`_grado_del_costo`; senza, il grado dell'uso).
5501. **Il pagato** prima e dopo è `costo_sul_grado(scritto, fattore_del_costo(L, livello_del_costo(L, [grado])))`
  (D395). I modificatori del costo che valevano al lancio (una passiva che lo riduce, uno status) non si rileggono: la
  differenza è fra le due formule. La differenza passa dal nucleo del portatore (`carica` → `engine.risorsa_di` →
  `salva`), fino al massimo e non sotto 0, come la vita di D421.
5502. **La traccia** sta nella definizione dell'uso, `mana_corretto` = [{risorsa, pagato_prima, pagato_ora, cambio}]
  (cambio + = tolto, − = restituito): l'uso non ha una colonna per i costi, e la definizione è già ciò che il Master
  corregge (livello, meccanica). Nessuna revisione.
5503. **D452: `famigli.dai_exp`** usava già `rules.gain_exp` (l'avanzo di D431); ora, se l'esemplare sale, chiama
  `risorse.piene(e)`, la stessa funzione del level up di un PG. La rettifica del Master (`PATCH`, livello scritto a
  mano) resta una correzione: non riempie le risorse, come per un PG.
5504. **D453**: `uso.per_motore` dà ai comportamenti di una passiva senza intensità la regola `intensita_partenza`
  (prima 0); `modificatori._statistica_modificata` lo stesso (prima 0). Le righe dei modificatori l'avevano già (5444).
  Una concessione con un'intensità scritta (anche 0) o lo status che concede con il suo valore restano come sono.
5505. **D454**: nessun codice. Il Mana si paga in `engine.pay` prima di `_cast`; `interrompi_lancio` segna la
  canalizzazione annullata e non restituisce nulla, senza status; `_cast` non canalizza una reazione (5431); `uso._passato`
  è già il massimo (5443). Le prove lo fissano.
5519. I test sono in `backend/tests/test_blocco3_motore.py`.
### Le risposte del 5 dicembre, blocco 3 — gli oggetti: D455–D460 (5520–5549)

5520. **I bonus della dotazione** (revisione 0105, `BONUS`): una passiva con il nome dell'oggetto (descrizione «Bonus
  di «X».») con i suoi modificatori, e una concessione dell'oggetto, vincolata, `vale_se` «indossato» — la forma che
  `concessioni.aggiungi_bonus` scrive (D82, D172). Una passiva con quel nome che c'è già non si riscrive.
5521. **I bersagli**: Difesa +5 e Difesa Magica +5 sono `somma` sul parametro `armatura` delle derivate `difesa` e
  `difesaMag`; Blocco +20% è `somma` sul parametro `scudo` di `blocco` (D412); Evasione +10% e Critico +5% sono
  `somma` sulle derivate `evasione` e `critico` (punti percentuali); +10% Mana è `aumenta` 10 sul massimo della risorsa
  MP (`risorsa_max`).
5522. **Non espressi**: il recupero di una risorsa non è un bersaglio dei modificatori («+3 Regen Mana»); un
  modificatore non ha una condizione sul bersaglio («+10% vs non-morti»); «Focus divino» non dice un numero.
5523. La passiva vale solo mentre l'oggetto è indossato: nella borsa (dove nasce la dotazione, D170) non dà nulla.
5524. I test di D455 sono in `backend/tests/test_blocco3_oggetti.py`.
5525. **Il danno base** (`oggetto.danno_base`, FLOAT, vuoto o ≥ 0, `ck_oggetto_danno_base`): `POST/PATCH
  /api/oggetti` lo accettano (`danno_base`, null = dalla rarità). **«Colpo d'arma»**: attiva, meccanica `attacco` con
  un effetto di danno fisico, formula «arma», molt. fisico, portata mischia, colpire con il tiro, nessun costo. È l'uso
  (`uso_vale_se` «indossato») delle quattro armi delle classi; un uso già scritto non si tocca.
5526. **Il motore** (`engine.amount`, formula «arma»): legge `ab["arma"]` prima dell'arma della fonte. `oggetti.
  usi_per_motore` mette `arma` [min, max] sull'uso che è un attacco (`_arma_dell_uso`: il tipo della meccanica è
  `attacco`); `oggetti.arma_pronta(usi)` è l'arma del primo uso che ne ha una, e `portatore_motore` (carica, e
  `_arma_su` per la scheda) la usa al posto dell'arma della regola.
5527. **Scritto, oppure dalla rarità** (`oggetti.derivati`, `derivabili.completa`): `valore` = `oggetto.valore` o
  `rules.valore_della_rarita`; `arma` = [danno_base, danno_base] o `rules.arma_della_rarita` ([arma_base_min,
  arma_base_max], max vuoto = min). La definizione dice `danno_base`, `effettivi` {valore, arma} e `dalla_regola` (i
  campi che vengono dalla rarità e che la rarità dice).
5528. **Il valore della rarità** (`rarita.valore_oggetto`, FLOAT, vuoto o ≥ 0, `ck_rarita_valore_oggetto`): una colonna
  della rarità, facoltativa in `PUT /api/voci/rarita` e nel quadro; vuota nel seme.
5529. **Il frontend** (`pages/catalogo/Oggetti.tsx`): il campo «Danno base (arma)» e il valore con il segnaposto «dalla
  rarità: …» (`lib/oggetti.ts`, `dallaRarita`); il valore non è più «non ancora usato». Test: `frontend/tests/d456.test.ts`.
5530. **I parametri della concessione di oggetti**: `quantita` (vuota = 1), `quantita_max` (≥ `quantita`: un numero a
  caso fra i due), `probabilita` (0 < p ≤ 100, vuota = sempre). `concessioni.quantita_della_consegna`; il caso è
  `concessioni.CASO` (un `random.Random` del modulo, che i test fissano). Il testo della concessione dice «× a–b» e
  «probabilità N%».
5531. **Il kit comune** (revisione 0105, `KIT`): concessioni di oggetti di Guerriero, Mago, Ladro e Chierico: Corona 20,
  Borsa da cintura, Borraccia, Razione 2, Vestiti di Valeria, Frecce 20. Nascono gli oggetti che mancano (Borsa da
  cintura, Borraccia, Vestiti di Valeria in «Equipaggiamento»; Razione in «Cibo e bevande» e Frecce in «Munizioni»,
  impilabili). **Le 20 frecce sono provvisorie.** Una concessione dello stesso oggetto che la classe ha già non si
  aggiunge.
5532. **I drop** (`DROP`): Goblin esploratore Corona 2–6 e Frecce 1–5; Topo gigante «Dente di topo» (nuovo, in
  «Componenti di creature», impilabile) al 10%. **Frecce e 10% sono provvisori.**
5533. Un drop non uscito segna la concessione come consegnata (`consegne`) senza oggetti: il tiro non si ripete.
5534. I test di D458 e D459 sono in `backend/tests/test_blocco3_oggetti.py` (il caso fissato con `monkeypatch`).
5535. **La revisione 0105**: le colonne `oggetto.danno_base` e `rarita.valore_oggetto`; il seme (`semina`) è anche il
  seme dei DB nuovi (`classi.assicura_dotazione`, l'ultimo passo di `seed`), idempotente. Indietro: si perdono le due
  colonne (il registro dice quanti danni base); il seme resta. `app/seme/catalogo.json` (con `valore_oggetto` nelle
  rarità) e `SCHEMA_TABELLE.md` rigenerati.
5536. Il seme dei DB nuovi è lo stesso della migrazione: sui DB vuoti la revisione semina prima di `seed`, quindi gli id
  delle voci nate dopo slittano; i test che contano le voci (abilità, concessioni, oggetti della nascita) lo dicono
  (`conftest.ABILITA_OGGETTI`, `conftest.KIT_COMUNE`).
5540. **Domande all'autore** (D460): dove nasce la dotazione (punto 9, invariato); il valore di un oggetto per rarità;
  quante frecce nel kit e nei drop del goblin, quanto è raro il dente; le «3 notti alla locanda»; chi concede il kit
  (ora le quattro classi: o una fonte comune?); «+3 Regen Mana» (e Vesti di Stoffa contro «Difesa magica 2» delle
  regole di partenza), «+10% vs non-morti», «Focus divino».
### Le risposte del 5 dicembre, blocco 3 — le costanti come dati: D461–D463 (5550–5569)

5550. **Le regole nuove** stanno in `regole.COSTANTI_COME_DATI` (chiave → seme, minimo, massimo, nome, descrizione),
  unito a `REGOLE` dopo quelle di D410: `turno_secondi` (1–86.400), `motore_precisione`, `motore_evasione`,
  `motore_critico` (0–100), `motore_blocco` (0–100), `motore_difesa`, `motore_difesa_magica`, `motore_molt_fisico`,
  `motore_molt_magico`, `motore_iniziativa`, `motore_arma_min`, `motore_arma_max`, `abilita_x_predefinito` (1–1000),
  `abilita_usi_per_ricarica` (1–1000). Sono numeri, quindi regole (D26), non catalogo.
5551. **La durata del turno** si legge con `rules.turno_secondi()` (e `mech.turno_secondi()`, la stessa regola letta dal
  quadro: mech non importa rules). Tolti `rules.TURNO_SECONDI`, `mech.TURNO_SECONDI` e `ricariche.TURNO`. In
  `mech.CD_SECONDI` l'unità «turni» vale `None` e `mech.secondi_di(unita)` la legge dalla regola; le altre unità restano
  il calendario fisso di D315 (un minuto, un'ora… non sono regole: sono l'unità del tempo di gioco). I parametri che
  avevano il turno come valore predefinito (`risorse.imposta_rigenerazione(ogni_secondi=…)`, `engine.combina(durata_s=…)`)
  hanno `None` e leggono la regola alla chiamata.
5552. **I dati del seme scritti in secondi** (le durate suggerite degli status, `status.SEED_DURATE`; «All In» di
  `titoli.SEED`) restano numeri scritti: sono dati, non la regola. Li calcola `rules.TURNO_SECONDI_SEME` (6), il valore
  di partenza della regola, che serve solo a loro e ai test delle revisioni vecchie che lo confrontano.
5553. **I valori del motore**: `engine.default_stats()` (al posto di `DEFAULT_STATS`) e `engine.arma_predefinita()` (al
  posto di `[10, 10]` in `combatant`, `basic_attack`, la formula «arma»). Le chiavi sono il vocabolario del motore
  (`mech.STAT_COMBATTIMENTO`), i numeri le regole `motore_*`. L'evocazione prende i valori della regola salvo
  precisione e iniziativa, che sono quelle di chi la evoca (come prima).
5554. **`abilita.x_predefinito()`** (al posto di `X_PREDEFINITO`) e **`calcolo.usi_per_ricarica_base()`** (al posto di
  `USI_PER_RICARICA`; il calcolo resta puro e legge solo il quadro). Il controllo di un modificatore «imposta» sugli
  usi per ricarica resta «almeno 1» (un'abilità che esiste si usa almeno una volta): è un tetto tecnico, non la regola.
5555. Le revisioni vecchie che hanno le loro copie dei numeri (0018, 0022, 0027) restano come sono: i test le
  confrontano con il valore di partenza.
5556. **La tabella `tabella_nomi`** (`app/models.py` `TabellaNomi`): id, `chiave` unica (40), `nome` (120), `righe`
  (JSON, l'elenco in ordine). Una riga per elenco, non una riga per voce: gli elenchi si leggono interi e in ordine, e
  le bozze della Forgia salvano la chiave di una riga (la zona «vulcano», la metamagia «empower»), non un id. È la forma
  più leggera che tiene il comportamento identico, come le rarità e le derivate (D412, D413): per chiave, nel quadro,
  nell'import e nell'export.
5557. **Lo schema di ogni elenco** (`app/tabelle_nomi.py`, `SCHEMI`): i campi che il programma legge, con il tipo e se
  sono obbligatori. `gradi_di_potere` [{min, name}] (in ordine di `min`, perché `power_rank` li scorre dall'ultimo);
  `profili_bottino` [{name, text, up, same, down}] (up + same + down al più 100: un d100); `zone_magiche` [{key, name,
  plus?, minus?}]; `linee_di_potere` [{v, name, surge}]; `metamagie` [{key, name, en, lv, text}]; `scala_del_favore`
  [{v, name}]. Il campo che identifica una riga (`min`, `name`, `key`, `v`) è unico. Un campo sconosciuto, una chiave
  che il programma non conosce o un elenco vuoto sono errori: l'import li dice e non scrive nulla di quell'elenco.
5558. **Le letture**: `quadro.tabella(chiave)` (il quadro porta `tabelle`: {chiave: righe}; una tabella che manca nel DB
  vale il seme) e, in `rules`, `power_ranks()`, `drop_kinds()`, `metamagic()`, `magic_zones()`, `ley_lines()`,
  `favor_scale()` al posto delle sei costanti. Le risposte di `GET /api/rules` e `GET /api/forge/meta` sono le stesse.
5559. **L'import e l'export JSON** (D355) portano la sezione `tabelle` ([{chiave, nome, righe}], per chiave come le
  rarità: `_per_chiave`), dopo le derivate; il rapporto ha `tabelle` e il contatore `tabelle`. Il formato resta alla
  versione 1 (la sezione è facoltativa). `catalogo_json.uguali` confronta anche `tabelle`. `tabella_nomi` è catalogo
  (`ALTRE`).
5560. **Il seme**: la sezione `tabelle` di `app/seme/catalogo.json` è la fonte (come `regole`, `rarita` e `derivate`):
  la leggono `tabelle_nomi.semina` (il seed di un DB nuovo, dopo le derivate) e la revisione 0106;
  `python -m scripts.seme_json` la tiene com'è e controlla che il DB seminato la dia uguale.
5561. **`MIRACLE_NATURES`, `MIRACLE_AGAINST`, `POSITIONS`, `ENVIRONMENTS`, `DROP_CATEGORIES`** e gli altri vocabolari di
  `rules.forge_config` non erano nell'elenco di 5304 e restano nel codice. Domanda all'autore: se anche loro vanno nel
  catalogo (la stessa tabella li porterebbe senza codice nuovo oltre allo schema).
5562. Restano nel codice, come telaio (D463): `NOME_MIN`/`NOME_MAX` e i tetti tecnici (`VOCI_MAX`, `RIGHE_MAX`…), i
  campi delle meccaniche, `creature.NOME_PREDEFINITO` (un testo di ripiego, non un numero), `abilita.MECH_VERSIONE`.
5563. **I testi d'aiuto della Forgia della magia** (`frontend/src/forge/wizardsMagic.tsx`, `R(meta)`): tempo di lancio,
  ricarica (anche il suggerimento «⌈L / divisore⌉»), metamagia di sfera e sintonia della zona leggono i numeri da
  `forge_config.magia_regole` (`lancio_divisore`, `combinazione_tempo`, `ricarica_divisore`, `ricarica_minima`,
  `zona_sintonia`) e `sphere_meta_lv`; il livello di lancio è rosso sopra `spell_max_level` (D417), non sopra 10. Il
  testo del costo («10 × L × (L+1)…») e quello dei miracoli restano scritti (domanda: se servono anche loro).
5564. **L'editor delle meccaniche** (`MechEditor.tsx`) legge la durata del turno dal vocabolario (`mech.vocabulary`
  porta `turno_secondi`) per scrivere in secondi la durata in turni di un'applicazione; senza, 6.
5565. **La revisione 0106** (sul ramo del blocco 3 si aggancia alla 0104; all'unione con gli altri lavori del blocco 3
  va dopo la 0105): crea `tabella_nomi`, la semina dal file del seme, scrive le regole nuove che mancano. Idempotente.
  Indietro: toglie la tabella (un elenco cambiato dal Master si perde) e le regole nuove.
5569. I test sono in `backend/tests/test_blocco3_costanti.py`. Aggiornati per i nomi nuovi: `test_d61_d73`, `test_d88_d90` (l'elenco delle regole cresce),
  `test_d84_d86`, `test_d96_d98`, `test_d99_d100`, `test_passo6c1`, `test_passo7b`, `test_passo7c`, `test_passo9`,
  `test_risorse`, `test_risposte_05_12`, `test_rules`.

### Le risposte del 5 dicembre, blocco 3 — il catalogo: D464–D467 (5570–5599)

5570. **Le nove colonne** `creatura.rarita`, `titolo.rarita`, `concessione.rarita`, `talento.rarita`,
  `pg_talento.rarita`, `classe.rarita`, `missione.rarita`, `missione_ricompensa.rarita`, `oggetto.rarita` diventano
  `rarita_id`, foreign key verso `rarita.id` (`fk_<tabella>_rarita_id_rarita`); `missione.rarita_id` resta
  obbligatoria. Rivede la scelta 5321.
5571. **Il modello** ha il mixin `ConRarita` con la proprietà di sola lettura `rarita` (la chiave, letta dalla sessione
  della riga o, senza sessione, dal quadro): chi leggeva `x.rarita` continua a leggere la chiave. Si scrive solo
  `rarita_id`: le query per colonna usano `X.rarita_id`.
5572. **La soglia** è `riferimenti.rarita(db, valore, campo)`: un intero è l'id; un testo è la chiave esatta, oppure il
  nome (forma di confronto di `catalogo.norm`, anche la chiave con «_» al posto degli spazi). Vuoto = nessuna rarità.
  Errore: «Nome (chiave, id N)» di ogni rarità. `riferimenti.risolvi_corpo` la applica ai campi `rarita` e
  `rarita_id` (`CAMPI_RARITA`), e `GET /api/catalogo/voci/tipi` li elenca fra quelli che accettano un nome. I corpi
  delle rotte (`rarita: int | str | None`) accettano l'id o il testo; ogni servizio (`classi`, `titoli`, `oggetti`,
  `creature`, `talenti`, `missioni`) passa da lì.
5573. **Le risposte** danno `rarita` (la chiave, come prima) e `rarita_id`. I tipi del frontend hanno `rarita_id?`.
5574. **Il file del catalogo** scrive la chiave nel campo `rarita_id` (l'export legge la chiave dall'id); l'import
  accetta la chiave, il nome o l'id, e un file di prima con il campo `rarita` (lo legge come `rarita_id`).
5575. **La revisione 0107** (dopo la 0106): per ogni tabella aggiunge `rarita_id`, la riempie dalle chiavi (una chiave
  fuori dal catalogo ferma la revisione: la foreign key di prima lo impediva), ricostruisce la tabella senza `rarita`
  tenendo il contatore AUTOINCREMENT. Indietro: l'id ridiventa la chiave, nessun dato si perde. Le revisioni di prima
  che il seed riusa (0018, 0019, 0020, 0021, 0067, 0074, 0100, 0101, 0104) non nominano più la colonna o guardano
  quella che trovano. Idempotente.
5576. **Un meccanismo solo** (D465): `abilita.regole_alla_nascita` (D427) la chiama `abilita.crea` su ogni
  incantesimo, prima di convertire la meccanica; così la usano l'editor (`POST /api/abilita`), la creazione unica, la
  Forgia e le richieste (che creano con `abilita.crea`), le varianti. La creazione unica non la chiama più a parte
  (`routers/voci._incantesimo_alla_nascita` tolta). La richiesta dal grimorio (D447) la chiama ancora prima di
  controllare la bozza: la seconda volta non aggiunge nulla.
5577. **La modifica** (`abilita.modifica`): se il Master riscrive la meccanica di un incantesimo, `regole_alla_nascita`
  gira sulla meccanica scritta con il livello e le sfere di dopo; ciò che ha tolto torna dalla regola, poi
  `alle_regole` (D418) mette i flag come prima. La meccanica che l'editor rimanda (con il costo letto) resta com'è.
5578. **L'import JSON**: dopo aver scritto un'abilità con `dati.mech`, `_Importa.incantesimo_alle_regole` fa lo stesso
  su un incantesimo con livello (le sfere contate dalle righe di `incantesimo_sfera` del file) e mette
  `costo_dalla_regola`/`ricarica_dalla_regola` sui valori presi. Il file del seme non cambia (i suoi incantesimi hanno
  costo e ricarica scritti).
5579. Le prove che lanciano più volte di fila un incantesimo creato senza ricarica la scrivono 0
  (`test_backlash`, `test_d401_d405`).
5580. **La specie** (`creature.rarita_della_specie(c, livello)`): la sua rarità, altrimenti `rules.rarity_for_level` del
  livello della riga (di un esemplare, di una riga di bottino) o del `livello_base`; vuota senza livello. La usano la
  scala della specie (`creature.scala`, `per_riga`) e il bottino (`ricompense._livello_rarita`).
5581. **La rarità nuova** (`rarita.crea`): `precedente(db, ordine)` è quella subito prima nell'ordine; i numeri di
  `NUMERI_COPIATI` (`arma_base_min`, `arma_base_max`, `molt_creatura`, `valore_oggetto`) non scritti si copiano con
  `derivabili.completa`, e la risposta li dice in `dalla_regola` con `copiata_da`. `arma_base_max` non si copia se il
  minimo è scritto. Senza rarità precedente, i numeri restano quelli del modello. La crescita non si copia (resta la
  regola di D420). `GET /voci/tipi`: la rarità chiede solo il nome.
5582. **La polarità «neutro»**: `_POLARITA_STATUS` = buono, cattivo, neutro; il predefinito della colonna è «neutro».
  `status.crea` la usa senza polarità né genitore; il corpo `StatusIn` la accetta; la creazione unica non la chiede
  più. Il motore non cambia: dissolvi, ruba e le cure guardano «buono» o «cattivo», e uno status neutro non è nessuno
  dei due. `mech.Azione.polarita` (le etichette scritte prima degli editor) resta com'era.
5583. **I vincoli** `ck_status_polarita` e `ck_status_istanza_polarita` della 0107 accettano «neutro». Indietro: le
  righe neutre tornano «cattivo», con un avviso nel log.
5584. **Il frontend**: la polarità «Neutro» nell'editor degli status (il predefinito di uno status nuovo senza genitore)
  e nel filtro.
5585. **Il dio senza dominio**: `dio.dominio_id` può essere vuoto (0107). `dei.crea` senza nome di dominio non ne crea
  nessuno; `dei.modifica` (e `PATCH /dei/{id}`, campi nuovi `dominio` e `dominio_genitore_id`) dà un dominio al dio
  che non lo ha, per nome (`_suo_dominio`, la stessa via della creazione) o con `dominio_id` di un dominio di nessuno;
  a un dio che lo ha già, `dominio` è rifiutato (si rinomina con i domini). I miracoli di un dio senza dominio
  ammettono i tipi di danno di sistema e le sfere (`tipi_danno.ammessi_miracolo` con dominio vuoto). Indietro: un dio
  senza dominio ne riceve uno radice con il suo nome (o «Dominio di <nome>»), con un avviso nel log. L'editor (Magia)
  non chiede più il nome del dominio.
5586. I test sono in `backend/tests/test_blocco3_catalogo.py`. Aggiornati: `test_creazione_semplice`, `test_editor_catalogo`,
  `test_status`, `test_status_istanze`, `test_d152`, `test_d153_d158`, `test_sfere_dei`, `test_d355`, `test_d80_d82`,
  `test_d410_d415`, `test_missioni_3`, `test_passo9`, `test_passo10`, `test_passo11`.
5587. **Il seed** (`app.seed.seed`): dopo utenti e sezioni del file (regole, rarità, derivate, tabelle di nomi, che i
  passi di prima leggono già da lì), `catalogo_json.importa(…, con_id=True)` porta voci e combinazioni del file. Poi i
  passi di sempre: ogni `assicura_*` trova il catalogo e aggiunge solo ciò che non è catalogo. Rivede la scelta 5332.
5588. **`con_id`**: le voci che nascono prendono l'id del file (`_Importa.nasce(vid=…)`); solo per il seed. Le voci che le
  revisioni hanno già seminato si abbinano per nome, come sempre, e hanno lo stesso id.
5589. **`seed(db, dal_codice=True)`**: il catalogo lo scrivono i passi del codice, come prima. Lo usano
  `scripts/seme_json` (che rigenera il file) e il test che confronta le due vie.
5590. **Il confronto** (`test_il_seed_dal_file_e_quello_del_codice_danno_lo_stesso_db`): stesso catalogo esportato,
  stessi id delle voci, stesse righe in ogni tabella (senza gli id surrogati e gli istanti). Cambiano solo gli id dei
  regni (nascono dopo il catalogo, non sono nel file) e ciò che li indica, la versione delle schede di esempio e il
  sale delle password.
5591. **L'import, più idempotente**: una riga satellite abbinata aggiorna la sua formula al suo posto (prima ne creava
  una nuova a ogni import e la vecchia restava orfana); una voce nata nello stesso import non sale di versione
  quando se ne scrivono i campi; un miracolo nasce con il suo dio se il dio c'è già (`ck_abilita_dio`, su un DB
  creato dai modelli); gli dei nascono prima delle altre voci.
5592. **I passi di prima, rifatti idempotenti sul catalogo che trovano**: la 0067 (`semina_mondo`: i modificatori delle
  forme di governo, i tipi di possedimento, i flag delle leggi di successione non si scrivono due volte) e i titoli di
  esempio (`_titoli_di_esempio`: il titolo «Nome (PG)» si cerca prima di crearlo).
5593. Riviste: le scelte 5321, 5332, 5404, 5411.

### Il tempo asincrono, il primo passo: D468–D474 (5600–5649)

5600. **Il presente di un PG è la sua riga di `tempo_vissuto`** (`pg_id`, una per PG; revisione 0108): la stessa marca
  del tempo pigro (D388), estesa. Il vincolo `ck_tempo_vissuto_portatore` accetta il terzo portatore. Le funzioni sono
  in `app/presenti.py`; nessun'altra le scrive.
5601. **Il presente nasce all'ora dell'orologio**: con il PG (`tempo._nasce`, se la campagna c'è già), nella revisione
  per i PG che ci sono, e in lettura per un PG che non l'ha ancora (`presenti.riga`). Prima che l'orologio si muova
  ogni PG ha la sua riga (`presenti.assicura_tutti` in `tempo._sposta`): così chi non vive quel tempo resta dov'era.
5602. **Il gruppo non ha una riga sua**: il suo presente è quello comune dei suoi PG (vuoto se divergono), perché ogni
  operazione di gruppo muove i presenti dei suoi PG insieme. Così non ci sono due verità (il gruppo e i suoi membri) e
  non serve decidere che cosa succede a chi entra o esce da un gruppo a un presente diverso (domanda 8: «dipende dal
  caso», del Master). Il quadro del Master mostra il presente del gruppo quando coincide.
5603. **Chi legge un PNG o un esemplare** (D468): `tempo.leggi_al(db, ora)` mette il presente del lettore nella
  transazione; `tempo.vivi` vive fino a `tempo.adesso_di` (quel presente, o l'orologio). Oggi lo mette il gesto di un
  PG (`gesto.prepara`): i bersagli vivono fino al presente di chi agisce. Il Master legge all'orologio.
5604. `avanza_tempo` fa vivere ai PNG del gruppo, come prima, il tempo fino all'orologio del Master (`max(marca,
  orologio) + secondi`): nessuna istantanea in questo passo.
5605. **Il seme**: il seed chiama `presenti.assicura_seed` (lo status e la regola) e `presenti.assicura_tutti` per
  ultimi. Su un DB nuovo le revisioni seminano già parte del catalogo, e la 0108 crea lì lo status (id 294 nel file del
  seme): le voci create dopo dal seed scalano di uno nel file rigenerato (`python -m scripts.seme_json`).
5606. Le risposte dell'API dicono le ore in secondi dell'orologio e la data letta dal calendario principale.
5607. **Chi muove i presenti** (D469): `tempo.avanza_tempo` (il Master, «Il tempo passa»; il riposo del gruppo; il turno
  di un incontro) muove di `secondi` il presente dei PG fra i portatori: `presente + secondi`, non dall'orologio (un PG
  rimasto indietro resta indietro della stessa misura). I round di uno scontro: `tempo.ha_vissuto(portatori,
  secondi)`, chiamata da `scontri._salva`, solo per i PG combattenti.
5608. **L'orologio si muove come prima** con «Il tempo passa», il riposo, i turni dell'incontro e i round dello scontro
  (il tempo del tavolo, D261): resta l'ora del mondo e la scadenza delle missioni la legge ancora da lì (vedi i passi
  dopo). Chi non vive quel tempo resta indietro rispetto all'orologio.
5609. **Il turno sulla plancia di un PG** (`/combat/end-turn`) non muove il presente (`muove_presente=False`): sta nel
  round che l'orologio del tavolo conta, come prima non muoveva l'orologio.
5610. **«Annulla»** (D270): la voce della storia dello scontro ricorda i PG il cui presente si è mosso (`presenti`);
  annullata, tornano indietro di altrettanto (`presenti.indietro`), con l'orologio. Gli altri no.
5611. **Il Master che regola l'orologio** (`PUT /api/tempo/orologio`, D269: una correzione dell'ora, non tempo
  vissuto) porta con sé i presenti che erano all'ora del mondo (`imposta_orologio(segue=True)`,
  `presenti.segui_orologio`); chi era avanti o indietro resta dov'era. Così, finché nessuno diverge, niente cambia.
  «Annulla» non usa `segue`.
5612. `POST /api/tempo/avanza` risponde anche `fermi`: i PG scelti che non hanno vissuto il tempo perché fermi.
5613. **La frontiera** (`presenti.frontiera`) è il minimo dei presenti dei PG che contano: `in_conta` (la colonna nuova
  di `tempo_vissuto`, vera di partenza) e non esclusi da un evento (D474). Nessuno conta: nessuna frontiera.
5614. `PUT /api/presenti/{pg}/conta` toglie e rimette un PG; la risposta è il quadro.
5615. **Il quadro** (`GET /api/presenti`, solo il Master): orologio, frontiera, scarto massimo, i presenti (con lo
  scarto dalla frontiera, la conta, il fermo, l'evento che li esclude, il gruppo), i gruppi con il presente comune, gli
  eventi con partecipanti, i loro avvisi e i contatti da decidere.
5616. **La plancia del Master** (`components/presenti/Presenti.tsx`): l'orologio e la frontiera in una riga, l'asse
  con i cursori solo quando qualcuno diverge, una riga per PG con lo scarto, «conta» e «Ferma/Sblocca», gli avvisi
  degli eventi (con «Ferma» per chi è avanti) e i contatti con le tre decisioni. Il dettaglio al passaggio.
5617. **«Fermo nel tempo»** è uno status del catalogo con i flag `fermo_nel_tempo` (nuovo, fra i flag interni e fra
  quelli «di base»: lo status che il programma concede da solo si trova dal flag, mai dal nome) e `non_dissolvibile`
  (un «dissolvi» di un giocatore non sblocca il tempo); neutro, perenne. Revisione 0108; un nome già preso diventa
  «Fermo nel tempo (presenti)».
5618. **Chi è fermo non vive tempo**: `avanza_tempo` lo toglie dai portatori (niente rigenerazione, durate, ricariche)
  e il suo presente resta; nello scontro il suo presente non avanza con i round (resta nello stato del motore).
5619. **Lo scarto massimo** è la regola `tempo_scarto_massimo_giorni` (D26), in giorni di gioco; **seme 0 = lo ferma
  solo il Master**, così niente cambia al tavolo finché il Master non la scrive. Dopo ogni movimento dei presenti
  (`presenti.controlla_scarto`), chi è avanti alla frontiera più dello scarto riceve lo status (veicolo «sistema»).
5620. `PUT /api/presenti/{pg}/fermo` con `fermo` vero concede lo status (una volta); falso toglie ogni status che ferma.
5621. Il fermo non tocca diario, forum e routine: non passano dal tempo vissuto.
5622. **Gli inneschi di un PG** (`pg_id`) leggono il suo presente: `inneschi.adesso_di` in `scattato`, `api` (il conto
  alla rovescia, `secondi_rimasti`) e `registra`. Gli altri leggono l'orologio, come prima. Le routine sono inneschi
  del PG: il loro blocco legge già il presente (R-2 può ripartire da qui).
5623. **Il calendario** (`calendario.leggi`): l'adesso della finestra è quello di chi guarda
  (`adesso_del_lettore`): un PG, o il Master che guarda come un PG, al presente del PG; il Master all'orologio. Le
  porzioni passano dalla stessa lettura.
5624. **Il diario**: una pagina di un PG senza data prende il presente del PG; senza PG, l'orologio.
5625. Le scadenze dei finali delle missioni restano sull'orologio (`missioni` reagisce all'orologio): passo dopo.
5626. **Il tocco** (`tocco_tempo`, revisione 0108): una riga per PG ed entità condivisa, con il presente più avanti a
  cui il PG l'ha toccata. L'entità per id, una colonna per tipo (`su_pg_id`, `su_npc_id`, `su_creatura_id`,
  `su_oggetto_id`, `su_regno_id`; esattamente una piena), con le foreign key.
5627. **Il contatto** (`presenti.tocca`): prima di segnare il tocco, ogni riga di un altro PG sulla stessa entità più
  avanti del presente di chi agisce è un contatto; un PG bersaglio con il presente più avanti è un contatto anche lui.
  Nessun margine (non c'è la mappa).
5628. **Chi tocca oggi**: il gesto di un PG (`gesto.applica`: i bersagli e la copia dell'oggetto usato) e l'azione di
  un PG nello scontro strutturato (`scontri._tocca`). Regni, luoghi e scambi di oggetti non passano ancora da qui
  (passo dopo); `presenti.tocca` è pronta per loro.
5629. **L'avviso** (`contatto_tempo`): chi ha agito e il suo presente, l'altro e il suo, l'entità, la sessione, l'ora
  reale. Lo stesso contatto non ancora deciso (stessa coppia, stessa entità) si aggiorna invece di ripetersi.
5630. **Il giocatore non vede l'avviso**: la risposta del gesto porta `contatti` solo al Master. L'azione è già
  avvenuta e non si annulla.
5631. **La decisione** (`POST /api/presenti/contatti/{id}/decisione`): `canone`, `paradosso` (solo registrati, nessun
  effetto in questo passo) o `backlash` con la `fascia` (una chiave delle fasce, D391): lo status della fascia (trovato
  dal flag, `backlash.regole_di`) addosso a chi ha agito, per la sua durata suggerita, veicolo «sistema», come fa il
  motore al lancio. Una fascia senza status registra la decisione senza status. Un contatto deciso non si decide di
  nuovo (422).
5632. Il backlash è «di Tempus» per la decisione del Master: lo status è quello della fascia, comune a ogni sfera (le
  fasce non hanno una sfera). Il paradosso come fattore del backlash (D391) è un passo dopo.
5633. `GET /api/presenti/contatti?tutti=` elenca gli avvisi da decidere (o tutti).
5634. Indietro (revisione 0108): tocchi e avvisi si perdono.
5635. **I partecipanti di un evento** (`evento_partecipante`, revisione 0108): un PG per riga, per un innesco con
  l'azione «evento». `PUT /api/presenti/eventi/{id}/partecipanti` li scrive al posto di quelli di prima (422 se
  l'innesco non è un evento). Un evento senza partecipanti non cambia niente.
5636. **La soglia** è l'inizio dell'evento (`prossima_ora`; per un evento che ricorre, la prossima volta). L'avviso
  (`presenti.avvisi_eventi`, calcolato in lettura) c'è quando almeno un partecipante ha il presente all'inizio o oltre
  e un altro è prima; tace quando sono tutti da una parte.
5637. **Chi non conta durante l'evento**: un PG che non partecipa e il cui presente sta nel periodo dell'evento
  ([inizio, inizio + durata)). Chi è prima dell'evento conta (quel tempo non è ancora fissato); un evento senza durata
  non esclude nessuno.
5638. La plancia offre «Ferma» per chi è avanti; mettere in pari chi è indietro è «Il tempo passa» per lui (il
  recupero a forfait scelto dal giocatore è un passo dopo).
5639. Ogni evento con partecipanti vale: lo dice il Master dichiarando i partecipanti (il calendario non ha un genere
  «mondo reale» a parte, D380: i due calendari leggono lo stesso orologio).
5640. I test sono in `backend/tests/test_presenti.py` (e `frontend/tests/presenti.test.ts`); i test di tempo,
  calendario, sessioni e scontri di prima passano senza cambiamenti.

### Dopo il blocco 3 e dopo il blocco 4: D475–D485 (5650–5699)

5650. **`dio.dominio_id` torna obbligatorio** (revisione 0109): l'avanti usa la stessa funzione dell'indietro della
  0107 (un dio senza dominio ne riceve uno con il suo nome, o «Dominio di …» se il nome è preso). L'indietro lo rende
  di nuovo facoltativo, senza togliere nulla.
5651. **A chi risponde un dominio**: `dei.risponde_a(genitori, padroni)`, una funzione pura che risale l'albero dei
  domini (con un argine ai cicli), e `dei.dio_del_dominio(db, dominio_id)`. Le sezioni dei domini (`domini`,
  `domini_editor`) danno `dio_id` e `risponde_a` {id, nome}.
5652. La regola dei miracoli che ammettono un dominio e i suoi discendenti (D200) non cambia: chi decide quale dio
  concede che cosa resta la concessione del dio (D137). `risponde_a` è il pezzo che la devozione e i miracoli
  leggeranno; oggi lo mostra l'editor.
5653. `POST /api/voci` per un dio chiede di nuovo `dominio` (`obbligatori`: nome, dominio); `PATCH` di un dio rifiuta
  `dominio` (il dominio si rinomina con i domini).
5654. **`rigenerazione` è un tipo di bersaglio** (`calcolo.RIGENERAZIONE`), con `risorsa_id` obbligatorio (il vincolo
  `ck_modificatore_bersaglio`). Vale per ogni regola di rigenerazione di quella risorsa, in ogni contesto:
  `rules.regen_per_tick(c, g, res_max, risorsa_id)` passa la formula della regola dalla funzione unica con le righe
  `calcolo.per_rigenerazione`.
5655. Lo stesso valore va nella scheda (`risorse.pubbliche`, il «turno»), nello scontro (`risorse.per_scontro`, la
  `regen` del combattente) e nel tempo che passa (`rules.regenerate`).
5656. Il testo di una riga: «Regen MP +3».
5657. Il seme: la passiva «Vesti di Stoffa» (il nome dell'oggetto, come le altre della dotazione, D455) con la riga
  `rigenerazione MP somma 3`, concessa dall'oggetto mentre è indossato. La scrive `semina` della revisione 0109, che il
  seed dei DB nuovi chiama (`etichette.assicura_seed`); il file del seme è rigenerato.
5658. **Il «contro»**: la colonna `modificatore.contro_etichetta_id` (un'etichetta del catalogo, facoltativa). La
  riga per il calcolo porta `contro` {etichetta_id, nome}; `calcolo.contro_vera` dice se vale contro un bersaglio.
5659. **Chi porta un'etichetta**: la tabella `voce_etichetta` (voce, etichetta), per una specie, una razza, uno
  status (o ogni altra voce). Le rotte `GET/PUT /api/catalogo/etichette/portate/{voce_id}`. Le etichette di uno status
  valgono anche per i suoi derivati (D122).
5660. **Dove vale oggi**: sul danno nel motore, sopra il moltiplicatore di chi colpisce (`moltMag`, `moltFis` o la
  statistica della formula), quando il bersaglio porta l'etichetta (`engine.contro_di`). Sulla scheda, dove non c'è un
  bersaglio, la riga tace (`calcolo.nel_contesto`).
5661. Il combattente porta `etichette` (della specie per un esemplare, della razza per un PG o un PNG,
  `etichette.del_portatore`); il catalogo dello scontro porta `etichette_status` (con le ereditate).
5662. Le righe «contro» delle passive arrivano al motore come `contro` dell'abilità (`uso.per_scontro`); quelle degli
  status dal vivo (`modificatori_vivi`). Una passiva fatta solo di righe «contro» entra con la meccanica vuota.
5663. Il testo della riga aggiunge « contro «Non-morto»» (per esempio «… +10% contro «Non-morto»»).
5664. Il seme: l'etichetta «Non-morto», portata dal Custode d'ossa, e la passiva «Mazza Benedetta» con `derivata moltFis
  aumenta 10 contro Non-morto`, concessa mentre la mazza è indossata.
5665. `rarita.crea` scrive la regola `crescita_<chiave>` con la crescita della precedente (`regole.crescita`), se il
  corpo non dà `crescita`; `dalla_regola` lo dice («crescita»). Senza precedente resta il neutro di D420.
5666. L'editor delle meccaniche crea lo status al volo senza chiedere la polarità («+ Crea lo status «X» (neutro)»);
  i menu degli status hanno il gruppo «Neutri».
5667. **Il presente del gruppo** per chi entra è quello comune dei PG che ne erano già membri
  (`presenti.allinea_al_gruppo`, chiamata da `gruppi.imposta_membri`). Se i membri di prima divergono, o non ci sono
  PG, nessun presente comune: chi entra resta al suo, con un avviso se differisce.
5668. **Chi è indietro raggiunge il gruppo vivendo il tempo che manca nel contesto del riposo** (come il tempo pigro,
  D388): `tempo.avanza_tempo` per lui solo, l'orologio non si muove. Un PG fermo, o senza contesto del riposo, resta
  dov'è con un avviso.
5669. Gli avvisi tornano nella risposta di `PATCH /api/gruppi/{id}` come `tempo` [{pg, presente, presente_gruppo,
  testo}]; la pagina dei gruppi li mostra nel messaggio.
5670. **Il luogo è un possedimento**: `tocco_tempo.su_possedimento_id` e `contatto_tempo.su_possedimento_id`;
  nell'API il tipo dell'entità è «luogo».
5671. **Il modo**: `tocco_tempo.modo` e `contatto_tempo.modo`, «tocco» o «lettura». È il registro minimo delle
  osservazioni: una riga per PG ed entità, all'ultimo presente a cui l'ha guardata o toccata; una lettura diventa
  tocco quando il PG poi la tocca. Un contatto nasce anche dalle letture degli altri più avanti.
5672. `presenti.osserva(db, pg, entita)` = `tocca` in modo «lettura». Oggi la chiama la scheda pubblica di un regno
  guardata da un giocatore con il suo PG (`GET /api/regni/pubblici/{id}`); il Master che guarda non lascia segni.
5673. Il passaggio di mano di un possedimento (`regni.passa_di_mano`): il PG che lo lascia e quello che lo prende
  toccano il luogo (e il regno che entra o esce). L'insediamento in un seggio (`regni.insedia`): chi lascia il seggio e
  chi lo prende toccano il regno.
5674. L'oggetto passato (`POST /api/characters/{id}/oggetti/{iid}/passa`): chi dà tocca chi riceve e la copia che
  arriva, al suo presente; chi riceve tocca la copia al suo. Un contatto aggiunge una nota per chi passa.
5675. `presenti.tocca` indica il regno per la sua voce (`_id_entita`): il regno non ha una colonna `id`.
5676. **L'ora di una partecipazione** (`missioni._ora_della`): il presente del PG che la tiene; per un'organizzazione
  l'orologio. La usano l'apertura (le scadenze dei finali), un finale aggiunto o cambiato, i secondi che restano e la
  lettura delle scadenze nei due versi (`_scadenze`, `_riaperti`).
5677. Quando il presente di un PG si muove (`presenti.avanza`, `indietro`) le scadenze delle sue partecipazioni si
  rileggono (`missioni.presenti_mossi`). L'orologio che si muove le rilegge come prima.
5678. L'avviso del Master che regola l'orologio (D269) dice le scadenze di un PG solo se il suo presente era
  all'orologio (lo segue, D484).
5679. `tempo.ha_vissuto` (i round di uno scontro) muove i presenti di chi combatte anche se è fermo
  (`presenti.avanza(…, anche_fermi=True)`); «Il tempo passa» e il riposo continuano a saltare i fermi.
5680. D484 conferma ciò che c'era: `segui_orologio` muove solo i presenti all'ora di prima; `presenti()` esclude un
  non partecipante solo dentro il periodo dell'evento; la regola `tempo_scarto_massimo_giorni` vale 0. I test lo
  fissano.
5682. **D485**: `classi.indossa_la_dotazione(db, pg, classe_id)`, chiamata dalla creazione del PG
  (`POST /api/characters`) dopo la consegna della classe e prima delle risorse al massimo (così il Mana del Bastone
  conta). Indossa le copie degli oggetti che la classe concede non vincolati (`concessioni.di_fonti`).
5683. Ogni copia va nella prima alternativa di slot tutta libera (`oggetti.indossa_se_libero`): nulla si toglie di
  dosso; una copia senza alternativa libera, o senza slot, resta in borsa. Vale solo alla creazione: una classe data
  dopo consegna in borsa come prima.
5684. L'anteprima della creazione (`POST /api/rules/preview`) non porta oggetti dalla revisione 0049 (`classe_id` →
  422): i numeri della dotazione indossata compaiono sulla scheda del PG appena creato. Allinearla chiede un campo
  nuovo nell'anteprima e un cambio della pagina di creazione (domanda aperta).
5681. I test sono in `backend/tests/test_dopo_blocchi_3_4.py`; quelli che creavano un dio senza dominio (D466) sono
  tornati come prima di D466; quello del riposo di Kelvin (D268) ora vede la scadenza della sua missione al suo
  presente.

### La scelta della classe e l'anteprima della creazione: D486 (5700–5719)

5700. **`classe` ha cinque colonne nuove** (revisione 0110): `ruolo` (40), `atmosfera` (200), `adatto_a` (200),
  `colore` (7, `#rrggbb` minuscolo) e `icona` (20), tutte testo non nullo con `""` di partenza. La revisione le
  aggiunge e scrive i valori del seme nelle quattro classi di partenza (per nome) che le hanno tutte vuote;
  l'indietro le toglie. Un test confronta i valori della revisione con `classi.ASPETTO_SEED`.
5701. `classi._aspetto(campo, valore)` le valida in un punto solo (creazione, modifica): null o vuoto = non scritto,
  spazi ridotti, lunghezza massima, colore `#rrggbb`, icona del vocabolario chiuso `classi.ICONE` (le dieci che il
  frontend disegna in `components/IconaClasse.tsx`; una chiave sconosciuta lì mostra l'iniziale). `crea` e
  `modifica` le accettano come gli altri campi; `definizioni`, `per_creazione` le danno; `per_editor` dà `icone`.
5702. Le icone sono un vocabolario chiuso perché il programma le disegna: aggiungerne una è un cambio del codice in
  due punti (`ICONE` e `IconaClasse`), non un dato. Il colore e i testi sono dati del Master.
5703. **L'anteprima con `classe_id`** (`POST /api/rules/preview`, `routers/rules._alla_nascita`): dentro un
  savepoint crea il PG come `POST /api/characters` (le statistiche, `classi.dai` al livello 1,
  `classi.indossa_la_dotazione`), legge `rules_input` e le derivate, poi annulla tutto. Non ripete le regole della
  nascita: le usa. Una classe che non si sceglie alla creazione risponde 422. Senza `classe_id` resta la scheda
  nuda (level up). Supera la 5684.
5704. La pagina di creazione manda `classe_id` all'anteprima; il riepilogo dice la «Dotazione» (non più «la dà il
  Master»); il regno parte vuoto («Scegli un regno…») e `valid(4)` lo chiede.
5705. Il passo 2 (`Crea.tsx`) usa `.cr-carte`, `.cr-carta` (la striscia del colore è `--cl`), `.cr-scelta`,
  `.cr-scena` (un gradiente radiale dal colore della classe) in `styles/app.css`. L'editor delle classi ha il
  gruppo «Come si presenta a chi la sceglie» con l'anteprima dell'icona.
5706. I test sono in `backend/tests/test_d486.py` e in `test_ki.py` (l'anteprima coincide con il PG creato e non
  lascia nulla).

### Si entra con un link d'invito: D487 (5720–5739)

5720. **La tabella `invito`** (revisione 0111): l'impronta del segreto, il nome mostrato suggerito, chi l'ha creato e
  quando, la scadenza, quando è stato usato e quale account ne è nato (`account_id`), quando è stato ritirato. Un
  invito usato non si ritira (`ck_invito_stato`). Le chiavi verso gli account sono `SET NULL`: eliminare il Master che
  l'ha creato, o l'account nato, non cancella il ricordo dell'invito (che resta usato). L'indietro toglie la tabella;
  gli account nati da un invito restano.
5721. **Il segreto** è casuale (`secrets.token_urlsafe(32)`, ~256 bit) e si conserva solo la sua impronta SHA-256, con
  un indice unico. Non bcrypt come le password: un segreto così lungo non si indovina, e l'impronta si cerca
  direttamente. Il segreto e il percorso del link (`/invito/{segreto}`) si danno solo nella risposta che crea l'invito;
  l'indirizzo del sito lo aggiunge il frontend (`lib/invito.linkInvito`), perché il server non lo sa con certezza.
  Un segreto più lungo di 100 caratteri non si calcola nemmeno.
5722. **Lo stato** di un invito si legge, non si scrive: usato, ritirato, scaduto (scadenza ≤ adesso, in UTC) o aperto
  (`inviti.stato`). Sconosciuto, usato, ritirato o scaduto danno a chi apre il link la stessa risposta: 404 «Invito non
  valido o scaduto.».
5723. **La scadenza**: 7 giorni di partenza, da 1 a 30 interi (fuori: 422). Il nome suggerito è facoltativo, ripulito
  come il nome visibile (spazi ridotti).
5724. **Le rotte pubbliche** stanno con l'auth: `GET /api/auth/invito/{segreto}` (l'invito vale? il nome suggerito e la
  scadenza, per mostrare il modulo) e `POST /api/auth/invito/{segreto}` (l'account nasce). Quelle del Master stanno con
  l'amministrazione: `POST /api/admin/inviti`, `GET /api/admin/inviti?tutti=`, `POST /api/admin/inviti/{id}/ritira`.
  Ritirare è una rotta `POST` e non un `DELETE`: la riga resta, con la data del ritiro.
5725. **L'account che nasce** passa da `accounts.create` (le stesse regole di nome utente e password di
  `POST /admin/users` e del cambio password, nessuna copia): ruolo giocatore, `must_change_password` falso, l'ultimo
  accesso adesso. Il nome mostrato: quello scelto, se no il suggerito, se no il nome utente. Riceve il token come al
  login. Un errore di validazione (422) non consuma l'invito.
5726. **Una volta sola**: l'uso controlla e chiude l'invito sotto `accounts.LOCK` (un solo processo, come il controllo
  dell'ultimo Master); anche il ritiro lo prende, così un invito non si ritira mentre lo si sta usando.
5727. **Il limite dei tentativi** è quello del login (`login_limiter`), con la chiave `(IP, «#invito»)` («#» non può
  stare in un nome utente): contano solo i link non validi, su entrambe le rotte pubbliche; oltre il limite 429 con
  `Retry-After`, anche per un link giusto. I tentativi contano anche nel tetto per IP del login.
5728. **Il registro**: `invita` e `ritira` (chi agisce è il Master, il bersaglio «invito #id», nel dettaglio la
  scadenza e il nome suggerito), `iscrive` (chi agisce è l'account appena nato, nel dettaglio l'invito e il Master che
  l'ha creato). Mai il segreto, la sua impronta o la password.
5729. Il Master vede da quale invito è nato un account: `invito` {id, creato_at} in `GET /api/admin/users` (null per
  gli account creati a mano), e `account` in ogni invito dell'elenco con `tutti=true`.
5730. **Il frontend**: la pagina `/invito/:token` (`pages/Invito.tsx`) sta fuori dalla parte protetta, come `/login`,
  nello stesso stile; chiede la password due volte (`lib/invito.erroreModuloInvito`, con le regole di `lib/admin`).
  Entrato, porta a `/crea`. Chi è già entrato e apre un link vede un messaggio (l'invito non si usa). In
  «Amministrazione» il riquadro «Inviti»: «✉ Invita un giocatore» (nome suggerito, giorni), il link da copiare
  mostrato una volta, gli inviti aperti con «Ritira»; al passaggio del mouse su un account, l'invito da cui è nato.
5731. I test sono in `backend/tests/test_inviti.py` (con la revisione 0111 avanti e indietro) e in
  `frontend/tests/invito.test.ts`.
5732. `invito` non è catalogo: sta in `catalogo_json.FUORI` (D355), come gli account; `SCHEMA_TABELLE.md` è rigenerato.

### L'accesso ai regni, la carta del regno e gli avvisi per le combinazioni: D489, D490 (5740–5759)

5740. **`regno` ha sette colonne nuove** (revisione 0113): `accesso` (12, `aperto` di partenza; vincolo
  `ck_regno_accesso` sui quattro valori di `models.ACCESSI_REGNO`), `motivo` (200) e la carta, gemella dell'aspetto
  delle classi (5700): `stile` (40, il gemello di `ruolo`), `atmosfera` (200), `adatto_a` (200), `colore` (7) e `icona`
  (20), testo non nullo con `""` di partenza. Per aggiungere il vincolo la revisione ricostruisce `regno` (come la
  0107 con la polarità, `_Ricostruita`); l'indietro la ricostruisce senza colonne né vincolo.
5741. **Nessun valore inventato**: tutti i regni che ci sono restano aperti e senza carta, nel seme e nei DB che
  esistono. Il registro della partita di prova del 5 dicembre dice che al tavolo Valeria, Qadesh, Mysteria e Valheim
  erano nel filtro (consigliati) e Frostland «solo ghiaccio» (chiuso), ma è la mappa del Master in quella prova e non
  un dato scritto dall'autore: lo scrive il Master dall'editor. I regni non sono catalogo (D329, 4501): niente da
  aggiungere al file del seme né all'export.
5742. `regni._carta(campo, valore)` valida carta e motivo in un punto solo, come `classi._aspetto` (5701): null o vuoto
  = non scritto, spazi ridotti, lunghezza massima, colore `#rrggbb` scritto minuscolo, icona del vocabolario delle
  classi (`classi.ICONE`, lo stesso che il frontend disegna in `IconaClasse`). L'accesso non è mai vuoto (null = 422).
  `crea` e `modifica` li accettano come gli altri campi; `regno_api` li dà (`carta_api`).
5743. **Il motivo resta scritto** anche se il regno torna aperto: non si legge finché il regno non è chiuso, e
  richiudendolo il Master lo ritrova.
5744. **`GET /api/regni/partenza`** (`regni.di_partenza`) dà a ogni regno descrizione, opportunità, accesso, motivo e
  carta. Al giocatore un regno nascosto arriva come un posto «????» tutto vuoto (`_NASCOSTO`: niente id, nome, testi né
  carta), **in fondo all'elenco**: nemmeno la posizione nell'ordine alfabetico dice il nome. Il Master riceve tutto.
5745. **La creazione rifiuta** (`regni.sceglibile_alla_creazione`, chiamata da `POST /api/characters`): un regno chiuso
  è un 422 con il motivo («Non si può partire da Frostland, chiuso dal Master: solo ghiaccio.»), uno nascosto lo
  stesso 422 di un regno che non c'è («Regno inesistente.»), così la risposta non conferma che esista. La regola vale
  anche per il Master che crea un PG: apre il regno, o cambia il regno di partenza del PG dopo con `PATCH`, che resta
  libero (`regno_sceglibile`).
5746. **Non si nasconde altrove**: `GET /api/regni/pubblici` (ciò che un giocatore sa di un regno, D308) mostra ancora
  i regni nascosti con il loro nome; D489 parla della creazione. È un punto aperto (vedi il resoconto).
5747. **Il frontend, la creazione** (`pages/Crea.tsx`, passo 4): le carte dei regni (`.cr-regni`, la stessa `.cr-carta`
  delle classi) al posto del menu, nell'ordine di `lib/regniPartenza.ordinaPartenza` (consigliati, aperti, chiusi,
  «????»); i consigliati con il bordo dorato e «Consigliato»; chiusi e «????» disabilitati, con il perché nel
  suggerimento e, per il chiuso, sotto il nome. Sotto, il regno scelto: la frase, «Adatto a» e le opportunità. Una
  scelta salvata che il Master ha poi chiuso si perde (`sceltaValida`). Le carte scorrono dentro il loro riquadro.
5748. **Il frontend, il Master**: nella scheda del regno il riquadro «Alla creazione» (accesso, motivo attivo solo per
  un regno chiuso, la carta con l'anteprima dell'icona); nell'elenco dei regni un'etichetta quando l'accesso non è
  «aperto».
5749. I test sono in `backend/tests/test_d489_d490.py` (con la revisione 0113 avanti e indietro) e in
  `frontend/tests/regni_partenza.test.ts`; `SCHEMA_TABELLE.md` è rigenerato.
5750. **La tabella `avviso_combinazione`** (revisione 0113): `classe_id` e `regno_id` facoltativi, almeno uno
  (`ck_avviso_combinazione_combinazione`), e `testo` (al più 1000 caratteri, controllato dal servizio). Più avvisi per
  la stessa combinazione sono ammessi (nessun vincolo unico): il Master può scriverne due.
5751. **Le chiavi sono CASCADE** verso `classe.voce_id` e `regno.voce_id`: eliminata la voce, l'avviso sparisce. Non
  `SET NULL` come la cittadinanza di un PG: un avviso il cui regno diventasse «qualunque» direbbe una cosa che il
  Master non ha scritto. Le classi e i regni di solito si archiviano: l'avviso resta, con «archiviato» nell'elenco, e
  non conta per chi non può più sceglierli.
5752. **Il regno di un avviso** è un'organizzazione che dà la cittadinanza (come gli elenchi dei regni, D298, D329);
  la classe una qualsiasi del catalogo, anche una che non si sceglie alla creazione (l'editor lo dice).
5753. **Quando vale** (`avvisi_combinazione.per_creazione`): ogni voce indicata dall'avviso coincide con quella
  scelta; una voce non indicata vale per qualunque scelta; una voce non ancora scelta non coincide con nessuna. Per
  ora la classe coincide solo con sé stessa (non con le sue specializzazioni).
5754. **Le rotte** (`routers/avvisi_combinazione.py`): `GET /api/avvisi-combinazione/creazione` per ogni utente;
  `GET|POST /api/avvisi-combinazione`, `PATCH|DELETE /api/avvisi-combinazione/{id}` del Master, il contratto per il
  modello linguistico (D490). Un prefisso proprio e non `/api/regni/avvisi`, che sono gli avvisi di sistema dei regni
  (successioni, inneschi); per lo stesso motivo il modulo non è `app/avvisi.py`. Togliere è un `DELETE` vero: un
  avviso non ha storia da conservare.
5755. **Alla creazione** un id che non c'è non coincide con nulla (nessun 404), e al giocatore un regno nascosto vale
  come non scelto: la risposta non dice se un regno nascosto esiste né che cosa il Master ne scrive.
5756. **Non va nel registro** (`/admin/log`): il registro raccoglie le operazioni sugli account e sugli inviti; le
  modifiche al catalogo e ai regni non ci vanno, e gli avvisi le seguono.
5757. **Il frontend**: nei regni del Master la vista «Alla creazione» (`components/regni/AvvisiCombinazione.tsx`): a
  sinistra da dove si parte (ogni regno con il suo accesso; il nome apre la scheda), a destra gli avvisi con «+
  Avviso», «Modifica» e «Togli» in riga (`lib/regniPartenza.combinazione`, `erroreAvviso`). Sta con i regni e non
  nel catalogo delle classi perché indica un regno, che non è catalogo, e perché è la stessa decisione del Master
  sull'accesso alla creazione; non in «Amministrazione», che è degli account. Nella creazione, al passo 4, gli avvisi
  che valgono per la classe e il regno scelti compaiono in un riquadro «[AVVISO DEL MASTER]» prima della conferma,
  che resta attiva.
5758. `avviso_combinazione` non è catalogo: sta in `catalogo_json.FUORI` (D355), come i pezzi dei regni, perché indica
  un regno (un'istanza, D329).

### Il regno nascosto nella visione: D489, risposte del 7 dicembre (5760–5779)

5760. **Il regno è un dato della visione** (revisione 0114): `visione.di_regno_id` (FK CASCADE verso `regno.voce_id`,
  con il suo indice), il CHECK `dato` ne conta diciassette; il tipo di dato delle rotte è `regno`. È narrativo
  (`visione.NARRATIVO`): sì/no, campo vuoto, grado 0 o 3, nessun percepire né celare. La revisione ricostruisce
  `visione` tenendo il contatore degli id (`_Ricostruita` della 0107); l'indietro toglie le righe sui regni (con un
  avviso nel log), la colonna e torna al CHECK della 0087.
5761. **La partenza** (`visione._narrativo`): un regno aperto, consigliato o chiuso è esatto per chiunque («lo sanno
  tutti»); uno nascosto è nulla. Una riga del Master a nulla su un regno non nascosto resta scritta ma non cambia
  nessuna uscita (si maschera solo ciò che è nascosto): conta se il regno diventa nascosto.
5762. **Esserne parte** (`regni.parte_del_regno`, esatto): cittadino (D298); membro dell'organizzazione (D329: i
  partecipanti di `organizzazioni.partecipanti` sono membri e cittadini); un suo possedimento sta dentro (lungo i
  contenitori) un possedimento del regno; ne è vassallo, anche lungo la catena (i suoi possedimenti sono nel dominio
  del regno, D292: il «possedimento» della risposta letto come dominio); siede in un suo seggio. Un'organizzazione
  che guarda sé stessa ne è parte. Il regno di partenza **non** fa parte dell'elenco dell'autore e non basta: è un
  punto aperto (5772).
5763. **Le fonti come gli altri narrativi**: la riga del Master vince su tutto (anche nulla su chi ne è parte); la riga
  del PG vince su quelle delle sue organizzazioni, fra queste la più alta (D371); `altri` (saperlo da un altro, con
  chi l'ha detto) alza soltanto.
5764. **Chi non conosce che cosa** è una lettura sola: `visione.Lettore.regni_ignoti()` ({id: nome} dei regni nascosti
  che chi guarda non conosce; il Master nessuno; senza osservatore tutti). `regni.ignoti_a(db, pgs, master=)` la
  chiede per uno o più PG (con più PG, i regni che nessuno di loro conosce) e risponde subito `{}` se nessun regno è
  nascosto.
5765. **La maschera** (`regni.maschera(risposta, ignoti)`) percorre una risposta già fatta: un oggetto con l'id **e** il
  nome di un regno ignoto (`regno_breve`, `entita_api`, il bersaglio di una reputazione, un'entità del calendario)
  diventa `{…, id: null, nome: "????", nascosto: true}`; in ogni testo il nome intero (non dentro un'altra parola)
  diventa «????» (anche il nome di una città che si chiama come il regno: lo direbbe). Con `ignoti` vuoto restituisce
  la risposta stessa. Un solo punto per tutte le uscite, invece di un filtro in ogni modulo.
5766. **Le uscite** mascherate per il giocatore (e per il Master che guarda con un PG): `GET /api/regni/pubblici`
  (i nascosti ignoti sono posti «????» in fondo, `regni.PUBBLICO_IGNOTO`, come alla creazione), `…/pubblici/{id}`
  (404 come un regno che non c'è, e niente lettura nel registro dei tocchi, D481), `GET /api/regni/pg/{id}`, la
  scheda e l'elenco dei PG (`serialize.character_out`, `summary_out`, con `master`), `GET /api/reputazione/pg/{id}`,
  `GET /api/organizzazioni/pg/{id}`, `GET /api/calendario` (in `calendario.leggi`, prima del filtro per entità: le
  porzioni ne passano), `GET /api/missioni` e `GET /api/missioni/{id}` (la maschera del PG con cui si guarda). Il
  Master senza PG riceve tutto.
5767. **Il segnaposto nelle uscite nuove ha `nome: "????"`**, non `null`: ogni schermata che scrive il nome mostra
  «????» senza codice in più. `GET /api/regni/partenza` resta com'era nella 0113 (5744, `nome: null`): il suo
  frontend lo gestisce già. Il dettaglio del Master (`GET /api/regni/{id}`) e le altre rotte del Master non cambiano.
5768. **Fuori dalla maschera**: le rotte del Master (Forgia, presenti, inneschi, plancia), la creazione (`/partenza`,
  `sceglibile_alla_creazione`, gli avvisi delle combinazioni: già senza nome, 5745, 5755), i destinatari delle
  missioni (i regni in un cui seggio siede un PG del giocatore: ne è parte). Il racconto della serata e il diario sono
  testi scritti dalle persone: non si toccano.
5769. **La scelta 5746 è superata**: `GET /api/regni/pubblici` ora nasconde i regni nascosti a chi non li conosce.
5770. **Le rotte** sono quelle della visione che esistono (`PUT|DELETE /api/visione`, `POST /api/visione/spiega`,
  `GET /api/visione/scelte`), con il tipo `regno`: il contratto per il modello linguistico (D490). In `scelte` ci sono
  solo i regni nascosti (degli altri una riga non cambierebbe nulla di ciò che si vede).
5771. **Il frontend**: il Master rivela o nega un regno nascosto dal pulsante «Rivela a…» nel riquadro «Alla
  creazione» della scheda del regno (`components/regni/Regno.tsx`), accanto all'accesso che lo nasconde, e dalla
  pagina «Visione» (dato «Regno nascosto»). Il giocatore (`pages/Regni.tsx`) vede i posti «????» nell'elenco, non
  cliccabili, e i «????» nelle relazioni e nella cittadinanza, senza link (`lib/regni.regnoIgnoto`, `idApribile`,
  `chiaveRegno`; test in `frontend/tests/regno_nascosto.test.ts`). I test del backend sono in
  `backend/tests/test_d489_regno_nascosto.py` (con la revisione 0114 avanti e indietro); `SCHEMA_TABELLE.md` è
  rigenerato.
5772. **Punti aperti** (da chiedere all'autore, non inventati): (a) il PG il cui **regno di partenza** è nascosto (il
  Master l'ha cambiato dopo, 5745) e che non ne è parte non lo conosce: la sua scheda dice «Partito da ????»; (b) una
  **reputazione** verso un regno nascosto non dà la conoscenza: il bersaglio è «????»; (c) un **titolo** o un testo
  che contengono il nome lo perdono («Re di ????») per chi non lo conosce; (d) una riga del Master che nega un regno
  **non nascosto** non ha effetto (5761); (e) `/partenza` non mostra a chi ha già un PG che lo conosce il nome di un
  regno nascosto (non si sceglie comunque).
5773. **(a) di 5772 ha risposta** (l'autore, 07/12: «Sì, basta»): **partire da un regno nascosto basta a conoscerlo**.
  `regni.parte_del_regno` dà «Ne è partito» per il PG il cui `regno_di_partenza_id` è il regno, subito dopo la
  cittadinanza; supera la frase di 5762 sul regno di partenza. Senza revisione. Test:
  `test_d489_regno_nascosto.py::test_chi_ne_e_partito_lo_conosce`. Restano aperti (b)–(e).

## Domande aperte

Nessuna. Le domande sulle regole del gioco nate durante la migrazione sono in [DOMANDE_IN_SOSPESO.md](DOMANDE_IN_SOSPESO.md), tutte con risposta (l'ultima sezione, «Dopo D113–D122», ha risposta in D123–D132). I punti da guardare sono in [DA_RIVEDERE.md](DA_RIVEDERE.md).

## D496 — Creare in blocco ciò che si racconta insieme

L'autore (07/12), dalla proposta 1 del tavolo simulato (`reports/Tavolo/2026-12-07 Prima serata/proposta-1-creare-in-blocco.md`):

- **Membri senza nome: decide il Master, caso per caso.** Se ha già in mente i legami, usa un **segnaposto** come nodo
  del legame e lo converte in PNG prima di presentarlo; se ha già un nome e un'idea della parentela, il segnaposto è
  il nome. Il pezzo: una persona segnaposto (nome facoltativo) che è nodo di legame e membro, e si converte in PNG.
- **Razza mista: una razza a sé** («Mezzelfo»), **senza nessuna ereditarietà** dalle razze d'origine, per ora. Nessun
  pezzo nuovo: si crea nel catalogo.
- **Luogo del PNG: un possedimento per id, facoltativo** (un viandante non ne ha).
- **Molti PNG: dal paragrafo raccontato.** Per ora senza LLM nel programma: un **passaggio intermedio**. Il Master lo
  usa con un assistente (subagent) in mezzo; il programma offre **strumenti strutturati** (un elenco di PNG con nomi,
  ruoli, legami e segnaposto in una richiesta sola) che il subagent usa adesso e un LLM userà domani. Si preferiscono
  quelli.
- **Parentele: un tipo di legame** («figlio di», «moglie di»), anche fra segnaposto; il casato resta l'organizzazione.

**Fatto il 07/12 (non ancora committato).**

- **Luogo del PNG (risposta 3).** `npcs.possedimento_id` (revisione 0115, chiave verso `possedimento`, ON DELETE SET
  NULL: togliere il possedimento lascia il PNG senza luogo); `Npc.place` resta la zona scritta del generatore.
  `archivio.colloca`; il PNG lo dice in `npc_out.possedimento {id, nome}`, il possedimento in `abitanti`. Si sceglie
  nella scheda dell'archivio («Vive a»), in blocco («vive a», D495), da `PATCH /api/png/schede/{id}` e
  `PATCH /api/npcs/{id}` (`possedimento_id`, null lo toglie). Nella scheda del possedimento: «Ci vivono».
- **Organizzazioni e possedimenti nella mappa dei legami** (pezzo E della proposta). Due capi nuovi, `org:<id>`
  (regni compresi) e `pos:<id>`, con le regole dei PNG: il Master li sceglie tutti (le organizzazioni archiviate no),
  il giocatore solo quelli che conosce da un legame che vede. Un regno nascosto che il PG non conosce è «????» (D489).
  Togliere un possedimento toglie i suoi legami.
- **Segnaposto (risposta 1).** C'era già: una persona scritta dal Master (`per:`) è un nodo della mappa senza scheda e
  diventa PNG dalla mappa («Crea il PNG», con i suoi legami). Le parentele (risposta 5) sono tipi di legame: «famiglia»
  è fra i tipi di base, e il Master ne crea altri («figlio di») nella gestione dei legami. Nessun pezzo nuovo.
- **Lo strumento strutturato (risposta 4).** `POST /api/png/in-blocco` (`app/routers/crea_in_blocco.py`): PNG dal generatore
  (gli strati, con nome, livello, genere, campi e possedimento già decisi), persone segnaposto, legami (anche verso
  organizzazioni e possedimenti; visibili a nessuno salvo `visibile_a`) e membri delle organizzazioni, in una
  richiesta. Riferimenti interni `rif`/`@rif`, chi c'è già per chiave. Tutto o niente («Niente è stato creato. Legame 3
  di 4: …»); `prova` controlla e annulla. `GET /api/png/in-blocco/vocabolario`: i valori accettati in una chiamata.
  Nell'interfaccia: PNG › «In blocco» (incolla, «Prova», «Crea», «Vocabolario»), perché l'assistente del tavolo lavora
  solo dall'interfaccia. Un LLM nel programma userà la stessa richiesta.
- **«Nuovo» parte pulito:** dopo il salvataggio ruolo, età e razza tornano quelli di base; resta il luogo.
- **Il livello proposto non è cambiato:** viene già da ruolo e luogo, cioè dai preset (`png/preset/ruoli/fabbro.yaml`:
  villaggio 30–65, con Bram Ferraguto Lv 61 come fonte). Il fabbro a Lv 34 del tavolo è dentro la sua fascia; il
  «carraio» non è un ruolo e usciva come cittadino. Se le fasce sono troppo alte è un dato da riscrivere nei preset.
- Test: `test_in_blocco.py` (luogo), `test_legami.py` (org/pos, «????», legami tolti col possedimento),
  `test_crea_in_blocco.py` (famiglia in una richiesta, prova, tutto o niente, vocabolario).

## D497 — Le novità per il giocatore

L'autore (07/12), dalla panoramica dei turni 0–141 del tavolo simulato (oggetti ricevuti, livello, missioni chiuse e
reputazione cambiata arrivavano a Steve senza un avviso; confrontava la scheda a memoria):

- **Le novità nascono da una differenza nel server**, non dai gesti: il server ricorda ciò che il giocatore ha già
  visto di ogni suo PG e lo confronta con ciò che vede adesso. Nessun gesto scrive una novità, così vale per i gesti di
  domani e per un Master che agisce scrivendo dati.
- **Il giocatore le vede con un avviso a comparsa e un elenco «Novità»** con il contatore nell'intestazione, che
  resta finché non le segna lette.

**Fatto il 07/12 (non ancora committato).**

- Revisione 0116: `novita_vista` (per giocatore e PG, l'istantanea di ciò che ha visto) e `novita` (sezione, `ref` =
  id della voce, testo con i nomi di allora, letta). Tabelle dello stato, non catalogo.
- `app/novita.py`: l'istantanea è fatta dalle stesse risposte che il giocatore riceve (scheda e missioni del PG), così
  la visione resta quella delle rotte (status nascosti, regni «????»). Le sezioni dicono solo da dove si legge una voce
  e come si chiama: livello, EXP, cittadinanza, oggetti (con la quantità), status, abilità, titoli, talenti, classi,
  devozioni, maledizioni, compagni, reputazione (valore e fascia), missioni conosciute e partecipazioni (lo stato).
  La prima lettura fa solo l'istantanea; una sezione che l'istantanea non aveva non produce novità. Si tengono le
  ultime 200 per giocatore e PG. Due letture insieme non scrivono due volte (l'istantanea si rinnova solo se nessuno
  l'ha già rinnovata).
- `GET /api/novita?pg_id=&assorbi=`, `POST /api/novita/lette`. Il Master ha la sua istantanea: le sue letture non
  consumano quelle del giocatore.
- Interfaccia (`components/Novita.tsx`): solo per i giocatori, letta ogni 10 s per ogni loro PG. Un gesto del
  giocatore lo conosce già: dopo ogni sua scrittura riuscita il confronto si rinnova senza novità («assorbi»). Ciò che
  il Master cambiasse proprio in quell'attimo resta nella scheda ma non diventa una novità.
- Test: `test_novita.py`.

## D498 — La scheda dell'oggetto

L'autore (07/12), dalla panoramica dei turni 0–141 del tavolo simulato: lettere, mappa, carte e biglietto avevano già
il loro testo nella descrizione del catalogo, ma il giocatore lo vedeva solo nel tooltip (che un agente e chi gioca dal
telefono non vedono), e così il valore.

- **Una scheda che si apre toccando il nome dell'oggetto**, variante «finestra di sistema» (A, dai mockup del 7
  dicembre): rarità, categorie, dove sta, ciò che dà e l'uso, la descrizione, i requisiti mancanti, slot, peso,
  valore, durabilità.
- **«Leggi» per ogni oggetto con una descrizione** (variante C, la pergamena): nessun campo «documento» e nessun
  comportamento dalla categoria, che classifica soltanto (D159, D119). Una lettera e una daga si leggono allo stesso
  modo.
- Nessuna revisione: la copia di un oggetto porta in più `categorie_nomi`, `rarita`, `rarita_id`, `rarita_nome`.

**Fatto il 07/12, nel worktree `scheda-oggetto` (da unire a fine partita del tavolo).** `SchedaOggetto.tsx`,
nell'inventario del PG e nell'elenco delle copie di un portatore del Master.

## D499 — Il tiro che mostra la sua matematica

Dal tavolo simulato del 7 dicembre: la soglia stava nella nota della richiesta, l'esito lo calcolava il giocatore a
mente, il Kit da Scasso e la Furtività della scheda non si allegavano al tiro. Scelte del 7/12:

- **La soglia sta sulla richiesta e l'esito si calcola.** Il Master scrive, se vuole, la soglia e la dichiarazione
  attesa. Il tiro di risposta copia la soglia: con «sopra» riesce se il totale è ≥ soglia, con «sotto» se è ≤ soglia;
  il margine è la distanza. Senza soglia il tiro è libero e decide il Master.
- **La rettifica del Master è visibile sul tiro.** Un bonus o un malus e/o una soglia nuova, con il motivo. Il
  calcolo di allora resta; il giocatore vede la rettifica e l'esito che ne viene.
- **Si allegano anche gli oggetti posseduti e i valori derivati della scheda**, con il valore proposto dal giocatore
  come oggi.
- **Il calcolo in una riga**: «d100 68 + Kit da Scasso 2 = 70 → soglia 45: riuscito di 25». Decine e unità restano
  nell'animazione; la fascia del critico compare solo se il naturale ci cade.

**Fatto l'8/12 nel worktree `tiro-matematica` (da unire a fine partita).**

- Revisione 0117: `roll_requests.soglia` e `call`, `rolls.soglia`; `roll_oggetto` (la copia per id, la definizione
  con chiave verso `oggetto`, bonus e nota) e `roll_rettifica` (bonus, soglia, motivo, autore). Tabelle dello stato.
- `app/esito_tiro.py`: l'esito, gli oggetti allegati (solo copie del PG, una volta sola), le rettifiche, il totale e
  la soglia finali. Un valore derivato si allega per chiave (`kind: "Derivata"`, `key`), validata sulle derivate della
  scheda, e sta fra le voci del tiro come la Fortuna. Se la richiesta chiede una dichiarazione, il tiro di risposta
  deve usarla (422).
- `POST /api/table/rolls/{id}/rettifiche` (solo Master). `Roll` porta `soglia`, `rettifiche`, `totale_finale`,
  `soglia_finale`, `esito`; `RollRequest` porta `soglia`, `call`, `roll_esito`.
- Interfaccia: soglia e dichiarazione in «Chiedi un tiro»; «Rettifica» sulla richiesta risolta; la riga del calcolo
  sotto il risultato e nel dettaglio (`lib/calcoloTiro.ts`); il chip dell'esito nel registro; rispondendo a una
  richiesta la dichiarazione è già quella chiesta. Oggetti e valori della scheda fra gli allegati partono da 0 (il
  valore di adesso è scritto accanto: Furtività 59 non è un bonus sul d100).
- Test: `test_tiro_esito.py`, `tests/calcoloTiro.test.ts`.

## D500 — L'offerta come pezzo

Dal tavolo simulato del 7 dicembre: comprare il pane da Marta, dare corone a Elena e a Piero, accettare il lavoro di
Piero passavano a voce; il giocatore toglieva le monete dalla scheda a mano e Alfred creava ciò che il PNG dava.
Scelte dell'8/12:

- **Un pezzo unico a due lati.** Chi offre scrive ciò che dà e ciò che chiede in cambio (oggetti per definizione e
  quantità: le monete sono oggetti, D161) e, il Master, una missione da prendere. Il destinatario accetta e tutto passa
  insieme, tutto o niente; oppure rifiuta, e chi offre la ritira. Copre compravendita, regalo (niente in cambio) e la
  missione offerta da un PNG.
- **La condivisione fra giocatori resta com'è** (`missione_offerta`, D267, D274).
- **Per un PNG decide il Master**: le offerte a un PNG arrivano a lui; il Master offre a nome di un PNG.
- **Un PNG dà dalla sua borsa, o dal catalogo se lo dice il Master** (come «Dai»): niente inventari da riempire prima
  di giocare.

**Fatto l'8/12 nel worktree `offerta` (da unire a fine partita, dopo `tiro-matematica`).**

- Revisione 0118: `offerta` (da un PG o un PNG, a un PG o un PNG, la missione, la nota, lo stato, l'autore, la
  partecipazione nata) e `offerta_voce` (lato «dai» o «chiedi», oggetto, quantità, `dal_catalogo`). Tabelle dello stato.
- `app/offerte.py`: chi decide (il giocatore del PG, il Master per un PNG e per tutto); all'accettazione si prendono
  le copie di quella definizione dalla borsa di chi dà, prima quelle non indossate; se ne manca una non passa niente.
  Offrire ciò che non si ha è rifiutato subito; dal catalogo dà solo un PNG, e solo il Master offre missioni.
- Il giocatore offre ai PG e ai PNG nella mappa dei legami del suo PG (gli stessi di cui vede il gettone), e chiede
  in cambio fra le valute della campagna (D327): il catalogo degli oggetti resta del Master.
- `POST /api/offerte`, `GET /api/offerte`, `POST /api/offerte/{id}`, `GET /api/offerte/destinatari`.
- Interfaccia (`components/offerte/Offerte.tsx`): «Offerte» nella plancia del giocatore e in quella del Master, con
  il valore in corone di ciò che si dà e si chiede quando l'oggetto lo dice. Ciò che arriva al giocatore lo dicono
  anche le novità (D497), che leggono la scheda.
- Test: `test_offerte.py`.

## D501 — Il layout stabile

Dal tavolo simulato del 7 dicembre (Supervisor, rilievi 12, 14, N25; registro T9, T14, T21, T38): dove la pagina si
spostava da sola il clic andava a vuoto o sulla riga sbagliata. Nessuna scelta di regola: ciò che arriva dopo non
sposta ciò che si sta per cliccare.

**Fatto l'8/12 nel worktree `layout-stabile` (da unire a fine partita, dopo `offerta`).**

- **Creazione del PG.** L'etichetta «+N creazione» ha il suo spazio sempre riservato; la formula di ogni derivata
  nell'anteprima c'è anche prima che arrivi il valore; il piede con «Avanti» e «[CONFERMA]» resta in fondo alla vista,
  sopra la barra del telefono.
- **Conferma dello scontro.** Ciò che arriva con l'anteprima del server (come è calcolato, overcast, errori) sta sotto
  i pulsanti; la riga di conferma tiene lo spazio di due righe per danno e probabilità di colpire. L'errore della
  scelta di prima («Scegli un bersaglio valido.») si toglie appena cambia la scelta.
- **Posizione.** Un pulsante che apre l'elenco nella pagina (`components/PosizionePicker.tsx`) e scrive solo quando se
  ne sceglie una: il menu a tendina del browser non mostrava la lista nel riquadro del tavolo e con le frecce scriveva
  una posizione a ogni tasto.
- **Richiesta del Master.** «Rispondi con un tiro» porta subito al pulsante, senza scorrimento animato; la richiesta a
  cui si è risposto resta al suo posto come «Risposta inviata» finché il giocatore non la chiude.

## D502 — Il lato del Master

Dal tavolo simulato del 7 dicembre (Supervisor, il lato del Master): per uno status in battaglia, il tempo, la
reputazione e l'EXP il Master usciva dallo scontro o dalla plancia; un'EXP scritta come valore assoluto portò un PG al
livello 59 per sbaglio; gli incontri salvati non si riaprivano e il wizard sceglieva tutti i PG del DB; la stima del
pericolo ignorava chi colpisce chi. Risposte dell'utente dell'8/12: tutti e quattro i pezzi; per la stima le
precisioni ed evasioni vere della scheda; l'EXP oltre il 100% fa salire di livello come alla chiusura.

**Fatto l'8/12 nel worktree `lato-master` (da unire a fine partita, dopo `layout-stabile`).**

- **Status dal segnalino.** Nel «Correggi» del combattente «Metti uno status…» (durata in turni, perenne, stack,
  intensità, nascosto): la stessa applicazione di `/api/status` (`applica_a`), lo scontro si rilegge e il registro lo
  dice. Chi non ha un portatore salvato (evocazioni, bersagli «a voce») non lo riceve da qui.
- **Tempo e reputazione dalla plancia.** «Il tempo passa» è anche nella Plancia del Master; il pannello dei PNG ha il
  collegamento a organizzazioni e reputazione.
- **Dai EXP.** Nella finestra di stato in modifica: quanta EXP (% di livello), il motivo, l'anteprima «Lv 77 · 0% →
  Lv 79 · 50% (+2 livelli)» e «Conferma»; applica come la chiusura dello scontro. Il campo assoluto resta come
  «EXP % (correzione)».
- **La libreria degli incontri.** «Apri / Modifica» riapre l'incontro nel wizard e «Salva le modifiche» lo riscrive;
  non si riscrive un incontro già avviato o chiuso (i suoi esemplari combattono già). Il wizard parte senza PG, con
  «Tutto il gruppo» e «Nessuno». Le altre voci della libreria (skill, classi, oggetti…) si modificano dal loro
  catalogo: allargare la modifica a loro è una scelta ancora da fare.
- **La stima del pericolo.** Il danno di ogni lato pesa la probabilità di colpire l'altro, con la soglia del motore
  (precisione − evasione fra `colpire_minimo` e `colpire_massimo`), media sui bersagli: per i PG precisione ed
  evasione derivate della scheda, per le creature i valori della scala al loro livello. Fasce invariate; senza
  precisione/evasione un PG conta come prima.
- Test: `test_d502_status_scontro.py`, `test_d502_dai_exp.py`, `test_d502_libreria.py`, `test_d502_stima.py`.

## D506 — Lo scontro dopo il tavolo: stordire, la vista dei nemici, gli oggetti, il bilanciamento

Dal tavolo simulato del 7 dicembre (Supervisor: lo scontro): non c'era un colpo non letale, chi fuggiva dava EXP, il
giocatore non sapeva quanto colpiva né come stava il nemico, gli oggetti si usavano come abilità pagando il Mana e
il loro effetto era la formula di chi li usava; i numeri del bilanciamento erano sparsi. Risposte dell'utente dell'8/12
(«Risposte dell'8 dicembre» e «Dettagli decisi l'8 dicembre» in `reports/Tavolo/2026-12-07 Prima serata/
punti-aperti.md`): tutti e sei i pezzi.

**Fatto l'8/12 nel worktree `dopo-tavolo` (revisione 0121).**

- **«Per stordire».** Ogni azione (armi e magie) ha la spunta «Per stordire» (`stordire` in azione e anteprima). Il
  colpo che porterebbe il bersaglio a 0 lo lascia a 0 Vita, vivo, con lo status di base «Privo di sensi» (flag nuovo
  `privo_di_sensi`, con `salta_turno` e `termina_con_scontro`: finisce con lo scontro, D51, o quando il Master lo
  toglie). Un pezzo, non un'eccezione: lo status è una voce del catalogo che il motore trova per flag
  (`engine.stordisce`, prima di `check_death`); se il catalogo non lo ha, il colpo abbatte come sempre.
- **Catturato, arreso, fuggito.** Alla chiusura chi è ancora privo di sensi parte «catturato» (`esito` in
  `ricompense.nemici`); il Master lo cambia nella finestra di chiusura (abbattuto, catturato, si è arreso, fuggito).
  Catturato e arreso valgono come abbattuto (EXP piena, la borsa nel bottino); fuggito vale `exp_fuggiti_fattore`,
  che ha seme 0 (D430 diceva 0,5: la revisione lo porta a 0 solo se era ancora il seme).
- **La vista dei nemici.** La probabilità di colpire è sempre accanto al danno (`colpire` nell'anteprima, per
  bersaglio, `rules.soglia_colpire`). La Vita di chi non si vede in cifre è una barra a occhio (`vita_pct`, il mezzo
  della fascia) e la parola della fascia. Le fasce sono dati del Master (tabella `fascia_vita`, `GET/PUT
  /api/fasce-vita`): una fascia vale sopra la sua soglia, quella a 100 a vita piena, a 0 si è «A terra»; si scrivono
  tutte insieme e il server rifiuta soglie ripetute o senza 0 e 100. Il seme sono le tre di D371 (Illeso,
  Ferito sopra il 50, Gravemente ferito), con la soglia della vecchia regola `stato_grave_sotto`, che sparisce. Le
  cifre restano della visione (D354): la rivelazione del Master o un'abilità come Analisi.
- **Il comando «Oggetti».** Nello scontro gli usi degli oggetti stanno sotto «Oggetti» (non più fra le abilità):
  costano l'azione dell'abilità dell'uso e, se consuma, la copia; non il Mana, a meno che l'Uso lo dica («paga i
  costi dell'abilità», colonna `uso_costo`). Il bersaglio è quello dell'abilità, anche un alleato.
- **L'effetto fisso.** L'Uso ha un «numero fisso» (`uso_valore`): prende il posto delle formule degli effetti con un
  numero (danno, cura, scudo, risorsa, status), anche nei figli, con lo stesso tipo di danno; vuoto = le formule su
  chi lo usa. Si scrive nella scheda dell'oggetto, accanto a grado e cariche.
- **La scheda «Bilanciamento».** Nelle regole del Master: l'esponente della rarità (`esponente_rarita`, seme 3, i
  numeri di oggi), colpire minimo e massimo, critico, danni degli incantesimi, creature, taglie ed EXP (`gruppo`
  nelle regole) e le fasce della Vita. Cambiare l'esponente riscrive `molt_creatura` di tutta la scala (grado ^
  esponente): un punto solo.
- Revisione 0121: lo status, la tabella `fascia_vita` (stato del gioco fuori dal catalogo JSON), le due colonne
  dell'oggetto, la regola dei fuggiti; all'indietro tutto torna, con `stato_grave_sotto` dalla fascia di mezzo.
- Test: `test_d506_scontro.py`.

**Da confermare**

- **Le parole delle fasce.** Ho tenuto quelle di D371 («Gravemente ferito», non «Grave» delle risposte): si cambiano
  nella scheda, senza codice.
- **La barra a occhio.** Il giocatore vede il mezzo della fascia, non la frazione vera (che direbbe le cifre).
  Alternativa: la barra piena fino alla soglia di sopra. Cambiarla è una riga (`engine.vita_a_occhio`).
- **L'azione degli oggetti.** L'uso costa l'azione della sua abilità (di solito la principale; una pozione «rapida»
  scritta come azione bonus costa la bonus). Alternativa: sempre l'azione principale, ignorando l'abilità. Reversibile.
- **Gli oggetti di prima non pagano più il Mana.** La revisione li crea con «paga i costi» spento, come dice la
  risposta; chi deve pagare va spuntato a mano.
- **L'esponente riscrive tutta la scala.** Un moltiplicatore scritto a mano su una rarità si perde cambiando
  l'esponente. Alternativa: l'esponente vale solo per le rarità che hanno ancora il valore di prima.
- **Il numero fisso vale per tutti gli effetti** dell'abilità dell'uso (un'abilità che cura e danneggia userebbe lo
  stesso numero). Alternativa: un numero per effetto, più dati da scrivere.
- **Stordire non vale su sé stessi** e non distingue armi e magie (tutte le azioni con bersaglio); un'evocazione o un
  bersaglio senza portatore resta privo di sensi solo nello scontro.

## D505 — La sessione che resta aperta e il link di rientro

Dal tavolo simulato del 7 dicembre (registro, turni 158 e 162): il token durava 12 ore e il Master e il giocatore sono
tornati al login a metà battaglia, senza avviso. Per rientrare non c'era «Password dimenticata»: il Master ha usato
«Password provvisoria» e l'ha dovuta dettare, e il giocatore (Steve) non scrive password ricevute in chat. Risposte
dell'utente dell'8/12: la sessione si rinnova da sola finché l'utente è attivo e scade dopo **7 giorni senza uso**, con
un avviso **10 minuti prima** se la pagina è aperta; per chi è chiuso fuori il Master genera un **link di rientro**
come l'invito di D487, **una volta sola, valido 24 ore**, che chiede una password nuova. Nessuna password si detta.

**Fatto l'8/12 nel worktree `statisfy-notte` (ramo `dopo-tavolo`).**

- **La sessione che scorre.** Un token vale 7 giorni (`config.SESSIONE_GIORNI`, al posto di `TOKEN_HOURS = 12`) e
  porta `sid`, la sessione del dispositivo. `POST /api/auth/rinnova` dà a un token valido un token nuovo della stessa
  sessione, 7 giorni da adesso: il limite lo tiene il server (un token scaduto non si rinnova). La revoca resta com'era:
  `token_version` (cambio password, password provvisoria, «Disconnetti ovunque», ruolo, disattivazione) e la lista dei
  revocati, dove «Esci» ora mette anche la sessione, così cadono pure i token rinnovati prima.
- **Il client.** `SessioneAperta` dentro `AuthProvider` (auth/AuthContext.tsx, regole in lib/sessione.ts): ogni gesto
  dell'utente (clic, tasti, tocchi, rotella, ritorno sulla scheda) segna l'attività; se il token ha più di un'ora e c'è
  stato un gesto dopo, si rinnova. Il rinnovo non accende la barra «in corso» e non conta come gesto per le novità
  (D497). Un rinnovo in un'altra scheda dello stesso utente non ricarica più la pagina.
- **L'avviso.** Negli ultimi 10 minuti di un token che non si è rinnovato compare, in basso, «La sessione scade tra N
  minuti» con «Resta dentro», che rinnova se si può (se il token è già scaduto si torna al login, come prima).
- **Il link di rientro** (revisione 0119, tabella `rientro`, app/rientri.py). In Amministrazione › Account, accanto a
  «Password provvisoria», «Link di rientro»: conferma nella pagina, poi il link da copiare, mostrato una volta sola. Il
  link vale 24 ore (`config.RIENTRO_ORE`) e una volta; del segreto si conserva l'impronta SHA-256, come per l'invito.
  Chi lo apre (pagina `/rientro/:token`) vede il suo nome utente, sceglie la password nuova con le regole di sempre ed
  entra; le altre sessioni dell'account si chiudono. Sconosciuto, usato, ritirato, scaduto o account disattivato: la
  stessa risposta, e i tentativi a vuoto contano nel limite del login. Nel registro: `rientro` e `rientra`.
- Test: `test_d505_sessione.py` (backend), `d505_sessione.test.ts` (frontend).

**Da confermare** (scelte non coperte dalle risposte; nessuna tocca le regole del gioco):
- *Che cosa è attività:* solo i gesti dell'utente, al più un rinnovo all'ora (`RINNOVO_DOPO_S` in lib/sessione.ts); il
  polling delle pagine (scheda ogni 8 s, diario ogni 15 s) non conta, altrimenti l'avviso non comparirebbe mai a pagina
  aperta. Alternativa: ogni richiesta conta (il server rinnova da solo con un'intestazione). Costo: lib/sessione.ts e
  AuthContext, senza migrazione.
- *Il token di prima resta valido fino alla sua scadenza* dopo un rinnovo, perché le richieste già partite dalle altre
  schede non cadano. Alternativa: revocarlo al rinnovo. Costo: una riga in `rinnova` (routers/auth.py), senza migrazione.
- *Il rinnovo aggiorna «Ultimo accesso»* (`last_login_at`), altrimenti con la sessione che scorre resterebbe al primo
  login. Alternativa: un campo «ultima attività» a parte. Costo: una migrazione additiva.
- *Un link nuovo ritira quello ancora aperto* dello stesso account (precedente: nessuno; il più prudente). Alternativa:
  più link aperti insieme. Costo: `rientri.crea`.
- *Creare il link non chiude le sessioni*: le chiude usarlo (la password attuale vale finché il link non si usa).
  Alternativa: chiuderle subito, come la password provvisoria. Costo: una riga in `rientri.crea`.
- *Niente link per sé stessi né per un account disattivato* (precedente: la password provvisoria, che non vale su sé
  stessi). Costo per cambiare: `create_rientro` in routers/admin.py.
- *7 giorni e 24 ore stanno in `config.py`*, non nelle regole del Master: sono sicurezza, non gioco (precedente:
  `TOKEN_HOURS`). Alternativa: due regole in `/api/regole`. Costo: regole.py e due letture, senza migrazione.

## D503 — I difetti del tavolo, scontro

Dal tavolo simulato del 7 dicembre (registro turni 108–165; Supervisor al punto 150, N27 e N41; `punti-aperti.md`,
«Difetti da correggere», punti 1–6, 12 e 15): lo scontro mostrava risorse e status vecchi fra due azioni, la stessa
durata si leggeva «600 turni» nel registro e «60 min» sulla plancia, l'effetto del Torpore (DEX −5) non si leggeva da
nessuna parte, «Overcast» compariva sotto un colpo di daga, chi usciva restava disegnato, «Gioca» diceva «Turno 2»
senza uno scontro, «Passa» non lasciava riga, le conferme del Master usavano la finestra del browser, «Vesper 25»
dell'ordine sembrava l'Iniziativa 12,4 della scheda. Sono difetti: nessuna domanda all'utente.

- **La vista rilegge le tabelle (N27).** `GET /api/scontri/attivo` passa da `stato_fresco` (routers/scontri.py): una
  copia dello stato riletta con `pull`, come la vedrebbe il nucleo all'azione dopo (D226). Lo scontro salvato non
  cambia e la **versione resta quella**: il blocco ottimistico conta le scritture, non le letture. La transazione della
  lettura si annulla. Pozione, Mana speso dalla scheda, status dati dalla plancia del PG si vedono al giro di polling.
- **Una sola unità per la durata.** `status.durata_leggibile` fa sul server ciò che `durataStatus` fa nel client: turni
  sotto i 2 minuti, poi minuti, ore, giorni. Il registro dice «Torpore (60 min)» (engine, `add_status`); ogni status
  dello scontro porta `durata` già scritta e il chip la mostra al posto di «600t».
- **Che cosa fa lo status.** `status.effetti_testi`: le righe dei modificatori del catalogo, ereditati compresi
  («DEX −5»); una riga che vale l'intensità si legge con l'intensità dell'istanza. Arrivano come `effetti` sulle righe
  degli status della scheda (`status_istanze.di`) e su quelli dello scontro. In «Status addosso» gli effetti stanno in
  testa al testo e nel tooltip; un clic sul testo lo mostra intero, a capo. Nello scontro il chip si apre al clic con
  durata ed effetto (anche sul telefono).
- **L'anteprima vale per la scelta da cui nasce.** In BattleB1 anteprima ed errore portano la scelta (attore, abilità,
  bersagli, paradigma, grado): quelli di un'altra scelta non si mostrano. Così l'overcast di Silenzio non resta sotto
  «Daga Affilata: Colpo d'arma» (il server non calcola paradigma per un'arma: era l'anteprima di prima), e «Scegli un
  bersaglio valido» non resta con il bersaglio scelto (D501 lo toglieva al cambio, ora non può più riapparire per
  un'anteprima arrivata tardi).
- **Chi esce non è più in campo.** Il gettone di chi è uscito (non solo il pet ritirato) si toglie dal campo e
  dall'ordine dei turni (N41).
- **«Gioca» e il turno.** Il riepilogo della sezione Combattimento dice «Scontro · round N» solo se il PG è in uno
  scontro in corso (lo sa `BattleBanner`, che già lo leggeva); il contatore della plancia resta accanto a «Fine turno».
- **«Passa» nel registro.** `POST /fine-turno` scrive «Vesper passa e chiude il turno.» prima del turno dopo.
- **Conferme nella pagina.** «Esce dallo scontro» e «Chiudi scontro» chiedono conferma dentro la plancia. Fuori dallo
  scontro i `window.confirm` restano (circa 55, in AbilitaPersonaggio, regni, organizzazioni, missioni, calendario,
  Amministrazione, Forgia…): da sostituire con un componente comune, in un passo a parte.
- **Il tiro d'iniziativa.** Il motore ricorda il d20 (`iniziativa_dado`, nascosto con le statistiche a chi non le
  vede). Il tooltip dell'ordine e della carta dice «Tiro d'iniziativa 25 = Iniziativa della scheda (circa 12) + d20 13:
  decide l'ordine dei turni»; la carta scrive «tiro ini 25».
- Test: `test_d503_scontro.py`; aggiornati `test_status.py` (la `durata` nello status pubblico) e
  `test_status_istanze.py` («1 turno», non più «1 turni»).

**Lasciato** — «Status finito» nelle Novità non dice che cosa torna: è di `novita.py` (l'altro pezzo della notte).
I testi di `status.effetti_testi` sono pronti per dirlo.

**Da confermare** (nessuna tocca le regole del gioco):
- *Le soglie dell'unità* (turni sotto i 2 minuti, minuti sotto le 2 ore, ore sotto i 2 giorni) sono quelle del client
  (`durataStatus`, precedente). Alternativa: regole del Master in `/api/regole`. Costo: `status.durata_leggibile` e
  `api/status.ts`, senza migrazione.
- *La lettura rilegge a ogni polling* (3 s nella plancia di scontro). Alternativa: rileggere solo se le tabelle sono
  cambiate (un contatore di scritture per portatore). Costo: `stato_fresco` e una migrazione additiva.
- *Chi è uscito sparisce anche dall'ordine dei turni* (resta nel «Fai agire» del Master). Alternativa: lasciarlo
  nell'ordine, segnato «uscito». Costo: una riga in `TurnStrip`.
- *Il testo di «Passa»* («passa e chiude il turno») e il tipo di riga `turno` (non va nel toast). Costo: una riga in
  `end_turn`.

## D504 — I difetti del tavolo, fuori dallo scontro

Dal tavolo simulato del 7 dicembre (Supervisor al turno 150, registro 151–165; `punti-aperti.md`, «Difetti da
correggere»): due ore diverse nelle schermate del Master, l'anteprima del level up senza gli oggetti (N31), la
scadenza di un finale raggiunto in «Prossimamente» (N33), «A chi» di «Passa» con PG mai incontrati (N29), le Novità
che coprono la scheda e non dicono da dove viene l'EXP, le quantità che partono dal massimo (N14), la pagina bianca
(N42), piccoli difetti della scheda e della Plancia. Risposta dell'utente dell'8/12: «Novità e registri mostrano l'ora
del mondo; l'ora vera compare al passaggio del mouse».

**Fatto l'8/12 nel worktree `dopo-tavolo` (revisione 0120).**

- **Le due ore.** Non era un errore di conversione: la plancia del PG legge al **presente del PG** (D472), il Tavolo
  all'**orologio del mondo** (D468); Vesper aveva vissuto un'ora più del mondo. Ora `GET /api/calendario` dà al Master
  anche `orologio`, e «Prossimamente» sulla plancia di un PG dice «Presente di Vesper: … · orologio del mondo: …»
  quando differiscono.
- **L'anteprima del level up** (`POST /api/rules/preview` con `pg_id`) legge la scheda intera del PG, oggetti, status
  e titoli compresi, e cambia solo i punti investiti.
- **«Prossimamente»** lascia fuori le scadenze dei finali già raggiunti o scaduti (`inVista`, lib/vistaCalendario).
- **«A chi»** elenca al giocatore solo i PG che il suo PG conosce (`pg_conosciuti`): compagni di gruppo
  (`gruppi.stesso_gruppo`), PG nei legami che vede (la sua mappa, D373), PG rivelati dalla visione (una riga esatta o
  più sul PG). Il grado di partenza (il nome, a tutti) non basta. Il Master vede tutti. `passa` non lo vieta.
- **Novità.** «Segna lette» chiude il riquadro. Il cambio dell'EXP dice da dove viene, dalle righe di ricompensa
  (`origini_exp`: scontro, incontro, Master); ciò che nessuna riga racconta resta solo il cambio. Due sezioni nuove:
  `obiettivi` («Obiettivi di «Il pane del re»: 0 di 3 → 1 di 3», solo i cambi: `solo_cambi`) e `organizzazioni`
  («Ora sei membro di: «La Guardia del Giglio» Lama», il rango come valore), dalla stessa lettura del giocatore.
- **L'ora mostrata.** `novita.ora_gioco` e `rolls.ora_gioco` (revisione 0120, facoltative, nessuna conversione):
  l'ora del mondo (il presente del PG; per i tiri del Master l'orologio). Novità: «25 Quarto mese · 12:02»; Registro
  della plancia: «12:02» del mondo nella colonna stretta, data del mondo e ora vera al passaggio; le righe di prima
  mostrano l'ora vera. Diario: una pagina con la data di gioco mostra quella, l'ora vera al passaggio.
- **Quantità.** «Butta» del giocatore e «Togli» del Master partono da 1.
- **Il confine d'errore** (`ConfineErrore`, in main.tsx): un errore di disegno mostra il messaggio, «Ricarica» e
  «Torna all'inizio».
- **Piccoli.** Le organizzazioni della finestra di stato vanno a capo; ogni pagina si apre dall'alto (AppShell, al
  cambio di percorso); nella borsa i più nuovi in cima; il pannello «Usa» si apre sotto la riga dell'oggetto; in «Il
  tempo passa» i chip dicono ✓/○ e la finestra mostra l'ora del mondo di partenza; il nome della campagna
  (`Campaign.name`, `GET /api/table/campagna`) sta sotto il logo e nel tooltip del titolo; «Avvia» e «Scontro»
  sulla riga dell'incontro hanno un tooltip che dice la differenza (incontro senza plancia contro plancia di scontro).
- Test: `test_d504_difetti.py`, `frontend/tests/d504.test.ts`.

**Lasciato.** Il nome del mondo («Aethermoor») non è un dato: esiste solo dentro il nome del calendario principale
(«Calendario di Aethermoor»). Si mostra il nome della campagna, che è un dato. Le righe di combattimento del registro
(`combat.log_at`) restano con l'ora vera: sono del motore (l'altro pezzo della notte). «Il tempo passa parte con i
presenti al tavolo» (risposta dell'8/12) non è di questo pezzo. «Status finito» non dice ancora che cosa torna (vedi
D503).

**Da confermare** (nessuna tocca le regole del gioco):
- *Le due ore:* si mostrano entrambe invece di forzare un'ora sola, perché il presente del PG è il disegno di D472.
  Alternativa: la plancia del PG vista dal Master legge l'orologio. Costo: `routers/calendario.py`, senza migrazione.
- *Chi un PG conosce:* gruppo, legami visibili, visione esatta. Alternativa: anche chi ha condiviso uno scontro o una
  sessione al tavolo; oppure vietare anche `passa` verso chi non conosce. Costo: `pg_conosciuti` in
  `routers/oggetti_pg.py`, senza migrazione.
- *L'ora del mondo delle novità è il presente del PG* (non l'orologio). Alternativa: l'orologio. Costo: una riga in
  `routers/novita.py`.
- *La borsa dal più nuovo*, per id della copia. Alternativa: per nome con i nuovi segnati. Costo: una riga in
  `Inventory.tsx`.
- *Ogni pagina si apre dall'alto* al cambio di percorso (anche tornando indietro). Alternativa: solo la scheda.
  Costo: una riga in `AppShell.tsx`.
- *Il nome della campagna come nome mostrato*, non un campo «mondo» nuovo. Alternativa: un campo `mondo` della
  campagna. Costo: una migrazione additiva e la stessa rotta.

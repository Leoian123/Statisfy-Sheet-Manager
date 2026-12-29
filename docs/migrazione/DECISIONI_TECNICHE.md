# Decisioni tecniche

Come il programma realizza il gioco: come i dati sono salvati e validati, le revisioni, le rotte, l'interfaccia, i
test. Ogni decisione cita quelle di [DECISIONI_GAME_DESIGN.md](DECISIONI_GAME_DESIGN.md) da cui viene; le **Dn-T** sono
la parte tecnica di una decisione divisa nel riordino del 10/12/2026, senza cambiare il testo.

- Numerazione unica con il game design: l'indice è [DECISIONI.md](DECISIONI.md).
- **Processo** (come si lavora) ha in fondo una sezione sua; le regole brevi stanno nel `CLAUDE.md`.
- **Scelte tecniche**: le scelte numerate prese da chi implementa (D31). Quelle segnate *(→ game design, da rivedere)*
  decidono in realtà una regola del gioco: restano qui come storia finché l'autore non le rivede.

## Decisioni


## D1-T — Incantesimi, miracoli e skill: tre livelli (parte tecnica)

Parte tecnica di **D1** ([DECISIONI_GAME_DESIGN.md](DECISIONI_GAME_DESIGN.md)), divisa nel riordino del 10/12/2026 senza cambiare il testo.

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

---

## D2-T — Cicli, passive ed evoluzioni (parte tecnica)

Parte tecnica di **D2** ([DECISIONI_GAME_DESIGN.md](DECISIONI_GAME_DESIGN.md)), divisa nel riordino del 10/12/2026 senza cambiare il testo.

- Ogni proposta registra:
  - l'autore (`giocatore`, `master`, più avanti `modello`);
  - lo stato (`bozza`, `approvata`, `rifiutata`);
  - la motivazione.
- Serve uno **storico d'uso per istanza** (quando, su chi, insieme a cosa, con che esito), ricavato dallo storico degli scontri. È il materiale su cui il Master, o un modello, costruisce la passiva.
- Lo schema della passiva ha una **versione**, così può cambiare senza rompere quelle già assegnate.

---

## D3-T — Sfere della magia (parte tecnica)

Parte tecnica di **D3** ([DECISIONI_GAME_DESIGN.md](DECISIONI_GAME_DESIGN.md)), divisa nel riordino del 10/12/2026 senza cambiare il testo.

**Incantesimi come applicazione pratica**
- **Schema:**
  - Tabella di relazione `(incantesimo_id, sfera_id, grado_richiesto)`.
  - Niente stime, formule o valori predefiniti per `grado_richiesto`, e i form della Forgia non lo chiedono.

**Migrazione**
- Le skill che rappresentano una sfera si collegano alla definizione giusta tramite il **file di mappatura** ("Acqua" → Aqua).
- "Acqua: Flusso" e "Mens — Sesto Senso" vanno proposti come **rami evoluti** della skill di sfera, non come sfere nuove.
- "Gravità" non è nel catalogo: va segnalata, non indovinata.
- `spheres: ["Vis"]` sugli incantesimi diventa righe della tabella di relazione, con `grado_richiesto` NULL.

---

## D4-T — Status (parte tecnica)

Parte tecnica di **D4** ([DECISIONI_GAME_DESIGN.md](DECISIONI_GAME_DESIGN.md)), divisa nel riordino del 10/12/2026 senza cambiare il testo.

- **Test:** non può esistere un "veleno" dentro un incantesimo che non sia lo status Veleno del catalogo.
**Transizione**
- I campi della `Mech` (`status`, `costi.status`, `diventa`) restano dove sono; cambia solo il contenuto, da nome a id.
- Le API accettano ancora il nome e lo risolvono in id in **un unico punto**. Nel motore circolano solo id.

**Migrazione**
- `STATUS` di `status_catalog.py` diventa il seed del catalogo.
- Gli status liberi trovati nei dati vanno **elencati**. Per ciascuno l'autore decide se è uno status esistente, un derivato, uno nuovo oppure va tolto.
- I nomi che differiscono per maiuscole o grafia vanno nel file di mappatura, non fusi in automatico.
- **Gli scontri vanno chiusi prima della migrazione**: lo storico resta un'istantanea.

---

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

---

## D6-T — Classi, razze e ogni contenuto del mondo: catalogo aperto (parte tecnica)

Parte tecnica di **D6** ([DECISIONI_GAME_DESIGN.md](DECISIONI_GAME_DESIGN.md)), divisa nel riordino del 10/12/2026 senza cambiare il testo.

**Niente elenchi nel codice**
- `rules.CLASSES`, `RACE_TEMPLATES`, `RACES_KNOWN` e i preset YAML diventano dati iniziali, non l'autorità su cosa esiste.
- Niente Literal o enum per questi contenuti in `schemas.py` e `types.ts`: il frontend li legge dalle API.
  - I codici si prendono dai dati attuali, senza rinominarli.
  - `char_fede` usa un flag. La regex con l'elenco dei codici va eliminata.
**Migrazione**
- Le voci fuori catalogo ("Faro della Civiltà", "Domatore", "Monaco") vanno **elencate**; l'autore decide se sono nuove, alias o da correggere.
- Le varianti di una razza vanno nel file di mappatura come alias.
- `Character.classe` e `profile.razza` diventano id solo dopo la decisione. Finché una voce è in attesa, il dato originale resta intatto e leggibile.

**Prima di implementare:** elencare tutte le formule derivate e i punti del motore che usano statistiche diverse dalle quattro chiuse (FIN, AUT, FED, KI…). Per ciascuno l'autore decide se diventa un flag, una dipendenza facoltativa o va rimosso → [INVENTARI.md](INVENTARI.md).

---

## D7 — Import Excel: rimosso

- **Rimosso e non riscritto.** Si eliminano la rotta, il codice di importazione e i componenti frontend che lo usano.
- I test che dipendono dai `.xlsx` reali vanno **elencati prima di toccarli**, perché alcuni potrebbero verificare anche altro → [INVENTARI.md](INVENTARI.md).
- Nessuna funzione sostituisce più per intero le liste di un PG. Il PATCH completo del Master è l'unico punto con questo rischio e va corretto perché conservi gli id.

---

## D9-T — Statistiche emergenti, risorse, Fede, modificatori e titoli (parte tecnica)

Parte tecnica di **D9** ([DECISIONI_GAME_DESIGN.md](DECISIONI_GAME_DESIGN.md)), divisa nel riordino del 10/12/2026 senza cambiare il testo.

- **Import Excel.** I test sostitutivi si scrivono prima di eliminare quelli vecchi. I due `.xlsx` reali si cancellano.

---

## D10-T — Grado con rami evoluti (risposta ad A1) (parte tecnica)

Parte tecnica di **D10** ([DECISIONI_GAME_DESIGN.md](DECISIONI_GAME_DESIGN.md)), divisa nel riordino del 10/12/2026 senza cambiare il testo.

**Nel codice.** Tre funzioni separate: grado complessivo di una radice, grado di un nodo, verifica di padronanza. Prima di implementare vanno elencati tutti i punti che chiamano `sphere_grade`, con la lettura proposta per ciascuno: decide l'autore → [SCHEMA.md](SCHEMA.md) §7.

---

## D13-T — Principio: proposta e decisione (parte tecnica)

Parte tecnica di **D13** ([DECISIONI_GAME_DESIGN.md](DECISIONI_GAME_DESIGN.md)), divisa nel riordino del 10/12/2026 senza cambiare il testo.

  - un contenuto strutturato e validato per tipo, con ogni riferimento per id (oggi `meta.skill` contiene un nome: va corretto);

---

## D15-T — Tempo e rigenerazione (risposta ad A5) (parte tecnica)

Parte tecnica di **D15** ([DECISIONI_GAME_DESIGN.md](DECISIONI_GAME_DESIGN.md)), divisa nel riordino del 10/12/2026 senza cambiare il testo.

  - Nessun timer, nessun processo in background, nessun uso dell'ora reale.
- **Reazioni al tempo**: ogni reazione è una funzione separata, registrata sull'operazione.
  - Ora se ne implementano due: rigenerazione delle risorse; durata degli status (scala e, a zero, lo status scade).
  - Si devono poter aggiungere senza toccare l'operazione, ma non ora: avanzamento delle abilità (farming, studio), scontri ripetuti nei campi di caccia, effetti del riposo.

---

## D16-T — Miracoli e Fede (risposta ad A6) (parte tecnica)

Parte tecnica di **D16** ([DECISIONI_GAME_DESIGN.md](DECISIONI_GAME_DESIGN.md)), divisa nel riordino del 10/12/2026 senza cambiare il testo.

  - La richiesta contiene la bozza, il dio per id e la motivazione narrativa del giocatore.
  - L'editor mostra un'anteprima della potenza per alcuni valori di Fede (0, 100, 500, 1000).
  - I test verificano la formula con valori definiti nel test, non i numeri del seed: Fede assente → `a`; Fede 0 → `a`; Fede 1000 con `a = 50`, `b = 0,1` → 150.
- **Prima di implementare**: mostrare come `char_fede` è usata oggi e proporre a quale valore della `Mech` corrisponde la potenza, anche per un miracolo con più effetti numerici → [SCHEMA.md](SCHEMA.md) §9.

---

## D18-T — Talenti, classi, concessioni e rarità (risposta ad A8) (parte tecnica)

Parte tecnica di **D18** ([DECISIONI_GAME_DESIGN.md](DECISIONI_GAME_DESIGN.md)), divisa nel riordino del 10/12/2026 senza cambiare il testo.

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
- **Da non fare adesso**: punti talento, mercato, assegnazione per livello, class up, libri abilità, effetti meccanici dei talenti.

---

## D19 — Creature (risposta ad A9)

Per il momento si crea il **contratto delle creature come entità**: definizione nel catalogo (il bestiario) e istanza, così che anche una creatura sia un portatore di status come PG e PNG. Il contratto è lo schema ([SCHEMA.md](SCHEMA.md) §4.6b); l'uso nello scontro arriva quando lo si implementa.

---

## D21 — Colonna `titoli` delle statistiche (risposta ad A11)

**La verità del dato sta nelle entità.** Le schede verranno rigenerate: la colonna `titoli` non si ricostruisce né si riconcilia. Il contributo dei titoli si calcola dai titoli posseduti; se un valore di oggi non torna, vale quello calcolato.

---

## D22 — Storico d'uso (risposta ad A12)

Parte vuoto dalla migrazione. Gli scontri passati restano consultabili come istantanee ma non alimentano le passive.

---

## D23 — SQL nelle migrazioni (risposta ad A13)

Eccezione unica a "niente SQL grezzo": istruzioni **PRAGMA** (attivare le FK, `foreign_key_check`), solo nella cartella delle migrazioni e nel listener delle FK. `test_security.py` la verifica; qualunque altro SQL grezzo resta vietato.

---

## D24 — Stati delle richieste di decisione (risposta ad A14)

Si riusano gli stati esistenti: in attesa = `aperta` o `in_esame`; accettata e accettata modificata = `risolta`, distinte dall'esito strutturato; rifiutata = `respinta`. `ritirata` vale solo per le richieste scritte da un giocatore, non per quelle del sistema.

---

## D27-T — Potenza dei miracoli nella meccanica (risposta ad A17) (parte tecnica)

Parte tecnica di **D27** ([DECISIONI_GAME_DESIGN.md](DECISIONI_GAME_DESIGN.md)), divisa nel riordino del 10/12/2026 senza cambiare il testo.

- **Conversione dei miracoli esistenti, senza cambiarne l'effetto**:
  - valore principale `V` → `a = V`, `b = V / 100`, effetto al 100% (riproduce il vecchio `× (1 + Fede / 100)`);
  - ogni altro valore numerico `Vi` → percentuale `Vi / V`;
  - durate e conteggi non si convertono: restano fissi. I casi in cui oggi la Fede scala qualcosa che non è danno o cura sono in [SCHEMA.md](SCHEMA.md) §9.

---

## D35 — Nei primi passi del rilascio

- Il PATCH completo del Master deve conservare gli id.
- La visibilità delle quest non deve dipendere dal nome del PG cercato in un testo (`journal.py:216`).

---

## D36 — «Gravità» è Spatium

La skill di sfera «Gravità» di Eric è Spatium, scritta male. Al passo 7 si collega alla conoscenza della sfera Spatium.

---

## D43-T — Le cariche sono risorse emergenti, non status (parte tecnica)

Parte tecnica di **D43** ([DECISIONI_GAME_DESIGN.md](DECISIONI_GAME_DESIGN.md)), divisa nel riordino del 10/12/2026 senza cambiare il testo.

- Campo facoltativo di sola presentazione: barra oppure contatore a tacche.

---

## D44 — Grafie diverse dello stesso status

«veleno» scritto minuscolo è il Veleno del catalogo: i nomi scritti da ora in poi si confrontano ignorando maiuscole, accenti e spazi doppi.

---

## D47 — Durate suggerite proposte

Gli status di partenza ricevono durate suggerite proposte da chi implementa (seed provvisorio, D26), modificabili dall'editor.

---

## D52-T — Un solo elenco di status (parte tecnica)

Parte tecnica di **D52** ([DECISIONI_GAME_DESIGN.md](DECISIONI_GAME_DESIGN.md)), divisa nel riordino del 10/12/2026 senza cambiare il testo.

- Verificato il 24/11/2026: nei dati reali nessuna plancia ha effetti, quindi non c'è niente da convertire.

---

## D55-T — Chi tocca gli status (parte tecnica)

Parte tecnica di **D55** ([DECISIONI_GAME_DESIGN.md](DECISIONI_GAME_DESIGN.md)), divisa nel riordino del 10/12/2026 senza cambiare il testo.

- L'istanza registra l'origine: l'abilità usata e chi l'ha usata.
- Il permesso si verifica nelle rotte del server, non solo nascondendo i pulsanti. Un giocatore usa solo le abilità che il suo PG possiede. Un test verifica che un giocatore che chiama direttamente le operazioni sugli status riceve un rifiuto.

---

## D59 — Le abilità di oggi non si convertono

I dati dei personaggi verranno azzerati quando il programma sarà ospitato su un server. Quindi:
- le 139 abilità scritte oggi sulle schede (93 skill e 46 attive o incantesimi, su Kelvin, Eric, Corax, Kyle e Lock) **non si convertono** e non si ricreano: nessuna proposta di conversione, nessun file di mappatura;
- un'abilità che non è nel catalogo nuovo **non si usa**: né in scontro né da «Usa abilità». Quelle vecchie restano al più leggibili sulla scheda finché le colonne non si contraggono;
- vale lo stesso principio per i passi successivi (titoli, talenti, classi, razze): si costruisce il catalogo e l'editor, i dati di oggi non si trasformano.

---

## D68 — Il Bestiario propone livello e rarità all'incontro

Risponde alla domanda dell'editor del catalogo. Quando aggiungi una creatura a un incontro, il livello di base e la rarità della specie arrivano già scritti nella riga; li puoi cambiare e valgono per quell'esemplare.

---

## D75 — I talenti li crea il Master dall'editor

Risponde alla domanda 1 del passo 10. Il catalogo dei talenti parte vuoto e resta senza seed: il Master li crea uno per uno da Mondo → Catalogo → Talenti. I talenti scritti oggi sulle schede non si convertono (D59).

---

## D78 — Le abilità iniziali delle classi le crea il Master

Risponde alla domanda 1 del passo 11. «Attacco Possente», «Dardo Magico», «Colpo Furtivo» e «Cura Minore» non entrano nel seed. Il Master le crea in Mondo → Abilità e le aggiunge alla classe in «Che cosa concede», «una volta». Finché non lo fa le classi non concedono nulla.

---

## D82-T — Una fonte non porta modificatori diretti: un bonus è una passiva concessa (parte tecnica)

Parte tecnica di **D82** ([DECISIONI_GAME_DESIGN.md](DECISIONI_GAME_DESIGN.md)), divisa nel riordino del 10/12/2026 senza cambiare il testo.

**Migrazione.**
- I modificatori diretti che esistono su classi, razze, titoli e talenti diventano passive concesse. I nomi generati vanno proposti all'autore, che li rivede.
**Comodità.** Nell'editor di una fonte, scrivere un bonus semplice («+5 Forza») può creare la passiva e la concessione in un solo gesto. È un'agevolazione dell'interfaccia: nel modello esiste solo la passiva.

---

## D99-T — La sintesi di due rami (solo contratto) (parte tecnica)

Parte tecnica di **D99** ([DECISIONI_GAME_DESIGN.md](DECISIONI_GAME_DESIGN.md)), divisa nel riordino del 10/12/2026 senza cambiare il testo.

**Da fare adesso.** Solo lo schema: una definizione di abilità deve poter avere più di un genitore. Le funzioni che risalgono gli antenati devono reggere più rami senza contare due volte l'antenato comune.

---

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

---

## D113-T — Lo status agisce in proprio; precedenza fra effetti in corso e permanenti; anatomia di una fonte; Re dei Giochi (parte tecnica)

Parte tecnica di **D113** ([DECISIONI_GAME_DESIGN.md](DECISIONI_GAME_DESIGN.md)), divisa nel riordino del 10/12/2026 senza cambiare il testo.

**Proposte di costruzione** (chieste dall'autore; **confermate da D134**):
- *Contributo.* Un bersaglio nuovo dei modificatori, «contributo di una statistica» (`statistica_id`, FK), con due parametri: `fattore` (moltiplica il contributo; base 1) e `divisore` (sostituisce il divisore della formula; vuoto = quello della formula). Contributo = valore × fattore / divisore. «Re dei Giochi»: `imposta fattore = 2`. Status «All In»: `imposta divisore = 1` e `imposta fattore = 1` (in corso, prevale sul fattore 2 permanente). Status «Sfortuna»: `imposta divisore = 1` e `imposta fattore = −1`. Ogni formula dichiara per ogni termine la statistica e il suo divisore (`formula_termine`), quindi vale per qualunque statistica e derivata.
- *Alla scadenza applica.* Due colonne sullo status: `alla_scadenza_status_id` (FK a uno status del catalogo) e `alla_scadenza_secondi`. Quando un'istanza **scade** per durata, lo stesso portatore riceve il nuovo status con quella durata. Rimossa prima del tempo (a mano, dissolta) non applica nulla.

---

## D115-T — «Al lancio» su una passiva senza condizione: ogni azione, con avviso (parte tecnica)

Parte tecnica di **D115** ([DECISIONI_GAME_DESIGN.md](DECISIONI_GAME_DESIGN.md)), divisa nel riordino del 10/12/2026 senza cambiare il testo.

- Quando si salva una passiva così, l'editor avvisa in chiaro: «questo effetto si aggiungerà a ogni azione del personaggio». Avviso, non blocco.
- Creando l'abilità come ricompensa di un ciclo, l'editor propone già selezionata la condizione «usando questa abilità o un suo discendente», modificabile e rimovibile.

---

## D116-T — Il tetto di critico e blocco non guarda la fonte (parte tecnica)

Parte tecnica di **D116** ([DECISIONI_GAME_DESIGN.md](DECISIONI_GAME_DESIGN.md)), divisa nel riordino del 10/12/2026 senza cambiare il testo.

- Salvando un'abilità che modifica il tetto, l'editor avvisa: «questa abilità supera un limite del gioco». Avviso, non blocco.
- Il test «uno status che prova a modificare il tetto → rifiutato» si toglie.

---

## D118 — Un campo tolto risponde 422 a tutti

Risponde alla domanda 10 di «Dopo D107–D112». Come oggi: 422 per giocatore e Master, con il messaggio che dice dove si fa ora la stessa cosa.

---

## D120-T — Il pezzo «effetto aggiunto» sull'istanza di uno status (parte tecnica)

Parte tecnica di **D120** ([DECISIONI_GAME_DESIGN.md](DECISIONI_GAME_DESIGN.md)), divisa nel riordino del 10/12/2026 senza cambiare il testo.

- Per id, con chiavi esterne. Schema proposto in PIANO_D113 §4.6 (tabelle `aggiunta_status` e `status_istanza_aggiunta`).

---

## D121-T — Il dato di un comportamento sta sull'abilità, è una lista ed è obbligatorio (parte tecnica)

Parte tecnica di **D121** ([DECISIONI_GAME_DESIGN.md](DECISIONI_GAME_DESIGN.md)), divisa nel riordino del 10/12/2026 senza cambiare il testo.

**Editor.** Un'abilità di questo tipo si crea in un gesto, scegliendo il comportamento e il dato, anche derivandola da un'abilità esistente.
**Migrazione.** Se nei dati esistono abilità con un comportamento privo del dato richiesto, si elencano all'autore. Non si completano e non restano attive.

---

## D122-T — Status che si escludono: la regola di ramo (parte tecnica)

Parte tecnica di **D122** ([DECISIONI_GAME_DESIGN.md](DECISIONI_GAME_DESIGN.md)), divisa nel riordino del 10/12/2026 senza cambiare il testo.

**Migrazione.**
- Il campo categoria sparisce: ogni categoria diventa uno status capostipite e i suoi status ne diventano derivati. «Forma» vale «no». **La conversione si propone all'autore prima di eseguirla.**
- Si elencano all'autore gli alberi di status esistenti e, per ciascuno, se con queste regole il comportamento cambia rispetto a oggi.
- **Conversione confermata dall'autore il 26/11/2026**: [PROPOSTA_D122.md](archivio/PROPOSTA_D122.md). Il campo `categoria` sparisce; «Forma» dichiara `unibile` = no; l'operazione `trasforma` sparisce (una trasformazione è l'applicazione di uno status derivato da «Forma»); gli status possono avere più genitori (`status_genitore`).

---

## D151 — A chi è intestata una richiesta aperta da sola

Punto 7.
- Una richiesta che il programma apre da solo (D139) è intestata, in mancanza d'altro, al primo Master.
- Chi la apre può indicare un altro Master: la richiesta eredita l'id di quel Master.

---

## D155 — Il flag «originario» dei dei si toglie

Punto 3. È originario il dio il cui dominio non ha genitore: lo dice l'albero dei domini (D152). Il campo `originario` si toglie.

---

## D156 — Dio e dominio si archiviano separati, con avviso e proposta

Punto 4.
- Dio e dominio si archiviano e si ripristinano separatamente.
- Archiviando o ripristinando un dio, l'editor avvisa e propone di fare lo stesso con il suo dominio; e viceversa. Decide il Master.

---

## D161-T — Il denaro è un oggetto con quantità; il valore è un pezzo, per ora solo contratto (parte tecnica)

Parte tecnica di **D161** ([DECISIONI_GAME_DESIGN.md](DECISIONI_GAME_DESIGN.md)), divisa nel riordino del 10/12/2026 senza cambiare il testo.

- Le colonne `corone` e `scellini` della scheda spariscono. Gli inventari di oggi non si allineano: si azzerano con il resto dei dati dei personaggi (D59).

---

## D178 — La categoria di un oggetto è facoltativa

Domanda 8 sugli oggetti. Conferma D6 e D159.
- Un oggetto si salva anche senza categorie: bastano id e nome.

---

## D196 — Chi vede una richiesta

Punto non deciso di richieste. Conferma il programma.
- La richiesta di specializzazione è indirizzata al giocatore del PG; chi ha scritto una richiesta la ritrova da leggere quando cambia; il Master vede tutte le richieste aperte. Nessun altro avviso.

---

## D197 — Richieste uguali e tetti

Punto non deciso di richieste. Conferma il programma.
- Una combinazione identica ancora in attesa non si ripete; una sola proposta di evoluzione in attesa per abilità; ogni giocatore ha un tetto di richieste aperte e giornaliere.

---

## D224-T — Un solo gesto: chi usa quale abilità su quali bersagli, stimato o applicato (parte tecnica)

Parte tecnica di **D224** ([DECISIONI_GAME_DESIGN.md](DECISIONI_GAME_DESIGN.md)), divisa nel riordino del 10/12/2026 senza cambiare il testo.

- Il Simulatore di oggi è la stima di questa operazione; «Usa abilità» della plancia e l'uso di un oggetto sono la sua applicazione.

---

## D255 — Promemoria e diario

- Sulla plancia del Master un promemoria discreto delle missioni aperte, con gli obiettivi da spuntare.
- Diario e missioni sono legati ma non esclusivi: nel diario il giocatore scrive quello che vuole; un rimando a una missione è per id, mai per nome.

---

## D263 — Le partecipazioni chiuse restano come storia

- Eliminato un PG, un gruppo o una missione, le partecipazioni chiuse e i loro resoconti restano.

---

## D275-T — La rarità di una missione è necessaria (parte tecnica)

Parte tecnica di **D275** ([DECISIONI_GAME_DESIGN.md](DECISIONI_GAME_DESIGN.md)), divisa nel riordino del 10/12/2026 senza cambiare il testo.

Domande del passo 2 delle missioni (01/12); le altre quattro ipotesi dell'agente vanno bene (editor in Campagna, promemoria in «Altro» sul telefono, ricompense fra le voci che si danno, orologio «Giorno N» con lo zero all'apertura).

---

## D283 — La tab delle missioni ha le sue sezioni

- Nella tab «Missioni» della scheda: una sezione per le aperte, una per le chiuse e una per le offerte, ognuna con il suo numero.

---

## D327 — I menu propongono solo le valute

- Dove si sceglie una moneta (la moneta di un regno, le due monete di un cambio, la moneta di conto) il menu propone solo gli oggetti della categoria Valori e delle sue sotto categorie (D325), non tutto il catalogo.

---

## D339 — «Lanterne di Valeria» e «Gilda dei Conciatori» non valgono più

- I due gruppi scritti a mano sulle schede non sono più validi: la gilda di Eric e la reputazione di Kelvin verso di loro si tolgono, dai dati veri e da quelli di esempio (dove Eric è il Capo dell'Eclissi).

Disegno delle maledizioni con l'autore (02/12). L'autore: «Una maledizione è generalmente uno status negativo che concede anche dei bonus inaspettati. […] non sono soggette alla dipendenza da sfere o da domini divini, essendo in qualche modo figlie di qualcosa di più antico. […] nel gergo comune è maleficio tutto ciò che arreca danno magico e la cui origine non può essere ricollegata a sfere o domini.»

---

## D343 — Bonus e malus di oggi diventano descrizione

- Le maledizioni scritte sulle schede diventano status del ramo; nome, descrizione, bonus e malus vanno nella descrizione. I modificatori e le abilità concesse il Master li aggiunge a mano quando vuole che il programma li applichi.

Disegno di specie e famigli con l'autore (02/12). Completa D205.

---

## D349 — I famigli di oggi diventano esemplari

- Specie e abilità scritte sulle schede nascono come **abbozzi** (D6) con il loro nome; i famigli diventano esemplari legati al PG, con livello e abilità (grado e avanzamento) di oggi. Le passive scritte vanno in descrizione.

L'autore (02/12): «immaginalo proprio come un sistema di pet monster in stile Pokémon […] per evitare il flood di entità in uno scontro lo ancoriamo in maniera emergente a stats di controllo».

---

## D355 — Import ed export JSON del catalogo

L'autore (02/12, al ritorno, sulle domande dello studio dell'inserimento): sì, import ed export.

- Il catalogo si **esporta** in un file JSON e si **importa** da un file JSON. L'import fa prima una **prova a secco** (che cosa crea, che cosa cambia, che cosa non trova), risolve i nomi in id e crea come **abbozzi** (D6) le voci a cui si rimanda e che mancano.
- Serve a inserire i dati in blocco (anche con un agente) e a portare sul server il catalogo inserito in sviluppo, che D59 azzera al rilascio. D7 resta: riguardava l'Excel delle schede.
- Regole in [REGOLE/import_export.md](REGOLE/import_export.md); scelte tecniche 4500–4513.

---

## D356 — Uno status si crea al volo dall'editor delle meccaniche

- Come classi, razze e specie: scrivendo un nome che non esiste nell'editor delle meccaniche nasce uno status **abbozzo** con nome e polarità, che si completa poi nel catalogo. Sostituisce l'obbligo di D4 di crearlo prima nel catalogo. *Estesa l'11/12 (P10 di DA_RIVEDERE), da confermare: lo status nasce allo stesso modo, neutro, anche dall'editor delle concessioni. Per tornare indietro si toglie «status» da `creaTipi` in `components/ConcessioniEditor.tsx`.*

---

## D357 — La Forgia chiede solo il nome

- I wizard Classe, Razza e Titolo chiedono solo il nome, come il Catalogo (D6); gli altri campi sono facoltativi. L'abilità iniziale di una classe diventa una **concessione** vera, non testo.

---

## D358 — Un innesco solo per tutti i sistemi

- Un'unica tabella di inneschi (quando scatta, ogni quanto) con un **effetto che è un'azione verso un'entità per id**: cambia una reputazione, cambia una statistica di regno, applica uno status, apre una missione, … `innesco_regno` e `innesco_reputazione` si convertono. I sistemi nuovi (missioni segrete, maledizioni, pet) non aggiungono tabelle: aggiungono azioni.

---

## D360 — Un elenco unico «Da completare» per il Master

- Oltre al contatore di ogni elenco del catalogo, una pagina unica raccoglie tutto ciò che aspetta: gli abbozzi di ogni tipo e le descrizioni che aspettano i loro pezzi (bonus e malus delle maledizioni, D343; passive dei pet, D349). Ogni riga apre la voce nel suo editor.

---

## D362 — Le maledizioni di PNG e creature

- La stessa vista della tab «Maledizioni» del PG (dai, visibile o nascosta, ✕ con conferma) si riusa nella scheda del PNG e dell'esemplare.

---

## D367 — La memoria del catalogo vale anche fra le richieste

- La memoria delle definizioni del catalogo (giro TRIZ 5) resta fra una richiesta e l'altra, con un controllo che la butta quando il DB cambia da fuori dall'app (`PRAGMA data_version` per connessione, oltre al contatore delle scritture del catalogo). Le risposte devono restare identiche.

---

## D368-T — Le etichette sono voci del catalogo, e l'editor delle meccaniche sceglie ogni voce per id (parte tecnica)

Parte tecnica di **D368** ([DECISIONI_GAME_DESIGN.md](DECISIONI_GAME_DESIGN.md)), divisa nel riordino del 10/12/2026 senza cambiare il testo.

- Nell'editor delle meccaniche si scelgono per id, con lo stesso campo di ricerca degli status (D356), anche il tipo di danno, la statistica, la sfera, la risorsa, le abilità citate (dopo quale abilità, combo, fusione) e la specie evocata. Le condizioni «è del tipo» e «è della taglia» restano testo (4660).

---

## D369-T — I dadi del tavolo dei giocatori sono una regola del Master (parte tecnica)

Parte tecnica di **D369** ([DECISIONI_GAME_DESIGN.md](DECISIONI_GAME_DESIGN.md)), divisa nel riordino del 10/12/2026 senza cambiare il testo.

- Ogni tiro dato a mano resta segnato nel registro («Tiri dati a mano: …»), del Master come del giocatore, così si vede quali risultati vengono dal tavolo.
- Nato dal giro TRIZ del 03/12/2026 sull'harness per l'LLM: un client (anche un LLM che agisce per un giocatore) non deve potersi scegliere il tiro massimo, se il Master non lo vuole. Scelte tecniche 4900–4909.

---

## D374 — L'interfaccia del Master sulla visione: «rivela a…», «guarda come»

L'autore (04/12), sul passo 5 di D354:

- **Una pagina e dei pulsanti**: la pagina «Visione» (Mondo) elenca tutte le righe scritte, con i filtri, e permette di aggiungerle, cambiarle, toglierle e chiedere «Perché vede così?». Accanto a PNG, combattenti, legami, missioni e relazioni fra regni un pulsante «Rivela a…» apre la stessa finestra, già sul dato.
- **Un solo «guarda come»**: un selettore di PG nella barra del Master, con un avviso sempre visibile («Guardi come Kelvin»), vale per ogni pagina che lo sa fare (scontro e gesto, legami, missioni, regni) e si toglie con un clic.
- **Le spunte di oggi restano** («Alcuni» sui legami, rivela/nascondi i segreti, «chi conosce» nelle missioni, «pubblica» sulle relazioni): scrivono le stesse righe, che la pagina «Visione» mostra.

---

## D376-T — I famigli, passo 2: il modello (parte tecnica)

Parte tecnica di **D376** ([DECISIONI_GAME_DESIGN.md](DECISIONI_GAME_DESIGN.md)), divisa nel riordino del 10/12/2026 senza cambiare il testo.

- **La stalla è una misura**: una misura del catalogo con il flag «posti per pet»; un possedimento con quella misura sopra 0 è una stalla con quei posti. I modificatori delle misure la danno o la alzano, come ogni misura.

---

## D384 — Il calendario, passo 4: la vista

L'autore (04/12), sul passo 4 dello studio del calendario ([STUDIO_CALENDARIO.md](STUDIO_CALENDARIO.md)):

- **Una pagina e un riquadro**: la pagina «Calendario» con mese, settimana e agenda (per il Master in Campagna, per il giocatore nel Diario, con un suo PG), e sulla plancia del Master e su quella del PG un riquadro compatto «Prossimamente» con le prossime voci e il conto alla rovescia, che apre la pagina.
- **La settimana è quella del calendario mostrato**; un calendario senza giorni della settimana (Aethermoor oggi) la conta di 7 giorni dal primo del mese (1–7, 8–14…, l'ultima più corta), e il suo mese si dispone su 7 colonne.

---

## D387 — Il calendario, passo 6: le porzioni e il confronto

L'autore (04/12), sul passo 6 dello studio del calendario ([STUDIO_CALENDARIO.md](STUDIO_CALENDARIO.md)):

- **La finestra di una porzione è fissa o relativa all'adesso**: dal giorno X al giorno Y, oppure «gli ultimi N giorni e i prossimi M», che seguono l'orologio. «Dall'ultima sessione» verrà con il passo 8.
- **Il confronto è un riepilogo per entità**: per ogni entità, affiancate le due porzioni, quante voci per genere e i delta che le fonti conoscono (la reputazione, i possedimenti passati di mano, le missioni aperte e chiuse), con la differenza.
- **Un obiettivo spuntato ricorda l'ora di gioco della spunta**, da adesso in poi: diventa una voce del calendario e conta nel confronto. Quelli già spuntati restano senza.
- **Porzioni e confronto sono solo del Master**, che può guardare anche come un PG (ciò che il PG sa).

---

## D389 — Il calendario, passo 8: le sessioni con l'ora di gioco, il diario datato

L'autore (04/12), sul passo 8 dello studio del calendario ([STUDIO_CALENDARIO.md](STUDIO_CALENDARIO.md)); C11, D380:

- **Una porzione può essere una sessione del tavolo**, scelta per numero, oppure **«l'ultima»**, che segue sempre la sessione in corso: dall'ora di gioco a cui è cominciata all'inizio della successiva (o ad adesso).
- **La data di gioco di una pagina del diario** è l'ora di adesso quando la si scrive, e **l'autore la può correggere** (per raccontare un giorno passato).
- **L'inizio di ogni sessione è una voce del calendario**, vista da tutti, Master e giocatori.
- **Le sessioni già giocate**: quella in corso prende l'ora di adesso; **il Master può scrivere o correggere l'ora d'inizio di ogni sessione**, anche passata.

---

## D394-T — L'apoteosi: il fine gioco orizzontale, lo stato di Apoteosi (parte tecnica)

Parte tecnica di **D394** ([DECISIONI_GAME_DESIGN.md](DECISIONI_GAME_DESIGN.md)), divisa nel riordino del 10/12/2026 senza cambiare il testo.

- *Come è fatto (revisione 0096).* Il tetto di tre era solo nel programma (Forgia, richiesta, router delle abilità): nessuno schema cambia. Il rischio % della meccanica entra nei punti del backlash come fattore «meccanica» (rischio / percentuale per punto) prima dei modificatori, così un modificatore vale su tutto il rischio e «imposta 0» lo azzera senza un caso a parte nel motore; effetto voluto (stessi punti, D391): la gravità cresce di rischio / percentuale.

---

## D395-T — Il Mana sul grado, l'esito deciso dalla fascia, il tetto (parte tecnica)

Parte tecnica di **D395** ([DECISIONI_GAME_DESIGN.md](DECISIONI_GAME_DESIGN.md)), divisa nel riordino del 10/12/2026 senza cambiare il testo.

- *Come è fatto (revisione 0097).* Scelte tecniche 5130–5146.

---

## D396-T — La teoria al Grado X è un nodo dell'albero della sfera, con i suoi gradi (parte tecnica)

Parte tecnica di **D396** ([DECISIONI_GAME_DESIGN.md](DECISIONI_GAME_DESIGN.md)), divisa nel riordino del 10/12/2026 senza cambiare il testo.

- *Come è fatto (revisione 0098).* Scelte tecniche 5150–5155.

---

## D397-T — Il Mago nasce con Vis e il Dardo arcano (parte tecnica)

Parte tecnica di **D397** ([DECISIONI_GAME_DESIGN.md](DECISIONI_GAME_DESIGN.md)), divisa nel riordino del 10/12/2026 senza cambiare il testo.

- *Come è fatto (revisione 0098).* Scelte tecniche 5156–5160.

---

## D398-T — Il nucleo magico è una skill del catalogo con i suoi gradi (parte tecnica)

Parte tecnica di **D398** ([DECISIONI_GAME_DESIGN.md](DECISIONI_GAME_DESIGN.md)), divisa nel riordino del 10/12/2026 senza cambiare il testo.

- *Come è fatto (revisione 0098).* Scelte tecniche 5161–5164.

---

## D407-T — Il contenuto di partenza si gioca (parte tecnica)

Parte tecnica di **D407** ([DECISIONI_GAME_DESIGN.md](DECISIONI_GAME_DESIGN.md)), divisa nel riordino del 10/12/2026 senza cambiare il testo.

- Il seme dei DB nuovi e la migrazione dei DB esistenti sono lo stesso.
- *Come è fatto (revisione 0100).* Scelte tecniche 5254–5258.

---

## D410 — I numeri del gioco sono regole

L'autore (04/12), dal rapporto TRIZ (C2):

- **Ogni numero di regola ancora scritto nel codice diventa una riga di `regola`** (D26), letta mentre il programma gira. Il valore di partenza è quello di oggi: nulla cambia al tavolo finché il Master non lo cambia.
- Sono 47 regole nuove: il costo, il tempo e la ricarica degli incantesimi, il livello massimo di lancio, la metamagia per sfera e la sintonia delle zone; il costo e il grado dei miracoli; la morte (livello protetto, livelli persi, con la tracotanza); la creazione e il level up; il danno e la vita delle creature, le taglie; la scala del livello di chi non ha statistiche; le fasce di difficoltà e i tiri del bottino della Forgia; il critico e i limiti del colpire del motore, il danno di un incantesimo senza formula.
- *Rivista da D461–D463: durata del turno, tabelle di nomi e valori del motore sono dati.* **Restano nel codice**, perché non sono numeri di una regola ma il telaio o un vocabolario: la durata del turno (l'impalcatura del tempo, D15), i limiti di lunghezza del nome e i tetti tecnici, le tabelle di nomi (gradi di potere, profili di bottino, zone magiche, linee di potere, metamagie, scala del favore), i valori predefiniti del motore. Restano domande per l'autore.
- *Come è fatto (revisione 0101).* Scelte tecniche 5300–5309.

---

## D411 — Via il mock del frontend

L'autore (04/12), dal rapporto TRIZ (C3):

- **Il frontend parla solo con il backend**: tolti `src/api/mock.ts`, `.env.mock` e `npm run dev:mock`. Il mockup resta come archivio di riferimento visivo.
- *Come è fatto.* Scelta tecnica 5305.

---

## D412 — Le derivate sono catalogo

L'autore (04/12), dal rapporto TRIZ (C1):

- **Le statistiche derivate** (carico, evasione, precisione, difesa, critico, lettura, furtività…) **sono voci di un catalogo**, `derivata`, con la formula come dato: un albero di espressione, mai testo eseguito.
- Il seme riscrive le 20 derivate di prima con gli stessi numeri e gli stessi testi.
- Il Master aggiunge o cambia una derivata scrivendo il catalogo (l'import JSON, D355): vale da subito.
- *Come è fatto (revisione 0101).* Scelte tecniche 5310–5319.

---

## D413 — Le rarità sono catalogo

L'autore (04/12), dal rapporto TRIZ (C9):

- **La scala delle rarità è una tabella**, `rarita`: chiave, nome, ordine e i numeri che porta (danno base delle armi, moltiplicatore delle creature, ultimo livello per cui è la rarità tipica di un'arma).
- Le colonne `rarita` delle altre tabelle la indicano. Una rarità nuova vale subito ovunque.
- Il seme sono gli otto gradini di oggi.
- *Come è fatto (revisione 0101).* Scelte tecniche 5320–5325.

---

## D414 — Il seme è un catalogo JSON

> **Completata da D467** (05/12): il seed di un DB nuovo importa le voci dal file, con i loro id.

L'autore (04/12), dal rapporto TRIZ (C4):

- **Il catalogo di partenza di un DB nuovo è un file solo**, `backend/app/seme/catalogo.json`, nel formato dell'import JSON (D355): voci, combinazioni fra status, regole, rarità, derivate.
- Il seed di un DB nuovo e la revisione 0101 leggono da lì regole nuove, rarità e derivate. Un test prova che il seed di un DB nuovo coincide con il file.
- Il file serve anche all'hosting (D59): si importa su un DB vuoto.
- *Come è fatto.* Scelte tecniche 5330–5334.

---

## D415 — Prima dell'hosting: una revisione unica e il portatore unico

L'autore (04/12), dal rapporto TRIZ (C5b, C6):

- **Prima dell'hosting le revisioni si comprimono in una revisione base unica**: D59 azzera i dati, e una catena di cento revisioni non serve a nessun DB.
- **Prima dell'hosting nasce una tabella `portatore` unica**: un id per ogni PG, PNG, esemplare, regno e organizzazione. Le tabelle di possesso lo indicano, invece di una colonna per tipo.
- Per ora è un piano, senza codice: [PIANO_PRIMA_DELL_HOSTING.md](archivio/PIANO_PRIMA_DELL_HOSTING.md).
- *Come è fatto.* Scelta tecnica 5340.

---

## D417 — Il livello di lancio non ha tetto nello schema

L'autore (05/12) — da prova al tavolo («Regole 5 dicembre», B2; applica D410):

- **Il livello di lancio più alto è la regola `magia_livello_massimo`**, non un 10 scritto nello schema o nelle richieste. Il Master che porta la regola a 12 crea incantesimi di livello 12.
- *Come è fatto (revisione 0102).* Scelta tecnica 5371.

---

## D419-T — Ogni cambio di regola lascia la sua traccia (parte tecnica)

Parte tecnica di **D419** ([DECISIONI_GAME_DESIGN.md](DECISIONI_GAME_DESIGN.md)), divisa nel riordino del 10/12/2026 senza cambiare il testo.

- **Cambiare una regola ritorna solo quella regola**, non l'elenco intero.
- *Come è fatto (revisione 0102).* Scelta tecnica 5375.

---

## D426 — Una voce nuova nasce con il nome e le poche scelte che la definiscono

L'autore (04/12) — «con le nuove regole un giro di semplificazione della creazione delle entità di catalogo»:

- **Una sola via per creare una voce del catalogo**, per ogni tipo (abilità e incantesimi, oggetti, creature, classi, razze, talenti, titoli, status, rarità, derivate, statistiche, risorse, sfere, dei, domini, etichette): il tipo, il nome e le poche scelte che la definiscono. Tutto il resto ha il suo valore di partenza.
- **Le voci si indicano e si salvano per id.** Per comodità di chi scrive a mano, su questa via un nome (o un altro nome) può stare al posto di un id: diventa l'id prima di arrivare al catalogo. Un nome che non indica nulla, o che indica più voci, è un errore che le elenca. Nessun nome si salva.
- **La risposta è la voce creata**, con i valori che vengono dalle regole già mostrati.
- **Un oggetto nasce in un solo gesto** con ciò che fa (statistiche, concessioni, bonus, uso).
- Le vie di prima (gli editor, la Forgia, le richieste, l'import) restano come sono.
- *Come è fatto.* Scelte tecniche 5400–5409.

---

## D427-T — Ciò che una regola sa calcolare non si scrive (parte tecnica)

Parte tecnica di **D427** ([DECISIONI_GAME_DESIGN.md](DECISIONI_GAME_DESIGN.md)), divisa nel riordino del 10/12/2026 senza cambiare il testo.

- *Come è fatto.* Scelte tecniche 5410–5419.

---

## D449-T — L'editor delle fasce del backlash (parte tecnica)

Parte tecnica di **D449** ([DECISIONI_GAME_DESIGN.md](DECISIONI_GAME_DESIGN.md)), divisa nel riordino del 10/12/2026 senza cambiare il testo.

- **Nessun dato nuovo**: sono il valore del flag della fascia sul suo status (D395) e le regole
  `backlash_fascia_<fascia>_max` (D391). Il motore legge gli stessi dati.
- **Si controlla tutto prima di scrivere**: il lancio fra 0 e 1, il danno da 0 in su, «a terra» sì o no, le soglie che
  salgono lungo la scala; l'ultima fascia (catastrofico) non ha soglia. Un errore non scrive nulla a metà.
- *Come è fatto.* Scelte tecniche 5485–5489.

---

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

---

## D462 — Le tabelle di nomi sono catalogo

L'autore (05/12), stessa risposta di D461:

- **I gradi di potere, i profili del bottino, le zone magiche, le linee di potere, le metamagie e la scala del
  favore** sono elenchi del catalogo, ognuno con la sua chiave, il suo nome e le sue righe in ordine.
- Il Master li cambia scrivendo il catalogo (l'import JSON, D355): valgono da subito. L'import non toglie mai un
  elenco.
- Il seme sono gli elenchi di prima, uguali.
- *Come è fatto (revisione 0106).* Scelte tecniche 5556–5562.

---

## D463 — Nel codice resta il telaio

L'autore (05/12), applica D461 e D462 («ogni numero di regola è un dato, mai una costante nel codice»):

- **Restano nel codice solo i nomi delle cose che il programma sa fare**: le chiavi delle tabelle e i campi delle loro
  righe, le statistiche di combattimento che il motore tiene, i campi delle meccaniche, le unità del tempo.
- **I numeri che quei pezzi usano sono dati**: una regola o una riga del catalogo.
- **I testi d'aiuto che citano un numero di regola lo leggono dalla regola**: la Forgia della magia dice il tempo di
  lancio, la ricarica, la metamagia di sfera e la sintonia con i numeri della campagna.
- *Come è fatto.* Scelte tecniche 5563–5569.

---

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

---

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

---

## D467 — Il seed legge il catalogo dal file del seme

L'autore (05/12) — «seme letto dal JSON (import che conserva gli id)»; rivede D414 (risponde alla domanda della scelta
5332):

- **Il catalogo di un DB nuovo viene da `app/seme/catalogo.json`**, importato con gli id che le voci hanno nel file:
  le prove e i dati di esempio che nominano un id lo ritrovano.
- I passi del seed che non sono catalogo restano quelli di prima: utenti, PG e PNG di esempio, gruppo, campagna,
  missioni, il mondo dei regni.
- *Superato da D529: il file è la fonte e i passi del codice non ci sono più.* Il file si rigenera dai passi del codice (`python -m scripts.seme_json`), e un test controlla che le due vie diano lo
  stesso DB.
- *Come è fatto.* Scelte tecniche 5587–5595.

---

## D486-T — Come una classe si presenta a chi la sceglie, e l'anteprima che è il PG che nasce (parte tecnica)

Parte tecnica di **D486** ([DECISIONI_GAME_DESIGN.md](DECISIONI_GAME_DESIGN.md)), divisa nel riordino del 10/12/2026 senza cambiare il testo.

- **Il passo 2**: le classi come carte 2×2 (colore, icona, nome, ruolo); sotto, la classe scelta con l'illustrazione,
  la frase, «Adatto a» e «Che cosa ricevi» (chiuso); il pulsante dice la scelta («Gioco da Chierico →»).
- **L'anteprima della creazione è il PG che nascerebbe** (completa D485): con la classe conta ciò che la classe
  concede e la dotazione indossata, e i numeri coincidono con quelli del PG creato.
- *Come è fatto.* Scelte tecniche 5700–5706.

---

## D487 — Si entra con un link d'invito

L'autore (07/12), dalla partita di prova («mi dai tu un account o lo creo io?»):

- **Per ora un giocatore nuovo entra con un link d'invito** che il Master genera: chi lo apre sceglie il suo nome
  utente e la sua password, e l'account nasce giocatore. Il Master può ancora creare un account a mano.
- **Il modulo di registrazione aperto verrà dopo** (non adesso).
- *Come è fatto (revisione 0111).* Scelte tecniche 5720–5732.

---

## D488 — Il profilo personale avrà un suo ramo di sviluppo

L'autore (07/12): l'aspetto scritto dal giocatore sì, «ma non solo». La sezione personale della scheda va ripensata
per intero, in un ramo di sviluppo suo, **«Profilo personale»**:

- il giocatore scrive la descrizione del suo PG e può mettere un'**immagine come prestavolto** e una **galleria**;
- una sezione propria che raccoglie il **diario**, la **descrizione**, gli **alberi delle abilità visti come grafi**
  (per capire dove va la build);
- una sezione **equipaggiamento** non rapida ma da organizzare, sul modello delle comunità di gioco di ruolo dei
  forum italiani (play by forum).
- Non si fa adesso: è un pezzo aperto, da studiare.

---

## D489-T — Ogni regno: il Master decide se ci si può entrare, e una carta che racconta lo stile di gioco (parte tecnica)

Parte tecnica di **D489** ([DECISIONI_GAME_DESIGN.md](DECISIONI_GAME_DESIGN.md)), divisa nel riordino del 10/12/2026 senza cambiare il testo.

- *Modello approvato dall'autore (07/12).* Ogni regno ha uno **stato d'accesso** alla creazione, che scrive il
  Master: `aperto` (si sceglie; il predefinito), `consigliato` (aperto e messo in evidenza), `chiuso` (visibile ma
  non sceglibile, con il **motivo** scritto dal Master, per esempio «solo ghiaccio») e `nascosto` (non sceglibile:
  sulla mappa resta un posto «????», senza nome né carta, come al tavolo). La **carta del regno** ha gli stessi
  campi d'aspetto delle classi (D486): colore, icona, stile di gioco (due o tre parole), una frase d'atmosfera,
  «Adatto a». Vuoti = non ancora scritti. Lo stato che dipende dalla run (roguelike) resta un'idea: non si fa ora.
- *Come è fatto (revisione 0113).* Scelte tecniche 5740–5749.
- *Come è fatto (revisione 0114).* Scelte tecniche 5760–5773 (partire da un regno nascosto basta a conoscerlo: 5773).

---

## D490-T — Il Master scrive avvisi per le combinazioni poco adatte (parte tecnica)

Parte tecnica di **D490** ([DECISIONI_GAME_DESIGN.md](DECISIONI_GAME_DESIGN.md)), divisa nel riordino del 10/12/2026 senza cambiare il testo.

- **Regola generale, per l'automazione**: tutto ciò che può fare il Master deve avere anche il contratto (le rotte
  delle API) per il modello linguistico che verrà inserito in futuro (D14).
- *Modello approvato dall'autore (07/12).* Un **avviso** lega una combinazione di voci per id (per ora: una classe e
  un regno; ciascuna delle due può mancare, «qualunque») a un **testo** scritto dal Master. Nella creazione guidata
  gli avvisi che valgono per le scelte fatte compaiono prima della conferma; il giocatore può proseguire lo stesso.
  Il Master crea, modifica e toglie gli avvisi con le loro rotte (contratto per il modello linguistico).
- *Come è fatto (revisione 0113).* Scelte tecniche 5750–5758.

---

## D492-T — La Cura Minore cura chiunque (parte tecnica)

Parte tecnica di **D492** ([DECISIONI_GAME_DESIGN.md](DECISIONI_GAME_DESIGN.md)), divisa nel riordino del 10/12/2026 senza cambiare il testo.

nuovi, solo se sono ancora quelli della 0100 (ciò che il Master ha già cambiato non si tocca).

---

## D493 — La scheda si apre su ciò che il PG può fare

L'autore (07/12): senza chat e senza un livello di gioco il programma è ancora un gestionale da affiancare al tavolo;
dopo la creazione **va bene aprire la scheda sulle abilità**. Senza un profilo scritto la scheda si apre su Abilità,
poi su Inventario se non ne ha, poi su Titoli.

---

## D494 — «Che cosa conta», dietro un pulsante

L'autore (07/12), dalla proposta di Steve: **un pulsante «Che cosa conta»** sotto le statistiche derivate apre un
pannello sopra di esse: per ogni oggetto indossato, i valori della scheda che cambia; un oggetto che non entra in
nessun valore lo dice. Chiuso finché non si preme.

---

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

## D496-T — Creare in blocco ciò che si racconta insieme (parte tecnica)

Parte tecnica di **D496** ([DECISIONI_GAME_DESIGN.md](DECISIONI_GAME_DESIGN.md)), divisa nel riordino del 10/12/2026 senza cambiare il testo.

**Fatto il 07/12** (committato in b721fbd; riga di stato corretta nel riordino del 10/12/2026).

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

---

## D497 — Le novità per il giocatore

L'autore (07/12), dalla panoramica dei turni 0–141 del tavolo simulato (oggetti ricevuti, livello, missioni chiuse e
reputazione cambiata arrivavano a Steve senza un avviso; confrontava la scheda a memoria):

- **Le novità nascono da una differenza nel server**, non dai gesti: il server ricorda ciò che il giocatore ha già
  visto di ogni suo PG e lo confronta con ciò che vede adesso. Nessun gesto scrive una novità, così vale per i gesti di
  domani e per un Master che agisce scrivendo dati.
- **Il giocatore le vede con un avviso a comparsa e un elenco «Novità»** con il contatore nell'intestazione, che
  resta finché non le segna lette.

**Fatto il 07/12** (committato in 8784d64; riga di stato corretta nel riordino del 10/12/2026).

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

---

## D498-T — La scheda dell'oggetto (parte tecnica)

Parte tecnica di **D498** ([DECISIONI_GAME_DESIGN.md](DECISIONI_GAME_DESIGN.md)), divisa nel riordino del 10/12/2026 senza cambiare il testo.

- Nessuna revisione: la copia di un oggetto porta in più `categorie_nomi`, `rarita`, `rarita_id`, `rarita_nome`.
**Fatto il 07/12, nel worktree `scheda-oggetto` (da unire a fine partita del tavolo).** `SchedaOggetto.tsx`,
nell'inventario del PG e nell'elenco delle copie di un portatore del Master.

---

## D499-T — Il tiro che mostra la sua matematica (parte tecnica)

Parte tecnica di **D499** ([DECISIONI_GAME_DESIGN.md](DECISIONI_GAME_DESIGN.md)), divisa nel riordino del 10/12/2026 senza cambiare il testo.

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

---

## D500-T — L'offerta come pezzo (parte tecnica)

Parte tecnica di **D500** ([DECISIONI_GAME_DESIGN.md](DECISIONI_GAME_DESIGN.md)), divisa nel riordino del 10/12/2026 senza cambiare il testo.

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

---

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

---

## D502-T — Il lato del Master (parte tecnica)

Parte tecnica di **D502** ([DECISIONI_GAME_DESIGN.md](DECISIONI_GAME_DESIGN.md)), divisa nel riordino del 10/12/2026 senza cambiare il testo.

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

---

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
> Confermate da D525 (10/12), salvo dove D525 o D523 dicono altro.
- *Le soglie dell'unità* (turni sotto i 2 minuti, minuti sotto le 2 ore, ore sotto i 2 giorni) sono quelle del client
  (`durataStatus`, precedente). Alternativa: regole del Master in `/api/regole`. Costo: `status.durata_leggibile` e
  `api/status.ts`, senza migrazione.
- *La lettura rilegge a ogni polling* (3 s nella plancia di scontro). Alternativa: rileggere solo se le tabelle sono
  cambiate (un contatore di scritture per portatore). Costo: `stato_fresco` e una migrazione additiva.
- *Chi è uscito sparisce anche dall'ordine dei turni* (resta nel «Fai agire» del Master). Alternativa: lasciarlo
  nell'ordine, segnato «uscito». Costo: una riga in `TurnStrip`.
- *Il testo di «Passa»* («passa e chiude il turno») e il tipo di riga `turno` (non va nel toast). Costo: una riga in
  `end_turn`.

---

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
> Confermate da D525 (10/12), salvo dove D525 o D523 dicono altro.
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

---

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
> Confermate da D525 (10/12), salvo dove D525 o D523 dicono altro.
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

---

## D506-T — Lo scontro dopo il tavolo: stordire, la vista dei nemici, gli oggetti, il bilanciamento (parte tecnica)

Parte tecnica di **D506** ([DECISIONI_GAME_DESIGN.md](DECISIONI_GAME_DESIGN.md)), divisa nel riordino del 10/12/2026 senza cambiare il testo.

- Revisione 0121: lo status, la tabella `fascia_vita` (stato del gioco fuori dal catalogo JSON), le due colonne
  dell'oggetto, la regola dei fuggiti; all'indietro tutto torna, con `stato_grave_sotto` dalla fascia di mezzo.
- Test: `test_d506_scontro.py`.

---

## D507-T — Il testo dell'oggetto a parti (parte tecnica)

Parte tecnica di **D507** ([DECISIONI_GAME_DESIGN.md](DECISIONI_GAME_DESIGN.md)), divisa nel riordino del 10/12/2026 senza cambiare il testo.

**Fatto l'8/12** (revisione 0122):

- `oggetto_parte` (catalogo, satellite dell'oggetto nell'export JSON): `oggetto_id`, `ordine`, `testo`, `modo`
  (`aggiunge` | `sostituisce`), `abilita_id` per id e `grado_min` (vuoto = 1, solo con l'abilità). La descrizione
  della voce resta il testo che tutti leggono.
- **La rivelazione è la visione** (precedente: «Rivela a…» di PNG, missioni, regni nascosti; D354, D373, D489): la
  parte è un dato narrativo sì/no (`visione.di_parte_id`, tipo `parte`). L'abilità è la fonte «esserne parte»
  (`oggetto_parti.per_abilita`: il grado con cui il portatore ha l'abilità, sua o concessa, come
  `pg_abilita.grado_con_flag`); la riga del Master vince su tutto, anche a «non lo sa».
- `app/oggetto_parti.py`: `componi` (la descrizione, poi le parti lette in ordine: «aggiunge» con una riga vuota,
  «sostituisce» tutto il testo fin lì; le non lette si saltano), `leggi` (le copie di un portatore con il testo che
  legge adesso; al Master anche `parti` con condizione, `letta` e perché), `imposta` (l'editor: tiene gli id e quindi
  le rivelazioni).
- Rotte `GET|PUT /api/catalogo/oggetti/{id}/parti` (solo Master). La scheda del PG e le copie dei portatori
  rispondono con `descrizione` = ciò che il portatore legge.
- Interfaccia: «Parti del testo» nella scheda dell'oggetto del catalogo (testo, si aggiunge / sostituisce,
  l'abilità e il grado minimo, l'ordine, «Rivela a…»); nella scheda della copia (D498) il Master vede «Ciò che legge
  adesso» e ogni parte con ✓/○ e «Rivela a…»; il giocatore e «Leggi» mostrano solo ciò che il PG legge.
- **«Difesa N» fuori dal seme.** Oggetti toccati: **Armatura di Cuoio Rinforzato** («Difesa 5») e **Vesti Sacre**
  («Difesa magica 5»): ora senza descrizione, in `app/seme/catalogo.json` e nell'equipaggiamento di
  `rules.CLASSES`; le revisioni vecchie che un DB nuovo attraversa li scrivono ancora, e il seed li toglie
  (`oggetto_parti.togli_difesa_dal_seme`, solo se il testo è ancora quello). I DB esistenti non si toccano: lì gli
  stessi due oggetti hanno ancora «Difesa 5» e «Difesa magica 5», se il Master non li ha cambiati.
- Test: `test_d507_testo_a_parti.py`.

**Da confermare** (nessuna tocca le regole del gioco):
> Confermate da D525 (10/12), salvo dove D525 o D523 dicono altro.
- *La rivelazione è del PG, non della copia* (la visione guarda sempre un osservatore): il PG che l'ha letta la sa
  anche se la copia passa a un altro, e chi riceve la copia non la legge. Alternativa: la rivelazione sulla copia
  (chi la tiene la legge). Costo: una tabella delle rivelazioni per copia (o la copia come dato della visione), una
  migrazione additiva, `oggetto_parti.leggi`.
- *Chi legge è il portatore della copia*: un PNG o un esemplare con l'abilità legge anche lui. Alternativa: solo i
  PG. Costo: una riga in `oggetto_parti.per_abilita`.
- *Una riga del Master a «non lo sa» nega la parte anche a chi ha l'abilità* (come in tutta la visione).
  Alternativa: l'abilità vale sempre. Costo: `visione._narrativo` / `oggetto_parti.leggi`, senza migrazione.
- *«Sostituisce» sostituisce tutto il testo letto fin lì*, descrizione compresa (non solo la parte subito prima).
  Alternativa: solo la parte precedente. Costo: `oggetto_parti.componi`.
- *Il grado dell'abilità* è quello con cui il portatore la ha adesso (sua o concessa da una fonte, con i blocchi).
  Alternativa: solo il grado proprio. Costo: `oggetto_parti.grado_di`.
- *«Vesti Sacre» («Difesa magica 5») conta come «Difesa N»*. Alternativa: lasciarle il testo. Costo: due righe del
  seme.
- *Il seme toglie il testo* invece di lasciare la descrizione con un'altra frase: i due oggetti restano senza
  descrizione finché il Master non scrive i bonus.

**Lasciato.** Una parte che diventa leggibile non è ancora una «Novità» del giocatore (D497 guarda le quantità degli
oggetti, non i testi): si aggiunge con una sezione delle novità sui testi, se serve.

---

## D508-T — Le persone dopo il tavolo (parte tecnica)

Parte tecnica di **D508** ([DECISIONI_GAME_DESIGN.md](DECISIONI_GAME_DESIGN.md)), divisa nel riordino del 10/12/2026 senza cambiare il testo.

**Fatto l'8/12 nel worktree `dopo-tavolo` (revisione 0125).**

- **La sorte.** I tre status sono voci del catalogo (neutri, non dispellabili, perenni, senza flag e senza effetti):
  li scrive la revisione 0125 nei DB con utenti e `persone.assicura_seed` nel seed dei DB nuovi (precedente 0124). Si
  danno e si tolgono con le rotte di sempre; nell'archivio PNG il riquadro «Status».
- **Si trova a** (`npcs.si_trova_id`, un possedimento per id, facoltativo; `PUT /api/png/schede/{id}/si-trova`),
  accanto a «Vive a» nell'archivio.
- **Gli altri nomi** (`png_alias`; `visione.di_alias_id`, dato «alias», narrativo). Il nome principale si conosce come
  prima (grado ≥ esiste); un alias parte nascosto e si conosce a grado ≥ esatto. Una funzione sola fa il nome per il
  giocatore (`app/png_nomi.py`, `Nomi`): i nomi noti ordinati per la data della riga di visione che li dà, dal più
  recente; «????» se non ne conosce nessuno; il Master vede il principale e poi tutti. È applicata ai nodi PNG dei
  legami, ai membri e ai capi delle organizzazioni del PG, al datore e ai PNG delle missioni, ai destinatari e alle
  offerte. Nell'archivio PNG «Altri nomi», ognuno con «Rivela a…».
- **Il PNG in scontro.** L'incontro della Forgia ha `png: [{id, lato}]` (anche senza creature); l'avvio e «Aggiungi»
  li fanno entrare come `npc:ID` (D224, `portatore_motore`). Le ferite restano: per un PNG senza statistiche, il massimo
  della Vita scritto dallo scontro vale finché c'è (`risorse.della_scala`; `ck_pg_risorsa_massimo` ora ammette anche le
  righe dei PNG). Nell'interfaccia: «PNG dell'archivio» all'avvio al volo e in «Aggiungi».
- **L'esemplare diventa PNG** (`app/persone.py`, `promuovi`; dalla plancia «Diventa PNG» o
  `POST /api/png/da-esemplare/{id}`). Crea il PNG «completa» con nome, livello e statistiche della specie; ogni riga
  che punta all'esemplare e ha la gemella per il PNG (abilità, risorse, status, oggetti, visione, tempo vissuto…) si
  ripunta, trovata dallo schema e non da un elenco; le abilità date dalla specie diventano sue. La specie diventa la
  razza se una razza ha quel nome (`razze.per_nome`), altrimenti resta scritta in `npcs.specie_id`. Nello scontro il
  segnalino resta, ora del PNG.
- **Le organizzazioni:** `regno.sede_id` (un possedimento), `regno.nel_regno_id` (un'organizzazione con la
  cittadinanza, non se stessa, senza cicli), `rango.guida`. Nella scheda del Master «Sede», «Nel regno» e «guida» sui
  ranghi; il giocatore li vede fra i dettagli delle sue organizzazioni (un regno nascosto resta «????»).
- Classificazione: `png_alias` è stato del tavolo (`catalogo_json` FUORI, `memo` STATO). `SCHEMA_TABELLE.md`
  rigenerato; la revisione scende e risale.
- Test: `test_d508_persone.py`; `conftest.STATUS_D508` fra gli status aggiunti dal seed.

**Non coperto dal nome per il giocatore** (escono ancora con il nome principale): i nomi dei combattenti nello
scontro, l'entità del gesto, il diario, le novità, il journal e le pagine dei regni del giocatore (titolari,
seggi). La Forgia non ha ancora un selettore dei PNG nel wizard dell'incontro: il campo `png` c'è, l'interfaccia no.
- *L'ordine dei nomi:* la data della riga di visione che lo dà (al secondo; a pari data l'ordine degli alias).
  Alternativa: un contatore esplicito della rivelazione. Costo: una colonna e una migrazione.
- *Il Master vede «Merren (Merrow)»* (il principale davanti). Alternativa: tutti in elenco. Costo: `nome_master`.
- *«Annulla» non attraversa la promozione* (la storia dello scontro riparte). Alternativa: annullare anche la
  promozione. Costo: una promozione reversibile in `persone`, grande.

---

## D509-T — Le missioni dopo il tavolo (parte tecnica)

Parte tecnica di **D509** ([DECISIONI_GAME_DESIGN.md](DECISIONI_GAME_DESIGN.md)), divisa nel riordino del 10/12/2026 senza cambiare il testo.

**Fatto l'8/12 nel worktree `dopo-tavolo` (revisione 0123).**

- **L'EXP del finale.** `missione_finale.exp_pct` (facoltativa, % di un livello: 15 = 15 punti della barra), nel
  modulo del finale («EXP a ciascuno») e copiata nella partecipazione all'apertura. Alla chiusura con quel finale
  arriva da sola, intera a ogni PG che incassa (chi incassa come per le ricompense, D251; per un regno chi la chiude,
  D310), per la stessa via della chiusura di uno scontro e di «Dai EXP» (D502): `ricompense.dai_exp` (level up, risorse
  piene, D431, la riga nel registro della plancia) e una riga `ricompensa` con `partecipazione_id` (colonna nuova),
  così le novità dicono «+15% dalla missione «Il pane del re»» (`novita.origini_exp`, D504) e la lettura della sessione
  la vede. Alla chiusura il Master parte dall'EXP del finale e la cambia (0 = nessuna), come le ricompense vere (D252).
  Il resoconto ha `exp`.
- **La missione offerta da un PNG.** Tabella `missione_offerta_png` (stato del tavolo, come le altre `missione_*`):
  la missione, il PG, il PNG per id con il nome di allora, una nota, lo stato (aperta, accettata, rifiutata,
  ritirata), l'ora del mondo, la partecipazione nata. Il Master la offre dall'editor («Offerta da un PNG», con la
  storia delle offerte e «Offri di nuovo» dopo un rifiuto). Finché è aperta il PG conosce la missione (`_Lettore`), e
  il giocatore la trova fra le «Offerte» con chi la offre, la nota, «Accetta» e «Rifiuta»; «Conosciute» non la
  ripete. «Accetta» è «Me la prendo» (D280): per il PG o per il suo gruppo, con i limiti della missione e il
  capogruppo che decide per il gruppo (D278). Non è l'offerta a due lati di D500 né la condivisione fra giocatori
  (D267). `POST /api/missioni/{id}/offerte-png`, `POST /api/missioni/offerte-png/{oid}`.
- **«Me la prendo» detto in chiaro** (T153): al posto della casella «per il mio gruppo», «Chi la fa?» con «Solo
  Vesper» e «Tutto il mio gruppo: la missione è del gruppo, la fanno e la vedono tutti i membri». Vale anche per
  «Accetta».
- **Gli obiettivi aperti alla chiusura.** Nella finestra «Chiudi» ogni obiettivo ancora aperto ha la sua scelta:
  «Non fatto» (resta così nella storia, di partenza), «Fatto» (si spunta prima di guardare le condizioni del finale),
  «In una missione nuova». Gli spostati vanno in una missione nuova creata con `crea` («… (seguito)», stessa rarità,
  livello e origine) come obiettivi del modello, con conteggio, segreto e reputazione; con «apri subito» (di partenza)
  si apre per lo stesso titolare come la missione successiva (D259). Il resoconto ha `obiettivi_aperti`. Una
  condizione del finale mandata altrove lascia il finale non pronto (409).
- **Il datore nella riga** (N38): la riga di una missione in corso, in «Gioca» e nella scheda, dice «da Piero» (i
  committenti dei finali che il PG vede, altrimenti l'origine se è una persona).
- Test: `test_d509_missioni.py`, `frontend/tests/d509.test.ts`; `test_missioni_3.py` aggiornato (`offerte_png`
  nell'elenco del PG).

- *`missione_offerta_png` non è in `memo.STATO`*, come le altre tabelle `missione_*` (la scelta prudente:
  scriverla rinnova la memoria del catalogo). Costo: una riga in `app/memo.py`.

---

## D510-T — Il tempo, la luna e le strade (parte tecnica)

> **Precisata da D639-T**: le distanze le legge anche il mercato, quando ci sono.

Parte tecnica di **D510** ([DECISIONI_GAME_DESIGN.md](DECISIONI_GAME_DESIGN.md)), divisa nel riordino del 10/12/2026 senza cambiare il testo.

**Fatto l'8/12 nel worktree `dopo-tavolo` (revisione 0124).**

- **Chi è al tavolo.** `GET /api/tempo/contesti` propone i PG al tavolo (`proposti_al_tavolo`): i presenti della
  sessione in corso (D406), oppure, se la sessione non lo dice, i PG del gruppo che contano nel tempo (D470: nella
  conta, non esclusi da un evento, non fermi); senza un gruppo con PG, tutti quelli che contano. PNG ed esemplari del
  gruppo restano come in D125. `proposti_origine` dice da dove viene la scelta; la finestra ha «Al tavolo» per
  tornarci, e gli altri PG si aggiungono dai chip (✓/○ di D504).
- **La luna** (`calendario_luna`, satellite del calendario come mesi ed ere): nome, ciclo in giorni del calendario
  (anche con i decimali), fase all'ora zero dell'orologio come frazione del ciclo (0 nuova, 0,5 piena), nomi delle fasi
  facoltativi (di partenza otto: `calendari.FASI_LUNA`). Il calendario dice la fase di una data (`fase`) e l'ora della
  prossima nuova o piena (`prossima`); `GET /api/calendari/luna`. Si scrive in Catalogo › Calendari. Nella maschera di
  un evento «Luna…» sposta «Quando» alla prossima luna nuova o piena: **l'evento conserva una data normale**, non un
  legame con la luna. Nessuna luna di partenza.
- **Le strade** (`mezzo_viaggio`, `distanza`; `app/viaggi.py`, `/api/viaggi`): i mezzi sono dati del mondo (seme «A
  piedi», «A cavallo»; il Master ne crea altri anche dalla scheda), una distanza è da un possedimento a un altro con un
  mezzo, in ore. Si leggono e si scrivono nella scheda del possedimento («Distanze»). «Il tempo passa» ha «Ore di un
  viaggio…»: da, a, con → le ore vanno in «Quanto» (solo una proposta). Nessuna velocità, nessun controllo di
  coerenza (percorsi, triangoli), nessun pezzo che dipenda dalle distanze.
- **Veglia e Viaggio** sono contesti del catalogo come il Riposo, con le regole di rigenerazione nei dati delle
  risorse: il Master le cambia da Mondo › Risorse. La revisione 0124 (e il seed dei DB nuovi, con la stessa funzione
  `semina_attivita`) copia in ognuna le regole di «Fuori combattimento» di quel DB, con formule proprie.
- Classificazione: `calendario_luna` è catalogo (satellite in `catalogo_json`); `mezzo_viaggio` e `distanza` sono
  fuori dal catalogo, dati del mondo come i possedimenti (in `memo` contano come catalogo, la scelta prudente).
  `SCHEMA_TABELLE.md` e il file del seme rigenerati.
- Test: `test_d510_tempo_luna_strade.py`; aggiornati `test_risorse.py` e `test_passo6c3.py` (i contesti di partenza
  ora sono sei).
- *«Ore di un viaggio» sempre disponibile* in «Il tempo passa», non solo con l'attività Viaggio: riconoscere il Viaggio
  chiederebbe un flag nuovo del contesto (mai per nome). Alternativa: un flag `viaggio` e la proposta solo lì. Costo:
  `catalogo.FLAG_PER_TIPO`, l'editor dei contesti e la finestra; senza migrazione.
- *La luna:* il giorno zero è l'ora zero dell'orologio (l'apertura dell'MMO); la fase si scrive come frazione; più lune
  per calendario (al più 10). Alternativa: la fase all'apertura scelta fra i nomi delle fasi. Costo: solo l'interfaccia.
- *I mezzi* sono una tabella semplice (id, nome), non una voce del catalogo: non viaggiano nell'export del catalogo.
  Alternativa: un tipo di voce `mezzo`. Costo: una migrazione (il vincolo dei tipi di voce) e `catalogo_json`.

---

## D511 — Il nome noto ovunque, «Status finito» che parla, le ore del Registro

> **Precisata da D588.** Il nome noto vale per ciò che il PG vede da quando lo conosce; i registri di prima restano con il nome di allora. Il programma oggi li rilegge ancora con il nome nuovo: da adeguare.

Dai punti aperti della notte dell'8 dicembre (`notte-8-dicembre.md`, «Non ancora fatto»): il nome di un PNG che il
giocatore conosce (D508) non arrivava nello scontro, nel gesto, nel diario, nelle novità e nelle pagine dei regni;
«Status finito» non diceva che cosa torna (D503, D504); le righe dello scontro nel Registro mostravano l'ora vera
(D504: ora del mondo, ora vera al passaggio del mouse).

**Fatto l'8/12 nel worktree `np-nome`. Nessuna revisione** (la 0126 non serve: `log_gioco` sta nel JSON `combat`).

- **Un pezzo solo per il nome noto** (`app/png_nomi.py`, `Nomi`): `maschera(x, testi=…)` ora sa anche i testi. Gli
  oggetti {tipo: npc|png, id, nome} prendono il nome noto per id, come prima; con `testi` (i PNG che l'uscita
  nomina) in ogni testo il nome di sempre diventa quello noto (`sostituzioni`, a parole intere, come
  `regni.maschera` per i regni nascosti). `citati(x)` trova i PNG che un'uscita indica per id. La visione del PG si
  legge solo quando serve (`Nomi.lettore` pigro): una scheda senza PNG non la legge. Il Master vede il nome di sempre.
- **Lo scontro** (`routers/scontri.py`, `nomi_noti`): la lettura del giocatore (e del Master con «guarda come»),
  l'azione e l'anteprima: i combattenti PNG (`npc:ID`) e ogni riga del registro, del risultato e dei passi.
- **Il gesto** (`gesto.nomi_noti`): la lista delle entità (i bersagli PNG), la stima, l'applicazione e le righe
  scritte nel registro della plancia di chi agisce e di ogni PG bersaglio, ciascuno con i nomi che conosce lui.
- **Il diario**: il racconto della sessione (`racconto._Vista.nome` e l'esito dei gesti). Gli allegati «persona» del
  diario passavano già dalla mappa dei legami (D508).
- **Le novità**: la scheda del giocatore (`serialize.character_out`) nomina i PNG con il nome noto (la reputazione
  verso un PNG, `bersaglio` e `target`; chi ha dato uno status), e così le novità che ne nascono; anche le
  organizzazioni della lettura delle novità (`routers/novita._adesso`) e `GET /api/reputazione/pg/{id}`.
- **Le pagine dei regni del giocatore** (`regni.pubblico`, `regni.del_pg`): chi siede in un seggio, l'amministratore
  dei suoi possedimenti, il titolare dei vassalli, il signore.
- **«Status finito» dice che cosa torna** (`novita.cosa_fa`): una voce di «status» e «maledizioni» ricorda nella
  istantanea ciò che fa (`[nome, valore, [righe]]`): gli effetti in numeri (D503, «DEX −5»), i comportamenti con il
  testo del catalogo (`catalogo.FLAGS`, «Salta il turno»; «valore» diventa l'intensità), l'abilità limitata e ciò che
  concede. Quando sparisce: «Status finito: «Indebolito» — non più: DEX −5, Salta il turno». Non è un valore: se
  cambia non fa una novità. Un'istantanea di prima non lo ha: la novità resta com'era.
- **Le ore del Registro.** `rules.add_log` tiene `combat.log_gioco`, parallelo a `log` dalla fine come `log_at`; la
  riga nuova ha un segnaposto (`ORA_GIOCO_DA_SCRIVERE`) che il salvataggio sostituisce con il presente del PG
  (`presenti._ora_del_mondo_nel_registro`, un `before_flush` come D263: chiunque scriva una riga la riceve). La riga
  dello scontro nel Registro mostra l'ora del mondo e, al passaggio, la data del mondo e l'ora vera
  (`oraMostrata`, come i tiri); le righe di prima mostrano l'ora vera.
- Test: `test_d511_nomi_e_novita.py`, `frontend/tests/d511.test.ts`.

**Lasciato.** Le righe che lo scontro scrive nel registro della plancia di un PG al salvataggio, e i testi già
salvati (le note del registro, gli allegati del diario, le novità già scritte), restano con il nome di allora. Il
journal (le pagine del diario) non ha nomi di PNG fuori dagli allegati. Il wizard dell'incontro non ha ancora il
selettore dei PNG.

**Da confermare:**
> Confermate da D525 (10/12), salvo dove D525 o D523 dicono altro.
- *I nomi nei testi si cambiano per nome* (a parole intere, solo per i PNG che l'uscita nomina), come
  `regni.maschera`: un testo già scritto non ha gli id. Un nome che due PNG dello stesso testo portano e che il PG
  conosce in modi diversi resta com'è. Alternativa: righe di registro con i riferimenti per id (`{npc:ID}`) risolte
  alla lettura. Costo: il motore (`engine`, `Ctx.log`) e le letture; senza migrazione.
- *Il Master vede il nome di sempre* nelle stesse uscite (non «Merren (Merrow)»), come le rotte di D508 che lo
  lasciano «com'è». Alternativa: `Nomi(master=True)`. Costo: una riga per uscita.
- *Le righe del registro della plancia prendono il nome noto quando si scrivono* (la riga è una fotografia, come
  l'allegato del diario). Alternativa: rimascherarle alla lettura con i PNG dello scontro. Costo: `character_out`.
- *«Status finito» dice «non più: …»* con gli effetti com'erano, invece di invertirli («DEX +5 torna»): un effetto in
  percentuale o un comportamento non si inverte a parole. Alternativa: «torna: …» con il segno invertito per le
  righe in numeri. Costo: `novita.cosa_fa`.
- *L'ora del mondo di una riga è il presente del PG al salvataggio* (non all'istante della riga, che `add_log` non
  sa). Alternativa: passare il database ad `add_log`. Costo: ogni chiamante (una decina), senza migrazione.

---

## D512 — I PNG dell'archivio nel wizard Incontro

D508 aveva dato all'incontro della Forgia il campo `png: [{id, lato}]` e lasciato aperto il selettore nel wizard
(«il campo `png` c'è, l'interfaccia no»). Fatto l'8/12 sul ramo `np-wizard`, senza migrazioni.

- **Il selettore.** Al passo «Creature» del wizard Incontro, sotto le creature, «PNG dell'archivio»: una
  `SceltaRicerca` che cerca per nome e per altri nomi; ogni PNG scelto è una riga con il nome come lo vede il Master
  («Marta la Locandiera (la Rossa)», `png_nomi.Nomi` con `master`), la Vita che la stima gli conta, la parte
  (nemici, di partenza, o alleati) e «✕». Al più 20, come all'avvio al volo. Le funzioni pure sono in
  `frontend/src/lib/pngIncontro.ts`. Con almeno un PNG la riga di creature si può togliere (un incontro di soli PNG,
  come D508 già ammetteva). «Apri / Modifica» riporta i PNG nella bozza.
- **La meta:** `GET /api/forge/meta` → `png: [{id, nome, alias, level}]`.
- **La difficoltà li conta.** `rules.potenza_png(ri, livello)`: la potenza di un PNG nella forma di `pg_power`, con i
  numeri con cui entra in scontro (`portatore_motore.carica`): Vita massima della scheda; precisione ed evasione della
  scheda, o della scala del livello se non ha statistiche (D233); danno = l'arma della scala (media) se non ha
  statistiche, altrimenti la stima della rarità del livello, × max(molt. fisico, molt. magico) × attacchi.
  `rules.difficulty(creature, potenze, nemici)`: gli alleati stanno fra le potenze del gruppo, i nemici contano come
  esemplari delle creature. Il contesto dei wizard ha `png_potenza` (per id, letto solo per i PNG della bozza, con
  `npc_input`: l'anteprima non fa vivere il tempo pigro). Un id che non è di un PNG ferma il passo 3.
- Anteprima: la sezione «PNG dell'archivio» (parte e Vita; al passaggio del mouse livello, danno, precisione ed
  evasione), «+ N PNG» accanto al gruppo per gli alleati, i PNG nel tooltip della difficoltà.
- Test: `backend/tests/test_d512_wizard_png.py`, `frontend/tests/d512.test.ts`.

**Da confermare:**
> Confermate da D525 (10/12), salvo dove D525 o D523 dicono altro.
- *L'EXP stimata non conta i PNG nemici* (solo le creature, come `rules.exp_for`). Alternativa: un PNG nemico dà EXP
  come una creatura del suo livello, di rarità quella del livello. Costo: `encounter_compute`/`encounter_build`, e la
  chiusura dello scontro dovrebbe fare lo stesso.
- *Le armi indossate dal PNG non entrano nella stima* (come per i PG, `pg_power`). Alternativa: l'arma pronta
  (`oggetti.arma_pronta`) come nello scontro. Costo: leggere le abilità e gli oggetti del PNG nell'anteprima.
- *La stima legge il PNG senza far vivere il tempo pigro* (`npc_input`, non `bearer_input`): le risorse sono quelle
  scritte adesso. Alternativa: `bearer_input`, che può scrivere nel DB durante un'anteprima.
- *Parte di partenza «nemici»* (come `SceltaPng` dell'avvio al volo). Alternativa: «alleati».
- *Tutti i PNG dell'archivio sono proposti*, anche chi ha uno status della sorte (D508: «In custodia»…), perché quegli
  status non hanno flag. Alternativa: nasconderli, che vorrebbe un flag (vedi D508).

---

## D513 — Le conferme nella pagina, ovunque

D503 aveva portato dentro la pagina solo le conferme dello scontro; fuori restavano 55 `window.confirm` (difetto, nessuna
domanda all'utente).

- **Un pezzo solo.** `conferma(testo)` (`lib/conferma.ts`) apre la domanda e risolve vero con «Sì», falso con «No» o
  Esc; la mostra `components/Conferme.tsx`, montato una volta in `App`, in basso al centro (`.conferma`,
  `role="alertdialog"`). Il fuoco va su «No» e, chiusa la domanda, torna dove era. Una domanda nuova chiude quella
  aperta con «No». Ogni chiamata è `await conferma(...)` al posto di `window.confirm(...)`, con il testo di prima
  (gli a capo restano); i gestori che la chiamano diventano `async`.
- **Le bozze.** `puoiLasciare` (`lib/bozze.ts`) accetta una conferma che risponde dopo e restituisce una promessa;
  `lasciare()` del catalogo si attende (Comuni, Magia, Oggetti, Status).
- Test: `tests/conferma.test.ts` (Sì, No, Esc, domanda che sostituisce, e nessun `confirm(` nativo in `src`);
  `tests/scelta.test.ts` attende `puoiLasciare`.

**Da confermare** (nessuna tocca le regole del gioco):
> Confermate da D525 (10/12), salvo dove D525 o D523 dicono altro.
- *Una barra comune in basso al centro*, non la domanda al posto del bottone come in D503 («Sì, esce» / «No» dentro
  la plancia). Così ogni file cambia di una riga e i rami paralleli si uniscono facilmente. Alternativa: un bottone a
  due tempi (`<BottoneConferma>`) al posto di ciascun bottone. Costo: le ~55 chiamate riscritte una per una.
- *I bottoni dicono «Sì» e «No»* per tutte le domande. Alternativa: un secondo argomento con il verbo («Sì, elimina»).
  Costo: `conferma(testo, si?)` e le chiamate che lo vogliono.
- *Una domanda nuova annulla quella aperta*. Alternativa: metterle in coda. Costo: `lib/conferma.ts`.

---

## D515-T — I preset dei PNG come voci del catalogo (parte tecnica)

Parte tecnica di **D515** ([DECISIONI_GAME_DESIGN.md](DECISIONI_GAME_DESIGN.md)), divisa nel riordino del 10/12/2026 senza cambiare il testo.

### Blocco 1 (P-1…P-4)

- **P-1. Le entità** (revisione 0126). `voce.tipo` ammette `preset` e `spunto`. Tabelle `preset` (`eredita_id`,
  `aspetto_id` = un'etichetta del catalogo, `dati`, `fonti`), `preset_pezzo` (una voce per id: spunto in un elenco con
  `modo` aggiungi/solo/togli, abilità con fascia di grado, oggetto con quantità, status; `gruppo`, `peso`,
  `probabilita`, `ordine`), `preset_ambito` (esattamente una fra voce, organizzazione, possedimento; più righe valgono
  insieme), `npc_preset`, `npc_spunto`. Le rose, i tratti, le motivazioni e gli elenchi di Taratura sono **spunti**
  del catalogo, per id (risposta 11); gli elenchi di Taratura sono spunti con un'etichetta («Difetto (Taratura §2)»,
  «Motivo per dire no (Taratura §5)», «Malizia ordinaria (Taratura §6)»). `app/preset.py` è il solo modulo che le
  scrive (più l'import del catalogo). Export e import JSON: `preset` è un tipo con tabella, `preset_pezzo` e
  `preset_ambito` righe della voce; le righe d'ambito che indicano un'organizzazione o un possedimento sono dati del
  mondo e non viaggiano (`_chiave` ora salta un vincolo fatto solo di colonne che non viaggiano). `npc_preset` e
  `npc_spunto` sono stato (`memo.STATO`, `FUORI`).
- **P-2. Il seme.** `app/png/da_yaml.py` (puro) costruisce i preset dai file YAML; `scripts/preset_da_yaml.py` li ha
  scritti una volta in `app/seme/preset.json` (57 preset, 318 spunti), che la revisione 0126 (DB con utenti) e il
  seed dell'app (`preset.assicura_seed`, per ultimo) scrivono nel database; il seme del catalogo li porta con i loro
  id. Dentro: «Taratura» con i difetti di base (flag `preset_base`); un preset per ruolo, età, razza, regno, tipo di
  luogo e zona; le fasce di livello per tipo di luogo, le varianti di razza dei ruoli e il canone di Mysteria come
  preset con un ambito di più righe; la skill «Forgia» (categoria Artigianato, «Craft», risposta 3) come pezzo del
  «Fabbro» con il grado VI–IX; «Veterano» con il gruppo «Abilità» vuoto (risposta 4); il tipo di possedimento
  «Metropoli». Le 38 regole `png_…` (`regole.NUMERI_PNG`) hanno i valori di oggi (risposta 5); `nomi` è un campo del
  preset (risposta 12). I file YAML restano fino a P-8.
- **P-3. Il motore legge il database.** Un modello solo (`dati.Preset`, `dati.Catalogo`), nutrito dai file
  (`dati.catalogo`, finché ci sono) o dal database (`preset.per_motore`, l'adattatore, ricordato come definizione del
  catalogo). La composizione è per ambito e specificità (`componi.applicabili`): prima i preset di base, poi la
  catena di chi è scelto, poi i preset il cui ambito vale, dal meno specifico (meno righe) al più specifico. Le regole
  `png_…` tornano nella forma di `regole.yaml` (`dati.regole_dal_catalogo`). Le rotte dei PNG, il wizard della Forgia
  e `in-blocco` compongono dal database. Le prove di `prove.yaml` passano sul database; su 18 312 composizioni (ogni
  ruolo × età × razza × luogo, tre ritocchi) e le schede pescate, database e file danno lo stesso risultato.
- **P-4. Il PNG nato riceve per id.** `genera.nuovo` scrive `scheda.per_id` (i preset applicati, la razza, gli spunti
  pescati, l'abilità del mestiere con il grado pescato); il salvataggio (`archivio.razza_e_pezzi`) dà la razza per id
  (una scheda di prima passa ancora da `razze.per_preset`), scrive `npc_preset` e `npc_spunto` e dà la skill
  (`pg_abilita.dai`); così anche le comparse salvate e il wizard della Forgia. `POST /api/png/in-blocco` accetta
  `ruolo_id`, `eta_id`, `razza_id`, `regno_id` (`ruolo` diventa facoltativo) e ricava regno, tipo di luogo e zona da
  `possedimento_id`; il vocabolario ha `strati_id`. `GET /api/png/catalogo` dà l'id di ogni voce.
- Test: `test_d515_preset.py`.

**Lasciato al blocco 2 e dopo.** P-5 (le fonti delle concessioni, le abilità di contesto per PG e PNG per una strada,
risposte 1, 2, 8), P-7 (il ramo su richiesta del Master e il contratto per un LLM, risposta 9); poi P-6 (le rotte e lo
schermo per id, l'editor dei preset) e P-8 (via i file YAML, `dati.catalogo`, `da_yaml`, il comando `python -m
app.png`). Le chiavi delle rotte («fabbro», «nano», «citta») sono ancora ricavate dai nomi in un punto solo
(`dati.chiave`).

**Da confermare:**
> Confermate da D525 (10/12), salvo dove D525 o D523 dicono altro.
- *L'aspetto è un'etichetta del catalogo* (`aspetto_id`), un dato e non un tipo (risposta 6). Alternativa: una colonna
  di testo. Costo: una revisione.
- *Gli spunti sono un tipo di voce `spunto`, condivisi per nome* (lo stesso testo in due preset è una voce sola);
  l'elenco e il modo stanno sul pezzo. Alternativa: uno spunto per preset. Costo: il seme.
- *Fasce di livello per tipo di luogo, varianti di razza e canoni di regno sono preset con un ambito di più righe*
  («Fabbro (città)»: il preset «Fabbro» e il tipo «Città»). Le righe valgono tutte insieme; vince chi ne ha di più, poi
  chi dipende da un preset più profondo nella catena, poi chi è nato dopo. Un ambito «preset» vale anche per chi ne
  eredita: il canone di Mysteria per il «Cittadino» (metropoli 25–120) vale ora anche per contadino, guardia… che
  ereditano dal cittadino (prima davano «fascia non scritta»). Alternativa: l'ambito «preset» vale solo per il preset
  scelto. Costo: una riga in `componi._vale`.
- *Le righe d'ambito di un regno o di un possedimento sono dati del mondo*: non viaggiano nell'export; il file di
  partenza indica il regno con la sua chiave (D289) e il possedimento con il nome. Alternativa: farle viaggiare per
  nome. Costo: l'import.
- *«Metropoli» nasce come tipo di possedimento* (il canone di Mysteria la nomina). Alternativa: il canone sulla «Città».
- *Solo «Forgia» diventa una skill*; gli altri mestieri (Agricoltura, Armi, Commercio…) restano testo nello strato
  finché l'autore non li vuole skill. Alternativa: una skill per mestiere. Costo: il seme.
- *Le abilità del «Veterano» (1–2) restano regole* (`png_veterano_abilita_min/max`), da pescare dal gruppo vuoto.
- *Le affinità sotto zero sono regole scritte come distanza da zero* («parte da −1» = 1), perché una regola non è mai
  negativa. Alternativa: permettere regole negative. Costo: il CHECK di `regola`.
- *Non sono regole* i numeri che nessun codice legge (le fasce della ricchezza, i ranghi del mestiere, «adulto sopra
  gli anni», le valute: queste allo studio della moneta) e le parole chiuse (modello, rarità, taglie, arma: costanti
  in `dati.py`). Alternativa: regole anche loro. Costo: `NUMERI_PNG`.
- *L'adattatore rimette i dati nella forma dei file* (rose e elenchi per testo, con gli id accanto) invece di far
  lavorare il motore sugli id. Alternativa: il motore per id fino in fondo. Costo: P-6.
- *Il PNG riceve per id solo ciò che è pescato* (il difetto, il tratto, ciò che vuole, teme…, l'intercalare), non gli
  elenchi interi (sa, dicerie, malizia), che restano testo nella scheda. Alternativa: tutti i pezzi. Costo: `al_png`.
- *Le abilità dei pezzi si danno al PNG come sue* (`pg_abilita.dai`), non concesse dal preset: le concessioni sono
  P-5. Alternativa: aspettare P-5. Costo: nessuno, P-5 le sposterà.

Revisione 0127 (dalla 0126).
- **P-7. Il ramo su richiesta** (`app/rami.py`, risposta 9). «Proponi un ramo» (`POST /api/fonti/rami/bozza`) scrive
  l'abbozzo senza toccare nulla: il nome «Skill: fonte», la categoria della madre, la concessione come la propone la
  fonte. `POST /api/fonti/rami` apre una richiesta di decisione nuova, `ramo` (il CHECK di `tickets` la ammette), per
  ciascun ramo; accettarla è l'unica via per cui la skill nasce (deriva dalla madre, D20; un abbozzo se non ha
  descrizione) e la fonte comincia a concederla, con le concessioni di prima intatte.
- **Il contratto per un LLM** (D496): la stessa rotta, per più rami, tutto o niente («Ramo 2 di 3: …»), con `prova`
  e `autore: "modello"`; `GET /api/fonti/rami/vocabolario` dà skill, categorie, tipi di fonte con stati e proposta,
  e le fonti per id con ciò che concedono. Nessun LLM nel programma.
- **Interfaccia.** `ConcessioniFonte` (chiuso finché non si apre, riusa `ConcessioniEditor` con gli stati del luogo):
  nella scheda dell'organizzazione («Concessioni») e in «Modifica» di ogni rango; nella scheda del possedimento; nel
  catalogo dei regni per un tipo di possedimento; in Mondo › Risorse › Contesti (si sceglie il contesto). Sotto,
  «Proponi un ramo»: la skill madre, l'abbozzo da ritoccare, «Apri la richiesta». Le richieste `ramo` si leggono e si
  accettano da Richieste (il contenuto in JSON, come gli altri tipi senza modulo).
- Classificazione: le colonne nuove puntano fuori dal catalogo (`catalogo_json` le salta da sé); nessuna tabella
  nuova. `SCHEMA_TABELLE.md` rigenerato; il seme non cambia.
- Test: `test_d515_fonti.py`; `test_decisioni.py` e `test_d80_d82.py` contano il tipo e le fonti nuove;
  `frontend/tests/d515.test.ts`.

**Lasciato al blocco dopo.** P-6 (l'editor dei preset, le rotte e lo schermo per id), P-8 (via i file YAML). Un
modulo dedicato per la richiesta `ramo` in Richieste. Le note di ciò che arriva (es. «Marta riceve «Trattare»») non
risalgono ancora dalle rotte dei membri e del luogo.

- *Possedimento e rango hanno una colonna ciascuno* in `concessione` (precedente D264, con la foreign key che porta
  via le concessioni quando la riga sparisce); il «generico» è nell'API e nel motore (tipo + id, `fonte_per`).
  Alternativa: due colonne generiche `fonte_tipo` + `fonte_ref` senza foreign key. Costo: una revisione e la pulizia
  a mano quando un possedimento o un rango sparisce.
- *Il luogo si detiene in due stati, `vive` e `si_trova`* (D164), e la concessione sceglie: vuoto = «vive».
  Alternativa: un campo proprio della concessione. Costo: una colonna.
- *La rotta per tipo e id vale solo per i tipi con `editor`* (le cinque fonti del mondo): titoli, classi, oggetti,
  missioni… hanno il loro editor con le loro regole. Alternativa: per ogni fonte. Costo: un flag.
- *Un tipo di richiesta nuovo, `ramo`* (precedente: ogni richiesta ha il suo tipo, D13). Alternativa: `voce_catalogo`
  esteso alle abilità. Costo: `richieste_catalogo`.
### Blocco 3 (P-6, P-8)

Nessuna revisione: l'ultima resta la 0127. Il seme e `SCHEMA_TABELLE.md` non cambiano.

- **P-6. L'editor dei preset** (Mondo › Catalogo › Preset, `pages/catalogo/Preset.tsx`; rotte `/api/preset`,
  `app/routers/preset.py`; scrive solo `app/preset.py`: `crea`, `modifica`, `archivia`, `definizioni`, `per_editor`).
  Elenco a sinistra, scheda con le schede (`Tabs`): l'aspetto (un'etichetta), `eredita`, la base, Fasce e scale, Nomi,
  Spunti (per rosa, per id; uno spunto nuovo si scrive per nome e nasce salvando), Pezzi (abilità con la fascia di grado,
  oggetti, status; quantità, peso, probabilità, modo, gruppo; i gruppi con le righe da pescare), Ambito (razza, tipo di
  possedimento, preset, organizzazione, possedimento; più righe), Fonti (FONTE o PROPOSTA per campo, al passaggio su
  ogni campo che ne ha una), Altro (i campi senza una scheda loro, in JSON: nulla si perde), Varianti di razza (il
  confronto, solo per un ruolo). Salvare passa dal controllo del motore (`controlla_preset` su tutto il catalogo
  ricomposto): un errore che nomina il preset ferma (422), i suoi avvisi tornano come note. Un campo sconosciuto ha
  il suggerimento, un valore derivato (Vita, danno, Mana) è rifiutato, un `eredita` che fa un giro pure.
- **Le rotte e lo schermo per id.** `GET /api/png/catalogo` dà `id` (il preset; di una razza la razza del catalogo; di
  un regno l'organizzazione; di un tipo di luogo il tipo di possedimento; di una zona il possedimento), `nome` e la
  `chiave`. `componi`, `nuovo`, `comparse` e `in-blocco` accettano `ruolo_id`, `eta_id`, `razza_id`, `regno_id`,
  `insediamento_id`, `zona_id`, `ruoli_id` (`_per_id` → `crea_in_blocco.strati_per_id`); `confronta/{ruolo_id}`. Lo
  schermo (Nuovo PNG, Comparse, in-blocco) sceglie per id. Mondo › PNG › Preset è un elenco di rimandi all'editor.
  La Forgia resta uguale (lavora con le chiavi, che restano accanto agli id).
- **P-8. Via i file.** Tolti `backend/png/preset/**`, `backend/png/regole.yaml`, `app/png/da_yaml.py`,
  `app/png/__main__.py` (`python -m app.png`), `scripts/preset_da_yaml.py`, `dati.catalogo` e la lettura dei file;
  il motore vuole il catalogo dal database (`dati.serve`). `prove.yaml` e `LEGGIMI.md` stanno in `app/png/`; le prove
  girano su Mondo › PNG › Controlla e nei test sul database di prova. `app/seme/preset.json` resta: è il seme.
- **Il ramo in Richieste.** La richiesta `ramo` si legge come un modulo (skill madre, ramo, descrizione, categoria,
  fonte, concessione; `righeRamo`) invece del JSON; «Accetta con modifiche» apre `ModuloRamo` (madre, categoria, nome,
  descrizione, durata, grado, stato del luogo, limite), «Rifiuta» come ogni richiesta.
- **Le consegne a schermo.** `fonti_mondo.cambio` raccoglie le note in `db.info` e `note_raccolte` le rende una volta:
  entrare, uscire, cambiare rango, «Vive a», «Si trova a» e il tipo del possedimento rendono `note`, e lo schermo le
  mostra nel toast dell'azione, come le altre consegne.
- Test: `test_d515_editor.py`, `test_d515_fonti.py` (le note), `test_png.py` e `test_d515_preset.py` sul database;
  `frontend/tests/preset.test.ts`.

**Da confermare:**
> Confermate da D525 (10/12), salvo dove D525 o D523 dicono altro.
- *Le chiavi restano accanto agli id* nel motore, nelle schede già nate e nella Forgia: un id vince sulla chiave, e la
  chiave è solo un segno opaco. Alternativa: tutto per id anche dentro il motore e la Forgia. Costo: `dati`,
  `componi`, le schede salvate, il wizard PNG.
- *`zona_id` porta regno e tipo di luogo ma non colloca il PNG* (collocarlo resta `possedimento_id`). Alternativa: una
  zona colloca. Costo: una riga in `strati_per_id`.
- *L'ambito offre razza, tipo di possedimento, preset, organizzazione, possedimento*, e i pezzi spunto, abilità,
  oggetto, status (le tuple di D515 blocco 1). Alternativa: ogni tipo del catalogo. Costo: `TIPI_AMBITO`, `TIPI_PEZZO`.
- *Un errore del motore ferma il salvataggio* (solo quelli che nominano il preset; gli avvisi passano come note).
  Alternativa: salvare e avvisare, come i ritocchi. Costo: `_controlla`.
- *Gli spunti nuovi nascono salvando* (`catalogo.crea`, «definita»), come le razze scritte al volo (D6). Alternativa:
  crearli prima nel catalogo. Costo: `_pezzi`.
- *Il confronto delle varianti di razza sta nell'editor* (scheda di un ruolo), non più in Mondo › PNG. Alternativa:
  lasciarlo anche lì. Costo: un componente.
- *FONTE e PROPOSTA hanno una scheda loro* oltre al passaggio sui campi; *«Altro» è JSON* per i campi senza scheda.
  Alternativa: un campo per ogni chiave del telaio. Costo: lo schermo.
- *`prove.yaml` resta un file*, in `app/png/` accanto al motore: sono prove del codice, non dati del mondo.
  Alternativa: prove nel database. Costo: una tabella e un editor.
- *Il vocabolario dei rami si carica solo per il Master* nella richiesta `ramo` (il giocatore non apre i rami).
- *Le note delle consegne passano da `db.info`*, una volta per richiesta (precedente: `decisioni.CHI_AGISCE`, la
  memoria di `memo`), invece di cambiare ciò che rendono `entra`, `esce`, `colloca`, `trova_a`. Alternativa: ogni
  funzione rende anche le note. Costo: i chiamanti di quelle funzioni.

**Lasciato dopo.** La prova nel browser (la fa l'utente).

---

## D516-T — Il nome del mondo è un dato della campagna (parte tecnica)

Parte tecnica di **D516** ([DECISIONI_GAME_DESIGN.md](DECISIONI_GAME_DESIGN.md)).

- `campaigns.mondo` (revisione 0128, facoltativa, fino a 120 caratteri). La revisione scrive «Aethermoor» nelle
  campagne esistenti dove è vuoto, come il seed (`seed.MONDO_DI_PARTENZA`; D407: il seme e la migrazione sono lo
  stesso).
- `GET /api/table/campagna` dà anche `mondo` (`null` = non definito). `PATCH /api/table/campagna` (solo Master) lo
  scrive; il testo vuoto lo toglie; il cambio lascia una riga nel registro dell'amministrazione (azione `mondo`).
- Interfaccia: sotto il logo il mondo, altrimenti la campagna, con tutti e due nel tooltip (`AppShell`); in
  Amministrazione il riquadro «Campagna» con il campo «Nome del mondo»; il benvenuto e i testi della creazione guidata
  lo leggono da `useAppData().mondo`. La pagina d'accesso e l'invito vengono prima dell'accesso e non lo conoscono:
  dicono «i registri del System». Il riquadro «Mondo» della Forgia dice «nel mondo».
- Resta testo: l'introduzione del wizard delle razze (`forge/wizardsPg.tsx`), che è ambientazione scritta, e i
  commenti del codice sui calendari.
- Test: `test_d516_mondo.py`.

---

## D517 — I dati che si perdevano: B3 e B6 della mappa delle strutture dati

L'utente (10/12) ha chiesto di correggere B3 e B6 della mappa A001
([A001_mappa_strutture_dati.md](../artefatti/A001_mappa_strutture_dati.md), «Che cosa perde dati oggi»). Sono
difetti: nessuna regola cambia. Viene da D371 e D506 (la vita a parole e le fasce del Master) e da D1 e D368 (le
meccaniche per id, i nomi solo per mostrare).

- **B3 — il riepilogo di una meccanica che usciva vuoto.** `abilita.descrivi` mette i nomi del catalogo al posto dei
  riferimenti e rilegge la meccanica. Il tipo di danno (`Formula.tipo`) e la statistica (`Azione.stat`) accettavano 20
  caratteri, gli altri campi che portano una voce 80, `Formula.stat` 40: un dominio divino o uno status dal nome più
  lungo facevano fallire la rilettura, e `mech_testo` usciva vuoto senza avviso. Ora tutti usano `mech.Short`, lungo
  quanto il nome più lungo del catalogo (`catalogo.NOME_MAX`) più il «#» di un'etichetta. `modo` resta a 20: è un
  vocabolario del motore. Test: `test_b3_nomi_lunghi.py`.
- **B6 — la barra della vita a occhio.** Il frontend teneva una copia delle fasce della vita con i loro nomi
  (`PCT_A_PAROLE`: «Gravemente ferito» = 25), come ripiego quando mancava `vita_pct`. Da D506 il server manda
  `vita_pct` insieme a `stato_vita`, dalle fasce del Master, quindi la copia era inutile, e mentiva se il Master
  rinominava le fasce. Tolta: la barra a occhio viene solo dal server; chi non vede nulla della vita ha la barra vuota.
  Test: `frontend/tests/b6_vita.test.ts`.

---

## D518 — I dati che si perdevano: B4 e B5 della mappa delle strutture dati

L'utente (10/12) ha chiesto di correggere B4 e B5 della mappa A001
([A001_mappa_strutture_dati.md](../artefatti/A001_mappa_strutture_dati.md), «Che cosa perde dati oggi»). Viene da
D1 e D355 (riferimenti per tipo e nome nel file del catalogo), D412, D413 e D462 (l'import non toglie rarità, derivate
e tabelle) e D515 (le parole chiuse del generatore dei PNG).

- **B4 — il generatore dei PNG.**
  - `png/archivio.salva` troncava a 100 caratteri il nome e a 200 il ruolo e il luogo. Ora un testo più lungo della
    sua colonna è un errore (`PngNonValido`, 422 nella Forgia); il limite si legge dalla colonna di `models.Npc`.
  - Una corporatura che il generatore non conosceva diventava «Normale» in silenzio, anche «Robusta» scritta come nel
    database. Ora si legge senza badare alle maiuscole, e una sconosciuta vale «normale» con un avviso nel blocco di
    combattimento (`avvisi`).
  - Le taglie erano scritte tre volte: `models._TAGLIE`, `rules.TAGLIE`, `png/dati.TAGLIE` e `SCALE["corporatura"]`.
    Ora la fonte è una, il CHECK del database (`models._TAGLIE`); le altre la importano o ne derivano le chiavi in
    minuscolo.
  - Test: `test_b4_png_dati_persi.py`.
- **B5 — l'import e l'export del catalogo.**
  - Una formula derivata può indicare una statistica per id (`{"stat": 12}`, app/derivate.py). L'export la scriveva
    cruda, con l'id del database di partenza. Ora la scrive come riferimento (`{"$voce": {tipo, nome, id}}`) e
    l'import la risolve per tipo e nome, come ogni altro riferimento. Nei campi JSON del seme non c'erano altri id
    sotto chiavi diverse da `voce:<id>` e `status_id` (controllato sul file del seme).
  - L'import continua a non togliere rarità, derivate e tabelle (D412, D413, D462). Scelta dell'utente (10/12,
    «Segnalarle»): il rapporto le elenca in `solo_nel_db`, per sezione, solo per le sezioni che il file porta;
    l'anteprima le mostra come «Solo nel DB» con il loro contatore. Il Master le toglie a mano se non servono più.
  - Test: `test_b5_import_export.py`, `frontend/tests/import_export.test.ts`.

---

## D519 — I tipi di legame della mappa sono voci del catalogo

L'utente (10/12) ha chiesto di cominciare il tema T3 della mappa A001
([A001_mappa_strutture_dati.md](../artefatti/A001_mappa_strutture_dati.md), «Riferimenti per stringa o senza FK») dai
tipi di legame della mappa. Viene da D1 (riferimenti solo per id), D6 (catalogo aperto), D112 (nessun comportamento
per nome) e dal precedente del tipo di relazione fra regni (D296), che è già una voce del catalogo.

**Prima.** Gli 11 tipi di partenza stavano nel codice (`TIPI_BASE`, `routers/legami.py`); le modifiche del Master
(nome, tono, nascosto, ordine, tipi propri) in un JSON (`legami_impostazioni.tipi`); legami e segreti indicavano il
tipo con una chiave di testo («amicizia»). I tipi di partenza non si potevano eliminare, gli altri sì.

**Ora** (revisione 0129):
- `voce.tipo` ammette `tipo_legame`. La tabella `tipo_legame` porta `tono` e `ordine`; il nome della voce è
  l'etichetta della freccia. `legame.tipo_id` e `segreto_legame.tipo_id` indicano il tipo per id, con la chiave
  esterna. `legami_impostazioni` si toglie.
- Scelte dell'utente (10/12):
  - **un tipo nascosto è una voce archiviata**, non un campo a parte;
  - **il tono resta un vocabolario chiuso del motore**: `models._TONI_LEGAME`, con il CHECK. Il server manda i toni
    con il loro nome (`toni` nelle risposte della mappa e della gestione); il frontend tiene solo il colore di ogni
    tono;
  - **i legami salvati si convertono**: ogni tipo che c'era diventa una voce, e legami e segreti prendono il suo id.
    È lo stesso tipo, non una fusione di nomi simili (D59). Una chiave che nessun elenco conosceva diventa una voce
    con quel nome e tono neutro.
- Nessun tipo è speciale (D112): i tipi di partenza si rinominano, si nascondono e si uniscono come gli altri. Le voci
  non si cancellano (app/catalogo.py), quindi «elimina» diventa **unisci**: i legami e i segreti passano a un altro
  tipo (`sposta_in`, con le regole dei doppioni di prima) e il tipo si archivia. Un tipo che nessuno usa si archivia
  e basta. Almeno un tipo resta disponibile.
- Il seme: i tipi di partenza li semina la revisione su un DB con utenti, e il seed dell'app su un DB nuovo
  (`tipi_legame.assicura_seed`, per ultimo, così gli id delle altre voci del seme non cambiano). Sono nel file del
  seme del catalogo e viaggiano nell'import/export come le altre voci.
- La creazione in blocco (`POST /api/png/in-blocco`) e il suo vocabolario usano `tipo_id`.
- Modulo: `app/tipi_legame.py`. Test: `test_d519_tipi_legame.py` (anche la conversione avanti e indietro),
  `test_legami_gestione.py`, `test_legami.py`, `test_crea_in_blocco.py`.

---

## D520 — Le prove storiche delle migrazioni si ritirano

L'utente (10/12) ha scelto di ritirare le prove storiche invece di ripararle.

**Prima.** Le prove su DB vecchi delle revisioni fino alla 0094, che il DB vero aveva già passato, erano segnate
`storico` da `tests/conftest.py` (`ULTIMA_REVISIONE_STORICA`) e giravano a parte con `-m storico`. Facevano girare il
codice di revisioni vecchie sullo schema e sul seme di oggi, o confrontavano il risultato con le costanti di oggi: ogni
cambio di schema o di seme ne rompeva qualcuna. Il 3/12 ne falliva 1 su 140; il 10/12, 47 su 142, nessuna per un
difetto delle migrazioni (colonne che una revisione successiva ha cambiato, come `concessione.rarita` nella 0101; voci
in più nel seme; costanti cambiate).

**Ora.** Le 142 prove sono tolte da 57 file, con le funzioni e gli import che servivano solo a loro; il segno
`storico` e il meccanismo che lo assegnava non ci sono più. Restano nella serie normale `test_migrazioni.py`, che
prova la catena intera delle revisioni, e le prove delle revisioni dalla 0095 in poi. Le prove tolte restano nella
storia di git. Si allinea al riordino delle migrazioni ancora da fare, che renderebbe comunque inutili le prove delle
revisioni vecchie.

---

## D521-T — Le risposte del 10 dicembre (parte tecnica)

Realizza [D521](DECISIONI_GAME_DESIGN.md) (precisa D89, D354, D455, D459; chiude D457–D460 per i numeri, con D26).
Revisione 0130, solo seme. Scelte tecniche 5780–5799.

- **I regni a cui un PG è legato** (precisa D354, D489): `regni.parte_del_regno` dà anche «Ha una reputazione verso il
  regno» (una riga di `reputazione` del PG verso quel regno, qualunque valore), oltre a cittadinanza e partenza che
  c'erano già (5762, 5773). La maschera dei nomi (5765) non conta più quel regno fra gli ignoti del PG: il bersaglio
  della reputazione e ogni testo con il nome (un titolo «Re di Frostland») si leggono. Una riga del Master a nulla
  vince ancora (5763), e una su un regno non nascosto resta senza effetto (5761: (d) di 5772 invariato).
- **Le reazioni sono istantanee**: già così (`engine._cast`, 5431): una reazione non canalizza nemmeno con un tempo di
  lancio. Nessun codice; un test.
- **Un ramo matura al suo grado** (precisa D89, D428): `pg_abilita.stato_progresso` non alza più il grado agito del
  cambio al grado ereditato. Il ramo agisce come prima al grado ereditato (`grado_agito_nodo`, il paradigma); il
  progresso usa il grado del ramo, salvo un prestito vero (un livello concesso) o un blocco.
- **La dotazione nasce indossata**: già così da D485 (5682–5684). Un test.
- **Vesti di Stoffa**: la passiva «Vesti di Stoffa» (revisione 0109) prende una riga in più, `derivata difesaMag`,
  parametro `armatura`, `somma 2`, come le Vesti Sacre (D455). La «Difesa magica 2» di `rules.CLASSES` era già il
  testo della creazione: ora è anche il numero che vale.
- **«Focus divino»**: la passiva «Simbolo Sacro» con una riga `potenza` senza miracolo indicato (vale per ogni miracolo
  di chi la porta, `calcolo.per_potenza`), `aumenta 10`, concessa vincolata dal Simbolo Sacro mentre è indossato. Il
  pezzo c'era: la potenza è già solo dei miracoli.
- **Il buono della locanda**: l'oggetto «Buono per una notte alla locanda» (categoria «Voucher», impilabile) con l'uso
  «Notte alla locanda», un'attiva di solo testo (`narrativo`, su di sé, azione libera) che consuma una copia
  (`uso_consuma`) e si usa da posseduto. Il kit comune ne dà 3.
- **Il kit comune come fonte sola: non fatto, manca un pezzo.** Nessun tipo di fonte registrato
  (`concessioni.registra_fonte`) è detenuto da ogni PG: classe, razza, titolo, talento, dio, organizzazione, rango,
  luogo, contesto, missione, status hanno tutti un detentore che non è «ogni PG alla nascita». Una regola non può
  indicare una voce (`regola.valore` è un numero, e CLAUDE.md §3.1 vuole un id con la sua FK). Il kit resta nelle
  quattro classi (D459), e lì si aggiunge il buono. Il pezzo è una scelta del modello: chiesta all'autore
  (DOMANDE_IN_SOSPESO, 5540).
- **I semi provvisori** (D26), scritti da chi costruisce e corretti dal Master nel catalogo: vedi 5786–5790.

---

## D523 — Come si chiudono i temi della mappa A001 e il backlog

L'utente (10/12) ha chiesto di chiudere i punti aperti del progetto: il backlog prima dell'hosting, i temi T1–T8 della
mappa A001 ([A001](../artefatti/A001_mappa_strutture_dati.md)), le regole senza test e l'ottimizzazione dei test
(dove c'è un dubbio, TRIZ). Le funzioni decise solo come contratto (class up, mercato dei talenti, sintesi dei rami,
miracoli analoghi, dati della specie) restano fuori. Le sue scelte di modello:

- **T1, il portatore unico** (con D522): una tabella `portatore` (id, tipo) come `voce` per il catalogo; PG, PNG ed
  esemplari ne hanno una riga e le tabelle di stato puntano a `portatore_id`. Ogni tabella ammette ogni portatore.
- **T3, i legami della mappa**: ogni estremità è tipata, una colonna per genere con la sua chiave esterna (portatore,
  voce per regni e organizzazioni, possedimento, persona scritta a mano) e un CHECK che ne vuole una sola.
- **I dati del DB vero si convertono** nelle revisioni, non si ricreano.
- **T5, i doppioni**: una copia sola, quella con colonne e chiavi esterne; una copia che serve per velocità si ricava.
- **I campi di testo vecchi del PNG** (su fiducia, debiti e «cosa sa» precisata da D536): la fiducia diventa la reputazione del PNG verso il PG; debiti e «cosa sa»
  diventano legami della mappa (Debito / favore, Conoscenza); segreto e storia restano testo, come note del Master.
- **T6, due modelli per un concetto**: uno solo per concetto, con conversione; dove i due non sono lo stesso concetto
  si dice all'utente invece di unirli.
- **Le rarità e gli slot dell'equipaggiamento diventano voci del catalogo** (D6), con il seme di oggi.
- **Eccezioni allo schema contro D112**: forme generali (flag, fonti qualsiasi, una fonte_id sola, dati per
  comportamento); ciò che è grammatica del motore resta, annotato.
- **T7, il tempo**: date come date, la sessione come chiave esterna, ogni registro con la stessa forma del «quando»
  (sessione, ora di gioco, ora reale). Lo studio del tempo asincrono resta aperto.
- **Squash delle migrazioni**: per ultimo, dopo i cambi di schema, con il DB vero portato prima all'ultima revisione.

---

## D524 — Un vocabolario, una fonte: il tema T2 della mappa A001

Chiude il tema T2 della mappa A001 ([A001](../artefatti/A001_mappa_strutture_dati.md), «Vocabolari in N copie»), come
D523 chiede per i temi della mappa. Viene da D1 (riferimenti per id, il nome serve a mostrare) e dalla regola del
`CLAUDE.md` (§2, «Vocabolari del motore e vocabolari del mondo»): un vocabolario del motore sta in Python in un punto
solo, chi ne ha bisogno lo importa, e il frontend lo riceve dal server invece di ricopiarlo. Nessun cambio di schema:
dove c'è un CHECK, il CHECK e la costante Python leggono la stessa tupla di `models.py`, con lo stesso testo di prima.

**Il server manda i vocabolari.** `app/vocabolari.py` li raccoglie con i nomi, in `GET /api/rules` (`vocabolari`):
numeri romani, posizioni e distanze, unità del tempo (da `mech.CD_SECONDI`) e la regola `turno_secondi`, scala, campi
e tipi della visione, nomi dei tipi di voce e dei tipi di abilità (anche al plurale), tipi delle richieste di abilità,
fiducia, flag e generi di requisito delle organizzazioni, comportamenti (dati richiesti, un tipo solo, «ogni tipo»,
danno, si consumano), origini dei punti, slot, limiti del diario, la rarità del colore di ogni grado di maestria.
Il frontend li legge da `lib/vocabolari.ts`, che AppData imposta all'avvio come i calendari (D380); i test del
frontend ne usano la copia `frontend/tests/vocabolari.json`, che `test_d524_vocabolari.py` tiene uguale al server.

**Una fonte nel server.**
- Posizioni: `rules.POSITIONS`; l'asse della distanza è `rules.DISTANZE`, una parte dello stesso elenco. Tolti
  `engine.POSITIONS` e la copia del frontend.
- Visione: la scala è `models._GRADI_VISIONE` (i due CHECK ne prendono il massimo); `visione`, `engine`,
  `dati_comportamento` e `regole` (in maiuscolo) la importano; `engine.CAMPI_VISTA` si ricava da `_CAMPI_VISIONE`. I
  nomi dei tipi di chi guarda e dei dati stanno in `visione.py`.
- Statistiche di combattimento: `mech.STAT_COMBATTIMENTO`, con `mech.STAT_DIFESE`; `rules.STAT_SCONTRO` le aggiunge il
  Bonus Fortuna; le regole dei valori di partenza (`engine._REGOLA_STAT`) si ricavano dalle chiavi.
- Vocabolari del DB copiati a mano: `insight`, `presenti`, `reputazione` e `calcolo` importano da `models`.
- Fiducia del PNG: `rules.TRUST_LEVELS` (`schemas.Trust` e `in_blocco.FIDUCIA` la importano). Resta com'è finché
  diventa la reputazione del PNG (D523).
- Tempo: le unità sono `mech.CD_SECONDI`; `calendario`, `calendari`, `presenti`, `eventi`, `rules.durata_circa` e
  `rules.durata_testo` le leggono di lì.
- Doppioni letterali: `abilita.TIPO_FORGIA` è `forge.CATALOGO_TIPO`, `abilita._OP_DANNO` è `mech.OP_DANNO`,
  `concessioni.NOMI_STATO` è `statistiche_fonte.NOMI_STATO`; le fonti senza modificatori sono
  `statistiche_fonte.TIPI_FONTE` (anche nel messaggio di `concessioni`); `mech.describe_effect` prende il nome
  dell'evento da `EVENTS` e tiene solo le frasi che lo dicono diversamente.
- Nomi dei tipi di voce: `catalogo.NOMI_TIPI_VOCE`, con tutti i tipi (un test lo controlla).
- Romani: `rules.ROMAN` (anche `png/dati.GRADI`).

**Dove le copie non erano d'accordo.**
- **B1, le posizioni.** Il motore conosceva 3 posizioni, la scheda 5: una spinta su un PG «Elevato» o «Coperto» lo
  portava a «Media distanza». Ora «sposta» muove solo lungo l'asse della distanza, e una posizione fuori dall'asse
  resta. *Da confermare*: l'alternativa è che spingere tolga dalla copertura o dall'altura (una posizione sull'asse,
  per esempio «Media distanza»); il cambio è una riga in `engine.py`. Test: `test_d524_vocabolari.py`.
- **Il tipo di voce `regno`** si chiamava «Regno» nell'elenco «Da completare» e «Organizzazione» nell'import: vale
  «Organizzazione», perché dal D329 la voce `regno` è ogni organizzazione. Nell'import mancavano calendario, preset e
  spunto, ora ci sono.
- **Passiva e attiva** si chiamavano «(di un titolo)» nel server: una passiva o un'attiva la concede qualunque fonte
  (D113, D121), quindi «Passiva» e «Attiva» come nel frontend.
- **Numeri romani oltre il X**: due copie del frontend scrivevano «11», una «XI»; vale «XI».
- **Il turno di 6 secondi** era fisso in quattro punti del frontend (status addosso, tempo, durate del catalogo, conto
  delle ricariche): ora è la regola `turno_secondi`.

**Tolti perché il catalogo li copre o nessuno li usava.** `rules.RACES_KNOWN` (le razze sono il catalogo, D6),
`mech_templates.CLASS_MECH` (solo due test: il modello che serviva è ora nel test), `schemas._Item` (non usato),
`JOURNAL_LIMITS` del frontend (i limiti del diario arrivano dal server).

**Restano, con il motivo.**
- `rules.SKILL_TYPES` valida ancora il wizard delle skill della Forgia: sostituirlo con le categorie di skill del
  catalogo cambia il wizard (il tipo diventa una categoria per id, e `GRADE1_RULE` è un testo per tipo). È un
  vocabolario del mondo che va portato nel catalogo.
- `rules.RACE_TEMPLATES`: testi dell'ambientazione per il wizard delle razze, contenuto da portare nel catalogo delle
  razze.
- `calcolo.DERIVATE_DI_AZIONE`: è una classificazione (quali derivate legge un'azione), non una copia; un test
  controlla che stia dentro le statistiche dello scontro.
- Slot e rarità: il frontend li riceve dal server; diventano voci del catalogo con D523, in un altro lavoro.
- I colori del frontend per valore (fiducia, tipo di abilità) restano: sono presentazione, non vocabolario.
- Gli atteggiamenti dei PNG (`png/dati.ATTEGGIAMENTI`, le chiavi delle regole di partenza in `regole.py`,
  `lib/png.ts`) non erano nella tabella del T2: restano da unire.

Modulo: `app/vocabolari.py`, `frontend/src/lib/vocabolari.ts`. Test: `test_d524_vocabolari.py`,
`frontend/tests/d524.test.ts`.

---

## D525-T — Le conferme del 10 dicembre nel programma

Realizza tre punti di [D525](DECISIONI_GAME_DESIGN.md) (gli altri sono conferme di ciò che il programma già fa). Nessuna
revisione: bastano le colonne che ci sono.

- **L'EXP dei PNG nemici.** `forge.righe_exp_png` fa di ogni PNG nemico una riga di `rules.exp_for` con il suo livello,
  `count` 1 e la rarità del livello (`rules.rarity_for_level`, la scala di D413): la contano la stima dell'incontro
  (`encounter_compute`, `encounter_build`) e la chiusura dell'incontro della Forgia (`routers/forge._exp_rows`, che legge
  i PNG dell'incontro con `_png_potenza`). Alla chiusura dello scontro `ricompense._livello_rarita` dà a un PNG la
  rarità del suo livello invece della prima della scala. Un PNG alleato non dà EXP. Test: `test_d525.py`.
- **La catena dei luoghi.** `fonti_mondo.catena` (il luogo e i suoi contenitori) e `fonti_mondo.contenuti` (il luogo e
  ciò che vi sta dentro) seguono `possedimento.contenitore_id` senza ripetere un luogo, così un ciclo nei dati non le
  blocca (il programma non ne scrive: `regni._contenitore`). `_luoghi` dà a «vive» tutta la catena; i detentori di un
  possedimento o di un tipo, per «vive», sono anche chi vive in un luogo che vi sta dentro (e così `abitanti`). Cambiare
  il contenitore di un possedimento riallinea chi ci vive (`regni.modifica_possedimento`, `fonti_mondo.cambio`).
- **La missione rifiutata.** Il pezzo che c'era è la riga dell'offerta del PNG (`missione_offerta_png`, stato
  «rifiutata», `decisa_at`): `_Lettore` la legge come una via per conoscere la missione, l'ultima. `_Lettore.fermo`
  dice l'ora del rifiuto quando nessun PG che guarda conosce la missione per un'altra via; allora `per_giocatore`
  mostra la missione com'era a quell'ora con i tempi che le tabelle già scrivono, come la storia di D263: niente
  obiettivi nati dopo (`creato_at`), niente segreti rivelati dopo (`rivelato_at`), le `chiusure` entro quell'ora
  (`chiusa_at`), e `ferma_al`. Le partecipazioni degli altri non le vedeva già (D274). Una riga del Master per chi
  guarda vince. Lo schermo segna la missione «rifiutata» fra le Conosciute.

**Da confermare** (nessuna tocca i numeri delle regole):
- *Si trova solo dove si trova*: la catena vale per chi ci vive, come dice D525; chi si trova nel quartiere non si trova
  anche nella città. Alternativa: la catena anche per «si trova». Costo: una riga in `fonti_mondo._luoghi` e i due
  `_detentori_in`.
> La seconda voce qui sotto è superata da D527: titolo, descrizione e finali restano com'erano al rifiuto.

- *Ciò che non ha un'ora non si ferma*: titolo, descrizione, rarità e finali del modello si leggono come sono adesso,
  perché né la missione né `missione_finale` ne tengono la storia (un finale aggiunto al modello dopo il rifiuto si
  vede). Alternativa: un'istantanea della missione scritta al rifiuto. Costo: una colonna JSON su
  `missione_offerta_png` (una revisione) e la lettura in `per_giocatore`.
- *Chi l'ha rifiutata non se la prende da sé* («Me la prendo» risponde 409 finché il Master non la offre di nuovo),
  come prima di D525, quando non la conosceva più. Alternativa: se la prende come una missione conosciuta. Costo: due
  righe in `prendi` e il bottone in `components/missioni/Giocatore.tsx`.

---

## D526 — Le precisazioni di D523

L'utente (10/12), sulle forme generali di D523:

- **I campi dell'abilità valgono per ogni sottotipo** (D112): potenza, sfera, categoria, livello di lancio, «vale
  usando»; vuoto significa «non definito» (D6) e il motore li usa dove ci sono. Spariscono i CHECK per sottotipo.
- **«Di sistema» di statistiche e risorse diventa un flag del catalogo** («usata dal motore»), con la stessa
  protezione dall'archiviazione; la colonna se ne va.
- **Un avviso di combinazione lega due voci qualsiasi**, non solo classe e regno; resta un avviso (D10).
- **I tipi TypeScript del frontend si generano dai modelli di risposta** con il pacchetto di sviluppo
  `openapi-typescript` (l'utente ha dato il permesso di aggiungerlo).

---

## D527-T — Le risposte alle ipotesi di DA_RIVEDERE (parte tecnica)

Realizza D527 (game design). Prima parte, senza revisioni dello schema:
- **Bonus EXP**: `ricompense.con_bonus` moltiplica l'EXP di ogni PG per la derivata `bonusExp` della sua scheda, dopo
  l'eventuale divisione nel gruppo; vale alla chiusura di uno scontro e di un incontro della Forgia. La stima
  dell'incontro nel wizard mostra ancora l'EXP senza il bonus.
- **Il morto** (`portatore_motore.morto`: la morte segnata dal Master e 0 HP) non rigenera, in scontro e fuori. Chi è
  solo a terra rigenera come prima.
- **«Finché l'origine lo mantiene» senza origine**: lo decide `status.alla_scadenza`, per lo scontro e per il tempo.
- **I tipi di possedimento nel dominio**: i modificatori del tipo contano una volta per ogni possedimento del titolare.
- **«Usando» una sfera**: gli usi per ricarica si leggono con i nodi scelti al lancio (`engine.attivi_di`); ciò che
  lo schermo mostra prima di scegliere i nodi non li conta ancora.

Terza parte, con la revisione 0131:
- **La dotazione** è un tipo di voce (`dotazione`) e una fonte come le altre (`fonti_mondo`, `app/dotazioni.py`): la
  detiene ogni PG per ogni dotazione non archiviata. La nascita di un PG (e la sua anteprima) la consegna dopo la
  classe. La revisione sposta su «Dotazione comune» le sette concessioni identiche delle quattro classi di partenza.
  Nel catalogo, Dotazioni.
- **«Incantatore»**: la concessione del Mago è vincolata; l'istanza consegnata a chi è ancora Mago, o di una sua
  specializzazione, diventa quella vincolata. A chi ha cambiato classe resta la sua: la revisione lo scrive nel registro.
- **La partenza da un luogo**: `characters.luogo_di_partenza_id` e `possedimento.partenza` (il segno del Master).
  La creazione vuole un regno oppure un luogo; con un luogo, regno di partenza e cittadinanza restano vuoti.
- **La missione rifiutata**: `missione_offerta_png.istantanea` tiene la missione come la vedeva quel giocatore. Su un
  obiettivo o un finale vale ancora la riga del Master; un rifiuto di prima, senza istantanea, si legge come prima.

**Da confermare**: per i PG che esistono già la dotazione comune conta come già ricevuta, anche per chi è nato prima
del kit o con un'altra classe: nessuno riceve nulla adesso. L'alternativa è consegnarla a chi non l'ha avuta; costa
togliere quelle righe di `consegna`, e da un DB già migrato non si sa più quali sono.

---

## D528 — Gli ultimi numeri di regola escono dal codice

Completa D461 e D524 (CLAUDE.md, §2 e §3). Il comportamento non cambia: ogni regola nasce col valore che aveva nel
codice, come seme provvisorio (D26).

- **I numeri** sono in `regole.NUMERI_RIMASTI` e, per i PNG, in `regole.NUMERI_PNG`: il progresso con cui nasce
  un'abilità data dalla Forgia o da una richiesta, quanto vale un insight, gli aumenti per grado di una skill d'arma,
  le azioni di un turno e il dado dell'iniziativa, i valori che il motore usa per un'abilità che non li scrive
  (resurrezione, legame, doma, rivela, «danno e cura», cura in eccesso, soglia di stack), l'uso traverso di una
  sfera, la rinascita dopo la morte, i critici del d100, il bottino proposto, e cinque gruppi di numeri del generatore dei PNG.
- **Nessuna revisione**: una regola senza riga vale il suo seme (`regole.valore`, `quadro.regola`), e la riga nasce
  quando il Master la cambia. Alternativa: seminarle con una revisione. Costo: una revisione di soli dati.
- **Dove una regola c'era già e il codice la scavalcava**, adesso la legge: il moltiplicatore del critico nella stima
  del gesto, il danno di un incantesimo nelle descrizioni, il livello massimo di magia, la X predefinita, e i numeri
  dell'affinità e della scena dei PNG (una regola messa a 0 tornava al valore di partenza).
- **Gli atteggiamenti dei PNG** hanno una fonte sola, `png/dati.NOMI_ATTEGGIAMENTI`: le regole del primo contatto e il
  client li prendono da lì.
- **Il client riceve i numeri che cita**: `GET /api/rules` manda `vocabolari.regole`, i valori di adesso delle regole
  elencate in `vocabolari.REGOLE_PER_IL_CLIENT` (già mostrati a tutti nei testi), e il client li legge con `regola`
  di `frontend/src/lib/vocabolari.ts`.
- **Restano nel codice** perché non sono regole: i tetti tecnici (lunghezze, catene, quanti elementi in una volta),
  le unità di misura (il giorno, il mese, il 100% di un grado), i minimi che tengono vivo il calcolo (almeno 1 HP) e
  le scelte di interfaccia (colori, gradi dell'anteprima di un miracolo).
- Le voci che il codice elenca ancora come contenuti (categorie del bottino, ambienti, relazioni, modi di acquisire
  una skill) non sono numeri: diventano catalogo con l'entità che le riguarda, non qui.

---

## D522-T — Il portatore unico

Realizza D522 e il tema T1 di D523. Revisione `0132`.

- **La tabella `portatore`** (id, tipo fra `pg`, `npc`, `creatura`): una riga per ogni PG, PNG ed esemplare, che la
  indica con `portatore_id` (obbligatorio, unico). I loro id non cambiano: stanno nei JSON, nei registri e negli
  indirizzi. La riga nasce e se ne va con l'entità in un punto solo, `app/attori.py`.
- **Trentuno tabelle** hanno `portatore_id` (o `<prefisso>_portatore_id`) al posto di `pg_id`, `npc_id` e `creatura_id`, con
  lo stesso ON DELETE, i vincoli di unicità e gli indici tradotti: statistiche, risorse, classi, titoli, talenti,
  devozione, doni, tratti, abilità, status (anche chi lo ha causato), oggetti, ricariche, scudi spesi, consegne,
  insight, appartenenze, usi, tempo vissuto, reputazione e la sua storia, visione (chi vede, che cosa, da chi), tocchi
  e contatti, vassallaggi, seggi, possedimenti, missioni (origine, allegati, membri, committenti), offerte.
  Una famiglia che ammette anche altro (regno, seggio, voce) tiene quelle colonne e il suo vincolo.
- **Ogni portatore è ammesso**: il Master dà classi, titoli, talenti, devozioni e abilità anche a un esemplare
  (`/api/classi/creatura/…` e le rotte gemelle), che può anche tenere un seggio, un titolo su una terra, un
  vassallaggio, offrire e commissionare.
- **I modelli tengono `pg_id`, `npc_id`, `creatura_id`** come proprietà ricavate (`attori.attore`): si leggono, si
  scrivono e si confrontano, ma nel DB non esistono. I JSON di richieste e risposte restano quelli di prima. Un id
  senza il suo portatore è un errore quando si salva.
- **Una fonte sola** per tipi, classi e nomi: `app/portatore.py` nel server e `frontend/src/lib/portatori.ts`, che
  prende i nomi da `vocabolari.portatori`.
- **Tornando indietro** le righe che lo schema di prima non sa scrivere (la classe di un esemplare…) si tolgono, con
  un avviso nel registro.

**Da confermare**:
- le colonne che per regola indicano un solo tipo restano com'erano: il PG di un innesco, di una partecipazione, di
  un'offerta di missione, di una presenza e di una ricompensa, il PNG verso cui si ha reputazione. L'alternativa è
  convertirle quando la regola cambia: una revisione per tabella;
- un esemplare in combattimento usa ancora i numeri della scala del suo livello e le statistiche della specie (D205,
  D233), a cui si sommano le sue e ciò che gli danno le fonti; la specie resta ciò che è, non una razza. L'alternativa
  è farlo calcolare come un PG: cambia il bilanciamento;
- un giocatore non può scegliere un esemplare come parte di un'offerta: lo fa il Master. L'alternativa è una riga
  nell'elenco di chi può ricevere;
- l'interfaccia del Master per dare classi, titoli, talenti e devozioni a un esemplare non c'è ancora: ci sono le
  rotte. L'alternativa è un riquadro nel pannello della tab «Pet»;
- la reputazione di un PNG o di un esemplare ha posto nel DB, ma le rotte la scrivono ancora solo per un PG.

---

## D529 — Il catalogo di un DB nuovo ha una fonte sola

Completa D414 e D467: il file del seme non è più lo specchio del codice, è la fonte. Il contenuto di un DB nuovo non
cambia.

- **Il catalogo** viene solo da `app/seme/catalogo.json`: `seed.semina_catalogo` lo importa con i suoi id. Le costanti
  del seme e le funzioni `assicura_*` che lo ricopiavano nel codice non ci sono più, e l'app non carica più i moduli
  delle revisioni.
- **Il mondo** (ciò che l'import del catalogo non porta, `catalogo_json.FUORI`) viene da `app/seme/mondo.json`, scritto
  da `app/mondo.py`: i regni con popoli, culti, mercato, cambi, relazioni e seggi, i possedimenti con le misure, gli
  ambiti dei preset che indicano un regno o un possedimento, le fasce della vita, i mezzi di viaggio. Le voci si
  indicano per tipo e nome, come nel file del catalogo.
- **Nel seed del codice** (`app/seed.py`) restano solo i dati di esempio: utenti, PG, PNG, gruppo, campagna, sessioni,
  gilde e reputazioni, missioni, problemi. I PG di esempio contano come già serviti dalla dotazione (D527).
- **Restano in `app/regole.py`** i valori di partenza delle regole (`REGOLE`, `CRESCITA_SEED`, `VISIONE_SEED`): sono la
  definizione della regola (nome, minimo, massimo) e ciò che vale finché non ha una riga (D528). Un test controlla che
  il file dica gli stessi numeri.
- **Restano le revisioni** con il loro seme: un DB nuovo le percorre tutte, fino alla revisione base unica (D415).
  Fino ad allora una voce che una revisione semina non si toglie né si rinomina solo nel file: su un DB creato da zero
  la riscrive la revisione. `app/seme/preset.json` resta perché lo legge la revisione 0126.
- **`python -m scripts.seme_json`** non genera più il file: lo importa in un DB temporaneo, senza le revisioni, e lo
  riscrive in ordine (una voce nuova senza id riceve il primo libero). Con il percorso di un file esportato da Mondo →
  Catalogo, aggiunge anche quello.
- **Restano fuori**: `rules.RACE_TEMPLATES` (i modelli di razza della Forgia portano origine e relazioni, che la tabella
  delle razze non ha, e il wizard rifiuta i nomi già nel catalogo) e `rules.SKILL_TYPES` (chiavi chiuse che le regole
  del grado I leggono, salvate nelle bozze). Portarli nel catalogo cambia il modello o il comportamento: si chiede.

---

## D530 — Il contratto fra server e frontend: modelli di risposta e tipi generati

Realizza il tema T4 (D523, D526; [A001](../artefatti/A001_mappa_strutture_dati.md)). Le risposte non cambiano, salvo i
due difetti in fondo.

- **Che cosa manda una rotta** lo dice un modello in `backend/app/risposte`, un modulo per dominio. La rotta lo
  dichiara con `responses=RISP.forma(Modello)`. I vocabolari chiusi sono quelli del motore, importati.
- **A run time i modelli non fanno nulla.** `response_model` è escluso: toglierebbe i campi non dichiarati, cambierebbe
  i numeri, rallenterebbe le rotte più usate, e un modello sbagliato diventerebbe un errore al tavolo. Il costo è solo
  circa mezzo secondo all'avvio. I modelli sono severi, e il confronto si fa
  **nei test**: `tests/contratto.py` legge ogni risposta JSON di tutta la suite e fallisce per un campo in più, uno in
  meno o un tipo diverso. Una risposta che nessun test chiede non è verificata.
- **I tipi del frontend nascono da lì**: `scripts/openapi_json.py` scrive `frontend/openapi.json`, `npm run tipi` (con
  `openapi-typescript`) scrive `frontend/src/api/generated/tipi.ts`, e i tipi di `frontend/src/api` sono nomi per
  `Risposte["…"]`. Due test falliscono se uno dei due file resta indietro. Una chiave che può mancare è `forse()` nel
  modello e `campo?:` nel tipo; `null` è un valore.
- **Una rotta nuova dichiara la sua risposta**: un test elenca le sole che non lo fanno, con il motivo (le routine, che
  non hanno una pagina; l'editor generico delle voci; import ed export del catalogo).
- **Restano a mano nel frontend**: i corpi delle richieste, la bozza della Forgia e i suoi calcoli (`Draft`,
  `Computed`: la forma dipende dal tipo di voce) e qualche tipo composto dal client.
- **Un nome, una forma**: i tipi del frontend che si chiamavano allo stesso modo per cose diverse (StatusDef,
  CategoriaCorpo, Misura, Membro, TipoDato, Bozza…) hanno nomi diversi, e quelli identici sono uno solo.
- **I corpi delle modifiche** presi come `dict` sono modelli Pydantic dove il comportamento resta identico
  (`errors.inviati`: valgono i soli campi scritti, anche quelli scritti null). Restano `dict` la modifica di un PG (i
  messaggi sui campi vietati o tolti vengono prima della validazione) e la creazione generica di una voce (i campi
  dipendono dal tipo).
- **Campi tolti** perché nessuno li leggeva: `library_skills` e `creature_mult` dalle risposte della Forgia e delle
  regole.
- **Difetti trovati e corretti**: la chiusura di una missione mandava come `nuova` la riga del database della missione
  successiva; il dettaglio di un regno mandava un campo interno (`_possedimenti`).

## D533 — I riferimenti tipati e il tempo: i temi T3 e T7 della mappa A001

Chiude i temi T3 (riferimenti per stringa o senza chiave esterna) e T7 (tempo) della mappa A001
([A001](../artefatti/A001_mappa_strutture_dati.md)), come D522 e D523 chiedono. Revisione 0133: i dati si convertono.

**T3, i riferimenti**
- **I capi di un legame** hanno una colonna per genere con la sua chiave esterna (portatore, regno o organizzazione,
  possedimento, persona scritta a mano) e un CHECK che ne vuole una sola. `app/estremi.py` è il solo posto che
  traduce fra le colonne e la chiave delle rotte («pg:3»): i JSON non cambiano. Un esemplare può stare in un legame
  (D522): chiave «ese:3», fra le scelte del Master. Regni e organizzazioni puntano a `regno`, che ne garantisce il tipo.
- **La mappa ridisposta**: `mappa_disposizioni` dice di quale PG è la mappa (`char_id`; vuoto = quella del Master); le
  posizioni stanno in `mappa_posizione`, con i nodi tipati come i capi.
- **Le chiavi esterne che mancavano** ci sono, con l'ON DELETE di ciò che il programma faceva a mano: un tiro, una
  richiesta di tiro, un legame e una persona se ne vanno con il PG; una pagina di diario lo perde; un segreto se ne va
  con il legame; uno scontro perde l'incontro tolto dalla Forgia.
- **Una derivata** si indica per id (`derivata_id` in `abilita_dato` e `modificatore`). Nei JSON e nel file del seme
  resta la sua chiave.
- **Il tipo di una voce indicata** sta in `app/tipi_voce.py` (una chiave esterna verso `voce` non lo garantisce): lo
  controllano il salvataggio e l'import del catalogo; un test vuole ogni colonna nell'elenco.
- **Le statistiche della scheda** arrivano al client con il loro `stat_id`.

**T7, il tempo** (`app/quando.py`)
- **Un momento vero è una data** (`DATETIME`, UTC, vuota se non si sa). Un solo tipo, `Istante`, la legge e la scrive:
  nel codice e nei JSON resta il testo ISO di sempre. Vale per tutte le colonne `at` e `…_at`.
- **La sessione di una riga è `sessione_id`** verso `sessione_tavolo`; nei JSON resta il numero.
- **Ogni registro dice quando allo stesso modo** (`Quando`: sessione, ora di gioco, `at`): usi, ricompense, tiri e
  rettifiche, diario, novità, reputazione, storia dei regni, report, cambi di regola, contatti. Chi scrive una riga
  chiama `sessioni.quando(db)`. Nel registro dei contatti l'ora di gioco è l'orologio della campagna, accanto ai
  presenti che già c'erano: lo studio del tempo asincrono (D261) resta aperto.

**I riferimenti rotti che la conversione trova** si tolgono o si svuotano come il programma già li trattava, con una
riga nel registro della migrazione. Tornando indietro si perdono i legami con un esemplare.

**Resta com'era, e perché**
- `regola_cambio.chiave`, `admin_log`, `campaigns.master_name`, i nomi in `uso_abilita.bersagli` e in
  `incantesimo_visto.chi`: sono storia (D263). `porzione.entita` e `routine.stop` indicano già per id.
- `roll_oggetto.istanza_id` resta senza chiave esterna: il tiro ricorda la copia anche quando non c'è più.
- `tipo_danno_sistema` e `tipo_danno_voce_id` restano due colonne (D41).
- **Serve un modello nuovo, quindi si chiede**: le classi, le razze, i regni e i titoli che la Forgia indica per nome;
  razza, regno e zona del generatore dei PNG; `status_istanza.chiave`; le statistiche per codice alla creazione di un
  PG; `campaigns.session` accanto a `sessione_tavolo` (T5).

**Da confermare**:
- i registri di prima della revisione che non dicevano la sessione (tiri, novità, reputazione, regni, report) restano
  senza. L'alternativa è ricavarla dall'ora di gioco, che due sessioni possono condividere;
- i giocatori scelgono un esemplare per un legame solo se compare già in un legame che vedono, come per i PNG;
- l'autore di un tiro o di una pagina il cui utente non c'è più resta vuoto. L'alternativa è toglierli;
- `contatto_tempo.ora_gioco` si può togliere con una revisione se lo studio del tempo asincrono vorrà altro.

## D535 — Gli elenchi del mondo escono dal codice

> **Precisata da D662-T.** Il bottino userà le categorie degli oggetti; il tipo `categoria_bottino` se ne va.

Le scelte sono dell'autore (11/12/2026). Realizza il principio del [CLAUDE.md](../../CLAUDE.md) (§2): un vocabolario del
mondo sta nel catalogo. Revisione 0135.

- **Quattro tipi di voce nuovi**: `ambiente` (dove si svolge un incontro), `categoria_bottino` (ciò che il profilo di
  drop pesca), `modo_acquisizione` (come si acquisisce una skill), `rapporto_razze`. Ognuno ha una tabella con il solo
  `ordine`, un modulo unico (`app/elenchi.py`) e una schermata, Mondo → Catalogo → Elenchi. Viaggiano nell'import JSON e
  i valori di partenza, quelli di prima, sono nel file del seme. Chi li usa indica l'id, dentro `forge_entries.data` come
  già `oggetto_id`.
- **Le categorie delle skill** prendono il posto dei tipi di skill del wizard, per id. La proposta per il Grado I è
  `categoria_skill.primo_grado`, un testo del Master (Mondo → Abilità).
- **Nessuna categoria è speciale** (D112): il wizard non parte più da «Combat» con le righe delle armi già scritte; la
  regola delle armi è un pulsante, per ogni skill. La meccanica di una skill nuova porta come etichetta la sua
  categoria: quella del catalogo che ha il nome, o un altro nome, della categoria, se c'è.
- **Le razze dell'ambientazione** sono voci del catalogo. Nel seme Drow, Svirfneblin, Duergar e Halfling prendono la
  descrizione che mancava; le altre quattro sono quelle che il catalogo ha già (Elfo, Nano, Dragonide, Elementale
  minore: D538), con la descrizione dell'ambientazione dove la loro è vuota. Origine e rapporti stanno nella
  descrizione. In un DB che c'era già la revisione aggiunge, come abbozzi, solo le prime quattro, se nessuna voce ha
  quel nome o altro nome.
- **Le parole dell'affinità** di un PNG sono le fasce di una scala della reputazione, con il bersaglio nuovo `affinita`:
  si cambiano dove si cambiano le altre scale. Il PG non ne ha righe di reputazione.
- **Il profilo di drop** pesca come prima, nell'ordine dell'elenco. Con meno di tre categorie si ripetono; senza, la
  riga dice solo la rarità.
- **Ciò che è scritto prima** si apre ancora: una bozza con il testo prende l'id della voce con quel nome o altro nome,
  e la revisione converte la libreria. Un testo che non è nessuna voce resta com'è.
- Test: `test_0135_elenchi.py`, `frontend/tests/forgiaElenchi.test.ts`.

---

## D538-T — La razza di partenza e la razza che non si chiede più

Realizza D538. Revisione 0136.

- **`razza.di_partenza`** (vero o falso): la razza con cui nasce ogni PG. Al più una: la scelta la fa `app/razze.py`
  (segnarne una la toglie alle altre, archiviarla la toglie) e un indice parziale la impone. Si spunta in Mondo →
  Catalogo → Razze; nel seme è «Umano». Il codice non nomina nessuna razza. Nell'import JSON quella del file prende il
  posto di quella di prima.
- **La nascita di un PG** dà quella razza con `razze.assegna`, quindi con ciò che concede; l'anteprima della creazione
  fa lo stesso. Senza razza di partenza si nasce senza.
- **I PG che c'erano**: la revisione segna «Umano» (nome o altro nome, non archiviata; se non c'è, nessuna) e dà la
  razza di partenza ai PG senza razza, non ai PNG. Scrive solo la razza: se questa concede qualcosa, le consegne non
  arrivano e il registro lo dice. Nel seme «Umano» non concede nulla.
- **La richiesta**: un tipo di voce dice se la chiede anche il giocatore (`TipoVoce.la_chiede_il_giocatore`); la razza
  no. La rotta risponde 422 e il tipo non compare fra quelli proponibili. Le richieste aperte si decidono ancora.
- Nessun pezzo nuovo per la missione: la sua ricompensa con una razza la dà già (D262).
- Test: `test_0136_razza_di_partenza.py`.

---

## D534 — Un concetto, un posto: i temi T5 e T6 della mappa A001

Realizza D523 e D526 per i temi T5, T6 e «Difetti di design per eccezioni» della mappa
[A001](../artefatti/A001_mappa_strutture_dati.md). Revisione `0134`: i dati si convertono, avanti e indietro.

- **Rarità e slot sono voci** (tipi `rarita` e `slot`). `rarita.voce_id` è la chiave della tabella e ogni `rarita_id`
  la indica; `oggetto_slot.slot_id` indica lo slot. La chiave stabile resta, e le risposte la mandano come prima. Nel
  catalogo il nome è unico per tipo: «Anello» e «Ninnolo» sono «Anello 1» e «2», «Ninnolo 1» e «2».
- **I campi dell'abilità valgono per ogni sottotipo** (D526). Restano i vincoli che D526 non nomina: un miracolo ha il
  suo dio e solo lui (D16), una variante è di un incantesimo, un ramo è di una skill (D20).
- **Flag**: `di_sistema` (statistiche e risorse) e `cavalcabile` (creature) sono in `catalogo.FLAGS`. Un file di prima
  che li porta come dati si importa.
- **Un avviso di combinazione** lega una o due voci qualsiasi (`voce_id`, `altra_id`). Compare dove si scelgono le voci,
  cioè alla creazione.
- **Una copia sola** (T5): il nome del dominio di un dio è della voce del dominio; il portatore e l'abilità di un
  insight sono quelli della sua istanza; ruolo e luogo di un PNG stanno nelle colonne, e `serialize.scheda_di` li
  rimette nella scheda; la meccanica esce dalle API una volta (`mech`); il riepilogo di una voce della Forgia che sta
  nel catalogo si compone leggendolo; la formula della vita di un PNG è quella della risorsa.
- **Un modello per concetto** (T6): la scala del favore divino era la reputazione verso gli dei (D334), e non la
  leggeva più nessuno: se ne va.

**Restano, perché non sono lo stesso fatto o lo stesso concetto:**

| Che cosa | Perché |
|---|---|
| il nome di una voce della Forgia | è con quello che la voce nasce quando non ha ancora una definizione; si mostra sempre quello del catalogo |
| `npcs.place` e `npcs.possedimento_id` | il testo della zona del generatore, e dove il PNG vive (D496) |
| la razza nella scheda di un PNG | è lo strato da cui è stato composto (D107), non la sua razza |
| `reputazione.valore` e la sua storia | il valore di adesso e la cronaca: la cronaca può cominciare dopo |
| `pg_titolo.unico_blocco`, `abilita.sottotipo`, `visione.chiave`, `characters.name_key`, `missione_partecipazione.stato` | copie che un vincolo del database usa |
| `scontri.state` | la fotografia con cui il motore lavora (D224-T) |
| seggio e rango | un seggio può tenerlo chi non ha quel rango |
| `resources`/`risorse`, `code`/`codice` nelle risposte | la forma HTTP, non un dato salvato due volte |
| `tickets` e `issues` | una richiesta ha un autore, un dialogo e l'archivio; una questione è un appunto del Master che resta |
| `ricompensa` e `missione_ricompensa` | ciò che un PG ha avuto, e ciò che un finale promette |
| `ricarica` e le cariche di un oggetto | un'attesa per abilità e portatore, e un numero di usi per copia |
| `concessione` e `fonte_statistica` | D113 le tiene distinte: una fonte dà abilità e, a parte, statistiche |
| il primo genitore e gli altri (abilità, status) | il primo ha un posto suo (D20, D99, D122), e non è ripetuto nella tabella degli altri |
| la metamagia di una sfera e la tabella `metamagie` | una è della sfera, l'altra vale per tutte; unirle vuole un'entità nuova |
| `formula` e `derivata.formula` | due grammatiche: somma di termini e albero; unirle riscrive il motore delle risorse |
| le colonne che dicono la fonte di una concessione | l'autore (11/12) le tiene: una forma sola vorrebbe l'entità «fonte» |
| le colonne di un innesco valide per un'azione sola | grammatica del motore |

**Le risposte dell'autore** (11/12): la fiducia, «cosa sa» e i debiti di un PNG non diventano né reputazione né legami:
sono note del Master (D536, che su questo punto precisa D523). Stanno in `npcs.note`, una riga per testo («Fiducia: …»,
«Sa: …», «Debiti: …»); la fiducia di partenza, «Neutrale», non dice nulla e non diventa una riga. Un passo indietro tiene
il testo nelle note. Le colonne che dicono la fonte di una concessione restano sei: niente entità «fonte».

---

## D539 — Le migrazioni in una revisione sola, e le scelte provvisorie confermate

Realizza l'ultimo punto di D523 (la compattazione delle migrazioni). L'autore (11/12): «Sì, riavvio io», dopo aver portato il
database vero alla 0136.

- **La 0136 è la prima revisione** (`migrations/versions/0136_base.py`) e fa lo schema intero: un DB nuovo nasce da
  lì, un DB già alla 0136 non cambia (il numero è lo stesso). La prossima è la 0137.
- **Un DB più vecchio della 0136 si ferma senza essere toccato**, con un messaggio: va portato alla 0136 con il
  programma del commit `1d40634`, l'ultimo con la catena intera. La copia di ripristino del 4 dicembre è stata
  conservata e portata alla 0136 (`backend/statisfy-ripristino-0136.db`): il database vero resta quello di adesso.
- **Il catalogo di un DB nuovo viene solo dal file del seme** (D414, D529): le revisioni non scrivono più dati. In
  produzione, dove i dati di esempio non si creano, lo scrivono il primo avvio o `python -m app.users create`.
- **Le prove delle revisioni tolte** se ne vanno con loro; `test_migrazioni.py` prova il meccanismo (copia datata,
  foreign key rotte, DB troppo vecchio) con una revisione finta in più.
- **L'import del catalogo controlla come gli editor** le concessioni (D80, D170) e i comportamenti con il loro dato
  (D121), oltre ai cicli; un errore blocca l'import.

**Confermate dall'autore (11/12)** le scelte che erano «Da confermare»: una spinta non toglie un PG da «Elevato» o
«Coperto» (D524); una missione rifiutata la riprende solo se il Master la riofre (D525); la dotazione comune va ai PG
nuovi, non a chi esiste già (D527) né ai PNG con una classe di partenza; gli esemplari combattono con i numeri del loro livello più ciò che
ricevono dalle fonti, e uno scambio con un esemplare lo prepara il Master (D522); l'insight della seconda chiusura di un
ciclo vale al grado 1; i registri di prima senza sessione restano senza (D533). Le altre
voci «Da confermare», solo tecniche, restano come sono.

Confermate poi dall'autore (11/12) anche le tre rimaste: un giocatore collega un esemplare solo se lo vede già in un
legame (D533); chi si trova in un luogo riceve solo ciò che dà quel luogo (D525); un tiro o una pagina il cui utente
non c'è più resta con l'autore vuoto (D533).

---

## D540-T — I fatti di un PG portano il suo presente (parte tecnica)

Realizza **D540** ([DECISIONI_GAME_DESIGN.md](DECISIONI_GAME_DESIGN.md)); estende D472 e D504. Nessuna revisione: cambia
il valore scritto in `ora_gioco`, non lo schema.

- **Un punto solo**: `adesso.presente_di(db, pg_id)` legge la riga di `tempo_vissuto` del PG (all'orologio se non c'è
  ancora, dove nascerebbe) e `adesso.quando_di(db, pg_id)` dà i campi `Quando` con quell'ora; `sessioni` li riesporta.
  Stanno nel nucleo perché leggono solo i modelli: nessun import nuovo dal dominio.
- **Chi li usa**: lo storico d'uso (`uso.registra`, `registra_improvvisato`, `registra_gesto`, se il portatore è un
  PG), le ricompense (EXP e bottino), la reputazione (cambio e riga tolta), il report di missione (il presente di chi
  lo manda). Le rettifiche di un tiro, gli eventi dei regni, i cambi di regola e i contatti restano all'ora del mondo:
  sono fatti del Master o del mondo.
- *Come è fatto.* Scelte tecniche 5820–5822.

## D541-T — Il recupero di chi è indietro, con R-2 (parte tecnica)

Realizza **D541** ([DECISIONI_GAME_DESIGN.md](DECISIONI_GAME_DESIGN.md)) e il passo R-2 dello studio delle routine
(il risolutore dei quanti senza combattimento, D381, D390), con le risposte dell'autore del 12/12. Revisione **0137**:
due tipi di richiesta nuovi, `recupero` e `progresso_routine`, nel vincolo dei tipi di decisione.

- **Il salto** (`app/recupero.py`): `chiedi` apre una richiesta `recupero` {pg_id, fino_a} quando chiede il
  giocatore, e la richiesta nuova ritira quella aperta di prima; il Master salta subito. Accettata (anche con un altro
  `fino_a`), `salta` fa vivere al PG il tempo da dove è a `fino_a`, a pezzi: i blocchi delle sue routine approvate che
  cadono nell'intervallo, e il riposo nei buchi. Muove il presente del PG, mai l'orologio (D261, D468). Un PG fermo
  nel tempo non salta (D471); l'arrivo va oltre il presente.
- **Il risolutore** (`recupero.blocchi_fra`, `recupero.vivi_blocco`; sta sopra `routine` per non allargare il ciclo degli import): un blocco si vive solo nel salto, non con il tempo
  del tavolo, che prevale (risposta del 12/12). I passi si ripetono in ciclo finché il blocco ha tempo: a ogni passo
  il PG usa l'abilità con il gesto unico (D224) e vive la durata del passo nel contesto della routine; dopo ogni passo
  si guardano le condizioni di stop. Un passo con una preda salta con un avviso, finché non c'è R-4.
- **Il progresso**: gli usi del salto diventano una richiesta `progresso_routine` per il Master, una riga per
  abilità con le volte; il Master scrive i punti e accetta tutto insieme (risposta del 12/12). Nessun numero nuovo:
  i punti si danno come al tavolo (D66, D89).
- **Rotte**: `GET /api/presenti/{pg}/recupero` (il presente e le mete: l'ora del mondo, il gruppo) e
  `POST /api/presenti/{pg}/recupero` {fino_a, motivazione}, per il giocatore del PG e il Master. L'interfaccia: il
  riquadro «Tempo da recuperare» sulla plancia del giocatore, «Recupera» sui presenti del Master, i punti nel modulo
  della richiesta.
- *Come è fatto.* Scelte tecniche 5823–5829.

## D543-T — L'improvvisato del giocatore come richiesta (parte tecnica)

Realizza **D543** ([DECISIONI_GAME_DESIGN.md](DECISIONI_GAME_DESIGN.md)). Revisione **0138**: il tipo di richiesta
`improvvisato` nel vincolo dei tipi di decisione.

- **La richiesta** (`app/routers/scontri.py`, `POST /api/scontri/{id}/improvvisato/chiedi`): il giocatore del
  personaggio manda la definizione (D401), i bersagli, i gradi del paradigma e il grado di lancio. Il server la prova
  come un'anteprima (una definizione che non si può lanciare non diventa richiesta) e apre la richiesta con il
  contenuto `ContenutoImprovvisato` {scontro_id, combattente_id, pg_id, definizione, bersagli, nodi, grado_lancio}.
  Un'altra richiesta aperta dello stesso combattente nello stesso scontro si ritira: vale l'ultima.
- **L'esecutore** lancia con la stessa funzione dell'azione del Master (`_lancia`), nella transazione della
  decisione: se il lancio non si può fare (lo scontro è chiuso, il combattente non c'è più, l'azione è già usata)
  la richiesta resta aperta con il motivo, e il Master la rifiuta. I tiri li fa il server. Uno scontro chiuso
  ritira le sue richieste ancora aperte.
- **Dove la vede il Master**: fra le richieste, e nel pannello Master dello scontro (`Battle.improvvisati`, le
  richieste aperte di quello scontro). Il giocatore vede la sua «in attesa del Master» al posto di «Lancia».

---

## D544-T — L'improvvisato del giocatore come richiesta nel gesto (parte tecnica)

Realizza **D544**. Nessuna revisione: è lo stesso tipo di richiesta `improvvisato` di D543-T, con un secondo luogo.

- **Il contenuto** (`IMP.ContenutoImprovvisato`) indica lo scontro (`scontro_id`, `combattente_id`, `bersagli`)
  oppure il gesto (`chi` = {tipo, id} di chi lancia, `bersagli_gesto` = le entità del gesto, per id o «a voce»):
  uno dei due, mai entrambi né nessuno (validato nel modello).
- **La richiesta** (`app/routers/gesto.py`, `POST /api/gesto/improvvisato/chiedi`): il server la prova come una
  stima (`G.prepara` + `G.stima`, con i controlli di chi può agire con chi) e ritira l'altra richiesta aperta dello
  stesso portatore nel gesto.
- **L'esecutore** è lo stesso di D543-T: senza `scontro_id` applica come il gesto del Master (`G.prepara` +
  `G.applica`, i tiri del server); un errore del gesto lascia la richiesta aperta con il motivo.
- **Interfaccia**: nel pannello «Usa abilità» il giocatore che improvvisa ha «Chiedi al Master» al posto di
  «Applica»; il Master decide dalla pagina delle richieste.

## D560-T — Il nome «inerme» (parte tecnica)

Realizza **D560**. Cambiano solo i testi: nessuna revisione, nessuna regola.

- I messaggi del motore e delle rotte, `engine.STATI_VITA` e l'interfaccia dicono «inerme». Chi è colpito «per
  stordire» (D506) si legge «è privo di sensi».
- I nomi tecnici restano (`a_terra` nelle fasce del backlash, nel tempo e nel racconto; `vivo` sul combattente): sono
  chiavi dei dati e del contratto, non testi. I registri già scritti restano com'erano (D263).
- **Da confermare**: «inerme» è anche la spunta delle ricompense per un nemico che vale metà EXP (`exp_inermi_fattore`,
  D408). Le due cose non si toccano nei dati; a schermo hanno la stessa parola.

## D559-T — Lo status «A terra» (parte tecnica)

Realizza **D559**. Nessuna revisione e nessun pezzo nuovo del motore: il programma non riconosce lo status dal nome.

- **La voce** «A terra» sta nel file del seme (id 873), con i comportamenti che c'erano già: `immobilizzato` (non si
  muove e non schiva) e `si_rompe_agisce` (finisce appena agisce). Durata suggerita 6 secondi, un turno. Sono valori
  di partenza provvisori (D26): si cambiano in Mondo → Catalogo → Status. Un DB che esiste già non la riceve da sé
  (le revisioni fanno solo lo schema, D539): il Master la crea o la importa.
- **La correzione** `vivo` di `POST /api/scontri/{id}/combattenti/{cid}` si manda solo vera («Rialza»); falsa → 422.
  Prima metteva a terra lasciando la vita di prima, e una cura rialzava senza scriverlo. Si cade solo con la vita a 0:
  un colpo, o «Imposta HP» 0, che passa da `engine.check_death` (D425).
- **Interfaccia**: in «Correggi» il pulsante «A terra» non c'è più; lo status si mette da «Metti uno status» (D502) e
  si toglie con «Togli A terra». «Rialza» si vede solo per chi è caduto.
- Chi era già a terra per il vecchio pulsante, in uno scontro ancora aperto, ci resta finché non lo si rialza.
- Lo stato a 0 HP non si legge più «a terra», come lo status: si chiama «inerme» (D560).
- Test: `test_d559.py`.

## D558-T — La proposta di chiusura, le offerte ritirate e il passo fatto (parte tecnica)

Realizza **D558**. Revisione 0141.

- **La proposta**: `missioni.avvisi` aggiunge il tipo `finale_pronto` (evidente) per ogni finale aperto le cui
  condizioni sono tutte spuntate; il pannello del Master lo mostra con «Vedi».
- **Le offerte ritirate**: `missioni.chiudi` chiama `_ritira_offerte`: `missione_offerta` della partecipazione e
  `missione_offerta_png` della missione verso i PG che incassano passano a «ritirata», con `decisa_at`. Le note della
  chiusura lo dicono. Anche un'`offerta` (D500) che porta la missione a quei PG si ritira, intera: la scrive solo
  `app/offerte.py`, che si registra in `missioni.ALTRE_OFFERTE` (aggiunto il 18/12).
- **Il passo fatto**: un tipo di decisione nuovo, `passo_missione` (revisione 0141 allarga il CHECK di
  `tickets.decisione_tipo`), con contenuto {pg_id, obiettivo_id}. Lo apre `POST /api/missioni/obiettivi/{id}/fatto`
  per un PG che tiene la partecipazione e conosce l'obiettivo; l'esecutore lo spunta come la plancia del Master. Nella
  pagina del giocatore ogni obiettivo non fatto ha «Fatto?».
- Test: `test_d558.py`.

## D557-T — Il promemoria del talento e la Fede visibile (parte tecnica)

Realizza **D557**. Nessuna revisione.

- `ricompense.talento_spetta` (il solo punto): la riga nel registro del PG, come prima, e un avviso al Master
  (`avvisi.avvisa_master`, «Talento per …»). Lo chiamano il level up per EXP (`dai_exp`) e quello a mano.
- La Fede: `avvisoFede` (frontend/src/lib/pgAbilita.ts), sotto la potenza di un miracolo che dipende dalla Fede
  (b ≠ 0) quando la Fede è 0.
- Test: `test_d557.py`, `pgAbilita.test.ts`.

## D555-T — Il critico nell'anteprima e la riga dei dadi (parte tecnica)

Realizza **D555**. Nessuna revisione.

- `engine.preview` dà `critico` {bersaglio: soglia}, accanto a `colpire` (la soglia più alta fra i colpi di
  quell'azione sullo stesso bersaglio; un danno di rimbalzo non conta). La barra dello scontro la mostra.
- `Ctx.segna_tiri`: dopo un'azione o una reazione, una riga «Dadi: …» (tipo `tiro`) con i d100 tirati dal server, con
  il nome alternativo del tiro (D354), come `segna_a_mano`.
- Test: `test_d555.py`. D556 (nessun codice nuovo): `test_d556.py`.

## D554-T — Doni e «Rimanda» delle offerte, storia della razza (parte tecnica)

Realizza **D554**. Revisione 0140 (solo aggiunte: due tabelle e una colonna).

- **I doni** sono la tabella `offerta_dono` (offerta, `voce_id` con FK verso `voce`, `durata_s` per uno status), non
  una seconda forma di `offerta_voce`, che resta degli oggetti con la quantità. `offerte._controlla_doni`: solo il
  Master, a un PG; la voce c'è, non è archiviata, il suo tipo si dà (`richieste_catalogo.si_da`) e non è a quantità;
  la durata solo per un tipo che dura. Accettando, `richieste_catalogo.dai_voce` (lo stesso `dai` delle ricompense di
  missione, D262), senza casi per tipo; un errore annulla tutta l'accettazione.
- **«Rimanda»** è un esito di `offerte.ESITI` (la sola fonte, che la rotta importa): scrive `offerta.rimandata_at` e
  lascia lo stato «aperta», quindi gli stati delle offerte non cambiano.
- **La storia della razza** è la tabella `razza_evento` (portatore, `prima_id` e `dopo_id` verso `razza`, i nomi di
  allora, chi, `Quando` al presente del PG, D540). La scrive solo `razze.assegna`, a ogni cambio: chi passa da
  nessuna razza a una senza averne mai avuta (la razza di partenza, D538, o un PNG che nasce) non la scrive. La
  scheda la porta in `razza_storia`.
- **Interfaccia**: nelle offerte del Master «Dà anche, dal catalogo» sceglie fra le voci dell'editor delle missioni
  (`GET /api/missioni/voci`), tolte quelle a quantità e quelle che chiedono una durata scritta (D284); il destinatario
  ha «Rimanda». Sulla scheda, sotto la razza, «Prima» con la storia nel tooltip.
- Test: `test_d554.py`, `frontend/tests/d554.test.ts`.

## D553-T — Il bottino dell'incontro e gli esiti della chiusura (parte tecnica)

Realizza **D553**. Revisione 0139.

- **Il bottino dell'incontro** è la tabella `incontro_bottino` (incontro, ordine, `oggetto_id` con FK verso `oggetto`,
  quantità ≥ 1), non un elenco di id in `data`: la scrive solo `libreria_forgia` (`_scrivi_bottino`, alla creazione e
  alla riscrittura di un incontro) e la legge `bottini`, che aggiunge i nomi di adesso. Nella voce mostrata è
  `data.loot.items`; in `data` non si salva.
- **Il wizard** manda `bottino` = [{oggetto_id, quantita}]; `forge.encounter_check` rifiuta un oggetto che non è nel
  catalogo (o è archiviato) e una quantità fuori dai limiti degli oggetti. Due righe dello stesso oggetto si sommano.
- **Il testo libero** resta `data.lootNote` (nella voce, `loot.note`): un contratto per chi lo scriverà in seguito
  (un modello che fa da Master), che il programma non legge.
- **La chiusura** (`ricompense.anteprima`) porta `bottino_incontro`, `vittoria` e `esiti` (nome, parte dell'EXP, se
  vince): il frontend non ricopia più gli esiti. Gli oggetti dell'incontro si danno come righe del bottino «dal
  catalogo» (`oggetto_id`); la chiusura li propone al primo destinatario quando un nemico contato ha un esito che vince.
- **Gli esiti** sono `ricompense.ESITI` (con «allenamento»); la parte dell'EXP di arreso, fuggito e allenamento è
  `rules.FATTORE_ESITO`, letta dalle regole `exp_arresi_fattore` (seme 1) e `exp_allenamento_fattore` (seme 0,5,
  provvisorio, D26) accanto a `exp_fuggiti_fattore`.
- Test: `test_d553.py`, `frontend/tests/d553.test.ts`.

## D552-T — I tiri dell'azione annullata (parte tecnica)

Realizza **D552**. Nessuna revisione: i tiri stanno nello stato dello scontro (JSON).

- **Dove stanno**: `routers/scontri._lancia` scrive nello stato di prima dell'azione, quello che va nella storia,
  `tiri_annullati` = {firma, tiri} (i tiri usati dal motore, `tiri_usati`), solo se l'azione è stata eseguita (una
  finestra di reazione non ha ancora tirato). «Annulla» ripristina quello stato, e i tiri con lui.
- **La firma** (`_firma`): attore, abilità, bersagli, nodi del paradigma, grado di lancio, forza, «per stordire»,
  improvvisato. Se l'azione dopo ha la stessa firma, `engine.act(…, riusa=…)` usa quei valori al posto dei dadi del
  server (`Ctx.riusa`, dopo i tiri dati a mano, senza segnarli «a mano») e scrive «Stessi dadi dell'azione
  annullata.». Ogni altra mossa salvata (`_salva`) toglie `tiri_annullati` dallo stato.
- **Nessuno li legge prima**: `out` toglie `tiri_annullati` dallo stato che manda ai client.
- Test: `test_d552.py`.

## D546-T — Il mostro e le concessioni della specie (parte tecnica)

Realizza **D546**. Nessuna revisione: il motore lo faceva già (D346, D400), mancava che il Master lo vedesse dove
crea i mostri.

- **Il motore**: un esemplare detiene la sua specie (`famigli`, `concessioni.registra_fonte("creatura", …)`); nato
  (`creature.nuovo_esemplare`) riceve le abilità e gli status che la specie concede, e `portatore_motore.carica` li
  porta nello scontro come per un PG. Il test `test_d546.py` lo verifica per un nemico.
- **Nella Forgia**: `creature.per_incontro` porta per ogni specie `concede` ({oggetto_id, nome, tipo}, solo abilità e
  status; risposta `SpecieConcede`). La riga di una creatura dell'incontro dice che cosa la specie concede, o «Solo
  Attacca e Passa», con il collegamento alla specie nel Bestiario (`?voce=<id>`, in una scheda nuova perché la bozza
  dell'incontro resti). Un nome che non è ancora una specie dice che le abilità si daranno nel Bestiario.

## D548-T — L'effetto di un talento dalla scheda (parte tecnica)

Realizza **D548**. Nessuna revisione: la propagazione c'era già (la passiva è una voce sola, indicata per id; le
concessioni vincolate seguono la definizione, D80; i PNG hanno i talenti con le regole dei PG, D143).

- **Nella scheda**, PG o PNG (`TalentiPortatore`): nella finestra «Dai talento», scelto o creato il talento, il
  pannello `EffettiTalento` dice che cosa dà già e a chi lo ha («Lo hanno già: …»), e lascia aggiungere un'abilità o
  uno status del catalogo e un effetto sui numeri. A «Dai» le aggiunte vanno prima sulla definizione
  (`PATCH /api/talenti/{id}`: le concessioni di prima più le nuove, e `bonus`), poi il talento si dà. Per un talento
  già posseduto il pulsante «Che cosa dà» apre lo stesso pannello, con «Salva sul talento»; la scheda del PG si
  rilegge, perché i numeri cambiano.
- **Vincolato**: ciò che si aggiunge dalla scheda nasce vincolato, e il bonus del catalogo dei talenti parte
  vincolato. Solo così un cambio successivo arriva a chi lo ha già: una concessione non vincolata si consegna una volta.
- Il corpo lo compone `corpoAggiunte` (`frontend/src/lib/talenti.ts`). Nel catalogo dei talenti la sezione si chiama
  «Effetto sui numeri».
- Test: `test_d548.py` (il cambio vale per due PG e un PNG che lo hanno già, e cambiando i numeri della passiva cambia
  per tutti), `frontend/tests/talenti.test.ts` (`corpoAggiunte`).

## D549-T — Effetti e resistenze di razze e oggetti; il costo in ogni risorsa (parte tecnica)

Realizza **D549**. Nessuna revisione.

- **Il bonus di una fonte porta anche una resistenza** (`concessioni.BonusIn.resistenza` = {tipi_danno, valore}, 0 <
  valore ≤ 100): `aggiungi_bonus` crea la passiva con il comportamento «resistenza» e i tipi come dato (D121), e la
  concessione con `parametri.valore` = la percentuale (D112). Un bonus ha almeno un modificatore o una resistenza. Il
  nome proposto dice che cosa fa («Umano: resistenza 20% a Ignis»). Vale per ogni fonte con un editor di bonus.
- **Un pannello solo per ogni fonte**: `EffettiFonte` (era `EffettiTalento`, D548-T) dice che cosa la fonte dà e a chi,
  e aggiunge abilità e status, un effetto sui numeri e una resistenza; `corpoAggiunte` e `erroreAggiunte` stanno in
  `frontend/src/lib/titoli.ts`. Lo usano: i talenti della scheda (D548), la razza della scheda («Che cosa dà», «Salva
  sulla razza»), l'editor dell'oggetto (sezione «Effetti», salvata con «Salva ciò che fa»). I tipi di danno arrivano
  dal catalogo delle abilità, letti una volta; «puro» non si resiste.
- **Il costo della skill nella Forgia** si sceglie fra le risorse del vocabolario del server (`mech.resources`, senza
  le scelte speciali stack e cariche: `isResourceCost`), non più fra SP e MP scritti nel codice. La meccanica indica
  la risorsa per id (`voce:<id>`, D368).
- Test: `test_d549.py` (la resistenza di una razza riduce il danno di chi ne è; l'oggetto la concede con la sua
  percentuale; una skill della Forgia costa PF), `frontend/tests/talenti.test.ts` (resistenza nel corpo e suoi errori).

## D550-T — Il motivo della correzione (parte tecnica)

Realizza **D550**. Nessuna revisione: il motivo vive solo nella riga del registro, che sta nello stato dello scontro.

- `AdjustIn.motivo` (`routers/scontri.py`, al più 200 caratteri, facoltativo): spazi ridotti a uno e punto finale
  tolto, poi « Motivo: ….» in coda a ogni variante della riga (quella del Master, quella dei giocatori senza le parti
  riservate, e il testo `alt` per chi non vede il valore).
- Nel pannello «Correggi» della scheda del combattente (`CombatantCard`) c'è il campo «Motivo (facoltativo)»: vale
  per la correzione che segue (Imposta HP, A terra o Rialza, Togli, Esce dallo scontro) e poi si svuota.
- Test: `test_d550.py`.

---

## D561-T — Il seme delle istantanee (parte tecnica)

Realizza **D561** ([DECISIONI_GAME_DESIGN.md](DECISIONI_GAME_DESIGN.md)), l'MVP chiesto dall'autore il 14/12 sullo
studio di fattibilità (artefatto A005, studio del tempo asincrono §9, con TRIZ su ogni tensione). Revisione **0142**: la
tabella `istantanea`.

- **La copia** (`app/istantanee.py`): lo stato di un PNG o di un esemplare (le righe di risorse, status addosso con le
  loro aggiunte, ricariche, scudo speso, scatti, oggetti posseduti, più dove si trova, la scheda, vivo, esperienza)
  per un intervallo **[da, a)**. Ciò che cambia solo con la progressione non c'è.
- **Il seme** nasce nel tempo pigro (`tempo.vivi`, e `tempo.avanza_tempo` per chi vive un tempo scelto dal Master),
  prima che il portatore viva oltre la frontiera; con tutti i presenti uguali non nasce. Vive e muore con la transazione:
  una lettura che non salva non lascia nulla. Due copie consecutive uguali diventano una.
- **La lettura a un'ora** (`tempo.leggi_a`): in un punto di salvataggio si rimette la copia che vale a quell'ora, il
  tempo pigro la porta fino all'ora chiesta, si fotografa e si annulla. Fonte «vera» oltre la marca, «copia», o «buco»
  se nessuna copia copre l'ora (si legge l'entità vera, com'è).
- **Fuori dall'MVP**: le letture del giocatore (gesto, visione, vista dello scontro) non passano ancora dalla copia;
  regni e luoghi; «Annulla» che toglie le copie del round; la rotta del Master «il mondo a un'ora».
- **Gli scenari** (`scripts/istantanee_scenari.py`) misurano la perdita contro un riferimento giocato in ordine di tempo.
- *Come è fatto.* Scelte tecniche 5840–5846.

---

## D562-T — Il merge a tre vie (parte tecnica, da costruire)

Realizzerà **D562** ([DECISIONI_GAME_DESIGN.md](DECISIONI_GAME_DESIGN.md)) quando ci sarà Tempus. Scelta di costruzione
(D31), proposta il 14/12 e accettata dall'autore insieme alla risposta.

- **Come git**: la **base** è la copia dell'entità all'ora del cambio (D561-T); **A** è la base fatta vivere fino a oggi
  senza il gesto, **B** con il gesto. L'effetto del gesto è **B − A**: le regole cambiate fra quell'ora e oggi
  (crescita, catalogo) valgono per tutte e due e si annullano.
- **Pulito** se nessun campo di B − A, né un fatto che cita l'entità dopo quell'ora, è stato visto o toccato da un PG
  (`tocco_tempo`, D481, D542): si applica B − A allo stato vero. Altrimenti è un conflitto e va al Master, con B − A
  come anteprima e come misura di «quanto cambia» (D563).
- Due passaggi del tempo pigro nello stesso punto di salvataggio annullato di `tempo.leggi_a`.
- La reazione del bersaglio si valuta sulla base, all'ora del cambio (le ricariche sono nella copia).
- **Da verificare prima del codice**: che dentro un punto di salvataggio annullato le pulizie fatte prima del
  salvataggio (`status_istanze._prima_del_commit`) diano lo stesso stato del salvataggio vero; lo stesso vale già per
  `leggi_a`.

---

## D564-T — Il registro della crescita dei PNG, le date di regni e luoghi (parte tecnica, da costruire)

Realizzerà **D564** ([DECISIONI_GAME_DESIGN.md](DECISIONI_GAME_DESIGN.md)); modello deciso dall'autore il 14/12.

- **Un registro nuovo**, accanto agli undici che restano intatti: ogni cambio di crescita di un PNG (livello, gradi,
  statistiche, titoli, talenti, classi) è un fatto datato al presente di chi lo fa (D540), con prima e dopo.
- **`leggi_a` disfa i fatti di crescita successivi all'ora chiesta** nello stesso punto di salvataggio in cui rimette la
  copia. La crescita resta fuori dalla copia; livello ed esperienza degli esemplari restano dentro (li cambiano i colpi).
- **Da verificare prima del codice**: tutti i punti che cambiano la crescita di un PNG devono scrivere il fatto (con un
  test che li conti); se le concessioni derivate (abilità date da titoli e classi, D113) si ricalcolano da sole dopo
  aver disfatto i fatti, o sono salvate.
- **Regni e luoghi**: ogni dato che cambia nel tempo prende l'ora da cui vale e quella fino a cui vale, come
  `regno_relazione` e `possedimento_posizione`; niente copie per loro.

---

## D569-T — Il rientro nella conta (parte tecnica)

Realizza **D569**. Nessuna revisione.

- **Il punto è uno**: `recupero.rientra`. Se il PG era fuori e il suo presente è sotto la frontiera degli altri, gli fa
  vivere riposando il tempo che manca (il riposo del salto di D541), prima di rimetterlo nella conta. Niente routine e niente progresso: i passi di una routine agiscono sul mondo. Una riga nel registro del PG.
- **Un PG fermo** (D471) non vive tempo: la rotta risponde 409, e il Master prima lo sblocca.
- **Se nessun altro conta** non c'è una frontiera da raggiungere: il PG resta al suo presente.
- **La frontiera resta calcolata** (il minimo), non salvata. La fine di un evento e un PG
  nuovo: D573-T.
- **Interfaccia**: rimettendo in conta chi è indietro, la plancia dei presenti chiede conferma.
- Test: `test_d569.py`, `test_presenti.py`.

---

## D570-T — La scala dei talenti per livello (parte tecnica)

Realizza **D570**. Revisione 0143.

- **La tabella `talento_livello`**: `livello` e `rarita_id` con FK verso `rarita`. La scrive solo
  `app/talenti_livello.py`; le funzioni pure la leggono dal quadro (`rules.scala_talenti`).
- **La scala di partenza** è quella di D18, in `app/seme/mondo.json`. Senza righe (un DB che c'era già) vale quella,
  come per le fasce della vita (D506).
- **La regola `livello_talento_ogni` non c'è più**: avrebbe detto la stessa cosa in un secondo posto. La revisione ne
  toglie il valore. Un file del catalogo esportato prima la nomina ancora: l'import la segnala come sconosciuta.
- **Chi la usa**: l'avviso e il registro (`ricompense.talento_spetta`), `next_talent_level` (vuoto dopo l'ultimo
  livello), la pagina del level up, i livelli suggeriti per una classe nella Forgia.
- **Interfaccia**: «Talenti per livello» nella scheda «Bilanciamento» delle regole (`GET/PUT /api/talenti-livello`).
- Test: `test_d557.py`, `test_rules.py`.

---

## D573-T — Dove nasce un PG, e la fine di un evento (parte tecnica)

Realizza **D573**. Nessuna revisione.

- **La nascita**: `POST /api/characters` legge `presenti.ora_di_nascita` (il più avanti fra orologio e frontiera) prima
  di aggiungere il PG; la riga nasce con lui all'ora del mondo (`tempo._nasce`) e `presenti.nasce` la porta lì.
- **La fine di un evento**: nessun cambio. La conta si calcola già sul presente di ognuno (D484).
- Test: `test_d569.py`.

---

## D575-T — Nodi e legami (parte tecnica)

Realizza **D575**. Nessun codice ancora.

- **Nodo** = (entità per id, che cosa, data). **Legame** = (evento, nodo, richiede o produce, valore atteso). Il valore
  atteso sta sul legame, non sul nodo.
- Le colonne e le tabelle si decidono quando si costruisce (G1–G5 della spec hanno risposta: D576–D579).

---

## D582-T — Dove stanno i fatti di un viaggio (parte tecnica)

Realizza **D581** e **D582**. Nessun codice ancora.

- Le copie del mondo stanno alla frontiera (D561-T), il grafo di nodi e legami (D575-T) sopra la frontiera, i passaggi di
  stato nella cronaca. Niente sta in due posti.
- La struttura viene dalle reti condizioni/eventi di Petri, senza il loro motore (spec §10).

---

## D586-T — Il registro degli incontri (parte tecnica)

Realizza **D586** (l'autore, 20/12: «Sì, costruiscilo»). Revisione 0144.

- **Un fatto a parte, non una fonte di visione**: la tabella `png_incontrato`, una riga per PG e PNG, quella del primo
  incontro, con l'ora di gioco del PG (il suo presente, D468) e il modo (`scontro`, `gesto`, `presentato`). Nessun grado
  di visione cambia. La scrive solo `app/incontrati.py`.
- **Dove nasce**: a ogni salvataggio di uno scontro per i PG e i PNG che ci sono (`routers/scontri.py`), quando un gesto
  si applica (`app/gesto.py`), con «Presenta» del Master. I primi due chiedono che il PG veda il PNG almeno al grado
  «esiste»: chi è nascosto si incontra quando viene scoperto.
- **Chi la legge**: la mappa dei legami (`routers/legami.py`), che mette il PNG fra i nodi e fra le scelte del PG; da lì
  anche il diario, che cita le persone della mappa.
- **Le rotte**, solo Master: `GET`, `POST` e `DELETE /api/legami/incontri`. **Interfaccia**: «Chi l'ha incontrato», nella
  scheda del PNG, nell'archivio della Campagna (dove ci sono anche i PNG senza scheda) e nella mappa del Master.
- La tabella nasce vuota: gli incontri di prima non si ricavano, li aggiunge il Master.
- Test: `test_d586.py`.

---

## D587-T — La memoria di un PG (parte tecnica, da costruire)

> **Precisata da D588-T**, che la costruisce (20/12).

Realizza **D587** (l'autore, 20/12: «Confermo tutte»; domanda M6 dello studio sulla visione nel tempo).

- **Un ricordo indica ciò che si ricorda nello stesso modo della visione**: una colonna per tipo di dato, con la sua chiave
  esterna, di cui una sola piena. *Alternativa:* un registro unico dei dati, come `portatore` (D522); si può fare dopo, come
  riordino a parte, per la visione e la memoria insieme.
- **Il valore visto si salva** nel ricordo, e non si ricalcola dalla storia del mondo.
- La forma proposta sta nello studio ([STUDIO_VISIONE_NEL_TEMPO.md](../STUDIO_VISIONE_NEL_TEMPO.md) §3), salvo il momento in
  cui si scrive: quando accade un fatto di gioco (D587).

---

## D588-T — I ricordi e il passato che resta com'era (parte tecnica)

> **Confermate dall'autore il 21/12/2026** (artefatto A007, «Confermo»): le dodici scelte qui sotto non sono più da confermare.

> **Precisata da D591-T.** Ciò che si sa da un altro, e gli archivi delle organizzazioni.
> **Precisata da D595-T.** I luoghi, e ciò di cui si sa solo che c'è.

Realizza **D587**, **D588** e, per PG e PNG, **D593**; precisa D587-T. Revisione 0145. L'autore, 20/12: «Trova le tensioni,
giro di triz per chiuderle senza aspettare la mia conferma e costruisci».

**Da confermare**: le dodici scelte qui sotto sono state prese senza l'autore. Ognuna dice l'alternativa e quanto costa
cambiare.

1. **Un registro solo, e ognuno lo rilegge com'era per lui.** A ogni salvataggio lo scontro tiene la *vista* di ogni PG (che
   cosa vede, a quale grado, sotto quale nome); ogni riga del registro porta il numero della vista con cui è nata
   (`app/viste.py`). Una vista nuova nasce solo se qualcosa cambia. *Alternativa:* un registro scritto per ogni PG: più
   semplice da leggere, ma moltiplica i testi. Costo: medio.
2. **Mentre lo scontro è aperto**, i combattenti si leggono con la visione di adesso e le righe con quella di allora.
   Corregge la prova di D354, per cui una rivelazione svelava anche le righe di prima. Costo: basso.
3. **Uno scontro chiuso** si legge con l'ultima vista. Quelli chiusi prima della 0145 non ne hanno una: si leggono al grado
   di partenza, senza ciò che è stato rivelato dopo. *Alternativa:* leggerli con la visione di oggi, come prima, contro
   D588. Costo: basso.
4. **«Annulla» porta via anche la vista e i ricordi in attesa**: un'azione annullata non è avvenuta. Per questo i ricordi di
   uno scontro si scrivono solo alla chiusura. *Alternativa:* scriverli a ogni azione, con una riga per ogni colpo. Costo:
   medio.
5. **Chi esce prima** ricorda com'era quando è uscito. Costo: basso.
6. **Il ricordo porta il nome di allora; la mappa dei legami mostra il presente** (D511). I ricordi della stessa persona
   stanno insieme, sotto l'ultimo nome saputo, e quelli di prima tengono il loro. *Alternativa:* tenere separati «????» e il
   nome vero finché il giocatore non li collega: è ciò che faranno le personalità (D589). Costo: medio.
7. **Ricordano i PG e i PNG**, non gli esemplari. L'archivio delle organizzazioni (D593) arriva con i racconti (D591). Costo:
   basso, è una tabella sola per ogni portatore.
8. **Chi assiste a un gesto fuori da uno scontro** sono i PG dichiarati al tavolo, come in D423, oltre a chi agisce e ai
   bersagli. *Alternativa:* solo chi agisce e i bersagli. Costo: basso.
9. **La cronaca** prende nomi e abilità dal ricordo di allora, e le cadute dall'ultima vista dello scontro. Costo: basso.
10. **Ciò che il Master rivela è un fatto di gioco**, e lascia un ricordo «mostrato dal Master» (o «raccontato da…»): la
    visione, i legami, i segreti, la conoscenza di una missione. Non lo lasciano le rivelazioni a un gruppo o a
    un'organizzazione intera. *Alternativa:* un ricordo per ogni membro. Costo: basso.
11. **Nessun ricordo si cancella da solo.** D587 dice che sotto la frontiera basta l'ultimo di ogni cosa: la potatura si farà
    se servirà spazio. Rivedere una cosa uguale non aggiunge una riga, sposta la data dell'ultima volta. Costo: basso.
12. **Il valore si salva com'era, e resta anche se la cosa sparisce dal programma** (D263): il riferimento si svuota, il nome
    e il valore restano. Il Master può togliere un ricordo scritto per sbaglio. *Alternativa:* cancellare il ricordo insieme
    alla cosa. Costo: basso, ma ciò che fosse stato cancellato non tornerebbe.

- **La tabella**: `ricordo`, di un portatore (D522), con una colonna per tipo di dato come la visione (D587-T), il campo, il
  grado, il nome, il valore, l'ora e l'ultima volta, e da dove viene. La scrive solo `app/ricordi.py`. Nasce vuota.
- **Le rotte**: `GET /api/ricordi`, `DELETE /api/ricordi/{id}` (Master). Un giocatore legge solo quelli dei suoi PG.
- **Interfaccia**: «Che cosa ricordi» nella mappa dei legami, «Ricordi» nel Diario, «Che cosa ricorda» nella scheda del PNG.
- Test: `test_d587_ricordi.py`, `test_visione_scontro.py`, `ricordi.test.ts`.

---

## D589-T — Le personalità di un PNG (parte tecnica)

> **Confermate dall'autore il 21/12/2026** (artefatto A007, «Confermo»): le dieci scelte qui sotto non sono più da confermare.

Realizza **D589** e **D590**; precisa D508, D586-T e D588-T. Revisione 0146. L'autore, 20/12: «Trova le tensioni, giro di
triz per chiuderle senza aspettare la mia conferma e costruisci», poi «Sì, costruiscile».

**Da confermare**: le dieci scelte qui sotto sono state prese senza l'autore. Ognuna dice l'alternativa e quanto costa
cambiare.

1. **Una personalità è un PNG senza corpo suo**: una riga di `npcs` che con `corpo_id` indica il PNG che ha il corpo. Chi la
   incontra ha davanti l'id di lei: un punto del programma che non sapesse delle personalità mostrerebbe la persona giusta,
   non il segreto. *Alternative:* una tabella delle personalità (ogni lettura dimenticata svelerebbe il segreto); almeno una
   personalità per ogni PNG (migrazione di tutto). Costo: alto.
2. **Ciò che è del corpo va al corpo, da qualunque parte lo si scriva**: status, oggetti, abilità, statistiche, talenti,
   ricordi (`models._DEL_CORPO`, `app/portatore.py`). Il resto è della personalità. Costo: basso, è un elenco.
3. **Usare una personalità la mette in scena**: farla entrare in uno scontro o farla agire o colpire con un gesto del Master.
   Altrimenti si sceglie con «Metti in scena». *Alternativa:* solo a mano. Costo: basso.
4. **Chi gioca può agire solo su chi è in scena.** *Alternativa:* anche sulle altre che conosce, ma colpire chi non c'è
   direbbe che sono la stessa persona. Costo: basso.
5. **Cambiare personalità a metà scontro** cambia il nome di chi è in campo, e chi guardava tiene il ricordo di quella di
   prima. Il corpo resta lo stesso segnalino: chi c'era ha visto il cambio. *Alternativa:* vietarlo. Costo: basso.
6. **Ciò che un'organizzazione o un luogo concede a una personalità lo riceve il corpo**, perché abilità e status sono in
   comune. Il rango e la reputazione restano della personalità. *Alternativa:* vale solo quando è in scena. Costo: medio.
7. **La memoria è in comune, ciò che si sa di lei no**: aver visto la vita di Diapason non dice quella di Robin, finché non
   si sa che sono la stessa persona. Costo: medio.
8. **Sapere che due personalità sono la stessa persona è un dato della visione** (`identita`), sì o no, per ogni PG. Sulla
   mappa si uniscono se il PG ne conosce almeno due; resta un ricordo «È la stessa persona di…». *Limite:* chi sapesse due
   coppie diverse dello stesso PNG le vedrebbe unite tutte. Costo: medio.
9. **Un PNG che c'è già può diventare la personalità di un altro.** Il suo corpo resta da parte e torna se le si separa.
   *Alternativa:* fondere i due corpi, ma non si potrebbe tornare indietro. Costo: basso.
10. **Durante uno scontro in corso non si uniscono né si separano** personalità di chi c'è dentro. Costo: basso.

- **Le colonne**: `npcs.corpo_id`, `npcs.in_scena_id`; `volto_id` su `uso_abilita` e `status_istanza` (chi si è visto agire);
  `visione.di_identita_id`. Le prime due le scrive solo `app/personalita.py`.
- **Le rotte**: `POST` e `DELETE /api/png/schede/{id}/personalita`, `PUT …/in-scena`, `PUT …/identita`.
- **Interfaccia**: «Personalità» nella scheda del PNG; sulla mappa di chi sa, un nodo solo «Robin Rassolf / Diapason».
- Test: `test_d589_personalita.py`, `d589.test.ts`.

---

## D591-T — Raccontare, il permesso e la notizia, gli archivi (parte tecnica)

> **Confermate dall'autore il 21/12/2026** (artefatto A007, «Confermo»): le dodici scelte qui sotto non sono più da confermare.

Realizza **D591**, **D592** e, per le organizzazioni, **D593**; precisa D354 e D588-T. Revisione 0147. L'autore, 20/12:
«Trova le tensioni, giro di triz per chiuderle senza aspettare la mia conferma e costruisci», poi «Sì, costruiscilo».

**Da confermare**: le dodici scelte qui sotto sono state prese senza l'autore. Ognuna dice l'alternativa e quanto costa
cambiare.

1. **«Saperlo da un altro» esce dalla visione**: la visione dice che cosa si vede adesso, e la scrive solo il Master; ciò che
   si è sentito dire è un ricordo. Le righe di quel tipo si tolgono (nel database vero non ce n'era nessuna). *Alternativa:*
   tenerle, ma si aggiornerebbero da sole, contro D591. Costo: medio.
2. **Il permesso si legge al presente di chi guarda**: un PG al suo; PNG ed esemplari all'orologio del mondo; chi lo riceve
   dalla sua organizzazione, al proprio presente. Costo: basso.
3. **Togliere un permesso lo chiude**, e resta fra i «finiti» finché il Master non lo dimentica. Cambiare il grado ne apre uno
   nuovo e chiude quello di prima. «Annulla» e la correzione dell'orologio riportano indietro anche le sue date.
   *Alternativa:* cancellarlo, ma chi è indietro perderebbe ciò che allora vedeva. Costo: basso.
4. **Chi ascolta riceve le parole, non il filo**: il nome che gli è stato detto, e non di chi si parlava davvero. I racconti si
   raggruppano per nome. Altrimenti una bugia sul nome, o una personalità (D589), si tradirebbero da sole. *Limite:* due
   persone con lo stesso nome finiscono sotto un titolo solo. Costo: medio.
5. **Ogni racconto è un ricordo a sé**, e non si fonde con ciò che si è visto: averlo sentito dire non è averlo visto. La
   cronaca usa solo ciò che si è visto. Costo: basso.
6. **Raccontando si cambiano il nome, il testo e il giorno**, ed è testo libero (fino a 500 caratteri). *Alternativa:* scegliere
   un valore falso da un elenco, più rigido. Costo: basso.
7. **Un giocatore racconta a chi il suo PG conosce**: i PG a cui può passare un oggetto (D504), i PNG che ha incontrato (D586),
   le sue organizzazioni. Per un PNG racconta il Master, a chiunque. *Alternativa:* a tutti. Costo: basso.
8. **Raccontare a chi vive più avanti o più indietro avvisa il Master** (D473), e non si vieta: il programma non giudica se i
   due potevano parlarsi. Costo: basso.
9. **Dell'archivio si scorre l'indice, e leggere è un fatto di gioco**: l'indice dice di che cosa parla una voce, chi l'ha
   depositata e quando; il testo compare leggendola, e diventa un ricordo. È ciò che «ha già letto» chi esce (D593).
   *Alternativa:* ricordare tutto ciò che c'è il giorno in cui si esce. Costo: medio.
10. **Chi è indietro nel tempo non trova ciò che sarà depositato dopo**, come per i permessi (D592). Costo: basso.
11. **«Glielo dici» può essere vero o falso, e può dirlo qualcuno**: senza testo il programma scrive com'è la cosa adesso, al
    grado scelto; un PNG può fare da voce. A un'organizzazione, la notizia va nell'archivio. Costo: basso.
12. **Chi riceve un racconto o una notizia lo trova fra le novità.** Se il Master lo toglie, nessuna novità lo dice. Le voci
    nuove di un archivio non danno una novità. Costo: basso.

- **Le colonne**: `visione.dal` e `visione.al` (via `fonte` e `da_portatore_id`); `ricordo.regno_id` (l'archivio), `saputo`,
  `da_regno_id` (dove l'ha letto), `origine_id` (da quale ricordo viene: la catena, solo al Master).
- **Il codice**: `app/passaparola.py`; i ricordi li scrive sempre `app/ricordi.py`.
- **Le rotte**: `GET /api/ricordi/ascoltatori`, `POST /api/ricordi/{id}/racconta`, `POST /api/ricordi/notizie`,
  `GET /api/ricordi/archivi/{id}`, `POST …/leggi`.
- **Interfaccia**: «Racconta» su ogni ricordo; «Può vederlo» e «Glielo dici» dove il Master rivela; «Archivio» nella pagina
  delle organizzazioni.
- Test: `test_d591_passaparola.py`, `ricordi.test.ts`.

---

## D595-T — I luoghi a gradi, e sapere che qualcosa c'è (parte tecnica)

> **Confermate dall'autore il 21/12/2026** («Confermo tutte»): le dodici scelte qui sotto non sono più da confermare.

Realizza **D595** e **D596**; precisa D373, D588-T e D591-T. Revisione 0148. L'autore, 20/12: «Trova le tensioni, giro di triz
per chiuderle senza aspettare la mia conferma e costruisci», poi «Sì, costruiscilo».

La tensione: un permesso mostra il presente, mentre chi non ha saputo di un cambiamento deve ricordare il padrone vecchio.
Si chiude con due cose distinte: ciò che un personaggio **vede adesso** e ciò che **ricorda**, e la sua mappa le mostra
entrambe, ognuna con la data.

**Da confermare**: le dodici scelte qui sotto sono state prese senza l'autore. Ognuna dice l'alternativa e quanto costa
cambiare.

1. **Un luogo è un possedimento**, e le sue parti sono quattro campi della visione. Un permesso su una parte vale solo per
   quella: si può sapere chi governa un luogo senza saperne il nome («????»). *Alternativa:* un permesso solo per tutto.
   Costo: basso.
2. **Che cosa dice ogni grado.** Il luogo: il nome, poi il tipo, poi la descrizione. Dove si trova: il piano, poi dentro quale
   luogo, poi il punto. Chi lo governa: se qualcuno lo tiene, poi che genere di padrone, poi chi, poi anche chi lo amministra.
   I numeri: quali ha, poi all'incirca («da 1.000 a 10.000»), poi i valori. Costo: basso.
3. **Di partenza non si conosce nessun luogo.** Sono quattro regole del Master, a zero. *Alternativa:* i nomi noti a tutti:
   basta alzare la prima. Costo: nullo.
4. **Chi ne è parte lo conosce**: chi lo tiene o lo amministra, tutto; i membri di un'organizzazione che vi ha la sede, tutto
   tranne i numeri; chi vi è partito, il luogo in sé. Gli altri luoghi della propria organizzazione
   no: un cittadino saprebbe tutto del suo regno. *Alternativa:* un permesso del Master all'organizzazione, luogo per luogo.
   Costo: basso.
5. **Chi vede un luogo viene a sapere che cambia**, e lo ricorda: anche chi lo perde sa chi l'ha preso. Vale per ciò che il
   Master cambia dalla scheda del luogo. *Alternativa:* nessuno lo sa da solo. Costo: basso.
6. **Chi smette di vederlo ricorda com'era**: prima che il Master tolga o abbassi un permesso, e uscendo da
   un'organizzazione. Costo: basso.
7. **«Ci è passato»**: il Master dice chi ha visto un luogo e che cosa ne ha colto. Lascia un ricordo, non un permesso. Di
   partenza propone tutto, e i numeri all'incirca. *Alternativa:* scrivere un permesso e poi toglierlo. Costo: nullo.
8. **Ciò che si è visto meglio una volta resta accanto a ciò che si vede adesso.** Il programma non dice quale dei due vale.
   Costo: basso.
9. **Un racconto su un luogo sta con il luogo che chi ascolta conosce con quel nome**; altrimenti è un luogo «solo sentito
   dire», e non si sa quale sia (D591-T, 4). Costo: medio.
10. **Chi è indietro nel tempo vede la posizione e il padrone del suo giorno.** *Limite:* i numeri, la descrizione e
    l'amministratore non hanno una storia. I primi due si leggono come sono adesso, l'amministratore non si dice. Costo: medio.
11. **Sapere che qualcosa c'è dice di chi o di che cosa si tratta, mai il contenuto**: «Un segreto fra Eric e Kelvin», «Un altro
    nome di Merrow», «Una missione». Vale per tutti i dati allo stesso modo, anche attraverso un'organizzazione o come
    notizia. Costo: basso.
12. **Lo si trova in tre posti**: fra i ricordi («Sa che c'è, non che cosa»), fra le novità e, per il segreto di un legame che
    si vede, sul legame stesso. *Alternativa:* anche un posto vuoto nell'elenco delle missioni. Costo: basso.

- **Le colonne**: `di_possedimento_id` in `visione` e in `ricordo`; i campi `dove`, `governo`, `numeri`. Regole nuove:
  `visione_partenza_luogo`, `…_dove`, `…_governo`, `…_numeri`.
- **Il codice**: `app/luoghi.py` (che cosa passa a ogni grado), `app/mappa.py` (i luoghi che uno conosce, e come crescono),
  `app/testimoni.py` (chi cambia un luogo lo dice a chi lo vede), `ricordi.esistenza` (le parole di D596).
- **Le rotte**: `GET /api/luoghi`, `POST /api/luoghi/{id}/visto`, `GET /api/ricordi/esistenze`.
- **Interfaccia**: «I luoghi che conosce» nella pagina dei regni e nella scheda di un PNG; «Chi lo conosce» nella scheda di un
  possedimento; «Sa che c'è, non che cosa» dove il Master rivela.
- **Fuori di qui**: nessun disegno della mappa, e chi c'è in un luogo (D595). Un luogo eliminato per errore esce dalla mappa e
  resta fra i ricordi.
- Test: `test_d595_luoghi.py`, `test_d596_esiste.py`, `d595.test.ts`.

---

## Processo

Decisioni su come si lavora. Il `CLAUDE.md` le riassume in una riga ciascuna con l'ID.

### D14 — Ordine di rilascio (risposta ad A4)

- **Un'entità alla volta, seguendo le dipendenze.** Non si implementa mai qualcosa che non ha già ciò di cui ha bisogno.
- Unica eccezione: le integrazioni con un modello linguistico verranno in futuro. Per ora esiste solo il contratto, e il programma non deve averne bisogno per funzionare.
- Statisfy Sheet Manager deve gestire il gioco con un Master umano, che abbia o no un agente a disposizione.

---

### D26-P — Valori di seed (risposta ad A16) e regola per le domande (parte di processo)

Parte di processo di **D26** ([DECISIONI_GAME_DESIGN.md](DECISIONI_GAME_DESIGN.md)), divisa nel riordino del 10/12/2026 senza cambiare il testo.

- **Regola generale**: se la risposta è un valore che il Master può cambiare dopo dall'interfaccia, non si chiede. Si usa il valore attuale, si annota come **seed provvisorio** e si va avanti. Si chiede solo ciò che cambia lo schema o il comportamento del motore.

---

### D31 — Come si pongono le domande

> **Precisata nel CLAUDE.md** (§3, «Chiedere o decidere da solo»), dove stanno le regole sul modo di lavorare: le
> scelte che cambiano il modello dei dati si chiedono prima di scrivere il codice.

- Si chiedono solo le **regole del gioco**: ciò che cambia quello che succede al tavolo, o che richiede di sapere come funziona il mondo.
- Le **scelte di costruzione** le prende chi implementa: quando il gioco fa già una cosa e si tratta solo di rappresentarla, si adotta l'opzione consigliata, purché il comportamento attuale resti identico. Ognuna si annota in una riga in "Scelte tecniche" qui sotto, in linguaggio non tecnico.
- Nel dubbio si chiede, descrivendo cosa cambierebbe al tavolo, non nello schema.
- I valori che il Master può cambiare dall'interfaccia non si chiedono: sono seed provvisori (D26).

---

### D119-P — Descrivere, non enumerare (parte di processo)

Parte di processo di **D119** ([DECISIONI_GAME_DESIGN.md](DECISIONI_GAME_DESIGN.md)), divisa nel riordino del 10/12/2026 senza cambiare il testo.

**Prima di fare una domanda all'autore.**
1. «Cosa deve succedere in questo caso?» → non si chiede: il caso si descrive con i pezzi esistenti, e come descriverlo lo decide chi crea quel contenuto.
2. «Manca un pezzo per poter descrivere questo?» → si chiede, indicando cosa non si riesce a esprimere e quale pezzo si propone.

Solo le domande del secondo tipo riguardano il sistema. La domanda 13 (quando si ricaricano scudo e salvavita dati da una passiva) è del primo tipo: lo dice la meccanica di quell'abilità (durata, ricarica, usi).

---

### D365 — Il pet in combattimento sta nel passo 2

- D348 (il pet agisce nel suo turno sotto il comando del giocatore del padrone) si fa nel passo 2 dei famigli, con stalle, comandi e legame, dopo il pezzo visione (D354).

---

### D460 — Ciò che resta all'autore

- Dove nasce la dotazione (indossata o nella borsa): invariato, domanda aperta (D455).
- Il valore degli oggetti per rarità (D457), le frecce del kit e dei goblin, la probabilità del dente (D458, D459).
- «+3 Regen Mana», «+10% vs non-morti», «Focus divino»: manca un pezzo, o restano testo (D455). Le Vesti di Stoffa
  dicono «+3 Regen Mana», le regole di partenza (`rules.CLASSES`) «Difesa magica 2»: quale vale?
- *Elenco completo.* Scelte tecniche 5540–5549.

---

### D514 — Studio: i preset dei PNG sul modello a entità e le abilità di contesto

L'autore (08/12): «Il sistema di preset è stato pensato pre migrazione, andrebbe ripensato ora con un entity model al
fine di rendere anche generabile delle skill di contesto…». Vincolo: viaggio, luna e distanze restano contratti della
mappa, non vincolanti (D510).

**Solo uno studio: nessun codice è cambiato.** Lo studio è [STUDIO_PRESET_PNG.md](STUDIO_PRESET_PNG.md): lo stato
attuale (i preset YAML di `backend/png/`, chi li usa, nove punti ancora per nome), il preset come voce del catalogo
che compone per id abilità, oggetti, status e tabelle di generazione e che si applica per **ambito** (razza, regno,
tipo di possedimento, possedimento, contesto; domani i pezzi della mappa, come colonne in più), le abilità di contesto
come concessioni di fonti nuove (organizzazione, rango, possedimento, contesto), il percorso di migrazione (i preset
sono catalogo e si costruiscono nel seme; le schede già nate non si convertono, D59), la stima nel tempo della
sessione (6,5–9 ore in tre blocchi) e dodici domande per l'autore (§7: cinque di regola, sette di modello), ognuna con
la raccomandazione. Nessuna scelta presa: si aspettano le risposte.

**Le risposte dell'8 dicembre** sono nella §8 dello studio:
- le dieci raccomandazioni accettate;
- un contratto per un LLM accanto a «Proponi un ramo»;
- le rose narrative come voci del catalogo per id, non come testo;
- due scelte prese con il TRIZ su richiesta dell'autore, da confermare:
  - un solo tipo di preset con ambito e un'etichetta «aspetto»;
  - una fonte generica (tipo + id) per le concessioni, accesa a passi.

Il codice non è ancora cominciato.

---

### D568 — Le scelte tecniche: un file per blocco, una riga per scelta, un controllo che le misura

> **Confermata dall'autore il 19/12/2026.** Proposta dal primo giro della skill /rime (15/12/2026), su richiesta dell'utente
> («togliere quante più regole rotte possibile, mantenere tutte le regole coerenti, mantenere il programma stabile»).

- **Il registro delle scelte sta in `scelte/`**, un file per blocco, con un [indice](scelte/INDICE.md). La sezione
  «Scelte tecniche» qui resta come rimando. Il testo delle scelte non è cambiato.
- **Una scelta nuova è una riga** nel file del blocco del suo lavoro (precisa D31, che diceva già «una riga»).
- **La base si misura con un programma**: `python -m scripts.coerenza_base` trova rimandi rotti (decisioni, scelte,
  file, righe di codice), numeri doppi o riusati e l'indice che non coincide; `tests/test_coerenza_base.py` vuole
  zero errori fuori dai documenti di storia.
- **Un rimando rotto si corregge anche dentro un testo che non si riscrive** (una decisione, una scelta): il rimando
  non è il contenuto. La correzione si annota in `RIME.md`.
- **Un numero usato due volte non si rinumera**: l'indice delle scelte lo elenca, e chi lo cita dice di quale blocco
  parla.
- *Perché.* Il registro era l'80% di questo file (circa 660 KB, 2.050 scelte): nessuno lo leggeva più per intero,
  quindi le contraddizioni passavano inosservate. È il problema classico delle basi di conoscenza (XCON, RIME).
- *Costo del cambio.* Basso: riunire i file in una sezione è una concatenazione.

---

## D605-T — Il motore economico (parte tecnica, da costruire)

> **Precisata da D631 e D636.** Il mercato che si muove: il modello della pressione, com'è costruito. Il guadagno, il
> costo medio e le passive del mercante.

Realizza **D605–D613**. Lo schema è l'artefatto [A011](../artefatti/A011_economia_schema.html), approvato dall'autore il
21/12/2026 («Confermo tutte») dopo tre revisioni avversarie di A010 (29 rilievi). Nessun codice è ancora scritto.

- **Tabelle nuove**: `movimento` (solo aggiunte; `da` e `a` con `SET NULL`; scambio e causa per id; valore di mercato di
  quel momento), `scambio` (ciò che è avvenuto: luogo, righe del prezzo; l'`Offerta` di D500 resta la proposta),
  `costo_medio` e `pressione` (memorie che si ricostruiscono dal registro, nell'ordine di scrittura e non dell'ora:
  l'orologio può tornare indietro, D269).
- **Chi scrive una quantità passa dal registro**: `oggetti.dai`, `sposta` e `togli` chiedono una causa. Quattro vie non
  la conoscono (`oggetti.ripristina`, la cascata di `attori`, `persone._ripunta`, `istantanee.rimetti`) e scrivono una
  riga di rettifica. Le tabelle nuove entrano in `memo.STATO`.
- **Pagare**: `oggetti.sposta_quantita(da, verso, oggetto_id, n)` (il giro sulle pile oggi in `offerte._passa`) e
  `valute.paga(da, verso, importo)`; `oggetti.sposta` resta per la copia precisa.
- **Prezzo**: il valore di mercato usa `calcolo.calcola` (D17, D395); il mercato è un fattore a parte dopo il calcolo; il
  pavimento è un guscio come `calcolo.costo`; lo scarto ha la forma «base − bravura, mai sotto il minimo» del divisore
  della magia (`rules.py`). Il regno del luogo si trova risalendo il contenitore, come in `regni.py`.
- **Commercio**: un flag nuovo in `catalogo.FLAGS` per le statistiche, come `autorita`.
- **Esecuzione**: la prima scrittura è il cambio di stato condizionale (`UPDATE … WHERE stato = …`), poi si leggono le
  borse. Il prezzo si ricalcola all'esecuzione; oltre una tolleranza (regola) serve una nuova anteprima.
- **Pagamenti a tempo**: un'azione nuova degli inneschi (`inneschi.nuova_azione`), con una colonna `oggetto_id` e il PG
  fra i bersagli. Nessun legame con l'`Offerta`.
- **Cassa**: la borsa di `Possedimento.amm_portatore_id`. Nessun tipo di portatore nuovo.
- **Mercato**: la pressione è in copie, per (possedimento, categoria); il giro viene dalle misure del luogo
  (`regni.misure_di`); il rientro è lineare, al ritmo del giro. Il mercato di riferimento e la sua distanza si chiedono
  in un punto solo, che oggi legge `viaggi.ore_fra` (D510) e domani la mappa.
- **Guadagno**: una funzione sola che somma i movimenti di un portatore per verso, forma e periodo; le voci sono righe
  del catalogo con la formula come dato (D412).
- **Passive**: un evento nuovo in `mech.EVENTS`, «alla conclusione di uno scambio».
- I numeri sono righe di `regola` con un valore di partenza provvisorio (D26).

**Da verificare costruendo**: la formula del giro dalle misure; la media del prezzo lungo la salita quando tocca il
tetto, e l'arrotondamento (un test prima di fidarsi); che ciò che un evento concede (D385) possa toccare una misura del
luogo; come la forza di uno status si calcola da una voce del guadagno; lo scambio fra PG in presenti diversi finché il
merge di D562-T non c'è; «produce» e «cerca» per luogo e non solo per regno (D608).

- *Ordine.* Quello di D613: registro; pagare; prezzo e scambio; annulla e cambio di valuta; poi la prova al tavolo.

---

## D614 — La causa di un movimento, e il registro costruito (tappa 1 di D613)

> **Precisata da D617 e D619-T.** L'ora dei movimenti di uno scambio è il presente di chi agisce.

Realizza **D609**; precisa **D605-T**. L'autore, 21/12/2026, alla domanda su come scrivere la causa di un movimento
(«Tipo + id», fra tre forme: come l'`Innesco`, come la `Ricompensa`, una voce del catalogo).

- **La causa è un tipo da un elenco chiuso più gli id di ciò che l'ha causata**, come l'azione di un `Innesco`. L'elenco
  è grammatica del motore e ha una fonte sola (`models._CAUSE_MOVIMENTO`, che `registro.CAUSE` importa): `master`,
  `giocatore`, `offerta`, `ricompensa`, `missione`, `concessione`, `uso`, `richiesta`, `forgia`, `scambio`, `rettifica`.
  Gli id sono colonne facoltative di `movimento`, tutte con `SET NULL`: l'offerta, lo scontro, l'incontro della Forgia,
  la richiesta, la missione, la voce che concede o l'abilità usata, l'utente che ha agito.
- **Costruito (revisione 0149)**: `movimento` e `scambio`, `app/registro.py` (il solo modulo che le scrive), la causa
  obbligatoria su `oggetti.dai`, `sposta` e `togli`, le quattro rettifiche, il controllo di conservazione
  (`registro.squilibri`), che la serie dei test esegue dopo ogni test.
- **Le borse che c'erano già** entrano nel registro con una riga di rettifica per portatore e oggetto, scritta dalla
  revisione: da lì il registro e le borse coincidono.
- **Lo `scambio` è lo scheletro**: luogo facoltativo, chi l'ha eseguito, quando. Oggi lo apre solo un'offerta accettata.
  Righe del prezzo, anteprima, esecuzione e annullamento sono le tappe dopo.
- *Costo del cambio.* Una causa nuova chiede una riga nell'elenco e una revisione del vincolo. Aggiungere un id è una
  colonna. Passare a una voce del catalogo vorrebbe un tipo di voce nuovo e la conversione delle righe scritte.
- *Da confermare costruendo* (D605-T): l'ora di un movimento è quella dell'orologio della campagna, non il presente di
  chi agisce (D540); si decide con lo scambio fra PG in presenti diversi.

---

## D615-T — Pagare in monete, costruito (tappa 2 di D613)

> **Precisata da D619-T e D623.** Le rotte, chi conferma il resto che manca (D616), e il valore di una moneta nel
> luogo dello scambio.

Realizza **D615** e il punto 4 di **D605**; precisa **D605-T**. Nessuna revisione dello schema.

- **`oggetti.sposta_quantita(db, da, verso, oggetto_id, n, *, causa, note=None)`**: il giro sulle pile che stava in
  `offerte._passa`, per ogni oggetto; prima le copie nella borsa, poi quelle indossate; se non bastano non si muove
  nulla. Le offerte la usano. Accanto: `copie_di`, `quante`, `togli_quantita` (le copie che tornano al mondo) e
  `oggetti_valuta` (le definizioni della categoria delle monete, D325).
- **`app/valute.py`**: `valute` e `unita` (le valute con un valore e la più piccola), `anteprima` (sola lettura: un
  `Piano` con le monete, il resto, il resto che manca, o il motivo per cui non si può), `paga` (rifà l'anteprima e muove
  le monete dentro un punto di salvataggio, con la causa ricevuta), `ricchezza` (il valore di una borsa e delle sole
  valute; ciò che non ha un valore non conta e si dice quante copie sono, D6).
- **Chi è sfavorito dall'arrotondamento** lo dice chi chiama (`agisce`: «paga» arrotonda in su, «incassa» in giù).
- **La conferma di D615** è l'argomento `resto_mancante_accettato`; senza, `paga` solleva `RestoMancante` con il piano.
- **Il mondo** è una parte vuota: `paga` usa `oggetti.dai` e `togli_quantita`. Un PNG che dà «dal catalogo» è un
  pagamento dal mondo. Nessuna rotta lo chiama ancora: serve alla tappa 3 (bottino, consumo, tributo come scambio).
- *Da fare nelle tappe dopo.* Le rotte e le pagine; chi può confermare il resto che manca; il valore delle monete
  secondo il cambio del regno del luogo (A011, esempio 4): oggi il valore è quello della definizione.
- *Costo del cambio.* La proposta delle monete è una funzione sola (`valute._proposta`); cambiarla non tocca i dati.

---

## D619-T — Il prezzo e lo scambio, costruiti (tappa 3 di D613)

> **Letture confermate da D640** (22/12), tranne la 5, corretta lì e in D640-T.

> **Precisata da D623.** Annullare, il cambio di valuta, le pagine; che cosa sono le monete scritte da chi agisce.

Realizza **D605** (passi 1–3), **D606**, **D609** per lo scambio, e **D616–D619**; precisa **D605-T**, **D614** e
**D615-T**. Revisione **0150**, di sole aggiunte.

- **`app/prezzi.py`** (non scrive nulla). `valore_di_mercato(db, oggetto, luogo=None, *, ritocco=None) -> Stima | None`:
  la base, poi `calcolo.calcola` con una riga per ogni dato che c'è (ciò che il regno del luogo produce o cerca, le
  misure del luogo con il flag `prezzi`, il ritocco del Master), il punto in cui entrerà il mercato di D607
  (`_mercato`, oggi vuoto) e il pavimento. `scarto(db, agisce, controparte) -> Scarto`. `luogo_di`, `regno_del_luogo`,
  `commercio`.
- **Due flag nuovi** in `catalogo.FLAGS` (nessuna revisione: i flag non hanno un vincolo nel DB): `commercio` per le
  statistiche (D606) e `prezzi` per le misure (D618). Il seme ha la misura «Prezzi»; nessuna statistica del Commercio.
- **Sei regole nuove** (`regole.ECONOMIA`), valori di partenza provvisori (D26) presi da A011: `commercio_margine_base`
  20, `commercio_scarto_minimo` 5, `prezzo_produce` 20 (uno sconto: la tabella non ammette numeri negativi),
  `prezzo_cerca` 25, `prezzo_pavimento` 10 (percentuale della base), `scambio_tolleranza` 1 (percentuale).
- **`app/scambi.py`**. `anteprima(db, proposta, *, monete=None, prezzo_visto=None) -> Anteprima`: sola lettura; le
  righe del prezzo, il pagamento da `valute.anteprima`, ciò che impedisce. `esegui(db, user, offerta, *,
  prezzo_visto=None, monete=None, resto_mancante_accettato=False) -> (note, Anteprima)`: rifà l'anteprima; se il
  prezzo si scosta da quello visto oltre la tolleranza solleva `PrezzoCambiato`; la prima scrittura è il cambio di
  stato condizionale dell'offerta (di due esecuzioni ne passa una); poi oggetti (`oggetti.sposta_quantita`) e monete
  (`valute.paga`) dentro un punto di salvataggio, con la causa «scambio». `rivedi`: chi ha offerto rivede il prezzo.
- **La forma dei dati** (D619, scelta dall'autore). Su `offerta`: `al_prezzo`, `possedimento_id` (il luogo scritto dal
  Master), `ritocco_tipo`, `ritocco_valore`, `ritocco_motivo`, `prezzo_visto`, `resto_mancante_accettato`. Su
  `scambio`: `offerta_id`, `agisce_portatore_id`, `controparte_portatore_id`, `prezzo`, `scarto`. Tabella nuova
  `scambio_riga` (le righe del prezzo com'erano all'esecuzione) con l'elenco chiuso `passo`: valore, mercato, scarto,
  pagamento (`models._PASSI_PREZZO`, la sola fonte; `prezzi.PASSI` lo importa).
- **Il conguaglio**: ciò che chi agisce compra meno ciò che vende, arrotondato una volta da `valute` a sfavore di chi
  agisce. Se paga chi offre, le monete scritte dal lato «dai» sono quelle che sceglie (D615) e la conferma del resto
  sta sull'offerta; se paga chi accetta, monete e conferma arrivano con l'accettazione (D616).
- **Il prezzo visto** è di due persone: quello di chi offre sta sull'offerta, quello di chi accetta arriva con
  l'accettazione. L'esecuzione li confronta tutti e due con il prezzo di adesso.
- **L'ora** (D617): `scambi.ora_dello_scambio`, scritta sullo `scambio` e sui suoi movimenti con `registro.all_ora`.
  Vale anche per l'offerta non al prezzo, che è uno scambio avvenuto (D609). **Cambia la tappa 1 solo qui**: i
  movimenti di un'offerta accettata portavano l'ora del mondo, ora il presente di chi agisce. Tutti gli altri
  movimenti (dare a mano, bottino, uso, rettifica) portano ancora l'ora del mondo, e le righe già scritte non cambiano.
- **Le monete e lo scarto.** Le monete usate per pagare non passano dal valore di mercato e non hanno scarto. Il
  **cambio di valuta** è un'altra cosa: è uno scambio con il suo scarto (D605) ed è la tappa 4. Qui non c'è e non è
  escluso: oggi un'offerta al prezzo rifiuta le monete dal lato «ricevi».
- **Le rotte** (nessuna pagina): `POST /api/offerte/anteprima`, `POST /api/offerte/{id}/anteprima`,
  `POST /api/offerte/{id}/prezzo`; `POST /api/offerte/{id}` con `accetta` esegue (409 se il prezzo è cambiato o se il
  resto va confermato).
- *Da confermare* (scelte di lettura di chi ha costruito, non dell'autore; ognuna è una funzione sola o una regola):
  1. il margine è il Commercio della controparte (se non lo ha, il margine di base) e la bravura è il Commercio di chi
     agisce (se non lo ha, nulla);
  2. il luogo di un PNG è dove si trova adesso, altrimenti dove vive; un PG non ha un luogo scritto;
  3. il pavimento è una percentuale del valore di base, e vale anche dopo il ritocco del Master;
  4. per «produce» e «cerca» conta al più una riga per verso: dell'oggetto se il regno lo nomina, altrimenti di una
     sua categoria;
  5. l'anteprima mostra a chi offre il luogo della controparte, il regno e il Commercio di tutti e due: se un PNG è
     altrove o il suo Commercio è segreto, oggi si legge dalle righe del prezzo (D354 non è applicata qui).
- *Costo del cambio.* Le letture 1–4 si cambiano in `prezzi.py` senza toccare i dati. La 5 chiede di passare le righe
  dalla visione. Togliere una colonna nuova è una revisione; le righe di `scambio_riga` sono storia (D263).
- *Da fare nelle tappe dopo.* Annullare uno scambio; il cambio di valuta; il mercato (D607); le pagine. Un PNG che
  compra senza avere monete non paga dal mondo: il Master usa l'offerta di sempre, «dal catalogo».

---

## D623 — Annullare, il cambio di valuta e la sezione Economia, costruiti (tappa 4 di D613)

> **Letture confermate da D640** (22/12).

> **Precisata da D627.** Paghe, debiti, tributi e cassa sono costruiti; il pagamento di una scadenza non si annulla.

Realizza **D609** (annullare, chi vede il registro), **D605** (il cambio di valuta) e **D620–D622**; precisa
**D605-T**, **D615-T** e **D619-T**. Revisione **0151**, di sole aggiunte. Con questa tappa il nucleo di D613 è
costruito.

- **L'annullamento è uno scambio** (scelta dell'autore, 22/12: «L'annullamento è uno scambio»). Su `scambio` la colonna
  `annulla_scambio_id` (verso `scambio`, unica): la riga nuova rifà all'indietro i movimenti di quella annullata, con la
  causa «scambio», e la riga annullata non si tocca (D263). L'unicità fa passare una sola di due richieste insieme.
- **`scambi.annullabile` / `scambi.annulla`.** Si annulla se: non è un annullamento e non è già annullato; l'offerta
  da cui viene non dava una missione, dei doni o una voce del catalogo (D621); le parti ci sono ancora; nello stesso
  luogo non c'è stato dopo un altro scambio che conta; nessun oggetto o moneta dello scambio è stato mosso dopo nelle
  borse delle due parti; chi chiede decide per tutte e due le parti (D620). Uno scambio annullato e il suo annullamento
  non contano per decidere qual è l'ultimo. Tutto dentro un punto di salvataggio: tutto o niente.
- **Lo scambio contrario** (`scambi.contrario`): quando non si annulla perché non è più l'ultimo, la risposta porta le
  voci dello scambio a parti invertite, senza le monete, da proporre al prezzo di oggi.
- **Il cambio di valuta** (`prezzi.cambio_del_luogo`). Nel luogo dello scambio una moneta vale il cambio scritto dal
  regno del luogo (`regno_cambio`), altrimenti il valore della sua definizione. Un'offerta al prezzo ammette monete
  da tutti e due i lati. `valute.anteprima` e `valute.paga` ricevono il cambio del luogo: pagamento, resto e
  arrotondamento contano le monete a quel valore.
- **Le rotte** (`/api/economia`): `GET /registro` (il Master tutto, ciascuno i suoi), `POST /scambi/{id}/annulla`,
  `GET /merce` (ciò che una parte può dare; D622), `GET /ricchezza`, `GET /luoghi` (solo Master). I nomi dei passi del
  prezzo e delle cause arrivano dal server (`prezzi.NOMI_PASSI`, le etichette di `registro`).
- **La pagina** `/economia`, scheda accanto alla plancia per il Master e per il giocatore: **Scambio** (comporre,
  anteprima riga per riga, eseguire o proporre, proposte in attesa) e **Registro** (scambi, annulla, scambio contrario,
  altri movimenti). L'inventario della scheda mostra la ricchezza e quante cose non hanno un valore (D610).
- **«Dal catalogo» anche dal lato chiesto**: in un'offerta scritta dal Master, un PNG a cui si chiede può dare una voce
  del catalogo che non ha in borsa (nasce dal mondo, D605). Prima valeva solo per ciò che chi offre dà.
- *Da confermare* (scelte di lettura di chi ha costruito, non dell'autore), oltre alle cinque di D619-T, che restano:
  6. le monete che chi agisce scrive fra ciò che dà sono **pagamento** (senza scarto, D605) se, senza contarle, il
     conguaglio lo deve lui; altrimenti sono **merce**, cioè un cambio di valuta con il suo scarto. Le monete chieste
     sono sempre merce;
  7. una moneta non riceve le righe del luogo («produce», «cerca», il livello dei prezzi, il ritocco del Master): vale
     solo il cambio. Altrimenti le stesse monete varrebbero diversamente come pagamento e come merce;
  8. il cambio si legge a un passo: la riga del regno che dice la moneta in un'altra, per il valore di definizione di
     quest'altra. Non si concatenano più cambi;
  9. «quegli oggetti» di D609 comprende le monete: un pagamento fatto dopo con le stesse monete impedisce di annullare;
  10. l'annullamento rende le quantità, non le stesse copie: un oggetto reso torna nella borsa, non indossato;
  11. il valore scritto sui movimenti e la ricchezza restano al valore di definizione (D614), non al cambio del luogo.
- *Costo del cambio.* Le letture 6–8 stanno in `scambi.anteprima` e `prezzi.py`; la 9 e la 10 in `scambi.annullabile`
  e `scambi.annulla`; nessuna tocca i dati. Togliere la colonna è una revisione; gli annullamenti scritti sono storia.
- *Non costruito.* Un PNG senza monete non paga dal mondo. Chi accetta sceglie le monete della controparte solo dalle
  proposte in attesa. Il consenso in due passi fra due giocatori (oggi serve il Master, D620). Il mercato che si muove
  (D607), la vista Mondo, il guadagno (D610), le passive (D611), paghe, debiti, tributi e cassa (D612). L'anteprima non
  passa ancora dalla visione (lettura 5 di D619-T).

---

## D627 — I pagamenti a scadenza e la cassa, costruiti (tappa 5 del motore economico)

> **Letture confermate da D640** (22/12).

> **Corretta da D638.** Gli arretrati di un debito non superano mai il residuo.

Realizza **D612** e **D624–D626**; precisa **D605-T**, **D358** (gli inneschi) e **D623**. Revisione **0152**, di sole
aggiunte. Nessuna regola nuova in `regola`, nessun cambio al seme.

- **Un pagamento a scadenza è un innesco con l'azione `pagamento`** (`app/scadenze.py`, registrata in
  `inneschi.AZIONI` come le altre). Scatta sull'orologio come ogni innesco: è un avviso calcolato in lettura, e le
  monete passano quando il Master lo **registra**, una volta per tutti gli scatti arretrati (D612, D124).
- **Da chi a chi sta in colonne** (scelta dell'autore, 22/12: «Colonne da/a»). Su `innesco`: `da_portatore_id`,
  `a_portatore_id` (verso `portatore`), `da_possedimento_id`, `a_possedimento_id` (verso `possedimento`: la cassa del
  luogo), `oggetto_id` (in che cosa si paga; vuoto = in monete, a valore), `residuo` (D625). Un lato senza portatore e
  senza luogo è **il mondo**: le monete nascono o spariscono, come in D605. Tre CHECK: un lato non è insieme un
  portatore e un luogo; il residuo non è negativo.
- **`scambio.innesco_id`**: lo scambio scritto da un pagamento indica la sua scadenza. Il pagamento è uno scambio
  con una riga del prezzo sola, il passo «pagamento» che c'era già, e i suoi movimenti portano la causa «scambio»:
  nessuna causa nuova (D614).
- **Il tesoriere** (`scadenze.tesoriere`): il portatore amministratore del possedimento, o l'occupante del suo seggio
  (D626). Si legge quando si paga, non quando si scrive la scadenza.
- **Il tipo di richiesta `pagamento`** (D624), in `models._TIPI_DECISIONE` e nel CHECK di `tickets`. La apre il
  programma, intestata come dice D151, indirizzata al giocatore del PG coinvolto. Accettata: paga l'importo scritto;
  con modifiche: un altro importo, e il Master può confermare il resto che manca (D616); rifiutata: condonato.
- **Il residuo** (D625): scende a ogni pagamento avvenuto, dalla registrazione o da una richiesta accettata. A zero
  l'innesco si spegne e le richieste ancora aperte di quella scadenza si ritirano (D153). Un pagamento che non
  ricorre e non ha un residuo scritto prende per residuo il suo importo: si paga una volta.
- **Le rotte** (`/api/economia/scadenze`): `GET` (il Master tutte; un giocatore quelle che toccano i suoi PG, con i
  PNG che non conosce senza nome), `POST`, `PATCH /{id}`, `DELETE /{id}`, `POST /{id}/registra` (solo Master). Le
  rotte degli inneschi (`/api/inneschi`) accettano e mostrano gli stessi dati.
- **La pagina**: nella sezione Economia la vista **Scadenze** (scrivere una paga, un debito, un tributo, un affitto;
  vedere che cosa è scattato e quanto si deve; registrare; fermare, riprendere, chiudere; l'arretrato con il rimando
  alle richieste). Nel **Registro** lo scambio di un pagamento porta la sua scadenza. Nelle **Richieste** il tipo
  «Pagamento non avvenuto», con l'importo da pagare adesso.
- *Da confermare* (scelte di lettura di chi ha costruito, non dell'autore), oltre alle undici di D619-T e D623, che
  restano:
  12. l'ora di un pagamento, e l'«adesso» su cui scatta, è il presente del PG che paga; se chi paga non è un PG,
      quello del PG che incassa; senza PG, l'ora del mondo (D617 esteso alle scadenze);
  13. con più scatti arretrati passano, in uno scambio solo, **le rate intere che chi paga riesce a pagare**; il resto
      va in una richiesta sola. Una rata non si paga a metà da sola;
  14. un solo arrotondamento per scambio, alla valuta più piccola, a sfavore di chi paga (D615);
  15. il resto che manca (D616) alla registrazione non lo conferma nessuno: il pagamento non avviene e va nella
      richiesta, dove il Master lo conferma accettando con modifiche;
  16. il pagamento di una scadenza **non si annulla** dal registro: si fa lo scambio contrario (precisa D623);
  17. una rata non pagata **non abbassa il residuo**: un debito condonato in parte resta da pagare, finché il Master
      non cambia il residuo a mano;
  18. tolto un portatore o un luogo, le scadenze che lo indicano se ne vanno con lui; gli scambi già scritti restano
      (D263);
  19. «chi ha l'incarico in quell'organizzazione» (D626) è letto come l'occupante del seggio: nel modello un incarico
      è un seggio occupato, non un pezzo a sé;
  20. lo stato di una scadenza (attiva, ferma, finita) è calcolato, non salvato.
- *Costo del cambio.* Le letture 12–17 e 19–20 stanno in `app/scadenze.py` e non toccano i dati. La 18 è il
  `ON DELETE CASCADE` delle quattro colonne: cambiarla è una revisione. Togliere le colonne è una revisione; i
  pagamenti scritti sono storia.
- *Non costruito.* Un interesse o una conseguenza automatica del mancato pagamento (D624: giudica il Master). Il
  dovuto di un vassallo (D306) resta com'è, non passa da qui. Il mercato che si muove (D607), la vista Mondo, il
  guadagno (D610), le passive (D611). Un giocatore non scrive né registra una scadenza.

---

## D631 — Il mercato che si muove, costruito (tappa 6 di D613)

> **Letture confermate da D640** (22/12), con la forma del giro.

> **Precisata da D641-T.** Il pezzo che qui mancava per gli eventi è costruito: un evento concede ai luoghi.

> **Corretta da D637-T.** Giro, scorta e pressione sono in valore, non in copie; le colonne si chiamano `valore`.

Realizza **D607** (gli strati 1 e 2 di [A011](../artefatti/A011_economia_schema.html): il giro d'affari e la
pressione) e **D628–D630**; precisa **D605-T**, **D619-T** e **D623**. Revisione **0153**, di sole aggiunte. Il modulo è
`app/mercato.py`; il prezzo lo chiama da `prezzi._mercato`, il punto lasciato da D619-T.

- **La taglia e il giro sono dati** (D630). Due flag nuovi in `catalogo.FLAGS`: `taglia_mercato` su una misura (il
  valore è il peso; nel seme «Abitanti» pesa 1) e `giro` su una categoria di oggetti (copie al giorno in un luogo
  della taglia di riferimento; nel seme nove categorie). Tre regole in `regole.ECONOMIA`, valori di partenza (D26):
  `mercato_scorta_giorni` 14, `mercato_tetto` 50 (%), `mercato_taglia_riferimento` 1000. Giro = taglia × giro della
  categoria ÷ taglia di riferimento; scorta = giro × giorni. **Il giro si calcola solo in `mercato.giro` e non si
  salva in nessuna tabella**: ciò che lo cambierà a tempo entra lì e in `mercato.tratti`.
- *Da confermare* (la forma della formula; l'autore ha rimandato il tema, D630, e non ha scelto fra le due). Adottata:
  **i due flag con il loro valore**, come il livello dei prezzi di D618. Alternativa: un albero di espressione come le
  statistiche derivate (D412), con un nodo nuovo «misura del luogo». *Costo del cambio*: si riscrive `mercato.giro` e
  una revisione converte i flag; la pressione è in copie e non si tocca.
- **Produce e cerca** (D299) stanno nel passo del valore, la pressione nel passo del mercato, dopo: il regno dice il
  valore a cui il prezzo torna, la pressione gli si muove attorno. Sono due fattori che si moltiplicano, e il
  pavimento vale sul risultato.
- **Il prezzo.** Moltiplicatore = 1 + pressione ÷ scorta, fra 1 − tetto e 1 + tetto; il limite basso sale fino al
  pavimento, che così vince. **Un ordine paga la media** (`mercato.media`): l'integrale esatto, a frazioni, del
  moltiplicatore fra la pressione di prima e quella di dopo. La formula chiusa «a metà strada» vale solo dove non si
  tocca un limite; l'integrale a pezzi **regge anche al tetto e al pavimento**, e dieci copie insieme valgono quanto
  dieci una alla volta. Il prezzo di ogni scambio si arrotonda come prima (D615-T): chi spezza paga uguale o di più,
  mai di meno. Le voci di uno stesso scambio che premono sullo stesso mercato si contano una dopo l'altra.
- **Il modello** (approvato dall'autore, 22/12: «Cache, ritocchi, ora del mondo»). `pressione` (luogo, categoria,
  copie, ora del mondo a cui valgono): una memoria. `pressione_ritocco` (solo aggiunte: luogo, categoria, copie,
  motivo, autore, dopo quale scambio, quando): ciò che il Master scrive a mano. `scambio.ora_mondo`: l'ora
  dell'orologio del mondo allo scambio, perché l'ora dello scambio è il presente di chi agisce (D617) e i mercati si
  sommano sull'orologio del mondo (D566).
- **Che cosa conta** (`mercato.conta`): gli scambi con un prezzo calcolato, eseguiti in un luogo. Una copia che arriva
  a chi agisce vale +1, una che va alla controparte −1; le monete no. Doni, offerte con il prezzo scritto dalle parti,
  bottini e ciò che il Master dà non contano.
- **Il riassorbimento** (`mercato.riassorbi`, `mercato.tratti`; D630): lineare, al ritmo del giro, calcolato alla
  lettura; mai a ogni passo del tempo. Oggi il tratto è uno solo.
- **La ricostruzione** (`mercato.calcolata`, `ricostruisci`, `differenze`): scambi e ritocchi in ordine di scrittura,
  ognuno con la sua ora del mondo; gli scambi annullati e i loro annullamenti non contano. **Annullare uno scambio
  ricostruisce il suo mercato** (`scambi.annulla`), così la pressione torna quella che sarebbe stata senza.
- **Le rotte** (`/api/economia/mondo`, solo Master): `GET`, `POST /pressione` (0 = azzera; il motivo è obbligatorio),
  `PUT /categorie/{id}` e `PUT /misure/{id}` (il giro e il peso; vuoto = toglie), `POST /ricostruisci`.
- **La pagina**: la vista **Mondo** della sezione Economia, per il Master (luogo, categoria, giro, scorta, pressione,
  spostamento, fra quanto si riassorbe; scrivere la pressione; pesi e giri). Il giocatore ha solo la riga
  «Mercato di …» nell'anteprima (D629).
- **Gli eventi** (D385, D607 «ciò che il Master dichiara è un fatto del mondo»): verificato, **manca un pezzo**. Un
  evento concede status e abilità a portatori; un modificatore di misura ha per fonte una voce (forma di governo, tipo
  di possedimento) e vale solo nel totale del dominio. Niente oggi dà a un luogo, per una durata, un effetto su una
  sua misura o sul giro. Non costruito: la domanda è in [DOMANDE_IN_SOSPESO.md](DOMANDE_IN_SOSPESO.md).
- *Da confermare* (letture di chi ha costruito, oltre alle venti di D619-T, D623 e D627, che restano):
  21. un luogo senza una taglia fa mercato con **il primo dei suoi contenitori che ne ha una** (la bottega con la città);
  22. fra due categorie di mercato alla stessa distanza dall'oggetto vale **quella che gira di meno**;
  23. non contano gli scambi di prima della revisione 0153 (non hanno l'ora del mondo), e uno scambio fatto dove il
      mercato non c'era non lascia pressione se il mercato nasce dopo;
  24. la riga del mercato c'è ogni volta che il mercato esiste, anche a 0%;
  25. il Master che scrive la pressione la **fissa** a quel valore all'ora del mondo, e da lì si riassorbe;
  26. il tempo già passato si riassorbe al giro di oggi (il limite accettato in D630 vale anche per pesi e giri);
  27. una moneta non ha un mercato (segue la lettura 7).
- *Costo del cambio.* Le letture 21–27 stanno in `mercato.py` e non toccano i dati, salvo la 23. Togliere le due
  tabelle e la colonna è una revisione; la pressione si rifà dal registro.
- *Non costruito.* I luoghi collegati (D608). Dalla riga di un mercato, aprire gli scambi che l'hanno mosso. I
  pulsanti «Ritocca un prezzo» e «Nuovo evento» del bozzetto di A011. Stagioni e amministratori (D630).

---

## D636 — Il guadagno e le passive del mercante, costruiti (tappa 7 di D613)

> **Letture confermate da D640** (22/12).

Realizza **D610**, **D611** e **D632–D635**; precisa **D605-T**. Revisione **0154**, di sole aggiunte: le tabelle
`voce_guadagno` e `costo_medio`, la colonna `movimento.valore_mercato`.

- **La lettura** (`guadagno.conto`): una funzione sola, che non scrive, rilegge i movimenti di un portatore qualunque
  nell'ordine di scrittura e dice, per ogni scambio, quanto conta in ognuna delle cinque grandezze. Gli scambi annullati
  e i loro annullamenti si elidono (`registro.fuori_conto`).
- **Le voci** (`app/voci_guadagno.py`): tipo di catalogo `voce_guadagno`. La formula è un albero (D412) sulle grandezze
  di `voci_guadagno.GRANDEZZE`, l'elenco chiuso; il periodo è in secondi (D15), contato dal presente del portatore
  (D561). Nel seme tre voci, con un periodo provvisorio di 30 giorni (D26): guadagno del mercante, utile di bottega,
  reddito. Il valore lo calcola `app/lettura_guadagno.py`.
- **Il tetto** (D632): `movimento.valore_mercato` è il valore di una copia nel luogo dello scambio, con il regno, il
  livello dei prezzi e la pressione; fuori da uno scambio è il valore della definizione. I movimenti già scritti restano
  vuoti (D6).
- **Il costo** (`costo_medio`): copie dal costo noto, quanto sono costate insieme, copie dal costo non definito. È una
  memoria: si aggiorna con la stessa funzione che rilegge il registro, si rifà con `guadagno.ricostruisci`, e
  `guadagno.differenze` dice dove non coincide. I test lo controllano dopo ogni prova.
- **L'evento** (D633): `scambio_concluso` in `mech.EVENTS`, solo per le passive. Lo fa scattare `dopo_scambio.concludi`,
  la chiusura unica di uno scambio al prezzo, di un'offerta accettata, di un pagamento a scadenza e di un annullamento:
  dopo che tutto si è mosso, nella stessa transazione. Le abilità agiscono come fuori da uno scontro (D202).
- **La base di formula** (D634): `voce_guadagno` in `mech`, con `voce`, `ogni`, `min` e `max`, solo per l'operazione
  «applica status». Il motore riceve i valori già letti da `app/uso.py` e resta senza database (D224-T).
- **Commercio** (D635): `app/anello_commercio.py` trova nelle definizioni del catalogo tutto ciò che dipende dal
  guadagno, a punto fisso, e una riga di lì sulla statistica con il flag `commercio` riceve `tace`. L'editor avvisa con
  lo stesso elenco. Decide il percorso, mai un nome (D112).
- **La classe mercante si scrive con i soli pezzi**: provato in un test. Non è nel seme.
- **Le rotte**: `GET /api/economia/guadagno` (il giocatore solo i suoi PG, il Master tutti; per ciò che un giocatore non
  vede la risposta è la stessa di ciò che non esiste, D354); `/api/catalogo/voci-guadagno`, solo Master.
- **Le pagine**: la vista **Guadagno** della sezione Economia (voci, periodo, da quali scambi, costo di ciò che si ha); la
  sezione **Guadagno** del Catalogo; nell'editor della meccanica l'evento e la base di formula nuovi.
- *Da confermare* (letture di chi ha costruito, oltre alle ventisette di D619-T, D623, D627 e D631, che restano):
  28. una **rettifica** non è né un'entrata né un'uscita; le copie che porta entrano al loro valore, e quelle scritte
      dal registro all'apertura senza un valore hanno un costo non definito;
  29. un **pagamento a scadenza** in monete conta come ricevuto, o pagato, senza oggetti;
  30. una copia venduta dal **costo non definito**, o senza un valore, non entra né nell'incassato né nel costo: la
      vista dice quante sono;
  31. un **baratto** è una vendita e un acquisto insieme, al valore di mercato;
  32. il periodo si conta dal presente del portatore; un movimento senza ora conta solo in «da sempre»;
  33. un oggetto **consumato o perso** esce al costo medio e non è una vendita;
  34. «pagato senza ricevere oggetti» conta solo le monete; «ricevuto senza dare oggetti» anche il valore degli oggetti;
  35. escono prima le copie dal costo noto; il costo di più oggetti comprati insieme si divide in proporzione al loro
      valore;
  36. una merce venduta prima della revisione 0154 non ha un valore di mercato e non conta come vendita; le monete sì;
  37. «1 ogni N» conta le parti intere; con forza 0 lo status non arriva;
  38. la riga sul Commercio non vale per la definizione dello status, anche quando lo dà il Master a mano; dello status
      generico «Modifica» si guarda l'abilità da cui viene;
  39. il **ritocco del Master** sul prezzo fa parte del valore di mercato;
  40. per un prezzo scritto a mano e per una scadenza il valore di mercato è quello del luogo, senza la pendenza del
      mercato; le monete di una scadenza valgono quanto dice la loro definizione;
  41. bottini, ricompense di missione e ciò che il Master dà a mano **non sono scambi**: cambiano le voci ma non fanno
      scattare l'innesco, e lo status si aggiorna allo scambio dopo;
  42. un incantesimo improvvisato non legge le voci del guadagno;
  43. una moneta non ha un costo; se un oggetto diventa o smette di essere una moneta, il costo si rifà.
- *Costo del cambio.* Le letture 28–43 stanno nel codice e non toccano i dati, salvo la 36 e la 40, scritte sui movimenti
  da qui in avanti. Togliere le due tabelle e la colonna è una revisione; il costo si rifà dal registro.
- *Non costruito.* Il costo di un oggetto forgiato, che arriva con il crafting (D632, D162): nessuna tabella,
  causa o rotta è stata preparata. Sulla scheda, «prossimo punto a 400» dello schema A011. Una formula composta si legge nell'editor del catalogo ma si cambia
  solo con Import/Export. I luoghi collegati (D608).

---

## Scelte tecniche

Prese da chi implementa secondo D31: nessuna cambia ciò che succede al tavolo. Dal 15/12/2026 stanno in un file per
blocco in [scelte/](scelte/INDICE.md), con l'indice e la regola per scriverne una nuova (D568). Il
testo è quello che stava qui, parola per parola.

---

## D637-T — La pressione in valore, realizzata

Realizza **D637**; corregge **D631** e la revisione 0153. Revisione **0155**.

- **Il peso di una copia è il suo valore prima del mercato**: base, regno, livello dei prezzi, ritocco del Master (il
  passo «valore» del prezzo). Il prezzo di un ordine diventa l'integrale del moltiplicatore sulla pressione, uguale per
  ogni merce della categoria: un giro che torna al punto di partenza costa solo gli scarti. Con un altro peso (il
  valore di base, le copie) non sarebbe vero.
- **Nessuna colonna nuova**: il valore si rilegge dall'ultimo totale del passo «valore» in `scambio_riga`, che il
  registro conserva per ogni scambio (`mercato._valori`). La ricostruzione vale quindi anche per gli scambi già fatti.
- **`pressione.copie` e `pressione_ritocco.copie` diventano `valore`**; lo stesso nome nelle rotte e nella vista Mondo.
- **Ciò che era in copie si toglie, non si converte** (D59): pressioni, correzioni del Master e giri delle categorie. In un
  DB che c'è già le categorie restano **senza mercato** finché il Master non riscrive i giri nella vista Mondo. Un DB
  nuovo li prende dal seme, già in valore (provvisori, D26).
- *Limite noto.* Il pavimento alza il minimo del mercato per le sole merci che valgono meno di un quinto della base
  (con le regole di partenza: pavimento 10%, tetto 50%). Lì la pendenza non è la stessa per tutti, e un giro con il
  mercato molto in basso potrebbe ancora rendere. Serve uno sconto oltre l'80%.
- *Costo del cambio.* Il peso sta in `mercato._valori` e `prezzi._mercato`; tornare alle copie è una revisione.

---

## D638 — Gli arretrati di un debito non superano il residuo

Corregge **D627**; realizza **D624** e **D625** senza cambiarle. Prima un debito mai pagato apriva a ogni scatto una
richiesta di una rata intera, e la somma degli arretrati superava il debito.

- **Una richiesta nuova chiede solo ciò che del residuo nessuna richiesta aperta chiede già** (`scadenze._scoperto`). Se è
  già chiesto tutto, non ne nasce un'altra.
- **Il pagamento non cambia**: registrando, chi paga può saldare tutto il residuo, arretrati compresi (D625).
- **Se un pagamento abbassa il residuo sotto la somma degli arretrati**, si chiudono da soli quelli di troppo, dal più
  vecchio; a zero si chiudono tutti, come prima.
- **Le rate intere** (lettura 13 di D627) stanno sempre dentro il dovuto: con un residuo che non è un multiplo della
  rata, prima potevano passarlo.
- Un pagamento senza residuo (una paga, un tributo) non cambia: ogni scatto non pagato è un arretrato suo.

---

## D639-T — I luoghi collegati, costruiti (tappa 8 di D613)

> **Letture confermate da D640** (22/12).

Realizza **D608** e **D639** (lo strato 3 di [A011](../artefatti/A011_economia_schema.html)); precisa **D631** e
**D510-T**. **Nessuna revisione e nessuna tabella**: legge le distanze che il Master scrive già (D510).

- **Chi si segue** (`mercato.riferimento`, il solo punto che lo dice; un giorno lo dirà la mappa): fra i luoghi legati da
  una distanza al luogo di mercato, quello di taglia maggiore, se è più grande di lui. Le ore sono quelle del mezzo più
  veloce, nel verso in cui la merce viaggerebbe.
- **La fascia**: il valore del grande, meno le ore del ritorno e più le ore dell'andata, ognuna per la regola nuova
  `mercato_costo_viaggio` (0,25% per ora, provvisorio, D26).
- **Nel prezzo è una riga del passo «valore»** (`prezzi._segue`): «Segue il mercato di Lumengarde, a 16 ore», una
  percentuale che si somma alle altre. C'è solo se il valore del luogo esce dalla fascia. Il peso di una copia sulla
  pressione (D637-T) e il valore di mercato nel registro la contano senza altro codice.
- **Il ritocco del Master vale sopra la fascia**: non lo si annulla. Il pavimento e la pressione del luogo vengono dopo.
- **La vista Mondo** dice sotto il nome del luogo chi segue, a quante ore ed entro quanto.
- **Corregge A011**, che dava sempre il prezzo del grande più il viaggio («+4%»): così ciò che il luogo produce non
  contava, e una distanza lunga scritta per un viaggio avrebbe alzato tutti i prezzi.
- *Da confermare* (letture di chi ha costruito):
  44. il valore del grande è quello **di adesso, con la sua pressione**: se a Lumengarde comprano tutte le armi, il prezzo
      sale anche a Fenn;
  45. comprare nel luogo piccolo **non muove** il mercato grande;
  46. la pressione del luogo piccolo si muove attorno al valore che segue, e **può uscire dalla fascia** finché non si
      riassorbe: un ordine grosso scuote ancora un villaggio;
  47. **basta una distanza scritta** perché due luoghi siano collegati, anche se il Master l'ha scritta per un viaggio;
  48. un luogo senza una taglia non segue nessuno, e due luoghi di taglia uguale non si seguono;
  49. il grande si legge senza guardare chi segue a sua volta (D608: un passo solo).
- *Costo del cambio.* Tutto sta in `mercato.riferimento` e `prezzi._segue`; i dati non cambiano.
- *Non costruito.* «Produce» e «cerca» per luogo e non per regno. Catene e percorsi: sono della mappa (D608).

---

## D640-T — Che cosa legge un giocatore di uno scambio

Realizza **D640**; precisa **D619-T**. Nessuna revisione.

- **Un punto solo** (`app/scambio_visto.py`), dopo il calcolo: l'anteprima, l'offerta e il **registro**, che portava le
  stesse righe e aveva la stessa falla. Il Master legge tutto come prima; il registro salvato non cambia.
- **Il Commercio di un altro** si legge con il grado «esatto» sulle sue statistiche. Senza, `scarto` è vuoto, non ci sono
  le righe del margine e della bravura, e di ogni voce resta il prezzo.
- **Un luogo** si legge dal grado «esiste» (D595); altrimenti è «????» nelle righe e nei motivi. Il regno segue il luogo;
  un regno nascosto segue D489. Le percentuali restano: dicono di quanto, non dove.
- **Un PNG che si trova lontano da dove vive** (D508): l'anteprima non dice dov'è, salvo a chi lo vede «intero». A
  scambio avvenuto il personaggio era lì, e conta solo se conosce il luogo.
- *Limite.* Il valore di mercato resta fra le righe (D605): chi lo confronta con il prezzo ricava lo scarto, e se conosce
  il proprio Commercio anche quello dell'altro. Toglierlo toglierebbe al giocatore ogni perché del prezzo.
- *Costo del cambio.* Un file; i dati non cambiano.

---

## D641-T — Un evento concede ai luoghi: come è costruito

> **Confermate dall'autore il 22/12/2026** («Confermo le nove letture di D641-T»): le letture 50–58 qui sotto non sono
> più da confermare.

Realizza **D641**; precisa **D631** (dove era scritto «manca un pezzo») e **D619-T**. Revisione `0156`.

- **Il modello.** `innesco.possedimento_id`: il proprietario «luogo» (`inneschi.PROPRIETARI`; il vincolo «al più un
  proprietario» lo comprende; tolto il luogo, l'evento se ne va). `innesco_mercato` (evento, verso, oggetto o
  categoria, `percentuale` vuota = la regola del verso): la forma di `regno_mercato`. `innesco_misura` (evento, misura,
  `somma` o `aumenta`, valore): la forma di `misura_modificatore`. I versi e i tipi sono gli elenchi di sempre
  (`models._VERSI_MERCATO`, `_TIPI_MODIFICATORE_MISURA`), non una copia. Nessun dato esistente cambia.
- **Un punto solo** (`app/eventi_luoghi.py`) legge e scrive le due tabelle. Dice quali luoghi tocca un evento (`tocca`),
  le righe del prezzo (`righe_mercato`), le misure come valgono a un'ora (`modificatori`, `misure_modificate`) e le ore
  in cui cambiano (`confini`). **Nessuna riga si scrive quando l'orologio si muove**: se un evento dura lo dice
  `inneschi.dura_a`, la stessa funzione delle concessioni ai personaggi. Il modulo sta sopra gli inneschi e sotto
  prezzi e mercato, fuori dal ciclo degli import: si aggancia con `inneschi.aggiungi_extra` e `inneschi.al_cambio`.
- **Il prezzo** (`prezzi.valore_di_mercato`): le righe degli eventi stanno nel passo del valore, con quelle del regno e
  del luogo, e le percentuali si sommano (D17). Un evento che cambia la misura dei prezzi di un luogo aggiunge la sua
  riga accanto a quella della misura. Le righe salvate di uno scambio già fatto non cambiano (D263).
- **Il mercato** (`mercato.taglia`, `giro`, `tratti`): la taglia si legge a un'ora, con le misure di quell'ora. Il
  riassorbimento della pressione si taglia dove un evento che cambia la taglia comincia o finisce, e ogni tratto usa il
  giro dei suoi giorni: è il punto che D630 aveva predisposto. Cambiare o togliere un evento così rifà la pressione dal
  registro (`mercato.evento_ai_luoghi`, `inneschi.al_cambio`), perché la memoria e il registro riletto devono coincidere.
- **L'evento di un luogo non concede ai personaggi** (`eventi._tocca`, `toccati`): `PUT …/concessioni` lo rifiuta.
- **La visione** (`scambio_visto._nascondi`, D640): il nome di un evento che il PG non conosce diventa «????»; la riga
  e la sua percentuale restano.
- **Le rotte**: `POST /api/inneschi` accetta il proprietario `{tipo: luogo, id}`; `PUT /api/inneschi/{id}/luoghi`
  {mercato, misure} scrive i due elenchi interi (uno assente non si tocca); la risposta di un evento porta `ai_luoghi`.
- **La pagina**: nel calendario del Master, «Di chi» propone anche i luoghi, e l'evento aperto ha il riquadro «Ai
  luoghi, mentre dura».
- *Da confermare* (letture di chi ha costruito, oltre alle quarantanove confermate da D640):
  50. se un evento dura si legge **sull'ora del mondo**, anche per uno scambio fatto in un presente diverso (come ogni
      concessione di un evento, e come la pressione: D566);
  51. «i luoghi del suo regno» sono quelli che il regno tiene, o che stanno dentro un luogo che tiene; non quelli dei
      suoi vassalli;
  52. l'evento di un luogo vale per lui **e per ciò che contiene** (la bottega dentro la città), e non dà nulla ai
      personaggi che ci si trovano;
  53. un modificatore di misura vale solo per i luoghi che **hanno già** quella misura (D6): una fiera che abbassa i
      «Prezzi» non tocca una città che non ha quella misura, né la bottega che non la ha;
  54. un modificatore di misura conta per il prezzo e per la taglia del mercato, **non per le statistiche del dominio**
      (i dovuti dei vassalli, le province);
  55. le righe di più eventi si sommano fra loro e con quelle del regno; di un evento conta al più una riga per verso,
      dell'oggetto se lo nomina, altrimenti di una sua categoria (come la lettura 4);
  56. senza un luogo scritto non c'è la riga, nemmeno per un evento del mondo;
  57. un evento che **ricorre, avvisa ed è stato registrato più volte** non ricorda le volte prima dell'ultima (è il
      limite di `inneschi.dura_a`): per quelle il riassorbimento passato usa il giro senza l'evento;
  58. oltre duemila inizi e fini dentro un solo intervallo il riassorbimento non si taglia più e usa il giro di adesso.
- *Costo del cambio.* Le letture 50–56 e 58 stanno in `app/eventi_luoghi.py` e non toccano i dati; la 54 chiede di far
  leggere gli eventi a `regni._dominio`; la 57 chiede di salvare la prima ora di un evento. Togliere le due tabelle e
  la colonna è una revisione, che toglie anche gli eventi dei luoghi.
- *Non costruito.* Ciò che cambia per un periodo il giro di una categoria (D630). Uno status ai personaggi che si
  trovano nel luogo di un evento. Il pulsante «Nuovo evento» dalla vista Mondo (A011). Proporre un evento di un luogo
  da parte di un giocatore.
- *Test.* `tests/test_eventi_luoghi.py`; nel frontend `tests/eventi_luoghi.test.ts`.

---

## D662-T — Il bottino pesca oggetti già scritti (parte tecnica)

> **Superata in parte da D682**: ciò che si crea è un oggetto nuovo, non una copia con i suoi scarti. Per il bottino modificato resta da decidere.

Realizza **D662**. Decisa il 24/12/2026, non ancora costruita.

- **Una sola lista di categorie**: il tiro del tesoro usa le categorie degli oggetti (`categoria_oggetto`, D160) per id. Il tipo
  `categoria_bottino` (sei voci, D535) si toglie con la revisione che costruisce il tiro.
- **Il tiro scrive nel bottino dell'incontro** (`incontro_bottino`, D553), da cui passa già la chiusura dello scontro. Le monete
  sono oggetti del catalogo (D161). Il testo libero resta per ciò che non si trova.
- **Contratto, dopo l'MVP: la modifica sta sulla copia, non sul catalogo.** Un oggetto modificato sarà una copia
  (`oggetto_istanza`) con i suoi scarti dalla definizione, mai una voce nuova per ogni ritrovamento. È lo stesso contratto di D163
  e dello stesso pezzo ha bisogno il crafting per qualità, difetti e requisiti rielaborati (D647, D648, D651): si costruisce una volta sola.
- **Che cosa chiede il contratto all'MVP**: chi legge i dati di una copia passa da un punto solo, così gli scarti si
  aggiungono lì. Nessuna colonna si crea prima.

---

## D681-T — Quanto la Destrezza dà attacchi è una regola (parte tecnica)

Realizza **D681**; corregge ciò che la scelta 5958 costruiva per D680. Revisione `0157`.

- **La formula degli «Attacchi per turno» è `1 + DEX / divisore`**, come precisione ed evasione. Il divisore lo dice la regola
  `scontro_attacchi_destrezza` (500 nel seme, provvisorio: D26), perché le formule delle derivate non si cambiano dall'interfaccia e le regole sì.
- **La regola vale sopra il numero scritto nel catalogo** (`rules.PARAMETRI_DA_REGOLA`). La regola `scontro_attacchi_massimi` non c'è più.
- **La revisione cambia solo la formula di partenza**: una formula scritta da altri resta com'è.
- *Test.* `tests/test_d679.py`.

---

## D682 — Un'opera creata è un oggetto nuovo

L'autore (26/12), alla domanda se un'opera creata diventa un oggetto nuovo con una riga sua: «Sì, oggetto nuovo». Realizza D648 e
D651; precisa D163 per ciò che si crea e supera in parte D662-T. Il resto del modello è in [SPEC_CRAFTING_DATI.md](SPEC_CRAFTING_DATI.md), da approvare.

- **I numeri di un'opera stanno in una riga di `oggetto` sua**, che nasce copiando la base: nome, danno, requisiti, durabilità, rarità, ciò che
  concede. La copia in borsa la indica per id, come ogni oggetto.
- **Rielaborare cambia solo quella copia**: passa a una riga nuova, e la definizione di partenza resta com'è (D651).
- **Una riga nuova nasce solo quando esce qualcosa di diverso**: le copie uguali fatte in serie indicano la stessa riga.
- **Le opere restano fuori** dall'elenco degli oggetti del Master, dall'export del catalogo e dal tesoro tirato a sorte (D662). Due opere possono avere lo stesso nome.
- *Perché.* Provato sul motore il 26/12: con i numeri sulla copia, uno scambio che indica l'oggetto ha preso il capolavoro al posto della spada brutta;
  con l'oggetto nuovo danno, requisiti, scambio e registro funzionano senza cambiare codice.
- *Non deciso.* Se vale anche per il bottino modificato, dopo l'MVP: D662-T lo mette sulla copia.

---

## D682-T — Come sono salvate le opere, e i requisiti che vietano

Realizza **D682**, **D649**, **D647** e **D665**. L'autore ha approvato le tabelle di [SPEC_CRAFTING_DATI.md](SPEC_CRAFTING_DATI.md) (26/12: «Sì, comincia»);
qui c'è solo il primo blocco. Revisione `0158`.

- **`opera`** sta accanto alla sua riga di `oggetto` (stesso id) e dice da quale base nasce e chi l'ha fatta. **`opera_pezzo`** ha una riga per
  promessa: testo, qualità prima del difetto, potenza, difetto. La qualità dell'opera e quella di adesso si calcolano, non si salvano.
- **`qualita`** è un tipo di voce del catalogo con un ordine, i punti da cui si raggiunge e quanto conta sulla potenza. I valori di partenza sono di A6.
- **I requisiti si controllano in un punto solo**, quando si indossa (`oggetti.indossa`): risponde 422 e dice che cosa manca. Il confronto è quello
  di D177 e D186.
- **Una voce del catalogo non può concedere un'opera**, perché le opere non si esportano.
- *Test.* `tests/test_opere.py`, `frontend/tests/opere.test.ts`.

---

## D686-T — Come sono salvati i pezzi, i progetti e il lavoro dell'artigiano

Realizza **D643**, **D645**–**D647**, **D651**, **D656**, **D658**, **D663**, **D664**, **D667**–**D670** e **D684**. È il secondo blocco delle tabelle
approvate in [SPEC_CRAFTING_DATI.md](SPEC_CRAFTING_DATI.md). Revisione `0159`.

- **`pezzo` e `progetto`** sono voci del catalogo, con le loro righe: abilità d'aiuto, effetti, materiali, pezzi, requisiti. Li scrive solo `app/pezzi.py`. Dal
  primo lavoro cambiano solo nome e descrizione; `deriva_da` dice la versione di prima. Restano fuori dall'export del catalogo, come le opere.
- **`lavoro`, `lavoro_pezzo` e `passaggio`** li scrive solo `app/lavoro.py`: una riga per tentativo e una per tiro, che restano come storia (D263).
- **Le formule** A1–A5, A7–A11, A13, A20–A22, A26 e A27 stanno in `app/conti_lavoro.py`, senza dati dentro: i 37 numeri sono regole `lavoro_*` che il Master cambia (D26).
- **La stanchezza è uno status** («Stanchezza», flag `stanchezza`) e passa nel tempo; il contesto «Lavoro» dice come si rigenera chi lavora. Il malus e la possibilità
  di un difetto sono statistiche derivate (D412): un talento le cambia con un modificatore, senza codice.
- **Il registro ha la causa `lavoro`**, e il movimento porta il suo costo (D656).
- **Il Master apre e conferma, il giocatore fa i passaggi.** La proposta, il costo e i tiri del difetto non arrivano al giocatore (D663).
- *Chiuso da D687.* Quando si rompe l'oggetto che si rielabora: anche quando il pezzo scende sotto il gradino più basso, non solo con un passaggio disastroso.
- *Da fare.* Conoscenza, ricette, bottone, richiesta di approvazione; mezzi e materiali migliori (oggi il materiale vale 1).
- *Test.* `tests/test_lavoro.py`, `frontend/tests/lavoro.test.ts`.

---

## D687-T — Come il programma tiene la scala e le rotture

Realizza **D687**; precisa D682-T e D686-T. Revisione `0160`.

- **La scala è l'unica fonte di quando ci si rompe**: i punti minimi di una qualità possono stare sotto zero (Scadente −2, Povero 0), e sotto il gradino più
  basso il pezzo è perso. La regola `lavoro_perso_a` non c'è più. I numeri sono un seme provvisorio (D26).
- **La revisione cambia solo i gradini rimasti com'erano nati**: ciò che il Master ha rinominato o ritoccato resta suo.
- **La rarità scritta conta già i difetti**, a differenza della qualità, che li toglie in lettura: è il numero che il resto del programma usa (valore,
  arma). Mettere o togliere un difetto la sposta (`opere.rarita_con_difetti`). Il difetto non dimezza più la potenza della sua promessa (A11).
- **Un difetto su una promessa Scadente si rifiuta** quando la scrive il Master; nel lavoro la proposta dice «si rompe», e il Master può cambiare idea (D10).
- *Test.* `tests/test_lavoro.py`, `tests/test_opere.py`, `frontend/tests/lavoro.test.ts`.

---

## D688-T — Come sono salvate le ricette e ciò che si sa fare

Realizza **D644**, **D666**, **D668**, **D670** e **D688**; precisa D686-T. Tabelle approvate dall'autore il 26/12 ([spec](SPEC_CRAFTING_DATI.md)). Revisione `0161`.

- **`conoscenza`** dice che cosa un portatore sa fare: un progetto (preset o ricetta) oppure un pezzo. La scrive solo `app/conoscenza.py`. Un pezzo porta
  l'ambizione a cui chi lo sa l'ha risolto; vuota = gliel'ha insegnato qualcuno.
- **Un pezzo è pronto** (`lavoro.pronto`) se chi lavora l'ha risolto con le sue mani, a qualunque grado, oppure se ne ha la ricetta ed è del mestiere (regola
  `lavoro_grado_mestiere`, 4 nel seme). Un progetto si fa **col bottone** se se ne ha la ricetta e tutti i suoi pezzi sono pronti.
- **Un pezzo pronto non ha passaggi**: ha i punti della qualità di base, la potenza di chi lo mette adesso, e il tempo di A26 all'ambizione a cui fu risolto.
- **Col bottone non conferma nessuno**: escono tutti i materiali, passa il tempo, nasce l'oggetto. Se le potenze insieme superano il limite scendono tutte in
  proporzione, perché il bottone riesce sempre (D667).
- **Le copie di una ricetta sono lo stesso oggetto**: l'opera nasce la prima volta, resta sul progetto (`opera_id`) e non ha un autore. Se i pezzi non cambiano
  niente esce l'oggetto del catalogo. Il Master può scegliere quale opera esce fra quelle nate da quel progetto.
- **Il grado che un progetto chiede** si guarda nell'abilità del suo primo pezzo, che è la base (D669). Il programma ne consiglia uno, calcolato (A16).
- **Ciò che riguarda la ricetta si cambia anche dopo il primo lavoro**; il resto del progetto no (D263).
- **Il giocatore apre da sé un lavoro** con un progetto che il suo personaggio conosce e può usare; non vede gli altri. Il Master apre qualunque lavoro e può
  fare un'eccezione a ciò che la ricetta chiede.
- **Si impara quando il Master conferma**: ogni pezzo riuscito a mano, il preset del progetto, e l'abilità al grado I per chi non la aveva.
- *Da confermare.* I numeri dell'opera di una ricetta scritta dal Master li fissa **chi preme il bottone per primo**: se è un apprendista, la spada resta
  debole finché il Master non sceglie un'altra opera o la ritocca. Alternativa: li scrive chi crea la ricetta. Costo: un passo in più nel modulo.
- *Test.* `tests/test_ricette.py`, `tests/test_lavoro.py`, `frontend/tests/lavoro.test.ts`.

---

## D689-T — Come un personaggio o un'arma tolgono i requisiti di un oggetto

Realizza la parte di **D649** rimasta aperta; precisa D682-T. Usa D177, D186, D412 e D477. Revisione `0162`.

- **Quanto contano i requisiti è una statistica derivata**, «Quota dei requisiti»: 100% di partenza, 0% = esente. La cambia un modificatore qualunque di una passiva o di uno status: `imposta 0` esenta, `somma −20` fa uno sconto. Vale per le statistiche e per il livello.
- **Il Master esenta un personaggio** dandogli una passiva o uno status così. Per certi oggetti soltanto, anche uno solo, la riga vale «per gli oggetti con quell'etichetta» (D477): il bersaglio è l'oggetto da indossare.
- **Ciò che un oggetto dà sulla quota vale solo per i suoi requisiti**, e si legge dalla definizione: l'arma lo fa prima di essere indossata. Il resto di ciò che dà continua a non contare per lui (D177). Per gli altri oggetti la riga tace, e la scheda dice perché. Ciò che ha consegnato per sempre è del personaggio e vale per tutti (D186).
- **Il controllo resta in un punto solo** (`oggetti.indossa`), e l'esenzione persa segue la regola di sempre: ciò che è addosso resta, una volta tolto non si rimette.
- **Il giocatore legge la quota e chi la cambia** nella scheda dell'oggetto. Un effetto nascosto resta senza nome (D53).
- *Da confermare.* **Un anello non può esentare dai requisiti degli altri oggetti**, mentre la stessa passiva data da un titolo vale per tutti. Alternativa: vale
  anche dall'anello, se la riga indica un'etichetta. Costo: poche righe.
- *Test.* `tests/test_esenzioni_requisiti.py`, `frontend/tests/oggetti_b.test.ts`.

---

## D690-T — Come si sceglie un'opera al posto della sua base

Realizza **D683**. Nessuna revisione: la scelta arriva con l'accettazione e non si salva.

- **`app/al_posto.py` è il solo punto** che dice quali copie valgono come un oggetto (le sue e quelle delle opere con quella base) e che le prende. Lo usano offerte, scambi, pagamenti a scadenza e lavori.
- **Chi accetta manda le copie scelte** per id. Il server controlla che siano sue, dell'oggetto giusto e non più di quelle chieste; il resto lo completano le copie comuni. Senza una scelta partono solo le comuni.
- **La copia scelta passa per ciò che è**: valore, prezzo, costo e registro sono i suoi. Annullare la ridà, e lo scambio contrario la propone.
- **In uno scambio al prezzo** l'opera si paga per il suo valore. Se il conguaglio si scosta da quello visto oltre `scambio_tolleranza`, risponde 409: chi compra non paga un prezzo che non ha visto. Per darla, chi la possiede fa una proposta con l'opera.
- **Le opere che si possono scegliere le vede solo chi decide per chi dà.** Chi ha chiesto legge che cosa è passato, con nome e qualità, a offerta accettata.
- **Un pagamento in oggetti** che non riesce resta una richiesta (D624): il Master indica le copie accettandola, come conferma il resto che manca (D616).
- **Al banco** le copie scelte si mandano quando si apre il lavoro, si comincia un pezzo o si usa la ricetta; ogni copia esce con il costo del suo oggetto.
- *Da confermare.* **Un'opera più cara in uno scambio già proposto non passa**: chi la possiede fa una proposta sua. Alternativa: chi compra conferma il prezzo nuovo
  sulla stessa offerta. Costo: una tabella e un passo in più a schermo.
- *Da confermare.* **In un pagamento a scadenza l'opera la sceglie il Master**, anche se paga un personaggio di un giocatore. Alternativa: la sceglie il giocatore.
  Costo: una richiesta a lui prima di quella al Master.
- *Test.* `tests/test_al_posto.py`, `frontend/tests/alPosto.test.ts`.

---

## D691-T — Come l'artigiano propone, e come passa una ricetta

Realizza **D644**, **D645**, **D664** e **D691**; usa D13. Revisione `0163`: due valori in più nell'elenco chiuso dei tipi di richiesta, nessuna tabella.

- **`lavoro`** porta un progetto e i suoi pezzi, ognuno del catalogo (per id) o nuovo (con il nome). Accettata, `app/pezzi.py` li scrive e il personaggio ne ha
  il preset. Rifiutata, non resta niente.
- **`ricetta`** porta un progetto e ciò che serve per usarlo: grado, classe, qualità, opera che ne esce. Accettata, si scrivono sul progetto e chi l'ha chiesta
  passa dal preset alla ricetta. La chiede chi ha già concluso quel progetto a mano, una richiesta alla volta.
- **Il giocatore indica per id solo ciò che il suo personaggio conosce o ha con sé.** Il resto lo scrive a parole e lascia vuoto il campo: il server non rivela
  che cosa c'è nel catalogo, e il Master completa accettando con modifiche. Difficoltà, difetto e grado li scrive solo il Master (D645, D663).
- **Si può partire da un oggetto di cui non si ha il preset**: il Master lo legge nella richiesta e giudica (D10). Legge anche la difficoltà di ogni promessa e
  quante volte su cento quel personaggio ci riesce; il giocatore no.
- **Le richieste stanno in `app/richieste_lavoro.py`**; ciò che `app/pezzi.py` rifiuterebbe si controlla prima di scrivere, con le stesse funzioni.
- **La ricetta in un'offerta** è un dono (`offerta_dono`) la cui voce è un progetto: la offre chi la sa, anche un giocatore, a un PG o a un PNG. Si ricontrolla
  quando si accetta: chi la dà deve saperla ancora, chi la riceve non deve saperla già. Le altre voci del catalogo le offre solo il Master (D554).
- *Da confermare.* **Passano le ricette dei progetti, non quelle dei singoli pezzi** (D670) né i preset. Alternativa: si insegna anche un pezzo solo. Costo: una
  condizione in meno e una scelta in più a schermo.
- *Test.* `tests/test_richieste_lavoro.py`, `frontend/tests/lavoro.test.ts`.

---

## D692-T — Come nasce ciò che il catalogo non ha

Realizza **D692**; usa D6, D13 e D691-T. Nessuna revisione: cambia solo il contenuto della richiesta `lavoro`.

- **La proposta porta le voci nuove in un elenco a parte** (`nuove`), ognuna con un id provvisorio negativo che vale solo lì. Promesse, materiali e base le
  indicano con quell'id, come una voce vera. Una voce nominata e poi non usata si toglie da sola.
- **Accettando, ognuna nasce e gli id diventano quelli veri**, prima che `app/pezzi.py` scriva pezzi e progetto. Rifiutata o fallita, non resta niente.
- **Se una voce con quel nome c'è già, anche fra gli altri nomi, vale quella**: non ne nasce una seconda e il Master non deve ritoccare niente. Se è archiviata,
  si ferma e lo dice.
- **Al Master si dice che cosa c'è già e quali nomi sono vicini**; al giocatore no, perché rivelerebbe il catalogo (scelta 6001).
- **I tipi che si possono nominare** sono quattro, in `app/voci_nuove.py`: mestiere (una skill), abilità passiva, abilità attiva, oggetto. Il frontend li riceve.
- **Un difetto nuovo scritto dal Master resta segreto** (D663): nella richiesta chiusa ne resta l'id, non il nome.
- **Le somiglianze le scrive solo il Master**, verso mestieri che ci sono già. Una coppia già giudicata resta com'è.
- *Test.* `tests/test_richieste_lavoro.py`, `frontend/tests/lavoro.test.ts`.

---

## D694-T — Quanto fa un oggetto quando lo si usa

Realizza **D694**; precisa D684 e usa D506. Revisione `0164`: un valore in più, `uso`, nell'elenco chiuso di ciò che un pezzo cambia.

- **Scrive il numero fisso dell'uso** (`oggetto.uso_valore`, D506), che c'era già: nessun campo nuovo. Prende il posto delle formule dell'abilità dell'uso.
- **Il numero lo dice la potenza**, come per il danno: `lavoro_uso_base` (30, provvisorio, D26) che raddoppia a ogni rarità (A33). Se è scritto nel pezzo vale quello,
  e la potenza si ricava al contrario.
- **Se la base ha già un numero resta il più alto dei due**, come per danno e durabilità.
- **Se la base non si usa ancora il Master non può confermare**: il lavoro resta ad aspettare che nel catalogo si scriva che cosa succede a usarla. Così un oggetto
  nato con il solo nome (D692) non perde il numero.
- *Limite.* Il numero è uno per tutto l'uso: se l'abilità ha due effetti (cura e scudo) valgono lo stesso. È così da D506.
- *Test.* `tests/test_lavoro.py`, `frontend/tests/lavoro.test.ts`.

---

## D695-T — L'esito delle routine e chi lo legge

Realizza **D695**; precisa D541-T e usa D382, D472 e D592. Revisione `0165`: tre tabelle nuove, `routine_esito`, `routine_esito_uso` e
`routine_esito_risorsa`.

- **Lo scrive il salto** (`recupero.salta`), un esito per blocco vissuto, anche quando salta il Master. Le abilità, le risorse e lo stop sono per id; il
  nome della routine è quello di allora (D263). `app/routine_esiti.py` è l'unico che lo scrive e lo legge.
- **Nel calendario è una fonte sua**: la voce «vissuta» prende il posto del blocco in programma. Due salti dentro un blocco danno due esiti.
- **La visione non ha un tipo di dato nuovo**: il grado «intero», che la scala aveva già, vale sull'innesco di una routine e apre l'esito.
- **La routine tolta dal programma lascia il suo innesco spento**, se ha già degli esiti: su di lui stanno i permessi di chi la conosce.
- **Chi è indietro nel tempo** non legge un blocco che per lui non è ancora successo (D472).
- **La spesa è ciò che le abilità hanno tolto**; accanto c'è quanto il PG aveva prima e dopo, con ciò che ha ripreso col tempo.
- *Limiti.* I salti fatti prima della revisione non hanno un esito (D59). Oggi il grado lo dà solo il Master: percepire una routine con un'abilità
  (D381) non c'è ancora. Programmata di nuovo dopo essere stata tolta, la routine ha un innesco nuovo, e chi la conosceva sa solo i blocchi di prima.
- *Test.* `tests/test_routine_esiti.py`, `frontend/tests/routine.test.ts`.

---

## D696-T — La maestria in una promessa è una skill

Realizza **D696**; usa D66, D139 e D412. Revisione `0166`: `pezzo.maestria_id` e due derivate.

- **È una skill del catalogo come le altre**, indicata dal pezzo: istanza, grado, percentuale, richiesta al X e specializzazione c'erano già
  (`app/maestria.py`). Nasce da sola, con il nome del pezzo e la categoria del suo mestiere, la prima volta che qualcuno ci riesce.
- **La riceve chi riesce nel pezzo**, a mano o con la ricetta, al grado I. Da lì la alza il Master (D66): accanto al grado si legge in quante opere l'ha fatta.
- **Tempo e fatica hanno due sconti separati** (A34): «Velocità nel lavoro» e «Tenuta nel lavoro», derivate del catalogo a cui aggiungono abilità, talenti,
  status ed equipaggiamento con i modificatori di sempre. La statistica del pezzo dà velocità; la Vitalità c'era già in quanto si regge in un giorno.
- **Chi è più veloce che resistente finisce prima la giornata e aspetta di più**: la notte comincia quando non ce la fa più.
- *Test.* `tests/test_maestria.py`.

---

## D697-T — Quanto vale un'abilità in un'opera

Realizza **D697**; mette nel programma ciò che A11 diceva già. Revisione `0166`: `abilita.rarita_id`.

- **Il posto è la potenza a cui comincia quella rarità** (A11), qualità esclusa. Non scende quando il bottone riduce le promesse per farle stare.
- **Se il pezzo dà anche un numero**, il numero segue solo il resto della potenza: mettere un'abilità non alza il danno.
- **Un'abilità senza rarità pesa ancora quanto chi la mette**: niente si blocca, e il Master la completa quando vuole.
- *Da confermare.* Un pezzo che non dà niente, o solo un requisito, costa quanto l'ambizione dell'opera, come prima. L'alternativa è il costo più basso: si cambia
  in una riga (`lavoro._sforzo`).
- *Test.* `tests/test_maestria.py`.

---

## D698-T — Il dono agli oggetti

Realizza **D698**; usa D112, D113 e D448. Revisione `0166`: `abilita.dona_id`, solo per una passiva.

- **Un pezzo nuovo della grammatica, uno solo**: che cosa una passiva dà agli oggetti che crea chi la possiede. Quando, lo dice la condizione d'uso che c'era già:
  vuota = ogni opera; con la maestria o con un mestiere = solo i pezzi fatti così.
- **La firma si scrive da sé**: chiuso il ciclo di una maestria, il personaggio riceve una passiva che dà agli oggetti l'abilità scelta. Se il Master sceglie già una
  passiva con un dono, vale quella.
- **Con la ricetta le copie sono uguali per tutti, tranne quelle di chi ha un dono**: la sua è un'opera a parte, con il suo nome, e le successive sono la stessa.
- *Da confermare.* Il dono non conta nel limite (D648) e nemmeno nella rarità dell'oggetto: il Master la può alzare quando conferma. L'alternativa è contarlo nella
  rarità; si cambia in un punto (`lavoro._rarita`).
- *Limite.* Gli oggetti già fatti non cambiano (D263).
- *Test.* `tests/test_maestria.py`.

---

## D699-T — Che cosa insegna un oggetto

Realizza **D699**; usa D66, D695-T e D682. Revisione `0167`: tabella `oggetto_insegna` (oggetto, abilità, grado massimo) e, su
`routine_esito`, `stop_oggetto_id` e `stop_grado`.

- **È una riga del catalogo**, come i requisiti: si esporta con l'oggetto e un'opera la copia dalla sua base. Solo abilità che salgono di grado.
- **Si guarda all'inizio del blocco**: il progresso arriva dopo il salto, quindi dentro un blocco un manuale non finisce. Se è finito il blocco è riposo.
- **Basta un passo con un manuale finito e si ferma tutta la routine**, come per le altre condizioni di stop.
- **La richiesta di progresso dice con quali oggetti** la routine ha usato ogni abilità, e fino a che grado la insegnano.
- *Limite.* Un salto lungo si vive tutto con il grado di partenza: il limite si vede dal salto dopo.
- *Test.* `tests/test_d699_manuale.py`, `frontend/tests/routine.test.ts`.

---

## D700-T — La parte di un requisito

Realizza **D700**; precisa D684. Revisione `0168`: `pezzo_effetto.cosa` conta anche `alleggerisce`, con la statistica e un valore fra 0 e 100 esclusi.

- **Un conto solo** (`pezzi.requisiti_dopo`) per il lavoro, l'opera e la difficoltà mostrata in una proposta: prima i requisiti scritti per intero, poi le parti tolte, una
  dopo l'altra (due da un quinto fanno 64 su 100, non 60).
- Ciò che l'oggetto non chiede non si abbassa. Si arrotonda all'intero e non si arriva a zero: un oggetto senza requisiti è un'altra scelta (D689).
- Se il pezzo non riesce, il requisito resta quello di prima.
- *Test.* `tests/test_lavoro.py`.

---

## D701-T — La somma delle forze

Realizza **D701**; usa A8, A11, A22 e A33.

- **Un numero scritto, da solo, resta quello.** Insieme ad altri vale la sua forza (A11), e il risultato non scende mai sotto il numero scritto più alto.
- **Con l'oggetto di partenza resta il più alto dei due**, com'era. *Da confermare* per chi rielabora: la lama nuova non somma la forza a quella che l'opera aveva già.
  L'alternativa è ricordare di ogni promessa quale numero dava; chiede una colonna in `opera_pezzo`.
- **Le statistiche restano com'erano**: due pezzi sulla stessa statistica sommano i punti, non la forza. *Da confermare*: la domanda non le nominava.
- *Test.* `tests/test_lavoro.py`.

---

## D702-T — La Comprensione e i punti proposti

> **Confermato dall'autore il 27/12**: anche con una Comprensione molto bassa si capisce una parte. Non c'è una soglia.

Realizza **D702**; usa D66, D412, D699-T e A35. Revisione `0169`: `oggetto_insegna.difficolta` e la derivata `comprensione`.

- **La Comprensione è una derivata del catalogo** (Intelligenza ÷ 10): passive, talenti, status ed equipaggiamento la cambiano come ogni altra, senza codice. Il
  grado nell'abilità si aggiunge dopo, perché cambia da libro a libro. Conta il grado del PG, non quello prestato da una fonte.
- **I punti si calcolano quando il salto finisce**, sulle ore passate con ogni libro, e arrivano già scritti nella richiesta: si accetta così com'è, o si cambia.
- **Il numero degli usi non conta** per ciò che si studia: conta il tempo, così un passo da un'ora e due da mezz'ora insegnano uguale.
- La pagina della routine dice quanta parte del libro il PG capisce; la difficoltà la vede solo il Master.
- *Da confermare.* Si capisce una parte anche con una Comprensione molto bassa. L'alternativa è una soglia sotto cui non si capisce niente; è una riga in `regola`.
- *Limite.* Come in D699-T, un salto lungo si vive tutto con il grado di partenza.
- *Test.* `tests/test_d702_studio.py`.

---

## D703-T — Le trappole scritte sul libro, e chi cade in una routine

Realizza **D703** per ciò che sta scritto sul libro; usa D48, D164, D515-T, D695-T. Revisione `0170`.

- **«Mentre lo si studia»** è un valore di `concessione.vale_se` (`studiato`). Vale mentre dura il passo della routine che studia l'oggetto
  (`oggetti.mentre_studia`), come un'attività concede a chi la fa. Non serve averne una copia: la fonte è l'oggetto del passo.
- **La condizione sul grado** sta sulla concessione (`se_abilita_id`, `se_grado_da`, `se_grado_sotto`), quindi l'ha ogni fonte. Una sfera è la skill con
  il suo `sfera_id`. Conta il grado proprio: se contasse quello prestato, una concessione potrebbe far valere o tacere se stessa.
- **La percentuale** è il comportamento `tick_percento`, accanto a `tick_danno` e `tick_cura`: cambia come si legge il valore, non il calcolo
  (`engine.scatto_status`), e vale in scontro e fuori.
- **«Non lascia chiudere il libro»** è il flag di status `trattiene`: spegne le condizioni di stop, non la fine del blocco.
- **Il tempo si ferma a uno scatto** (`tempo.avanza_tempo`, `fermati`): il presente del PG, le ricariche e lo studio contano solo i secondi
  passati davvero.
- **L'avviso al Master è un avviso**, non una richiesta da accettare: gli esiti sono due gesti che ha già sulla scheda, la morte e i punti vita.
- *Limite.* Le trappole messe da qualcuno su una copia aspettano gli status sugli oggetti (D661).
- *Limite.* Se dopo la caduta il PG viene rimesso in piedi e salta di nuovo dentro lo stesso blocco, la routine riprende: anche il libro.
- *Test.* `tests/test_d703_trappole.py`.

---

## D706-T — Come una routine combatte una preda

Realizza **D706**; usa D224, D381, D408, D541, D546, D695-T, D703-T. Revisione `0172`.

- **È lo stesso scontro del tavolo** (`app/caccia.py`): stato, motore e gesto sono quelli dell'arena, senza schermo. Un solo PG contro un esemplare vero della specie,
  che nasce per lo scontro e sparisce se è vinto o se fugge.
- **La priorità sta sulla specie** (`specie_mossa`), per abilità, da 0 a 100; chi non ha una riga vale 0. Il danno che decide i pari è la stima del gesto.
- **`creatura.fugge_sotto_pct`** è la soglia di fuga, da 1 a 99; vuoto = non fugge. Si guarda all'inizio del suo turno.
- **Il tempo dei turni passa** al PG come quello del resto del blocco (`tempo.vissuto_altrove`). Uno scontro cominciato si finisce, anche se va oltre il blocco.
- **EXP e bottino** sono quelli dell'arena (`ricompense`, `oggetti`), dati subito; l'EXP la calcola solo la differenza di livello.
- **L'esito del blocco** tiene le prede per specie, livello, rarità e finale (`routine_esito_preda`), il bottino (`routine_esito_bottino`) e lo scontro.
- *Limite.* Una preda sola alla volta, senza branchi; il famiglio e i compagni non cacciano con il PG.
- *Test.* `tests/test_d706_prede.py`.

---

## D707-T — I terreni di caccia e gli scontri che aspettano

Realizza **D707**; usa D1, D293, D354, D592, D595. Revisione `0172`.

- **Il terreno è un'entità sua** (`terreno_caccia`, `terreno_specie`; `app/terreni.py`), con una posizione propria. Non ha un collegamento con i luoghi: chi legge un
  terreno vede quali luoghi stanno nella stessa casella, cioè nello stesso quadrato di lato 1.
- **Il passo di una routine** ha `terreno_id` accanto a `specie_id`, e non ha più il livello. I passi con una preda scritti prima non hanno un terreno: la revisione li
  toglie, anche dalle richieste; una routine che aveva solo quelli resta senza passi, da riscrivere (D59).
- **Chi conosce un terreno lo dice la visione** (tipo di dato «terreno», partenza nulla): lo rivela il Master, o lo racconta chi lo sa. Un giocatore manda a caccia
  il suo personaggio solo dove il personaggio sa che si caccia; il Master ovunque.
- **Uno scontro «in attesa»** è uno scontro non attivo e senza la data di chiusura. Al tavolo ce n'è uno solo per volta: se è occupato, quello nato nella routine aspetta
  e si apre dalla pagina Scontro. Finché non è chiuso, quel PG non salta altro tempo.
- **La rarità della preda migliore sta sull'esemplare** (`creatura_istanza.rarita_id`) e fa crescere le sue statistiche come quella della specie.
- **Quanto è probabile** lo dice la regola `caccia_migliore_per_vinta` (0,1% per preda vinta, provvisoria: D26); le vittorie si contano in `terreno_vinte`.
- *Test.* `tests/test_d706_prede.py`; lo schermo in `frontend/tests/terreni.test.ts` e `frontend/tests/routine.test.ts`.

---

## D709-T — Il viaggio verso il terreno: il contratto con la mappa

Realizza **D709** fin dove si può; usa D510-T, D707-T.

- **Il contratto è `terreni.viaggio(terreno, da, rientro)`**: riceve due luoghi e dà i secondi di andata e di ritorno. È provato, ma per ora nessuno lo chiama.
- **Un terreno non ha distanze sue**: valgono quelle dei luoghi nella sua casella (`viaggi.ore_minime`), con il mezzo più veloce fra quelli scritti. Se il personaggio è in
  uno di quei luoghi il viaggio è zero; se la distanza non c'è, il risultato è vuoto e non si toglie tempo.
- **Che cosa manca, e lo porta la mappa**: dove si trova un PG quando parte (oggi solo un PNG ha `si_trova_id`), dove vuole trovarsi alla fine (una scelta sulla
  routine), con che mezzo viaggia, e la distanza di un terreno che non ha un luogo nella sua casella.
- **Dove si aggancia**: `recupero.vivi_blocco`, che toglie dal blocco l'andata prima della prima preda e il ritorno alla fine.
- *Test.* `tests/test_d706_prede.py`.

---

## D710-T — Il branco sta sulla riga del terreno

Realizza **D710**; usa D707-T. Revisione `0174`.

- **Per ogni specie di un terreno, con quali altre si presenta e quante** (`terreno_branco`: specie, compagna, da, a). La compagna è una specie dello stesso terreno,
  anche la stessa. Ognuno ha un livello a caso fra i due che il terreno scrive per la sua specie, più le sue mosse, la sua fuga, la sua EXP e il suo bottino.
- **Il contratto è `terreni.branco(terreno, specie)`**: dà gli esemplari che si presentano, con il loro livello. La caccia chiama solo questa funzione: quando ci sarà
  l'ecosistema cambierà lei, non chi la usa.
- **Un branco conta fino a 20 esemplari**: oltre non si salva, perché ognuno è un combattente vero e il salto diventerebbe lento.
- **La preda migliore** resta una sola: fa crescere di rarità la specie che la routine caccia, non chi la accompagna.
- *Test.* `tests/test_d710_branchi.py`, `frontend/tests/terreni.test.ts`.

---

## D711-T — Pet e compagni nella caccia di una routine

Realizza **D711**; usa D224, D347, D375, D377, D381, D408, D468, D470, D541, D706-T. Revisione `0174`.

- **Le mosse del pet** stanno in `esemplare_mossa`, da 0 a 100, e vincono su quelle della specie. Le scrive il padrone dalla scheda, tab «Pet», o il Master. Valgono nelle
  routine; al tavolo il pet lo comanda chi gioca.
- **I pet del passo** sono in ordine (`routine_passo_pet`). Il PG li chiama come al tavolo, con l'azione bonus e fino al suo limite di «Pet in campo»: per questo
  «entra il successivo» non è una regola nuova. Un pet a terra è morto (D375) e la volta dopo non parte.
- **I due freni dei pet** (`routine.pet_giu`, `routine.pet_sotto_pct`) sono come gli altri «Fermati se…»: se scattano in combattimento, lo scontro continua al tavolo.
- **I compagni** (`routine_compagno`) sono membri del party del PG: un PNG viene senza chiedere; per un altro PG risponde il suo giocatore, che sceglie anche che cosa
  usare. Se la routine cambia in ciò che ha accettato, glielo si chiede di nuovo.
- **Il tempo del compagno.** Se quando il salto comincia i due sono alla stessa ora, il compagno vive il suo tempo, con le sue routine, fino al blocco, e poi il blocco insieme.
  Alla fine resta a quell'ora: non recupera altro da solo. In ogni altro caso il PG caccia da solo e l'esito dice perché.
- **L'EXP** segue `regno.exp_modo` del party («divisa» di partenza, D26) e va ai PG che hanno partecipato, anche a chi è caduto. Pet e PNG non ne prendono (D347, D470).
- **Il bottino va a chi ha la routine.** Un compagno a terra ferma la routine a scontro finito; se cade il PG, gli altri finiscono lo scontro e il suo salto si ferma.
- **L'esito** è uno per ogni PG: quello del compagno sta nel suo calendario e dice con chi è andato.
- *Test.* `tests/test_d710_branchi.py`, `frontend/tests/routine.test.ts`.

---

## Domande aperte

> Riga di stato corretta nel riordino del 10/12/2026: diceva «Nessuna», ma fra le scelte tecniche ne erano rimaste.

Le domande sulle regole del gioco sono in [DOMANDE_IN_SOSPESO.md](DOMANDE_IN_SOSPESO.md). Quelle rimaste solo fra le scelte tecniche (5422, 5430, 5431, 5462, 5540, 5772) e in D460 sono copiate nella sua ultima sezione, «Dal riordino del 10/12/2026». D521 risponde a 5422, 5431, 5462, 5540 (D460) e 5772 (5780–5792); resta aperta 5430 e, da D521, la fonte comune del kit (D521-T).

## D704-T — I mezzi si leggono mentre si usa quell'abilità

Realizza **D704**; usa D17, D121, D412, D515, D696. Revisione `0171`: `lavoro.possedimento_id` e la derivata `sovrappiu_lavoro`.

- **Un modulo solo** (`app/lavoro_mezzi.py`) legge velocità, tenuta, malus di stanchezza, rischio di difetto, peso del sovrappiù e statistiche di chi fa **quel** pezzo, mentre
  usa la sua abilità, la maestria di quella promessa e ciò da cui derivano. Un martello da forgia non aiuta a cucire, e non serve codice per dirlo: lo dice la passiva.
- **Quanto pesa il sovrappiù è una derivata** («Sovrappiù nel lavoro», A21): parte dalla regola `lavoro_difficolta_fascia` e non scende sotto zero, così la base resta intera
  (D659). Prima era un numero solo per tutti, che niente poteva scontare.
- **Il luogo si legge, non si riceve.** Contano le passive che il luogo scritto, o il suo tipo, dà «a chi ci si trova». Chi ne ha già una non la conta due volte. Il luogo che lo
  contiene non conta (D525).
- **Quanta fatica si regge in un giorno** resta quella del personaggio: non dipende dal pezzo.
- *Test.* `tests/test_bottega_e_materiali.py`.

---

## D705-T — Le righe dei materiali

Realizza **D705**; usa D6, D263, D457, D683, D684. Revisione `0171`: tabella `materiale_riga`, `conoscenza.materiale_id`.

- **Un modulo solo** (`app/materiali.py`) le scrive e le applica. Che cosa può cambiare è un vocabolario chiuso: danno, durabilità, requisito, statistica, valore, valore in
  percentuale («× 5» si scrive +400%).
- **Le due letture stanno in due posti.** Il lavoro applica le righe senza guardare chi le conosce; `conoscenza.materiale_id` dice solo chi le legge. Al giocatore un materiale non
  ancora riuscito non dice nulla, neanche che porta qualcosa.
- **Si sommano dopo i numeri dei pezzi**, fuori dal limite dell'opera e dalla rarità. **Da confermare**: l'alternativa è farle pesare nel limite; costa poco, si cambia in un punto.
- **La difficoltà non le guarda.** Un requisito alzato dal ferro non abbassa la difficoltà mostrata, e così il numero non le svela a chi non le ha lette. **Da confermare.**
- **Se dal lavoro escono più copie il materiale si divide**: quattro anelli da una barra ne hanno un quarto ciascuno. **Da confermare.**
- **Ciò che l'oggetto non ha resta non detto** (D6): una borsa con una fibbia di ferro non diventa un'arma. Un requisito nasce solo da una riga che aggiunge, e non scende sotto 1.
- Un valore che il Master scrive alla conferma è quello finale. Un'opera già nata tiene i suoi numeri se le righe cambiano (D263).
- *Test.* `tests/test_bottega_e_materiali.py`.

---

## D708-T — La stima, e il freno su una promessa

Realizza **D708**; usa D6, D13, D645, D697, D705. Revisione `0173`: via `progetto.rarita_id`; tabella `lavoro_forza` (lavoro, pezzo, forza).

- **Un conto solo** (`lavoro.stima`) dà rarità, forza, difficoltà e riuscita di ogni promessa, a qualità di base e con chi lavora. Lo leggono «Che cosa sa fare», il banco, la
  proposta mentre la si compone (`POST /api/richieste-lavoro/stima`, che non scrive niente) e la richiesta che il Master giudica.
- **Il gradino della difficoltà può stare fra due rarità**: ogni promessa in più si sente, anche se la rarità non cambia. Va dalla prima all'ultima della scala.
- **Il freno sta sul lavoro, non sul progetto**: lo stesso progetto lo fanno un principiante e un maestro, e ciascuno decide quanto osare. Si decide prima del primo pezzo; dopo, si potrebbe
  tenere bassa una promessa per farne un'altra e poi rialzarla. **Da confermare**: l'alternativa è scriverlo nel progetto; costa poco, è una colonna.
- **La qualità moltiplica la forza frenata**: chi lavora bene ne ricava di più anche così.
- **Nella stima di chi rielabora contano anche le promesse che l'oggetto ha già**, come nella rarità.
- **Le righe dei materiali restano fuori dalla rarità** (D705-T): la stima le elenca, con ciò che portano. **Da confermare**, ora che non c'è un limite: l'alternativa è farle pesare nella rarità
  finale, che allora potrebbe superare la stima.
- **Lo sconto dei tentativi persi vale per lo stesso pezzo dello stesso progetto**: prima valeva alla stessa ambizione. **Il grado consigliato** di una ricetta guarda alla rarità di ciò
  che ne è uscito, ed è vuoto finché non ne è uscito niente. **Da confermare** tutt'e due; si cambiano in un punto.
- **Una proposta mandata prima di D708** si legge ancora: la sua ambizione non conta più.

---

## D712-T — Il progresso dai lavori

> **Precisata da D713.** La fatica si scrive su ogni passaggio.

Realizza **D712**; usa D66, D88, D381, D541, D644, D696. Nessuna revisione: nessuna tabella e nessun tipo di richiesta nuovi. Formula: ALGORITMI, A17.

- **È la stessa richiesta del progresso delle routine** (`progresso_routine`), con i lavori da cui viene. La scrive `app/progresso_proposto.py`, che la esegue per tutt'e due.
- **Una sola aperta per personaggio**: i lavori finiti ci si aggiungono finché il Master non decide. Se i punti di un'abilità non ci stanno più se ne apre un'altra, e non se ne perde
  nessuno.
- **Nasce quando il lavoro è chiuso**: alla conferma del Master, col bottone, o quando si rompe l'oggetto che si rielaborava. Il bottone vale un passaggio per pezzo.
- **Ciò che attende il Master conta come già imparato** nel calcolare quanto resta: aspettare non insegna di più.
- **Una promessa mai riuscita non ha ancora un grado**: se il pezzo si rompe impara solo il mestiere. **Da confermare**: l'alternativa è dare il grado al primo tentativo.
- **La fatica si conta a lavoro finito**, passaggi per il costo di quel momento: chi cambia attrezzi o grado a metà ha un conto un po' diverso da ciò che ha speso. **Da confermare**:
  l'alternativa è scriverla su ogni passaggio, una colonna in più.
- **Il premio della promessa nuova segue il lavoro fatto**, non è un numero fisso: così non accorcia i tempi. **Da confermare.**
- **La maestria moltiplica ciò che esce, come la qualità** (`conti_lavoro.resa`): regola `lavoro_maestria_forza`, +5% per ogni grado sopra il I. La stima la conta nella rarità;
  difficoltà e fatica no, o chi diventa maestro rischierebbe di più. **Da confermare**: l'alternativa è farla contare anche lì; si cambia in un punto.
- **Una promessa con i numeri già scritti non cambia**, e nemmeno il posto di un'abilità (D697).
- **Un PNG non riceve la proposta**: lo cresce il Master.
- *Test.* `tests/test_crescita_lavoro.py`, `tests/test_maestria.py`.

---

## D713 — La fatica si scrive su ogni passaggio

L'autore (27/12), alla proposta di un campo per segnarla: «Sì, aggiungilo». Precisa D712-T. Revisione `0175`: `passaggio.fatica`.

- **Ogni passaggio dice quanta fatica è costato**, dopo gli sconti di quel momento. È da lì che si conta quanto insegna un lavoro (D712).
- **I passaggi di prima restano vuoti** (D59): se il loro lavoro è ancora aperto, contano con i mezzi e il grado di quando finisce, come prima.
- **Il bottone** non ha passaggi: conta la fatica di uno solo, di quel momento.
- *Test.* `tests/test_crescita_lavoro.py`.

---

## D714-T — Gli status sulle copie, le abilità su un oggetto, la copia nel passo

> **Superata in parte da D715-T**: la tabella a parte, il rifiuto in uno scontro e «alla scadenza non vale» non ci sono più. Il resto vale.
>
> **Precisata da D716-T.** Tre flag di uno status agiscono sull'oggetto.

Realizza **D714**; usa D81, D164, D224, D354, D390, D515-T, D703-T. Revisione `0176`.

- **Una tabella a parte, `oggetto_istanza_status`**: copia, status, durata, quanto è nascosto, chi l'ha messo e con quale abilità. **Da confermare**: l'alternativa è fare della
  copia un portatore, come PG e PNG; tocca molte letture, e qui la copia non subisce niente. Se l'usura ne avrà bisogno, le righe si spostano.
- **Una concessione di uno status può dire quando vale** (`vale_se`: indossato, posseduto, studiato), come quella di un oggetto. Vuota vuol dire «per chi lo ha addosso»: le concessioni
  già scritte non cambiano. Da una copia valgono solo quelle con `vale_se`, addosso solo quelle senza.
- **`occulta` è un numero solo**: 0 = lo vedono tutti, n = chi ha almeno quella Lettura, vuoto = nessuno. Chi l'ha messo lo vede sempre.
- **«Un oggetto» è un lato nuovo dei bersagli** (`mech.SIDES`): ci si mette o ci si toglie uno status, quando si usa l'abilità. Il motore decide se riesce, il gesto scrive sulla copia.
  In uno scontro l'oggetto non si sceglie, e l'abilità si rifiuta. **Da confermare.**
- **Di una pila si segna una copia sola**, che se ne stacca e non ci si riunisce finché ha uno status.
- **Il passo ha `copia_id` e `sua_copia`**: tolta la copia, `sua_copia` resta e la routine sa di essere ferma. Cambiare copia rimette la routine in approvazione (D390).
- **Il tempo dello status passa con chi ha la copia.** «Alla scadenza applica» non vale su una copia.
- *Test.* `tests/test_d714_status_su_una_copia.py`, `frontend/tests/gesto.test.ts`, `frontend/tests/oggetti.test.ts`.

---

## D715-T — La copia di un oggetto è un portatore di status

Realizza **D715**; usa D4, D12, D53, D131, D228, D354, D522-T, D561-T, D661. Revisione `0177`.

- **La copia è un portatore** (`portatore.tipo` = «copia»), dal primo status che ha. La sua riga è `oggetto_istanza.suo_portatore_id`, distinta da `portatore_id`, che dice chi ce l'ha.
  I suoi status stanno in `status_istanza` con tutti gli altri; la tabella `oggetto_istanza_status` non c'è più, e le sue righe sono state portate lì.
- **Passa dallo stesso codice** di ogni status (`engine.add_status`, `status_istanze`): accumuli, soglia, ramo, combinazioni e scadenza non hanno una seconda versione. Nel codice la
  copia è `portatore.Copia`: porta status e basta, quindi chi cerca vita, abilità o statistiche non la incontra.
- **Resta diverso solo ciò che una copia ha di suo**: le concessioni vanno a chi la ha, la indossa o la studia (`vale_se`), e `status_istanza.occulta` dice quale Lettura basta ad
  accorgersi di uno status nascosto. Su una persona `occulta` è sempre vuota (D372).
- **Nel motore la copia sta fuori dal campo** (`state["oggetti"]`): non ha turno e non si colpisce. Ci resta solo finché un'azione non è compiuta, per una reazione o un lancio lungo.
- **«Annulla» rimette gli status delle copie**, e riunisce alla pila la copia che se n'era staccata.
- **Chi vede uno status su un oggetto lo decide la visione** (`app/visione.py`), come ogni altra cosa: visibile a tutti, messo da lui, Lettura che basta, o rivelato dal Master.
- **Leggere il passato di un PNG** (D561-T) rimette anche gli status delle sue copie. Una istantanea presa prima della 0177 non li ha.
- *Test.* `tests/test_d715_la_copia_porta_status.py`, `tests/test_d714_status_su_una_copia.py`.

---

## D716-T — Usura, riparazione e raccolta

Realizza **D716**, con D660 e D661; usa D119, D299, D381, D541, D644, D682, D714-T, D716-T. Revisione `0178`. Numeri: ALGORITMI, A22 e A23.

- **L'usura è uno status sulla copia, come ogni altro** (`status_istanza`, D716-T): accumuli, soglia e scadenza passano dallo stesso codice. La durabilità attuale non è più un numero scritto: è la massima meno l'usura. Ciò che le copie
  avevano già perso diventa usura.
- **Tre flag di uno status agiscono sull'oggetto** (`catalogo.FLAGS`): `in_uso` lo prende chi viene usato, `soglia_durabilita` fa della durabilità dell'oggetto la soglia a cui lo
  status diventa un altro, `rotto` spegne la copia. Il resto lo scrive il Master: quanto ci si consuma, dopo quanto, che cosa diventa. È l'eccezione a «all'oggetto non fa nulla» (D714).
- **Due cose sono sue**: con `soglia_durabilita` gli accumuli superano il massimo di 99 quando la durabilità è più alta, e ciò in cui si trasforma non scade: resta rotto
  finché non lo si aggiusta, invece di durare i turni di `soglia_stack_turni`.
- **Il giro del seme**: «In uso» (10 minuti, uno solo) → alla scadenza 4 «Usura» → alla durabilità dell'oggetto, «Rotta». Quindi un oggetto **si rompe quando «In uso» scade**, di solito
  dopo lo scontro, e due scontri senza tempo in mezzo contano come uno. **Da confermare**: l'alternativa è contare alla chiusura di ogni scontro; vuole una regola nel motore.
- **`toglie` è un effetto nuovo dei pezzi**, con lo status per id. Un progetto i cui pezzi tolgono soltanto **ripara**: la copia resta lo stesso oggetto e nessuna opera nasce. Un
  progetto che rielabora può dire per quale categoria vale (`progetto.categoria_id`).
- **Una copia rotta si aggiusta a mano, tirando**, anche per chi ha la ricetta; col bottone solo il Master, come eccezione.
- **Raccoglie** il progetto con un oggetto di base, senza materiali, requisiti né livello, e con pezzi che non promettono niente: non serve un tipo nuovo. Il luogo lo permette se il
  regno in cui sta «produce» quell'oggetto o la sua categoria (D299). Precisato da D724-T: si può scrivere anche luogo per luogo.
- **Il passo di raccolta di una routine** dice ricetta e luogo (`routine_passo.progetto_id`, `possedimento_id`). Raccoglie finché il personaggio regge la giornata (D696); se la
  ricetta non c'è più o lì non si trova più, la routine si ferma e dice perché.
- *Test.* `tests/test_d716_usura.py`, `tests/test_d716_raccolta.py`, `frontend/tests/lavoro.test.ts`, `frontend/tests/routine.test.ts`.

---

## D717-T — Scoprire le routine, e lo status che mostra

> **Confermato dall'autore il 27/12**: «intero» vale anche per gli esiti di prima che lo status arrivasse.

Realizza **D717**; usa D354, D372, D587-T, D595, D596, D695-T. Revisione `0179`.

- **`routine` è un campo della visione di un portatore**, come la vita o il livello: percepire, celare, rivelare e ricordare passano dal codice di tutti gli altri campi. Parte
  da «nulla» (regola `visione_partenza_routine`), e «celare» abbassa solo la partenza (D372): contro chi percepisce difende la Furtività.
- **La percezione passiva entra solo dove nasce un ricordo d'incontro**: la fine o l'uscita da uno scontro, un gesto (D593). Il calendario dell'altro resta chiuso. Gli altri campi
  si percepiscono ancora da lontano (D588). Quando il Master rivela un PG da lontano, le sue routine non passano.
- **`status_mostra`** (`status_id`, `campo`, `grado` da 1 a 4): che cosa uno status fa vedere a chi lo ha messo (`status_istanza.usata_da_portatore_id`). Un derivato senza righe eredita
  tutte quelle dell'antenato più vicino, come «alla scadenza applica». Vale anche dentro uno scontro, prima che lo status sia salvato.
- **Sulle routine vale anche da lontano**: chi ha messo lo status, o ha avuto dal Master il campo «routine» di quel PG, ha lo stesso grado su ogni routine in programma. Con
  «esatto» le legge nel calendario, con «intero» ne legge anche gli esiti; sotto, sa solo che c'è un'abitudine (D596).
- **`arriva_nascosto` è un flag dello status** (`catalogo.FLAGS`): messo da un'abilità, una concessione o una scadenza, l'istanza nasce nascosta (D53). Quando lo mette il Master a mano, sceglie
  lui. Chi l'ha messo lo vede sempre (D715), anche dentro uno scontro.
- **Chi riceve da un gesto soltanto qualcosa di nascosto è `ignaro`** (`gesto._di_nascosto`: sul resto non è cambiato niente): il gesto non entra nel suo registro, fra i suoi ricordi, fra chi ha
  incontrato, né nel racconto della sessione che legge. Un tentativo fallito invece si nota. Gli altri PG al tavolo lo vedono come ogni gesto (D423). Dentro uno scontro l'azione resta nel
  registro, che è di tutti: si nasconde solo lo status.
- **«Intero» vale per tutti gli esiti**, anche di prima che lo status arrivasse, come quando lo rivela il Master: il grado è uno solo. **Da confermare**: l'alternativa è contare
  solo ciò che succede mentre lo si segue; vuole l'ora di gioco in cui lo status è stato messo, una colonna in più.
- **Il ricordo di chi segue** nasce quando chi porta lo status vive del tempo, prima e dopo, e quando finisce un blocco di routine (`testimoni.segue`), con la fonte `status`. Un
  valore uguale non fa una riga nuova. Chi è indietro nel tempo non ricorda un esito che per lui non c'è ancora (D472).
- **Chi rivela una persona non ne rivela le routine**: la riga del Master sul PG in sé non vale per questo campo.
- *Test.* `tests/test_d717_scoprire_le_routine.py`, `frontend/tests/d717_mostra.test.ts`.

---

## D718-T — Smontare e le versioni di una ricetta

> **Confermato dall'autore il 27/12**: una base nuova dà al mestiere il 10%, come ogni lavoro (D718). Resta da confermare solo la forza durante la prova di una versione.

Realizza **D718**, con D660, D665, D666 e D671; usa D6, D119, D644, D682, D688, D712, D716-T. Revisione `0180`. Numeri: ALGORITMI, A17, A23, A25 e A29.

- **`smonta` è un effetto nuovo dei pezzi**, senza valore. Un progetto che smonta fa solo quello, e non ha un oggetto di base. Il lavoro finisce concluso anche quando il pezzo si rompe:
  l'oggetto era da perdere comunque. Se il tiro va male non torna niente, ma la base si impara.
- **Di che cosa era fatto un oggetto** lo dice il progetto da cui è uscito e, se è stato rielaborato, anche quello di prima; per un oggetto del catalogo, il primo progetto che parte da lui. Se
  nessuno lo dice non torna niente (D6).
- **La base imparata è un oggetto** con una riga in `opera`: non sta nel catalogo del Master, non si esporta e non esce dai tesori. Chi la sa ha una riga in `conoscenza.base_id`, e può farci partire un
  progetto. Un oggetto Comune che nessuno ha lavorato è già la sua base.
- **Il grado che la base chiede** è quello di A16 sulla sua rarità, nell'abilità con cui la si è smontata.
- **Quanto insegna una base nuova** si divide come ogni lavoro (A17): il 10% al mestiere, con il premio di una promessa nuova. Un Leggendario vale al mestiere circa 43 punti. **Da confermare**:
  l'alternativa è dare tutto al mestiere, cioè quasi tre gradi per un Leggendario e più di undici per un Divino, contro l'anno e mezzo di D712. Costo del cambio: una riga in `conti_lavoro.py`.
- **Una versione è un progetto che deriva da un altro**, con quanti passi ogni voce si è spostata dall'originale (`progetto_versione`). Gli stessi passi dalla stessa ricetta sono lo stesso
  progetto, chiunque li faccia. Tornare all'originale si rifiuta, e così un passo che non cambierebbe niente.
- **La versione riesce se ogni pezzo esce almeno alla qualità che lei darà col bottone** (D671). Durante la prova nessun pezzo si mette senza tirare, o non ci sarebbe rischio.
- **Durante la prova si può dare meno forza a una promessa** (D708), come in ogni lavoro a mano: è più facile, e la versione col bottone avrà comunque tutta la forza. **Da confermare**: l'alternativa è
  vietarlo nella prova, che per chi non è maestro diventerebbe quasi sempre impossibile. Costo del cambio: un controllo in `app/lavoro.py`.
- **Il Master conferma l'opera della prova come ogni lavoro a mano** (D664); la versione non è una richiesta a parte.
- *Test.* `tests/test_d718_smontare.py`, `frontend/tests/lavoro.test.ts`.

---

## D719-T — Il libro aperto

> **Confermata da D722.** Dare via la copia è una via d'uscita anche quando la trappola trattiene: non è più da confermare.

Realizza **D719**; usa D66, D228, D354, D469, D702-T, D703-T, D714-T, D716-T. Revisione `0181`: `libro_aperto` (una riga per portatore: l'oggetto, la copia, l'abilità, i secondi letti) e
`libro_aperto_colpo` (gli status che l'hanno già colpito).

- **Aperto vale come il passo di una routine**: ciò che l'oggetto concede «mentre lo si studia» arriva dalle stesse funzioni (`oggetti`, `status_copia`), quindi agisce da sé anche nei round. In una
  routine comanda il passo, non il libro aperto.
- **Dove il tempo si ferma si calcola prima di farlo passare**: il prossimo danno a turno che viene dall'oggetto aperto o da uno status su quella copia, e che non ha ancora colpito. Vale per «Il tempo
  passa» e per il riposo del gruppo; l'orologio del mondo si muove di quanto è passato davvero. Un riposo interrotto non toglie gli status che un riposo toglie.
- **La caduta conta dal primo istante a zero punti vita**, anche se poi ne recupera: il tempo dopo non è studio.
- **La proposta è la richiesta di sempre** (`progresso_routine`), con i secondi di studio (`studio_s`). Se i punti sono zero non nasce; se l'oggetto non dice quanto è difficile, li scrive il Master.
- **Chi ha un oggetto aperto non lavora, non salta avanti nel tempo e non si unisce a chi è avanti**: prima lo chiude. Quel tempo lo vivrebbe altrove.
- **Chi non ha più quella copia ha smesso di studiarla.** Darla via è quindi una via d'uscita anche quando la trappola trattiene. **Da confermare**: l'alternativa è vietare di dare o buttare la copia
  finché trattiene. Costo del cambio: un controllo in `app/oggetti.py`.
- **Un danno che non è uno status** (una passiva con un danno a turno) agisce ma non ferma il tempo: una trappola si scrive come status (D703).
- **«Annulla» di uno scontro** rimette il libro com'era, con il tempo letto, e ritira la proposta nata chiudendolo se il Master non l'ha ancora decisa.
- **Il giocatore non vede di essere trattenuto**: lo scopre provando a chiudere (D354).
- *Rotte.* `/api/characters/{id}/studio`; in uno scontro `/api/scontri/{id}/studio/apri` e `/chiudi`. *Codice.* `app/studio_al_tavolo.py`, `app/libro_aperto.py`.
- *Test.* `tests/test_d719_studiare_al_tavolo.py`, `frontend/tests/d719.test.ts`.

---

## D720-T — La paga di un lavoro è uno scambio

Realizza **D720**, con D656; usa D605, D610, D615, D623. Nessuna revisione, nessun valore nuovo in un elenco chiuso.

- **Una paga è uno scambio come gli altri**, con i movimenti legati al lavoro (`movimento.lavoro_id`) e la causa «scambio»: chi legge i materiali o l'opera guarda solo la causa «lavoro».
- **Quanto si è pagato si rilegge dal registro** (`lavoro.pagamenti`), senza gli scambi annullati. `lavoro.pagato` non si scrive più: resta la cifra dei lavori di prima (D263).
- **La scrive `app/paga_lavoro.py`** (`POST /api/lavori/{id}/paga`): incassa solo chi ha messo mano a un pezzo, anche perso, o il mondo. Se manca del resto risponde 409, e chi paga conferma (D615).
- **La paga di un lavoro chiuso non si annulla**: è già nel costo dell'opera.
- *Test.* `tests/test_d720_paga.py`, `frontend/tests/lavoro.test.ts`.

---

## D721-T — Il flag `non_si_vende`

Realizza **D721**, con D653, D714. Un valore nuovo in `catalogo.FLAGS`; nessuna revisione.

- **Il flag `non_si_vende`** sta su una passiva o su uno status. Conta quando la passiva la concede un oggetto, o uno status messo su una copia, e quando lo status messo sulla copia lo ha, anche ereditato. Addosso a una persona non fa nulla.
- **Lo legge solo `app/al_posto.py`** (`solo_doni` per la definizione, `trattenute` per le copie). Chi muove cose in cambio di altre lo chiede con `prendi(…, vende=True)`: le copie ferme non escono, le altre sì.
- **«In cambio» è l'altro lato dell'offerta**: oggetti, o i doni del Master e le ricette. Un'offerta al prezzo è sempre una vendita. Una missione non conta.
- **Quando si dice.** Un oggetto che non si vende ferma l'offerta quando nasce, come una copia di chi offre. Una copia ferma dell'altro si scopre accettando: chi offre non sa delle copie altrui.
- *Test.* `tests/test_d721_solo_dono.py`.

---

## D722-T — Il flag `non_si_cede`

> **Confermato dall'autore il 27/12**: «cedere» comprende buttarlo, smontarlo e usarlo come materiale.

Realizza **D722**, con D653, D714, D721; usa D354 e D703. Un valore nuovo in `catalogo.FLAGS`; nessuna revisione.

- **Il flag `non_si_cede` sta dove sta `non_si_vende`** (D721-T): su una passiva che l'oggetto dà, o su uno status messo su una copia. In più, su uno status che l'oggetto dà a chi lo ha: una
  maledizione può essere anche il legame.
- **Conta la condizione della concessione** (posseduto, indossato, aperto per studiarlo; il grado di chi lo ha), e solo se è vincolata: il legame parla di chi ha l'oggetto, non dell'oggetto.
- **Lo legge solo `app/al_posto.py`** (`legate`). `prendi` non fa mai uscire quelle copie, quindi vale da sé per offerte, scambi, pagamenti, scadenze e materiali; `si_separa` lo chiede per
  «Passa», «Butta» e per cominciare a smontare. Se ci sono altre copie libere, escono quelle.
- **Non ferma** il Master che sposta o toglie a mano, il bottino, l'uso che consuma, l'oggetto che si rompe, l'annullamento di uno scambio. Toglierselo di dosso si può.
- **Il giocatore non lo vede scritto dai pulsanti**: lo scopre provando, e il messaggio non dice quale status è (D354).
- **Da confermare**: «cedere» comprende anche buttarlo, smontarlo e usarlo come materiale, altrimenti il legame si scioglierebbe così. L'alternativa è fermare solo ciò che va a un altro. Costo del
  cambio: tre controlli da togliere.
- *Test.* `tests/test_d722_lega_chi_lo_ha.py`.

---

## D723-T — Gli influssi

Realizza **D723**, con D650, D698, D704. Revisione 0182.

- **Quattro colonne su `abilita`**, valide solo con `dona_id`: `dono_possibilita` (0–100, vuota = arriva), `dono_volte` (sull'abilità di «Vale usando», obbligatoria), `dono_statistica_id` con `dono_minimo`. Basta una delle quattro e il dono è un influsso: `maestria.doni` lo salta, lo tira `app/influssi.py`.
- **`lavoro_influsso`** tiene i tiri di un lavoro: la passiva, ciò che dà, chi lavorava, possibilità, tiro, e se vale. Si scrive finendo il lavoro, si cancella rimandandolo al banco. Ci sono solo gli influssi di cui qualcuno aveva le condizioni.
- **Chi lo porta**: le abilità di chi ha fatto i pezzi, nel momento in cui il lavoro finisce, e quelle del luogo del lavoro, che si leggono senza riceverle (D704). La stessa passiva portata da due persone si tira una volta.
- **Gli usi**: lo storico `uso_abilita` dall'ora vera in cui il lavoro si apre (`lavoro.created_at`, che ora si scrive), più i passaggi al banco. Un incantesimo improvvisato non conta: non è un'abilità del catalogo.
- **`concludi` accetta `influssi`**, gli id delle passive che valgono; assente = quelli riusciti.
- **Il segreto**: `influssi.maschera` toglie quelle passive dalla scheda che legge il giocatore, dalla scelta della classe, dagli allegati del diario e dai vocabolari della proposta d'incanto; la consegna non scrive note; le scelte di una proposta non le elencano. Una passiva che è un influsso è nascosta per intero, anche se fa altro; ma ciò che fa in uno scontro si vede lì.
- *Test.* `tests/test_d723_influssi.py`, `frontend/tests/abilita.test.ts`.
## D724-T — I materiali che reagiscono

> **Confermato dall'autore il 28/12**: con la ricetta il «solo se» sul grado guarda il grado che la ricetta chiede («Sì, la ricetta»).

Realizza **D724**, con D299, D691-T, D705-T e D716-T. Revisione 0183.

- **`materiale_riga`** ha tre colonne in più: `con_materiale_id`, `abilita_minimo` (il «solo se») e `abilita_id`, obbligatoria con la cosa nuova `effetto`, il cui valore è il grado. Le righe hanno un id che resta quando il Master le corregge.
- **Le condizioni si leggono pezzo per pezzo** (`materiali.usati`): i materiali della base fanno gruppo fra loro. Il grado è quello di chi ha fatto quel pezzo; con la ricetta è quello che la ricetta chiede, così ogni copia resta uguale (D688-T). L'alternativa scartata è il grado di chi preme il bottone: due copie della stessa ricetta potrebbero essere diverse.
- **Che cosa si sa**: `conoscenza` dice che si conosce un materiale e basta per le righe semplici; `conoscenza_riga` elenca quelle con un «solo se» e gli effetti che si conoscono. Un effetto non si impara riuscendo: lo dice il Master, o chi lo vende.
- **`opera_passa`** tiene gli effetti di un'opera, uno per abilità, al grado più alto. Il motore li esegue dopo l'uso, solo quando si applica davvero (`engine.passa_effetti`): non compaiono nella stima, nei passi né nei tiri; nel registro la riga è per il Master.
- **Su chi**: chi l'uso ha raggiunto; se colpisce altri e fa qualcosa anche a chi agisce, valgono gli altri. Un oggetto che non si usa non passa niente.
- **`possedimento_mercato`** ha la forma di `regno_mercato`. Vale il luogo più vicino con una riga in quel verso, salendo per i contenitori finché non cambia regno; poi il regno.
- **`offerta_dono.sapere`** distingue il sapere dalla cosa: `voce_id` è il materiale. Alla consegna passa ciò che chi offre legge in quel momento.
- *Test.* `tests/test_d724_materiali.py`, `frontend/tests/lavoro.test.ts`.

---

## D725-T — La portata si confronta con la posizione

Realizza **D725**, con D224 e D227. Nessuna revisione.

- **`engine.fuori_portata`** confronta la portata del bersaglio (`mech.Bersaglio.portata`) con la posizione dei due. `bersagli_possibili` non cambia: nessuno esce dai bersagli.
- **Il client lo riceve** con l'abilità (`CombatAbility.fuori_portata`, dal primo effetto, come `bersagli`) e con i bersagli di un improvvisato (`BattleTargets.fuori_portata`). Non lo ricalcola.
- **Il registro** ha una riga per coppia e per azione, anche con più effetti, e anche se il colpo manca.
- *Test.* `tests/test_d725_portata.py`.

---

## D726-T — La partenza di un server vero, sul PC del Master

Realizza **D726**, con D59, D529 e D539. Nessuna revisione. L'autore (29/12) ha scelto dove metterlo: «Il mio PC con un tunnel».

- **`seed.partenza`** scrive, in produzione, ciò che manca: catalogo, mondo, campagna. Prima un server nuovo aveva solo il catalogo: «Nuova sessione» rispondeva 404 e l'orologio restava a zero.
- **I valori sono dati**: la sezione `campagna` di `app/seme/mondo.json` (nome, mondo, sessione, ora). I dati di esempio restano al giorno 100 (`tempo.ORA_DI_PARTENZA`).
- **`PATCH /api/table/campagna` accetta anche `nome`**; un campo assente resta com'è. In Amministrazione, riquadro «Campagna».
- **`avvio/avvia.ps1`** copia il database, compila l'interfaccia e avvia il server in produzione, solo su `127.0.0.1`. I dati stanno fuori dalla cartella del programma. **`scripts/copia_db.py`** fa la copia e la ricontrolla.
- *Come è fatto.* Scelte tecniche 6148–6153. *Test.* `tests/test_d726_partenza.py`.

---

## D727 — Il programma si installa sul telefono dal browser

L'autore (29/12), fra app dal browser, APK e app negli store: «Prepara la PWA». Nessuna revisione, nessuna rotta nuova.

- **È la stessa interfaccia**, servita dallo stesso server: si aggiorna con lui, e una versione vale per Android e iPhone. Serve HTTPS, che dà il tunnel (D726-T).
- **`frontend/public/`** contiene la descrizione dell'app (`manifest.webmanifest`), le icone, `sw.js` e `offline.html`. `lib/installabile.ts` registra `sw.js` solo nella versione compilata.
- **Senza server non si gioca**: `sw.js` mostra una schermata che lo dice, e non conserva né schede né risposte delle API.
- **Fuori da qui**: le app negli store e le notifiche.
- *Come è fatto.* Scelte tecniche 6154–6156. *Test.* `frontend/tests/installabile.test.ts`, `tests/test_production.py`.

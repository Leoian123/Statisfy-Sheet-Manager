# Migrazione a entità: analisi del problema

Branch `migrazione/entita`, partito da `main` al commit 248b04b (24/11/2026).
Questo documento descrive **com'è fatto oggi** il modello dei dati e **perché non regge**. Non contiene ancora il nuovo schema: quello si decide dopo, partendo dalle domande in fondo.

---

## 1. Il problema in una frase

Nel codice le entità del gioco (incantesimi, abilità, classi, razze, regni, status, titoli, oggetti, sfere, dèi…) **non sono oggetti con un'identità**. Sono stringhe. Più precisamente:

1. **I cataloghi stanno nel codice Python** (`rules.py`, `status_catalog.py`, `mech_templates.py`), non nel database. Non hanno id oppure hanno id che nessuno usa.
2. **Ogni personaggio ha una copia** di ciò che possiede (incantesimo, titolo, abilità, oggetto), dentro colonne JSON di `Character`, **senza un riferimento all'originale**.
3. **I riferimenti fra entità passano dal nome**, confrontato in minuscolo (le abilità) o esatto (gli status), a volte con un pezzo di stringa (`"chieric" in classe`).
4. **Dove ci sono id, non ci sono vincoli**: nessuna foreign key reale e nessuna `PRAGMA foreign_keys`. Ci sono chiavi polimorfiche in stringa (`"pg:3"`, `"png:4"`, `"per:1"`, `"creatura:7:0"`).

Le conseguenze sono queste. Rinominare qualcosa rompe in silenzio tutto ciò che lo nomina. Due cose con lo stesso nome si confondono. Modificare una definizione non arriva alle copie. Il motore non può sapere se due "Scudo" sono lo stesso incantesimo.

L'unica entità di gioco fatta bene è **l'oggetto d'inventario**, che ha un id stabile `it-xxxxxxxxxx`. Anche lì, però, il diario allega per nome, il PATCH completo del Master può rigenerare l'id e l'import Excel lo cancella.

---

## 2. Prove nei dati reali (`backend/statisfy.db`)

Non sono rischi teorici: sono già successi.

| Cosa | Dove | Effetto |
|---|---|---|
| L'incantesimo è stato rinominato "Dardo Arcano", ma le sue evoluzioni puntano ancora a "Dardo Magico X / XX / XXX" | Eric, `active_skills[].evoluzioni[].passiva` | Il legame fra incantesimo e passive è rotto |
| Eric ha "Dardo Magico IV" con `ciclo: 4`, mentre "Dardo Arcano" ha `cicli: 3` | Eric | Contatore e passive non coincidono |
| Le 10 sfere di Eric hanno `type: "Sfera della magia"`, ma `sphere_grade` cerca `"knowledge"` nel tipo | `rules.py:1228` | Per il motore Eric ha **grado 0 in tutte le sfere** |
| Nomi di sfera fuori catalogo: "Acqua" (non "Aqua"), "Acqua: Flusso", "Gravità"; "Mens — Sesto Senso" mette la sfera dentro il nome | Eric, Corax | Nessun confronto per chiave è possibile |
| Lo stesso titolo è scritto in modi diversi su PG diversi: "Amici dei Draghi" / "Amico dei Draghi", "Mano destra e Mano sinistra del dottore" / "Mano DX e Mano Sx del Doc", "Portatori" / "Portatore di Calamità" (con bonus su statistiche diverse) | Eric, Corax, seed | Un titolo condiviso è diventato N titoli scollegati |
| Classi "Faro della Civiltà", "Domatore", "Monaco" | `Character.classe` | Non esistono in `rules.CLASSES` |
| "Dardo Magico" (Lock) e "Dardo Arcano" (Eric) | `active_skills` | Probabilmente lo stesso incantesimo, oggi indistinguibile |
| "Ispeziona" è sia skill che talento (Kelvin); "Underdog" è sia titolo che talento (Corax) | — | Il nome non identifica il tipo |
| Razza "Umana", "Umano", "Dragonborn" contro i preset `umano` e `dragonide`; regni salvati per nome ("Valeria") anche se `KINGDOMS` ha un id | PG, PNG | Tre vocabolari per la stessa cosa |
| PNG 1-3 hanno razza "Umana" e luogo in testo libero; il PNG 4 ha `umano` e `valeria/alba-chiara` | `npcs` | Due formati nella stessa colonna |

---

## 3. Inventario per macro area

Legenda della colonna **Id**: ✅ id stabile e usato · ⚠️ esiste un id ma i riferimenti usano il nome · ❌ nessun id.

### 3.1 Scheda e regole

| Entità | Definizione oggi | Id | Istanze | Riferimenti per nome / stringa |
|---|---|---|---|---|
| Statistica | `BASE_STATS`, `STAT_NAMES` (`rules.py:11`); `FORGE_STATS` conosce solo FIN e AUT | ⚠️ `code`, modificabile dal Master | `Character.stats[]` | bonus dei titoli, statistiche e requisiti degli oggetti, formule derivate (`t["VIT"]`), regex `STR\|DEX\|…\|KI`, `char_fede` (codice FED/FEDE **oppure nome "fede"**) |
| Statistica derivata | `rules.DERIVED` (lambda Python), con fonti "Excel (Dante)" ed "Excel (Corax)" | ⚠️ `key` | calcolata; `item_bonus`, `equip` | chiave `difesaMagica` negli oggetti contro `difesaMag` nelle derivate |
| Classe | `rules.CLASSES` + voci "classe" della Forgia | ⚠️ `id` esiste, ma il PG salva il **nome** | `Character.classe` (stringa) | `"chieric" in classe`, `"mago" in classe`; abilità e equipaggiamento iniziali **copiati** nel PG |
| Razza | `RACE_TEMPLATES` (plurali), `RACES_KNOWN` (singolari, con varianti di genere), preset YAML dei PNG | ❌ | `profile.razza` (testo libero) | tre vocabolari diversi |
| Regno | `rules.KINGDOMS` (4) e `regni.yaml` (9) | ⚠️ | `Character.regno` = **nome** | Forgia e editor usano il nome; `RACE_TEMPLATES.origin` mescola regni e regioni |
| Valuta | colonne `corone`, `scellini` **e** oggetti "Corone d'Oro" e "Scellini" | ❌ | due fonti di verità | l'import Excel copia la quantità cercando il nome dell'oggetto |
| Sfera / elemento | `rules.SPHERES` (chiave latina) | ⚠️ | il grado è una **skill che si chiama come la sfera**; gli incantesimi hanno `spheres: ["Vis"]` | `sphere_grade` richiede il nome uguale alla chiave e il tipo con "knowledge"; i tipi di danno sono copiati in 3 punti e non coincidono |
| Skill (passiva, di sfera) | nessun catalogo; `SKILL_TYPES` è un elenco di stringhe, con circa 30 varianti nei dati | ❌ | `Character.skills[]` | evoluzioni (`origine`, `type: "Evoluzione · <nome>"`), ticket `meta.skill`, modificatori dei tiri, allegati del diario |
| Abilità attiva / incantesimo / miracolo | `CLASSES[].skill` (solo un nome), voci della Forgia | ❌ | `Character.active_skills[]`, **copia per PG** | `evoluzioni[].passiva`, `god` (nome del dio), `combat.cooldowns[].name`, modificatori dei tiri |
| Talento | nessun catalogo | ❌ | `Character.talents[]` | `/re dei giochi/i` attiva il bonus Fortuna (`attach.ts:34`) |
| Titolo | voci della Forgia (1 sola); nessun catalogo | ❌ | `Character.titles[]`, **copia per PG** | `assign_title(replace=<nome>)`; il bonus è **duplicato** in `stats[].titoli` e si aggiorna a mano |
| Oggetto | nessun catalogo (solo l'equipaggiamento iniziale delle classi) | ✅ `it-…` per istanza | `Character.inventory[]` | il diario allega per nome; il PATCH del Master e l'import Excel perdono l'id |
| Slot / tipo di equipaggiamento | `rules.SLOTS`, `EQUIP_TYPES` | ✅ chiave | `item.slot` | duplicati in `schemas.py`, `types.ts` e `sections.tsx` |
| Rarità | `RARITY_SCALE`, con chiave = **nome visualizzato** | ⚠️ | stringa su titoli, talenti, oggetti e quest | se non la trova ricade su "Comune" senza avvisare |
| Risorsa | `RESOURCE_KEYS` | ✅ chiave | `Character.resources` | KI esiste solo se c'è la statistica KI; FEDE è una statistica, non una risorsa; elenchi copiati in circa 12 punti |
| Dio | `rules.GODS` | ⚠️ `key` | `god` sul miracolo = **nome** | `char_favor(reputation, nome_dio)`; "Umbris" è un alias non gestito |
| Zona magica | `MAGIC_ZONES` | ✅ chiave | stringa | — |
| Gilda, reputazione, fazione | nessun catalogo | ❌ | `gilda{nome, ruolo}`, `reputation[]{scope, target}` | `"cosmic" in scope` (funziona per caso con "Cosmica"); `target` può essere un regno, una gilda, un PNG o un dio, sempre per nome |
| Quest | nessun catalogo | ❌ | `Character.quests[]` **e** `Campaign.open_quests[]` | `who: "Eric, Connor"`; la visibilità si decide **cercando il nome del PG dentro la stringa** (`journal.py:216`) |
| Famiglio, maledizione | nessun catalogo | ❌ | JSON per PG | specie e effetti in testo libero ("+20% FOR", con un codice che non esiste) |
| PvP | Literal in `schemas.py`, `types.ts`, `sections.tsx` | ✅ | stringa | 3 copie |

### 3.2 Abilità, meccaniche, combattimento, Forgia

| Entità | Definizione oggi | Id | Riferimenti per nome / stringa |
|---|---|---|---|
| Meccanica (`mech`) | Pydantic `Mech` (`mech.py:205`) | ❌ dentro ogni copia dell'abilità | `fusione[]`, `trigger.abilita`, `interazioni.dopo`, `rider.etichetta`, `status`, `costi.status`, `evoca.nome` |
| Status | `STATUS` (`status_catalog.py:46`), con chiave = **nome**; sono ammessi anche status liberi senza definizione | ❌ | il motore controlla i nomi (`"Invisibile"`, `"Salvavita"`, `"Legame"`, `"Spine"`, `"Rivelato"`, prefisso `"Forma: "`); `diventa: "Congelato"`; confronto **sensibile alle maiuscole**, mentre le abilità sono in minuscolo |
| Etichetta (`#Vis`) | stringhe libere; la Forgia aggiunge da sola sfera e dio | ❌ | rider e interazioni `#tag`, `dopo_abilita`: rinominare una sfera o un dio li spegne |
| Modello della Forgia | `TEMPLATES`, con id `c01…c74` | ⚠️ | l'id si perde: il modello viene copiato nella meccanica |
| Meccanica di classe | `CLASS_MECH`, chiave = **nome dell'abilità** in minuscolo | ❌ | rinomini "Dardo Magico" e l'abilità perde la meccanica |
| Attacco base | riconosciuto da `nome == "attacco"` (`engine.py:1435`) | ❌ | un'abilità del giocatore chiamata "Attacco" lo sostituisce |
| Stato dello scontro | `Scontro.state` | id di sessione (`p3`, `n0`, `e1`) | `cooldown`, `usi`, `cariche`, `contatori`, `ricarica_reale`, `mantenuti`, `storico`, `in_attesa`: tutti **indicizzati per nome dell'abilità**; le API ricevono `abilita` come nome |
| Abilità in combattimento | `abilities_of` (`scontri.py:154`) | ❌ | deduplica per nome **su quattro campi**: un omonimo viene scartato senza avviso |
| Creatura di un incontro | `ForgeEntry.data.creatures[]` | ❌ | `live.hp[]` è **per posizione**: riordinare le righe sposta i PV |
| Voce della Forgia | `ForgeEntry` | ✅ id | `assigned_to` senza FK e solo il primo assegnatario; `abLib`/`class.skill` puntano alla skill di libreria **per nome** |
| Richiesta d'incantesimo | `Ticket` con `meta.draft` e poi `meta.entry_id` | ✅ id del ticket | il controllo dei doppioni avviene per nome |
| Evoluzione | `Ticket.meta {skill: <nome>, ciclo}` | ✅ id del ticket | `complete()` ritrova la skill per nome: se è stata rinominata fallisce |

**Copie e definizioni.** Incantesimi, miracoli e skill della Forgia vengono **copiati** sul PG (`forge.py:271`, `815`, `924`). La copia non sa da quale voce viene. Se la voce cambia, le copie restano com'erano; se la voce viene cancellata, le copie restano lo stesso. Se due PG ricevono la stessa voce, ottengono due copie indipendenti che possono divergere.

**Scontro.** All'avvio lo scontro fa una copia profonda di PG e abilità. Durante lo scontro sincronizza solo PV, MP, SP, KI e le ricariche reali. Se il Master modifica un'abilità a scontro in corso, lo scontro non lo vede.

### 3.3 Mondo, PNG, legami, infrastruttura

| Entità | Id | Problema |
|---|---|---|
| PNG | ✅ intero, **più un secondo id** slug in `scheda.id` | `race`, `place` e `role` sono stringhe: a volte id di preset, a volte testo libero |
| Preset PNG (razza, ruolo, età, luogo) | ✅ nome del file YAML | non coincidono con i vocabolari di `rules.py` |
| Livello di fiducia | ❌ si salva l'etichetta | "Neutrale" ha un altro significato in `FAVOR_SCALE` |
| Legame | ✅ | `da`/`a` sono chiavi polimorfiche in stringa (`pg:3`, `png:4`, `per:1`) |
| Tipo di legame | ✅ chiave (le etichette si possono rinominare senza danni) | **è il modello giusto**, da prendere come riferimento |
| Allegato del diario | ❌ `ref` = nome (per i tiri e i PNG è un id) | istantanea voluta, ma senza un collegamento |
| Modificatore di un tiro | ❌ per nome | "Ripeti ultimo" non trova più la skill rinominata |
| Ticket, richiesta di tiro, ForgeEntry, MappaPersona… | ✅ intero | **nessuna FK**: 20 colonne di id senza vincolo (elenco in appendice) |
| Ruolo dell'utente | ⚠️ stringa `"master"`/`"player"` | `== "master"` compare 52 volte nei router e circa 25 nel frontend |

**Cancellazioni.** Quando si cancella un PG, la pulizia è scritta a mano (`characters.py:213`). Restano però riferimenti appesi: i nomi in `open_quests[].who`, gli `alleanze` degli altri PG, i combattenti `pg:N` nello scontro, le disposizioni della mappa degli altri utenti e le coppie di evoluzione. Per i PNG non esiste una rotta di cancellazione.

---

## 4. Vincoli tecnici della migrazione

- **SQLite, senza Alembic.** Lo schema cambia solo con:
  - `ensure_columns`, che aggiunge colonne ma non sa rinominarle, cambiarne il tipo né aggiungere vincoli;
  - `create_all`, che crea le tabelle mancanti.
- **Aggiungere FK a tabelle esistenti** in SQLite richiede di ricostruirle copiandole. Perché i vincoli valgano davvero serve `PRAGMA foreign_keys=ON` su ogni connessione.
- **Esiste già una migrazione dei dati**: `seed.migrate()`. È idempotente e testata, e assegna già gli id agli oggetti. Il riempimento degli id può partire da lì.
- **`test_security.py:332` vieta SQL grezzo** fuori dal DDL di `db.py`. Le migrazioni devono rispettarlo, oppure il test va esteso con criterio.
- **Gli stati degli scontri e la loro cronologia** contengono copie complete di meccaniche e nomi: vanno migrati anche quelli, oppure chiusi prima.
- **L'import Excel sostituisce liste intere** e cancella `evoluzioni`, `mech`, id e slot. Dovrà importare *istanze collegate a definizioni*, non liste piatte.
- **Duplicati fuori dal backend:**
  - `frontend/src/api/mock.ts` (996 righe), con regole e seed copiati;
  - `mockup/*.js`;
  - i cataloghi copiati in decine di componenti React.
- **I test dipendono dal seed** (Eric, Corax, `giocatore1`…) e dai file `.xlsx` reali.

---

## 5. Principi per il modello di destinazione (da validare)

1. **Definizione e istanza sono separate.**
   - La **definizione** (un incantesimo, un titolo, una classe, uno status, un oggetto) è un oggetto del catalogo con un id.
   - L'**istanza** è ciò che un PG possiede: punta alla definizione e tiene solo i dati suoi (grado, percentuale, cicli, quantità, slot, nome personalizzato se serve).
2. **I riferimenti si fanno solo per id, e sono tipizzati.**
   - Fusione, trigger, interazioni, condizioni sugli status, costi in stack, bonus dei titoli, dio del miracolo, regno, razza, classe, sfera, rarità: tutti puntano a un id.
   - Il nome serve solo a mostrare la cosa.
   - Le etichette (`#Vis`) diventano un'entità a sé, oppure si collegano alla sfera e al dio da cui nascono.
3. **I cataloghi stanno nel database e il Master li può modificare.**
   - La Forgia diventa l'editor del catalogo, non un generatore di copie.
   - Le regole di base (statistiche, sfere, status base, risorse, rarità, slot) vengono caricate come dati iniziali, non come costanti sparse nel codice.
4. **Il comportamento lo decidono i flag, non i nomi.**
   - Esempi: `caster: divino`, `risorsa: KI`, `non_bersagliabile`, `attacco_base`, `roll_bonus`.
   - Nessun `if nome == …` nel motore.
5. **Le chiavi polimorfiche diventano riferimenti espliciti.** Al posto di `"pg:3"` si usano `{tipo, id}` oppure colonne separate, con integrità garantita.
6. **Gli snapshot restano istantanee volute, ma con un collegamento.** Diario, tiri e storico dello scontro conservano il testo di allora **più l'id**, così si può tornare all'originale.
7. **Una sola fonte per catalogo.** Il frontend legge i cataloghi dalle API; mock e mockup vengono generati dal backend oppure eliminati.

---

## 6. Decisioni aperte (servono prima di disegnare lo schema)

1. **Incantesimi condivisi o personali?** Se il Master modifica "Dardo Arcano" nel catalogo, la modifica deve arrivare a tutti i PG che lo conoscono? Oppure ogni PG ha la sua versione che può evolvere per conto suo (copia-su-scrittura con un collegamento all'origine)?
2. **Evoluzioni.** Una passiva nata da un'evoluzione è una nuova definizione nel catalogo, oppure un'istanza figlia dell'incantesimo del PG?
3. **Sfere.** Il grado in una sfera resta una "skill" oppure diventa un attributo del PG per ciascuna sfera del catalogo?
4. **Titoli condivisi.** "Amici dei Draghi" e "Amico dei Draghi" vanno uniti in una sola definizione? Chi decide le fusioni dei duplicati esistenti, tu o io con una tua revisione?
5. **Classi e razze fuori catalogo** ("Faro della Civiltà", "Domatore", "Monaco"): diventano voci ufficiali del catalogo?
6. **Status liberi.** Restano permessi, quindi creati al volo come definizioni nuove, oppure ogni status deve stare nel catalogo?
7. **Database.** Restiamo su SQLite aggiungendo un sistema di migrazioni vero (Alembic), oppure è il momento di passare a Postgres?
8. **Scontri in corso.** Si possono chiudere tutti prima della migrazione, oppure vanno convertiti?
9. **Excel.** L'import resta una funzione da mantenere, oppure diventa un'importazione una tantum?
10. **Ordine.** Facciamo un unico rilascio grosso sul branch, oppure procediamo per entità (prima incantesimi e status, poi titoli e oggetti, poi il mondo), con un merge per ciascuna?

---

## Appendice: colonne di id senza vincolo

- `Roll.char_id`, `Roll.author_id`, `Roll.request_id`
- `RollRequest.char_id`, `RollRequest.roll_id`
- `JournalEntry.author_id`, `JournalEntry.char_id`
- `Ticket.author_id`, `char_id`, `issue_id`, `recipient_id`
- `Legame.char_id`, `autore_id`, `visibile_a[]`
- `SegretoLegame.legame_id`, `rivelato_a[]`
- `MappaPersona.char_id`, `npc_id`
- `MappaDisposizione.user_id`
- `ForgeEntry.assigned_to`, `npc_id`
- `Scontro.encounter_id`

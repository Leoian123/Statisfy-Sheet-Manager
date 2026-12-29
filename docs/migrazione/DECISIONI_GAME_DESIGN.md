# Decisioni di game design

Che cos'è il gioco: quali pezzi esistono e che cosa fanno, chi decide, che cosa succede al tavolo. **Le decide solo
l'autore.** Qui non si scrive come il programma le realizza: quello sta in [DECISIONI_TECNICHE.md](DECISIONI_TECNICHE.md),
dove ogni decisione tecnica cita quelle di game design da cui viene.

- Numerazione unica con le decisioni tecniche: una decisione nuova prende il numero successivo comune ai due file
  (l'indice è [DECISIONI.md](DECISIONI.md)). I rimandi «superata da Dn» valgono anche fra i due file.
- Riordino del 10/12/2026: le decisioni sono state divise senza cambiare il testo. Dove una decisione mescolava le due
  cose, la parte di game design resta qui con il suo numero e la parte tecnica è **Dn-T** (o di processo, **Dn-P**),
  come dice la riga «Divisa nel riordino» sotto il titolo.

## Introduzione originale (24/11/2026)

Le decisioni sono del Master/autore del progetto (24/11/2026) e rispondono alle domande di [ANALISI.md](archivio/ANALISI.md) §6. Sono vincolanti per lo schema e per il codice.
**Regola generale: nessun codice finché lo schema delle tabelle e l'elenco delle domande aperte non sono stati approvati.**

---

## D1 — Incantesimi, miracoli e skill: tre livelli

> Divisa nel riordino del 10/12/2026: **D1-T** in [DECISIONI_TECNICHE.md](DECISIONI_TECNICHE.md).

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

---

## D2 — Cicli, passive ed evoluzioni

> Divisa nel riordino del 10/12/2026: **D2-T** in [DECISIONI_TECNICHE.md](DECISIONI_TECNICHE.md).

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

---

## D3 — Sfere della magia

> Divisa nel riordino del 10/12/2026: **D3-T** in [DECISIONI_TECNICHE.md](DECISIONI_TECNICHE.md).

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

  - `grado_richiesto` è nullable e oggi resta sempre NULL. NULL significa "non stimato", non "zero": nessun controllo.
- **Regole:**
  - Il motore usa la relazione solo per l'appartenenza: etichette, tipi di danno, ricerche per sfera e per intersezione di sfere.
  - Le etichette e i tipi di danno di un incantesimo **si derivano dalle sue sfere**, non si scrivono a mano.
  - "Questo PG può comprendere questo incantesimo?" passa da un'unica funzione. Oggi restituisce sempre vero quando il grado è NULL.
  - Gli incantesimi sono definizioni di catalogo: il motore verifica i requisiti, non compone mai effetti a partire dalle sfere.
- **Test:** dopo la migrazione Eric non deve più risultare a grado 0 nelle sue sfere.

**Aperto:** se una skill ha rami evoluti, qual è il grado del PG? → vedi domanda aperta A1.

---

## D4 — Status

> Divisa nel riordino del 10/12/2026: **D4-T** in [DECISIONI_TECNICHE.md](DECISIONI_TECNICHE.md).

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


Lo status **non** è l'etichetta `#Vis`: le etichette derivano dalle sfere, gli status sono condizioni su un portatore.

---

## D6 — Classi, razze e ogni contenuto del mondo: catalogo aperto

> Divisa nel riordino del 10/12/2026: **D6-T** in [DECISIONI_TECNICHE.md](DECISIONI_TECNICHE.md).

> **Precisata da D538.** Un giocatore non sceglie né propone una razza: si nasce umani e la razza si cambia in gioco.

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

- Il comportamento viene da flag facoltativi sulla definizione, mai da controlli come `"chieric" in classe`.
- Restano chiusi solo i vocabolari da cui dipende il motore: risorse, slot e le quattro statistiche di sistema.

**Statistiche**
- **Quattro chiuse**: STR, DEX, VIT, INT.
  - Sono marcate `di_sistema`: esistono su ogni PG, non si possono eliminare e il codice non è modificabile.
  - Sono le uniche a cui il motore può riferirsi direttamente.
- **Tutte le altre sono emergenti**: catalogo aperto, id e nome bastano.
  - Un PG ha solo quelle che gli sono state assegnate: l'assenza è normale.
  - Nome e codice sono modificabili.
- **Formule derivate**
  - Restano funzioni Python e possono leggere direttamente solo le quattro chiuse.
  - Una statistica emergente si cerca per id o per flag con un'unica funzione, che restituisce "assente" quando il PG non ce l'ha. La formula gestisce l'assenza senza errori.
- **Riferimenti**: bonus dei titoli, requisiti e bonus degli oggetti, effetti di status e famigli puntano alla statistica per id.

---

## D8 — Grado X che chiude un ciclo

**Per definizione.** Ogni definizione di catalogo ha il suo X, con un valore predefinito.

---

## D9 — Statistiche emergenti, risorse, Fede, modificatori e titoli

> Divisa nel riordino del 10/12/2026: **D9-T** in [DECISIONI_TECNICHE.md](DECISIONI_TECNICHE.md).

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

---

## D10 — Grado con rami evoluti (risposta ad A1)

> Divisa nel riordino del 10/12/2026: **D10-T** in [DECISIONI_TECNICHE.md](DECISIONI_TECNICHE.md).
> **Precisata da D582.** Le condizioni di un viaggio nel tempo si scrivono quando nasce, e il Master non le cambia dopo.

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

---

## D11 — X predefinito (risposta ad A2)

X è il numero romano: **10**.

---

## D12 — Combinazioni fra status (risposta ad A3)

**Le combinazioni sono proposte, gestite dal sistema delle richieste. Il sistema le riconosce e le suggerisce; non le applica mai da solo.**

- **Regole**: dati di catalogo creati dal Master, `(status_a_id, status_b_id, risultato_id)`. L'ordine non conta; il risultato è uno status del catalogo. Una regola vale anche per i derivati (stessa funzione che risale i `parent_id`). L'elenco parte vuoto.
- **Flusso**:
  - quando a un portatore si applica uno status che con uno già presente corrisponde a una regola, si crea una richiesta `combinazione_status`, chiunque abbia applicato lo status;
  - lo status si applica subito: la trasformazione è un passo successivo e non blocca mai lo scontro;
  - il Master vede la proposta ("Bagnato + Gelo → Congelato"); se le combinazioni possibili sono più di una, le vede tutte e ne sceglie al massimo una;
  - accettare esegue la trasformazione con le operazioni di base (rimuovi i due, applica il risultato); rifiutare chiude la richiesta e non succede altro.
- **Cosa non cambia**: il Master può sempre ottenere lo stesso effetto a mano; le abilità che consumano uno status restano costi della `Mech`; la soglia sullo stesso status (3 Gelo → Congelato) resta automatica. Nessun campo nuovo su definizione o istanza dello status, solo la tabella delle regole.

---

## D13 — Principio: proposta e decisione

> Divisa nel riordino del 10/12/2026: **D13-T** in [DECISIONI_TECNICHE.md](DECISIONI_TECNICHE.md).

**Oggi lo strumento è un assistente da tavolo: propone, e decide il Master. In futuro il decisore potrebbe essere un modello, un programma separato con le sue rotte. Il cambio non deve richiedere di riscrivere nulla.**

- **Il sistema delle richieste (`Ticket`) è il canale unico** per tutto ciò che attende una decisione: combinazioni fra status, passive ed evoluzioni di fine ciclo, voci di catalogo proposte dai giocatori. Niente meccanismi paralleli. È l'interfaccia stabile fra il gioco e chi decide.
- **Ogni richiesta garantisce**:
  - un tipo esplicito da un elenco chiuso (`combinazione_status`, `evoluzione`, `passiva`, `voce_catalogo`, `miracolo` (D16), `class_up` (D18)…). Con D32 `passiva` coincide con `specializzazione`;
  - tutto il contesto per decidere senza guardare lo schermo: chi, cosa, su quale portatore, quali alternative;
  - uno stato (in attesa, accettata, rifiutata) e un esito strutturato: la decisione e chi l'ha presa. Il decisore può anche **accettare modificata** la proposta (D16);
  - risolvere la richiesta è l'unica via per applicarne l'effetto.
- **Vincoli**: una richiesta non blocca mai il gioco; nessuna logica di conferma nei componenti del frontend (la finestra del Master è un client di queste rotte); nessuna autenticazione, rotta o integrazione per un modello ora: basta il contratto.

---

## D15 — Tempo e rigenerazione (risposta ad A5)

> Divisa nel riordino del 10/12/2026: **D15-T** in [DECISIONI_TECNICHE.md](DECISIONI_TECNICHE.md).

**Il tempo è una grandezza del sistema, misurata in secondi. Esiste una sola operazione che lo fa avanzare, e tutto ciò che dipende dal tempo reagisce a quella.**

- **Operazione unica**: `avanza_tempo(personaggi, durata, contesto)`.
  - `durata` è in secondi.
  - `contesto` dice cosa fanno i personaggi in quel tempo (combattimento, riposo, studio, meditazione, caccia…).
  - Si applica a un insieme di personaggi, non al mondo: due personaggi possono passare lo stesso tempo in contesti diversi.
  - È l'unico punto del sistema in cui il tempo passa.
- **Chi la chiama**:
  - il motore di combattimento, a fine turno: 6 secondi, contesto `combattimento`. La durata del turno è una costante definita in un solo punto;
  - il Master fuori dal combattimento, scegliendo personaggi, durata e contesto.
- **Contesti**: voci di dati che il Master può creare. Il motore non ne tratta nessuno in modo speciale: `combattimento` è solo il contesto che passa quando chiama l'operazione.
- **Rigenerazione**:
  - sta nella definizione della risorsa, una regola per contesto: `{contesto, formula, ogni: secondi}`;
  - seed di KI: `VIT / 30` ogni 6 s in `combattimento`; `VIT / 15` ogni 60 s in `fuori`; `VIT / 5` ogni 60 s in `meditazione`;
  - senza una regola per il contesto in corso la risorsa non si rigenera;
  - la rigenerazione non supera mai il massimo.
- **Durate**:
  - ogni durata si salva in secondi; in combattimento si mostra in turni (secondi / 6);
  - **sostituisce D4**: uno status a tempo scala ogni volta che per il suo portatore passa del tempo, in qualsiasi contesto. "Perenne" resta com'era.

---

## D16 — Miracoli e Fede (risposta ad A6)

> Divisa nel riordino del 10/12/2026: **D16-T** in [DECISIONI_TECNICHE.md](DECISIONI_TECNICHE.md).

> **Completata da D137.** Il dio è una fonte: concede a chi gli è devoto.

**Un miracolo è strutturalmente un incantesimo, con due differenze: lo concede il dio, e la sua potenza dipende dalla Fede di chi lo invoca. La Fede non è un costo e non è un requisito.**

- **Uguale agli incantesimi**: definizione di catalogo, istanza del personaggio, cicli fino a X, passive definite dal Master, stessa `Mech`. La definizione punta al dio per id.
- **Differenza 1: chi lo concede.**
  - Una definizione di miracolo o una sua variante entra nel catalogo solo per decisione del Master.
  - I giocatori possono proporre un miracolo (preghiera, studio teologico, qualunque via il narrato permetta) con una richiesta di tipo `miracolo`. Il wizard della Forgia resta disponibile ai giocatori, ma produce una richiesta, non una definizione.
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
- **Cosa sparisce**: "FEDE 30" come costo nel modello della Forgia; FEDE da ogni elenco di risorse e costi. Il costo di un miracolo si imposta alla creazione (una risorsa qualsiasi o nessuna); il modello predefinito non ha costo. Si aggiunge `miracolo` ai tipi di richiesta.
- **Favore del dio**: contesto facoltativo che il decisore considera, **non entra nella formula**. Il dio si raggiunge per id.

---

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

---

## D18 — Talenti, classi, concessioni e rarità (risposta ad A8)

> Divisa nel riordino del 10/12/2026: **D18-T** in [DECISIONI_TECNICHE.md](DECISIONI_TECNICHE.md).
> **Precisata da D557 e D570.** Il talento di un livello lo sceglie il Master, della rarità che dice la scala.

**Un talento è un'entità di catalogo a sé (definizione più istanza). Ora si migra solo l'esistente e si prepara lo schema. Punti talento, mercato, evoluzione e class up sono sviluppo futuro: vanno previsti nel contratto, non implementati.**

- **Concessioni**: il meccanismo dei titoli che concedono abilità va costruito in modo generico. Una concessione è `{tipo di entità, id, parametri}` e distingue il tratto (vale finché si possiede la fonte) dalla dotazione (ricevuta una volta). I talenti useranno la stessa struttura: niente secondo meccanismo.
- **Rarità**: scala chiusa e ordinata a otto livelli (Comune, Non comune, Raro, Epico, Unico, Leggendario, Mitico, Divino), con chiave stabile distinta dal nome mostrato. Confronto con `RARITY_SCALE` → [SCHEMA.md](SCHEMA.md) §10.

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

---

## D20 — Rami condivisi (risposta ad A10)

Una sola definizione: "Spada: Iaido" è una voce di catalogo che deriva da Spada. Gli alberi restano personali tramite l'istanza, e le passive restano dell'istanza.

---

## D25 — Bonus fissi (risposta ad A15)

Terzo tipo di modificatore, **`somma`**. Ordine di calcolo, che completa D17: base → `imposta` → `+ somma` dei bonus fissi → `× (1 + Σ aumenta)`. Un solo meccanismo per titoli, oggetti, passive e status.

---

## D26 — Valori di seed (risposta ad A16) e regola per le domande

> Divisa nel riordino del 10/12/2026: **D26-P** in [DECISIONI_TECNICHE.md, «Processo»](DECISIONI_TECNICHE.md).

- La rigenerazione degli HP **non è una decisione di schema, è un dato di seed**: `VIT / 10` ogni 60 s, nel contesto in cui vale oggi. Il Master la corregge dall'editor.
- "Nessuna rigenerazione in combattimento o in meditazione" non si decide né si scrive: è l'assenza di una regola per quel contesto.
- I contesti sono voci di dati aperte, non un elenco chiuso. Ogni elenco fisso nello schema (enum, Literal, costanti) va segnalato.

---

## D27 — Potenza dei miracoli nella meccanica (risposta ad A17)

> Divisa nel riordino del 10/12/2026: **D27-T** in [DECISIONI_TECNICHE.md](DECISIONI_TECNICHE.md).

- Una coppia `a`, `b` per miracolo. Ogni effetto numerico può usare la base `potenza` con una percentuale; gli effetti che non la usano hanno un valore fisso.
- Nessun `moltMag` né altri moltiplicatori generici di chi lancia.
- Restano i modificatori di D17/D25: passive dell'istanza del miracolo, status e titoli possono agire sulla potenza con `imposta`, `somma` e `aumenta`.
- Il favore del dio esce dalla formula e non si calcola. Può essere espresso solo come modificatore `aumenta` sulla potenza, applicato dal decisore.
- I modificatori del bersaglio (resistenze, difese) si applicano come per ogni altro effetto.
- La base `potenza` è ammessa solo nei miracoli.

---

## D28 — Formule con il massimo di una risorsa (risposta ad A19)

Un termine di formula può riferirsi al massimo di una risorsa invece che a una statistica (MP = MP max × 15 / 100). La formula del massimo di una risorsa non può riferirsi al proprio massimo né creare riferimenti circolari fra risorse: questi casi si rifiutano con un errore chiaro.

---

## D29 — Chi rigenera (risposta ad A20)

Ogni portatore che possiede la risorsa: PG, PNG e creature. Cambia rispetto a oggi, dove MP e SP si rigenerano solo per i PG.

---

## D30 — Soglie sul grado delle sfere (risposta ad A21)

> **Precisata da D582.** Le condizioni di un viaggio nel tempo si scrivono quando nasce, e il Master non le cambia dopo.
> **Precisata da D649.** I requisiti di un oggetto fanno eccezione: vietano di equipaggiarlo.

- Si tolgono il blocco al Grado I e l'opzione "forza": si può possedere un incantesimo senza conoscerne la sfera.
- La Forgia mostra il grado e il confronto con il livello di lancio, solo come informazione.
- **L'overcast resta automatico.** Non è un permesso, è una conseguenza: non rientra in "nessuna soglia decide da sola".
  - Si calcola **al momento del lancio**, sul grado del nodo scelto come paradigma, non all'assegnazione.
  - Il Master può toglierlo o modificarlo a mano dopo il lancio.
- **Grado VII per gli incantesimi combinati (A23)**: non è più un requisito. Si può lanciare un incantesimo combinato anche sotto il Grado VII in una sfera: conta come overcast, come per ogni incantesimo.

---

## D32 — La passiva di fine ciclo è la specializzazione

Le particolarità sono due:
- **variante**: cambia come il personaggio usa la sua versione dell'abilità, prima della chiusura del ciclo (incantesimi: il giocatore con l'uso; miracoli: solo il Master; skill: nessuna);
- **specializzazione**: il bonus sempre attivo assegnato dal Master alla chiusura di un ciclo. È la "passiva" di D2.

Il ramo evoluto ("Spada: Iaido") non è una particolarità: è un nodo nuovo dell'albero.

---

## D33 — Le specializzazioni agiscono con i modificatori

Una specializzazione può agire su statistiche, derivate, risorse e potenza con le regole di D17 e D25, passando dalla stessa funzione unica di tutti gli altri modificatori. Fonte `passiva`.

---

## D34 — Nomi uguali fra tipi di abilità diversi

Un miracolo e un incantesimo con lo stesso nome devono poter coesistere. L'unicità del nome vale dentro lo stesso tipo di abilità. Il dio non conta: due miracoli di dei diversi non possono avere lo stesso nome.

---

## D37 — Statistica e risorsa KI vanno insieme

L'una senza l'altra non ha senso. Quando il Master assegna la statistica KI assegna anche la risorsa KI, e viceversa; togliendone una si toglie anche l'altra. Vale per ogni risorsa che segue una statistica.

---

## D38 — Rigenerazione esatta, arrotondata solo a schermo

- Si calcola sul tempo trascorso, non a scatti: il risultato non dipende da come il tempo viene diviso (60 minuti in una volta = un minuto per 60 volte).
- Il valore della risorsa si conserva esatto, con i decimali; si arrotonda solo nella visualizzazione.
- La stessa regola vale a fine turno negli scontri: un solo modo di calcolare.
- Test con VIT 4. Ogni numero che cambia rispetto a oggi va elencato in «Cosa cambia al tavolo».

---

## D39 — Il tempo consuma effetti e ricariche, e gli effetti agiscono

Quando il Master fa passare il tempo, ricariche e durate scalano e gli effetti per turno agiscono per il tempo trascorso (danni o cure a ogni turno), fino alla scadenza. Con D52 gli effetti della plancia diventano status.

---

## D40 — Sfere: niente analoga e opposta

Le colonne `analoga_id` e `opposta_id` di `sfera` si tolgono.

---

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

---

## D42 — «Bagnato» è uno status nuovo

Status negativo del catalogo, senza meccanica propria. È quello della regola d'esempio «Bagnato + Gelo → Congelato».

---

## D43 — Le cariche sono risorse emergenti, non status

> Divisa nel riordino del 10/12/2026: **D43-T** in [DECISIONI_TECNICHE.md](DECISIONI_TECNICHE.md).

- Un contatore che si accumula e si spende è una risorsa del catalogo, creata dal Master con il suo significato (es. «Furia»). Non esiste una risorsa generica «Carica».
- Il massimo è la formula della risorsa, anche un numero fisso. Si accumula con gli effetti che ripristinano una risorsa e si spende come costo, sempre per id.
- Può non avere rigenerazione; una rigenerazione può essere negativa (cariche che si disperdono). Una risorsa non scende mai sotto zero.
- «Carica» non entra nel catalogo degli status. Il modello 47 della Forgia («costo alternativo») diventa un costo in una risorsa scelta dal catalogo; i test che usano «Carica» si riscrivono su una risorsa di prova. `costi.status` resta per pagare consumando gli stack di uno status addosso.
- Azzerare le cariche a fine scontro o farle decadere sono regole costruite sulle operazioni di base, senza campi nuovi.

---

## D45 — Durata del risultato di una combinazione

La durata suggerita dello status risultante, altrimenti un turno; il Master la cambia accettando con modifiche.

---

## D46 — Una sola forma per volta

Una trasformazione toglie ogni status di categoria `forma`, comunque sia arrivato.

---

## D48 — Danno e cura a turno anche fuori dagli scontri

> **Estesa da D198.** Anche l'effetto a turno di una passiva agisce per il tempo trascorso.

Veleno, Bruciatura, Sanguinamento e Rigenerazione agiscono per il tempo trascorso, fino alla scadenza (3 turni rimasti = 3 scatti).

---

## D49 — Gli status di controllo restano dopo lo scontro

Stordito, Sonno, Congelato, Silenzio, Provocato… restano addosso; il Master fa passare il tempo o li toglie a mano.

*Precisata da D545* (vale per ogni status: la chiusura non consuma le durate).

---

## D50 — Morte e rinascita

- Alla morte il portatore perde gli status che ha addosso, tranne quelli con il flag `persiste_alla_morte` (maledizioni e simili), che lo decide chi definisce lo status. Il flag si eredita per derivazione. Vale per benefici e dannosi: lo Scudo sparisce come il Veleno.
- È una funzione costruita sulle operazioni di base (`rimuovi` per ogni status senza il flag). Il Master può sempre correggere a mano.
- «Nuovo scontro» non tocca gli status: vivono sul portatore e scadono con il tempo.
- **Penalità**: il malus «−10% a tutte le statistiche per 1 ora» e il bonus «+50% EXP per 30 minuti», oggi solo testo, diventano due status del catalogo applicati dopo la pulizia (non ai livelli protetti). Agiscono sui numeri quando arrivano i modificatori (passo 8).

---

## D51 — Legame e Provocato finiscono con lo scontro

Hanno senso solo fra i due combattenti che li hanno creati: alla chiusura dello scontro si tolgono.

---

## D52 — Un solo elenco di status

> Divisa nel riordino del 10/12/2026: **D52-T** in [DECISIONI_TECNICHE.md](DECISIONI_TECNICHE.md).

- Le abilità usate fuori dallo scontro applicano status sul portatore con la stessa operazione `applica` degli scontri. L'elenco separato degli «effetti» della plancia sparisce.
- Uno status applicato dalla plancia vale anche nello scontro successivo, se non è scaduto. Le durate sono in secondi; fuori dallo scontro scalano solo quando il Master fa avanzare il tempo.
- All'avvio di uno scontro il Master vede gli status già presenti sui partecipanti, con la durata residua. Solo informazione: nessuna rimozione automatica.
- «Aggiungi effetto» a mano diventa «Applica status»: si sceglie dal catalogo, con intensità e durata (un'emorragia diventa Sanguinamento con valore 3, un assorbimento diventa Scudo). Se manca, il Master lo crea nel catalogo.

---

## D53 — Status nascosti

Quando il Master applica uno status sceglie se il giocatore lo vede. Lo status agisce comunque.
- **Visione** (D354): è un caso del pezzo unico «chi ha visione su cosa, e perché».

---

## D54 — Le risorse si mostrano per difetto

Con i valori esatti (D38) una barra arrotonda verso il basso: 99,6 si mostra 99. Quello che si vede è sempre quello che si può spendere; il costo resta confrontato con il valore esatto.

---

## D55 — Chi tocca gli status

> Divisa nel riordino del 10/12/2026: **D55-T** in [DECISIONI_TECNICHE.md](DECISIONI_TECNICHE.md).

- `applica`, `rimuovi` e `modifica` usate a mano, senza un veicolo, sono **solo del Master**, per qualsiasi portatore. Il giocatore vede gli status del proprio PG ma dalla plancia non li aggiunge, non li toglie e non li cambia.
- Un giocatore agisce sugli status **solo attraverso le proprie abilità**: usando una skill o un incantesimo può applicarli al proprio PG o ad altri portatori (PG, PNG, creature), dentro e fuori dagli scontri. Fa solo ciò che la meccanica prevede: status, durata e status rimossi sono quelli scritti nella `Mech`, non scelti al momento.

---

## D56 — Il riposo del gruppo fa passare il tempo

1. Chiama `avanza_tempo` per i personaggi del gruppo, nel contesto `riposo`, per la durata del riposo: ne derivano senza altro codice la rigenerazione (con le regole di quel contesto, come dati) e lo scorrere delle durate degli status, che scadono se arrivano a zero.
2. Poi rimuove gli status la cui definizione ha il flag `rimosso_dal_riposo` (es. Fatica). Il flag si eredita per derivazione.
- Non toglie gli altri status: un PG avvelenato resta avvelenato, a meno che il Veleno non scada durante il riposo. Nessun elenco di status «curati dal riposo» nel codice: decide il flag.
- La durata del riposo la indica il Master; il valore proposto è un seed provvisorio. È una funzione costruita sul tempo e su `rimuovi`, nessun campo nuovo sulle istanze.

---

## D57 — Morire di nuovo con le penalità di morte addosso

Si sommano: due morti in un'ora danno −20%.

---

## D58 — Il bonus EXP della morte si rinnova

Lo «Slancio di rinascita» non si somma: chi muore di nuovo mentre ce l'ha addosso lo tiene una volta sola (+50%) e torna alla durata piena. Si sommano solo il malus (D57).

---

## D60 — Le categorie delle skill sono un elenco del catalogo

La categoria di una skill («Generale», «Lingua», «Craft»…) diventa un'entità del catalogo, con un elenco curato dal Master (i doppioni come «Combat» e «Marziale» si accorpano). Serve a raggruppare e filtrare; non ha effetti sulle regole.

---

## D61 — «Cura» è un miracolo di Luxor

Il miracolo di partenza «Cura» (D16: 50 senza Fede, più 0,1 per punto di Fede) lo concede **Luxor**. Il dominio, e quindi il tipo di danno, viene da lui. Risponde alla domanda 1 del passo 7a.

---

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

---

## D63 — Il grado nella sfera è una base delle formule, non una regola del motore

Risponde alla domanda 1 del passo 7c.
- Il grado del nodo scelto nella sfera diventa una **base disponibile per le formule numeriche della meccanica**, accanto a quelle che ci sono (valore fisso, grado dell'istanza…).
- Chi progetta l'incantesimo decide se usarla e quanto: un effetto può avere un danno fisso oppure un danno che cresce con il grado nella sfera.
- Nessun effetto implicito: se la formula non cita il grado del nodo, il nodo scelto non tocca la potenza. Continua a servire per l'overcast.
- Il valore letto è quello del paradigma scelto al lancio: il grado del nodo, oppure la somma dei nodi combinati se ciascuno è a X.
- In un incantesimo con più sfere, la formula indica a quale sfera si riferisce (per id).
- Gli incantesimi che esistono non cambiano: le loro formule non citano questa base.

---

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

---

## D65 — A un tiro si allegano abilità di alberi diversi

Risponde alla domanda 3 del passo 7c. Resta com'è: «Atletica» e «Spada» sullo stesso tiro vanno bene. Due nodi dello **stesso** albero si allegano insieme solo se ciascuno è padroneggiato. Il vincolo «un solo albero» di SCHEMA vale per i nodi di una stessa abilità, non per il tiro intero.

---

## D66 — L'uso non fa crescere un'abilità

> **Estesa da D139.** La richiesta di specializzazione si apre anche quando un'istanza arriva a X con un insight o una salita.

Risponde alla domanda 4 del passo 7c. Usare un'abilità ne conta le volte e basta: percentuale e grado li cambia il Master. La richiesta di specializzazione si apre quando il Master porta l'abilità al grado X.

---

## D67 — Il grado di un miracolo moltiplica la sua potenza

Risponde alla domanda 1 del passo 7d. Corregge D16 e D27 su questo punto: il grado del miracolo non è uno dei moltiplicatori di chi invoca che vengono tolti.
- `potenza = (1 + c × (grado − 1)) × (a + b × Fede)`.
- `c` è un terzo coefficiente di ogni miracolo, accanto ad `a` e `b`. L'editor propone 1 (grado I → ×1, grado X → ×10). Con `c = 0` il grado non conta.
- Il grado è quello dell'istanza usata, con la somma delle istanze padroneggiate di D62.
- «Cura» parte da `a = 50`, `b = 0,1`, `c = 1`: valori provvisori (D26).
- L'anteprima dell'editor mostra la potenza anche per grado, oltre che per Fede.
- Test con valori scritti nel test: grado I e Fede 0 → `a`; grado X, Fede 1.000, `a = 50`, `b = 0,1`, `c = 1` → 1.500.

---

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

---

## D70 — Un massimo che scende porta giù il valore; i punti persi non tornano

Risponde alla domanda 2 del passo 8.
- Quando un massimo scende sotto il valore attuale, il valore scende al nuovo massimo. Vale per ogni causa (status, oggetti, qualsiasi modificatore): una sola regola.
- Quando il massimo risale, il valore attuale non cambia: i punti persi tornano solo con cure e rigenerazione.
- Il programma non tiene memoria dei punti persi.
- Il danno inflitto da uno status è danno vero: togliere lo status non lo restituisce.
- Se uno status deve restituire qualcosa quando finisce, o una cura deve ridare vita, è un effetto scritto nella meccanica di quello status o di quell'abilità, non una regola generale.

---

## D71 — Il +50% EXP della morte si somma al Bonus EXP

Risponde alla domanda 3 del passo 8. Lo «Slancio di rinascita» aggiunge 50 punti percentuali al Bonus EXP: con INT 200 il Bonus EXP passa da 10% a 60%. Resta com'è.

---

## D72 — La debolezza della morte abbassa tutte le statistiche

Risponde alla domanda 4 del passo 8. «Tutte le statistiche» sono tutte quelle del catalogo: anche Fede, Fortuna, KI e Carisma. Resta com'è.

---

## D73 — «All In» si ricarica in un giorno; le ricariche possono durare mesi o anni

Risponde alla domanda 1 del passo 9.
- L'attiva «All In» ha una ricarica di **un giorno** di tempo di gioco. Senza costo.
- In generale la ricarica di un'abilità può essere molto lunga, anche mesi o anni: il programma deve poterla scrivere e contare sul tempo di gioco (D15), non solo in turni di scontro.

---

## D74 — «All In» si può dissolvere

Risponde alla domanda 2 del passo 9. Resta com'è: un «Dissolvi» lo toglie prima dei 10 turni. L'avviso al Master arriva alla scadenza.

---

## D76 — Un talento si riceve alla rarità della sua definizione, mai sotto

Risponde alla domanda 2 del passo 10.
- La rarità della definizione è la rarità **minima** a cui il talento esiste e si acquista: un personaggio lo riceve lì.
- Da lì può salire con l'evoluzione, mai scendere sotto.
- Il Master può darlo direttamente a una rarità superiore e cambiarla dopo, sempre non sotto quella della definizione.
- Se la definizione non ha rarità (voce abbozzata), il Master la indica quando lo assegna.

---

## D77 — Un talento di rarità Unico non ha limite di possessori

Risponde alla domanda 3 del passo 10. «Unico» per un talento è solo una rarità: lo possono avere quanti personaggi vuoi. Il vincolo di un solo possessore vale solo per i titoli segnati «unico».

---

## D79 — Contano tutte le classi acquisite

Risponde alla domanda 2 del passo 11. Chi cambia classe tiene bonus e abilità di ogni classe acquisita, con le loro madri, ognuna una volta. Resta com'è. **Precisata da D80**: contano le concessioni non vincolate; quelle vincolate valgono solo per la classe attuale.

---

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

---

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

---

## D82 — Una fonte non porta modificatori diretti: un bonus è una passiva concessa

> Divisa nel riordino del 10/12/2026: **D82-T** in [DECISIONI_TECNICHE.md](DECISIONI_TECNICHE.md).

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

- I modificatori restano agganciati solo a ciò che agisce: abilità passive e status.


**Tratto e dotazione.** L'autore chiede di tenere un solo campo se «tratto/dotazione» coincide con «vincolata/non vincolata». La risposta è nella scelta tecnica 1000.

---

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

---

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

---

## D85 — Un mese di gioco ha 30 giorni, un anno 365

Risponde alla domanda 3 (parte B) di «Dopo D61–D82». Resta com'è: servono a contare le ricariche scritte in mesi o anni (D73).

---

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

---

## D87 — Attive e passive concesse non lasciano progresso

Risponde alla domanda 1 (parte D81) di «Dopo D61–D82». Resta com'è.
- Il progresso maturato (D81) riguarda solo le abilità che crescono: incantesimi, miracoli e skill.
- Attive e passive concesse non hanno grado né percentuale: non c'è un'istanza personale da tenere.
- Se restano dipende solo dalla concessione: vincolata → persa la fonte, l'abilità sparisce con i suoi usi e le sue ricariche; non vincolata → resta.
- «All In» è vincolata al titolo «Re dei Giochi»: chi perde il titolo la perde, senza residui.

---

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

---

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

---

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

---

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

---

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

---

## D93 — Il progresso oltre X passa al percorso successivo

> **Superata in parte da D101.** Resta che il progresso oltre X non si perde e passa all'istanza in apprendimento, o a
> una nuova. Cambia la conversione: il progresso assegnato passa uno a uno; il cambio dei pesi resta solo per l'insight
> (D92).

Risponde alla domanda 3 (parte D88–D90) di «Dopo D83–D90». Unifica con D92: una sola regola per «progresso destinato a un'istanza che è già a X», qualunque sia l'origine.
- L'avanzamento oltre il 100% del grado X non si perde: passa all'istanza più alta della stessa abilità sotto X, o a una nuova istanza se non c'è (come D92).
- ~~Si converte con la funzione di cambio: i punti in eccesso sono punti di grado X, riportati al grado dell'istanza che li riceve.~~ **Corretto da D101:** il progresso assegnato passa uno a uno; il cambio dei pesi resta solo per l'insight (D92).
- L'istanza a X resta a X, 100%.
- Il Master riceve notizia di dove è finito l'eccesso e può correggere.

---

## D94 — Riapprendere matura uno a uno

Risponde alla domanda 4 (parte D88–D90) di «Dopo D83–D90». Precisa D89.
- Il progresso dato a un'istanza in riapprendimento vale uno a uno, come la prima volta. Avere già la stessa abilità a X non lo amplifica.
- Il cambio fra gradi si applica solo quando il personaggio agisce a un grado che non è suo: un prestito (concessione) o un blocco (status del Master). Le altre istanze proprie della stessa abilità non contano come «grado a cui agisce» per il progresso.
- Resta D62: all'uso la Spada vale X. Riguarda la potenza dell'azione, non la velocità con cui cresce la nuova istanza.
- Effetto voluto: il secondo percorso è lungo quanto il primo e non dà nulla finché non arriva a X.
- Test: Spada X e nuova Spada al grado I, 0%. Dato 10% → grado I, 10%.

---

## D95 — Una concessione vincolata dà l'insight una volta sola, la prima volta che vale

Risponde alla domanda 5 (parte D88–D90) di «Dopo D83–D90».
- Un personaggio riceve l'insight di una concessione vincolata una sola volta: la prima volta che quella concessione vale per lui. Di norma è l'arrivo della fonte (titolo dato, classe acquisita, status applicato).
- Se il Master aggiunge una concessione a una fonte che il personaggio ha già, l'insight arriva in quel momento: una voce completata dopo vale come se fosse sempre esistita.
- Se la concessione smette di valere e poi riprende (classe lasciata e ripresa), non dà un nuovo insight: è la stessa relazione che continua, non un evento nuovo.
- Il programma ricorda, per personaggio e per concessione, che l'insight è già stato dato.
- Differenza dagli status (D90): una nuova applicazione di uno status è un evento nuovo e riconsegna, salvo limite. Qui non c'è una nuova consegna.
- Test: Guerriero con Spada VI; il Master aggiunge alla classe la concessione vincolata «Spada III» → insight una volta. Lascia la classe e la riprende → nessun nuovo insight.

---

## D96 — Con più usi, la ricarica parte dal primo uso

Risponde alla domanda 1 (parte D84–D86) di «Dopo D83–D90». Precisa D86.
- La ricarica parte al primo uso fatto quando gli usi sono tutti disponibili. Gli altri restano disponibili mentre scorre; alla fine tornano tutti.
- Effetto voluto: chi tiene un uso fino a ridosso della fine della ricarica può concatenare più lanci del normale (fino a 2N − 1). È una scelta tattica con un costo, non un errore: non va corretta né limitata.
- Con un solo uso per ricarica l'effetto non esiste: è il modo per fare abilità che non si concatenano mai.
- La scheda mostra la ricarica che resta, così la scelta è consapevole.
- Test: 2 usi, ricarica di un giorno. Lancio alle 0:00 e alle 23:59; alle 0:00 del giorno dopo ci sono 2 usi.

---

## D97 — La ricarica resta al personaggio anche se perde l'abilità

Risponde alla domanda 2 (parte D84–D86) di «Dopo D83–D90». Resta com'è (scelta 1518).
- La ricarica di un'abilità è del personaggio: non si azzera se l'abilità si perde e poi si riprende, e continua a scorrere con il tempo anche mentre non la ha. Vale anche per gli usi spesi.
- Togliere e riapplicare la fonte di un'abilità non deve mai accorciarne la ricarica.
- Test: abilità concessa da uno status, ricarica di un giorno. Usata, status tolto e riapplicato subito → ancora in ricarica. Riapplicato dopo più di un giorno → pronta.

---

## D98 — Una specializzazione può alzare gli usi per ricarica, se il Master lo decide

Risponde alla domanda 3 (parte D84–D86) di «Dopo D83–D90». Corregge la scelta 1510.
- Una specializzazione è una passiva come le altre: può portare qualsiasi modificatore, compreso quello sugli usi per ricarica. Lo decide il Master quando la definisce; mai in automatico.
- Resta D86: avere una seconda istanza, o chiudere un ciclo, di per sé non aumenta gli usi. Li aumenta solo un modificatore dichiarato.
- Nessuna differenza di regole fra passive del catalogo, passive di fine ciclo e status.
- Test: due istanze di Dardo Arcano a X senza modificatori → 1 uso; una specializzazione con «usi per ricarica = 2» → 2 usi.

---

## D99 — La sintesi di due rami (solo contratto)

> Divisa nel riordino del 10/12/2026: **D99-T** in [DECISIONI_TECNICHE.md](DECISIONI_TECNICHE.md).

Dall'autore, insieme alla domanda 4 (parte D84–D86) di «Dopo D83–D90». **Non si implementa ora**: si prepara solo lo schema.

**Regola.**
- Un personaggio che ha due rami diversi entrambi a X può proporne la sintesi: una nuova disciplina con un nome proprio.
- È una richiesta di evoluzione, decisa dal Master. Mai automatica, a differenza della somma delle istanze della stessa abilità (D62).
- La sintesi è una nuova definizione del catalogo con **due genitori**. Vale come ciascuno dei due: si usa dove è richiesto l'uno o l'altro (D64), ed eredita le passive di entrambi e dei loro antenati (D84).
- Il grado di partenza è la somma dei due rami.
- È una voce del catalogo: altri personaggi possono impararla.

**Esempio.** Spada XX, con «Iaido» a X e «Scherma» a X → il giocatore propone una sintesi → Spada XX e la nuova disciplina a XX.

---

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

---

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

---

## D102 — L'occasione di una concessione vincolata si consuma la prima volta che vale

Risponde alla domanda 2 (parte D91–D95) di «Dopo D91–D100» («Prima volta che vale»). Conferma e precisa D95.

**Regola.**
- Una concessione vincolata consuma la sua occasione la prima volta che vale per il personaggio, qualunque forma prenda il beneficio: insight se l'abilità era già più alta, prestito se era più bassa o assente.
- Lasciare e riprendere la fonte non riapre l'occasione, anche se nel frattempo il personaggio ha superato il grado concesso.
- Il prestito è già il beneficio della concessione: non c'è nulla di sprecato da recuperare con un insight successivo.

**Test.** Guerriero senza Spada, classe che concede Spada III vincolata. Impara fino al VI, lascia la classe e la riprende → nessun insight.

---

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

---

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

---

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

---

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

---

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

---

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

---

## D110 — Il modificatore «costo dell'azione»

Risponde alla domanda 3 di «Dopo D101–D106».

> **Rivista da D112.** Il bersaglio «costo dell'azione» esiste, con le regole di D17 e mai sotto zero. Non è più
> «del nodo che lo porta»: lo porta un'abilità passiva, e su quali azioni vale lo dice la sua condizione d'uso.
> Con «usando Dardo Arcano» vale per Dardo Arcano e i suoi discendenti; senza condizione d'uso vale per ogni azione.


- Nuovo bersaglio dei modificatori: «costo dell'azione». Vale per le azioni compiute con il nodo che lo porta e con i suoi discendenti.
- Segue le regole di D17 (`imposta`, `somma`, `aumenta`).
- Un costo non scende mai sotto zero.

**Test.** Specializzazione «Dardo Arcano costa 10 MP in meno».

---

## D111 — Una specializzazione non risponde mai a «quando vieni colpito»

Risponde alla domanda 4 di «Dopo D101–D106». Precisa D106.

> **Superata da D112.** Un contrattacco è un'abilità passiva con l'innesco «quando vieni colpito», qualunque fonte la
> conceda, anche una specializzazione. Senza condizione d'uso scatta sempre. L'editor non rifiuta più quell'innesco;
> avvisa soltanto quando è unito a una condizione d'uso, perché scatterebbe di rado.


- Una specializzazione non risponde mai a «quando vieni colpito», nemmeno durante un'azione compiuta con il suo nodo.
- L'editor rifiuta quell'innesco su una specializzazione e indica le due forme corrette: passiva generale, oppure effetto dello status creato dall'abilità.
- **Migrazione:** elencare all'autore le specializzazioni esistenti con questo innesco.

---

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

---

## D113 — Lo status agisce in proprio; precedenza fra effetti in corso e permanenti; anatomia di una fonte; Re dei Giochi

> Divisa nel riordino del 10/12/2026: **D113-T** in [DECISIONI_TECNICHE.md](DECISIONI_TECNICHE.md).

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


**Cadono con D113** le domande 4, 5, 6 e 11 di «Dopo D107–D112» (presupponevano gli effetti degli status dentro abilità concesse). La 3 è chiusa dalla lista delle fonti: anche la **variante** concede.

---

## D114 — Uno status potenziato resta com'è nato

Risponde alla domanda 2 di «Dopo D107–D112». L'intensità di uno status si fissa quando nasce e resta sull'istanza: se chi l'ha lanciato perde poi l'abilità che lo potenziava, lo status già applicato non cambia.

---

## D115 — «Al lancio» su una passiva senza condizione: ogni azione, con avviso

> Divisa nel riordino del 10/12/2026: **D115-T** in [DECISIONI_TECNICHE.md](DECISIONI_TECNICHE.md).

Risponde alla domanda 7 di «Dopo D107–D112».
- Un effetto «al lancio» su un'abilità passiva senza condizione d'uso si aggiunge a ogni azione di chi la possiede, attacco base compreso: senza condizione, un'abilità passiva vale sempre.

---

## D116 — Il tetto di critico e blocco non guarda la fonte

> Divisa nel riordino del 10/12/2026: **D116-T** in [DECISIONI_TECNICHE.md](DECISIONI_TECNICHE.md).

Risponde alla domanda 8 di «Dopo D107–D112». Corregge D69 su un punto.
- Il tetto del 75% su critico e blocco resta un parametro della derivata, modificabile solo da un'abilità che punta a quel parametro (D69).
- Non esiste più alcun controllo sul tipo di fonte: un'abilità che modifica il tetto funziona allo stesso modo chiunque la conceda (D112). Riservarlo ai talenti è un'indicazione di design del Master, non una regola del codice.

---

## D117 — Il Bonus Fortuna entra nei tiri di chi agisce

Risponde alla domanda 9 di «Dopo D107–D112».
- In scontro il Bonus Fortuna si somma al tiro per colpire e al tiro del critico di chi agisce: è un bonus a ogni prova del personaggio.
- Sul critico resta l'ultimo passo del tetto al 75% (D69). Sul tiro per colpire non c'è tetto.
- Vale con il segno: durante la «Sfortuna» il bonus è negativo.
- È un cambiamento di comportamento (oggi il motore non lo legge): va in «Cosa cambia al tavolo», con l'effetto sui personaggi che hanno la Fortuna.

**Test**, con Fortuna 1510 e il titolo: tiro per colpire +30,2; con «All In» +1510; con «Sfortuna» −1510; critico con «All In»: si ferma al 75%.

---

## D119 — Descrivere, non enumerare

> Divisa nel riordino del 10/12/2026: **D119-P** in [DECISIONI_TECNICHE.md, «Processo»](DECISIONI_TECNICHE.md).

Risponde alla domanda 12 di «Dopo D107–D112» e chiude la 13: non esiste una regola generale, dipende da come è scritta l'abilità. Il sistema fornisce i pezzi, non decide i casi.

**Sulla domanda.**
- Se e quanto a lungo un'abilità continua ad agire dopo essere stata usata è scritto nella meccanica di quella abilità. Lo decide chi la crea, per ogni skill, incantesimo o miracolo.
- Una condizione d'uso («usando X») è vera durante l'azione compiuta con X. È la definizione della condizione, non una regola su cosa le abilità possono fare.
- Lo stesso concetto si descrive in modi diversi, tutti validi. Uno scudo può essere un effetto istantaneo (uno status che dura un turno), uno scudo che rimane (uno status con la sua durata e una passiva), oppure «Scudi» come abilità (una skill il cui grado alza il blocco). Il sistema non sceglie fra questi modi e non ne impone uno.

**Principio.** Il mondo di gioco è emergente e i suoi contenuti sono infiniti: il sistema non può prevedere i casi, deve fornire i pezzi con cui descriverli.
- **I pezzi:** abilità passiva, abilità attiva, status, condizione, innesco, modificatore, durata, concessione, formula. Ogni contenuto del gioco è una combinazione di questi.
- Nessun comportamento dipende dal nome, dal tipo o dalla categoria di un contenuto. Non esiste una regola «per gli scudi», «per i miracoli di cura», «per le specializzazioni». Non si deduce né si impone nulla dal nome o dal tipo di un'abilità.

---

## D120 — Il pezzo «effetto aggiunto» sull'istanza di uno status

> Divisa nel riordino del 10/12/2026: **D120-T** in [DECISIONI_TECNICHE.md](DECISIONI_TECNICHE.md).

Risponde al pezzo 1 di [PIANO_D113.md](archivio/PIANO_D113.md) §15 («Sì, il pezzo»). Completa D113 §1.
- Un'abilità passiva può dire: «quando applico lo status X, l'istanza porta anche ciò che fa lo status Y, con questa intensità».
- Si scrive sull'istanza **una volta, alla nascita** (come D114), con la condizione d'uso della passiva; vale per chi porta l'istanza e finisce con lei (scade, si dissolve, si toglie insieme).

---

## D121 — Il dato di un comportamento sta sull'abilità, è una lista ed è obbligatorio

> Divisa nel riordino del 10/12/2026: **D121-T** in [DECISIONI_TECNICHE.md](DECISIONI_TECNICHE.md).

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


**Danno «puro».** Oggi non ha un significato definito rispetto alle resistenze: non gliene si attribuisce uno (né «le ignora» né «le subisce»). Si mantiene il comportamento attuale, qualunque sia, e lo si riferisce all'autore. La decisione «questo tipo di danno è coperto da questa resistenza?» sta in un'unica funzione; un'eventuale regola futura sul danno puro si aggiungerà lì.

---

## D122 — Status che si escludono: la regola di ramo

> Divisa nel riordino del 10/12/2026: **D122-T** in [DECISIONI_TECNICHE.md](DECISIONI_TECNICHE.md).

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

---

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

---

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

---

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

---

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

---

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

---

## D128 — Il danno riflesso ha un tipo, come dato del comportamento

- Chi crea lo status o la passiva con «danno riflesso» sceglie il tipo, obbligatorio come per il danno a turno (D127).
- Le resistenze di chi colpisce si applicano a quel tipo.
- Oggi il riflesso toglie vita direttamente, senza tipo, resistenze né scudi: smette di farlo.

---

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

---

## D130 — L'esecuzione non è un danno

- Sotto la soglia, l'esecuzione porta la vita del bersaglio a zero. Non infligge danno e non ha un tipo.
- Si toglie dal codice il valore fisso «vita + 1 di danno puro».
- Non essendo un danno: le resistenze non si applicano, nessuna quota passa tramite «Legame», non scattano gli inneschi legati al danno subìto.
- Restano gli effetti che agiscono sulla morte. **Salvavita**: oggi ferma l'esecuzione (il bersaglio resta a 1 HP e lo status si consuma); si mantiene. Restano anche gli inneschi della morte («quando muore», «quando uccide», «quando muore un alleato»).
- Chi vuole un colpo che le resistenze possono ridurre lo descrive come un danno con il suo tipo, non come un'esecuzione.
- Conseguenza da rivedere: oggi «Invulnerabile» (non subisce danni) ferma l'esecuzione, perché passa dal danno. Con D130 non la ferma più.

**Test.** Bersaglio sotto la soglia con resistenza totale a ogni tipo di danno → l'esecuzione lo porta a zero.

---

## D131 — «Alla scadenza applica» contiene un'applicazione di status completa

Risponde alla domanda 3 di DOMANDE_IN_SOSPESO «Dopo D113–D122» («Sì», con la forma che esiste già).
- «Alla scadenza applica» contiene un'applicazione di status completa, la stessa forma di ogni altro veicolo (D4): status, durata, stack, intensità, probabilità.
- Non si aggiungono i campi uno alla volta e non si crea una forma ridotta per questo caso.
- I campi vuoti si comportano come oggi: lo status arriva con uno stack e intensità 0. «All In → Sfortuna» resta invariato.
- La durata può essere di tutti e tre i tipi: secondi, perenne, finché l'origine lo mantiene (D124).
- L'origine dello status che arriva è la stessa dello status scaduto.

**Test.** «Veleno» che alla scadenza applica «Debolezza», intensità 20%, durata un'ora → alla fine del veleno il portatore ha Debolezza al 20% per un'ora.

---

## D132 — Un effetto aggiunto non porta le concessioni

Risponde alla domanda 4 di DOMANDE_IN_SOSPESO «Dopo D113–D122» («No, per ora no»).
- Un effetto aggiunto (D120) porta sull'istanza solo ciò che lo status aggiunto fa da sé: comportamenti e modificatori.
- Non porta ciò che quello status concede (D81). Chi vuole anche le concessioni applica lo status vero e proprio, come secondo status.
- Nessuna opzione «porta anche le sue concessioni».
- **Editor.** Quando si aggiunge come effetto uno status che ha concessioni, un avviso lo segnala: «le abilità concesse da questo status non verranno trasmesse».

---

## D133 — Ciò che finisce con lo scontro si toglie alla chiusura, qualunque sia la durata

Risposta dell'autore del 27/11/2026, al conflitto fra D51 e D126 emerso riscrivendo le regole degli status (`REGOLE/status.md`).
- Vale D51: uno status con il comportamento «finisce con lo scontro» (oggi Legame e Provocato, e ciò che ne deriva) si toglie alla chiusura dello scontro, anche se la sua durata è in secondi o perenne.
- D126 resta per il resto: la chiusura non toglie uno status per la sua durata o per chi l'ha applicato; tocca gli status «finché l'origine lo mantiene» come dice D126.
- È un comportamento dello status, non un'eccezione per nome (D119).

**Test.** «Provocato a morte» (derivato di Provocato) dato per 600 secondi → alla chiusura dello scontro si toglie; «Sonno» per 600 secondi resta.

---

## D134 — Confermate le proposte di costruzione di D113

Risposta dell'autore del 27/11/2026 («Confermo»), emersa riscrivendo le regole dei modificatori (`REGOLE/modificatori.md`).
- **Contributo di una statistica**: bersaglio dei modificatori con due parametri, `fattore` (moltiplica il contributo; base 1) e `divisore` (sostituisce il divisore della formula; vuoto = quello della formula). Contributo = valore × fattore / divisore.
- **Alla scadenza applica**: si applica solo quando un'istanza scade per durata. Tolta prima del tempo (a mano, dissolta) non applica nulla. La forma dell'applicazione è quella di D131.

**Test.** Re dei Giochi raddoppia il contributo della Fortuna, All In lo rende integrale, Sfortuna lo rovescia; «All In» tolto prima del tempo non dà la Sfortuna, dentro e fuori dagli scontri.

---

## D135 — Cambiare una fonte vale per tutti; un premio a uno solo si dà a lui

Risposta dell'autore del 27/11/2026 alla domanda 1 del riordino delle regole.
- Una concessione aggiunta a una fonte (la classe Guerriero ora dà anche «Spada» al grado II) vale per chiunque abbia quella fonte, anche per chi la aveva già: è la fonte che cambia.
- Un premio per un solo personaggio («Kelvin ha giocato bene») non si scrive sulla fonte: si dà a quel personaggio direttamente.
- Precisa D6 («non si riassegna in automatico») e D80.

---

## D136 — Un'abilità vincolata va e viene con la sua fonte

Risposta alla domanda 2 del riordino.
- Il Master non toglie a mano un'abilità vincolata lasciando la fonte: per toglierla si toglie la fonte, o si cambia la concessione sulla fonte (D135).
- Precisa D80 («il Master può dare o togliere a mano qualsiasi cosa»): vale per ciò che non è vincolato.

---

## D137 — Il dio è una fonte; la devozione

Risposta alla domanda 3 del riordino.
- Il dio è una fonte, come una classe: ha le sue concessioni (miracoli, abilità, status), vincolate o no.
- Pezzo nuovo, **devozione**: il Master rende un PG o un PNG devoto di un dio, come assegna un titolo. Un personaggio può essere devoto di più dei. Finché è devoto riceve le concessioni del dio, con le regole di ogni concessione.
- Completa D16 («lo concede il dio») e la lista delle fonti di D113.

---

## D138 — Il blocco non riduce ciò che passa oltre X

Risposta alla domanda 4 del riordino. Conferma il comportamento del programma (scelta 2002).
- Con l'abilità padroneggiata bloccata, i punti che passano oltre X pesano su chi li riceve come se fossero dati a lui. Spada X bloccata al III, +10 → nuova Spada al I, 10%.

---

## D139 — Arrivare a X apre la richiesta di specializzazione, qualunque sia la via

> **Precisata da D149 e D150.** Una richiesta alla volta per istanza; un insight annullato chiude la sua richiesta.

Risposta alla domanda 5 del riordino. Estende D66.
- La richiesta di specializzazione si apre quando un'istanza arriva a X: portata dal Master, con un insight o con la salita.

---

## D140 — La Fede data dagli oggetti conta nella potenza

Risposta alla domanda 7 del riordino.
- La Fede è una statistica come le altre: nella potenza di un miracolo conta tutta, oggetti compresi.

---

## D141 — Un dio senza dominio prende «Luce»

> **Rivista da D152.** Ogni dio ha un dominio suo, derivato da un altro: un dio nuovo nasce con un dominio suo derivato da Luce, non nel dominio «Luce».

Risposta alla domanda 8 del riordino.
- Ogni dio ha un dominio, e lo assegna il Master. Un dio creato senza dominio prende «Luce»; il Master lo cambia.
- Dati veri del 27/11/2026: tutti gli 8 dei hanno un dominio («Luce» o «Ombra»).

---

## D142 — I modificatori della potenza agiscono dopo il grado

Risposta alla domanda 9 del riordino. Conferma il comportamento del programma (scelta 1129).
- Potenza = (1 + c × (grado − 1)) × (a + b × Fede); i modificatori della potenza agiscono sul risultato. Un «+50 potenza» vale +50 a ogni grado.

---

## D143 — Anche i PNG hanno talenti

Risposta alla domanda 10 del riordino.
- Un PNG può avere talenti, con le stesse regole dei PG. Le creature no.

---

## D144 — Il Master può scrivere direttamente rami, specializzazioni e varianti

Risposta alla domanda 11 del riordino. Precisa D2 («nessuna scrittura diretta»).
- La richiesta è la via normale perché nascano un ramo, una specializzazione o una variante; il Master può anche scriverli direttamente, senza richiesta.

**Domanda 6 del riordino** (moltiplicatore dei rami per un'abilità bloccata sotto X): il caso non esiste. Un ramo nasce solo alla chiusura di un ciclo, a X (D2).

---

## D145 — Un dio può concedere il miracolo di un altro dio

Risposta dell'autore del 28/11/2026 ai punti da rivedere di D135–D144 (punto 1).
- Ciò che un dio concede non ha limiti: anche il miracolo di un altro dio (D119).

---

## D146 — La devozione la assegna il Master

Punto 2. Nessuna richiesta di devozione: la assegna e la toglie solo il Master.

---

## D147 — Devozione e favore del dio sono separati

Punto 3. Un personaggio può servire un dio con cui ha un rapporto conflittuale: la devozione (ciò che il dio concede) e il favore (la reputazione con il dio) restano due cose distinte.

---

## D148 — Gli dei li gestisce il Master; il giocatore vede le devozioni del suo PG

Punto 4. Dei e devozioni (anche dei PNG) li gestisce solo il Master. Il giocatore vede a chi è devoto il suo PG, senza poterlo cambiare.

---

## D149 — A X si ha diritto alla specializzazione, una richiesta alla volta

Punto 5. Precisa D139.
- Un'istanza personale a X ha diritto alla specializzazione: la richiesta si apre.
- Se una richiesta di specializzazione per quell'istanza è in attesa, non se ne crea un'altra.
- Dopo un rifiuto l'istanza, ancora a X, ne ha di nuovo diritto: alla scrittura successiva del suo grado la richiesta si riapre.

---

## D150 — Un insight annullato chiude la sua richiesta

> **Estesa da D154.** Ogni ritorno sotto X chiude la richiesta, anche quando il Master abbassa il grado a mano.

Punto 6. Se si annulla un insight che aveva portato un'istanza a X e l'istanza torna sotto X, la richiesta di specializzazione aperta per lei si chiude. Se l'istanza tornerà a X se ne aprirà una nuova (D149).

---

## D152 — Il dominio: un albero come le sfere, un dominio per dio

> **Precisata da D155, D156, D157 e D158.** Niente flag «originario»; archiviazione separata con avviso; genitore di partenza; nome del dominio obbligatorio.

Punto 8. Rivede D141.
- Il dominio è una voce del catalogo con un genitore, come una sfera: forma un albero. Ogni dominio appartiene a un solo dio, e ogni dio ha il suo dominio.
- «Luce» è il dominio di Luxor, «Ombra» quello di Umbranis. Gli altri dei sono loro figli e hanno domini derivati: Solaria «Sole», Verdania «Natura», Ferrum «Forgia» (da Luce); Morteus «Morte», Tempestus «Tempesta», Venenum «Sussurro» (da Ombra). I nomi vengono dagli epiteti e sono valori di partenza: il Master li rinomina. «Sussurro» e non «Veleno», per non avere due tipi di danno con lo stesso nome dello status «Veleno».
- Vale la derivazione (D41): il danno del dominio di Solaria è anche danno di Luce, e una resistenza alla Luce lo riduce.
- Un dio nuovo nasce con un dominio suo, derivato da Luce; il Master cambia da chi deriva e il nome. Il dominio di un dio non si toglie (D141).

---

## D153 — Una richiesta che non ha più motivo si chiude come «ritirata»

Risposta dell'autore del 28/11/2026 ai punti da rivedere di D145–D152 (punto 1). Precisa D24.
- «Ritirata» vale anche per una richiesta che si chiude da sola perché il suo motivo non c'è più (D150), chiunque l'abbia aperta.

---

## D154 — Sotto X la richiesta di specializzazione si chiude, per qualunque via

Punto 2. Estende D150.
- Quando un'istanza torna sotto X, per qualunque via (insight annullato, il Master che abbassa il grado a mano), la sua richiesta di specializzazione aperta si chiude.

---

## D157 — Da quale dominio deriva un dio nuovo

Punto 5. Precisa D152.
- Un dio nuovo deriva da «Luce» se c'è e non è archiviato; altrimenti da un altro dominio radice (senza genitore) non archiviato. Il Master cambia il genitore.

---

## D158 — Senza dominio non esiste il dio

> **Rivista da D466** (05/12): il dio nasce dal solo nome; senza dominio finché il Master non lo scrive.
> **Torna in vigore con D475** (05/12, dopo il blocco 3): ogni dio ha il suo dominio, obbligatorio alla creazione.

Punto 6. Precisa D152.
- Creando un dio, il nome del suo dominio è obbligatorio: senza, il dio non si salva. Nessun nome di partenza.

---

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

---

## D160 — Una voce può stare sotto più categorie

Decisione 2 di 4.
- Una categoria o un oggetto può avere più genitori, come abilità e status (D99, D122). Una spada magica a una mano sta sia in «Armi a una mano» sia in «Armi magiche»: «magica» è una natura, non una forma.

---

## D161 — Il denaro è un oggetto con quantità; il valore è un pezzo, per ora solo contratto

> Divisa nel riordino del 10/12/2026: **D161-T** in [DECISIONI_TECNICHE.md](DECISIONI_TECNICHE.md).

Decisione 3 di 4.
- Le monete sono oggetti del catalogo (categoria Valori → Monete) con una quantità. Si portano, si scambiano, si perdono e si consumano come ogni oggetto.
- Un oggetto non è denaro perché sta nella categoria Monete: la categoria classifica soltanto (D119, D159).
- **Il valore** (pezzo nuovo, solo contratto). Senza sapere quanto vale un oggetto non si fa il totale della borsa, non si dà il resto, non si paga con monete diverse.
  - Il valore è una proprietà della definizione dell'oggetto: un numero in un'unità di conto. Vale per qualsiasi oggetto, non solo per le monete (un lingotto, una gemma).
  - Unità di conto: per ora la corona. Una Corona vale 1; uno Scellino vale la frazione di corona che il Master gli scrive.
  - Contratto, da non costruire ora: si fissano nome e significato del campo, così che oggetti e prezzi scritti da adesso siano già compatibili. Niente calcoli, totali, resto o pagamenti finché il passo degli oggetti non li chiede.
  - Intanto il valore si può scrivere sulla definizione ma il programma non lo legge. Pagare vuol dire consumare a mano la quantità di monete.
  - Da decidere quando si costruisce: se l'unità di conto resta fissa o diventa una voce del catalogo (valute di regni diversi); se un'istanza può valere diversamente dalla sua definizione (una moneta antica, un oggetto danneggiato).

---

## D162 — Tutte le famiglie entrano nel catalogo; il loro uso arriva con i loro sistemi

Decisione 4 di 4.
- Tutte le macro categorie di D159 si creano subito: i loro oggetti si catalogano e si possiedono.
- Il loro uso arriva con i rispettivi sistemi, come contratto: Materiali, Reagenti e Strumenti con il crafting e le professioni; Arredi con un portatore che non è un personaggio (casa, sede di gilda); Pet Items con famigli e cavalcature come entità.

---

## D163 — Definizione e istanza di un oggetto

> **Precisata da D647 e D651.** Una rielaborazione e un difetto cambiano quella copia, non le altre.
>
> **Precisata da D682.** Ciò che si crea è un oggetto nuovo.

Risposta dell'autore del 28/11/2026, punto 1 degli oggetti.
- **Definizione** (uguale per tutte le copie): nome, descrizione, categorie, slot che occupa, ciò che concede, requisiti, valore, peso, durabilità massima, se si impila.
- **Istanza** (la copia di un portatore): chi la porta, quantità, durabilità attuale, se è indossata e in quale slot.
- **Contratto, da costruire con l'incantamento:** una copia può avere un nome dato dal giocatore, una rarità propria e potenziamenti propri. Si incanta l'istanza, non la definizione.

---

## D164 — Quando vale ciò che un oggetto concede

Punto 2 degli oggetti.
- Ogni concessione di un oggetto dichiara quando vale: **mentre è indossato** oppure **mentre è posseduto**. L'editor propone «indossato»; «posseduto» è una scelta esplicita, e l'editor avvisa che l'abilità vale anche dalla borsa.
- La condizione decide quando l'istanza dell'abilità esiste, come per le altre concessioni. Il motore non chiede da dove viene.
- La stessa abilità concessa da più oggetti è una sola istanza: nessun accumulo dalle copie. Abilità diverse da oggetti diversi si sommano, sotto il tetto (D116).
- Ciò che si usa e si consuma (una pozione) non è una concessione: è l'uso dell'oggetto, scritto sulla definizione (D166).

---

## D165 — L'arma in scontro

> **Completata da D175.** Con un'arma pronta l'attacco base sparisce.

Punto 3 degli oggetti.
- L'attacco con un'arma è l'uso dell'arma, scritto sulla sua definizione come una meccanica: formula di danno e tipo di danno, obbligatorio (D127).
- Chi impugna due armi ha due attacchi da scegliere, uno per arma. Quanto vale la seconda mano lo dice un'abilità (per esempio un talento «Doppia impugnatura»), non una regola.
- Senza armi resta l'attacco base.

---

## D166 — L'uso di un oggetto e il consumo

> **Completata da D174.** L'uso può essere un incantesimo, al grado scritto sull'oggetto.

Punto 4 degli oggetti.
- L'uso di un oggetto (bere una pozione, leggere una pergamena, colpire con un'arma) è scritto sulla definizione, come una meccanica, e segue le regole di ogni azione: tipo di azione, ricarica, bersagli.
- L'uso dichiara quanto consuma: «consuma 1» oppure niente. Arrivata a zero la quantità, l'istanza sparisce.
- Le cariche (una bacchetta da 5 usi) sono la quantità dell'istanza, oppure una carica sull'istanza che si ricarica come ogni ricarica (D73).

---

## D167 — Durabilità e peso: contratto

> **Precisata da D660.** Quando la durabilità scende e che cosa succede a zero.

Punto 5 degli oggetti.
- La durabilità resta un dato mostrato: quando scende e che cosa succede a zero si decide con riparazione e crafting.
- Il peso resta un dato: la regola del carico si decide in seguito.

---

## D168 — Dare e scambiare oggetti

> **Precisata da D662.** Il bottino tirato pesca oggetti già scritti nel catalogo.
> **Completata da D180.** Il giocatore passa ad altri PG e butta gli oggetti del suo personaggio.

Punto 6 degli oggetti.
- Con la migrazione degli oggetti: il Master dà un oggetto del catalogo a un portatore, e un'istanza passa da un portatore a un altro (scambio, furto, bottino raccolto).
- Contratto, dopo: il bottino tirato che produce oggetti veri, e i negozi.

---

## D169 — Munizioni e libri nella tassonomia

Punti 7 e 9 degli oggetti. Completa D159.
- Munizioni: sotto categoria di Equipaggiamento.
- Libri: nuova macro categoria (libri abilità, grimori, tomi, diari). I libri abilità restano il contratto di D18.

---

## D170 — Una fonte può concedere oggetti; l'equipaggiamento iniziale è una concessione

Punto 8 degli oggetti.
- Una fonte (classe, razza, titolo, dio…) può concedere oggetti: una concessione non vincolata, consegnata una volta quando si riceve la fonte (D80), con la quantità.
- L'equipaggiamento iniziale della classe non è più un campo a sé: è una concessione di oggetti, scritta nello stesso editor delle altre concessioni.
- Completa il punto «una fonte che concede un'altra fonte» per gli oggetti.

---

## D171 — La difesa dell'armatura è un parametro delle formule

Domanda 1 sugli oggetti (DA_RIVEDERE «Oggetti»).
- Difesa, Difesa magica e Blocco hanno un parametro «dell'armatura»: difesa dell'armatura, difesa magica dell'armatura, blocco dello scudo. Vale 0 se nessuna fonte lo dà.
- Le passive di un'armatura o di uno scudo fanno `somma` su quel parametro, non sul valore finale.
- Le formule fanno crescere il parametro come prima: Difesa = VIT/10 + difesa dell'armatura × (1 + VIT/100); Difesa magica = INT/10 + difesa magica dell'armatura × (1 + INT/100); Blocco = blocco dello scudo + STR/40, solo se il blocco dello scudo è più di 0. Restano il tetto e l'ordine dei modificatori.
- Supera la scelta 3140 (la somma fissa sul valore).

---

## D172 — Per un oggetto l'editor propone «vincolata»

Domanda 2 sugli oggetti. Precisa D80 per gli oggetti.
- Le concessioni di abilità e status di un oggetto partono da «vincolata»: tolto l'oggetto (o non più posseduto), ciò che concede sparisce.
- Il Master può sempre scegliere «non vincolata». Le altre fonti restano come sono (D80).
- Le concessioni di oggetti restano mai vincolate (D170).

---

## D173 — Una concessione non vincolata di un oggetto si consegna una volta sola per tipo di oggetto

> **Precisata da D184 e D185.** Un limite scritto vale al posto di «una volta»; vale anche per le «Statistiche che dà».

Domanda 3 sugli oggetti. Precisa D90 per gli oggetti.
- Una concessione non vincolata di un oggetto si consegna solo la prima volta che il personaggio entra nello stato dichiarato (indossato o posseduto) con un oggetto di quella definizione.
- Togliere e rimettere l'oggetto, o indossare un'altra copia della stessa definizione, non consegna di nuovo.
- Supera la scelta 3104.

---

## D174 — L'uso di un oggetto può essere un incantesimo, al grado scritto sull'oggetto

> **Completata da D182 e D183.** Anche un miracolo, con la Fede di chi lo usa; niente overcast da un oggetto.

Domanda 4 sugli oggetti. Completa D166.
- L'uso di un oggetto può essere qualunque abilità del catalogo che si usa, incantesimi compresi: una pergamena lancia proprio quell'incantesimo.
- La definizione dell'oggetto dice a che grado lancia l'incantesimo. Il grado di chi la usa non conta: anche chi non ha la sfera la può usare.
- Supera in parte la scelta 3150 (solo attive).

---

## D175 — Con un'arma pronta l'attacco base sparisce

Domanda 5 sugli oggetti. Completa D165.
- Chi ha un'arma pronta attacca con l'arma; l'attacco base resta solo senza armi.
- Chi vuole anche un altro attacco (un pugno) lo riceve da un'abilità.

---

## D176 — Due oggetti con lo stesso uso condividono la ricarica

Domanda 6 sugli oggetti. Conferma D86 per gli oggetti.
- La ricarica è dell'abilità: due oggetti che hanno come uso la stessa abilità vanno in ricarica insieme.
- Chi vuole ricariche separate scrive due abilità.

---

## D177 — I requisiti di un oggetto si controllano senza ciò che l'oggetto stesso dà

> **Precisata da D186.** Ciò che l'oggetto ha già consegnato per sempre conta.
> **Superata in parte da D649.** I requisiti vietano di equipaggiare; il confronto resta quello scritto qui.

Domanda 7 sugli oggetti.
- Il confronto con i requisiti usa i valori del personaggio senza i contributi dell'oggetto di cui si guardano i requisiti.
- I requisiti restano mostrati e non vietano nulla.

---

## D179 — Si impilano solo copie con la stessa durabilità

Domanda 9 sugli oggetti. Conferma la scelta 3022.
- Copie di un oggetto impilabile con durabilità attuale diversa restano in pile separate.

---

## D180 — Il giocatore passa e butta i suoi oggetti

Domanda 10 sugli oggetti. Completa D168.
- Indossare e togliere: il giocatore del personaggio o il Master.
- Il giocatore può passare un oggetto del suo personaggio (o una parte della pila) a un altro PG, e buttarlo (toglierlo dall'inventario).
- Dare un oggetto dal catalogo, e spostare o togliere oggetti di altri portatori, resta del Master.

---

## D181 — Il valore della copia è contratto

Domanda 11 sugli oggetti. Completa D161 e D163.
- Per ora una copia vale quanto la sua definizione. Se una copia incantata o rovinata vale diversamente si decide con l'incantamento.

---

## D182 — Un miracolo può essere l'uso di un oggetto, con la Fede di chi lo usa

Scelta 1 nata implementando D171–D180 (DA_RIVEDERE «Oggetti»). Completa D174.
- L'uso di un oggetto può essere anche un miracolo. La sua potenza viene dalla Fede del personaggio che usa l'oggetto, con i suoi modificatori sulla potenza, come se lo invocasse lui; il grado è quello scritto sull'oggetto (D174).
- Chi usa l'oggetto non deve conoscere il miracolo né essere devoto al suo dio.

---

## D183 — Il grado scritto sull'oggetto vale per ogni uso; niente overcast da un oggetto

Scelta 2. Conferma.
- Il grado dell'uso vale per ogni abilità usata da un oggetto, non solo per gli incantesimi; vuoto vale 1.
- Un incantesimo lanciato da un oggetto non va mai in overcast.

---

## D184 — Un limite di consegne scritto sostituisce la consegna unica

Scelta 3. Precisa D173.
- Per un oggetto «una volta sola» è il predefinito; se il Master scrive sulla concessione un limite di consegne, vale quello.

---

## D185 — La consegna unica vale anche per le «Statistiche che dà»

Scelta 4. Precisa D173.
- Una riga di statistica non vincolata di un oggetto si dona una volta sola per definizione, come le concessioni.

---

## D186 — Per i requisiti conta ciò che l'oggetto ha già consegnato per sempre

Scelta 5. Precisa D177.
- Dal confronto con i requisiti si toglie solo ciò che vale finché si ha l'oggetto (le righe vincolate). Ciò che l'oggetto ha consegnato per sempre è del personaggio e conta.

---

## D187 — Un bonus scritto nell'editor di un oggetto nasce vincolato

Scelta 6. Precisa D172.
- Il bonus al volo («+5 Forza») di un oggetto è una passiva che l'oggetto concede: nasce vincolato, e il Master può scegliere «non vincolato».

---

## D188 — Si passa un oggetto a qualunque altro PG

Scelta 7. Precisa D180.
- Il giocatore può passare un oggetto del suo PG a qualunque altro PG, anche fuori dal gruppo.

---

## D189 — «Invulnerabile» ferma solo i danni

Punto non deciso di status (DA_RIVEDERE «D123–D132»). Conferma D130.
- Il comportamento «invulnerabile» vuol dire «non subisce danni». L'esecuzione non è un danno e non la ferma; la ferma il Salvavita.

---

## D190 — Ciò che applica una passiva non si smette

Punto non deciso di abilità, status e tempo (DA_RIVEDERE «D123–D132», punto 8). Precisa D124.
- «Smette volontariamente di mantenerlo» vale per ciò che mantiene un'abilità attiva (prolungata). Una passiva che si può spegnere è un'attiva prolungata: non sono la stessa cosa.
- Ciò che applica una passiva (un'aura) si toglie solo negli altri casi di D124 (l'origine muore, perde l'abilità, non è più insieme al portatore) o a mano dal Master.

---

## D191 — Il danno puro ignora ogni riduzione

Punto non deciso di modificatori (D121). Conferma il programma.
- Nessuna resistenza riduce il danno puro, nemmeno «ogni tipo di danno» né quelle fisse della scheda; ignora scudi, blocco e difesa.
- Ciò che lo aumenta vale: vulnerabilità e Marchio.

---

## D192 — Uno in scontro e l'altro no non sono insieme; la portata è un pezzo del bersaglio

Punto non deciso di tempo e durate (DA_RIVEDERE «D123–D132», punto 9). Precisa D126.
- Se uno dei due è in uno scontro e l'altro no, non sono insieme: uno status «finché l'origine lo mantiene» si toglie (D124).
- Pezzo nuovo, la **portata**: una passiva del portatore indica per id le abilità che lo raggiungono ovunque si trovi, anche quando non è insieme a chi le usa. Esempio: un PG diventa re e nomina cavalieri gli altri; il re ha l'abilità «Invoca», che una volta a settimana porta a sé i suoi cavalieri; i cavalieri hanno, dal titolo, la passiva «Convocabile», che indica «Invoca».
- La portata la porta il bersaglio, non l'abilità, e viene da una fonte come ogni passiva (D112).

---

## D193 — La formula di un effetto può leggere una statistica di chi lo usa

Punto non deciso di miracoli. Completa D113 («Smite»).
- Una formula di un effetto di qualunque abilità può leggere una statistica di chi la usa, indicata per id (Fede, Forza…), con un coefficiente. «Smite» è un'attiva il cui danno fisico cresce con la Fede.

---

## D194 — L'unità di conto resta la corona

Punto non deciso di oggetti (D161).
- Il valore di ogni oggetto è in corone; le altre monete hanno il loro valore in corone.

---

## D195 — Una richiesta che non si può più eseguire resta al Master

Punto non deciso di richieste. Conferma il programma.
- Se ciò su cui la richiesta agisce cambia o sparisce, la richiesta resta aperta e nulla cambia; il Master la rifiuta o l'accetta con modifiche. Le chiusure da sole restano quelle di D153 e D154.

---

## D198 — L'effetto a turno di una passiva agisce anche fuori dagli scontri

Punto non deciso di tempo e durate (DA_RIVEDERE «D112», punto 19). Estende D48 alle passive.
- Quando il Master fa passare il tempo fuori dagli scontri, l'effetto a turno di una passiva (danno o cura) scatta per il tempo trascorso, un turno alla volta, come per gli status: tanti scatti quanti turni ci stanno.
- Una passiva non scade: scatta finché il portatore la ha.

---

## D199 — Un effetto aggiunto a un miracolo può usare la potenza di quel miracolo

Domanda nata implementando D113 (varianti come fonti).
- Un effetto che un'abilità passiva aggiunge a un miracolo in uso (una variante, o qualunque passiva che aggiunge effetti) può avere come base la potenza di quel miracolo.

---

## D200 — I tipi di danno ammessi in un miracolo

Domanda nata implementando D113. Precisa D41.
- Il tipo di danno di un miracolo, e degli effetti che le sue varianti aggiungono, si sceglie quando lo si scrive e resta quello scritto.
- Si sceglie solo fra i tipi ammessi dal dio del miracolo: i tipi di sistema (fisico, magico, puro), le sfere, il dominio del dio e tutto il ramo che ne deriva. Non i domini fratelli né ciò che deriva da loro.
- Esempio: un dio della luce concede danno di luce e dei domini derivati dalla luce, non di un dominio fratello.

---

## D201 — L'immunità è un comportamento di una passiva

Domanda 1 del pacchetto A (DA_RIVEDERE «Già deciso, pacchetto A»). Conferma la scelta 3303.
- L'immunità a uno status si scrive come un'abilità passiva con l'elenco degli status.
- Uno status che rende immuni lo fa concedendo quella passiva. Uno status non porta un'immunità sua.

---

## D202 — Fuori dagli scontri agiscono tutte le passive del portatore

Domanda 2 del pacchetto A. Completa D198.
- Quando uno status si applica fuori da uno scontro (a mano, da una concessione, alla scadenza) o il tempo fa scattare un danno o una cura a turno, agiscono tutte le passive del portatore, come in scontro: resistenze, riduzioni, immunità e le altre.
- Supera la scelta 3303 nella parte «fuori da uno scontro solo l'immunità».

---

## D203 — Diventare immuni toglie lo status che si ha già

Domanda 3 del pacchetto A. Completa D4 e D41.
- Chi diventa immune a uno status se lo vede togliere, con i suoi derivati, appena l'immunità comincia a valere.

---

## D204 — Le cariche si contano copia per copia

Domanda 4 del pacchetto B. Precisa D166 e D179.
- Un oggetto con cariche sull'istanza non si impila: ogni copia è un'istanza con le sue cariche.

---

## D205 — Una creatura guarisce da sola, con i dati della sua specie

Domanda 5 del pacchetto B. Precisa D15 e D29.
- Ogni esemplare vivo vive il tempo che passa e rigenera da sé, anche fuori dal gruppo dei PG e senza che il Master lo scelga. Un boss lasciato a metà non resta a metà.
- Massimi e rigenerazione vengono dai dati della specie nel bestiario, con le formule di tutti, non dall'ultimo scontro.
- **Da progettare**: oggi la specie ha solo livello e rarità (D68). Quali dati ha la specie (statistiche o massimi) e come crescono con livello e rarità si decide in un passo suo. Fino ad allora vale la scelta 3352 (il massimo dell'ultimo scontro).

---

## D206 — Una voce che non si dà a un personaggio si propone per il catalogo

Domanda 6 del pacchetto B. Conferma la scelta 3381.
- Un giocatore può proporre al Master una voce che non si dà a un personaggio (una specie, una sfera, un contesto, una categoria) senza indicare un suo PG.

---

## D207 — La statistica di chi usa è un moltiplicatore

Domanda 1 del pacchetto C. Conferma D193.
- Valore × coefficiente × statistica. Con la statistica a 0 l'effetto vale 0.

---

## D208 — La statistica moltiplica anche le basi «arma» e «incantesimo»

Domanda 2 del pacchetto C. Completa D193.
- Il moltiplicatore della statistica si può aggiungere anche alle basi «arma» e «incantesimo», sopra il loro moltiplicatore fisico o magico.

---

## D209 — Miracoli analoghi: contratto

Domanda 3 del pacchetto C. Completa D200.
- I miracoli sono esclusivi di un dio; dei diversi hanno miracoli simili, che fanno la stessa cosa per vie diverse (per esempio le cure).
- **Contratto**: un legame fra miracoli analoghi di dei diversi. Cambiando il dio, il miracolo diventerà il suo analogo dell'altro dio. Chi assegna i legami (il Master o un assistente) si decide dopo.
- Fino ad allora vale la scelta 3481: cambiare il dio di un miracolo con uno che non ammette il suo tipo di danno è rifiutato.

---

## D210 — La potenza del miracolo va solo agli effetti aggiunti

Domanda 4 del pacchetto C. Conferma D199.
- Hanno la potenza del miracolo in uso gli effetti che una passiva aggiunge alla sua azione («al lancio», rider, «dopo un'abilità»). Un innesco («quando vieni colpito», «a inizio turno») no: lì l'effetto con base potenza vale 0.

---

## D211 — Una variante che concede un'abilità già nel catalogo non si ricontrolla

Domanda 5 del pacchetto C. Precisa D200.
- Il controllo dei tipi di danno del dio vale per ciò che la variante di un miracolo scrive. Se il Master le fa concedere un'abilità già nel catalogo, è una sua scelta e non si ricontrolla.

---

## D212 — Insieme e portata non decidono i bersagli

Domanda 6 del pacchetto C. Conferma D192.
- «Insieme» e la portata decidono solo se ciò che un'abilità mantiene resta. Non limitano né aprono i bersagli.

---

## D213 — Una passiva con condizione d'uso agisce solo usando

Domanda 7 del pacchetto C. Conferma D112.
- Una passiva con una condizione d'uso non dà portata e, fuori da un'azione, non fa scattare danni o cure a turno.

---

## D214 — Fuori dagli scontri scattano anche gli inneschi delle passive

Domanda 1 del pacchetto D (DA_RIVEDERE «Già deciso, pacchetto D»). Completa D202.
- Fuori dagli scontri (uno status applicato a mano o da una concessione, alla scadenza, il tempo che fa scattare un danno o una cura a turno) scattano anche gli inneschi delle passive del portatore, come in scontro: «quando vieni colpito», una soglia di vita e gli altri.

---

## D215 — Lo scudo di una passiva speso fuori dagli scontri resta speso

Domanda 2 del pacchetto D. Completa D202.
- Ciò che una passiva consuma fuori dagli scontri (uno scudo, un uso) si salva come in scontro, e torna solo con la sua ricarica.

---

## D216 — Un'immunità con condizione d'uso toglie lo status mentre vale

Domanda 3 del pacchetto D. Completa D203 e D213.
- Un'immunità data da una passiva con una condizione d'uso, mentre vale (durante l'azione), toglie lo status già addosso e i suoi derivati, come ogni immunità (D203).

---

## D217 — Uno status che è un tratto resta, anche diventando immuni

Domanda 4 del pacchetto D. Precisa D203.
- Uno status legato a una fonte (un tratto) resta finché si ha la fonte, anche se il portatore diventa immune; l'immunità ne ferma gli effetti, compreso il danno.

---

## D218 — Le copie di una pila divisa partono con tutte le cariche

Domanda 5 del pacchetto D. Precisa D204.
- Quando una pila si divide in copie perché l'oggetto riceve cariche, ogni copia parte con tutte le sue cariche.

---

## D219 — Lo scudo di una passiva è uno solo, in scontro e fuori

Domanda 1 del pacchetto E (DA_RIVEDERE «Già deciso, pacchetto E»). Completa D215.
- Uno scontro comincia con lo scudo che resta, speso fuori compreso, e salva ciò che spende. Lo scudo torna solo con la sua ricarica.

---

## D220 — Il danno di uno status senza autore fa scattare solo «quando vieni colpito»

Domanda 2 del pacchetto E. Precisa D214.
- Quando non si sa chi ha messo uno status, il suo danno fa scattare solo gli inneschi di chi lo subisce («quando vieni colpito», soglia di vita). Il portatore non conta come chi colpisce: niente «quando colpisci».

---

## D221 — «Inizio turno» e «fine turno» solo in scontro

Domanda 3 del pacchetto E. Conferma.
- Gli inneschi «a inizio turno» e «a fine turno» scattano solo in scontro, dove ci sono turni; il tempo che passa fuori dagli scontri non li fa scattare.

---

## D222 — Senza autore nessuno uccide

Domanda 1 del pacchetto F (DA_RIVEDERE «Già deciso, pacchetto F»). Conferma la scelta 3611; precisa D220.
- Se uno status di cui non si sa chi l'ha messo uccide il portatore, nessuno ha ucciso: «quando uccidi» non scatta.

---

## D223 — Uno status applicato a chi lo ha come tratto vive a parte

Domanda 2 del pacchetto F. Conferma la scelta 3631.
- Lo stesso status applicato a chi lo ha già come tratto nasce come istanza a parte: il tratto resta com'è, l'altro vive e scade per conto suo, e agiscono tutti e due. Esempio: un troll con «Rigenerazione» di razza riceve «Rigenerazione» da un chierico per un minuto; per quel minuto curano tutte e due.

---

## D224 — Un solo gesto: chi usa quale abilità su quali bersagli, stimato o applicato

> Divisa nel riordino del 10/12/2026: **D224-T** in [DECISIONI_TECNICHE.md](DECISIONI_TECNICHE.md).

Richiesta dell'autore dopo l'analisi del nucleo del motore ([NUCLEO_MOTORE.md](NUCLEO_MOTORE.md)).
- Esiste un'operazione sola, senza interfaccia: *chi* usa *quale abilità* su *uno o più bersagli*, con un interruttore **stima / applica**. Applicata, calcola il danno e applica ai bersagli status e difese.
- Chi agisce e i bersagli sono voci di un'unica lista di entità: PG, PNG, esemplari di creature, bersagli «a voce».
- Il Master vede tutto il catalogo e può far agire chiunque; un giocatore vede la lista del suo PG e agisce con lui. È un filtro della stessa lista, non una strada a parte.
- Lo scontro strutturato (turni, più combattenti, storico, «Annulla») è uno strato facoltativo sopra l'operazione, mai un requisito.

---

## D225 — Le rettifiche dirette sono solo del Master, e provvisorie

Richiesta dell'autore dopo l'analisi del nucleo del motore.
- Dare o togliere in modo piatto punti di qualsiasi risorsa è una **rettifica**: solo il Master, senza regole in mezzo (né scudi né difese: il numero è quello deciso al tavolo), scritta nel registro come rettifica del Master.
- I pulsanti «Danno», «Cura» e «Spendi» della plancia spariscono: un colpo si dà con un'abilità (D224), un numero con la rettifica. Il giocatore non cambia a mano le sue risorse.
- Quando il sistema sarà blindato la rettifica si toglierà.

---

## D226 — La ricarica è una sola, dentro e fuori dallo scontro

Domanda 2 dell'analisi del nucleo. Completa D219.
- Lo scontro non tiene una copia delle ricariche: le rilegge a ogni azione e scrive ciò che cambia. Il tempo passato fuori e una ricarica finita fuori valgono anche nello scontro aperto.
- «Nuovo scontro» e la morte azzerano ancora le ricariche a turni, come oggi.

---

## D227 — La posizione cambiata da un'abilità torna sulla plancia

Domanda 3 dell'analisi del nucleo.
- La posizione è del personaggio: la sceglie la plancia e la cambia anche un'abilità; ciò che il motore cambia torna sulla plancia.

---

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

> **Precisata da D468, D482 e D484.** L'orologio resta l'ora del mondo, che il Master muove; ogni PG ha in più il suo presente. La scadenza di una missione presa da un PG si legge al suo presente.

- La campagna ha un'ora di gioco; le scadenze dei finali si leggono da lì, uguali per tutti.
- **Contratto**: un calendario unico (giorni, mesi, stagioni).

---

## D262 — Le ricompense si consegnano

- Alla chiusura le ricompense vere arrivano davvero: a ciascuno di chi incassa, e quelle «una sola» al capogruppo.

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

> **Precisata da D726.** La campagna vera, online, comincia dal giorno 0.

- Lo zero dell'orologio della campagna è l'apertura dell'MMO nella finzione; oggi si è al giorno 100 circa. Il Master può regolarlo, con un avviso sulle scadenze che sposta. Il calendario (D261, contratto) leggerà da qui.

---

## D270 — «Annulla» riporta indietro anche l'orologio

> **Precisata da D469.** «Annulla» riporta indietro, oltre all'orologio, solo i presenti di chi era nello scontro.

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

> Divisa nel riordino del 10/12/2026: **D275-T** in [DECISIONI_TECNICHE.md](DECISIONI_TECNICHE.md).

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
> **Precisata da D724.** Produce e cerca anche un luogo solo.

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

---

## D328 — Il proprio dominio si legge; quello degli altri con le abilità

- Il giocatore legge le statistiche del dominio del proprio PG. Leggere i domini degli altri (regni, PG, PNG) verrà più avanti da abilità di lettura, dentro la percezione graduale (D243, D308): contratto.

Disegno di reputazione e gilde con l'autore (02/12), con una mossa TRIZ (unire). L'autore: «Che cosa sono gli Stati se non delle grandi bande di ladri? Perché anche le bande dei briganti che cosa sono se non dei piccoli Stati?» (Agostino).
- **Visione** (D354): è un caso del pezzo unico «chi ha visione su cosa, e perché».

---

## D329 — Una sola entità per regni, associazioni, casati e party

- Un regno, una gilda (un'associazione), un casato e un party sono la **stessa entità** con un **tipo**. I pezzi valgono per tutte: seggi e chi sceglie, possedimenti, relazioni, inneschi, storia, titolare e destinatario di missioni, reputazione verso di lei. Ciò che un tipo non ha è un pezzo che manca (un'associazione non ha popoli né culti; un party non ha seggi), non un caso speciale (D112, D119).

---

## D330 — Le associazioni e i loro ranghi

- Le gilde si chiamano **associazioni**. Un PG o un PNG può stare in più associazioni; in ognuna ha un **rango**, che è un pezzo dell'associazione (Apprendista, Membro, Maestro…). I ranghi più alti possono essere seggi (il Capo della gilda). Una gilda di giocatori è esclusiva per i giocatori; una gilda mercantile di Valheim può non esserlo (D331).

---

## D331 — I limiti li imposta il Master

- Su un'associazione, o sul suo tipo, il Master imposta: **esclusiva per tipo** (si sta in una sola associazione di quel tipo, nelle altre sì), **requisiti d'ingresso** (cittadinanza, razza, livello minimo, un titolo, una classe; il Master può forzare l'ingresso), **numero di membri**, anche per rango (un solo Gran Maestro, dieci Maestri).

---

## D332 — Il party è un'associazione

- Il party (il gruppo D125, chi viaggia insieme) è un'associazione di un tipo esclusivo, con il capogruppo (D251) come rango. Tutto ciò che oggi accetta un gruppo (titolare e conoscenza delle missioni, chi elegge un seggio, alleati e «insieme» fuori dagli scontri) accetta un'associazione.

---

## D333 — Reputazione di un PG verso un'entità

- La reputazione è di un PG verso un'entità, per id: un regno o un'altra associazione, un PNG, un dio. Il «tipo» di oggi (Regionale, Gruppo, PNG, Cosmica) non si scrive: viene da chi è il bersaglio.

---

## D334 — Scala e fasce per tipo di bersaglio

- La portata e le fasce con il loro nome (Ostile, Neutrale, Amico, Venerato…) sono un pezzo del catalogo per tipo di bersaglio; l'etichetta emerge dal valore. Il Master cambia le fasce, non la riga.

---

## D335 — Da dove cambia la reputazione

- La reputazione cambia per **rettifica del Master** (con il motivo, e ne resta la storia), per **ricompensa di missione** (un finale o un obiettivo dà o toglie reputazione verso il committente o un'altra entità) e per **inneschi**. Non per effetto di un'abilità.

---

## D336 — Il giocatore vede fascia e numero

- Della propria reputazione il giocatore vede la fascia e il valore esatto.

Dall'Eclissi, la gilda di Eric (02/12, [allegati/eclissi.md](allegati/eclissi.md)):
- **Visione** (D354): è un caso del pezzo unico «chi ha visione su cosa, e perché».

---

## D337 — Un'organizzazione può stare dentro un'altra

- Un'organizzazione ha un **contenitore** facoltativo, un'altra organizzazione, come un possedimento dentro una città: i party dei capi party dentro l'Eclissi, una gilda dentro un regno. È un pezzo, valido per ogni tipo (D329, D119).

---

## D338 — Il rango in un'altra organizzazione si dà a mano

- Far parte di un'organizzazione non dà da solo un rango in un'altra: i «Gentili dell'Eclissi» sono un rango di Mysteria che il Master assegna membro per membro.

---

## D340 — Il Maleficium, un dominio senza dio

- **Maleficium** è un dominio radice, fuori dall'albero degli dei: nessun dio lo ha e non deriva da nessun dominio. Avere un dio è un pezzo che a un dominio può mancare (D119), non un'eccezione. È l'origine dei malefici: il danno magico che non viene da una sfera né da un dominio divino (le streghe, alcuni incantatori) è danno del Maleficium.

---

## D341 — Una maledizione è uno status che nasce dal Maleficium

- Una maledizione è uno **status** del ramo «Maledizione», che nasce dal Maleficium. Come ogni status può essere nascosto (D53), dare modificatori e abilità (D113): generalmente fa male, ma concede anche bonus inaspettati. Non dipende da sfere né da domini divini. La tab Maledizioni della scheda mostra gli status di quel ramo che il PG ha addosso.

---

## D342 — Una maledizione resta finché non la toglie chi toglie le maledizioni

- È un male (polarità cattiva), ma persistente: **non scade, non la toglie il riposo né la morte, e non la toglie un «dissolvi» generico**. La toglie solo ciò che toglie le maledizioni: il Master a mano, un'abilità o un miracolo che rimuove il ramo Maledizione (la Purificazione), una missione (un finale o un obiettivo che toglie uno status). Sono flag del ramo, che ogni maledizione eredita.

---

## D344 — Un famiglio è un esemplare legato

- Un famiglio è un **esemplare** di una specie del bestiario, come le creature degli scontri, legato al PG dallo status permanente «Legame» (D123). Può stare nel party (D332). Nessuna entità nuova.
- Anche **cavalcature** ed **evocazioni** sono esemplari legati: «cavalcabile» è un pezzo della specie; un'evocazione vive finché dura l'evocazione.

---

## D345 — La specie ha statistiche base e crescita

- Una specie ha le **statistiche** a un livello di riferimento e **quanto crescono per livello**. HP, MP, SP e rigenerazione dell'esemplare escono dalle formule di tutti, come per un PG (risponde a D205: niente più massimo dell'ultimo scontro).
- La **rarità moltiplica la crescita**: ogni rarità ha un moltiplicatore nel catalogo, che il Master cambia.

---

## D346 — Le abilità di un famiglio

- Un esemplare riceve le abilità della specie e può **possedere abilità sue** che crescono di livello come quelle di un PG (un pezzo che oggi alle creature manca; supera la scelta 213).
- *Precisata da D546* (vale anche per i mostri nemici, con gli status).

---

## D347 — Il famiglio sale di livello da sé

- Un esemplare legato ha la sua **esperienza** e sale di livello da sé; il Master può rettificare.

---

## D348 — In scontro lo muove il giocatore del padrone

- Il famiglio entra nello scontro con il PG ed è il giocatore del padrone a dargli gli ordini; il Master può sempre intervenire.

---

## D350 — Quanti pet controlla un PG: un valore del PG

- Il numero massimo di pet legati è un **valore del PG** (il controllo), non una regola fissa: di base 1; l'Allevatore parte da 6; cresce con le statistiche (Autorità, empatia animale…) o con la passiva di un'abilità. Emerge da formule e modificatori come ogni valore derivato (D112, D119): nessun caso speciale per classe.
- È lo stesso limite per possedere e per controllare: così il numero di entità in uno scontro è ancorato al controllo di chi le porta.

---

## D351 — I pet agiscono nel turno, sotto il comando del giocatore

- Un pet è un'entità a tutti gli effetti: agisce nel suo turno sotto il comando del giocatore del padrone (D348). Abilità come «Comando: Attacca» danno al pet bonus di coordinamento con il padrone: sono abilità del padrone che hanno per bersaglio i propri pet.

---

## D352 — Le stalle: affidare un pet

- Un pet si può **affidare** a una stalla (o simile): mentre è affidato non conta nel controllo; per **reclamarlo** il padrone deve avere posto.

---

## D353 — Il legame è una risorsa che vede il Master

- Ogni pet ha il suo **legame** con il padrone: una risorsa. La vede solo il Master, salvo abilità specialistiche che ne permettono la visione (percezione graduale, D243, D308).
- Un legame alto può rendere un pet **permanente anche oltre il limite** di controllo.

- **Visione** (D354): è un caso del pezzo unico «chi ha visione su cosa, e perché».

---

## D354 — Un pezzo solo: chi ha visione su cosa, e perché

> **Precisata da D587.** Ciò che la visione lascia passare a un incontro resta al PG come ricordo.
> **Precisata da D591 e D592.** Ciò che si sa da un altro è un ricordo con la sua data, e può essere falso; il Master dà un permesso o una notizia.
> **Precisata da D578.** Per il paradosso un fatto futuro saputo da un altro non vale come visto.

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

---

## D359 — Sciogliere un party lo archivia

- Come ogni organizzazione: un party sciolto si **archivia** (esce dagli elenchi, la storia e i membri passati restano), non si cancella.

---

## D361 — Togliere una maledizione sola

- Un'abilità o un miracolo può togliere il **ramo** intero («Maledizione», tutte) oppure **una maledizione precisa**, scelta per id. Nessun caso speciale: è lo stesso pezzo «rimuovi status» con un bersaglio più stretto.

---

## D363 — Il Maleficium è un dominio come gli altri

- Nessuna regola sua: resistenze e chi lo infligge si danno con i pezzi di sempre (modificatori, abilità, status).

---

## D364 — Il controllo dei pet cresce con l'Autorità e con i pezzi dati

- Il controllo (D350) ha una **formula** che lo fa crescere con l'**Autorità** (regola del Master, modificabile come le altre formule), più i modificatori dati da classi, passive, titoli (l'Allevatore parte da 6). Nessuna formula sul livello.

---

## D366 — Il giocatore rinomina il suo pet

- Il giocatore cambia **solo il nome** dei propri esemplari legati; livello, EXP e abilità restano al Master.

---

## D368 — Le etichette sono voci del catalogo, e l'editor delle meccaniche sceglie ogni voce per id

> Divisa nel riordino del 10/12/2026: **D368-T** in [DECISIONI_TECNICHE.md](DECISIONI_TECNICHE.md).

- Un'**etichetta** («Proiettile», «Fuoco») è una voce del catalogo con id, nome e altri nomi, come gli status: nell'editor si sceglie dall'elenco o si crea al volo come abbozzo (D6). Rider e «dopo un'abilità con #etichetta» la confrontano per id. Un'etichetta che è una sfera o un dio resta quella voce, come oggi.

---

## D369 — I dadi del tavolo dei giocatori sono una regola del Master

> Divisa nel riordino del 10/12/2026: **D369-T** in [DECISIONI_TECNICHE.md](DECISIONI_TECNICHE.md).

- Un giocatore può dare i propri tiri (i dadi veri del tavolo) solo se il Master lo permette: la regola sì/no «Dadi del tavolo dei giocatori» (`dadi_del_tavolo`), seed **sì**, così il tavolo non cambia. Con «no» i tiri li fa il server e un giocatore che li manda riceve un rifiuto. Il Master può sempre dare i tiri. Vale per il gesto, «Usa» di un'abilità o di un oggetto, l'azione e la reazione dello scontro.

---

## D370 — Un legame è di chi lo prova

L'autore (03/12, guardando la mappa dei legami di un giocatore): «Lock così come qualsiasi altro PG non deve poter vedere i legami altrui; la tab completa dei legami deve poterla vedere solo il Master.»

- Un legame lo vedono **solo chi l'ha scritto** (il PG nella cui mappa sta) **e il Master**. Vale anche per i legami del Master e anche quando il legame punta al PG di un altro giocatore: Lock non sa che Eric lo odia.
- Il Master può **rivelare** un legame a PG scelti (è la fonte «il Master rivela» di D354); a tutti insieme no. Spariscono «visibile a tutti» e l'impostazione di chi vede i legami nuovi.
- La mappa completa è solo del Master; il giocatore vede la mappa del proprio PG.
- È un caso di D354: quando la visione sarà un pezzo solo, `visibile_a` diventa una sua riga. Scelte tecniche 4910–4914.

---

## D371 — La visione: lettura contro furtività, compagni, alleati, organizzazioni

> **Precisata da D593.** Un'organizzazione ha anche un archivio; chi esce tiene ciò che ha già letto.

L'autore (03/12), sullo studio di D354 ([STUDIO_VISIONE.md](STUDIO_VISIONE.md)): si fa D354 **intero**.

- Senza visione, di un PNG o di una creatura il giocatore vede la vita come **stato a parole** (Illeso, Ferito, Gravemente ferito, A terra), mai il numero; nel pannello «Come è calcolato» i **passi suoi**, quelli che nominano valori del bersaglio senza numeri; nel registro **il danno o la cura che ha fatto** resta.
- **Soglia fissa**: lettura e furtività sono due derivate di ogni portatore; se la lettura di chi guarda è almeno la furtività di chi è guardato, la percezione dà il suo grado pieno, altrimenti un grado sotto. Niente dadi.
- **Compagni del gruppo** (D125): se ne vedono le risorse esatte, non statistiche né scheda. Degli altri PG il minimo (nome, fascia, stato a parole). Un PNG o un esemplare nel gruppo vale come un compagno; il proprio famiglio si vede per intero.
- **Chi guarda è un PG** (o un PNG, un esemplare): un giocatore con più PG non somma ciò che sanno.
- **Un'organizzazione è un osservatore**: una visione data a lei vale per ogni membro finché ne fa parte.

---

## D372 — Percepire, celare, Analisi: le formule e i casi della visione

> **Precisata da D714.** Uno status messo su un oggetto si scopre con la Lettura.
> **Precisata da D717.** Anche le routine si percepiscono, ma solo di chi si incontra; Analisi non le mostra.

L'autore (03/12), sul passo 3 di D354:

- **Lettura = 10 + INT/10, furtività = 10 + DEX/10**: due derivate di ogni portatore, con i valori di partenza (10 e 10) che il Master cambia come quelli di ogni derivata.
- **Celare abbassa la partenza**: chi ha la passiva fissa con che grado gli altri vedono quel suo dato; chi lo percepisce con lettura pari o superiore alla sua furtività lo vede lo stesso; il Master sempre.
- **Analisi rivela solo a chi la usa**: chi la lancia vede intero il bersaglio finché dura lo status «Rivelato»; nessun altro. Il registro dice solo che è analizzato.
- **Gli status nascosti (D53) restano del Master**: nessuna percezione li scopre; si mostrano come oggi.

---

## D373 — Il narrativo nella visione: legami, missioni, regni

> **Precisata da D596.** Fra sapere e non sapere c'è un grado in mezzo: sapere che esiste.

L'autore (04/12), sul passo 4 di D354:

- **Ciò che è pubblico è il grado di partenza del dato**: una missione pubblica (D250) e una relazione fra regni pubblica (D308) le sanno tutti; il Master può negarle a un PG o a un'organizzazione («tutti tranne lui») o rivelarne una segreta a chi sceglie, con la visione.
- **Le copie della condivisione restano** (D267, D274): la copia di obiettivi e finali è lo stato della nuova partecipazione, non conoscenza; un elemento che chi condivide non conosce arriva ancora come segreto. Solo «chi conosce cosa» passa alla visione.
- **Si guarda con un PG scelto** (D371): la pagina delle missioni e quella dei regni guardano con un PG; senza PG indicato il server usa il primo PG del giocatore, mai l'unione di ciò che sanno i suoi PG.

---

## D375 — I famigli, passo 2: in campo, stalle, legame, morte

L'autore (04/12), sul passo 2 dei famigli (D348, D351–D353, D365):

- **In campo li chiama il giocatore**: durante lo scontro, nel turno del suo PG, chiamare o ritirare un pet costa **l'azione bonus**; il pet entra nell'ordine dopo il padrone e agisce dal suo turno, comandato dal giocatore (il Master può sempre). Nessun pet entra da solo.
- **Uno alla volta**: quanti pet un PG può avere in campo insieme è un **valore del PG**, di base 1, che le abilità (attive o passive, es. «Comando Incrociato») alzano come ogni valore modificabile. Il controllo (D350) resta il limite dei legami.
- **La stalla è un luogo del mondo**: è una possibilità di un **possedimento** (se la sede dell'Eclissi ha una stalla, può tenere dei pet). Il giocatore affida e reclama i pet del suo PG, per ora senza costo (il prezzo è un contratto della mappa del denaro, [STUDIO_DENARO.md](STUDIO_DENARO.md)); il Master può sempre. Affidato, il pet non conta nel controllo; per reclamarlo serve posto.
- **Il legame è una risorsa 0–100** (D353): parte da un valore di partenza e la cambiano il Master, le abilità e gli status, come ogni risorsa; nessun aumento automatico. Sopra una soglia il pet non conta nel controllo. Partenza e soglia sono regole del Master.
- **A 0 HP il pet muore**, subito (non va a terra come un PG), e **resta legato** finché il Master non scioglie il legame; si può resuscitare.

---

## D376 — I famigli, passo 2: il modello

> Divisa nel riordino del 10/12/2026: **D376-T** in [DECISIONI_TECNICHE.md](DECISIONI_TECNICHE.md).

L'autore (04/12), sulle scelte di modello di D375:

- **Qualunque stalla con posto**: il giocatore affida a una stalla qualsiasi con posti liberi; chi tiene il possedimento non deve acconsentire (il prezzo arriverà con il denaro).
- **Il legame non lo vede nemmeno il padrone**: è un dato della visione con partenza «niente» per tutti; lo mostrano un'abilità che percepisce o il Master che rivela.
- **Tre passi**: (1) il pet in campo e la morte, (2) le stalle, (3) il legame.

---

## D377 — Il legame: una risorsa che solo il percepire e il Master mostrano

L'autore (04/12), sul terzo passo di D376:

- **Il legame è una risorsa del catalogo** («Legame», massimo 100, nessuna rigenerazione) che ogni pet legato possiede come HP e MP: abilità, status e Master la cambiano con i pezzi che ci sono già; sciolto il legame, la riga si toglie.
- **Il campo «legame» della visione**, con partenza nulla: lo coprono solo un'abilità che percepisce quel campo, il Master che rivela e saperlo da un altro. Né l'essere padrone (il famiglio «intero», D371), né i compagni di gruppo, né Analisi lo mostrano.

---

## D378 — Le abilità di comando: il bersaglio «i propri pet»

L'autore (04/12), su D351:

- Un effetto può avere per bersaglio **i propri pet**: solo gli esemplari legati a chi usa l'abilità. In scontro quelli in campo; fuori dallo scontro quelli che sono con il padrone (non affidati a una stalla).
- **Senza pet raggiungibili l'abilità si rifiuta** («nessun pet da comandare»): non si usa e non costa.
- **Le evocazioni non sono pet**, ma un **talento** può estendere le abilità di comando anche alle evocazioni (una classe fra evocatore e domatore): è un comportamento di un'abilità passiva, «comanda le evocazioni».

---

## D379 — Il calendario: una lettura dell'orologio, eventi, porzioni, il tempo per tutti

> **Precisata da D472.** Il calendario di un PG legge il suo presente; quello del Master legge l'orologio.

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

> **Precisata da D693.** Conta anche l'uso di un'abilità senza meccanica.
> **Precisata da D695.** L'esito resta nel calendario; sapere della routine non è sapere com'è andata.
> **Precisata da D699.** Un manuale insegna fino a un grado, poi è finito.
> **Precisata da D702.** Per un libro il rendimento cala con quanto gli resta da insegnare, non con le ripetizioni.
> **Precisata da D703.** Chi cade durante una routine resta a terra a quell'ora.
> **Precisata da D706.** Una specie ripetuta rende meno per la differenza di livello, non per quante se ne sono vinte.
> **Precisata da D707.** Che cosa si caccia e a che livello lo dice il terreno di caccia.
> **Precisata da D711.** Una routine può avere pet e compagni a caccia, e fermarsi quando un pet va giù.
> **Precisata da D717.** Una routine si scopre incontrando chi la fa, o con uno status che la mostra.

L'autore (04/12), sullo studio delle routine ([STUDIO_ROUTINE.md](STUDIO_ROUTINE.md)):

- Una **routine** è un ciclo di gesti (D224) in un contesto, con una durata, che occupa l'agenda del PG sul calendario (D379): una tantum (una macro) o ricorrente. Il giocatore la imposta nei tempi morti; si risolve quando l'orologio passa sopra di lei o quando il PG si legge di nuovo.
- **Il Master approva il modello di una routine la prima volta**, poi le ripetizioni non chiedono più. Tempo, risorse spese, usi contati, esperienza e bottino si applicano da soli; il **progresso delle abilità resta una proposta** che il Master accetta in blocco (D66).
- **Il rendimento decrescente si conta sulla fonte**: quel manuale, quella specie di mob (poi quel luogo). Cambiare preda o libro lo ripristina.
- **Il combattimento si risolve a quanti**: un mob alla volta, esemplare vero della sua specie, con i dadi del server, esperienza e bottino al momento in cui è sconfitto, risorse che restano spese; condizioni di stop prima della morte.
- **Una routine si può scoprire**: è un fatto del PG nella visione (D354), con partenza nulla; la scoprono le abilità che percepiscono, il Master che rivela, saperlo da un altro.

---

## D382 — Il calendario, passo 2: che cosa vede un PG del tempo

L'autore (04/12), sul passo 2 dello studio del calendario ([STUDIO_CALENDARIO.md](STUDIO_CALENDARIO.md)):

- **La visione si estende**: gli inneschi, i seggi (il mandato), i vassallaggi, gli eventi della storia dei regni, gli eventi della reputazione e le posizioni dei possedimenti diventano dati del narrativo (D373), sì/no come missioni e relazioni. Il Master ne rivela o ne nega uno alla volta; il resto lo dice il grado di partenza.
- **Un PG sa da sé ciò di cui è parte**: i suoi vassallaggi (da signore o da vassallo) e i loro contratti, il seggio in cui siede, gli spostamenti dei suoi possedimenti e la storia che li tocca, i cambi della sua reputazione; e **gli inneschi del suo PG**.
- **Tutto il resto parte nascosto**: la fine dei mandati degli altri, la storia del suo regno, gli inneschi del Master. Il Master li rivela quando vuole.

---

## D383 — Il calendario, passo 3: gli eventi

L'autore (04/12), sul passo 3 dello studio del calendario ([STUDIO_CALENDARIO.md](STUDIO_CALENDARIO.md)):

- **Un evento è un innesco** (D358) con l'azione «evento»: ora, ricorrenza, visione e calendario sono quelli dell'innesco. Ha in più **una durata** facoltativa (dura dal… al…) e può essere **del mondo**, senza un proprietario (la Guerra della Primavera, un festival).
- **Quando l'orologio passa sopra un evento non succede niente**: è una nota sul calendario, che diventa passata o in corso. Il Master può segnare un suo evento **«avvisami»**: allora scattato è un avviso da registrare, come gli altri inneschi.
- **Il giocatore propone un evento del mondo** con una richiesta; accettata, l'evento nasce del mondo e **il PG che l'ha proposto lo conosce**. Agli altri lo rivela il Master.
- **Un evento del Master può essere pubblico**: come una relazione pubblica (D308) lo sanno tutti; il Master può negarlo a qualcuno.

---

## D385 — Il calendario, passo 5: i cicli che concedono

> **Precisata da D641.** Un evento che dura concede anche ai luoghi, e può essere di un luogo.

L'autore (04/12), sul passo 5 dello studio del calendario ([STUDIO_CALENDARIO.md](STUDIO_CALENDARIO.md)):

- **Un ciclo è un evento che ricorre e dura** (la luna piena: ogni 29 giorni, per una notte). Nessuna entità nuova: un evento, che ricorra o no, se ha una durata può concedere status e abilità mentre dura, e solo mentre dura.
- **A chi lo dice chi lo possiede**: un evento del mondo concede a tutti (i PG e i PNG), di un'organizzazione ai suoi membri, di un PG a lui.

---

## D386 — Il calendario, passo 5: gli eventi concedono anche agli esemplari

L'autore (04/12), sull'estensione agli esemplari di D385:

- **Un evento del mondo** concede a tutti gli esemplari **vivi**: i pet legati e anche i nemici nati da uno scontro o da un incontro della Forgia.
- **Ai pet arriva ciò che concede un evento di un'organizzazione o del PG** solo se il padrone ha **una passiva che lo estende**: un comportamento delle passive, «estende ai pet», da qualunque fonte (D112). Vale per gli eventi delle sue organizzazioni e per i suoi, e solo per i pet **che sono con lui** (non affidati a una stalla).
- **Le passive di un esemplare contano sulle sue statistiche**, concesse o sue.
- **Un esemplare riceve l'insight come un PG** la prima volta che una concessione vale per lui (D88, D95).

---

## D388 — Il calendario, passo 7: il tempo pigro

> **Precisata da D468 e D473.** Vale per PNG ed esemplari, non per i PG, che hanno un presente; chi li legge li porta al proprio presente, e toccarli dopo un altro PG più avanti è un contatto.

L'autore (04/12), sul passo 7 dello studio del calendario ([STUDIO_CALENDARIO.md](STUDIO_CALENDARIO.md)); chiude il residuo di D205 con D379:

- **Recupera chiunque sia rimasto indietro**: ogni PNG ed esemplare vivo che non ha vissuto il tempo del mondo lo vive riposando quando qualcuno lo legge, anche un membro del gruppo che il Master non ha scelto. Chi quel tempo l'ha già vissuto (scelto quando il tempo passa, o in uno scontro) non lo rivive. I PG restano come prima: vivono il tempo che il Master fa passare per loro.

---

## D390 — Le routine, passo R-1: che cosa torna in approvazione, i blocchi che si sovrappongono, il livello delle prede

> **Precisata da D707.** Il livello delle prede lo dice il terreno di caccia, non più la routine.
> **Precisata da D711.** Torna in approvazione anche chi va a caccia: pet e compagni.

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

---

## D392 — Il Grado X di una sfera porta a una teoria magica, non a una sfera nuova

L'autore (04/12). Corregge la Progressione («al Grado X il giocatore crea la propria sfera»):

- Al Grado X di una sfera nasce una **teoria magica**: un'applicazione specifica della materia (Aqua X → «Aqua: Flusso», tutto ciò che scorre, anche la magia). Nel programma è la specializzazione di fine ciclo (D32), con i suoi gradi.
- **Una teoria non avanza da sola**: il giocatore spiega il concetto dentro la sfera, ne ricava incantesimi o teorie e convince il Master, che concede gli avanzamenti (coerente con D66). Progettare il percorso di studio è parte del gioco.
- Il principio: la magia è libertà, le sfere si comportano come insiemi intersecabili.

---

## D393 — L'astrazione: un contratto di fine gioco, la memoria dei progenitori

L'autore (04/12):

- **Una sfera nuova nasce solo per astrazione.** Chi porta più sfere a convergere su un concetto (per ora almeno 3 o 4 teorie o specializzazioni sullo stesso tema, per esempio l'elettricità) può astrarsi e diventare quella sfera.
- **Il rituale non è definito**: c'è solo il contratto. Entra: la convergenza e i requisiti (da definire quando servirà). Esce, senza ritorno: la sfera nuova; chi si astrae sparisce dalla storia e dai ricordi dei mortali; le leggi del mondo cambiano retroattivamente.
- **I possessori**: diventa possessore della sfera nuova chi era investito nei suoi concetti, con un grado proporzionale all'investimento (come la crittografia, capita da chi conosceva i teoremi applicati).
- **La compatibilità** della sfera nuova: Forte con le sfere da cui è nata, Neutra con le altre finché il Master non decide.
- **La memoria**: nessun mortale ricorda un progenitore; lo si conosce solo studiando fonti e testimonianze, senza poterlo provare del tutto. Le divinità e le entità di scala mitica sono fuori dal ciclo e ricordano. Niente echi, coscienze residue o influenze della personalità dei progenitori.
- Spatium e Tempus hanno progenitori fuori dall'universo (Padre Tempo e Madre Spazio): conoscenza dell'autore, non del mondo.
- Nel programma, oggi, niente: l'astrazione non si costruisce finché non capita.

---

## D394 — L'apoteosi: il fine gioco orizzontale, lo stato di Apoteosi

> Divisa nel riordino del 10/12/2026: **D394-T** in [DECISIONI_TECNICHE.md](DECISIONI_TECNICHE.md).

L'autore (04/12). L'apoteosi non è più un incantesimo a dieci sfere:

- **Due fini gioco simmetrici.** Astrazione: verticale, si dà sé stessi e si diventa una sfera (codice aperto). Apoteosi: orizzontale, maestria ampia su molte sfere, si resta sé stessi e si sale a scala mitica o divina (codice di un'azienda, come i domini). Il «Grado Celestiale» della Progressione ne è l'aggancio.
- **Lo stato di Apoteosi** è il sintomo: uno status del catalogo, temporaneo, che il Master concede; mentre dura il backlash non può avvenire, perché porta i punti di rischio a 0. Nessuna regola speciale nel motore: è un modificatore come gli altri.
- **Niente tetto alle sfere di un incantesimo** (la libertà di D392): un incantesimo ha quante sfere vuole.
- *Punto aperto per l'autore.* Per D17 le `somma` si applicano dopo l'`imposta`: Apoteosi con «Concentrazione spezzata» (+3) dà 3 punti, il 30%. Se il backlash deve essere impossibile in ogni caso serve una regola in più.

---

## D395 — Il Mana sul grado, l'esito deciso dalla fascia, il tetto

> Divisa nel riordino del 10/12/2026: **D395-T** in [DECISIONI_TECNICHE.md](DECISIONI_TECNICHE.md).

L'autore (04/12). Chiude il punto aperto di D394 e sostituisce la scelta tecnica 5115 (la correzione del Master non metteva né toglieva lo status) e la 5114 (le reazioni senza backlash):

- **Il Mana si paga sul grado.** Il costo è la formula del costo dell'incantesimo al livello efficace = il più basso fra il livello richiesto e il grado minore del paradigma fra le sfere dell'incantesimo, minimo 1. Il livello richiesto decide ancora il backlash e il tetto dell'effetto. La bomba termobarica (Vis + Spatium + Ignis, richiesto 7) lanciata al Grado I costa come un incantesimo combinato di livello 1 (30), non 840. La Forgia e l'anteprima mostrano il costo che paga chi lancia.
- **La fascia decide l'esito dell'incantesimo**, come dato dello status della fascia: minore va a segno; moderato va a segno ridotto (seme ×0,5); maggiore, grave e catastrofico falliscono (nessun effetto sui bersagli). Il tiro del backlash si risolve prima degli effetti.
- **Gli effetti minimi delle fasce sono dati** che il Master cambia: minore un piccolo malus; moderato danno a chi lancia = gravità, più un malus; maggiore danno = gravità × 2 e un malus più lungo; grave danno = gravità × 3 e una cicatrice permanente (nessuna durata); catastrofico chi lancia va a terra. Il moltiplicatore del danno è un dato dello status; le durate restano quelle di prima.
- **Un'operazione nuova dei modificatori, il «tetto»**, nel calcolo unico (D17): si applica per ultima, vale per ogni bersaglio. Apoteosi usa «tetto 0» invece di «imposta 0»: il backlash non avviene nemmeno con «Concentrazione spezzata».
- **La protezione scala con l'intensità**: «Protezione dal backlash» toglie un punto per ogni intensità della sua concessione o istanza, con un fattore sulla riga (−1 × intensità), senza un caso a parte.
- **La correzione del Master corregge anche lo status**: cambiare «avvenuto» o togliere l'overcast mette, toglie o sostituisce lo status della fascia in una chiamata sola.
- **Anche le reazioni tirano il backlash**, con la stessa funzione.

---

## D396 — La teoria al Grado X è un nodo dell'albero della sfera, con i suoi gradi

> Divisa nel riordino del 10/12/2026: **D396-T** in [DECISIONI_TECNICHE.md](DECISIONI_TECNICHE.md).

> **Rivista da D428 e D429 (05/12).** La teoria non somma il suo grado a quello della sfera madre: lo prende in
> prestito (sfera X + teoria I → X) e si somma solo quando arriva anch'essa al X (XX); sfera XX fusa + teoria IV → XX.
> E il nodo concesso dalla specializzazione va via quando la specializzazione si toglie.

L'autore (04/12). Precisa D392 e D32:

- **La specializzazione di fine ciclo può concedere, in una richiesta sola, un nodo dell'albero dell'abilità che chiude il ciclo**: una skill che ne deriva (la teoria «Aqua: Flusso» sotto la conoscenza di Aqua), già del catalogo o creata lì, con i suoi gradi I–X. Nasce al grado I sotto l'istanza che chiude il ciclo ed è del personaggio: sale con i gradi che il Master concede (D66). È il ramo di quel ciclo (un ramo per ciclo).
- **Lanciando con la teoria, il suo grado è il grado padroneggiato della sfera madre più i gradi della teoria**: una teoria al Grado I sotto una sfera a X vale 11, e non dà overcast su un incantesimo di livello 10. Con il nodo fuso di D100 (due cicli, XX) la teoria al Grado I vale 21.
- Nessun caso per nome: vale per ogni nodo di un albero di sfera scelto nel paradigma (D10), con gli antenati padroneggiati.

---

## D397 — Il Mago nasce con Vis e il Dardo arcano

> Divisa nel riordino del 10/12/2026: **D397-T** in [DECISIONI_TECNICHE.md](DECISIONI_TECNICHE.md).

L'autore (04/12):

- **La classe «Mago» concede alla creazione**, con concessioni come le altre (D80, non vincolate): la conoscenza di **Vis al Grado I**, l'incantesimo **«Dardo arcano»** (Vis, 20 MP, ricarica 1 turno, colpisce sempre) e l'oggetto **«Grimorio Basilare»** (il Dardo e 2 slot liberi: solo l'oggetto e il suo testo). Un Mago nuovo lancia subito il Dardo.
- **Il nome è «Dardo arcano» ovunque** (codice, seme, testi, DB esistenti): la migrazione rinomina per id; il nome di prima resta un altro nome.

---

## D398 — Il nucleo magico è una skill del catalogo con i suoi gradi

> Divisa nel riordino del 10/12/2026: **D398-T** in [DECISIONI_TECNICHE.md](DECISIONI_TECNICHE.md).

L'autore (04/12). Sostituisce i campi `magia.nucleo` e `magia.talenti` scritti a mano:

- **«Nucleo magico» è una skill del catalogo con i suoi gradi**, riconosciuta da un flag (`nucleo_magico`), mai dal nome. Il suo grado, più i gradi che un talento affine concede o aggiunge (una concessione dell'abilità, oppure un modificatore sui gradi del nucleo), abbassa il divisore del moltiplicatore magico: `max(minimo, base − passo × gradi)`.
- **I numeri della formula sono regole** (D26): base 100, passo 10, minimo 10.
- I valori scritti a mano si convertono fedelmente (D59): nucleo + talenti diventano il grado del nucleo magico del personaggio. I campi spariscono da schema e interfaccia.

---

## D399 — Una cura rialza un alleato a terra

L'autore (04/12). Supera la correzione della prova «Serata» (B1, commit 71da5bb), che rifiutava la cura su un alleato a terra:

- **Una cura su un alleato a terra, non morto, lo rialza** con gli HP che gli dà. Su un alleato morto (la morte segnata dal Master, un esemplare non più vivo) si rifiuta, come prima.
- **Contratto futuro**, senza codice per ora: «skill di rianimazione che annullano il conto alla rovescia dopo la morte e riportano nello scontro».
- *Come è fatto.* Scelte tecniche 5165–5167.

---

## D400 — Un esemplare usa in combattimento le abilità della sua specie

L'autore (04/12). Completa D346 (e le scelte tecniche 3650, 4325, 4326):

- **Il motore carica le abilità di un esemplare**: quelle che la sua specie concede e le sue, come per un personaggio. Le statistiche restano quelle della scala del livello (D205).
- **Ricariche e storico d'uso stanno sull'esemplare**, come su un PG o un PNG.
- *Come è fatto (revisione 0098).* Scelte tecniche 5168–5174.

---

## D401 — Un incantesimo si usa senza definizione

> **Precisata da D543 (17/12).** Il giocatore che improvvisa chiede il lancio al Master con una richiesta.

L'autore (04/12). Risponde a B3 della prova «Magia» (l'origine «improvvisato» diventava una skill):

- **Nello scontro e nel gesto un PG lancia un incantesimo dato al momento**: descrizione, sfere, meccanica (lo schema delle meccaniche, validato, con i modelli che ci sono) e livello richiesto, che il Master fissa o conferma.
- **Passa dalle stesse funzioni di ogni lancio**: gradi del paradigma, scarto, Mana sul grado (D395), backlash, tetto dell'effetto (D391), visione.
- **Si registra un uso con la definizione in linea**; nessuna abilità nasce, né nel catalogo né sul PG. Le conoscenze delle sfere contano l'uso come per ogni incantesimo.
- **L'origine «improvvisato» di una richiesta non produce più una skill**: la proposta si rifiuta (si usa «Improvvisa»).
- *Come è fatto (revisione 0099).* Scelte tecniche 5200–5209.

---

## D402 — La fusione di incantesimi conosciuti

> **Rivista da D446 (05/12).** Per ogni parte componibile il giocatore sceglie da quale fonte prenderla; il valore di
> partenza è il più favorevole (livello e rischio: il più alto). Due fonti di base, di più con una capacità concessa.

L'autore (04/12):

- **Da due o più incantesimi del PG nasce un improvvisato** con l'unione delle sfere e degli effetti. Il Master conferma o fissa il livello.
- **Si usa come uso improvvisato** (D401) **oppure come proposta di incantesimo permanente** (una richiesta, D13).
- *Come è fatto.* Scelte tecniche 5210–5212.

---

## D403 — Ciò che un PG ha visto lanciare è un dato

> **Precisata da D440 (05/12).** Il visto nasconde le sfere che chi guarda non conosce, anche se il danno le
> tradirebbe; chi è a terra non riceve visti.

L'autore (04/12):

- **Ciò che un PG ha visto lanciare, filtrato dalla visione (D354), diventa un record citabile per imitare.**
- **Il record tiene l'effetto e solo le sfere che il PG riconosce**, cioè quelle che ha studiato. Le sfere che non conosce entrano al grado 0.
- *Come è fatto (revisione 0099).* Scelte tecniche 5213–5217.

---

## D404 — Consolidare un improvvisato, con la pratica o nel grimorio

> **Rivista da D447 (05/12).** Il grimorio è lo strumento che insegna a creare un incantesimo: il giocatore lo descrive
> a parole, il Master lo contestualizza e lo approva (una richiesta). Anche scrivere un improvvisato in uno slot passa
> da quella richiesta. Il «Grimorio Basilare» è Epico.

L'autore (04/12):

- **Con la pratica**: una richiesta (D13); accettata, il PG conosce l'incantesimo al Grado I, 1%.
- **Subito, in uno slot del grimorio**: gli slot sono un numero sulla definizione dell'oggetto; gli slot pieni indicano l'incantesimo per id. Il «Grimorio Basilare» ha 2 slot liberi (D397).
- *Come è fatto (revisione 0099).* Scelte tecniche 5218–5223.

---

## D405 — Stesso nome, altra idea: una variante collegata

L'autore (04/12). Risponde a B4 della prova «Magia» e precisa D1:

- **Una proposta con lo stesso nome ma sfere o meccanica diverse crea una variante collegata**, non una sostituzione: l'originale resta com'è.
- **Nella decisione il Master vede il confronto** fra l'originale e la proposta.
- Con lo stesso nome e la stessa idea vale ancora la definizione che c'è già (D1).
- *Come è fatto (revisione 0099).* Scelte tecniche 5224–5228.

---

## D406 — La sessione sa chi è al tavolo

L'autore (04/12), dal backlog di dicembre (i pezzi del tavolo):

- **Una sessione sa quali PG sono presenti**: si segna aprendo la sessione e si cambia durante.
- **Le azioni di gruppo toccano solo i presenti**: il riposo del gruppo, lo scontro «di tutti», il bottino.
- Resta l'orologio unico: i presenti di ogni PG (il tempo asincrono) non sono questo pezzo, e questo pezzo non li chiude.
- *Come è fatto (revisione 0100).* Scelte tecniche 5250–5253.

---

## D407 — Il contenuto di partenza si gioca

> Divisa nel riordino del 10/12/2026: **D407-T** in [DECISIONI_TECNICHE.md](DECISIONI_TECNICHE.md).

L'autore (04/12):

- **Le classi concedono la loro abilità di partenza con le concessioni** (D80), come il Mago: Guerriero «Attacco Possente», Ladro «Colpo Furtivo», Chierico «Cura Minore» (Creazione personaggio).
- **Un bestiario minimo del canone**: le creature della Valle (Zona Alba Chiara), con livello, rarità, taglia proposta e ciò che lasciano come concessioni di oggetti della specie.

---

## D408 — Lo scontro si chiude con l'EXP e il bottino

> **Precisata da D711.** In una routine l'EXP è intera o divisa come dicono le impostazioni del party.

L'autore (04/12):

- **L'EXP è un dato**: la regola del canone (Progressione §2) con i numeri nella tabella `regola`: 2% a pari livello, ±1 per livello di differenza, fra 0 e 10%; metà contro un bersaglio inerme o inattivo; dal livello 10 metà, dal 50 un quarto; × grado³ della rarità.
- **Il bottino sono oggetti e monete** dati ai PG presenti (D406).
- Vale per lo scontro strutturato (la plancia) e per quello diretto (l'incontro della Forgia).
- *Come è fatto (revisione 0100).* Scelte tecniche 5259–5265.

---

## D409 — Il racconto della sessione

> **Completata da D450 (05/12).** Il racconto dice anche cadute e rialzi, improvvisati e backlash; una pagina del
> diario sta nella sessione della sua data di gioco.

L'autore (04/12):

- **Una lettura della sessione racconta la serata**: i gesti, gli scontri con l'esito, il tempo passato, le pagine del diario, l'EXP e il bottino.
- **Per un giocatore passa dalla visione** (D354): ciò che riguarda i suoi PG, e chi il PG non conosce resta «qualcuno».
- *Come è fatto (revisione 0100).* Scelte tecniche 5266–5270.

---

## D416 — L'improvvisato ha i tempi di un incantesimo del suo livello

L'autore (05/12) — da prova al tavolo («Regole 5 dicembre», TRIZ T1):

- **Un incantesimo improvvisato ha la ricarica delle regole del suo livello** (`magia_ricarica_*`, D410), come un incantesimo del catalogo dello stesso livello. Il tempo di lancio è lo stesso calcolo, ma oggi nessun lancio lo applica (domanda Q4 del rapporto).
- La ricarica è **dell'idea** (sfere più effetti, l'identità di D405), non del nome: la stessa idea con un altro nome resta in ricarica; un'altra idea no.
- *Come è fatto.* Scelta tecnica 5370.

---

## D418 — Costo e ricarica seguono le regole, finché il Master non ne scrive uno

L'autore (05/12) — da prova al tavolo («Regole 5 dicembre», TRIZ T2: «il costo o la ricarica che scrivi tu restano i tuoi»):

- **Il costo in Mana e la ricarica di un incantesimo del catalogo seguono le regole della magia** del suo livello: cambiata la regola, cambiano anche loro.
- **Un valore scritto dal Master resta suo**: un costo o una ricarica diversi da quelli della regola non si ricalcolano.
- **La scheda mostra ciò che si paga davvero**: il costo sul grado (D395).
- *Come è fatto (revisione 0102).* Scelte tecniche 5372–5374.

---

## D419 — Ogni cambio di regola lascia la sua traccia

> Divisa nel riordino del 10/12/2026: **D419-T** in [DECISIONI_TECNICHE.md](DECISIONI_TECNICHE.md).

L'autore (05/12) — da prova al tavolo («Serata 5 dicembre», attrito sulle regole):

- **Ogni cambio di regola si registra**: quale regola, il valore di prima e quello dopo, chi, quando, in quale sessione e a quale ora di gioco.
- Il Master legge la traccia, e il racconto della sessione (D409) gliela mostra. Il giocatore no.

---

## D420 — Una rarità nuova ha la sua regola di crescita

> **Rivista da D478** (05/12): la crescita della rarità nuova non nasce neutra, si copia dalla precedente.

L'autore (05/12) — da prova al tavolo («Regole 5 dicembre», TRIZ T6; applica D345 e D413):

- **La crescita delle specie di una rarità aggiunta al catalogo è una regola come le altre**: nasce come dato e il Master la cambia. Prima la rarità nuova dava «regola non trovata».
- *Come è fatto.* Scelta tecnica 5376.

---

## D421 — La correzione del backlash allinea anche l'esito

L'autore (05/12) — da prova al tavolo («Regole 5 dicembre», TRIZ T7; completa D395):

- **Quando il Master corregge «il backlash è avvenuto», cambia anche la vita di chi ha lanciato**, non solo lo status della fascia. Non avvenuto: gli si restituisce la vita che il backlash gli aveva tolto. Avvenuto: la perde ora, e con «a terra» va a 0.
- **Gli effetti sui bersagli non si rifanno da soli**: la correzione lo dice al Master, che li sistema a mano.
- *Come è fatto.* Scelta tecnica 5377.

---

## D422 — La stima non rifiuta, avvisa

L'autore (05/12) — da prova al tavolo («Regole 5 dicembre», TRIZ T8):

- **La stima e l'anteprima calcolano anche un'abilità che chi agisce oggi non può pagare o che è in ricarica**: dicono il perché in un avviso. Applicarla resta impossibile.
- **Per un incantesimo la stima dice il backlash che rischia**: probabilità, gravità, fascia e ciò che fa.
- *Come è fatto.* Scelta tecnica 5378.

---

## D423 — Il racconto di chi era al tavolo

L'autore (05/12) — da prova al tavolo («Serata 5 dicembre», TRIZ T4; completa D409):

- **Il giocatore legge anche ciò che è successo al tavolo mentre un suo PG c'era**: i gesti degli altri presenti, dei PNG e delle creature, e gli scontri della sessione.
- Passa sempre dalla visione (D354): i nomi e le abilità li legge solo se il suo PG li vede, e l'esito dei gesti altrui non lo legge.
- Se la sessione non dice chi era al tavolo, vale ciò che valeva prima.
- *Come è fatto.* Scelta tecnica 5379.

---

## D424 — Il giocatore sale di livello con l'EXP

L'autore (05/12) — da prova al tavolo («Serata 5 dicembre», B1; applica Progressione §2, «Ogni livello vale 100%»):

- **Un giocatore fa salire di livello il suo PG solo con l'EXP che basta** (100%). **Il Master sempre.**
- Che cosa succede all'EXP in più quando il Master fa salire un PG resta come oggi (va a 0): è una domanda per l'autore. *Rivista da D431: l'avanzo resta, convertito al livello nuovo, e le risorse sono piene.*
- *Come è fatto.* Scelta tecnica 5380.

---

## D425 — Il Master che porta la vita a 0 fa cadere il combattente

L'autore (05/12) — da prova al tavolo («Regole 5 dicembre», Q5):

- **Quando il Master porta a 0 la vita di un combattente, il combattente cade come quando lo abbatte un colpo**: passa dalla stessa via del motore (salvavita, morte, registro).
- *Come è fatto.* Scelta tecnica 5381.

---

## D427 — Ciò che una regola sa calcolare non si scrive

> Divisa nel riordino del 10/12/2026: **D427-T** in [DECISIONI_TECNICHE.md](DECISIONI_TECNICHE.md).

L'autore (04/12), applica D418 e D112 alla creazione (D426):

- **Un campo che una regola sa calcolare è facoltativo**: scritto, è del Master; non scritto, vale ciò che la regola calcola adesso.
- **Un incantesimo nuovo** con un livello di lancio, senza costo in Mana o senza ricarica scritti, prende quelli delle regole della magia e li segue quando la regola cambia (D418). Un valore scritto, anche 0, resta del Master.
- **Una specie mostra i numeri della scala** (vita, danno, arma) che i suoi esemplari ricevono entrando in uno scontro, e dice quali vengono da ciò che la specie non scrive.
- **Una rarità nuova** ha la chiave dal nome e l'ordine dopo l'ultima, se non li scrive il Master; i suoi numeri (armi, creature) restano da scrivere. La sua crescita è la regola di D420. **Una derivata nuova** ha la chiave dal nome.
- Le voci che esistono già si leggono come prima.

---

## D428 — Il grado si eredita dagli antenati padroneggiati

L'autore (05/12), corregge D396 e il test di D84; vale per ogni albero, abilità e sfere:

- **Un nodo non padroneggiato prende in prestito il grado dell'antenato padroneggiato più alto**: Spada X + Iaido I → Iaido si usa al X.
- **Si somma solo quando anche il nodo arriva al X**: Spada X + Iaido X → XX. Spada XX (fusa) + Iaido IV → XX.
- **I rami fratelli non si sommano fra loro**: il prestito viene solo dalla catena degli antenati.
- Ciò che vale davvero del X è la concessione unica o la passiva della specializzazione (D32), che il giocatore propone al Master.
- Il grado ereditato entra anche nello scambio di D89: un ramo sotto un antenato padroneggiato progredisce come al grado che usa.
- *Come è fatto (revisione 0103).* Scelte tecniche 5420–5422.

---

## D429 — Il nodo concesso dalla specializzazione se ne va con lei

L'autore (05/12): se la specializzazione (la particolarità del X) si toglie, il nodo che ha portato va via con i suoi rami.

- Si tolgono solo le istanze personali dell'abilità della specializzazione nate sotto l'istanza che si chiudeva (o sotto un suo percorso), senza una concessione o una particolarità che le tenga.
- *Come è fatto.* Scelta tecnica 5423.

---

## D430 — Un nemico fuggito dà una parte dell'EXP

L'autore (05/12): un nemico fuggito dà una parte dell'EXP; la parte è una regola (`exp_fuggiti_fattore`, partenza 0,5).

- Chi fugge si conta fra i nemici dello scontro; il Master può dire a mano chi è fuggito. L'anteprima dell'EXP lo scrive «(fuggito)».
- *Come è fatto (revisione 0103).* Scelte tecniche 5424–5425.

---

## D431 — Salendo di livello si tiene l'avanzo e le risorse sono piene

L'autore (05/12), rivede la riga dell'avanzo di D424:

- **L'avanzo di EXP resta**, ricontestualizzato al livello nuovo: la parte in più si converte nella scala del livello successivo (la sua percentuale scalata per il fattore dello scalino). Più livelli in un colpo si salgono uno dopo l'altro.
- **Le risorse si riempiono** al massimo nuovo (Vita, Mana, ogni risorsa).
- *Come è fatto.* Scelta tecnica 5426. *Estesa da D452 ai famigli.*

---

## D432 — Una regola cambiata a metà scontro vale subito

> **Precisata da D601.** Una regola cambiata vale da sempre, anche per il passato che si rilegge.

L'autore (05/12): una regola cambiata vale subito per tutti, anche per chi è già in campo.

- L'arma di un esemplare che la riga non scrive torna dalla regola a ogni lettura; il nucleo rilegge le regole a ogni gesto.
- *Come è fatto.* Scelta tecnica 5427.

---

## D433 — Il tempo di lancio in scontro è una canalizzazione

L'autore (05/12): un incantesimo con un tempo di lancio di più turni, in scontro, impegna chi lancia per quei turni; l'effetto arriva alla fine; il lancio si può interrompere.

- Il tempo di lancio è un dato del portatore (modificatore `tempo_lancio`, in turni; partenza 1 = istantaneo). Una passiva «lancio istantaneo» è una riga `imposta 1`.
- Fuori dallo scontro un gesto si risolve subito.
- *Come è fatto (revisione 0103).* Scelte tecniche 5428–5431.

---

## D434 — Chi combatte prende EXP e bottino

L'autore (05/12): un PG messo in campo anche se non è fra i presenti della sessione prende EXP e bottino.

- I destinatari sono i presenti più chi ha combattuto.
- *Come è fatto.* Scelta tecnica 5432.

---

## D435 — Il Mana di PNG ed esemplari viene dal livello

L'autore (05/12): il Mana di un PNG o di un esemplare si calcola dal livello con le derivate, salvo un valore scritto.

- *Come è fatto.* Scelta tecnica 5433.

---

## D436 — Lo scarto fa da tetto anche al danno fisso

L'autore (05/12): sì, il danno fisso di chi lancia sotto il livello richiesto si riduce in proporzione (grado / livello richiesto), come gli altri numeri.

- *Come è fatto.* Scelta tecnica 5434.

---

## D437 — Il frazionamento del grado è una capacità concessa

L'autore (05/12): scegliere il grado a cui lanciare, fino al proprio, è una capacità che una fonte concede (passiva, talento). Senza, si lancia al proprio grado.

- *Come è fatto.* Scelte tecniche 5435–5436.

---

## D438 — Il Master corregge il livello di un improvvisato

L'autore (05/12): l'improvvisato lo applica il Master, che può correggerne il livello dopo il lancio; la correzione rifà scarto e backlash come la rettifica (D421).

- *Come è fatto.* Scelta tecnica 5437. *Completata da D451: anche il Mana si ricalcola.*

---

## D439 — Improvvisare una reazione è una concessione

L'autore (05/12): di base non si improvvisa una reazione; si può con una concessione.

- *Come è fatto.* Scelta tecnica 5438.

---

## D440 — Il visto nasconde le sfere ignote e non arriva a chi è a terra

L'autore (05/12): chi vede un incantesimo improvvisato non vede le sfere che non conosce, anche se il danno le tradirebbe; chi è a terra non riceve visti.

- *Come è fatto.* Scelta tecnica 5439.

---

## D441 — Un pet a 0 HP è a terra

L'autore (05/12): un pet a 0 HP è a terra, non morto; una cura lo rialza come un PG.

- *Come è fatto.* Scelta tecnica 5440.

---

## D442 — La correzione rifà i bersagli; la ricarica dell'idea scorre col vissuto

L'autore (05/12):

- **La correzione del backlash** (D421) rifà da sola anche gli effetti sui bersagli: la vita tolta o data a ciascuno si riscala sul lancio corretto.
- **La ricarica di un improvvisato** scorre con ogni tempo vissuto, non solo con l'orologio del mondo.
- *Come è fatto.* Scelte tecniche 5441–5443.

---

## D443 — Una concessione senza intensità vale 1

L'autore (05/12): una protezione dal backlash (e ogni passiva) data senza intensità vale 1; il valore è una regola (`intensita_partenza`, partenza 1). L'editor delle fasce è D449.

- *Come è fatto (revisione 0103).* Scelta tecnica 5444.

---

## D444 — Chi è al tavolo: «nessuno» è uno stato a sé

L'autore (05/12):

- **Un PG creato a sessione aperta entra fra i presenti.**
- **«Nessuno al tavolo» è uno stato a sé**; «tutti» vale solo se la presenza non è mai stata dichiarata.
- *Come è fatto (revisione 0103).* Scelte tecniche 5445–5446.

---

## D445 — Le conferme del 5 dicembre

L'autore (05/12), senza codice nuovo:

- **«Cura Minore» è di Luxor.**
- **Il Dardo arcano segue la regola del costo** (D418, D427): il costo non scritto è quello della regola.
- L'ereditarietà di D428 è confermata così come è scritta.
- Le risposte su equipaggiamento, grimorio, fusione, racconto, «dalla regola» ovunque, default, portatori e tempo asincrono non sono di questo blocco: si registrano nel rapporto e si fanno nei loro passi.

---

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

---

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

---

## D448 — Al X il giocatore propone la sua specializzazione

L'autore (05/12), precisa D2, D32 e D428:

- **Ciò che vale davvero del X è la concessione unica o la passiva** (la specializzazione), **e la propone il
  giocatore**: «Proponi la tua specializzazione» su un'istanza al X che non l'ha ancora.
- **Il giocatore la descrive a parole; il Master la contestualizza** in un'abilità o una passiva del catalogo (o in un
  nodo dell'albero, una teoria: D396, D428) **e la approva.** Accettata, la concede la specializzazione come sempre.
- *Come è fatto.* Scelte tecniche 5480–5484.

---

## D449 — L'editor delle fasce del backlash

> Divisa nel riordino del 10/12/2026: **D449-T** in [DECISIONI_TECNICHE.md](DECISIONI_TECNICHE.md).

L'autore (05/12): «serve un editor delle fasce» (completa D391, D395 e D443).

- **Il Master cambia ciò che fa ogni fascia del backlash da una schermata sua**: la soglia di gravità (la regola della
  fascia) e l'effetto quando il backlash avviene — il lancio (1 va a segno, 0 fallisce, in mezzo va a segno ridotto),
  il danno a chi lancia (× la gravità), se chi lancia va a terra.
- Una soglia cambiata lascia la sua traccia come ogni regola (D419).

---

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

---

## D451 — Il livello corretto di un improvvisato ricalcola il Mana

L'autore (05/12), dopo il blocco 1, completa D438:

- **Quando il Master corregge il livello di un incantesimo improvvisato, il costo in Mana si ricalcola sul grado
  corretto**: la differenza si restituisce a chi ha lanciato (livello più basso) o gli si toglie (più alto).
- Il costo segue la regola se era quello della regola (D418); un costo che il Master ha scritto resta suo. Si paga
  sempre sul grado (D395).
- *Come è fatto.* Scelte tecniche 5500–5502.

---

## D452 — Il famiglio sale di livello come un PG

L'autore (05/12), dopo il blocco 1, estende D431 ai famigli:

- **Un famiglio che sale di livello con l'EXP tiene l'avanzo**, ricontestualizzato al livello nuovo, **e ha le
  risorse piene** al massimo nuovo.
- *Come è fatto.* Scelta tecnica 5503.

---

## D453 — L'intensità 1 vale per ogni passiva concessa senza un valore

L'autore (05/12), dopo il blocco 1, completa D443:

- **Ogni passiva concessa senza un'intensità vale la regola `intensita_partenza`** (partenza 1), da qualunque fonte:
  le righe dei suoi modificatori (già D443), i suoi comportamenti (uno scudo, una resistenza, un furto di vita) e la
  «Statistica modificata». Prima i comportamenti e la statistica modificata valevano 0.
- *Come è fatto.* Scelta tecnica 5504.

---

## D454 — Le conferme dopo il blocco 1

L'autore (05/12), senza codice nuovo nel motore:

- **Un lancio canalizzato interrotto fa perdere il Mana speso**, senza status (D433): il Mana si paga quando il lancio
  comincia e non torna.
- **Le reazioni restano istantanee**: il tempo di lancio non vale per loro.
- **La ricarica di un'idea improvvisata conta il più lungo fra l'orologio del mondo e il tempo vissuto**, non la
  somma (D442).
- *Come è fatto.* Scelta tecnica 5505.

---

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

---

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

---

## D457 — Il valore di un oggetto viene dalla sua rarità

L'autore (05/12): il valore base di un oggetto deriva dalla rarità se non è scritto.

- **Ogni rarità può dire il valore, in corone, di un suo oggetto** (`rarita.valore_oggetto`); un oggetto che non scrive
  il suo vale quello, e la scheda lo dice «dalla rarità» (D427).
- **Il seme lo lascia vuoto**: il canone non dice quanto vale un oggetto di una rarità. Lo scrive l'autore (domanda).
- *Come è fatto (revisione 0105).* Scelte tecniche 5525–5529.

---

## D458 — Monete a caso e drop rari sono concessioni della specie

L'autore (05/12): monete a caso e drop rari come concessioni del catalogo.

- **Una concessione di un oggetto può dare una quantità a caso** fra due numeri (`quantita`–`quantita_max`) e **uscire
  solo a volte** (`probabilita`, in %): nessun pezzo nuovo, due parametri della concessione di oggetti (D170).
- **Il bestiario li usa**: il Goblin esploratore lascia 2–6 corone (canone: «monete») e qualche freccia; il Topo
  gigante, raramente, un dente. Le quantità e le probabilità che il canone non dice sono provvisorie (domanda).
- Il tiro si fa alla consegna; un drop non uscito è consegnato lo stesso (non si ritira).
- *Come è fatto (revisione 0105).* Scelte tecniche 5530–5534.

---

## D459 — Il kit comune

L'autore (05/12): «kit comune (20 corone, frecce)», sul canone «Dotazione comune a tutti».

- **Ogni classe di partenza consegna alla nascita, oltre alla sua dotazione**, 20 corone, una borsa da cintura, una
  borraccia, 2 razioni, i vestiti di Valeria e 20 frecce. Sono concessioni di oggetti della classe (D170), che il
  Master cambia dal catalogo.
- Le «3 notti alla locanda» del canone non sono un oggetto: non si scrivono (domanda).
- Quante frecce è provvisorio (il canone non le elenca; domanda).
- *Come è fatto (revisione 0105).* Scelte tecniche 5530–5534.

---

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

---

## D468 — Un presente per ogni portatore attivo

> **Precisata da D573.** Un PG nuovo nasce alla frontiera, se è più avanti dell'ora del mondo.

L'autore (05/12), sullo studio del tempo asincrono ([STUDIO_TEMPO_ASINCRONO.md](../STUDIO_TEMPO_ASINCRONO.md), domande
1, 2 e 17; rivede D261 e D388 per i PG):

- **L'orologio della campagna resta «l'ora del mondo»**, che il Master muove per gli eventi del mondo.
- **Ogni portatore attivo ha un presente**: fino a che ora ha vissuto. Un gruppo che gioca insieme lo condivide.
- **PNG ed esemplari restano pigri** (D388) e vivono fino al presente di chi li legge.
- Il presente nasce all'ora di adesso: finché nessuno diverge, il programma si comporta come prima.
- Si parte dal primo passo dello studio (§5), con le risposte che seguono; poi riparte R-2.
- *Come è fatto (revisione 0108).* Scelte tecniche 5600–5606.

---

## D469 — Vivere il tempo muove solo quel presente

L'autore (05/12), domande 1, 8 e 15:

- **Il tempo che passa per qualcuno muove solo il suo presente**: il Master che lo fa passare per un PG o un gruppo,
  uno scontro (solo i presenti di chi partecipa), un riposo, una routine. Le azioni di gruppo sui PG al tavolo (D406)
  muovono i loro presenti.
- **«Annulla» (D270) riporta indietro solo i presenti di chi era nello scontro.**
- *Come è fatto.* Scelte tecniche 5607–5612.

---

## D470 — La frontiera e chi conta

> **Precisata da D567.** La frontiera va solo avanti: chi viaggia nel passato non la sposta.
> **Precisata da D569.** Chi rientra nella conta ed è indietro riparte dalla frontiera.

L'autore (05/12), domande 11 e 16:

- **La frontiera è il minimo dei presenti** di chi conta: sotto, la storia è fissata; sopra, è ancora in movimento.
- **Nessuna regola da sé per chi è assente a lungo**: il Master toglie facilmente qualcuno dalla conta del tempo, e lo
  rimette.
- La plancia del Master mostra la frontiera e tutti i presenti come cursori sullo stesso asse del calendario.
- *Come è fatto.* Scelte tecniche 5613–5616.

---

## D471 — Il fermo nel tempo

L'autore (05/12), domanda 10 (D112, D113):

- **Il fermo è uno status concesso** («Fermo nel tempo»): chi lo porta non vive tempo. Scrive il diario e il forum,
  imposta le routine.
- **Scatta a mano, o da sé oltre uno scarto massimo** dalla frontiera, che è una regola della campagna.
- *Come è fatto (revisione 0108).* Scelte tecniche 5617–5621.

---

## D472 — Il PG legge il suo presente

L'autore (05/12), domanda 17 (il §5 dello studio, punto 4):

- **Gli inneschi, il calendario, i conti alla rovescia e il diario di un PG leggono il suo presente**: il suo
  innesco scatta nel suo giorno, il suo calendario dice «adesso» al suo presente, la sua pagina del diario prende la sua
  data.
- *Come è fatto.* Scelte tecniche 5622–5625.

---

## D473 — Il contatto è solo un avviso

L'autore (05/12), domande 3, 4, 5 e 14:

- **Un contatto** è un PG al presente T che agisce su un'entità condivisa (un PNG, un esemplare, un oggetto, un regno,
  un luogo) che un altro ha già vissuto più avanti di T. Il Master riceve un avviso con i due presenti.
- **Senza la mappa ogni entità condivisa toccata conta**; con la mappa la distanza allargherà il margine.
- **Mai vietare l'azione di un giocatore.** Il Master sceglie fra accettare la contraddizione nel canone, creare un
  paradosso, attivare un backlash di Tempus di cui orienta il grado.
- Si fissa solo ciò che è osservato (visto o toccato): il registro delle osservazioni è il passo dopo.
- *Come è fatto (revisione 0108).* Scelte tecniche 5626–5634.

---

## D474 — Gli eventi del mondo reale avvisano

> **Precisata da D573.** Finito l'evento, chi non partecipava torna a contare dal suo presente.

L'autore (05/12), domanda 13 (D380, D383):

- **Gli eventi del mondo reale** (i campionati, le Guild Wars) **sono inneschi di avvertimento**: un evento dichiara
  chi partecipa. Quando il presente di un partecipante arriva alle soglie dell'evento e un altro è ancora indietro, il
  Master riceve un avviso che lo invita a fermare chi è avanti e a mettere in pari chi è indietro.
- **Chi non partecipa non conta per la frontiera durante l'evento** (Kelvin che indaga sulla Morpheus Corp durante il
  campionato).
- *Come è fatto (revisione 0108).* Scelte tecniche 5635–5640.

---

## D475 — Ogni dio ha il suo dominio; il dominio figlio risponde al dio del padre

L'autore (05/12), dopo il blocco 3 — «in assenza di un dio specifico vince il dio del dominio padre tipo luxor»;
rivede D466, D158 torna in vigore:

- **Ogni dio ha il suo dominio**: alla creazione il nome del dominio è obbligatorio, come in D158. Un dio rimasto senza
  dominio dopo D466 ne riceve uno con il suo nome (revisione 0109).
- **Un dominio figlio senza un dio suo risponde al dio del dominio padre** (per esempio Luxor), per i miracoli e per la
  devozione; se neanche il padre ha un dio, si risale l'albero. Un dominio senza dio in tutta la sua catena non risponde
  a nessuno.
- *Come è fatto (revisione 0109).* Scelte tecniche 5650–5653.

---

## D476 — La rigenerazione è un bersaglio dei modificatori

L'autore (05/12), dopo il blocco 3 — «+3 Regen Mana»:

- **La rigenerazione di una risorsa si cambia con un modificatore**, come il suo massimo: «+3 Regen Mana» rende 3 in
  più a ogni scatto della regola di rigenerazione di quella risorsa, nel contesto in cui il portatore si trova.
- Le Vesti di Stoffa del seme lo danno mentre sono indossate.
- *Come è fatto (revisione 0109).* Scelte tecniche 5654–5657.

---

## D477 — Un bonus che vale contro un'etichetta

L'autore (05/12), dopo il blocco 3 — «+10% contro i non-morti»:

- **Una riga di modificatore può valere solo contro un bersaglio che porta un'etichetta** del catalogo (D368).
  Senza etichetta vale contro chiunque, come prima.
- Un bersaglio porta le etichette della sua specie o della sua razza e quelle degli status che ha addosso.
- La Mazza Benedetta del seme dà +10% al moltiplicatore fisico contro i non-morti; il Custode d'ossa è un non-morto.
- *Come è fatto (revisione 0109).* Scelte tecniche 5658–5664.

---

## D478 — La rarità nuova copia anche la crescita

L'autore (05/12), dopo il blocco 3 (rivede D420 e D466):

- **Una rarità nuova copia dalla precedente anche la crescita delle sue specie**, come i numeri che porta. Il Master la
  corregge quando vuole; scritta alla creazione, vale quella.
- *Come è fatto.* Scelta tecnica 5665.

---

## D479 — Lo status nato al volo è neutro

L'autore (05/12), dopo il blocco 3 (applica D466 a D356):

- **Uno status creato al volo dall'editor delle meccaniche nasce neutro** (e abbozzo): il Master ne corregge la
  polarità nel catalogo.
- *Come è fatto.* Scelta tecnica 5666.

---

## D480 — Entrare in un gruppo a un presente diverso

L'autore (05/12), dopo il blocco 4 (completa D468):

- **Un PG che entra in un gruppo indietro rispetto al presente del gruppo lo raggiunge.**
- **Un PG che entra avanti resta dov'è: decide il Master**, che riceve un avviso.
- *Come è fatto.* Scelte tecniche 5667–5669.

---

## D481 — I contatti da regni, luoghi, oggetti passati e letture

L'autore (05/12), dopo il blocco 4 (completa D473):

- **Il contatto nasce anche dai regni e dai luoghi toccati, dal passaggio di un oggetto e dalle letture** (le
  osservazioni): chi guarda al suo presente ciò che un altro ha già cambiato più avanti riceve, per il Master, lo
  stesso avviso di chi lo tocca.
- *Come è fatto (revisione 0109).* Scelte tecniche 5670–5675.

---

## D482 — Le scadenze delle missioni leggono il presente del PG

L'autore (05/12), dopo il blocco 4 (completa D472; rivede D261 per i PG):

- **La scadenza di una missione presa da un PG si conta sul suo presente**: parte dal suo presente, scade quando il suo
  presente ci arriva. Quella di un gruppo o di un regno resta sull'orologio della campagna.
- *Come è fatto.* Scelte tecniche 5676–5678.

---

## D483 — Il fermo non ferma uno scontro aperto

L'autore (05/12), dopo il blocco 4 (completa D471):

- **Chi riceve «Fermo nel tempo» durante uno scontro lo finisce**: i round dello scontro muovono il suo presente.
- *Come è fatto.* Scelta tecnica 5679.

---

## D484 — L'orologio, gli eventi e lo scarto massimo

L'autore (05/12), dopo il blocco 4 (conferma D469, D471 e D474):

- **Correggere l'orologio muove solo i presenti che erano all'ora dell'orologio**, non quelli già diversi (come D469).
- **Chi non partecipa a un evento ed è indietro rispetto al suo inizio conta per la frontiera** finché non lo
  raggiunge (come D474).
- **Lo scarto massimo del fermo automatico è 0**: mai da sé, decide il Master (il valore di partenza della regola).
- *Come è fatto.* Scelta tecnica 5680.

---

## D485 — La dotazione di partenza nasce indossata

L'autore (05/12), dopo il blocco 3 (completa D455–D460; risponde alla domanda aperta di D9 sulla dotazione):

- **Il PG creato riceve la dotazione della sua classe già indossata**, negli slot giusti, non in borsa: valgono
  subito i modificatori di quando è indossata (difesa, blocco, evasione, critico, Mana, il Colpo d'arma).
- Ciò che non si indossa (il kit comune, le monete) resta in borsa.
- *Come è fatto.* Scelte tecniche 5682–5684.

---

## D486 — Come una classe si presenta a chi la sceglie, e l'anteprima che è il PG che nasce

> Divisa nel riordino del 10/12/2026: **D486-T** in [DECISIONI_TECNICHE.md](DECISIONI_TECNICHE.md).

L'autore (05/12), dopo la partita di prova con un giocatore LLM («Steve»): sceglie la proposta «A+» per il passo 2
della creazione (le carte affiancate, con l'illustrazione della classe scelta, la riga «Adatto a» e i dettagli a
richiesta), e i campi nuovi nella classe invece dei testi fissi nel programma:

- **Una classe ha come si presenta**: un **ruolo** (due o tre parole, «Cura e supporto»), una **frase d'atmosfera**,
  **«Adatto a»** (per chi è), un **colore** e un'**icona** fra quelle che il programma disegna. Il Master li scrive
  nell'editor delle classi, anche per le classi nuove; vuoti = non ancora scritti (la carta mostra l'iniziale del
  nome e la descrizione al posto della frase). Dicono come la classe si mostra, non che cosa dà.
- **Il regno di partenza non è preselezionato**: si sceglie, e senza non si conferma (dalla stessa prova).

---

## D489 — Ogni regno: il Master decide se ci si può entrare, e una carta che racconta lo stile di gioco

> Divisa nel riordino del 10/12/2026: **D489-T** in [DECISIONI_TECNICHE.md](DECISIONI_TECNICHE.md).

L'autore (07/12), dalla mappa dei regni narrata alla prova:

- **Il Master decide per ogni regno se è possibile accedervi** alla creazione, con gli stati del tavolo: consigliato,
  aperto, visibile ma chiuso («solo ghiaccio»), nascosto («????»).
- **Ogni regno ha una carta** che dà un'idea dello stile di gioco (come le classi di D486).
- **Idea per il futuro**: una versione roguelike in cui la seconda o la terza run sbloccano cose in più (per esempio
  regni). Non si fa adesso.
- Il modello (campi, valori) è proposto all'autore prima di scriverlo.
- *Risposte dell'autore (07/12), dopo la revisione 0113.* I valori di partenza degli stati **li scrive il Master**:
  il seme lascia ogni regno aperto e la carta vuota. **Nemmeno il Master** crea un PG in un regno chiuso o nascosto:
  prima lo apre, oppure cambia il regno del PG dopo. **Un regno nascosto resta «????» per chi non ne conosce
  l'esistenza, anche fuori dalla creazione**; chi la conosce lo vede. Conoscerlo è la visione (D354, D373): il regno
  nascosto è un dato narrativo sì/no; lo conosce il PG che ne è parte (cittadino, possedimento, seggio) e quello a cui
  il Master l'ha rivelato o che l'ha saputo da un altro; il Master lo vede sempre.

---

## D490 — Il Master scrive avvisi per le combinazioni poco adatte

> Divisa nel riordino del 10/12/2026: **D490-T** in [DECISIONI_TECNICHE.md](DECISIONI_TECNICHE.md).

L'autore (07/12), dall'avviso su Valheim per un Chierico:

- **Il Master può scrivere avvisi** per le combinazioni non ottimali per il gioco (per esempio una classe in un
  regno), che chi crea il PG legge prima di confermare. Un avviso non vieta.
- Il modello è proposto all'autore prima di scriverlo.

---

## D491 — Il primo dio del Chierico si guadagna

L'autore (07/12): **il Chierico non nasce con una riga di reputazione verso un dio**: sta a lui guadagnarsi il suo
primo dio. Il miracolo di partenza resta valido perché **Luxor concede il beneficio del dubbio**: è l'opzione
predefinita.

---

## D492 — La Cura Minore cura chiunque

> Divisa nel riordino del 10/12/2026: **D492-T** in [DECISIONI_TECNICHE.md](DECISIONI_TECNICHE.md).

L'autore (07/12): la Cura Minore cura **chi la lancia, un alleato o un nemico**. Nel seme il bersaglio è «qualsiasi»
e la descrizione lo dice. Nei database che esistono già la revisione 0112 porta bersaglio e descrizione ai valori

---

## D496 — Creare in blocco ciò che si racconta insieme

> Divisa nel riordino del 10/12/2026: **D496-T** in [DECISIONI_TECNICHE.md](DECISIONI_TECNICHE.md).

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

---

## D498 — La scheda dell'oggetto

> Divisa nel riordino del 10/12/2026: **D498-T** in [DECISIONI_TECNICHE.md](DECISIONI_TECNICHE.md).

L'autore (07/12), dalla panoramica dei turni 0–141 del tavolo simulato: lettere, mappa, carte e biglietto avevano già
il loro testo nella descrizione del catalogo, ma il giocatore lo vedeva solo nel tooltip (che un agente e chi gioca dal
telefono non vedono), e così il valore.

- **Una scheda che si apre toccando il nome dell'oggetto**, variante «finestra di sistema» (A, dai mockup del 7
  dicembre): rarità, categorie, dove sta, ciò che dà e l'uso, la descrizione, i requisiti mancanti, slot, peso,
  valore, durabilità.
- **«Leggi» per ogni oggetto con una descrizione** (variante C, la pergamena): nessun campo «documento» e nessun
  comportamento dalla categoria, che classifica soltanto (D159, D119). Una lettera e una daga si leggono allo stesso
  modo.

---

## D499 — Il tiro che mostra la sua matematica

> Divisa nel riordino del 10/12/2026: **D499-T** in [DECISIONI_TECNICHE.md](DECISIONI_TECNICHE.md).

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

---

## D500 — L'offerta come pezzo

> **Precisata da D619.** L'offerta al prezzo: accettarla è eseguire lo scambio.

> Divisa nel riordino del 10/12/2026: **D500-T** in [DECISIONI_TECNICHE.md](DECISIONI_TECNICHE.md).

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

---

## D502 — Il lato del Master

> Divisa nel riordino del 10/12/2026: **D502-T** in [DECISIONI_TECNICHE.md](DECISIONI_TECNICHE.md).

Dal tavolo simulato del 7 dicembre (Supervisor, il lato del Master): per uno status in battaglia, il tempo, la
reputazione e l'EXP il Master usciva dallo scontro o dalla plancia; un'EXP scritta come valore assoluto portò un PG al
livello 59 per sbaglio; gli incontri salvati non si riaprivano e il wizard sceglieva tutti i PG del DB; la stima del
pericolo ignorava chi colpisce chi. Risposte dell'utente dell'8/12: tutti e quattro i pezzi; per la stima le
precisioni ed evasioni vere della scheda; l'EXP oltre il 100% fa salire di livello come alla chiusura.

---

## D506 — Lo scontro dopo il tavolo: stordire, la vista dei nemici, gli oggetti, il bilanciamento

> Divisa nel riordino del 10/12/2026: **D506-T** in [DECISIONI_TECNICHE.md](DECISIONI_TECNICHE.md).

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

**Da confermare**
> Confermate da D525 (10/12), salvo dove D525 o D523 dicono altro.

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

---

## D507 — Il testo dell'oggetto a parti

> Divisa nel riordino del 10/12/2026: **D507-T** in [DECISIONI_TECNICHE.md](DECISIONI_TECNICHE.md).

Dal tavolo simulato del 7 dicembre (N45, B6): un oggetto aveva una sola descrizione, visibile a tutti («un oggetto ha
una sola descrizione», ord. 96); una lettera cifrata, più analisi dello stesso oggetto e una nota segreta passavano a
voce. «Difesa 5» dell'Armatura di Cuoio Rinforzato era solo testo, e faceva sembrare l'armatura migliore di ciò che è.
Risposte dell'8/12:

- **Testo a parti.** Una parte si legge a una condizione: un'abilità posseduta a un grado minimo, oppure una
  rivelazione del Master. Ogni parte dice se sostituisce il testo di prima o si aggiunge. Esempio: un messaggio
  cifrato si legge di nuovo dopo aver preso la skill, e il testo cambia; lo stesso per più analisi di uno stesso
  oggetto.
- **Niente «Difesa».** La parola sparisce dai testi del seme; i bonus veri li riscrive il Master. I DB esistenti
  tengono i loro testi.

---

## D508 — Le persone dopo il tavolo

> **Precisata da D589.** Un altro nome non è un'altra personalità: quella sta sulla mappa come una persona a sé.
> Divisa nel riordino del 10/12/2026: **D508-T** in [DECISIONI_TECNICHE.md](DECISIONI_TECNICHE.md).

Dal tavolo simulato del 7 dicembre (punti aperti, «Persone e mondo»): la persona catturata non aveva uno stato né un
luogo diverso da casa sua, Merren si faceva chiamare Merrow, il PNG dell'archivio non entrava in un incontro e
l'esemplare che il gruppo risparmia non poteva diventare qualcuno; le organizzazioni non avevano sede, regno né chi le
guida. Risposte dell'utente dell'8/12: «In custodia», «In arresto» e «Fuggito» sono status del catalogo dati al PNG,
con gli effetti che lo status dichiara; il luogo è un possedimento, in «Si trova a», separato da «Vive a». Un PNG ha
più nomi e ognuno ha chi lo conosce (visione, «Rivela a…»); il giocatore vede «Merrow (Merren)», il nome rivelato per
ultimo davanti e gli altri che conosce fra parentesi. Il PNG dell'archivio entra in un incontro e combatte con la sua
scheda, come un portatore: Vita, risorse e status restano su di lui e si riusa. L'esemplare si promuove a PNG con
tutto (nome, livello, statistiche e abilità, ferite e status), la specie diventa razza se esiste come razza, e lascia
l'incontro. Le organizzazioni hanno uno o più ranghi di guida, al più un regno facoltativo, una sede facoltativa che è
un possedimento. Fuori: il ripensamento dei preset dei PNG (uno studio a sé).


**Da confermare:**
> Confermate da D525 (10/12), salvo dove D525 o D523 dicono altro.
- *Gli status della sorte senza effetti né flag* (niente «non entra in scontro»: il motore non ha un flag così).
  Alternativa: un flag nuovo che li tiene fuori dagli scontri o dai movimenti. Costo: `catalogo.FLAG_PER_TIPO`, il
  motore, una migrazione per i dati.
- *Chi conosce il nome principale:* tutti, di partenza (grado ≥ esiste, come prima); gli alias partono nascosti.
  Alternativa: anche il principale nascosto finché non si rivela. Costo: `png_nomi.Nomi.noti`, senza migrazione.
- *L'esemplare promosso resta come guscio* (non vivo, fuori dagli scontri, una nota nella descrizione), perché
  l'incontro abbina gli esemplari per posizione. Alternativa: cancellarlo. Costo: `persone.promuovi` e
  `incontri.per_lo_scontro`, senza migrazione.
- *La rarità della specie non passa al PNG*, e la specie resta in `npcs.specie_id` anche se diventa razza.
  Alternativa: un campo rarità del PNG. Costo: una colonna e una migrazione.
- *Le ferite di un PNG senza statistiche:* vale il massimo della Vita che lo scontro scrive. Alternativa: sempre la
  scala. Costo: `risorse.della_scala`, senza migrazione (il CHECK resta largo).
- *`guida` è separata da `capo`* (il capo resta uno solo). Alternativa: guida = capo. Costo: `organizzazioni` e una
  migrazione che toglie la colonna.

---

## D509 — Le missioni dopo il tavolo

> Divisa nel riordino del 10/12/2026: **D509-T** in [DECISIONI_TECNICHE.md](DECISIONI_TECNICHE.md).

Dal tavolo simulato del 7 dicembre (Supervisor al turno 150, N30 e N38; registro, turni 153 e 160): l'EXP della
missione era solo testo e Alfred la scriveva a mano (una volta nel campo sbagliato, N39); la missione affidata da Piero
passava da «Rivela a…» e «Me la prendo», ma Steve la cercava fra le «Offerte» con «Accetta / Rifiuta», e la casella
«per il mio gruppo» non si capiva; alla chiusura gli obiettivi aperti restavano senza un destino; il datore mancava
nella riga di «Gioca». Risposte dell'utente dell'8/12: l'EXP è un dato del finale, in % di livello, data da sola alla
chiusura con il level up, **intera a ogni partecipante**; la missione offerta da un PNG è **uno stato della missione**,
«offerta a», con il PNG che la offre: rifiutarla la toglie dalle Offerte del giocatore, il Master vede il rifiuto e può
offrirla di nuovo; alla chiusura il Master segna gli obiettivi aperti non fatti o fatti, oppure li sposta in una
missione nuova. «Facoltativo» sull'obiettivo non è richiesto.

**Da confermare** (nessuna tocca i numeri delle regole):
> Confermate da D525 (10/12), salvo dove D525 o D523 dicono altro.
- *Gli obiettivi spostati vanno in una sola missione nuova*, non una per obiettivo («li sposta in una missione
  nuova»). Alternativa: una missione per obiettivo. Costo: `_missione_nuova` in `app/missioni.py`, senza migrazione.
- *La missione nuova si apre subito per lo stesso titolare* (una casella, di partenza accesa). Alternativa: solo la
  definizione, aperta dal Master. Costo: il valore di partenza di `apri_nuova` (`ChiusuraIn`) e della casella in
  `Chiusura` (`components/missioni/Pezzi.tsx`).
- *Titolo, rarità, livello e origine della missione nuova* copiati dalla chiusa, il titolo con «(seguito)»; nessun
  finale (l'avviso «nessun finale aperto» lo ricorda). Alternativa: chiederli nella finestra. Costo: `ChiusuraIn` e la
  finestra, senza migrazione.
- *L'EXP scelta alla chiusura vince su quella del finale* (come le ricompense vere, D252). Alternativa: l'EXP del
  finale sempre, senza campo alla chiusura. Costo: un campo in `ChiusuraIn` e nella finestra.
- *L'offerta aperta fa conoscere la missione* anche sopra una riga «non conosce» del Master: offrirla è un atto del
  Master più nuovo. Alternativa: la riga vince. Costo: l'ordine di due controlli in `_Lettore.conosce_missione`.
- *Dopo un rifiuto la missione non resta conosciuta* (se il PG non la conosceva per un'altra via). Alternativa:
  resta fra le «Conosciute». Costo: scrivere una riga di visione al rifiuto, senza migrazione.
- *Il Master vede il rifiuto nell'editor della missione* (la storia delle offerte), non come avviso del promemoria.
  Alternativa: un avviso «offerta rifiutata» in `avvisi`. Costo: `avvisi` in `app/missioni.py` e un campo «vista».

---

## D510 — Il tempo, la luna e le strade

> Divisa nel riordino del 10/12/2026: **D510-T** in [DECISIONI_TECNICHE.md](DECISIONI_TECNICHE.md).

Dal tavolo simulato del 7 dicembre (Supervisor al turno 150, N43: «Il tempo passa» ripropone tutti i 7 PG a ogni
apertura, non ci sono veglia e viaggio; domanda 11: velocità, distanze e veglia sono dati o restano narrati?).
Risposte dell'utente dell'8/12: «Il tempo passa» parte con i presenti al tavolo, e i chip dicono se sono accesi; fasi
della luna nel calendario (durata del ciclo in giorni e fase al giorno zero), distanze fra possedimenti in ore per
mezzo di trasporto (le regole non hanno velocità), veglia e viaggio come attività con i loro moltiplicatori. **Vincolo
dell'utente:** luna, distanze e viaggio saranno anche contratti della mappa futura (punto aperto grande): restano dati
semplici, facoltativi e sostituibili, senza controlli che li leghino a un modello di mappa e senza valori derivati da
cui dipendano altri pezzi.


**Da confermare:**
> Confermate da D525 (10/12), salvo dove D525 o D523 dicono altro.
- *Moltiplicatori di Veglia e Viaggio* (numeri di regola): di partenza uguali a «Fuori combattimento», il precedente
  più vicino (svegli, fuori dagli scontri). Nessun numero nuovo. Alternativa: Viaggio con una rigenerazione più bassa
  (la fatica), Veglia con un costo. Costo: dati soltanto, dal Master in Mondo › Risorse; nessun codice né migrazione.
- *Andata e ritorno:* una riga vale anche al ritorno finché il Master non scrive la riga del ritorno. Alternativa:
  righe sempre simmetriche, oppure sempre orientate (il ritorno va scritto). Costo: `ore_fra` in `app/viaggi.py`,
  senza migrazione.
- *Chi è al tavolo senza sessione:* i PG del gruppo che contano. Alternativa: tutti quelli che contano, anche fuori dal
  gruppo. Costo: `proposti_al_tavolo` in `routers/tempo.py`.

---

## D515 — I preset dei PNG come voci del catalogo

> Divisa nel riordino del 10/12/2026: **D515-T** in [DECISIONI_TECNICHE.md](DECISIONI_TECNICHE.md).

Lo studio di D514 ([STUDIO_PRESET_PNG.md](STUDIO_PRESET_PNG.md)), §5 cambiata dalle risposte della §8. Tre blocchi:
il blocco 1 fa P-1…P-4, il blocco 2 P-5 (le fonti delle concessioni) e P-7 (il ramo su richiesta e il contratto per un
LLM), il blocco 3 P-6 (l'editor e lo schermo per id) e P-8 (via i file YAML).

### Blocco 2 (P-5, P-7)


- **P-5. Le fonti del mondo** (`app/fonti_mondo.py`, risposte 1, 2, 8). Un'organizzazione (voce `regno`), un tipo di
  possedimento e un contesto sono voci e concedono da `concessione.fonte_id`; un possedimento e un rango sono righe
  del mondo e concedono dalle colonne nuove `concessione.possedimento_id` e `concessione.rango_id` (come la missione,
  D264; il CHECK `fonte` ne conta sei). Ognuna si registra con `registra_fonte`, che dice solo **chi la detiene**:
  - i membri (`appartenenza`) per l'organizzazione;
  - chi tiene il rango;
  - chi ci vive (`npcs.possedimento_id`) o ci si trova (`npcs.si_trova_id`) per il possedimento e il suo tipo. Lo dice
    la concessione con `vale_se` (`vive`, `si_trova`; il CHECK ora li ammette), come lo stato di un oggetto (D164);
  - chi è nell'attività mentre il tempo passa in quel contesto (`tempo.avanza_tempo` → `fonti_mondo.in_attivita`),
    calcolato in lettura: il contesto è detenuto solo per quel tempo, le vincolate valgono e poi tornano a ciò che vale
    fuori.
- **Una via per ogni fonte** (risposta 8). La fonte si indica in modo generico: tipo + id (`concessioni.fonte_per`,
  la rotta `GET/PUT /api/fonti/{tipo}/{id}/concessioni` per ogni tipo registrato con `editor`). Un cambio di ciò che
  il portatore detiene passa da `concessioni.istantanea` + `dopo_il_cambio`: le fonti e gli stati nuovi consegnano le
  loro non vincolate (`acquisita` ora accetta anche una fonte fuori dal catalogo), poi `allinea`. Nessun tipo ha codice
  lì. I punti che cambiano ciò che si detiene lo avvolgono con `fonti_mondo.cambio`: entrare, uscire e cambiare rango
  (`organizzazioni.entra`, `esce`, `imposta_rango`), «Vive a» (`archivio.colloca`), «Si trova a» (`persone.trova_a`),
  il tipo di un possedimento (`regni.modifica_possedimento`). Se nessuna fonte del mondo concede nulla non si legge
  niente in più (`qualcuna`).
- **La durata la dice la concessione** (risposta 1): la proposta dell'editor è «resta» per organizzazione e luogo,
  «vincolata» per rango e attività (`vincolata_proposta`). Le non vincolate di queste fonti si consegnano una volta
  per personaggio (`una_consegna`, D173), salvo un limite scritto.
- **PG e PNG per una strada sola** (risposta 2): chi detiene la fonte la riceve, PG, PNG o esemplare. Il generatore
  mostra ciò che il contesto dà al PNG che nasce: `POST /api/png/in-blocco` ha `dal_contesto` per ogni PNG (con la
  prova è la proposta; `fonti_mondo.del_portatore`).
- **Il mestiere resta una dotazione pescata** (`pg_abilita.dai`, blocco 1): vedi «Da confermare».
**Da confermare:**
> Confermate da D525 (10/12), salvo dove D525 o D523 dicono altro.
- *L'organizzazione la detiene chi ne è membro* (`appartenenza`), non il PG che ne è solo cittadino
  (`cittadinanza_id`). Alternativa: i partecipanti di D298 (membri e cittadini). Costo: `_org_detenute` e il cambio
  della cittadinanza dentro `fonti_mondo.cambio`.
- *Il contenitore non conta*: chi vive nel quartiere non vive nella città che lo contiene. Alternativa: la catena dei
  contenitori. Costo: `_luoghi`.
- *L'attività è quella del tempo che passa* (`avanza_tempo`, anche il turno di scontro): fuori da lì nessuno è in
  un'attività, e un'abilità vincolata di un contesto ha la sua istanza solo per quel tempo. Alternativa: un'attività
  in corso scritta sul portatore. Costo: una colonna, una revisione, lo schermo.
- *Una consegna per personaggio* per le non vincolate delle fonti del mondo: rientrare nella gilda non consegna di
  nuovo. Alternativa: a ogni ingresso, come uno status (D90). Costo: `una_consegna` in `registra_fonte`.
- *Il PG non ha un luogo*: ha membri e ranghi, non «Vive a» né «Si trova a». Alternativa: le due colonne anche sul PG.
  Costo: una revisione, `_luoghi`, lo schermo.
- *Il mestiere resta una dotazione pescata dal preset* (`pg_abilita.dai`, precedente D508 e §2.3 dello studio): il
  grado si pesca nella fascia (VI–IX) del pezzo, che una concessione (grado fisso) non sa dire. Alternativa: il preset
  come fonte registrata (`npc_preset` = chi lo detiene) e i pezzi d'abilità come sue concessioni. Costo:
  `registra_fonte("preset")` e spostare le abilità dei pezzi.
- *Il ramo arriva a chi detiene la fonte solo se ha la skill madre* (la regola dell'albero, D62): gli altri ricevono
  una nota. Alternativa: dare con il ramo anche la madre. Costo: `_esegui`.

---

## D516 — Il nome del mondo è un dato della campagna

> Parte tecnica: **D516-T** in [DECISIONI_TECNICHE.md](DECISIONI_TECNICHE.md).

L'utente (10/12), dai difetti del tavolo simulato del 7 dicembre (D504, «Lasciato»: «Aethermoor» non era un dato, esisteva
solo dentro il nome del calendario principale):

- La campagna ha il **nome del mondo** in cui si gioca. Lo scrive e lo cambia il Master; vuoto significa «non definito»
  (D6), e allora i testi non nominano un mondo.
- Ogni utente lo legge con il nome della campagna. Il benvenuto di un PG nuovo e la creazione guidata lo usano.
- Il valore di partenza della campagna di esempio è «Aethermoor», seme provvisorio (D26).

---

## D521 — Le risposte del 10 dicembre

L'autore (10/12) risponde alle domande rimaste aperte (DOMANDE_IN_SOSPESO, «Dal riordino del 10/12/2026»; D460).

- **Un PG conosce i regni a cui è legato**: il regno da cui è partito, quello di cui è cittadino e quelli verso cui ha
  una reputazione. Il nome si vede anche se il Master ha nascosto il regno (precisa D354 per questi casi).
- **Le reazioni sono istantanee**: il tempo di lancio vale solo per le azioni del proprio turno.
- **Un ramo matura al suo grado** (precisa D89): agisce al grado ereditato dalla skill madre, ma il progresso si
  calcola sul grado del ramo.
- **La dotazione di partenza nasce indossata** (chiude la domanda di D455): il PG parte con arma e armatura addosso, e
  i loro bonus valgono da subito.
- **Le Vesti di Stoffa danno +3 alla rigenerazione del Mana e +2 alla Difesa magica**, mentre sono indossate.
- **Il kit comune è una fonte sola** (precisa D459): una «Dotazione comune» che ogni PG riceve alla nascita, qualunque
  sia la sua classe.
- **Le «3 notti alla locanda» sono 3 buoni**: un oggetto «Buono per una notte alla locanda» che si consuma usandolo.
- **«Focus divino» dà potenza ai miracoli** di chi tiene il Simbolo Sacro; quanto è un seme provvisorio (D26).
- **Il valore degli oggetti per rarità, le frecce del kit e dei goblin, la probabilità del dente** li scrive chi
  costruisce come semi provvisori (D26), e il Master li cambia dal catalogo (chiude D457–D459 per i numeri).
- **L'incantesimo improvvisato parte dal più favorevole** per ogni parte, come oggi: conferma l'ordine di partenza.

---

## D522 — Ogni portatore può avere tutto

> **Estesa da D661.** Anche un oggetto può avere addosso uno status; il resto non cambia.

L'autore (10/12), sul tema T1 della mappa A001 ([A001](../artefatti/A001_mappa_strutture_dati.md)):

- **Un PG, un PNG e un esemplare sono portatori allo stesso modo.** Ciò che uno può avere (abilità, status, oggetti,
  classi, titoli, talenti, devozione, statistiche donate, appartenenze, reputazione…) lo può avere ognuno degli altri,
  se il Master glielo dà. Nessun limite di sistema (D112).
- I legami della mappa collegano portatori, regni e organizzazioni, luoghi e persone scritte a mano, ognuno indicato
  per quello che è.
- Ciò che il tavolo ha già scritto si tiene: i dati si convertono, non si ricreano.

---

## D525 — Le conferme del 10 dicembre

L'autore (10/12) chiude i blocchi «Da confermare» rimasti nelle decisioni.

- **Le scelte tecniche «Da confermare» sono confermate tutte**, come sono scritte; quelle che D523 cambia già (le
  chiavi accanto agli id) le chiude il lavoro sui riferimenti per id.
- **Un PNG nemico sconfitto dà EXP come una creatura del suo livello**, di rarità quella del livello: nella stima
  dello scontro e alla sua chiusura.
- **Chi vive in un luogo vive anche in ogni luogo che lo contiene** e ne riceve le concessioni (il quartiere e la
  città).
- **Le concessioni di un'organizzazione le ricevono i suoi membri**, non chi è solo cittadino (conferma).
- **Le parti lette di un oggetto le conosce chi le ha lette**, non chi tiene l'oggetto (conferma).
- **Una missione rifiutata resta conosciuta**, ma ferma a com'era al rifiuto: chi l'ha rifiutata non ne vede i
  progressi successivi.
- **Stordire non vale su sé stessi** (conferma).
- **In viaggio e in veglia la rigenerazione di partenza è quella fuori combattimento**; il Master la cambia (conferma).

---

## D527 — Le risposte alle ipotesi di DA_RIVEDERE

L'autore (10/12) risponde alle ipotesi ancora aperte che cambiano il tavolo.

**Cambia qualcosa:**
- **Il Bonus EXP moltiplica l'EXP** data a fine scontro: EXP × (1 + Bonus EXP %).
- **Un'aura fuori dagli scontri si riapplica da sola** a ogni cambio del portatore: la impara, la perde, si rialza,
  entra nel gruppo o ne esce.
- **«Incantatore» è vincolata alla classe ed ereditata dalle sue specializzazioni**: cambiando classe si perde; ciò che
  si è imparato resta.
- **Un PG può partire da un luogo qualsiasi**, non solo da un regno (i Liberi Confini).
- **Un tipo di possedimento può modificare il dominio** del regno che lo tiene.
- **Una condizione «usando» una sfera vale anche per un incantesimo lanciato con un nodo di quella sfera.**
- **Due chiusure di ciclo che concedono la stessa abilità**: la seconda dà un insight (D88).
- **Un morto non rigenera** finché non rinasce. Arrivare a 0 HP fuori da uno scontro si segnala al Master, che decide.
- **Uno status «finché l'origine lo mantiene» arrivato senza un'origine** prende la durata suggerita; senza, è perenne.
- **Il kit comune è una «dotazione»**: un tipo di fonte nuovo, che ogni PG ha dalla nascita (completa D521).
- **Una missione rifiutata si ferma per intero**: anche titolo, descrizione e finali restano com'erano (precisa D525).

**Resta com'è:**
- Le morti si sommano senza tetto e l'ora riparte dall'ultima; il riposo è solo tempo che passa.
- Una passiva «sempre» raggiunge chi entra tardi in uno scontro secondo il bersaglio scritto, nemici compresi.
- Chi è rianimato non riprende ciò che manteneva.
- Sciogliere un gruppo lascia aperte le sue missioni; senza capo le offerte le accetta chi ne ha la facoltà, o un
  giocatore membro.
- La reputazione verso il committente cambia solo se il committente è un PNG.
- Il dominio prende i modificatori del solo titolare, non dei vassalli; la capitale la sceglie il Master; archiviare
  un'organizzazione libera i suoi membri.
- Spinta e trazione cambiano solo la distanza: chi è elevato o coperto lo resta.
- Il gruppo può avere un capo: vale D332, e D125 è superata su questo punto.

**Rimandato:** voti, tabù e volontà del dio sono un contratto; si decide dopo.

---

## D531 — Il turno, la morte e le organizzazioni del giocatore

L'autore (11/12), sulle domande rimaste da DA_RIVEDERE:

- **«Fine turno» sulla plancia**: chi combatte nello scontro aperto non la può premere, il turno lo fa passare lo
  scontro. Fuori dallo scontro resta com'è.
- **La morte la segna solo il Master**, come per chi arriva a 0 HP fuori da uno scontro (D527).
- **Le organizzazioni del proprio personaggio** hanno una pagina loro, nel menu del giocatore.

---

## D532 — Gli usi al giorno e «Nuovo scontro»

L'autore (11/12):

- **«N usi al giorno»**: gli usi tornano 24 ore di gioco dopo il primo, come una ricarica di un giorno con N usi (D96),
  dentro e fuori dagli scontri.
- **«Nuovo scontro» sulla plancia**: chi combatte nello scontro aperto non lo può premere, il Master sì (precisa D531).
- **Sono limiti di base, e una concessione li toglie** (D112): un personaggio che può clonarsi o essere in più luoghi
  (l'ubiquità) può stare in più scontri insieme, o avviare routine mentre il corpo principale o un clone fanno scene con
  il Master. Vale anche per «Fine turno».

---

## D536 — La fiducia dei PNG è una nota del Master

L'autore (11/12): la fiducia di un PNG verso il gruppo, che cosa sa dei personaggi e i debiti fra loro sono **note del
Master** su quel PNG. Non sono reputazione né legami, e i giocatori non le vedono. Precisa D523 su questo punto.

---

## D538 — Si nasce umani, e la razza si cambia in gioco

L'autore (11/12): «I giocatori iniziano sempre umani, per cambiare razza possono farlo solo in gioco tramite missioni
di cambio razza».

- **I PG senza razza diventano umani.** I PNG no.
- **Il giocatore non chiede più una razza** (precisa D6). Il Master può sempre darla o toglierla.
- **Le razze doppie**: restano Elfo, Nano, Dragonide ed Elementale minore; «Elfi di Eldermoor», «Nani delle Montagne»,
  «Dragonborn dei Vulcani» ed «Elementali minori» non entrano nel catalogo. La loro descrizione va alla razza che resta,
  se la sua è vuota.

---

## D540 — I fatti di un PG portano il suo presente

L'autore (12/12), sullo studio del tempo asincrono ([STUDIO_TEMPO_ASINCRONO.md](../STUDIO_TEMPO_ASINCRONO.md) §8.2,
domanda 18; estende D472):

- **Ogni fatto di un PG è datato al suo presente**, non all'ora del mondo: l'uso di un'abilità, una ricompensa, un
  cambio di reputazione, come già il diario e i tiri. Se Brann è un giorno avanti, ciò che fa porta la data del suo
  giorno.
- Così si sa in che ordine sono successe le cose a chi è avanti e a chi è indietro: è la base per leggere il mondo a
  una data (le istantanee).
- I fatti del Master e del mondo restano all'ora del mondo.
- *Come è fatto.* D540-T, scelte tecniche 5820–5822.

---

## D541 — Il recupero di chi è indietro

> **Precisata da D693.** Conta anche l'uso di un'abilità senza meccanica.

L'autore (12/12), domanda 9 dello studio del tempo asincrono (precisa il §2.7 dello studio):

- **Chi è indietro recupera in due modi, a scelta**: giocando il tempo che gli manca, oppure saltando in avanti e
  vivendo l'intervallo a forfait, riposando o con le sue routine approvate (D381). A forfait perde il gioco di quei
  giorni e ne ha gli esiti.
- **Il salto a forfait lo chiede il giocatore e lo approva il Master**: accetta, ritocca o rifiuta, come una routine
  nuova. Non ha altri costi oltre al gioco perso.
- **Riparte R-2** (D468): il recupero a forfait è il calcolo dei blocchi delle routine letto sul presente del PG, e si
  fanno insieme.
- *Come è fatto.* D541-T, scelte tecniche 5823–5829.

---

## D542 — Le letture che osservano

L'autore (13/12), sul registro delle osservazioni (studio del tempo asincrono §5.2 punto 1, §8.3 C; completa D481):

- **Contano come osservazione le letture che mostrano lo stato di un'entità**: la scheda di un regno o di un luogo, e
  ciò che il Master rivela a un PG con la visione (un dato di un PNG, di un esemplare, di un PG). Il PG osserva
  l'entità al suo presente: chi è indietro e la cambia, o la guarda dopo che un altro l'ha già cambiata più avanti,
  dà al Master lo stesso avviso di contatto di D481.
- **Non contano gli elenchi e le mappe** che mostrano solo nomi e presenza: la mappa dei legami, il calendario, i
  bersagli del gesto. Pochi contatti, tutti significativi.
- *Come è fatto.* Scelte tecniche 5830–5832.

---

## D543 — L'improvvisato del giocatore è una richiesta al Master

L'autore (17/12), sulla domanda 1 del tavolo di gruppo del 16/12 («Sì, come richiesta»). Precisa D401:

- **Il giocatore compone l'incantesimo improvvisato e lo chiede al Master**: la richiesta (D13) porta tutto ciò che
  serve per lanciarlo (chi lancia, la definizione, i bersagli scelti, i gradi del paradigma) e non blocca il gioco.
- **Il Master la accetta, la accetta modificata o la rifiuta.** Accettata, l'incantesimo parte come se lo lanciasse
  il Master per quel personaggio (D401: stesse funzioni di ogni lancio). Modificata, il Master cambia il livello
  richiesto, che resta suo da giudicare. Rifiutata, non succede nulla.
- *Come è fatto.* D543-T.
- *Precisata da D544* (vale anche fuori dagli scontri).

## D544 — Anche fuori dagli scontri l'improvvisato del giocatore è una richiesta

L'autore (17/12), «Sì, anche il gesto». Estende D543 al gesto, l'azione fuori dagli scontri (D224):

- **Il giocatore che improvvisa un incantesimo fuori dagli scontri lo chiede al Master**, come nello scontro: la
  richiesta porta chi lancia, la definizione e i bersagli, e il Master la accetta, la accetta modificata (il livello
  richiesto) o la rifiuta.
- **Vale l'ultima**: una nuova richiesta dello stesso personaggio sostituisce quella ancora aperta.
- *Come è fatto.* D544-T.

## D545 — La chiusura di uno scontro non consuma le durate

L'autore (17/12), sulla domanda 10 del tavolo di gruppo del 16/12 («Li consuma il tempo»). Estende D49 a ogni status:

- **Uno status a turni resta addosso dopo lo scontro** con la durata che gli resta: la chiusura non fa passare tempo,
  e un turno sono 6 secondi di tempo di gioco come ogni altro (D15).
- **Lo consuma il tempo che passa**: «Il tempo passa», il riposo, il turno di un incontro o lo scontro seguente. Se
  nessun tempo passa fra due scontri, lo status entra nel secondo così com'era.
- **Alla chiusura finiscono solo** gli status che finiscono con lo scontro (D51) e quelli che chi li mantiene non
  segue più (D126). Il Master può sempre toglierne uno a mano (D49).

## D546 — Un mostro sa fare ciò che la sua specie concede

L'autore (17/12), sulla domanda 2 del tavolo di gruppo del 16/12 («Sì, sul modello»). Precisa D346, che lo diceva per
i famigli:

- **Le abilità e gli status di un mostro sono quelli che la sua specie concede**, come per ogni fonte (D113): la
  specie è il modello, e ciò che concede vale per ogni suo esemplare, famiglio o nemico in uno scontro.
- **Il Master li scrive una volta, sulla specie**, e non li applica a mano a ogni scontro. Ciò che vale per un solo
  esemplare resta una scelta del Master durante lo scontro (D49).
- *Come è fatto.* D546-T.

## D547 — Proteggere, provocare e intercettare sono abilità

L'autore (17/12), sulla domanda 3 del tavolo di gruppo del 16/12 («Sì, reindirizza, ma deve essere funzione di
un'abilità, non una mossa base»):

- **Nessun comando di base dello scontro protegge un compagno.** Chi sa proteggere, intercettare o provocare lo fa con
  un'abilità che lo descrive con i pezzi, concessa da una fonte come ogni altra (D113, D119).
- **Intercettare** è una reazione con l'operazione «reindirizza»: il colpo diretto a un alleato prende chi reagisce.
  **Provocare** è l'applicazione dello status «Provocazione» (D123): il provocato deve bersagliare chi lo ha
  provocato. Entrambi i pezzi esistono: un personaggio li ha se una sua fonte gli concede l'abilità.

## D548 — L'effetto di un talento è uno, e vale per chi lo ha

> **Precisata da D571.** La definizione non ha data; avere il talento sì.

L'autore (17/12), sulla domanda 4 del tavolo di gruppo del 16/12 e nelle precisazioni dello stesso giorno:

- **Un talento è uno solo per tutti.** Ciò che dà sta nella sua definizione: le abilità attive e passive che concede,
  gli status, gli effetti sui numeri. Lo stesso talento posseduto da due personaggi dà loro la stessa cosa.
- **Si scrive dove il Master lo incontra.** Alla creazione del talento e alla sua assegnazione, anche quando il
  talento nasce come abbozzo nel momento in cui lo si dà. Se un talento che esiste non dà ancora nulla, il Master
  glielo aggiunge lì.
- **Un cambio vale per chi lo ha già.** Se il Master decide che «Mente ampia» dà anche +5 all'Intelligenza, lo
  ricevono tutti quelli che hanno Mente ampia, PG e PNG. Non si separa un talento dal suo effetto: la centralizzazione
  di portatore, concessione e abilità esiste per questo.
- **D82 resta.** Il talento concede, l'abilità passiva agisce: un effetto sui numeri («MP massimi +10%», «Subisce −20%
  da Fuoco») è una passiva che il talento concede. Il Master non deve saperlo: la scrive come effetto del talento.
- **Caso separato, non deciso.** Un talento che evolve potrebbe derivare da un altro («Mente ampia: Amplificata»),
  con un'ereditarietà fra talenti, se servirà.

## D549 — Razze e oggetti danno effetti e resistenze come i talenti; un costo può essere in ogni risorsa

L'autore (17/12), sulla domanda 4 del tavolo di gruppo del 16/12 («sì a tutti e tre») e dopo D548 («Sì, razze e
oggetti»):

- **D548 vale anche per razze e oggetti.** Ciò che una razza o un oggetto dà sta nella sua definizione, si scrive dove
  il Master li incontra (la scheda di chi è di quella razza, l'editor dell'oggetto) e un cambio vale per tutti quelli
  che ne sono o che lo hanno, PG e PNG.
- **Una resistenza è un effetto come un altro.** «Subisce −20% da Fuoco» si scrive come effetto della razza o
  dell'oggetto; resta una passiva concessa (D82, D121): il tipo di danno è il suo dato, la percentuale è l'intensità
  con cui la fonte la concede (D112).
- **Un'abilità può costare ogni risorsa**, Punti Ferita compresi («10 PF a ogni cura»): le risorse fra cui si sceglie
  il costo sono quelle del catalogo, non un elenco fisso.

## D550 — Una correzione del Master porta un motivo facoltativo

L'autore (17/12), sulla domanda 5 del tavolo di gruppo del 16/12 (rilievo 19: «Imposta HP» è un valore assoluto,
senza causa nel registro):

- Quando il Master corregge un combattente in uno scontro (vita, risorse, a terra o in piedi, uno status tolto, un
  lancio interrotto) può scrivere **un motivo**. È facoltativo: senza, la correzione resta com'era.
- **Il registro dello scontro lo mostra** in coda alla riga della correzione, a chi legge quella riga: il Master e i
  giocatori. Il motivo non nasconde e non rivela nulla di più della riga: chi non vede un valore legge la riga senza
  il numero, con il motivo (D354).

## D551 — I giocatori leggono che il Master ha annullato

L'autore (17/12), sulla domanda 7 del tavolo di gruppo del 16/12 («Sì, visibile»):

- **La riga «Master: ultima azione annullata.» la leggono tutti**, nello scontro: chi gioca sa che il registro è
  tornato indietro, invece di vederlo cambiare senza spiegazione. Il programma lo faceva già.

## D552 — «Annulla» conserva i tiri

L'autore (17/12), sulla domanda 8 del tavolo di gruppo del 16/12 («Conserva i tiri»):

- **Annullare serve a correggere un errore di mano, non a ritentare un esito.** I dadi dell'azione annullata restano:
  se subito dopo si ripete la stessa azione (chi agisce, l'abilità, i bersagli e le scelte), vale lo stesso esito, e
  il registro dice «Stessi dadi dell'azione annullata.».
- **Un'azione diversa tira di nuovo**, e così la stessa azione dopo un'altra mossa (un fine turno, una correzione). I
  tiri dati a mano dal tavolo valgono sempre per primi.
- *Come è fatto.* D552-T.

## D553 — Come si chiude uno scontro: allenamento, resa e il bottino dell'incontro

L'autore (17/12), sulla domanda 9 del tavolo di gruppo del 16/12 («Esiti allenamento e resa, Bottino automatico,
Bottino dal Master»), e sul bottino («Sì, ma tieni il contratto del testo»):

- **Un nemico può finire in allenamento.** Accanto ad abbattuto, catturato, arreso e fuggito (D506), l'avversario di
  un allenamento chiude lo scontro in piedi e dà una parte dell'EXP. Anche chi si arrende ha la sua parte. Le due
  parti sono numeri del Master: la resa parte da 1 (come abbattuto, D506), l'allenamento da 0,5.
- **Il bottino dell'incontro è fatto di oggetti del catalogo**, ognuno con la sua quantità. Il testo libero del
  bottino resta accanto: il programma non lo trasforma in oggetti.
- **Alla vittoria il bottino dell'incontro arriva da solo**: la chiusura dello scontro lo propone già dato a un PG, e
  il Master lo distribuisce come vuole, o lo lascia all'incontro. Vince il gruppo che ha almeno un nemico abbattuto,
  catturato o arreso.
- *Come è fatto.* D553-T.

## D554 — Le offerte che non sono oggetti: razza, titolo, «Rimanda»; la storia della razza

L'autore (17/12), sulla domanda 11 del tavolo di gruppo del 16/12 («sì a tutti e tre»):

- **Un'offerta può dare una fonte o un'altra voce del catalogo** (una razza, un titolo, un talento, uno status…), non
  solo oggetti. La offre il Master, a un PG; accettando, il PG la riceve come la riceverebbe da una ricompensa di
  missione. Tutto passa insieme o niente: se una voce non si può dare (il PG è già di quella razza), l'offerta non si
  accetta. Precisa D500 e D538 (la razza si cambia in gioco: anche con un patto).
- **Il destinatario può rimandare.** «Rimanda» lascia l'offerta aperta: ci pensa, e chi offre vede che è stata
  rimandata. Restano accetta, rifiuta e, per chi offre, ritira.
- **Ogni cambio di razza lascia una riga di storia**, con la razza di prima e quella dopo, i nomi di allora, la
  sessione e chi l'ha cambiata. La prima razza di chi non ne ha mai avuta (la nascita) non è un cambio.
- *Come è fatto.* D554-T.

## D555 — L'anteprima dice il critico; i dadi tirati restano nel registro

L'autore (17/12), sulla domanda 14 del tavolo di gruppo del 16/12 («sì a entrambe»):

- **L'anteprima di un'azione dice, accanto alla probabilità di colpire, quella di un critico**, per ogni bersaglio.
- **I d100 che il programma tira restano nel registro dello scontro**, in una riga «Dadi: …» dopo l'azione, e li
  legge chi gioca: si può verificare la «sfortuna». La riga non mostra le soglie che direbbero un valore del bersaglio
  (D354); i tiri dati a mano dal tavolo hanno già la loro riga.
- *Come è fatto.* D555-T.

## D556 — Un PNG ha la vita anche fuori dallo scontro

> **Precisata da D586.** Che cosa vuol dire che un PNG è stato visto.

L'autore (17/12), sulla domanda 13 del tavolo di gruppo del 16/12 («sì», la prima delle due):

- **Un PNG ha risorse correnti come un PG**: fuori dallo scontro un colpo lo ferisce, una cura lo rimette in piedi, e
  il valore resta. Il programma lo faceva già (D224, D233): la decisione lo conferma, con un test.
- *La seconda domanda* (un PNG visto entra nei Legami di chi lo vede) resta aperta: manca che cosa vuol dire «visto»
  (DOMANDE_IN_SOSPESO, domanda 13).

## D557 — Il talento lo sceglie il Master, con un promemoria; la Fede la sblocca il dio

> **Precisata da D570.** Quando spetta un talento, e di quale rarità, lo dice la scala di D18, non un ritmo fisso.

L'autore (17/12), sulla domanda 15 del tavolo di gruppo del 16/12:

- **Il talento lo sceglie il Master**, in base a come il PG ha giocato. Il programma gli ricorda a chi spetta: quando
  un PG sale a un livello multiplo di `livello_talento_ogni` (5 nel seme, un valore che il Master cambia), il Master
  riceve un avviso.
- **La Fede resta com'è** (D16): la sblocca il dio, e la dà il Master. Si rende solo visibile: un miracolo con la Fede
  a 0 lo dice sulla scheda, e dice chi la sblocca.
- *Come è fatto.* D557-T.

## D558 — Chiudere una missione: la proposta, le offerte ritirate, il passo detto dal giocatore

L'autore (17/12), sulla domanda 12 del tavolo di gruppo del 16/12 («sì a tutti e tre»):

- **Il programma propone al Master di chiudere** quando le condizioni di un finale sono tutte fatte: un avviso fra
  quelli delle missioni. Non chiude da solo (D257).
- **Chiudere ritira le offerte rimaste aperte**: le condivisioni di quella partecipazione e le offerte della stessa
  missione, da parte di un PNG, ai PG che l'hanno chiusa. Restano come storia.
- **Il giocatore dice fatto un passo** come richiesta al Master (D13): se il Master accetta, il passo si spunta. I
  passi li spunta sempre il Master (D246).
- *Come è fatto.* D558-T.

## D559 — «A terra» è uno status, e non toglie la vita

L'autore (17/12), sulla domanda 6 del tavolo di gruppo del 16/12 («sono due cose diverse»):

- **«A terra» non porta gli HP a 0.** È uno status del catalogo, con la sua durata e ciò che lo toglie.
- **Arrivare a 0 HP è un'altra cosa** e resta com'è: chi è a 0 HP non agisce, e una cura lo rialza (D399).
- *Come è fatto.* D559-T.

## D560 — Chi è a 0 HP è «inerme»

L'autore (18/12), dopo D559. Precisa i nomi di D371 e D399, non le regole:

- **Chi arriva a 0 HP si dice «inerme»**, non più «a terra»: sulla plancia, nel registro e nella vita a parole (Illeso,
  Ferito, Gravemente ferito, Inerme). «A terra» resta solo il nome dello status (D559).
- *Come è fatto.* D560-T.

---

## D561 — Il mondo a un'ora: chi è indietro trova le cose com'erano

> **Precisata da D562.** Si può scrivere nel passato, con il merge: «nessuno cambia il passato» vale finché il cambio
> non passa da lì.
> **Precisata da D567.** Il viaggio è un ramo; sotto la frontiera lo concede una passiva.

L'autore (13/12 e 14/12), domanda 16 dello studio del tempo asincrono, prima metà (studio §9; precisa D388 e D473):

- **Il Master guarda il mondo a qualunque ora sopra la frontiera**, anche a un'ora in cui non c'è nessun PG.
- **Chi è indietro trova un PNG o un esemplare com'era al suo presente**, non come lo ha lasciato chi è più avanti: se
  Brann colpisce Teodoro al giorno 12, Lyra al giorno 10 lo trova sano.
- **Si ricorda com'era prima di ogni cambio**, e il tempo fra un cambio e la lettura passa come sempre (il tempo pigro,
  D388). Nessuno cambia il passato: chi è indietro agisce sull'entità vera, ed è un contatto (D473).
- **Il viaggio nel tempo** resta nella zona in movimento, sopra la frontiera: sotto, la storia è fissata (studio
  §2.10).
- Resta aperta la seconda metà della domanda 16: sotto la frontiera le versioni si buttano?
- *Come è fatto.* D561-T, scelte tecniche 5840–5846.

---

## D562 — Scrivere nel passato: il merge

> **Precisata da D594.** Di ciò che un PG ha solo visto conta il valore, al grado a cui l'ha visto.
> **Precisata da D581.** Ciò che chi viaggia vede nel futuro non è fissato finché non lo osserva un altro PG.

L'autore (14/12), sullo studio del tempo asincrono (§9, radice 1 delle domande su Tempus; precisa D473 e D561):

- **Si può scrivere nel passato** (il dardo che colpisce due ore fa, il lupo salvato al giorno 10), **come in un merge**:
  se il cambio non tocca il giocato dei giocatori si applica da solo; se lo tocca, decide il Master caso per caso
  (canone, paradosso, backlash di Tempus, conseguenza differita: D473, D566).
- **Il giocato** è ciò che un PG ha visto o toccato (D481, D542), dopo l'ora del cambio.
- **Si controllano l'entità cambiata e i fatti che la citano** dopo quell'ora (l'uccisione del lupo, la ricompensa di
  chi l'ha ucciso). Le conseguenze più lontane (il branco disperso) le racconta il Master.
- **L'effetto del cambio è solo ciò che il gesto cambia**: il mondo cresciuto o il catalogo cambiato fra quell'ora e
  oggi non contano come conflitto.
- **Il bersaglio reagisce a quell'ora**, con ciò che aveva allora (ricariche, usi per turno, risorse). A reagire sceglie
  chi reagisce: il Master per un PNG, il giocatore per un PG (D13). Scartata la regola «ciò che arriva dal passato non
  si reagisce»: farebbe di Tempus l'arma contro ogni parata e dipenderebbe da come arriva il colpo (D112, D121).
- Fuori dagli scontri non cambia nulla: lì le reazioni non ci sono già oggi.
- *Come è fatto.* D562-T.

---

## D563 — Il costo del viaggio nel tempo

> **Precisata da D576 e D577.** Il paradosso lo paga chi impedisce il fatto che ha visto; se chi lo impedisce non sapeva, chi
> ha viaggiato.
> **Precisata da D584.** «Quanto cambia» conta anche i fatti caduti a catena, ognuno con il peso del suo genere.
> **Precisata da D602.** L'esperienza fatta in un futuro che non si avvera resta: il freno è la fatica temporale.

L'autore (14/12), radici 2 e 3 delle domande su Tempus (studio §9, §2.10; precisa D391):

- **Il tempo proprio di chi viaggia va solo avanti**: ricariche, durate dei propri status, rigenerazione e risorse spese
  seguono il tempo che ha vissuto lui, non il suo presente. Tornare indietro non rimborsa niente, saltare avanti non
  ricarica niente.
- **Il paradosso pesa nel backlash di Tempus** (D391) per tre fattori: **chi l'ha visto** (quanti PG hanno osservato o
  toccato ciò che il cambio contraddice), **quanto cambia** (solo i cambi in conflitto, con un peso per genere di cambio
  che è una regola del Master, valori di partenza provvisori: D26) e **la fatica temporale**.
- **La fatica temporale è uno status**, con le regole di ogni status: **+10% al costo degli incantesimi**, un valore che
  le passive di chi la porta possono cambiare (D112). Si toglie passando un turno intero al presente da cui era partito
  il primo dei viaggi che la porta (l'istanza più vecchia).

---

## D564 — Chi è indietro non vede ciò che è cresciuto dopo

> **Precisata da D571 e D572.** Vale per ciò che il PNG ha, non per le definizioni; anche la razza è crescita datata.

L'autore (14/12), sul seme delle istantanee (studio §9; estende D540 e D561):

- **La crescita di un PNG è un fatto datato**, con com'era prima e com'è dopo (livello, gradi, statistiche, titoli,
  talenti, classi), come i fatti di un PG (D540).
- **Chi è indietro vede un PNG senza la crescita successiva al suo presente**: se al giorno 10 si insegna a Orsino
  «Parata III», Lyra al giorno 9 lo trova con «Parata II».
- **La crescita dopo l'ora di un cambio è giocato** (D562): una scrittura nel passato che la contraddice va al Master.
  Insegnare una mossa nel passato vale per gli scontri non ancora giocati; se tocca uno scontro già giocato, decide il
  Master.
- **Regni e luoghi ricordano con le date**: ogni loro dato che cambia nel tempo ha l'ora da cui vale e quella fino a
  cui vale, come già le relazioni fra regni e la posizione dei luoghi. Una storia sola per ciascuno.
- *Come è fatto.* D564-T.

---

## D565 — A un gesto non si reagisce se la reazione non lo permette

L'autore (14/12), sul dardo di Erica (studio §9):

- **Quando si può reagire lo dice la condizione della reazione**, non il gesto che arriva: per esempio «solo se vede chi
  attacca», con la visione (D354). Un agguato o un colpo alle spalle funziona perché chi è colpito non vede, nel
  presente come nel passato.
- Se la condizione «vede chi attacca» non esiste ancora, è quello il pezzo che manca (D119).

---

## D566 — Conseguenze differite, somme e annunci

> **Precisata da D567.** Il viaggio nella storia fissata è un ramo, concesso da una passiva.
> **Precisata da D585.** L'annuncio di una correzione arriva solo se il fatto è pubblico.

L'autore (14/12), domande 6, 7 e 12 dello studio del tempo asincrono, riviste con il merge (D562):

- **Una conseguenza differita atterra subito dopo l'ultima volta che un PG ha visto o toccato l'entità**: nessuno ha
  giocato quel tratto, quindi il cambio è pulito per costruzione.
- **Si sommano senza conflitto**, qualunque sia l'ordine in cui arrivano: le misure di regni e luoghi (popolazione,
  ricchezza…), la reputazione, il denaro e i mercati. Ciò che è unico non si somma: l'ultima spada in vendita la prende
  chi arriva primo, e chi arriva secondo trova un conflitto.
- **Un annuncio arriva a ciascuno al suo presente**, quando ci arriva, e solo da allora conta come visto da lui.
- Resta aperto, da discutere a parte: viaggiare nella storia fissata, sotto la frontiera (ritocca la cronaca giocata o
  apre una linea parallela?), e con esso la seconda metà della domanda 16.

---

## D567 — Ogni viaggio nel tempo è un ramo

> **Precisata da D569.** Solo «Annulla» riporta indietro la frontiera.
> **Precisata da D580 e D582.** Il salto in avanti di sola andata non apre un ramo; il viaggio lascia un socket.
> **Precisata da D585.** Gli altri ricevono un annuncio solo se il fatto corretto è pubblico; altrimenti lo scoprono guardando.

L'autore (14/12), radice 4 delle domande su Tempus (studio §10; precisa D470, D561, D562, D566):

- **La frontiera va solo avanti.** Resta il presente più indietro fra chi conta, ma non torna mai indietro: chi viaggia
  nel passato non la sposta. Sotto la frontiera la storia è fissata.
- **Ogni viaggio nel tempo apre un ramo**, come in git: ciò che chi viaggia vive e cambia nel passato sta nel suo ramo,
  che parte dall'ora a cui torna. Sopra la frontiera il ramo si apre con Tempus; **attraversare la frontiera**, nella
  storia fissata, lo concede solo una passiva (D112, D113).
- **Quanto indietro** è un dato della passiva, che altre passive possono cambiare. Il mondo ricorda com'erano le cose
  fino alla portata più lunga fra le passive della campagna; sotto non ricorda nulla (chiude la seconda metà della
  domanda 16).
- **Il ramo si fonde nel mondo quando il viaggio finisce**: al ritorno al proprio presente, o se chi viaggia muore o
  resta nel passato. Non si abbandona. La fusione è il merge di D562: pulita se non tocca il giocato, al Master se lo
  tocca.
- **Chi entra nel ramo**: chi ha la passiva, e chi viaggia con lui se la passiva lo concede. PNG e oggetti del passato
  toccati nel ramo ci entrano com'erano, e tornano nel mondo solo con la fusione.
- **Un ramo dentro un ramo si può**: si fondono a catena, il più interno per primo. Ogni viaggio aggiunge fatica
  temporale e paradosso (D563).
- **Chi vede il ramo prima della fusione**: il Master e chi è nel ramo. Gli altri lo scoprono quando la fusione arriva
  al loro presente, come un annuncio (D566).
- **La cronaca resta com'era, con il segno della fusione** (D263): il diario di Lyra dice ancora «morto», con «fuso dal
  ramo di Erica, giorno 10» e il rimando a com'è ora. Una cronaca sola, con la storia delle fusioni.
- **La storia di chi viaggia è giocato**: ciò che ha vissuto dopo l'ora a cui torna l'ha visto lui. Cambiarlo è un
  conflitto per il Master, e il paradosso pesa (D563).

---

## D569 — La frontiera va solo avanti: chi rientra riparte da lì

> **Precisata da D573.** La fine di un evento può riportare indietro la frontiera.

L'autore (19/12), sul contrasto fra D567 e D470, D270 («Va bene»). Precisa D470, D541 e D567, e conferma la sua risposta
del 14/12 sul rientro:

- **Chi rientra nella conta ed è indietro riparte dalla frontiera.** Il tempo che gli manca lo vive a forfait: riposo,
  rigenerazione e ricariche, solo sulla sua scheda. Il mondo resta com'è, perché sotto la frontiera la storia è fissata.
- **Quei giorni non li può più giocare**, se non con una passiva che attraversa la frontiera (D567). Un'assenza non è un
  viaggio nel tempo e non va punita.
- **Vale solo per chi era fuori dalla conta.** Chi è indietro ma conta tiene ferma la frontiera, e sceglie come
  recuperare (D541).
- **Solo «Annulla» riporta indietro la frontiera** (D270, D469), di quanto l'aveva fatta avanzare l'azione annullata:
  quell'azione non è mai avvenuta.
- *Come è fatto.* D569-T.

---

## D570 — Il talento lo sceglie il Master; quando, e di quale rarità, lo dice la scala

L'autore (19/12), sul contrasto fra D557 e D18. Precisa tutte e due:

- **Il Master sceglie il talento** (D557), in base a come il PG ha giocato.
- **La scala di D18 dice a quali livelli ne spetta uno, e di quale rarità.** Il promemoria al Master dice tutte e due le
  cose. Un livello che la scala non definisce (80–95, oltre il 100) non dà niente, e non si estrapola.
- **La scala è del Master**, che la cambia.
- Punti da conservare, mercato ed evoluzione restano il contratto di D18.
- *Come è fatto.* D570-T.

---

## D571 — Una definizione vale sempre; averla è un fatto datato

L'autore (19/12), sul contrasto fra D548, D549 e D564. Valgono tutte e due, su cose diverse:

- **La definizione di un talento, di una razza o di un oggetto non ha data.** Se il Master le aggiunge un effetto, vale
  per tutti quelli che l'hanno (D548, D549), anche per chi legge un PNG a un'ora passata.
- **Avere quel talento, quella razza o quell'oggetto ha una data.** Chi è indietro non vede ciò che il PNG ha ricevuto
  dopo il suo presente (D564).

---

## D572 — Anche la razza di un PNG è crescita datata

L'autore (19/12). Precisa D564 con D554:

- **Il cambio di razza entra fra le cose che crescono** (livello, gradi, statistiche, titoli, talenti, classi): chi è
  indietro vede il PNG con la razza che aveva al suo presente.
- **La storia è quella che c'è già** (D554): la razza di prima, quella dopo e quando. Non ne nasce una seconda.

---

## D573 — La frontiera alla fine di un evento e per un PG nuovo

L'autore (19/12: «Confermo entrambe»). Precisa D468, D474 e D569:

- **Finito un evento, chi non partecipava torna a contare dal suo presente**, anche se è più indietro della frontiera: i
  giorni che non ha giocato li gioca, e la frontiera lo aspetta. Con «Annulla» (D569) è l'altro caso in cui la frontiera
  torna indietro.
- **Un PG nuovo nasce alla frontiera**, se questa è più avanti dell'ora del mondo; altrimenti all'ora del mondo, come
  prima (D468). In tutti e due i casi la frontiera non torna indietro.
- *Come è fatto.* D573-T.

---

## D574 — Le relazioni fra personaggi sono come quelle fra regni

L'autore (14/12, registrata il 19/12), domanda 2 della spec del viaggio nel tempo. Estende ai personaggi D296:

- **Una relazione fra personaggi ha un tipo del catalogo**, un giorno in cui comincia ed eventualmente uno in cui
  finisce, sull'orologio della campagna, ed è pubblica o no.
- **Chi conosce una relazione non pubblica lo decide la visione** (D354).
- **I legami della mappa restano percezione**: la differenza fra ciò che un PG crede e ciò che è vero è gioco.
- **I casati come organizzazioni** restano un pezzo a parte, per le dinastie.
- **La successione al consorte** si aggiunge solo quando una campagna la usa; fino ad allora è una regola narrata.
- Da costruire.

---

## D575 — La storia è fatta di nodi e di legami

> **Precisata da D576–D579.** Chi ha visto un fatto, che cosa può impedire e chi paga.
> **Precisata da D582.** Da dove vengono le condizioni, e che cosa succede a un ruolo conteso.
> **Precisata da D598.** Un evento produce un ruolo («il seggio va a chi la legge indica»), non una persona.

L'autore (14/12, registrata il 19/12: «Sì»), domanda 3 della spec del viaggio nel tempo:

- **Un nodo è un fatto a una data**: un'entità, che cosa se ne legge, quando. Per esempio l'amante di Valeric il 320.
- **Un legame unisce un evento a un nodo**: l'evento lo richiede oppure lo produce, e il legame dice quale valore si
  aspetta. Due eventi possono aspettarsi valori diversi dallo stesso nodo.
- Resta aperto quanto a lungo chi ha osservato un fatto può ancora impedirlo (le finestre): dipende dalle domande G1–G5
  della spec.
- Da costruire con il viaggio nel tempo. *Come è fatto.* D575-T.

---

## D576 — Il paradosso lo paga chi impedisce il fatto che ha visto

> **Precisata da D577.** Se lo impedisce chi non sapeva, paga chi ha viaggiato.
> **Precisata da D578.** Che cosa vuol dire aver visto.
> **Precisata da D579.** Vale anche per chi lo impedisce per via indiretta.

L'autore (19/12: «Paga Jermaine»), domanda G1 della spec del viaggio nel tempo. Precisa D563:

- **Chi ha osservato un fatto futuro e poi lo impedisce paga il paradosso**: sapeva, e ha scelto di agire. Non lo paga
  chi ha viaggiato e vede il suo futuro non avverarsi.
- Per esempio: Erica nel futuro sposa Valeric, il 320. Jermaine lo vede e prima di quel giorno lo impedisce: paga
  Jermaine.
- Resta aperto che cosa succede se lo impedisce chi non sapeva nulla (G2).
- Da costruire con il viaggio nel tempo.

---

## D577 — Se lo impedisce chi non sapeva, il paradosso lo paga chi ha viaggiato

> **Precisata da D578.** Chi ne ha solo sentito parlare vale come chi non sapeva.
> **Precisata da D581.** Un fatto che nessun altro PG ha osservato si smentisce senza costo.

L'autore (19/12: «Paga Erica»), domanda G2 della spec del viaggio nel tempo. Completa D576:

- **L'azione di chi non sapeva avviene**: non si vieta mai (D473). Il fatto futuro non si avvera.
- **Il paradosso lo paga chi aveva scritto quel futuro con il suo viaggio**: chi scrive un futuro si prende il rischio
  che qualcuno lo smentisca senza saperlo. Chi non sapeva non paga nulla.
- Per esempio: Erica nel futuro sposa Valeric, il 320, e Jermaine l'ha visto. Brann non ne sa nulla e sposa Valeric il
  315: paga Erica.
- Vale per un fatto che un altro PG ha già osservato. Un fatto che nessuno ha osservato si smentisce senza costo (spec
  §6.1, ancora da registrare).
- Da costruire con il viaggio nel tempo.

---

## D578 — Un fatto futuro l'ha visto chi ne ha visione, non chi ne ha sentito parlare

L'autore (19/12: «Confermo»), domanda G3 della spec del viaggio nel tempo. Precisa D354, D576 e D577:

- **Basta averlo visto in parte**: vale una visione di qualunque grado.
- **Chi ha viaggiato insieme e c'era l'ha visto.**
- **Un racconto non basta**: è una voce, e può essere falsa. Chi lo impedisce dopo averlo solo sentito raccontare non
  paga: per il paradosso è come chi non sapeva (D577).
- Saperlo da un altro resta una fonte della visione per tutto il resto (D354).
- Da costruire con il viaggio nel tempo.

---

## D579 — È visto solo il fatto osservato, e impedirlo per via indiretta costa uguale

L'autore (19/12: «Confermo entrambe»), domande G4 e G5 della spec del viaggio nel tempo. Precisa D575 e D576:

- **È visto solo il fatto osservato**, non tutto il viaggio di cui fa parte. I fatti da cui dipende restano ipotetici.
- **Chi ha visto un fatto può impedirlo anche per via indiretta**, agendo su un fatto da cui dipende e che non ha visto.
  Paga il paradosso come se lo avesse impedito direttamente (D576).
- **Paga anche se non sapeva che i due fatti erano collegati**, e il programma non avvisa il giocatore prima del gesto:
  gli rivelerebbe un legame che il suo PG non conosce.
- Chi impedisce un fatto del viaggio che non ha visto, e da cui il fatto visto non dipende, non paga: vale D577.
- Per esempio: Erica nel futuro seduce Valeric e poi lo sposa, il 320. Jermaine ha visto solo il matrimonio. Se fa
  fallire la seduzione e il matrimonio salta, paga.
- Da costruire con il viaggio nel tempo.

---

## D580 — Fin dove si viaggia in avanti

> **Precisata da D603 e D604.** La portata presa dopo vale da quando la si ha; il viaggio oltre il presente più avanzato
> si chiama «viaggio nell'ipotetico».

L'autore (14/12, registrata il 19/12: «Sì, registrali»), dalla spec del viaggio nel tempo §2. Precisa D567:

- **Fino al presente più avanzato basta Tempus**: lo usa il PG, o qualcuno nel futuro lo porta avanti. Il salto non fa
  vivere il tempo: niente rigenerazione né ricariche. Senza Tempus c'è il recupero (D541). Un salto di sola andata non
  lascia nulla: chi salta è solo più avanti.
- **Oltre il presente più avanzato serve una passiva**, fino alla sua portata.
- **Oltre l'ora del mondo si può andare**: il Master riceve una richiesta per preparare quel tratto, e il gioco va avanti
  (D13).
- **Il viaggio nello spazio (Spatium) sta nel presente** e non è un viaggio nel tempo.
- **I PNG che viaggiano nel tempo** sono rimandati a quando ci sarà l'LLM.
- Da costruire.

---

## D581 — Un fatto futuro si conferma quando un altro PG lo osserva

> **Precisata da D600.** Resta in attesa anche ciò che dipende da un fatto che aspetta il Master.

L'autore (14/12, registrata il 19/12), l'«effetto garante», spec §3.4 e §6.1. Precisa D562, D575 e D577:

- **Un fatto futuro è ipotetico** finché nessun altro PG lo osserva. Si può smentire senza costo. Se non lo osserva
  nessuno, lo conferma la frontiera.
- **Quando un altro PG lo osserva è garantito**: impedirlo costa un paradosso (chi paga: D576–D579).
- **Chi l'ha osservato ha sul calendario una finestra per impedirlo**, che si chiude quando il suo presente arriva alla
  data del fatto.
- **Se la frontiera passa la data mentre un viaggio ancora aperto può cambiare quel fatto**, il fatto resta in attesa.
- **Alla verifica** il fatto è confermato se il mondo di quel giorno è come ci si aspettava. Altrimenti è divergente, e
  cade anche ciò che lo richiedeva.
- Da costruire.

---

## D582 — Un viaggio nel tempo lascia un socket

L'autore (14/12, registrata il 19/12), spec §3 e §6.2. Precisa D567 e D575:

- **Il socket di un viaggio** dice da quando parte, in che direzione va (passato o futuro), quali eventi contiene,
  quando finisce e quali fatti aspettano ancora una verifica.
- **Il mondo contiene solo ciò che è confermato**; ciò che attende sta nel socket.
- **Le condizioni di un evento** vengono dal sistema (ciò che cita esiste ancora, ciò che è unico è ancora libero, valgono
  le condizioni del catalogo) o dal Master, che le scrive quando il viaggio nasce e mai dopo.
- **È un'eccezione voluta a D10 e D30**: il sistema legge da solo le condizioni scritte come dati; il Master giudica solo
  quelle che non diventano dati («il popolo ama Lucia»). Chi conduce, anche un LLM, non deve poter riscrivere gli eventi
  a suo comodo.
- **Due viaggi condividono un fatto** solo se leggono la stessa cosa della stessa entità nello stesso giorno.
- **Un ruolo conteso lo vince chi lo occupa il giorno in cui serve**, non chi ci è arrivato per primo.
- **Chi scende sotto la frontiera e tocca un fatto del viaggio di un altro lo riapre**: è un conflitto fra viaggiatori.
  Se tocca un fatto già visto che non viene da un viaggio, va al Master (D562).
- Da costruire. *Come è fatto.* D582-T.

---

## D583 — Che cosa porta con sé chi torna

L'autore (14/12, registrata il 19/12), spec §7. Completa D563:

- **Chi torna porta ciò che ha vissuto lui**: esperienza, livelli, conoscenza, segreti.
- **I fatti del mondo valgono dalla loro data**: il titolo preso al 345 vale dal 345.
- **Il viaggio nel futuro serve a sapere e a preparare**: ciò che ci si fa resta ipotetico finché non si conferma (D581).
- Da costruire.

---

## D584 — Il paradosso conta i fatti caduti, ognuno con il suo peso

L'autore (19/12: «Confermo entrambe»), sul contrasto fra D563 e ciò che aveva detto il 14/12. Precisa D563:

- **«Quanto cambia» sono i fatti che cambiano esito, anche a catena**: ciò che dipendeva da un fatto caduto conta con lui.
- **Ogni fatto pesa secondo il genere del cambio**, una regola del Master con valori di partenza provvisori (D26), come
  diceva già D563.
- Per esempio: se salta il matrimonio e con lui l'incoronazione, contano tutti e due, e l'incoronazione può pesare di
  più.
- Gli altri due fattori restano: chi l'ha visto e la fatica temporale (D563).
- Da costruire.

---

## D585 — Una correzione si annuncia solo se il fatto è pubblico

L'autore (19/12: «Confermo entrambe»), sul contrasto fra D567 e ciò che aveva detto il 14/12. Precisa D566 e D567:

- **Se il fatto corretto è pubblico**, ciascuno riceve un annuncio quando la correzione arriva al suo presente (D566).
- **Altrimenti lo si scopre guardando** (D542): fino ad allora resta ciò che si era visto.
- Vale per ogni correzione del passato: la fusione di un viaggio e un fatto riaperto.
- Per esempio: la morte di un re arriva a tutti; un amante segreto cambiato lo scopre chi va a guardare.
- Da costruire.

---

## D586 — Un PNG entra nei Legami di chi l'ha incontrato

> **Precisata da D588 e D589.** Chi si è incontrato resta con il nome di allora; si incontra una personalità, non il PNG.

L'autore (17/12: «sì»; 19/12: «Confermo»), domande 13 e 16 del tavolo di gruppo del 16/12. Completa D556:

- **Un PNG incontrato entra nei Legami del PG.** È un incontro ognuno di questi casi:
  - il PG e il PNG sono stati nello stesso scontro;
  - uno dei due ha usato qualcosa sull'altro, anche fuori da uno scontro;
  - il Master lo presenta, per chi si incontra solo a voce.
- **Un PNG nascosto, che il PG non riesce a vedere, non è incontrato** finché non viene scoperto.
- *Come è fatto.* D586-T.

---

## D587 — Un PG ricorda ciò che ha incontrato, com'era

> **Precisata da D593.** Da quale grado nasce un ricordo, e che cosa ricordano PNG e organizzazioni.

L'autore (20/12: «Vedi la visione come un filtro che legge ciò che incontri nel momento in cui lo incontri,
registrandolo»; poi «Sì»), domande M1, M2, M3 e R8 dello studio sulla visione nel tempo. Completa D354:

- **La visione filtra un fatto di gioco nel momento in cui il PG lo incontra. Ciò che passa diventa un suo ricordo**: il
  valore che ha visto, con quale grado, sotto quale nome, il giorno e da dove l'ha saputo.
- **Il ricordo non si aggiorna da solo.** Lyra ha letto «40 su 60» il giorno 312: se Orsino guarisce, lei ricorda 40
  finché non lo rivede.
- **Resta la storia dei ricordi**, non solo l'ultimo. Sotto la frontiera basta l'ultimo di ogni cosa.
- **Un ricordo invecchia, ma non si perde.**
- **Si ricorda un fatto di gioco**, non una pagina aperta: due PG nella stessa scena ricordano la stessa scena, anche se
  un giocatore solo l'ha riletta. La scheda di un regno o di un luogo resta un'osservazione (D542).
- **La memoria dice che cosa è arrivato al PG, non tutto ciò che sa**: al tavolo si parla anche a voce. Se un ricordo manca,
  il programma non blocca nulla e non segnala nulla.
- **Vale anche per i PNG**: ciò che sa un PNG è distinto da ciò che sa il Master. Per il Master è un promemoria.
- *Come è fatto.* D587-T, D588-T.

---

## D588 — Il passato resta come lo si è visto

> **Precisata da D717.** Le routine si percepiscono solo di chi si incontra, già prima della mappa.

L'autore (20/12: «sarebbe op sbloccare retroattivamente la lettura giusta di un evento, quella è parte del gioco e delle
riflessioni che un giocatore deve fare per sé»; poi «Sì»), domanda R1 dello studio sulla visione nel tempo. Completa
D587:

- **Una capacità nuova vale da quel momento in poi.** Una percezione, un'analisi o una rivelazione non cambiano i registri,
  la cronaca e i ricordi di prima. Chi perde una capacità tiene ciò che aveva già letto.
- **Vale anche per il nome**: chi era «????» resta «????» nei ricordi di allora, anche quando il PG conosce il nome.
- **Il programma non interpreta.** Non dice che un ricordo è superato, che una voce era falsa o che due cose si
  contraddicono: mostra che cosa si è saputo, quando e da chi. Collegare e interpretare spetta al giocatore.
- **Il passato si chiarisce solo con un fatto nuovo**: un racconto, una prova, una rivelazione del Master. È un ricordo in
  più, con la sua data, accanto a quello vecchio.
- **Il Master vede tutto**, anche ciò che è davvero successo.
- **Sul presente non cambia nulla per ora**: chi percepisce legge anche da lontano. Quando ci sarà la mappa, «essere sul
  posto» sarà una condizione che si scrive sull'abilità, non una regola uguale per tutte (D112).
- *Come è fatto.* D588-T.

---

## D589 — Un PNG può avere più personalità

> **Precisata da D590.** Che cosa appartiene alla personalità e che cosa al PNG.

L'autore (20/12: «da uno stesso png possono avvenire più personalità che vale la pena distinguere»). Precisa D508 e
D586, e viene da D588:

- **Un PNG può avere più personalità**, e chi ne incontra una non sa delle altre. Robin Rassolf è anche Diapason, «palmo»
  della mano di Carradin, che a sua volta è la mano destra di Lady Nocturn.
- **Chi incontra Robin non può sapere che è Diapason, e chi incontra Diapason non può sapere che è Robin.**
- **Nella mappa dei legami sono due persone diverse**, anche per chi le ha incontrate tutte e due: il programma non
  suggerisce che siano la stessa.
- **Alla rivelazione le due si possono sovrapporre.**
- Un altro nome (D508) resta ciò che è: un nome in più della stessa persona, e chi lo conosce sa di chi è.
- Resta aperto che cosa appartiene alla personalità e che cosa al PNG.
- *Come è fatto.* D589-T.

---

## D590 — Che cosa è della personalità e che cosa è del PNG

L'autore (20/12: «Confermo»). Completa D589:

- **Della personalità**: il nome, l'aspetto e la descrizione, i legami sulla mappa, gli incontri, l'organizzazione e il
  rango, la reputazione.
- **Del PNG, in comune fra tutte**: il corpo (vita, ferite, status), le statistiche, il livello, le abilità, gli oggetti e
  la memoria. Robin sa ciò che ha visto Diapason.
- **In scena ce n'è una alla volta**, e la sceglie il Master: il PG incontra quella.
- **Il corpo in comune può tradire**: se Erica ferisce Diapason e poi vede Robin ferito, il programma non commenta (D588).
- **La rivelazione vale per ogni PG separatamente.** Sulla mappa di chi sa, le due persone si uniscono e tengono i legami di
  tutte e due; gli altri continuano a vederne due. I ricordi di prima restano con il nome di chi si aveva davanti (D588).
- **Chi lo sospetta soltanto** può scrivere da sé un legame fra le due. Il programma non dice se ha ragione.
- **Vale solo per i PNG.**
- *Come è fatto.* D589-T.

---

## D591 — Raccontare: un ricordo che passa, anche falso

L'autore (20/12: «Confermo tutte»), domande M4, R3, R4 e R7 dello studio sulla visione nel tempo. Precisa D354 e completa
D587:

- **Ciò che si viene a sapere da un altro è un ricordo**, con la sua data: non si aggiorna da solo.
- **Lo fa il giocatore da sé**, senza aspettare il Master: sceglie un ricordo del suo PG e il PG a cui raccontarlo. Non è
  obbligatorio: a voce si parla come sempre.
- **Chiunque può mentire**, PG o PNG, cambiando ciò che racconta. Se passasse solo il vero, ogni racconto sarebbe
  certificato, e il dubbio sparirebbe (D588).
- **Chi ascolta vede** chi gliel'ha detto, quando, e di che giorno è la notizia secondo chi racconta (anche quel giorno può
  essere falso). Non vede nessun avviso, né da chi l'ha saputo chi parla.
- **Il Master vede tutto**: il racconto accanto al ricordo di chi parla, e tutta la catena.
- **Le missioni restano fuori**: condividerne una passa solo ciò che si conosce (D267).
- *Come è fatto.* D591-T.

---

## D592 — Il Master rivela: un permesso o una notizia

L'autore (20/12: «Confermo tutte»), domande M5 e R11 dello studio sulla visione nel tempo. Precisa D354:

- **Il Master sceglie ogni volta** fra due modi:
  - **«Può vederlo»**: un permesso che dura finché il Master non lo toglie. Ha un giorno d'inizio e uno di fine: chi è
    indietro nel tempo non vede ciò che gli sarà rivelato dopo;
  - **«Glielo dici»**: una notizia, che lascia solo un ricordo con la sua data (D587).
- **Tolto il permesso, i ricordi restano** (D588).
- *Come è fatto.* D591-T.

---

## D593 — Che cosa diventa un ricordo, e per chi

L'autore (20/12: «Confermo tutte»), domande R2, R9 e R10 dello studio sulla visione nel tempo. Precisa D371 e D587:

- **Nasce un ricordo a qualunque grado**, anche di chi si conosce solo il nome: come per un fatto futuro (D578). Contano i
  fatti di gioco, non le pagine e gli elenchi (D542, D587).
- **Un PNG ricorda** gli scontri e i gesti a cui partecipa, ciò che gli raccontano e ciò che gli assegna il Master. Può fare
  da testimone o vendere informazioni.
- **Un'organizzazione ha un archivio**: ciò che i membri scelgono di depositare, anche il falso (D591). I membri lo leggono
  finché ne fanno parte, e chi esce tiene ciò che ha già letto.
- **La furtività toglie sempre un grado solo**, come in D371. Chi deve sparire davvero ha l'abilità che cela (D372).
- *Come è fatto.* D588-T; l'archivio delle organizzazioni, D591-T.

---

## D594 — Il giocato è ciò che si è visto, al grado a cui lo si è visto

L'autore (20/12: «Confermo tutte»), domanda R6 dello studio sulla visione nel tempo e domanda 10 della spec del viaggio nel
tempo. Precisa D562:

- **Di ciò che un PG ha visto conta il valore che ha visto, non l'entità.** Un cambio del passato che lo lascia vero si
  applica da solo; uno che lo smentisce va al Master.
- Per esempio: Erica torna indietro e porta Orsino da 40 a 38. Se Lyra aveva visto «Ferito», e lo è ancora, non c'è
  conflitto. Se ora sarebbe «Gravemente ferito», o se Lyra aveva visto «40 su 60», va al Master.
- **Chi guarda meglio fissa di più il passato.**
- **Ciò che un PG ha toccato** (colpito, curato, comprato) conta sempre, come prima.
- **Un racconto non blocca niente**: può essere falso (D591).
- Da costruire con il viaggio nel tempo.

---

## D595 — Un luogo si conosce un pezzo alla volta

L'autore (20/12: «Confermo tutte»), domanda M7 dello studio sulla visione nel tempo. Completa D354:

- **Un luogo ha quattro parti, ognuna con il suo grado**:
  - il luogo in sé: che esiste, e il suo nome;
  - dove si trova;
  - chi lo governa;
  - i suoi numeri (popolazione, ricchezza e gli altri).
- **La mappa di ogni PG è ciò che ha visto o che gli hanno raccontato**, con la data (D587, D591). Se un luogo cambia padrone,
  chi non lo è venuto a sapere ricorda quello vecchio.
- **Chi c'è in un luogo** aspetta la mappa: un PNG lo si conosce incontrandolo (D586).
- **Regni, domini e oggetti restano per ora come sono.** I loro gradi (D308, D328) arrivano con le abilità che li leggono,
  quando una campagna le usa.
- *Come è fatto.* D595-T.

---

## D596 — Sapere che qualcosa c'è, senza sapere che cosa

> **Precisata da D695.** Di una routine c'è un grado in più: sapere anche com'è andata.

L'autore (20/12: «Confermo tutte»), domanda M7 dello studio sulla visione nel tempo. Precisa D373:

- **Di ciò che finora si sapeva o non si sapeva** (un segreto, una missione, una relazione e gli altri) **si può anche sapere
  solo che esiste.** Per esempio: «So che Eric ha un segreto su di me, non quale».
- È un grado in mezzo, per tutti questi dati allo stesso modo.
- *Come è fatto.* D595-T.

---

## D597 — Nel futuro visto da un viaggiatore, gli altri PG seguono la loro routine

L'autore (21/12: «Confermo tutte»), domanda 4 della spec del viaggio nel tempo. Completa D381 e D583:

- **Quando un PG vede un futuro che gli altri non hanno ancora vissuto, gli altri PG vi seguono la loro routine approvata**
  (D381): non stanno fermi e non spariscono.
- Per esempio: Erica salta avanti di un mese; Kelvin, che vive ancora oggi, nel futuro di Erica fa ciò che la sua
  routine dice.
- Ciò che Erica vede di Kelvin resta ipotetico finché non si conferma (D581).
- Da costruire con il viaggio nel tempo.

---

## D598 — Un evento produce un ruolo, non una persona

L'autore (21/12: «Confermo tutte»), domanda 5 della spec del viaggio nel tempo. Precisa D575:

- **Ciò che un evento produce è un ruolo**: «il seggio va a chi la legge indica», non «Erica è regina».
- Se un altro viaggiatore cambia la legge o il consorte, il piano cade da solo, senza che il Master debba giudicare
  (D582).
- Da costruire con il viaggio nel tempo.

---

## D599 — Il viaggiatore scopre un piano rovinato quando guarda

L'autore (21/12: «Confermo tutte»), domanda 6 della spec del viaggio nel tempo. Completa D542 e D585:

- **Chi ha viaggiato scopre che un suo fatto è stato impedito o riaperto quando guarda il suo diario**, non nel momento in
  cui succede.
- Un allarme immediato sarebbe un pezzo nuovo del motore, e non c'è: saperlo prima resta un vantaggio di chi agisce.
- Da costruire con il viaggio nel tempo.

---

## D600 — Ciò che dipende da un fatto in attesa del Master aspetta con lui

L'autore (21/12: «Confermo tutte»), domanda 7 della spec del viaggio nel tempo. Precisa D581:

- **Finché il Master non decide un fatto che non viene da un viaggio, i fatti che ne dipendono restano in attesa**, e
  nessun piano si conferma su di essi.
- Per esempio: il Master deve ancora decidere se la peste arriva in città; gli eventi del viaggio di Erica che la
  richiedono aspettano.
- Da costruire con il viaggio nel tempo.

---

## D601 — Una regola cambiata vale da sempre

L'autore (21/12: «Confermo tutte»), domanda 8 della spec del viaggio nel tempo. Precisa D432:

- **Una regola cambiata dal Master vale da sempre**: anche il passato, quando si rilegge, usa i numeri nuovi.
- Così nessuno torna indietro per sfruttare le regole di prima, e il programma non tiene la storia delle regole.
- Da costruire con il viaggio nel tempo.

---

## D602 — L'esperienza fatta in un futuro che non si avvera resta

L'autore (21/12: «Confermo tutte»), domanda 9 della spec del viaggio nel tempo. Precisa D563 e D583:

- **L'esperienza guadagnata in un futuro che poi diverge resta**, come tutto ciò che si è vissuto (D583).
- Il freno è la fatica temporale (D563), che resta finché non si passa un turno intero al presente.
- Da costruire con il viaggio nel tempo.

---

## D603 — La portata presa dopo vale da quando la si ha

L'autore (21/12: «Confermo tutte»), domanda 11 della spec del viaggio nel tempo. Precisa D567 e D580:

- **Una capacità di viaggiare più lontano nel tempo vale dal giorno in cui la si ottiene**, non per i viaggi di prima.
- Da costruire con il viaggio nel tempo.

---

## D604 — I nomi del viaggio nel tempo

L'autore (21/12: «Confermo tutte»), domanda 12 della spec del viaggio nel tempo. Precisa D580:

- **«Viaggio nell'ipotetico»** è il viaggio oltre il presente più avanzato.
- **«Effetto garante»** resta il nome della conferma di un fatto futuro osservato da un altro PG (D581).
- Da costruire con il viaggio nel tempo.

---

## D605 — Lo scambio è il gesto unico del denaro, e ogni prezzo dice il suo perché

> **Precisata da D618, D619 e D622.** Il livello dei prezzi di un luogo, l'offerta al prezzo, e la borsa di un PNG.

L'autore (21/12), sullo schema del motore economico (A011: «Confermo tutte»). Risponde alle domande 1 e 3 dello
studio del denaro; precisa D161 e D500.

- **Pagare, comprare, vendere, barattare, cambiare valuta, ricevere un bottino e versare un tributo sono lo stesso
  gesto**: uno scambio a due lati, «Dai» e «Ricevi», tutto o niente. Nessun gesto dipende dal tipo di bottega o di
  merce (D112).
- **«Nessuno» è il mondo**: ciò che arriva da nessuno nasce (bottino, ricompensa), ciò che va a nessuno sparisce
  (consumo). Lo fa il Master, o una causa indicata.
- **Prima l'anteprima, poi l'esecuzione.** L'anteprima non cambia nulla e non impegna nessuno; il prezzo che vale è
  quello del momento in cui lo scambio avviene.
- **Non esiste un listino.** Il prezzo si calcola in quattro passi, e ognuno è una riga che si legge:
  1. il **valore di mercato**: il valore dell'oggetto o della sua rarità (D457), poi ciò che il regno del luogo produce
     o cerca (D299), il livello dei prezzi del luogo, un ritocco del Master con il suo motivo;
  2. il **mercato**: quanto il prezzo è salito o sceso per ciò che lì si è comprato e venduto (D607), mai sotto un
     pavimento;
  3. lo **scarto** fra le due parti (D606);
  4. il **pagamento**: in quale moneta e a quale cambio, con un solo arrotondamento a sfavore di chi agisce; il resto lo
     dà chi incassa.
- **Se manca un dato, la riga non c'è** (D6). Senza un valore non c'è prezzo stimato: lo scambio si fa al prezzo che le
  parti scrivono.
- **Il luogo dello scambio è quello della controparte**, o lo dice il Master. Chi propone non lo sceglie.
- **Le monete sono oggetti come gli altri** (D161): cambiare valuta è uno scambio, con il suo scarto.
- I numeri (quanto pesa «produce», quanto «cerca», il pavimento) sono valori di partenza che il Master cambia (D26).
- Da costruire.

---

## D606 — Lo scarto: Commercio, con un minimo

L'autore (21/12: «Confermo tutte»), sullo schema del motore economico (A011). Precisa D605:

- **Commercio è una statistica emergente**, riconosciuta dal sistema come la Fede (D16). La cambiano passive, status e
  oggetti, come ogni statistica.
- **Lo scarto è il margine della controparte meno la bravura di chi agisce**, cioè il Commercio dell'una meno quello
  dell'altro. Chi compra paga il valore più lo scarto; chi vende incassa il valore meno lo scarto.
- **Lo scarto non scende mai sotto un minimo.** Comprare e rivendere nello stesso luogo è sempre in perdita: si guadagna
  portando la merce da dove vale poco a dove vale molto.
- Chi non ha Commercio ha il margine di base. Margine di base e minimo sono valori di partenza (D26).
- Da costruire.

---

## D607 — Il mercato si aggiorna da solo

> **Corretta da D637**: la pressione si conta in valore, non in copie.
>
> **Precisata da D628, D629 e D630.** Quale mercato muove un oggetto, che cosa ne vede il giocatore, e da dove viene
> il giro.
>
> **Precisata da D641.** Una carestia o una fiera è un evento che, mentre dura, concede ai luoghi.

L'autore (21/12): «È scope del prodotto, il mercato deve essere in grado di aggiornarsi da solo»; e sugli attori:
«Penso che questo rilevi la mancanza di attori nel sistema economico». Realizza il contratto di D299.
**Eccezione voluta a D10 e D30**: qui il sistema non si limita a mostrare, cambia un prezzo da solo.

- **Il perché.** Un numero calcolato è un fatto; un numero da scegliere è un'occasione di errore per chi guida il gioco.
- **Gli attori che non si vedono sono una cosa sola: il giro d'affari del luogo.** Ogni luogo scambia da solo, ogni
  giorno, una certa quantità di ogni categoria di merce; la quantità viene dalla sua taglia (abitanti, ricchezza: D295).
  Nessuno commercia per conto suo: niente carovane, niente mercanti simulati.
- **La pressione si conta per categoria, nel luogo.** Sale quando lì si compra e scende quando lì si vende. Sposta il
  prezzo in rapporto al giro: lo stesso ordine scuote un villaggio e non si nota in una capitale.
- **Il luogo riassorbe la pressione con il suo giro**: una capitale in ore, un villaggio in mesi.
- **Un ordine costa lo stesso intero o a pezzi.**
- **Contano gli scambi che hanno un prezzo.** Un dono e ciò che il Master dà non muovono il mercato.
- **I mercati si sommano** qualunque sia l'ordine in cui arrivano i fatti (D566): la pressione è quella del mondo, non
  del presente di chi compra.
- **Ciò che il Master dichiara è un fatto del mondo**, con una durata: una carestia, una fiera. Il prezzo ne segue. Il
  Master può sempre ritoccare un prezzo, con il suo motivo.
- L'inflazione generale non si muove da sola: la muovono gli eventi.
- I numeri sono valori di partenza (D26). Da costruire.

---

## D608 — Il mercato piccolo segue quello grande

> **Precisata da D639**: di quanto il prezzo si può scostare.

L'autore (21/12): «Possiamo adottare i tre stati prevedendo il futuro contratto della mappa?», poi «Sì, mettilo».
Precisa D607 e D510:

- **Un luogo collegato a un mercato più grande ne segue i prezzi**; la differenza che resta è il costo del viaggio fra i
  due.
- **Legge le distanze quando ci sono** (D510) e non le pretende: senza una distanza il luogo fa mercato da solo.
- **Non vincola la mappa futura**: quando la mappa ci sarà, sarà lei a dire qual è il mercato di riferimento e quanto
  dista.
- Un passo solo, verso il luogo più grande fra quelli collegati. Catene e percorsi sono della mappa.
- Da costruire, dopo D607.

---

## D609 — Il registro degli scambi, e che cosa si annulla

> **Precisata da D620, D621 e D622.** Chi dà il consenso, che cosa non si annulla, e che cosa si vede di un PNG.

L'autore (21/12: «Confermo tutte»), sullo schema del motore economico (A011):

- **Ogni scambio resta scritto**, con chi, che cosa, quanto, dove, quando, per quale causa e a quale valore. Ciò che è
  scritto non si corregge (D263).
- **Niente nasce o sparisce senza una riga che lo dice.**
- **Si annulla solo l'ultimo scambio** di quel luogo e di quegli oggetti, con il consenso di chi c'era o del Master.
  Per uno scambio più vecchio si fa lo scambio contrario, al prezzo di oggi.
- **Il Master vede tutto il registro; ciascuno vede i suoi scambi.**
- Il libro mastro di un'attività che qualcuno può falsificare resta fuori da questo lavoro: sarà una capacità concessa
  («riscrivere una voce di un archivio»), da decidere a parte (D591, D593).
- Da costruire.

---

## D610 — Il guadagno è una lettura del registro

> **Precisata da D632.** Che cos'è una voce, le cinque grandezze e il tetto di un incasso.

L'autore (21/12): «Kelvin che compra e vende in quel modo è ovviamente chi sta guadagnando, ma un fabbro che forgia la
spada dovrebbe valutare il guadagno sul costo delle materie prime e della manodopera». Poi la scelta: «Una lettura, voci
del Master».

- **Non esiste una sola definizione di guadagno.** Il sistema sa sommare gli scambi di un portatore, per verso, per
  forma (in cambio di oggetti, o senza) e per periodo.
- **Le voci sono contenuto del catalogo**, ciascuna con la sua formula e il suo periodo, anche «da sempre». Di partenza:
  il guadagno del mercante (incassato vendendo, meno il costo di ciò che ha venduto), l'utile di bottega (incassato,
  meno speso, meno pagato senza ricevere oggetti), il reddito (ricevuto senza dare oggetti).
- **Un incasso conta al massimo il valore di mercato** di ciò che si è venduto.
- **Ogni cosa posseduta ha un costo**: ciò che si è pagato per averla; per un dono o un bottino, il suo valore.
- **La ricchezza si mostra**: è il valore di ciò che si ha. Non è una statistica.
- Valgono per ogni portatore. Da costruire.

---

## D611 — Le passive che crescono con il commercio sono status

> **Precisata da D633, D634 e D635.** Quando scatta l'innesco, da dove viene la forza, e che cosa succede a una riga
> sul Commercio.

L'autore (21/12): «In futuro potrei volere delle passive che aumentano o diminuiscono il loro potere in base al numero
di monete possedute, scambiate o guadagnate […] si sta sempre parlando di un gioco in cui la classe mercante può
esistere». Poi la scelta: «Status dopo ogni scambio».

- **Pezzo nuovo: un innesco «alla conclusione di uno scambio»**, per le abilità.
- **Una passiva del mercante applica o aggiorna uno status** quando uno scambio si conclude; la forza dello status viene
  da una voce del guadagno (D610). Ciò che dura è uno status (D121): cambia quando si commercia, non mentre passa il
  tempo.
- **Commercio non legge mai il guadagno**: il prezzo non dipende da ciò che lo scambio stesso cambia.
- La classe mercante si scrive con i pezzi, senza una regola sua (D112). Chi scrive una passiva del genere le dà un
  tetto: è un'indicazione per i contenuti, non una regola.
- Da costruire.

---

## D612 — Paghe, debiti e tributi; la cassa

> **Precisata da D624, D625 e D626.** Che cosa succede al dovuto non pagato, il debito che si chiude, e chi è il
> tesoriere quando amministra un seggio.

L'autore (21/12: «Confermo tutte»), sullo schema del motore economico (A011). Risponde alla domanda 2 dello studio del
denaro; precisa D162 e D358:

- **Una paga, un debito, un tributo in monete sono un pagamento che scatta sull'orologio**, una volta o a ricorrenza.
  Quando scatta è un avviso; il Master lo registra e le monete passano. Se chi paga non le ha, è una richiesta (D13).
- **La cassa di un luogo è la borsa del suo amministratore** (D307), il tesoriere. Un luogo non ha una borsa sua.
- Il dovuto di un vassallo (D306) resta com'è.
- Da costruire.

---

## D613 — Il motore economico si costruisce dal nucleo

L'autore (21/12): «Nucleo, poi il resto». Risponde alla domanda 4 dello studio del denaro (D14):

- **Prima il nucleo**: il registro, pagare in monete, il prezzo con il suo perché, lo scambio, annullare, il cambio di
  valuta. Poi si prova al tavolo.
- **Poi, in quest'ordine**: paghe, debiti, tributi e cassa (D612); il mercato che si muove (D607); il guadagno e le
  passive (D610, D611); i luoghi collegati (D608).

---

## D615 — Pagare: le monete le sceglie chi paga, e il resto che manca chiede una conferma

> **Precisata da D616.** Chi conferma il resto che manca.

L'autore (21/12), a tre domande sul pagamento («Decide il giocatore»; «Avviso e conferma», poi «Rende ciò che può»;
«Del catalogo»). Precisa D605, punto 4:

- **Quali monete escono dalla borsa lo decide chi paga.** Il sistema propone una scelta e non la impone (D10): prima le
  monete grandi fino all'importo esatto; se l'esatto non riesce, una moneta in più. Chi ha gli scellini può dare lo
  stesso solo corone e farsi dare il resto.
- **Il resto lo dà chi incassa, con le monete che ha.** Se non le ha tutte, il pagamento non avviene da solo: un avviso
  dice quale resto manca e quanto si perde, e chi paga conferma o rinuncia. Confermato, chi incassa rende ciò che può e
  la differenza resta a lui. Senza conferma non si muove nulla.
- **L'arrotondamento è alla valuta più piccola fra tutte quelle della campagna**, non a quelle che le parti hanno in
  borsa: lo stesso prezzo è uguale per tutti e ovunque. Oggi è lo scellino: 493,71 corone sono 493,75 per chi compra e
  493,70 per chi vende.
- **Chi non ha abbastanza non paga**: nulla si muove, e il sistema dice quanto ha e quanto serve.
- **Pagare a nessuno fa sparire le monete, ricevere da nessuno le fa nascere** (D605): il mondo ha ogni moneta, e dà
  sempre il resto.
- Vale per ogni portatore.

---

## D616 — Il resto che manca lo conferma chi decide per chi paga

L'autore (22/12): «Chi decide per chi paga». Precisa D615:

- La conferma che D615 chiede quando chi incassa non ha le monete per tutto il resto la dà **chi decide per chi
  paga**: il giocatore per il suo PG, il Master per un PNG. Il Master può sempre.
- Chi incassa non può confermare al posto di chi paga: è lui che terrebbe la differenza.

---

## D617 — L'ora di uno scambio è il presente di chi agisce

L'autore (22/12): «Il presente di chi agisce». Risponde al punto lasciato aperto da D614:

- Uno scambio avviene **all'ora del PG che agisce**, cioè al suo presente (D540).
- Se chi agisce non è un PG, vale il presente del PG che è la controparte.
- Se nello scambio non c'è nessun PG, vale l'ora del mondo.

---

## D618 — Il livello dei prezzi di un luogo è una sua misura

L'autore (22/12): «Flag e voce nel seme». Precisa D605, passo 1:

- Il livello dei prezzi di un luogo è **una misura del luogo**, come le altre (D295): il suo valore è una percentuale
  che si somma al valore di mercato di ciò che lì si scambia. +15 vuol dire che lì tutto costa il 15% in più.
- Un luogo che non ha la misura non ha la riga (D6).
- Una campagna nuova nasce con la misura «Prezzi»; nella campagna che c'è già la crea il Master, quando gli serve.
- Quale misura è il livello dei prezzi lo dice la misura stessa, non il suo nome (D112).

---

## D619 — L'offerta al prezzo: accettare è eseguire lo scambio

L'autore (22/12): «Sì, Offerta al prezzo». Precisa D605 e D500:

- L'offerta (D500) resta **la proposta** fra due parti. Un'offerta può essere **al prezzo**: chi offre dice che cosa
  dà e che cosa vuole ricevere, e **le monete non le scrive nessuno**. La differenza la calcola il sistema, con il
  prezzo che dice il suo perché (D605) e lo scarto (D606).
- **Chi agisce è chi offre**, la controparte è chi riceve l'offerta: ciò che chi offre riceve lo compra, ciò che dà lo
  vende. Il luogo è quello della controparte, o quello scritto dal Master; chi offre non lo sceglie (D605).
- **Accettare un'offerta al prezzo è eseguire lo scambio.** Prima di accettare si vede l'anteprima; se nel frattempo
  il prezzo è cambiato oltre la tolleranza, lo scambio non avviene e si guarda un'anteprima nuova.
- Se un oggetto non ha un valore non c'è un prezzo stimato (D6): l'offerta al prezzo non si fa, e le parti scrivono il
  prezzo loro, con l'offerta di sempre.
- Per chi non è un PG decide il Master, come per ogni offerta (D500).
- L'offerta di sempre, con le monete scritte a mano, la missione e i doni, resta com'è.

---

## D620 — Il consenso per annullare uno scambio è di chi decide per tutte le parti

L'autore (22/12): «Chi decide per tutte le parti». Precisa D609:

- Il consenso che D609 chiede per annullare l'ultimo scambio lo dà **chi decide per le parti**, come in D616: per un
  PG il suo giocatore, per un PNG e per il mondo il Master.
- **Il Master annulla sempre da solo.**
- Un giocatore annulla da solo soltanto se decide per tutti i PG dello scambio. Altrimenti gli si dice che serve il
  Master.

---

## D621 — Un'offerta con una missione o con dei doni non si annulla

L'autore (22/12): «No, si rifiuta». Precisa D609:

- Si annulla soltanto uno scambio **di soli oggetti e monete**, al prezzo o con il prezzo scritto dalle parti.
- Un'offerta accettata che dava anche una missione o dei doni non si annulla: ciò che serve lo disfa il Master, a mano.

---

## D622 — Di un PNG che il suo PG conosce, il giocatore vede la borsa

L'autore (22/12): «La borsa del PNG, non indossata». Precisa D605 e D609:

- Per proporre uno scambio, il giocatore vede e sceglie **ciò che un PNG conosciuto dal suo PG ha nella borsa**.
- Ciò che il PNG indossa non si vede e non si chiede.
- Di un PNG che il suo PG non conosce non vede nulla.

---

## D624 — Il dovuto non pagato è la richiesta, e resta finché il Master la decide

L'autore (22/12): «La richiesta è l'arretrato». Precisa D612 e D13:

- Quando un pagamento che scatta non può avvenire, **non si muove nulla**: nasce una richiesta che dice chi doveva
  pagare, a chi, quanto e perché non è avvenuto. Finché è aperta, quella richiesta **è** l'arretrato.
- I tre esiti: **accettata**, il pagamento avviene adesso; **accettata con modifiche**, avviene per un altro importo;
  **rifiutata**, il dovuto è condonato.
- Nessun interesse e nessuna conseguenza nascono da soli: ciò che segue a un mancato pagamento lo giudica il Master
  (D10, D30).
- Il gioco non si ferma: il pagamento continua a scattare alle sue scadenze.

---

## D625 — Un debito è un pagamento con un residuo

L'autore (22/12): «Il residuo». Precisa D612:

- Un pagamento che scatta può avere un **residuo**: quanto resta ancora da pagare in tutto.
- Ogni pagamento avvenuto lo abbassa. A zero il pagamento è finito e non scatta più.
- Non si paga mai più del residuo: l'ultima rata è ciò che resta.
- Un pagamento senza residuo (una paga, un tributo, un affitto) continua finché il Master lo ferma.

---

## D626 — Il tesoriere di un luogo amministrato da un seggio è chi siede in quel seggio

L'autore (22/12): «Chi siede nel seggio o chi ha l'incarico in quell'organizzazione». Precisa D612 e D307:

- Quando un luogo è amministrato da una persona, la sua cassa è la borsa di quella persona (D612).
- Quando è amministrato da un seggio, la cassa è la borsa di **chi siede in quel seggio**, cioè di chi ha
  quell'incarico nella sua organizzazione. Se il seggio cambia occupante, la cassa è la borsa del nuovo.
- Un luogo senza amministratore, o con il seggio vuoto, non ha una cassa: un pagamento da o verso quel luogo non
  avviene, ed è una richiesta (D624).

---

## D628 — Il mercato di un oggetto è quello della sua categoria più stretta

L'autore (22/12): «Una sola, la più stretta». Precisa D607:

- **Un oggetto legge e muove un mercato solo**: quello della sua categoria più vicina fra quelle che hanno un mercato.
- Una categoria ha un mercato quando il Master le ha scritto quanto gira. Un oggetto che non sta in nessuna categoria
  di mercato non ne ha: il suo prezzo non si muove da solo.
- Comprare spade muove il mercato delle armi, non anche quello di tutta la merce.

---

## D629 — Del mercato il giocatore vede la riga nell'anteprima

> **Precisata da D640.** Il nome del luogo si legge se il personaggio lo conosce.

L'autore (22/12): «Solo la riga nell'anteprima». Precisa D605 e D607:

- Nell'anteprima del suo scambio il giocatore legge la riga del mercato: **il luogo, la categoria e di quanto il prezzo
  è spostato**.
- Non vede quanto gira il luogo, quanta scorta ha, né quante copie sono state comprate o vendute.
- La vista dei mercati del mondo è del Master.

---

## D630 — Il giro d'affari viene dalle misure del luogo; ciò che lo cambia nel tempo si aggiunge dopo

> **Precisata da D640.** La forma del giro è confermata: due numeri del Master.

L'autore (22/12), sulla formula del giro: «la formula deve poter cambiare in base ad un'eventuale passiva di
organizzazione (che ne so "stagione del raccolto" il regno di Valeria produce il doppio di scorte fino a data x) o in
base alle abilità di chi lo amministra. In minima parte certo, ma se iniziamo a mascherare l'emergenza da motore,
finiamo per scrivere un simulatore»; poi «possiamo ignorare la cosa adesso e ritoccare dopo? Perché è plausibile che un
giocatore che voglia fare l'amministratore reale vorrebbe avere impatto direttamente, anche se in minima parte sulle
statistiche di commercio e raccolto». Sul riassorbimento: «Rendi il conto una lista di conti a cui puoi passare 1 (l'intero
intervallo) o n (Intervallo spezzato a sessioni) con un controllo sui giorni e un taglio netto se si sfora», con
«Sessioni inteso come spezzone temporali». Precisa D607:

- **Il giro d'affari di un luogo viene dalla sua taglia e da quanto gira la categoria.** Quali misure fanno la taglia,
  quanto pesa ciascuna e quanto gira ogni categoria li scrive il Master; anche la proporzione fra taglia e giro è un
  numero suo, mai fisso.
- **Stagioni e amministratori sono rimandati.** Ciò che cambia il giro per un periodo (un raccolto, chi amministra
  bene) non c'è ancora, e si aggiungerà senza rifare ciò che è stato vissuto.
- **Il riassorbimento si conta a tratti di tempo**: uno solo, l'intero intervallo, oppure più tratti, ognuno con il
  suo giro. Se i tratti superano il tempo passato si tagliano; il tempo che non coprono vale al giro di base; arrivata
  a zero la pressione si ferma; se l'orologio è tornato indietro non si riassorbe nulla.
- **Limite accettato**: se il Master cambia a mano gli abitanti di un luogo, il conto rifatto dal registro usa il
  valore di oggi.

---

## D632 — Una voce del guadagno è una voce del catalogo, e il tetto è il valore di mercato di quel momento

L'autore (22/12) ha scelto fra le opzioni proposte: «Tipo nuovo del catalogo» e «Colonna nuova sui movimenti». Precisa
D610:

- **Una voce del guadagno è una voce del catalogo**, con un nome, una formula e un periodo (vuoto = da sempre). Il
  Master ne scrive quante vuole.
- **La formula mette insieme cinque grandezze**: incassato vendendo, costo di ciò che si è venduto, speso comprando,
  ricevuto senza dare oggetti, pagato senza ricevere oggetti.
- **Il tetto di un incasso** è quanto valeva sul mercato, in quel momento e in quel luogo, ciò che si è venduto. Il
  registro lo conserva. Di ciò che è avvenuto prima non si sa: resta non definito (D6), e non conta come vendita.
- **Il fabbro di D610 arriva con il crafting** (D162, D167). Alla domanda se costruire adesso una «Lavorazione», che
  trasforma i materiali in un oggetto, l'autore (22/12): «No, con il crafting». Il costo fatto di materie prime e
  manodopera è un requisito del crafting. Fino ad allora un oggetto forgiato, dato a mano dal Master, costa quanto il
  suo valore: il fabbro che lo vende a quel prezzo risulta guadagnare zero.

---

## D633 — L'innesco dello scambio scatta a ogni scambio, per tutte e due le parti

L'autore (22/12) ha scelto fra le opzioni proposte: «Ogni scambio, tutte e due le parti». Precisa D611:

- **«Alla conclusione di uno scambio» vale per ogni scambio**: una vendita, un prezzo scritto a mano, un dono accettato,
  un pagamento a scadenza. Scatta una volta per scambio, per chi dà e per chi riceve.
- **Anche annullare uno scambio lo fa scattare**: così ciò che dipende dal guadagno torna al suo valore.
- **Conseguenza nota**: un'abilità che dà un premio fisso a ogni scambio si può ripetere passandosi una moneta. Chi
  scrive l'abilità ne tiene conto; un premio che viene da una voce del guadagno non ha questo problema.

---

## D634 — La forza di uno status può venire da una voce del guadagno

L'autore (22/12) ha scelto fra le opzioni proposte: una base di formula «Voce del guadagno», con un minimo e un tetto.
Precisa D611:

- **Pezzo nuovo**: un'abilità che applica uno status può prenderne la forza da una voce del guadagno di chi la possiede,
  «1 ogni N», con un minimo e un tetto facoltativi.
- Lo status si aggiorna in su e in giù senza accumulare copie: l'abilità lo toglie e lo riapplica.

---

## D635 — Una riga che porterebbe il guadagno nel Commercio non vale, e si dice perché

L'autore (22/12) ha scelto fra le opzioni proposte: «Avvisa, e quella riga non vale». Precisa D611 e D606:

- Il Master può scrivere uno status che dipende dal guadagno e cambia il Commercio: **chi lo scrive è avvisato, e quella
  riga non conta**, con il motivo accanto al numero. Tutto il resto dello status vale.
- Vale anche per le **vie indirette**: uno status che ne porta un altro, un'abilità concessa da uno status, una
  condizione che guarda uno status così.

---

## D637 — La pressione del mercato si conta in valore, non in copie

Trovato rileggendo la tappa 6 (22/12): con la pressione contata in copie, comprare venti cose da poco alzava il prezzo di
una cosa cara della stessa categoria, e rivendendo tutto si guadagnava senza muoversi. Alla proposta di contarla in
monete l'autore ha risposto (22/12): «Sì, correggi». Corregge D607:

- **Una copia preme sul mercato di quanto vale.** Venti coltellini da uno premono come una daga da venti.
- Quanto gira una categoria, la scorta di un luogo e la pressione si leggono in **valore**, nella moneta di conto.
- **Comprare e rivendere nello stesso luogo perde sempre lo scarto**, anche passando per merci diverse.

---

## D639 — Il mercato piccolo resta entro il costo del viaggio da quello grande

L'autore (22/12) ha scelto fra le opzioni proposte: «Entro il costo del viaggio». Precisa D608 e D510:

- **Un luogo che segue un mercato più grande tiene il suo prezzo finché non si scosta troppo.** Il margine è il costo del
  viaggio fra i due: oltre, a qualcuno converrebbe portare la merce, e il prezzo si ferma lì.
- Esempio: a Lumengarde una spada vale 50 e il viaggio pesa il 4%. A Fenn sta fra 48 e 52: se da sola varrebbe 40 sale a
  48, se varrebbe 60 scende a 52.
- **Ciò che il luogo produce, cerca o rincara conta ancora**, dentro il margine.
- Un luogo lontanissimo ha un margine così largo che non cambia quasi nulla.

---

## D640 — Di uno scambio il giocatore non legge ciò che il suo personaggio non conosce

L'autore (22/12) ha letto le 49 letture di chi ha costruito il motore economico. Alla proposta di confermarle tutte
tranne la 5, e di correggere quella, ha risposto: «Sì, correggi la 5».

- **Le letture 1–4 e 6–49 sono confermate**, e così la forma del giro: due numeri che il Master scrive, il peso di una
  misura e il giro di una categoria (chiude ciò che D630 aveva rimandato).
- **La 5 è corretta** (D354): il giocatore vede sempre il prezzo finale, ma non le righe che rivelano ciò che il suo
  personaggio non conosce: il luogo della controparte, il suo regno, il Commercio. Precisa D605 e D629.

---

## D641 — Un evento, mentre dura, concede anche ai luoghi

L'autore (22/12), sul pezzo proposto per «carestia a Lumengarde per un mese» e sulle sue tre raccomandazioni: «Approvo,
costruiscilo». Precisa D385, D607 e D299, e risponde alla domanda che D631 aveva lasciato aperta:

- **Un evento che dura concede anche ai luoghi**, con le due cose che un luogo ha già:
  - **una riga «cerca» o «produce»** (D299), su un oggetto o su una categoria: lì il prezzo sale o scende;
  - **un modificatore di una misura** (D290, D295), che somma o aumenta in percentuale: il livello dei prezzi (D618),
    gli abitanti e le altre misure che fanno la taglia di un mercato (D630).
- **Solo mentre dura** (D385). Nessuno deve toglierlo: finito l'evento, il prezzo torna com'era. Se l'orologio torna
  indietro, l'evento torna a valere.
- **A quali luoghi lo dice chi possiede l'evento**, come per i personaggi (D385): un evento del mondo vale per tutti i
  luoghi, quello di un'organizzazione per i luoghi del suo regno.
- **Un evento può essere di un luogo**: vale per quel luogo. È un proprietario in più, accanto al mondo,
  all'organizzazione e al PG (D383).
- **La riga «cerca» o «produce» di un evento può dire di quanto**: una carestia lieve e una grave non pesano uguale.
  Senza un numero vale la regola di sempre.
- **Nessuna regola per «carestia»** (D112): carestia, fiera, peste, raccolto e assedio sono eventi che scrive il
  Master con questi pezzi.
- Nel prezzo la riga porta il nome dell'evento. Chi non conosce l'evento (D383) ne legge l'effetto, non il nome (D640).
- Resta rimandato ciò che cambia per un periodo quanto gira una categoria (D630).

---

## D642 — Uno scatto di un innesco spende un uso solo se agisce

L'autore (23/12), scegliendo «Solo se agisce». Precisa D86 e D96 per le abilità passive con un innesco.

- **Ogni volta che una passiva scatta spende un uso**, come ogni abilità: «una volta per scontro», «una volta al giorno»
  e la ricarica valgono anche per lei. «Il primo attacco di ogni combattimento infligge +40% danno» scatta una volta.
- **Se non agisce, l'uso resta**: senza un bersaglio valido, con la condizione falsa, o con il dado della probabilità
  fallito. «30% di probabilità, una volta per scontro» ritenta a ogni colpo finché non riesce, poi basta.

---

## D643 — Creare è un'azione sola, con una regola per ogni mestiere

> **Precisata da D692.** Un mestiere nuovo nasce con il progetto che lo usa.
>
> **Precisata da D664.** Senza un legame scritto fra due abilità non passa niente.

Dal [flusso del crafting](FLUSSO_CRAFTING.md), costruito con l'autore il 23 e 24/12. Vale per D643–D655: qui sta ciò che
l'autore ha detto; le ipotesi di chi assiste restano nel flusso, segnate **[I]**, e le formule in prova in
[ALGORITMI.md](ALGORITMI.md). I numeri sono valori di partenza (D26).

- **Una regola sola per ogni mestiere**: creare è l'azione padre, forgiare e cucinare le figlie. La parentela è delle
  azioni, non delle abilità: Forgia e Oreficeria restano due abilità.
- **Due mestieri si aiutano da subito, se è pertinente**, con piccoli bonus: non si aspetta il grado X.
- **Le abilità hanno una compatibilità**: gemelle 80%, compatibili 60%, diverse 30%. Si trasferisce solo il modificatore
  del tiro, e solo delle basi, fino al grado X: «un fabbro XXX ha la stessa abilità di un orafo VI ma per quanto riguarda
  il modificatore del tiro».
- **Le classi di produzione hanno un gioco loro**: ricette, invenzioni, materiali da cercare. Non sono classi ausiliarie.
- Dopo l'MVP: lo studio di che cosa è fatto un mestiere, per «limitare i tuttologi».

---

## D644 — La ricetta è un lavoro già accettato

> **Precisata da D663.** A mano la ricetta fa da preset: riesce sempre solo col bottone.
>
> **Precisata da D668.** Quanto tempo e quali materiali chiede il bottone.
>
> **Precisata da D670 e D671.** Una promessa mantenuta sblocca la sua ricetta, e una ricetta si può migliorare.
>
> **Precisata da D688.** Chi è del mestiere lo dice il grado, non la classe.
>
> **Precisata da D691.** Una ricetta passa con un'offerta, e chi la riceve la può insegnare.

- **Una ricetta è una richiesta di creazione che ha sempre esito positivo**, se si rispettano materiali e passi: chi la
  conosce preme un bottone e ottiene l'oggetto a qualità base.
- **Con la ricetta si può anche lavorare a mano**: può venire meglio, può uscire un difetto, e insegna molto di più (D652).
  Che possa venire meglio non lo si dice al giocatore: è «un segreto di gioco».
- **Una ricetta può avere un requisito**, che sale con il valore dell'oggetto, «in termine di preziosi o di potenza». Chi
  non lo ha non la usa.
- **Chi non ha una classe di produzione la può usare**, «se la ricetta non richiede esplicitamente la classe come
  requisito», ma può fallire.
- **Trasformare una creazione in una ricetta è un altro tipo di richiesta** (D13), «utile per chi vuole insegnare, chi ha
  bottega o chi vuole creare una fabbrica».

---

## D645 — Un progetto è un preset più delle promesse

> **Precisata da D718.** La base imparata smontando è quella di una rarità sotto, senza i pregi.
>
> **Precisata da D708.** L'ambizione non si sceglie: è una stima di dove arriverebbero le promesse, e nessun limite le ferma.
> **Precisata da D692.** Nella proposta si può nominare ciò che il catalogo non ha ancora.
>
> **Precisata da D658.** La difficoltà guarda anche a chi userà l'oggetto.
>
> **Precisata da D665.** Più è forte l'oggetto scomposto, migliore è la base del preset.
>
> **Precisata da D669.** Un'opera è fatta di pezzi, ognuno con la sua abilità.

- **Un progetto parte da un preset di base**: «il progetto spada avrà tutte le caratteristiche di una spada più le
  promesse».
- **Un preset è una conoscenza dell'artigiano**: viene da una ricetta, oppure dallo scomporre un oggetto. Chi scompone la
  spada di base ha il preset della spada di base.
- **Le promesse sono libere**, non un elenco: dicono che cosa l'oggetto deve saper fare. Problemi diversi chiedono abilità
  e statistiche diverse.
- **Ogni opera ha un limite alla potenza che può accogliere, e lo sceglie chi progetta** con l'ambizione: più è alta, più il
  lavoro è difficile. «Il crafting a mano non ha limite se non quelli di una progettazione errata».
- **Il Master approva il progetto** (D13): può accettare, rifiutare, ritoccare, fare una domanda o tenere qualcosa per dopo.
  Un'idea approvata resta approvata: si riprova senza chiedere di nuovo.

---

## D646 — Il lavoro a mano: passaggi, stop e avvisi

> **Precisata da D668.** Un passaggio su un'opera più rara dura di più.
>
> **Precisata da D669 e D670.** Se va male si perde il pezzo, non l'opera; e provare rende più facile riprovare.

- **Quali passaggi fare e quanti lo decide chi lavora**. Ogni passaggio costa tempo; uno riuscito dà punti alla promessa,
  uno mancato ne toglie.
- **Il caso c'è, e la maestria lo riduce** fino a farne solo un bonus. Non ci sono fasce fisse di maestria.
- **Chi crea mette uno stop sulle fasi che ritiene critiche**, «come quando debugghi il codice».
- **Prima di perdere il progetto ci sono degli avvisi**, e chi lavora sceglie se fermarsi o insistere. **Un critico negativo
  non lascia scelta**: il progetto è perso.
- **La Vitalità dice quanti passaggi si reggono in un giorno.** Da stanchi si può insistere, con un malus di 10 che cresce
  a ogni passaggio e che un talento o una statistica riducono: una futura forza di volontà «deve impattare su quel numero».

---

## D647 — Chi scende sotto zero rischia un difetto

> **Precisata da D687.** Un difetto toglie anche un gradino di rarità, e sotto scadente si rompe.
>
> **Precisata da D663.** Un tiro per ogni promessa scesa sotto zero.

- **Se una promessa scende sotto zero, a fine lavoro si tira il difetto**, a parte dalla riuscita. La possibilità di base è
  100%, e passive e attive la ritoccano (D17): un talento la può togliere.
- **Un difetto abbassa la qualità di un gradino**, fino a scadente. Un altro lavoro lo può togliere, e la qualità risale.
- **Il Master lo prende da una lista di difetti che esiste già**, e ne può creare di nuovi. Un difetto è una passiva che
  indebolisce l'oggetto, e dipende dalla promessa fatta.

---

## D648 — L'oggetto finito: potenza, qualità, rarità, doni

> **Precisata da D708.** L'opera non ha più un limite: il dono si aggiunge e basta.
> **Precisata da D687.** I difetti abbassano la rarità di un gradino l'uno.
>
> **Precisata da D667.** Le promesse si dividono il posto dell'opera.
>
> **Precisata da D698.** Il dono viene da un'abilità passiva: di un talento, o della maestria in una promessa.

- **Ogni promessa ha la sua potenza**: una promessa debole non abbassa le altre. Le statistiche di chi crea contano senza
  tetto. Danno ed effetti seguono la potenza, e il programma ne propone i numeri.
- **I bonus alle statistiche di un'opera sono in punti**, non in percentuale.
- **Un capolavoro non è «la cosa migliore del mondo, ma il risultato migliore che quel progetto poteva dare»**.
- **La rarità ha un calcolo di base**, che «cresce e scende in un braccio di ferro fra difetti pregi (abilità passive o
  attive concesse)». La formula di oggi è presa «per il momento».
- **Un talento può agire su ciò che si crea**, e il suo dono supera il limite dell'opera. Un talento che dà un gradino netto
  di rarità «è roba da Unico in su».

---

## D649 — I requisiti di un oggetto vietano di equipaggiarlo

> Corregge D177, e fa eccezione a D30, solo per l'equipaggiare: chi non ha i requisiti non equipaggia l'oggetto.

L'autore (24/12): «meglio attenerci ai classici».

- **Un oggetto ha requisiti e statistiche sue.** I requisiti dicono di che cosa c'è bisogno per equipaggiarlo; fra questi
  può esserci il livello.
- **Requisiti e potere sono legati solo debolmente**, e il legame può anche non esserci. Superare il requisito non migliora
  l'oggetto, «se no ti basta livellare le statistiche per rendere uno stuzzicadenti al pari di un'arma ammazza draghi».
- **Le discrepanze sono gioco**: un fabbro abbassa i requisiti di una spada rischiando di romperla (D651); chi ha Forza si
  fa fare l'arma su misura; chi ha Intelligenza se ne fa fare una che si solleva con quella.
- **Il Master abbassa i requisiti di un oggetto, o ne rende esente un personaggio**; un'arma può avere una passiva che li
  toglie.
- **Un oggetto su commissione non ha controlli in più**: il freno è trovare chi lo sa fare («ma chi me la fa?»).
- Restano come sono il confronto senza ciò che l'oggetto stesso dà (D177) e con ciò che ha consegnato per sempre (D186).

---

## D650 — Gli influssi: ciò che entra nel lavoro senza che nessuno lo prometta

> **Precisata da D723.** Da che cosa viene un influsso, quando si tira, chi ha l'ultima parola.

- **Un oggetto può nascere con qualcosa che nessuno ha promesso, mai a caso**: viene da «qualcosa che è fluito dentro il
  lavoro dell'artigiano senza che questo se ne sia mai davvero accorto». Per esempio la magia usata più di una volta, il
  giorno, una statistica.
- **La possibilità è minima**, «tipo uno 0,1%».
- **Che cosa vede il giocatore** (D354): un aumento di statistica finisce nel mucchio e non è segnalato; un'abilità in più
  si legge nella descrizione dell'oggetto, ma non la sua origine.

---

## D651 — Un oggetto finito si può rielaborare, e si può rompere

> **Precisata da D687.** L'«esito davvero pessimo» è scendere sotto scadente.

- **Rielaborare è un lavoro come creare**, con gli stessi avvisi e la stessa scelta (D646).
- **Quanto si perde dipende da quanto va male**: un esito davvero pessimo rompe l'oggetto per sempre; altrimenti si
  danneggia, e prende un difetto (D647).

---

## D652 — Lavorare fa crescere il mestiere come una routine

> **Precisata da D712.** Che cosa cresce, quanto, e in quanto tempo.
>
> **Precisata da D666.** Anche scomporre fa crescere; ripetere lo stesso lavoro insegna sempre meno.

- Vale D381: i lavori si contano, e il progresso è una proposta che il Master accetta (D66).
- **La ricetta insegna quanto un solo passaggio; il lavoro a mano insegna ogni passaggio.**

---

## D653 — «Si dona, non si vende» può stare su un oggetto

> **Precisata da D721.** È un pezzo del motore: lo porta una passiva dell'oggetto, o uno status messo su una copia.

Un oggetto può portare scritto che si dona e non si vende. Nasce dalla «Memoria Intatta» di una lancia del tavolo.

---

## D654 — Il bottino ha un calcolo a sé

> **Precisata da D662.** Il tesoro pesca oggetti già scritti: la loro fascia si legge, non decide che cosa esce.

> **Precisata da D657.** La fascia della forbice è una sola per oggetto.

- **La rarità di ciò che si trova non viene dal calcolo di ciò che si crea** (D648). Il calcolo del bottino è da progettare.
- **Uguali sono le fasce di potenza della forbice fra efficienza e requisiti**: «efficienza è la sua capacità come arma,
  armatura, oggetto o pozione e i requisiti sono quanto richiesto per utilizzarlo».
- **I requisiti si leggono sul bilancio di punti di un personaggio**: 60 al livello 1, 74 al 2, 88 al 3. Chi sblocca una
  quinta statistica prende da allora un punto in più a livello. Ogni classe ha una distribuzione tipica.
- Non deciso: come si misura la forbice. L'autore vuole prima sapere se in letteratura è già risolto.

---

## D655 — Gli evolutivi: solo contratto

- **Un evolutivo è un oggetto, una classe o un'abilità** con una rarità di base, che può evolvere usandolo. Quando riempie i
  requisiti di evoluzione sale alla rarità successiva, che gli concede un'abilità sulla base del giocatore.
- **Un oggetto fatto con una certa maestria può nascere evolutivo.**
- Non si costruisce ora. Prima va conciliato con D2 (il nome «evoluzione»), D18 (come sale un talento) e D66 (l'uso non fa
  crescere).

---

## D656 — Il costo di un'opera è ciò che è entrato più il lavoro pagato ad altri

> **Precisata da D720.** Chi ha aperto il lavoro paga davvero, e il costo lo legge.

L'autore (24/12), alla domanda se il costo di un'opera è materiali più lavoro pagato ad altri: «Sì». Completa D610 e D632
per il fabbro.

- **I materiali** contano per quanto sono costati a chi li usa; ciò che è stato trovato o donato, per il suo valore (D610).
- **Il lavoro** conta quando si paga qualcuno. Il tempo di chi lavora per sé non entra nel costo.

---

## D657 — La forbice di un oggetto ha una fascia sola, con le classi come informazione

L'autore (24/12), fra una fascia per oggetto e una per ogni classe: «Una, con info per classe». Precisa D654.

- **Ogni oggetto ha una sola fascia**, uguale per tutti.
- **Accanto si legge da che livello lo può usare ogni classe**, secondo la sua distribuzione tipica: un'arma può essere
  fantastica e, si vede subito, inutile per il guerriero.
- Non deciso: come si calcola la fascia, cioè il livello di un requisito e il livello a cui un oggetto rende.

---

## D658 — Un progetto parte da chi userà l'oggetto

> **Precisata da D708.** La potenza a cui guarda la difficoltà è quella stimata delle promesse.
> **Precisata da D659.** Lo sconto agisce solo su ciò che supera la fascia di chi userà l'oggetto.

L'autore (24/12): «quale artigiano produce uno strumento inutilizzabile?». Una spada non deve avere l'attacco più alto, «ma
fare bene quello che fa nella sua fascia di requisiti». Precisa D645 e D649.

- **Il requisito è un obiettivo del progetto**, scelto all'inizio secondo chi userà l'oggetto e secondo il tempo e i mezzi di
  chi lo fa. «Chiedere poco non è il pregio, è l'obbiettivo»: da solo non alza la rarità.
- **La difficoltà guarda anche alla fascia di chi userà l'oggetto**, non solo alla potenza: la stessa potenza è più difficile
  da mettere in mano a chi è più in basso.
- **La difficoltà si può scontare** «con tecniche migliori, materiali migliori e processi migliori».

---

## D659 — La maestria e i mezzi non competono

> **Precisata da D704.** Il luogo in cui si lavora lo sceglie chi comincia.
> **Precisata da D672.** Quanto un materiale rende dipende da come lo si bilancia.

L'autore (24/12), sullo sconto di D658: il TRIZ «ti dirà di staccare le due cose e di non farle competere». Alle tre
separazioni proposte ha risposto: «Sì, registra tutte e tre».

- **La difficoltà ha due parti.** La base dice quanto è difficile un'opera di quella potenza, e la affronta solo la maestria.
  Il sovrappiù dice quanto è difficile farla stare nella fascia di chi la userà: tecnica, materiale e processo migliori
  scontano solo quello.
- **Una buona bottega fa risparmiare tempo**: con attrezzi migliori si fanno più passaggi al giorno, su qualunque lavoro.
  Non rende il lavoro più facile.
- **Un materiale ha due qualità distinte**: quanto è potente, cioè quanto alza ciò che l'oggetto fa, e quanto è lavorabile,
  cioè quanto aiuta a farlo stare in una fascia bassa. Può avere l'una senza l'altra.

---

## D660 — Materiali e usura

> **Precisata da D718.** Smontare è una ricetta, e il tiro decide quanti materiali tornano.
>
> **Precisata da D661.** L'usura è uno status addosso all'oggetto.
> **Precisata da D716.** Che cosa si consuma, chi ripara e dove si raccoglie.

L'autore (24/12), sulle quattro proposte: «Sì, tutte a patto che siano regole e non grammatica». Precisa D167.

- **Sono regole di partenza, che il Master cambia**: quanto ci si consuma, quando, e che cosa succede a zero sono contenuti
  scritti con i pezzi del sistema (D119), mai un comportamento fisso.
- **Raccogliere è un lavoro in cui non entra niente** (D643): i punti dicono quanto si trova, il luogo dice che cosa. Nei
  tempi morti è una routine (D381).
- **Il materiale comune si compra o si raccoglie; quello speciale si trova giocando**: da una creatura, da un luogo, da chi lo
  possiede. Smontare un oggetto dà il suo preset (D645) e una parte dei materiali.
- **Un oggetto usato si consuma a ogni scontro, non a ogni colpo.** La durabilità massima viene da quanto tiene. Senza una
  durabilità scritta non si consuma.
- **Prima di zero la riparazione è ordinaria e riesce sempre. A zero l'oggetto non si usa**, e aggiustarlo è una
  rielaborazione, con i suoi rischi (D651).

---

## D661 — Un oggetto può avere addosso uno status, e l'usura è uno status

> **Precisata da D703.** Uno status su un libro può essere una trappola per chi lo studia.
> **Precisata da D714.** Ciò che lo status concede va a chi ha, indossa o studia quella copia.
> **Precisata da D716.** Che cosa si consuma, e che cosa fa un oggetto rotto.

L'autore (24/12), dopo aver chiesto «possiamo riutilizzare il sistema degli status?»: «Sì, approvo, registralo». Precisa D660
ed estende D4 e D522.

- **Uno status può stare su un oggetto**, su quella copia: se l'oggetto passa di mano, lo status va con lui. Vale per ogni
  status, non solo per l'usura: una spada può essere maledetta, benedetta, avvelenata o corrosa.
- **L'usura è uno status che si accumula**, scritto dal Master come gli altri. Arrivato alla soglia diventa «Rotta» (D12).
  Riparare è toglierlo.
- **La soglia dell'usura la dice la durabilità dell'oggetto**: lo status è uno solo per tutto il gioco, e ogni oggetto dice
  quanto regge.
- **Nessun innesco nuovo per la fine di uno scontro**: un oggetto usato prende uno status che dura poco, che un altro colpo
  rinnova senza sommarlo, e che alla scadenza lascia l'usura (D131).

---

## D662 — Il bottino pesca oggetti già scritti

L'autore (24/12), sulla regola «il bottino pesca oggetti già scritti, senza modificarli»: «Registra ma metti anche un
contratto per l'eventuale creazione di oggetti modificati però per il post mvp». Precisa D168 e D654.

- **Il tesoro tirato a sorte pesca oggetti veri del catalogo** e non li modifica. Chi lo lascia decide quale oggetto esce,
  non com'è fatto: una Spada di Ferro chiede la stessa Forza chiunque la lasci.
- **Ciò che un nemico è o porta resta com'è oggi**: sono concessioni della sua specie, con quantità e probabilità (D170,
  D458). Il tiro riguarda solo ciò che custodisce, e non aggiunge materiali.
- **La fascia della forbice di un oggetto trovato si legge** accanto all'oggetto (D657) e non decide che cosa esce.
- **Se nel catalogo non c'è nulla che vada bene**, il tiro dice che cosa cercava e il Master decide. Il bottino resta suo.
- **Contratto, dopo l'MVP: il bottino modificato.** Un oggetto trovato potrà essere diverso da quello del catalogo, per
  esempio per rarità, requisiti, un pregio o un difetto. Nell'MVP non si costruisce. Come nasce una modifica non è deciso.

---

## D663 — Quando un lavoro va male

> **Precisata da D669.** Si perde solo il pezzo andato male.
>
> **Precisata da D688.** Chi è del mestiere, e che cosa impara chi riesce senza avere l'abilità.

L'autore (24/12), rileggendo le ipotesi del flusso. Precisa D644, D646 e D647.

- **Chi lavora a mano con una ricetta la usa come preset**: «è comunque un lavoro a mano». Vale tutto ciò che vale per il
  lavoro a mano, compreso perdere il progetto. Che riesca sempre vale solo per il bottone.
- **Chi non è del mestiere tira i passaggi con il grado che ha**, e se fallisce perde i materiali.
- **Un difetto per ogni promessa andata male**, non uno per lavoro: ognuna tira il suo.
- **L'avviso dice che si rischia un difetto, non quale**: quello si legge sull'oggetto finito.

---

## D664 — Chi aiuta chi, e l'ultima parola sulle promesse

L'autore (24/12), rileggendo le ipotesi del flusso. Precisa D643, D645 e D646.

- **Fra due abilità senza un legame scritto non passa niente.** «Diverse, 30%» è un legame che il Master scrive, non il valore
  di partenza.
- **Se un'ausiliaria c'entra lo dice chi approva** il progetto; chi crea la propone.
- **Tutte le ausiliarie insieme non pesano mai quanto la principale.** Le quote sono numeri (D26).
- **L'abilità e la statistica di ogni promessa le propone chi crea e le conferma il Master**: le decide il senso della promessa,
  non la statistica più alta di chi lavora.
- **L'ultima parola sulla riuscita di una promessa è del Master**: «è sempre il master alla fine a dare l'ok o ritoccare i
  numeri». Il programma tira e propone (D10).

---

## D665 — Com'è fatto l'oggetto finito

> **Precisata da D718.** La base è di una rarità sotto, senza i pregi.
>
> **Precisata da D687.** La scala ha sei gradini, e sotto l'ultimo si rompe.

L'autore (24/12), rileggendo le ipotesi del flusso. Precisa D645, D647 e D648.

- **L'oggetto porta il nome della qualità più bassa fra le sue promesse.** Una parte splendida non basta: è «solo parte di cosa
  quel progetto deve fare». Ogni promessa tiene la sua potenza (D648), e un difetto abbassa la qualità della promessa che ha
  guastato.
- **Alla fine del processo sono le promesse ad aver delineato l'oggetto.** Che cosa poi ne racconta chi lo vende «è affare di
  vendita», non del crafting.
- **Scomporre un oggetto insegna la sua base, e più l'oggetto è forte più la base è pregevole**: le statistiche di base del
  preset, e della ricetta che ne viene, sono migliori.
- **Tolto un difetto, la qualità torna quella di prima** e non sale oltre.

---

## D666 — Che cosa resta dopo un lavoro

> **Precisata da D718.** Il balzo arriva solo con una base nuova o più pregevole.
>
> **Precisata da D670.** Un pezzo risolto ha già la sua ricetta.
>
> **Precisata da D712.** Ripetere insegna meno perché la promessa si esaurisce: non c'è un conto delle ripetizioni.

L'autore (24/12), rileggendo le ipotesi del flusso. Precisa D644, D645, D650, D652, D653 e D665.

- **Anche un preset chiede un grado**, che sale con il suo valore, come una ricetta (D644). Chi non lo ha possiede il preset e
  non lo usa ancora.
- **Scomporre un capolavoro fa fare un balzo al mestiere, al prezzo del capolavoro**: «se un giocatore con forgia I smonta
  excalibur, vedrà un exploit nella sua capacità di forgia contro la loss di perdere un capolavoro».
- **Senza ricetta un'invenzione si rifà solo a mano.**
- **La storia di un oggetto non passa nella ricetta**: influssi e doni restano di quel pezzo.
- **Ripetere lo stesso lavoro insegna sempre meno**; cambiare lavoro fa tornare a imparare.
- **«Si dona, non si vende» ferma anche il baratto**: passa solo il dono.

---

## D667 — Le promesse si dividono il posto dell'opera

> **Superata da D708.** Nessuno deve più togliere forza alle promesse perché non ci stanno: più ce n'è, più il lavoro è difficile.
> **Precisata da D697.** Un'abilità occupa sempre lo stesso posto, chiunque la metta.
> **Precisata da D701.** Due promesse sullo stesso numero sommano la loro forza.

L'autore (24/12): «Sì, confermo». Precisa D645 e D648.

- **Il limite scelto con l'ambizione vale per l'opera intera**, non per ogni promessa. Una promessa sola lo prende tutto, tre se
  lo spartiscono: si fa una cosa benissimo o tre discretamente.
- **Se le potenze sommate superano il limite, chi crea sceglie a quali promesse togliere.** Finché c'è posto, una promessa in più
  non toglie nulla alle altre.
- **Chi vuole più promesse piene punta più in alto**, e il lavoro è più difficile. Il dono di un talento si aggiunge dopo il
  limite (D648).

---

## D668 — Il tempo e i materiali di un lavoro

> **Precisata da D696 e D697.** Un passaggio dura secondo la forza del pezzo, e meno per chi è maestro di quella promessa.

L'autore (24/12), sulle quattro proposte: «Sì, tutte». Precisa D644 e D646.

- **I materiali li dice la ricetta**: quali, quanti, e quanti pezzi escono. Sono gli stessi col bottone e a mano: il bottone
  toglie il rischio di sprecarli, non la spesa.
- **Il bottone dura quanto ci si metterebbe di solito a mano** per una qualità base. Chi è più bravo fa prima.
- **Un passaggio su un'opera più rara dura di più**, a mano e col bottone.
- **Col bottone non si insiste da stanchi**: finita la giornata, il lavoro riprende il giorno dopo da solo, come una routine
  (D381).

---

## D669 — L'unità del crafting è il pezzo

> **Precisata da D688.** Chi riesce in un pezzo con un'abilità che non ha, la impara.

L'autore (24/12): «l'unità non è il sistema di crafting ma la promessa, di conseguenza il crafting diviene un insieme di
passaggi». Sulla proposta che ne è venuta: «Sì, registra tutto». Precisa D645, D646 e D663.

- **Un'opera è un insieme di pezzi.** Un pezzo è un gruppo di passaggi con uno scopo: una promessa da mantenere, oppure una
  parte da fare in un modo diverso dal solito.
- **L'abilità di un pezzo la dice il modo in cui lo si fa, non l'oggetto**: «il manico è woodcarving mentre la lama è smith».
  Chi non sa forgiare fa il manico e compra la lama.
- **La base resta un blocco solo**: se ne stacca un pezzo soltanto per farlo diversamente. Unire i pezzi non chiede tiri.
- **Se un pezzo va male si perde solo quello**, con i suoi materiali.
- **Il pezzo è il fondo.** Il Master lo capisce e lo approva una volta; da lì il programma lo riusa senza sapere che cosa
  significa. Il motivo per cui funziona è racconto: servirebbe «un modello semantico», e non si costruisce.

---

## D670 — Provare sblocca la promessa, la promessa sblocca la ricetta

> **Precisata da D688.** Un pezzo pronto vale in ogni opera.
>
> **Precisata da D696 e D698.** Rifacendo una promessa se ne diventa maestri, e la firma di un maestro non passa con la ricetta.

L'autore (24/12): «provare sblocca la promessa, una promessa sblocca la ricetta una ricetta si può riprovare all'infinito. Di
conseguenza il gioco del crafter diventa scoprire queste promesse, ottimizzarle e sviluppare il modo migliore per fare
qualcosa». Precisa D644, D646 e D666.

- **Chi mantiene una promessa ha la ricetta di quel pezzo**, e lo rimette in altre opere senza tirare, con i suoi materiali, il
  suo tempo e il suo posto (D667). Si tira solo ciò che è nuovo.
- **Fallire insegna**: ogni tentativo perso rende un po' più facile il prossimo sullo stesso pezzo, fino a un tetto. Il
  programma conta i tentativi, non le cause.

---

## D671 — Una ricetta si migliora per versioni

> **Precisata da D718.** La versione è di chi la trova lavorando a mano, senza chiedere al Master.

L'autore (24/12), sulle due regole proposte: «Vanno bene tutte e due». Precisa D644.

- **Una versione migliora una voce e ne peggiora un'altra**, scelte da chi lavora: tempo, materiali, grado richiesto, requisiti
  dell'oggetto, qualità. Il programma non chiede il perché.
- **Per averle tutte e due serve una scoperta**: un altro materiale, un'altra abilità, un altro modo di fare il pezzo.
- **La qualità del bottone sale solo fin dove chi lavora è già arrivato a mano.**

---

## D672 — I materiali si bilanciano, e hanno segreti

> **Precisata da D673.** I segreti stanno su tutto ciò che si usa nel crafting, e possono essere malus.

L'autore (25/12). Precisa D645 e D659; le formule sono in prova ([STUDIO_MATERIALI.md](STUDIO_MATERIALI.md)).

- **Un materiale da solo è quasi sempre dannoso**: «il cuore sta nel rendere quasi obbligatorio nelle promesse bilanciare i
  materiali».
- **L'equilibrio di una lega «non è la normalità ma il modo per rendere un materiale più idoneo alla situazione»**: alza la resa.
- **Un materiale più raro dà statistiche migliori, in quella situazione.** Più materiali costano di più, e non sempre rendono di
  più: «quando davvero aumenta le prestazioni?» è la domanda su cui si bilancia il sistema.
- **Un materiale può avere un segreto**, nascosto alla visione (D354): un bonus con una condizione sui materiali usati, per
  esempio «se una o più promesse si compongono con il ferro». Sta al giocatore capire come e dove.

---

## D673 — I segreti stanno su tutto ciò che si usa nel crafting, e possono uccidere
> **Precisata da D724.** Un veleno passa a chi usa l'oggetto, qualunque cosa sappia chi l'ha fatto.
>
> **Precisata da D675.** Un segreto si scrive con i pezzi del gioco, non con una frase.
>
> **Precisata da D674.** Contro un segreto mortale non c'è nessun avviso: ci si difende sapendo.

L'autore (25/12): «Continuiamo con questo sistema». Precisa D672.

- **Ha un segreto ogni oggetto che può essere usato nel crafting**, non solo i materiali: un'erba, un fungo, uno strumento.
- **I segreti «non sono solo bonus, ma anche malus incredibili certi mortali»**: «usare il piombo per una padella o un fungo
  velenoso in una zuppa».
- **La maestria conta sui materiali**: buone materie prime usate male danno un risultato «comunque buono», un buon cuoco tira
  fuori il meglio anche da materie discutibili, e ciò che è rovinato non lo salva nessuna qualità.
- Il legame con l'economia di zona, che l'autore ha chiesto, è una proposta in [STUDIO_MATERIALI.md](STUDIO_MATERIALI.md).

---

## D674 — Chi mangia a caso muore: ci si difende con le informazioni

L'autore (25/12), sulla proposta di un avviso automatico prima di un segreto mortale: «Se giri nella foresta e mangi a caso muori, per
questo gli umani si sono da sempre scambiati informazioni». Precisa D673.

- **Il gioco non avvisa.** Usare a caso ciò che non si conosce può uccidere, ed è giusto così.
- **La difesa è l'informazione**, che passa da una persona all'altra (D591).

---

## D675 — Un segreto si scrive con i pezzi del gioco

> **Precisata da D677.** È una passiva del materiale, fatta di componenti.
>
> **Precisata da D676.** Il «VI» è il grado, e i numeri crescono con il grado.

L'autore (25/12), sul segreto «Mangiato, uccide in un'ora»: «Non ha funzione nel sistema di gioco, direi di più: Tossina VI. Mangiarlo
infligge 150 hp/s per 24 ore e blocca la rigenerazione». Precisa D673.

- **Un segreto dice che cosa fa con i pezzi del gioco**: quando scatta, quanto, per quanto tempo, che cosa blocca. Una frase non basta.

---

## D676 — Un segreto ha un grado, e i numeri crescono con il grado

L'autore (25/12), sul «VI» di «Tossina VI»: «Sì, è il grado». Precisa D675.

- **Il segreto è un'abilità che l'oggetto porta a un grado**: «Tossina» si scrive una volta sola, e un fungo la porta a II, un altro a VI.
- **I numeri crescono con il grado.**
- Il grado è scritto sull'oggetto, come per ogni uso (D174, D183). Chi lo mangia non fa crescere niente (D87).

---

## D677 — I segreti sono le passive del materiale, e il crafting ha i suoi inneschi
> **Precisata da D724.** Le condizioni di una riga sono due: un altro materiale nello stesso pezzo, il grado di chi lavora.
>
> **Precisata da D705.** Le righe le legge solo chi è riuscito con quel materiale.
> **Precisata da D678.** Nessun tetto alle parti: danni e requisiti sono ancorati, e la passiva non è piatta.

L'autore (25/12). Precisa D672 e D675, e «non sovrascrive cosa ci siamo detti prima, al contrario cerca di metterlo a terra».

- **I segreti di un materiale sono le sue passive.**
- **Serve una nuova famiglia di inneschi, quelli del crafting.** Quali sono non è ancora deciso.
- **La passiva è modulare**: ogni innesco è un componente singolo, e una passiva ne mette insieme quanti ne servono.
- **I componenti dei materiali usati si sommano, se la promessa va bene.** L'esempio dell'autore, che i numeri li dà solo per capirsi:

| Materiale | Danni base | Requisito di Forza | Requisito di Destrezza | Valore | Durabilità |
|---|---|---|---|---|---|
| Ferro | +5 | +10 | | | |
| Stagno | −10 | −7 | +2 | | |
| Argento | | | +30 | × 5 | −2 |
| **I tre insieme** | **−5** | **+3** | **+32** | **× 5** | **−2** |

---

## D678 — Danni e requisiti sono ancorati, e la passiva di un materiale non è piatta

L'autore (25/12), sulla proposta di un tetto di tre dosi per pezzo: «Basta ancorare per bene i danni all'aumento dei requisiti e la maestria
lenisce quei requisiti o aumenta i danni, aggiunge altre funzioni, insomma non scrivere una passiva piatta è pur sempre un sistema
emergente». Precisa D677, D658 e D659.

- **Nessun tetto alle parti di un pezzo**: il freno è l'ancora fra danni e requisiti.
- **L'ancora è la forbice** (D654): «deve tornare la logica nella forbice tra possibilità di utilizzo e stat di base di cui parlavamo
  prima».
- **La maestria entra nella passiva**: alleggerisce i requisiti, o aumenta i danni, o aggiunge altre funzioni.

---

## D679 — Gli «Attacchi per turno» contano in combattimento

> **Precisata da D680.** La parte che avanza si somma al turno dopo; il di più è un colpo d'arma. **Precisata da D681**: non c'è un massimo.

L'autore (25/12), alla domanda «Gli "Attacchi per turno" della scheda devono contare in combattimento?»: «Sì, contano».

- **La statistica «Attacchi per turno» dà davvero attacchi**: non è solo un numero da leggere.
- **Non deciso**: che cosa succede con la parte che avanza (1,45 attacchi), se il di più vale solo per il colpo d'arma o per ogni abilità, e se c'è un massimo.

---

## D680 — La parte di attacco che avanza si somma al turno dopo

> **Superata in parte da D681**: il massimo di attacchi per turno non c'è. Il resto vale.

L'autore (25/12), alla domanda «Con 1,45 attacchi, la parte che avanza si somma al turno dopo?»: «Sì, si somma». Precisa D679.

- **Non si tira niente**: con 1,45 attacchi il secondo colpo arriva al 3º turno, al 5º, al 7º. Il giocatore lo sa prima.
- **Il di più è solo un colpo d'arma**: non dà un secondo incantesimo né un'altra abilità. Proposto insieme alla domanda, l'autore non l'ha cambiato.
- **C'è un massimo di attacchi per turno**, un numero che il Master cambia.

---

## D681 — Gli attacchi per turno non hanno un massimo: si tara la Destrezza

L'autore (25/12), davanti al massimo di 3 attacchi: «No, niente massimo si tara al massimo lo scaling di dex sul numero di attacchi a turno».
Corregge D680.

- **Nessun massimo di attacchi per turno.** Chi ha più Destrezza ha sempre qualcosa in più.
- **Se gli attacchi sono troppi, si cambia quanto la Destrezza ne dà**: quanti punti valgono un attacco in più è un numero che il Master cambia.

---

## D683 — Un'opera vale come la sua base, se chi la dà la sceglie

L'autore (26/12), alla domanda se un'opera può valere come la sua base, se il giocatore la sceglie: «Sì, se la sceglie». Precisa D648.

- **Chi chiede una Spada di Ferro accetta anche un'opera nata da una Spada di Ferro**: una missione, uno scambio, una ricetta che la vuole
  come materiale.
- **Parte solo se chi la dà la sceglie.** Il gioco non la prende mai da solo al posto di quella comune.

---

## D684 — Che cosa può cambiare un pezzo

> **Precisata da D694.** Le cose sono sei: c'è anche quanto fa l'oggetto quando lo si usa.
> **Precisata da D700.** Di un requisito un pezzo può anche togliere una parte.

L'autore (26/12), alla domanda se i cinque cambiamenti proposti bastano: «Sì, bastano». Precisa D645 e D669.

- **Un pezzo può cambiare cinque cose dell'oggetto**: il danno, la durabilità, una statistica, un'abilità passiva o attiva, un requisito.
- **Tutto il resto passa da un'abilità**, che il Master sceglie o scrive quando approva.

---

## D685 — Una promessa si scrive come si parla in bottega

L'autore (26/12): «un gergo mezzo tecnico e mezzo parlato tipo: Una lama più leggera, bilanciamento migliore, affilata, robusta e via dicendo».
Precisa D645.

- **Il testo di una promessa dice com'è fatto il pezzo**, con parole da artigiano, senza frasi a effetto.
- **Non sono etichette da un elenco**: è solo il modo di scriverle. La promessa resta libera, e che cosa cambia nell'oggetto lo dice D684.

---

## D687 — La scala delle qualità ha sei gradini, e sotto l'ultimo si rompe

L'autore (26/12): «Se si scende sotto a scadente si rompe. Scala: Scadente - Povero - Base - Buono - Eccelso - Capolavoro. Devono essere lo
speculare della scala di rarità». Precisa D647, D648, D651 e D665.

- **La scala**: Scadente, Povero, Base, Buono, Eccelso, Capolavoro. Scadente è ciò che resta di un pezzo finito sotto zero.
- **Un difetto toglie un gradino a tutte e due le scale**: uno alla qualità della sua promessa, uno alla rarità dell'oggetto. Una spada
  Rara e Buona con un difetto è Non comune e Base. Tolto il difetto, tornano entrambi.
- **Verso l'alto le due scale non si toccano**: un capolavoro non alza la rarità, è il meglio che quel progetto poteva dare (D648).
- **Sotto Scadente si rompe**, per troppi punti persi o per un difetto. Se si sta creando si rompe quel pezzo con i suoi materiali, e gli
  altri restano (D669); se si rielabora un oggetto finito, si rompe l'oggetto.

---

## D688 — Fin dove vale ciò che si sa fare

L'autore (26/12), su tre domande. Precisa D644, D663, D669 e D670.

- **Un pezzo già pronto vale in ogni opera**, anche più ambiziosa di quella in cui è stato risolto: «B, il master è d'accordo». Chi ha fatto un
  manico su una spada Non comune lo rimette senza tirare in una spada Epica. L'ultima parola sull'opera resta del Master (D664).
- **È del mestiere chi ha l'abilità del pezzo sopra il grado III**: «Dall'abilità, si è del mestiere quando almeno è superiore a 3». Da lì il
  bottone di una ricetta riesce sempre; sotto, con la ricetta si lavora a mano e si può fallire. La classe conta solo se la ricetta la chiede.
- **Chi riesce in un pezzo con un'abilità che non ha, la impara al grado I.** Tira come un grado I; se il pezzo va male non impara niente.

---

## D691 — Una ricetta si vende e si insegna con un'offerta
> **Precisata da D724.** Anche ciò che si sa di un materiale si mette in un'offerta.

L'autore (26/12), su due domande. Precisa D644 e D670.

- **Chi sa una ricetta la mette in un'offerta come un oggetto**, regalata o a un prezzo. Chi accetta la sa; chi l'ha data la sa ancora.
- **Non serve l'ok del Master**: ha già approvato la ricetta quando è nata (D644).
- **Chi la riceve la può insegnare a sua volta**, a chi vuole. Venduta una volta, non è più un segreto di chi l'ha inventata.

---

## D692 — I mestieri nascono giocando

L'autore (26/12), davanti a una bozza con cinque mestieri: «È limitato solo quei 6 il catalogo deve essere emergente tipo ingegneria». Alla
domanda se un mestiere nuovo nasce quando il Master approva il progetto che lo usa: «Sì, così». Precisa D643 e D645.

- **Non c'è un elenco di mestieri.** Chi propone un progetto può scrivere un mestiere che non esiste ancora, per esempio Ingegneria.
- **Nasce quando il Master approva** quel progetto. Lui può cambiarne il nome o scegliere al suo posto uno che c'è già.
- **A quali mestieri somiglia lo dice il Master**, se vuole, nello stesso momento. Se non lo dice non passa nessun vantaggio (D664).
- **Vale anche per ciò che serve al progetto**: un materiale, un oggetto di base, un'abilità che il pezzo dà all'oggetto.
- **I contenuti di partenza sono esempi** per provare: il resto del catalogo lo riempie il tavolo.

---

## D693 — In una routine conta anche un'abilità senza meccanica

L'autore (27/12), alla domanda se far contare nelle routine anche le abilità senza meccanica: «Sì, falle contare». Precisa D381 e D541.

- **Studiare un manuale conta.** Un'abilità che il personaggio ha e che è solo descritta, per esempio Conoscenza di Vis, in una routine si usa come le altre.
- **Non costa e non fa niente da sé**: passa il tempo del passo e l'uso si conta.
- **Il progresso resta una proposta**: quanto vale lo scrive il Master (D66).
- **Una passiva no**: non si usa, agisce da sola.

---

## D694 — La bravura conta anche quando l'oggetto si usa

L'autore (27/12), alla domanda se la bravura di chi cucina deve contare quando si mangia o si beve: «Sì, deve contare». Precisa D684.

- **Un pezzo può cambiare una sesta cosa**: quanto fa l'oggetto quando lo si usa. Lo stufato di chi è più bravo cura di più.
- **Vale per ogni oggetto che si usa**, non solo per cibo e pozioni: niente regole per tipo (D112).
- **Che cosa succede a usarlo lo dice l'oggetto**, non il pezzo: il pezzo cambia solo quanto.

---

## D695 — L'esito di una routine resta, e conoscerlo si conquista

> **Precisata da D717.** Come si conquista: incontrandolo, o seguendolo con uno status che lo mostra.

L'autore (27/12), sul passo R-3 delle routine. Alla domanda dove conservare l'esito di un blocco: «Un'entità nuova: l'esito». Alla domanda
che cosa ne vede un altro PG che sa della routine: «Ciò che sa della routine, non dargli la possibilità di default di sapere tutto rende
simmetrica la nozione e noi vogliamo che sapere il ritmo di progressione di un altro pg sia intel». Precisa D381 e D596.

- **Ogni blocco vissuto lascia un esito nel calendario**: quanti giri, quali abilità e quante volte, che cosa ha speso, che cosa l'ha fermato.
- **L'esito è storia**: spostare, cambiare o togliere la routine non lo cancella.
- **Sapere di una routine ha tre gradi**: che ce n'è una; quale e quando; anche com'è andata ogni volta.
- **Il ritmo di un altro PG è un'informazione da conquistare**: di partenza non si sa niente, e sapere quale routine fa non dice com'è andata.
- **Il giocatore del PG e il Master sanno tutto.**

---

## D696 — Di una singola promessa si diventa maestri

> **Precisata da D712.** La maestria cresce lavorando, secondo la fatica, e rende anche l'oggetto più forte.

L'autore (27/12): «Immagina la promesse al pari di un'abilità». Alla domanda se vale per la famiglia o per la promessa sola: «Il singolo
passaggio. […] se qualcuno vuole giocarsi il fabbro leggendario di katane che forgia solo quello, dobbiamo permettergli di distinguersi senza
generalizzare. […] Ciò che al livello I lo fai in tot tempo(t) al livello X lo fai in 1/10*t». Precisa D66, D668 e D670.

- **Ogni promessa ha il suo grado, personaggio per personaggio.** Si comincia dal grado I la prima volta che riesce, e cresce come ogni abilità.
- **Il grado divide il tempo**: al X ci si mette un decimo. Il resto del piano è stato proposto e l'autore ha detto «Sì, comincia»: in mezzo si divide
  per il grado, e la fatica scende allo stesso modo.
- **Non rende il lavoro più facile né l'oggetto più forte** (D659): fa fare di più nello stesso tempo.
- **Tempo e fatica li scontano cinque cose**: abilità attive e passive, talenti, statistiche, promesse padroneggiate, equipaggiamento. Un principiante
  non le ha, e per questo investire conviene.

---

## D697 — Un'abilità occupa il posto che vale, chiunque la metta

> **Precisata da D708.** Il posto di un'abilità è la forza che aggiunge alle promesse; un passaggio costa secondo quella, senza un massimo.

L'autore (27/12): «Dipende dall'abilità, ci sta che un maestro od un'abilità più potente richiedano più tempo». Precisa D667 e D668.

- **Il Master dice a quale rarità vale un'abilità**, e quello è il posto che prende in un'opera: lo stesso per un principiante e per un maestro.
- **Un passaggio costa secondo la forza di ciò che si mette**: un'abilità Epica chiede più tempo e fatica di una Comune, anche nella stessa opera. Mai
  più di quanto chiede l'ambizione dell'opera.

---

## D698 — Al X la promessa ha la firma del suo maestro

L'autore (27/12): «se portata al 10 la tua maestria nei manici o nelle lama conferirà loro una passiva esclusiva che solo tu e nessun altro hai».
Precisa D448, D648 e D670.

- **Al grado X il giocatore propone un'abilità e il Master la approva**, come per ogni specializzazione (D448). Da lì la hanno gli oggetti in cui mette
  quella promessa.
- **L'effetto è di chi porta l'oggetto; saperlo mettere è solo del maestro.** Non passa con la ricetta né insegnandola.
- **È il dono di D648, e non è solo del X**: anche la passiva di un talento o di una classe può dare qualcosa agli oggetti che si creano (D112). Si
  aggiunge dopo il limite dell'opera.

---

## D699 — Un manuale insegna fino a un grado, poi è finito

> **Precisata da D702.** Un libro dice anche quanto è difficile, e il programma propone i punti.

L'autore (27/12), sul passo R-5 delle routine. Alla domanda dove si scrive fin dove arriva un manuale, con la proposta di scriverci
l'abilità che insegna e il grado massimo: «Sì, sul manuale». Precisa D381.

- **Un oggetto può insegnare**: una o più abilità, ognuna fino a un grado. Lo dice l'oggetto, quindi vale per chiunque lo studi.
- **Chi ha già l'abilità a quel grado l'ha finito.** Conta il grado suo, non quello che una fonte gli concede.
- **La routine che studia un manuale finito si ferma**, e dice perché.
- **Il progresso lo dà sempre il Master** (D66): il limite gli si mostra, e i punti che scrive valgono tutti.
- **Un oggetto che non lo dice non finisce mai.**

---

## D700 — Un pezzo può togliere una parte di un requisito

L'autore (27/12), alla proposta di far togliere a un pezzo una parte del requisito, con gli esempi Forza 75 → 60, 300 → 240, 1.000 → 800: «Sì,
tutte e tre». Precisa D684 e D658.

- **Un pezzo può dire «un quinto in meno»** invece del valore finale: la stessa «Lama più leggera» serve a ogni spada, da quella di una recluta a quella
  di un veterano. Il requisito scritto per intero resta possibile.
- **Chiedere meno resta un obiettivo, non un pregio**: non prende posto e rende il lavoro più difficile (D658).

---

## D701 — Due promesse sullo stesso numero sommano la forza

> **Precisata da D708.** Nessun limite ferma la somma.

L'autore (27/12), alla proposta di sommare la forza dei pezzi e calcolare il numero da lì, con l'esempio di due pezzi da 81 danni che insieme ne danno 109: «Sì,
tutte e tre». Precisa D667 e D684.

- **Si somma la forza, non il numero**: due lame ben fatte valgono più di una e meno del doppio.
- **Vale per il danno, la durabilità e quanto fa l'oggetto quando lo si usa.**
- **Il limite dell'opera ferma tutto come prima** (D667).

---

## D702 — Quanto si capisce di un libro

> **Precisata da D719.** I punti si propongono anche a chi studia al tavolo.

L'autore (27/12), alla proposta di contare solo le ripetizioni: «Più che una formula dovremmo capire cosa contiene il libro, quanto sia semplice progredire nella
sua compressione in relazione al grado pregresso dell'abilità del giocatore, dalla sua intelligenza, da eventuali talenti o passive che aumentano la comprensione di
un libro. Di contro un libro può essere ermetico, difficile da comprendere». Approvata la proposta che segue. Precisa D381 e D699.

- **Un libro dice quanto è difficile**, per ogni abilità che insegna. Un libro ermetico è un libro con la difficoltà alta: niente regole a parte.
- **Chi legge ha una Comprensione**: Intelligenza, grado che ha già in quell'abilità, e ciò che abilità, talenti e status le aggiungono.
- **Se la Comprensione non basta se ne capisce una parte**, e si impara in proporzione.
- **Più ci si avvicina al limite del libro, meno c'è di nuovo.** È così che il rendimento cala sulla stessa fonte (D381), e un libro più avanzato riapre la crescita.
- **Il programma propone i punti, il Master li conferma o li cambia** (D66).
- **Un libro che non dice quanto è difficile non propone niente**: i punti li scrive il Master.

---

## D703 — Le trappole nei libri, e chi cade durante una routine

> **Precisata da D714.** La trappola messa da qualcuno sta su una copia sola.
>
> **Precisata da D719.** Vale anche per chi studia al tavolo, fuori da una routine.

L'autore (27/12): un libro può avere «alla base delle trappole settate da qualcun altro. Che ne so una roba del tipo: "Se leggi questo libro e hai la sfera
dell'Anima inferiore a V, allora subisci 1,5% di danno puro alla vita per secondo di lettura"». Sul fatto che uccide in poco più di un minuto: «E' una trappola mica una
passeggiata di piacere». Su chi cade in una routine, con la proposta che resti a terra a quell'ora e che sulla morte decida il Master: «Sì, decido io». Precisa D381 e D661.

- **La trappola è uno status che l'oggetto concede a chi lo studia.** I pezzi nuovi valgono per qualunque contenuto, non solo per i libri:
  1. una concessione può valere **mentre l'oggetto si studia**, accanto a «indossato» e «posseduto»;
  2. una condizione può guardare **il grado di chi riceve** in un'abilità o in una sfera;
  3. un danno o una cura a turno può essere **una percentuale della vita**.
- **È scritta sul libro**, e allora vale per ogni copia, **oppure la mette qualcuno su quella copia** (D661). Chi se ne accorge lo dice la visione (D354).
- **Una trappola può uccidere.** «Fermati se la vita scende sotto…» si guarda a ogni turno, e salva chi l'ha impostata; la stessa trappola può impedire di chiudere
  il libro, se chi la scrive lo dice.
- **Chi cade durante una routine resta a terra a quell'ora**, che sia per un libro o per una preda: il salto si ferma lì e i giorni dopo non si vivono.
- **Il Master riceve subito un avviso e decide lui** se il PG è morto o se qualcuno lo trova in tempo. L'esito nel calendario dice che è caduto e perché, e gli
  altri lo sanno solo se hanno modo di saperlo (D695).

---

## D704 — Attrezzi, tecniche e il luogo in cui si lavora

L'autore (27/12), alla domanda su come una bottega entra nel lavoro: «Si sceglie il luogo». Precisa D659 e D696.

- **Chi comincia un lavoro dice dove lo fa**, fra i luoghi che il suo personaggio conosce. Senza luogo si lavora come prima.
- **Finché lavora lì, gli vale ciò che quel luogo dà a chi ci si trova.** Vale per chi ha aperto il lavoro, per chi lo aiuta e per chi preme il bottone della
  ricetta. Non lo riceve: finito il lavoro non ce l'ha più.
- **Il Master vede il luogo e lo può cambiare.**

---

## D705 — Che cosa porta un materiale, e chi lo legge
> **Precisata da D724.** Una riga può avere un «solo se», e allora conta una volta per pezzo.
>
> **Precisata da D708.** I materiali che si conoscono entrano nella stima di chi lavora; gli altri sono un'incognita.

L'autore (27/12), sulla proposta di dare a ogni materiale delle righe che si sommano quando il pezzo riesce, una volta per ogni unità usata: «Sì ma quelli sono righe
del materiale che solo chi riesce può leggerle non in generale, funzionano nel crafting certo però fa attenzione a non confondere lettura del giocatore con lettura del
sistema». Realizza la prima parte di D677.

- **Un materiale ha delle righe, e le scrive il Master**: quanto cambia danno, durabilità, requisiti, valore e statistiche dell'oggetto in cui finisce, in più o in meno.
- **Se il pezzo riesce si sommano**, una volta per ogni unità usata.
- **Il programma le applica sempre**, che chi lavora le conosca o no.
- **Il giocatore le legge solo dopo esserci riuscito** con quel materiale, e il Master può dirgliele.
- Restano allo studio dei materiali: condizioni, veleni, leghe perfette, e gli inneschi del crafting (D677, D678).

---

## D706 — Le prede nelle routine

> **Precisata da D711.** A caccia possono andare anche i pet e i compagni.

L'autore (27/12), sulle sei domande delle prede ([STUDIO_ROUTINE.md](STUDIO_ROUTINE.md) §8): «1. dipende dal terreno di caccia 2. proposta ok, direi priorità di mosse
3. Vai 4. ci sta, non tutti fungono 5. No, si riprende dallo scontro a metà 6. Dovrebbe essere lo scaling del livello a renderla obsoleta, inoltre c'è la possibilità che
dopo tot farm ne appaia uno migliore con stats migliori come per lo scaling di rarità». Precisa D381.

- **Quanto passa fra una preda e l'altra lo dice il terreno di caccia**, non la routine.
- **Le mosse di una specie hanno una priorità.** Nel suo turno la preda usa quella con la priorità più alta fra le mosse pronte che può pagare; a parità, quella
  che ferirebbe di più. Se non ne ha, l'attacco base.
- **Se l'abilità del passo non è pronta o il PG non può pagarla**, il PG usa l'attacco base.
- **Una specie può dire sotto quanta vita fugge.** Non tutte fuggono: se non è scritto, combatte fino alla fine. Chi fugge non lascia EXP né bottino.
- **«Fermati se…» non fa uscire da un combattimento cominciato**: lo scontro si riprende da dov'era.
- **Una preda diventa inutile perché il PG sale di livello** (D408), non perché ne ha già vinte tante: nessun conto a parte.
- **A forza di cacciare può comparirne una migliore**, con statistiche più alte come quelle di una rarità superiore.

*Da precisare con l'autore:* come è fatto un terreno di caccia, come si riprende lo scontro, che cosa succede quando compare la preda migliore.

> **Precisata da D707.** I tre punti qui sopra.

---

## D707 — Il terreno di caccia, lo scontro a metà e la preda migliore

> **Precisata da D709.** Un terreno lontano costa il viaggio.
> **Precisata da D710.** Una preda può presentarsi con un branco, anche misto.

L'autore (27/12), sulle tre proposte di [STUDIO_ROUTINE.md](STUDIO_ROUTINE.md) §9: «Va bene tutto ma considera questo: un terreno di caccia può essere anche in
cocomitanza di un altro luogo d'interesse sulla stessa casella Tipo: Miniera di cobalto, terreno di caccia dei goblin minatori — Che cosa significa ciò? Che terreno di
caccia è il luogo da cui origina lo spawn dei mob che infestano la zona, non un luogo d'interesse specifico». Precisa D381, D390 e D706.

- **Un terreno di caccia è il punto da cui nascono i mostri che infestano una zona.** Non è un luogo d'interesse: può stare nella stessa casella di una miniera, e la
  miniera resta una miniera.
- **Dice che cosa ci nasce**: le specie, da che livello a che livello, e ogni quanto se ne trova una. La routine sceglie il terreno e la specie.
- **Lo scontro lasciato a metà si riprende al tavolo com'era.** Se «Fermati se…» scatta mentre si combatte, il tempo del personaggio si ferma a quell'ora e lo
  scontro si apre al tavolo, con la vita, gli status e le ricariche di tutti e due.
- **La preda migliore è della stessa specie e dello stesso livello, con una rarità in più.** È più probabile a ogni preda vinta di quella specie in quel terreno, e si
  riparte da zero quando compare. Quello scontro si gioca al tavolo.

---

## D708 — L'ambizione si legge, non si sceglie

L'autore (27/12), chiesto di definire l'ambizione: «L'ambizione è più un indicatore del tipo se conosco le informazioni del materiale, posso provare le combinazioni che
conosco per vedere se è fattibile. Non è un requisito od una maschera». E se la difficoltà segue da sola la rarità stimata: «Sì, la segue». Supera D667; precisa D645,
D648, D658, D697, D701 e D705.

- **L'ambizione è il risultato di una prova sulla carta**: si mettono insieme promesse e materiali che si conoscono, e si legge dove si arriverebbe e quante volte ci si
  riesce. Cambia mentre si cambia la combinazione, e cambia con chi lavora.
- **Nessun tetto.** Nessuno deve togliere forza a una promessa perché «non ci sta».
- **La difficoltà segue da sola la forza delle promesse**: aggiungerne una si paga in rischio, per tutta l'opera.
- **Chi vuole un lavoro più tranquillo dà meno forza a una promessa**: è più facile, stanca meno e rende meno.
- **Di un materiale che non si conosce si sa solo che non si sa.** Conta nell'opera (D705), ma la prova sulla carta non dice se porta qualcosa, e la difficoltà non lo tradisce.
- **La rarità finale è quella che esce davvero**, e la conferma il Master.

---

## D709 — Andare a caccia costa il viaggio

L'autore (27/12), alla domanda se per cacciare in un terreno bisogna esserci vicino: «Se non sta lì vicino, aggiungi alla routine il costo di tempo per raggiungerlo da
dove si trova al momento dell'invio e di dove si vorrà trovare al momento del "kick out". SE non presente perché paradigma della mappa emergente, prevedi già il contratto e
passiamo a dopo. Se invece ci sono già le distanze, ma non sono valorizzate prevedi il contratto puntando a quelle». Precisa D707.

- **Si può cacciare anche in un terreno lontano, ma il viaggio costa tempo**: l'andata, da dove il personaggio si trova quando parte, e il ritorno, fino a dove
  vuole trovarsi quando ha finito.
- **Le ore sono quelle delle distanze fra i luoghi** (D510). Finché non si sa dove si trova il personaggio, o la distanza non è scritta, il viaggio non costa niente.
- Dove si trova un personaggio lo dirà la mappa: da allora il costo vale.

---

## D710 — I branchi nascono dal terreno di caccia

L'autore (27/12), sulla domanda 1 di [STUDIO_ROUTINE.md](STUDIO_ROUTINE.md) §10: «Prede miste derivate dai terreni di caccia che influenzano il territorio. Questo però
mettilo a contratto e sviluppa solo il minimo che ci serve, più avanti dovremo pensare ad un componente che simuli l'ecosistema di un luogo creando una catena circolare
fra vari terreni di caccia. Come detto però, non il terreno di adesso dato che è parente della mappa emergente». Precisa D707.

- **Chi caccia può trovarsi davanti un branco, anche misto**: quattro goblin e uno sciamano. Chi c'è lo dice il terreno di caccia.
- **Per ora il minimo**: per ogni specie il terreno dice con quali altre specie che nascono lì si presenta, e quante.
- **L'ecosistema viene dopo, con la mappa**: i terreni di caccia si influenzeranno fra loro in una catena circolare e cambieranno il territorio. Allora sarà
  l'ecosistema a dire chi compone un branco.

---

## D711 — A caccia con i pet e con i compagni

L'autore (27/12), sulle domande 2–5 di [STUDIO_ROUTINE.md](STUDIO_ROUTINE.md) §10: «IL giocatore allevatore può settare la priorità delle mosse di un pet in una tab apposita
della scheda del pet e combatte con quelle. Un giocatore può scegliere quali pet usare per la routine e modificare il numero di pet in maniera libera dando loro
priorità. Se un pet va giù, passa il secondo, se il secondo va giù passa il terzo. Il giocatore con pet può decidere di mettere un trigger per cui se uno o più pet
vanno giù, oppure fino a vita tot del pet. Insomma il pet è un'entità simile al giocatore ma subordinata a quest ultimo». Sui compagni: «Va bene». Sull'EXP: «Divisa come
deciso dalle impostazioni di party per chi è coinvolto nella caccia». Precisa D381, D390, D408 e D706.

- **Il giocatore decide le priorità delle mosse di ogni suo pet**, sulla scheda del pet. Il pet combatte con quelle.
- **Il giocatore sceglie quali pet porta a caccia, quanti vuole, e in che ordine.** Se uno va giù entra il successivo.
- **La routine può fermarsi per i pet**: quando ne vanno giù uno o più, oppure quando la vita di uno scende sotto una soglia.
- **Un pet è simile al giocatore, ma subordinato a lui.**
- **Caccia con il personaggio anche un compagno del gruppo**: un PNG, oppure un altro PG se il suo giocatore dice di sì. Due PG cacciano insieme solo se sono alla
  stessa ora, e il tempo passa per tutti e due; altrimenti chi ha la routine caccia da solo.
- **L'EXP si divide come dicono le impostazioni del party**, fra chi partecipa alla caccia.

---

## D712 — Lavorando si impara: la promessa in profondità, il mestiere in larghezza

L'autore (27/12): «Immagina la progressione del crafting come se su un asse cartesiano avessimo diversi grafici di progressione. 1. Il grafico di progressione del mestiere
a tutto tondo o anche orizzontalità 2. I grafici di progressione delle singole promesse, quindi dei singoli passaggi, detto anche verticalità». E: «L'orizzontalità si fa con la
pratica, con l'esaustivo esercizio del mestiere e l'accumulo di competenze specifiche e trasversali che ti rendono più completo. L'innovazione è un plus certo, ma impatta in
maniera generalizzata. La verticalità invece si fa con la competenza di un singolo processo fino all'esaustività del singolo componente». Che cosa cresce: «Mestiere in minima
parte e promessa in parte maggiore». I tempi: «un mestiere ad X dovrebbe volere almeno un anno e mezzo di gioco». E chiesto se un maestro di una promessa fa anche oggetti più forti: «Sì, anche più forti». Precisa D652, D666
e D696.

- **Ciò che si paga sempre è il tempo.** Si impara secondo la fatica che ci si mette, qualunque cosa si faccia, anche quando il pezzo si rompe.
- **Quasi tutto va alla promessa, un poco al mestiere.**
- **Una promessa si esaurisce**: più la si padroneggia meno insegna, e al grado X non insegna più niente, nemmeno al mestiere.
- **Il mestiere cresce portando avanti promesse diverse.** Chi fa solo katane diventa maestro di katane e resta un fabbro di basso grado; per fare lance ricomincia da ciò che non sa.
- **Un maestro di una promessa la fa anche più forte**, non solo più in fretta: a parità di mestiere, la katana di chi ha fatto solo katane è la migliore.
- **Riuscire in una promessa nuova premia il mestiere**, non la promessa.
- **Un mestiere al X vuole almeno un anno e mezzo di gioco**, di lavoro tutti i giorni.
- Il programma propone quanto, il Master lo dà (D66).

---

## D714 — Uno status su una copia sola: trappole e maledizioni sugli oggetti

> **Precisata da D715.** Uno status su un oggetto segue le regole di ogni status, e un'abilità su un oggetto si usa anche in uno scontro.
>
> **Precisata da D716.** L'usura agisce sull'oggetto: è l'eccezione.
>
> **Precisata da D719.** Studia quella copia anche chi la apre al tavolo.

L'autore (27/12), sulle quattro proposte di [STUDIO_ROUTINE.md](STUDIO_ROUTINE.md) §11: «Vanno bene tutte». Precisa D372, D661 e D703.

- **Uno status può stare su una copia sola di un oggetto.** All'oggetto non fa nulla: ciò che lo status **concede** va a chi quella copia la studia, la indossa o la
  ha. È una regola sola, per la trappola in un libro e per la spada maledetta. La copia lo porta con sé se passa di mano.
- **Lo mette il Master a mano, oppure un personaggio con un'abilità** che agisce su un oggetto che ha con sé.
- **Se ne accorge chi ha la copia, se la sua Lettura è pari o più alta della Furtività** che aveva chi l'ha messo in quel momento. Lo vede prima di aprirla. Se lo mette
  il Master, scrive lui quanto è nascosto, o niente se non si deve vedere. Per gli status sulle persone resta D372.
- **La routine dice quale copia si studia**, fra quelle che il personaggio ha. Se non ce l'ha più, la routine si ferma e dice perché. Un libro che non è suo si
  studia lo stesso, senza le trappole messe da qualcuno.
- **Quanto dura e se scatta una volta sola lo dice lo status.**
- L'usura (D661) resta da fare.

---

## D715 — Uno status su un oggetto è uno status come gli altri

L'autore (27/12), su come D714 era stata realizzata: «Un'abilità su un oggetto, dipende dall'abilità se si usa dentro o fuori uno scontro. Se ho una spada che mi concede
terremoto, che mi serve fuori da uno scontro?»; «Un'abilità può togliere certo»; «Chi mette lo status ovvio che lo vede, l'ha messo lui. Se conosci l'innesco vedi
l'effetto»; «Dipende dallo status, se la ricopro due volte di una tossina che può sommarsi allora si somma, se invece metto uno status che pulisce il vecchio effetto si
pulisce»; «Rileggi come funzionano gli status, invece di creare regole a caso». Precisa D714; estende agli oggetti D4, D12 e D131.

- **Nessuna regola apposta per gli oggetti.** Uno status su un oggetto si somma, dura, si trasforma alla soglia, si combina, si pulisce e scade come dice lui, allo stesso
  modo di uno addosso a una persona.
- **Un'abilità su un oggetto si usa dentro e fuori da uno scontro.** Quando serve lo dice l'abilità, non il fatto che agisca su un oggetto. Vale anche per le abilità che
  un oggetto concede.
- **Un'abilità può mettere, togliere, consumare o dissolvere** gli status di un oggetto.
- **Chi l'ha messo lo vede sempre**, anche quando l'oggetto passa ad altri. Chi sa che c'è vede che cosa fa.
- Ciò che lo status concede va sempre a chi ha, indossa o studia l'oggetto (D714).

---

## D716 — Le cose si consumano, si aggiustano e si raccolgono
> **Precisata da D724.** Si può scrivere anche che cosa produce un luogo solo.

L'autore (27/12), sulle quattro proposte: «Sì, tutte e quattro». Precisa D163, D644, D660, D661 e D714.

- **In uno scontro si consuma ciò che lavora**: chi agisce consuma l'oggetto che usa; chi viene colpito consuma tutto ciò che indossa. Vale solo per ciò che ha una
  durabilità scritta.
- **Un oggetto rotto resta dov'è, ma smette di dare qualsiasi cosa**: difesa, bonus, abilità, uso. Riparato torna com'era.
- **Riparare è una ricetta scritta dal Master**, valida per una categoria di oggetti. La usa chi ha il mestiere, senza tiro, con un po' di materiale e di tempo. Se
  l'oggetto è già rotto è una rielaborazione, con i suoi rischi. Il pezzo nuovo è una promessa che **toglie uno status dall'oggetto**.
- **Raccogliere è una ricetta senza materiali in entrata** («Cavare ferro»): dice quale abilità serve; il luogo dice se lì c'è; i punti dicono quanto ne esce. Nei tempi
  morti si fa come routine.

---

## D717 — Le routine degli altri si scoprono incontrandoli, o seguendoli

L'autore (27/12), sulla proposta di farle percepire: «Non mi piace il tutti sempre, direi coloro che incontra». Sul resto della proposta: «Sì, parti». Precisa D372, D381,
D588 e D695.

- **Le routine sono una delle cose che si percepiscono e si celano**, con le regole di sempre: la Lettura di chi guarda contro la Furtività di chi è guardato, un grado in
  meno se è più bassa.
- **Percepirle vale solo su chi si incontra**, in uno scontro o in una scena. Si nota com'erano in quel momento, e ne resta un ricordo che non si aggiorna.
- **Tre livelli**: si sa solo che ha delle abitudini; si sa quali e quando; si sa anche com'è andata l'ultima volta.
- **Uno status può mostrare qualcosa di chi lo porta a chi glielo ha messo**, e a nessun altro, finché dura. Che cosa e quanto lo dice lo status: chi pedina qualcuno ne vede
  le routine, un marchio può mostrare la vita. Chi pedina e ha la Lettura troppo bassa sa solo che ha delle abitudini.
- **Uno status può arrivare nascosto**: chi è pedinato non sa di esserlo, e nemmeno che qualcuno gli ha fatto qualcosa. Lo vedono il Master e chi l'ha messo.
- **Finito lo status resta il ricordo**, con la sua data.
- **Analisi non mostra le routine**, e nemmeno conoscere una persona.

---

## D718 — Smontare un oggetto, e le versioni di una ricetta

> **Precisata dall'autore il 27/12**: «Lascia il 10%». Ciò che insegna una base nuova si divide come ogni lavoro: il 10% al mestiere, il resto alla promessa.

L'autore (27/12), sulle quattro proposte: «Sì, tutte e quattro». Precisa D645, D660, D665, D666 e D671.

- **Smontare è una ricetta scritta dal Master**, per una categoria di oggetti, come riparare. L'oggetto si perde sempre e la base si impara sempre. Il tiro decide solo
  quanti materiali tornano: niente se va male, al massimo la metà.
- **Si impara la base di una rarità sotto, senza i pregi**: da una lancia Leggendaria, una lancia con il danno di un'Unica e non le sue abilità. Ci si parte per i propri
  progetti quando si ha il grado che chiede; prima la si possiede e si aspetta.
- **Il balzo arriva solo con una base nuova, o più pregevole di quella che si sa già.** Altrimenti smontare insegna quanto un passaggio solo. Più l'oggetto è raro, più
  il balzo è grande.
- **Una versione nasce lavorando.** Chi ha la ricetta sceglie che cosa migliorare e che cosa peggiorare, poi fa l'oggetto a mano. Se riesce la versione è sua, senza
  chiedere al Master, e può usarla, insegnarla e venderla come l'altra; se va male perde i materiali, e la ricetta di prima resta.
- **Una voce si sposta al massimo di due passi dall'originale.** Per migliorare senza peggiorare niente serve una scoperta: un progetto nuovo, da proporre al Master.

---

## D719 — Studiare al tavolo: il libro resta aperto

> **Precisata da D722.** Dare via il libro libera chi è trattenuto, a meno che l'oggetto non leghi chi lo ha.

L'autore (27/12), sui sette punti proposti: «Sì, tutti e sette». Precisa D702, D703 e D714, che valevano solo dentro una routine.

- **Il giocatore apre un oggetto fra le sue cose**, e se vuole dice quale abilità ci studia. Uno alla volta. Un libro non suo glielo apre il Master.
- **Finché è aperto vale tutto ciò che l'oggetto fa a chi lo studia**: le trappole scritte sul libro, quelle messe su quella copia, e anche gli effetti buoni.
- **Conta tutto il tempo che passa**, fuori e dentro uno scontro. Quando fa passare il tempo il Master vede chi ha un libro aperto e può chiuderglielo, per
  esempio prima di una notte di sonno.
- **Al primo danno il tempo si ferma per tutti**, e chi legge decide se chiudere. Se continua, per quella trappola il tempo non si ferma più.
- **Se la trappola trattiene, il giocatore non può chiudere.** Lo chiude il Master, o finisce quando finisce lo status.
- **Quando chiude, al Master arriva la proposta dei punti**, dal tempo che ha letto e da quanto ne ha capito, come nelle routine. Chi arriva a zero punti vita cade, e il
  libro si chiude lì.
- **In uno scontro aprire costa l'azione**, come usare un oggetto; chiudere è gratis.

---

## D720 — Chi aiuta in un lavoro si paga davvero

L'autore (27/12), sulle quattro proposte su dono e pagamento: «Fintanto che non sono regole di grammatica ma di catalogo vanno bene». Precisa D656. Il pagamento si fa
con i pezzi che ci sono; il dono (D653) chiedeva un pezzo nuovo: è D721.

- **Paga chi ha aperto il lavoro**: sceglie chi lo ha aiutato e scrive quanto. Le monete passano subito, e il costo dell'opera sale di altrettanto.
- **Se ha aiutato qualcuno che non è nel gioco**, le monete escono e basta.
- **Si paga in qualsiasi momento, finché il Master non ha confermato l'opera.**
- **Se il lavoro va male la paga resta a chi l'ha avuta.** Chi non ha abbastanza monete non paga.
- **Pagare non è obbligatorio**: se e quanto lo decidono i personaggi fra loro.

---

## D721 — «Non si può vendere» è un pezzo del motore

> **Precisata da D722.** Un oggetto può anche legare chi lo ha: allora non passa nemmeno in dono.

L'autore (27/12), alla domanda se aggiungere al motore il pezzo «non si può vendere»: «Sì, aggiungilo». Precisa D653.

- **Il pezzo sta sull'oggetto**: una passiva che l'oggetto dà, e allora vale per tutte le sue copie; oppure uno status messo su una copia, e allora vale per quella finché lo status c'è.
- **Blocca la vendita e il baratto**: se chi la dà riceve in cambio una cosa qualsiasi, lo scambio non avviene.
- **Il dono passa**, da chiunque e verso chiunque. Chi la riceve ha una cosa con lo stesso vincolo.
- **Vale per tutti**, PNG e Master compresi. Il Master può togliere la passiva o lo status.
- Quale oggetto lo porti, e con che nome, lo scrive il Master nel catalogo.

---

## D722 — Un oggetto può legare chi lo ha, che non può cederlo

> **Precisata dall'autore il 27/12** («Confermo»): chi è legato non può nemmeno buttare l'oggetto, smontarlo o usarlo come materiale.

L'autore (27/12), alla domanda se dare via il libro libera chi è trattenuto (D719): «Sì, lascia così ma metti anche la possibilità che un oggetto leghi il suo portatore e che
questo non possa cederlo». Conferma D719; è il vincolo di D721 più stretto.

- **Dare via un libro che trattiene libera chi lo leggeva.** Se una trappola non deve lasciare questa via d'uscita, il suo oggetto lega anche chi lo ha.
- **Chi ha un oggetto che lo lega non può cederlo**, né venduto né in dono.
- **Lo dice l'oggetto**, per tutte le sue copie, o uno status messo su una copia, per quella. Come ogni cosa che un oggetto dà, può valere solo mentre lo si indossa, o solo sotto un
  certo grado.
- **Finisce quando finisce ciò che lega**: lo status scade o viene tolto. Il Master può sempre spostare l'oggetto.

---

## D723 — Un influsso è un dono che non arriva sempre

L'autore (27/12), alle quattro proposte: «Sì, tutte e quattro». Precisa D650.

- **Un influsso si scrive come un dono** (D698): una passiva che dà un'abilità agli oggetti di chi lavora. In più dice con quale possibilità, quante volte va usata una certa abilità durante il lavoro, quanto deve avere chi lavora in una statistica. Lasciate vuote le tre cose, il dono resta quello di prima.
- **Da dove viene lo dice chi concede la passiva**: un giorno del calendario o una luna, il luogo in cui si lavora, uno status, un talento, la nascita se vale per tutti.
- **Contano le abilità usate da chi lavora da quando apre il lavoro a quando lo finisce**, anche lontano dal banco: una palla di fuoco lanciata in battaglia mentre la spada aspetta.
- **Solo nei lavori fatti a mano, con un tiro per influsso.** Con la ricetta non ce ne sono.
- **Il giocatore non vede né l'influsso né il tiro.** I punti a una statistica si sommano agli altri numeri dell'oggetto; un'abilità in più si legge sull'oggetto, senza la sua origine.
- **Il Master vede tutto quando conferma l'opera**, e può togliere un influsso o farlo arrivare lo stesso.
- **Non alza la rarità da solo**: la può alzare il Master.
## D724 — I materiali reagiscono, passano un effetto, nascono in un luogo, e ciò che se ne sa si vende

> **Confermato dall'autore il 28/12**: con una ricetta il «solo se» sul grado guarda il grado che la ricetta chiede, non quello di chi la usa: ogni copia è uguale.

L'autore (28/12), alle quattro proposte: «Sì, tutte e quattro». Precisa D299, D673, D677, D691, D705 e D716.

- **Una riga di un materiale può avere un «solo se»**: nello stesso pezzo c'è un altro materiale, chi lavora ha almeno un certo grado nell'abilità del pezzo, o tutte e due le cose. Il ferro con il carbone dà +20 alla durabilità. Una riga così conta una volta per pezzo, non per ogni unità.
- **Il giocatore la legge solo dopo che è scattata** in un suo lavoro riuscito. Se il carbone mancava, niente gli dice che c'era altro da scoprire.
- **Un materiale può passare un effetto a chi usa l'oggetto**: un'abilità e il suo grado, scritti dal Master. Il fungo grigio porta «Tossina VI», e chi mangia la zuppa la subisce, chiunque l'abbia cucinata. Su un'arma agisce su chi viene colpito.
- **Nessuno avvisa il giocatore** (D674): vede che cosa gli succede, non quale ingrediente è stato. Il Master lo legge quando conferma l'opera, e può toglierlo.
- **Un luogo può produrre e cercare**, non solo un regno: una miniera, un bosco. Vale per ciò che si raccoglie e per il prezzo. Un luogo senza niente di scritto fa come il suo regno. Il tesoro resta fuori.
- **Ciò che si sa di un materiale si mette in un'offerta**, come una ricetta (D691): regalato o a un prezzo, senza l'ok del Master. Chi accetta legge le stesse righe che legge chi offre, che le sa ancora. Ciò che passa così è vero; per mentire c'è il racconto (D591).
- **Non si fanno**: tempra e peso di una lega, l'indizio «troppo molle», la misura della forbice. Le righe e la difficoltà delle promesse (D705, D708) fanno già il loro lavoro.

---

## D725 — Un colpo in mischia vale fra due che sono in «Mischia»

L'autore (28/12): «Correggi anche la portata», poi due risposte: chi è fuori portata si avvisa e decide il Master; la mischia vale solo in mischia. Segue D10 e D30. Non è la portata di D192 e D212, che riguarda ciò che un'abilità mantiene.

- **Un effetto in mischia arriva se chi agisce e chi lo riceve sono tutti e due in «Mischia».** Chi è a media o lunga distanza, elevato o coperto è fuori portata.
- **«Distanza» e «a vista» arrivano ovunque.**
- **Il sistema avvisa e non vieta**: segna chi è fuori portata e lo scrive nel registro. Il colpo si può fare, con gli stessi numeri; se vale lo dice il Master.
- **Vietare il colpo resta fuori**: chiederebbe prima una regola su come ci si avvicina e quanto costa.

---

## D726 — La campagna vera comincia all'apertura dell'MMO, in un Aethermoor già pronto

L'autore (29/12), preparando la messa online, a quattro domande. Precisa D269 e D59.

- **L'orologio parte dal giorno 0**, l'apertura dell'MMO: tutti cominciano insieme, senza un passato di gioco. Il Master può regolarlo (D269).
- **Aethermoor c'è già**: i regni con popoli, culti, mercati, relazioni e seggi, e i possedimenti. Il Master li cambia da lì.
- **Personaggi e PNG no**: ripartono da zero (D59).
- **Quattro voci del Master entrano nel catalogo di partenza**: le creature Topo dei Ghiacci e Wyrm del Fuoco, le abilità Morso glaciale e Mimetismo nella neve. Per ora hanno solo il nome.

# Memoria delle osservazioni: precedenti e teoria

Note di ricerca (14/12/2026). Non decidono nulla: le scelte di modello restano all'autore.
Marcatori: **[P]** fonte primaria, **[SEP]** Stanford Encyclopedia, **[S]** secondaria.
**(letto)** = testo aperto e controllato in questa ricerca; **(a memoria)** = non riverificato.

## 0. Il precedente più vicino: Talk of the Town

Ryan, Summerville, Mateas, Wardrip-Fruin, «Toward Characters Who Observe, Tell, Misremember, and Lie», AIIDE 2015 [P] (letto): https://ojs.aaai.org/index.php/AIIDE/article/view/12825

- **Idea.** Ogni personaggio ha un *modello mentale* per ogni entità che conosce, con la stessa forma dell'entità vera; il modello è fatto di *belief facet*, una per attributo.
- **Record della facet**: proprietario, soggetto, tipo di facet, **valore**, puntatore al modello mentale se il valore è un'entità, **predecessore** (la credenza precedente: «to track supplanted or forgotten character knowledge»), **lista delle prove**, **forza** (somma delle forze delle prove), **accuratezza** (vero/falso rispetto allo stato *attuale* del mondo).
- **Record della prova**: tipo, **fonte** (chi l'ha detta), **luogo**, **tempo** (timestep), **forza** (dipende dal tipo, decade col tempo; per le prove riferite dipende anche dall'affinità verso la fonte e dalla forza della credenza della fonte nel momento in cui parla).
- **Tipi di prova nel paper: nove**, in quattro gruppi. Origine: riflessione, osservazione, transfert, confabulazione, bugia. Propagazione: affermazione, origliare. Deterioramento: mutazione. Fine: oblio. La bugia è «origine» perché inventa. Chi la riceve la tratta come affermazione, ma **il sistema registra che era una bugia**, per ricostruire dopo le traiettorie vere.
- **Revisione.** La prima prova è adottata sempre. Una prova contraria vince solo se la sua forza supera quella della credenza attuale; altrimenti resta come *candidata* e può vincere più tardi.
- **Limiti dichiarati.** Le bugie sono casuali; chi mente non ricorda di aver mentito; niente credenze su credenze (solo proposte come facet di secondo livello).

**Che cosa prendere.** (a) Credenza e prova sono due record distinti. (b) Il predecessore fa una catena. (c) La fonte sta sulla prova, e così si ricostruisce il percorso di un'informazione. (d) Il sistema sa che una cosa è falsa anche se il personaggio no.

**Dove si rompe.**
- È una simulazione stocastica di PNG. Mutazione, confabulazione e oblio sono il sistema che riscrive in silenzio ciò che un personaggio sa: esattamente ciò che STATISFY vieta.
- La forza è un numero reale con decadimento; STATISFY ha un grado ordinale. Il paper non ha valori parziali (fascia).
- L'accuratezza è salvata rispetto al «mondo attuale». Con presenti diversi per ogni PG deve essere calcolata, non salvata.
- Non è append-only e ha un solo asse del tempo.

**Non verificato.** La tesi di Ryan, *Curating Simulated Storyworlds* (2018, §9.2.12) [P]: il PDF supera il limite di scaricamento (https://escholarship.org/uc/item/1340j5h2). I tipi «declaration» e «implant» citati nel brief **non sono nel paper del 2015**; potrebbero venire dalla tesi o dal codice.

## 1. Versu

Evans & Short, IEEE TCIAIG 6(2), 2014 [P] (letto): https://www.cs.uky.edu/~sgware/reading/papers/evans2014versu.pdf

- **Idea.** Lo stato del mondo è **uno solo e condiviso**: «We do not, for memory reasons, give each agent his own separate representation of the world… misunderstandings… cannot be implemented fully». Le credenze false si salvano solo caso per caso, come frasi di exclusion logic (`mr_collins.beliefs.…`), e l'azione si condiziona a «crede che» invece che a «è vero che».
- **Record**: predicato a due posti con due costanti, sotto il prefisso dell'agente. L'operatore `!` impone un valore solo: inserirne uno nuovo cancella il vecchio (nota 10: «simplified belief revision»). Quindi **nessuna storia**. Limiti dichiarati: niente quantificatori, niente credenze su credenze.
- **Per STATISFY.** Versu è lo stato di oggi (una verità, più un filtro). Conferma che la memoria è uno strato a parte, non un'estensione del filtro. Da prendere: condizionare a «crede». Da non prendere: la sovrascrittura.

## 2. Logica epistemica

[SEP] Dynamic Epistemic Logic (letto): https://plato.stanford.edu/entries/dynamic-epistemic/ · [SEP] Justification Logic (letto): https://plato.stanford.edu/entries/logic-justification/

- **Conoscenza (S5) e credenza (KD45).** La conoscenza è fattiva, la credenza no. La «visione» di oggi legge la verità ed è del primo tipo. La memoria è del secondo: può essere vecchia o falsa. Sono due tipi logici diversi.
- **Annuncio pubblico.** Elimina i mondi in cui la frase è falsa e crea conoscenza comune. Quello **privato** richiede modelli di evento: gli altri «credono a torto che nulla sia cambiato». Le frasi di Moore («p, e tu non lo sai») diventano false appena dette: un'osservazione su ciò che un altro sa invecchia nell'atto stesso, quindi serve sempre la data.
- **Conoscenza distribuita.** È l'unione di ciò che sa un gruppo: un'interrogazione sul registro, a costo zero.
- **Conoscenza comune.** La regola del garante **non** la richiede: basta un testimone. Analogia debole, da non forzare.
- **Logica della giustificazione.** `t:F` = «F per la ragione t». Le ragioni si compongono (applicazione, somma, `!t` = prova sulla prova) e la fattività è facoltativa. È la forma del «perché»: «me l'ha detto B, che l'aveva analizzato» è un termine composto, cioè **una catena di record**.
- **Dove si rompe.** I modelli di Kripke enumerano mondi e presuppongono onniscienza logica. Non serve dedurre, serve registrare. Si prendono le distinzioni, non il calcolo.

## 3. Revisione delle credenze

[SEP] Logic of Belief Revision (letto): https://plato.stanford.edu/entries/logic-belief-revision/ · Doyle 1979, de Kleer 1986 [P] (solo estremi bibliografici, tramite [S]).

- **AGM.** Espansione, contrazione, revisione su un insieme chiuso per conseguenza. Non ricorda le giustificazioni, e nella revisione il dato nuovo vince sempre (postulato di *Success*, che la DEL stessa abbandona). Le *belief base* si adattano meglio: i derivati cadono quando cade il sostegno.
- **JTMS.** Nodo più giustificazioni (lista IN, lista OUT); il nodo vale finché una giustificazione regge.
- **ATMS.** Ogni nodo ha un'etichetta: gli insiemi minimi di *assunzioni* sotto cui vale.
- **Da prendere.** Il puntatore record → record di sostegno permette di chiedere «chi crede questo per colpa di X?». Analogia mia: fatto futuro ipotetico = assunzione dell'ATMS; l'osservazione di un altro PG la promuove a premessa.
- **Volutamente diverso.** Un TMS **ritratta da solo** quando cade la giustificazione. Qui no: il personaggio non sa che la fonte sbagliava. La dipendenza serve al Master come vista, non come automatismo. Nessuna contrazione: il registro cresce soltanto e la «credenza attuale» è una vista derivata.

## 4. Provenienza, voci, tempo

- **W3C PROV-DM** [P] (letto): https://www.w3.org/TR/prov-dm/ — Entità, Attività, Agente; `wasDerivedFrom` con i sottotipi citazione, revisione e fonte primaria; `wasAttributedTo`; `wasInvalidatedBy`. Sulla verità non dice nulla. Si prende il vocabolario: osservazione = entità; «dire» = attività che usa un record e ne genera un altro; l'invalidazione è un fatto nuovo, non una cancellazione. Il grafo generale è troppo.
- **Why/where provenance** (Buneman, Khanna, Tan, ICDT 2001) [P] (solo abstract): https://repository.upenn.edu/cis_papers/210 — *where* = da quale cella viene il valore (dato e campo); *why* = quali righe ne giustificano l'esistenza (il motivo di visione).
- **Voci** (Daley–Kendall 1964/65: ignoranti, diffusori, soffocatori; circa il 20% non la sente mai) [S]: https://en.wikipedia.org/wiki/Rumor_spread_in_social_network — modelli di popolazione, senza contenuto né identità. Possono servire per stimare una voce fra masse di PNG, non per i record dei PG. Demers 1987 (gossip): **non verificato**.
- **Telefono senza fili.** L'unico modello operativo trovato è la mutazione di Talk of the Town, che è casuale. L'equivalente deterministico sarebbe il grado che scende a ogni passaggio: **è una regola di gioco, da chiedere all'autore**.
- **Bitemporale** (SQL:2011: tempo di validità e tempo di sistema) [S]: https://wiki.postgresql.org/wiki/SQL2011Temporal — qui gli assi sono **tre**: quando il fatto vale nel gioco, quando l'osservatore lo vede (il suo presente), quando la riga è scritta (tempo reale, verifica). «Che cosa sapeva X al giorno 300» usa il secondo. «Nessuno riscrive in silenzio» usa il terzo: le correzioni sono righe nuove.

## 5. IA dei giochi

- **F.E.A.R.** — Orkin, AIIDE 2005 [P] (letto): https://www.cs.uky.edu/~sgware/reading/papers/orkin2005agent.pdf — `WorkingMemoryFact`: 16 attributi, **ciascuno con una confidenza 0–1**, più il tempo di aggiornamento. Confidenza per attributo ≈ grado per campo. Però è una cache volatile: si sovrascrive, non ha provenienza, e Orkin segnala che non è chiaro chi la ripulisce.
- **Ultima posizione nota** (giochi stealth): credenza = valore + istante, diversa dal vero. È la forma minima di credenza vecchia. (a memoria, nessuna fonte primaria.)
- **Dwarf Fortress** — diario di sviluppo 2016 [P] (letto): https://www.bay12games.com/dwarves/dev_2016.html — i rapporti dei testimoni diventano voci (20/10); **sei livelli** di conoscenza del luogo di un artefatto, che sbiadisce in settimane o anni (19/11); chi vede metà di una sequenza la fraintende. Via e-mail citata in Ryan et al.: niente memoria fallibile, perché al giocatore «sembrerebbe un bug». **Avvertimento utile**: una credenza vecchia va mostrata come tale («visto il giorno 280»).
- **The Sims**: nulla di primario trovato.

## 6. Controllo degli accessi

Zanzibar (USENIX ATC 2019), tramite copia annotata [S]: https://authzed.com/zanzibar — Bell–LaPadula e capability: **a memoria**.

- **Corrispondenze.** RBAC ≈ «farne parte». ABAC ≈ «percepire» (calcolo su attributi: lettura contro furtività). ReBAC/Zanzibar ≈ tuple `oggetto#relazione@utente`. Capability ≈ «detto da un altro»: un gettone che si passa, e chi delega può solo **attenuare**, come il grado che scende. Bell–LaPadula ≈ reticolo dei gradi; declassificazione ≈ il Master rivela.
- **Zookie di Zanzibar.** Il controllo si fa su un'istantanea «almeno recente quanto» il contenuto, per non applicare permessi vecchi a contenuti nuovi (*new enemy*). È lo stesso problema dei presenti asincroni.
- **Dove si rompe.** Un controllo di accesso risponde a «puoi leggere *ora*» e si revoca. Il sapere non si revoca: la visione può scendere, la memoria resta. È la ragione per cui servono due strati.

## Tabella

| Fonte | Record implicato | Da prendere | Dove si rompe |
|---|---|---|---|
| Talk of the Town | facet (valore, predecessore, prove, forza, accuratezza) + prova (tipo, fonte, luogo, tempo, forza) | credenza ≠ prova; catena; fonte; bugia nota al sistema | mutazione e oblio riscrivono in silenzio; forza reale; un solo tempo |
| Versu | `agente.beliefs.x!v`, senza storia | condizionare a «crede» | verità unica, sovrascrive |
| S5/KD45, DEL | mondi e accessibilità | visione = sapere, memoria = credere; privato ≠ pubblico; data obbligatoria | troppo pesante, onniscienza logica |
| Logica della giustificazione | `t:F`, con t composto | il «perché» come catena | il calcolo non serve |
| AGM | insieme chiuso | vocabolario | niente giustificazioni; il nuovo vince sempre |
| JTMS/ATMS | nodo + giustificazioni / etichetta di assunzioni | dipendenze interrogabili; ipotesi → premessa | la ritrattazione automatica è vietata |
| PROV, why/where | entità, attività, agente, derivazione | vocabolario della provenienza | muto sulla verità |
| Bitemporale | validità + sistema | tre assi; correzione = riga nuova | due assi non bastano |
| F.E.A.R., Dwarf Fortress | fatto con confidenza per attributo; scala a sei livelli | grado per campo; mostrare l'età | cache volatile; solo PNG |
| RBAC/ABAC/ReBAC/capability/BLP | tupla o gettone | tipi di «perché»; attenuazione; istantanea | il sapere non si revoca |

**Sintesi (ipotesi, non decisione).** Il record che esce dall'incrocio: osservatore, dato e campo, grado, valore mostrato, tempo di gioco dell'osservatore, tipo di motivo, record da cui deriva (catena), chi l'ha detto, istante reale di scrittura e autore dell'atto. Mai aggiornato: solo righe nuove. Vero/falso e «superato» sono calcolati, non salvati.

# Studio — i preset dei PNG sul modello a entità, e le abilità di contesto (08/12)

Richiesta dell'autore (08/12): «Il sistema di preset è stato pensato pre migrazione, andrebbe ripensato ora con un
entity model al fine di rendere anche generabile delle skill di contesto…». Vincolo già dato (D510, memoria del
progetto): viaggio, luna e distanze sono **contratti futuri della mappa**, non vincolanti e aperti a incapsulamenti
futuri.

Stato: studio, **nessun codice** (D514). Riferimenti: D6 (dati iniziali, creazione al volo), D20 (rami di una skill),
D59 (i dati dei PG si azzerano all'hosting), D82/D112 (ogni variazione è una fonte che concede), D119 (descrivere, non
enumerare), D264 (fonti fuori dal catalogo), D289 (l'identità dei regni dal database), D400 (le abilità della specie),
D410–D415 e D462 (regole e tabelle di nomi come dati), D496 (`png/in-blocco`), D508 (PNG da esemplare), D510
(contesti, attività, strade). Le domande per l'autore sono in §7.

---

## 1. Lo stato attuale

### 1.1 Che cosa sono i preset

Gli **stampi** dei PNG (non i PNG): file YAML scritti a mano dal Master in `backend/png/`, letti dal motore in
`backend/app/png/`. Un PNG si compone a **strati**: ruolo → età → razza → luogo → ritocchi. Ogni strato dice fasce
(livello, anni), scale chiuse (corporatura, addestramento, profilo STR/DEX/VIT/INT alta-media-bassa, ricchezza),
**rose** di spunti narrativi da cui si pesca (vuole, teme, difetto, forestieri, prezzo, vita, tratti, intercalare),
elenchi (dove, sa, dicerie, può dare, motivi per dire no, malizia, segni, limiti, usanze), testi e un `mestiere`.
Accanto a ogni valore c'è il commento FONTE o PROPOSTA, e il motore lo porta fino all'interfaccia («da», «dove»,
«nota»).

| File / cartella | Contenuto | Che cosa è oggi nel modello a entità |
|---|---|---|
| `png/regole.yaml` | modello dei numeri, rarità dei PNG, corporatura→taglia, addestramento (fattore di danno, numero di abilità), moltiplicatori del profilo, longevità, primo contatto, affinità, conta, difetti/motivi/malizia di Taratura, ricchezza, valute, ranghi di mestiere, promozione | **niente**: numeri di regola fuori dalle regole del catalogo (D410) |
| `png/preset/ruoli/*.yaml` (6) | cittadino, fabbro, contadino, guardia, mercante ambulante, viaggiatore; `eredita`, `varianti_razza` | niente: il ruolo resta testo (`npcs.role`, scelta 905) |
| `png/preset/eta/*.yaml` (4) | bambino, ragazzo, adulto, anziano | niente |
| `png/preset/razze/*.yaml` (7) | dove vive, longevità, numeri, nomi, «tacciono» | la razza c'è nel catalogo, ma il file si lega **per nome** (`razze.per_preset`, che crea un abbozzo se non la trova) |
| `png/preset/luoghi/insediamenti.yaml` | villaggio, città, metropoli | il tipo di possedimento c'è (`tipo_possedimento`), il file non lo conosce |
| `png/preset/luoghi/regni.yaml` | conta, fasce, nomi per regno | per `regno.chiave` (D289): una chiave stabile, non un id |
| `png/preset/luoghi/zone.yaml` | canone locale (Alba Chiara) | il possedimento c'è, la zona è un testo (`npcs.place`) |
| `png/prove.yaml` | i PNG del canone che i preset devono saper produrre | prove del motore |

### 1.2 Chi li usa

- **Motore**: `app/png/dati.py` (lettura con riga e commento, cache sulla data dei file), `componi.py` (gli strati e
  chi vince), `genera.py` (nuovo, comparse, combattimento, promozione, aggiornamento, riga di zona, confronto),
  `controlla.py` (errori, avvisi, prove), `archivio.py` (salva la scheda in `npcs`), riga di comando `python -m app.png`.
- **Rotte**: `/api/png/catalogo`, `componi`, `confronta/{ruolo}`, `nuovo`, `comparse`, `controlla`, `schede/…`
  (promuovi, aggiorna, combattimento, riga) e **`POST /api/png/in-blocco`** (D496, `routers/crea_in_blocco.py`): i
  PNG di un paragrafo raccontato, con `ruolo`, `eta`, `razza`, `regno`, `insediamento`, `zona` **come chiavi di file**.
  `GET /api/png/in-blocco/vocabolario` le elenca.
- **Interfaccia**: Mondo › PNG (`frontend/src/pages/Png.tsx`: Nuovo con «Strati del preset», Comparse, In blocco,
  Archivio, **Preset** in sola lettura — «si ritoccano con un editor», Controlla), il wizard PNG della Forgia
  (`frontend/src/forge/wizardsWorld.tsx`), la nota «Nato dai preset» nella scheda del Master (`pages/Master.tsx`).
- **Regni**: `regni.per_generatore` passa l'identità dal database al generatore (D289).

### 1.3 Che cosa è ancora per nome invece che per id

1. **Il ruolo**: chiave di file; nella scheda `npcs.role` è testo, e un ruolo che non c'è («carraio», D496) esce come
   cittadino.
2. **La razza**: la chiave del file (`elementale_minore`) diventa razza con `razze.per_preset` cercando il nome; se
   non c'è **nasce un abbozzo** dal nome di un file. `regni.yaml` scrive i popoli con la stessa chiave.
3. **Il luogo**: `regno` per chiave, `insediamento` per parola chiusa (`villaggio|citta|metropoli`), `zona` per slug;
   `npcs.place` e `scheda.provenienza.luogo` sono testo («valeria/villaggio»). Il possedimento per id c'è già
   (`npcs.possedimento_id`, D496; `si_trova_id`, D508) ma il generatore non lo usa per comporre.
4. **Il mestiere**: `{nome: Forgia, grado: [VI, IX]}` è un testo. «Forgia» non è un'abilità né una statistica del
   catalogo (nel seme c'è solo il dominio «Forgia» di Ferrum): il fabbro generato **non sa forgiare** per il motore.
5. **Le abilità di combattimento**: `addestramento.veterano.abilita: [1, 2]` è un numero di abilità senza dire quali.
   Il PNG nato dai preset non ha abilità del catalogo; le ha solo quello nato da un esemplare (D508, dalla specie).
6. **Rarità, taglia, valute**: `rarita_png: Comune`, `corporatura: {robusta: Robusta}`, `valute: {corona: 1}` sono
   nomi (la rarità ha una tabella con `rarita_id`, D464; la moneta è un oggetto del catalogo, D289).
7. **I vocabolari di Taratura** (difetti, motivi per dire no, malizia) e i ranghi di mestiere: elenchi in YAML,
   non tabelle di nomi (D462) né voci.
8. **Le regole numeriche** (primo contatto, affinità, conta, profilo, longevità…): numeri di regola fuori da
   `regole.NUMERI_DEL_GIOCO` (D410), quindi fuori dall'export del catalogo e dall'editor del Master.
9. **Il preset stesso**: non è un'entità. Non ha id, non viaggia nell'export JSON del catalogo, non si scrive
   dall'interfaccia, una scheda non sa da quale preset (per id) è nata.

Le **rose narrative** (vuole, teme, intercalare…) sono testo per natura: non sono entità di gioco, e non c'è niente
da puntare per id. Restano testo anche nel modello nuovo (§2.3).

---

## 2. Il modello proposto a entità

### 2.1 Risultato finale ideale (TRIZ)

Il generatore **non conosce ruoli, età, razze né luoghi**. Conosce un solo pezzo, il **preset**: una voce del
catalogo che compone per id pezzi che esistono già, e che **si applica** a un PNG perché il Master la sceglie o
perché il contesto del PNG la porta. Chi vince fra due preset è un dato (la specificità), non l'ordine fisso di cinque
strati. Il PNG generato riceve le sue abilità, i suoi oggetti e i suoi status **per concessione**, come un PG riceve
quelle di classe e razza (D82, D112): la stessa via, gli stessi editor, le stesse regole di ritiro.

### 2.2 Il preset come voce del catalogo

Un tipo di voce nuovo, **`preset`** (in `_TIPI_VOCE`), con nome, altri nomi, descrizione e stato come ogni voce
(D6: bastano id e nome; un abbozzo è un preset vuoto). Satellite `preset` (una riga per voce):

| Campo | Che cosa | Da dove viene oggi |
|---|---|---|
| `eredita_id` | un altro preset di cui prende tutto (un livello o una catena senza cicli, come le classi) | `eredita: cittadino` |
| `livello` | fascia `[min, max]`, facoltativa; l'intersezione con gli altri preset come oggi | `livello` per insediamento |
| `anni`, `fase` | fascia degli anni apparenti e testo della fase | `eta/*.yaml` |
| `scale` (JSON) | corporatura, addestramento, profilo, ricchezza: valore fisso o `{sposta: ±n}` | strato |
| `rose` (JSON) | le rose e gli elenchi narrativi con le stesse forme di oggi (`solo`, `togli`, `aggiungi`) | strato |
| `testi` (JSON) | descrizione, giornata, voce, compito, note | strato |
| `atteggiamento` (JSON) | spostamenti delle frequenze di primo contatto | strato |
| `fonti` (JSON) | FONTE o PROPOSTA per chiave: il commento di oggi diventa un dato accanto al valore | commenti YAML |

### 2.3 Ciò che il preset compone, per id

Tabella `preset_pezzo`: **che cosa porta il preset a chi ne nasce**. Ogni riga punta a una voce del catalogo
(`oggetto_id`: un'abilità, un oggetto, uno status, un talento, un titolo, una classe) con:

- `grado_min`, `grado_max` (per un'abilità: il generatore pesca il grado nella fascia, come oggi il grado del mestiere);
- `quantita` (per un oggetto: anche una fascia);
- `peso` e `gruppo` (facoltativi): le righe di uno stesso gruppo sono **una tabella di generazione** — se ne pesca
  una, con i pesi («una fra spada, ascia, mazza»); senza gruppo la riga c'è sempre;
- `probabilita` (facoltativa, 0–100): la riga c'è solo con quella probabilità.

Il PNG nato riceve ciò che si pesca **come dotazione** (concessione non vincolata, D80: da lì è sua) e la scheda
ricorda il preset per id. Così «il fabbro sa forgiare» diventa: il preset «Fabbro» ha una riga verso la skill
«Forgia» del catalogo, grado VI–IX. Il veterano con «1–2 abilità» diventa un gruppo di abilità con il numero da
pescare (`gruppo` + `quante`, sul gruppo).

Le **tabelle di generazione** non sono un pezzo nuovo a parte: sono le righe raggruppate di `preset_pezzo` per ciò che
è entità, e le rose (JSON) per ciò che è testo. Gli elenchi comuni a tutti (difetti, motivi per dire no, malizia di
Taratura) diventano **tabelle di nomi** (D462, `tabella_nomi` con la sua chiave), come i profili del bottino.

### 2.4 Dove si applica un preset: l'ambito

Tabella `preset_ambito`: un preset **si applica** a un PNG quando il PNG sta in uno dei suoi ambiti. Ogni riga ha
**esattamente uno** fra (vincolo come `concessione.fonte`, D264):

- `voce_id` — una voce del catalogo: una **razza** (oggi `varianti_razza` e i file delle razze), un **regno** o
  un'organizzazione (oggi `regni.yaml`), un **tipo di possedimento** (oggi `insediamenti.yaml`), un **contesto**
  (un'attività, D510), un **tipo di organizzazione**, una **specie**;
- `possedimento_id` — un possedimento (oggi `zone.yaml`, Alba Chiara);
- domani, una colonna in più per un pezzo della mappa (§4).

Un preset **senza ambito** si sceglie e basta (il ruolo, l'età). Un preset **con ambito** si applica da solo quando il
PNG nasce in quel contesto, e il Master lo vede negli strati e lo può togliere. Chi vince fra due preset che dicono la
stessa cosa: **il più specifico** (più righe d'ambito soddisfatte), poi i ritocchi su tutto, poi l'ordine scelto dal
Master. È la regola di oggi («lo strato più specifico sul più generico»), detta sui dati e non su cinque cassetti.
`varianti_razza` dentro un ruolo diventa un preset con due ambiti (eredita «Fabbro» + razza «Nano»), oppure un preset
figlio con ambito razza: nessun caso nel codice.

`richiede_motivo` (il goblin dentro le mura) resta un campo del preset: con quel preset nella composizione, il PNG
chiede un motivo nei ritocchi.

### 2.5 Che cosa cambia nel PNG

- Tabella `npc_preset (npc_id, preset_id, ordine)`: da quali preset è nato, per id. Sostituisce
  `scheda.provenienza.ruolo/eta/razza` e il testo `npcs.role` come fonte di verità (il testo resta mostrato come
  oggi finché non si contrae).
- La razza si dà **per id** (`razze.assegna`), mai più da `per_preset`.
- Il luogo è `possedimento_id` (D496); `npcs.place` diventa una sola lettura, poi si contrae.
- Abilità, oggetti, status pescati: righe vere (`pg_abilita` con `npc_id`, inventario, istanze di status), come il
  PNG da esemplare di D508.

### 2.6 Le regole dei PNG

I numeri di `regole.yaml` diventano regole del catalogo (`regole.NUMERI_DEL_GIOCO`, chiavi `png_…`), le parole chiuse
diventano riferimenti: `rarita_png` → una `rarita_id`; `corporatura` → le taglie che esistono; la moneta di un regno è
già un oggetto (D289), e il cambio fra valute è dello [studio del denaro](STUDIO_DENARO.md), non del generatore.
`modello_numeri_png` (creatura | personaggio) resta un interruttore: è una regola, non un caso, perché sceglie fra due
formule che sono già dati.

### 2.7 Il motore resta senza schermata

`componi`, `genera`, `controlla` restano funzioni pure (headless core): ricevono i preset come dati (dal database
attraverso la memoria del catalogo, come le regole nel quadro, D410) invece che dai file. La riga di comando e le
prove di `prove.yaml` restano, lette dal database di prova. `in-blocco` accetta **id** (e, per comodità
dell'assistente e domani dell'LLM, nomi risolti in un punto solo come la creazione al volo di D6, mai salvati come
nomi).

---

## 3. Le abilità di contesto come dati

### 3.1 Che cosa sono

Un'abilità che un PNG (o un PG) ha **per il contesto in cui sta**, non per la sua classe: il fabbro di Frostland sa la
tempra nel gelo, la guardia di Alba Chiara conosce i vicoli, chi è della Gilda dei Mercanti sa trattare, chi vive in
miniera vede al buio. Nessuna di queste deve essere un caso nel codice (D112, D119): ognuna è **un'abilità del
catalogo concessa da una fonte**.

### 3.2 Il pezzo che manca: il contesto come fonte

Oggi concedono razza, classe, titolo, talento, status, oggetto, specie, missione, evento
(`concessioni.registra_fonte`). Non concedono **contesto (attività), possedimento, organizzazione e rango**. La
proposta: registrarli come fonti, con la stessa funzione e due callback ciascuno (chi la detiene, chi la ha):

| Fonte | «Avere la fonte» vuol dire | Esempio |
|---|---|---|
| organizzazione (regno, gilda, casato: voce `regno`) | essere membro (`organizzazioni`) | «Trattare» a chi è della Gilda |
| rango | tenere il rango | «Comando» al capitano |
| tipo di possedimento / possedimento | vivere lì (`possedimento_id`) o trovarcisi (`si_trova_id`, D508): lo dice la concessione | «Vista al buio» a chi vive in miniera |
| contesto (attività) | essere in quell'attività adesso (D510) | «Passo lungo» durante il Viaggio |

`vincolata` dice se resta (dotazione: l'ha imparata vivendoci) o dura finché si sta lì (vincolata: vale solo durante il
Viaggio). È la distinzione che c'è già (D80): nessuna regola nuova.

### 3.3 Generabili

«Generabile» si legge in due modi, entrambi coperti:

1. **Generare un PNG con le abilità del suo contesto.** Alla nascita il generatore raccoglie le concessioni delle fonti
   del contesto del PNG (possedimento, tipo di possedimento, regno, organizzazioni dell'in-blocco, contesto) e i pezzi
   dei preset che si applicano, e li **propone** negli strati, con «da» = la fonte, come oggi propone le rose. Il Master
   toglie, cambia il grado, salva.
2. **Generare un'abilità di contesto che non esiste ancora.** Il preset (o la fonte di contesto) può dire «un ramo di
   X» (`deriva_da`, D20: «Forgia: Tempra nel gelo» deriva da «Forgia»). Il generatore propone il ramo come **abbozzo**
   (D6, creazione al volo), con nome e descrizione da completare, e una richiesta di decisione al Master (D13) prima
   che entri nel catalogo. Il testo lo scrive il Master; domani lo propone l'LLM con la stessa richiesta strutturata
   (D496: strumenti strutturati che il subagent usa adesso e un LLM userà domani; nessun LLM nel programma finché
   l'autore non lo dice).

Così una «skill di contesto» è un'abilità come le altre, con una fonte che la concede: un PG che entra nella Gilda la
riceve per la stessa via di un PNG generato dentro la Gilda. Una sola strada per PNG e PG.

---

## 4. Il rapporto con i contratti della mappa (aperto, non vincolante)

- **L'ambito di un preset è un elenco di colonne aperto** (§2.4): oggi razza, regno, tipo di possedimento,
  possedimento, contesto. Quando la mappa avrà i suoi pezzi (una regione, un bioma, un piano: D295, D296,
  [STUDIO_MAPPA.md](STUDIO_MAPPA.md) §3), **saranno una colonna in più** dello stesso vincolo, come «domani un dungeon
  avrà la sua colonna» nelle concessioni (D264). Il piano (`piano`) è già una voce: può essere un ambito subito.
- **Niente dipende dalla geometria.** Un preset non legge coordinate, distanze né confini: legge appartenenze per id
  (questo PNG vive in quel possedimento). Se la mappa un giorno dice «questo possedimento sta nel bioma Tundra», il
  preset della tundra si applica per quella appartenenza, senza che il generatore sappia che cosa è una mappa.
- **Viaggio, luna, distanze** (D510) restano fuori dal generatore: il Viaggio come contesto può concedere abilità
  (§3.2), ma il generatore non usa ore, mezzi né fasi di luna. Una licantropia «a luna piena» è la condizione di
  un'abilità o di un innesco, non un preset.
- **La popolazione per luogo** (R-7 dello [studio delle routine](STUDIO_ROUTINE.md), la simulazione) potrà usare gli
  stessi preset con ambito per sapere chi nasce dove: le comparse di oggi (`genera.comparse`) ne sono la prima forma.

Nessuna di queste è una dipendenza: il modello funziona senza mappa, come i regni (D289).

---

## 5. Il percorso di migrazione dei preset esistenti

**Principio (D59, D6):** i dati dei personaggi si azzerano all'hosting; i cataloghi si costruiscono. I preset sono
**catalogo** (scritti dal Master, validi per ogni campagna): **si costruiscono** dai file di oggi, una volta, nel seme.
Le schede dei PNG già nati **non si convertono**: tengono `provenienza` com'è, come storia.

| Passo | Contenuto | Tempo (sessione) |
|---|---|---|
| P-1 | Il tipo di voce `preset`, le tabelle `preset`, `preset_pezzo`, `preset_ambito`, `npc_preset` (una revisione); `app/preset.py` (il solo che le scrive); `catalogo_json` e `memo`; export/import JSON; `SCHEMA_TABELLE.md` | 50–70 min |
| P-2 | **Costruire** i preset di oggi: uno script una tantum legge i YAML e scrive i preset nel seme (`app/seme/catalogo.json`): ruoli ed età senza ambito, razze con ambito razza **per id** (la razza del seme, non `per_preset`), insediamenti con ambito tipo di possedimento, regni con ambito regno, Alba Chiara con ambito possedimento se c'è nel seme; i commenti FONTE/PROPOSTA nel campo `fonti`. Taratura in tabelle di nomi, `regole.yaml` in regole `png_…`. Il mestiere «Forgia» diventa un `preset_pezzo` **solo se** la skill esiste (§7, domanda 3) | 40–60 min |
| P-3 | Il motore dal database: `dati.catalogo()` costruisce lo stesso `Catalogo` dalle voci (prima un adattatore, così `componi` e `genera` non cambiano); poi la composizione per ambito e specificità al posto dei cinque strati fissi; `prove.yaml` girano sul DB di prova | 70–100 min |
| P-4 | Il PNG nato riceve i pezzi pescati (abilità, oggetti, status come dotazioni), la razza per id, i preset in `npc_preset`; `in-blocco` e il vocabolario per id | 40–60 min |
| P-5 | Le fonti di contesto (organizzazione, rango, possedimento, tipo di possedimento, contesto) registrate in `concessioni`, con `allinea` sui cambi di membro, luogo e attività | 50–80 min |
| P-6 | Interfaccia: Catalogo › Preset (editor della voce, pezzi, ambiti, fonti FONTE/PROPOSTA al passaggio del mouse); Mondo › PNG › Preset diventa il collegamento all'editor; la Forgia invariata nel gesto | 60–90 min |
| P-7 | Il ramo d'abilità proposto come abbozzo con la richiesta di decisione (§3.3, punto 2) | 30–45 min |
| P-8 | Togliere i file YAML e la lettura dai file (o tenerli come formato d'import: domanda 7); `LEGGIMI.md` | 15–20 min |

Ogni passo ha i suoi test; la suite completa gira alla fine di P-3, P-5 e P-8 (circa 4 minuti l'una).

---

## 6. Stima nel tempo della sessione

Nel tempo di una sessione con sviluppo assistito da agenti, non in giorni-persona (D386: «1,5 g» stimati, fatti in
meno di un'ora):

- **Il nucleo (P-1 … P-4)**: i preset come voci, costruiti dai file, il motore che li legge, il PNG che riceve i pezzi
  per id: **circa 3,5–5 ore** di sessione.
- **Le abilità di contesto (P-5, P-7)**: **circa 1,5–2 ore**.
- **Interfaccia e pulizia (P-6, P-8)**: **circa 1,5–2 ore**.

**In tutto 6,5–9 ore di sessione**, divisibili in tre blocchi indipendenti nell'ordine detto. Il rischio maggiore è
P-3: il comportamento di `componi` (intersezioni, «la più bassa se vuota», ritocchi che vincono) va tenuto identico
sulle prove di oggi prima di cambiare la composizione.

---

## 7. Domande per l'autore

Ognuna con la mia raccomandazione. Le regole del gioco non le decido io; le scelte di modello sono rischiose perché
toccano lo schema o la strada unica delle concessioni.

### 7.1 Regole del gioco

1. **Le abilità di contesto restano o durano finché si sta lì?** Chi lascia la Gilda perde «Trattare»? Chi lascia la
   miniera perde «Vista al buio»?
   *Raccomandazione:* lo dice ogni concessione (`vincolata` sì/no, D80), non una regola generale (D119). Di partenza
   **dotazione** per luogo e organizzazione (l'hai imparata), **vincolata** per attività e rango (vale mentre lo fai,
   mentre lo tieni).
2. **Le abilità di contesto valgono anche per i PG**, con la stessa via (entri nella Gilda, ricevi «Trattare»)?
   *Raccomandazione:* sì: una strada sola per PG e PNG (D112). Se no, la concessione andrebbe filtrata per tipo di
   portatore, che sarebbe un'eccezione.
3. **Il mestiere è un'abilità?** «Forgia» oggi è un testo con un grado (VI–IX), descritto come «statistica
   artigianale (Progressione §1)». È una **skill** del catalogo (con il grado), una **statistica** aperta, o resta
   testo?
   *Raccomandazione:* una skill della categoria «Craft» (D60), perché il grado I–X è quello delle skill e così il
   fabbro lo usa nel gesto. Non creo la skill né i gradi senza la tua risposta: sono numeri di regola.
4. **Le abilità di combattimento del veterano** (`abilita: [1, 2]`): quali abilità può ricevere un PNG addestrato o
   veterano, e da dove si pescano (un gruppo del preset, le abilità della sua classe se ne ha una)?
   *Raccomandazione:* un gruppo del preset «Veterano» con le abilità scelte da te; finché è vuoto il PNG non ne riceve,
   come oggi.
5. **I numeri di `regole.yaml` segnati PROPOSTA** (fattori di danno dell'addestramento, moltiplicatori del profilo,
   longevità, tetto dell'atteggiamento, ricchezza): li confermi come regole del catalogo con quei valori di partenza?
   *Raccomandazione:* sì, come valori di partenza modificabili dal Master (D410); nessun numero nuovo.

### 7.2 Scelte di modello rischiose

6. **Un pezzo solo, «preset», o più tipi** (ruolo, età, luogo)?
   *Raccomandazione:* **un tipo solo** con l'ambito (§2.4): ruolo ed età sono preset senza ambito, luogo e razza sono
   preset con ambito. Più tipi riporterebbero i cinque cassetti di oggi, cioè i casi.
7. **I file YAML dopo la migrazione**: si tolgono, o restano come formato d'import scritto a mano con i commenti
   FONTE/PROPOSTA?
   *Raccomandazione:* si tolgono; l'import/export JSON del catalogo è il formato (con `fonti` accanto ai valori). Il
   piacere di scriverli in un editor lo dà l'editor del catalogo con le note al passaggio del mouse.
8. **Contesto, possedimento, organizzazione e rango come fonti di concessioni** (§3.2): è il pezzo che manca (D119), e
   tocca `allinea` (il solo punto che crea e toglie le abilità concesse) su eventi nuovi: entrare e uscire da
   un'organizzazione, cambiare luogo, cominciare un'attività. Va bene questo pezzo?
   *Raccomandazione:* sì, in quest'ordine: organizzazione e rango (eventi che ci sono già), possedimento, contesto
   (l'attività cambia spesso: le vincolate devono essere calcolate in lettura, come lo status di D81, senza righe).
9. **Le abilità di contesto che non esistono ancora** (§3.3, punto 2): il generatore propone un ramo come abbozzo con
   una richiesta di decisione, o propone solo abilità che esistono?
   *Raccomandazione:* propone il ramo come abbozzo **solo su richiesta del Master** («Proponi un ramo»), mai da solo:
   il catalogo non si riempie di abbozzi a ogni PNG generato.
10. **I PNG già nati dai preset** (archivio di oggi): si convertono (preset per id, razza per id), o restano come sono
    perché all'hosting si azzerano con i PG?
    *Raccomandazione:* restano come sono (D59); sono dati di campagna. Conferma che anche l'archivio dei PNG si azzera
    all'hosting, come i PG.
11. **Le rose narrative** (vuole, teme, intercalare…): restano testo nel preset (JSON), o diventano tabelle di nomi
    condivise fra preset?
    *Raccomandazione:* testo nel preset: sono di quel preset, e l'ereditarietà (`solo`, `togli`, `aggiungi`) c'è già.
    Solo gli elenchi di Taratura, comuni a tutti, diventano tabelle di nomi.
12. **Lo stile dei nomi** (per razza o per regno, oggi nei file): un campo del preset (con il suo ambito razza o
    regno), o una tabella di nomi per razza?
    *Raccomandazione:* un campo `nomi` del preset: il preset della razza o del regno lo porta, e chi vince lo dice la
    specificità come per il resto.

## 8. Le risposte dell'8 dicembre

### Regole del gioco
1. **Durata delle abilità di contesto.** Lo dice la fonte, cioè ogni concessione. Di partenza restano quelle di luogo e
   di organizzazione; durano solo finché si sta lì quelle di attività e di rango.
2. **Anche i PG.** Sì: PG e PNG ricevono le abilità di contesto per una strada sola.
3. **Il mestiere.** Diventa una skill della categoria «Craft», con il suo grado.
4. **Il veterano.** Le sue abilità si pescano da un gruppo del preset «Veterano» scelto dall'autore. Finché il gruppo è
   vuoto il PNG non ne riceve.
5. **I numeri PROPOSTA.** Diventano regole del catalogo con i valori di oggi, modificabili dal Master. Nessun numero nuovo.

### Modello
6. **Un tipo o più tipi: l'autore ha chiesto che cosa propone il TRIZ.**
   - **Il precedente** è D119 («descrivi, non enumerare») con D112: la varietà sta nei dati, non nei tipi del codice.
   - **Il risultato ideale** è che esistano preset di ruolo, di età e di luogo senza che il sistema li distingua.
   - **La contraddizione** è che si vogliono preset specifici, ma un modello solo. Si risolve separando per condizione:
     l'**ambito** dice dove il preset vale, e un'etichetta facoltativa «aspetto» (ruolo, età, luogo…) è un dato del
     catalogo, non un tipo.
   - **Lo scelgo perché è il più facile da annullare:** se un giorno servissero tipi separati, l'etichetta li separa
     senza una migrazione.
   - **Esito: un tipo solo, con ambito ed etichetta.** Da confermare.
7. **I file YAML.** Si tolgono dopo la migrazione. Il formato di scambio diventa l'import/export JSON del catalogo.
8. **Le fonti delle concessioni: l'autore ha detto «applica il TRIZ».**
   - **Il precedente** è che razza e classe concedono già abilità attraverso `allinea`, e D112/D113: ogni variazione è
     concessa da una fonte.
   - **Il risultato ideale** è che qualunque entità possa concedere, senza codice per ogni nuovo tipo di fonte.
   - **La forma:** la concessione indica la sua fonte come entità generica (tipo + id), e `allinea` la tratta in un
     modo solo.
   - **L'ordine,** scelto perché è il più facile da annullare:
     1. organizzazione e rango;
     2. possedimento;
     3. contesto, calcolato in lettura.
   - **Esito: una fonte generica, accesa a passi.** Da confermare.
9. **Gli abbozzi delle abilità che mancano.** Il generatore li propone solo su richiesta del Master («Proponi un ramo»).
   In più serve un **contratto per un LLM**, con la stessa forma di `POST /api/png/in-blocco` (D496): una richiesta
   strutturata, con la prova e il vocabolario, con cui un assistente o un LLM futuro propone il ramo e il Master lo
   accetta. Si costruisce il contratto, non l'LLM: l'LLM arriva solo quando l'autore lo dice.
10. **L'archivio dei PNG.** Si azzera all'hosting come i PG (D59). I PNG nati dai preset di oggi non si convertono.
11. **Le rose narrative.** Niente testo libero. L'autore: «se una cosa non è raggiungibile non la voglio». Tratti,
    aspetto, motivazioni ed elenchi di Taratura diventano voci del catalogo, condivise e raggiungibili per id: il preset
    le pesca per id, e il PNG nato le tiene per id.
12. **Lo stile dei nomi.** È un campo `nomi` del preset. Fra due preset vince il più specifico.

**Che cosa cambia nella stima.** Le risposte 8, 9 e 11 aggiungono la fonte generica, il contratto per l'LLM e le rose
come voci del catalogo, cioè circa 2–3 ore. La stima diventa di 8,5–12 ore di sessione.

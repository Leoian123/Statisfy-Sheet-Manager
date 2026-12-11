# Correzioni dopo l'audit «entità, non stringhe» dei passi 7a–7d

L'audit ha riletto ciò che è stato scritto dai passi 7a, 7b, 7d e dagli editor del catalogo cercando i punti in cui un'entità del gioco era indicata con un nome invece che con un id. Ha trovato dieci cose (A1–A10) e una facoltativa (B). Qui c'è, per ognuna, che cos'era e che cosa è stato fatto.

Le scelte di costruzione sono le righe 500–516 di «Scelte tecniche» in [DECISIONI.md](../DECISIONI.md). Ciò che resta da guardare è in [DA_RIVEDERE.md](DA_RIVEDERE_2026-12-11.md), sezione «Correzioni dopo l'audit». Nessuna domanda nuova sulle regole del gioco.

## In breve

- **La libreria della Forgia non tiene più copie di ciò che è del catalogo.** Una skill, un incantesimo o un miracolo della libreria indicano la loro definizione con un id vero (colonna con foreign key). Nome, effetto, dio, dominio, sfere, categoria, potenza e meccanica si leggono dal catalogo quando la voce si mostra. Se rinomini un dio da Mondo → Catalogo, la libreria mostra subito il nome nuovo.
- **Una revisione nuova, la 0016.** Aggiunge la colonna e tre foreign key a `forge_entries` e toglie le copie dalle voci già salvate. Torna indietro.
- **Il codice di una statistica non si cambia più**, nemmeno per le emergenti.
- **Un solo modulo scrive la libreria** (`app/libreria_forgia.py`) e nessun servizio importa più una rotta.
- Sui dati reali non cambia nulla: la libreria ha una sola voce, un titolo non assegnato.

## Che cosa cambia al tavolo

1. **Libreria della Forgia**: il riepilogo di una skill non finisce più con «assegnata a …». Il PG compare già nella sua etichetta accanto al nome, ed è il nome che ha adesso.
2. **Mondo → Catalogo → Statistiche**: il campo «Codice» di una statistica che esiste è bloccato. Si sceglie quando la crei. Per cambiarlo: archivia la statistica e creane un'altra.
3. **Un miracolo accettato da una richiesta** ha nella libreria lo stesso riepilogo di uno creato dalla Forgia (con la natura e le azioni della meccanica).
4. **Rinominare un dio, un miracolo o un PG, o cambiare le sfere di un incantesimo dal catalogo**, si vede subito anche nella libreria e sulla plancia.
5. Tutto il resto è uguale: stessi wizard, stessi numeri, stessi scontri.

## Le dieci cose trovate

### A1 — La libreria teneva dio, dominio, sfere e categoria per nome, e una copia della meccanica

**Com'era.** Il wizard del Miracolo scriveva nella voce il nome del dio e del dominio; quello dell'Incantesimo il codice delle sfere; quello della Skill il tipo come testo. `abilita.da_forgia` ritrasformava quei nomi in id. La richiesta di miracolo accettata scriveva una voce con il nome del dio, il dominio e una copia della meccanica con i nomi.

**Com'è.**
- I wizard costruiscono la voce con gli id: `dio_id`, `spheres: [{sfera_id, role, traverso}]`, `categoria_id`.
- `abilita.da_forgia` prende solo id. Un codice di sfera o il nome di un dio li rifiuta.
- Una voce che ha la sua definizione non salva: meccanica, effetto, potenza, dio, dominio, categoria, riepilogo. `libreria_forgia.dati` li legge dal catalogo ogni volta che la voce si mostra.
- Il riepilogo si compone in quel momento (`forge.riepilogo`). La colonna `summary` di queste voci resta vuota.
- Le sfere mostrate sono quelle della definizione. Della voce restano l'ordine, il ruolo e l'uso traverso di ciascuna.
- Le voci scritte prima del catalogo delle abilità (senza definizione) restano leggibili. La revisione porta agli id ciò che trova; il resto passa da un solo punto, `libreria_forgia.riferimenti`, quando la voce viene assegnata.

**In più, trovato mentre lo correggevo.** Il wizard del Miracolo scriveva il nome del dio anche fra le etichette della meccanica. Ora il dio di un miracolo è un'etichetta derivata dalla definizione quando lo si usa, per riferimento, com'è per le sfere di un incantesimo. Un'etichetta scritta a mano con il nome di un dio diventa il suo riferimento. La revisione converte quelle già salvate.

**La bozza del wizard non è cambiata**: manda ancora la chiave del dio («luxor») e il codice della sfera («Vis»). Sono chiavi che non cambiano mai, e diventano id appena la bozza entra nel programma. Ciò che si salva sono id.

### A2 — Due modi di cercare un dio per nome

**Com'era.** `abilita.da_forgia` confrontava il nome esatto, senza altri nomi. `rules.god_of` aveva un ramo `name=` che nessuno chiamava più.

**Com'è.** Un solo punto: `dei.per_nome`, che usa la ricerca del catalogo (forma di confronto e altri nomi). Serve solo alle voci scritte prima e alle etichette scritte a mano. `rules.god_of` cerca solo per chiave: il ramo `name=` non c'è più.

### A3 — `abilita_id` dentro il JSON, `assigned_to` e `npc_id` senza foreign key

**Com'era.** L'id della definizione stava dentro `data`. `assigned_to` e `npc_id` erano numeri senza vincolo.

**Com'è.** Revisione 0016:
- `forge_entries.abilita_id`, colonna con foreign key verso `abilita.voce_id`. Nessun `ondelete`: le abilità non si cancellano, si archiviano.
- `assigned_to` → `characters.id` e `npc_id` → `npcs.id`, tutte e due `SET NULL`: se il PG o il PNG viene eliminato la voce resta e perde il collegamento. Prima lo faceva il programma a mano, solo per i PG.
- Un indice su ognuna delle tre colonne.
- Un collegamento che non porta a nessuno viene svuotato e segnalato nel registro della migrazione.

**I dati reali.** Guardati prima, su copie in sola lettura: una sola voce nella libreria (il titolo «Drago Dipendente», non assegnato), nessun collegamento orfano.

**All'indietro.** L'id torna dentro `data`, tornano i nomi del dio e del dominio, i codici delle sfere, l'effetto e la potenza, letti dal catalogo di adesso. Due cose non tornano identiche: il riepilogo si ricompone in forma breve («Luxor · Lv 2 · 75 MP»), e la copia della meccanica nella voce non viene riscritta (il programma di prima la leggeva comunque dal catalogo, per id).

### A4 — Statistica, creatura evocata e risorsa per nome nelle meccaniche

**Non serviva.** Lo ha fatto il passo 7c: `abilita._traduci` porta a riferimento `azione.stat`, `azione.nome` di un'evocazione e `azione.risorsa`. Verificato sul codice e con `abilita.solo_riferimenti`, che i test del 7c usano.

### A5 — Si poteva cambiare il codice di una statistica emergente

**Com'era.** L'editor lasciava cambiare il codice. Ma requisiti e bonus degli oggetti, bonus dei titoli e modificatori delle razze scrivono ancora il codice: cambiarlo li lasciava senza la loro statistica.

**Che cosa scrive ancora il codice, dopo il 7c.** Le meccaniche del catalogo no: indicano la statistica con `voce:<id>`. Lo scrivono ancora: gli oggetti nelle borse e nella libreria (`req`, `stats`), i titoli sulle schede e nella libreria (`bonus`), le razze della libreria (`mods`), le classi (`keyStats`). Oggetti, titoli, razze e classi non sono ancora entità del catalogo.

**Com'è.** `statistiche.modifica` rifiuta un codice diverso da quello che la statistica ha, per tutte. Rimandare lo stesso codice non è un errore. Nell'editor il campo è bloccato dopo la creazione. Sostituisce la parte della scelta 304 che diceva «si cambia il codice di una statistica emergente».

### A6 — `richieste_abilita` scriveva la tabella delle richieste

**Com'era.** Dopo `decisioni.proponi`, il modulo delle richieste sulle abilità scriveva da sé `recipient_id` e `seen_by_recipient`.

**Com'è.** `decisioni.proponi` ha il parametro `destinatario_id`. `richieste_abilita` non scrive più nessun campo di `tickets`.

### A7 — La libreria era scritta dalla rotta, e un servizio importava una rotta

**Com'era.** `forge_entries` era letta e scritta da `routers/forge.py`, `routers/scontri.py`, `routers/ability_use.py`, `routers/characters.py`. `richieste_abilita` importava la rotta della Forgia per scrivere la voce del miracolo accettato.

**Com'è.** `app/libreria_forgia.py` è il solo modulo che legge e scrive `forge_entries`. Le rotte decidono che cosa fare e lo chiedono a lui. `richieste_abilita` chiama `libreria_forgia.crea`. Nessun servizio importa una rotta: lo prova un test.

### A8 — Gli status «conteggio» riconosciuti dal nome

**Com'era.** Convertendo un modello per un miracolo, «Azione extra» e «Reazione extra» si riconoscevano dal nome scritto in minuscolo.

**Com'è.** Si riconoscono dai flag della definizione nel catalogo (`azioni_extra`, `reazioni_extra`). Uno status rinominato, o un altro con lo stesso flag, vale allo stesso modo.

### A9 — Documenti e commenti che dicevano più del vero

- **`StatusIn.tipo_danno`**: l'editor manda già il riferimento. Ora la rotta accetta solo quello (un tipo di sistema o `voce:<id>`) e rifiuta un nome, anche di un tipo che esiste. Il documento dell'editor diceva già così: ora è vero.
- **`richieste_abilita`**: il commento diceva «solo id». Ora dice che cosa è un id, che cosa è testo e che cosa è la chiave di un elenco chiuso delle regole. PASSO7D.md corretto allo stesso modo.
- **`abilita.py` «il solo modulo che legge»**: `richieste_abilita` interrogava `Abilita` e `Dio`. Ora usa `abilita.rami_di` (nuova) e `dei.per_id`. Anche `abilita.py` leggeva `dio` e `sfera` direttamente: ora passa da `dei` e `sfere`.
- **«il solo punto» nella Forgia**: i due commenti sono stati riscritti insieme al codice (A1, A2).

### A10 — Minori

- **`pg_abilita.di()` con `sfere_ids` e `dio_id`**: **non serviva**, lo ha fatto il passo 7c. Verificato: ci sono tutti e due.
- **DecisioneBox e l'etichetta «Aggiunge»**: la schermata decideva se ripetere la meccanica guardando il testo di un'etichetta. Ora il server manda `mech_nelle_righe`.
- **`sfere.crea`**: confrontava i codici in linea. Ora usa `sfere.per_codice`, che confronta nella forma del catalogo.

### B (facoltativa) — L'editor delle meccaniche manda `voce:<id>` per lo status

**Non fatta.** Non era a buon mercato: la meccanica arriva all'editor con i nomi e l'anteprima del wizard la descrive con ciò che l'editor manda. Mandando l'id, l'anteprima scriverebbe «voce:12» al posto del nome finché non si cambia anche il percorso di andata e ritorno. Il nome diventa id in un punto solo (`abilita.mech_da_nomi`), che accetta già tutti e due.

## Che cosa è stato provato

- **Test**: 801 test del server, 105 dell'interfaccia, controllo dei tipi. Dodici test nuovi in `tests/test_audit7.py`.
- **Dati reali**, su copie in sola lettura: il database di oggi (alla 0011) e la copia di prima di ogni revisione arrivano alla 0016, e la verifica dice «Tutto a posto».
- **Prima e dopo sui dati reali**: 14.188 valori letti dalle API, nessuna differenza.
- **Prima e dopo con voci di prova** (una skill, un incantesimo, tre miracoli, uno da una richiesta accettata; trenta abilità di prova usate in scontro): 739.729 valori dello scontro, cambia solo l'etichetta del dio, che da nome è diventata riferimento. Nella libreria cambiano solo le cose volute: gli id al posto delle copie e i due riepiloghi detti sopra.
- **Avanti, indietro, di nuovo avanti**: il programma di prima rilegge le stesse voci (tranne riepilogo breve e copia della meccanica), e il secondo giro in avanti dà un risultato identico al primo.

## Che cosa non è stato provato

- **Nel browser.** Le modifiche all'interfaccia sono tre righe (campo «Codice» bloccato, flag della schermata delle decisioni, testo di aiuto): controllate dal compilatore e non aprendo le pagine.
- **Una libreria reale con incantesimi e miracoli.** Nei dati veri non ce ne sono: la trasformazione è provata sulle voci di prova.

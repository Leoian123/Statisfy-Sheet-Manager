# Scelte tecniche: D391: il backlash dai dati (5110–5121)

[Indice delle scelte](INDICE.md). Testo immutabile: si correggono solo i rimandi rotti (skill /rime).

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


# Scelte tecniche: L'accesso ai regni, la carta del regno e gli avvisi per le combinazioni: D489, D490 (5740–5759)

[Indice delle scelte](INDICE.md). Testo immutabile: si correggono solo i rimandi rotti (skill /rime).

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


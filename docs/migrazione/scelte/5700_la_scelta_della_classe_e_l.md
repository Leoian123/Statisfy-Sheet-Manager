# Scelte tecniche: La scelta della classe e l'anteprima della creazione: D486 (5700–5719)

[Indice delle scelte](INDICE.md). Testo immutabile: si correggono solo i rimandi rotti (skill /rime).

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


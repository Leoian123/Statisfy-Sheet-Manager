# Scelte tecniche: Si entra con un link d'invito: D487 (5720–5739)

[Indice delle scelte](INDICE.md). Testo immutabile: si correggono solo i rimandi rotti (skill /rime).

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


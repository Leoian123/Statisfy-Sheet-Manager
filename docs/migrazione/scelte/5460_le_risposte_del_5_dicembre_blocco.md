# Scelte tecniche: Le risposte del 5 dicembre, blocco 2: D446–D450 (5460–5499)

[Indice delle scelte](INDICE.md). Testo immutabile: si correggono solo i rimandi rotti (skill /rime).

### Le risposte del 5 dicembre, blocco 2: D446–D450 (5460–5499)

5460. **Le parti** (`improvvisati._parti`): `sfere`, `livello`, `rischio`, `colpire`, `azione` (azione e momento),
  `durata`, per ogni gruppo di effetti `effetto:<op>` e `bersaglio:<op>` (gli effetti si raggruppano per l'operazione
  dell'azione; il secondo dello stesso tipo in una fonte è `<op>#1`), `etichette`, `interazioni`, `rider`. Ogni parte ha
  le sue opzioni [{valore, testo}]: `valore` è l'indice della fonte, oppure «tutte» dove la parte si unisce. Una parte
  che nessuna fonte ha non compare (il livello senza fonti conosciute: lo fissa il Master).
5461. **«Tutte»** (l'unione di D402) è il valore di partenza delle sfere, degli effetti dello stesso tipo, delle
  etichette, delle interazioni e delle aggiunte: è il più favorevole. Il bersaglio scelto per un gruppo vale per tutti
  gli effetti del gruppo. Al più `MECH.MAX_EFFECTS` gruppi; interazioni e aggiunte al più 6, etichette 12.
5462. *(→ game design, risposta: D521)* **Il più favorevole** è un ordine scritto nel codice (domanda all'autore): l'azione che costa meno (libera, bonus,
  principale, reazione), colpire «colpisce sempre», la durata più lunga (istantaneo < turni o canalizzato < mantenuto,
  poi i turni), il bersaglio più ampio (forma singolo < catena < casuale < area < tutti, poi quanti, il raggio, la
  portata). Livello e rischio: il più alto.
5463. **Le scelte** (`bozza(…, scelte)`, `POST /api/improvvisati/bozza` con `scelte`): {parte: valore}. Una parte che non
  c'è, o un valore che non è fra le opzioni (anche «tutte» dove non si unisce), è un 422. Le parti non scelte prendono
  il valore di partenza. La risposta dice `sorgenti`, `parti` (con `default` e `scelta`), `scelte` e `fonti_massime`.
5464. Ciò che la definizione non prende dalle parti (costi, ricarica, usi, fusione) non passa, come prima: si rifanno
  dal livello.
5465. **Le fonti massime** (`improvvisati.fonti_massime`): la regola `fusione_fonti_base` (2, revisione 0104), oppure
  il flag `fusione_ampia` (catalogo, su un'abilità): con un numero come valore, quel numero; senza valore, nessun limite
  oltre il tetto tecnico (20, `FONTI_TECNICHE`, la lunghezza della richiesta). Con più abilità vale la più ampia. Il
  valore del flag oggi si scrive solo dall'import JSON (l'editor delle abilità scrive i flag senza valore).
5466. **L'interfaccia** (`ComponiImprovvisato`): dopo «Crea la bozza» una tendina per parte, con il valore di partenza
  segnato; cambiare una parte rifà la bozza dal server (le modifiche scritte a mano sotto si perdono, e lo dice).
5469. I test sono in `backend/tests/test_blocco2_05_12.py`; `test_d401_d405` resta valido (due effetti di danno uniti).
5470. **La richiesta del grimorio** è una richiesta `incantesimo` con `oggetto_istanza_id` (la copia). Le sfere possono
  mancare (le parole sole: `descrizione`); senza la copia ne serve almeno una (`ContenutoIncantesimo._sfere`). Il nome
  è facoltativo: senza, «Incantesimo di <PG>».
5471. **Lo slot è tenuto** mentre si decide: proponendo, la copia deve avere uno slot libero contando le richieste in
  attesa su di lei (`in_attesa_sul_grimorio`); eseguendo, contando solo gli slot scritti. `grimori_di` dà `in_attesa` e
  `liberi` senza gli slot tenuti.
5472. **Eseguendo** (`_controlla_grimorio(…, completa=True)`): servono sfere, livello e una meccanica con un effetto
  (422 «il grimorio chiede la definizione»: si accetta «con modifiche»). Costo e ricarica che il Master non scrive
  vengono dalla regola (`abilita.regole_alla_nascita`, D427), sulla meccanica com'è scritta. Poi l'incantesimo nasce
  (o vale quello che c'è, D1; o la variante, D405), il PG lo conosce al Grado I, 1%, e nasce la riga `slot_grimorio`
  (con l'uso, se viene da un improvvisato). Il risultato dice `grimorio`.
5473. **Consolidare nel grimorio** (`improvvisati.scrivi`) manda la richiesta con la definizione dell'uso e la voce
  della Forgia (origine «grimorio», come la pratica): `POST /api/improvvisati/usi/{id}/consolida` risponde sempre
  `{richiesta}`. Le parole sole: `POST /api/improvvisati/grimorio`.
5474. **La rarità degli oggetti** è una colonna, `oggetto.rarita` (foreign key `rarita.chiave`, come titoli e talenti;
  revisione 0104), scritta dall'editor degli oggetti. Il seme (`semina`, riusata da `classi.assicura_grimorio`) dà al
  «Grimorio Basilare» la rarità `epico`, se non ne ha una: la rarità alta che ho scelto (domanda all'autore). Il
  programma oggi non la legge (valore e danno dalla rarità sono un'altra risposta del 05/12).
5475. **Il Master contestualizza** nella decisione (`DecisioneBox`, `ModuloAbilita` dell'incantesimo): con il grimorio
  sceglie anche le sfere (il contesto dà `grimorio` e `sfere`) e il livello; le parole del giocatore sono una riga del
  contesto.
5479. I test sono in `backend/tests/test_blocco2_05_12.py`, `test_d401_d405` (aggiornato: lo slot passa dalla richiesta)
  e `frontend/tests/d446.test.ts`.
5480. **La proposta** è il campo `proposta` della richiesta `specializzazione`. Il giocatore (per un suo PG) la manda con
  le sole parole: con `abilita_id` o `nuova` è un 422 (l'abilità la sceglie o la crea il Master).
5481. **Una richiesta già aperta** per l'istanza (quella nata da sola al X) riceve la proposta: il contenuto prende
  `proposta`, un messaggio la ripete, e la rotta risponde con quella richiesta. Altrimenti ne nasce una con il giocatore
  come autore.
5482. `opzioni` dice `specializzazione.puo` anche al giocatore (al X, ciclo non chiuso) e `proposta` (ciò che ha già
  scritto). Il contesto mostra «La proposta del giocatore». Accettando con modifiche la proposta resta nel contenuto.
5483. **La scheda** (`AbilitaPersonaggio`): «Proponi la tua specializzazione» su una voce con `chiudi_id` (un percorso
  al X senza specializzazione); `ProponiAbilita` con il tipo «specializzazione».
5484. I test sono in `backend/tests/test_blocco2_05_12.py`; aggiornati `test_passo7d` e `test_d112_b`.
5485. **La lettura** (`app/backlash.py`, `fasce`): per ogni fascia di `regole_di` {chiave, status_id, status (il nome),
  soglia, soglia_regola, effetto, scritto}. `scritto` falso = il flag dello status non ha valore e vale il neutro
  (`rules.FASCIA_SENZA_EFFETTO`).
5486. **La scrittura** (`imposta_fasce`): prima controlla tutte le fasce chieste (con le soglie che non cambiano,
  l'ordine di `rules.BACKLASH_FASCE`, i limiti della regola), poi scrive. L'effetto si completa con quello di adesso
  (si può mandare solo `lancio`) e si salva intero nel flag (`catalogo.imposta_flag`), sempre come numeri e un booleano.
  Le soglie passano da `regole.imposta` con chi le cambia (D419). Una fascia senza status (nessuno status ha il suo
  flag) ha solo la soglia: cambiarne l'effetto è un 422 che lo dice.
5487. **Le rotte** (`app/routers/progresso.py`, accanto a `/api/regole`): `GET` e `PUT /api/backlash/fasce`, solo il
  Master (403). Il corpo è chiuso (`extra="forbid"`), l'effetto un dizionario che controlla il servizio, così i
  messaggi sono in italiano.
5488. **Il frontend**: `FasceBacklashWin` (`components/FasceBacklash.tsx`) nell'area Master sotto «Regole del tavolo»;
  salva solo le fasce cambiate. `lib/fasce.ts` (`sogliaFuoriOrdine`) ripete il controllo dell'ordine per spegnere
  «Salva».
5489. I test sono in `backend/tests/test_blocco2_fasce_racconto.py` e `frontend/tests/d449.test.ts`.
5490. **Le cadute** sono una lista nello stato dello scontro, `cadute` (`engine.segna_caduta`, al più 500): {r, ev
  «a_terra» o «rialzato», chi, da}. La scrivono `check_death` (da = chi colpisce, vuoto se non si sa o se è chi cade:
  il backlash, il Master che porta la vita a 0 con D425), la cura che rialza (D399, da = chi cura) e la resurrezione.
  Nessuna colonna: lo stato è JSON. Il registro del motore è testo che si accorcia e lo storico del combattente lo
  leggono le condizioni: per questo una lista a sé, che legge solo il racconto. Gli scontri giocati prima non l'hanno:
  il racconto non dice le loro cadute.
5491. **Il racconto** (`racconto._cadute`): le cadute degli scontri della sessione che chi legge vede (`_scontri`), con i
  nomi della visione; un id che non è più fra i combattenti è «qualcuno».
5492. **Improvvisati e backlash** (`racconto._usi_magici`): gli usi della sessione (anche negli scontri) che sono
  improvvisati (`uso.e_improvvisato`) o hanno un backlash avvenuto con una fascia (`uso_abilita.backlash`: `avvenuto` e
  `fascia_chiave`). Il nome della fascia è il nome del suo status. Chi legge li vede come i gesti: i suoi PG per intero
  (livello, gravità, tiro); quelli fuori dagli scontri fatti al tavolo mentre un suo PG c'era, di chi non è un PG
  assente; quelli negli scontri che vede. L'abilità altrui passa dalla visione.
5493. **Il diario** (`racconto._diario`, `_sessione_della_data`): una pagina con `ora_gioco` va alla sessione la cui
  finestra (`sessioni.finestra`) la contiene, la più recente se due si sovrappongono; altrimenti (o senza data) alla
  sessione in cui è stata scritta (`session`). La pagina porta `scritta_nella_sessione` se le due sono diverse. Una
  pagina nuova senza data esplicita prende l'ora di adesso (D389), quindi cade di solito nella sessione in corso.
5494. **Il frontend** (`RaccontoSessione.tsx`): tre sezioni nuove (Cadute e rialzi, Incantesimi improvvisati, Backlash)
  e la nota «scritta nella sessione N» sul diario.
5495. I test di D450 sono in `backend/tests/test_blocco2_fasce_racconto.py`.
5499. **La revisione 0104**: la colonna `oggetto.rarita`, il suo seme, la regola `fusione_fonti_base`. Indietro: si perde
  la rarità degli oggetti (il registro dice quanti); la regola resta. `app/seme/catalogo.json` rigenerato.


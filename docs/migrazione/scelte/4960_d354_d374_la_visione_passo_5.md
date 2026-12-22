# Scelte tecniche: D354, D374: la visione, passo 5 — l'interfaccia del Master (4960–4969)

[Indice delle scelte](INDICE.md). Testo immutabile: si correggono solo i rimandi rotti (skill /rime).

### D354, D374: la visione, passo 5 — l'interfaccia del Master (4960–4969)

4960. **Le scelte con i nomi**: `GET /api/visione/scelte` dà gli osservatori (PG, PNG, organizzazioni non archiviate) e i dati (PG, PNG, esemplari, legami, segreti, missioni, obiettivi, finali, relazioni) con un nome leggibile; `GET /api/visione` accetta `?dato_tipo=&dato_id=` (le righe su un dato, per la finestra «Rivela a…»). I nomi dei nodi dei legami vengono dalla mappa (`_nodo`).
4961. **«Guarda come» dello scontro**: `GET /api/scontri/attivo?guarda_pg=` (solo il Master; il giocatore lo ignora) calcola la vista di quel PG (`vista_scontro`, con i suoi combattenti interi se è nello scontro) e riduce stato, registro e passi come per il giocatore; `master` resta vero e i comandi restano del Master. La risposta dice `guarda_come` (`{id, nome}`).
4962. **«Guarda come» del gesto**: `GET /api/gesto/entita?come=` per il Master riduce i bersagli come li vede quel PG (interi i PG del suo giocatore); chi agisce resta chiunque. Il pannello delle abilità di un PG (`GET /api/characters/{id}/abilita`) passa quel PG come `come` solo per il giocatore: il Master lì vede tutto.
4963. **Nel browser** il PG scelto sta in `sessionStorage` (`lib/guardaCome.ts`, `useGuardaCome`): resta ricaricando, nella stessa scheda. Legami, missioni e regni usano le rotte del passo 4 (`?pg_id=`, la mappa di un PG); con un PG scelto missioni e regni mostrano la vista del giocatore al posto dell'editor. Il vecchio «Guarda come» dei legami è il selettore unico.
4964. **I test** sono in `backend/tests/test_visione_master.py`.


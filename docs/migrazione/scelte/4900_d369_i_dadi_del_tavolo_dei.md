# Scelte tecniche: D369: i dadi del tavolo dei giocatori (4900–4909)

[Indice delle scelte](INDICE.md). Testo immutabile: si correggono solo i rimandi rotti (skill /rime).

### D369: i dadi del tavolo dei giocatori (4900–4909)

4900. **Una regola sì/no** è una regola di `app/regole.py` con `si_no: True`: vale solo 1 (sì) o 0 (no), `imposta` rifiuta il resto; `tutte` porta `si_no`. Non è un caso per nome: la finestra «Regole del tavolo» dell'Area Master (`pages/Master.tsx`, `RegoleWin`) mostra ogni regola `si_no` come una casella.
4901. **Revisione 0079** (`0079_regole_si_no.py`, precedente 0078): il vincolo `ck_regola_valore` passa da `valore > 0` a `valore >= 0` (la tabella si ricostruisce, le righe restano). La riga di `dadi_del_tavolo` la scrive `regole.semina` all'avvio. All'indietro le righe a 0 si tolgono. Provata sulla copia dei dati veri (0078 → 0079 → 0078 → 0079), `python -m migrations verifica`: «Tutto a posto».
4902. **Il controllo è in un punto per strada**: `regole.controlla_tiri(db, ruolo, tiri)` solleva `TiriNonAmmessi` (403 da un gestore unico in `main.py`). Lo chiamano `gesto.applica` (quindi gesto, «Usa abilità» e uso degli oggetti) e le rotte azione e reazione dello scontro. La stima non è toccata: non scrive nulla.
4903. **Il segno nel registro lo mette il motore** (`Ctx.a_mano`, `Ctx.segna_a_mano`): un tiro preso da `tiri` invece che dal generatore finisce in `tiri_a_mano` e in una riga «Tiri dati a mano: <nome del tiro> <valore>.» alla fine di `act` e `react`, con il nome della richiesta, mai la chiave. Le risposte portano `tiri_a_mano`.
4904. **Chi può dare i tiri** lo dice il server (`tiri_a_mano: bool` in `GET /api/gesto/entita` e nella risposta dello scontro): il giocatore non legge `/api/regole`. Il frontend nasconde «Tiro io i dadi» (`Gesto.tsx`) e «Dadi del tavolo» (`ActionPanel.tsx`).
4905. **I test** sono in `backend/tests/test_dadi_del_tavolo.py`; `test_d88_d90.py` conta la regola nuova.


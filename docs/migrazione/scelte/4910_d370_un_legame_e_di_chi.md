# Scelte tecniche: D370: un legame è di chi lo prova (4910–4914)

[Indice delle scelte](INDICE.md). Testo immutabile: si correggono solo i rimandi rotti (skill /rime).

### D370: un legame è di chi lo prova (4910–4914)

4910. **Niente «tutti»**: `visibilita` vale `nessuno` o `alcuni` (`routers/legami.py`, `Visibilita`); un `tutti` è un 422. `_vede`: il PG autore, oppure un PG in `visibile_a` di un legame «alcuni». Un legame nasce sempre `nessuno`, anche quello del Master (prima nasceva «tutti», `vis_master`).
4911. **Revisione 0080** (`0080_legami_senza_tutti.py`): i legami «tutti» tornano `nessuno` (sulla copia dei dati veri: 1, Eric → Elena la Saggia); `legami_impostazioni` perde `vis_master` e `vis_giocatori` e `PUT /api/legami/impostazioni` sparisce (405). All'indietro le colonne tornano con i valori di partenza; i legami convertiti restano `nessuno`.
4912. **Frontend**: l'editor del legame offre «Solo l'autore / Nessun giocatore» e «Rivela ad alcuni»; la finestra «Mappa dei legami» non ha più le due tendine.
4913. **I test** sono in `backend/tests/test_legami.py` e `test_legami_gestione.py` (`test_chi_vede_i_legami_nuovi`).


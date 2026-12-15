# Scelte tecniche: Il nucleo non importa il dominio (ramo maintenance, 12/12) (5800–5819)

[Indice delle scelte](INDICE.md). Testo immutabile: si correggono solo i rimandi rotti (skill /rime).

### Il nucleo non importa il dominio (ramo maintenance, 12/12) (5800–5819)

Nessuna regola cambia: è l'ordine degli import di `backend/app`. Lo studio del 12/12 ha contato gli import anche
dentro le funzioni: il ciclo più grande comprendeva 83 moduli, i modelli compresi, perché il nucleo (modelli, quadro,
regole, catalogo, meccaniche) importava il dominio dentro tre funzioni.

5800. **L'adesso del tavolo sta in `app/adesso.py`**: la sessione in corso, l'ora di gioco della campagna, i campi
  `quando` di una riga di registro, `nella`. `app/sessioni.py` e `app/tempo.py` li riesportano con i nomi di sempre;
  `regole._traccia` e `regole.storia` (D419) li leggono da lì invece che da `sessioni`.
5801. **La catena dei genitori sta in `app/catena.py`**: `catena_di`, `genitori`, `altri_genitori` e la scrittura di
  `status_genitore` (`scrivi_altri_genitori`); i controlli di `status.imposta_genitori` restano in `app/status.py`,
  che riesporta i nomi. `catalogo.ha_flag` risale la catena da lì invece di chiedere a `status.flag_di`: stessi flag
  (quelli propri di ogni antenato). Il padrone unico di `status_genitore` nel test di D122 è ora `catena.py`.
5802. **Il cricchetto** (`backend/tests/test_architettura_import.py`): il nucleo (`NUCLEO`, 23 moduli) importa solo
  sé stesso; il ciclo più grande non supera 55 moduli (erano 83); gli import dentro una funzione non superano 392
  (erano 398). Le soglie si abbassano quando un lavoro le migliora, non si alzano per far passare un cambiamento.


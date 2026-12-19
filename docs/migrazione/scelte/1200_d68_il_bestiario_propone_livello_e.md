# Scelte tecniche: D68 — Il Bestiario propone livello e rarità all'incontro (1200–1207)

[Indice delle scelte](INDICE.md). Testo immutabile: si correggono solo i rimandi rotti (skill /rime).

### D68 — Il Bestiario propone livello e rarità all'incontro (1200–1207)

1200. **La riga di un incontro indica la specie per id** (`creatura_id`), accanto al nome. Vale per le tre righe che il Master scrive: lo scontro al volo, le creature aggiunte a uno scontro in corso, le creature di un incontro della Forgia. L'esemplare che nasce è di quella specie; il nome della riga, se è diverso, è il nome dell'esemplare («Capobranco»). Le righe degli incontri stanno nei dati della voce di libreria, che non è una tabella: il vincolo vero resta `creatura_istanza.creatura_id`.
1201. **Un punto solo completa la riga**: `creature.riga_incontro`. Livello e rarità vuoti prendono quelli della specie; se la riga li porta, vince la riga. Lo zero è un livello scritto, non un campo vuoto. La specie non cambia mai da qui.
1202. **Senza id vale il nome**: se il nome (o un altro nome) è già di una specie, la riga propone come se l'avessi scelta. Un nome nuovo non crea nulla quando scrivi la riga: la specie nasce come abbozzo quando la creatura entra in uno scontro, come prima (D6).
1203. **Se la specie non ha livello o rarità** quel campo resta com'era: nello scontro al volo livello 1 e Comune, nella Forgia il livello del gruppo e Comune. Nella Forgia una riga senza livello resta un passo da completare.
1204. **La rarità di una riga si salva come chiave** (`raro`, `non_comune`). Le righe salvate prima, con il nome («Non Comune»), si leggono ancora: ogni calcolo riconosce la rarità con `rules.rarita_chiave`. Dove la rarità di una creatura esce come testo (EXP, materiali del bottino, incontro in corso sulla plancia) esce il nome.
1205. **L'esemplare non salva la rarità**: lo schema non ha la colonna. La rarità scelta nella riga decide Vita e Danno con cui l'esemplare nasce, e quelli restano suoi.
1206. **Nelle schermate la specie si sceglie scrivendo il nome**: il campo propone le specie del Bestiario (archiviate escluse). Scelta la specie, livello e rarità si scrivono nella riga; cambiarli dopo non li fa tornare indietro finché la specie è la stessa. Cambiare il nome in uno che non è di nessuna specie scioglie il legame.
1207. **Nessuna revisione del database.** Chi avvia gli scontri riceve il Bestiario in `GET /api/scontri/candidati` (`bestiario`, `rarita`) e la Forgia in `GET /api/forge/meta` (`bestiario`; `rarities[].chiave`).


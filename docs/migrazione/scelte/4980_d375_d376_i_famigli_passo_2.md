# Scelte tecniche: D375, D376: i famigli, passo 2 — le stalle (4980–4989)

[Indice delle scelte](INDICE.md). Testo immutabile: si correggono solo i rimandi rotti (skill /rime).

### D375, D376: i famigli, passo 2 — le stalle (4980–4989)

4980. **Revisione 0084**: `creatura_istanza.stalla_id` (FK a `possedimento`, SET NULL: tolto il possedimento, il pet torna al padrone) e la misura del catalogo «Posti per pet» con il flag `posti_pet` (nuovo in `catalogo.FLAGS`, ammesso sulle misure). La misura nasce solo se nessuna misura ha già il flag; su un DB nuovo la semina `famigli.assicura_posti` con la funzione della revisione.
4981. **I posti di una stalla** sono il valore delle misure con il flag `posti_pet` **del possedimento stesso** (`possedimento_misura`, sommate se più d'una), > 0. I modificatori delle misure (`MisuraModificatore`) agiscono sugli aggregati del dominio di un titolare, non su un singolo possedimento: per ora non toccano i posti (precisa D376: «i modificatori delle misure la danno o la alzano» resta da fare quando ci sarà un modificatore per possedimento).
4982. **L'affidato resta legato** (lo status di legame non cambia): non conta nel controllo (`con_padrone`, usato da `lega`, `reclama` e da `legati` della scheda; `affidati` li conta a parte), non compare fra i pet chiamabili dello scontro e chiamarlo dà 409.
4983. **Affidare**: a una stalla qualunque con un posto libero (D376, nessun consenso del titolare); un pet in campo nello scontro in corso no (409: prima si ritira); da una stalla a un'altra si sposta direttamente. **Reclamare**: se i pet con il PG sono meno del controllo; oltre solo il Master (`oltre_il_limite`, il giocatore → 403). Né l'uno né l'altro costano (STUDIO_DENARO, riga 1).
4984. **Chi**: il giocatore per i pet del suo PG (un PG non suo o un pet non suo: 404), il Master per tutti. `GET /api/famigli/stalle` lo leggono tutti: le stalle con nome e posti (i possedimenti non hanno ancora una visione propria).
4985. **Nella scheda** (tab «Pet»): «Affida»/«Sposta» apre la scelta fra le stalle con posti liberi; l'affidato ha il chip «stalla: …» e «Reclama»; in cima «Nelle stalle N». Il flag `posti_pet` su un'altra misura non ha ancora un editor: lo porta la misura seminata.
4986. **I test** sono in `backend/tests/test_famigli_stalle.py`.


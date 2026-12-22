# Scelte tecniche: Le risposte del 10 dicembre: D521 (5780–5799)

[Indice delle scelte](INDICE.md). Testo immutabile: si correggono solo i rimandi rotti (skill /rime).

### Le risposte del 10 dicembre: D521 (5780–5799)

5780. **La reputazione fa conoscere il regno** (`regni.parte_del_regno`): dopo cittadinanza e partenza, una riga di
  `reputazione` con `pg_id` del PG e `regno_id` del regno, qualunque valore (anche 0: la riga c'è perché il PG ha un
  rapporto con il regno). Risponde a (b) e (c) di 5772; (d) resta com'è; (e) non è un legame di un PG e non cambia.
5781. **Il cambio dei pesi di un ramo** (`pg_abilita.stato_progresso`): `agito(g)` = il livello concesso se è sopra
  ciò che il PG ha da sé, altrimenti `g`, poi il blocco. Il grado ereditato non entra (supera la seconda metà di 5422).
5782. **La riga delle Vesti di Stoffa** (revisione 0130, `BONUS`): si aggiunge alla passiva che c'è se non ha già una
  riga `derivata difesaMag`; se la passiva manca nasce (con la concessione vincolata da indossato).
5783. **La passiva «Simbolo Sacro»**: `potenza`, `aumenta 10`, senza `abilita_id`; concessione vincolata con
  `vale_se = indossato`. Il Simbolo Sacro nasce in mano secondaria (D485).
5784. **«Notte alla locanda»**: attiva, mech v1 `tipo skill` (il tipo di meccanica di un'attiva), un effetto
  `narrativo` su di sé con il testo della notte, azione libera, senza costi, senza tiro per colpire. Il buono:
  `uso_consuma = true`, `uso_vale_se = posseduto`, `valore` vuoto.
5785. **Il buono nel kit**: una concessione di oggetto delle quattro classi di partenza con `quantita 3`, come le altre
  del kit (5531). Una concessione dello stesso oggetto che la classe ha già non si tocca.
5786. **Seme provvisorio: il valore di un oggetto per rarità** (`rarita.valore_oggetto`, D457): 10 corone una Comune,
  × 5 a ogni gradino (50, 250, 1.250, 6.250, 31.250, 156.250, 781.250). La Comune sta sopra i drop comuni del seme
  (Pelle di topo 1, Zanna di cinghiale 5, Pelle di lupo 8); il × 5 sta fra il × 2 delle armi e il × 8 medio delle
  creature. La fonte è la sezione `rarita` di `app/seme/catalogo.json`; la revisione 0130 la scrive dove è vuota.
5787. **Seme provvisorio: le frecce del kit**: 20 (invariato da 5531).
5788. **Seme provvisorio: le frecce del Goblin esploratore**: 1–5 (invariato da 5532).
5789. **Seme provvisorio: il dente del Topo gigante**: 10% (invariato da 5532).
5790. **Seme provvisorio: «Focus divino»**: +10% alla potenza dei miracoli (5783).
5791. **La revisione 0130**: nessuna colonna; il seme (`semina`) è anche quello dei DB nuovi
  (`classi.assicura_risposte_10_12`, l'ultimo passo del seed) e su un DB nuovo senza gli oggetti non scrive voci
  (D467). Indietro: i valori delle rarità uguali a quelli del seme tornano vuoti; voci, righe e concessioni restano.
  `app/seme/catalogo.json` rigenerato (le voci nuove prendono gli id 299–301, le seguenti slittano).
5792. I test sono in `backend/tests/test_risposte_10_12.py` (anche la revisione avanti, indietro e avanti);
  `test_blocco3_oggetti.py` legge ora il valore della rarità dal seme; `test_d88_d90.py` (la foglia sotto un ramo
  matura al suo grado: 10 × 0,5), `test_d489_regno_nascosto.py` (la maschera della reputazione si prova con la riga
  del Master che nega), `test_d80_d82.py` e `conftest.py` (`ABILITA_OGGETTI`, `KIT_COMUNE`) seguono il seme nuovo.


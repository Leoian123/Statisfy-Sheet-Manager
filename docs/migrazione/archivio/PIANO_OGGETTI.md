# Piano degli oggetti

Costruisce D159–D170 (più D161 sul denaro). Le regole sono in [DECISIONI.md](../DECISIONI.md); il quadro del codice di
partenza in [OGGETTI_PREMESSE.md](OGGETTI_PREMESSE.md). Finito il passo, questo piano va in [archivio/](../archivio/).

Principi (guida §3): niente regole per eccezione, descrivere e non enumerare, riferimenti per id. Nessun comportamento
dipende dalla categoria, dal nome o dal tipo di un oggetto. Dove c'è un pezzo che esiste già (concessioni, «Statistiche
che dà», meccanica, ricarica, applicazione di status, più genitori), si usa quello.

## Pacchetti

**A — Fondamenta** (revisione `0049`).
- Catalogo: categorie degli oggetti come albero di voci con più genitori (D159, D160, D169), tassonomia dell'autore come
  seed; definizione dell'oggetto come voce del catalogo con i campi di D163 (slot occupati, requisiti per id, valore
  in corone come contratto, peso, durabilità massima, si impila).
- Istanza: portatore (PG, PNG, creatura), quantità, durabilità attuale, slot in cui è indossata (D163).
- Dare un oggetto del catalogo e spostare un'istanza fra portatori (D168).
- Contrazione: via `characters.inventory`, `item_bonus`, `equip` (i valori a mano), `corone`, `scellini`
  (D161, D59: gli inventari si azzerano). Le monete diventano oggetti (Valori → Monete).

**B — Comportamenti.**
- Indossare e togliere: lo slot lo dichiara l'oggetto; un oggetto che occupa due slot li occupa entrambi, senza un
  caso «due mani» (D163, D6).
- L'oggetto come fonte: concessioni e «Statistiche che dà» con la condizione «indossato» o «posseduto» (D164), con lo
  stesso meccanismo delle altre fonti; una sola istanza per abilità.
- Requisiti calcolati e mostrati, non bloccanti (D10, D30).
- L'uso: meccanica sulla definizione, consumo dichiarato, quantità zero = l'istanza sparisce, cariche (D165, D166);
  l'arma porta il suo attacco con tipo di danno (D127, D165).
- Una fonte concede oggetti (D170): l'equipaggiamento iniziale della classe diventa una concessione.
- La Fede degli oggetti nella potenza (D140) sulla nuova strada.

**C — Schermate.** Inventario e manichino sulle istanze, editor delle categorie e degli oggetti nel catalogo, Forgia
(il wizard Oggetto crea una voce del catalogo), diario che allega per id, scheda PNG.

## Regole di lavoro

- Ogni pacchetto in una copia separata (worktree), commit in locale, mai push, mai il database vero né la porta 8000.
- Test come in [docs/TEST.md](../../TEST.md): `pytest -q -n auto`; numeri calcolati dalla formula, non copiati (guida §5);
  un test per ogni regola di D159–D170 costruita, citato nel file di REGOLE.
- Domande di regola trovate lungo la strada: ipotesi reversibile, annotata in DA_RIVEDERE, niente invenzioni.
- Una decisione è chiusa quando è in DECISIONI, il file di REGOLE è aggiornato e il test passa: alla fine nasce
  `REGOLE/oggetti.md`.

# PNG di STATISFY: preset componibili

I preset sono gli **stampi** dei PNG, non i PNG. Un preset dice entro quali limiti nasce una persona di un certo genere
(fasce, scale, pesi, rose di spunti, pezzi, pochi valori fissi) e non ha nome, storia o numeri calcolati. Le **schede**
nascono dai preset quando servono e vivono nel database (tabella `npcs`, la stessa dell'archivio PNG del Master).
Una **comparsa** è una riga per riempire una piazza: diventa scheda se il forestiero ci torna.

Dal D515 i preset sono **voci del catalogo** (tipo `preset`, tabelle `preset`, `preset_pezzo`, `preset_ambito`) e gli
spunti sono voci di tipo `spunto`: tutto per id, niente file. Si scrivono in **Mondo → Catalogo → Preset**; giocando
non si modificano mai, e cambiarli non riscrive i PNG già nati. I preset di partenza stanno in `app/seme/preset.json`.

Il codice sta qui, in `backend/app/png/` (`dati`, `componi`, `genera`, `controlla`, `archivio`); il motore legge i
preset dal database con l'adattatore `app/preset.per_motore`, e `app/preset.py` è il solo che li scrive. Le formule non
stanno nei preset: Vita e danno vengono da `app/rules.py`, i numeri del generatore sono regole (`png_…`, Mondo → Regole).

## Come si compone un PNG

Strati, in quest'ordine: **ruolo → età → razza → luogo → ritocchi**. Ogni strato è un preset: l'«aspetto» (un'etichetta:
ruolo, età, razza, regno, insediamento, zona…) dice che posto ha, l'**ambito** a che cosa si applica (una razza, un tipo
di possedimento, un'organizzazione, un possedimento, un altro preset; più righe insieme).

- Chi vince: i ritocchi su tutto (il controllo avvisa e obbedisce); la zona e il regno sui preset per ciò che nominano;
  lo strato più specifico sul più generico (dentro un ruolo, la variante di razza vince sul preset della razza).
- Fra due fasce di livello vale l'intersezione; se è vuota vince la più bassa.
- Un preset può ereditare da un altro (`eredita`), un livello solo.

Che cosa può fare uno strato (le schede dell'editor, o «Altro» per ciò che non ha una scheda sua):

| Forma | Effetto |
|---|---|
| `corporatura: robusta` | fissa il valore |
| `addestramento: {sposta: -1}` | sposta di un gradino sulla scala |
| spunti in una rosa | aggiungono voci alla rosa (`solo`: la sostituiscono; `togli`: le tolgono) |
| `atteggiamento: {diffidente: 10}` | sposta le frequenze di primo contatto (nessuna oltre il 50%) |
| `richiede_motivo: testo` | (in una variante) qui non c'è, se non con un motivo |

I **pezzi** (abilità con una fascia di grado, oggetti, status) hanno modo, quantità, peso, probabilità e gruppo: di un
gruppo si pescano tante righe quante il gruppo dice. Ritocchi: righe libere. `livello 61`, `anni 40`, `STR alta`,
`grado VII`, `nome Gilda Fornari` diventano campi; ogni altra riga («ex soldato») è un **motivo** e giustifica un
livello nel terzo alto.

## Dove si lavora

Solo Master:

- **Mondo → Catalogo → Preset**: l'editor (aspetto, eredita, fasce e scale, nomi, spunti, pezzi, ambito, fonti con FONTE
  e PROPOSTA al passaggio, varianti di razza di un ruolo). Il salvataggio passa dal controllo del motore: un errore
  del preset ferma, un avviso arriva come nota.
- **Mondo → PNG**: Nuovo PNG (strati per id, pescata con il seme, campi da riscrivere, ritratto), Comparse, Archivio,
  Preset (rimanda all'editor) e Controlla.
- La **Forgia** usa lo stesso motore e salva una scheda completa.

Le API sono `/api/preset` (l'editor) e `/api/png` (il motore): vedi `docs/API.md`.

## Che cosa controlla «Controlla»

Errori: campo sconosciuto (con il suggerimento), rosa vuota, frequenze che non sommano a 100, valore derivato scritto a
mano (Vita, danno, Mana), fascia oltre il 99 senza FONTE, bambino con un mestiere o un blocco di combattimento, rimando
a un preset o a una voce che non esiste. Un ritocco esplicito riduce gli errori della scheda ad avvisi.

Avvisi: livello nel terzo alto senza motivo, adulto qualunque con il livello sopra gli anni, razza rara nel luogo senza
un perché, due PNG dello stesso luogo con lo stesso difetto e la stessa voce, ritocco che sfonda un limite, ogni
PROPOSTA ancora da confermare.

Poi gira le prove di `prove.yaml` (in questa cartella): i PNG già scritti che i preset devono saper produrre. I test
(`tests/test_png.py`, `tests/test_d515_*.py`) le girano sul database di prova.

## Quando aggiungere un ruolo

Quando una zona lo chiede e differisce dagli altri in almeno due cose fra fascia di livello, che cosa può dare e che
cosa vuole. Un preset si legge in un minuto: rose di quattro-otto voci, almeno una cosa che il forestiero può ottenere
(`puo_dare`) e almeno un motivo tipico per dire di no (`no_tipici`).

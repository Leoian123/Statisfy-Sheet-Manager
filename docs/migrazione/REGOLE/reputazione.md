# Reputazione

Le regole della reputazione così come valgono oggi (revisione 0071: il programma, senza schermate nuove). Fra parentesi la decisione da cui vengono; le scelte tecniche sono 4220–4235 in [DECISIONI.md](../DECISIONI.md).
I test sono in `backend/tests/test_d333_d336.py`.

Fuori da questo file: le organizzazioni e la gilda come appartenenza → [associazioni](associazioni.md); le missioni e le loro ricompense → missioni; la devozione (il dio che il PG serve) → devozione, che con la reputazione verso il dio non si tocca (D147).

## Verso chi

- La reputazione è di un PG **verso un'entità, per id**: un'organizzazione di qualunque tipo (un regno, una gilda, un casato, un party), un PNG, un dio. Il tipo non si scrive: viene dal bersaglio. Una riga per bersaglio (D333). — test: `test_d333_d336.py::test_d333_la_reputazione_e_verso_un_entita_per_id`
- La scheda la porta ancora nella forma di sempre (bersaglio, valore, portata, fascia), ma non la scrive: la reputazione e la gilda non sono più campi della scheda (D333). — test: `test_d333_d336.py::test_d333_la_reputazione_e_verso_un_entita_per_id`

## Scala e fasce

- **Portata e fasce per tipo di bersaglio** sono un pezzo del catalogo (la scala): i PNG ±10, le organizzazioni ±100, i regni ±1000, i dei ±100 con fasce loro. Il valore resta dentro la portata (D334). — test: `test_d333_d336.py::test_d334_scala_e_fasce_per_tipo_di_bersaglio`
- Le fasce hanno un nome (Ostile, Diffidente, Neutrale, Amico, Venerato; per i dei Blasfemo, Inviso, Ignoto, Gradito, Eletto) e ognuna vale dal suo numero in su: **l'etichetta emerge dal valore**, non si scrive. Il Master cambia le fasce e la portata di una scala, o ne crea una per un tipo di organizzazione (D334). — test: `test_d333_d336.py::test_d334_scala_e_fasce_per_tipo_di_bersaglio`

## Da dove cambia

- **La rettifica del Master**, di quanto (delta) o a quale valore, con il motivo; ogni cambio resta nella storia (D335). — test: `test_d333_d336.py::test_d335_rettifica_missione_e_inneschi`
- **La ricompensa di una missione**: un finale o un obiettivo dà o toglie reputazione, verso il committente o verso un'altra entità; alla chiusura cambia per ognuno dei PG che incassano, e il resoconto lo dice (D335). — test: `test_d333_d336.py::test_d335_rettifica_missione_e_inneschi`
- Chiudendo la missione il Master vede, accanto alle consegne, la reputazione cambiata per ogni PG (verso chi, di quanto, il valore nuovo e la fascia) o perché non è cambiata (D335, scelta 4281). — test: `test_d333_d336.py::test_d335_rettifica_missione_e_inneschi`
- **Gli inneschi**: un cambio che torna a un'ora del gioco (una volta o ogni tanto); scattato, il Master lo registra, come gli altri inneschi (D335). Sono gli inneschi unici con l'azione «reputazione» (D358). — test: `test_d333_d336.py::test_d335_rettifica_missione_e_inneschi`

## Chi la vede

- Il giocatore vede del proprio PG la fascia e il numero; non la cambia (D336). — test: `test_d333_d336.py::test_d336_il_giocatore_vede_fascia_e_numero`
- Con la fascia vede la portata della scala e la fascia successiva, nella tab Reputazione della scheda (D336, scelta 4260). — test: `test_d333_d336.py::test_d336_il_giocatore_vede_fascia_e_numero`

## Dalla scheda di prima

- La reputazione scritta sulla scheda (per nome) diventa una riga per id quando il bersaglio si trova; altrimenti resta come annotazione nelle alleanze del profilo, senza perdere nulla. La gilda scritta sulla scheda diventa un'appartenenza se l'organizzazione si trova per nome, altrimenti un'annotazione. Indietro, le righe e le annotazioni tornano sulla scheda (D333, D330). — test: `test_d333_d336.py::test_revisione_0071_converte_la_scheda_e_torna_indietro`
- I gruppi che l'autore ha dichiarato non più validi («Lanterne di Valeria», «Gilda dei Conciatori») non restano annotati: la revisione 0072 li toglie dalle alleanze (D339). — test: `test_d333_d336.py::test_revisione_0071_converte_la_scheda_e_torna_indietro`

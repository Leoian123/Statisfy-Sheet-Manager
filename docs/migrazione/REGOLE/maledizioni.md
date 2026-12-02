# Maledizioni

Le regole delle maledizioni così come valgono oggi (revisione 0073, poi D361–D363). Fra parentesi la decisione da cui vengono; le scelte tecniche sono 4300–4310 e 4600–4603 in [DECISIONI.md](../DECISIONI.md).
I test sono in `backend/tests/test_d340_d343.py` e `backend/tests/test_d361_d366.py` (backend), `frontend/tests/maledizioni.test.ts` e `frontend/tests/famigli.test.ts` (frontend).

Fuori da questo file: come si dà, dura e finisce uno status → [status](status.md) e [tempo e durate](tempo_e_durate.md); le ricompense delle missioni → [missioni](missioni.md).

## Il Maleficium

- Il **Maleficium** è un dominio radice che nessun dio ha: avere un dio è un pezzo che a un dominio può mancare. È un tipo di danno come ogni dominio: il danno magico che non viene da una sfera né da un dominio divino (D340). — test: `test_d340_d343.py::test_d340_il_maleficium_e_un_dominio_senza_dio`
- Il Master crea altri domini senza dio dal catalogo (Mondo → Magia → Domini divini, «+ Dominio»); un dio nuovo non deriva da un dominio senza dio (D340, D157). — test: `test_d340_d343.py::test_d340_il_maleficium_e_un_dominio_senza_dio`
- **Nessuna regola sua**: resistenze e chi lo infligge si danno con i pezzi di sempre (modificatori, abilità, status); una resistenza al Maleficium lo riduce, una a un altro dominio no. Il programma non nomina il Maleficium (D363). — test: `test_d361_d366.py::test_d363_il_maleficium_e_un_dominio_come_gli_altri`

## Che cos'è una maledizione

- Una maledizione è uno **status** del ramo «Maledizione» (polarità cattiva, tipo di danno Maleficium). Le maledizioni nuove si creano nel catalogo degli status, derivate da «Maledizione»; una derivata da un'altra maledizione è ancora una maledizione (D341). — test: `test_d340_d343.py::test_d341_la_scheda_mostra_gli_status_del_ramo`
- Come ogni status può essere nascosta al giocatore, dare modificatori e concedere abilità (D341, D53, D113). La tab Maledizioni della scheda le mostra in righe compatte; la descrizione intera, ciò che fa ai numeri e ciò che concede stanno nel tooltip. — test: `test_d340_d343.py::test_d341_la_scheda_mostra_gli_status_del_ramo`, `maledizioni.test.ts`
- Il giocatore legge e non cambia; le nascoste non le vede (D53). — test: `test_d340_d343.py::test_d341_la_scheda_mostra_gli_status_del_ramo`, `maledizioni.test.ts`
- **PNG ed esemplari** hanno le loro maledizioni, con la stessa vista della tab del PG (dai, visibile o nascosta, ✕ con conferma): il PNG nell'archivio (Mondo → PNG), il pet nel pannello del Master della tab «Pet»; la riga del pet dice quante ne ha, e al giocatore solo le visibili (D362). — test: `test_d361_d366.py::test_d362_le_maledizioni_di_png_ed_esemplari`, `famigli.test.ts`
- Le maledizioni non si scrivono più sulla scheda: chi manda `curses` riceve un 422 che dice dove si cambiano (D341). — test: `test_d340_d343.py::test_d341_la_scheda_mostra_gli_status_del_ramo`

## Quanto dura e chi la toglie

- **Non scade, non la toglie il riposo né la morte** (D342). — test: `test_d340_d343.py::test_d342_resta_alla_morte_al_riposo_e_al_dissolvi`
- **Un «dissolvi» generico non la toglie**, anche se toglie gli altri status cattivi (D342). — test: `test_d340_d343.py::test_d342_resta_alla_morte_al_riposo_e_al_dissolvi`
- La toglie **ciò che toglie le maledizioni**: un'abilità o un miracolo che rimuove il ramo «Maledizione» (la Purificazione) le toglie tutte e lascia il resto; il Master a mano, dalla tab o dagli status addosso (D342). — test: `test_d340_d343.py::test_d342_la_toglie_chi_toglie_le_maledizioni`
- Lo stesso pezzo «rimuovi status» può togliere **una maledizione sola**: indicando lei invece del ramo, toglie lei (e ciò che deriva da lei) e lascia le altre (D361). — test: `test_d361_d366.py::test_d361_si_toglie_il_ramo_oppure_una_maledizione_sola`
- **Una missione** la toglie: una ricompensa di un finale o di un obiettivo può togliere uno status invece di darlo (lui e i suoi derivati), senza durata né quantità; alla chiusura il resoconto dice che cosa è stato tolto (D342). — test: `test_d340_d343.py::test_d342_una_missione_toglie_la_maledizione`, `maledizioni.test.ts`

## Dalla scheda di prima

- Ogni maledizione scritta sulla scheda è diventata uno status derivato da «Maledizione»: nome, e descrizione = la descrizione, poi «Bonus: …» e «Malus: …» su righe loro; addosso al PG, visibile, senza durata. Lo stesso nome su PG diversi è lo stesso status. I modificatori e le abilità concesse il Master li aggiunge a mano (D343). — test: `test_d340_d343.py::test_revisione_0073_converte_le_maledizioni_e_torna_indietro`
- Un nome già preso da uno status che non è una maledizione diventa «nome (maledizione)»; tornando indietro le maledizioni ritornano sulla scheda (D343). — test: `test_d340_d343.py::test_revisione_0073_converte_le_maledizioni_e_torna_indietro`

# Associazioni (regni, gilde, casati, party)

Le regole delle organizzazioni così come valgono oggi (revisione 0070: il programma, senza le schermate). Fra parentesi la decisione da cui vengono; le scelte tecniche sono 4200–4219 in [DECISIONI.md](../DECISIONI.md).
I test sono in `backend/tests/test_d329_d332.py`.

Fuori da questo file: i pezzi del regno (seggi, possedimenti, relazioni, inneschi, storia) → regni; le missioni → missioni; gli status mantenuti e «insieme» → status.

## Una sola entità

- Un regno, un'associazione (una gilda, una torre), un casato e un party sono la stessa entità con un **tipo**. Il tipo è un pezzo del catalogo con i suoi flag: esclusiva, i membri viaggiano insieme, dà la cittadinanza, la missione la incassa chi la chiude. Il mondo parte con Regno, Party, Associazione, Gilda di giocatori e Casato; il Master ne crea altri (D329). — test: `test_d329_d332.py::test_d329_un_tipo_e_un_pezzo_e_i_pezzi_del_regno_valgono_per_tutti`
- I pezzi del regno valgono per ogni organizzazione: una torre ha i suoi seggi come un regno. Ciò che un tipo non ha è un pezzo che manca, non un caso speciale: un party non ha seggi né moneta (D329). — test: `test_d329_d332.py::test_d329_un_tipo_e_un_pezzo_e_i_pezzi_del_regno_valgono_per_tutti`
- I regni sono le organizzazioni il cui tipo dà la cittadinanza: solo loro stanno nell'elenco dei regni e si scelgono come cittadinanza (D298, D329). — test: `test_d329_d332.py::test_d329_un_tipo_e_un_pezzo_e_i_pezzi_del_regno_valgono_per_tutti`

## Membri e ranghi

- Un PG, un PNG o l'esemplare di una creatura può stare in più organizzazioni; in ognuna una volta sola, con un **rango** (o senza). Il rango è un pezzo dell'organizzazione, con il suo ordine (D330). — test: `test_d329_d332.py::test_d330_membri_ranghi_e_seggi`
- Un rango può essere il **capo**: uno solo per organizzazione, tenuto da uno solo. Il capogruppo del party è il rango di capo (D251, D332). — test: `test_d329_d332.py::test_d330_membri_ranghi_e_seggi`
- Un rango può essere un **seggio**: darlo insedia chi lo riceve; lasciarlo non toglie dal seggio, la successione resta quella del seggio (D330, D301). — test: `test_d329_d332.py::test_d330_membri_ranghi_e_seggi`
- Il giocatore legge le organizzazioni del proprio PG, con il tipo e il rango; requisiti, limiti, seggi e il resto sono del Master (D330). — test: `test_d329_d332.py::test_d330_membri_ranghi_e_seggi`
- Di ognuna vede anche la descrizione, il capo con il rango e gli altri membri con il loro rango; di un regno (un tipo con la cittadinanza) solo descrizione e capo, non i membri (D330, scelta 4280). — test: `test_d329_d332.py::test_d330_il_giocatore_vede_descrizione_capo_e_membri`

## I limiti

- **Esclusiva per tipo**: in un tipo esclusivo (il party, la gilda di giocatori) si sta in una sola organizzazione di quel tipo; nelle altre sì. Lo tiene anche il database. Un'organizzazione può essere esclusiva da sola, anche se il suo tipo non lo è. Comporre un party sposta chi era in un altro party, come sempre (D331, D125). — test: `test_d329_d332.py::test_d331_esclusiva_requisiti_e_numeri`
- **Requisiti d'ingresso** di un'organizzazione o di tutto il suo tipo: cittadinanza, razza, livello minimo, un titolo, una classe. Il Master può forzare l'ingresso (D331). — test: `test_d329_d332.py::test_d331_esclusiva_requisiti_e_numeri`
- **Numero di membri**, dell'organizzazione e di ogni rango (un solo Gran Maestro, dieci Maestri): forzare l'ingresso non lo supera (D331). — test: `test_d329_d332.py::test_d331_esclusiva_requisiti_e_numeri`

## Ciò che accettava un gruppo

- Un'organizzazione di qualunque tipo è titolare di una missione, la conosce, la riceve in condivisione e sceglie chi siede in un seggio; i suoi membri (e i cittadini, se il tipo dà la cittadinanza) ne sono parte (D332). — test: `test_d329_d332.py::test_d332_un_associazione_titolare_che_conosce_elegge_e_non_viaggia_insieme`
- Fuori dagli scontri «alleati» e «insieme» sono i membri delle organizzazioni il cui tipo fa viaggiare insieme (il party); una torre o una gilda no (D126, D332). — test: `test_d329_d332.py::test_d332_un_associazione_titolare_che_conosce_elegge_e_non_viaggia_insieme`
- **Sciogliere un party lo archivia**, come ogni organizzazione: esce dagli elenchi, la storia e i membri di allora restano (le sue missioni comprese). I membri non viaggiano più insieme e possono entrare in un altro party; nel party sciolto non entra nessuno. Il Master lo riporta fra gli attivi da Mondo → Organizzazioni, se nessun membro di allora sta intanto in un altro party (D359). — test: `test_d358_d359.py::test_d359_sciogliere_un_party_lo_archivia`
- Il gruppo di prima è diventato un party con gli stessi membri e il capogruppo come rango (revisione 0070). — test: `test_d329_d332.py::test_revisione_0070_il_gruppo_diventa_un_party_e_torna_indietro`

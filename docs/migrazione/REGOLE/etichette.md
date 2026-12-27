# Etichette

Le regole delle etichette così come valgono oggi. Fra parentesi la decisione da cui vengono; la storia delle decisioni è in [DECISIONI.md](../DECISIONI.md).
I test sono in `backend/tests/` e in `frontend/tests/`.

Fuori da questo file: le abilità e le loro meccaniche → abilità; gli status → status; le sfere e i miracoli → miracoli.

## Che cos'è un'etichetta

- Un'etichetta («Proiettile», «Fuoco») è una voce del catalogo, con id, nome, altri nomi, descrizione e stato: niente etichette libere (D368, D1). — test: `test_d368.py::test_l_etichetta_e_una_voce_del_catalogo_con_il_suo_editor`
- Il Master la crea, la modifica, la archivia e la ripristina in Mondo → Catalogo → Etichette; un giocatore no (D368). — test: `test_d368.py::test_l_etichetta_e_una_voce_del_catalogo_con_il_suo_editor`
- Un'etichetta nata al volo è un **abbozzo** e compare in «Da completare» finché il Master non la modifica (D368, D6, D360). — test: `test_d368.py::test_l_etichetta_e_una_voce_del_catalogo_con_il_suo_editor`
- Una sfera o un dio fanno da etichetta restando la loro voce (`#Vis` è la sfera Vis) (D368). — test: `test_d368.py::test_la_meccanica_indica_le_etichette_per_id_e_le_crea_abbozzo`

## Nelle meccaniche

- Una meccanica indica le etichette per id: fra le sue etichette, nel rider e dove è citata con il `#` («dopo un'abilità», combo, fusione) (D368). — test: `test_d368.py::test_la_meccanica_indica_le_etichette_per_id_e_le_crea_abbozzo`
- Un nome scritto si risolve in un punto solo: sfera, poi dio, poi etichetta (nome o altro nome, senza maiuscole e accenti); se non c'è, l'etichetta nasce abbozzo (D368, D44). — test: `test_d368.py::test_la_meccanica_indica_le_etichette_per_id_e_le_crea_abbozzo`
- Rinominata un'etichetta, le meccaniche la ritrovano e la mostrano con il nome nuovo; il nome di prima resta fra gli altri nomi (D368). — test: `test_d368.py::test_rinominare_un_etichetta_non_rompe_nulla`
- Il motore confronta le etichette per id: il rider e «dopo un'abilità con #etichetta» scattano per l'etichetta scelta, comunque si chiami. L'«Arma» dell'attacco base è l'etichetta del catalogo con quel nome, se c'è (D368). — test: `test_d368.py::test_il_motore_confronta_le_etichette_per_id`
- Le meccaniche salvate prima di D368 le ha convertite la revisione 0078: ogni nome diventa l'id, un nome che non c'è nasce abbozzo (D368). — test: `test_d368.py::test_revisione_0078_converte_le_etichette_ed_e_idempotente`

## Un bonus contro un'etichetta

- Una riga di modificatore può valere solo contro un bersaglio che porta un'etichetta; senza, vale contro chiunque (D477). — test: `test_dopo_blocchi_3_4.py::test_d477_il_bonus_vale_solo_contro_chi_porta_l_etichetta`
- Un bersaglio porta le etichette della sua specie o della sua razza e quelle degli status che ha addosso, da qualunque via sia entrato nello scontro (D477). — test: `test_dopo_blocchi_3_4.py::test_d477_il_mostro_porta_l_etichetta_della_specie_da_ogni_via`, `test_dopo_blocchi_3_4.py::test_d477_la_mazza_benedetta_fa_di_piu_al_custode_in_uno_scontro`

## Nell'editor delle meccaniche

- Ogni voce (etichetta, tipo di danno, statistica, sfera, risorsa, abilità citata, specie evocata) si sceglie per id, con un campo di ricerca per nome e altri nomi; il riepilogo dice il nome (D368). — test: `d368.test.ts`
- Solo il Master può creare al volo, e solo un'etichetta o una specie: nascono abbozzo (D368, D6). — test: `d368.test.ts` («una voce creata al volo entra nel vocabolario come abbozzo»)
- Un nome scritto prima si riconosce per nome o altro nome; se non è nel catalogo resta visibile e segnato (D368). — test: `d368.test.ts` («la chiave è il riferimento; un nome scritto prima si riconosce»)

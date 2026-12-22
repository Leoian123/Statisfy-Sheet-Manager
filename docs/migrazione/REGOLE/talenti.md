# Talenti

Le regole dei talenti così come valgono oggi. Fra parentesi la decisione da cui vengono; la storia delle decisioni è in [DECISIONI.md](../DECISIONI.md).
I test sono in `backend/tests/`.

Fuori da questo file: che cos'è una fonte, concessioni, «Statistiche che dà», vincolata o no, livello concesso e consegne → fonti e concessioni; righe di modificatore, ordine, tetti → modificatori; insight e prestito quando un talento concede un'abilità che si ha già → scambio di progresso; class up → fonti e concessioni; proposte e decisioni → richieste.

## Che cos'è un talento

- Un talento è una voce del catalogo aperto: id, nome, descrizione, rarità facoltativa. Bastano id e nome: la voce abbozzata funziona (D6, D18). — test: `test_passo10.py::test_talent_catalog_crud_by_id`
- Un talento ha una definizione nel catalogo e un'istanza sul personaggio. L'istanza punta alla definizione per id e registra la rarità a cui il personaggio lo possiede (D18). — test: `test_passo10.py::test_give_change_rarity_and_remove`
- Di suo un talento è una descrizione: ciò che fa sono le sue concessioni e la sua lista «Statistiche che dà». Un talento che non ne ha non cambia nessun numero (D18, D113). — test: `test_passo10.py::test_give_change_rarity_and_remove`
- Nessun talento si riconosce dal nome e dal nome non si deduce nulla («Finesse I» non vuol dire un grado). Un talento che si chiama come un titolo è un'altra entità, con il suo id (D18). — test: `test_passo10.py::test_no_talent_is_recognised_by_name`, `test_passo10.py::test_talent_catalog_crud_by_id`
- Tiri e diario indicano un talento con il suo id; rinominato nel catalogo, mostrano il nome nuovo (D18). — test: `test_passo10.py::test_a_roll_attaches_a_held_talent_by_id`, `test_passo10.py::test_the_journal_attaches_a_held_talent_by_id`
- I talenti li crea il Master, uno per uno; il catalogo parte vuoto, senza dati di partenza (D6, D75). — test: `test_passo10.py::test_the_talent_catalog_starts_empty_and_nothing_is_converted`, `test_passo10.py::test_talent_catalog_crud_by_id`
- I talenti scritti sulle schede prima del catalogo non si convertono e non esistono più: i talenti si ricreano dal catalogo (D59, D75, D107). — test: `test_passo10.py::test_the_talent_catalog_starts_empty_and_nothing_is_converted`, `test_passo10.py::test_old_sheet_talents_are_gone`

## La rarità

- La rarità è una scala ordinata di voci del catalogo, otto di partenza (D523): Comune, Non comune, Raro, Epico, Unico, Leggendario, Mitico, Divino. Ogni livello ha una chiave stabile, distinta dal nome mostrato (D18). — test: `test_passo10.py::test_the_database_keeps_only_keys_as_talent_rarity`
- La rarità della definizione è la rarità **minima** a cui il talento esiste: un personaggio lo riceve lì, mai sotto (D76). — test: `test_passo10.py::test_give_change_rarity_and_remove`
- Il Master può darlo a una rarità più alta e cambiarla dopo, mai sotto quella della definizione e mai vuota (D76). — test: `test_passo10.py::test_give_change_rarity_and_remove`
- Se la definizione non ha rarità (voce abbozzata), il Master la indica quando lo dà (D76). — test: `test_passo10.py::test_give_change_rarity_and_remove`
- Nessun possessore sta sotto la rarità della definizione: se la definizione sale, chi era sotto sale con lei; se scende, nessuno cambia (D76). — test: `test_passo10.py::test_give_change_rarity_and_remove`
- La rarità a cui lo si possiede è del personaggio: cambiarla non tocca la definizione (D18). — test: `test_passo10.py::test_give_change_rarity_and_remove`
- «Unico» per un talento è solo una rarità: lo possono avere quanti personaggi si vuole. Il vincolo di un solo possessore vale solo per i titoli (D77). Vedi fonti e concessioni. — test: `test_passo10.py::test_talent_catalog_crud_by_id`, `test_regole_talenti.py::test_a_unique_rarity_talent_can_be_held_by_several_characters`
- La rarità a cui lo si possiede non cambia ciò che il talento concede: le concessioni per rarità sono dell'evoluzione, solo contratto (D18). — test: `test_passo10.py::test_trait_grants_follow_the_talent_and_an_endowment_stays`

## Come un personaggio riceve e perde un talento

- Il talento lo sceglie il Master, in base a come il PG ha giocato. Quando un PG sale a un livello della scala dei talenti, il Master riceve un avviso: gli spetta un talento, della rarità che dice la scala (D557, D570). — test: `test_d557.py::test_d557_salire_al_livello_del_talento_avvisa_il_master`
- **La scala dei talenti** è una tabella di dati, una riga per livello, che il Master cambia. Di partenza: 5 Comune, 10 Comune, 15 Non comune, 20 Comune, 25 Raro, 30 Comune, 35 Non comune, 40 Non comune, 45 Comune, 50 Epico, 55 Non comune, 60 Raro, 65 Raro, 70 Comune, 75 Non comune; 100 Unico, che il Master può alzare (D18, D570). — test: `test_d557.py::test_d570_il_master_riscrive_la_scala`
- La scala è incompleta di proposito: 80–95 e oltre il 100 non sono definiti, e non si estrapola: un livello senza riga non dà niente (D18, D570). — test: `test_d557.py::test_d570_un_livello_fuori_dalla_scala_non_da_un_talento`
- La definizione di un talento non ha data: un effetto aggiunto vale per tutti quelli che lo hanno, anche letti a un'ora passata. Averlo è un fatto datato (D548, D571). Vedi [tempo e durate](tempo_e_durate.md).
- Il Master dà un talento, ne cambia la rarità e lo toglie. Il giocatore lo vede sulla sua scheda, ma non lo dà né lo toglie (D6, D80). — test: `test_passo10.py::test_give_change_rarity_and_remove`
- Ricevendo un talento il personaggio riceve ciò che il talento concede, con le regole di ogni fonte: le concessioni vincolate valgono finché lo possiede e seguono la definizione; le non vincolate si consegnano una volta e restano quando il talento se ne va (D6, D80). Vedi fonti e concessioni. — test: `test_passo10.py::test_trait_grants_follow_the_talent_and_an_endowment_stays`
- Un PNG, o un esemplare di creatura (D522), può avere talenti, con le stesse regole dei PG. Il Master li dà, ne cambia la rarità e li toglie dalla pagina del PNG, come sulla scheda di un PG (D18, D143). — test: `test_d522_portatore.py::test_un_esemplare_ha_classe_titolo_talento_devozione_e_statistiche`, `test_passo10.py::test_an_npc_holds_talents_too_and_rows_go_with_the_holder`, `test_d139_d143.py::test_the_master_manages_npc_talents_with_the_same_routes`, `frontend/tests/talenti.test.ts` («D143: anche un PNG ha talenti…»)
- Le altre vie per avere un talento (punti talento, mercato, libri abilità) sono solo contratto: vedi «Il modello a cui tendere».

## Che cosa dà un talento

- Un talento è una fonte che concede soltanto: «Statistiche che dà», abilità passive, abilità attive e status, con le regole di ogni concessione (D80, D82, D113). Vedi fonti e concessioni. — test: `test_d113_c.py::test_the_four_sources_write_and_read_their_stat_list`, `test_passo10.py::test_trait_grants_follow_the_talent_and_an_endowment_stays`, `test_passo10.py::test_a_catalog_talent_brings_what_it_grants_into_a_fight`
- Un talento non porta flag né modificatori diretti: ciò che ha una condizione o un innesco è un'abilità che concede (D82, D83, D113). — test: `test_d83.py::test_sources_refuse_behaviour_flags`, `test_passo10.py::test_talent_modifiers_enter_the_single_calculation_as_passive`
- Ciò che un talento concede agisce come se lo concedesse chiunque altro: un contrattacco scatta quando il personaggio è colpito, una passiva cambia gli usi per ricarica (D86, D112). Vedi abilità. — test: `test_d112_e.py::test_a_counterattack_granted_by_a_talent_fires_when_hit`, `test_d84_d86.py::test_d86_the_passive_can_come_from_a_talent_and_a_status_follows_d17`
- La passiva concessa da un talento è un effetto permanente: un `imposta` di uno status in corso prevale sul suo (D113). Vedi modificatori. — test: `test_passo10.py::test_a_status_beats_a_talent_that_sets_the_same_value`
- Il bonus di un talento entra nel totale della statistica e nella spiegazione del numero, con il nome del talento; la colonna «Titoli» conta solo i titoli (D21, D82). — test: `test_passo10.py::test_talent_modifiers_enter_the_single_calculation_as_passive`
- Il tetto di critico e blocco non guarda la fonte: un'abilità concessa da un talento lo cambia come la stessa abilità concessa da un'altra fonte. Riservarlo ai talenti è un'indicazione di design del Master (D116). Vedi modificatori. — test: `test_d80_d82.py::test_cap_modifiers_follow_d17_whoever_grants_them`

- Ciò che un talento dà è uno per tutti e sta nella sua definizione: si scrive alla creazione e all'assegnazione, anche dalla scheda di chi lo riceve, e un cambio vale subito per chi lo ha già, PG e PNG. Un effetto sui numeri resta una passiva concessa (D548, D82). — test: `test_d548.py::test_d548_cambiare_il_talento_vale_per_chi_lo_ha_gia_pg_e_png`

## Il modello a cui tendere (solo contratto)

D18 lo prevede nel contratto e lo mette fra le cose da non fare adesso. Il programma non ne ha nulla.

- Un talento è un contenitore finito e raro di concessioni; è anche lo strumento con cui il Master prepara e concede oggetti, classi, razze e abilità degne di nota. Esempi: Comune «Scudo» (sblocca l'incantesimo Scudo), Raro «Schermidore» (Spada al grado 3), Mitico l'accesso alle classi Mitiche. Un talento Divino non dovrebbe esistere: è ciò che il Master concede quando qualcosa è fuori dal mondo (D18). — test: nessuno
- **La rarità è una condizione, non una valuta.** Un punto talento ha una rarità e un'origine (livello, libro abilità, concessione del Master), e si spende solo per un talento o un'evoluzione della stessa identica rarità (D18). — test: nessuno
- Nessun cambio, conversione o somma fra rarità; nessun saldo numerico unico: sono punti distinti (D18). — test: nessuno
- Un punto si può conservare e spendere più avanti, anche per un cambio di classe (D18). — test: nessuno
- **Evoluzione**: un talento sale di rarità spendendo un punto della rarità successiva; la definizione elenca che cosa concede a ogni rarità. Esempio, «Scudo» sblocca Scudo al grado: Comune 1, Non comune 3, Raro 6, Epico 9, Unico 15, Leggendario 30, Mitico 60, Divino 100 (D18). Non scende mai sotto la rarità della definizione (D76). — test: nessuno
- **Mercato**: non è uguale per tutti. Un talento diventa disponibile a un personaggio quando ne sblocca le condizioni, narrative e valutate dal decisore; è un'offerta resa disponibile a quel personaggio, per id (D18). Vedi richieste. — test: nessuno
- Un punto ha due usi, entrambi alla sua esatta rarità: un talento nuovo fra quelli disponibili, o l'evoluzione di uno posseduto. Se nessuna strada è aperta il punto resta in attesa: nessun rimborso, conversione o alternativa automatica (D18). — test: nessuno
- **Livelli e punti**: i livelli partono da 1, senza massimo. Il punto di un livello ha la rarità della scala dei talenti (D18, D570), che oggi dice solo quando il Master sceglie un talento. — test: nessuno
- Alle soglie del class up il Master concede anche punti talento eccezionali, da Unico in su; alcune classi possono fare eccezione (D18). Class up: vedi fonti e concessioni. — test: nessuno
- **Libri abilità**: oggetti che danno un punto talento. Sono ricompense molto più rare della loro rarità nominale (un libro Comune vale come ricompensa Epica); Leggendari, Mitici e Divini sono eventi di campagna (D18). — test: nessuno
- Il vantaggio di chi conserva il punto giusto o cambia classe prima del 100 è una conseguenza del modello: nessuna regola lo produce o lo limita (D18). — test: nessuno

## Non deciso

- **Punti talento, mercato, evoluzione, libri abilità** (D18): decisi come contratto; nel programma non ci sono.
- **Un talento che evolve da un altro** («Mente ampia: Amplificata»), con un'ereditarietà fra talenti (D548): un caso separato, se servirà.
- **Un talento che concede classi, razze o titoli.** D18 lo prevede come contratto; un talento concede abilità, status e oggetti, come ogni fonte. Oggetti e denaro sì (D161, D170): «Wealthy» concede 500 Corone, una concessione di oggetti non vincolata. Vedi fonti e concessioni, «Una fonte che concede un'altra fonte», e [oggetti](oggetti.md).

## Da fare nel programma

Nessuna voce: ciò che manca dei talenti è solo contratto (vedi «Non deciso»).

## Regole senza test

- Nessuna: ogni regola che il programma realizza ha il suo test.

### Solo contratto, nessun test possibile

- Tutto «Il modello a cui tendere»: punti talento, rarità come condizione, evoluzione, mercato, livelli e punti, punti eccezionali del class up, libri abilità (D18).

// Generato da `npm run tipi` (frontend/scripts/tipi.mjs) dai modelli di backend/app/risposte (D530).
// Non si scrive a mano: si cambia il modello, si lancia `python -m scripts.openapi_json` da backend/ e poi `npm run tipi`.
/** Ciò che il server manda, per nome del modello: `Risposte["Character"]`. */
export type Risposte = components["schemas"];
export interface components {
    schemas: {
        /** @description L'abilità del catalogo che una specializzazione concede, come la può descrivere il server accanto all'id. */
        AbilitaConcessa: {
            id?: number;
            nome: string;
            tipo?: components["schemas"]["TipoAbilita"];
            testo?: string;
            mech_testo?: string;
            descrizione: string;
            archiviata: boolean;
            vale_usando_id: number | null;
            vale_usando: components["schemas"]["Breve"] | null;
            modificatori: components["schemas"]["Modificatore"][];
        };
        /** @description Un nodo dell'albero delle abilità di un personaggio. L'elenco arriva già ordinato: ogni radice seguita dai rami. */
        AbilitaConosciuta: {
            /** @description id dell'istanza */
            id: number;
            abilita_id: number;
            parent_id: number | null;
            profondita: number;
            nome: string;
            tipo: components["schemas"]["TipoAbilita"];
            descrizione: string;
            archiviata: boolean;
            categoria_id: number | null;
            categoria: string | null;
            sfere: string[];
            dio: string | null;
            sfera: string | null;
            deriva_da_id: number | null;
            /** @description il grado che chiude il ciclo di questa abilità */
            x: number;
            grado: number;
            pct: number;
            cicli_chiusi: number;
            usi: number;
            acquisita_at: string;
            /** @description D100: per la stessa abilità c'è al massimo un nodo padroneggiato, più le istanze in apprendimento. Un'istanza che arriva a X si fonde con il nodo: è una voce sola. `grado_nodo` = la somma dei gradi dei suoi `percorsi` (X + X = XX; `grado` resta quello della riga, mai sopra X). `chiudi_id` = il percorso a X che deve ancora chiudere il suo ciclo (lì nasce la specializzazione), `evolve_id` = il percorso che ha un ramo da aprire. Su un ramo: `nato_da_id` = il percorso della madre da cui è nato (`parent_id` è il nodo). `genitori_ids` = i genitori della definizione (D99: una sintesi ne ha due). */
            grado_nodo?: number;
            percorsi?: components["schemas"]["Percorso"][];
            chiudi_id?: number | null;
            evolve_id?: number | null;
            nato_da_id?: number | null;
            genitori_ids?: number[];
            /** @description D62, D100: un personaggio può avere più voci della stessa abilità: il nodo padroneggiato e le istanze in apprendimento (chiuso un ciclo si riapprende con un'istanza nuova). `istanze` = quante ne ha, `istanza_n` = quale è questa (da 1, la più vecchia); `grado_abilita` = il grado dell'abilità: quello del nodo padroneggiato, altrimenti l'istanza più alta; `a_x` = questa riga è al grado X; `ciclo_chiuso` = ogni suo percorso ha già chiuso il suo ciclo (ha la sua specializzazione). */
            istanze: number;
            istanza_n: number;
            grado_abilita: number;
            a_x: boolean;
            ciclo_chiuso: boolean;
            /** @description Le letture del grado (D10, D62), solo da mostrare: l'abilità ha un'istanza al grado X; la radice del suo albero; sulle radici il grado complessivo (il grado dell'abilità di base più quello di ogni ramo). */
            padroneggiata: boolean;
            radice_id: number;
            complessivo: number | null;
            /** @description Le sfere e il dio della definizione, per id. */
            sfere_ids: number[];
            dio_id: number | null;
            livello_lancio: number | null;
            efficacia: number | null;
            /** @description D418: solo gli incantesimi con un costo in Mana: ciò che si paga davvero lanciandolo (D395: sul grado) e il livello su cui si paga. */
            costo_pagato?: number;
            livello_costo?: number | null;
            /** @description Solo i miracoli con i numeri definiti: la potenza `(1 + c × (grado − 1)) × (a + b × Fede)` con la Fede di questo personaggio e il grado dell'abilità (D16, D62, D67). */
            potenza?: components["schemas"]["AbilitaConosciutaPotenza"];
            /** @description Solo le skill: ha un ciclo chiuso (o lo sta chiudendo) senza ancora il suo ramo: si può proporre l'evoluzione (D2). */
            puo_evolvere?: boolean;
            /** @description passo 9: l'istanza c'è perché una fonte che possiede (un titolo) gliela concede in modo vincolato (D80); non si toglie a mano, si perde con la fonte */
            concessione_id?: number | null;
            concessa_da?: components["schemas"]["FonteTratto"] | null;
            /** @description D112: l'istanza c'è perché quella specializzazione concede l'abilità: non si toglie a mano, si perde togliendo la specializzazione. Mai insieme a `concessione_id`. */
            particolarita_id?: number | null;
            /** @description D112, solo una passiva: la sua condizione d'uso (vuota = vale sempre) e ciò che cambia ai numeri. */
            vale_usando?: components["schemas"]["Breve"] | null;
            modificatori?: components["schemas"]["Modificatore"][];
            /** @description D81: livello concesso e progresso personale sono due righe distinte. `livello_concesso` = il grado a cui una fonte concede adesso questa abilità (vuoto se nessuna). Sulla riga del livello concesso (`concessione_id`): `personale` = il progresso del personaggio, cioè la sua istanza personale più recente (vuoto finché non l'ha mai usata). Su un'istanza sua: `concessa_id` = l'istanza del livello concesso, se c'è, e `provvisoria` = è nata al primo uso dell'abilità concessa (finché è senza progresso se ne va con la concessione). */
            provvisoria?: boolean;
            livello_concesso?: number | null;
            concessa_id?: number | null;
            personale?: components["schemas"]["AbilitaConosciutaPersonale"] | null;
            /** @description D88, D89: `grado_abilita` è il grado a cui il personaggio **agisce**. `grado_proprio` = quello delle sole istanze sue (0 se non ne ha). `prestito` = una fonte la concede sopra il suo grado. `blocco` = lo status che la limita a un grado usabile (`attivo` = sotto quello che avrebbe). `progresso_rami` = su un ramo, il moltiplicatore del progresso imposto da un blocco su un'abilità da cui discende (vuoto = nessun effetto). `barra_nascosta` = finché vale un prestito o un blocco la scheda mostra il grado a cui agisce, non la barra personale: esiste e avanza, e torna visibile com'è quando finiscono. */
            grado_proprio?: number;
            prestito?: boolean;
            progresso_rami?: number | null;
            barra_nascosta?: boolean;
            blocco?: components["schemas"]["AbilitaConosciutaBlocco"] | null;
            /** @description base più varianti */
            mech: components["schemas"]["Mech"] | null;
            mech_testo: string;
            mech_base: boolean;
            varianti: components["schemas"]["Particolarita"][];
            specializzazioni: components["schemas"]["Particolarita"][];
            deriva_catena: number[];
            vale_usando_id: number | null;
        };
        AbilitaConosciutaBlocco: {
            grado: number;
            rami: number;
            status_id: number | null;
            status: string;
            istanza_id: number | null;
            attivo: boolean;
        };
        AbilitaConosciutaPersonale: {
            id: number;
            grado: number;
            pct: number;
            usi: number;
            provvisoria: boolean;
            istanze: number;
        };
        AbilitaConosciutaPotenza: {
            a: number;
            b: number;
            c: number;
            fede: number;
            grado: number;
            /** @description se un modificatore la tocca: il calcolo */
            valore: number;
            modificatori?: components["schemas"]["Spiegazione"];
        };
        AbilitaDef: {
            id: number;
            nome: string;
            tipo: components["schemas"]["TipoAbilita"];
            descrizione: string;
            stato: string;
            archiviata: boolean;
            /** @description Grado X; null = il valore predefinito (`Catalogo.x_predefinito`). */
            x_ciclo: number | null;
            alias: string[];
            /** @description Solo una passiva (D83): i flag di comportamento. Chi la possiede è ciò che il flag dice (es. `incantatore`). */
            flags: string[];
            dio_id: number | null;
            dio: string | null;
            potenza_a: number | null;
            potenza_b: number | null;
            /** @description D67: quanto il grado moltiplica la potenza, `(1 + c × (grado − 1)) × (a + b × Fede)`. null = 1; 0 = il grado non conta. */
            potenza_c: number | null;
            /** @description Com'è salvata: tipi di danno e status sono riferimenti (`fisico`, `voce:12`). */
            mech: components["schemas"]["Mech"] | null;
            mech_testo: string;
            mech_versione: number;
            sfere: components["schemas"]["AbilitaDefSfere"][];
            /** @description Tipi di danno derivati: dalle sfere di un incantesimo, dal dominio del dio di un miracolo. */
            tipi_danno: string[];
            sfera_id: number | null;
            sfera: string | null;
            sfera_radice_id: number | null;
            deriva_da_id: number | null;
            deriva_da: string | null;
            rami: number;
            categoria_id: number | null;
            categoria: string | null;
            /** @description Solo incantesimi: sotto questo grado nella sfera il lancio conta come overcast. null = non stimato. */
            livello_lancio: number | null;
            /** @description D418: il costo in Mana e la ricarica seguono le regole della magia (vero) o sono scritti dal Master (falso) */
            costo_dalla_regola?: boolean;
            ricarica_dalla_regola?: boolean;
            /** @description D427: costo e ricarica delle regole della magia per il livello di lancio (solo incantesimi con un livello) */
            regola?: components["schemas"]["AbilitaDefRegola"] | null;
            /** @description Il moltiplicatore delle formule «× efficacia»; null = vale il grado con cui l'abilità viene usata. */
            efficacia: number | null;
            /** @description Solo una passiva (passo 9): ciò che cambia ai numeri di chi la conosce (effetti permanenti, D113). */
            modificatori?: components["schemas"]["Modificatore"][];
            /** @description Solo una passiva (D112): la condizione d'uso. L'abilità vale solo mentre chi la possiede agisce usando quella abilità o un suo discendente; vuota = vale sempre. Vale per tutta l'abilità: effetti e modificatori. */
            vale_usando_id?: number | null;
            vale_usando?: components["schemas"]["Breve"] | null;
            /** @description D697: a quale rarità vale quando un pezzo la dà a un'opera; vuota = non detto */
            rarita_id: number | null;
            /** @description Solo una passiva (D698): l'abilità che chi la possiede dà agli oggetti che crea */
            dona_id: number | null;
            dona: components["schemas"]["Breve"] | null;
            /** @description D723: la possibilità che il dono arrivi, da 0 a 100; vuota = arriva */
            dono_possibilita: number | null;
            /** @description D723: quante volte va usata l'abilità di «Vale usando» mentre si lavora */
            dono_volte: number | null;
            /** @description D723: la statistica che chi lavora deve avere */
            dono_statistica_id: number | null;
            /** @description D723: quanto deve avere in quella statistica */
            dono_minimo: number | null;
            /** @description D696: la promessa di cui questa skill è la maestria */
            maestria_di: string | null;
            /** @description D121: il dato dei comportamenti che lo chiedono; `senza_dato` = quelli che lo chiedono e non ce l'hanno (non agiscono). D120, D122: effetti aggiunti ed eccezioni sugli status che applica chi la possiede. */
            dati?: components["schemas"]["Dati"];
            senza_dato?: string[];
            aggiunte?: components["schemas"]["AggiuntaRiga"][];
            eccezioni?: components["schemas"]["EccezioneRiga"][];
            variante_di_id: number | null;
            variante_di: components["schemas"]["Breve"] | null;
            dominio_id: number | null;
            usa_potenza: boolean;
            deriva_catena: number[];
            genitori_ids: number[];
        };
        AbilitaDefRegola: {
            costo: number;
            ricarica: number;
        };
        AbilitaDefSfere: {
            id: number;
            codice: string | null;
            grado_richiesto: number | null;
        };
        AbilitaDiRoutine: {
            id: number;
            nome: string;
            descrizione: string;
            /** @description va su un nemico: senza una preda non si usa */
            nemico: boolean;
            /** @description si usa in combattimento, contro una preda (D706) */
            preda: boolean;
        };
        /**
         * @description D344–D350 (revisione 0074): un pet è un esemplare di una specie del bestiario, legato al PG dallo status «Legame
         *     permanente». Statistiche e risorse vengono dalla specie al suo livello (D345); le abilità sono quelle della
         *     specie (`da` = "specie"), quelle che una fonte gli concede adesso (`da` = "concessa", `fonte`: un evento, D386)
         *     e le sue (`da` = "sua", D346).
         */
        AbilitaEsemplare: {
            id: number | null;
            abilita_id: number;
            nome: string;
            tipo: string;
            descrizione: string;
            grado: number;
            pct: number;
            x: number;
            /** @enum {string} */
            da: "specie" | "concessa" | "sua";
            fonte?: string;
        };
        /**
         * @description Un'abilità che l'entità può usare, con la ricarica che resta (`ricarica` in turni, `ricarica_secondi` in tempo
         *     di gioco) e gli usi (D96). `id` = la chiave con cui si chiede il gesto.
         */
        AbilitaGesto: {
            /** @description La chiave con cui l'abilità si indica al server: `ist:<id>` per quelle del catalogo, il nome per l'attacco base. */
            id: string;
            /** @description La chiave con cui si leggono ricarica e usi dell'abilità (D86): è dell'abilità, la stessa per tutte le sue istanze (`voce:<id>`). Per ciò che non viene dal catalogo coincide con `id`. */
            uso?: string;
            /** @description L'istanza del catalogo (`pg_abilita`); null per l'attacco base e le passive di talenti e titoli. */
            istanza_id?: number | null;
            abilita_id?: number | null;
            /** @description Gli alberi fra cui scegliere il nodo con cui eseguirla (solo le abilità del catalogo). */
            paradigma?: components["schemas"]["ParadigmTree"][];
            /** @description Il livello di lancio dell'incantesimo, se il catalogo lo indica: sotto quel grado il lancio è overcast. */
            livello_lancio?: number | null;
            nome: string;
            grado: number | null;
            tipo: components["schemas"]["MechKind"];
            timing: components["schemas"]["MechTiming"];
            azione: components["schemas"]["MechActionSlot"];
            durata: components["schemas"]["MechDuration"];
            etichette: string[];
            costi: components["schemas"]["MechCost"][];
            cd: components["schemas"]["CombatAbilityCd"];
            bersaglio: components["schemas"]["MechTarget"] | null;
            /** @description D224: i combattenti che l'abilità può scegliere adesso come bersaglio, per id, dal primo effetto (come `bersaglio`; vuoto se va su chi la usa). Li calcola il motore (`bersagli_possibili`), il client non li ricalcola. Comprende gli alleati inermi per una cura (D399). */
            bersagli?: string[];
            /** @description D725: fra i `bersagli`, quelli che il primo effetto non raggiunge da dove sono i due (un colpo in mischia su chi è lontano). Si possono scegliere lo stesso: giudica il Master. */
            fuori_portata?: string[];
            /** @description Solo per chi ha una ricarica (D86, D96): quante volte si usa per ricarica e quante ne restano adesso. La ricarica parte dal primo uso; finché restano usi l'abilità si usa anche mentre scorre. */
            usi_per_ricarica?: number;
            usi_disponibili?: number;
            descrizione: string;
            base: boolean;
            /** @description Senza meccanica: si paga il costo e l'effetto (testo) lo applica il Master */
            testo?: boolean;
            /** @description D714: si usa su un oggetto che chi agisce ha con sé */
            su_oggetto?: boolean;
            /** @description D506: l'uso di un oggetto (si fa dal comando «Oggetti»: costa l'azione e la copia, non il Mana). */
            oggetto?: boolean;
            ricarica: number;
            ricarica_secondi?: number;
            usi_fatti?: number;
            /** @description Quanti bersagli scelti raggiunge: 1 per un'abilità a bersaglio singolo, null senza limite, 0 se solo su di sé. */
            max_bersagli?: number | null;
        };
        AbilitaUsiModificaEsito: {
            uso: components["schemas"]["UsoAbilita"];
        };
        /** @enum {string} */
        AccessoRegno: "aperto" | "consigliato" | "chiuso" | "nascosto";
        ActiveStatus: {
            nome: string;
            polarita: components["schemas"]["Polarita"];
            stack: number;
            turni: number;
            valore: number;
            stat: string;
            fonte: string;
            mod: {
                [key: string]: boolean;
            };
            /** @description Definizione del catalogo degli status; null = etichetta senza meccanica, non nel catalogo. */
            status_id?: number | null;
            /** @description Secondi rimanenti (`turni` è la stessa durata in turni); null = finché non viene rimosso. */
            durata_s?: number | null;
            /** @description Id dell'istanza salvata sul portatore (PG e creature); assente per etichette ed evocazioni. */
            istanza?: number;
            /** @description Il giocatore non lo vede: arriva solo al Master (ai giocatori il server non lo manda). */
            nascosto?: boolean;
            /** @description D124: dura «finché l'origine lo mantiene». `cb` = il combattente che lo mantiene (se è nello scontro), `chi` = il portatore salvato ({pg_id: 3}), `chiave` = l'abilità con cui lo mantiene (la sua chiave nello scontro). */
            finche_origine?: components["schemas"]["ActiveStatusFincheOrigine"];
            /** @description D503: ciò che fa, in numeri, dai modificatori del catalogo («DEX −5») */
            effetti?: string[];
            /** @description D503: la durata che resta come la dice la plancia («60 min», «3 turni») */
            durata?: string;
            dispellabile: boolean;
            negativo: boolean;
            /** @description D80: dura finché dura la fonte che lo concede; non è un'istanza salvata */
            tratto?: number;
            veicolo?: string;
            origine?: number;
            abilita?: components["schemas"]["ActiveStatusAbilita"];
            usata_da_pg?: number;
            eccezione?: number;
            aggiunte?: components["schemas"]["ActiveStatusAggiunte"][];
            usata_da?: components["schemas"]["ActiveStatusUsataDa"];
        };
        ActiveStatusAbilita: {
            /** @description vuota se viene dall'uso di un oggetto */
            istanza: number | null;
            voce: number | null;
        };
        ActiveStatusAggiunte: {
            status_id: number;
            valore: number;
            nome: string;
            mod: {
                [key: string]: boolean;
            };
            negativo: boolean;
            stat: string;
        };
        ActiveStatusFincheOrigine: {
            cb?: string;
            chi?: {
                [key: string]: number;
            };
            chiave?: string;
        };
        ActiveStatusUsataDa: {
            creatura_id: number;
        };
        Addosso: {
            portatore: components["schemas"]["AddossoPortatore"];
            status: components["schemas"]["StatusAddosso"][];
            /** @description secondi di un turno di scontro */
            turno_secondi: number;
            /** @description cosa è successo applicando (anche «è rivelato: niente invisibilità») */
            registro?: string[];
            /** @description richieste di combinazione aperte da questa applicazione */
            richieste?: number[];
        };
        AddossoPortatore: {
            nome: string;
            pg_id?: number;
            npc_id?: number;
            creatura_id?: number;
        };
        AdminChar: {
            id: number;
            name: string;
            classe: string;
            level: number;
        };
        AdminLogEntry: {
            id: number;
            at: string;
            actor: string;
            action: string;
            target: string;
            detail: string;
        };
        AdminUser: {
            id: number;
            username: string;
            display_name: string;
            role: components["schemas"]["Role"];
            active: boolean;
            must_change_password: boolean;
            /** @description ISO, "" se l'account è precedente all'amministrazione */
            created_at: string;
            /** @description ISO, "" se non è mai entrato */
            last_login_at: string;
            is_self: boolean;
            characters: components["schemas"]["AdminChar"][];
            /** @description D487: l'invito da cui l'account è nato (null se l'ha creato il Master) */
            invito: components["schemas"]["AdminUserInvito"] | null;
            /** @description D505: il link di rientro ancora aperto (null se non c'è); mai il segreto */
            rientro: components["schemas"]["AdminUserRientro"] | null;
        };
        AdminUserInvito: {
            id: number;
            creato_at: string;
        };
        AdminUserRientro: {
            id: number;
            creato_at: string;
            scade_at: string;
        };
        AgendaRoutine: {
            /** @description il presente del PG (D472) */
            adesso: number;
            da: number;
            a: number;
            blocchi: components["schemas"]["BloccoRoutine"][];
        };
        /** @description Ciò che una variante aggiunge alla meccanica di base: nient'altro è ammesso (lo rifiuta il server). */
        Aggiunta: {
            /** @constant */
            v?: 1;
            effetti?: components["schemas"]["MechEffect"][];
            interazioni?: components["schemas"]["AggiuntaInterazioni"][];
            rider?: components["schemas"]["AggiuntaRider"][];
            etichette?: string[];
        };
        AggiuntaInterazioni: {
            dopo: string;
            entro_turni: number;
            consuma_status?: string;
            effetto: components["schemas"]["MechEffect"];
        };
        AggiuntaRider: {
            etichetta: string;
            effetto?: components["schemas"]["MechEffect"] | null;
            grado?: number;
        };
        /**
         * @description D120: «quando applico lo status `status_id` (o un derivato), l'istanza porta anche ciò che fa
         *     `aggiunge_status_id`, con questa intensità» (vuota = quella dell'istanza).
         */
        AggiuntaRiga: {
            status_id: number | null;
            aggiunge_status_id: number | null;
            valore: number | null;
        };
        /** @description D113 §6, D131: «alla scadenza applica» come lo legge l'editor, con il nome dello status che arriva. */
        AllaScadenza: {
            status_id: number;
            durata_s: number | null;
            perenne: boolean;
            finche_origine: boolean;
            stack: number;
            valore: number;
            probabilita: number;
            nome: string | null;
        };
        AmbitoPreset: {
            voce_id?: number;
            regno_id?: number;
            possedimento_id?: number;
            tipo: string | null;
            nome: string | null;
        };
        AmbitoScelta: {
            id?: number;
            regno_id?: number;
            possedimento_id?: number;
            nome: string;
            tipo: string;
        };
        AnnullaScambio: {
            /** @description chi legge lo può annullare adesso */
            si_puo: boolean;
            /** @description perché non si può */
            motivo: string | null;
            /** @description quando non è più l'ultimo: lo scambio contrario da proporre */
            contrario: components["schemas"]["ScambioContrario"] | null;
        };
        AnnullamentoEsito: {
            /** @description l'annullamento, che è uno scambio */
            scambio: components["schemas"]["ScambioRegistro"];
            note: string[];
        };
        AnteprimaExp: {
            quanta: number;
            livello_prima: number;
            exp_pct_prima: number;
            livello_dopo: number;
            exp_pct_dopo: number;
            livelli_guadagnati: number;
        };
        /** @description D408: ciò che la chiusura di uno scontro darebbe (GET /api/scontri/{id}/ricompense). */
        AnteprimaRicompense: {
            scontro_id: number;
            nome: string;
            attivo: boolean;
            gia_assegnate: boolean;
            exp_gia_data: boolean;
            /** @enum {string} */
            modo: "intera" | "divisa";
            nemici: components["schemas"]["NemicoChiusura"][];
            exp: components["schemas"]["RigaExp"][];
            bottino: components["schemas"]["BottinoDisponibile"][];
            bottino_incontro: components["schemas"]["BottinoIncontro"][];
            vittoria: boolean;
            esiti: components["schemas"]["EsitoNemicoChiusura"][];
            destinatari: components["schemas"]["Breve"][];
        };
        /** @description D619: che cosa succederebbe eseguendo lo scambio. Non è stato scritto nulla. */
        AnteprimaScambio: {
            agisce: components["schemas"]["OffertaDa"];
            controparte: components["schemas"]["OffertaA"];
            /** @description vuoto = non c'è, o il PG di chi legge non lo conosce (D640) */
            luogo: components["schemas"]["Breve"] | null;
            /** @description il luogo lo ha scritto il Master; altrimenti è quello della controparte */
            luogo_scritto: boolean;
            /** @description vuoto = il PG di chi legge non conosce il Commercio dell'altro (D640) */
            scarto: components["schemas"]["ScartoScambio"] | null;
            voci: components["schemas"]["VoceScambio"][];
            righe: components["schemas"]["RigaPrezzo"][];
            /** @description il conguaglio prima dell'arrotondamento: più di zero = paga chi agisce; vuoto = non c'è un prezzo stimato */
            prezzo: number | null;
            paga: components["schemas"]["OffertaDa"] | null;
            incassa: components["schemas"]["OffertaDa"] | null;
            pagamento: components["schemas"]["PagamentoScambio"] | null;
            impedisce: string[];
            senza_prezzo: boolean;
            prezzo_visto: number | null;
            /** @description il prezzo si scosta da quello visto oltre la tolleranza */
            cambiato: boolean;
            si_puo: boolean;
        };
        AnteprimaUso: {
            stima: {
                [key: string]: {
                    [key: string]: [
                        number,
                        number
                    ];
                };
            };
            passi: string[];
            colpire: number | null;
            richieste: components["schemas"]["AnteprimaUsoRichieste"][];
            costo: string;
            costo_valore: number;
        };
        AnteprimaUsoRichieste: {
            key: string;
            tipo: string;
            label: string;
            min: number;
            max: number;
            soglia: number | null;
        };
        Applicato: {
            esito: string;
            eventi: string[];
            passi: string[];
            tiri: {
                [key: string]: number;
            };
            consumata: boolean;
            note: string[];
            uso: components["schemas"]["UsoAbilita"] | null;
            bersagli: components["schemas"]["ApplicatoBersagli"][];
            character?: components["schemas"]["Character"];
            tiri_a_mano: string[];
            richieste: components["schemas"]["Richiesta"][];
            contatti?: components["schemas"]["Contatto"][];
        };
        ApplicatoBersagli: {
            cid: string;
            tipo: string;
            id?: number;
            nome: string;
        };
        ArchivioOrganizzazione: {
            organizzazione: components["schemas"]["Ascoltatore"];
            voci: components["schemas"]["VoceArchivio"][];
        };
        /** @description Un pagamento non avvenuto: la richiesta aperta che il Master decide (D624). */
        Arretrato: {
            richiesta_id: number;
            importo: number;
            motivo: string;
            at: string;
        };
        Ascoltatore: {
            /** @enum {string} */
            tipo: "pg" | "npc" | "creatura" | "organizzazione";
            id: number;
            nome: string;
        };
        /** @enum {string} */
        Aspetto: "barra" | "tacche";
        AssignPreview: {
            error: string;
            issues: string[];
            replaces: string | null;
            unmet?: string[];
            /** @description Solo da leggere: il grado del PG nelle sfere dell'incantesimo. Non blocca nulla e non chiede di forzare. */
            info?: string[];
            lines: components["schemas"]["AssignPreviewLines"][];
        };
        AssignPreviewLines: {
            code: string;
            missing: boolean;
            delta: number;
            before?: number;
            after?: number;
            total_before?: number;
            total_after?: number;
        };
        Assigned: {
            id: number;
            name: string;
            owner_id: number;
            owner_name: string;
        };
        /** @enum {string} */
        AttachKind: "roll" | "item" | "title" | "skill" | "talent" | "quest" | "png";
        AttachableItem: {
            ref: string;
            label: string;
            detail: string;
            rarity?: string | null;
            at?: string;
        };
        Attachables: {
            [key: string]: components["schemas"]["AttachableItem"][];
        };
        Atteggiamento: string;
        Avanzamento: {
            istanza_id: number;
            punti: number;
            moltiplicatore: number;
            grado_prima: number;
            pct_prima: number;
            grado: number;
            pct: number;
            avanzo: number;
            flusso: components["schemas"]["FlussoOltreX"][];
            agito: number;
            passi: components["schemas"]["AvanzamentoPassi"][];
            avvisi: string[];
        };
        AvanzamentoPassi: {
            grado: number;
            agito: number;
            cambio: number;
            punti: number;
            pct: number;
        };
        AvvisiMaster: {
            avvisi: components["schemas"]["AvvisoMaster"][];
            voci: components["schemas"]["AvvisiMasterVoci"][];
            classi: components["schemas"]["AvvisiMasterClassi"][];
            regni: components["schemas"]["AvvisiMasterRegni"][];
        };
        AvvisiMasterClassi: {
            id: number;
            nome: string;
            scelta_creazione: boolean;
        };
        AvvisiMasterRegni: {
            id: number;
            nome: string;
            accesso: components["schemas"]["AccessoRegno"];
        };
        AvvisiMasterVoci: {
            id: number;
            nome: string;
            tipo: string;
            tipo_nome: string;
        };
        Avviso: {
            tipo: components["schemas"]["TipoAvviso"];
            evidente: boolean;
            missione_id: number | null;
            partecipazione_id: number;
            finale_id: number | null;
            apre_missione_id?: number;
            testo: string;
        };
        AvvisoCombinazione: {
            id: number;
            /** @description D526: le voci che l'avviso lega, una o due. */
            voci: components["schemas"]["VoceDiAvviso"][];
            classe: components["schemas"]["VoceDiAvviso"] | null;
            regno: components["schemas"]["VoceDiAvviso"] | null;
            testo: string;
        };
        AvvisoEvento: {
            evento: components["schemas"]["PresentePgEsclusoDa"];
            inizio: number;
            avanti: components["schemas"]["AvvisoEventoAvanti"][];
            indietro: components["schemas"]["AvvisoEventoAvanti"][];
            testo: string;
        };
        AvvisoEventoAvanti: {
            id: number;
            nome: string;
            ora: number;
            fermo: boolean;
        };
        /** @description Un innesco scattato, con il testo dell'avviso. */
        AvvisoInnesco: {
            id: number;
            azione: components["schemas"]["AzioneInnesco"];
            proprietario: components["schemas"]["InnescoProprietario"];
            regno_id: number | null;
            vassallaggio_id: number | null;
            pg: components["schemas"]["Breve"] | null;
            testo: string;
            prossima_ora: number;
            ogni_s: number | null;
            attivo: boolean;
            /** @description quante volte è scattato e aspetta il Master (0 se fermo, o di un'organizzazione archiviata) */
            scattato: number;
            secondi_rimasti: number | null;
            missione: components["schemas"]["InnescoMissione"] | null;
            /** @description i dati dell'azione: vuoti quando l'azione non li usa */
            bersaglio: components["schemas"]["BersaglioNome"] | null;
            delta: number | null;
            misura: components["schemas"]["Breve"] | null;
            percentuale: number | null;
            quantita: number | null;
            dovuto: components["schemas"]["Dovuto"] | null;
            /** @description D383: quanto dura (un evento); lo sanno tutti; scattato è un avviso per il Master */
            durata_s: number | null;
            pubblico: boolean;
            avvisa: boolean;
            /** @description D385, solo un evento: ciò che concede mentre dura (sempre vincolato) e se dura adesso */
            concessioni?: components["schemas"]["Concessione"][];
            dura?: boolean;
            /** @description D641, solo un evento: ciò che concede ai luoghi mentre dura */
            ai_luoghi?: components["schemas"]["EventoAiLuoghi"];
            calendario: components["schemas"]["AvvisoInnescoCalendario"];
            /** @description D612, un pagamento: chi paga e chi incassa (vuoto = il mondo), che cosa passa (vuoto = monete) e quanto resta in tutto */
            da: components["schemas"]["ParteInnesco"] | null;
            a: components["schemas"]["ParteInnesco"] | null;
            oggetto: components["schemas"]["Breve"] | null;
            residuo: number | null;
            avviso: string;
        };
        AvvisoInnescoCalendario: {
            secondi: number;
            testo: string;
            date: components["schemas"]["DataCalendario"][];
        };
        AvvisoMaster: {
            id: number;
            /** @description D526: le voci che l'avviso lega, una o due. */
            voci: components["schemas"]["VoceDiAvviso"][];
            classe: components["schemas"]["VoceDiAvviso"] | null;
            regno: components["schemas"]["VoceDiAvviso"] | null;
            testo: string;
        };
        AvvisoRegno: {
            /** @enum {string} */
            tipo: "seggio_vacante" | "occupante_morto" | "mandato_scaduto" | "innesco" | "relazione";
            regno_id: number | null;
            testo: string;
            seggio_id?: number;
            successione?: components["schemas"]["Successione"];
            innesco_id?: number;
            scatti?: number;
            dovuto?: components["schemas"]["Dovuto"] | null;
            missione_id?: number | null;
            relazione_id?: number;
        };
        AzioneInnesco: string;
        BacklashFasceEsito: {
            fasce: components["schemas"]["FasciaBacklash"][];
        };
        /**
         * @description Il backlash di un uso (D391): l'esito del calcolo, il d100 (null = uso registrato a mano, nessun tiro), se è
         *     avvenuto (`calcolato` = ciò che ha deciso il programma; `avvenuto` può correggerlo il Master, null = da
         *     decidere).
         */
        BacklashUso: {
            punti: number;
            probabilita: number;
            gravita: number;
            fascia: number | null;
            fascia_nome: string | null;
            fattori: components["schemas"]["BacklashUsoFattori"][];
            scarto: number;
            rischio: number;
            tiro: number | null;
            avvenuto: boolean | null;
            calcolato: boolean | null;
            /** @description D421: la vita che il backlash ha tolto a chi ha lanciato. */
            danno_applicato?: number;
            /** @description D421: ciò che l'ultima correzione del Master ha cambiato (la vita) e ciò che resta da fare a mano. */
            correzione?: components["schemas"]["BacklashUsoCorrezione"];
            base: components["schemas"]["BacklashUsoBase"];
            fascia_chiave: string;
            effetto: components["schemas"]["BacklashUsoEffetto"];
            fascia_applicata?: number | null;
        };
        BacklashUsoBase: {
            tipo: string;
            v: number;
        };
        BacklashUsoCorrezione: {
            vita: number;
            lancio: number;
            da_fare: string | null;
            bersagli: components["schemas"]["BacklashUsoCorrezioneBersagli"][];
        };
        BacklashUsoCorrezioneBersagli: {
            nome: string;
            vita: number;
        };
        BacklashUsoEffetto: {
            lancio: number;
            danno: number;
            a_terra: boolean;
            danno_valore: number;
        };
        BacklashUsoFattori: {
            tipo: string;
            label: string;
            v: number;
            tolto?: boolean;
        };
        /** @description D665: la base di un oggetto smontato, da cui far partire un progetto. */
        BaseSaputa: {
            conoscenza_id: number;
            id: number;
            nome: string;
            rarita: string | null;
            numeri: string[];
            /** @description perché non la può ancora usare; vuoto = può */
            manca: string | null;
        };
        Battle: {
            id: number;
            name: string;
            version: number;
            active: boolean;
            encounter_id: number | null;
            state: components["schemas"]["BattleState"];
            mine: string[];
            master: boolean;
            can_undo: boolean;
            result?: components["schemas"]["BattleResult"];
            /** @description D354: il combattente (un PG del giocatore) con cui guarda; null per il Master o per chi non ha PG nello scontro. */
            come?: string | null;
            /** @description D354 passo 5: il PG con cui il Master guarda («guarda come»), se ne ha scelto uno */
            guarda_come?: components["schemas"]["Breve"] | null;
            /** @description Se chi guarda può dare i propri tiri (il Master sempre, un giocatore se la regola «Dadi del tavolo» è sì). */
            tiri_a_mano: boolean;
            /** @description D375: per id del padrone nello stato, i pet dei PG di chi legge (il Master: di tutti). */
            pet?: {
                [key: string]: components["schemas"]["PetDelPg"];
            };
            /** @description D714: per id del combattente, le copie su cui può usare un'abilità che agisce su un oggetto (solo chi ne ha una). */
            oggetti?: {
                [key: string]: components["schemas"]["CopiaDi"][];
            };
            /** @description D719: per id del combattente, che cosa ha aperto e che cosa può aprire */
            studio: {
                [key: string]: components["schemas"]["StudioScelte"];
            };
            /** @description D543: le richieste di incantesimo improvvisato aperte in questo scontro che chi legge vede (il Master tutte, un giocatore le sue). */
            improvvisati?: components["schemas"]["ImprovvisatoInAttesa"][];
        };
        BattleCandidates: {
            encounters: components["schemas"]["BattleCandidatesEncounters"][];
            /** @description `status` = ciò che il PG ha già addosso, con la durata che resta: entra nello scontro con lui */
            characters: components["schemas"]["BattleCandidatesCharacters"][];
            /** @description D68: ciò che ogni specie del Bestiario propone a una riga di creature, e la scala delle rarità */
            bestiario: components["schemas"]["SpecieProposta"][];
            rarita: components["schemas"]["BattleCandidatesRarita"][];
            /** @description D508: i PNG dell'archivio, che entrano per id con la loro scheda */
            npcs?: components["schemas"]["BattleCandidatesNpcs"][];
        };
        BattleCandidatesCharacters: {
            id: number;
            name: string;
            level: number;
            classe: string;
            abilities: number;
            /** @description D406: al tavolo in questa sessione (vero anche se la sessione non lo dice) */
            presente?: boolean;
            status?: components["schemas"]["BattleCandidatesCharactersStatus"][];
        };
        BattleCandidatesCharactersStatus: {
            id: number;
            nome: string;
            polarita: components["schemas"]["Polarita"];
            durata_s: number | null;
            turni: number;
            stack: number;
            visibile: boolean;
        };
        BattleCandidatesEncounters: {
            id: number;
            name: string;
            summary: string;
            party: number[];
            creatures: number;
        };
        BattleCandidatesNpcs: {
            id: number;
            name: string;
            level: number;
            /** @description D590: il PNG che ha il corpo; lui stesso se non è una personalità di un altro */
            corpo_id?: number;
        };
        BattleCandidatesRarita: {
            chiave: string;
            nome: string;
            grado: number;
        };
        BattlePreview: {
            paradigma?: components["schemas"]["ParadigmCheck"] | null;
            passi: string[];
            richieste: components["schemas"]["RollRequestSpec"][];
            stima: {
                [key: string]: {
                    [key: string]: [
                        number,
                        number
                    ];
                };
            };
            eventi: components["schemas"]["LogLine"][];
            reazioni: components["schemas"]["WaitingCandidati"][];
            /** @description D506: per bersaglio, la probabilità di colpirlo (la soglia del d100 del motore), sempre accanto al danno. */
            colpire?: {
                [key: string]: number;
            };
            /** @description D555: per bersaglio, la probabilità di un critico (la soglia del d100 del critico), accanto a quella di colpire. */
            critico?: {
                [key: string]: number;
            };
        };
        BattleResult: {
            /** @enum {string} */
            esito: "ok" | "reazione";
            eventi: components["schemas"]["LogLine"][];
            passi: string[];
            tiri: {
                [key: string]: number;
            };
            finestra?: components["schemas"]["Waiting"] | null;
            tiri_a_mano: string[];
        };
        BattleState: {
            round: number;
            turno: number;
            ordine: string[];
            combattenti: {
                [key: string]: components["schemas"]["Combatant"];
            };
            campo: components["schemas"]["BattleStateCampo"][];
            in_attesa: components["schemas"]["Waiting"][];
            registro: components["schemas"]["LogLine"][];
            codici_risorse: {
                [key: string]: number;
            };
            strutturato: boolean;
            cadute?: components["schemas"]["BattleStateCadute"][];
        };
        BattleStateCadute: {
            r: number;
            ev: string;
            chi: string;
            da?: string;
        };
        BattleStateCampo: {
            nome: string;
            turni: number;
            fonte: string;
            lato: components["schemas"]["Side"];
        };
        BattleTargets: {
            /** @description D224: i combattenti che l'incantesimo improvvisato (D401) può scegliere adesso come bersaglio, per id, dal suo primo effetto; li calcola il motore (`bersagli_possibili`). */
            bersagli: string[];
            /** @description D725: fra i `bersagli`, quelli fuori portata: si possono scegliere lo stesso. */
            fuori_portata: string[];
        };
        /** @enum {string} */
        BersaglioMod: "statistica" | "derivata" | "risorsa_max" | "potenza" | "usi_ricarica" | "costo" | "intensita_status" | "contributo" | "rischio_backlash" | "tempo_lancio" | "rigenerazione";
        BersaglioNome: {
            tipo: "" | components["schemas"]["TipoBersaglio"];
            id: number | null;
            nome: string;
            nascosto?: boolean;
        };
        /** @enum {string} */
        BersaglioScala: "png" | "dio" | "organizzazione" | "affinita";
        BloccoRoutine: {
            routine_id: number;
            nome: string;
            inizio: number;
            fine: number;
            stato: components["schemas"]["StatoRoutine"];
            /** @description la routine che prevale in questo blocco (D390) */
            superata_da: components["schemas"]["Breve"] | null;
        };
        Board: {
            campaign: components["schemas"]["BoardCampaign"] | null;
            party: components["schemas"]["BoardPc"][];
            npcs: components["schemas"]["Npc"][];
            encounters: components["schemas"]["BoardEncounter"][];
            active_encounter_id: number | null;
            library: components["schemas"]["ForgeEntry"][];
            counts: {
                [key: string]: number;
            };
            log: components["schemas"]["BoardLog"][];
        };
        BoardCampaign: {
            name: string;
            session: number;
            master_name: string;
        };
        BoardEncounter: {
            id: number;
            kind: components["schemas"]["ForgeKind"];
            name: string;
            summary: string;
            data: components["schemas"]["Draft"];
            assigned_to: number | null;
            assigned_name: string | null;
            npc_id: number | null;
            /** @description Skill, incantesimi e miracoli: la definizione nel catalogo delle abilità (Mondo → Abilità). */
            abilita_id?: number | null;
            /** @description Oggetti (pacchetto C): la definizione nel catalogo degli oggetti (Mondo → Catalogo → Oggetti). */
            oggetto_id?: number | null;
            closed: components["schemas"]["EncounterClosed"] | null;
            session: number | null;
            created_at: string;
            titolo_id: number | null;
            classe_id: number | null;
            razza_id: number | null;
            live: components["schemas"]["BoardEncounterLive"];
            creatures: components["schemas"]["LiveCreature"][];
            /** @description vuoto finché l'incontro non è stato avviato */
            esemplari: components["schemas"]["EsemplareIncontro"][];
        };
        BoardEncounterLive: {
            active?: boolean;
            turn?: number;
        };
        BoardLog: {
            at: string;
            text: string;
            entry_id: number;
            kind: components["schemas"]["ForgeKind"];
        };
        BoardPc: {
            id: number;
            name: string;
            classe: string;
            owner_name: string;
            level: number;
            exp_pct: number;
            power_rank: string;
            resources: {
                [key: string]: number;
            };
            maxes: {
                [key: string]: number;
            };
            dead: boolean;
            /** @description le risorse che possiede, per id del catalogo: per la rettifica del Master (D225) */
            risorse: components["schemas"]["BoardPcRisorse"][];
            /** @description gli status che ha addosso, anche quelli nascosti al giocatore (`visibile: false`) */
            status: components["schemas"]["BoardPcStatus"][];
            presente: boolean;
        };
        BoardPcRisorse: {
            id: number;
            codice: string;
            cur: number;
            max: number;
        };
        BoardPcStatus: {
            id: number | null;
            nome: string;
            polarita: components["schemas"]["Polarita"];
            durata_s: number | null;
            turni: number;
            stack: number;
            visibile: boolean;
        };
        BottinoDisponibile: {
            istanza_id: number;
            oggetto_id: number;
            nome: string;
            quantita: number;
            da: components["schemas"]["BottinoDisponibileDa"];
        };
        BottinoDisponibileDa: {
            cid: string;
            nome: string;
            creatura_id: number;
        };
        /** @description D553: un oggetto del bottino dell'incontro della Forgia. */
        BottinoIncontro: {
            oggetto_id: number;
            nome: string;
            quantita: number;
        };
        BozzaImprovvisata: {
            nome: string;
            descrizione?: string;
            sfere: number[];
            mech: components["schemas"]["Mech"];
            /** @description Gli incantesimi fusi (D402) e i visti imitati (D403), per id. */
            fonti?: number[];
            visti?: number[];
            livello_lancio: number | null;
            livello_da_confermare: boolean;
            mech_testo?: string;
            /** @description D446: le fonti (in ordine), le parti con le opzioni, le scelte che valgono, quante fonti si fondono al massimo. */
            sorgenti?: components["schemas"]["BozzaImprovvisataSorgenti"][];
            parti?: components["schemas"]["ParteFusione"][];
            scelte?: {
                [key: string]: components["schemas"]["ValoreParte"];
            };
            fonti_massime?: number;
            avviso?: string;
        };
        BozzaImprovvisataSorgenti: {
            indice: number;
            /** @enum {string} */
            tipo: "fonte" | "visto";
            id: number;
            nome: string;
            livello: number | null;
        };
        BozzaRamo: {
            nome: string;
            descrizione: string;
            deriva_da_id: number;
            categoria_id: number | null;
            fonte: components["schemas"]["FonteDelRamo"];
            concessione: components["schemas"]["ContenutoRamoConcessione"];
        };
        Breve: {
            id: number;
            nome: string;
        };
        CalendariLunaEsito: {
            ora: number;
            lune: components["schemas"]["LunaAllOra"][];
        };
        CalendarioApi: {
            id: number;
            nome: string;
            /** @description secondi del calendario per secondo di gioco (Aethermoor 1/1, il mondo reale 1/3) */
            rapporto: components["schemas"]["CalendarioRapporto"];
            /** @description la data all'apertura dell'MMO: l'anno, il giorno dell'anno (da 0), i secondi del giorno */
            inizio: components["schemas"]["CalendarioInizio"];
            settimana_scarto: number;
            mesi: components["schemas"]["CalendarioMesi"][];
            settimana: components["schemas"]["Breve"][];
            /** @description `all_anno` escluso: l'anno in cui comincia l'era dopo (null = ancora aperta) */
            ere: components["schemas"]["CalendarioEre"][];
            principale: boolean;
            descrizione: string | null;
            archiviato: boolean;
            apertura: components["schemas"]["DataCalendario"];
            lune?: components["schemas"]["Luna"][];
        };
        CalendarioEre: {
            id: number;
            nome: string;
            dall_anno: number;
            all_anno: number | null;
        };
        CalendarioInizio: {
            anno: number;
            giorno: number;
            secondi: number;
        };
        CalendarioMesi: {
            id: number;
            nome: string;
            giorni: number;
        };
        CalendarioRapporto: {
            num: number;
            den: number;
        };
        /**
         * @description D335, scelta 4281: un cambio di reputazione della chiusura, come lo scrive il resoconto: da quale finale o
         *     obiettivo (`da`), verso chi (`verso`: il tipo, o «committente»), di quanto, e per ogni PG il bersaglio, il
         *     valore nuovo e la fascia; `note` se non è cambiata (il committente non è un PNG, il bersaglio non c'è più).
         */
        CambioReputazione: {
            verso: string;
            da: string;
            valore: number;
            a: components["schemas"]["CambioReputazioneA"][];
            note: string[];
        };
        CambioReputazioneA: {
            pg: components["schemas"]["Breve"];
            bersaglio: components["schemas"]["ResocontoIncassano"];
            valore: number;
            fascia: string;
        };
        /** @description D504, D516: la campagna come la manda `GET /api/table/campagna` */
        Campagna: {
            nome: string;
            mondo: string | null;
        };
        /** @description La campagna. Le quest non ci sono più (D244, revisione 0060): le missioni sono entità (/api/missioni). */
        Campaign: {
            id: number;
            name: string;
            session: number;
            master_name: string;
        };
        /** @description Valore composto con lo strato che l'ha deciso, il file e la riga, il commento FONTE/PROPOSTA. */
        Campo: {
            valore: unknown;
            da: string;
            dove: string;
            nota: string;
            prima?: unknown;
            sposta?: number;
        };
        /** @description D717: un campo della visione ("" = tutto) e il grado con cui si mostra a chi ha messo lo status. */
        CampoMostrato: {
            campo: string;
            grado: number;
        };
        CatalogoAbilita: {
            /** @description L'abilità o la categoria appena creata o modificata. */
            id?: number;
            abilita: components["schemas"]["AbilitaDef"][];
            categorie: components["schemas"]["CategoriaSkill"][];
            tipi: components["schemas"]["CatalogoAbilitaTipi"][];
            sfere: components["schemas"]["CatalogoAbilitaSfere"][];
            dei: components["schemas"]["CatalogoAbilitaDei"][];
            /** @description D697: le rarità fra cui dire quanto vale un'abilità in un'opera */
            rarita: components["schemas"]["Breve"][];
            x_predefinito: number;
            /** @description D83: i flag di comportamento che una passiva può portare. */
            flag?: components["schemas"]["CatalogoAbilitaFlag"][];
            /** @description D67: ciò che l'editor propone per `c`, e per quali gradi e Fedi il server mostra l'anteprima della potenza. */
            potenza_c_predefinita?: number;
            anteprima_potenza?: components["schemas"]["CatalogoAbilitaAnteprimaPotenza"];
            /** @description D121: quale dato chiede ogni comportamento (null = solo uno status lo sa) e fra che cosa si sceglie. */
            dati_richiesti?: {
                [key: string]: components["schemas"]["TipoDatoAbilita"] | null;
            };
            /** @description D127: i comportamenti che infliggono danno chiedono un tipo di danno solo. */
            un_solo?: string[];
            tipi_danno?: components["schemas"]["CatalogoAbilitaTipiDanno"][];
            statistiche?: components["schemas"]["CatalogoAbilitaStatistiche"][];
            derivate?: components["schemas"]["CatalogoAbilitaDerivate"][];
            /** @description D372: i campi della visione e i gradi fra cui scelgono percepire e celare. */
            campi_visione?: components["schemas"]["CatalogoAbilitaFlag"][];
            gradi_visione?: components["schemas"]["CatalogoAbilitaGradiVisione"][];
            /** @description D120, D122: gli status fra cui scegliere. D132: `concede` = lo status concede qualcosa (suo o ereditato): come effetto aggiunto non lo trasmette, e l'editor lo dice con `avviso_aggiunta`. */
            status?: components["schemas"]["CatalogoAbilitaStatus"][];
            avviso_aggiunta?: string;
            /** @description D121: le abilità con un comportamento senza il suo dato (non agiscono finché non lo scegli). */
            senza_dato?: components["schemas"]["CatalogoAbilitaSenzaDato"][];
            ogni_tipo: components["schemas"]["CatalogoAbilitaOgniTipo"];
        };
        CatalogoAbilitaAnteprimaPotenza: {
            gradi: number[];
            fedi: number[];
        };
        CatalogoAbilitaDei: {
            id: number;
            nome: string;
            dominio: string;
            archiviata: boolean;
        };
        CatalogoAbilitaDerivate: {
            key: string;
            nome: string;
        };
        CatalogoAbilitaFlag: {
            v: string;
            nome: string;
        };
        CatalogoAbilitaGradiVisione: {
            v: number;
            nome: string;
        };
        CatalogoAbilitaOgniTipo: {
            rif: string;
            per: string[];
        };
        CatalogoAbilitaSenzaDato: {
            id: number;
            nome: string;
            comportamento: string;
        };
        CatalogoAbilitaSfere: {
            id: number;
            codice: string;
            nome: string;
            archiviata: boolean;
        };
        CatalogoAbilitaStatistiche: {
            id: number;
            nome: string;
            archiviata: boolean;
        };
        CatalogoAbilitaStatus: {
            id: number;
            nome: string;
            archiviata: boolean;
            concede?: boolean;
        };
        CatalogoAbilitaTipi: {
            key: components["schemas"]["TipoAbilita"];
            nome: string;
        };
        CatalogoAbilitaTipiDanno: {
            rif: string;
            nome: string;
            origine: string;
            archiviata: boolean;
        };
        CatalogoDaCompletareEsito: {
            righe: components["schemas"]["RigaDaCompletare"][];
        };
        CatalogoDominiNuovoEsito: {
            id: number;
            /** @description ciò che una modifica di un dio ha fatto ai suoi devoti (ciò che è stato consegnato) */
            note?: string[];
            sfere: components["schemas"]["SferaDef"][];
            domini: components["schemas"]["DominioDef"][];
            dei: components["schemas"]["DioDef"][];
            /** @description D157: da quale dominio deriva un dio nuovo se il Master non lo cambia («Luce», se c'è e non è archiviata; altrimenti un'altra radice non archiviata; `null` = da nessuno). */
            dominio_di_partenza: number | null;
            /** @description D137: ciò che l'editor di un dio può concedere e le statistiche fra cui sceglie */
            concedibili: components["schemas"]["Concedibili"];
            statistiche_catalogo: components["schemas"]["StatisticaScelta"][];
            giudizi: components["schemas"]["SezMagiaGiudizi"][];
            nature: components["schemas"]["SezMagiaNature"][];
        };
        CatalogoInBloccoModificaEsito: {
            cambiati: number;
            nomi: string[];
            testo: string;
        };
        CatalogoMonetaDiContoScrittoEsito: {
            moneta: components["schemas"]["MonetaDiContoMoneta"] | null;
            categoria: components["schemas"]["Breve"] | null;
            /** @description D327: le valute che i menu propongono (gli oggetti della categoria delle monete e sotto). */
            valute: components["schemas"]["MonetaDiContoValute"][];
            note: string[];
        };
        CatalogoPng: {
            ruoli: components["schemas"]["StratoScelta"][];
            eta: components["schemas"]["StratoScelta"][];
            razze: components["schemas"]["StratoScelta"][];
            regni: components["schemas"]["StratoScelta"][];
            insediamenti: components["schemas"]["StratoScelta"][];
            zone: components["schemas"]["CatalogoPngZone"][];
            modello_numeri: string;
            /** @description D535: le parole dell'affinità, dalla scala «affinita» del catalogo */
            fasce_affinita: components["schemas"]["Fascia"][];
        };
        CatalogoPngZone: {
            id: number | null;
            chiave: string;
            nome: string;
            descrizione?: string | null;
            eredita_id?: number | null;
            preset_id?: number | null;
            regno: string;
            insediamento: string;
        };
        CatalogoVoci: {
            [key: string]: components["schemas"]["VoceMech"];
        };
        CategoriaGiro: {
            id: number;
            nome: string;
            /** @description valore al giorno per un luogo della taglia di riferimento; vuoto = non è di mercato */
            giro: number | null;
        };
        CategoriaOggetto: {
            id: number;
            nome: string;
            descrizione: string;
            alias: string[];
            /** @description gli id delle categorie sotto cui sta (D160: anche più d'una); vuoto = macro categoria */
            genitori: number[];
            /** @description quante sotto categorie ha; quante definizioni la indicano direttamente */
            figli: number;
            oggetti: number;
            archiviata: boolean;
        };
        CategoriaSkill: {
            id: number;
            nome: string;
            descrizione: string;
            /** @description D535: come si ottiene il Grado I di una skill di questa categoria (vuoto = nessuna proposta) */
            primo_grado: string;
            alias: string[];
            archiviata: boolean;
            skill: number;
        };
        /** @enum {string} */
        CausaMovimento: "master" | "giocatore" | "offerta" | "ricompensa" | "missione" | "concessione" | "uso" | "richiesta" | "forgia" | "scambio" | "rettifica" | "lavoro";
        Character: {
            id: number;
            owner_id: number;
            owner_name: string;
            name: string;
            /** @description Il nome della classe attuale, letto dal catalogo (passo 11); "" se non ha classi del catalogo. */
            classe: string;
            /** @description Le classi del catalogo che ha acquisito, dalla prima: l'ultima è la classe attuale. */
            classi: components["schemas"]["ClassePosseduta"][];
            /** @description La razza del catalogo (null finché il Master non la sceglie). */
            razza: components["schemas"]["RazzaPosseduta"] | null;
            /** @description D554: i cambi di razza, dal più recente, con i nomi di allora. */
            razza_storia: components["schemas"]["RazzaCambio"][];
            level: number;
            exp_pct: number;
            /** @description D291, D298 (revisione 0067): il regno di partenza (un'indicazione) e la cittadinanza, regni per id */
            regno_di_partenza: components["schemas"]["RegnoBreve"] | null;
            /** @description D527: il luogo da cui è partito chi non è partito da un regno */
            luogo_di_partenza: components["schemas"]["Breve"] | null;
            cittadinanza: components["schemas"]["RegnoBreve"] | null;
            pvp: components["schemas"]["Pvp"];
            gilda: components["schemas"]["CharacterGilda"];
            profile: components["schemas"]["Profile"];
            stats: components["schemas"]["StatRow"][];
            /** @description D398: il grado della skill con il flag «nucleo_magico» (in lettura; non si scrive più) */
            magia: components["schemas"]["CharacterMagia"];
            resources: components["schemas"]["Resources"];
            risorse: components["schemas"]["OwnedResource"][];
            /** @description Gli status che il personaggio ha addosso, dentro e fuori dagli scontri (li cambia solo il Master). */
            status: components["schemas"]["StatusAddosso"][];
            /** @description Le abilità del catalogo che il personaggio conosce (passo 7b): un albero già ordinato, con l'abilità effettiva di ogni nodo. */
            abilita: components["schemas"]["AbilitaConosciuta"][];
            /** @description Gli insight applicati (D88): ciò che il programma ha dato da solo quando il personaggio ha ricevuto di nuovo un'abilità che aveva già. */
            insight?: components["schemas"]["Insight"][];
            /** @description I titoli del catalogo che possiede (passo 9): nome, rarità, bonus e concessioni letti adesso dal catalogo. */
            titoli: components["schemas"]["TitoloPosseduto"][];
            /** @description I talenti del catalogo che possiede (passo 10), ognuno con la rarità a cui lo possiede. */
            talenti: components["schemas"]["TalentoPosseduto"][];
            /** @description D137: gli dei di cui è devoto, con ciò che ognuno dà. */
            devozioni?: components["schemas"]["Devozione"][];
            /** @description D163: le copie degli oggetti che porta */
            oggetti: components["schemas"]["IstanzaOggetto"][];
            /** @description D344, D350: gli esemplari legati al PG e il suo controllo */
            famigli: components["schemas"]["Famigli"];
            /** @description D341: gli status del ramo «Maledizione» che ha addosso (le nascoste solo al Master, D53) */
            maledizioni: components["schemas"]["Maledizione"][];
            reputation: components["schemas"]["RigaReputazione"][];
            combat: components["schemas"]["Combat"];
            /** @description D532: una capacità concessa lo fa agire fuori dallo scontro mentre vi combatte. */
            ubiquita: boolean;
            death?: components["schemas"]["Death"] | null;
            derived: components["schemas"]["Derived"][];
            totals: {
                [key: string]: number;
            };
            free_points: components["schemas"]["CharacterFreePoints"];
            power_rank: string;
            next_talent_level: number | null;
        };
        CharacterFreePoints: {
            total: number;
            used: number;
            left: number;
        };
        CharacterGilda: {
            nome: string;
            ruolo: string;
        };
        CharacterMagia: {
            nucleo: number;
        };
        CharacterSummary: {
            id: number;
            owner_id: number;
            owner_name: string;
            name: string;
            classe: string;
            level: number;
            exp_pct: number;
            /** @description D291, D298 (revisione 0067): il regno di partenza (un'indicazione) e la cittadinanza, regni per id */
            regno_di_partenza: components["schemas"]["RegnoBreve"] | null;
            /** @description D527: il luogo da cui è partito chi non è partito da un regno */
            luogo_di_partenza: components["schemas"]["Breve"] | null;
            cittadinanza: components["schemas"]["RegnoBreve"] | null;
            pvp: components["schemas"]["Pvp"];
            gilda: components["schemas"]["CharacterGilda"];
            power_rank: string;
            hp: number;
            hp_max: number;
        };
        CharactersAbilitaAnteprimaNuovoEsito: {
            stima: {
                [key: string]: {
                    [key: string]: number[];
                };
            };
            passi: string[];
            richieste: components["schemas"]["RollRequestSpec"][];
            colpire: number | null;
            costo: string;
            costo_valore: number;
            paradigma: components["schemas"]["CharactersAbilitaAnteprimaNuovoEsitoParadigma"];
        };
        CharactersAbilitaAnteprimaNuovoEsitoParadigma: {
            alberi: components["schemas"]["CharactersAbilitaAnteprimaNuovoEsitoParadigmaAlberi"][];
            grado: number;
            efficacia: number;
            livello_lancio: number | null;
            overcast: boolean;
            note: string[];
            livello_costo: number | null;
            costo_fattore: number;
            tempo_lancio: number | null;
            grado_lancio: null;
        };
        CharactersAbilitaAnteprimaNuovoEsitoParadigmaAlberi: {
            sfera_id: number | null;
            sfera: string | null;
            nodi: number[];
            nomi: string[];
            grado: number;
        };
        CharactersAbilitaEsito: {
            abilita: components["schemas"]["AbilitaGesto"][];
            bersagli: components["schemas"]["CharactersAbilitaEsitoBersagli"];
        };
        CharactersAbilitaEsitoBersagli: {
            pg: components["schemas"]["Breve"][];
            creature: components["schemas"]["CharactersAbilitaEsitoBersagliCreature"][];
        };
        CharactersAbilitaEsitoBersagliCreature: {
            id: number;
            nome: string;
            hp: number;
            max: number;
        };
        CharactersAbilitaRiapprendiNuovoEsito: {
            character: components["schemas"]["Character"];
            istanza_id: number;
        };
        CharactersInsightRiapprendiNuovoEsito: {
            istanza_id: number;
            character: components["schemas"]["Character"];
        };
        CharactersOggettiDestinatariEsito: {
            pg: components["schemas"]["Breve"][];
        };
        CharactersOggettiIndossaNuovoEsito: {
            character: components["schemas"]["Character"];
            tolte: number[];
            note: string[];
        };
        CharactersOggettiTogliNuovoEsito: {
            character: components["schemas"]["Character"];
            note: string[];
        };
        ChiLavora: {
            tipo: components["schemas"]["TipoPortatore"];
            id: number;
            nome: string;
        };
        /** @description Chi siede, chi tiene, chi amministra: di un PNG solo il nome (il server non manda l'id). */
        ChiPubblico: {
            tipo: components["schemas"]["TipoPortatore"] | ("regno" | "seggio");
            id?: number | null;
            nome: string;
            nascosto?: boolean;
        };
        /**
         * @description Una classe che si può scegliere creando un personaggio. `equip` = i nomi degli oggetti che concede: il suo
         *     equipaggiamento iniziale, una concessione di oggetti come le altre (D170).
         */
        ClasseCreazione: {
            ruolo: string;
            atmosfera: string;
            adatto_a: string;
            colore: string;
            icona: string;
            id: number;
            nome: string;
            descrizione: string;
            equip: string[];
            concede: string[];
        };
        ClasseDef: {
            ruolo: string;
            atmosfera: string;
            adatto_a: string;
            colore: string;
            icona: string;
            id: number;
            nome: string;
            descrizione: string;
            parent_id: number | null;
            madre: string | null;
            rarita: string | null;
            rarita_id?: number | null;
            rarita_nome: string;
            /** @description si può scegliere creando un personaggio: una proprietà della classe, come la rarità (D83) */
            scelta_creazione: boolean;
            alias: string[];
            stato: string;
            abbozzo: boolean;
            archiviata: boolean;
            /** @description D113 §3: le statistiche che dà */
            statistiche: components["schemas"]["StatisticaFonte"][];
            concessioni: components["schemas"]["Concessione"][];
            /** @description ciò che la classe ha perché lo hanno le sue madri: le sole concessioni e statistiche vincolate */
            ereditati: components["schemas"]["ClasseDefEreditati"];
            possessori: components["schemas"]["Possessore"][];
        };
        ClasseDefEreditati: {
            concessioni: components["schemas"]["Concessione"][];
            statistiche?: components["schemas"]["StatisticaFonte"][];
        };
        /** @description Una classe acquisita dal personaggio (`Character.classi`): l'ultima è la classe attuale. */
        ClassePosseduta: {
            id: number;
            classe_id: number;
            nome: string;
            descrizione: string;
            parent_id: number | null;
            madre: string | null;
            rarita: string | null;
            rarita_id?: number | null;
            rarita_nome: string;
            archiviata: boolean;
            livello_ottenuta: number;
            acquisita_at: string;
            attuale: boolean;
            statistiche?: components["schemas"]["StatisticaFonte"][];
            concessioni: components["schemas"]["Concessione"][];
        };
        ClasseScelta: {
            id: number;
            nome: string;
            madre: string | null;
            alias: string[];
        };
        ClassiPgNuovoEsito: {
            character: components["schemas"]["Character"];
            note: string[];
            creata?: boolean;
            classe_id: number;
        };
        ClassiPngNuovoEsito: {
            npc: components["schemas"]["Npc"];
            note: string[];
            creata?: boolean;
            classe_id: number;
        };
        Combat: {
            position: string;
            turn: number;
            /** @description Le ricariche in corso. Quelle di un'abilità del catalogo portano `abilita_id` (D86: la ricarica è dell'abilità, una sola per tutte le sue istanze) e il tempo di gioco che manca (`secondi`); `lunga` = non è in turni di scontro (ore, giorni, mesi, anni: D73) e «Nuovo scontro» non la svuota. Senza `abilita_id` è un promemoria scritto a mano prima del catalogo. `usi` = gli usi già fatti da quando la ricarica è partita (D96), per quelle delle abilità del catalogo. */
            cooldowns: components["schemas"]["CombatCooldowns"][];
            log: string[];
            /** @description Ora ISO di ogni riga di `log` (parallelo dalla fine; "" = riga senza ora). */
            log_at?: string[];
            /** @description D511: l'ora del mondo di ogni riga di `log` (parallelo dalla fine; null = riga di prima, senza). */
            log_gioco?: (number | string | null)[];
        };
        CombatAbility: {
            /** @description La chiave con cui l'abilità si indica al server: `ist:<id>` per quelle del catalogo, il nome per l'attacco base. */
            id: string;
            /** @description La chiave con cui si leggono ricarica e usi dell'abilità (D86): è dell'abilità, la stessa per tutte le sue istanze (`voce:<id>`). Per ciò che non viene dal catalogo coincide con `id`. */
            uso?: string;
            /** @description L'istanza del catalogo (`pg_abilita`); null per l'attacco base e le passive di talenti e titoli. */
            istanza_id?: number | null;
            abilita_id?: number | null;
            /** @description Gli alberi fra cui scegliere il nodo con cui eseguirla (solo le abilità del catalogo). */
            paradigma?: components["schemas"]["ParadigmTree"][];
            /** @description Il livello di lancio dell'incantesimo, se il catalogo lo indica: sotto quel grado il lancio è overcast. */
            livello_lancio?: number | null;
            nome: string;
            grado: number | null;
            tipo: components["schemas"]["MechKind"];
            timing: components["schemas"]["MechTiming"];
            azione: components["schemas"]["MechActionSlot"];
            durata: components["schemas"]["MechDuration"];
            etichette: string[];
            costi: components["schemas"]["MechCost"][];
            cd: components["schemas"]["CombatAbilityCd"];
            bersaglio: components["schemas"]["MechTarget"] | null;
            /** @description D224: i combattenti che l'abilità può scegliere adesso come bersaglio, per id, dal primo effetto (come `bersaglio`; vuoto se va su chi la usa). Li calcola il motore (`bersagli_possibili`), il client non li ricalcola. Comprende gli alleati inermi per una cura (D399). */
            bersagli?: string[];
            /** @description D725: fra i `bersagli`, quelli che il primo effetto non raggiunge da dove sono i due (un colpo in mischia su chi è lontano). Si possono scegliere lo stesso: giudica il Master. */
            fuori_portata?: string[];
            /** @description Solo per chi ha una ricarica (D86, D96): quante volte si usa per ricarica e quante ne restano adesso. La ricarica parte dal primo uso; finché restano usi l'abilità si usa anche mentre scorre. */
            usi_per_ricarica?: number;
            usi_disponibili?: number;
            descrizione: string;
            base: boolean;
            /** @description Senza meccanica: si paga il costo e l'effetto (testo) lo applica il Master */
            testo?: boolean;
            /** @description D714: si usa su un oggetto che chi agisce ha con sé */
            su_oggetto?: boolean;
            /** @description D506: l'uso di un oggetto (si fa dal comando «Oggetti»: costa l'azione e la copia, non il Mana). */
            oggetto?: boolean;
        };
        CombatAbilityCd: {
            valore: number;
            unita: string;
        };
        CombatCooldowns: {
            name: string;
            turns: number;
            abilita_id?: number;
            secondi?: number;
            lunga?: boolean;
            usi?: number;
        };
        Combatant: {
            id: string;
            nome: string;
            rif: string;
            lato: components["schemas"]["Side"];
            vivo: boolean;
            tipo: string;
            taglia: string;
            /** @description L'esemplare salvato dietro una creatura (D224); null per PG, PNG, evocazioni e voci. */
            creatura_id?: number | null;
            /** @description D354: null = chi guarda non ne vede il valore (della vita, al minimo, vede `stato_vita`). */
            hp: number | null;
            hp_max: number | null;
            mp: number | null;
            mp_max: number | null;
            sp: number | null;
            sp_max: number | null;
            /** @description D371, D506: la vita a parole (il nome della fascia del Master, o «Inerme»), per chi non la vede esatta. */
            stato_vita?: string;
            /** @description D506: la barra a occhio (il mezzo della fascia della vita, dati del Master) per chi non vede i numeri. */
            vita_pct?: number;
            /** @description D354: i gradi (0 nulla … 4 intero) con cui chi guarda vede ogni campo; assente = vede tutto (il Master). */
            vista?: {
                [key: string]: number;
            };
            /** @description Le risorse che possiede, per id del catalogo (i PG; creature ed evocazioni di oggi non ne hanno). */
            risorse?: {
                [key: string]: components["schemas"]["CombatantResource"];
            };
            stat: {
                [key: string]: number;
            };
            posizione: string;
            iniziativa?: number | null;
            /** @description D503: il d20 del tiro d'iniziativa (il totale è `iniziativa`); assente per chi non l'ha tirato (un pet) */
            iniziativa_dado?: number | null;
            status: components["schemas"]["ActiveStatus"][];
            cooldown: {
                [key: string]: number;
            };
            usi: {
                [key: string]: number;
            };
            /** @description D73: le ricariche in tempo di gioco (ore, giorni, mesi, anni), per chiave d'uso dell'abilità: i secondi che mancano. */
            ricarica_lunga?: {
                [key: string]: number;
            };
            /** @description D96: gli usi già fatti nella ricarica che sta scorrendo, per chiave d'uso; quando finisce tornano tutti. */
            usi_ricarica?: {
                [key: string]: number;
            };
            /** @description `abilita` è la chiave dell'abilità, `nome` ciò che si mostra. */
            mantenuti: components["schemas"]["CombatantMantenuti"][];
            azioni: components["schemas"]["CombatantAzioni"];
            abilita: components["schemas"]["CombatAbility"][];
            evocazione?: components["schemas"]["CombatantEvocazione"];
            /** @description D437: può scegliere il grado a cui lanciare (fino al proprio); D439: può improvvisare una reazione. Capacità concesse. */
            frazionamento?: boolean;
            reazione_improvvisata?: boolean;
            /** @description D126: è uscito dallo scontro (fuga o uscita): non è più nell'ordine dei turni né insieme agli altri */
            uscito?: boolean;
            /** @description D348: un pet in campo, l'id del suo padrone nello stato (lo comanda il giocatore del padrone). */
            padrone?: string;
            arma: number[] | null;
            resistenze?: {
                [key: string]: number;
            };
            contatori: {
                [key: string]: number;
            };
            storico: components["schemas"]["CombatantStorico"][];
            tetti?: {
                [key: string]: number;
            };
            portatore?: {
                [key: string]: number;
            };
            arma_regola?: {
                [key: string]: string | number | boolean;
            };
            passive_spese?: {
                [key: string]: components["schemas"]["CombatantPassiveSpeseVoce"];
            };
            lancio_doppio?: boolean;
            /** @description D679: la parte di attacco che si somma al prossimo turno. */
            attacchi_resto?: number;
            rarita?: string;
            specie_id?: number;
            usi_max?: {
                [key: string]: number;
            };
            morto?: boolean;
            privo_di_sensi?: boolean;
        };
        CombatantAzioni: {
            principale: number;
            bonus: number;
            reazione: number;
            /** @description D679: i colpi d'arma in più che restano in questo turno; assente = nessuno. */
            attacco?: number;
            /** @description D679: i colpi d'arma in più che avrà al prossimo turno, se niente cambia. */
            attacco_prossimo?: number;
        };
        CombatantEvocazione: {
            fonte: string;
            turni: number;
        };
        CombatantMantenuti: {
            abilita: string;
            nome?: string;
            turni: number;
            bersagli: string[];
            resta: number;
        };
        CombatantPassiveSpeseVoce: {
            scudo: number;
        };
        /**
         * @description Una risorsa posseduta da un combattente. Per le tre di sistema il valore sta nei campi `hp`/`mp`/`sp` del
         *     combattente (`campo`); per le altre qui, in `att` e `max`. `regen` = quanto recupera a fine turno.
         */
        CombatantResource: {
            id: number;
            codice: string;
            nome: string;
            colore: string;
            campo: ("hp" | "mp" | "sp") | null;
            aspetto?: components["schemas"]["ResourceLook"];
            att?: number;
            max?: number;
            regen: components["schemas"]["CombatantResourceRegen"] | null;
            vista?: string;
        };
        CombatantResourceRegen: {
            ogni: number;
            quanto: number;
        };
        /** @description Ciò che è successo a un combattente (`engine.remember`): il round, l'evento e i dati di quell'evento. */
        CombatantStorico: {
            r: number;
            ev: string;
            /** @description «colpisce», «uccide»: il cid di chi lo subisce */
            a?: string;
            /** @description «colpito», «stordito», «muore»: il cid di chi l'ha fatto */
            da?: string;
            /** @description «colpito», «colpisce»: il danno passato */
            n?: number;
            /** @description «status»: lo status arrivato */
            nome?: string;
            /** @description «lancio»: la chiave dell'abilità */
            ab?: string;
            /** @description «lancio»: le voci dell'abilità nel catalogo */
            voce?: number[] | number | null;
            /** @description «lancio»: i cid dei bersagli */
            bersagli?: string[];
            /** @description «lancio»: le etichette dell'abilità */
            tags?: string[];
        };
        Combattimento: {
            combatte: boolean | null;
            nota?: string;
            vita?: number;
            danno?: number;
            mana?: number;
            stamina?: number;
            formula_vita?: string;
            formula_danno?: string;
            modello?: string;
            livello?: number;
            taglia?: string;
            rarita?: string;
            addestramento?: string;
            abilita?: number[] | null;
            rango?: string;
        };
        /** @description D122: `risultato` null = i due status si tolgono e non nasce nulla. */
        Combinazione: {
            id: number;
            a: number;
            b: number;
            risultato: number | null;
            a_nome: string | null;
            b_nome: string | null;
            risultato_nome: string | null;
        };
        CompagnoPossibile: {
            portatore_id: number;
            nome: string;
            png: boolean;
        };
        /** @description D711: chi caccia con il PG; un PNG c'è e basta, per un PG risponde il suo giocatore */
        CompagnoRoutine: {
            portatore_id: number;
            nome: string;
            png: boolean;
            risposta: components["schemas"]["RispostaCompagno"];
        };
        Comparsa: {
            /** @constant */
            dettaglio: "comparsa";
            id: string;
            nome: string;
            /** @enum {string} */
            genere: "m" | "f";
            ruolo: string;
            razza: string;
            eta: string;
            livello: number;
            tratto: string;
            difetto: string;
            atteggiamento: components["schemas"]["Atteggiamento"];
            voce: string;
            provenienza: components["schemas"]["SchedaProvenienza"];
            per_id: components["schemas"]["ComparsaPerId"];
        };
        ComparsaPerId: {
            preset: number[];
            razza_id: number;
            spunti: (string | number)[][];
            abilita: unknown[];
        };
        CompatibilitaAbilita: {
            abilita_id: number;
            abilita_nome: string;
            altra_id: number;
            altra_nome: string;
            /** @enum {string} */
            legame: "gemelle" | "compatibili" | "diverse";
        };
        Composizione: {
            strati: {
                [key: string]: unknown;
            };
            campi: {
                [key: string]: components["schemas"]["Campo"];
            };
            elenchi: {
                [key: string]: components["schemas"]["VocePng"][];
            };
            atteggiamento: components["schemas"]["ComposizioneAtteggiamento"];
            canone: string[];
            motivo_richiesto: string[];
            avvisi: string[];
            errori: string[];
        };
        ComposizioneAtteggiamento: {
            frequenze: {
                [key: string]: number;
            };
            storia: components["schemas"]["ComposizioneAtteggiamentoStoria"][];
        };
        ComposizioneAtteggiamentoStoria: {
            valore?: unknown;
            da?: string;
            dove?: string;
            nota?: string;
            prima?: unknown;
            sposta?: {
                [key: string]: number;
            };
        };
        Computed: {
            [key: string]: unknown;
        };
        ConNota: {
            /** @description D275: la rarità è necessaria */
            id: number;
            titolo: string;
            rarita: string;
            rarita_id?: number;
            rarita_nome: string;
            livello_consigliato: number | null;
            descrizione: string | null;
            origine: components["schemas"]["EntitaM"];
            max_chiusure: number | null;
            max_per_titolare: number | null;
            pubblica: boolean;
            creata_at: string;
            chiusure: number;
            allegati: components["schemas"]["MissioneAllegati"][];
            obiettivi: components["schemas"]["Obiettivo"][];
            finali: components["schemas"]["Finale"][];
            partecipazioni: components["schemas"]["Partecipazione"][];
            conoscenza?: components["schemas"]["RigaConoscenza"][];
            concessioni?: components["schemas"]["Concessione"][];
            /** @description D509, solo il Master: le offerte da un PNG di questa missione, anche rifiutate e ritirate (dalla più nuova) */
            offerte_png?: components["schemas"]["OffertaPng"][];
            /** @description D525, solo per il giocatore: conosciuta solo per un rifiuto, ferma a com'era a quest'ora vera; null = adesso */
            ferma_al?: string | null;
            note?: string[];
        };
        Concedibili: {
            abilita: components["schemas"]["ConcedibiliAbilita"][];
            status: components["schemas"]["ConcedibiliStatus"][];
            /** @description D170: gli oggetti del catalogo, che si consegnano una volta con la quantità */
            oggetti?: components["schemas"]["ConcedibiliStatus"][];
        };
        ConcedibiliAbilita: {
            id: number;
            nome: string;
            tipo: string;
            x: number;
            archiviata: boolean;
        };
        ConcedibiliStatus: {
            id: number;
            nome: string;
            archiviata: boolean;
        };
        /**
         * @description Una concessione con i nomi letti dal catalogo. `testo` = la riga da leggere. `modificatori` = ciò che la passiva
         *     concessa cambia ai numeri (vuoto per tutto il resto): è lì che si legge un bonus della fonte. Sulla scheda di un
         *     personaggio una classe dice anche se la concessione viene da una classe madre (`ereditata`) e se vale adesso
         *     (`vale`).
         */
        Concessione: {
            id: number;
            fonte_id: number | null;
            oggetto_id: number;
            oggetto: string | null;
            oggetto_tipo: ("abilita" | "status" | "oggetto") | null;
            oggetto_sottotipo: string | null;
            archiviato: boolean;
            /** @description D164: quando vale (per una fonte che è un oggetto) */
            vale_se?: components["schemas"]["ValeSe"] | null;
            vincolata: boolean;
            parametri: components["schemas"]["ParametriConcessione"] | null;
            modificatori: components["schemas"]["Modificatore"][];
            testo: string;
            ereditata?: boolean;
            vale?: boolean;
            /** @description D90: quante volte al massimo uno stesso personaggio la riceve (vuoto = senza limite); `avviso` = ciò che il server segnala a chi scrive la fonte (uno status che consegna un'abilità senza limite) */
            limite_consegne?: number | null;
            avviso?: string | null;
            /** @description D703: vale solo per chi in quell'abilità ha il grado chiesto */
            se_abilita_id?: number | null;
            se_abilita?: string | null;
            se_grado_da?: number | null;
            se_grado_sotto?: number | null;
        };
        ConcessioniFonte: {
            fonte: components["schemas"]["ConcessioniFonteFonte"];
            /** @description gli stati in cui la fonte si detiene (un luogo: «vive», «si_trova»); vuoto per le altre */
            stati: components["schemas"]["ConcessioniFonteStati"][];
            /** @description come nasce una concessione nuova (risposta 1: un rango e un'attività vincolano, il resto consegna) */
            vincolata_proposta: boolean;
            concessioni: components["schemas"]["Concessione"][];
            concedibili: components["schemas"]["Concedibili"];
            note: string[];
        };
        ConcessioniFonteFonte: {
            tipo: components["schemas"]["TipoFonte"];
            id: number;
            nome: string;
            tipo_nome: string;
        };
        ConcessioniFonteStati: {
            vale_se: components["schemas"]["ValeSe"];
            nome: string;
        };
        ConfrontoPng: {
            ruolo: string;
            varianti: {
                [key: string]: components["schemas"]["ConfrontoPngVarianti"];
            };
            luogo: components["schemas"]["ConfrontoPngLuogo"];
        };
        ConfrontoPngLuogo: {
            regno: string;
            insediamento: string;
        };
        ConfrontoPngVarianti: {
            cambia: {
                [key: string]: {
                    [key: string]: unknown;
                };
            };
            errori: string[];
            motivo_richiesto: string[];
        };
        ConfrontoPorzioni: {
            a: components["schemas"]["ConfrontoPorzioniA"];
            b: components["schemas"]["ConfrontoPorzioniA"];
            adesso: components["schemas"]["DataLetta"];
            righe: components["schemas"]["ConfrontoPorzioniRighe"][];
        };
        ConfrontoPorzioniA: {
            porzione: components["schemas"]["Porzione"];
            voci: components["schemas"]["VoceCalendario"][];
            troncato: boolean;
        };
        ConfrontoPorzioniRighe: {
            entita: components["schemas"]["EntitaVoce"] | null;
            a: components["schemas"]["RigaRiepilogo"] | null;
            b: components["schemas"]["RigaRiepilogo"] | null;
            differenza: components["schemas"]["Differenza"];
        };
        Conosciute: {
            portatore: components["schemas"]["ConosciutePortatore"];
            abilita: components["schemas"]["AbilitaConosciuta"][];
            /** @description l'istanza o la particolarità appena creata o modificata */
            id?: number;
            /** @description informazioni per il Master dopo aver dato un'abilità (non blocchi) */
            avvisi?: string[];
            tolte?: number[];
            /** @description la richiesta di specializzazione nata perché l'abilità è arrivata al grado X */
            richiesta_id?: number;
            /** @description D89: che cosa è successo dando un avanzamento */
            avanzamento?: components["schemas"]["Avanzamento"];
            abilita_id?: number;
        };
        ConosciutePortatore: {
            nome: string;
            pg_id?: number;
            npc_id?: number;
        };
        Consegna: {
            ricompensa_id: number;
            voce_id: number | null;
            voce: string | null;
            a: components["schemas"]["ResocontoIncassano"];
            consegnata: boolean;
            note: string[];
            toglie?: boolean;
        };
        Contatto: {
            id: number;
            pg: components["schemas"]["Breve"];
            presente: number;
            altro: components["schemas"]["Breve"];
            presente_altro: number;
            scarto: number;
            entita: components["schemas"]["ContattoEntita"];
            /**
             * @description D481: «lettura» se chi è indietro ha solo guardato
             * @enum {string}
             */
            modo?: "tocco" | "lettura";
            sessione: number | null;
            at: string;
            scelta: ("canone" | "paradosso" | "backlash") | null;
            fascia: string | null;
            status_istanza_id: number | null;
            nota: string;
            decisa_at: string | null;
            calendario: components["schemas"]["ContattoCalendario"];
        };
        ContattoCalendario: {
            presente: string;
            presente_altro: string;
        };
        ContattoEntita: {
            tipo: components["schemas"]["TipoPortatore"] | ("oggetto" | "regno" | "luogo") | null;
            id: number | null;
            nome: string;
        };
        ContenutoRamoConcessione: {
            vincolata: boolean | null;
            grado: number | null;
            vale_se: components["schemas"]["ValeSe"] | null;
            limite_consegne: number | null;
        };
        /**
         * @description Cosa fanno i personaggi mentre il tempo passa (combattimento, fuori combattimento, meditazione…): voce del
         *     catalogo.
         */
        Contesto: {
            id: number;
            nome: string;
            /** @description è il contesto che il motore usa a fine turno di scontro */
            turno_scontro: boolean;
            /** @description è il contesto usato dal «Riposo del gruppo» (D56) */
            riposo?: boolean;
            /** @description le regole di rigenerazione che valgono in questo contesto (solo da leggere) */
            rigenerazioni: components["schemas"]["ContestoRigenerazioni"][];
        };
        ContestoDef: {
            id: number;
            nome: string;
            alias: string[];
            archiviata: boolean;
            descrizione: string;
            turno_scontro: boolean;
            riposo: boolean;
            riposo_secondi: number | null;
            /** @description quante risorse hanno una regola in questo contesto */
            regole: number;
        };
        ContestoLavoro: {
            righe: [
                string,
                string
            ][];
            /** @description perché così com'è non si può accettare; vuoto = si può */
            avviso: string;
        };
        /** @description Ciò che serve per decidere senza guardare altro: i nomi accanto agli id del contenuto. */
        ContestoRichiesta: {
            tipo: components["schemas"]["TipoRichiestaAbilita"];
            righe: [
                string,
                string
            ][];
            /** @description "" oppure perché oggi la richiesta non si potrebbe eseguire */
            avviso: string;
            /** @description la meccanica del contenuto con i nomi, da mostrare e da rimandare modificata */
            mech?: components["schemas"]["Mech"] | components["schemas"]["Aggiunta"] | null;
            mech_testo?: string;
            /** @description il testo della meccanica è già fra le righe: non va ripetuto (lo dice il server, non l'etichetta di una riga) */
            mech_nelle_righe?: boolean;
            base_testo?: string;
            /** @description l'abilità è un miracolo: c'è la nota sul rapporto con il dio */
            miracolo?: boolean;
            /** @description solo per una specializzazione (D112): l'abilità proposta, con il suo testo (dal catalogo, o quella nuova); e l'abilità del ciclo che si chiude, per id: creando lì un'abilità nuova, «Vale usando» parte da lei */
            abilita_proposta?: components["schemas"]["ContestoRichiestaAbilitaProposta"] | null;
            nodo_abilita_id?: number | null;
            rami?: components["schemas"]["Ramo"][];
            categorie?: components["schemas"]["Breve"][];
            categoria_madre_id?: number | null;
            dei?: components["schemas"]["ContestoRichiestaDei"][];
            personaggi?: components["schemas"]["Breve"][];
            /** @description D405: un incantesimo con un nome che il catalogo ha già. «variante» (sfere o effetti diversi): accettando nasce una variante collegata, l'originale non cambia; «stessa»: vale la definizione che c'è (D1). */
            confronto?: components["schemas"]["ContestoRichiestaConfronto"] | null;
            /** @description D447: un incantesimo dal grimorio; le sfere del catalogo fra cui il Master sceglie */
            grimorio?: boolean;
            sfere?: components["schemas"]["Breve"][];
            nuova?: {
                [key: string]: unknown;
            } | null;
            abilita?: components["schemas"]["ContestoRichiestaAbilita"] | null;
        };
        ContestoRichiestaAbilita: {
            id: number;
            nome: string;
            tipo: string;
            descrizione: string;
            archiviata: boolean;
            mech_testo: string;
            vale_usando_id: number | null;
            vale_usando: components["schemas"]["Breve"] | null;
            testo: string;
            modificatori: components["schemas"]["Modificatore"][];
        };
        ContestoRichiestaAbilitaProposta: {
            id?: number | null;
            nome: string;
            tipo?: string;
            testo?: string;
        };
        ContestoRichiestaConfronto: {
            /** @enum {string} */
            esito: "variante" | "stessa";
            originale: components["schemas"]["ContestoRichiestaConfrontoOriginale"];
            proposta: components["schemas"]["LatoConfronto"];
        };
        ContestoRichiestaConfrontoOriginale: {
            nome: string;
            sfere: string[];
            livello_lancio: number | null;
            mech_testo: string;
            id: number;
        };
        ContestoRichiestaDei: {
            id: number;
            nome: string;
            dominio: string;
        };
        ContestoRigenerazioni: {
            risorsa: string;
            ogni_secondi: number;
            formula: string;
        };
        ContestoVoce: {
            tipo: components["schemas"]["TipoVoce"] | null;
            righe: [
                string,
                string
            ][];
            avviso: string;
            /** @description il nome del tipo e i suoi pezzi (pacchetto B): chi mostra non guarda il nome del tipo */
            nome_tipo?: string | null;
            pezzi?: components["schemas"]["PezziTipoVoce"] | null;
            madri?: components["schemas"]["Breve"][];
            voci: components["schemas"]["Breve"][];
            classi: components["schemas"]["Breve"][];
        };
        ContoGenere: {
            voci: number;
            cominciate: number;
            finite: number;
        };
        /** @description D113 §5: un termine di una formula. Contributo = valore × molt × fattore / divisore. */
        Contributo: {
            statistica_id: number | null;
            codice: string | null;
            valore: number;
            molt: number;
            divisore_formula: number;
            fattore: number;
            divisore: number;
            contributo: number;
            esiti: components["schemas"]["ContributoEsiti"];
        };
        ContributoEsiti: {
            fattore: components["schemas"]["EsitoContributo"];
            divisore: components["schemas"]["EsitoContributo"];
        };
        Controllo: {
            errori: components["schemas"]["Nota"][];
            avvisi: components["schemas"]["Nota"][];
            prove: components["schemas"]["Prova"][];
            prove_ok: boolean;
        };
        /** @description Una copia di un oggetto, per sceglierla. */
        CopiaDi: {
            id: number;
            nome: string;
            quantita: number;
        };
        CosaMossa: {
            oggetto_id: number;
            nome: string;
            quantita: number;
            ricevuto: boolean;
        };
        CostoDiCioCheHa: {
            oggetto_id: number;
            nome: string;
            /** @description dal costo noto */
            copie: number;
            /** @description quanto è costata in media una copia */
            medio: number | null;
            /** @description copie il cui costo non è definito (D6) */
            ignote: number;
        };
        /** @description D496: l'esito di `POST /api/png/in-blocco`. */
        CreaInBloccoEsito: {
            png: components["schemas"]["CreaInBloccoEsitoPng"][];
            persone: components["schemas"]["CreaInBloccoEsitoPersone"][];
            legami: components["schemas"]["CreaInBloccoEsitoLegami"][];
            membri: components["schemas"]["CreaInBloccoEsitoMembri"][];
            testo: string;
            prova: boolean;
        };
        CreaInBloccoEsitoLegami: {
            id: number;
            da: string;
            a: string;
            tipo: string | number;
            da_nome: string;
            a_nome: string;
        };
        CreaInBloccoEsitoMembri: {
            chi: string;
            nome: string;
            organizzazione: string;
            organizzazione_id: number;
        };
        CreaInBloccoEsitoPersone: {
            rif: string;
            key: string;
            id: number;
            nome: string;
        };
        CreaInBloccoEsitoPng: {
            rif: string;
            key: string;
            id: number;
            nome: string;
            livello: number;
            ruolo: string;
            razza: string;
            possedimento: components["schemas"]["Breve"] | null;
            avvisi: string[];
            dal_contesto: components["schemas"]["CreaInBloccoEsitoPngDalContesto"][];
        };
        CreaInBloccoEsitoPngDalContesto: {
            fonte: string;
            fonte_tipo: string;
            concessione_id: number;
            oggetto_id: number;
            oggetto: string;
            testo: string;
            vincolata: boolean;
        };
        /** @description ---------------------------------------------------------------- bestiario */
        CreaturaDef: {
            id: number;
            nome: string;
            alias: string[];
            archiviata: boolean;
            /** @description `rarita` = la chiave della scala chiusa (passo 9); `rarita_nome` = come si mostra */
            descrizione: string;
            livello_base: number | null;
            rarita: string | null;
            rarita_id?: number | null;
            rarita_nome: string;
            stato: string;
            /** @description nata da un nome scritto in un incontro, non ancora curata */
            abbozzo: boolean;
            esemplari: number;
            /** @description D345 (revisione 0074): le statistiche al livello di riferimento (il livello di base; vuoto = 1) e la crescita per livello */
            statistiche: components["schemas"]["StatisticaSpecie"][];
            /** @description D344: se si può cavalcare */
            cavalcabile: boolean;
            /** @description D346: le abilità (e il resto) che la specie dà ai suoi esemplari, come per ogni fonte */
            concessioni: components["schemas"]["Concessione"][];
            /** @description D427: i numeri che un esemplare riceve dalla scala entrando in uno scontro; `dalla_regola` = ciò che la specie non scrive e vale come lo legge lo scontro (livello 0, prima rarità, taglia normale) */
            scala?: components["schemas"]["ScalaSpecie"];
            taglia: string | null;
            /** @description D706: sotto quale parte della vita scappa; vuota = combatte fino alla fine */
            fugge_sotto_pct: number | null;
            /** @description D706: fra le mosse pronte usa quella con la priorità più alta */
            mosse: components["schemas"]["MossaSpecie"][];
        };
        DataAlPosto: {
            oggetto_id: number;
            nome: string;
            qualita: string | null;
            quantita: number;
        };
        DataCalendario: {
            calendario_id: number;
            anno: number;
            mese: components["schemas"]["DataCalendarioMese"];
            giorno: number;
            giorno_anno: number;
            settimana: components["schemas"]["Breve"] | null;
            era: components["schemas"]["Breve"] | null;
            ora: number;
            minuto: number;
            secondo: number;
            testo: string;
        };
        DataCalendarioMese: {
            id: number;
            nome: string;
            ordine: number;
        };
        /** @description Una data letta nei calendari (app/calendari.leggi). */
        DataLetta: {
            secondi: number;
            testo: string;
            date: components["schemas"]["DataLettaDate"][];
        };
        DataLettaDate: {
            calendario_id: number;
            testo: string;
            anno: number;
            mese: components["schemas"]["DataLettaDateMese"];
            giorno: number;
            giorno_anno: number;
            settimana: components["schemas"]["Breve"] | null;
            era: components["schemas"]["Breve"] | null;
            ora: number;
            minuto: number;
            secondo: number;
        };
        DataLettaDateMese: {
            id: number;
            nome: string;
            ordine: number;
        };
        Dati: {
            [key: string]: components["schemas"]["ElementoDato"][];
        };
        Death: {
            lost: number;
            /** @description il testo del malus e del bonus, ricavato dai due status che la morte applica (vuoto se non applicati) */
            malus: string;
            bonus: string;
            protected: boolean;
            /** @description i due status ricevuti morendo (nessuno se il livello è protetto); `stack` = quanti ne ha addosso dopo questa morte: il malus si somma a ogni morte (D57) */
            status?: components["schemas"]["DeathStatus"][];
            /** @description i nomi degli status persi con la morte */
            persi?: string[];
        };
        DeathStatus: {
            id: number;
            nome: string;
            descrizione: string;
            polarita: components["schemas"]["Polarita"];
            durata_s: number | null;
            stack?: number;
        };
        /** @enum {string} */
        DecisioneTipo: "combinazione_status" | "evoluzione" | "variante" | "specializzazione" | "voce_catalogo" | "miracolo" | "class_up" | "incantesimo" | "missione" | "evento" | "routine" | "ramo" | "recupero" | "progresso_routine" | "improvvisato" | "passo_missione" | "pagamento" | "lavoro" | "ricetta";
        /** @description Un incantesimo dato al momento (D401): le sfere per id, il livello richiesto lo conferma il Master. */
        Definizione: {
            nome: string;
            descrizione?: string;
            sfere: number[];
            livello_lancio: number;
            mech: components["schemas"]["Mech"];
            /** @description Gli incantesimi fusi (D402) e i visti imitati (D403), per id. */
            fonti?: number[];
            visti?: number[];
        };
        DefinizioneOggetto: {
            id: number;
            nome: string;
            descrizione: string;
            alias: string[];
            categorie: number[];
            /** @description «abbozzo» (nato al volo, D6), «definita» o «archiviata» */
            stato?: string;
            /** @description le alternative: ciascuna l'insieme di slot che l'oggetto occupa tutti insieme (vuoto = non si indossa) */
            slot: components["schemas"]["SlotKey"][][];
            requisiti: components["schemas"]["RequisitoOggetto"][];
            livello_richiesto: number | null;
            /** @description in corone: contratto, il programma non lo legge (D161) */
            valore: number | null;
            peso: number | null;
            durabilita_max: number | null;
            impilabile: boolean;
            /** @description D404: quanti incantesimi si scrivono in ogni copia (un grimorio); null = nessuno */
            slot_incantesimi?: number | null;
            /** @description D447: la rarità (chiave di una rarità del catalogo); null = non detta */
            rarita?: string | null;
            rarita_id?: number | null;
            rarita_nome?: string | null;
            /** @description D456: il danno base dell'arma scritto; null = dalla rarità */
            danno_base?: number | null;
            /** @description D456, D457: ciò che vale davvero (scritto, o dalla rarità) e i campi che vengono dalla rarità */
            effettivi?: components["schemas"]["DefinizioneOggettoEffettivi"];
            dalla_regola?: ("valore" | "arma")[];
            /** @description quante istanze ne esistono */
            copie: number;
            archiviata: boolean;
            /** @description pacchetto B: ciò che concede e le statistiche che dà, ognuna con «quando vale» (D164); l'uso (D166) */
            concessioni?: components["schemas"]["Concessione"][];
            statistiche?: components["schemas"]["StatisticaFonte"][];
            uso?: components["schemas"]["UsoOggetto"] | null;
            /** @description D682: da dove viene e com'è riuscita, se è un'opera; vuoto = è del catalogo */
            opera?: components["schemas"]["OperaDi"] | null;
        };
        DefinizioneOggettoEffettivi: {
            valore: number | null;
            arma: number[] | null;
        };
        /** @description D387: ciò che una voce cambia e la fonte conosce (la reputazione verso qualcuno, un possedimento che passa) */
        DeltaVoce: {
            entita: components["schemas"]["EntitaVoce"];
            /** @enum {string} */
            misura: "reputazione" | "possedimenti";
            verso: components["schemas"]["DeltaVoceVerso"] | null;
            valore: number;
        };
        DeltaVoceVerso: {
            tipo: string | null;
            id: number | null;
            nome: string;
            nascosto?: boolean;
        };
        DerivataVocabolario: {
            chiave: string;
            nome: string;
            parametri: components["schemas"]["DerivataVocabolarioParametri"][];
        };
        DerivataVocabolarioParametri: {
            nome: string;
            predefinito: number;
        };
        Derived: {
            key: string;
            label: string;
            fmt: components["schemas"]["DerivedFmt"];
            base: number;
            bonus: number;
            value: number;
            formula: string;
            explain: string;
            /** @description C'è solo se un modificatore tocca la derivata (il valore finale o un parametro della formula): il calcolo (D17). */
            modificatori?: components["schemas"]["Spiegazione"];
            src: string;
            note?: string | null;
            /** @description il tetto che vale adesso per questo personaggio (D69); `tetto` dice se ha tagliato e quale talento lo ha cambiato */
            cap?: number | null;
            tetto?: components["schemas"]["TettoDerivata"];
            /** @description i termini della formula, ciascuno con il contributo della sua statistica (D113 §5); quelli cambiati da un modificatore si leggono nel tooltip */
            contributi?: components["schemas"]["Contributo"][];
            disputed: boolean;
        };
        /** @enum {string} */
        DerivedFmt: "int" | "int1" | "kg" | "pct" | "permin" | "mult" | "dec";
        /** @description A chi si offre una missione (D267, D274): i PG degli altri giocatori e i gruppi, solo i nomi (scelta 3928). */
        DestinatariMissione: {
            pg: components["schemas"]["DestinatariMissionePg"][];
            gruppi: components["schemas"]["Breve"][];
            regni: components["schemas"]["Breve"][];
        };
        DestinatariMissionePg: {
            id: number;
            nome: string;
            giocatore: string;
        };
        DestinatariOfferta: {
            pg: components["schemas"]["Breve"][];
            npc: components["schemas"]["Breve"][];
            valute: components["schemas"]["DestinatariOffertaValute"][];
        };
        DestinatariOffertaValute: {
            id: number;
            nome: string;
            valore: number | null;
        };
        /**
         * @description Un dio di cui il portatore è devoto, come lo mostrano la scheda e la schermata del PNG (letto adesso dal
         *     catalogo).
         */
        Devozione: {
            id: number;
            dio_id: number;
            nome: string;
            epiteto: string;
            dominio: string;
            archiviato: boolean;
            acquisito_at: string;
            statistiche: components["schemas"]["StatisticaFonte"][];
            concessioni: components["schemas"]["Concessione"][];
        };
        Differenza: {
            generi: {
                [key: string]: number;
            };
            misure: components["schemas"]["DifferenzaMisure"][];
        };
        DifferenzaMisure: {
            /** @enum {string} */
            misura: "reputazione" | "possedimenti";
            verso: components["schemas"]["DeltaVoceVerso"] | null;
            a: number;
            b: number;
            differenza: number;
        };
        DioDef: {
            id: number;
            nome: string;
            alias: string[];
            archiviata: boolean;
            chiave: string;
            dominio_id: number | null;
            dominio: string;
            epiteto: string;
            tono: string;
            ambito: string;
            voti: string[];
            affini: string[];
            /** @description D137: il dio è una fonte, come una classe. Ciò che dà (le statistiche e le concessioni, vincolate o no) e chi gli è devoto. */
            statistiche: components["schemas"]["StatisticaFonte"][];
            concessioni: components["schemas"]["Concessione"][];
            devoti: components["schemas"]["DioDefDevoti"][];
        };
        DioDefDevoti: {
            tipo: components["schemas"]["TipoPossessore"];
            id: number;
            nome: string;
        };
        Distanza: {
            id: number;
            da: components["schemas"]["Breve"];
            a: components["schemas"]["Breve"];
            mezzo: components["schemas"]["Breve"];
            ore: number;
            nota: string;
            /** @description le ore del ritorno: quelle della riga del ritorno se è scritta, altrimenti le stesse */
            ritorno: number;
            ritorno_scritto: boolean;
        };
        Dominio: {
            titolare: components["schemas"]["EntitaRegno"];
            possedimenti: components["schemas"]["DominioPossedimenti"][];
            vassalli: components["schemas"]["DominioVassalli"][];
            statistiche: components["schemas"]["Statistica"][];
            province: components["schemas"]["DominioVassalliProvince"];
        };
        /**
         * @description D152: i domini sono un albero (`genitore_id` = il dominio da cui deriva; vuoto = da nessuno) e ognuno è di un
         *     dio solo (`dio_id`, `dio`). D340: avere un dio è un pezzo che può mancare (il Maleficium): `dio_id` e `dio`
         *     vuoti.
         */
        DominioDef: {
            id: number;
            nome: string;
            alias: string[];
            archiviata: boolean;
            descrizione: string;
            genitore_id: number | null;
            genitore: string;
            dio_id: number | null;
            dio: string;
            /** @description D475: il dio a cui il dominio risponde per miracoli e devozione: il suo, o quello del dominio padre */
            risponde_a?: components["schemas"]["Breve"] | null;
        };
        DominioPg: {
            statistiche: components["schemas"]["DominioPgStatistiche"][];
            province: components["schemas"]["DominioPgProvince"];
            vassalli: components["schemas"]["VassalloPg"][];
        };
        DominioPgProvince: {
            con_nome: components["schemas"]["DominioPgProvinceConNome"][];
            emerse: components["schemas"]["DominioPgProvinceEmerse"][];
        };
        DominioPgProvinceConNome: {
            id: number;
            nome: string;
            tipo: string;
        };
        DominioPgProvinceEmerse: {
            tipo_id: number;
            tipo: string;
            quante: number;
            da_tipo: string;
            conta: number;
            soglia: number;
        };
        DominioPgStatistiche: {
            misura_id: number;
            nome: string;
            base: number;
            valore: number;
        };
        DominioPossedimenti: {
            id: number;
            nome: string;
            tipo: string;
        };
        DominioVassalli: {
            titolare: components["schemas"]["EntitaRegno"];
            possedimenti: components["schemas"]["DominioPossedimenti"][];
            statistiche: components["schemas"]["Statistica"][];
            province: components["schemas"]["DominioVassalliProvince"];
            vassallaggio_id: number;
            vassalli: components["schemas"]["DominioVassalli"][];
        };
        DominioVassalliProvince: {
            con_nome: components["schemas"]["DominioPossedimenti"][];
            emerse: components["schemas"]["DominioVassalliProvinceEmerse"][];
        };
        DominioVassalliProvinceEmerse: {
            tipo_id: number;
            tipo: string;
            quante: number;
            da_tipo: string;
            conta: number;
            soglia: number;
        };
        /** @description D554: una voce del catalogo che l'offerta dà, oltre agli oggetti (razza, titolo, talento, status…). */
        DonoOfferta: {
            id: number;
            voce_id: number;
            nome: string;
            tipo: string;
            tipo_nome: string;
            durata_s: number | null;
            /** @description D724: non il materiale, ma ciò che chi offre ne sa */
            sapere: boolean;
        };
        /**
         * @description ---------------------------------------------------------------- dotazioni (D527) Una dotazione: ciò che ogni PG
         *     ha dalla nascita. Le concessioni si scrivono con `ConcessioniFonte`.
         */
        DotazioneDef: {
            id: number;
            nome: string;
            archiviata: boolean;
            descrizione: string;
            stato: string;
            abbozzo: boolean;
        };
        Dovuto: {
            misura_id: number;
            misura: string;
            per_volta: number;
            scatti: number;
            totale: number;
            dominio_del_vassallo: number | null;
            percentuale: number | null;
            quantita: number | null;
            vassallo: components["schemas"]["EntitaRegno"];
            signore: components["schemas"]["EntitaRegno"];
        };
        Draft: {
            [key: string]: unknown;
        };
        DropProfile: {
            kind: string;
            text: string;
            top: string;
            rows: components["schemas"]["DropRow"][];
            rolls: number;
            corone: number;
            scellini: number;
            mats: components["schemas"]["DropProfileMats"][];
        };
        DropProfileMats: {
            name: string;
            qty: number;
            rarity: string;
        };
        DropRow: {
            from: number;
            to: number;
            what: string;
            rarity: string;
            /** @description D535: la categoria di bottino (un profilo di prima non la ha) */
            categoria_id?: number | null;
        };
        /** @description D122: «gli status `status_id` (e derivati) che applico si uniscono comunque, con questa priorità». */
        EccezioneRiga: {
            status_id: number | null;
            priorita: number;
        };
        /**
         * @description Ciò che fa una fascia quando il backlash avviene (D395): `lancio` 1 va a segno, fra 0 e 1 ridotto, 0 fallisce;
         *     `danno` = quante volte la gravità toglie vita a chi lancia; `a_terra` = chi lancia resta inerme.
         */
        EffettoFascia: {
            lancio: number;
            danno: number;
            a_terra: boolean;
        };
        /** @enum {string} */
        EffettoMod: "permanente" | "in_corso";
        EffettoPassato: {
            abilita_id: number;
            nome: string;
            grado: number;
        };
        EffettoPezzo: {
            /** @enum {string} */
            cosa: "danno" | "durabilita" | "statistica" | "abilita" | "requisito" | "uso" | "alleggerisce" | "toglie" | "smonta";
            statistica_id: number | null;
            abilita_id: number | null;
            /** @description D716: quale status toglie dall'oggetto */
            status_id: number | null;
            /** @description vuoto = lo dice la potenza */
            valore: number | null;
            nome: string;
            /** @description D697: di un'abilità, a quale rarità vale; vuota = pesa quanto chi la fa */
            rarita_id: number | null;
            rarita_nome: string | null;
            testo: string;
        };
        /**
         * @description D121: un elemento del dato di un comportamento. Un tipo di danno per riferimento (`"*"` = ogni tipo di danno,
         *     solo per la resistenza), oppure una statistica del catalogo per id, oppure un valore derivato per chiave. `nome`
         *     arriva dal server, per mostrarlo.
         */
        ElementoDato: {
            tipo_danno?: string;
            statistica_id?: number;
            derivata?: string;
            status_id?: number;
            abilita_id?: number;
            /** @description D372: percepire e celare, un campo della visione ("" = tutto) con il suo grado (0 nulla … 4 intero). */
            campo?: string;
            grado?: number;
            nome?: string;
        };
        /** @description Gli elenchi del mondo, ognuno nel suo ordine; `tipi` = quali sono. */
        Elenchi: {
            id?: number;
            tipi: components["schemas"]["TipoElenco"][];
            voci: components["schemas"]["ElencoVoce"][];
        };
        ElencoMissioni: {
            missioni: components["schemas"]["Missione"][];
            offerte: components["schemas"]["OffertaMissione"][];
            avvisi?: components["schemas"]["Avviso"][];
            storico?: components["schemas"]["Partecipazione"][];
            ora_gioco?: number;
            /** @description D509: le missioni offerte da un PNG ancora da decidere */
            offerte_png?: components["schemas"]["OffertaPng"][];
        };
        ElencoVisioni: {
            visioni: components["schemas"]["Visione"][];
            gradi: string[];
            campi: string[];
        };
        /** @description D535: una voce di un elenco del mondo (ambiente, categoria di bottino, modo di acquisizione, rapporto fra razze). */
        ElencoVoce: {
            id: number;
            tipo: components["schemas"]["TipoElenco"];
            nome: string;
            descrizione: string;
            abbozzo: boolean;
            archiviata: boolean;
        };
        Elettore: {
            /** @enum {string} */
            tipo: "seggio" | "gruppo";
            id: number;
            nome: string;
        };
        EncounterClosed: {
            mode: components["schemas"]["ExpMode"];
            at: string;
            session: number;
            text: string;
            results: components["schemas"]["ExpRow"][];
        };
        /** @description Una voce della lista unica delle entità (PG, PNG, esemplari di creature). */
        EntitaGesto: {
            tipo: components["schemas"]["TipoPortatore"];
            id: number;
            nome: string;
            livello: number | null;
            sotto: string;
            hp: number | null;
            /** @description null: un avversario visto da un giocatore (D231, D243) */
            hp_max: number | null;
            /** @description D243: il livello plausibile che vede il giocatore, la fascia della scala ([da, a], a = null per l'ultima). */
            fascia?: [
                number,
                number | null
            ];
            /** @description D371: la vita a parole (Illeso, Ferito, Gravemente ferito, Inerme), per chi non la vede esatta. */
            stato_vita?: string;
            /** @description D354: i gradi (0 nulla … 4 intero) con cui la vede chi guarda; assente = tutto. */
            vista?: {
                [key: string]: number;
            };
            presente?: boolean;
            vita_pct?: number;
        };
        /** @description Un'entità come la rende il server: "assente" = c'era e non c'è più (resta il nome di allora, D263). */
        EntitaM: {
            tipo: components["schemas"]["TipoPortatore"] | ("gruppo" | "voce" | "mondo" | "nessuno" | "assente" | "regno");
            id: number | null;
            nome: string;
            presente: boolean;
            voce_tipo?: string;
        };
        /** @description Un'entità qualsiasi, indicata per tipo e id, con il suo nome. */
        EntitaNome: {
            tipo: string;
            id: number | null;
            nome: string;
        };
        /** @description Un titolare, un amministratore, un occupante, un vassallo o un signore, come lo rende il server. */
        EntitaRegno: {
            tipo: components["schemas"]["TipoChi"];
            id: number;
            nome: string;
        };
        EntitaVoce: {
            tipo: string;
            id: number | null;
            nome?: string;
            nascosto?: boolean;
        };
        Esemplare: {
            id: number;
            nome: string;
            nome_proprio: string | null;
            specie: components["schemas"]["EsemplareSpecie"];
            livello: number;
            exp_pct: number;
            viva: boolean;
            descrizione: string;
            statistiche: components["schemas"]["EsemplareStatistiche"][];
            risorse: components["schemas"]["EsemplareRisorse"][];
            abilita: components["schemas"]["AbilitaEsemplare"][];
            mosse: components["schemas"]["EsemplareMossa"][];
            legame_id: number | null;
            /** @description D362: le maledizioni che ha addosso (le nascoste solo al Master), come la tab della scheda */
            maledizioni: components["schemas"]["Maledizione"][];
            /** @description D376: la stalla (un possedimento) a cui è affidato; null = con il padrone */
            stalla?: components["schemas"]["Breve"] | null;
            /** @description D377: il legame con il padrone (0–massimo). Il Master lo vede sempre, con la soglia e se conta nel controllo; il giocatore solo se la visione glielo dà (null = non lo vede). */
            legame?: components["schemas"]["EsemplareLegame"] | null;
        };
        EsemplareFonti: {
            id: number;
            nome: string;
            livello: number;
            classi: components["schemas"]["ClassePosseduta"][];
            titoli: components["schemas"]["TitoloPosseduto"][];
            talenti: components["schemas"]["TalentoPosseduto"][];
            devozioni: components["schemas"]["Devozione"][];
        };
        /** @description Un esemplare nato all'«Avvia» dell'incontro (D234): la sua vita e le risorse per la rettifica del Master (D225). */
        EsemplareIncontro: {
            id: number;
            nome: string;
            specie: string;
            livello: number;
            viva: boolean;
            hp: number;
            hp_max: number;
            risorse: components["schemas"]["BoardPcRisorse"][];
        };
        EsemplareLegame: {
            valore: number;
            massimo: number;
            soglia?: number;
            conta?: boolean;
        };
        /** @description D711: una mossa di un pet; fra quelle pronte usa la priorità più alta */
        EsemplareMossa: {
            abilita_id: number;
            nome: string;
            descrizione: string;
            priorita: number;
        };
        EsemplareRisorse: {
            codice: string;
            nome: string;
            colore: string;
            valore: number | null;
            massimo: number | null;
        };
        EsemplareSpecie: {
            id: number;
            nome: string;
            rarita: string | null;
            rarita_nome: string;
            cavalcabile: boolean;
            livello_riferimento: number;
            abbozzo: boolean;
        };
        EsemplareStatistiche: {
            statistica_id: number;
            codice: string;
            nome: string;
            base: number;
            crescita: number;
            valore: number;
        };
        /** @description D596: una cosa di cui sa solo che c'è, non che cosa. */
        Esistenza: {
            id: string;
            testo: string;
        };
        /** @enum {string} */
        EsitoAperto: "non_fatto" | "fatto" | "nuova";
        EsitoChiusura: {
            /** @description D275: la rarità è necessaria */
            id: number;
            titolo: string;
            rarita: string;
            rarita_id?: number;
            rarita_nome: string;
            livello_consigliato: number | null;
            descrizione: string | null;
            origine: components["schemas"]["EntitaM"];
            max_chiusure: number | null;
            max_per_titolare: number | null;
            pubblica: boolean;
            creata_at: string;
            chiusure: number;
            allegati: components["schemas"]["MissioneAllegati"][];
            obiettivi: components["schemas"]["Obiettivo"][];
            finali: components["schemas"]["Finale"][];
            partecipazioni: components["schemas"]["Partecipazione"][];
            conoscenza?: components["schemas"]["RigaConoscenza"][];
            concessioni?: components["schemas"]["Concessione"][];
            /** @description D509, solo il Master: le offerte da un PNG di questa missione, anche rifiutate e ritirate (dalla più nuova) */
            offerte_png?: components["schemas"]["OffertaPng"][];
            /** @description D525, solo per il giocatore: conosciuta solo per un rifiuto, ferma a com'era a quest'ora vera; null = adesso */
            ferma_al?: string | null;
            note: string[];
            consegne: components["schemas"]["Consegna"][];
            successiva: components["schemas"]["FinaleApreMissione"] | null;
            /** @description scelta 4281: i cambi di reputazione, gli stessi del resoconto (facoltativo: una risposta di prima non li ha) */
            reputazione?: components["schemas"]["CambioReputazione"][];
            /** @description D509: l'EXP data e la missione nuova degli obiettivi spostati */
            exp?: components["schemas"]["ExpData"][];
            nuova?: components["schemas"]["EsitoChiusuraNuova"] | null;
        };
        EsitoChiusuraNuova: {
            id: number;
            titolo: string;
            partecipazione_id: number | null;
        };
        /**
         * @description L'esito di un parametro del contributo: senza nomi (li porta la spiegazione della derivata, filtrata per chi
         *     legge).
         */
        EsitoContributo: {
            base: number;
            valore: number;
            applicati: components["schemas"]["EsitoContributoApplicati"][];
            scartati: components["schemas"]["EsitoContributoApplicati"][];
        };
        EsitoContributoApplicati: {
            effetto: string;
            effetto_tipo: components["schemas"]["EffettoMod"];
            motivo?: string;
        };
        /** @enum {string} */
        EsitoDecisione: "accettata" | "accettata_modificata" | "rifiutata";
        EsitoDevozionePg: {
            character: components["schemas"]["Character"];
            note: string[];
        };
        EsitoDevozionePng: {
            npc: components["schemas"]["Npc"];
            note: string[];
        };
        /** @description D522: una fonte data a un esemplare di creatura, o tolta: ciò che l'esemplare possiede adesso, e le note. */
        EsitoEsemplare: {
            creatura: components["schemas"]["EsemplareFonti"];
            note: string[];
            /** @description una classe data: quale */
            classe_id?: number;
            /** @description una classe data per nome: se è nata adesso */
            creata?: boolean;
        };
        EsitoExp: {
            quanta: number;
            livello_prima: number;
            exp_pct_prima: number;
            livello_dopo: number;
            exp_pct_dopo: number;
            livelli_guadagnati: number;
            /** @description la riga del registro della plancia («Nome: +N% EXP · LEVEL UP → Lv X») */
            riga: string;
            scheda: components["schemas"]["Character"];
        };
        /** @enum {string} */
        EsitoNemico: "abbattuto" | "catturato" | "arreso" | "fuggito" | "allenamento";
        /** @description D506, D553: un esito di un nemico, con la parte dell'EXP che vale e se è una vittoria. */
        EsitoNemicoChiusura: {
            esito: components["schemas"]["EsitoNemico"];
            nome: string;
            fattore: number;
            vinto: boolean;
        };
        EsitoPng: {
            npc: components["schemas"]["Npc"];
            note: string[];
            creata?: boolean;
        };
        EsitoRegistra: {
            innesco: components["schemas"]["Innesco"];
            scatti: number;
            /** @description l'esito dell'azione: il dovuto di un contratto, la riga di reputazione cambiata */
            dovuto?: components["schemas"]["Dovuto"] | null;
            riga?: components["schemas"]["RigaReputazione"];
            contato?: number;
            pagamento?: components["schemas"]["PagamentoInnesco"];
        };
        EsitoRicompense: {
            exp: components["schemas"]["RigaExp"][];
            bottino: components["schemas"]["EsitoRicompenseBottino"][];
            messaggi: string[];
        };
        EsitoRicompenseBottino: {
            pg_id: number;
            nome: string;
            oggetto_id: number;
            oggetto: string;
            quantita: number;
            da: components["schemas"]["EsitoRicompenseBottinoDa"] | null;
        };
        EsitoRicompenseBottinoDa: {
            cid: string;
            nome: string;
            creatura_id: number;
        };
        /** @description D695: com'è andato un blocco di routine */
        EsitoRoutine: {
            id: number;
            giri: number;
            vissuto_s: number;
            contesto: components["schemas"]["Breve"];
            usi: components["schemas"]["EsitoRoutineUso"][];
            risorse: components["schemas"]["EsitoRoutineRisorsa"][];
            /** @description la condizione che l'ha fermata */
            stop: components["schemas"]["EsitoRoutineStop"] | null;
            /** @description se il PG è caduto, e perché */
            caduta: components["schemas"]["EsitoRoutineCaduta"] | null;
            /** @description D706: le prede incontrate */
            prede: components["schemas"]["EsitoRoutinePreda"][];
            /** @description D706: ciò che portavano quelle vinte */
            bottino: components["schemas"]["EsitoRoutineBottino"][];
            scontro: components["schemas"]["EsitoRoutineScontro"] | null;
            /** @description solo al giocatore del PG e al Master */
            avvisi?: string[];
            /** @description solo al giocatore del PG e al Master: la richiesta di progresso */
            progresso?: components["schemas"]["EsitoRoutineProgresso"] | null;
        };
        EsitoRoutineBottino: {
            oggetto_id: number;
            nome: string;
            quantita: number;
        };
        /** @description D703: il PG è arrivato a terra, e il blocco finisce in quell'istante */
        EsitoRoutineCaduta: {
            status_id: number | null;
            /** @description lo status che gli ha tolto più vita; vuoto se non si sa */
            status: string | null;
            oggetto_id: number | null;
            /** @description l'oggetto che stava studiando */
            oggetto: string | null;
            /** @description D706: la preda che l'ha battuto */
            contro: string | null;
        };
        /** @description D706: le prede di quella specie, livello e rarità finite allo stesso modo */
        EsitoRoutinePreda: {
            specie_id: number;
            nome: string;
            livello: number;
            /** @description il nome della rarità; vuoto = quella tipica del livello */
            rarita: string | null;
            /** @enum {string} */
            finale: "vinta" | "fuggita" | "persa" | "al_tavolo";
            quante: number;
            /** @description l'EXP che hanno dato tutte insieme */
            exp_pct: number;
        };
        EsitoRoutineProgresso: {
            richiesta_id: number;
            /** @enum {string} */
            stato: "in_attesa" | "dato" | "rifiutato";
        };
        EsitoRoutineRisorsa: {
            risorsa_id: number;
            nome: string;
            /** @description quanto ne hanno speso le abilità */
            spesa: number;
            prima: number;
            /** @description alla fine dei passi, con ciò che ha ripreso col tempo */
            dopo: number;
        };
        /** @description D706: lo scontro che è passato al tavolo e ha fermato la routine */
        EsitoRoutineScontro: {
            id: number;
            nome: string;
            finito: boolean;
        };
        /** @description una risorsa sotto una soglia, oppure un oggetto finito (D699) */
        EsitoRoutineStop: {
            /** @description della risorsa o dell'oggetto */
            nome: string;
            risorsa_id: number | null;
            sotto_pct: number | null;
            oggetto_id: number | null;
            /** @description il grado fino a cui l'oggetto insegnava */
            grado: number | null;
        };
        EsitoRoutineUso: {
            abilita_id: number;
            nome: string;
            volte: number;
        };
        /** @description `creata` = la voce è nata adesso, come abbozzo, dal nome scritto (creazione al volo). */
        EsitoScheda: {
            character: components["schemas"]["Character"];
            note: string[];
            creata?: boolean;
        };
        /**
         * @description Che cosa risponde una rotta dei talenti di un personaggio: ciò che possiede adesso, le note e, per un PG, la sua
         *     scheda (D143: un PNG ha talenti come un PG).
         */
        EsitoTalento: {
            character?: components["schemas"]["Character"];
            talenti: components["schemas"]["TalentoPosseduto"][];
            note: string[];
        };
        EsitoTitolo: {
            character: components["schemas"]["Character"];
            note: string[];
        };
        /** @description D282: dare o togliere un titolo a un PNG risponde con il PNG. */
        EsitoTitoloPng: {
            npc: components["schemas"]["Npc"];
            note: string[];
        };
        EsitoUso: {
            character: components["schemas"]["Character"];
            eventi: string[];
            passi: string[];
            tiri: {
                [key: string]: number;
            };
            consumata: boolean;
            note: string[];
            tiri_a_mano: string[];
        };
        EsitoUsoPlancia: {
            character: components["schemas"]["Character"];
            eventi: string[];
            passi: string[];
            tiri: {
                [key: string]: number;
            };
            tiri_a_mano: string[];
            uso: components["schemas"]["UsoAbilita"] | null;
        };
        EsitoUsoRegistrato: {
            uso: components["schemas"]["UsoAbilita"];
            note: string[];
        };
        /**
         * @description ---------------------------------------------------------------- etichette (D368) Un'etichetta del catalogo
         *     («Proiettile», «Arma»): una meccanica la indica per id. `abbozzo` = nata al volo.
         */
        EtichettaDef: {
            id: number;
            nome: string;
            alias: string[];
            archiviata: boolean;
            descrizione: string;
            stato: string;
            abbozzo: boolean;
        };
        Evento: {
            id: number;
            ora: number;
            creato_at: string;
            genere: string;
            regno_id: number | null;
            possedimento_id: number | null;
            seggio_id: number | null;
            innesco_id: number | null;
            da: string;
            a: string;
            dati: {
                [key: string]: unknown;
            } | null;
            nota: string;
        };
        EventoAiLuoghi: {
            mercato: components["schemas"]["EventoMercato"][];
            misure: components["schemas"]["EventoMisura"][];
        };
        /** @description D641: ciò che un evento fa cercare o produrre ai luoghi mentre dura. */
        EventoMercato: {
            id: number;
            /** @enum {string} */
            verso: "produce" | "cerca";
            /** @description un oggetto oppure una categoria: esattamente uno */
            oggetto: components["schemas"]["Breve"] | null;
            categoria: components["schemas"]["Breve"] | null;
            /** @description vuota = la regola del verso */
            percentuale: number | null;
            /** @description la percentuale che conta, con il segno: «produce» è uno sconto */
            vale: number;
        };
        /** @description D641: ciò che un evento fa a una misura dei luoghi mentre dura. */
        EventoMisura: {
            id: number;
            misura: components["schemas"]["Breve"];
            /** @enum {string} */
            tipo: "somma" | "aumenta";
            valore: number;
        };
        EventoReputazione: {
            id: number;
            bersaglio: components["schemas"]["BersaglioNome"];
            delta: number;
            valore: number;
            motivo: string;
            origine: string;
            partecipazione_id: number | null;
            creato_at: string;
            ora: number | null;
        };
        /** @description D509: l'EXP data a un PG alla chiusura (`riga` = la riga del registro della plancia). */
        ExpData: {
            pg: components["schemas"]["RicompensaVoce"];
            pct: number;
            livello: number;
            saliti: number;
            riga: string;
        };
        /** @enum {string} */
        ExpMode: "intera" | "divisa";
        ExpRow: {
            id: number;
            name: string;
            level: number;
            exp_pct: number;
            full: number;
            pct: number;
            after_level: number;
            after_exp: number;
            ups: number;
        };
        /**
         * @description I pet del PG: il controllo (quanti ne può legare, D350), quanti ne ha, gli esemplari. `in_campo` (D375): quanti
         *     pet il PG può avere in campo insieme in uno scontro (una derivata, di base 1). `legati` = quelli con il PG
         *     (contano nel controllo); `affidati` (D376) = quelli in una stalla.
         */
        Famigli: {
            controllo: number;
            in_campo?: number;
            legati: number;
            affidati?: number;
            esemplari: components["schemas"]["Esemplare"][];
        };
        FamigliStalleEsito: {
            stalle: components["schemas"]["Stalla"][];
        };
        FasceVitaEsito: {
            fasce: components["schemas"]["FasciaVita"][];
        };
        Fascia: {
            nome: string;
            da: number;
        };
        FasciaBacklash: {
            chiave: string;
            status_id: number | null;
            status: string | null;
            /** @description la gravità più alta della fascia; null per l'ultima (catastrofico) */
            soglia: number | null;
            soglia_regola: string | null;
            effetto: components["schemas"]["EffettoFascia"];
            /** @description il flag ha un valore scritto (altrimenti vale il neutro: va a segno, nessun danno) */
            scritto: boolean;
        };
        /** @description Una fascia vale sopra la sua soglia (in % della vita massima); quella a 100 a vita piena; a 0 HP si è «Inerme». */
        FasciaVita: {
            id?: number;
            nome: string;
            soglia: number;
        };
        /** @description Uno scambio, o un movimento fuori da uno scambio, com'è contato per chi si legge. */
        FattoGuadagno: {
            /** @description vuoto = un movimento fuori da uno scambio: un dono del Master, un bottino */
            scambio_id: number | null;
            ora_gioco: number | null;
            causa_nome: string;
            /** @description vuoto = il mondo, o chi non c'è più */
            controparte: components["schemas"]["OffertaDa"] | null;
            cose: components["schemas"]["CosaMossa"][];
            grandezze: components["schemas"]["QuotaGuadagno"][];
            /** @description le voci a cui conta, per id */
            voci: number[];
            fuori: number;
        };
        Finale: {
            id: number;
            titolo: string;
            descrizione: string | null;
            ordine: number;
            fallimento: boolean;
            committente: components["schemas"]["FinaleCommittente"];
            segreto: boolean;
            rivelato: boolean;
            scadenza_s: number | null;
            scade_a: number | null;
            secondi_rimasti: number | null;
            calendario: components["schemas"]["FinaleCalendario"] | null;
            stato: components["schemas"]["StatoFinale"];
            scadenza_vista: boolean;
            condizioni: number[];
            pronto: boolean;
            ricompense: components["schemas"]["Ricompensa"][];
            apre_missione: components["schemas"]["FinaleApreMissione"] | null;
            /** @description D335: la reputazione che dà quando è raggiunto */
            reputazione?: components["schemas"]["RepMissione"][];
            /** @description D509: l'EXP che dà, intera a ogni PG che incassa, in % di un livello; null = nessuna */
            exp_pct?: number | null;
        };
        FinaleApreMissione: {
            id: number;
            titolo: string;
        };
        FinaleCalendario: {
            secondi: number;
            testo: string;
            date: components["schemas"]["DataCalendario"][];
        };
        FinaleCommittente: {
            tipo: components["schemas"]["TipoPortatore"] | ("gruppo" | "voce" | "mondo" | "nessuno" | "assente" | "regno");
            id: number | null;
            nome: string;
            presente: boolean;
            voce_tipo?: string;
            vivo: boolean;
        };
        FlagDef: {
            key: string;
            testo: string;
        };
        /** @enum {string} */
        FlagTipo: "esclusiva" | "viaggiano_insieme" | "cittadinanza" | "incassa_chi_chiude";
        /**
         * @description Un avanzamento dato dal Master (D89): i punti si scrivono sull'istanza personale con il cambio fra il grado a
         *     cui il personaggio agisce e il suo grado reale. Oltre il 100% del grado X nulla si perde (D93): `flusso` = dove
         *     sono passati i punti in eccesso (l'istanza che il personaggio sta riapprendendo, o una nata adesso); `avanzo`
         *     resta 0.
         */
        FlussoOltreX: {
            istanza_id: number;
            nata: boolean;
            punti: number;
            grado_prima: number;
            pct_prima: number;
            grado: number;
            pct: number;
        };
        Fonte: {
            fonte: string;
            grado: number;
            nome_grado: string;
            perche: string;
            riga_id: number | null;
        };
        FonteDelRamo: {
            tipo: components["schemas"]["TipoFonte"];
            id: number;
        };
        /**
         * @description Da dove viene un'abilità o uno status concesso da una fonte. `vincolata` (D80): lo ha solo finché ha la fonte.
         *     La fonte può essere uno status (D81); se il giocatore non lo vede (D53) `nascosta` è vero, `fonte_id` è vuoto e
         *     `fonte` è un testo generico.
         */
        FonteTratto: {
            concessione_id: number | null;
            fonte_id: number | null;
            fonte: string;
            fonte_tipo: string;
            vincolata?: boolean;
            nascosta?: boolean;
            particolarita_id?: number;
            nodo_abilita_id?: number;
            nodo_istanza_id?: number;
            ciclo?: number;
            fonte_esterna?: components["schemas"]["FonteTrattoFonteEsterna"];
        };
        FonteTrattoFonteEsterna: {
            tipo: string;
            id: number;
        };
        FontiRamiNuovoEsito: {
            prova: boolean;
            richieste: components["schemas"]["RichiestaRamo"][];
        };
        FontiTipiEsito: {
            tipi: components["schemas"]["FontiTipiEsitoTipi"][];
        };
        FontiTipiEsitoTipi: {
            tipo: string;
            nome: string;
        };
        /** @description D535: una categoria delle skill fra cui il wizard sceglie. `nomi` = nome e altri nomi, in forma di confronto. */
        ForgeCategoriaSkill: {
            id: number;
            nome: string;
            primo_grado: string;
            nomi: string[];
        };
        ForgeChar: {
            id: number;
            name: string;
            level: number;
            classe: string;
            exp_pct: number;
        };
        /**
         * @description D357: le abilità (con `lingua` = della categoria «Lingua») e gli oggetti del catalogo; `lingua` = l'id della
         *     categoria delle lingue, null se non c'è.
         */
        ForgeConcedibili: {
            abilita: components["schemas"]["ForgeConcedibiliAbilita"][];
            oggetti: components["schemas"]["ForgeConcedibiliOggetti"][];
            lingua: number | null;
        };
        ForgeConcedibiliAbilita: {
            id: number;
            nome: string;
            tipo: string;
            x: number;
            archiviata: boolean;
            lingua: boolean;
        };
        ForgeConcedibiliOggetti: {
            id: number;
            nome: string;
            archiviata: boolean;
        };
        ForgeDropRollNuovoEsito: {
            rolls: components["schemas"]["ForgeDropRollNuovoEsitoRolls"][];
            text: string;
        };
        ForgeDropRollNuovoEsitoRolls: {
            d100: number;
            what: string;
            rarity: string;
        };
        /** @description D535: gli elenchi del mondo, ognuno nel suo ordine, archiviate comprese. */
        ForgeElenchi: {
            ambiente: components["schemas"]["ElencoVoce"][];
            categoria_bottino: components["schemas"]["ElencoVoce"][];
            modo_acquisizione: components["schemas"]["ElencoVoce"][];
            rapporto_razze: components["schemas"]["ElencoVoce"][];
        };
        ForgeEncountersCloseNuovoEsito: {
            entry: components["schemas"]["ForgeEntry"];
            results: components["schemas"]["ExpRow"][];
            messages: string[];
        };
        ForgeEncountersExpEsito: {
            mode: components["schemas"]["ExpMode"];
            party: number;
            rows: components["schemas"]["ExpRow"][];
        };
        ForgeEncountersLiveNuovoEsito: {
            entry: components["schemas"]["ForgeEntry"];
            message: string;
            personaggi: components["schemas"]["ForgeEncountersLiveNuovoEsitoPersonaggi"][];
        };
        ForgeEncountersLiveNuovoEsitoPersonaggi: {
            /** @description il tipo di portatore (D15, D29: PG, PNG ed esemplari di creature) */
            tipo?: components["schemas"]["TipoPortatore"];
            id: number;
            name: string;
            recuperato: {
                [key: string]: number;
            };
            resources: components["schemas"]["Resources"];
            maxes: {
                [key: string]: number;
            };
            scaduti: string[];
            pronte?: string[];
            scatti?: components["schemas"]["RestEsitoPersonaggiScatti"][];
            a_terra?: boolean;
            registro?: string[];
        };
        ForgeEntriesNuovoEsito: {
            entry: components["schemas"]["ForgeEntry"];
            messages: string[];
        };
        ForgeEntry: {
            id: number;
            kind: components["schemas"]["ForgeKind"];
            name: string;
            summary: string;
            data: components["schemas"]["Draft"];
            assigned_to: number | null;
            assigned_name: string | null;
            npc_id: number | null;
            /** @description Skill, incantesimi e miracoli: la definizione nel catalogo delle abilità (Mondo → Abilità). */
            abilita_id?: number | null;
            /** @description Oggetti (pacchetto C): la definizione nel catalogo degli oggetti (Mondo → Catalogo → Oggetti). */
            oggetto_id?: number | null;
            closed: components["schemas"]["EncounterClosed"] | null;
            session: number | null;
            created_at: string;
            titolo_id: number | null;
            classe_id: number | null;
            razza_id: number | null;
        };
        /** @enum {string} */
        ForgeKind: "skills" | "classes" | "races" | "titles" | "npcs" | "encounters" | "spells" | "miracles" | "items";
        ForgeMeta: {
            stats: components["schemas"]["ForgeMetaStats"][];
            categorie_skill: components["schemas"]["ForgeCategoriaSkill"][];
            elenchi: components["schemas"]["ForgeElenchi"];
            weapon_grade_rows: components["schemas"]["ForgeMetaWeaponGradeRows"][];
            class_types: components["schemas"]["Opt"][];
            talent_levels: number[];
            race_origins_extra: string[];
            title_acq: {
                [key: string]: string;
            };
            title_examples: {
                [key: string]: string;
            };
            title_effects: string[];
            sizes: components["schemas"]["ForgeMetaSizes"][];
            difficulty: components["schemas"]["ForgeMetaDifficulty"][];
            drop_kinds: components["schemas"]["ForgeMetaDropKinds"][];
            exp_modes: components["schemas"]["ExpMode"][];
            spheres: components["schemas"]["Sphere"][];
            spell_roles: string[];
            spell_origins: components["schemas"]["ForgeMetaSpellOrigins"][];
            compat_notes: {
                [key: string]: string;
            };
            metamagic: components["schemas"]["ForgeMetaMetamagic"][];
            sphere_meta: {
                [key: string]: components["schemas"]["ForgeMetaSphereMeta"];
            };
            sphere_meta_lv: number;
            zones: components["schemas"]["ForgeMetaZones"][];
            ley_lines: components["schemas"]["ForgeMetaLeyLines"][];
            gods: components["schemas"]["God"][];
            natures: components["schemas"]["ForgeMetaNatures"][];
            against: components["schemas"]["ForgeMetaAgainst"][];
            spell_max_level: number;
            /** @description D461: i numeri delle regole della magia che i testi d'aiuto della Forgia citano */
            magia_regole?: components["schemas"]["ForgeMetaMagiaRegole"];
            kinds: components["schemas"]["ForgeMetaKinds"][];
            steps: {
                [key: string]: string[];
            };
            rarities: components["schemas"]["ForgeRarity"][];
            /** @description D68: ciò che ogni specie del Bestiario propone a una riga di creature di un incontro */
            bestiario: components["schemas"]["SpecieProposta"][];
            roman: string[];
            grades: string[];
            stat_codes: string[];
            characters: components["schemas"]["ForgeChar"][];
            /** @description D502: gli id dei PG del gruppo (o di quelli al tavolo, D406), per «Tutto il gruppo» del wizard Incontro */
            gruppo?: number[];
            /** @description D512: i PNG dell'archivio per il wizard Incontro; `nome` come lo vede il Master («Merren (Merrow)»), `alias` per la ricerca */
            png?: components["schemas"]["ForgePng"][];
            known_titles: components["schemas"]["ForgeMetaKnownTitles"][];
            classes: string[];
            races: string[];
            kingdoms: string[];
            session: number;
            assignable: components["schemas"]["ForgeKind"][];
            /** @description Il wizard Oggetto (assente nella modalità dimostrativa) */
            oggetti?: components["schemas"]["ForgeOggetti"];
            /** @description D357: ciò che i wizard Classe, Razza e Titolo concedono, per id (assente nella modalità dimostrativa) */
            concedibili?: components["schemas"]["ForgeConcedibili"];
            /** @description Vocabolario della meccanica strutturata (passo Meccanica): assente nella modalità demo */
            mech?: components["schemas"]["MechVocabulary"];
        };
        ForgeMetaAgainst: {
            key: string;
            name: string;
            text: string;
            from_text?: boolean;
        };
        ForgeMetaDifficulty: {
            max: number | null;
            label: string;
            tone: string;
        };
        ForgeMetaDropKinds: {
            name: string;
            text: string;
            up: number;
            same: number;
            down: number;
        };
        ForgeMetaKinds: {
            key: components["schemas"]["ForgeKind"];
            label: string;
        };
        ForgeMetaKnownTitles: {
            name: string;
            rarity: string;
        };
        ForgeMetaLeyLines: {
            v: number;
            name: string;
            surge: number;
        };
        ForgeMetaMagiaRegole: {
            lancio_divisore: number;
            combinazione_tempo: number;
            ricarica_divisore: number;
            ricarica_minima: number;
            zona_sintonia: number;
        };
        ForgeMetaMetamagic: {
            key: string;
            name: string;
            en: string;
            lv: number;
            text: string;
        };
        ForgeMetaNatures: {
            key: string;
            name: string;
            text: string;
            base?: [
                number,
                number
            ];
        };
        ForgeMetaSizes: {
            v: string;
            m: number;
        };
        ForgeMetaSpellOrigins: {
            key: string;
            name: string;
            text: string;
            skill: boolean;
        };
        ForgeMetaSphereMeta: {
            name: string;
            text: string;
        };
        ForgeMetaStats: {
            code: string;
            name: string;
        };
        ForgeMetaWeaponGradeRows: {
            what: string;
            unit: string;
            vals: number[];
        };
        ForgeMetaZones: {
            key: string;
            name: string;
            plus?: string;
            minus?: string;
        };
        /** @description Il wizard Oggetto (oggetti, pacchetto C): fra che cosa sceglie, per id. */
        ForgeOggetti: {
            categorie: components["schemas"]["ForgeOggettiCategorie"][];
            slot: components["schemas"]["SlotDef"][];
            statistiche: components["schemas"]["ForgeOggettiStatistiche"][];
            quantita_max: number;
            copie_max: number;
        };
        ForgeOggettiCategorie: {
            id: number;
            nome: string;
            genitori: number[];
            archiviata: boolean;
        };
        ForgeOggettiStatistiche: {
            id: number;
            codice: string;
            nome: string;
        };
        /** @description D512: un PNG dell'archivio che il wizard Incontro può far combattere (D508). */
        ForgePng: {
            id: number;
            nome: string;
            alias: string[];
            level: number;
        };
        ForgePreview: {
            kind: components["schemas"]["ForgeKind"];
            steps: string[];
            first_bad: number;
            computed: components["schemas"]["Computed"];
        };
        /**
         * @description `key` = la forma per i colori; `chiave` = la chiave della scala, quella che si salva (D68: le creature di un
         *     incontro).
         */
        ForgeRarity: {
            name: string;
            key: string;
            chiave: string;
            grade: number;
            weapon_base: [
                number,
                number | null
            ];
        };
        FormulaDef: {
            base: number;
            fonte: string;
            termini: components["schemas"]["TermineDef"][];
            testo: string;
            id: number;
        };
        /** @enum {string} */
        GenereRequisito: "cittadinanza" | "razza" | "livello" | "titolo" | "classe";
        /** @enum {string} */
        GenereVoce: "missione" | "scadenza" | "obiettivo" | "innesco" | "evento" | "mandato" | "vassallaggio" | "relazione" | "storia" | "reputazione" | "posizione" | "sessione" | "routine";
        GestoAbilitaEsito: {
            abilita: components["schemas"]["AbilitaGesto"][];
            /** @description D714: le copie che chi agisce ha con sé, per le abilità che agiscono su un oggetto */
            oggetti: components["schemas"]["CopiaDi"][];
        };
        GestoNuovoEsito: {
            chi: components["schemas"]["GestoNuovoEsitoChi"];
            risultati: components["schemas"]["RigaSimulatore"][];
        };
        GestoNuovoEsitoChi: {
            nome: string;
            tipo: string;
            id: number | null;
        };
        GestoRichiesta: {
            /** @description D543: la richiesta `improvvisato` aperta per il Master. */
            ticket_id: number;
        };
        GiornataLavoro: {
            fatica: number;
            regge: number;
            /** @description quanto toglie al tiro ogni punto di fatica oltre ciò che si regge */
            malus: number;
        };
        /** @enum {string} */
        Giudizio: "S" | "N" | "W" | "D";
        /** @description `domain_root` = il dominio da cui il suo deriva per primo (D152: «Luce» per Solaria, che ha «Sole»). */
        God: {
            key: string;
            name: string;
            domain: string;
            domain_root: string;
            epithet: string;
            sphere: string;
            tone: string;
            affine: string[];
            vows: string[];
        };
        /** @description D610: ciò che si legge del registro di un portatore, e che una voce del guadagno può sommare. */
        GrandezzaRegistro: {
            chiave: string;
            nome: string;
        };
        Grimorio: {
            oggetto_istanza_id: number;
            oggetto_id: number;
            nome: string;
            slot: number;
            liberi: number;
            /** @description D447: le richieste del grimorio in attesa (ognuna tiene il suo slot) */
            in_attesa?: number;
            scritti: components["schemas"]["GrimorioScritti"][];
        };
        GrimorioScritti: {
            abilita_id: number;
            nome: string;
            uso_id: number | null;
            scritto_at: string;
        };
        Gruppi: {
            gruppi: components["schemas"]["Gruppo"][];
            /** @description fra chi si scelgono i membri: PG, PNG, esemplari di creature vivi */
            portatori: {
                [key: string]: components["schemas"]["Breve"][];
            };
            /** @description chi era in un altro gruppo ed è passato a questo (un portatore sta in un gruppo solo) */
            spostati?: components["schemas"]["GruppiSpostati"][];
            /** @description D480: chi è entrato a un presente diverso da quello del gruppo (avanti: resta dov'è e decide il Master) */
            tempo?: components["schemas"]["GruppiTempo"][];
            /** @description ciò che le passive «sempre» hanno portato sui compagni */
            arrivati?: components["schemas"]["GruppiArrivati"][];
            id?: number;
        };
        GruppiArrivati: {
            portatore: string;
            nome: string;
        };
        GruppiMantenutiSmettiNuovoEsito: {
            tolti: components["schemas"]["GruppiMantenutiSmettiNuovoEsitoTolti"][];
        };
        GruppiMantenutiSmettiNuovoEsitoTolti: {
            id: number;
            nome?: string;
            portatore: string;
        };
        GruppiSpostati: {
            nome: string;
            da: string;
        };
        GruppiTempo: {
            pg: components["schemas"]["Breve"];
            presente: number;
            presente_gruppo: number | null;
            testo: string;
        };
        /** @description `capogruppo` (D251): il membro che riceve le ricompense «una sola» di una missione e poi le divide */
        Gruppo: {
            id: number;
            nome: string;
            creato_at: string;
            /**
             * @description D711: come si divide l'EXP di una caccia fra chi partecipa
             * @enum {string}
             */
            exp_modo: "intera" | "divisa";
            membri: components["schemas"]["MembroGruppo"][];
            capogruppo?: components["schemas"]["GruppoCapogruppo"] | null;
        };
        GruppoCapogruppo: {
            tipo: components["schemas"]["TipoPortatore"];
            id: number;
            nome: string;
        };
        /** @description D610: il guadagno di un portatore, riletto dal registro. */
        Guadagno: {
            /** @description il presente di chi si legge, da cui si contano i periodi */
            adesso: number;
            voci: components["schemas"]["VoceGuadagnoLetta"][];
            /** @description dal più recente */
            fatti: components["schemas"]["FattoGuadagno"][];
            /** @description quanti fatti più vecchi non sono nell'elenco; i valori li contano lo stesso */
            altri: number;
            costi: components["schemas"]["CostoDiCioCheHa"][];
        };
        IdNome: {
            id: number;
            nome: string;
        };
        Immagine: {
            id: string;
            src: string;
            principale: boolean;
            nota?: string;
        };
        Impostazioni: {
            tipi: components["schemas"]["TipoGestito"][];
            /** @description D519: i toni fra cui scegliere (vocabolario chiuso del motore), con il nome da mostrare. */
            toni: components["schemas"]["MappaToni"][];
            riepilogo: components["schemas"]["ImpostazioniRiepilogo"];
        };
        ImpostazioniRiepilogo: {
            legami: number;
            legami_giocatori: number;
            legami_giocatori_privati: number;
            persone_da_collegare: number;
            segreti: number;
            segreti_rivelati: number;
        };
        ImprovvisatiPg: {
            usi: components["schemas"]["UsoImprovvisato"][];
            grimori: components["schemas"]["Grimorio"][];
            /** @description `studiata` = il PG ne conosce la conoscenza; le altre valgono grado 0 (D403). */
            sfere: components["schemas"]["ImprovvisatiPgSfere"][];
            incantesimi: components["schemas"]["ImprovvisatiPgIncantesimi"][];
        };
        ImprovvisatiPgIncantesimi: {
            id: number;
            nome: string;
            livello_lancio: number | null;
        };
        ImprovvisatiPgSfere: {
            id: number;
            codice: string;
            nome: string;
            studiata: boolean;
        };
        ImprovvisatiUsiConsolidaNuovoEsito: {
            richiesta: components["schemas"]["Ticket"];
        };
        ImprovvisatiVistiEsito: {
            visti: components["schemas"]["Visto"][];
        };
        ImprovvisatoInAttesa: {
            /** @description La richiesta `improvvisato` aperta (D543). */
            ticket_id: number;
            /** @description Chi lo lancerebbe, la chiave nello stato. */
            combattente_id: string;
            /** @description Il nome dato all'incantesimo. */
            nome: string;
        };
        InBloccoEsito: {
            cambiati: number;
            evento_id: number;
            testo: string;
        };
        /** @enum {string} */
        Incassano: "apertura" | "chiusura";
        /** @description D586: un PG ha incontrato un PNG (solo Master, /api/legami/incontri). */
        IncontroPng: {
            id: number;
            pg_id: number;
            pg: string;
            npc_id: number;
            /** @description l'ora di gioco del PG al primo incontro, in secondi */
            ora: number;
            /** @description scontro, gesto o presentato */
            modo: string;
            /** @description il modo, come si mostra */
            come: string;
        };
        /** @description D723: un influsso tirato alla fine del lavoro. Lo legge solo il Master. */
        InflussoProposto: {
            passiva_id: number;
            nome: string;
            dona: string;
            /** @description chi lavorava e ne aveva le condizioni */
            chi: string | null;
            possibilita: number;
            tiro: number;
            vale: boolean;
        };
        InneschiConcessioniScrittoEsito: {
            innesco: components["schemas"]["Innesco"];
            note: string[];
        };
        InneschiEsito: {
            ora_gioco: number;
            azioni: string[];
            inneschi: components["schemas"]["Innesco"][];
            avvisi: components["schemas"]["AvvisoInnesco"][];
        };
        Innesco: {
            id: number;
            azione: components["schemas"]["AzioneInnesco"];
            proprietario: components["schemas"]["InnescoProprietario"];
            regno_id: number | null;
            vassallaggio_id: number | null;
            pg: components["schemas"]["Breve"] | null;
            testo: string;
            prossima_ora: number;
            ogni_s: number | null;
            attivo: boolean;
            /** @description quante volte è scattato e aspetta il Master (0 se fermo, o di un'organizzazione archiviata) */
            scattato: number;
            secondi_rimasti: number | null;
            missione: components["schemas"]["InnescoMissione"] | null;
            /** @description i dati dell'azione: vuoti quando l'azione non li usa */
            bersaglio: components["schemas"]["BersaglioNome"] | null;
            delta: number | null;
            misura: components["schemas"]["Breve"] | null;
            percentuale: number | null;
            quantita: number | null;
            dovuto: components["schemas"]["Dovuto"] | null;
            /** @description D383: quanto dura (un evento); lo sanno tutti; scattato è un avviso per il Master */
            durata_s: number | null;
            pubblico: boolean;
            avvisa: boolean;
            /** @description D385, solo un evento: ciò che concede mentre dura (sempre vincolato) e se dura adesso */
            concessioni?: components["schemas"]["Concessione"][];
            dura?: boolean;
            /** @description D641, solo un evento: ciò che concede ai luoghi mentre dura */
            ai_luoghi?: components["schemas"]["EventoAiLuoghi"];
            calendario: components["schemas"]["InnescoCalendario"];
            /** @description D612, un pagamento: chi paga e chi incassa (vuoto = il mondo), che cosa passa (vuoto = monete) e quanto resta in tutto */
            da: components["schemas"]["ParteInnesco"] | null;
            a: components["schemas"]["ParteInnesco"] | null;
            oggetto: components["schemas"]["Breve"] | null;
            residuo: number | null;
        };
        InnescoCalendario: {
            secondi: number;
            testo: string;
            date: components["schemas"]["DataCalendario"][];
        };
        InnescoMissione: {
            id: number;
            titolo: string;
        };
        InnescoProprietario: {
            tipo: components["schemas"]["TipoProprietario"];
            id: number | null;
            nome: string;
        };
        InsegnaDi: {
            oggetto_id: number;
            insegna: components["schemas"]["InsegnaRiga"][];
        };
        InsegnaRiga: {
            abilita_id: number;
            abilita: string;
            /** @description chi ha già l'abilità a questo grado ha finito l'oggetto */
            grado_max: number;
            /** @description contro la Comprensione di chi legge (D702); vuota = non detta */
            difficolta: number | null;
        };
        /**
         * @description Un insight (D88, D91, D92): l'avanzamento che il programma ha dato da solo quando il personaggio ha ricevuto di
         *     nuovo un'abilità che aveva già. `verso`: `ricevuto` = la aveva a un grado non inferiore, e il grado ricevuto è
         *     diventato avanzamento; `percorso` = la aveva più in basso, è salito al grado consegnato e il suo percorso è
         *     diventato avanzamento (D91). `istanza_nata` = la aveva solo a X: l'insight è su un nuovo percorso, nato per
         *     riceverlo (D92). `modificabile` = l'istanza è rimasta come l'insight l'ha lasciata: si può ancora cambiare,
         *     annullare o convertire in una nuova istanza. Per una salita (`percorso`) la scelta del giocatore è tenere
         *     separate le due istanze (D103): la sua com'era, e quella consegnata al grado consegnato, 0%. Fatta la scelta lo
         *     stato è `riappreso` e `nuova_istanza_id` è l'istanza nata.
         */
        Insight: {
            id: number;
            pg_id: number | null;
            npc_id: number | null;
            portatore: string;
            istanza_id: number;
            abilita_id: number;
            abilita: string;
            fonte: string | null;
            fonte_tipo: string | null;
            grado_concesso: number;
            punti: number;
            grado_prima: number;
            pct_prima: number;
            grado_dopo: number;
            pct_dopo: number;
            /** @enum {string} */
            stato: "applicato" | "annullato" | "riappreso";
            /** @enum {string} */
            verso: "ricevuto" | "percorso";
            istanza_nata: boolean;
            nuova_istanza_id: number | null;
            creato_at: string;
            modificabile: boolean;
            creatura_id: number | null;
            concessione_id: number | null;
            fonte_id: number | null;
            ticket_id: number | null;
        };
        InsightEsito: {
            insight: components["schemas"]["Insight"][];
        };
        InsightModificaEsito: {
            insight: components["schemas"]["Insight"];
        };
        /** @description Un invito come lo vede il Master: mai il segreto. Date ISO; "" = non ancora. */
        Invito: {
            id: number;
            stato: components["schemas"]["StatoInvito"];
            nome_suggerito: string;
            creato_da: components["schemas"]["InvitoAccount"] | null;
            creato_at: string;
            scade_at: string;
            usato_at: string;
            ritirato_at: string;
            /** @description l'account nato dall'invito */
            account: components["schemas"]["InvitoAccount"] | null;
        };
        InvitoAccount: {
            id: number;
            username: string;
            display_name: string;
        };
        /** @description Il segreto e il percorso del link arrivano una sola volta: il server conserva solo l'impronta. */
        InvitoCreato: {
            invito: components["schemas"]["Invito"];
            segreto: string;
            percorso: string;
        };
        InvitoInfo: {
            nome_suggerito: string;
            scade_at: string;
        };
        /** @description D711: la routine di un altro PG in cui questo è un compagno */
        InvitoRoutine: {
            routine_id: number;
            nome: string;
            di: components["schemas"]["Breve"];
            stato: components["schemas"]["StatoRoutine"];
            passi: string[];
            quando: components["schemas"]["Innesco"] | null;
            risposta: components["schemas"]["RispostaCompagno"];
            /** @description con che cosa combatte; vuoto = l'attacco base */
            abilita_id: number | null;
        };
        Issue: {
            id: number;
            title: string;
            text: string;
            /** @enum {string} */
            sev: "bad" | "warn";
            resolved: boolean;
            decision: string | null;
        };
        /** @description La copia di un oggetto che un portatore ha (D163, revisione 0049): nome e dati letti adesso dalla definizione. */
        IstanzaOggetto: {
            id: number;
            oggetto_id: number;
            nome: string;
            descrizione: string;
            quantita: number;
            /** @description quanto regge ancora: la massima meno l'usura; 0 = è rotta (D716) */
            durabilita: number | null;
            durabilita_max: number | null;
            /** @description D716: non si usa e non dà niente, finché non la si aggiusta */
            rotta: boolean;
            /** @description l'alternativa di slot in cui è indossata; null = nella borsa */
            alternativa: number | null;
            /** @description gli slot che occupa adesso; vuoto = nella borsa */
            indossata: components["schemas"]["SlotKey"][];
            impilabile: boolean;
            peso: number | null;
            /** @description in corone: contratto, il programma non lo legge (D161) */
            valore: number | null;
            categorie: number[];
            /** @description le categorie con il nome, per la scheda dell'oggetto */
            categorie_nomi?: components["schemas"]["Breve"][];
            /** @description la rarità della definizione: chiave, id e nome mostrato (vuoti = senza rarità) */
            rarita?: string | null;
            rarita_id?: number | null;
            rarita_nome?: string;
            archiviato: boolean;
            /** @description le alternative di slot della definizione (vuoto = non si indossa) */
            slot?: components["schemas"]["SlotKey"][][];
            /** @description D649: i requisiti che il portatore non raggiunge; finché ne manca uno non la indossa */
            requisiti_mancanti?: components["schemas"]["RequisitoMancante"][];
            /** @description D649: quanto contano i requisiti per lui; null = per intero */
            requisiti_quota?: components["schemas"]["QuotaRequisiti"] | null;
            /** @description i testi di ciò che l'oggetto dà (D113, D164) */
            concede?: string[];
            /** @description D682: com'è riuscita, se è un'opera */
            opera?: components["schemas"]["OperaDi"] | null;
            /** @description D166: l'uso dell'oggetto; `usabile` = lo stato lo permette adesso */
            uso?: components["schemas"]["UsoIstanza"] | null;
            /** @description D714: gli status messi su questa copia; a chi gioca solo quelli di cui si accorge */
            status?: components["schemas"]["StatusCopia"][];
            /** @description D507: solo al Master, le parti del testo con la condizione e se il portatore le legge (`descrizione` è il testo che il portatore legge adesso) */
            parti?: components["schemas"]["ParteLetta"][];
        };
        IstanzeDi: {
            tipo: components["schemas"]["TipoPortatore"];
            id: number;
            istanze: components["schemas"]["IstanzaOggetto"][];
        };
        /** @description Allegato salvato: istantanea al momento dell'allegato (resta leggibile anche se l'elemento cambia). */
        JournalAttachment: {
            kind: components["schemas"]["AttachKind"];
            ref: string;
            label: string;
            detail: string;
            rarity: string | null;
            at?: string;
        };
        JournalEntry: {
            id: number;
            author_id: number;
            author_name: string;
            mine: boolean;
            char_id: number | null;
            char_name: string | null;
            title: string;
            /** @description Testo semplice: va mostrato come testo (mai come HTML). */
            body: string;
            tags: string[];
            attachments: components["schemas"]["JournalAttachment"][];
            visibility: components["schemas"]["JournalVisibility"];
            pinned: boolean;
            session: number | null;
            /** @description D389: l'ora di gioco della pagina (null: una pagina di prima) e la sua data nei calendari */
            ora_gioco: number | null;
            data_gioco: components["schemas"]["DataLetta"] | null;
            created_at: string;
            updated_at: string;
            version: number;
        };
        JournalList: {
            total: number;
            tags: string[];
            items: components["schemas"]["JournalEntry"][];
        };
        /** @enum {string} */
        JournalVisibility: "privato" | "gruppo";
        /** @enum {string} */
        Lato: "dai" | "chiedi";
        LatoConfronto: {
            nome: string;
            sfere: string[];
            livello_lancio: number | null;
            mech_testo: string;
        };
        LavoroBreve: {
            id: number;
            /** @enum {string} */
            stato: "in_corso" | "da_confermare" | "concluso" | "perso" | "annullato";
            nome: string;
            chi: components["schemas"]["ChiLavora"];
            rielabora: boolean;
            /** @description fatto con la ricetta, senza passaggi */
            bottone: boolean;
            inizio_ora: number | null;
            fine_ora: number | null;
        };
        LavoroEsito: {
            lavoro: components["schemas"]["LavoroIntero"];
            note: string[];
            /** @description i passaggi appena fatti */
            passaggi?: number[];
            /**
             * @description perché ci si è fermati
             * @enum {string}
             */
            perche?: "uno" | "stop" | "avviso" | "perso" | "rotto" | "stanco" | "troppi";
        };
        LavoroIntero: {
            id: number;
            /** @enum {string} */
            stato: "in_corso" | "da_confermare" | "concluso" | "perso" | "annullato";
            nome: string;
            chi: components["schemas"]["ChiLavora"];
            rielabora: boolean;
            /** @description fatto con la ricetta, senza passaggi */
            bottone: boolean;
            inizio_ora: number | null;
            fine_ora: number | null;
            /** @description D716: toglie soltanto, l'oggetto resta lo stesso: nessuna opera nuova */
            ripara: boolean;
            /** @description D716: non entra niente, e ciò che esce lo si trova */
            raccoglie: boolean;
            /** @description D718: disfa l'oggetto: tornano dei materiali, e chi lavora ne impara la base */
            smonta: boolean;
            /** @description i materiali tornati smontando, o che tornerebbero adesso */
            tornano: components["schemas"]["MaterialeLavoro"][];
            /** @description D671: che cosa cambia dalla ricetta originale */
            versione: string | null;
            /** @description se è una versione da trovare, la qualità a cui ogni pezzo deve arrivare */
            qualita_versione: string | null;
            /** @description D716: la copia che si rielabora è rotta, e ogni pezzo si tira */
            rotta: boolean;
            progetto_id: number;
            descrizione: string;
            istanza_id: number | null;
            /** @description D704: dove si lavora */
            luogo: components["schemas"]["VoceBreve"] | null;
            base: string | null;
            /** @description D708: dove si arriverebbe; vuota se il lavoro non è più al banco */
            stima: components["schemas"]["StimaLavoro"] | null;
            quanti: number;
            giornata: components["schemas"]["GiornataLavoro"] | null;
            materiali: components["schemas"]["MaterialeLavoro"][];
            pezzi: components["schemas"]["PezzoAlBanco"][];
            opera_id: number | null;
            opera_nome: string | null;
            /** @description solo al Master */
            proposta: components["schemas"]["PropostaLavoro"] | null;
            difetti_di_prima: components["schemas"]["VoceBreve"][];
            /** @description a chi l'ha aperto e al Master: quanto è andato a chi ha aiutato */
            pagato: number | null;
            pagamenti: components["schemas"]["PagaLavoro"][];
            /** @description D720: chi si può pagare; vuoto se chi guarda non paga qui, o se il lavoro è chiuso */
            aiutanti: components["schemas"]["ChiLavora"][] | null;
            /** @description solo al Master; vuoto anche se di un materiale non si sa il costo */
            costo: number | null;
        };
        Legame: {
            id: number;
            da: string;
            a: string;
            tipo_id: number;
            nota: string;
            reciproco: boolean;
            /** @description null = del Master */
            char_id: number | null;
            autore: string;
            /** @description chi guarda può modificarlo */
            mio: boolean;
            visibilita: components["schemas"]["Visibilita"];
            /** @description solo per il Master */
            visibile_a: number[];
            segreto: components["schemas"]["Segreto"] | null;
            /** @description segreto rivelato a chi guarda */
            scoperto: boolean;
            /** @description D596: chi guarda sa che c'è un segreto, non quale */
            segreto_ignoto: boolean;
            version: number;
            updated_at: string;
        };
        LetturaCalendario: {
            adesso: components["schemas"]["DataLetta"];
            da: number;
            a: number;
            voci: components["schemas"]["VoceCalendario"][];
            troncato: boolean;
            pg: components["schemas"]["Breve"] | null;
            /** @description D504: solo al Master, l'ora del mondo (con `pg_id`, `adesso` è il presente del PG, D472) */
            orologio?: components["schemas"]["DataLetta"];
        };
        LetturaPorzione: {
            porzione: components["schemas"]["Porzione"];
            adesso: components["schemas"]["DataLetta"];
            voci: components["schemas"]["VoceCalendario"][];
            troncato: boolean;
            riepilogo: components["schemas"]["RigaRiepilogo"][];
        };
        /**
         * @description `tiri_a_mano`: se chi chiede può dare i propri tiri (il Master sempre, un giocatore se la regola «Dadi del
         *     tavolo» è sì).
         */
        ListaEntita: {
            chi: components["schemas"]["EntitaGesto"][];
            bersagli: components["schemas"]["EntitaGesto"][];
            rarita: string[];
            taglie: string[];
            tiri_a_mano: boolean;
        };
        LiveCreature: {
            name: string;
            count: number;
            rarity: string;
            level: number;
        };
        LogLine: {
            r: number;
            t: string;
            k: string;
            per?: string;
        };
        LoginResponse: {
            token: string;
            user: components["schemas"]["User"];
        };
        Luna: {
            nome: string;
            ciclo_giorni: number;
            fase_zero: number;
            id: number;
            fasi: string[] | null;
        };
        /** @description D510: una luna a un'ora dell'orologio, con l'ora della prossima nuova e della prossima piena. */
        LunaAllOra: {
            calendario_id: number;
            calendario: string;
            luna_id: number;
            nome: string;
            ciclo_giorni: number;
            fasi: string[];
            fase: components["schemas"]["LunaAllOraFase"];
            prossima_nuova: number;
            prossima_piena: number;
        };
        LunaAllOraFase: {
            indice: number;
            nome: string;
            frazione: number;
        };
        LuogoLavoro: {
            id: number;
            nome: string;
            /** @description D716: gli oggetti che ci si possono raccogliere, fra quelli che sa raccogliere */
            produce: number[];
        };
        LuogoNoto: {
            /** @description null = ne ha solo sentito dire, e non sa di quale luogo si parlasse */
            id: number | null;
            /** @description «????» se ne conosce qualcosa ma non il nome */
            nome: string;
            voci: components["schemas"]["LuogoVoce"][];
        };
        /** @description Un luogo da cui si può partire (`GET /api/regni/partenza/luoghi`, D527). */
        LuogoPartenza: {
            id: number;
            nome: string;
            descrizione: string;
            tipo: string;
        };
        LuogoScambio: {
            id: number;
            nome: string;
            regno: string | null;
        };
        /** @description Una cosa che sa di una parte del luogo. */
        LuogoVoce: {
            /** @enum {string} */
            campo: "" | "dove" | "governo" | "numeri";
            campo_nome: string;
            /** @description ciò che ne sa, a quel grado; vuoto se ne sa solo il nome */
            testo: string;
            /** @description il giorno a cui vale: il suo presente se lo vede adesso, altrimenti quando l'ha visto o il giorno che dichiara chi gliel'ha detto */
            ora: number;
            /** @description lo vede adesso, aggiornato */
            adesso: boolean;
            /** @description quando gliel'hanno detto; null se l'ha visto */
            saputo: number | null;
            come: string;
            da: string | null;
        };
        /**
         * @description D341 (revisione 0073): una maledizione è uno status del ramo «Maledizione» addosso al PG: la riga di
         *     `StatusAddosso`, più ciò che fa ai numeri (`effetti`) e ciò che concede (`concede`), da leggere.
         */
        Maledizione: {
            /** @description null = posseduto come tratto (`tratto`): non è un'istanza, non si modifica e non si toglie */
            id: number | null;
            status_id: number;
            nome: string;
            descrizione: string;
            polarita: components["schemas"]["Polarita"];
            durata_s: number | null;
            turni: number;
            stack: number;
            valore: number;
            /** @description a cosa si riferisce, come si mostra: la statistica modificata o il nome del tipo di danno */
            chiave: string;
            /** @description il tipo di danno a cui si riferisce, come riferimento del catalogo (un tipo di sistema o `voce:<id>`) */
            tipo_danno?: string | null;
            origine_voce_id: number | null;
            applicata_at: string;
            /** @description l'origine (D55): come è arrivato (`mano` = dato dal Master, `abilita` = da un'abilità usata, `sistema` = dal programma: morte, combinazione, soglia; vuoto = non registrato) e, per un'abilità, il suo nome e il PG che l'ha usata */
            veicolo?: ("mano" | "abilita" | "sistema") | null;
            /** @description `origine_pg_abilita_id` = l'istanza che l'ha causato; `origine_abilita` = il nome della sua definizione, letto adesso dal catalogo (non è salvato). Vuoti per ciò che non è un'abilità del catalogo (l'attacco di una creatura). */
            origine_pg_abilita_id?: number | null;
            /** @description La statistica del catalogo a cui lo status si riferisce (una «Modifica» di STR), per id; `chiave` ne è il nome. */
            statistica_id?: number | null;
            origine_abilita?: string | null;
            usata_da_pg_id?: number | null;
            usata_da?: string | null;
            /** @description falso = il giocatore non lo vede (lo riceve solo il Master) */
            visibile?: boolean;
            /** @description i comportamenti dello status (es. `scudo`): uno scudo si riconosce da qui, mai dal nome */
            flags?: string[];
            /** @description passo 9: lo ha perché una fonte che possiede (un titolo) glielo concede come tratto; lo perde con la fonte */
            tratto?: components["schemas"]["FonteTratto"] | null;
            /** @description D89: lo status limita un'abilità del personaggio a un grado usabile; `rami` = moltiplicatore del progresso dei rami che ne discendono (1 = nessun effetto, 0 = fermi) */
            blocco?: components["schemas"]["StatusAddossoBlocco"] | null;
            /** @description D124: la durata è «finché l'origine lo mantiene» (`durata_s` è vuoto e il tempo non la fa scadere) */
            finche_origine?: boolean;
            /** @description chi l'ha causato e, con `finche_origine`, chi lo mantiene: un portatore, per id (il nome letto adesso) */
            origine?: components["schemas"]["StatusAddossoOrigine"] | null;
            effetti: string[];
            aggiunte: components["schemas"]["StatusAddossoAggiunte"][];
            eccezione: number | null;
            concede: string[];
        };
        Mappa: {
            /** @enum {string} */
            vista: "master" | "giocatore";
            pg: number | null;
            anteprima: boolean;
            tipi: components["schemas"]["TipoLegame"][];
            /** @description D519: i toni dei tipi di legame con il loro nome (vocabolario chiuso del motore). */
            toni: components["schemas"]["MappaToni"][];
            nodi: components["schemas"]["Nodo"][];
            legami: components["schemas"]["Legame"][];
            scelte: components["schemas"]["Scelta"][];
            pg_tutti: components["schemas"]["Breve"][];
            png_tutti: components["schemas"]["Breve"][];
            da_collegare: components["schemas"]["Nodo"][];
            /** @description Vista per la disposizione salvata ("master", "come:3", "pg:3") e le posizioni dei nodi spostati a mano. */
            chiave_disposizione: string;
            disposizione: components["schemas"]["Posizioni"];
        };
        MappaToni: {
            tono: components["schemas"]["Tono"];
            nome: string;
        };
        MaterialeDaAvere: {
            oggetto_id: number;
            nome: string;
            quantita: number;
            /** @description quante copie comuni ne ha chi lavora */
            ha: number;
            /** @description D683: le opere che può dare al suo posto, se le sceglie */
            opere: components["schemas"]["OperaAlPosto"][];
        };
        MaterialeLavoro: {
            oggetto_id: number;
            nome: string;
            quantita: number;
        };
        MaterialePortato: {
            oggetto_id: number;
            nome: string;
            /** @description quanto ne finisce in ogni copia */
            quantita: number;
            righe: string[];
        };
        MaterialeSaputo: {
            conoscenza_id: number;
            id: number;
            nome: string;
            da: string | null;
            dal_lavoro_id: number | null;
            righe: string[];
        };
        Mech: {
            /** @constant */
            v: 1;
            tipo: components["schemas"]["MechKind"];
            costi?: components["schemas"]["MechCost"][];
            cooldown?: components["schemas"]["MechCooldown"];
            usi?: components["schemas"]["MechUsi"] | null;
            timing?: components["schemas"]["MechTiming"];
            azione?: components["schemas"]["MechActionSlot"];
            durata?: components["schemas"]["MechDurata"];
            tiro_colpire?: boolean;
            rischio?: number;
            etichette?: string[];
            effetti: components["schemas"]["MechEffect"][];
            interazioni?: components["schemas"]["MechInterazioni"][];
            rider?: components["schemas"]["MechRider"][];
            fusione?: string[];
        };
        MechAction: {
            op: components["schemas"]["MechOp"];
            status?: string;
            stack?: number;
            turni?: number;
            stat?: string;
            valore?: number;
            pct?: number;
            /** @description status_applica (D131): status, durata, stack, intensità e probabilità stanno qui, nella forma comune */
            applicazione?: components["schemas"]["MechApplication"];
            /** @description op «risorsa»: codice minuscolo di una risorsa del catalogo ("mp", "ki"…) */
            risorsa?: string;
            modo?: string;
            nome?: string;
            hp?: number;
            eccesso_scudo?: boolean;
            /** @enum {string} */
            polarita?: "" | "buono" | "cattivo";
            testo?: string;
        };
        /** @enum {string} */
        MechActionSlot: "principale" | "bonus" | "libera" | "reazione";
        /**
         * @description *L'applicazione di uno status in una meccanica** (D4, D131): la forma comune di ogni veicolo (`Applicazione` del
         *     catalogo degli status). Lo status è il suo id (D4, D356). La durata è in secondi (`durata_s`, un turno = 6),
         *     `perenne` o `finche_origine` (D124); nessuna = la durata suggerita dello status.
         */
        MechApplication: {
            status_id: string | number;
            durata_s?: number | null;
            perenne?: boolean;
            finche_origine?: boolean;
            stack?: number;
            valore?: number;
            probabilita?: number;
        };
        /** @enum {string} */
        MechBase: "fissa" | "intervallo" | "dadi" | "incantesimo" | "arma" | "pct_hp" | "pct_danno" | "pct_eccesso" | "potenza" | "voce_guadagno";
        /** @enum {string} */
        MechCdUnit: "turni" | "minuti" | "ore" | "giorni" | "settimana" | "mesi" | "anni";
        /**
         * @description Gli status in una meccanica si indicano **per id** (D1, D4, D356): `voce:<id>` nei campi `status` (azione,
         *     condizione, scaling, costo in stack, combo), l'id nell'applicazione. Un nome che il catalogo non ha (scritto
         *     prima) resta testo: l'editor lo segna da sostituire. Funzioni in lib/statusMech.ts.
         */
        MechCondition: {
            /** @enum {string} */
            soggetto: "se" | "bersaglio";
            test: string;
            status?: string;
            valore?: number;
            testo?: string;
            entro?: number;
        };
        MechCooldown: {
            valore: number;
            unita: components["schemas"]["MechCdUnit"];
        };
        /**
         * @description `risorsa`: codice di una risorsa del catalogo (MP, KI…: l'elenco arriva dal server in
         *     `MechVocabulary.resources`), oppure "stack" (stack di uno status) o "cariche".
         */
        MechCost: {
            risorsa: string;
            valore: number;
            /** @enum {string} */
            per?: "lancio" | "turno";
            status?: string;
        };
        MechDurata: {
            tipo: components["schemas"]["MechDuration"];
            turni?: number;
            interrompibile?: boolean;
        };
        /** @enum {string} */
        MechDuration: "istantaneo" | "turni" | "mantenuto" | "canalizzato";
        MechEffect: {
            trigger: components["schemas"]["MechTrigger"];
            bersaglio: components["schemas"]["MechTarget"];
            azione: components["schemas"]["MechAction"];
            formula?: components["schemas"]["MechFormula"] | null;
            condizioni?: components["schemas"]["MechCondition"][];
            scaling?: components["schemas"]["MechScaling"][];
            probabilita?: number;
            critico?: number;
            ritardo?: number;
            figli?: components["schemas"]["MechEffect"][];
        };
        /** @enum {string} */
        MechEvent: "al_lancio" | "inizio_turno" | "fine_turno" | "quando_colpito" | "quando_colpisce" | "uccide" | "muore" | "morte_alleato" | "azione_nemica" | "dopo_abilita" | "soglia_hp" | "scambio_concluso" | "passivo";
        MechFormula: {
            base: components["schemas"]["MechBase"];
            min?: number;
            max?: number;
            dadi?: string;
            pct?: number;
            /** @enum {string} */
            di?: "se" | "bersaglio";
            /** @enum {string} */
            quale?: "max" | "attuale" | "mancante";
            /** @enum {string} */
            molt?: "nessuno" | "moltMag" | "moltFis" | "efficacia" | "grado_sfera" | "statistica";
            tipo?: string;
            penetrazione?: number;
            /** @description molt «grado_sfera» (D63): di quale sfera si legge il grado (il nome o il codice; il server lo salva per id). Vuota = l'unica sfera dell'incantesimo. */
            sfera?: string;
            /** @description molt «statistica» (D193): la statistica di chi usa che la formula legge (il codice o il nome; il server la salva per id) e il coefficiente (vuoto = 1): il valore si moltiplica per coefficiente × statistica. */
            stat?: string;
            coeff?: number;
            /** @description base «voce_guadagno» (D634): la voce del guadagno di chi usa che la formula legge (`voce:<id>`); il valore è 1 per ogni `ogni` interi, mai sotto `min` e, se c'è, mai sopra `max`. */
            voce?: string;
            ogni?: number;
        };
        MechInterazioni: {
            dopo: string;
            entro_turni: number;
            consuma_status?: string;
            effetto: components["schemas"]["MechEffect"];
        };
        /** @enum {string} */
        MechKind: "incantesimo" | "miracolo" | "skill" | "attacco" | "passiva";
        /** @enum {string} */
        MechOp: "danno" | "cura" | "danno_e_cura" | "scudo" | "status_applica" | "status_rimuovi" | "status_consuma" | "stat_mod" | "evoca" | "sposta" | "interrompi" | "reindirizza" | "dispel" | "risorsa" | "ruba_buff" | "cd_mod" | "turno_mod" | "copia" | "campo" | "esegui_sotto" | "resuscita" | "salvavita" | "legame" | "riflesso" | "doma" | "rivela" | "narrativo";
        /** @enum {string} */
        MechReach: "mischia" | "distanza" | "a_vista";
        MechRider: {
            etichetta: string;
            effetto?: components["schemas"]["MechEffect"] | null;
            grado?: number;
        };
        /** @description `sfera`: solo con `da: "grado_sfera"` (D63), come in `MechFormula`. */
        MechScaling: {
            da: string;
            status?: string;
            evento?: string;
            sfera?: string;
            passo: number;
            max?: number;
        };
        /** @enum {string} */
        MechShape: "singolo" | "area" | "catena" | "casuale" | "tutti";
        /** @enum {string} */
        MechSide: "se" | "alleato" | "nemico" | "qualsiasi" | "pet" | "oggetto";
        MechTarget: {
            lato: components["schemas"]["MechSide"];
            forma: components["schemas"]["MechShape"];
            n?: number;
            raggio?: number;
            calo?: number;
            portata?: components["schemas"]["MechReach"];
        };
        /**
         * @description `miracolo`: lo stesso modello convertito per un miracolo (D27): i valori usano la base `potenza` e `potenza_a`,
         *     `potenza_b` sono i due numeri che lo riproducono. null = il modello non ha valori da convertire.
         */
        MechTemplate: {
            id: string;
            cat: number;
            gruppo: string;
            nome: string;
            desc: string;
            mech: components["schemas"]["Mech"];
            miracolo?: components["schemas"]["MechTemplateMiracolo"] | null;
        };
        MechTemplateMiracolo: {
            mech: components["schemas"]["Mech"];
            potenza_a: number;
            potenza_b: number;
        };
        /** @enum {string} */
        MechTiming: "mio_turno" | "reazione" | "entrambi";
        MechTrigger: {
            evento: components["schemas"]["MechEvent"];
            /** @enum {string} */
            chi?: "se" | "bersaglio";
            abilita?: string;
            soglia?: number;
        };
        MechUsi: {
            n: number;
            /** @enum {string} */
            per: "scontro" | "giorno";
        };
        /** @description Vocabolario: chiave → etichetta italiana. */
        MechVocabulary: {
            events: {
                [key: string]: string;
            };
            reactive: components["schemas"]["MechEvent"][];
            sides: {
                [key: string]: string;
            };
            shapes: {
                [key: string]: string;
            };
            /** @description D714: ciò che si fa a un oggetto (lato «oggetto») */
            object_ops: components["schemas"]["MechOp"][];
            reach: {
                [key: string]: string;
            };
            ops: {
                [key: string]: string;
            };
            bases: {
                [key: string]: string;
            };
            mults: {
                [key: string]: string;
            };
            damage_types: string[];
            tests: {
                [key: string]: string;
            };
            scales: {
                [key: string]: string;
            };
            timings: {
                [key: string]: string;
            };
            actions: {
                [key: string]: string;
            };
            durations: {
                [key: string]: string;
            };
            resources: {
                [key: string]: string;
            };
            cd_units: {
                [key: string]: string;
            };
            cd_max?: number;
            kinds: {
                [key: string]: string;
            };
            max_effects: number;
            /** @description D461: la durata di un turno di scontro, in secondi (la regola `turno_secondi`). */
            turno_secondi?: number;
            status: components["schemas"]["MechVocabularyStatus"];
            /** @description D368: ogni altra voce, per id */
            voci: components["schemas"]["VociMech"];
            templates: components["schemas"]["MechTemplate"][];
        };
        MechVocabularyStatus: {
            status: {
                [key: string]: components["schemas"]["StatusMech"];
            };
            modifiers: {
                [key: string]: string;
            };
        };
        MembroGruppo: {
            tipo: components["schemas"]["TipoPortatore"];
            id: number;
            nome: string;
        };
        MembroMissione: {
            tipo: components["schemas"]["TipoPortatore"] | "assente";
            id: number | null;
            nome: string;
        };
        MembroOrg: {
            tipo: components["schemas"]["TipoPortatore"];
            id: number;
            nome: string;
            rango: components["schemas"]["Breve"] | null;
            entrato_at: string | null;
        };
        /** @description Un membro come lo vede il giocatore (scelta 4280): PG, PNG o esemplare, con il suo rango (`null` se non ne ha). */
        MembroOrganizzazione: {
            tipo: components["schemas"]["TipoPortatore"];
            id: number;
            nome: string;
            rango: components["schemas"]["Breve"] | null;
            entrato_at: string;
        };
        /** @description Il mercato di una categoria in un luogo, adesso (D607). */
        MercatoRiga: {
            luogo: components["schemas"]["Breve"];
            categoria: components["schemas"]["Breve"];
            /** @description la taglia del luogo: la somma pesata delle sue misure che contano */
            taglia: number;
            /** @description valore della merce al giorno, nella moneta di conto */
            giro: number;
            /** @description il giro dei giorni di scorta, in valore */
            scorta: number;
            /** @description valore della merce comprata (più di zero) o venduta (meno di zero) e non ancora riassorbita */
            pressione: number;
            /** @description di quanto il prezzo è spostato adesso, in percentuale, fra −tetto e +tetto */
            spostamento: number;
            /** @description fra quanti secondi di gioco la pressione è riassorbita; vuoto = non ce n'è */
            torna_in: number | null;
            /** @description vuoto = il luogo fa mercato da solo */
            segue: components["schemas"]["MercatoSeguito"] | null;
            ritocco: components["schemas"]["RitoccoPressione"] | null;
        };
        /** @description Il mercato più grande che un luogo segue (D608, D639). */
        MercatoSeguito: {
            luogo: components["schemas"]["Breve"];
            /** @description le ore di viaggio dal mercato grande a qui, con il mezzo più veloce */
            ore: number;
            ritorno: number;
            /** @description di quanto, al massimo, qui una merce vale più che lì, in percentuale */
            sopra: number;
            /** @description di quanto, al massimo, qui una merce vale meno che lì, in percentuale */
            sotto: number;
        };
        /** @description Ciò che una parte può dare in uno scambio (D622: di un PNG il giocatore vede la borsa, non ciò che indossa). */
        Merce: {
            voci: components["schemas"]["MerceVoce"][];
            /** @description solo per chi decide per quella parte */
            ricchezza: components["schemas"]["Ricchezza"] | null;
        };
        MerceVoce: {
            oggetto_id: number;
            nome: string;
            /** @description il nome della qualità, se è un'opera */
            qualita: string | null;
            quantita: number;
            moneta: boolean;
        };
        Mezzo: {
            id: number;
            nome: string;
            distanze?: number;
        };
        Missione: {
            /** @description D275: la rarità è necessaria */
            id: number;
            titolo: string;
            rarita: string;
            rarita_id?: number;
            rarita_nome: string;
            livello_consigliato: number | null;
            descrizione: string | null;
            origine: components["schemas"]["EntitaM"];
            max_chiusure: number | null;
            max_per_titolare: number | null;
            pubblica: boolean;
            creata_at: string;
            chiusure: number;
            allegati: components["schemas"]["MissioneAllegati"][];
            obiettivi: components["schemas"]["Obiettivo"][];
            finali: components["schemas"]["Finale"][];
            partecipazioni: components["schemas"]["Partecipazione"][];
            conoscenza?: components["schemas"]["RigaConoscenza"][];
            concessioni?: components["schemas"]["Concessione"][];
            /** @description D509, solo il Master: le offerte da un PNG di questa missione, anche rifiutate e ritirate (dalla più nuova) */
            offerte_png?: components["schemas"]["OffertaPng"][];
            /** @description D525, solo per il giocatore: conosciuta solo per un rifiuto, ferma a com'era a quest'ora vera; null = adesso */
            ferma_al?: string | null;
        };
        MissioneAllegati: {
            tipo: components["schemas"]["TipoPortatore"] | ("gruppo" | "voce" | "mondo" | "nessuno" | "assente" | "regno");
            id: number | null;
            nome: string;
            presente: boolean;
            voce_tipo?: string;
            nota: string;
        };
        /** @description D310: una missione del regno del PG che il PG conosce. */
        MissioneRegno: {
            id: number;
            titolo: string;
            rarita: string | null;
            rarita_nome: string | null;
            livello_consigliato: number | null;
            descrizione: string | null;
            in_corso: boolean;
        };
        MissioniAvvisiEsito: {
            avvisi: components["schemas"]["Avviso"][];
        };
        MissioniFinaliNuovoEsito: {
            /** @description D275: la rarità è necessaria */
            id: number;
            titolo: string;
            rarita: string;
            rarita_id?: number;
            rarita_nome: string;
            livello_consigliato: number | null;
            descrizione: string | null;
            origine: components["schemas"]["EntitaM"];
            max_chiusure: number | null;
            max_per_titolare: number | null;
            pubblica: boolean;
            creata_at: string;
            chiusure: number;
            allegati: components["schemas"]["MissioneAllegati"][];
            obiettivi: components["schemas"]["Obiettivo"][];
            finali: components["schemas"]["Finale"][];
            partecipazioni: components["schemas"]["Partecipazione"][];
            conoscenza?: components["schemas"]["RigaConoscenza"][];
            concessioni?: components["schemas"]["Concessione"][];
            /** @description D509, solo il Master: le offerte da un PNG di questa missione, anche rifiutate e ritirate (dalla più nuova) */
            offerte_png?: components["schemas"]["OffertaPng"][];
            /** @description D525, solo per il giocatore: conosciuta solo per un rifiuto, ferma a com'era a quest'ora vera; null = adesso */
            ferma_al?: string | null;
            finale_id: number;
        };
        MissioniObiettiviNuovoEsito: {
            /** @description D275: la rarità è necessaria */
            id: number;
            titolo: string;
            rarita: string;
            rarita_id?: number;
            rarita_nome: string;
            livello_consigliato: number | null;
            descrizione: string | null;
            origine: components["schemas"]["EntitaM"];
            max_chiusure: number | null;
            max_per_titolare: number | null;
            pubblica: boolean;
            creata_at: string;
            chiusure: number;
            allegati: components["schemas"]["MissioneAllegati"][];
            obiettivi: components["schemas"]["Obiettivo"][];
            finali: components["schemas"]["Finale"][];
            partecipazioni: components["schemas"]["Partecipazione"][];
            conoscenza?: components["schemas"]["RigaConoscenza"][];
            concessioni?: components["schemas"]["Concessione"][];
            /** @description D509, solo il Master: le offerte da un PNG di questa missione, anche rifiutate e ritirate (dalla più nuova) */
            offerte_png?: components["schemas"]["OffertaPng"][];
            /** @description D525, solo per il giocatore: conosciuta solo per un rifiuto, ferma a com'era a quest'ora vera; null = adesso */
            ferma_al?: string | null;
            obiettivo_id: number;
        };
        MissioniOfferteEsito: {
            offerte: components["schemas"]["OffertaMissione"][];
        };
        MissioniOffertePngNuovoEsito: {
            /** @description D275: la rarità è necessaria */
            id: number;
            titolo: string;
            rarita: string;
            rarita_id?: number;
            rarita_nome: string;
            livello_consigliato: number | null;
            descrizione: string | null;
            origine: components["schemas"]["EntitaM"];
            max_chiusure: number | null;
            max_per_titolare: number | null;
            pubblica: boolean;
            creata_at: string;
            chiusure: number;
            allegati: components["schemas"]["MissioneAllegati"][];
            obiettivi: components["schemas"]["Obiettivo"][];
            finali: components["schemas"]["Finale"][];
            partecipazioni: components["schemas"]["Partecipazione"][];
            conoscenza?: components["schemas"]["RigaConoscenza"][];
            concessioni?: components["schemas"]["Concessione"][];
            /** @description D509, solo il Master: le offerte da un PNG di questa missione, anche rifiutate e ritirate (dalla più nuova) */
            offerte_png?: components["schemas"]["OffertaPng"][];
            /** @description D525, solo per il giocatore: conosciuta solo per un rifiuto, ferma a com'era a quest'ora vera; null = adesso */
            ferma_al?: string | null;
            offerta_png_id: number;
        };
        MissioniPartecipazioniConcessioniScrittoEsito: {
            /** @description D275: la rarità è necessaria */
            id: number;
            titolo: string;
            rarita: string;
            rarita_id?: number;
            rarita_nome: string;
            livello_consigliato: number | null;
            descrizione: string | null;
            origine: components["schemas"]["EntitaM"];
            max_chiusure: number | null;
            max_per_titolare: number | null;
            pubblica: boolean;
            creata_at: string;
            chiusure: number;
            allegati: components["schemas"]["MissioneAllegati"][];
            obiettivi: components["schemas"]["Obiettivo"][];
            finali: components["schemas"]["Finale"][];
            partecipazioni: components["schemas"]["Partecipazione"][];
            conoscenza?: components["schemas"]["RigaConoscenza"][];
            concessioni?: components["schemas"]["Concessione"][];
            /** @description D509, solo il Master: le offerte da un PNG di questa missione, anche rifiutate e ritirate (dalla più nuova) */
            offerte_png?: components["schemas"]["OffertaPng"][];
            /** @description D525, solo per il giocatore: conosciuta solo per un rifiuto, ferma a com'era a quest'ora vera; null = adesso */
            ferma_al?: string | null;
            note?: string[];
            partecipazione_id: number;
        };
        MissioniPartecipazioniNuovoEsito: {
            /** @description D275: la rarità è necessaria */
            id: number;
            titolo: string;
            rarita: string;
            rarita_id?: number;
            rarita_nome: string;
            livello_consigliato: number | null;
            descrizione: string | null;
            origine: components["schemas"]["EntitaM"];
            max_chiusure: number | null;
            max_per_titolare: number | null;
            pubblica: boolean;
            creata_at: string;
            chiusure: number;
            allegati: components["schemas"]["MissioneAllegati"][];
            obiettivi: components["schemas"]["Obiettivo"][];
            finali: components["schemas"]["Finale"][];
            partecipazioni: components["schemas"]["Partecipazione"][];
            conoscenza?: components["schemas"]["RigaConoscenza"][];
            concessioni?: components["schemas"]["Concessione"][];
            /** @description D509, solo il Master: le offerte da un PNG di questa missione, anche rifiutate e ritirate (dalla più nuova) */
            offerte_png?: components["schemas"]["OffertaPng"][];
            /** @description D525, solo per il giocatore: conosciuta solo per un rifiuto, ferma a com'era a quest'ora vera; null = adesso */
            ferma_al?: string | null;
            partecipazione_id: number;
        };
        MissioniPartecipazioniReportNuovoEsito: {
            /** @description D275: la rarità è necessaria */
            id: number;
            titolo: string;
            rarita: string;
            rarita_id?: number;
            rarita_nome: string;
            livello_consigliato: number | null;
            descrizione: string | null;
            origine: components["schemas"]["EntitaM"];
            max_chiusure: number | null;
            max_per_titolare: number | null;
            pubblica: boolean;
            creata_at: string;
            chiusure: number;
            allegati: components["schemas"]["MissioneAllegati"][];
            obiettivi: components["schemas"]["Obiettivo"][];
            finali: components["schemas"]["Finale"][];
            partecipazioni: components["schemas"]["Partecipazione"][];
            conoscenza?: components["schemas"]["RigaConoscenza"][];
            concessioni?: components["schemas"]["Concessione"][];
            /** @description D509, solo il Master: le offerte da un PNG di questa missione, anche rifiutate e ritirate (dalla più nuova) */
            offerte_png?: components["schemas"]["OffertaPng"][];
            /** @description D525, solo per il giocatore: conosciuta solo per un rifiuto, ferma a com'era a quest'ora vera; null = adesso */
            ferma_al?: string | null;
            report_id: number;
        };
        MissioniPartecipazioniSuccessivaNuovoEsito: {
            /** @description D275: la rarità è necessaria */
            id: number;
            titolo: string;
            rarita: string;
            rarita_id?: number;
            rarita_nome: string;
            livello_consigliato: number | null;
            descrizione: string | null;
            origine: components["schemas"]["EntitaM"];
            max_chiusure: number | null;
            max_per_titolare: number | null;
            pubblica: boolean;
            creata_at: string;
            chiusure: number;
            allegati: components["schemas"]["MissioneAllegati"][];
            obiettivi: components["schemas"]["Obiettivo"][];
            finali: components["schemas"]["Finale"][];
            partecipazioni: components["schemas"]["Partecipazione"][];
            conoscenza?: components["schemas"]["RigaConoscenza"][];
            concessioni?: components["schemas"]["Concessione"][];
            /** @description D509, solo il Master: le offerte da un PNG di questa missione, anche rifiutate e ritirate (dalla più nuova) */
            offerte_png?: components["schemas"]["OffertaPng"][];
            /** @description D525, solo per il giocatore: conosciuta solo per un rifiuto, ferma a com'era a quest'ora vera; null = adesso */
            ferma_al?: string | null;
            partecipazione_id: number | null;
        };
        MissioniPrendiNuovoEsito: {
            /** @description D275: la rarità è necessaria */
            id: number;
            titolo: string;
            rarita: string;
            rarita_id?: number;
            rarita_nome: string;
            livello_consigliato: number | null;
            descrizione: string | null;
            origine: components["schemas"]["EntitaM"];
            max_chiusure: number | null;
            max_per_titolare: number | null;
            pubblica: boolean;
            creata_at: string;
            chiusure: number;
            allegati: components["schemas"]["MissioneAllegati"][];
            obiettivi: components["schemas"]["Obiettivo"][];
            finali: components["schemas"]["Finale"][];
            partecipazioni: components["schemas"]["Partecipazione"][];
            conoscenza?: components["schemas"]["RigaConoscenza"][];
            concessioni?: components["schemas"]["Concessione"][];
            /** @description D509, solo il Master: le offerte da un PNG di questa missione, anche rifiutate e ritirate (dalla più nuova) */
            offerte_png?: components["schemas"]["OffertaPng"][];
            /** @description D525, solo per il giocatore: conosciuta solo per un rifiuto, ferma a com'era a quest'ora vera; null = adesso */
            ferma_al?: string | null;
            partecipazione_id: number;
        };
        MissioniVociEsito: {
            voci: components["schemas"]["VoceEditor"][];
            concedibili: components["schemas"]["Concedibili"];
        };
        MisuraCalendario: {
            /** @enum {string} */
            misura: "reputazione" | "possedimenti";
            verso: components["schemas"]["DeltaVoceVerso"] | null;
            valore: number;
        };
        MisuraRegno: {
            misura_id: number;
            nome: string;
            valore: number;
        };
        MisuraTaglia: {
            id: number;
            nome: string;
            /** @description vuoto = la misura non conta per la taglia */
            peso: number | null;
        };
        /**
         * @description Una riga salvata, con i nomi letti dal catalogo. `valore` vuoto = l'intensità della fonte che concede l'abilità
         *     (lo status applicato, o il valore scritto nella concessione).
         */
        Modificatore: {
            id: number;
            bersaglio_tipo: components["schemas"]["BersaglioMod"];
            statistica_id: number | null;
            statistica: string | null;
            risorsa_id: number | null;
            risorsa: string | null;
            derivata: string | null;
            parametro: string | null;
            abilita_id: number | null;
            abilita: string | null;
            /** @description solo per il bersaglio `intensita_status` (D112): lo status di cui cambia l'intensità quando viene applicato */
            status_id?: number | null;
            status?: string | null;
            tipo: components["schemas"]["TipoMod"];
            valore: number | null;
            /** @description D395: solo senza valore, l'intensità vale × questo fattore (vuoto = 1; −1 = la toglie) */
            fattore_intensita?: number | null;
            /** @description D477: la riga vale solo contro un bersaglio che porta questa etichetta («+10% contro i non-morti») */
            contro_etichetta_id?: number | null;
            contro?: string | null;
            /** @description D113 §2: in corso se la riga la porta uno status, permanente se la porta un'abilità passiva */
            effetto?: components["schemas"]["EffettoMod"];
            /** @description la riga da leggere: «STR −10%» */
            testo: string;
            /** @description solo fra gli ereditati di uno status: da quale genitore viene */
            da_id?: number;
        };
        ModificatoreRegno: {
            id: number;
            misura_id: number;
            misura: string;
            /** @enum {string} */
            tipo: "somma" | "aumenta";
            valore: number;
        };
        /** @enum {string} */
        Modo: "aggiungi" | "solo" | "togli";
        /** @enum {string} */
        ModoParte: "aggiunge" | "sostituisce";
        /** @description D607: i mercati del mondo, e ciò che il Master scrive per farli (pesi, giri, le regole). */
        Mondo: {
            /** @description l'ora dell'orologio del mondo a cui la pressione è calcolata */
            ora: number;
            righe: components["schemas"]["MercatoRiga"][];
            misure: components["schemas"]["MisuraTaglia"][];
            categorie: components["schemas"]["CategoriaGiro"][];
            regole: {
                [key: string]: number;
            };
        };
        MonetaDiConto: {
            moneta: components["schemas"]["MonetaDiContoMoneta"] | null;
            categoria: components["schemas"]["Breve"] | null;
            /** @description D327: le valute che i menu propongono (gli oggetti della categoria delle monete e sotto). */
            valute: components["schemas"]["MonetaDiContoValute"][];
        };
        MonetaDiContoMoneta: {
            id: number;
            nome: string;
            valore: number | null;
        };
        MonetaDiContoValute: {
            id: number;
            nome: string;
            valore: number | null;
        };
        MonetaScambio: {
            oggetto_id: number;
            nome: string;
            quantita: number;
        };
        /** @description Un fatto che ha mosso un mercato: uno scambio, o una correzione del Master (uno dei due). */
        MossaMercato: {
            scambio: components["schemas"]["ScambioRegistro"] | null;
            /** @description da una correzione il conto della pressione riparte dal suo valore */
            ritocco: components["schemas"]["RitoccoPressione"] | null;
            /** @description di quanto lo scambio ha premuto, in valore: più di zero comprata, meno di zero venduta */
            preme: number | null;
        };
        /** @description D706: quanto la specie preferisce una sua mossa; un'abilità che non c'è vale 0 */
        MossaSpecie: {
            abilita_id: number;
            priorita: number;
        };
        /** @description A011: gli scambi che hanno mosso una riga della vista Mondo, dal più recente. */
        MosseMercato: {
            mosse: components["schemas"]["MossaMercato"][];
            /** @description quante più vecchie non sono nell'elenco */
            altre: number;
        };
        /**
         * @description Una riga del registro (D609): quante copie di che cosa, da chi a chi (vuoto = il mondo, D605), per quale
         *     causa e a quale valore.
         */
        MovimentoRegistro: {
            id: number;
            oggetto_id: number;
            nome: string;
            quantita: number;
            da: components["schemas"]["OffertaDa"] | null;
            a: components["schemas"]["OffertaDa"] | null;
            /** @description di una copia in quel momento, nella moneta di conto; vuoto = non definito (D6) */
            valore: number | null;
            causa: components["schemas"]["CausaMovimento"];
            causa_nome: string;
            scambio_id: number | null;
            ora_gioco: number | null;
            at: string;
        };
        NemicoChiusura: {
            cid: string;
            nome: string;
            livello: number;
            rarita: string;
            sconfitto: boolean;
            uscito: boolean;
            creatura_id: number | null;
            contato: boolean;
            inerme: boolean;
            /** @description D506: privo di sensi alla chiusura (parte «catturato») */
            privo_di_sensi?: boolean;
            /** @description D506, D553: come è finito; il Master lo cambia. Ogni esito vale la parte dell'EXP che dice `esiti`. */
            esito?: components["schemas"]["EsitoNemico"] | null;
            fuggito: boolean;
        };
        Nodo: {
            /** @description "pg:3", "png:12", "per:5" */
            key: string;
            tipo: components["schemas"]["TipoNodo"];
            id: number;
            nome: string;
            sotto: string;
            /** @description il PG di chi guarda */
            mio: boolean;
            morto: boolean;
            /** @description persona: chi l'ha scritta */
            scritta_da?: string;
            char_id?: number | null;
            /** @description persona, vista del Master: PNG collegato */
            npc_id?: number | null;
            /** @description PNG, vista del Master: persone dei giocatori collegate */
            alias?: components["schemas"]["NodoAlias"][];
            /** @description D590, PNG: le sue personalità. Del giocatore, quelle che il PG sa essere la stessa persona e che il nodo unisce; del Master, tutte, ognuna con il suo nodo. */
            personalita?: components["schemas"]["Breve"][];
            /** @description PNG con ritratto: versione del gettone (l'immagine si chiede a parte con legamiApi.gettoni). */
            gettone?: string | null;
            version?: number;
        };
        NodoAlias: {
            id: number;
            nome: string;
            scritta_da: string;
        };
        Nota: {
            dove: string;
            testo: string;
            /** @enum {string} */
            genere?: "avviso" | "proposta" | "null";
        };
        Novita: {
            id: number;
            pg_id: number;
            /** @description la parte della scheda: oggetti, status, livello, reputazione, missioni… */
            sezione: string;
            /** @description l'id della voce nella sua sezione («=» per un valore solo, come il livello) */
            ref: string;
            testo: string;
            letta: boolean;
            /** @description l'ora vera */
            at: string;
            /** @description D504: l'ora del mondo a cui è arrivata (il presente del PG); null per quelle di prima */
            ora_gioco?: number | null;
        };
        NovitaLetteNuovoEsito: {
            non_lette: number;
        };
        NovitaRisposta: {
            novita: components["schemas"]["Novita"][];
            non_lette: number;
            /** @description gli id scritti da questa lettura: arrivati adesso */
            nuove: number[];
        };
        Npc: {
            id: number;
            name: string;
            level: number;
            /** @description Il nome della razza del catalogo, per mostrarlo ("" se non ne ha una). Non si scrive: la razza si sceglie per id. */
            race: string;
            /** @description La razza del catalogo (passo 11). */
            razza?: components["schemas"]["Breve"] | null;
            place: string;
            /** @description D496: il possedimento dove vive, per id (facoltativo; `place` resta la zona scritta del generatore). */
            possedimento?: components["schemas"]["Breve"] | null;
            /** @description D508: dove si trova adesso (in custodia, in arresto…), per id e separato da dove vive. */
            si_trova?: components["schemas"]["Breve"] | null;
            /** @description D508: la specie da cui viene, se è stato un esemplare (resta scritta anche senza una razza con quel nome). */
            specie?: components["schemas"]["Breve"] | null;
            /** @description D508: gli altri nomi; ognuno si rivela come un dato («Rivela a…»). */
            alias?: components["schemas"]["Breve"][];
            /** @description D589: solo se il PNG ne ha più di una. */
            personalita?: components["schemas"]["Personalita"] | null;
            role: string;
            /** @description D536: le note del Master. */
            note: string;
            last: string;
            secret: string;
            history: components["schemas"]["NpcHistory"][];
            /**
             * @description Sezione PNG: comparsa → scheda → completa. I PNG scritti a mano prima della sezione sono «completa» senza scheda.
             * @enum {string}
             */
            dettaglio?: "comparsa" | "scheda" | "completa";
            scheda?: components["schemas"]["Scheda"] | components["schemas"]["SchedaComparsa"] | null;
            /** @description D137: gli dei di cui è devoto, con ciò che ognuno dà. */
            devozioni?: components["schemas"]["Devozione"][];
            /** @description D282: i titoli e le classi, come per un PG (la classe attuale è l'ultima). */
            titoli?: components["schemas"]["TitoloPosseduto"][];
            classi?: components["schemas"]["ClassePosseduta"][];
        };
        NpcHistory: {
            session: number;
            text: string;
            at: string;
        };
        NuovoOut: {
            scheda: components["schemas"]["Scheda"];
            avvisi: string[];
            errori: string[];
            composizione: components["schemas"]["Composizione"];
            combattimento: components["schemas"]["Combattimento"];
            seme: number;
            npc?: components["schemas"]["Npc"];
        };
        Obiettivo: {
            id: number;
            testo: string;
            ordine: number;
            conteggio: number;
            conteggio_totale: number | null;
            segreto: boolean;
            rivelato: boolean;
            spuntato: boolean;
            spuntato_at: string | null;
            /** @description D387: l'ora di gioco della spunta (null: non spuntato, o spuntato prima che si ricordasse) */
            spuntato_ora?: number | null;
            /** @description D335: la reputazione che dà quando è fatto */
            reputazione?: components["schemas"]["RepMissione"][];
        };
        /**
         * @description D279: un report del titolare al PG committente: la fotografia degli obiettivi che chi lo manda conosceva, e una
         *     nota.
         */
        ObiettivoRiferito: {
            id: number;
            testo: string;
            spuntato: boolean;
            conteggio: number;
            conteggio_totale: number | null;
            segreto: boolean;
        };
        Offerta: {
            id: number;
            da: components["schemas"]["OffertaDa"];
            a: components["schemas"]["OffertaA"];
            voci: components["schemas"]["VoceOfferta"][];
            doni: components["schemas"]["DonoOfferta"][];
            /** @description D554: quando il destinatario l'ha rimandata (resta aperta); vuoto = mai */
            rimandata_at?: string | null;
            /** @description D619: il conguaglio lo calcola il programma, e accettare è eseguire lo scambio */
            al_prezzo?: boolean;
            /** @description D605: il luogo scritto dal Master; vuoto = quello della controparte */
            luogo?: components["schemas"]["Breve"] | null;
            /** @description D605: il ritocco del Master al valore di mercato */
            ritocco?: components["schemas"]["RitoccoOfferta"] | null;
            /** @description D619: il conguaglio visto da chi offre (più di zero = paga lui) */
            prezzo_visto?: number | null;
            /** @description D616: chi offre, se paga lui, accetta che il resto non torni tutto */
            resto_mancante_accettato?: boolean;
            missione: components["schemas"]["OffertaMissioneBreve"] | null;
            nota: string;
            stato: components["schemas"]["StatoOfferta"];
            creata_at: string;
            decisa_at: string | null;
            partecipazione_id: number | null;
            /** @description ciò che chi legge può fare adesso: accettare o rifiutare (per il destinatario), ritirare (per chi offre) */
            puoi: components["schemas"]["OffertaPuoi"];
        };
        OffertaA: {
            tipo: components["schemas"]["TipoPortatore"];
            id: number;
            nome: string;
        };
        OffertaDa: {
            tipo: components["schemas"]["TipoPortatore"];
            id: number;
            nome: string;
        };
        OffertaMissione: {
            id: number;
            /** @enum {string} */
            stato: "aperta" | "accettata" | "rifiutata" | "ritirata";
            creata_at: string;
            decisa_at: string | null;
            partecipazione_id: number;
            nata_id: number | null;
            con_progresso: boolean;
            /** @description D278: per un gruppo la decide il capogruppo (null = qualunque membro, o un'offerta a un PG) */
            decide?: components["schemas"]["EntitaM"] | null;
            missione: components["schemas"]["OffertaMissioneMissione"] | null;
            da: components["schemas"]["EntitaM"];
            a: components["schemas"]["EntitaM"];
        };
        OffertaMissioneBreve: {
            id: number;
            titolo: string;
        };
        OffertaMissioneMissione: {
            id: number;
            titolo: string;
            rarita: string | null;
            rarita_id?: number | null;
            rarita_nome: string;
            descrizione: string | null;
        };
        /** @description D509: la missione offerta a un PG da parte di un PNG («offerta a»), da accettare o rifiutare. */
        OffertaPng: {
            id: number;
            /** @enum {string} */
            stato: "aperta" | "accettata" | "rifiutata" | "ritirata";
            nota: string;
            creata_at: string;
            decisa_at: string | null;
            ora: number | null;
            calendario: components["schemas"]["FinaleCalendario"] | null;
            partecipazione_id: number | null;
            missione: components["schemas"]["OffertaPngMissione"];
            da: components["schemas"]["EntitaM"];
            a: components["schemas"]["EntitaM"];
        };
        OffertaPngMissione: {
            id: number;
            titolo: string;
            rarita: string | null;
            rarita_id?: number | null;
            rarita_nome: string;
            descrizione: string | null;
            livello_consigliato: number | null;
        };
        OffertaPuoi: {
            decidere: boolean;
            ritirare: boolean;
        };
        OfferteNuovoEsito: {
            id: number;
            da: components["schemas"]["OffertaDa"];
            a: components["schemas"]["OffertaA"];
            voci: components["schemas"]["VoceOfferta"][];
            doni: components["schemas"]["DonoOfferta"][];
            /** @description D554: quando il destinatario l'ha rimandata (resta aperta); vuoto = mai */
            rimandata_at?: string | null;
            /** @description D619: il conguaglio lo calcola il programma, e accettare è eseguire lo scambio */
            al_prezzo?: boolean;
            /** @description D605: il luogo scritto dal Master; vuoto = quello della controparte */
            luogo?: components["schemas"]["Breve"] | null;
            /** @description D605: il ritocco del Master al valore di mercato */
            ritocco?: components["schemas"]["RitoccoOfferta"] | null;
            /** @description D619: il conguaglio visto da chi offre (più di zero = paga lui) */
            prezzo_visto?: number | null;
            /** @description D616: chi offre, se paga lui, accetta che il resto non torni tutto */
            resto_mancante_accettato?: boolean;
            missione: components["schemas"]["OffertaMissioneBreve"] | null;
            nota: string;
            stato: components["schemas"]["StatoOfferta"];
            creata_at: string;
            decisa_at: string | null;
            partecipazione_id: number | null;
            /** @description ciò che chi legge può fare adesso: accettare o rifiutare (per il destinatario), ritirare (per chi offre) */
            puoi: components["schemas"]["OffertaPuoi"];
            note: string[];
        };
        OggettiDaiNuovoEsito: {
            ids: number[];
            a: components["schemas"]["IstanzeDi"];
            note: string[];
        };
        OggettiIstanzeIndossaNuovoEsito: {
            tolte: number[];
            a: components["schemas"]["IstanzeDi"];
            note: string[];
        };
        OggettiIstanzeRielaboraEsito: {
            /** @description la copia rielaborata */
            id: number;
            /** @description l'opera che è diventata */
            oggetto_id: number;
            a: components["schemas"]["IstanzeDi"];
            note: string[];
        };
        OggettiIstanzeSpostaNuovoEsito: {
            id: number;
            da: components["schemas"]["IstanzeDi"];
            a: components["schemas"]["IstanzeDi"];
            note: string[];
        };
        OggettiIstanzeTogliDiDossoNuovoEsito: {
            a: components["schemas"]["IstanzeDi"];
            note: string[];
        };
        OggettiIstanzeToltoEsito: {
            da: components["schemas"]["IstanzeDi"];
            note: string[];
        };
        OggettiStatusEsito: {
            /** @description la copia che ha (o aveva) lo status: di una pila, quella che se n'è staccata */
            id: number;
            a: components["schemas"]["IstanzeDi"];
            note: string[];
        };
        /** @description D683: un'opera che chi dà può scegliere al posto dell'oggetto chiesto, da cui è nata. */
        OperaAlPosto: {
            istanza_id: number;
            oggetto_id: number;
            nome: string;
            /** @description il nome della sua qualità; vuoto = senza promesse */
            qualita: string | null;
            quantita: number;
            indossata: boolean;
            valore: number | null;
        };
        OperaChi: {
            tipo: string;
            id: number;
            nome: string;
        };
        /** @description Ciò che un oggetto ha in più perché qualcuno l'ha creato (D682). */
        OperaDi: {
            /** @description l'oggetto del catalogo da cui è nata */
            base_id: number | null;
            base: string | null;
            /** @description la più bassa fra le promesse (D665) */
            qualita: components["schemas"]["Breve"] | null;
            promesse: components["schemas"]["PromessaOpera"][];
            /** @description solo nell'elenco del Master (D354) */
            fatta_da?: components["schemas"]["OperaChi"] | null;
        };
        Opt: {
            v: string;
            l: string;
            sub?: string;
        };
        Opzione: {
            v: string;
            nome: string;
        };
        /** @description Che cosa chi chiede può proporre per un'abilità di un personaggio, e perché no. */
        OpzioniRichieste: {
            istanza_id: number;
            nome: string;
            tipo: string;
            evoluzione: components["schemas"]["OpzioniRichiesteEvoluzione"];
            variante: components["schemas"]["OpzioniRichiesteVariante"];
            /** @description D448: il giocatore propone a parole la sua specializzazione; `proposta` = ciò che ha già scritto nella richiesta */
            specializzazione: components["schemas"]["OpzioniRichiesteSpecializzazione"];
        };
        OpzioniRichiesteEvoluzione: {
            puo: boolean;
            motivo: string;
            in_attesa: number | null;
            rami: components["schemas"]["Ramo"][];
        };
        OpzioniRichiesteSpecializzazione: {
            puo: boolean;
            motivo: string;
            in_attesa: number | null;
            proposta?: string;
        };
        OpzioniRichiesteVariante: {
            puo: boolean;
            motivo: string;
        };
        OrgBreve: {
            id: number;
            nome: string;
            tipo: components["schemas"]["TipoBreve"];
            archiviata: boolean;
        };
        Organizzazione: {
            id: number;
            nome: string;
            descrizione: string | null;
            archiviata: boolean;
            tipo: components["schemas"]["TipoBreve"];
            esclusiva: boolean;
            max_membri: number | null;
            membri: components["schemas"]["MembroOrg"][];
            ranghi: components["schemas"]["Rango"][];
            requisiti: components["schemas"]["Requisito"][];
            capo: components["schemas"]["OrganizzazioneCapo"] | null;
            /** @description D508: la sede (un possedimento), il regno a cui appartiene (al più uno), i ranghi che guidano con chi li tiene */
            sede?: components["schemas"]["Breve"] | null;
            regno?: components["schemas"]["Breve"] | null;
            guida?: components["schemas"]["OrganizzazioneGuida"][];
        };
        OrganizzazioneCapo: {
            tipo: components["schemas"]["TipoPortatore"];
            id: number;
            nome: string;
        };
        OrganizzazioneGuida: {
            id: number;
            nome: string;
            membri: components["schemas"]["OrganizzazioneCapo"][];
        };
        /**
         * @description Un'organizzazione di cui il PG è membro (D330): il rango è suo, `null` se non ne ha. Scelta 4280: la
         *     descrizione, il capo (chi tiene il rango di capo, `null` se nessuno) e gli altri membri dal rango più alto;
         *     `membri` è `null` per i tipi con la cittadinanza (i regni hanno la loro pagina). Facoltativi: una risposta di
         *     prima non li ha.
         */
        OrganizzazionePg: {
            id: number;
            nome: string;
            tipo: components["schemas"]["TipoOrganizzazione"];
            archiviata: boolean;
            rango: components["schemas"]["Breve"] | null;
            descrizione?: string;
            capo?: components["schemas"]["MembroOrganizzazione"] | null;
            membri?: components["schemas"]["MembroOrganizzazione"][] | null;
            /** @description D508: la sede, il regno a cui appartiene, i ranghi che la guidano con chi li tiene */
            sede?: components["schemas"]["Breve"] | null;
            regno?: components["schemas"]["OrganizzazionePgRegno"] | null;
            guida?: components["schemas"]["OrganizzazionePgGuida"][];
        };
        OrganizzazionePgGuida: {
            id: number;
            nome: string;
            membri: components["schemas"]["OrganizzazionePgGuidaMembri"][];
        };
        OrganizzazionePgGuidaMembri: {
            tipo: components["schemas"]["TipoPortatore"];
            id: number;
            nome: string;
        };
        OrganizzazionePgRegno: {
            id: number;
            nome: string;
            nascosto?: boolean;
        };
        OrganizzazioniEsito: {
            tipi: components["schemas"]["TipoOrg"][];
            organizzazioni: components["schemas"]["OrgBreve"][];
        };
        OrganizzazioniMembriEsceNuovoEsito: {
            note: string[];
            id: number;
            nome: string;
            descrizione: string | null;
            archiviata: boolean;
            tipo: components["schemas"]["TipoBreve"];
            esclusiva: boolean;
            max_membri: number | null;
            membri: components["schemas"]["MembroOrg"][];
            ranghi: components["schemas"]["Rango"][];
            requisiti: components["schemas"]["Requisito"][];
            capo: components["schemas"]["OrganizzazioneCapo"] | null;
            /** @description D508: la sede (un possedimento), il regno a cui appartiene (al più uno), i ranghi che guidano con chi li tiene */
            sede?: components["schemas"]["Breve"] | null;
            regno?: components["schemas"]["Breve"] | null;
            guida?: components["schemas"]["OrganizzazioneGuida"][];
        };
        OrganizzazioniMembriInBloccoModificaEsito: {
            id: number;
            nome: string;
            descrizione: string | null;
            archiviata: boolean;
            tipo: components["schemas"]["TipoBreve"];
            esclusiva: boolean;
            max_membri: number | null;
            membri: components["schemas"]["MembroOrg"][];
            ranghi: components["schemas"]["Rango"][];
            requisiti: components["schemas"]["Requisito"][];
            capo: components["schemas"]["OrganizzazioneCapo"] | null;
            /** @description D508: la sede (un possedimento), il regno a cui appartiene (al più uno), i ranghi che guidano con chi li tiene */
            sede?: components["schemas"]["Breve"] | null;
            regno?: components["schemas"]["Breve"] | null;
            guida?: components["schemas"]["OrganizzazioneGuida"][];
            in_blocco: components["schemas"]["OrganizzazioniMembriInBloccoModificaEsitoInBlocco"];
        };
        OrganizzazioniMembriInBloccoModificaEsitoInBlocco: {
            cambiati: number;
            nomi: string[];
            testo: string;
            evento_id: number;
        };
        OrganizzazioniMembriModificaEsito: {
            note: string[];
            id: number;
            nome: string;
            descrizione: string | null;
            archiviata: boolean;
            tipo: components["schemas"]["TipoBreve"];
            esclusiva: boolean;
            max_membri: number | null;
            membri: components["schemas"]["MembroOrg"][];
            ranghi: components["schemas"]["Rango"][];
            requisiti: components["schemas"]["Requisito"][];
            capo: components["schemas"]["OrganizzazioneCapo"] | null;
            /** @description D508: la sede (un possedimento), il regno a cui appartiene (al più uno), i ranghi che guidano con chi li tiene */
            sede?: components["schemas"]["Breve"] | null;
            regno?: components["schemas"]["Breve"] | null;
            guida?: components["schemas"]["OrganizzazioneGuida"][];
        };
        OrganizzazioniMembriNuovoEsito: {
            note: string[];
            id: number;
            nome: string;
            descrizione: string | null;
            archiviata: boolean;
            tipo: components["schemas"]["TipoBreve"];
            esclusiva: boolean;
            max_membri: number | null;
            membri: components["schemas"]["MembroOrg"][];
            ranghi: components["schemas"]["Rango"][];
            requisiti: components["schemas"]["Requisito"][];
            capo: components["schemas"]["OrganizzazioneCapo"] | null;
            /** @description D508: la sede (un possedimento), il regno a cui appartiene (al più uno), i ranghi che guidano con chi li tiene */
            sede?: components["schemas"]["Breve"] | null;
            regno?: components["schemas"]["Breve"] | null;
            guida?: components["schemas"]["OrganizzazioneGuida"][];
        };
        Orologio: {
            ora_gioco: number;
            calendario: components["schemas"]["FinaleCalendario"];
        };
        /**
         * @description Una risorsa che il personaggio possiede, come la descrive il catalogo: nome, codice, colore e aspetto vengono
         *     dalla definizione. `turno` = quanto cambia a fine turno di scontro (null = in combattimento non si rigenera;
         *     negativo = si disperde). I valori arrivano esatti, con i decimali: si arrotondano solo qui, quando si mostrano.
         */
        OwnedResource: {
            id: number;
            code: string;
            codice: string;
            name: string;
            colore: string;
            di_sistema: boolean;
            value: number;
            max: number;
            aspetto?: components["schemas"]["ResourceLook"];
            turno: number | null;
        };
        PagaLavoro: {
            scambio_id: number;
            /** @description vuoto = qualcuno che non è nel gioco */
            a: components["schemas"]["ChiLavora"] | null;
            quanto: number;
        };
        /** @description Che cosa è successo registrando una scadenza scattata. */
        PagamentoEsito: {
            per_volta: number;
            scatti: number;
            /** @description quanto si doveva */
            totale: number;
            pagato: number;
            /** @description ciò che non è passato: è nella richiesta */
            manca: number;
            motivo: string | null;
            scambio_id: number | null;
            richiesta_id: number | null;
        };
        PagamentoInnesco: {
            per_volta: number;
            scatti: number;
            totale: number;
            pagato: number;
            manca: number;
            motivo: string | null;
            scambio_id: number | null;
            richiesta_id: number | null;
        };
        PagamentoScambio: {
            /** @description il conguaglio arrotondato alla moneta più piccola */
            dovuto: number | null;
            unita: number | null;
            monete: components["schemas"]["MonetaScambio"][];
            /** @description le monete le ha proposte il programma */
            proposta: boolean;
            resto: components["schemas"]["MonetaScambio"][];
            resto_dovuto: number;
            resto_mancante: number;
            /** @description D615, D616: il resto non torna tutto, lo conferma chi decide per chi paga */
            serve_conferma: boolean;
        };
        /** @description Il paradigma verificato dal server per l'anteprima: i gradi per albero e l'overcast (D10, D30). */
        ParadigmCheck: {
            alberi: components["schemas"]["ParadigmCheckAlberi"][];
            grado: number;
            efficacia: number;
            livello_lancio: number | null;
            overcast: boolean;
            note: string[];
            grado_lancio: number | null;
            livello_costo: number | null;
            costo_fattore: number;
            tempo_lancio: number | null;
        };
        ParadigmCheckAlberi: {
            sfera_id: number | null;
            sfera: string | null;
            nodi: number[];
            nomi: string[];
            grado: number;
        };
        /** @description Un nodo dell'albero fra cui si sceglie il paradigma (D10): un'istanza del catalogo che il personaggio conosce. */
        ParadigmNode: {
            id: number;
            abilita_id: number;
            nome: string;
            parent_id: number | null;
            profondita: number;
            /** @description `grado` = quello con cui l'abilità si usa scegliendo il nodo: con più istanze della stessa abilità (D62) la somma di quelle a X, altrimenti la più alta. `grado_istanza` = quello di questa sola istanza. */
            grado: number;
            x: number;
            padroneggiato: boolean;
            grado_istanza?: number;
            istanze?: number;
            istanza_n?: number;
            /** @description D81: il nodo è il livello concesso da una fonte, non un'istanza del personaggio */
            concessa?: boolean;
            /** @description D428: il grado con cui il nodo agisce, ereditato dagli antenati padroneggiati (Spada X + Iaido I → X; si somma solo quando anche il nodo è a X: XX). */
            grado_agito?: number;
        };
        /**
         * @description Un albero del paradigma: quello della skill, oppure quello della conoscenza di una sfera dell'incantesimo.
         *     `radice_id` null = il personaggio non ha studiato quella sfera (lancia lo stesso, con grado 0).
         */
        ParadigmTree: {
            sfera_id: number | null;
            sfera: string | null;
            radice_id: number | null;
            nodi: components["schemas"]["ParadigmNode"][];
            predefinito: number[];
            complessivo: number;
        };
        /** @description `grado` per un'abilità; `stack`, `valore` e (solo se non è vincolata) `durata_s` per uno status. */
        ParametriConcessione: {
            grado?: number;
            stack?: number;
            valore?: number;
            durata_s?: number;
            quantita?: number;
            quantita_max?: number;
            probabilita?: number;
        };
        /** @enum {string} */
        ParametroContributo: "fattore" | "divisore";
        ParteFusione: {
            chiave: string;
            nome: string;
            opzioni: components["schemas"]["ParteFusioneOpzioni"][];
            default: components["schemas"]["ValoreParte"];
            scelta: components["schemas"]["ValoreParte"];
        };
        ParteFusioneOpzioni: {
            valore: components["schemas"]["ValoreParte"];
            testo: string;
        };
        ParteInnesco: {
            /** @enum {string} */
            tipo: "pg" | "npc" | "creatura" | "luogo";
            id: number;
            nome: string;
        };
        /** @description Su una copia, per il Master: se il portatore la legge adesso e perché. */
        ParteLetta: {
            id: number;
            ordine: number;
            testo: string;
            modo: components["schemas"]["ModoParte"];
            /** @description l'abilità che fa leggere la parte (per id) e il grado minimo (vuoto = 1); senza abilità solo per rivelazione */
            abilita_id: number | null;
            abilita_nome: string | null;
            grado_min: number | null;
            /** @description la condizione a parole */
            condizione: string;
            letta: boolean;
            perche: string;
        };
        ParteLuogo: {
            v: string;
            nome: string;
            /** @description che cosa se ne sa, da 0 (niente) a 4 (tutto) */
            gradi: string[];
        };
        ParteOggetto: {
            id: number;
            ordine: number;
            testo: string;
            modo: components["schemas"]["ModoParte"];
            /** @description l'abilità che fa leggere la parte (per id) e il grado minimo (vuoto = 1); senza abilità solo per rivelazione */
            abilita_id: number | null;
            abilita_nome: string | null;
            grado_min: number | null;
            /** @description la condizione a parole */
            condizione: string;
        };
        /**
         * @description Chi paga o chi incassa: un portatore, un luogo (la sua cassa, con il tesoriere di adesso; vuoto = il luogo non
         *     ha una cassa) o il mondo (senza id).
         */
        ParteScadenza: {
            tipo: components["schemas"]["TipoParteScadenza"];
            id: number | null;
            nome: string;
            tesoriere: components["schemas"]["OffertaDa"] | null;
        };
        Partecipazione: {
            id: number;
            missione_id: number | null;
            missione_titolo: string;
            titolare: components["schemas"]["EntitaM"];
            /** @enum {string} */
            stato: "aperta" | "chiusa";
            aperta_at: string;
            chiusa_at: string | null;
            aperta_ora: number;
            chiusa_ora: number | null;
            secondi_trascorsi: number;
            incassano: components["schemas"]["Incassano"] | null;
            capogruppo: components["schemas"]["RicompensaVoce"] | null;
            successiva: ("aperta" | "scartata") | null;
            obiettivi: components["schemas"]["Obiettivo"][];
            finali: components["schemas"]["Finale"][];
            finale_raggiunto: components["schemas"]["PartecipazioneFinaleRaggiunto"] | null;
            membri_apertura: components["schemas"]["MembroMissione"][];
            membri_chiusura: components["schemas"]["MembroMissione"][];
            ricompense: components["schemas"]["Ricompensa"][];
            resoconto?: components["schemas"]["Resoconto"] | null;
            concessioni?: components["schemas"]["Concessione"][];
            /** @description D279: vero = chi guarda ne è solo committente: obiettivi e «pronto» sono quelli dell'ultimo report ricevuto */
            riferita?: boolean;
            /** @description D279: il Master tutti; il giocatore quelli mandati o ricevuti dai suoi PG */
            report?: components["schemas"]["Report"][];
        };
        PartecipazioneFinaleRaggiunto: {
            id: number;
            titolo: string;
            fallimento: boolean;
        };
        PartiDi: {
            oggetto_id: number;
            descrizione: string;
            parti: components["schemas"]["ParteOggetto"][];
        };
        /**
         * @description Una particolarità di un'istanza. Una **variante** aggiunge qualcosa alla meccanica di base (`mech`). Una
         *     **specializzazione** (D112) non ha effetti né modificatori suoi: nasce alla chiusura di un ciclo e concede
         *     un'abilità del catalogo, passiva o attiva (`abilita_id`); il personaggio ne ha l'istanza finché la
         *     specializzazione c'è (`AbilitaConosciuta.particolarita_id`).
         */
        Particolarita: {
            id: number;
            /** @enum {string} */
            tipo: "variante" | "specializzazione";
            /** @description Com'è salvata (riferimenti) e la stessa con i nomi, da mostrare e da rimandare modificata. Vuota per una specializzazione. */
            mech: components["schemas"]["Aggiunta"];
            mech_testo: string;
            mech_versione: number;
            grado_nascita: number;
            ciclo: number;
            concessa_da: number;
            concessa_da_nome: string | null;
            contesto_dio: string | null;
            ticket_id: number | null;
            /** @description D100: il percorso del nodo (la riga dell'istanza) da cui è nata, quale percorso è (da 1) e quale ciclo del nodo ha chiuso (i cicli dei percorsi in fila). */
            percorso_id?: number;
            percorso_n?: number;
            ciclo_nodo?: number;
            /** @description D112, solo una specializzazione: l'abilità che concede, per id; il server può dare accanto il suo nome (`abilita` come testo) o una descrizione breve (`abilita` come oggetto). */
            abilita_id?: number | null;
            abilita?: string | components["schemas"]["AbilitaConcessa"] | null;
            concessa_istanza_id: number;
            tiene_istanza: boolean;
            modificatori: components["schemas"]["Modificatore"][];
        };
        PassaggioFatto: {
            id: number;
            tentativo: number;
            risultato: number;
            difficolta: number;
            malus: number;
            punti: number;
            critico: boolean;
            secondi: number;
        };
        /** @enum {string} */
        PassoPrezzo: "valore" | "mercato" | "scarto" | "pagamento";
        PassoRoutine: {
            ordine: number;
            abilita_id: number | null;
            abilita: string | null;
            /** @description D707: il terreno di caccia in cui cerca la preda */
            terreno_id: number | null;
            terreno: string | null;
            /** @description la preda */
            specie_id: number | null;
            specie: string | null;
            /** @description quanto ci vuole a trovarne una; vuoto se lì non nasce più */
            cerca_s: number | null;
            /** @description la fonte: un oggetto del catalogo, per esempio un manuale */
            oggetto_id: number | null;
            oggetto: string | null;
            /** @description D714: quale copia del PG studia; vuota = una non sua, o quella che studiava non c'è più */
            copia_id: number | null;
            /** @description D714: perché la copia scelta non c'è più; la routine si ferma */
            copia_persa: string | null;
            /** @description D716: la ricetta con cui raccoglie */
            progetto_id: number | null;
            progetto: string | null;
            /** @description D716: dove raccoglie; vuoto = il luogo non c'è più, e la routine si ferma */
            possedimento_id: number | null;
            luogo: string | null;
            durata_s: number | null;
            /** @description D711: i pet che porta a caccia, nell'ordine in cui li chiama */
            pet: components["schemas"]["Breve"][];
            testo: string;
            /** @description D699: perché l'oggetto non gli insegna più niente; la routine si ferma */
            finito: string | null;
            /** @description D702: quanta parte capisce dell'oggetto che studia, in %; vuoto se l'oggetto non lo dice */
            capito?: number | null;
        };
        /**
         * @description D100: una delle righe che compongono un nodo. Un nodo padroneggiato con cui altre istanze a X si sono fuse ne ha
         *     più d'una (lui per primo); ogni altra voce ne ha una sola.
         */
        Percorso: {
            id: number;
            n: number;
            grado: number;
            pct: number;
            cicli_chiusi: number;
            usi: number;
            acquisita_at: string;
            ciclo_chiuso: boolean;
            rami: number;
        };
        /** @description D589, D590: le personalità dello stesso PNG (solo il Master). */
        Personalita: {
            /** @description Il PNG che ha il corpo: vita, statistiche, livello, abilità, oggetti, memoria. */
            corpo: components["schemas"]["Breve"];
            /** @description La personalità che si incontra adesso. */
            in_scena_id: number;
            /** @description Tutte, prima quella che ha il corpo. */
            tutte: components["schemas"]["Breve"][];
            /** @description I PG che sanno che queste personalità sono la stessa persona. */
            sanno: components["schemas"]["PersonalitaSanno"][];
        };
        PersonalitaSanno: {
            pg_id: number;
            npc_ids: number[];
        };
        /**
         * @description D375: i pet che un PG può chiamare in campo. `limite` = la derivata «Pet in campo»; `in_campo` = quanti, vivi,
         *     ci sono.
         */
        PetDelPg: {
            limite: number;
            in_campo: number;
            pet: components["schemas"]["PetDelPgPet"][];
        };
        PetDelPgPet: {
            id: number;
            nome: string;
            livello: number;
            viva: boolean;
            cid: string | null;
            in_campo: boolean;
        };
        PetPortabile: {
            id: number;
            nome: string;
            livello: number;
        };
        Pezzi: {
            forma_governo: components["schemas"]["Pezzo"][];
            tipo_possedimento: components["schemas"]["Pezzo"][];
            tipo_relazione: components["schemas"]["Pezzo"][];
            legge_successione: components["schemas"]["Pezzo"][];
            misura: components["schemas"]["Pezzo"][];
            piano: components["schemas"]["Pezzo"][];
            facolta: components["schemas"]["PezziFacolta"][];
        };
        PezziFacolta: {
            codice: string;
            descrizione: string;
        };
        /**
         * @description I pezzi di un tipo di voce: se si dà a un personaggio, se ha una madre, se chiede un codice, se si ottiene a un
         *     livello.
         */
        PezziTipoVoce: {
            si_da: boolean;
            madre: boolean;
            codice: boolean;
            livello: boolean;
        };
        Pezzo: {
            id: number;
            nome: string;
            descrizione: string;
            archiviato: boolean;
            modificatori: components["schemas"]["ModificatoreRegno"][];
            /** @description solo il tipo di possedimento (D294, D295) */
            emerge_da_id?: number | null;
            emerge_soglia?: number | null;
            portata?: number | null;
            /** @description solo la legge di successione (D300) */
            flag?: string[];
        };
        PezzoAlBanco: {
            pezzo_id: number;
            nome: string;
            descrizione: string;
            abilita: string;
            statistica: string;
            ausiliarie: string[];
            effetti: string[];
            materiali: components["schemas"]["MaterialeDaAvere"][];
            chi: components["schemas"]["ChiLavora"];
            persi: number;
            /** @description D696: il grado di chi lavora in questa promessa: divide tempo e fatica */
            maestria: number;
            cominciato: boolean;
            punti: number;
            sotto_zero: boolean;
            stop: number | null;
            /** @description quella che i punti raggiungono adesso; vuota = nessun passaggio ancora */
            qualita: string | null;
            /** @description chi lavora lo sa già fare e lo mette senza tirare; se è cominciato, lo ha messo così */
            pronto: boolean;
            prova: components["schemas"]["ProvaPassaggio"] | null;
            passaggi: components["schemas"]["PassaggioFatto"][];
        };
        PezzoDef: {
            id: number;
            nome: string;
            descrizione: string;
            abilita_id: number;
            abilita_nome: string;
            statistica_id: number;
            statistica_nome: string;
            ausiliarie: components["schemas"]["VoceBreve"][];
            /** @description vuota = la dice la forza delle promesse (D708) */
            difficolta: number | null;
            difetto_id: number | null;
            difetto_nome: string | null;
            deriva_da_id: number | null;
            deriva_da_nome: string | null;
            /** @description D696: la skill di chi sa fare questa promessa; vuota finché nessuno l'ha fatta */
            maestria_id: number | null;
            maestria_nome: string | null;
            effetti: components["schemas"]["EffettoPezzo"][];
            materiali: components["schemas"]["MaterialeLavoro"][];
            /** @description è servito a un lavoro: non cambia più */
            usato: boolean;
            archiviato: boolean;
        };
        PezzoNoto: {
            id: number;
            nome: string;
            effetti: string[];
        };
        PezzoPreset: {
            voce_id: number;
            tipo: string | null;
            nome: string | null;
            elenco: string | null;
            modo: components["schemas"]["Modo"];
            gruppo: string | null;
            peso: number | null;
            probabilita: number | null;
            grado_min: number | null;
            grado_max: number | null;
            quantita_min: number | null;
            quantita_max: number | null;
        };
        PezzoProposto: {
            pezzo_id: number;
            nome: string;
            riuscito: boolean;
            /** @description sotto il gradino più basso: il pezzo si rompe, e con lui l'oggetto che si rielabora */
            rotto: boolean;
            qualita_id: number | null;
            potenza: number | null;
            difetto: boolean;
            difetto_id: number | null;
        };
        PezzoSaputo: {
            conoscenza_id: number;
            id: number;
            nome: string;
            descrizione: string;
            /** @description chi gliel'ha insegnato */
            da: string | null;
            dal_lavoro_id: number | null;
            abilita: string;
            effetti: string[];
            /** @description la rarità a cui puntava l'opera in cui l'ha fatto con le sue mani */
            risolto: string | null;
            pronto: boolean;
            /** @description D696: il grado in questa promessa */
            maestria: number;
            /** @description la sua maestria fra le abilità; vuota = non l'ha ancora */
            istanza_id: number | null;
            /** @description quanti lavori conclusi l'hanno fatta */
            opere: number;
        };
        PgRegni: {
            pg: components["schemas"]["Breve"];
            cittadinanza: components["schemas"]["RegnoBreve"] | null;
            regno_di_partenza: components["schemas"]["RegnoBreve"] | null;
            luogo_di_partenza: components["schemas"]["Breve"] | null;
            possedimenti: components["schemas"]["PossedimentoPg"][];
            dominio: components["schemas"]["DominioPg"];
            /** @description il signore, se il PG è vassallo di qualcuno */
            signore: components["schemas"]["ChiPubblico"] | null;
            missioni: components["schemas"]["MissioneRegno"][];
        };
        /** @enum {string} */
        PlayerTicketKind: "funzione" | "contenuto" | "regola";
        PngAliasToltoEsito: {
            npc: components["schemas"]["Npc"];
        };
        PngComparseNuovoEsito: {
            comparse: components["schemas"]["Comparsa"][];
            seme: number;
            avvisi: string[];
            npc?: components["schemas"]["Npc"][];
        };
        PngSchedeAliasNuovoEsito: {
            npc: components["schemas"]["Npc"];
            alias: components["schemas"]["Breve"];
        };
        PngSchedeInBloccoModificaEsito: {
            cambiati: number;
            nomi: string[];
            testo: string;
        };
        PngSchedeModificaEsito: {
            npc: components["schemas"]["Npc"];
            errori: components["schemas"]["Nota"][];
            avvisi: components["schemas"]["Nota"][];
            note: string[];
        };
        PngSchedePromuoviNuovoEsito: {
            npc: components["schemas"]["Npc"];
            avvisi: string[];
        };
        PngSchedeRigaEsito: {
            celle: string[];
            markdown: string;
        };
        PngSchedeSiTrovaScrittoEsito: {
            npc: components["schemas"]["Npc"];
            note: string[];
        };
        /** @enum {string} */
        Polarita: "buono" | "cattivo" | "neutro";
        PortatoreTempo: {
            tipo: components["schemas"]["TipoPortatore"];
            id: number;
            nome: string;
        };
        /**
         * @description D387: una porzione del calendario (del Master): una finestra fissa, relativa all'adesso o una sessione del
         *     tavolo (D389: `sessione` = il numero; `sessione_ultima` = segue la sessione in corso) più un filtro
         */
        Porzione: {
            id: number;
            nome: string;
            /** @enum {string} */
            modo: "fissa" | "relativa" | "sessione";
            da_ora: number | null;
            a_ora: number | null;
            prima_s: number | null;
            dopo_s: number | null;
            sessione: number | null;
            sessione_ultima: boolean;
            generi: components["schemas"]["GenereVoce"][];
            entita: components["schemas"]["EntitaVoce"][];
            pg: components["schemas"]["Breve"] | null;
            /** @description la finestra adesso (null: una sessione senza ora d'inizio) */
            da: number | null;
            a: number | null;
            data_da: components["schemas"]["DataLetta"] | null;
            data_a: components["schemas"]["DataLetta"] | null;
        };
        Posizione: {
            piano: components["schemas"]["Breve"] | null;
            x: number;
            y: number;
            da_ora: number;
            a_ora: number | null;
        };
        PosizioneNodo: {
            x: number;
            y: number;
        };
        Posizioni: {
            [key: string]: components["schemas"]["PosizioneNodo"];
        };
        Possedimento: {
            id: number;
            nome: string;
            descrizione: string;
            tipo: components["schemas"]["Breve"];
            contenitore: components["schemas"]["Breve"] | null;
            titolare: components["schemas"]["EntitaRegno"] | null;
            terra_di_nessuno: boolean;
            amministratore: components["schemas"]["EntitaRegno"] | null;
            capitale: boolean;
            partenza: boolean;
            portata: number | null;
            portata_propria: number | null;
            misure: components["schemas"]["PossedimentoMisure"][];
            posizione: components["schemas"]["Posizione"] | null;
            /** @description solo nel dettaglio */
            posizioni?: components["schemas"]["Posizione"][];
            storia?: components["schemas"]["Evento"][];
            contiene?: components["schemas"]["Breve"][];
            /** @description D724: ciò che il luogo produce o cerca al posto del suo regno */
            mercato?: components["schemas"]["RegnoMercato"][];
            /** @description D496: i PNG che ci vivono */
            abitanti?: components["schemas"]["PossedimentoAbitanti"][];
        };
        PossedimentoAbitanti: {
            id: number;
            nome: string;
            ruolo: string;
        };
        PossedimentoMisure: {
            misura_id: number;
            nome: string;
            valore: number;
        };
        PossedimentoPg: {
            id: number;
            nome: string;
            descrizione: string;
            tipo: components["schemas"]["Breve"] | null;
            contenitore: components["schemas"]["Breve"] | null;
            amministratore: components["schemas"]["ChiPubblico"] | null;
            capitale: boolean;
            portata: number | null;
            misure: components["schemas"]["MisuraRegno"][];
            posizione: components["schemas"]["Posizione"] | null;
            portata_propria: number | null;
            titolare: components["schemas"]["EntitaNome"];
            terra_di_nessuno: boolean;
            partenza: boolean;
        };
        Possessore: {
            id: number;
            nome: string;
            tipo?: components["schemas"]["TipoPossessore"];
        };
        /** @description Chi possiede un talento: un PG o un PNG, con la rarità a cui lo possiede. */
        PossessoreTalento: {
            tipo: components["schemas"]["TipoPossessore"];
            id: number;
            nome: string;
            rarita: string | null;
            rarita_id?: number | null;
            rarita_nome: string;
        };
        PresentePg: {
            id: number;
            nome: string;
            /** @description il presente del PG, in secondi dell'orologio, e la sua data */
            ora: number;
            calendario: string;
            /** @description quanto è avanti alla frontiera (null senza frontiera) */
            scarto: number | null;
            /** @description il Master lo conta per la frontiera (D470); `conta` = conta davvero (un evento può escluderlo, D474) */
            in_conta: boolean;
            conta: boolean;
            /** @description porta «Fermo nel tempo» (D471) */
            fermo: boolean;
            escluso_da: components["schemas"]["PresentePgEsclusoDa"] | null;
            gruppo: components["schemas"]["Breve"] | null;
        };
        PresentePgEsclusoDa: {
            id: number;
            testo: string;
        };
        PresentiEventiPartecipantiEsito: {
            innesco_id: number;
            pg_ids: number[];
        };
        PresetDef: {
            id: number;
            nome: string;
            alias: string[];
            descrizione: string | null;
            archiviata: boolean;
            stato: string;
            aspetto_id: number | null;
            aspetto: string | null;
            eredita_id: number | null;
            eredita: string | null;
            base: boolean;
            dati: {
                [key: string]: unknown;
            };
            fonti: {
                [key: string]: string;
            };
            pezzi: components["schemas"]["PezzoPreset"][];
            ambiti: components["schemas"]["AmbitoPreset"][];
            /** @description quanti PNG ne sono nati */
            nati: number;
        };
        PreviewResponse: {
            totals: {
                [key: string]: number;
            };
            derived: components["schemas"]["Derived"][];
        };
        /** @description Profilo descrittivo (solo testo, nessun effetto sulle regole). */
        Profile: {
            eta: string;
            sesso: string;
            patria: string;
            alleanze: string;
            capelli: string;
            occhi: string;
            abbigliamento: string;
            segni: string;
            statura: string;
        };
        ProgettoBreve: {
            id: number;
            nome: string;
            rielabora: boolean;
        };
        ProgettoDef: {
            id: number;
            nome: string;
            descrizione: string;
            /** @description l'oggetto di base; vuoto = rielabora una copia */
            oggetto_id: number | null;
            oggetto_nome: string | null;
            /** @description D716: se rielabora, quali oggetti; vuota = qualunque */
            categoria_id: number | null;
            categoria_nome: string | null;
            livello_richiesto: number | null;
            quanti: number;
            deriva_da_id: number | null;
            deriva_da_nome: string | null;
            /** @description D671: di quanti passi si sposta dalla ricetta originale; vuota = non è una versione */
            versione: {
                [key: string]: number;
            };
            /** @description la ricetta originale di cui è una versione */
            origine_id: number | null;
            origine_nome: string | null;
            pezzi: components["schemas"]["VoceBreve"][];
            requisiti: components["schemas"]["RequisitoProgetto"][];
            materiali: components["schemas"]["MaterialeLavoro"][];
            /** @description la qualità di ciò che esce dalla ricetta; vuota = quella di base */
            qualita_id: number | null;
            qualita_nome: string | null;
            /** @description l'opera che esce dalla ricetta; vuota = nasce la prima volta */
            opera_id: number | null;
            /** @description quelle nate da questo progetto */
            opere: components["schemas"]["VoceBreve"][];
            /** @description l'abilità del primo pezzo: su questa si guarda il grado richiesto */
            mestiere_id: number | null;
            mestiere_nome: string | null;
            grado_richiesto: number | null;
            grado_suggerito: number | null;
            classe_id: number | null;
            classe_nome: string | null;
            usato: boolean;
            archiviato: boolean;
        };
        ProgettoNoto: {
            id: number;
            nome: string;
            oggetto_id: number | null;
            categoria_id: number | null;
            livello_richiesto: number | null;
            quanti: number;
            pezzi: components["schemas"]["VoceBreve"][];
            requisiti: components["schemas"]["RequisitoProgetto"][];
            materiali: components["schemas"]["MaterialeLavoro"][];
        };
        ProgettoSaputo: {
            conoscenza_id: number;
            id: number;
            nome: string;
            descrizione: string;
            /** @description chi gliel'ha insegnato */
            da: string | null;
            dal_lavoro_id: number | null;
            /** @enum {string} */
            come: "preset" | "ricetta";
            base: string | null;
            base_id: number | null;
            rielabora: boolean;
            /** @description D716: se rielabora, quali oggetti; vuota = qualunque */
            categoria_id: number | null;
            categoria: string | null;
            /** @description D716: se rielabora, le sue copie su cui si può usare */
            copie: number[];
            /** @description D716: non ci entra niente: si trova, dove c'è */
            raccoglie: boolean;
            /** @description D718: disfa l'oggetto */
            smonta: boolean;
            /** @description D671: che cosa cambia dalla ricetta originale; vuota = non è una versione */
            versione: string | null;
            stima: components["schemas"]["StimaLavoro"];
            quanti: number;
            pezzi: string[];
            /** @description quelli della base e di ogni pezzo, insieme */
            materiali: components["schemas"]["MaterialeDaAvere"][];
            /** @description perché non lo può ancora usare; vuoto = può */
            manca: string | null;
            /** @description perché con la ricetta deve lavorare a mano; vuoto = può usarla */
            senza_bottone: string | null;
            /** @description quanto dura con la ricetta, notti comprese; vuoto = non ha la ricetta */
            secondi: number | null;
        };
        /** @description Una promessa di un'opera e com'è riuscita (D648, D665). */
        PromessaOpera: {
            id: number;
            promessa: string;
            /** @description la qualità, con il difetto già tolto (D647) */
            qualita: components["schemas"]["Breve"];
            qualita_senza_difetto: components["schemas"]["Breve"];
            potenza: number | null;
            /** @description la passiva che la indebolisce */
            difetto: components["schemas"]["Breve"] | null;
        };
        PromessaStimata: {
            pezzo_id: number;
            nome: string;
            /** @description non si sa ancora con quale abilità o statistica si fa: non è contata */
            manca: boolean;
            /** @description a qualità di base; vuota se la promessa non ne ha una */
            forza: number | null;
            /** @description tutta quella che chi lavora sa dare */
            massima: number | null;
            /** @description quella che ne esce a qualità di base, con la maestria di chi lavora (D712) */
            rende: number | null;
            /** @description la forza oltre cui chi lavora non vuole andare; vuoto = nessun freno */
            tetto: number | null;
            /** @description la sua forza viene da chi lavora */
            si_abbassa: boolean;
            difficolta: number | null;
            /** @description quante volte su cento la porta alla qualità di base senza perderla */
            riesce: number | null;
        };
        PropostaLavoro: {
            pezzi: components["schemas"]["PezzoProposto"][];
            /** @description D716: quanto si è raccolto; vuoto se il lavoro fa un oggetto */
            trovati: number | null;
            somma: number;
            rarita_id: number | null;
            costo: number | null;
            /** @description D705: che cosa portano i materiali dei pezzi riusciti; solo quelli che portano qualcosa */
            materiali: components["schemas"]["MaterialePortato"][];
            influssi: components["schemas"]["InflussoProposto"][];
        };
        PropostaViaggio: {
            da: components["schemas"]["Breve"];
            a: components["schemas"]["Breve"];
            mezzo: components["schemas"]["Breve"];
            /** @description vuote se la distanza non è scritta; `diretta` falso = vale la riga del verso opposto */
            ore: number | null;
            secondi: number | null;
            diretta: boolean | null;
        };
        Prova: {
            nome: string;
            prova: string;
            atteso: string;
            esito: string;
            ok: boolean;
            dettagli: string[];
            note: string[];
        };
        ProvaPassaggio: {
            difficolta: number;
            da: number;
            a: number;
            /** @description quante volte su cento il passaggio riesce, da riposati */
            riesce: number;
            fatica: number;
            secondi: number;
            /** @description il prossimo passaggio va oltre ciò che si regge oggi */
            stanco: boolean;
            malus: number;
            riesce_insistendo: number;
        };
        /** @description La forza che una voce del guadagno dà adesso per un'abilità passiva, e quanto manca al prossimo punto (D634). */
        PuntoGuadagno: {
            abilita: string;
            /** @description lo status che l'effetto applica; vuoto = l'effetto fa altro */
            status: string | null;
            voce: components["schemas"]["Breve"];
            /** @description quanto vale la voce adesso */
            valore: number;
            ogni: number;
            /** @description la forza che la formula dà adesso; lo status addosso la prende al prossimo scambio (D633) */
            forza: number;
            /** @description a quanto deve arrivare la voce per il punto dopo; vuoto = è al tetto */
            prossimo: number | null;
        };
        /** @enum {string} */
        Pvp: "Bianco" | "Grigio" | "Rosso";
        QuadroPresenti: {
            orologio: components["schemas"]["QuadroPresentiOrologio"];
            frontiera: components["schemas"]["QuadroPresentiOrologio"] | null;
            scarto_massimo_s: number;
            presenti: components["schemas"]["PresentePg"][];
            gruppi: components["schemas"]["QuadroPresentiGruppi"][];
            eventi: components["schemas"]["QuadroPresentiEventi"][];
            avvisi_eventi: components["schemas"]["AvvisoEvento"][];
            contatti: components["schemas"]["Contatto"][];
        };
        QuadroPresentiEventi: {
            id: number;
            testo: string;
            inizio: number;
            durata_s: number | null;
            partecipanti: number[];
        };
        QuadroPresentiGruppi: {
            id: number;
            nome: string;
            ora: number | null;
            membri: number[];
        };
        QuadroPresentiOrologio: {
            ora: number;
            calendario: string;
        };
        /** @description Un gradino della scala delle qualità (D647, D648). */
        QualitaDef: {
            id: number;
            nome: string;
            descrizione: string;
            ordine: number;
            /** @description da quanti punti di un lavoro si raggiunge, anche sotto zero; vuoto = senza un minimo */
            punti_minimi: number | null;
            /** @description quanto conta sulla potenza di una promessa */
            moltiplicatore: number;
            archiviata: boolean;
        };
        QuotaGuadagno: {
            chiave: string;
            nome: string;
            valore: number;
        };
        /** @description D649: quanto contano i requisiti di un oggetto per chi lo porta, se non contano per intero. */
        QuotaRequisiti: {
            /** @description in percentuale; 0 = esente */
            valore: number;
            /** @description chi la cambia, da leggere: «Dono del fabbro −20» */
            perche: string[];
        };
        /** @description D716: una ricetta del PG in cui non entra niente, e i luoghi che conosce dove si trova ciò che cerca */
        RaccoltaPossibile: {
            id: number;
            nome: string;
            luoghi: components["schemas"]["Breve"][];
        };
        /** @description D409: il racconto di una sessione. «qualcuno» = chi il PG che guarda non sa che esiste. */
        RaccontoSessione: {
            numero: number;
            corrente: boolean;
            ora_inizio: number | null;
            data: components["schemas"]["DataLetta"] | null;
            fine: number | null;
            data_fine: components["schemas"]["DataLetta"] | null;
            tempo_passato_s: number | null;
            adesso: number;
            presenti: components["schemas"]["Breve"][];
            /** @description `presente` (D423): un gesto altrui visto al tavolo; nome dell'abilità secondo la visione, nessun esito */
            gesti: components["schemas"]["RaccontoSessioneGesti"][];
            scontri: components["schemas"]["RaccontoSessioneScontri"][];
            /** @description D450: `scritta_nella_sessione` = la pagina ha la data di questa sessione ma è stata scritta in un'altra */
            diario: components["schemas"]["RaccontoSessioneDiario"][];
            /** @description D450: chi è rimasto inerme e chi è stato rialzato negli scontri; `da` = chi l'ha fatto (null: non si sa) */
            cadute: components["schemas"]["RaccontoSessioneCadute"][];
            /** @description D450: gli incantesimi improvvisati; `livello` solo per chi li legge per intero */
            improvvisati: components["schemas"]["RaccontoSessioneImprovvisati"][];
            /** @description D450: i backlash avvenuti, con la fascia */
            backlash: components["schemas"]["RaccontoSessioneBacklash"][];
            ricompense: components["schemas"]["RaccontoSessioneRicompense"][];
            /** @description D419: i cambi di regola della sessione; c'è solo per il Master */
            regole?: components["schemas"]["RaccontoSessioneRegole"][];
        };
        RaccontoSessioneBacklash: {
            id: number;
            ora_gioco: number | null;
            data: components["schemas"]["DataLetta"] | null;
            chi: string;
            abilita: string;
            scontro_id: number | null;
            fascia: string | null;
            fascia_nome: string;
            gravita?: number | null;
            tiro?: number | null;
        };
        RaccontoSessioneCadute: {
            scontro_id: number;
            scontro: string;
            round: number | null;
            /** @enum {string} */
            evento: "a_terra" | "rialzato";
            chi: string;
            da: string | null;
        };
        RaccontoSessioneDiario: {
            id: number;
            titolo: string;
            pg: string | null;
            ora_gioco: number | null;
            data: components["schemas"]["DataLetta"] | null;
            visibilita: string;
            scritta_nella_sessione?: number;
        };
        RaccontoSessioneGesti: {
            id: number;
            ora_gioco: number | null;
            data: components["schemas"]["DataLetta"] | null;
            chi: string;
            abilita: string;
            bersagli: string[];
            esito: string;
            presente?: boolean;
        };
        RaccontoSessioneImprovvisati: {
            id: number;
            ora_gioco: number | null;
            data: components["schemas"]["DataLetta"] | null;
            chi: string;
            abilita: string;
            scontro_id: number | null;
            livello?: number;
        };
        RaccontoSessioneRegole: {
            id: number;
            chiave: string;
            nome: string;
            prima: number | null;
            dopo: number;
            utente: string | null;
            at: string;
            ora_gioco: number;
            utente_id: number;
            sessione: number;
        };
        RaccontoSessioneRicompense: {
            id: number;
            pg_id: number;
            pg: string;
            exp_pct: number | null;
            oggetto_id: number | null;
            oggetto: string | null;
            quantita: number | null;
            scontro_id: number | null;
            scontro: string | null;
            incontro_id: number | null;
            ora_gioco: number | null;
            partecipazione_id: number | null;
        };
        RaccontoSessioneScontri: {
            id: number;
            nome: string;
            /** @enum {string} */
            esito: "vittoria" | "sconfitta" | "chiuso" | "in corso" | "in attesa";
            round: number | null;
            ora_inizio: number | null;
            data_inizio: components["schemas"]["DataLetta"] | null;
            ora_fine: number | null;
            data_fine: components["schemas"]["DataLetta"] | null;
            durata_s: number | null;
            alleati: components["schemas"]["RaccontoSessioneScontriAlleati"][];
            sconfitti: string[];
            fuggiti: string[];
            in_piedi: string[];
        };
        RaccontoSessioneScontriAlleati: {
            nome: string;
            a_terra: boolean;
            uscito: boolean;
        };
        Ramo: {
            id: number;
            nome: string;
            descrizione: string;
        };
        Rango: {
            id: number;
            nome: string;
            ordine: number;
            max_membri: number | null;
            capo: boolean;
            seggio: components["schemas"]["Breve"] | null;
            membri: number;
            /** @description D508: il rango guida l'organizzazione (possono essere più d'uno, separato dal capo) */
            guida?: boolean;
        };
        /** @description Un livello della scala chiusa delle rarità (passo 9, D18): chiave stabile, nome mostrato, posizione. */
        RaritaDef: {
            chiave: string;
            nome: string;
            grado: number;
        };
        /** @description `chiave` = la chiave stabile della scala chiusa (passo 9); `name` e `key` sono quelli di prima. */
        RarityDef: {
            name: string;
            key: string;
            chiave?: string;
            grade: number;
            weapon_base: [
                number,
                number | null
            ];
        };
        /** @description D554: un cambio della razza, con i nomi di allora (vuoti = senza razza). */
        RazzaCambio: {
            prima_id: number | null;
            prima: string;
            dopo_id: number | null;
            dopo: string;
            at: string | null;
            sessione: number | null;
            ora_gioco: number | null;
        };
        RazzaDef: {
            id: number;
            nome: string;
            descrizione: string;
            alias: string[];
            stato: string;
            abbozzo: boolean;
            archiviata: boolean;
            /** @description D538: la razza con cui nasce ogni personaggio (al più una) */
            di_partenza: boolean;
            statistiche: components["schemas"]["StatisticaFonte"][];
            concessioni: components["schemas"]["Concessione"][];
            possessori: components["schemas"]["Possessore"][];
        };
        /** @description La razza del catalogo di un personaggio (`Character.razza`). */
        RazzaPosseduta: {
            id: number;
            nome: string;
            descrizione: string;
            archiviata: boolean;
            statistiche?: components["schemas"]["StatisticaFonte"][];
            concessioni: components["schemas"]["Concessione"][];
        };
        RazzaScelta: {
            id: number;
            nome: string;
            alias: string[];
        };
        RecuperoBlocco: {
            routine_id: number;
            nome: string;
            inizio: number;
            fine: number;
            /** @description i giri interi del ciclo dei passi */
            giri: number;
            /** @description i secondi vissuti dai passi; il resto del blocco è routine senza passi o, dopo uno stop, riposo */
            vissuto: number;
            usi: components["schemas"]["RecuperoUso"][];
            /** @description la condizione di stop che ha fermato la routine */
            fermata: string | null;
            avvisi: string[];
        };
        RecuperoEsito: {
            pg_id: number;
            da: number;
            /** @description dove è arrivato il presente del PG */
            a: number;
            /** @description se è caduto durante una routine: il salto si è fermato lì (D703) */
            caduta: string | null;
            /** @description se uno scontro è passato al tavolo: il salto si è fermato lì (D706) */
            scontro: components["schemas"]["RecuperoScontro"] | null;
            routine: components["schemas"]["RecuperoBlocco"][];
            riposo_s: number;
            /** @description gli status tolti dal riposo (non i nascosti) */
            tolti: string[];
            avvisi: string[];
            /** @description la richiesta di progresso per il Master, se le routine hanno usato abilità */
            richiesta_progresso_id: number | null;
        };
        RecuperoMeta: {
            nome: string;
            ora: number;
            calendario: string;
        };
        /** @description D541: dove è il PG e fin dove può chiedere di saltare. */
        RecuperoMete: {
            presente: components["schemas"]["QuadroPresentiOrologio"];
            mete: components["schemas"]["RecuperoMeta"][];
            /** @description la richiesta di recupero ancora aperta */
            in_attesa: number | null;
        };
        /** @description D541: il giocatore apre una richiesta (`richiesta_id`); il Master salta subito (`esito`). */
        RecuperoRisposta: {
            richiesta_id: number | null;
            esito: components["schemas"]["RecuperoEsito"] | null;
        };
        /** @description D706: lo scontro di una routine che è passato al tavolo */
        RecuperoScontro: {
            id: number;
            nome: string;
            /** @description aperto adesso; no = aspetta che finisca quello al tavolo */
            attivo: boolean;
        };
        RecuperoUso: {
            istanza_id: number;
            volte: number;
        };
        Registro: {
            scambi: components["schemas"]["ScambioRegistro"][];
            /** @description i movimenti fuori da uno scambio: dati a mano, bottino, consumo */
            movimenti: components["schemas"]["MovimentoRegistro"][];
        };
        RegniPossedimentiModificaEsito: {
            id: number;
            nome: string;
            descrizione: string;
            tipo: components["schemas"]["Breve"];
            contenitore: components["schemas"]["Breve"] | null;
            titolare: components["schemas"]["EntitaRegno"] | null;
            terra_di_nessuno: boolean;
            amministratore: components["schemas"]["EntitaRegno"] | null;
            capitale: boolean;
            partenza: boolean;
            portata: number | null;
            portata_propria: number | null;
            misure: components["schemas"]["PossedimentoMisure"][];
            posizione: components["schemas"]["Posizione"] | null;
            /** @description solo nel dettaglio */
            posizioni?: components["schemas"]["Posizione"][];
            storia?: components["schemas"]["Evento"][];
            contiene?: components["schemas"]["Breve"][];
            /** @description D724: ciò che il luogo produce o cerca al posto del suo regno */
            mercato?: components["schemas"]["RegnoMercato"][];
            /** @description D496: i PNG che ci vivono */
            abitanti?: components["schemas"]["PossedimentoAbitanti"][];
            note?: string[];
        };
        RegniSeggiEsito: {
            id: number;
            nome: string;
            regno_id: number;
            organizzazione: string;
        };
        RegniSeggiInsediaNuovoEsito: {
            seggio: components["schemas"]["Seggio"];
            note: string[];
        };
        RegniSeggiModificaEsito: {
            seggio: components["schemas"]["Seggio"];
            note: string[];
        };
        RegniSeggiToltoEsito: {
            note: string[];
        };
        Regno: {
            stile: string;
            atmosfera: string;
            adatto_a: string;
            colore: string;
            icona: string;
            id: number;
            nome: string;
            descrizione: string;
            opportunita: string;
            chiave: string | null;
            archiviato: boolean;
            alias: string[];
            /** @description D489: l'accesso alla creazione e il motivo di un regno chiuso */
            accesso: components["schemas"]["AccessoRegno"];
            motivo: string;
            forma_governo: components["schemas"]["Breve"] | null;
            culto: components["schemas"]["Breve"] | null;
            culti: components["schemas"]["RegnoCulti"][];
            /** @description D311, D323: la moneta (o quella di conto se non definita), il baratto */
            moneta: components["schemas"]["Breve"] | null;
            baratto: boolean;
            moneta_definita: boolean;
            capitale: components["schemas"]["Breve"] | null;
            popoli: components["schemas"]["RegnoPopoli"][];
            mercato: components["schemas"]["RegnoMercato"][];
            cambi: components["schemas"]["RegnoCambi"][];
            relazioni: components["schemas"]["Relazione"][];
            seggi: components["schemas"]["Seggio"][];
        };
        /**
         * @description Un regno come lo mostra la scheda (D291, D298): per id, con il nome di adesso. D489: un regno nascosto che il PG
         *     non conosce arriva come `{id: null, nome: "????", nascosto: true}`.
         */
        RegnoBreve: {
            id: number | null;
            nome: string;
            archiviato: boolean;
            nascosto?: boolean;
        };
        RegnoCambi: {
            id: number;
            moneta_id: number;
            moneta: string;
            in_moneta_id: number;
            in_moneta: string;
            tasso: number;
        };
        RegnoCulti: {
            dio_id: number;
            nome: string;
            quota: number;
        };
        RegnoDettaglio: {
            stile: string;
            atmosfera: string;
            adatto_a: string;
            colore: string;
            icona: string;
            id: number;
            nome: string;
            descrizione: string;
            opportunita: string;
            chiave: string | null;
            archiviato: boolean;
            alias: string[];
            /** @description D489: l'accesso alla creazione e il motivo di un regno chiuso */
            accesso: components["schemas"]["AccessoRegno"];
            motivo: string;
            forma_governo: components["schemas"]["Breve"] | null;
            culto: components["schemas"]["Breve"] | null;
            culti: components["schemas"]["RegnoCulti"][];
            /** @description D311, D323: la moneta (o quella di conto se non definita), il baratto */
            moneta: components["schemas"]["Breve"] | null;
            baratto: boolean;
            moneta_definita: boolean;
            capitale: components["schemas"]["Breve"] | null;
            popoli: components["schemas"]["RegnoPopoli"][];
            mercato: components["schemas"]["RegnoMercato"][];
            cambi: components["schemas"]["RegnoCambi"][];
            relazioni: components["schemas"]["Relazione"][];
            seggi: components["schemas"]["Seggio"][];
            possedimenti: components["schemas"]["Possedimento"][];
            dominio: components["schemas"]["Dominio"];
            vassallaggi: components["schemas"]["Vassallaggio"][];
            inneschi: components["schemas"]["Innesco"][];
            storia: components["schemas"]["Evento"][];
        };
        RegnoMercato: {
            id: number;
            /** @enum {string} */
            verso: "produce" | "cerca";
            oggetto_id: number | null;
            categoria_id: number | null;
            nome: string;
            nota: string;
        };
        /**
         * @description Un regno della creazione (`GET /api/regni/partenza`, D291, D489), con le opportunità, l'accesso e la carta. Al
         *     giocatore un regno nascosto arriva come un posto «????»: `id` e `nome` null, testi e carta vuoti.
         */
        RegnoPartenza: {
            stile: string;
            atmosfera: string;
            adatto_a: string;
            colore: string;
            icona: string;
            id: number | null;
            nome: string | null;
            descrizione: string;
            opportunita: string;
            /** @enum {string} */
            accesso: "aperto" | "consigliato" | "chiuso" | "nascosto";
            motivo: string;
        };
        RegnoPopoli: {
            razza_id: number;
            nome: string;
            quota: number;
        };
        /**
         * @description Ciò che un giocatore sa di un regno (D308): identità, governo, culti, moneta, popoli, chi siede, relazioni
         *     pubbliche. D489: un regno nascosto che il PG non conosce è un posto «????» in fondo all'elenco (`id` null,
         *     `nascosto`, tutto vuoto); dove un altro regno lo nomina, `{id: null, nome: "????", nascosto: true}`.
         */
        RegnoPubblico: {
            id: number | null;
            nome: string;
            nascosto?: boolean;
            descrizione: string;
            opportunita: string;
            forma_governo: components["schemas"]["Breve"] | null;
            culto: components["schemas"]["Breve"] | null;
            culti: components["schemas"]["RegnoPubblicoCulti"][];
            /** @description D311, D323: la moneta, il baratto o (non definita) la moneta di conto della campagna */
            moneta: components["schemas"]["Breve"] | null;
            baratto: boolean;
            moneta_definita: boolean;
            popoli: components["schemas"]["RegnoPubblicoPopoli"][];
            seggi: components["schemas"]["RegnoPubblicoSeggi"][];
            relazioni: components["schemas"]["RelazionePubblica"][];
        };
        RegnoPubblicoCulti: {
            nome: string;
            quota: number;
            dio_id: number;
        };
        RegnoPubblicoPopoli: {
            nome: string;
            quota: number;
            razza_id: number;
        };
        RegnoPubblicoSeggi: {
            id: number;
            nome: string;
            occupante: components["schemas"]["ChiPubblico"] | null;
        };
        /**
         * @description Un numero delle regole che il Master può cambiare (app/regole.py). `si_no`: vale 1 (sì) o 0 (no). `scala`: i
         *     nomi dei gradi di una regola a scala (il valore è l'indice), altrimenti null.
         */
        Regola: {
            chiave: string;
            nome: string;
            descrizione: string;
            valore: number;
            seed: number;
            min: number;
            max: number;
            si_no: boolean;
            scala: string[] | null;
            /** @description D506: le regole della scheda «Bilanciamento» (rarità delle creature, combattimento, EXP). */
            gruppo?: "bilanciamento" | null;
        };
        /** @description D419: un cambio di regola (chi, quando, prima → dopo, in quale sessione). */
        RegolaCambio: {
            id: number;
            chiave: string;
            nome: string;
            prima: number | null;
            dopo: number;
            utente_id: number | null;
            utente: string | null;
            at: string;
            sessione: number | null;
            ora_gioco: number;
        };
        RegoleEsito: {
            regole: components["schemas"]["Regola"][];
        };
        RegoleScrittoEsito: {
            regola: components["schemas"]["Regola"];
        };
        RegoleStoriaEsito: {
            cambi: components["schemas"]["RegolaCambio"][];
        };
        Relazione: {
            id: number;
            regno: components["schemas"]["RelazioneRegno"] | null;
            altro: components["schemas"]["RelazioneAltro"] | null;
            tipo: components["schemas"]["Breve"] | null;
            dall_ora: number;
            all_ora: number | null;
            in_corso: boolean;
            pubblica: boolean;
            vista: boolean;
            nota: string;
        };
        RelazioneAltro: {
            id: number;
            nome: string;
            archiviato: boolean;
        };
        RelazionePubblica: {
            id: number;
            regno: components["schemas"]["RegnoBreve"] | null;
            altro: components["schemas"]["RegnoBreve"] | null;
            tipo: components["schemas"]["Breve"] | null;
            dall_ora: number;
            all_ora: number | null;
            in_corso: boolean;
        };
        RelazioneRegno: {
            id: number;
            nome: string;
            archiviato: boolean;
        };
        /** @description ---------------- la reputazione come ricompensa di una missione (D335) ---------------- */
        RepMissione: {
            verso: ("committente" | "regno" | "gruppo" | "") | components["schemas"]["TipoBersaglio"];
            bersaglio?: components["schemas"]["RepMissioneBersaglio"] | null;
            valore: number;
            id: number;
        };
        RepMissioneBersaglio: {
            id: number | null;
            nome?: string;
            tipo: string;
        };
        Report: {
            id: number;
            da: components["schemas"]["EntitaM"];
            a: components["schemas"]["EntitaM"];
            obiettivi: components["schemas"]["ObiettivoRiferito"][];
            nota: string;
            creato_at: string;
            ora: number;
            calendario: components["schemas"]["FinaleCalendario"] | null;
        };
        ReputazionePgNuovoEsito: {
            riga: components["schemas"]["RigaReputazione"];
            reputazione: components["schemas"]["RigaReputazione"][];
        };
        ReputazionePgToltoEsito: {
            reputazione: components["schemas"]["RigaReputazione"][];
        };
        Requisito: {
            id: number;
            genere: components["schemas"]["GenereRequisito"];
            livello: number | null;
            voce: components["schemas"]["RequisitoVoce"] | null;
            testo: string;
        };
        RequisitoMancante: {
            statistica_id: number | null;
            codice: string;
            /** @description ciò che serve a questo portatore: il requisito dell'oggetto per la sua quota */
            richiesto: number;
            attuale: number;
        };
        RequisitoOggetto: {
            statistica_id: number;
            codice: string;
            valore: number;
        };
        RequisitoProgetto: {
            statistica_id: number;
            nome: string;
            valore: number;
        };
        RequisitoVoce: {
            id: number;
            nome: string | null;
        };
        Resoconto: {
            /** @description `obiettivi` = quanti; gli altri elenchi sono id */
            finale_id: number;
            finale: string;
            fallimento: boolean;
            obiettivi: number;
            obiettivi_fatti: number[];
            segreti: components["schemas"]["ResocontoSegreti"];
            segreti_rivelati: components["schemas"]["ResocontoSegreti"];
            finali_scaduti: number[];
            secondi_impiegati: number;
            incassano: components["schemas"]["ResocontoIncassano"][];
            capogruppo: components["schemas"]["RicompensaVoce"] | null;
            consegne?: components["schemas"]["Consegna"][];
            reputazione?: components["schemas"]["CambioReputazione"][];
            /** @description D509: l'EXP data a ogni PG che incassa */
            exp?: components["schemas"]["ExpData"][];
            /** @description D509: che cosa è successo agli obiettivi rimasti aperti */
            obiettivi_aperti?: components["schemas"]["ResocontoObiettiviAperti"][];
            chiusa_da?: components["schemas"]["EntitaNome"];
        };
        ResocontoIncassano: {
            tipo: string;
            id: number | null;
            nome: string;
        };
        ResocontoObiettiviAperti: {
            id: number;
            testo: string;
            esito: components["schemas"]["EsitoAperto"];
            missione_id?: number;
        };
        ResocontoSegreti: {
            obiettivi: number[];
            finali: number[];
        };
        /** @enum {string} */
        ResourceLook: "barra" | "tacche";
        Resources: {
            [key: string]: number;
        };
        /** @description Esito del «Riposo del gruppo» (D56): come «Il tempo passa», più gli status che il riposo ha tolto a ognuno. */
        RestEsito: {
            rested: components["schemas"]["RestEsitoRested"][];
            secondi: number;
            /** @description D719: perché il riposo è stato interrotto */
            fermata: components["schemas"]["TempoFermato"] | null;
            contesto: components["schemas"]["Breve"];
            personaggi: components["schemas"]["RestEsitoPersonaggi"][];
        };
        RestEsitoPersonaggi: {
            /** @description il tipo di portatore (D15, D29: PG, PNG ed esemplari di creature) */
            tipo?: components["schemas"]["TipoPortatore"];
            id: number;
            name: string;
            recuperato: {
                [key: string]: number;
            };
            resources: components["schemas"]["Resources"];
            maxes: {
                [key: string]: number;
            };
            scaduti: string[];
            pronte?: string[];
            scatti?: components["schemas"]["RestEsitoPersonaggiScatti"][];
            a_terra?: boolean;
            registro?: string[];
            tolti: string[];
        };
        RestEsitoPersonaggiScatti: {
            nome: string;
            scatti: number;
            hp: number;
            nascosto: boolean;
        };
        RestEsitoRested: {
            id: number;
            name: string;
            tipo: string;
        };
        /** @description L'esito di una rettifica del Master (D225): il valore di prima e di adesso; con un PG, la sua scheda. */
        Rettificato: {
            risorsa: components["schemas"]["RettificatoRisorsa"];
            prima: number;
            dopo: number;
            character?: components["schemas"]["Character"];
        };
        RettificatoRisorsa: {
            id: number;
            codice: string;
            nome: string;
        };
        /** @description D610: il valore di ciò che un portatore ha. Vuoto = non definito, mai zero (D6). */
        Ricchezza: {
            totale: number | null;
            /** @description delle sole monete */
            valute: number | null;
            /** @description quante copie non hanno un valore, e non contano */
            senza_valore: number;
            valute_senza_valore: number;
            /** @description la moneta di conto */
            moneta: components["schemas"]["Breve"] | null;
        };
        Richiesta: {
            key: string;
            /** @enum {string} */
            tipo: "d100" | "valore";
            label: string;
            min: number;
            max: number;
            soglia: number | null;
        };
        RichiestaRamo: {
            ticket_id: number | null;
            titolo: string;
            testo: string;
            contenuto: components["schemas"]["BozzaRamo"];
        };
        RichiesteCatalogoTipiEsito: {
            tipi: components["schemas"]["TipoProponibile"][];
        };
        Ricompensa: {
            id: number;
            testo: string;
            voce: components["schemas"]["RicompensaVoce"] | null;
            rarita: string | null;
            rarita_id?: number | null;
            rarita_nome: string;
            quantita: number | null;
            per_ciascuno: boolean;
            /** @description D272: per uno status; vuota = la durata suggerita dal catalogo */
            durata_s: number | null;
            /** @description D342: la voce si toglie a chi incassa invece di darla (uno status e i suoi derivati: una maledizione) */
            toglie?: boolean;
        };
        RicompensaVoce: {
            id: number;
            nome: string;
            tipo: string;
        };
        /** @description Ciò che si è visto, com'era: non si aggiorna da solo (D587, D588). */
        Ricordo: {
            id: number;
            /** @description di che cosa è; null se non c'è più (il ricordo resta) o se lo si sa da altri: si ha il nome che è stato detto, non di chi si parlava */
            su: components["schemas"]["RicordoSu"] | null;
            /** @description il nome sotto cui la si conosceva allora («????» compreso) */
            nome: string;
            /** @description il campo della visione; vuoto = chi è, o il dato in sé */
            campo: string;
            campo_nome: string;
            /** @description ciò che si è visto, a quel grado */
            testo: string;
            /** @description quando era vero, in secondi dell'orologio di gioco */
            ora: number;
            /** @description l'ultima ora a cui l'ha rivista uguale */
            vista_fino: number;
            /** @description quando l'ha saputo da altri; `ora` è allora il giorno che dichiara chi racconta */
            saputo: number | null;
            /** @enum {string} */
            fonte: "scontro" | "gesto" | "master" | "altri" | "archivio" | "status";
            come: string;
            scontro: string | null;
            /** @description chi gliel'ha detto, con il nome che conosce */
            da: string | null;
            /** @description l'organizzazione nel cui archivio l'ha letto (D593) */
            archivio: string | null;
            /** @description falso per le missioni, che si condividono (D267) */
            si_racconta: boolean;
            /** @description solo per il Master: da quale ricordo viene, e quello da quale */
            catena?: components["schemas"]["RicordoCatena"][];
        };
        /** @description Il ricordo da cui viene un racconto (D591), dal più vicino. */
        RicordoCatena: {
            id: number;
            chi: string;
            nome: string;
            testo: string;
            ora: number;
            come: string;
        };
        RicordoSu: {
            /** @enum {string} */
            tipo: "pg" | "npc" | "creatura" | "luogo" | "legame" | "segreto" | "missione" | "obiettivo" | "finale" | "relazione" | "innesco" | "seggio" | "vassallaggio" | "evento_regno" | "evento_reputazione" | "posizione" | "regno" | "parte" | "terreno";
            id: number;
        };
        RicostruzioneMercato: {
            /** @description quante pressioni restano scritte */
            righe: number;
            mondo: components["schemas"]["Mondo"];
        };
        /** @description D505: il link di rientro appena creato. Il segreto e il percorso arrivano una sola volta. */
        RientroCreato: {
            user: components["schemas"]["AdminUser"];
            rientro: components["schemas"]["AdminUserRientro"];
            segreto: string;
            percorso: string;
        };
        RientroInfo: {
            username: string;
            display_name: string;
            scade_at: string;
        };
        RigaConoscenza: {
            id: number;
            pg: components["schemas"]["EntitaM"] | null;
            gruppo: components["schemas"]["EntitaM"] | null;
            missione_id: number | null;
            obiettivo_id: number | null;
            finale_id: number | null;
            conosce: boolean;
        };
        RigaDaCompletare: {
            tipo: string;
            tipo_nome: string;
            sottotipo: string | null;
            id: number;
            nome: string;
            motivo: string;
            /** @description solo un esemplare: il PG a cui è legato (la sua scheda, tab Pet) */
            pg_id: number | null;
        };
        /** @description D408: una riga dell'EXP che la chiusura dà a un PG (ricalcolata sul suo livello). */
        RigaExp: {
            pg_id: number;
            nome: string;
            livello: number;
            exp_pct: number;
            piena: number;
            pct: number;
            livello_dopo: number;
            exp_dopo: number;
            saliti: number;
            parti: string[];
            bonus_exp: number;
        };
        RigaMateriale: {
            /** @enum {string} */
            cosa: "danno" | "durabilita" | "requisito" | "statistica" | "valore" | "valore_percento" | "effetto";
            statistica_id: number | null;
            /** @description D724: quale effetto arriva a chi usa l'oggetto */
            abilita_id: number | null;
            /** @description la statistica o l'abilità; vuoto se non ne ha una */
            nome: string;
            /** @description con il segno; di un effetto, il grado */
            valore: number;
            /** @description D724: solo se nello stesso pezzo c'è anche questo */
            con_materiale_id: number | null;
            con_nome: string | null;
            /** @description D724: solo se chi fa il pezzo ha almeno questo grado nella sua abilità */
            abilita_minimo: number | null;
            testo: string;
        };
        RigaMaterialeOpzione: {
            v: string;
            nome: string;
            con_statistica: boolean;
            /** @description D724: vuole un'abilità e il suo grado */
            con_abilita: boolean;
        };
        /**
         * @description Una riga del prezzo (D605): a quale passo appartiene, di quale oggetto parla (vuoto = di tutto lo scambio),
         *     che cosa dice e il totale dopo di lei, se lo dice.
         */
        RigaPrezzo: {
            passo: components["schemas"]["PassoPrezzo"];
            passo_nome: string;
            oggetto_id: number | null;
            testo: string;
            effetto: string;
            totale: number | null;
        };
        RigaReputazione: {
            /** @description l'id della riga (stringa, come la scheda di sempre) */
            id: string;
            bersaglio: components["schemas"]["BersaglioNome"];
            valore: number;
            portata: number;
            fascia: string;
            prossima_fascia: components["schemas"]["Fascia"] | null;
            scope: string;
            target: string;
            value: number;
            range: number;
            label: string;
        };
        /** @description una riga del riepilogo per entità; `entita` null = le voci di nessuno (il mondo) */
        RigaRiepilogo: {
            entita: components["schemas"]["EntitaVoce"] | null;
            generi: {
                [key: string]: components["schemas"]["ContoGenere"];
            };
            misure: components["schemas"]["MisuraCalendario"][];
        };
        /** @description Una riga del Simulatore: la stima di un'abilità; `nota` = perché non ha numeri. */
        RigaSimulatore: {
            id: string;
            abilita: string;
            tipo: string;
            testo: boolean;
            costo?: string;
            costo_valore?: number;
            nota?: string;
            /** @enum {string} */
            tipo_valore?: "danno" | "cura" | "scudo";
            min?: number;
            max?: number;
            medio?: number;
            colpire?: number | null;
            critico?: number | null;
            lanci?: number | null;
            per_costo?: number | null;
            passi?: string[];
            bersagli?: components["schemas"]["StimaBersaglio"][];
        };
        RigenerazioneDef: {
            contesto_id: number;
            ogni_secondi: number;
            mostra: boolean;
            chiave: string | null;
            etichetta: string;
            unita: string;
            formula: components["schemas"]["FormulaDef"];
        };
        RigheMateriale: {
            oggetto_id: number;
            righe: components["schemas"]["RigaMateriale"][];
            /** @description D724: gli effetti venuti dai materiali di quest'opera, per chi la usa */
            passa: components["schemas"]["EffettoPassato"][];
        };
        RisorsaDef: {
            id: number;
            nome: string;
            alias: string[];
            archiviata: boolean;
            codice: string;
            descrizione: string;
            colore: string;
            aspetto: components["schemas"]["Aspetto"];
            di_sistema: boolean;
            segue_statistica: boolean;
            max: components["schemas"]["FormulaDef"];
            rigenerazioni: components["schemas"]["RigenerazioneDef"][];
            /** @description quante schede ne hanno la riga */
            righe: number;
        };
        /** @enum {string} */
        RispostaCompagno: "invitato" | "accettato" | "rifiutato";
        RispostaFamigli: {
            controllo: number;
            in_campo?: number;
            legati: number;
            affidati?: number;
            esemplari: components["schemas"]["Esemplare"][];
            id?: number;
            esito?: components["schemas"]["RispostaFamigliEsito"];
        };
        RispostaFamigliEsito: {
            livello: number;
            exp_pct: number;
            saliti: number;
        };
        RitoccoOfferta: {
            tipo: string;
            valore: number;
            motivo: string;
        };
        /** @description L'ultima correzione del Master alla pressione di un mercato. */
        RitoccoPressione: {
            motivo: string;
            valore: number;
            ora_gioco: number | null;
            at: string | null;
        };
        Ritratto: {
            descrizione: string;
            immagini: components["schemas"]["Immagine"][];
        };
        /** @enum {string} */
        Role: "master" | "player";
        /** @description Tiro d100 generato dal server: decine 0–9 (00–90), unità 0–9, naturale 1–100 (00 + 0 = 100). */
        Roll: {
            id: number;
            char_id: number | null;
            char_name: string;
            /** @enum {string} */
            by: "giocatore" | "master";
            author_id: number;
            author_name: string;
            reason: string;
            tens: number;
            units: number;
            natural: number;
            mods: components["schemas"]["RollMod"][];
            total: number;
            /** @description null solo per i tiri del Master senza dichiarazione (e per i tiri di prima dei critici). */
            call: components["schemas"]["RollCall"] | null;
            crit: components["schemas"]["RollCrit"];
            secret: boolean;
            request_id: number | null;
            created_at: string;
            /** @description D504: l'ora del mondo del tiro (il presente del PG); null per i tiri di prima */
            ora_gioco?: number | null;
            /** @description D499: la soglia chiesta dal Master (null = tiro libero, decide il Master) */
            soglia: number | null;
            rettifiche: components["schemas"]["RollRettifica"][];
            totale_finale: number;
            soglia_finale: number | null;
            esito: components["schemas"]["RollEsito"] | null;
        };
        /** @enum {string} */
        RollCall: "sopra" | "sotto";
        RollCrit: ("critico" | "supercritico") | null;
        /** @description D499: l'esito calcolato con una soglia: riuscito se il totale è ≥ soglia (sopra) o ≤ soglia (sotto). */
        RollEsito: {
            riuscito: boolean;
            margine: number;
        };
        /**
         * @description Allegato a un tiro: modificatore intero tra −999 e 999. Un'abilità si indica con `istanza_id` (il nome lo mette
         *     il server quando mostra il tiro, con il grado del nodo); un titolo con `titolo_id`, un titolo del catalogo che
         *     il PG possiede (passo 9); un talento con `talento_id`, allo stesso modo (passo 10). Solo il Bonus Fortuna, che è
         *     un valore derivato e non un'entità, si indica con `name`. D499: un oggetto con `istanza_id` (la copia
         *     posseduta), un valore derivato della scheda con `key`.
         */
        RollMod: {
            kind: components["schemas"]["RollModKind"];
            name: string;
            mod: number;
            text: string;
            istanza_id?: number;
            grado?: number;
            titolo_id?: number;
            talento_id?: number;
            oggetto_id?: number;
            key?: string;
            abilita_id?: number;
        };
        /** @enum {string} */
        RollModKind: "Abilità" | "Titolo" | "Talento" | "Fortuna" | "Oggetto" | "Derivata" | "Skill" | "Skill attiva";
        RollRequest: {
            id: number;
            char_id: number;
            char_name: string;
            what: string;
            note: string;
            status: components["schemas"]["RollRequestStatus"];
            roll_id: number | null;
            roll_total: number | null;
            roll_natural: number | null;
            roll_crit: components["schemas"]["RollCrit"];
            soglia: number | null;
            call: components["schemas"]["RollCall"] | null;
            roll_esito: components["schemas"]["RollEsito"] | null;
            created_at: string;
        };
        RollRequestSpec: {
            key: string;
            /** @enum {string} */
            tipo: "d100" | "valore";
            label: string;
            min: number;
            max: number;
            soglia: number | null;
        };
        /** @enum {string} */
        RollRequestStatus: "aperta" | "risolta";
        /** @description D499: la rettifica del Master su un tiro: un bonus o malus e/o una soglia nuova, con il motivo. */
        RollRettifica: {
            id: number;
            mod: number;
            soglia: number | null;
            motivo: string;
            at: string;
        };
        Routine: {
            id: number;
            pg_id: number;
            nome: string;
            stato: components["schemas"]["StatoRoutine"];
            priorita: number;
            contesto: components["schemas"]["Breve"];
            passi: components["schemas"]["PassoRoutine"][];
            stop: components["schemas"]["StopRoutine"][];
            /** @description D711: si ferma quando ne sono andati giù tanti; vuoto = mai */
            pet_giu: number | null;
            /** @description D711: si ferma quando la vita di un pet scende sotto; vuoto = mai */
            pet_sotto_pct: number | null;
            compagni: components["schemas"]["CompagnoRoutine"][];
            /** @description quando si fa; null = non è in programma */
            quando: components["schemas"]["Innesco"] | null;
            /** @description l'ultima richiesta di approvazione; null = l'ha scritta il Master */
            richiesta_id: number | null;
        };
        RoutineAbilitaEsito: {
            /** @description ciò che un passo può usare, anche senza meccanica (D693) */
            abilita: components["schemas"]["AbilitaDiRoutine"][];
        };
        /** @description D711: chi il PG può portare a caccia */
        RoutineConChiEsito: {
            pet: components["schemas"]["PetPortabile"][];
            /** @description quanti pet tiene in campo insieme (D375); gli altri entrano quando uno va giù */
            in_campo: number;
            compagni: components["schemas"]["CompagnoPossibile"][];
        };
        RoutineContestiEsito: {
            contesti: components["schemas"]["Contesto"][];
        };
        RulesConfig: {
            creation: components["schemas"]["RulesConfigCreation"];
            level: components["schemas"]["RulesConfigLevel"];
            sources: components["schemas"]["RulesConfigSources"][];
            grades: string[];
            rarities: components["schemas"]["RarityDef"][];
            /** @description la scala chiusa delle rarità, con chiave stabile e nome mostrato (passo 9, D18) */
            rarita?: components["schemas"]["RulesConfigRarita"][];
            positions: string[];
            /** @description D524: i vocabolari chiusi del motore con i loro nomi (app/vocabolari.py) */
            vocabolari: components["schemas"]["Vocabolari"];
            power_ranks: components["schemas"]["RulesConfigPowerRanks"][];
            slots: components["schemas"]["SlotDef"][];
        };
        RulesConfigCreation: {
            base: number;
            bonus_points: number;
            min: number;
            name_min: number;
            name_max: number;
        };
        RulesConfigLevel: {
            auto_per_level: number;
            free_per_level: number;
            talent_levels: components["schemas"]["TalentoLivello"][];
            exp_per_level?: number;
        };
        RulesConfigPowerRanks: {
            min: number;
            name: string;
        };
        RulesConfigRarita: {
            chiave: string;
            nome: string;
            grado: number;
        };
        RulesConfigSources: {
            key: components["schemas"]["SourceKey"];
            label: string;
            help: string;
        };
        SaFare: {
            /** @description D718: quelle imparate smontando, di ogni oggetto la più pregevole */
            basi: components["schemas"]["BaseSaputa"][];
            progetti: components["schemas"]["ProgettoSaputo"][];
            pezzi: components["schemas"]["PezzoSaputo"][];
            /** @description D705: quelli con cui è riuscito, e che cosa portano */
            materiali: components["schemas"]["MaterialeSaputo"][];
            /** @description D704: dove può dire di lavorare */
            luoghi: components["schemas"]["LuogoLavoro"][];
        };
        /** @description Un pagamento che scatta sull'orologio (D612): paga, debito, tributo, affitto sono questo, con dati diversi. */
        Scadenza: {
            id: number;
            testo: string;
            da: components["schemas"]["ParteScadenza"];
            a: components["schemas"]["ParteScadenza"];
            /** @description che cosa passa; vuoto = monete, per un importo nella moneta di conto */
            oggetto: components["schemas"]["Breve"] | null;
            /** @description la moneta di conto */
            moneta: components["schemas"]["Breve"] | null;
            /** @description quanto per volta */
            quantita: number;
            /** @description D625: quanto resta da pagare in tutto; vuoto = senza fine */
            residuo: number | null;
            ogni_s: number | null;
            prossima_ora: number;
            calendario: components["schemas"]["ScadenzaCalendario"];
            /** @description l'adesso di questa scadenza: il presente del PG che paga, o l'ora del mondo (D617) */
            ora_gioco: number;
            secondi_rimasti: number | null;
            attivo: boolean;
            stato: components["schemas"]["StatoScadenza"];
            stato_nome: string;
            /** @description quante volte è scattata e aspetta che il Master la registri */
            scattato: number;
            /** @description quanto si deve per gli scatti che aspettano */
            dovuto: number | null;
            avviso: string | null;
            arretrati: components["schemas"]["Arretrato"][];
            arretrato: number;
            /** @description quanto è già passato in monete; vuoto se si paga in oggetti */
            pagato: number | null;
        };
        /** @description Una scadenza che il cambio dell'ora attraversa (D269). */
        ScadenzaAttraversata: {
            /** @enum {string} */
            effetto: "scade" | "riapre";
            missione_id: number | null;
            missione: string;
            partecipazione_id: number;
            titolare: string;
            finale_id: number;
            finale: string;
            scade_a: number;
            calendario: components["schemas"]["FinaleCalendario"] | null;
        };
        ScadenzaCalendario: {
            secondi: number;
            testo: string;
            date: components["schemas"]["DataCalendario"][];
        };
        ScadenzaRegistrata: {
            scadenza: components["schemas"]["Scadenza"];
            scatti: number;
            pagamento: components["schemas"]["PagamentoEsito"];
        };
        Scadenze: {
            ora_gioco: number;
            scadenze: components["schemas"]["Scadenza"][];
        };
        Scala: {
            id: number;
            nome: string | null;
            bersaglio: components["schemas"]["BersaglioScala"];
            tipo_organizzazione: components["schemas"]["ScalaTipoOrganizzazione"] | null;
            portata: number;
            fasce: components["schemas"]["Fascia"][];
        };
        ScalaSpecie: {
            livello: number;
            rarita: string;
            taglia: string;
            vita: number;
            danno: number;
            arma: [
                number,
                number
            ];
            dalla_regola: ("livello" | "rarita" | "taglia")[];
        };
        ScalaTipoOrganizzazione: {
            id: number;
            nome: string | null;
            flag: string[];
        };
        /** @description D609: lo scambio contrario a uno che non si annulla più, da proporre al prezzo di oggi. */
        ScambioContrario: {
            da: components["schemas"]["OffertaDa"];
            a: components["schemas"]["OffertaDa"];
            luogo_id: number | null;
            voci: components["schemas"]["VoceContraria"][];
        };
        /** @description Uno scambio avvenuto (D609): l'insieme dei movimenti di un gesto, con il luogo e le righe del prezzo. */
        ScambioRegistro: {
            id: number;
            at: string;
            ora_gioco: number | null;
            offerta_id: number | null;
            /** @description D612: la scadenza da cui viene il pagamento; che cos'era lo dice la riga del prezzo */
            innesco_id: number | null;
            agisce: components["schemas"]["OffertaDa"] | null;
            controparte: components["schemas"]["OffertaDa"] | null;
            luogo: components["schemas"]["Breve"] | null;
            causa: components["schemas"]["CausaMovimento"];
            causa_nome: string;
            /** @description il conguaglio prima dell'arrotondamento: più di zero = ha pagato chi agisce; vuoto = il prezzo lo hanno scritto le parti, o è un annullamento */
            prezzo: number | null;
            scarto: number | null;
            /** @description il valore di tutto ciò che si è mosso; vuoto = nulla aveva un valore */
            valore: number | null;
            /** @description quante copie mosse non avevano un valore, e non contano (D6) */
            senza_valore: number;
            movimenti: components["schemas"]["MovimentoRegistro"][];
            righe: components["schemas"]["RigaPrezzo"][];
            /** @description D623: lo scambio che questo annulla */
            annulla_scambio_id: number | null;
            /** @description lo scambio che lo ha annullato */
            annullato_da: number | null;
            annulla: components["schemas"]["AnnullaScambio"];
        };
        /** @description D606: lo scarto fra le due parti, in punti percentuali. */
        ScartoScambio: {
            valore: number;
            margine: number;
            /** @description la controparte non ha il Commercio */
            margine_di_base: boolean;
            /** @description vuoto = chi agisce non ha il Commercio */
            bravura: number | null;
            minimo: number;
            al_minimo: boolean;
        };
        Scelta: {
            key: string;
            tipo: components["schemas"]["TipoNodo"];
            nome: string;
            sotto: string;
        };
        SceltaVersione: {
            /** @enum {string} */
            voce: "tempo" | "materiali" | "grado" | "requisiti" | "qualita";
            nome: string;
            /** @description di quanto si è già spostata dalla ricetta originale: in più = meglio */
            passi: number;
            /** @description che cosa cambia migliorandola; vuoto = non si può */
            migliora: string | null;
            non_migliora: string | null;
            /** @description che cosa cambia peggiorandola; vuoto = non si può */
            peggiora: string | null;
            non_peggiora: string | null;
        };
        Scelte: {
            osservatori: components["schemas"]["ScelteOsservatori"][];
            dati: components["schemas"]["ScelteDati"][];
            /** @description l'ora di gioco, da cui si parte per scegliere un altro giorno (D592) */
            ora: number;
        };
        ScelteDati: {
            tipo: components["schemas"]["TipoDatoVisione"];
            id: number;
            nome: string;
            /** @description D695: una routine, di cui si può sapere anche com'è andata (grado intero) */
            esiti?: boolean;
        };
        ScelteLavoro: {
            abilita: components["schemas"]["VoceBreve"][];
            passive: components["schemas"]["VoceBreve"][];
            statistiche: components["schemas"]["VoceBreve"][];
            oggetti: components["schemas"]["VoceBreve"][];
            /** @description D716: gli status che un pezzo può togliere */
            stati: components["schemas"]["VoceBreve"][];
            categorie: components["schemas"]["VoceBreve"][];
            rarita: components["schemas"]["VoceBreve"][];
            classi: components["schemas"]["VoceBreve"][];
            qualita: components["schemas"]["VoceBreve"][];
        };
        ScelteOsservatori: {
            tipo: components["schemas"]["TipoOss"];
            id: number;
            nome: string;
        };
        /** @description D645: ciò che un giocatore può indicare in una proposta, preso da ciò che il suo personaggio conosce o ha con sé. */
        ScelteProposta: {
            abilita: components["schemas"]["VoceBreve"][];
            statistiche: components["schemas"]["VoceBreve"][];
            oggetti: components["schemas"]["VoceBreve"][];
            /** @description D716: l'usura e la rottura, e ciò che tolgono i pezzi che conosce */
            stati: components["schemas"]["VoceBreve"][];
            categorie: components["schemas"]["VoceBreve"][];
            pezzi: components["schemas"]["PezzoNoto"][];
            progetti: components["schemas"]["ProgettoNoto"][];
            /** @description D644: i progetti di cui può chiedere la ricetta adesso */
            ricette: number[];
        };
        /** @description La scheda di un PNG composto dagli strati, dalla promozione di una comparsa in su. */
        Scheda: {
            id: string;
            /** @enum {string} */
            dettaglio: "scheda" | "completa";
            provenienza: components["schemas"]["SchedaProvenienza"];
            nome: string;
            /** @enum {string} */
            genere: "m" | "f";
            livello: number;
            ruolo: string;
            razza: string;
            eta: components["schemas"]["SchedaEta"];
            luogo: string;
            conta: string;
            tratti: string[];
            vuole: string | null;
            teme: string | null;
            difetto: string | null;
            forestieri: string | null;
            prezzo: string | null;
            vita: string | null;
            contraddizione: string | null;
            contraddizione_spunto?: string | null;
            perche_qui?: string | null;
            voce: string;
            sa: string[];
            dicerie: string[];
            puo_dare: string[];
            no_tipici: string[];
            malizia: string[];
            segni: string[];
            limiti: string[];
            corporatura: string;
            addestramento: string;
            profilo: {
                [key: string]: string;
            };
            mestiere: components["schemas"]["SchedaMestiere"] | null;
            ricchezza: string;
            motivo: string | null;
            stato_iniziale: components["schemas"]["StatoPartita"];
            stato: {
                [key: string]: components["schemas"]["StatoPartita"];
            };
            origine: {
                [key: string]: string;
            };
            da_ritoccare: string[];
            ritratto: components["schemas"]["Ritratto"];
            completa?: {
                [key: string]: {
                    [key: string]: unknown;
                } | string | null;
            };
            db_id?: number;
            per_id?: components["schemas"]["SchedaPerId"];
        };
        /** @description La scheda di un PNG che è ancora una comparsa: una riga, non i sette campi. */
        SchedaComparsa: {
            id: string;
            /** @constant */
            dettaglio: "comparsa";
            provenienza: components["schemas"]["SchedaProvenienza"];
            nome: string;
            /** @enum {string} */
            genere: "m" | "f";
            livello: number;
            ruolo: string;
            razza: string;
            eta: string;
            tratto: string;
            difetto: string | null;
            atteggiamento: components["schemas"]["Atteggiamento"];
            voce: string;
            /** @description scritto a mano dal Master */
            luogo?: string;
            /** @description da dove viene ogni campo, se il Master ne ha scritto uno */
            origine?: {
                [key: string]: string;
            };
            stato?: {
                [key: string]: components["schemas"]["StatoPartita"];
            };
            ritratto?: components["schemas"]["Ritratto"];
            db_id?: number;
        };
        SchedaEta: {
            fase: string;
            apparente: number | null;
            vera: number | null;
        };
        SchedaMestiere: {
            nome: string;
            grado: string | null;
        };
        SchedaPerId: {
            preset: number[];
            razza_id: number;
            spunti: (string | number)[][];
            abilita: components["schemas"]["SchedaPerIdAbilita"][];
        };
        SchedaPerIdAbilita: {
            id: number;
            grado: number;
        };
        SchedaProvenienza: {
            ruolo: string;
            eta: string;
            razza: string;
            luogo: string;
            insediamento: string;
            ritocchi: string[];
            seme: number;
        };
        ScontriAttivoEsito: {
            scontro: components["schemas"]["Battle"] | null;
        };
        ScontriCombattentiDiventaPngNuovoEsito: {
            id: number;
            name: string;
            version: number;
            active: boolean;
            encounter_id: number | null;
            state: components["schemas"]["BattleState"];
            mine: string[];
            master: boolean;
            can_undo: boolean;
            result?: components["schemas"]["BattleResult"];
            /** @description D354: il combattente (un PG del giocatore) con cui guarda; null per il Master o per chi non ha PG nello scontro. */
            come?: string | null;
            /** @description D354 passo 5: il PG con cui il Master guarda («guarda come»), se ne ha scelto uno */
            guarda_come?: components["schemas"]["Breve"] | null;
            /** @description Se chi guarda può dare i propri tiri (il Master sempre, un giocatore se la regola «Dadi del tavolo» è sì). */
            tiri_a_mano: boolean;
            /** @description D375: per id del padrone nello stato, i pet dei PG di chi legge (il Master: di tutti). */
            pet?: {
                [key: string]: components["schemas"]["PetDelPg"];
            };
            /** @description D714: per id del combattente, le copie su cui può usare un'abilità che agisce su un oggetto (solo chi ne ha una). */
            oggetti?: {
                [key: string]: components["schemas"]["CopiaDi"][];
            };
            /** @description D719: per id del combattente, che cosa ha aperto e che cosa può aprire */
            studio: {
                [key: string]: components["schemas"]["StudioScelte"];
            };
            /** @description D543: le richieste di incantesimo improvvisato aperte in questo scontro che chi legge vede (il Master tutte, un giocatore le sue). */
            improvvisati?: components["schemas"]["ImprovvisatoInAttesa"][];
            npc_id: number;
            note: string[];
        };
        /** @description D706: uno scontro nato in una routine, che si gioca quando il tavolo è libero */
        ScontroInAttesa: {
            id: number;
            nome: string;
            ora_inizio: number | null;
            calendario: string | null;
        };
        Seggio: {
            id: number;
            regno_id: number;
            nome: string;
            descrizione: string;
            ordine: number;
            titolo: components["schemas"]["Breve"] | null;
            legge: components["schemas"]["SeggioLegge"] | null;
            mandato_s: number | null;
            occupante: components["schemas"]["EntitaRegno"] | null;
            insediato_ora: number | null;
            scade_ora: number | null;
            secondi_rimasti: number | null;
            elettori: components["schemas"]["Elettore"][];
            facolta: string[];
            calendario: components["schemas"]["SeggioCalendario"] | null;
        };
        SeggioCalendario: {
            secondi: number;
            testo: string;
            date: components["schemas"]["DataCalendario"][];
        };
        SeggioLegge: {
            id: number;
            nome: string;
            descrizione: string;
            flag: string[];
        };
        /** @description Verità dietro un legame. `rivelato_a` c'è solo per il Master. */
        Segreto: {
            id: number;
            legame_id: number;
            tipo_id: number | null;
            nota: string;
            rivelato_a?: number[];
            version: number;
        };
        SegretoLegameDi: {
            id: number;
            da: string;
            a: string;
            da_nome: string;
            a_nome: string;
            tipo_id: number;
            nota: string;
            autore: string;
        };
        /**
         * @description Un segreto come lo gestisce il Master (`/api/legami/segreti`): il legame a cui sta dietro e i PG a cui è
         *     rivelato.
         */
        SegretoMaster: {
            id: number;
            legame_id: number;
            legame: components["schemas"]["SegretoLegameDi"] | null;
            tipo_id: number | null;
            tipo_nome: string | null;
            nota: string;
            rivelato_a: components["schemas"]["Breve"][];
            version: number;
            created_at: string;
            updated_at: string;
        };
        /**
         * @description D389: una sessione del tavolo, con l'ora di gioco a cui è cominciata (null: non si sa) e la fine (l'inizio della
         *     successiva che ha un'ora; null: dura fino ad adesso)
         */
        SessioneTavolo: {
            id: number | null;
            numero: number;
            ora_inizio: number | null;
            data: components["schemas"]["DataLetta"] | null;
            fine: number | null;
            data_fine: components["schemas"]["DataLetta"] | null;
            corrente: boolean;
            /** @description D406: i PG al tavolo (id); null = la sessione non lo dice (le azioni di gruppo toccano tutti); D444: [] = «nessuno al tavolo», uno stato a sé */
            presenti: number[] | null;
        };
        SezBestiario: {
            id?: number;
            note?: string[];
            creature: components["schemas"]["CreaturaDef"][];
            rarita: components["schemas"]["RaritaDef"][];
            /** @description D345: quanto ogni rarità moltiplica la crescita per livello (una regola del Master) */
            crescita: components["schemas"]["SezBestiarioCrescita"][];
            /** @description le statistiche del catalogo fra cui scegliere */
            statistiche: components["schemas"]["SezBestiarioStatistiche"][];
            concedibili: components["schemas"]["Concedibili"];
            taglie: string[];
        };
        SezBestiarioCrescita: {
            chiave: string;
            valore: number;
        };
        SezBestiarioStatistiche: {
            id: number;
            codice: string;
            nome: string;
            archiviata: boolean;
        };
        SezClassi: {
            id?: number;
            note?: string[];
            classi: components["schemas"]["ClasseDef"][];
            rarita: components["schemas"]["RaritaDef"][];
            concedibili: components["schemas"]["Concedibili"];
            statistiche_catalogo: components["schemas"]["StatisticaScelta"][];
            /** @description D486: le icone fra cui scegliere */
            icone?: string[];
        };
        SezDotazioni: {
            id?: number;
            dotazioni: components["schemas"]["DotazioneDef"][];
            note?: string[];
        };
        SezEtichette: {
            id?: number;
            etichette: components["schemas"]["EtichettaDef"][];
        };
        SezLavori: {
            lavori: components["schemas"]["LavoroBreve"][];
            /** @description quelli che il Master può aprire; al giocatore non arrivano */
            progetti: components["schemas"]["ProgettoBreve"][];
        };
        SezMagia: {
            id?: number;
            /** @description ciò che una modifica di un dio ha fatto ai suoi devoti (ciò che è stato consegnato) */
            note?: string[];
            sfere: components["schemas"]["SferaDef"][];
            domini: components["schemas"]["DominioDef"][];
            dei: components["schemas"]["DioDef"][];
            /** @description D157: da quale dominio deriva un dio nuovo se il Master non lo cambia («Luce», se c'è e non è archiviata; altrimenti un'altra radice non archiviata; `null` = da nessuno). */
            dominio_di_partenza: number | null;
            /** @description D137: ciò che l'editor di un dio può concedere e le statistiche fra cui sceglie */
            concedibili: components["schemas"]["Concedibili"];
            statistiche_catalogo: components["schemas"]["StatisticaScelta"][];
            giudizi: components["schemas"]["SezMagiaGiudizi"][];
            nature: components["schemas"]["SezMagiaNature"][];
        };
        SezMagiaGiudizi: {
            key: components["schemas"]["Giudizio"];
            nome: string;
            tono: string;
        };
        SezMagiaNature: {
            key: string;
            nome: string;
            testo: string;
        };
        SezOggetti: {
            id?: number;
            categorie: components["schemas"]["CategoriaOggetto"][];
            oggetti: components["schemas"]["DefinizioneOggetto"][];
            slot: components["schemas"]["SlotDef"][];
            statistiche: components["schemas"]["SezOggettiStatistiche"][];
            /** @description pacchetto B: da dove l'editor sceglie ciò che l'oggetto concede, le statistiche, l'abilità attiva dell'uso, gli stati («indossato» per primo: quello proposto) */
            concedibili?: components["schemas"]["Concedibili"];
            statistiche_catalogo?: components["schemas"]["StatisticaScelta"][];
            usi?: components["schemas"]["SezOggettiUsi"][];
            stati?: components["schemas"]["ValeSe"][];
            /** @description quando può valere una concessione: anche «mentre lo si studia» (D703) */
            stati_concessione?: components["schemas"]["ValeSe"][];
            /** @description D172: come nasce una concessione nuova di abilità o status di un oggetto (vincolata) */
            vincolata_proposta?: boolean;
            note?: string[];
        };
        SezOggettiStatistiche: {
            id: number;
            codice: string;
            nome: string;
        };
        SezOggettiUsi: {
            id: number;
            nome: string;
            tipo?: string;
            archiviata: boolean;
        };
        /** @description Le opere (D682): oggetti creati da qualcuno, fuori dall'elenco del catalogo. */
        SezOpere: {
            id?: number;
            opere: components["schemas"]["DefinizioneOggetto"][];
            qualita: components["schemas"]["QualitaDef"][];
            note?: string[];
        };
        SezPezzi: {
            /** @description ciò che si è appena scritto */
            id?: number;
            pezzi: components["schemas"]["PezzoDef"][];
            progetti: components["schemas"]["ProgettoDef"][];
            compatibilita: components["schemas"]["CompatibilitaAbilita"][];
            scelte: components["schemas"]["ScelteLavoro"];
        };
        SezPreset: {
            id?: number;
            note?: string[];
            preset: components["schemas"]["PresetDef"][];
            etichette: components["schemas"]["VoceScelta"][];
            spunti: components["schemas"]["SezPresetSpunti"][];
            pezzi: components["schemas"]["VoceScelta"][];
            ambiti: components["schemas"]["AmbitoScelta"][];
            telaio: components["schemas"]["Telaio"];
        };
        SezPresetSpunti: {
            id: number;
            nome: string;
            tipo: string;
            etichette: number[];
        };
        SezQualita: {
            id?: number;
            /** @description dalla peggiore alla migliore */
            qualita: components["schemas"]["QualitaDef"][];
        };
        SezRazze: {
            id?: number;
            note?: string[];
            razze: components["schemas"]["RazzaDef"][];
            concedibili: components["schemas"]["Concedibili"];
            statistiche_catalogo: components["schemas"]["StatisticaScelta"][];
        };
        SezRisorse: {
            id?: number;
            risorse: components["schemas"]["RisorsaDef"][];
            contesti: components["schemas"]["ContestoDef"][];
            statistiche: components["schemas"]["SezRisorseStatistiche"][];
            /** @description per ogni PG, gli id delle risorse del catalogo (non di sistema) che possiede */
            personaggi: components["schemas"]["SezRisorsePersonaggi"][];
            aspetti: components["schemas"]["Aspetto"][];
            turno_secondi: number;
        };
        SezRisorsePersonaggi: {
            id: number;
            nome: string;
            risorse: number[];
        };
        SezRisorseStatistiche: {
            id: number;
            codice: string;
            nome: string;
            di_sistema: boolean;
            archiviata: boolean;
        };
        SezStatistiche: {
            id?: number;
            statistiche: components["schemas"]["StatisticaDef"][];
            flags: components["schemas"]["FlagDef"][];
        };
        SezStatus: {
            id?: number;
            /** @description ciò che è successo a chi ha addosso lo status dopo aver cambiato le sue concessioni (D81) */
            note?: string[];
            /** @description le abilità e gli status fra cui scegliere che cosa lo status concede */
            concedibili: components["schemas"]["Concedibili"];
            /** @description D714: quando vale ciò che concede dalla copia di un oggetto su cui è messo; una concessione senza `vale_se` vale per chi lo ha addosso */
            stati_concessione: components["schemas"]["ValeSe"][];
            status: components["schemas"]["StatusCat"][];
            combinazioni: components["schemas"]["Combinazione"][];
            turno_secondi: number;
            flags: components["schemas"]["SezStatusFlags"][];
            tipi_danno: components["schemas"]["SezStatusTipiDanno"][];
            /** @description {flag: id dello status che il motore usa quando applica da solo quell'effetto} */
            basi: {
                [key: string]: number;
            };
            /** @description D122: la priorità della regola di ramo (1), con cui si confronta un'eccezione «si unisce comunque» */
            priorita_regola: number;
        };
        SezStatusConNuovo: {
            /** @description lo status appena creato */
            id: number;
            /** @description ciò che è successo a chi ha addosso lo status dopo aver cambiato le sue concessioni (D81) */
            note?: string[];
            /** @description le abilità e gli status fra cui scegliere che cosa lo status concede */
            concedibili: components["schemas"]["Concedibili"];
            /** @description D714: quando vale ciò che concede dalla copia di un oggetto su cui è messo; una concessione senza `vale_se` vale per chi lo ha addosso */
            stati_concessione: components["schemas"]["ValeSe"][];
            status: components["schemas"]["StatusCat"][];
            combinazioni: components["schemas"]["Combinazione"][];
            turno_secondi: number;
            flags: components["schemas"]["SezStatusFlags"][];
            tipi_danno: components["schemas"]["SezStatusTipiDanno"][];
            /** @description {flag: id dello status che il motore usa quando applica da solo quell'effetto} */
            basi: {
                [key: string]: number;
            };
            /** @description D122: la priorità della regola di ramo (1), con cui si confronta un'eccezione «si unisce comunque» */
            priorita_regola: number;
        };
        SezStatusFlags: {
            key: string;
            testo: string;
            modificatore: boolean;
        };
        SezStatusTipiDanno: {
            rif: string;
            nome: string;
            origine: string;
            archiviata: boolean;
        };
        SezTalenti: {
            id?: number;
            /** @description ciò che una modifica ha fatto a chi possiede il talento (ciò che è stato consegnato, un'abilità che non si è potuta dare, chi è salito di rarità) */
            note?: string[];
            talenti: components["schemas"]["TalentoDef"][];
            rarita: components["schemas"]["RaritaDef"][];
            concedibili: components["schemas"]["Concedibili"];
            statistiche_catalogo: components["schemas"]["StatisticaScelta"][];
        };
        SezTitoli: {
            id?: number;
            /** @description ciò che una modifica ha fatto a chi possiede il titolo (ciò che è stato consegnato, ciò che non si è potuto dare) */
            note?: string[];
            titoli: components["schemas"]["TitoloDef"][];
            rarita: components["schemas"]["RaritaDef"][];
            concedibili: components["schemas"]["Concedibili"];
            statistiche_catalogo: components["schemas"]["StatisticaScelta"][];
        };
        SezVersioni: {
            voci: components["schemas"]["SceltaVersione"][];
        };
        SferaDef: {
            id: number;
            nome: string;
            alias: string[];
            archiviata: boolean;
            codice: string;
            elemento: string;
            campo: string;
            pura: boolean;
            compat_predefinita: components["schemas"]["Giudizio"];
            /** @description {id dell'altra sfera: giudizio}; per le altre vale `compat_predefinita` */
            giudizi: {
                [key: string]: components["schemas"]["Giudizio"];
            };
            nota_compat: string;
            metamagia_nome: string;
            metamagia_testo: string;
            note_gradi: string;
        };
        /** @enum {string} */
        Side: "alleati" | "nemici";
        SlotDef: {
            /** @description La voce del catalogo (D534). */
            id: number;
            key: components["schemas"]["SlotKey"];
            label: string;
            /** @enum {string} */
            side: "left" | "right" | "bottom";
        };
        SlotKey: string;
        /** @enum {string} */
        SourceKey: "iniziale" | "creazione" | "investiti" | "levelup" | "altro" | "titoli" | "oggetti";
        /** @description D546: un'abilità o uno status che la specie concede (`tipo`: «abilita» o «status»). */
        SpecieConcede: {
            oggetto_id: number;
            nome: string;
            tipo: string;
        };
        /**
         * @description Ciò che una specie propone: `rarita` è la chiave della scala. Vuoto = la specie non propone nulla per quel
         *     campo.
         */
        SpecieProposta: {
            id: number;
            nome: string;
            alias: string[];
            livello_base: number | null;
            rarita: string | null;
            rarita_nome: string;
            taglia: string | null;
            /** @description D546: le abilità e gli status che la specie concede ai suoi esemplari, anche ai nemici di uno scontro */
            concede: components["schemas"]["SpecieConcede"][];
        };
        Sphere: {
            key: string;
            it: string;
            field: string;
            pure?: boolean;
        };
        /** @description `explain` (D17): da dove parte il valore, dove arriva, che cosa lo ha cambiato e che cosa no. */
        Spiegazione: {
            base: number;
            valore: number;
            applicati: components["schemas"]["VoceSpiegazione"][];
            scartati: components["schemas"]["VoceSpiegazione"][];
        };
        /** @description D376: un possedimento con posti per pet. */
        Stalla: {
            id: number;
            nome: string;
            posti: number;
            occupati: number;
            liberi: number;
        };
        StatRow: {
            /** @description La statistica del catalogo (assente in una riga che il client sta ancora componendo). */
            stat_id?: number | null;
            code: string;
            name: string;
            /** @enum {string} */
            kind: "base" | "avanzata";
            iniziale: number;
            creazione: number;
            investiti: number;
            levelup: number;
            altro: number;
            /** @description Bonus fissi dei titoli del catalogo posseduti: calcolato dal server dai titoli (passo 9, D21), mai inserito a mano. */
            titoli: number;
            /** @description Bonus degli oggetti equipaggiati: calcolato dal server, mai inserito a mano. */
            oggetti: number;
            note?: string | null;
            /** @description C'è solo se un modificatore (di un'abilità passiva che possiede) tocca il totale: la spiegazione del calcolo (D17). */
            modificatori?: components["schemas"]["Spiegazione"];
            total: number;
        };
        Statistica: {
            misura_id: number;
            nome: string;
            base: number;
            valore: number;
            modificatori: components["schemas"]["StatisticaModificatori"][];
        };
        /** @description ---------------------------------------------------------------- statistiche */
        StatisticaDef: {
            id: number;
            nome: string;
            alias: string[];
            archiviata: boolean;
            codice: string;
            descrizione: string;
            di_sistema: boolean;
            /** @description fra `fede`, `fortuna`, `autorita` (D364) e `commercio` (D606) */
            flags: string[];
            /** @description quante schede la hanno */
            portatori: number;
        };
        /**
         * @description D113 §3: una riga delle statistiche che una fonte dà (titolo, classe, razza, talento), come la rilegge il
         *     server. Sulla scheda di un personaggio una classe dice anche se viene da una madre (`ereditata`) e se vale
         *     adesso (`vale`).
         */
        StatisticaFonte: {
            id: number;
            statistica_id: number;
            nome: string;
            codice: string;
            valore: number;
            vincolata: boolean;
            testo: string;
            ereditata?: boolean;
            vale?: boolean;
            vale_se?: components["schemas"]["ValeSe"] | null;
        };
        StatisticaModificatori: {
            id: number;
            misura_id: number;
            misura: string;
            /** @enum {string} */
            tipo: "somma" | "aumenta";
            valore: number;
            fonte: string;
        };
        /** @description Una statistica del catalogo fra cui l'editor di una fonte sceglie. */
        StatisticaScelta: {
            id: number;
            codice: string;
            nome: string;
            archiviata: boolean;
        };
        StatisticaSpecie: {
            statistica_id: number;
            codice: string;
            nome: string;
            base: number;
            crescita: number;
        };
        /** @enum {string} */
        StatoFinale: "aperto" | "scaduto" | "raggiunto";
        /** @enum {string} */
        StatoInvito: "aperto" | "usato" | "ritirato" | "scaduto";
        /** @enum {string} */
        StatoOfferta: "aperta" | "accettata" | "rifiutata" | "ritirata";
        StatoPartita: {
            vivo: boolean;
            atteggiamento_iniziale: components["schemas"]["Atteggiamento"] | null;
            affinita: number;
            memoria: components["schemas"]["StatoPartitaMemoria"][];
            legami: components["schemas"]["StatoPartitaMemoria"][];
            registro?: components["schemas"]["StatoPartitaRegistro"][];
            morte?: components["schemas"]["StatoPartitaMorte"];
        };
        StatoPartitaMemoria: {
            giorno?: number | null;
            testo: string;
        };
        StatoPartitaMorte: {
            giorno: number | null;
            causa: string;
        };
        StatoPartitaRegistro: {
            giorno: number | null;
            chiesto: number;
            applicato: number;
            motivo: string;
            regola: string;
            eccezione: boolean;
        };
        /** @enum {string} */
        StatoRoutine: "proposta" | "approvata" | "rifiutata";
        /** @enum {string} */
        StatoScadenza: "attiva" | "ferma" | "finita";
        /**
         * @description Uno status addosso a un portatore: la durata è in secondi (`null` = perenne), `turni` la stessa in turni di
         *     scontro (0 = perenne).
         */
        StatusAddosso: {
            /** @description null = posseduto come tratto (`tratto`): non è un'istanza, non si modifica e non si toglie */
            id: number | null;
            status_id: number;
            nome: string;
            descrizione: string;
            polarita: components["schemas"]["Polarita"];
            durata_s: number | null;
            turni: number;
            stack: number;
            valore: number;
            /** @description a cosa si riferisce, come si mostra: la statistica modificata o il nome del tipo di danno */
            chiave: string;
            /** @description il tipo di danno a cui si riferisce, come riferimento del catalogo (un tipo di sistema o `voce:<id>`) */
            tipo_danno?: string | null;
            origine_voce_id: number | null;
            applicata_at: string;
            /** @description l'origine (D55): come è arrivato (`mano` = dato dal Master, `abilita` = da un'abilità usata, `sistema` = dal programma: morte, combinazione, soglia; vuoto = non registrato) e, per un'abilità, il suo nome e il PG che l'ha usata */
            veicolo?: ("mano" | "abilita" | "sistema") | null;
            /** @description `origine_pg_abilita_id` = l'istanza che l'ha causato; `origine_abilita` = il nome della sua definizione, letto adesso dal catalogo (non è salvato). Vuoti per ciò che non è un'abilità del catalogo (l'attacco di una creatura). */
            origine_pg_abilita_id?: number | null;
            /** @description La statistica del catalogo a cui lo status si riferisce (una «Modifica» di STR), per id; `chiave` ne è il nome. */
            statistica_id?: number | null;
            origine_abilita?: string | null;
            usata_da_pg_id?: number | null;
            usata_da?: string | null;
            /** @description falso = il giocatore non lo vede (lo riceve solo il Master) */
            visibile?: boolean;
            /** @description i comportamenti dello status (es. `scudo`): uno scudo si riconosce da qui, mai dal nome */
            flags?: string[];
            /** @description passo 9: lo ha perché una fonte che possiede (un titolo) glielo concede come tratto; lo perde con la fonte */
            tratto?: components["schemas"]["FonteTratto"] | null;
            /** @description D89: lo status limita un'abilità del personaggio a un grado usabile; `rami` = moltiplicatore del progresso dei rami che ne discendono (1 = nessun effetto, 0 = fermi) */
            blocco?: components["schemas"]["StatusAddossoBlocco"] | null;
            /** @description D124: la durata è «finché l'origine lo mantiene» (`durata_s` è vuoto e il tempo non la fa scadere) */
            finche_origine?: boolean;
            /** @description chi l'ha causato e, con `finche_origine`, chi lo mantiene: un portatore, per id (il nome letto adesso) */
            origine?: components["schemas"]["StatusAddossoOrigine"] | null;
            effetti: string[];
            aggiunte: components["schemas"]["StatusAddossoAggiunte"][];
            eccezione: number | null;
        };
        StatusAddossoAggiunte: {
            status_id: number;
            nome: string;
            valore: number;
            flags: string[];
        };
        StatusAddossoBlocco: {
            abilita_id: number;
            abilita: string;
            grado: number;
            rami: number;
        };
        StatusAddossoOrigine: {
            tipo: components["schemas"]["TipoPortatore"];
            id: number;
            nome: string;
        };
        StatusCat: {
            id: number;
            nome: string;
            alias: string[];
            archiviata: boolean;
            descrizione: string | null;
            parent_id: number | null;
            polarita: components["schemas"]["Polarita"];
            dispellabile: boolean;
            /** @description valori effettivi, eredità compresa */
            durata_suggerita_s: number | null;
            stack_max: number | null;
            soglia: number | null;
            /** @description D124: il suggerimento è «finché l'origine lo mantiene» (null = non dichiarato: si eredita) */
            durata_suggerita_origine?: boolean | null;
            diventa_id: number | null;
            tipo_danno: string | null;
            /** @description D113 §6, D131: «alla scadenza applica», eredità compresa (l'applicazione si eredita intera) */
            alla_scadenza: components["schemas"]["AllaScadenza"] | null;
            /** @description D717: che cosa di chi lo porta mostra a chi l'ha messo, finché dura; eredità compresa (l'elenco si eredita intero) */
            mostra: components["schemas"]["CampoMostrato"][];
            /** @description D122: i genitori diretti (il primo è `parent_id`) e la regola di ramo come vale (ereditata) */
            genitori_ids: number[];
            unibile: boolean;
            priorita: number;
            eccezione_priorita: number | null;
            /** @description D113: tutti i flag dello status, comportamenti compresi, propri ed ereditati. Quelli propri sono quelli che il genitore non ha (`lib/catalogo.ts::flagPropri`). */
            flags: string[];
            propri: components["schemas"]["StatusPropri"];
            /** @description D113: ciò che lo status cambia ai numeri di chi lo ha addosso: le sue righe (l'editor le scrive) e quelle dei genitori (`da_id`, in sola lettura). */
            modificatori: components["schemas"]["Modificatore"][];
            modificatori_ereditati: components["schemas"]["StatusCatModificatoriEreditati"][];
            /** @description D81, D113 §1: ciò che lo status concede a chi lo ha addosso (abilità e status del catalogo): le sue, e quelle degli status da cui deriva (`da_id`), che chi lo porta riceve allo stesso modo. Ciò che lo status fa da sé sta nei suoi flag e nei suoi modificatori. */
            concessioni: components["schemas"]["Concessione"][];
            concessioni_ereditate: components["schemas"]["StatusCatConcessioniEreditate"][];
            abbozzo: boolean;
        };
        StatusCatConcessioniEreditate: {
            id: number;
            fonte_id: number | null;
            oggetto_id: number;
            oggetto: string | null;
            oggetto_tipo: ("abilita" | "status" | "oggetto") | null;
            oggetto_sottotipo: string | null;
            archiviato: boolean;
            /** @description D164: quando vale (per una fonte che è un oggetto) */
            vale_se?: components["schemas"]["ValeSe"] | null;
            vincolata: boolean;
            parametri: components["schemas"]["ParametriConcessione"] | null;
            modificatori: components["schemas"]["Modificatore"][];
            testo: string;
            ereditata?: boolean;
            vale?: boolean;
            /** @description D90: quante volte al massimo uno stesso personaggio la riceve (vuoto = senza limite); `avviso` = ciò che il server segnala a chi scrive la fonte (uno status che consegna un'abilità senza limite) */
            limite_consegne?: number | null;
            avviso?: string | null;
            /** @description D703: vale solo per chi in quell'abilità ha il grado chiesto */
            se_abilita_id?: number | null;
            se_abilita?: string | null;
            se_grado_da?: number | null;
            se_grado_sotto?: number | null;
            da_id: number;
        };
        StatusCatModificatoriEreditati: {
            id: number;
            bersaglio_tipo: components["schemas"]["BersaglioMod"];
            statistica_id: number | null;
            statistica: string | null;
            risorsa_id: number | null;
            risorsa: string | null;
            derivata: string | null;
            parametro: string | null;
            abilita_id: number | null;
            abilita: string | null;
            /** @description solo per il bersaglio `intensita_status` (D112): lo status di cui cambia l'intensità quando viene applicato */
            status_id?: number | null;
            status?: string | null;
            tipo: components["schemas"]["TipoMod"];
            valore: number | null;
            /** @description D395: solo senza valore, l'intensità vale × questo fattore (vuoto = 1; −1 = la toglie) */
            fattore_intensita?: number | null;
            /** @description D477: la riga vale solo contro un bersaglio che porta questa etichetta («+10% contro i non-morti») */
            contro_etichetta_id?: number | null;
            contro?: string | null;
            /** @description D113 §2: in corso se la riga la porta uno status, permanente se la porta un'abilità passiva */
            effetto?: components["schemas"]["EffettoMod"];
            /** @description la riga da leggere: «STR −10%» */
            testo: string;
            da_id?: number;
        };
        /** @description Uno status messo su una copia (D714). */
        StatusCopia: {
            id: number;
            status_id: number;
            nome: string;
            descrizione: string;
            /** @description vuoto = finché non viene tolto */
            durata_s: number | null;
            stack: number;
            valore: number;
            /** @description D124: dura finché chi l'ha messo lo mantiene */
            finche_origine: boolean;
            /** @description D716: viene dall'uso (in uso, usura, rotto): la scheda lo dice già con la durabilità */
            usura: boolean;
            /** @description solo al Master: 0 = lo vedono tutti, n = chi ha almeno quella Lettura, vuoto = nessuno */
            occulta?: number | null;
            /** @description solo al Master: chi ha la copia se ne accorge */
            vista?: boolean;
            /** @description solo al Master: chi l'ha messo; vuoto = il Master */
            messo_da?: string | null;
        };
        /**
         * @description Uno status che l'editor delle meccaniche può scegliere (`vocab.status.status`, chiave = l'id scritto come
         *     testo). `abbozzo` (D356): nato al volo dall'editor, da completare nel catalogo.
         */
        StatusMech: {
            id: number;
            nome: string;
            alias?: string[];
            abbozzo?: boolean;
            /** @enum {string} */
            polarita: "buono" | "cattivo" | "neutro";
            desc: string;
            mod?: {
                [key: string]: boolean;
            };
            stack_max?: number;
            soglia?: number;
            diventa?: string;
            tipo?: string;
            negativo?: boolean;
        };
        StatusPortatoriMaledizioniEsito: {
            maledizioni: components["schemas"]["Maledizione"][];
        };
        /** @description Ciò che lo status dice di suo: vuoto = ereditato dal genitore (o non definito). */
        StatusPropri: {
            durata_suggerita_s: number | null;
            stack_max: number | null;
            soglia: number | null;
            /** @description D124: il suggerimento è «finché l'origine lo mantiene» (null = non dichiarato: si eredita) */
            durata_suggerita_origine?: boolean | null;
            diventa_id: number | null;
            tipo_danno: string | null;
            alla_scadenza: components["schemas"]["AllaScadenza"] | null;
            mostra: components["schemas"]["CampoMostrato"][];
            /** @description D122: la regola di ramo come lo status la dichiara (null = non dichiarata: si eredita) */
            unibile: boolean | null;
            priorita: number | null;
            eccezione_priorita: number | null;
        };
        Stima: {
            abilita: components["schemas"]["StimaAbilita"];
            costo: string;
            costo_valore: number;
            colpire: number | null;
            critico: number | null;
            nota?: string;
            /** @enum {string} */
            tipo_valore?: "danno" | "cura" | "scudo";
            min?: number;
            max?: number;
            medio?: number;
            lanci?: number | null;
            per_costo?: number | null;
            passi: string[];
            eventi: string[];
            richieste: components["schemas"]["Richiesta"][];
            paradigma: components["schemas"]["ParadigmCheck"] | null;
            bersagli: components["schemas"]["StimaBersaglio"][];
            /** @description D422: perché oggi non potrebbe usarla (costo, ricarica): la stima vale come se potesse. */
            avviso?: string;
            /** @description D422: il backlash che rischia un incantesimo, senza tiro. */
            backlash?: components["schemas"]["StimaBacklash"];
        };
        StimaAbilita: {
            id: string;
            nome: string;
            tipo: string;
            testo: boolean;
        };
        StimaBacklash: {
            punti: number;
            probabilita: number;
            gravita: number;
            fascia: number | null;
            fascia_nome: string | null;
            fattori: components["schemas"]["BacklashUsoFattori"][];
            scarto: number;
            rischio: number;
            tiro: number | null;
            avvenuto: boolean | null;
            calcolato: boolean | null;
            /** @description D421: la vita che il backlash ha tolto a chi ha lanciato. */
            danno_applicato?: number;
            /** @description D421: ciò che l'ultima correzione del Master ha cambiato (la vita) e ciò che resta da fare a mano. */
            correzione?: components["schemas"]["BacklashUsoCorrezione"];
            base: components["schemas"]["BacklashUsoBase"];
            fascia_chiave: string;
            effetto: components["schemas"]["BacklashUsoEffetto"];
            fascia_applicata?: number | null;
            testo_effetto: string;
        };
        StimaBersaglio: {
            cid: string;
            nome: string;
            stima: {
                [key: string]: [
                    number,
                    number
                ];
            };
            /** @enum {string} */
            tipo_valore?: "danno" | "cura" | "scudo";
            min?: number;
            max?: number;
            medio?: number;
            lanci?: number | null;
            per_costo?: number | null;
        };
        /** @description D708, l'ambizione: dove si arriverebbe con quelle promesse, letta da chi lavora. */
        StimaLavoro: {
            /** @description D716: raccoglie o aggiusta: conta solo se riesce, non che cosa ne esce */
            semplice: boolean;
            rarita_id: number | null;
            rarita: string | null;
            forza: number;
            /** @description quante volte su cento riescono tutte; vuota se di una non si sa come si fa */
            riesce: number | null;
            promesse: components["schemas"]["PromessaStimata"][];
            /** @description la forza di una promessa si può ancora abbassare */
            si_cambia: boolean;
            /** @description che cosa portano quelli che conosce */
            materiali: components["schemas"]["MaterialePortato"][];
            /** @description i materiali di cui non sa che cosa portano, che portino qualcosa o no */
            incognite: string[];
        };
        StopRoutine: {
            risorsa_id: number;
            sotto_pct: number;
        };
        StoricoUsi: {
            istanza_id: number;
            usi: components["schemas"]["UsoAbilita"][];
            complessivo: number;
            padroneggiata: boolean;
            paradigma: components["schemas"]["ParadigmTree"][];
        };
        StoricoUsiGiocatore: {
            istanza_id: number;
            usi: components["schemas"]["UsoDelGiocatore"][];
        };
        /** @description Uno strato fra cui scegliere, per id (D515, P-6): `chiave` = il segno del motore, `nome` = come si legge. */
        StratoScelta: {
            id: number | null;
            chiave: string;
            nome: string;
            descrizione?: string | null;
            eredita_id?: number | null;
            preset_id?: number | null;
        };
        /** @description Ciò che qualcuno ha aperto e sta studiando. */
        StudioAperto: {
            portatore: components["schemas"]["PortatoreTempo"];
            oggetto_id: number;
            oggetto: string;
            /** @description la copia sua; vuota = un oggetto non suo */
            copia_id: number | null;
            /** @description che cosa ci studia; vuota = legge e basta */
            abilita_id: number | null;
            abilita: string | null;
            /** @description i secondi di gioco passati da quando è aperto */
            letto_s: number;
            /** @description solo per il Master: qualcosa non lo lascia chiudere */
            trattenuto: boolean;
            /** @description D702: quanta parte ne capisce, in %; vuoto se l'oggetto non lo dice */
            capito: number | null;
            /** @description D699: perché l'oggetto non gli insegna più niente */
            finito: string | null;
        };
        StudioEsito: {
            pg_id: number;
            aperto: components["schemas"]["StudioAperto"] | null;
            copie: components["schemas"]["CopiaDi"][];
            /** @description le sue abilità che salgono di grado */
            abilita: components["schemas"]["Breve"][];
            note: string[];
        };
        StudioScelte: {
            pg_id: number;
            aperto: components["schemas"]["StudioAperto"] | null;
            copie: components["schemas"]["CopiaDi"][];
            /** @description le sue abilità che salgono di grado */
            abilita: components["schemas"]["Breve"][];
        };
        Successione: {
            seggio_id: number;
            seggio: string;
            legge: components["schemas"]["Breve"] | null;
            elettori: components["schemas"]["SuccessioneElettori"][];
            candidati: components["schemas"]["SuccessioneElettori"][];
            /** @enum {string} */
            decide: "elettori" | "master";
            giocatori_fra_elettori: boolean;
            testo: string;
        };
        SuccessioneElettori: {
            tipo: components["schemas"]["TipoPortatore"];
            id: number;
            nome: string;
            via: string;
        };
        TalentiLivelloEsito: {
            livelli: components["schemas"]["TalentoLivello"][];
            rarita: components["schemas"]["IdNome"][];
        };
        TalentiNuovoEsito: {
            character?: components["schemas"]["Character"];
            talenti: components["schemas"]["TalentoPosseduto"][];
            note: string[];
        };
        TalentoDef: {
            id: number;
            nome: string;
            descrizione: string;
            rarita: string | null;
            rarita_id?: number | null;
            rarita_nome: string;
            alias: string[];
            stato: string;
            archiviata: boolean;
            statistiche: components["schemas"]["StatisticaFonte"][];
            concessioni: components["schemas"]["Concessione"][];
            possessori: components["schemas"]["PossessoreTalento"][];
        };
        /** @description D570: un livello della scala dei talenti, con la rarità del talento che spetta. */
        TalentoLivello: {
            livello: number;
            rarita_id: number;
            rarita: string;
        };
        /**
         * @description Un talento che il personaggio possiede, come lo mostra la scheda (`Character.talenti`). `rarita` è quella a cui
         *     lo possiede, non quella della definizione.
         */
        TalentoPosseduto: {
            id: number;
            talento_id: number;
            nome: string;
            descrizione: string;
            rarita: string | null;
            rarita_id?: number | null;
            rarita_nome: string;
            archiviato: boolean;
            acquisito_at: string;
            statistiche?: components["schemas"]["StatisticaFonte"][];
            concessioni: components["schemas"]["Concessione"][];
        };
        /** @description Il telaio del motore: gli elenchi (rose e altri), le scale, i campi ammessi in `dati`, i gradi. */
        Telaio: {
            rose: string[];
            elenchi: string[];
            testi: string[];
            scale: {
                [key: string]: string[];
            };
            statistiche: string[];
            atteggiamenti: string[];
            gradi: string[];
            campi: string[];
            conta: string[];
            mestiere: string;
        };
        TempoAvanzaNuovoEsito: {
            secondi: number;
            contesto: components["schemas"]["Breve"];
            /** @description `recuperato` = quanto ha rigenerato ogni risorsa (valore esatto, anche negativo); `scaduti` = i nomi degli status terminati mentre il tempo passava; `pronte` = le abilità la cui ricarica è finita; `scatti` = i danni e le cure a turno che hanno agito in quel tempo (quante volte, e di quanto hanno cambiato gli HP in tutto); `a_terra` = gli HP sono arrivati a zero; `registro` = le righe che gli inneschi delle passive hanno scritto mentre il tempo passava (D214: «quando vieni colpito», la soglia di vita…), per il Master */
            personaggi: components["schemas"]["TempoEsitoPersonaggi"][];
            /** @description D358: gli inneschi (uno solo per tutti i sistemi) scattati in questo passo, che aspettano il Master */
            inneschi?: components["schemas"]["TempoEsitoInneschi"][];
            ora_gioco?: number;
            fermi: components["schemas"]["EntitaNome"][];
            /** @description D719: perché ne sono passati meno di quelli chiesti */
            fermata: components["schemas"]["TempoFermato"] | null;
        };
        TempoContestiEsito: {
            contesti: components["schemas"]["Contesto"][];
            turno_secondi: number;
            riposo?: components["schemas"]["TempoContestiEsitoRiposo"] | null;
            proposti?: number[];
            portatori_proposti?: components["schemas"]["PortatoreTempo"][];
            /** @description D719: chi ha un oggetto aperto, per cui questo tempo conta come studio */
            studiano: components["schemas"]["StudioAperto"][];
            /**
             * @description D510: da dove vengono i proposti: la sessione dice chi è al tavolo, oppure chi conta nel tempo (D470)
             * @enum {string}
             */
            proposti_origine?: "sessione" | "conta";
        };
        TempoContestiEsitoRiposo: {
            contesto_id: number;
            nome: string;
            secondi: number;
        };
        TempoEsitoInneschi: {
            id: number;
            azione: string;
            scatti: number;
            avviso: string;
        };
        TempoEsitoPersonaggi: {
            /** @description il tipo di portatore (D15, D29: PG, PNG ed esemplari di creature) */
            tipo?: components["schemas"]["TipoPortatore"];
            id: number;
            name: string;
            recuperato: {
                [key: string]: number;
            };
            resources: components["schemas"]["Resources"];
            maxes: {
                [key: string]: number;
            };
            scaduti: string[];
            pronte?: string[];
            scatti?: components["schemas"]["TempoEsitoPersonaggiScatti"][];
            a_terra?: boolean;
            registro?: string[];
        };
        TempoEsitoPersonaggiScatti: {
            nome: string;
            scatti: number;
            hp: number;
            nascosto: boolean;
        };
        /** @description D719: il tempo si è fermato al primo danno di ciò che qualcuno sta studiando. */
        TempoFermato: {
            secondi_chiesti: number;
            chi: string[];
            testo: string;
        };
        TempoOrologioScrittoEsito: {
            ora_gioco: number;
            calendario: components["schemas"]["FinaleCalendario"];
            prima: number;
            anteprima: boolean;
            scadenze: components["schemas"]["ScadenzaAttraversata"][];
            avviso: string;
        };
        /**
         * @description ---------------------------------------------------------------- risorse, formule, contesti Un termine: una
         *     statistica **oppure** il massimo di una risorsa, per id.
         */
        TermineDef: {
            stat_id: number | null;
            risorsa_id: number | null;
            ref: string;
            molt: number;
            div: number;
        };
        /** @description con chi si presenta una specie (D710) */
        TerrenoBranco: {
            specie_id: number;
            nome: string;
            da: number;
            a: number;
        };
        TerrenoCaccia: {
            id: number;
            nome: string;
            descrizione: string;
            /** @description vuota: non sta ancora sulla mappa */
            posizione: components["schemas"]["TerrenoPunto"] | null;
            /** @description i luoghi che stanno nella stessa casella (di cui chi guarda sa il punto) */
            nella_casella: components["schemas"]["Breve"][];
            specie: components["schemas"]["TerrenoSpecie"][];
        };
        TerrenoPunto: {
            piano: components["schemas"]["Breve"];
            x: number;
            y: number;
        };
        /** @description una specie che nasce lì */
        TerrenoSpecie: {
            specie_id: number;
            nome: string;
            livello_da: number;
            livello_a: number;
            /** @description ogni quanti secondi di gioco se ne trova un esemplare */
            ogni_s: number;
            /** @description vuoto: si presenta da sola */
            branco: components["schemas"]["TerrenoBranco"][];
        };
        /**
         * @description Il tetto di una derivata (D69: critico e blocco): quello che vale adesso, se ha tagliato il valore, chi lo ha
         *     cambiato.
         */
        TettoDerivata: {
            predefinito: number;
            valore: number;
            tagliato: boolean;
            prima: number;
            cambiato_da: components["schemas"]["TettoDerivataCambiatoDa"][];
        };
        TettoDerivataCambiatoDa: {
            id: number | null;
            nome: string | null;
            passiva: string | null;
            origine: string;
        };
        Ticket: {
            id: number;
            author_id: number;
            author_name: string;
            mine: boolean;
            char_id: number | null;
            char_name: string | null;
            kind: components["schemas"]["TicketKind"];
            title: string;
            /** @description Testo semplice: va mostrato come testo (mai come HTML). */
            body: string;
            status: components["schemas"]["TicketStatus"];
            /** @description Risposta o decisione del Master. */
            answer: string;
            messages: components["schemas"]["TicketMessage"][];
            /** @description Questione delle regole creata da questa domanda (Area Master), se promossa. */
            issue_id: number | null;
            /** @description Vero per l'autore quando il Master ha risposto/cambiato stato e lui non l'ha ancora aperta. */
            unread: boolean;
            /** @description Comunicazione del Master: a chi è indirizzata (to_me = a chi la sta leggendo). */
            recipient_id?: number | null;
            recipient_name?: string | null;
            to_me?: boolean;
            /** @description Dati di sistema. Per gli incantesimi leggerli con incantoMeta(t). */
            meta?: {
                [key: string]: unknown;
            } | null;
            created_at: string;
            updated_at: string;
            closed_at: string | null;
            archived_at: string | null;
            /** @description Quando andrà in archivio (solo per le chiuse non ancora archiviate). */
            archive_at: string | null;
            version: number;
            /** @description Richieste di decisione: tipo, chi propone, contenuto (con soli id), esito e chi ha deciso. */
            decisione_tipo?: components["schemas"]["DecisioneTipo"] | null;
            autore_tipo?: ("giocatore" | "master" | "sistema" | "modello") | null;
            contenuto?: {
                [key: string]: unknown;
            } | null;
            contenuto_versione?: number | null;
            esito?: components["schemas"]["TicketEsito"] | null;
            deciso_da?: number | null;
            deciso_da_name?: string | null;
            deciso_at?: string | null;
        };
        TicketEsito: {
            esito: components["schemas"]["EsitoDecisione"];
            contenuto: {
                [key: string]: unknown;
            } | null;
            risultato: unknown;
            motivazione: string;
        };
        TicketKind: ("incanto" | "evoluzione" | "comunicazione" | "decisione" | "avviso") | components["schemas"]["PlayerTicketKind"];
        TicketList: {
            total: number;
            counts: {
                [key: string]: number;
            };
            archive_days: number;
            items: components["schemas"]["Ticket"][];
        };
        TicketMessage: {
            by: number;
            by_name: string;
            /** @enum {string} */
            role: "master" | "player";
            text: string;
            at: string;
        };
        /** @enum {string} */
        TicketStatus: "aperta" | "in_esame" | "risolta" | "respinta" | "ritirata";
        TicketsRotateNuovoEsito: {
            archived: number;
            archive_days: number;
        };
        TicketsSummaryEsito: {
            count: number;
            /** @description i lavori d'artigiano che aspettano la conferma del Master (D664); al giocatore 0 */
            lavori: number;
        };
        /** @enum {string} */
        TipoAbilita: "incantesimo" | "miracolo" | "skill" | "passiva" | "attiva";
        /** @enum {string} */
        TipoAvviso: "finale_scaduto" | "nessun_finale_aperto" | "committente_morto" | "missione_successiva" | "finale_pronto";
        /** @enum {string} */
        TipoBersaglio: "npc" | "dio" | "organizzazione";
        TipoBreve: {
            id: number;
            nome: string | null;
            flag: components["schemas"]["FlagTipo"][];
        };
        TipoChi: "seggio" | components["schemas"]["TipoTitolare"];
        /** @enum {string} */
        TipoDatoAbilita: "tipo_danno" | "statistica" | "status" | "abilita" | "visione";
        /** @enum {string} */
        TipoDatoVisione: "pg" | "npc" | "creatura" | "status" | "luogo" | "legame" | "segreto" | "missione" | "obiettivo" | "finale" | "relazione" | "innesco" | "seggio" | "vassallaggio" | "evento_regno" | "evento_reputazione" | "posizione" | "regno" | "parte" | "alias" | "terreno" | "identita";
        /** @enum {string} */
        TipoElenco: "ambiente" | "categoria_bottino" | "modo_acquisizione" | "rapporto_razze";
        /** @enum {string} */
        TipoFonte: "regno" | "rango" | "possedimento" | "tipo_possedimento" | "contesto" | "dotazione";
        /** @description Finestra del Master «Mappa dei legami» (/api/legami/impostazioni): i tipi di legame e un riepilogo. */
        TipoGestito: {
            id: number;
            nome: string;
            tono: components["schemas"]["Tono"];
            archiviata: boolean;
            usati: number;
            segreti: number;
        };
        /**
         * @description D519: un tipo di legame è una voce del catalogo. `archiviata`: il Master l'ha nascosto, non si sceglie per i
         *     legami nuovi (quelli esistenti lo tengono).
         */
        TipoLegame: {
            id: number;
            nome: string;
            tono: components["schemas"]["Tono"];
            archiviata: boolean;
        };
        /** @enum {string} */
        TipoMod: "imposta" | "somma" | "aumenta" | "tetto";
        /** @enum {string} */
        TipoNodo: "pg" | "png" | "ese" | "persona" | "org" | "pos";
        TipoOrg: {
            id: number;
            nome: string;
            descrizione: string | null;
            archiviato: boolean;
            flag: components["schemas"]["FlagTipo"][];
            requisiti: components["schemas"]["Requisito"][];
            /** @description quante organizzazioni hanno questo tipo */
            organizzazioni: number;
        };
        /** @description Il tipo dell'organizzazione con i suoi flag (D329): «viaggiano_insieme» è il party, «cittadinanza» il regno. */
        TipoOrganizzazione: {
            id: number;
            nome: string;
            flag: string[];
        };
        /** @enum {string} */
        TipoOss: "pg" | "npc" | "creatura" | "organizzazione";
        /** @enum {string} */
        TipoParteScadenza: "pg" | "npc" | "creatura" | "luogo" | "mondo";
        /** @enum {string} */
        TipoPortatore: "pg" | "npc" | "creatura";
        /** @enum {string} */
        TipoPossessore: "pg" | "png" | "creatura";
        TipoProponibile: {
            si_da: boolean;
            madre: boolean;
            codice: boolean;
            livello: boolean;
            tipo: components["schemas"]["TipoVoce"];
            nome: string;
        };
        /** @enum {string} */
        TipoProprietario: "organizzazione" | "vassallaggio" | "pg" | "luogo" | "mondo";
        /** @enum {string} */
        TipoRichiestaAbilita: "evoluzione" | "variante" | "specializzazione" | "miracolo" | "incantesimo";
        /** @enum {string} */
        TipoTitolare: "pg" | "npc" | "creatura" | "regno";
        TipoVoce: string;
        TitoloDef: {
            id: number;
            nome: string;
            descrizione: string;
            rarita: string | null;
            rarita_id?: number | null;
            rarita_nome: string;
            unico: boolean;
            alias: string[];
            stato: string;
            archiviata: boolean;
            /** @description D282: anche un PNG (`tipo` «png»); un titolo unico resta unico fra PG e PNG */
            statistiche: components["schemas"]["StatisticaFonte"][];
            concessioni: components["schemas"]["Concessione"][];
            possessori: components["schemas"]["TitoloDefPossessori"][];
        };
        TitoloDefPossessori: {
            id: number;
            nome: string;
            tipo?: components["schemas"]["TipoPossessore"];
        };
        /** @description Un titolo che il personaggio possiede, come lo mostra la scheda (`Character.titoli`). */
        TitoloPosseduto: {
            id: number;
            titolo_id: number;
            nome: string;
            descrizione: string;
            rarita: string | null;
            rarita_id?: number | null;
            rarita_nome: string;
            unico: boolean;
            archiviato: boolean;
            acquisito_at: string;
            statistiche?: components["schemas"]["StatisticaFonte"][];
            concessioni: components["schemas"]["Concessione"][];
        };
        Tono: string;
        UnitaTempo: {
            chiave: string;
            uno: string;
            tanti: string;
            secondi: number;
        };
        User: {
            id: number;
            username: string;
            display_name: string;
            role: components["schemas"]["Role"];
            /** @description Password provvisoria data dal Master: finché non la cambia, l'utente vede solo la schermata di cambio. */
            must_change_password?: boolean;
        };
        /** @description Un uso registrato dell'istanza (lo storico, D2): con quali nodi, con che grado, se era overcast. */
        UsoAbilita: {
            id: number;
            istanza_id: number | null;
            scontro_id: number | null;
            turno: number | null;
            esito: string;
            at: string;
            grado: number;
            livello_lancio: number | null;
            overcast: boolean;
            overcast_calcolato: boolean;
            nodi: components["schemas"]["UsoAbilitaNodi"][];
            /** @description Il backlash dell'uso (D391), se l'abilità ne ha uno: null altrimenti. */
            backlash: components["schemas"]["BacklashUso"] | null;
            bersagli: {
                [key: string]: unknown;
            }[];
            insieme_a: components["schemas"]["UsoAbilitaInsiemeA"][];
            usata_da: number;
            improvvisato?: boolean;
            definizione?: {
                [key: string]: unknown;
            };
            portatore?: components["schemas"]["UsoAbilitaPortatore"];
            gesto?: string;
        };
        UsoAbilitaInsiemeA: {
            uso_id: number;
            istanza_id: number;
            abilita_id: number;
        };
        UsoAbilitaNodi: {
            istanza_id: number;
            nome: string;
        };
        UsoAbilitaPortatore: {
            pg_id: number;
        };
        /** @description Un uso come lo legge il giocatore: senza i bersagli, il backlash e ciò che il programma aveva calcolato. */
        UsoDelGiocatore: {
            id: number;
            istanza_id: number | null;
            scontro_id: number | null;
            turno: number | null;
            at: string;
            grado: number;
            livello_lancio: number | null;
            overcast: boolean;
            esito: string;
            nodi: components["schemas"]["UsoAbilitaNodi"][];
        };
        UsoImprovvisato: {
            id: number;
            istanza_id: number | null;
            scontro_id: number | null;
            turno: number | null;
            esito: string;
            at: string;
            grado: number;
            livello_lancio: number | null;
            overcast: boolean;
            overcast_calcolato: boolean;
            nodi: components["schemas"]["UsoAbilitaNodi"][];
            /** @description Il backlash dell'uso (D391), se l'abilità ne ha uno: null altrimenti. */
            backlash: components["schemas"]["BacklashUso"] | null;
            bersagli: {
                [key: string]: unknown;
            }[];
            insieme_a: components["schemas"]["UsoAbilitaInsiemeA"][];
            usata_da: number;
            improvvisato?: boolean;
            definizione: components["schemas"]["Definizione"];
            portatore?: components["schemas"]["UsoAbilitaPortatore"];
            gesto?: string;
        };
        UsoIstanza: {
            abilita_id: number;
            nome: string;
            consuma: boolean;
            /** @enum {string} */
            vale_se: "indossato" | "posseduto";
            /** @description D174: il grado a cui l'oggetto esegue l'abilità (vuoto = 1), qualunque sia quello di chi lo usa */
            grado?: number | null;
            /** @description D166: la carica sull'istanza (quante ne ha ogni copia; vuoto = nessuna) e in quanti secondi di tempo di gioco tornano (vuoto = non tornano con il tempo) */
            cariche?: number | null;
            ricarica_s?: number | null;
            /** @description D506: il numero fisso al posto delle formule dell'abilità («cura 80»; vuoto = le formule) e se l'uso paga i costi dell'abilità (no = solo l'azione e la copia, niente Mana) */
            valore?: number | null;
            costo?: boolean;
            /** @description solo sulla copia di un portatore: le sue cariche (disponibili, spese, quanto manca) */
            cariche_istanza?: components["schemas"]["UsoOggettoCaricheIstanza"] | null;
            usabile: boolean;
            /** @description D714: si usa su un altro oggetto che il portatore ha con sé */
            su_oggetto: boolean;
        };
        UsoOggetto: {
            abilita_id: number;
            nome: string;
            consuma: boolean;
            /** @enum {string} */
            vale_se: "indossato" | "posseduto";
            /** @description D174: il grado a cui l'oggetto esegue l'abilità (vuoto = 1), qualunque sia quello di chi lo usa */
            grado?: number | null;
            /** @description D166: la carica sull'istanza (quante ne ha ogni copia; vuoto = nessuna) e in quanti secondi di tempo di gioco tornano (vuoto = non tornano con il tempo) */
            cariche?: number | null;
            ricarica_s?: number | null;
            /** @description D506: il numero fisso al posto delle formule dell'abilità («cura 80»; vuoto = le formule) e se l'uso paga i costi dell'abilità (no = solo l'azione e la copia, niente Mana) */
            valore?: number | null;
            costo?: boolean;
            /** @description solo sulla copia di un portatore: le sue cariche (disponibili, spese, quanto manca) */
            cariche_istanza?: components["schemas"]["UsoOggettoCaricheIstanza"] | null;
        };
        UsoOggettoCaricheIstanza: {
            max: number;
            disponibili: number;
            spese: number;
            ricarica_s: number | null;
            ricarica_tot_s: number | null;
        };
        /** @enum {string} */
        ValeSe: "indossato" | "posseduto" | "vive" | "si_trova" | "studiato";
        ValoreParte: "tutte" | number;
        Vassallaggio: {
            id: number;
            vassallo: components["schemas"]["EntitaRegno"] | null;
            signore: components["schemas"]["EntitaRegno"] | null;
            dall_ora: number;
            all_ora: number | null;
            in_corso: boolean;
            nota: string;
            contratto: components["schemas"]["Innesco"][];
        };
        VassalloPg: {
            vassallaggio_id: number;
            titolare: components["schemas"]["ChiPubblico"] | null;
            possedimenti: number;
            vassalli: components["schemas"]["VassalloPg"][];
        };
        /** @enum {string} */
        Visibilita: "nessuno" | "alcuni";
        Visione: {
            id: number;
            osservatore: components["schemas"]["VisioneOsservatore"];
            dato: components["schemas"]["VisioneDato"];
            campo: string;
            grado: number;
            nome_grado: string;
            /** @description da quando vale, in secondi dell'orologio di gioco (D592) */
            dal: number;
            /** @description fino a quando è valsa; null se il Master non l'ha tolta */
            al: number | null;
            /** @description vale adesso, al presente di chi guarda */
            vale: boolean;
            nota: string;
            at: string;
        };
        VisioneDato: {
            tipo: components["schemas"]["TipoDatoVisione"];
            id: number;
            nome: string;
        };
        VisioneOsservatore: {
            tipo: components["schemas"]["TipoOss"];
            id: number;
            nome: string;
        };
        VisioneSpiegaNuovoEsito: {
            grado: number;
            nome_grado: string;
            fonti: components["schemas"]["Fonte"][];
            campo: string;
            osservatore: components["schemas"]["EntitaNome"];
            dato: components["schemas"]["EntitaNome"];
        };
        Visto: {
            id: number;
            at: string;
            pg_id: number;
            scontro_id: number | null;
            uso_id: number | null;
            abilita_id: number | null;
            chi: components["schemas"]["VistoChi"];
            nome: string;
            descrizione: string;
            sfere: components["schemas"]["Breve"][];
        };
        VistoChi: {
            tipo?: string;
            id?: number;
            nome: string;
        };
        Vocabolari: {
            romani: string[];
            posizioni: string[];
            /** @description le posizioni sull'asse della distanza, in ordine (quelle che «sposta» muove) */
            distanze: string[];
            /** @description le unità del tempo di gioco (app/mech.py `CD_SECONDI`): minuti, ore, giorni, settimana, mesi (30 g), anni (360 g, D315) */
            unita_tempo: components["schemas"]["UnitaTempo"][];
            /** @description la regola `turno_secondi` (D461) */
            turno_secondi: number;
            /** @description D528: i numeri delle regole che i testi del client citano, per chiave (`regola`) */
            regole: {
                [key: string]: number;
            };
            /** @description D528: gli atteggiamenti di un PNG, in ordine, con il nome mostrato */
            atteggiamenti: components["schemas"]["Opzione"][];
            /** @description D522: i tipi di portatore (PG, PNG, esemplare) con il nome mostrato */
            portatori: components["schemas"]["VocabolariPortatori"][];
            /** @description i gradi e i valori di Fede dell'anteprima della potenza di un miracolo (D16, D67) */
            anteprima_potenza: components["schemas"]["VocabolariAnteprimaPotenza"];
            visione: components["schemas"]["VocabolariVisione"];
            /** @description tipo di voce → nome mostrato */
            tipi_voce: {
                [key: string]: string;
            };
            tipi_abilita: components["schemas"]["VocabolariTipiAbilita"][];
            tipi_richiesta_abilita: string[];
            organizzazioni: components["schemas"]["VocabolariOrganizzazioni"];
            comportamenti: components["schemas"]["VocabolariComportamenti"];
            /** @description le origini dei punti di una statistica, in ordine (i nomi in `RulesConfig.sources`) */
            fonti_punti: string[];
            diario: components["schemas"]["VocabolariDiario"];
            lavoro: components["schemas"]["VocabolariLavoro"];
            /** @description per ogni grado di maestria da 0 a 10, la chiave della rarità del suo colore */
            rarita_del_grado: string[];
        };
        VocabolariAnteprimaPotenza: {
            gradi: number[];
            fedi: number[];
        };
        VocabolariComportamenti: {
            dati_richiesti: {
                [key: string]: string | null;
            };
            un_solo: string[];
            ogni_tipo: components["schemas"]["VocabolariComportamentiOgniTipo"];
            flag_danno: string[];
            si_consumano: string[];
        };
        VocabolariComportamentiOgniTipo: {
            rif: string;
            per: string[];
        };
        VocabolariDiario: {
            title: number;
            body: number;
            tags: number;
            tag: number;
            attachments: number;
        };
        /**
         * @description Il lavoro dell'artigiano: che cosa cambia un pezzo, quanto due abilità si aiutano, lo stato di un lavoro, che cosa
         *     fa chi è stanco.
         */
        VocabolariLavoro: {
            effetti: components["schemas"]["Opzione"][];
            /** @description D705: che cosa può portare un materiale */
            righe_materiale: components["schemas"]["RigaMaterialeOpzione"][];
            legami: components["schemas"]["Opzione"][];
            stati: components["schemas"]["Opzione"][];
            come: components["schemas"]["Opzione"][];
            modi: components["schemas"]["Opzione"][];
            nuove: components["schemas"]["Opzione"][];
        };
        VocabolariOrganizzazioni: {
            flag: components["schemas"]["VocabolariOrganizzazioniFlag"][];
            generi_requisito: components["schemas"]["VocabolariOrganizzazioniGeneriRequisito"][];
        };
        VocabolariOrganizzazioniFlag: {
            v: string;
            nome: string;
            spiega: string;
        };
        VocabolariOrganizzazioniGeneriRequisito: {
            v: string;
            nome: string;
            tipo_voce: string | null;
        };
        VocabolariPortatori: {
            v: string;
            nome: string;
            plurale: string;
        };
        VocabolariTipiAbilita: {
            v: string;
            nome: string;
            plurale: string;
        };
        VocabolariVisione: {
            gradi: string[];
            campi: components["schemas"]["Opzione"][];
            osservatori: components["schemas"]["Opzione"][];
            dati: components["schemas"]["Opzione"][];
            /** @description i dati senza campo: grado 0 (non lo sa), 1 (sa che c'è, D596) o 3 (lo sa) */
            narrativo: string[];
            /** @description i dati che hanno i campi di `campi` */
            portatori: string[];
            /** @description le parti di un luogo (D595), ognuna con il suo grado */
            luogo: components["schemas"]["ParteLuogo"][];
        };
        Vocabolario: {
            ruoli: string[];
            eta: string[];
            razze: string[];
            regni: string[];
            insediamenti: string[];
            zone: components["schemas"]["VocabolarioZone"][];
            /** @description D515: gli stessi strati per id. */
            strati_id?: components["schemas"]["VocabolarioStratiId"];
            tipi_legame: components["schemas"]["VocabolarioTipiLegame"][];
            organizzazioni: components["schemas"]["VocabolarioOrganizzazioni"][];
            possedimenti: components["schemas"]["VocabolarioPossedimenti"][];
            pg: components["schemas"]["VocabolarioPg"][];
            png: components["schemas"]["VocabolarioPng"][];
            persone: components["schemas"]["VocabolarioPg"][];
        };
        /** @description Da dove un editor sceglie: i vocabolari chiusi e le voci del catalogo. */
        VocabolarioMod: {
            tipi: components["schemas"]["VocabolarioModTipi"][];
            bersagli: components["schemas"]["VocabolarioModBersagli"][];
            derivate: components["schemas"]["DerivataVocabolario"][];
            statistiche: components["schemas"]["VoceVocabolario"][];
            risorse: components["schemas"]["VoceVocabolario"][];
            miracoli: components["schemas"]["VocabolarioModMiracoli"][];
            /** @description Le abilità che si usano (tutte tranne le passive): fra loro si sceglie di quale cambiano gli usi per ricarica (D86). */
            abilita?: components["schemas"]["VocabolarioModAbilita"][];
            /** @description D112: ciò che un'azione legge per chi agisce (tipi di bersaglio e, fra i valori derivati, le chiavi). È solo un'informazione: l'editor avvisa quando un'abilità con una condizione d'uso cambia un valore che non è qui. */
            in_azione?: components["schemas"]["VocabolarioModInAzione"];
            /** @description Gli status fra cui scegliere per il bersaglio `intensita_status`. Se il server non li manda, l'editor li legge dal catalogo degli status. */
            status?: components["schemas"]["VocabolarioModMiracoli"][];
            /** @description D477: le etichette contro cui una riga può valere */
            etichette?: components["schemas"]["VocabolarioModMiracoli"][];
            dal_guadagno: components["schemas"]["VocabolarioModDalGuadagno"];
            /** @description D113 §5: i parametri del contributo di una statistica (fattore: di base 1; divisore: quello della formula) */
            contributo?: components["schemas"]["VocabolarioModContributo"];
        };
        VocabolarioModAbilita: {
            id: number;
            nome: string;
            tipo: string;
            archiviata: boolean;
            antenati?: number[];
        };
        VocabolarioModBersagli: {
            v: components["schemas"]["BersaglioMod"];
            nome: string;
        };
        VocabolarioModContributo: {
            parametri: components["schemas"]["VocabolarioModContributoParametri"][];
        };
        VocabolarioModContributoParametri: {
            nome: components["schemas"]["ParametroContributo"];
            predefinito: number | null;
        };
        /**
         * @description D611: ciò che dipende dal guadagno. Una riga portata da una di queste `voci` su una di queste `statistiche` (quelle
         *     con il flag `commercio`) non vale, e il `motivo` lo dice.
         */
        VocabolarioModDalGuadagno: {
            voci: number[];
            statistiche: number[];
            motivo: string;
        };
        VocabolarioModInAzione: {
            bersagli: components["schemas"]["BersaglioMod"][];
            derivate: string[];
        };
        VocabolarioModMiracoli: {
            id: number;
            nome: string;
            archiviata: boolean;
        };
        VocabolarioModTipi: {
            v: components["schemas"]["TipoMod"];
            nome: string;
        };
        VocabolarioOrganizzazioni: {
            organizzazione_id: number;
            key: string;
            nome: string;
            ranghi: components["schemas"]["VocabolarioOrganizzazioniRanghi"][];
        };
        VocabolarioOrganizzazioniRanghi: {
            rango_id: number;
            nome: string;
        };
        VocabolarioPg: {
            key: string;
            nome: string;
        };
        VocabolarioPng: {
            key: string;
            nome: string;
            ruolo: string;
        };
        VocabolarioPossedimenti: {
            possedimento_id: number;
            key: string;
            nome: string;
        };
        /**
         * @description `GET /fonti/rami/vocabolario`: le skill madri, le categorie, i tipi di fonte (stati, proposta) e le fonti, per
         *     id.
         */
        VocabolarioRami: {
            skill: components["schemas"]["VocabolarioRamiSkill"][];
            categorie: components["schemas"]["VocabolarioRamiCategorie"][];
            tipi_fonte: components["schemas"]["VocabolarioRamiTipiFonte"][];
            fonti: components["schemas"]["VocabolarioRamiFonti"][];
            regole: string[];
        };
        VocabolarioRamiCategorie: {
            categoria_id: number;
            nome: string;
        };
        VocabolarioRamiFonti: {
            tipo: components["schemas"]["TipoFonte"];
            id: number;
            nome: string;
            concede: string[];
        };
        VocabolarioRamiSkill: {
            deriva_da_id: number;
            nome: string;
            categoria_id: number | null;
            x: number;
            rami: string[];
        };
        VocabolarioRamiTipiFonte: {
            tipo: components["schemas"]["TipoFonte"];
            nome: string;
            stati: components["schemas"]["ConcessioniFonteStati"][];
            vincolata_proposta: boolean;
        };
        VocabolarioStratiId: {
            ruoli: components["schemas"]["VocabolarioStratiIdRuoli"][];
            eta: components["schemas"]["VocabolarioStratiIdEta"][];
            razze: components["schemas"]["VocabolarioStratiIdRazze"][];
            regni: components["schemas"]["VocabolarioStratiIdRegni"][];
        };
        VocabolarioStratiIdEta: {
            chiave: string;
            eta_id: number;
        };
        VocabolarioStratiIdRazze: {
            chiave: string;
            razza_id: number | null;
        };
        VocabolarioStratiIdRegni: {
            chiave: string;
            regno_id: number | null;
        };
        VocabolarioStratiIdRuoli: {
            chiave: string;
            ruolo_id: number;
        };
        VocabolarioTipiLegame: {
            tipo_id: number;
            nome: string;
        };
        VocabolarioZone: {
            zona: string;
            nome?: string | null;
        };
        /** @description Una voce dell'archivio di un'organizzazione: il testo c'è dopo averla letta (per il Master sempre). */
        VoceArchivio: {
            id: number;
            nome: string;
            campo_nome: string;
            /** @description il giorno della notizia, secondo chi l'ha depositata */
            ora: number;
            /** @description quando è stata depositata */
            saputo: number;
            da: string | null;
            letta: boolean;
            testo: string | null;
            /** @description solo per il Master */
            catena?: components["schemas"]["RicordoCatena"][];
        };
        VoceBreve: {
            id: number;
            nome: string;
        };
        VoceCalendario: {
            chiave: string;
            ora: number;
            fine: number | null;
            genere: components["schemas"]["GenereVoce"];
            /** @description il dato della visione: ciò che il Master rivela */
            dato: components["schemas"]["VoceCalendarioDato"];
            testo: string;
            entita: components["schemas"]["EntitaVoce"][];
            /** @description D387: i delta che la fonte conosce */
            delta?: components["schemas"]["DeltaVoce"][];
            /** @description detto dalla fonte: scaduto, scattato, ricorre, aperta, chiusa, rotto… */
            stato: string;
            /** @enum {string} */
            quando: "passato" | "in_corso" | "futuro";
            data: components["schemas"]["DataLetta"];
            data_fine: components["schemas"]["DataLetta"] | null;
            /** @description D695: com'è andato un blocco di routine vissuto, se chi guarda lo sa */
            esito?: components["schemas"]["EsitoRoutine"];
        };
        VoceCalendarioDato: {
            tipo: string;
            id: number;
        };
        VoceContraria: {
            lato: components["schemas"]["Lato"];
            oggetto_id: number;
            nome: string;
            quantita: number;
        };
        VoceDiAvviso: {
            id: number;
            nome: string;
            archiviato: boolean;
            tipo: string;
        };
        /** @description Scelta 3910: le voci del catalogo per allegati e ricompense, con ciò che il loro tipo dichiara. */
        VoceEditor: {
            id: number;
            nome: string;
            tipo: string;
            tipo_nome: string;
            si_da: boolean;
            quantita: boolean;
            durata: boolean;
            /** @description D284: come ricompensa la durata va scritta (uno status «finché l'origine lo mantiene») */
            durata_necessaria?: boolean;
            /** @description D342: una ricompensa può toglierla invece di darla (uno status) */
            si_toglie?: boolean;
        };
        /** @description D610, D632: una voce del guadagno, con la formula come dato. */
        VoceGuadagnoDef: {
            id: number;
            nome: string;
            descrizione: string;
            /** @description l'albero sulle grandezze del registro (app/derivate.py); vuoto = non definita (D6) */
            formula: unknown;
            /** @description la formula da leggere; vuota = non definita */
            formula_testo: string;
            /** @description la formula come un peso per grandezza; vuoto = non è una somma di pesi, si legge e si importa soltanto */
            pesi: {
                [key: string]: number;
            } | null;
            /** @description quanto indietro guarda, in secondi di tempo di gioco; vuoto = da sempre */
            periodo_s: number | null;
            abbozzo: boolean;
            archiviata: boolean;
        };
        /** @description Quanto vale una voce del guadagno per un portatore, adesso, e di che cosa è fatta. */
        VoceGuadagnoLetta: {
            id: number;
            nome: string;
            descrizione: string;
            formula_testo: string;
            /** @description quanto indietro guarda; vuoto = da sempre */
            periodo_s: number | null;
            abbozzo: boolean;
            /** @description vuoto = la voce non ha una formula (D6) */
            valore: number | null;
            /** @description ciò che la formula legge, nel periodo */
            grandezze: components["schemas"]["QuotaGuadagno"][];
            /** @description le copie vendute nel periodo che non contano: senza un valore di mercato o un costo definito */
            fuori: number;
        };
        /**
         * @description *D368: una voce che una meccanica indica**, nel vocabolario per id dell'editor (`vocab.voci`): il nome e gli
         *     altri nomi servono a mostrarla e a cercarla; `gruppo` raggruppa il menu; `abbozzo` = nata al volo, da
         *     completare.
         */
        VoceMech: {
            nome: string;
            alias?: string[];
            gruppo?: string;
            abbozzo?: boolean;
            desc?: string;
        };
        VoceOfferta: {
            id?: number;
            lato: components["schemas"]["Lato"];
            oggetto_id: number;
            nome?: string;
            quantita: number;
            dal_catalogo?: boolean;
            valore?: number | null;
            /** @description il nome della qualità, se è un'opera */
            qualita?: string | null;
            /** @description D683: solo per chi decide se accettare: le opere che può dare al posto di ciò che gli è chiesto */
            opere?: components["schemas"]["OperaAlPosto"][];
            /** @description quante copie comuni ha chi accetta; vuoto = chi legge non decide per lui */
            comuni?: number | null;
            /** @description a offerta accettata: le opere passate al posto di ciò che era chiesto */
            date_al_posto?: components["schemas"]["DataAlPosto"][];
        };
        VocePng: {
            voce: string;
            da: string;
            dove: string;
            nota: string;
        };
        VoceScambio: {
            lato: components["schemas"]["Lato"];
            oggetto_id: number;
            nome: string;
            /** @description il nome della qualità, se è un'opera (D683) */
            qualita: string | null;
            quantita: number;
            dal_catalogo: boolean;
            /** @description è una moneta: vale il cambio del regno del luogo, altrimenti la sua definizione (D605) */
            moneta: boolean;
            /** @description è una moneta con cui chi agisce paga (D615): non ha scarto; le altre monete sono merce */
            pagamento: boolean;
            valore_di_mercato: number | null;
            /** @description di una copia, con lo scarto */
            prezzo: number | null;
            totale: number | null;
        };
        VoceScelta: {
            id: number;
            nome: string;
            tipo: string;
        };
        /** @description Una voce della spiegazione di un calcolo: chi, che cosa fa, e perché è stato scartato. */
        VoceSpiegazione: {
            /** @description `effetto` è il testo («= 50»); `effetto_tipo` se è un effetto in corso o permanente (D113 §2) */
            nome: string;
            tipo: components["schemas"]["TipoMod"];
            effetto_tipo?: components["schemas"]["EffettoMod"];
            valore: number;
            effetto: string;
            origine: string | null;
            origine_id: number | null;
            parametro?: string;
            motivo?: string;
            /** @description D112: la condizione d'uso dell'abilità che porta la riga («vale usando X o un suo discendente»); vuota = sempre */
            condizione?: components["schemas"]["VoceSpiegazioneCondizione"] | null;
            /** @description la fonte che concede la passiva (D82): il bonus si legge con il nome della passiva, sotto chi lo dà */
            concessa_da?: string;
            concessa_da_id?: number | null;
            concessa_da_tipo?: string | null;
            vincolata?: boolean;
        };
        VoceSpiegazioneCondizione: {
            abilita_id: number;
            nome: string;
        };
        VoceVocabolario: {
            id: number;
            codice: string;
            nome: string;
            archiviata: boolean;
        };
        VociGuadagno: {
            id?: number;
            voci: components["schemas"]["VoceGuadagnoDef"][];
            grandezze: components["schemas"]["GrandezzaRegistro"][];
        };
        /**
         * @description Ogni tipo di voce che l'editor delle meccaniche sceglie per id (backend: `abilita.voci_editor`). Gli status
         *     hanno il loro (`status.status`, D356). `etichette` comprende le sfere e gli dei, che una meccanica usa anche
         *     come etichette.
         */
        VociMech: {
            tipi_danno: components["schemas"]["CatalogoVoci"];
            statistiche: components["schemas"]["CatalogoVoci"];
            stat_combattimento: components["schemas"]["CatalogoVoci"];
            sfere: components["schemas"]["CatalogoVoci"];
            risorse: components["schemas"]["CatalogoVoci"];
            abilita: components["schemas"]["CatalogoVoci"];
            specie: components["schemas"]["CatalogoVoci"];
            etichette: components["schemas"]["CatalogoVoci"];
            voci_guadagno: components["schemas"]["CatalogoVoci"];
        };
        Waiting: {
            /** @description D714: la copia su cui arriverà (la sua chiave nello stato, che non esce dal server) */
            oggetto?: string;
            id: string;
            /** @enum {string} */
            tipo: "reazione" | "canalizzazione" | "bomba" | "trappola";
            fonte?: string;
            attore?: string;
            /** @description `abilita` è la chiave dell'abilità, `nome` ciò che si mostra. */
            abilita: string;
            nome?: string;
            turni?: number;
            bersagli?: string[];
            /** @description D433: una canalizzazione che è il tempo di lancio di un incantesimo: l'effetto arriva alla fine, si può interrompere */
            lancio?: boolean;
            tempo_lancio?: number;
            candidati?: components["schemas"]["WaitingCandidati"][];
            uso: components["schemas"]["WaitingUso"];
            interrompibile: boolean;
            annullata?: boolean;
        };
        WaitingCandidati: {
            id: string;
            nome: string;
            abilita: string;
            nome_abilita?: string;
            bersaglio: boolean;
        };
        WaitingUso: {
            grado: number;
            efficacia: number;
            sfere: {
                [key: string]: number;
            };
            attivi: number[];
            /** @description D395: quanto dell'incantesimo va dopo il backlash (fra 0 e 1). */
            lancio?: number;
            scarto_fattore?: number;
        };
        /** @description La password provvisoria arriva una sola volta: il server conserva solo l'hash. */
        WithTemp: {
            user: components["schemas"]["AdminUser"];
            temporary_password?: string;
        };
    };
    responses: never;
    parameters: never;
    requestBodies: never;
    headers: never;
    pathItems: never;
}

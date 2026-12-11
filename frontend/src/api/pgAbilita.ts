// Le abilità dei personaggi (/api/abilita/portatori, /istanze, /particolarita; solo Master). L'istanza dice «questo
// personaggio conosce quella definizione del catalogo»: indica la definizione per id e non ne copia né il nome né la
// meccanica. Ciò che arriva qui è l'abilità effettiva, calcolata dal server a ogni lettura: la definizione più le
// particolarità dell'istanza. Le abilità di un PG arrivano anche con la sua scheda (`Character.abilita`).
import type { TipoPortatore } from "../lib/portatori";
import { request } from "./client";
import type { AbilitaNuova, TipoAbilita } from "./abilita";
import type { Mech, MechEffect } from "./mech";
import type { Modificatore, Spiegazione } from "./modificatori";
import type { FonteTratto } from "./types";

/** Ciò che una variante aggiunge alla meccanica di base: nient'altro è ammesso (lo rifiuta il server). */
export interface Aggiunta {
  v?: 1; effetti?: MechEffect[]; interazioni?: NonNullable<Mech["interazioni"]>; rider?: NonNullable<Mech["rider"]>; etichette?: string[];
}
/** L'abilità del catalogo che una specializzazione concede, come la può descrivere il server accanto all'id. */
export interface AbilitaConcessa { id?: number; nome: string; tipo?: TipoAbilita; testo?: string; mech_testo?: string }
/** Una particolarità di un'istanza. Una **variante** aggiunge qualcosa alla meccanica di base (`mech`). Una
 *  **specializzazione** (D112) non ha effetti né modificatori suoi: nasce alla chiusura di un ciclo e concede
 *  un'abilità del catalogo, passiva o attiva (`abilita_id`); il personaggio ne ha l'istanza finché la
 *  specializzazione c'è (`AbilitaConosciuta.particolarita_id`). */
export interface Particolarita {
  id: number; tipo: "variante" | "specializzazione";
  /** Com'è salvata (riferimenti) e la stessa con i nomi, da mostrare e da rimandare modificata. Vuota per una
   *  specializzazione. */
  mech: Aggiunta; mech_nomi: Aggiunta; mech_testo: string; mech_versione: number;
  grado_nascita: number; ciclo: number; concessa_da: number; concessa_da_nome: string | null;
  contesto_dio: string | null; ticket_id: number | null;
  /** D100: il percorso del nodo (la riga dell'istanza) da cui è nata, quale percorso è (da 1) e quale ciclo del nodo
   *  ha chiuso (i cicli dei percorsi in fila). */
  percorso_id?: number; percorso_n?: number; ciclo_nodo?: number;
  /** D112, solo una specializzazione: l'abilità che concede, per id; il server può dare accanto il suo nome
   *  (`abilita` come testo) o una descrizione breve (`abilita` come oggetto). */
  abilita_id?: number | null; abilita?: string | AbilitaConcessa | null;
}
/** D100: una delle righe che compongono un nodo. Un nodo padroneggiato con cui altre istanze a X si sono fuse ne ha
 *  più d'una (lui per primo); ogni altra voce ne ha una sola. */
export interface Percorso {
  id: number; n: number; grado: number; pct: number; cicli_chiusi: number; usi: number; acquisita_at: string;
  ciclo_chiuso: boolean; rami: number;
}
/** Un nodo dell'albero delle abilità di un personaggio. L'elenco arriva già ordinato: ogni radice seguita dai rami. */
export interface AbilitaConosciuta {
  /** id dell'istanza */
  id: number; abilita_id: number; parent_id: number | null; profondita: number;
  nome: string; tipo: TipoAbilita; descrizione: string; archiviata: boolean;
  categoria_id: number | null; categoria: string | null; sfere: string[]; dio: string | null; sfera: string | null;
  deriva_da_id: number | null;
  /** il grado che chiude il ciclo di questa abilità */
  x: number; grado: number; pct: number; cicli_chiusi: number; usi: number; acquisita_at: string;
  /** D100: per la stessa abilità c'è al massimo un nodo padroneggiato, più le istanze in apprendimento. Un'istanza
   *  che arriva a X si fonde con il nodo: è una voce sola. `grado_nodo` = la somma dei gradi dei suoi `percorsi`
   *  (X + X = XX; `grado` resta quello della riga, mai sopra X). `chiudi_id` = il percorso a X che deve ancora
   *  chiudere il suo ciclo (lì nasce la specializzazione), `evolve_id` = il percorso che ha un ramo da aprire.
   *  Su un ramo: `nato_da_id` = il percorso della madre da cui è nato (`parent_id` è il nodo). `genitori_ids` = i
   *  genitori della definizione (D99: una sintesi ne ha due). */
  grado_nodo?: number; percorsi?: Percorso[]; chiudi_id?: number | null; evolve_id?: number | null;
  nato_da_id?: number | null; genitori_ids?: number[];
  /** D62, D100: un personaggio può avere più voci della stessa abilità: il nodo padroneggiato e le istanze in
   *  apprendimento (chiuso un ciclo si riapprende con un'istanza nuova). `istanze` = quante ne ha, `istanza_n` = quale
   *  è questa (da 1, la più vecchia); `grado_abilita` = il grado dell'abilità: quello del nodo padroneggiato,
   *  altrimenti l'istanza più alta; `a_x` = questa riga è al grado X; `ciclo_chiuso` = ogni suo percorso ha già
   *  chiuso il suo ciclo (ha la sua specializzazione). */
  istanze: number; istanza_n: number; grado_abilita: number; a_x: boolean; ciclo_chiuso: boolean;
  /** Le letture del grado (D10, D62), solo da mostrare: l'abilità ha un'istanza al grado X; la radice del suo
   *  albero; sulle radici il grado complessivo (il grado dell'abilità di base più quello di ogni ramo). */
  padroneggiata: boolean; radice_id: number; complessivo: number | null;
  /** Le sfere e il dio della definizione, per id. */
  sfere_ids: number[]; dio_id: number | null; livello_lancio: number | null; efficacia: number | null;
  /** D418: solo gli incantesimi con un costo in Mana: ciò che si paga davvero lanciandolo (D395: sul grado) e il
   *  livello su cui si paga. */
  costo_pagato?: number; livello_costo?: number | null;
  /** Solo i miracoli con i numeri definiti: la potenza `(1 + c × (grado − 1)) × (a + b × Fede)` con la Fede di
   *  questo personaggio e il grado dell'abilità (D16, D62, D67). */
  potenza?: { a: number; b: number; c: number; fede: number; grado: number; valore: number; /** se un modificatore la tocca: il calcolo */ modificatori?: Spiegazione };
  /** Solo le skill: ha un ciclo chiuso (o lo sta chiudendo) senza ancora il suo ramo: si può proporre l'evoluzione (D2). */
  puo_evolvere?: boolean;
  /** passo 9: l'istanza c'è perché una fonte che possiede (un titolo) gliela concede in modo vincolato (D80); non si toglie a mano,
   *  si perde con la fonte */
  concessione_id?: number | null; concessa_da?: FonteTratto | null;
  /** D112: l'istanza c'è perché quella specializzazione concede l'abilità: non si toglie a mano, si perde togliendo la
   *  specializzazione. Mai insieme a `concessione_id`. */
  particolarita_id?: number | null;
  /** D112, solo una passiva: la sua condizione d'uso (vuota = vale sempre) e ciò che cambia ai numeri. */
  vale_usando?: { id: number; nome: string } | null; modificatori?: Modificatore[];
  /** D81: livello concesso e progresso personale sono due righe distinte. `livello_concesso` = il grado a cui una
   *  fonte concede adesso questa abilità (vuoto se nessuna). Sulla riga del livello concesso (`concessione_id`):
   *  `personale` = il progresso del personaggio, cioè la sua istanza personale più recente (vuoto finché non l'ha
   *  mai usata). Su un'istanza sua: `concessa_id` = l'istanza del livello concesso, se c'è, e `provvisoria` = è nata
   *  al primo uso dell'abilità concessa (finché è senza progresso se ne va con la concessione). */
  provvisoria?: boolean; livello_concesso?: number | null; concessa_id?: number | null;
  personale?: { id: number; grado: number; pct: number; usi: number; provvisoria: boolean; istanze: number } | null;
  /** D88, D89: `grado_abilita` è il grado a cui il personaggio **agisce**. `grado_proprio` = quello delle sole
   *  istanze sue (0 se non ne ha). `prestito` = una fonte la concede sopra il suo grado. `blocco` = lo status che la
   *  limita a un grado usabile (`attivo` = sotto quello che avrebbe). `progresso_rami` = su un ramo, il
   *  moltiplicatore del progresso imposto da un blocco su un'abilità da cui discende (vuoto = nessun effetto).
   *  `barra_nascosta` = finché vale un prestito o un blocco la scheda mostra il grado a cui agisce, non la barra
   *  personale: esiste e avanza, e torna visibile com'è quando finiscono. */
  grado_proprio?: number; prestito?: boolean; progresso_rami?: number | null; barra_nascosta?: boolean;
  blocco?: { grado: number; rami: number; status_id: number | null; status: string; istanza_id: number | null; attivo: boolean } | null;
  /** base più varianti */
  mech: Mech | null; mech_nomi: Mech | null; mech_testo: string; mech_base: boolean;
  varianti: Particolarita[]; specializzazioni: Particolarita[];
}
export interface Conosciute {
  portatore: { nome: string; pg_id?: number; npc_id?: number };
  abilita: AbilitaConosciuta[];
  /** l'istanza o la particolarità appena creata o modificata */
  id?: number;
  /** informazioni per il Master dopo aver dato un'abilità (non blocchi) */
  avvisi?: string[];
  tolte?: number[];
  /** la richiesta di specializzazione nata perché l'abilità è arrivata al grado X */
  richiesta_id?: number;
  /** D89: che cosa è successo dando un avanzamento */
  avanzamento?: Avanzamento;
}
/** Un avanzamento dato dal Master (D89): i punti si scrivono sull'istanza personale con il cambio fra il grado a cui
 *  il personaggio agisce e il suo grado reale. Oltre il 100% del grado X nulla si perde (D93): `flusso` = dove sono
 *  passati i punti in eccesso (l'istanza che il personaggio sta riapprendendo, o una nata adesso); `avanzo` resta 0. */
export interface FlussoOltreX { istanza_id: number; nata: boolean; punti: number; grado_prima: number; pct_prima: number; grado: number; pct: number }
export interface Avanzamento {
  istanza_id: number; punti: number; moltiplicatore: number; grado_prima: number; pct_prima: number; grado: number; pct: number;
  avanzo: number; flusso: FlussoOltreX[]; agito: number; passi: { grado: number; agito: number; cambio: number; punti: number; pct: number }[]; avvisi: string[];
}
/** Un insight (D88, D91, D92): l'avanzamento che il programma ha dato da solo quando il personaggio ha ricevuto di
 *  nuovo un'abilità che aveva già. `verso`: `ricevuto` = la aveva a un grado non inferiore, e il grado ricevuto è
 *  diventato avanzamento; `percorso` = la aveva più in basso, è salito al grado consegnato e il suo percorso è
 *  diventato avanzamento (D91). `istanza_nata` = la aveva solo a X: l'insight è su un nuovo percorso, nato per
 *  riceverlo (D92). `modificabile` = l'istanza è rimasta come l'insight l'ha lasciata: si può ancora cambiare,
 *  annullare o convertire in una nuova istanza. Per una salita (`percorso`) la scelta del giocatore è tenere
 *  separate le due istanze (D103): la sua com'era, e quella consegnata al grado consegnato, 0%. Fatta la scelta lo
 *  stato è `riappreso` e `nuova_istanza_id` è l'istanza nata. */
export interface Insight {
  id: number; pg_id: number | null; npc_id: number | null; portatore: string; istanza_id: number; abilita_id: number; abilita: string;
  fonte: string | null; fonte_tipo: string | null; grado_concesso: number; punti: number;
  grado_prima: number; pct_prima: number; grado_dopo: number; pct_dopo: number;
  stato: "applicato" | "annullato" | "riappreso"; verso: "ricevuto" | "percorso"; istanza_nata: boolean; nuova_istanza_id: number | null; creato_at: string; modificabile: boolean;
}
/** Un numero delle regole che il Master può cambiare (app/regole.py). `si_no`: vale 1 (sì) o 0 (no). `scala`: i nomi dei
 * gradi di una regola a scala (il valore è l'indice), altrimenti null. */
export interface Regola {
  chiave: string; nome: string; descrizione: string; valore: number; seed: number; min: number; max: number; si_no: boolean; scala: string[] | null;
  /** D506: le regole della scheda «Bilanciamento» (rarità delle creature, combattimento, EXP). */
  gruppo?: "bilanciamento" | null;
}
/** D419: un cambio di regola (chi, quando, prima → dopo, in quale sessione). */
export interface RegolaCambio {
  id: number; chiave: string; nome: string; prima: number | null; dopo: number; utente_id: number | null;
  utente: string | null; at: string; sessione: number; ora_gioco: number;
}

/** Un uso registrato dell'istanza (lo storico, D2): con quali nodi, con che grado, se era overcast. */
export interface UsoAbilita {
  id: number; istanza_id: number; scontro_id: number | null; turno: number | null; esito: string; at: string;
  grado: number; livello_lancio: number | null; overcast: boolean; overcast_calcolato: boolean;
  nodi: { istanza_id: number; nome: string }[];
  /** Il backlash dell'uso (D391), se l'abilità ne ha uno: null altrimenti. */
  backlash: BacklashUso | null;
}
/** Il backlash di un uso (D391): l'esito del calcolo, il d100 (null = uso registrato a mano, nessun tiro), se è
 *  avvenuto (`calcolato` = ciò che ha deciso il programma; `avvenuto` può correggerlo il Master, null = da decidere). */
export interface BacklashUso {
  punti: number; probabilita: number; gravita: number; fascia: number | null; fascia_nome: string | null;
  fattori: { tipo: string; label: string; v: number }[]; scarto: number; rischio: number;
  tiro: number | null; avvenuto: boolean | null; calcolato: boolean | null;
  /** D421: la vita che il backlash ha tolto a chi ha lanciato. */
  danno_applicato?: number;
  /** D421: ciò che l'ultima correzione del Master ha cambiato (la vita) e ciò che resta da fare a mano. */
  correzione?: { vita: number; lancio: number; da_fare: string | null };
}
export interface StoricoUsi { istanza_id: number; usi: UsoAbilita[]; complessivo: number; padroneggiata: boolean }

/** Il corpo di una specializzazione (D112): l'abilità che concede, scelta dal catalogo oppure creata lì. */
export interface Specializza { abilita_id?: number | null; nuova?: AbilitaNuova | null; contesto_dio?: string | null }

export const pgAbilitaApi = {
  /** Lo storico d'uso di un'istanza, dal più recente (solo Master). */
  usi: (istanza: number) => request<StoricoUsi>("GET", `/abilita/istanze/${istanza}/usi`),
  /** Lo stesso per il giocatore, del suo PG: gli usi come li può leggere lui (nessun fattore del backlash, nessun bersaglio). */
  usiPg: (pg: number, istanza: number) => request<{ istanza_id: number; usi: UsoAbilita[] }>("GET", `/characters/${pg}/abilita/${istanza}/usi`),
  /** Il Master toglie o rimette l'overcast di un uso dopo il lancio (D30). */
  overcast: (uso: number, overcast: boolean) => request<{ uso: UsoAbilita }>("PATCH", `/abilita/usi/${uso}`, { overcast }),
  /** Il Master dice se il backlash di un uso è avvenuto (D391): il registro, non applica né toglie lo status. */
  backlashAvvenuto: (uso: number, avvenuto: boolean) => request<{ uso: UsoAbilita }>("PATCH", `/abilita/usi/${uso}`, { backlash_avvenuto: avvenuto }),
  di: (tipo: TipoPortatore, id: number) => request<Conosciute>("GET", `/abilita/portatori/${tipo}/${id}`),
  /** Dà un'abilità del catalogo. Se nel catalogo deriva da una skill che il personaggio conosce, apre il ramo. */
  dai: (tipo: TipoPortatore, id: number, body: { abilita_id: number; grado?: number; pct?: number }) =>
    request<Conosciute>("POST", `/abilita/portatori/${tipo}/${id}`, body),
  imposta: (istanza: number, body: { grado?: number; pct?: number; cicli_chiusi?: number }) =>
    request<Conosciute>("PATCH", `/abilita/istanze/${istanza}`, body),
  /** D81: l'istanza personale di un'abilità concessa, quella su cui il Master alza il progresso. Se non c'è ancora
   *  nasce adesso allo 0%, come al primo uso. `id` nella risposta è l'istanza personale. */
  personale: (istanza: number) => request<Conosciute>("POST", `/abilita/istanze/${istanza}/personale`),
  /** D89: dà un avanzamento in punti percentuali. Il server applica il cambio (prestito, blocco, rami); indicando il
   *  livello concesso avanza l'istanza personale, che nasce se manca. */
  avanza: (istanza: number, punti: number) => request<Conosciute>("POST", `/abilita/istanze/${istanza}/avanza`, { punti }),
  /** Torna ai fondamentali (D62): nasce una nuova istanza della stessa abilità, al grado I. Il Master, per PG e PNG. */
  riapprendi: (istanza: number) => request<Conosciute>("POST", `/abilita/istanze/${istanza}/riapprendi`),
  /** Lo stesso dalla scheda del PG: il suo giocatore (o il Master). Ritorna la scheda aggiornata. */
  riapprendiPg: (pg: number, istanza: number) =>
    request<{ character: { abilita: AbilitaConosciuta[] }; istanza_id: number }>("POST", `/characters/${pg}/abilita/${istanza}/riapprendi`),
  rimuovi: (istanza: number, rami = false) => request<Conosciute>("DELETE", `/abilita/istanze/${istanza}${rami ? "?rami=true" : ""}`),
  variante: (istanza: number, body: { mech: Aggiunta; contesto_dio?: string | null }) =>
    request<Conosciute>("POST", `/abilita/istanze/${istanza}/varianti`, body),
  /** D112: chiude il ciclo con una specializzazione che concede un'abilità. `abilita_id` = un'abilità del catalogo,
   *  passiva o attiva; oppure `nuova` = «crea e concedi»: l'abilità nasce nel catalogo e viene concessa, in una sola
   *  richiesta. Mai tutti e due. */
  specializza: (istanza: number, body: Specializza) =>
    request<Conosciute>("POST", `/abilita/istanze/${istanza}/specializzazioni`, body),
  /** Solo le varianti si riscrivono: l'abilità che una specializzazione concede si modifica nel catalogo. */
  modificaParticolarita: (id: number, body: { mech?: Aggiunta; contesto_dio?: string | null }) =>
    request<Conosciute>("PATCH", `/abilita/particolarita/${id}`, body),
  rimuoviParticolarita: (id: number) => request<Conosciute>("DELETE", `/abilita/particolarita/${id}`),
};

/** Gli insight (D88) e i numeri delle regole (D88, D89). */
export const insightApi = {
  /** Il Master: gli insight applicati, dal più recente. */
  elenco: () => request<{ insight: Insight[] }>("GET", "/insight"),
  /** Il Master cambia quanto vale: punti maturati al grado ricevuto (100 = ciò che il programma dà). */
  modifica: (id: number, punti: number) => request<{ insight: Insight }>("PATCH", `/insight/${id}`, { punti }),
  annulla: (id: number) => request<{ insight: Insight }>("POST", `/insight/${id}/annulla`),
  /** Al posto dell'insight il personaggio riapprende l'abilità da zero (D62): il giocatore per il suo PG, o il Master. */
  riapprendi: (pg: number, id: number) => request<{ istanza_id: number }>("POST", `/characters/${pg}/insight/${id}/riapprendi`),
  /** D103: al posto della salita il personaggio tiene separate le due istanze: la sua torna com'era, e quella
   *  consegnata nasce al grado consegnato, 0%. Il giocatore per il suo PG, o il Master. */
  separa: (pg: number, id: number) => request<{ istanza_id: number }>("POST", `/characters/${pg}/insight/${id}/separa`),
  regole: () => request<{ regole: Regola[] }>("GET", "/regole"),
  /** D419: ritorna solo la regola cambiata; il cambio lascia la sua traccia. */
  imposta: (chiave: string, valore: number) => request<{ regola: Regola }>("PUT", `/regole/${chiave}`, { valore }),
  /** D419: i cambi di regola, dal più recente (con `sessione`: solo quelli di quella sessione). */
  storia: (sessione?: number) =>
    request<{ cambi: RegolaCambio[] }>("GET", `/regole/storia${sessione != null ? `?sessione=${sessione}` : ""}`),
};

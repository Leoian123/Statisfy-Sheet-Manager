// Scontri sulla plancia (/api/scontri): stato del motore di combattimento del backend (app/engine.py).
import { request } from "./client";
import type { MechActionSlot, MechCost, MechDuration, MechKind, MechTarget, MechTiming } from "./mech";
import type { ResourceLook } from "./types";
import type { SpecieProposta } from "../lib/bestiario";
import type { Definizione } from "./improvvisati";

export type Side = "alleati" | "nemici";

export interface ActiveStatus {
  nome: string; polarita: "buono" | "cattivo"; stack: number; turni: number; valore: number; stat: string; fonte: string;
  mod: Record<string, boolean>;
  /** Definizione del catalogo degli status; null = etichetta senza meccanica, non nel catalogo. */
  status_id?: number | null;
  /** Secondi rimanenti (`turni` è la stessa durata in turni); null = finché non viene rimosso. */
  durata_s?: number | null;
  /** Id dell'istanza salvata sul portatore (PG e creature); assente per etichette ed evocazioni. */
  istanza?: number;
  /** Il giocatore non lo vede: arriva solo al Master (ai giocatori il server non lo manda). */
  nascosto?: boolean;
  /** D124: dura «finché l'origine lo mantiene». `cb` = il combattente che lo mantiene (se è nello scontro), `chi` = il
   *  portatore salvato ({pg_id: 3}), `chiave` = l'abilità con cui lo mantiene (la sua chiave nello scontro). */
  finche_origine?: { cb?: string; chi?: Record<string, number>; chiave?: string };
  /** D503: ciò che fa, in numeri, dai modificatori del catalogo («DEX −5») */
  effetti?: string[];
  /** D503: la durata che resta come la dice la plancia («60 min», «3 turni») */
  durata?: string;
}
/** Correzione del Master su un combattente. Uno status salvato si toglie con l'id dell'istanza; il testo mostrato
 *  serve solo per etichette ed evocazioni. */
/** D502: lo status che il Master mette dal segnalino: vuota la durata = quella suggerita dallo status. */
export interface StatusScontro { status: number; durata_s?: number; perenne?: boolean; stack?: number; valore?: number; visibile?: boolean }
export interface AdjustPatch { hp?: number; mp?: number; sp?: number; remove_status?: string; rimuovi_istanza?: number; vivo?: boolean;
  /** D433: interrompe il lancio in corso del combattente */
  interrompi?: boolean }
/** Un nodo dell'albero fra cui si sceglie il paradigma (D10): un'istanza del catalogo che il personaggio conosce. */
export interface ParadigmNode {
  id: number; abilita_id: number; nome: string; parent_id: number | null; profondita: number;
  /** `grado` = quello con cui l'abilità si usa scegliendo il nodo: con più istanze della stessa abilità (D62) la
   *  somma di quelle a X, altrimenti la più alta. `grado_istanza` = quello di questa sola istanza. */
  grado: number; x: number; padroneggiato: boolean;
  grado_istanza?: number; istanze?: number; istanza_n?: number;
  /** D81: il nodo è il livello concesso da una fonte, non un'istanza del personaggio */
  concessa?: boolean;
  /** D428: il grado con cui il nodo agisce, ereditato dagli antenati padroneggiati (Spada X + Iaido I → X; si somma
   *  solo quando anche il nodo è a X: XX). */
  grado_agito?: number;
}
/** Un albero del paradigma: quello della skill, oppure quello della conoscenza di una sfera dell'incantesimo.
 *  `radice_id` null = il personaggio non ha studiato quella sfera (lancia lo stesso, con grado 0). */
export interface ParadigmTree {
  sfera_id: number | null; sfera: string | null; radice_id: number | null; nodi: ParadigmNode[];
  predefinito: number[]; complessivo: number;
}
export interface CombatAbility {
  /** La chiave con cui l'abilità si indica al server: `ist:<id>` per quelle del catalogo, il nome per l'attacco base. */
  id: string;
  /** La chiave con cui si leggono ricarica e usi dell'abilità (D86): è dell'abilità, la stessa per tutte le sue
   *  istanze (`voce:<id>`). Per ciò che non viene dal catalogo coincide con `id`. */
  uso?: string;
  /** L'istanza del catalogo (`pg_abilita`); null per l'attacco base e le passive di talenti e titoli. */
  istanza_id?: number | null; abilita_id?: number | null;
  /** Gli alberi fra cui scegliere il nodo con cui eseguirla (solo le abilità del catalogo). */
  paradigma?: ParadigmTree[];
  /** Il livello di lancio dell'incantesimo, se il catalogo lo indica: sotto quel grado il lancio è overcast. */
  livello_lancio?: number | null;
  nome: string; grado: number | null; tipo: MechKind; timing: MechTiming; azione: MechActionSlot; durata: MechDuration;
  etichette: string[]; costi: MechCost[]; cd: { valore: number; unita: string }; bersaglio: MechTarget | null;
  /** Solo per chi ha una ricarica (D86, D96): quante volte si usa per ricarica e quante ne restano adesso. La
   *  ricarica parte dal primo uso; finché restano usi l'abilità si usa anche mentre scorre. */
  usi_per_ricarica?: number; usi_disponibili?: number;
  descrizione: string; base: boolean;
  /** Senza meccanica: si paga il costo e l'effetto (testo) lo applica il Master */
  testo?: boolean;
  /** D506: l'uso di un oggetto (si fa dal comando «Oggetti»: costa l'azione e la copia, non il Mana). */
  oggetto?: boolean;
}
/** Una risorsa posseduta da un combattente. Per le tre di sistema il valore sta nei campi `hp`/`mp`/`sp` del
 *  combattente (`campo`); per le altre qui, in `att` e `max`. `regen` = quanto recupera a fine turno. */
export interface CombatantResource {
  id: number; codice: string; nome: string; colore: string; campo: "hp" | "mp" | "sp" | null;
  aspetto?: ResourceLook;
  att?: number; max?: number; regen: { ogni: number; quanto: number } | null;
}
export interface ResourceGauge { codice: string; nome: string; colore: string; cur: number; max: number; aspetto?: ResourceLook }

/** Le risorse di un combattente con valore e massimo, nell'ordine del catalogo. Chi non ha l'elenco (creature ed
 *  evocazioni) ha solo i tre campi di sistema. */
export function combatantResources(c: Combatant): ResourceGauge[] {
  const own = Object.values(c.risorse ?? {});
  // D354: una risorsa di cui chi guarda non vede il valore (null) non ha barra
  if (!own.length) {
    const tre = [
      { codice: "HP", nome: "Vita", colore: "var(--hp)", cur: c.hp, max: c.hp_max },
      { codice: "MP", nome: "Mana", colore: "var(--mp)", cur: c.mp, max: c.mp_max },
      { codice: "SP", nome: "Stamina", colore: "var(--sp)", cur: c.sp, max: c.sp_max },
    ];
    return tre.filter((g): g is ResourceGauge => g.cur != null && g.max != null);
  }
  return own.filter((r) => !r.campo || c[r.campo] != null).sort((a, b) => a.id - b.id).map((r) => ({
    codice: r.codice, nome: r.nome, colore: r.colore, aspetto: r.aspetto,
    cur: Number(r.campo ? c[r.campo] : r.att ?? 0), max: Number(r.campo ? c[`${r.campo}_max`] : r.max ?? 0),
  }));
}

/** D371: quanto è piena, a occhio, la barra della vita di chi si vede solo a parole (se il server non dà `vita_pct`). */
const PCT_A_PAROLE: Record<string, number> = { Illeso: 100, Ferito: 70, "Gravemente ferito": 25, "A terra": 0 };

/** La vita in percentuale per la barra: esatta se chi guarda la vede, altrimenti a occhio dalla fascia (D354, D506). */
export function vitaPct(c: Combatant): number {
  if (c.hp != null && c.hp_max != null) return c.hp_max > 0 ? Math.max(0, Math.min(100, (c.hp / c.hp_max) * 100)) : 0;
  if (c.vita_pct != null) return c.vita_pct;
  return PCT_A_PAROLE[c.stato_vita ?? ""] ?? 0;
}

/** La vita come la legge chi guarda: «HP 30/120», oppure a parole, oppure «?» (D354, D371). */
export function vitaTesto(c: Combatant, fmt: (n: number) => string = String): string {
  if (c.hp != null) return `HP ${fmt(c.hp)}${c.hp_max != null ? `/${fmt(c.hp_max)}` : ""}`;
  return c.stato_vita ?? "Vita sconosciuta";
}

/** Valore attuale della risorsa con quel codice (quello scritto nel costo di un'abilità); 0 se non la possiede. */
export function resourceValue(c: Combatant, codice: string): number {
  return combatantResources(c).find((r) => r.codice === codice)?.cur ?? 0;
}

export interface Combatant {
  id: string; nome: string; rif: string; lato: Side; vivo: boolean; tipo: string; taglia: string;
  /** L'esemplare salvato dietro una creatura (D224); null per PG, PNG, evocazioni e voci. */
  creatura_id?: number | null;
  /** D354: null = chi guarda non ne vede il valore (della vita, al minimo, vede `stato_vita`). */
  hp: number | null; hp_max: number | null; mp: number | null; mp_max: number | null; sp: number | null; sp_max: number | null;
  /** D371: la vita a parole (Illeso, Ferito, Gravemente ferito, A terra), per chi non la vede esatta. */
  stato_vita?: string;
  /** D506: la barra a occhio (il mezzo della fascia della vita, dati del Master) per chi non vede i numeri. */
  vita_pct?: number;
  /** D354: i gradi (0 nulla … 4 intero) con cui chi guarda vede ogni campo; assente = vede tutto (il Master). */
  vista?: Record<string, number>;
  /** Le risorse che possiede, per id del catalogo (i PG; creature ed evocazioni di oggi non ne hanno). */
  risorse?: Record<string, CombatantResource>;
  stat: Record<string, number>; posizione: string; iniziativa?: number | null;
  /** D503: il d20 del tiro d'iniziativa (il totale è `iniziativa`); assente per chi non l'ha tirato (un pet) */
  iniziativa_dado?: number | null;
  status: ActiveStatus[]; cooldown: Record<string, number>; usi: Record<string, number>;
  /** D73: le ricariche in tempo di gioco (ore, giorni, mesi, anni), per chiave d'uso dell'abilità: i secondi che mancano. */
  ricarica_lunga?: Record<string, number>;
  /** D96: gli usi già fatti nella ricarica che sta scorrendo, per chiave d'uso; quando finisce tornano tutti. */
  usi_ricarica?: Record<string, number>;
  /** `abilita` è la chiave dell'abilità, `nome` ciò che si mostra. */
  mantenuti: { abilita: string; nome?: string; turni: number; bersagli: string[]; resta: number }[];
  azioni: { principale: number; bonus: number; reazione: number };
  abilita: CombatAbility[]; evocazione?: { fonte: string; turni: number };
  /** D437: può scegliere il grado a cui lanciare (fino al proprio); D439: può improvvisare una reazione. Capacità concesse. */
  frazionamento?: boolean; reazione_improvvisata?: boolean;
  /** D126: è uscito dallo scontro (fuga o uscita): non è più nell'ordine dei turni né insieme agli altri */
  uscito?: boolean;
  /** D348: un pet in campo, l'id del suo padrone nello stato (lo comanda il giocatore del padrone). */
  padrone?: string;
}
/** D375: i pet che un PG può chiamare in campo. `limite` = la derivata «Pet in campo»; `in_campo` = quanti, vivi, ci sono. */
export interface PetDelPg {
  limite: number; in_campo: number;
  pet: { id: number; nome: string; livello: number; viva: boolean; cid: string | null; in_campo: boolean }[];
}
export interface Waiting {
  id: string; tipo: "reazione" | "canalizzazione" | "bomba" | "trappola"; fonte?: string; attore?: string;
  /** `abilita` è la chiave dell'abilità, `nome` ciò che si mostra. */
  abilita: string; nome?: string; turni?: number; bersagli?: string[];
  /** D433: una canalizzazione che è il tempo di lancio di un incantesimo: l'effetto arriva alla fine, si può interrompere */
  lancio?: boolean; tempo_lancio?: number;
  candidati?: { id: string; nome: string; abilita: string; nome_abilita?: string; bersaglio: boolean }[];
}
export interface LogLine { r: number; t: string; k: string }
export interface BattleState {
  round: number; turno: number; ordine: string[]; combattenti: Record<string, Combatant>;
  campo: { nome: string; turni: number; fonte: string; lato: Side }[]; in_attesa: Waiting[]; registro: LogLine[];
}
export interface BattleResult {
  esito: "ok" | "reazione"; eventi: LogLine[]; passi: string[]; tiri: Record<string, number>; finestra?: Waiting | null;
}
export interface Battle {
  id: number; name: string; version: number; active: boolean; encounter_id: number | null; state: BattleState;
  mine: string[]; master: boolean; can_undo: boolean; result?: BattleResult;
  /** D354: il combattente (un PG del giocatore) con cui guarda; null per il Master o per chi non ha PG nello scontro. */
  come?: string | null;
  /** D354 passo 5: il PG con cui il Master guarda («guarda come»), se ne ha scelto uno */
  guarda_come?: { id: number; nome: string } | null;
  /** Se chi guarda può dare i propri tiri (il Master sempre, un giocatore se la regola «Dadi del tavolo» è sì). */
  tiri_a_mano: boolean;
  /** D375: per id del padrone nello stato, i pet dei PG di chi legge (il Master: di tutti). */
  pet?: Record<string, PetDelPg>;
}
export interface RollRequestSpec { key: string; tipo: "d100" | "valore"; label: string; min: number; max: number; soglia: number | null }
/** Il paradigma verificato dal server per l'anteprima: i gradi per albero e l'overcast (D10, D30). */
export interface ParadigmCheck {
  alberi: { sfera_id: number | null; sfera: string | null; nodi: number[]; nomi: string[]; grado: number }[];
  grado: number; efficacia: number; livello_lancio: number | null; overcast: boolean; note: string[];
}
export interface BattlePreview {
  paradigma?: ParadigmCheck | null;
  passi: string[]; richieste: RollRequestSpec[]; stima: Record<string, Record<string, [number, number]>>;
  eventi: LogLine[]; reazioni: { id: string; nome: string; abilita: string; nome_abilita?: string; bersaglio: boolean }[];
  /** D506: per bersaglio, la probabilità di colpirlo (la soglia del d100 del motore), sempre accanto al danno. */
  colpire?: Record<string, number>;
}
export interface BattleCandidates {
  encounters: { id: number; name: string; summary: string; party: number[]; creatures: number }[];
  /** `status` = ciò che il PG ha già addosso, con la durata che resta: entra nello scontro con lui */
  characters: {
    id: number; name: string; level: number; classe: string; abilities: number;
    /** D406: al tavolo in questa sessione (vero anche se la sessione non lo dice) */
    presente?: boolean;
    status?: { id: number; nome: string; polarita: "buono" | "cattivo"; durata_s: number | null; turni: number; stack: number; visibile: boolean }[];
  }[];
  /** D68: ciò che ogni specie del Bestiario propone a una riga di creature, e la scala delle rarità */
  bestiario: SpecieProposta[];
  rarita: { chiave: string; nome: string; grado: number }[];
  /** D508: i PNG dell'archivio, che entrano per id con la loro scheda */
  npcs?: { id: number; name: string; level: number }[];
}
/** D508: un PNG dell'archivio che entra nello scontro, dalla parte indicata. */
export interface PngScontro { id: number; lato: "alleati" | "nemici" }
/** `creatura_id` = la specie del Bestiario; `rarity` = la chiave della rarità. Livello e rarità valgono per questi esemplari. */
export interface ManualCreature { name: string; count: number; level: number; rarity: string; size?: string; creatura_id?: number | null }

const enc = encodeURIComponent;
/** D437: il grado di lancio va nel corpo solo se scelto (il server lo vuole solo da chi ha il frazionamento). */
export const conGrado = (grado_lancio: number | null | undefined): { grado_lancio?: number } =>
  grado_lancio != null ? { grado_lancio } : {};

/** D408: una riga dell'EXP che la chiusura dà a un PG (ricalcolata sul suo livello). */
export interface RigaExp {
  pg_id: number; nome: string; livello: number; exp_pct: number; piena: number; pct: number;
  livello_dopo: number; exp_dopo: number; saliti: number;
}
export interface NemicoChiusura {
  cid: string; nome: string; livello: number; rarita: string; sconfitto: boolean; uscito: boolean;
  creatura_id: number | null; contato: boolean; inerme: boolean;
  /** D506: privo di sensi alla chiusura (parte «catturato») */
  privo_di_sensi?: boolean;
  /** D506: come è finito; il Master lo cambia. Catturato e arreso valgono come abbattuto, fuggito 0 EXP. */
  esito?: EsitoNemico | null;
}
/** D506: come è finito un nemico nello scontro. */
export type EsitoNemico = "abbattuto" | "catturato" | "arreso" | "fuggito";
export const ESITI_NEMICO: { v: EsitoNemico; t: string }[] = [
  { v: "abbattuto", t: "Abbattuto" }, { v: "catturato", t: "Catturato" }, { v: "arreso", t: "Si è arreso" }, { v: "fuggito", t: "Fuggito" },
];
export interface BottinoDisponibile {
  istanza_id: number; oggetto_id: number; nome: string; quantita: number; da: { cid: string; nome: string; creatura_id: number };
}
/** D408: ciò che la chiusura di uno scontro darebbe (GET /api/scontri/{id}/ricompense). */
export interface AnteprimaRicompense {
  scontro_id: number; nome: string; attivo: boolean; gia_assegnate: boolean; exp_gia_data: boolean;
  modo: "intera" | "divisa"; nemici: NemicoChiusura[]; exp: RigaExp[]; bottino: BottinoDisponibile[];
  destinatari: { id: number; nome: string }[];
}
export interface RigaBottino { a: number; istanza_id?: number; oggetto_id?: number; quantita?: number | null }
export interface CorpoRicompense {
  modo: "intera" | "divisa"; exp: boolean; nemici?: { cid: string; inerme: boolean; esito?: EsitoNemico }[]; pg_ids?: number[]; bottino: RigaBottino[];
}
export interface EsitoRicompense {
  exp: RigaExp[]; bottino: { pg_id: number; nome: string; oggetto_id: number; oggetto: string; quantita: number }[]; messaggi: string[];
}

export const ricompenseApi = {
  anteprima: (id: number, modo: "intera" | "divisa" = "intera") =>
    request<AnteprimaRicompense>("GET", `/scontri/${enc(id)}/ricompense?modo=${modo}`),
  assegna: (id: number, body: CorpoRicompense) => request<EsitoRicompense>("POST", `/scontri/${enc(id)}/ricompense`, body),
};

export const battleApi = {
  /** `come` (D354): il combattente con cui guarda il giocatore (uno dei suoi PG). `guardaPg` (solo il Master, passo 5):
   *  lo scontro come lo vede quel PG («guarda come»). */
  active: (come?: string | null, guardaPg?: number | null) => {
    const q = [come ? `come=${encodeURIComponent(come)}` : "", guardaPg != null ? `guarda_pg=${guardaPg}` : ""].filter(Boolean).join("&");
    return request<{ scontro: Battle | null }>("GET", `/scontri/attivo${q ? `?${q}` : ""}`);
  },
  candidates: () => request<BattleCandidates>("GET", "/scontri/candidati"),
  start: (body: { name?: string; encounter_id?: number | null; pg_ids?: number[]; creature?: ManualCreature[]; png?: PngScontro[]; tutti?: boolean }) =>
    request<Battle>("POST", "/scontri", body),
  /** `abilita` = la chiave (`CombatAbility.id`); `nodi` = il paradigma scelto (vuoto = predefinito). */
  /** `grado_lancio` (D437): il grado a cui lanciare, per chi ha il frazionamento; null = il proprio. */
  /** `stordire` (D506): il colpo che porterebbe a 0 lascia il bersaglio a 0, privo di sensi. */
  preview: (id: number, attore: string, abilita: string, bersagli: string[], nodi: number[] = [], grado_lancio: number | null = null,
            stordire = false) =>
    request<BattlePreview>("POST", `/scontri/${enc(id)}/anteprima`,
      { attore, abilita, bersagli, nodi, ...conGrado(grado_lancio), ...(stordire ? { stordire } : {}) }),
  act: (id: number, version: number, attore: string, abilita: string, bersagli: string[],
        tiri: Record<string, number> = {}, forza = false, nodi: number[] = [], grado_lancio: number | null = null, stordire = false) =>
    request<Battle>("POST", `/scontri/${enc(id)}/azione`,
      { version, attore, abilita, bersagli, tiri, forza, nodi, ...conGrado(grado_lancio), ...(stordire ? { stordire } : {}) }),
  /** D401: un incantesimo dato al momento, al posto di `abilita`. L'anteprima è di tutti; l'azione la fa il Master. */
  previewImp: (id: number, attore: string, improvvisato: Definizione, bersagli: string[]) =>
    request<BattlePreview>("POST", `/scontri/${enc(id)}/anteprima`, { attore, improvvisato, bersagli }),
  actImp: (id: number, version: number, attore: string, improvvisato: Definizione, bersagli: string[],
           tiri: Record<string, number> = {}, forza = false) =>
    request<Battle>("POST", `/scontri/${enc(id)}/azione`, { version, attore, improvvisato, bersagli, tiri, forza }),
  react: (id: number, version: number, finestra: string, attore: string | null, abilita: string | null, bersagli: string[] = []) =>
    request<Battle>("POST", `/scontri/${enc(id)}/reazione`, attore ? { version, finestra, attore, abilita, bersagli } : { version, finestra }),
  stopMaintained: (id: number, version: number, attore: string, abilita: string) =>
    request<Battle>("POST", `/scontri/${enc(id)}/mantenuto/stop`, { version, attore, abilita }),
  /** D124: il combattente smette volontariamente di mantenere gli status di una sua abilità (`abilita` = la chiave) */
  smetti: (id: number, version: number, attore: string, abilita: string) =>
    request<Battle>("POST", `/scontri/${enc(id)}/mantenuti/smetti`, { version, attore, abilita }),
  /** D126: il Master fa uscire un combattente dallo scontro (fuga o uscita) */
  esce: (id: number, version: number, cid: string) =>
    request<Battle>("POST", `/scontri/${enc(id)}/combattenti/${enc(cid)}/esce`, { version }),
  /** D375: chiamare in campo un pet (nel turno del padrone, con l'azione bonus; il Master sempre, `oltre` il limite) */
  chiamaPet: (id: number, version: number, padrone: string, esemplareId: number, oltre = false) =>
    request<Battle>("POST", `/scontri/${enc(id)}/pet/chiama`, { version, padrone, esemplare_id: esemplareId, oltre }),
  /** D375: ritirare un pet dal campo (si può richiamare) */
  ritiraPet: (id: number, version: number, padrone: string, cid: string) =>
    request<Battle>("POST", `/scontri/${enc(id)}/pet/ritira`, { version, padrone, cid }),
  endTurn: (id: number, version: number) => request<Battle>("POST", `/scontri/${enc(id)}/fine-turno`, { version }),
  adjust: (id: number, version: number, cid: string, patch: AdjustPatch) =>
    request<Battle>("POST", `/scontri/${enc(id)}/combattenti/${enc(cid)}`, { version, ...patch }),
  /** D502: il Master mette uno status a un combattente (PG, PNG, esemplare), con le regole di /status */
  mettiStatus: (id: number, version: number, cid: string, body: StatusScontro) =>
    request<Battle>("POST", `/scontri/${enc(id)}/combattenti/${enc(cid)}/status`, { version, ...body }),
  /** Il Master aggiunge creature (a mano o da un incontro) o PG a uno scontro in corso. */
  add: (id: number, version: number, body: { creature?: ManualCreature[]; encounter_id?: number | null; pg_ids?: number[]; png?: PngScontro[] }) =>
    request<Battle>("POST", `/scontri/${enc(id)}/aggiungi`, { version, ...body }),
  /** D508: il Master fa di un esemplare un PNG dell'archivio, con tutto ciò che ha; l'esemplare esce dall'incontro. */
  diventaPng: (id: number, version: number, cid: string, nome?: string) =>
    request<Battle & { npc_id: number; note: string[] }>("POST", `/scontri/${enc(id)}/combattenti/${enc(cid)}/diventa-png`,
      { version, ...(nome ? { nome } : {}) }),
  undo: (id: number, version: number) => request<Battle>("POST", `/scontri/${enc(id)}/annulla`, { version }),
  close: (id: number, version: number) => request<Battle>("POST", `/scontri/${enc(id)}/chiudi`, { version }),
};

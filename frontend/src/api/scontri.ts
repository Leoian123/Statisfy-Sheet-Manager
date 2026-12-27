// Scontri sulla plancia (/api/scontri): stato del motore di combattimento del backend (app/engine.py).
import type { Risposte } from "./generated/tipi";
import { request } from "./client";
import type { ResourceLook } from "./types";
import type { Definizione } from "./improvvisati";
import type { ApreCorpo } from "./studio";

export type Side = Risposte["Side"];
export type ActiveStatus = Risposte["ActiveStatus"];
/** Correzione del Master su un combattente. Uno status salvato si toglie con l'id dell'istanza; il testo mostrato
 *  serve solo per etichette ed evocazioni. */
/** D502: lo status che il Master mette dal segnalino: vuota la durata = quella suggerita dallo status. */
export interface StatusScontro { status: number; durata_s?: number; perenne?: boolean; stack?: number; valore?: number; visibile?: boolean }
export interface AdjustPatch { /** D550: facoltativo, il registro lo mostra */ motivo?: string; hp?: number; mp?: number; sp?: number; remove_status?: string; rimuovi_istanza?: number;
  /** «Rialza»: solo vero. Chi cade lo dice la vita a 0; «A terra» è uno status (D559) */
  vivo?: true;
  /** D433: interrompe il lancio in corso del combattente */
  interrompi?: boolean }
export type ParadigmNode = Risposte["ParadigmNode"];
export type ParadigmTree = Risposte["ParadigmTree"];
export type CombatAbility = Risposte["CombatAbility"];
export type CombatantResource = Risposte["CombatantResource"];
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

/** La vita in percentuale per la barra: esatta se chi guarda la vede, altrimenti a occhio dalla fascia (D354, D506).
 *  La barra a occhio la calcola solo il server (`vita_pct`, dalle fasce del Master): qui nessuna copia delle fasce
 *  (B6 della mappa A001). Chi non vede nulla della vita ha la barra vuota. */
export function vitaPct(c: Combatant): number {
  if (c.hp != null && c.hp_max != null) return c.hp_max > 0 ? Math.max(0, Math.min(100, (c.hp / c.hp_max) * 100)) : 0;
  return c.vita_pct ?? 0;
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

export type Combatant = Risposte["Combatant"];
export type PetDelPg = Risposte["PetDelPg"];
export type Waiting = Risposte["Waiting"];
export type LogLine = Risposte["LogLine"];
export type BattleState = Risposte["BattleState"];
export type BattleResult = Risposte["BattleResult"];
export type Battle = Risposte["Battle"];
export type RollRequestSpec = Risposte["RollRequestSpec"];
export type ParadigmCheck = Risposte["ParadigmCheck"];
export type BattlePreview = Risposte["BattlePreview"];
export type BattleTargets = Risposte["BattleTargets"];
export type BattleCandidates = Risposte["BattleCandidates"];
/** D508: un PNG dell'archivio che entra nello scontro, dalla parte indicata. */
export interface PngScontro { id: number; lato: "alleati" | "nemici" }
/** `creatura_id` = la specie del Bestiario; `rarity` = la chiave della rarità. Livello e rarità valgono per questi esemplari. */
export interface ManualCreature { name: string; count: number; level: number; rarity: string; size?: string; creatura_id?: number | null }

const enc = encodeURIComponent;
/** D437: il grado di lancio va nel corpo solo se scelto (il server lo vuole solo da chi ha il frazionamento). */
export const conGrado = (grado_lancio: number | null | undefined): { grado_lancio?: number } =>
  grado_lancio != null ? { grado_lancio } : {};
const conOggetto = (oggetto: number | null | undefined): { oggetto?: number } => (oggetto != null ? { oggetto } : {});

export type RigaExp = Risposte["RigaExp"];
export type NemicoChiusura = Risposte["NemicoChiusura"];
export type EsitoNemico = Risposte["EsitoNemico"];
export type BottinoDisponibile = Risposte["BottinoDisponibile"];
export type AnteprimaRicompense = Risposte["AnteprimaRicompense"];
export interface RigaBottino { a: number; istanza_id?: number; oggetto_id?: number; quantita?: number | null }
export interface CorpoRicompense {
  modo: "intera" | "divisa"; exp: boolean; nemici?: { cid: string; inerme: boolean; esito?: EsitoNemico }[]; pg_ids?: number[]; bottino: RigaBottino[];
}
export type EsitoRicompense = Risposte["EsitoRicompense"];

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
    return request<Risposte["ScontriAttivoEsito"]>("GET", `/scontri/attivo${q ? `?${q}` : ""}`);
  },
  /** D706: gli scontri nati nelle routine che aspettano il tavolo libero (solo il Master). */
  inAttesa: () => request<Risposte["ScontroInAttesa"][]>("GET", "/scontri/in-attesa"),
  riprendi: (id: number) => request<Battle>("POST", `/scontri/${enc(id)}/riprendi`),
  candidates: () => request<BattleCandidates>("GET", "/scontri/candidati"),
  start: (body: { name?: string; encounter_id?: number | null; pg_ids?: number[]; creature?: ManualCreature[]; png?: PngScontro[]; tutti?: boolean }) =>
    request<Battle>("POST", "/scontri", body),
  /** `abilita` = la chiave (`CombatAbility.id`); `nodi` = il paradigma scelto (vuoto = predefinito). */
  /** `grado_lancio` (D437): il grado a cui lanciare, per chi ha il frazionamento; null = il proprio. */
  /** `stordire` (D506): il colpo che porterebbe a 0 lascia il bersaglio a 0, privo di sensi. */
  /** `oggetto` (D714): la copia di chi agisce, per un'abilità che si usa su un oggetto. */
  preview: (id: number, attore: string, abilita: string, bersagli: string[], nodi: number[] = [], grado_lancio: number | null = null,
            stordire = false, oggetto: number | null = null) =>
    request<BattlePreview>("POST", `/scontri/${enc(id)}/anteprima`,
      { attore, abilita, bersagli, nodi, ...conGrado(grado_lancio), ...(stordire ? { stordire } : {}), ...conOggetto(oggetto) }),
  act: (id: number, version: number, attore: string, abilita: string, bersagli: string[],
        tiri: Record<string, number> = {}, forza = false, nodi: number[] = [], grado_lancio: number | null = null, stordire = false,
        oggetto: number | null = null) =>
    request<Battle>("POST", `/scontri/${enc(id)}/azione`,
      { version, attore, abilita, bersagli, tiri, forza, nodi, ...conGrado(grado_lancio), ...(stordire ? { stordire } : {}), ...conOggetto(oggetto) }),
  /** D401: un incantesimo dato al momento, al posto di `abilita`. L'anteprima è di tutti; l'azione la fa il Master. */
  /** D224, D401: chi l'improvvisato può scegliere come bersaglio adesso (lo dice il motore; le altre abilità lo
   *  portano in `CombatAbility.bersagli`). */
  targetsImp: (id: number, attore: string, improvvisato: Definizione) =>
    request<BattleTargets>("POST", `/scontri/${enc(id)}/bersagli`, { attore, improvvisato }),
  previewImp: (id: number, attore: string, improvvisato: Definizione, bersagli: string[]) =>
    request<BattlePreview>("POST", `/scontri/${enc(id)}/anteprima`, { attore, improvvisato, bersagli }),
  actImp: (id: number, version: number, attore: string, improvvisato: Definizione, bersagli: string[],
           tiri: Record<string, number> = {}, forza = false) =>
    request<Battle>("POST", `/scontri/${enc(id)}/azione`, { version, attore, improvvisato, bersagli, tiri, forza }),
  /** D543: il giocatore chiede al Master di lanciare l'improvvisato che ha composto (una richiesta, non un'azione). */
  chiediImp: (id: number, attore: string, improvvisato: Definizione, bersagli: string[]) =>
    request<Battle>("POST", `/scontri/${enc(id)}/improvvisato/chiedi`, { attore, improvvisato, bersagli }),
  react: (id: number, version: number, finestra: string, attore: string | null, abilita: string | null, bersagli: string[] = [], oggetto: number | null = null) =>
    request<Battle>("POST", `/scontri/${enc(id)}/reazione`, attore ? { version, finestra, attore, abilita, bersagli, ...conOggetto(oggetto) } : { version, finestra }),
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
  /** D719: aprire un oggetto per studiarlo (costa l'azione) e chiuderlo (gratis) */
  apriStudio: (id: number, version: number, cid: string, corpo: ApreCorpo) =>
    request<Battle>("POST", `/scontri/${enc(id)}/studio/apri`, { version, cid, ...corpo }),
  chiudiStudio: (id: number, version: number, cid: string) =>
    request<Battle>("POST", `/scontri/${enc(id)}/studio/chiudi`, { version, cid }),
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
    request<Risposte["ScontriCombattentiDiventaPngNuovoEsito"]>("POST", `/scontri/${enc(id)}/combattenti/${enc(cid)}/diventa-png`,
      { version, ...(nome ? { nome } : {}) }),
  undo: (id: number, version: number) => request<Battle>("POST", `/scontri/${enc(id)}/annulla`, { version }),
  close: (id: number, version: number) => request<Battle>("POST", `/scontri/${enc(id)}/chiudi`, { version }),
};

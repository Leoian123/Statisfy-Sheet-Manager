import type { Risposte } from "./generated/tipi";
// Tipi del contratto API v1 (docs/API.md). Il frontend non calcola regole: mostra ciò che riceve.

export type Role = Risposte["Role"];
export type User = Risposte["User"];
export type LoginResponse = Risposte["LoginResponse"];
export type SourceKey = Risposte["SourceKey"];
export type StatRow = Risposte["StatRow"];
export type DerivedFmt = Risposte["DerivedFmt"];
export type Derived = Risposte["Derived"];
export type Pvp = Risposte["Pvp"];
export type SlotKey = Risposte["SlotKey"];
export type IstanzaOggetto = Risposte["IstanzaOggetto"];
export type RequisitoMancante = Risposte["RequisitoMancante"];
export type UsoOggetto = Risposte["UsoOggetto"];
export type UsoIstanza = Risposte["UsoIstanza"];
export type AbilitaEsemplare = Risposte["AbilitaEsemplare"];
export type Esemplare = Risposte["Esemplare"];
export type Famigli = Risposte["Famigli"];
export type Maledizione = Risposte["Maledizione"];
export type Reputation = Risposte["RigaReputazione"];
export type Combat = Risposte["Combat"];
export type Death = Risposte["Death"];
export type Resources = Risposte["Resources"];
export type ResourceKey = string;

export type ResourceLook = Risposte["ResourceLook"];
export type OwnedResource = Risposte["OwnedResource"];
export type Profile = Risposte["Profile"];
export type Character = Risposte["Character"];
export type CharacterSummary = Risposte["CharacterSummary"];
export type RarityDef = Risposte["RarityDef"];
export type SlotDef = Risposte["SlotDef"];
export type RegnoBreve = Risposte["RegnoBreve"];
/** La carta di un regno (D489), gemella dell'aspetto delle classi (D486): vuoti = non ancora scritti. */
export interface CartaRegno { stile: string; atmosfera: string; adatto_a: string; colore: string; icona: string }
export type RegnoPartenza = Risposte["RegnoPartenza"];
export type LuogoPartenza = Risposte["LuogoPartenza"];
export type RulesConfig = Risposte["RulesConfig"];

export interface PreviewRequest {
  stats: StatRow[];
  magia?: Character["magia"];
  /** D486: la scheda come nascerebbe con questa classe (ciò che concede e la dotazione indossata, D485) */
  classe_id?: number;
  /** D504: la scheda intera del PG (oggetti, status, titoli) con i punti investiti mandati */
  pg_id?: number;
}
export type PreviewResponse = Risposte["PreviewResponse"];

export interface CreateCharacterRequest {
  name: string;
  /** l'id di una classe del catalogo che si sceglie alla creazione (`classiApi.perCreazione`) */
  classe_id: number;
  stats: { STR: number; DEX: number; VIT: number; INT: number };
  /** da dove parte: l'id del regno (`GET /api/regni/partenza`, D291) oppure del luogo (`…/luoghi`, D527), uno solo */
  regno_id?: number;
  luogo_id?: number;
  owner_id?: number;
}


export type Campaign = Risposte["Campaign"];
export type Trust = Risposte["Trust"];
export type Npc = Risposte["Npc"];
export type Issue = Risposte["Issue"];

/* ---------- Tavolo: tiri d100 e richieste del Master (/api/table) ---------- */
export type RollModKind = Risposte["RollModKind"];
export type RollMod = Risposte["RollMod"];
export type RollEsito = Risposte["RollEsito"];
export type RollRettifica = Risposte["RollRettifica"];
export type RollCall = Risposte["RollCall"];
export type RollCrit = Risposte["RollCrit"];
export type Roll = Risposte["Roll"];
export type RollRequestStatus = Risposte["RollRequestStatus"];
export type RollRequest = Risposte["RollRequest"];
export interface CharRollRequest { call: RollCall; reason?: string; mods?: RollMod[]; request_id?: number | null }

export type StatusAddosso = Risposte["StatusAddosso"];
export type FonteTratto = Risposte["FonteTratto"];
export type TettoDerivata = Risposte["TettoDerivata"];

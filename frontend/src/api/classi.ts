// Classi e razze (passo 11; D6, D18, D59). Due cataloghi (Mondo → Catalogo → Classi, Razze), le classi e la razza
// dei personaggi, la razza dei PNG e la richiesta `voce_catalogo`. Una classe ha la classe madre (albero), la rarità,
// «si sceglie alla creazione» e le concessioni; una specializzazione eredita le concessioni **vincolate** della madre
// (D80). Una razza ha le concessioni. Nessuna delle due ha modificatori suoi (D82: un bonus è una passiva concessa)
// né flag di comportamento (D83: «Incantatore» è una passiva che la classe concede). Tutto si indica per id; un nome scritto (creazione al volo, proposta) diventa una voce
// sul server, in un punto solo. I numeri li calcola solo il server.
import type { TipoPossessore } from "../lib/portatori";
import { request } from "./client";
import type { RaritaDef } from "./catalogo";
import type { Ticket } from "./tickets";
import type { BonusCorpo, Concedibili, Concessione, RigaConcessione, RigaStatistica, StatisticaFonte, StatisticaScelta } from "./titoli";
import type { Character, Npc } from "./types";

export interface Possessore { id: number; nome: string; tipo?: TipoPossessore }
/** D486: come una classe si presenta a chi la sceglie. Vuoti = non ancora scritti. `icona` = una chiave di `icone`. */
export interface AspettoClasse { ruolo: string; atmosfera: string; adatto_a: string; colore: string; icona: string }
export interface ClasseDef extends AspettoClasse {
  id: number; nome: string; descrizione: string; parent_id: number | null; madre: string | null;
  rarita: string | null; rarita_id?: number | null; rarita_nome: string;
  /** si può scegliere creando un personaggio: una proprietà della classe, come la rarità (D83) */
  scelta_creazione: boolean; alias: string[];
  stato: string; abbozzo: boolean; archiviata: boolean;
  /** D113 §3: le statistiche che dà */
  statistiche: StatisticaFonte[];
  concessioni: Concessione[];
  /** ciò che la classe ha perché lo hanno le sue madri: le sole concessioni e statistiche vincolate */
  ereditati: { concessioni: Concessione[]; statistiche?: StatisticaFonte[] };
  possessori: Possessore[];
}
export interface SezClassi {
  id?: number; note?: string[];
  classi: ClasseDef[]; rarita: RaritaDef[]; concedibili: Concedibili; statistiche_catalogo: StatisticaScelta[];
  /** D486: le icone fra cui scegliere */
  icone?: string[];
}
export interface ClasseCorpo {
  nome?: string; descrizione?: string | null; parent_id?: number | null; rarita?: string | null; scelta_creazione?: boolean;
  alias?: string[]; concessioni?: RigaConcessione[]; bonus?: BonusCorpo[]; statistiche?: RigaStatistica[];
  ruolo?: string | null; atmosfera?: string | null; adatto_a?: string | null; colore?: string | null; icona?: string | null;
}
/** Una classe che si può scegliere creando un personaggio. `equip` = i nomi degli oggetti che concede: il suo
 *  equipaggiamento iniziale, una concessione di oggetti come le altre (D170). */
export interface ClasseCreazione extends AspettoClasse { id: number; nome: string; descrizione: string; equip: string[]; concede: string[] }
export interface ClasseScelta { id: number; nome: string; madre: string | null; alias: string[] }
/** Una classe acquisita dal personaggio (`Character.classi`): l'ultima è la classe attuale. */
export interface ClassePosseduta {
  id: number; classe_id: number; nome: string; descrizione: string; parent_id: number | null; madre: string | null;
  rarita: string | null; rarita_id?: number | null; rarita_nome: string; archiviata: boolean; livello_ottenuta: number; acquisita_at: string;
  attuale: boolean; statistiche?: StatisticaFonte[]; concessioni: Concessione[];
}

export interface RazzaDef {
  id: number; nome: string; descrizione: string; alias: string[]; stato: string; abbozzo: boolean; archiviata: boolean;
  statistiche: StatisticaFonte[]; concessioni: Concessione[]; possessori: Possessore[];
}
export interface SezRazze { id?: number; note?: string[]; razze: RazzaDef[]; concedibili: Concedibili; statistiche_catalogo: StatisticaScelta[] }
export interface RazzaCorpo {
  nome?: string; descrizione?: string | null; alias?: string[]; concessioni?: RigaConcessione[]; bonus?: BonusCorpo[];
  statistiche?: RigaStatistica[];
}
export interface RazzaScelta { id: number; nome: string; alias: string[] }
/** La razza del catalogo di un personaggio (`Character.razza`). */
export interface RazzaPosseduta {
  id: number; nome: string; descrizione: string; archiviata: boolean; statistiche?: StatisticaFonte[]; concessioni: Concessione[];
}

/** `creata` = la voce è nata adesso, come abbozzo, dal nome scritto (creazione al volo). */
export interface EsitoScheda { character: Character; note: string[]; creata?: boolean }
export interface EsitoPng { npc: Npc; note: string[]; creata: boolean }
/** Una voce per id, oppure creata al volo dal nome. */
export type Quale = { id: number } | { nome: string };

const stato = (archiviata: boolean) => (archiviata ? "archivia" : "ripristina");

export const classiApi = {
  catalogo: () => request<SezClassi>("GET", "/classi"),
  crea: (b: ClasseCorpo & { nome: string }) => request<SezClassi>("POST", "/classi", b),
  modifica: (id: number, b: ClasseCorpo) => request<SezClassi>("PATCH", `/classi/${id}`, b),
  archivia: (id: number, a: boolean) => request<SezClassi>("POST", `/classi/${id}/${stato(a)}`),
  perCreazione: () => request<ClasseCreazione[]>("GET", "/classi/creazione"),
  scelte: () => request<ClasseScelta[]>("GET", "/classi/scelte"),
  dai: (charId: number, q: Quale, livello?: number | null) =>
    request<EsitoScheda & { classe_id: number }>("POST", `/classi/pg/${charId}`,
      { ...("id" in q ? { classe_id: q.id } : { nome: q.nome }), ...(livello != null ? { livello } : {}) }),
  correggi: (charId: number, classeId: number, livello: number) => request<EsitoScheda>("PATCH", `/classi/pg/${charId}/${classeId}`, { livello }),
  togli: (charId: number, classeId: number) => request<EsitoScheda>("DELETE", `/classi/pg/${charId}/${classeId}`),
  /** D282: anche a un PNG; la risposta è il PNG */
  daiPng: (npcId: number, q: Quale) => request<EsitoPng & { classe_id: number }>("POST", `/classi/png/${npcId}`, "id" in q ? { classe_id: q.id } : { nome: q.nome }),
  correggiPng: (npcId: number, classeId: number, livello: number) => request<EsitoPng>("PATCH", `/classi/png/${npcId}/${classeId}`, { livello }),
  togliPng: (npcId: number, classeId: number) => request<EsitoPng>("DELETE", `/classi/png/${npcId}/${classeId}`),
};

const corpoRazza = (q: Quale | null) => (q == null ? {} : "id" in q ? { razza_id: q.id } : { nome: q.nome });
export const razzeApi = {
  catalogo: () => request<SezRazze>("GET", "/razze"),
  crea: (b: RazzaCorpo & { nome: string }) => request<SezRazze>("POST", "/razze", b),
  modifica: (id: number, b: RazzaCorpo) => request<SezRazze>("PATCH", `/razze/${id}`, b),
  archivia: (id: number, a: boolean) => request<SezRazze>("POST", `/razze/${id}/${stato(a)}`),
  scelte: () => request<RazzaScelta[]>("GET", "/razze/scelte"),
  /** `null` toglie la razza. */
  delPg: (charId: number, q: Quale | null) => request<EsitoScheda>("PUT", `/razze/pg/${charId}`, corpoRazza(q)),
  delPng: (npcId: number, q: Quale | null) => request<EsitoPng>("PUT", `/razze/png/${npcId}`, corpoRazza(q)),
};

/* ---------- La richiesta `voce_catalogo` ---------- */
/** Il tipo di voce proposto (D6): `classe`, `razza`, `titolo`, `talento`, `statistica`, `oggetto`… quelli che il server
 *  registra (`GET /richieste-catalogo/tipi`). */
export type TipoVoce = string;
/** I pezzi di un tipo di voce: se si dà a un personaggio, se ha una madre, se chiede un codice, se si ottiene a un livello. */
export interface PezziTipoVoce { si_da: boolean; madre: boolean; codice: boolean; livello: boolean }
export interface TipoProponibile extends PezziTipoVoce { tipo: TipoVoce; nome: string }
/** `voce_id` = una voce che il catalogo ha già; altrimenti `nome` (e `descrizione`) = la voce da creare. */
export interface ContenutoVoce {
  tipo: TipoVoce; voce_id?: number | null; nome?: string | null; descrizione?: string; codice?: string | null; parent_id?: number | null;
  pg_id?: number | null; livello?: number | null;
}
export interface ContestoVoce {
  tipo: TipoVoce | null; righe: [string, string][]; avviso: string;
  /** il nome del tipo e i suoi pezzi (pacchetto B): chi mostra non guarda il nome del tipo */
  nome_tipo?: string | null; pezzi?: PezziTipoVoce | null; madri?: { id: number; nome: string }[];
  voci: { id: number; nome: string }[]; classi: { id: number; nome: string }[];
}
export const richiesteCatalogoApi = {
  proponi: (b: ContenutoVoce & { motivazione?: string }) => request<Ticket>("POST", "/richieste-catalogo", b),
  contesto: (ticketId: number) => request<ContestoVoce>("GET", `/richieste-catalogo/${ticketId}/contesto`),
  tipi: () => request<{ tipi: TipoProponibile[] }>("GET", "/richieste-catalogo/tipi"),
};

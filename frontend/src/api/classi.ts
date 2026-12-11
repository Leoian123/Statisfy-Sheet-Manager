// Classi e razze (passo 11; D6, D18, D59). Due cataloghi (Mondo → Catalogo → Classi, Razze), le classi e la razza
// dei personaggi, la razza dei PNG e la richiesta `voce_catalogo`. Una classe ha la classe madre (albero), la rarità,
// «si sceglie alla creazione» e le concessioni; una specializzazione eredita le concessioni **vincolate** della madre
// (D80). Una razza ha le concessioni. Nessuna delle due ha modificatori suoi (D82: un bonus è una passiva concessa)
// né flag di comportamento (D83: «Incantatore» è una passiva che la classe concede). Tutto si indica per id; un nome scritto (creazione al volo, proposta) diventa una voce
// sul server, in un punto solo. I numeri li calcola solo il server.
import type { Risposte } from "./generated/tipi";
import { request } from "./client";
import type { Ticket } from "./tickets";
import type { BonusCorpo, RigaConcessione, RigaStatistica } from "./titoli";

export type Possessore = Risposte["Possessore"];
/** D486: come una classe si presenta a chi la sceglie. Vuoti = non ancora scritti. `icona` = una chiave di `icone`. */
export interface AspettoClasse { ruolo: string; atmosfera: string; adatto_a: string; colore: string; icona: string }
export type ClasseDef = Risposte["ClasseDef"];
export type SezClassi = Risposte["SezClassi"];
export interface ClasseCorpo {
  nome?: string; descrizione?: string | null; parent_id?: number | null; rarita?: string | null; scelta_creazione?: boolean;
  alias?: string[]; concessioni?: RigaConcessione[]; bonus?: BonusCorpo[]; statistiche?: RigaStatistica[];
  ruolo?: string | null; atmosfera?: string | null; adatto_a?: string | null; colore?: string | null; icona?: string | null;
}
export type ClasseCreazione = Risposte["ClasseCreazione"];
export type ClasseScelta = Risposte["ClasseScelta"];
export type ClassePosseduta = Risposte["ClassePosseduta"];
export type RazzaDef = Risposte["RazzaDef"];
export type SezRazze = Risposte["SezRazze"];
export interface RazzaCorpo {
  di_partenza?: boolean;
  nome?: string; descrizione?: string | null; alias?: string[]; concessioni?: RigaConcessione[]; bonus?: BonusCorpo[];
  statistiche?: RigaStatistica[];
}
export type RazzaScelta = Risposte["RazzaScelta"];
export type RazzaPosseduta = Risposte["RazzaPosseduta"];
export type EsitoScheda = Risposte["EsitoScheda"];
export type EsitoPng = Risposte["EsitoPng"];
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
    request<Risposte["ClassiPgNuovoEsito"]>("POST", `/classi/pg/${charId}`,
      { ...("id" in q ? { classe_id: q.id } : { nome: q.nome }), ...(livello != null ? { livello } : {}) }),
  correggi: (charId: number, classeId: number, livello: number) => request<EsitoScheda>("PATCH", `/classi/pg/${charId}/${classeId}`, { livello }),
  togli: (charId: number, classeId: number) => request<EsitoScheda>("DELETE", `/classi/pg/${charId}/${classeId}`),
  /** D282: anche a un PNG; la risposta è il PNG */
  daiPng: (npcId: number, q: Quale) => request<Risposte["ClassiPngNuovoEsito"]>("POST", `/classi/png/${npcId}`, "id" in q ? { classe_id: q.id } : { nome: q.nome }),
  correggiPng: (npcId: number, classeId: number, livello: number) => request<EsitoPng>("PATCH", `/classi/png/${npcId}/${classeId}`, { livello }),
  /** D522: anche a un esemplare di creatura */
  daiEsemplare: (e: number, q: Quale) => request<Risposte["EsitoEsemplare"]>("POST", `/classi/creatura/${e}`, "id" in q ? { classe_id: q.id } : { nome: q.nome }),
  togliEsemplare: (e: number, classeId: number) => request<Risposte["EsitoEsemplare"]>("DELETE", `/classi/creatura/${e}/${classeId}`),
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
export type TipoVoce = Risposte["TipoVoce"];
export type PezziTipoVoce = Risposte["PezziTipoVoce"];
export type TipoProponibile = Risposte["TipoProponibile"];
/** `voce_id` = una voce che il catalogo ha già; altrimenti `nome` (e `descrizione`) = la voce da creare. */
export interface ContenutoVoce {
  tipo: TipoVoce; voce_id?: number | null; nome?: string | null; descrizione?: string; codice?: string | null; parent_id?: number | null;
  pg_id?: number | null; livello?: number | null;
}
export type ContestoVoce = Risposte["ContestoVoce"];
export const richiesteCatalogoApi = {
  proponi: (b: ContenutoVoce & { motivazione?: string }) => request<Ticket>("POST", "/richieste-catalogo", b),
  contesto: (ticketId: number) => request<ContestoVoce>("GET", `/richieste-catalogo/${ticketId}/contesto`),
  tipi: () => request<Risposte["RichiesteCatalogoTipiEsito"]>("GET", "/richieste-catalogo/tipi"),
};

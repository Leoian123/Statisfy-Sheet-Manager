// La sezione Economia (D609, D610, D620–D623; `/api/economia`): il registro degli scambi, l'annullamento, la ricchezza
// e la merce. Comporre uno scambio e vederne l'anteprima passa dalle offerte al prezzo (`./offerte`).
import type { Risposte } from "./generated/tipi";
import { request } from "./client";
import type { OperaAlPosto, Parte } from "./offerte";

const enc = encodeURIComponent;
const E = "/economia";

export type Registro = Risposte["Registro"];
export type ScambioRegistro = Risposte["ScambioRegistro"];
export type MovimentoRegistro = Risposte["MovimentoRegistro"];
export type ScambioContrario = Risposte["ScambioContrario"];
export type Merce = Risposte["Merce"];
export type MerceVoce = Risposte["MerceVoce"];
export type Ricchezza = Risposte["Ricchezza"];
export type LuogoScambio = Risposte["LuogoScambio"];
export type Scadenza = Risposte["Scadenza"];
export type ParteScadenza = Risposte["ParteScadenza"];
export type ScadenzaRegistrata = Risposte["ScadenzaRegistrata"];
/** Chi paga o chi incassa, come lo si scrive: un portatore o un luogo (la sua cassa); vuoto = il mondo (D605). */
export interface ParteScadenzaCorpo { tipo: Exclude<ParteScadenza["tipo"], "mondo">; id: number }
/** Una scadenza da creare (D612): `oggetto_id` vuoto = monete; `residuo` vuoto = senza fine; `ogni_s` vuoto = una volta. */
export interface ScadenzaCorpo {
  testo: string; da: ParteScadenzaCorpo | null; a: ParteScadenzaCorpo | null; oggetto_id: number | null; quantita: number;
  residuo: number | null; ogni_s: number | null; tra_s?: number | null;
}
/** D610: il guadagno di un portatore riletto dal registro, e le voci del catalogo che lo sommano */
export type Guadagno = Risposte["Guadagno"];
export type VoceGuadagnoLetta = Risposte["VoceGuadagnoLetta"];
export type FattoGuadagno = Risposte["FattoGuadagno"];
export type VociGuadagno = Risposte["VociGuadagno"];
export type VoceGuadagnoDef = Risposte["VoceGuadagnoDef"];
/** `pesi` = quanto conta ogni grandezza; assente = la formula resta com'è; null = non definita (D6). */
export interface VoceGuadagnoCorpo { nome: string; descrizione: string | null; periodo_s: number | null; pesi?: Record<string, number> | null }
export type Mondo = Risposte["Mondo"];
export type MercatoRiga = Risposte["MercatoRiga"];
export type MosseMercato = Risposte["MosseMercato"];
export type MossaMercato = Risposte["MossaMercato"];
export type PuntoGuadagno = Risposte["PuntoGuadagno"];

const parte = (p: Parte) => `tipo=${enc(p.tipo)}&id=${enc(p.id)}`;

export const economiaApi = {
  registro: (pgId?: number | null) => request<Registro>("GET", pgId != null ? `${E}/registro?pg_id=${enc(pgId)}` : `${E}/registro`),
  annulla: (id: number) => request<Risposte["AnnullamentoEsito"]>("POST", `${E}/scambi/${enc(id)}/annulla`),
  /** ciò che una parte può dare; `pgId` = il PG con cui guarda il giocatore (D622: la borsa di un PNG che conosce) */
  merce: (p: Parte, pgId?: number | null) => request<Merce>("GET", `${E}/merce?${parte(p)}${pgId != null ? `&pg_id=${enc(pgId)}` : ""}`),
  ricchezza: (p: Parte) => request<Ricchezza>("GET", `${E}/ricchezza?${parte(p)}`),
  /** D610: solo chi decide per quella parte (il giocatore per i suoi PG, il Master per tutti) */
  guadagno: (p: Parte) => request<Guadagno>("GET", `${E}/guadagno?${parte(p)}`),
  /** A011: la forza che il guadagno dà adesso a un portatore, e a quanto arriva il punto dopo */
  puntiGuadagno: (p: Parte) => request<PuntoGuadagno[]>("GET", `${E}/guadagno/punti?${parte(p)}`),
  vociGuadagno: () => request<VociGuadagno>("GET", "/catalogo/voci-guadagno"),
  creaVoceGuadagno: (b: VoceGuadagnoCorpo) => request<VociGuadagno>("POST", "/catalogo/voci-guadagno", b),
  modificaVoceGuadagno: (id: number, b: Partial<VoceGuadagnoCorpo> & { archiviata?: boolean; sposta?: -1 | 1 }) =>
    request<VociGuadagno>("PATCH", `/catalogo/voci-guadagno/${enc(id)}`, b),
  luoghi: () => request<LuogoScambio[]>("GET", `${E}/luoghi`),
  /** D612: i pagamenti che scattano sull'orologio; il Master tutti (o di un PG), il giocatore quelli dei suoi PG */
  scadenze: (pgId?: number | null) => request<Risposte["Scadenze"]>("GET", pgId != null ? `${E}/scadenze?pg_id=${enc(pgId)}` : `${E}/scadenze`),
  creaScadenza: (b: ScadenzaCorpo) => request<Scadenza>("POST", `${E}/scadenze`, b),
  modificaScadenza: (id: number, b: Partial<ScadenzaCorpo> & { attivo?: boolean }) => request<Scadenza>("PATCH", `${E}/scadenze/${enc(id)}`, b),
  chiudiScadenza: (id: number) => request<void>("DELETE", `${E}/scadenze/${enc(id)}`),
  /** D683, solo il Master: le opere che chi paga può dare al posto dell'oggetto dovuto */
  operePerArretrato: (ticketId: number) => request<OperaAlPosto[]>("GET", `${E}/arretrati/${enc(ticketId)}/opere`),
  registraScadenza: (id: number) => request<ScadenzaRegistrata>("POST", `${E}/scadenze/${enc(id)}/registra`),
  /** D607, solo il Master: i mercati del mondo, e ciò che li fa (pesi delle misure, giri delle categorie, regole) */
  mondo: () => request<Mondo>("GET", `${E}/mondo`),
  pressione: (luogo_id: number, categoria_id: number, valore: number, motivo: string) =>
    request<Mondo>("POST", `${E}/mondo/pressione`, { luogo_id, categoria_id, valore, motivo }),
  giro: (categoriaId: number, valore: number | null) => request<Mondo>("PUT", `${E}/mondo/categorie/${enc(categoriaId)}`, { valore }),
  peso: (misuraId: number, valore: number | null) => request<Mondo>("PUT", `${E}/mondo/misure/${enc(misuraId)}`, { valore }),
  /** A011: gli scambi e le correzioni che hanno mosso un mercato, dal più recente */
  mosse: (luogoId: number, categoriaId: number) => request<MosseMercato>("GET", `${E}/mondo/mosse?luogo_id=${enc(luogoId)}&categoria_id=${enc(categoriaId)}`),
  ricostruisci: () => request<Risposte["RicostruzioneMercato"]>("POST", `${E}/mondo/ricostruisci`),
};

// Gli inneschi, uno solo per tutti i sistemi (D302, D335, D358; `/api/inneschi`, solo Master). Quando scatta, ogni
// quanto, attivo o fermo, chi lo possiede per id (un'organizzazione, un vassallaggio, un PG, un luogo (D641) o il mondo, D383) e l'effetto: un'azione
// verso un'entità per id (`avviso`, `dovuto` il contratto di un vassallaggio, `reputazione`). Le viste dei regni e
// della reputazione filtrano la stessa tabella. Scattato è un avviso: il Master lo registra.
import type { Risposte } from "./generated/tipi";
import { request } from "./client";
import type { TipoBersaglio } from "./reputazione";
import type { RigaConcessione } from "./titoli";

const enc = encodeURIComponent;
const R = "/inneschi";

export type AzioneInnesco = Risposte["AzioneInnesco"];
export type TipoProprietario = Risposte["TipoProprietario"];
export interface Proprietario { tipo: TipoProprietario; id: number | null }

export type Innesco = Risposte["Innesco"];
export type AvvisoInnesco = Risposte["AvvisoInnesco"];

export interface InnescoCorpo {
  testo?: string; prossima_ora?: number | null; tra_s?: number | null; ogni_s?: number | null; missione_id?: number | null;
  attivo?: boolean; bersaglio?: { tipo: TipoBersaglio; id: number } | null; delta?: number | null;
  misura_id?: number | null; percentuale?: number | null; quantita?: number | null;
  durata_s?: number | null; pubblico?: boolean; avvisa?: boolean;
}
export interface Filtro { azione?: AzioneInnesco; organizzazione_id?: number; vassallaggio_id?: number; pg_id?: number }
export type EsitoRegistra = Risposte["EsitoRegistra"];
/** D641: ciò che un evento concede ai luoghi mentre dura */
export type EventoAiLuoghi = Risposte["EventoAiLuoghi"];
export interface LuoghiCorpo {
  mercato?: { verso: EventoAiLuoghi["mercato"][number]["verso"]; oggetto_id: number | null; categoria_id: number | null; percentuale: number | null }[];
  misure?: { misura_id: number; tipo: EventoAiLuoghi["misure"][number]["tipo"]; valore: number }[];
}

function query(f: Filtro): string {
  const q = Object.entries(f).filter(([, v]) => v != null).map(([k, v]) => `${k}=${enc(String(v))}`).join("&");
  return q ? `?${q}` : "";
}

export const inneschiApi = {
  elenco: (f: Filtro = {}) =>
    request<{ ora_gioco: number; azioni: string[]; inneschi: Innesco[]; avvisi: AvvisoInnesco[] }>("GET", `${R}${query(f)}`),
  crea: (b: InnescoCorpo & { azione: AzioneInnesco; proprietario: Proprietario }) => request<Innesco>("POST", R, b),
  modifica: (id: number, b: InnescoCorpo) => request<Innesco>("PATCH", `${R}/${enc(id)}`, b),
  elimina: (id: number) => request<void>("DELETE", `${R}/${enc(id)}`),
  registra: (id: number, nota = "") => request<EsitoRegistra>("POST", `${R}/${enc(id)}/registra`, { nota }),
  /** D385: ciò che un evento concede mentre dura */
  concessioni: (id: number, concessioni: RigaConcessione[]) =>
    request<Risposte["InneschiConcessioniScrittoEsito"]>("PUT", `${R}/${enc(id)}/concessioni`, { concessioni }),
  /** D641: ciò che un evento concede ai luoghi mentre dura (i due elenchi interi) */
  luoghi: (id: number, b: LuoghiCorpo) => request<Innesco>("PUT", `${R}/${enc(id)}/luoghi`, b),
};

// Gli inneschi, uno solo per tutti i sistemi (D302, D335, D358; `/api/inneschi`, solo Master). Quando scatta, ogni
// quanto, attivo o fermo, chi lo possiede per id (un'organizzazione, un vassallaggio, un PG o il mondo, D383) e l'effetto: un'azione
// verso un'entità per id (`avviso`, `dovuto` il contratto di un vassallaggio, `reputazione`). Le viste dei regni e
// della reputazione filtrano la stessa tabella. Scattato è un avviso: il Master lo registra.
import { request } from "./client";
import type { Dovuto } from "./regni";
import type { BersaglioNome, RigaReputazione, TipoBersaglio } from "./reputazione";
import type { Concessione, RigaConcessione } from "./titoli";

const enc = encodeURIComponent;
const R = "/inneschi";

/** I tipi di azione di oggi; il server ne può avere altri (`azioni` nell'elenco). */
export type AzioneInnesco = "avviso" | "dovuto" | "reputazione" | "evento" | (string & {});
/** «mondo»: nessun proprietario, un evento del mondo (D383; senza id) */
export type TipoProprietario = "organizzazione" | "vassallaggio" | "pg" | "mondo";
export interface Proprietario { tipo: TipoProprietario; id: number | null }

export interface Innesco {
  id: number; azione: AzioneInnesco; proprietario: Proprietario & { nome: string };
  regno_id: number | null; vassallaggio_id: number | null; pg: { id: number; nome: string } | null;
  testo: string; prossima_ora: number; ogni_s: number | null; attivo: boolean;
  /** quante volte è scattato e aspetta il Master (0 se fermo, o di un'organizzazione archiviata) */
  scattato: number; secondi_rimasti: number | null;
  missione: { id: number; titolo: string } | null;
  /** i dati dell'azione: vuoti quando l'azione non li usa */
  bersaglio: BersaglioNome | null; delta: number | null;
  misura: { id: number; nome: string } | null; percentuale: number | null; quantita: number | null; dovuto: Dovuto | null;
  /** D383: quanto dura (un evento); lo sanno tutti; scattato è un avviso per il Master */
  durata_s: number | null; pubblico: boolean; avvisa: boolean;
  /** D385, solo un evento: ciò che concede mentre dura (sempre vincolato) e se dura adesso */
  concessioni?: Concessione[]; dura?: boolean;
}
/** Un innesco scattato, con il testo dell'avviso. */
export type AvvisoInnesco = Innesco & { avviso: string };

export interface InnescoCorpo {
  testo?: string; prossima_ora?: number | null; tra_s?: number | null; ogni_s?: number | null; missione_id?: number | null;
  attivo?: boolean; bersaglio?: { tipo: TipoBersaglio; id: number } | null; delta?: number | null;
  misura_id?: number | null; percentuale?: number | null; quantita?: number | null;
  durata_s?: number | null; pubblico?: boolean; avvisa?: boolean;
}
export interface Filtro { azione?: AzioneInnesco; organizzazione_id?: number; vassallaggio_id?: number; pg_id?: number }
export interface EsitoRegistra {
  innesco: Innesco; scatti: number;
  /** l'esito dell'azione: il dovuto di un contratto, la riga di reputazione cambiata */
  dovuto?: Dovuto | null; riga?: RigaReputazione;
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
    request<{ innesco: Innesco; note: string[] }>("PUT", `${R}/${enc(id)}/concessioni`, { concessioni }),
};

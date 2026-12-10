// Le novità per il giocatore (D497): la differenza fra ciò che ha già visto di un suo PG e ciò che vede adesso.
import { request } from "./client";

export interface Novita {
  id: number;
  pg_id: number;
  /** la parte della scheda: oggetti, status, livello, reputazione, missioni… */
  sezione: string;
  /** l'id della voce nella sua sezione («=» per un valore solo, come il livello) */
  ref: string;
  testo: string;
  letta: boolean;
  /** l'ora vera */
  at: string;
  /** D504: l'ora del mondo a cui è arrivata (il presente del PG); null per quelle di prima */
  ora_gioco?: number | null;
}

export interface NovitaRisposta {
  novita: Novita[];
  non_lette: number;
  /** gli id scritti da questa lettura: arrivati adesso */
  nuove: number[];
}

export const novitaApi = {
  /** Confronta e legge; `assorbi` rinnova ciò che il giocatore ha visto senza scrivere novità (dopo un suo gesto). */
  leggi: (pgId: number, assorbi = false) =>
    request<NovitaRisposta>("GET", `/novita?pg_id=${pgId}${assorbi ? "&assorbi=true" : ""}`),
  lette: (pgId: number, finoA?: number) =>
    request<{ non_lette: number }>("POST", "/novita/lette", { pg_id: pgId, ...(finoA != null ? { fino_a: finoA } : {}) }),
};

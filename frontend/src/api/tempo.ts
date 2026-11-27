// Il tempo fuori dagli scontri (/api/tempo, solo Master): chi, per quanto e facendo cosa. Le regole di rigenerazione
// stanno nei dati delle risorse e le applica solo il server.
import { request } from "./client";
import type { Resources } from "./types";

/** Cosa fanno i personaggi mentre il tempo passa (combattimento, fuori combattimento, meditazione…): voce del catalogo. */
export interface Contesto {
  id: number; nome: string;
  /** è il contesto che il motore usa a fine turno di scontro */
  turno_scontro: boolean;
  /** è il contesto usato dal «Riposo del gruppo» (D56) */
  riposo?: boolean;
  /** le regole di rigenerazione che valgono in questo contesto (solo da leggere) */
  rigenerazioni: { risorsa: string; ogni_secondi: number; formula: string }[];
}
export interface TempoEsito {
  secondi: number; contesto: { id: number; nome: string };
  /** `recuperato` = quanto ha rigenerato ogni risorsa (valore esatto, anche negativo); `scaduti` = i nomi degli
   *  status terminati mentre il tempo passava; `pronte` = le abilità la cui ricarica è finita; `scatti` = i danni e
   *  le cure a turno che hanno agito in quel tempo (quante volte, e di quanto hanno cambiato gli HP in tutto);
   *  `a_terra` = gli HP sono arrivati a zero */
  personaggi: {
    id: number; name: string; recuperato: Record<string, number>; resources: Resources; maxes: Record<string, number>;
    scaduti: string[]; pronte?: string[];
    scatti?: { nome: string; scatti: number; hp: number; nascosto: boolean }[]; a_terra?: boolean;
  }[];
}

export const tempoApi = {
  /** `riposo` = il contesto del «Riposo del gruppo» e la durata proposta, in secondi (vuoto se non ce n'è uno) */
  /** `proposti` = i PG che la scelta propone (D125: quelli del gruppo), modificabili */
  contesti: () => request<{ contesti: Contesto[]; turno_secondi: number; riposo?: { contesto_id: number; nome: string; secondi: number } | null; proposti?: number[] }>("GET", "/tempo/contesti"),
  avanza: (charIds: number[], secondi: number, contestoId: number) =>
    request<TempoEsito>("POST", "/tempo/avanza", { char_ids: charIds, secondi, contesto_id: contestoId }),
};

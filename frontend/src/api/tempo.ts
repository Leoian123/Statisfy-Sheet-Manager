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
   *  `a_terra` = gli HP sono arrivati a zero; `registro` = le righe che gli inneschi delle passive hanno scritto mentre
   *  il tempo passava (D214: «quando vieni colpito», la soglia di vita…), per il Master */
  personaggi: {
    /** il tipo di portatore (D15, D29: PG, PNG ed esemplari di creature) */
    tipo?: TipoPortatore; id: number; name: string; recuperato: Record<string, number>; resources: Resources; maxes: Record<string, number>;
    scaduti: string[]; pronte?: string[];
    scatti?: { nome: string; scatti: number; hp: number; nascosto: boolean }[]; a_terra?: boolean;
    registro?: string[];
  }[];
  /** D358: gli inneschi (uno solo per tutti i sistemi) scattati in questo passo, che aspettano il Master */
  inneschi?: { id: number; azione: string; scatti: number; avviso: string }[];
}

/** D15, D29, D125: il tempo passa per ogni portatore, come lo indicano le rotte dei gruppi. */
export type TipoPortatore = "pg" | "npc" | "creatura";
export interface PortatoreTempo { tipo: TipoPortatore; id: number; nome: string }

export const tempoApi = {
  /** `riposo` = il contesto del «Riposo del gruppo» e la durata proposta, in secondi (vuoto se non ce n'è uno) */
  /** `portatori_proposti` = chi la scelta propone (D125: i membri del gruppo, anche PNG e creature), modificabili;
   *  `proposti` = i soli PG fra loro */
  contesti: () => request<{ contesti: Contesto[]; turno_secondi: number; riposo?: { contesto_id: number; nome: string; secondi: number } | null;
    proposti?: number[]; portatori_proposti?: PortatoreTempo[];
    /** D510: da dove vengono i proposti: la sessione dice chi è al tavolo, oppure chi conta nel tempo (D470) */
    proposti_origine?: "sessione" | "conta" }>("GET", "/tempo/contesti"),
  /** `altri` = PNG ed esemplari di creature per cui passa lo stesso tempo (D15, D29) */
  /** `muoveOrologio` (D268): falso = il tempo passa solo per i portatori scelti, l'orologio della campagna resta */
  avanza: (charIds: number[], secondi: number, contestoId: number, altri: { tipo: TipoPortatore; id: number }[] = [], muoveOrologio = true) =>
    request<TempoEsito & { ora_gioco?: number }>("POST", "/tempo/avanza", { char_ids: charIds, ...(altri.length ? { portatori: altri } : {}), secondi,
      contesto_id: contestoId, ...(muoveOrologio ? {} : { muove_orologio: false }) }),
};

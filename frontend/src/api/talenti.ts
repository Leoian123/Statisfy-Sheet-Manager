// Talenti (passo 10; D6, D18, D59), solo Master. Il catalogo dei talenti (Mondo → Catalogo → Talenti) e i talenti dei
// personaggi. Un talento ha una descrizione (i suoi effetti), una rarità (chiave della scala chiusa) e, se il Master le
// compila, le concessioni: le stesse dei titoli (un bonus è una passiva concessa, D82). Chi lo possiede lo possiede a
// una rarità, mai sotto quella della definizione (D76).
// I numeri li calcola solo il server.
import type { Risposte } from "./generated/tipi";
import { request } from "./client";
import type { BonusCorpo, RigaConcessione, RigaStatistica } from "./titoli";

export type PossessoreTalento = Risposte["PossessoreTalento"];
export type TalentoDef = Risposte["TalentoDef"];
export type SezTalenti = Risposte["SezTalenti"];
export interface TalentoCorpo {
  nome?: string; descrizione?: string | null; rarita?: string | null; alias?: string[];
  concessioni?: RigaConcessione[]; bonus?: BonusCorpo[]; statistiche?: RigaStatistica[];
}
export type TalentoPosseduto = Risposte["TalentoPosseduto"];
export type EsitoTalento = Risposte["EsitoTalento"];
export type TipoPossessoreTalento = PossessoreTalento["tipo"];

const stato = (archiviata: boolean) => (archiviata ? "archivia" : "ripristina");
export const talentiApi = {
  catalogo: () => request<SezTalenti>("GET", "/talenti"),
  /** `abbozzo` = nasce da un nome scritto al volo (D6): resta «da completare» finché non lo salvi dal catalogo */
  crea: (b: TalentoCorpo & { nome: string; abbozzo?: boolean }) => request<SezTalenti>("POST", "/talenti", b),
  modifica: (id: number, b: TalentoCorpo) => request<SezTalenti>("PATCH", `/talenti/${id}`, b),
  archivia: (id: number, a: boolean) => request<SezTalenti>("POST", `/talenti/${id}/${stato(a)}`),
  /** `rarita` non indicata = quella della definizione, che è la minima (D76); va indicata se la definizione non ne ha. */
  /** I talenti che possiede un personaggio, PG o PNG. */
  di: (tipo: TipoPossessoreTalento, id: number) => request<EsitoTalento>("GET", `/talenti/${tipo}/${id}`),
  dai: (tipo: TipoPossessoreTalento, id: number, talentoId: number, rarita?: string | null) =>
    request<EsitoTalento>("POST", `/talenti/${tipo}/${id}`, { talento_id: talentoId, ...(rarita !== undefined ? { rarita } : {}) }),
  rarita: (tipo: TipoPossessoreTalento, id: number, talentoId: number, rarita: string) =>
    request<EsitoTalento>("PATCH", `/talenti/${tipo}/${id}/${talentoId}`, { rarita }),
  togli: (tipo: TipoPossessoreTalento, id: number, talentoId: number) => request<EsitoTalento>("DELETE", `/talenti/${tipo}/${id}/${talentoId}`),
};

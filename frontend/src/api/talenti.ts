// Talenti (passo 10; D6, D18, D59), solo Master. Il catalogo dei talenti (Mondo → Catalogo → Talenti) e i talenti dei
// personaggi. Un talento ha una descrizione (i suoi effetti), una rarità (chiave della scala chiusa) e, se il Master le
// compila, le concessioni: le stesse dei titoli (un bonus è una passiva concessa, D82). Chi lo possiede lo possiede a
// una rarità, mai sotto quella della definizione (D76).
// I numeri li calcola solo il server.
import type { TipoPossessore } from "../lib/portatori";
import { request } from "./client";
import type { RaritaDef } from "./catalogo";
import type { BonusCorpo, Concedibili, Concessione, RigaConcessione, RigaStatistica, StatisticaFonte, StatisticaScelta } from "./titoli";
import type { Character } from "./types";

/** Chi possiede un talento: un PG o un PNG, con la rarità a cui lo possiede. */
export interface PossessoreTalento { tipo: TipoPossessore; id: number; nome: string; rarita: string | null; rarita_id?: number | null; rarita_nome: string }
export interface TalentoDef {
  id: number; nome: string; descrizione: string; rarita: string | null; rarita_id?: number | null; rarita_nome: string;
  alias: string[]; stato: string; archiviata: boolean;
  statistiche: StatisticaFonte[]; concessioni: Concessione[]; possessori: PossessoreTalento[];
}
export interface SezTalenti {
  id?: number;
  /** ciò che una modifica ha fatto a chi possiede il talento (ciò che è stato consegnato, un'abilità che non si è potuta dare, chi è salito di rarità) */
  note?: string[];
  talenti: TalentoDef[]; rarita: RaritaDef[]; concedibili: Concedibili; statistiche_catalogo: StatisticaScelta[];
}
export interface TalentoCorpo {
  nome?: string; descrizione?: string | null; rarita?: string | null; alias?: string[];
  concessioni?: RigaConcessione[]; bonus?: BonusCorpo[]; statistiche?: RigaStatistica[];
}
/** Un talento che il personaggio possiede, come lo mostra la scheda (`Character.talenti`). `rarita` è quella a cui lo
 *  possiede, non quella della definizione. */
export interface TalentoPosseduto {
  id: number; talento_id: number; nome: string; descrizione: string; rarita: string | null; rarita_id?: number | null; rarita_nome: string;
  archiviato: boolean; acquisito_at: string; statistiche?: StatisticaFonte[]; concessioni: Concessione[];
}
/** Che cosa risponde una rotta dei talenti di un personaggio: ciò che possiede adesso, le note e, per un PG, la sua
 *  scheda (D143: un PNG ha talenti come un PG). */
export interface EsitoTalento { character?: Character; talenti: TalentoPosseduto[]; note: string[] }

const stato = (archiviata: boolean) => (archiviata ? "archivia" : "ripristina");
export const talentiApi = {
  catalogo: () => request<SezTalenti>("GET", "/talenti"),
  /** `abbozzo` = nasce da un nome scritto al volo (D6): resta «da completare» finché non lo salvi dal catalogo */
  crea: (b: TalentoCorpo & { nome: string; abbozzo?: boolean }) => request<SezTalenti>("POST", "/talenti", b),
  modifica: (id: number, b: TalentoCorpo) => request<SezTalenti>("PATCH", `/talenti/${id}`, b),
  archivia: (id: number, a: boolean) => request<SezTalenti>("POST", `/talenti/${id}/${stato(a)}`),
  /** `rarita` non indicata = quella della definizione, che è la minima (D76); va indicata se la definizione non ne ha. */
  /** I talenti che possiede un personaggio, PG o PNG. */
  di: (tipo: TipoPossessore, id: number) => request<EsitoTalento>("GET", `/talenti/${tipo}/${id}`),
  dai: (tipo: TipoPossessore, id: number, talentoId: number, rarita?: string | null) =>
    request<EsitoTalento>("POST", `/talenti/${tipo}/${id}`, { talento_id: talentoId, ...(rarita !== undefined ? { rarita } : {}) }),
  rarita: (tipo: TipoPossessore, id: number, talentoId: number, rarita: string) =>
    request<EsitoTalento>("PATCH", `/talenti/${tipo}/${id}/${talentoId}`, { rarita }),
  togli: (tipo: TipoPossessore, id: number, talentoId: number) => request<EsitoTalento>("DELETE", `/talenti/${tipo}/${id}/${talentoId}`),
};

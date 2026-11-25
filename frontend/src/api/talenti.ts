// Talenti (passo 10; D6, D18, D59), solo Master. Il catalogo dei talenti (Mondo → Catalogo → Talenti) e i talenti dei
// personaggi. Un talento ha una descrizione (i suoi effetti), una rarità (chiave della scala chiusa) e, se il Master le
// compila, le righe di modificatore e le concessioni: le stesse dei titoli. Chi lo possiede lo possiede a una rarità.
// I numeri li calcola solo il server.
import { request } from "./client";
import type { RaritaDef } from "./catalogo";
import type { Modificatore, RigaMod } from "./modificatori";
import type { Concedibili, Concessione, RigaConcessione } from "./titoli";
import type { Character } from "./types";

/** Chi possiede un talento: un PG o un PNG, con la rarità a cui lo possiede. */
export interface PossessoreTalento { tipo: "pg" | "png"; id: number; nome: string; rarita: string | null; rarita_nome: string }
export interface TalentoDef {
  id: number; nome: string; descrizione: string; rarita: string | null; rarita_nome: string;
  alias: string[]; stato: string; archiviata: boolean;
  modificatori: Modificatore[]; concessioni: Concessione[]; possessori: PossessoreTalento[];
}
export interface SezTalenti {
  id?: number;
  /** ciò che una modifica ha fatto a chi possiede il talento (un'abilità di tratto che non si è potuta dare) */
  note?: string[];
  talenti: TalentoDef[]; rarita: RaritaDef[]; concedibili: Concedibili;
}
export interface TalentoCorpo {
  nome?: string; descrizione?: string | null; rarita?: string | null; alias?: string[];
  modificatori?: RigaMod[]; concessioni?: RigaConcessione[];
}
/** Un talento che il personaggio possiede, come lo mostra la scheda (`Character.talenti`). `rarita` è quella a cui lo
 *  possiede, non quella della definizione. */
export interface TalentoPosseduto {
  id: number; talento_id: number; nome: string; descrizione: string; rarita: string | null; rarita_nome: string;
  archiviato: boolean; acquisito_at: string; modificatori: Modificatore[]; concessioni: Concessione[];
}
export interface EsitoTalento { character: Character; note: string[] }

const stato = (archiviata: boolean) => (archiviata ? "archivia" : "ripristina");
export const talentiApi = {
  catalogo: () => request<SezTalenti>("GET", "/talenti"),
  crea: (b: TalentoCorpo & { nome: string }) => request<SezTalenti>("POST", "/talenti", b),
  modifica: (id: number, b: TalentoCorpo) => request<SezTalenti>("PATCH", `/talenti/${id}`, b),
  archivia: (id: number, a: boolean) => request<SezTalenti>("POST", `/talenti/${id}/${stato(a)}`),
  /** `rarita` non indicata = quella della definizione; `null` = non definita. */
  dai: (charId: number, talentoId: number, rarita?: string | null) =>
    request<EsitoTalento>("POST", `/talenti/pg/${charId}`, { talento_id: talentoId, ...(rarita !== undefined ? { rarita } : {}) }),
  rarita: (charId: number, talentoId: number, rarita: string | null) =>
    request<EsitoTalento>("PATCH", `/talenti/pg/${charId}/${talentoId}`, { rarita }),
  togli: (charId: number, talentoId: number) => request<EsitoTalento>("DELETE", `/talenti/pg/${charId}/${talentoId}`),
};

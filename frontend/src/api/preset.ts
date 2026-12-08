// I preset dei PNG nel catalogo (D515, P-6; Mondo › Catalogo › Preset, solo Master). Un preset compone per id pezzi
// che esistono già: aspetto (un'etichetta), eredità, i campi dello strato (`dati`), FONTE e PROPOSTA (`fonti`), i pezzi
// (spunti, abilità, oggetti, status) e l'ambito. Il controllo vero lo fa il server con il motore dei PNG.
import { request } from "./client";

export type Modo = "aggiungi" | "solo" | "togli";

export interface PezzoPreset {
  voce_id: number; tipo: string | null; nome: string | null; elenco: string | null; modo: Modo; gruppo: string | null;
  peso: number | null; probabilita: number | null; grado_min: number | null; grado_max: number | null;
  quantita_min: number | null; quantita_max: number | null;
}
export interface AmbitoPreset { voce_id?: number; regno_id?: number; possedimento_id?: number; tipo: string | null; nome: string | null }

export interface PresetDef {
  id: number; nome: string; alias: string[]; descrizione: string | null; archiviata: boolean; stato: string;
  aspetto_id: number | null; aspetto: string | null; eredita_id: number | null; eredita: string | null; base: boolean;
  dati: Record<string, unknown>; fonti: Record<string, string>; pezzi: PezzoPreset[]; ambiti: AmbitoPreset[];
  /** quanti PNG ne sono nati */
  nati: number;
}

export interface VoceScelta { id: number; nome: string; tipo: string }
export interface AmbitoScelta { id?: number; regno_id?: number; possedimento_id?: number; nome: string; tipo: string }

/** Il telaio del motore: gli elenchi (rose e altri), le scale, i campi ammessi in `dati`, i gradi. */
export interface Telaio {
  rose: string[]; elenchi: string[]; testi: string[]; scale: Record<string, string[]>; statistiche: string[];
  atteggiamenti: string[]; gradi: string[]; campi: string[]; conta: string[]; mestiere: string;
}

export interface SezPreset {
  id?: number; note?: string[];
  preset: PresetDef[];
  etichette: VoceScelta[];
  spunti: (VoceScelta & { etichette: number[] })[];
  pezzi: VoceScelta[];
  ambiti: AmbitoScelta[];
  telaio: Telaio;
}

/** Una riga di pezzo come la manda l'editor: la voce per id, o uno spunto nuovo per nome (nasce al salvataggio). */
export interface RigaPezzo {
  voce_id?: number; nome?: string; elenco: string | null; modo: Modo; gruppo: string | null; peso: number | null;
  probabilita: number | null; grado_min: number | null; grado_max: number | null; quantita_min: number | null; quantita_max: number | null;
}
export interface PresetCorpo {
  nome?: string; descrizione?: string | null; aspetto_id?: number | null; eredita_id?: number | null; base?: boolean;
  dati?: Record<string, unknown>; fonti?: Record<string, string>; pezzi?: RigaPezzo[];
  ambiti?: ({ voce_id: number } | { regno_id: number } | { possedimento_id: number })[];
}

export const presetApi = {
  catalogo: () => request<SezPreset>("GET", "/preset"),
  crea: (b: PresetCorpo & { nome: string }) => request<SezPreset>("POST", "/preset", b),
  modifica: (id: number, b: PresetCorpo) => request<SezPreset>("PATCH", `/preset/${id}`, b),
  archivia: (id: number, a: boolean) => request<SezPreset>("POST", `/preset/${id}/${a ? "archivia" : "ripristina"}`),
};

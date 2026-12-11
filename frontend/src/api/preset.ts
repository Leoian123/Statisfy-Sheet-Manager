// I preset dei PNG nel catalogo (D515, P-6; Mondo › Catalogo › Preset, solo Master). Un preset compone per id pezzi
// che esistono già: aspetto (un'etichetta), eredità, i campi dello strato (`dati`), FONTE e PROPOSTA (`fonti`), i pezzi
// (spunti, abilità, oggetti, status) e l'ambito. Il controllo vero lo fa il server con il motore dei PNG.
import type { Risposte } from "./generated/tipi";
import { request } from "./client";

export type Modo = Risposte["Modo"];
export type PezzoPreset = Risposte["PezzoPreset"];
export type AmbitoPreset = Risposte["AmbitoPreset"];
export type PresetDef = Risposte["PresetDef"];
export type VoceScelta = Risposte["VoceScelta"];
export type AmbitoScelta = Risposte["AmbitoScelta"];
export type Telaio = Risposte["Telaio"];
export type SezPreset = Risposte["SezPreset"];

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

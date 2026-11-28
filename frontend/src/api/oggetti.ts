// Gli oggetti, pacchetto A (D159–D163, D168; revisione 0049), solo Master: le categorie e le definizioni nel catalogo
// (Mondo → Catalogo → Oggetti, Categorie degli oggetti), e il dare e spostare le istanze. Tutto per id.
import { request } from "./client";
import type { IstanzaOggetto, SlotDef, SlotKey } from "./types";

export interface CategoriaOggetto {
  id: number; nome: string; descrizione: string; alias: string[];
  /** gli id delle categorie sotto cui sta (D160: anche più d'una); vuoto = macro categoria */
  genitori: number[];
  /** quante sotto categorie ha; quante definizioni la indicano direttamente */
  figli: number; oggetti: number; archiviata: boolean;
}
export interface RequisitoOggetto { statistica_id: number; codice: string; valore: number }
export interface DefinizioneOggetto {
  id: number; nome: string; descrizione: string; alias: string[]; categorie: number[];
  /** le alternative: ciascuna l'insieme di slot che l'oggetto occupa tutti insieme (vuoto = non si indossa) */
  slot: SlotKey[][];
  requisiti: RequisitoOggetto[]; livello_richiesto: number | null;
  /** in corone: contratto, il programma non lo legge (D161) */
  valore: number | null; peso: number | null; durabilita_max: number | null; impilabile: boolean;
  /** quante istanze ne esistono */
  copie: number; archiviata: boolean;
}
export interface SezOggetti {
  id?: number; categorie: CategoriaOggetto[]; oggetti: DefinizioneOggetto[]; slot: SlotDef[];
  statistiche: { id: number; codice: string; nome: string }[];
}
export interface CategoriaCorpo { nome?: string; descrizione?: string | null; genitori?: number[]; alias?: string[] }
export interface OggettoCorpo {
  nome?: string; descrizione?: string | null; categorie?: number[]; slot?: SlotKey[][];
  requisiti?: { statistica_id: number; valore: number }[]; livello_richiesto?: number | null; valore?: number | null;
  peso?: number | null; durabilita_max?: number | null; impilabile?: boolean; alias?: string[];
}
export type TipoPortatore = "pg" | "npc" | "creatura";
export interface IstanzeDi { tipo: TipoPortatore; id: number; istanze: IstanzaOggetto[] }

const stato = (archiviata: boolean) => (archiviata ? "archivia" : "ripristina");

export const oggettiApi = {
  sezione: () => request<SezOggetti>("GET", "/catalogo/oggetti"),
  creaCategoria: (b: CategoriaCorpo & { nome: string }) => request<SezOggetti>("POST", "/catalogo/categorie-oggetti", b),
  modificaCategoria: (id: number, b: CategoriaCorpo) => request<SezOggetti>("PATCH", `/catalogo/categorie-oggetti/${id}`, b),
  archiviaCategoria: (id: number, a: boolean) => request<SezOggetti>("POST", `/catalogo/categorie-oggetti/${id}/${stato(a)}`),
  creaOggetto: (b: OggettoCorpo & { nome: string }) => request<SezOggetti>("POST", "/catalogo/oggetti", b),
  modificaOggetto: (id: number, b: OggettoCorpo) => request<SezOggetti>("PATCH", `/catalogo/oggetti/${id}`, b),
  archiviaOggetto: (id: number, a: boolean) => request<SezOggetti>("POST", `/catalogo/oggetti/${id}/${stato(a)}`),
  istanze: (tipo: TipoPortatore, id: number) => request<IstanzeDi>("GET", `/oggetti/${tipo}/${id}`),
  dai: (oggetto_id: number, tipo: TipoPortatore, id: number, quantita: number) =>
    request<{ ids: number[]; a: IstanzeDi }>("POST", "/oggetti/dai", { oggetto_id, portatore: { tipo, id }, quantita }),
  sposta: (istanza: number, tipo: TipoPortatore, id: number, quantita?: number) =>
    request<{ id: number; da: IstanzeDi; a: IstanzeDi }>("POST", `/oggetti/istanze/${istanza}/sposta`,
      { portatore: { tipo, id }, ...(quantita != null ? { quantita } : {}) }),
  togli: (istanza: number, quantita?: number) =>
    request<{ da: IstanzeDi }>("DELETE", `/oggetti/istanze/${istanza}${quantita != null ? `?quantita=${quantita}` : ""}`),
};

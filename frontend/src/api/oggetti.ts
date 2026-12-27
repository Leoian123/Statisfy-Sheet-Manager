// Gli oggetti, pacchetto A (D159–D163, D168; revisione 0049), solo Master: le categorie e le definizioni nel catalogo
// (Mondo → Catalogo → Oggetti, Categorie degli oggetti), e il dare e spostare le istanze. Tutto per id.
// Pacchetto B: ciò che un oggetto fa (le statistiche che dà, ciò che concede, l'uso: D113, D164, D166), indossare,
// togliere e usare le copie di un PG.
import type { TipoPortatore } from "../lib/portatori";
import type { Risposte } from "./generated/tipi";
import { request } from "./client";
import type { BonusCorpo, RigaConcessione, RigaStatistica, ValeSe } from "./titoli";
import type { SlotKey } from "./types";
import type { CorpoOpera } from "../lib/opere";

export type CategoriaOggetto = Risposte["CategoriaOggetto"];
export type RequisitoOggetto = Risposte["RequisitoOggetto"];
export type DefinizioneOggetto = Risposte["DefinizioneOggetto"];
export type SezOggetti = Risposte["SezOggetti"];
/** D682: gli oggetti creati da qualcuno; D647: la scala di com'è riuscita una promessa */
export type OperaDi = Risposte["OperaDi"];
export type SezOpere = Risposte["SezOpere"];
export type QualitaDef = Risposte["QualitaDef"];
export type SezQualita = Risposte["SezQualita"];
/** D174: `grado` = il grado a cui l'oggetto esegue l'abilità dell'uso (vuoto = 1) */
/** D166: `cariche` = la carica sull'istanza (quante ne ha ogni copia; vuoto = nessuna); `ricarica_s` = in quanti secondi di
 *  tempo di gioco tornano tutte (vuoto = non tornano con il tempo). */
export interface UsoCorpo {
  abilita_id: number; grado?: number | null; consuma: boolean; vale_se?: ValeSe; cariche?: number | null; ricarica_s?: number | null;
  /** D506: il numero fisso al posto delle formule (vuoto = le formule); `costo` = l'uso paga i costi dell'abilità */
  valore?: number | null; costo?: boolean;
}
/** Le cariche di una copia (D166): disponibili = cariche di adesso meno quelle spese; `ricarica_s` = quanto manca. */
export interface CaricheIstanza { max: number; disponibili: number; spese: number; ricarica_s: number | null; ricarica_tot_s: number | null }
export interface ComportamentiCorpo {
  statistiche?: RigaStatistica[]; concessioni?: RigaConcessione[]; bonus?: BonusCorpo[]; uso?: UsoCorpo | null;
}
/** Su chi si usa un oggetto: come «Usa abilità» (te stesso, un PG, a voce). */
export interface BersaglioUso { tipo: "nessuno" | "pg" | "creatura" | "voce"; id?: number; index?: number; nome?: string; difesa?: number; resistenza?: number }
export type EsitoUso = Risposte["EsitoUso"];
export type AnteprimaUso = Risposte["AnteprimaUso"];
export interface CategoriaOggettoCorpo { nome?: string; descrizione?: string | null; genitori?: number[]; alias?: string[] }
export interface OggettoCorpo {
  nome?: string; descrizione?: string | null; categorie?: number[]; slot?: SlotKey[][];
  requisiti?: { statistica_id: number; valore: number }[]; livello_richiesto?: number | null; valore?: number | null;
  peso?: number | null; durabilita_max?: number | null; impilabile?: boolean; alias?: string[];
  slot_incantesimi?: number | null; rarita?: string | null; danno_base?: number | null;
}
export interface QualitaCorpo { nome?: string; descrizione?: string | null; punti_minimi?: number | null; moltiplicatore?: number }
export type IstanzeDi = Risposte["IstanzeDi"];

const stato = (archiviata: boolean) => (archiviata ? "archivia" : "ripristina");

export const oggettiApi = {
  sezione: () => request<SezOggetti>("GET", "/catalogo/oggetti"),
  creaCategoria: (b: CategoriaOggettoCorpo & { nome: string }) => request<SezOggetti>("POST", "/catalogo/categorie-oggetti", b),
  modificaCategoria: (id: number, b: CategoriaOggettoCorpo) => request<SezOggetti>("PATCH", `/catalogo/categorie-oggetti/${id}`, b),
  archiviaCategoria: (id: number, a: boolean) => request<SezOggetti>("POST", `/catalogo/categorie-oggetti/${id}/${stato(a)}`),
  /** `abbozzo` = nasce da un nome scritto al volo (D6): resta «da completare» finché non lo salvi dal catalogo */
  creaOggetto: (b: OggettoCorpo & { nome: string; abbozzo?: boolean }) => request<SezOggetti>("POST", "/catalogo/oggetti", b),
  modificaOggetto: (id: number, b: OggettoCorpo) => request<SezOggetti>("PATCH", `/catalogo/oggetti/${id}`, b),
  archiviaOggetto: (id: number, a: boolean) => request<SezOggetti>("POST", `/catalogo/oggetti/${id}/${stato(a)}`),
  comportamenti: (id: number, b: ComportamentiCorpo) => request<SezOggetti>("PATCH", `/catalogo/oggetti/${id}/comportamenti`, b),
  opere: () => request<SezOpere>("GET", "/catalogo/opere"),
  creaOpera: (b: CorpoOpera & { base_id: number }) => request<SezOpere>("POST", "/catalogo/opere", b),
  /** le promesse e chi l'ha fatta: i numeri si cambiano con `modificaOggetto` */
  modificaOpera: (id: number, b: Partial<Pick<CorpoOpera, "promesse" | "fatta_da">>) => request<SezOpere>("PATCH", `/catalogo/opere/${id}`, b),
  rielabora: (istanza: number, b: Partial<CorpoOpera>) =>
    request<Risposte["OggettiIstanzeRielaboraEsito"]>("POST", `/oggetti/istanze/${istanza}/rielabora`, b),
  qualita: () => request<SezQualita>("GET", "/catalogo/qualita"),
  creaQualita: (b: QualitaCorpo & { nome: string }) => request<SezQualita>("POST", "/catalogo/qualita", b),
  modificaQualita: (id: number, b: QualitaCorpo & { archiviata?: boolean; sposta?: -1 | 1 }) => request<SezQualita>("PATCH", `/catalogo/qualita/${id}`, b),
  // le copie di un PG (il proprietario o il Master)
  indossa: (charId: number, istanza: number, alternativa?: number) =>
    request<Risposte["CharactersOggettiIndossaNuovoEsito"]>("POST", `/characters/${charId}/oggetti/${istanza}/indossa`,
      alternativa != null ? { alternativa } : {}),
  toglidiDosso: (charId: number, istanza: number) =>
    request<Risposte["CharactersOggettiTogliNuovoEsito"]>("POST", `/characters/${charId}/oggetti/${istanza}/togli`),
  usa: (charId: number, istanza: number, b: { bersaglio: BersaglioUso; oggetto?: number; tiri?: Record<string, number> }) =>
    request<EsitoUso>("POST", `/characters/${charId}/oggetti/${istanza}/usa`, { tiri: {}, ...b }),
  anteprimaUso: (charId: number, istanza: number, b: { bersaglio: BersaglioUso; oggetto?: number }) =>
    request<AnteprimaUso>("POST", `/characters/${charId}/oggetti/${istanza}/usa/anteprima`, { tiri: {}, ...b }),
  // D180: il giocatore passa a un altro PG e butta gli oggetti del suo PG (anche una parte della pila)
  destinatari: (charId: number) => request<Risposte["CharactersOggettiDestinatariEsito"]>("GET", `/characters/${charId}/oggetti/destinatari`),
  passa: (charId: number, istanza: number, pg_id: number, quantita?: number) =>
    request<Risposte["CharactersOggettiTogliNuovoEsito"]>("POST", `/characters/${charId}/oggetti/${istanza}/passa`,
      { pg_id, ...(quantita != null ? { quantita } : {}) }),
  butta: (charId: number, istanza: number, quantita?: number) =>
    request<Risposte["CharactersOggettiTogliNuovoEsito"]>("POST", `/characters/${charId}/oggetti/${istanza}/butta`,
      quantita != null ? { quantita } : {}),
  // per qualunque portatore (solo Master)
  indossaIstanza: (istanza: number, alternativa?: number) =>
    request<Risposte["OggettiIstanzeIndossaNuovoEsito"]>("POST", `/oggetti/istanze/${istanza}/indossa`, alternativa != null ? { alternativa } : {}),
  toglidiDossoIstanza: (istanza: number) =>
    request<Risposte["OggettiIstanzeTogliDiDossoNuovoEsito"]>("POST", `/oggetti/istanze/${istanza}/togli-di-dosso`),
  istanze: (tipo: TipoPortatore, id: number) => request<IstanzeDi>("GET", `/oggetti/${tipo}/${id}`),
  dai: (oggetto_id: number, tipo: TipoPortatore, id: number, quantita: number) =>
    request<Risposte["OggettiDaiNuovoEsito"]>("POST", "/oggetti/dai", { oggetto_id, portatore: { tipo, id }, quantita }),
  sposta: (istanza: number, tipo: TipoPortatore, id: number, quantita?: number) =>
    request<Risposte["OggettiIstanzeSpostaNuovoEsito"]>("POST", `/oggetti/istanze/${istanza}/sposta`,
      { portatore: { tipo, id }, ...(quantita != null ? { quantita } : {}) }),
  /** D714: gli status messi su una copia sola. `occulta`: 0 = lo vedono tutti, n = chi ha quella Lettura, null = nessuno */
  mettiStatus: (istanza: number, b: { status_id: number; durata_s?: number; stack?: number; valore?: number; occulta: number | null }) =>
    request<Risposte["OggettiStatusEsito"]>("POST", `/oggetti/istanze/${istanza}/status`, b),
  cambiaStatus: (riga: number, b: { durata_s?: number | null; stack?: number; valore?: number; occulta?: number | null }) =>
    request<Risposte["OggettiStatusEsito"]>("PATCH", `/oggetti/status/${riga}`, b),
  togliStatus: (riga: number) => request<Risposte["OggettiStatusEsito"]>("DELETE", `/oggetti/status/${riga}`),
  togli: (istanza: number, quantita?: number) =>
    request<Risposte["OggettiIstanzeToltoEsito"]>("DELETE", `/oggetti/istanze/${istanza}${quantita != null ? `?quantita=${quantita}` : ""}`),
};

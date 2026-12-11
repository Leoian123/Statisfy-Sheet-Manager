// Gli oggetti, pacchetto A (D159–D163, D168; revisione 0049), solo Master: le categorie e le definizioni nel catalogo
// (Mondo → Catalogo → Oggetti, Categorie degli oggetti), e il dare e spostare le istanze. Tutto per id.
// Pacchetto B: ciò che un oggetto fa (le statistiche che dà, ciò che concede, l'uso: D113, D164, D166), indossare,
// togliere e usare le copie di un PG.
import type { TipoPortatore } from "../lib/portatori";
import { request } from "./client";
import type { BonusCorpo, Concedibili, Concessione, RigaConcessione, RigaStatistica, StatisticaFonte, StatisticaScelta, ValeSe } from "./titoli";
import type { Character, IstanzaOggetto, SlotDef, SlotKey, UsoOggetto } from "./types";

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
  /** «abbozzo» (nato al volo, D6), «definita» o «archiviata» */
  stato?: string;
  /** le alternative: ciascuna l'insieme di slot che l'oggetto occupa tutti insieme (vuoto = non si indossa) */
  slot: SlotKey[][];
  requisiti: RequisitoOggetto[]; livello_richiesto: number | null;
  /** in corone: contratto, il programma non lo legge (D161) */
  valore: number | null; peso: number | null; durabilita_max: number | null; impilabile: boolean;
  /** D404: quanti incantesimi si scrivono in ogni copia (un grimorio); null = nessuno */
  slot_incantesimi?: number | null;
  /** D447: la rarità (chiave di una rarità del catalogo); null = non detta */
  rarita?: string | null; rarita_id?: number | null; rarita_nome?: string | null;
  /** D456: il danno base dell'arma scritto; null = dalla rarità */
  danno_base?: number | null;
  /** D456, D457: ciò che vale davvero (scritto, o dalla rarità) e i campi che vengono dalla rarità */
  effettivi?: { valore: number | null; arma: number[] | null };
  dalla_regola?: ("valore" | "arma")[];
  /** quante istanze ne esistono */
  copie: number; archiviata: boolean;
  /** pacchetto B: ciò che concede e le statistiche che dà, ognuna con «quando vale» (D164); l'uso (D166) */
  concessioni?: Concessione[]; statistiche?: StatisticaFonte[]; uso?: UsoOggetto | null;
}
export interface SezOggetti {
  id?: number; categorie: CategoriaOggetto[]; oggetti: DefinizioneOggetto[]; slot: SlotDef[];
  statistiche: { id: number; codice: string; nome: string }[];
  /** pacchetto B: da dove l'editor sceglie ciò che l'oggetto concede, le statistiche, l'abilità attiva dell'uso,
   *  gli stati («indossato» per primo: quello proposto) */
  concedibili?: Concedibili; statistiche_catalogo?: StatisticaScelta[];
  usi?: { id: number; nome: string; tipo?: string; archiviata: boolean }[]; stati?: ValeSe[];
  /** D172: come nasce una concessione nuova di abilità o status di un oggetto (vincolata) */
  vincolata_proposta?: boolean;
  note?: string[];
}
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
export interface EsitoUso { character: Character; eventi: string[]; passi: string[]; tiri: Record<string, number>; consumata: boolean; note: string[] }
export interface AnteprimaUso {
  stima: Record<string, Record<string, [number, number]>>; passi: string[]; colpire: number | null;
  richieste: { key: string; tipo: string; label: string; min: number; max: number; soglia: number | null }[];
}
export interface CategoriaCorpo { nome?: string; descrizione?: string | null; genitori?: number[]; alias?: string[] }
export interface OggettoCorpo {
  nome?: string; descrizione?: string | null; categorie?: number[]; slot?: SlotKey[][];
  requisiti?: { statistica_id: number; valore: number }[]; livello_richiesto?: number | null; valore?: number | null;
  peso?: number | null; durabilita_max?: number | null; impilabile?: boolean; alias?: string[];
  slot_incantesimi?: number | null; rarita?: string | null; danno_base?: number | null;
}
export interface IstanzeDi { tipo: TipoPortatore; id: number; istanze: IstanzaOggetto[] }

const stato = (archiviata: boolean) => (archiviata ? "archivia" : "ripristina");

export const oggettiApi = {
  sezione: () => request<SezOggetti>("GET", "/catalogo/oggetti"),
  creaCategoria: (b: CategoriaCorpo & { nome: string }) => request<SezOggetti>("POST", "/catalogo/categorie-oggetti", b),
  modificaCategoria: (id: number, b: CategoriaCorpo) => request<SezOggetti>("PATCH", `/catalogo/categorie-oggetti/${id}`, b),
  archiviaCategoria: (id: number, a: boolean) => request<SezOggetti>("POST", `/catalogo/categorie-oggetti/${id}/${stato(a)}`),
  /** `abbozzo` = nasce da un nome scritto al volo (D6): resta «da completare» finché non lo salvi dal catalogo */
  creaOggetto: (b: OggettoCorpo & { nome: string; abbozzo?: boolean }) => request<SezOggetti>("POST", "/catalogo/oggetti", b),
  modificaOggetto: (id: number, b: OggettoCorpo) => request<SezOggetti>("PATCH", `/catalogo/oggetti/${id}`, b),
  archiviaOggetto: (id: number, a: boolean) => request<SezOggetti>("POST", `/catalogo/oggetti/${id}/${stato(a)}`),
  comportamenti: (id: number, b: ComportamentiCorpo) => request<SezOggetti>("PATCH", `/catalogo/oggetti/${id}/comportamenti`, b),
  // le copie di un PG (il proprietario o il Master)
  indossa: (charId: number, istanza: number, alternativa?: number) =>
    request<{ character: Character; tolte: number[]; note: string[] }>("POST", `/characters/${charId}/oggetti/${istanza}/indossa`,
      alternativa != null ? { alternativa } : {}),
  toglidiDosso: (charId: number, istanza: number) =>
    request<{ character: Character; note: string[] }>("POST", `/characters/${charId}/oggetti/${istanza}/togli`),
  usa: (charId: number, istanza: number, b: { bersaglio: BersaglioUso; tiri?: Record<string, number> }) =>
    request<EsitoUso>("POST", `/characters/${charId}/oggetti/${istanza}/usa`, { tiri: {}, ...b }),
  anteprimaUso: (charId: number, istanza: number, b: { bersaglio: BersaglioUso }) =>
    request<AnteprimaUso>("POST", `/characters/${charId}/oggetti/${istanza}/usa/anteprima`, { tiri: {}, ...b }),
  // D180: il giocatore passa a un altro PG e butta gli oggetti del suo PG (anche una parte della pila)
  destinatari: (charId: number) => request<{ pg: { id: number; nome: string }[] }>("GET", `/characters/${charId}/oggetti/destinatari`),
  passa: (charId: number, istanza: number, pg_id: number, quantita?: number) =>
    request<{ character: Character; note: string[] }>("POST", `/characters/${charId}/oggetti/${istanza}/passa`,
      { pg_id, ...(quantita != null ? { quantita } : {}) }),
  butta: (charId: number, istanza: number, quantita?: number) =>
    request<{ character: Character; note: string[] }>("POST", `/characters/${charId}/oggetti/${istanza}/butta`,
      quantita != null ? { quantita } : {}),
  // per qualunque portatore (solo Master)
  indossaIstanza: (istanza: number, alternativa?: number) =>
    request<{ tolte: number[]; a: IstanzeDi; note: string[] }>("POST", `/oggetti/istanze/${istanza}/indossa`, alternativa != null ? { alternativa } : {}),
  toglidiDossoIstanza: (istanza: number) =>
    request<{ a: IstanzeDi; note: string[] }>("POST", `/oggetti/istanze/${istanza}/togli-di-dosso`),
  istanze: (tipo: TipoPortatore, id: number) => request<IstanzeDi>("GET", `/oggetti/${tipo}/${id}`),
  dai: (oggetto_id: number, tipo: TipoPortatore, id: number, quantita: number) =>
    request<{ ids: number[]; a: IstanzeDi }>("POST", "/oggetti/dai", { oggetto_id, portatore: { tipo, id }, quantita }),
  sposta: (istanza: number, tipo: TipoPortatore, id: number, quantita?: number) =>
    request<{ id: number; da: IstanzeDi; a: IstanzeDi }>("POST", `/oggetti/istanze/${istanza}/sposta`,
      { portatore: { tipo, id }, ...(quantita != null ? { quantita } : {}) }),
  togli: (istanza: number, quantita?: number) =>
    request<{ da: IstanzeDi }>("DELETE", `/oggetti/istanze/${istanza}${quantita != null ? `?quantita=${quantita}` : ""}`),
};

// Editor del catalogo (Mondo → Catalogo, solo Master): statistiche, risorse con formule e rigenerazioni, contesti,
// sfere, domini divini, dei, status e bestiario. Tutto si indica per id: nessun nome sta al posto di una voce.
// Nulla si cancella: si archivia. Ogni risposta è la sezione intera, con `id` = la voce appena creata o modificata.
import type { Risposte } from "./generated/tipi";
import { request } from "./client";
import type { RigaMod } from "./modificatori";
import type {
  BonusCorpo, RigaConcessione, RigaStatistica,
} from "./titoli";

const stato = (archiviata: boolean) => (archiviata ? "archivia" : "ripristina");

// ---------------------------------------------------------------- statistiche
export type StatisticaDef = Risposte["StatisticaDef"];
export type FlagDef = Risposte["FlagDef"];
export type SezStatistiche = Risposte["SezStatistiche"];
export interface StatisticaCorpo { codice?: string; nome?: string; descrizione?: string | null; flags?: string[]; alias?: string[] }

// ---------------------------------------------------------------- etichette (D368)
export type EtichettaDef = Risposte["EtichettaDef"];
export type SezEtichette = Risposte["SezEtichette"];
export interface EtichettaCorpo { nome?: string; descrizione?: string | null; alias?: string[] }

// ---------------------------------------------------------------- elenchi del mondo (D535)
export type TipoElenco = Risposte["TipoElenco"];
export type ElencoVoce = Risposte["ElencoVoce"];
export type SezElenchi = Risposte["Elenchi"];
export interface ElencoVoceCorpo { nome?: string; descrizione?: string | null; archiviata?: boolean; sposta?: -1 | 1 }

// ---------------------------------------------------------------- dotazioni (D527)
export type DotazioneDef = Risposte["DotazioneDef"];
export type SezDotazioni = Risposte["SezDotazioni"];
export interface DotazioneCorpo { nome?: string; descrizione?: string | null }

// ---------------------------------------------------------------- risorse, formule, contesti
export type TermineDef = Risposte["TermineDef"];
export type FormulaDef = Risposte["FormulaDef"];
export interface TermineCorpo { statistica_id?: number; risorsa_max_id?: number; moltiplicatore: number; divisore: number }
export interface FormulaCorpo { base: number; termini: TermineCorpo[]; fonte?: string }
export type RigenerazioneDef = Risposte["RigenerazioneDef"];
export interface RigenerazioneCorpo extends FormulaCorpo { ogni_secondi: number; mostra: boolean; etichetta?: string; unita?: string }
export type Aspetto = Risposte["Aspetto"];
export type RisorsaDef = Risposte["RisorsaDef"];
export type ContestoDef = Risposte["ContestoDef"];
export type SezRisorse = Risposte["SezRisorse"];
export interface RisorsaCorpo {
  nome?: string; descrizione?: string | null; colore?: string | null; aspetto?: Aspetto; segue_statistica?: boolean;
  alias?: string[]; max?: FormulaCorpo;
}
export interface ContestoCorpo { nome?: string; descrizione?: string | null; alias?: string[]; turno_scontro?: boolean; riposo_secondi?: number | null }

// ---------------------------------------------------------------- sfere, domini, dei
export type Giudizio = Risposte["Giudizio"];
export type SferaDef = Risposte["SferaDef"];
export type DominioDef = Risposte["DominioDef"];
export type DioDef = Risposte["DioDef"];
export type SezMagia = Risposte["SezMagia"];
export interface SferaCorpo {
  nome?: string; elemento?: string; campo?: string | null; pura?: boolean; compat_predefinita?: Giudizio;
  giudizi?: Record<string, Giudizio | null>; nota_compat?: string | null; metamagia_nome?: string | null;
  metamagia_testo?: string | null; note_gradi?: string | null; alias?: string[];
}
export interface DominioCorpo { nome?: string; descrizione?: string | null; alias?: string[]; genitore_id?: number | null }
export interface DioCorpo {
  /** D152: il dio nasce con il suo dominio. Alla creazione: `dominio` = il nome, obbligatorio (D158, D475: senza, il dio
   *  non si salva), `dominio_genitore_id` = da quale dominio deriva (non indicato: `dominio_di_partenza`, D157; `null`: da
   *  nessuno). Poi il dominio si cambia con `modificaDominio`: non si toglie né si scambia. Niente «originario» (D155):
   *  lo dice l'albero dei domini. */
  nome?: string; dominio?: string; dominio_genitore_id?: number | null; epiteto?: string; tono?: string; ambito?: string | null; voti?: string[];
  affini?: string[]; alias?: string[];
  /** D137: ciò che il dio dà. `statistiche` e `concessioni` si mandano intere; i `bonus` si aggiungono (D82). */
  statistiche?: RigaStatistica[]; concessioni?: RigaConcessione[]; bonus?: BonusCorpo[];
}

// ---------------------------------------------------------------- status
export type Polarita = Risposte["Polarita"]; // D466: neutro = né beneficio né danno (il predefinito)
/** D113 §6: quando un'istanza scade per durata, chi la portava riceve questo status per questi secondi. */
/** **L'applicazione di uno status** (D4, D131): la stessa forma in ogni veicolo. La durata ha tre tipi: `durata_s`
 *  in secondi, `perenne`, `finche_origine` (D124); nessuno = la durata suggerita dello status che arriva. Vuoti: uno
 *  stack, intensità 0, probabilità 100%. */
export interface Applicazione {
  status_id: number; durata_s: number | null; perenne: boolean; finche_origine: boolean; stack: number; valore: number;
  probabilita: number;
}
export type AllaScadenza = Risposte["AllaScadenza"];
export type CampoMostrato = Risposte["CampoMostrato"];
export type StatusPropri = Risposte["StatusPropri"];
export type StatusCat = Risposte["StatusCat"];
export type Combinazione = Risposte["Combinazione"];
export type SezStatus = Risposte["SezStatus"];
export interface StatusCorpo {
  nome?: string; descrizione?: string | null; polarita?: Polarita; parent_id?: number | null;
  /** D122: i genitori in più (oltre `parent_id`) e la regola di ramo; null = non dichiarata (si eredita) */
  genitori_ids?: number[]; unibile?: boolean | null; priorita?: number | null; eccezione_priorita?: number | null;
  flags?: string[]; stack_max?: number | null; soglia?: number | null; diventa_id?: number | null;
  durata_suggerita_s?: number | null; dispellabile?: boolean; tipo_danno?: string | null; danno_proprio?: boolean;
  durata_suggerita_origine?: boolean | null;
  alias?: string[];
  /** D113: le righe dello status, tutte. (`bonus` e `comportamenti` non si mandano: il server risponde 422.) */
  modificatori?: RigaMod[];
  /** D81: ciò che lo status concede diventa esattamente questo */
  concessioni?: RigaConcessione[];
  /** D113 §6, D131: un'applicazione di status completa; null = niente (o ereditato dal genitore) */
  alla_scadenza?: Applicazione | null;
  /** D717: che cosa di chi lo porta mostra a chi l'ha messo; vuoto = niente (o ereditato dal genitore) */
  mostra?: CampoMostrato[];
}

// ---------------------------------------------------------------- bestiario
export type CreaturaDef = Risposte["CreaturaDef"];
export type ScalaSpecie = Risposte["ScalaSpecie"];
export type StatisticaSpecie = Risposte["StatisticaSpecie"];
export type RaritaDef = Risposte["RaritaDef"];
export type SezBestiario = Risposte["SezBestiario"];
export interface CreaturaCorpo {
  nome?: string; descrizione?: string | null; livello_base?: number | null; rarita?: string | null; alias?: string[];
  statistiche?: { statistica_id: number; base: number; crescita: number }[]; cavalcabile?: boolean; concessioni?: RigaConcessione[];
  fugge_sotto_pct?: number | null; mosse?: { abilita_id: number; priorita: number }[];
}

const C = "/catalogo";
export const catalogoApi = {
  /** D495: archivia (o riporta) più voci insieme, con le regole di ogni tipo; tutto o niente. */
  inBlocco: (ids: number[], campi: { archiviata: boolean }) => request<Risposte["CatalogoInBloccoModificaEsito"]>("PATCH", `${C}/in-blocco`, { ids, campi }),
  /** D360: l'elenco unico «Da completare»: gli abbozzi di ogni tipo e le descrizioni che aspettano i loro pezzi */
  daCompletare: () => request<Risposte["CatalogoDaCompletareEsito"]>("GET", `${C}/da-completare`),
  statistiche: () => request<SezStatistiche>("GET", `${C}/statistiche`),
  creaStatistica: (b: StatisticaCorpo & { codice: string; nome: string }) => request<SezStatistiche>("POST", `${C}/statistiche`, b),
  modificaStatistica: (id: number, b: StatisticaCorpo) => request<SezStatistiche>("PATCH", `${C}/statistiche/${id}`, b),
  archiviaStatistica: (id: number, a: boolean) => request<SezStatistiche>("POST", `${C}/statistiche/${id}/${stato(a)}`),
  /** D535: ambienti, categorie di bottino, modi di acquisizione, rapporti fra razze */
  elenchi: () => request<SezElenchi>("GET", `${C}/elenchi`),
  creaInElenco: (tipo: TipoElenco, b: { nome: string; descrizione?: string | null }) => request<SezElenchi>("POST", `${C}/elenchi`, { tipo, ...b }),
  modificaInElenco: (id: number, b: ElencoVoceCorpo) => request<SezElenchi>("PATCH", `${C}/elenchi/${id}`, b),
  /** D368: le etichette delle meccaniche. `abbozzo` (solo alla creazione) = nata al volo dall'editor delle meccaniche */
  etichette: () => request<SezEtichette>("GET", `${C}/etichette`),
  creaEtichetta: (b: EtichettaCorpo & { nome: string; abbozzo?: boolean }) => request<SezEtichette>("POST", `${C}/etichette`, b),
  modificaEtichetta: (id: number, b: EtichettaCorpo) => request<SezEtichette>("PATCH", `${C}/etichette/${id}`, b),
  /** D477: le etichette che una voce del catalogo porta, per id */
  etichettePortate: (voce: number) => request<{ voce_id: number; etichette: number[] }>("GET", `${C}/etichette/portate/${voce}`),
  impostaEtichettePortate: (voce: number, etichette_ids: number[]) =>
    request<{ voce_id: number; etichette: number[] }>("PUT", `${C}/etichette/portate/${voce}`, { etichette_ids }),
  dotazioni: () => request<SezDotazioni>("GET", `${C}/dotazioni`),
  creaDotazione: (b: DotazioneCorpo & { nome: string }) => request<SezDotazioni>("POST", `${C}/dotazioni`, b),
  modificaDotazione: (id: number, b: DotazioneCorpo) => request<SezDotazioni>("PATCH", `${C}/dotazioni/${id}`, b),
  archiviaDotazione: (id: number, a: boolean) => request<SezDotazioni>("POST", `${C}/dotazioni/${id}/${stato(a)}`),
  archiviaEtichetta: (id: number, a: boolean) => request<SezEtichette>("POST", `${C}/etichette/${id}/${stato(a)}`),

  risorse: () => request<SezRisorse>("GET", `${C}/risorse`),
  creaRisorsa: (b: RisorsaCorpo & { codice: string; nome: string }) => request<SezRisorse>("POST", `${C}/risorse`, b),
  modificaRisorsa: (id: number, b: RisorsaCorpo) => request<SezRisorse>("PATCH", `${C}/risorse/${id}`, b),
  archiviaRisorsa: (id: number, a: boolean) => request<SezRisorse>("POST", `${C}/risorse/${id}/${stato(a)}`),
  rigenerazione: (id: number, contesto: number, b: RigenerazioneCorpo) =>
    request<SezRisorse>("PUT", `${C}/risorse/${id}/rigenerazioni/${contesto}`, b),
  togliRigenerazione: (id: number, contesto: number) => request<SezRisorse>("DELETE", `${C}/risorse/${id}/rigenerazioni/${contesto}`),
  assegnaRisorsa: (id: number, pg: number, ha: boolean) => request<SezRisorse>(ha ? "PUT" : "DELETE", `${C}/risorse/${id}/personaggi/${pg}`),
  creaContesto: (b: ContestoCorpo & { nome: string }) => request<SezRisorse>("POST", `${C}/contesti`, b),
  modificaContesto: (id: number, b: ContestoCorpo) => request<SezRisorse>("PATCH", `${C}/contesti/${id}`, b),
  archiviaContesto: (id: number, a: boolean) => request<SezRisorse>("POST", `${C}/contesti/${id}/${stato(a)}`),

  magia: () => request<SezMagia>("GET", `${C}/magia`),
  creaSfera: (b: SferaCorpo & { codice: string }) => request<SezMagia>("POST", `${C}/sfere`, b),
  modificaSfera: (id: number, b: SferaCorpo) => request<SezMagia>("PATCH", `${C}/sfere/${id}`, b),
  archiviaSfera: (id: number, a: boolean) => request<SezMagia>("POST", `${C}/sfere/${id}/${stato(a)}`),
  modificaDominio: (id: number, b: DominioCorpo) => request<SezMagia>("PATCH", `${C}/domini/${id}`, b),
  /** D340: un dominio senza dio (il Maleficium), radice se `genitore_id` è vuoto */
  creaDominio: (b: DominioCorpo & { nome: string }) => request<Risposte["CatalogoDominiNuovoEsito"]>("POST", `${C}/domini`, b),
  archiviaDominio: (id: number, a: boolean) => request<SezMagia>("POST", `${C}/domini/${id}/${stato(a)}`),
  creaDio: (b: DioCorpo & { nome: string }) => request<SezMagia>("POST", `${C}/dei`, b),
  modificaDio: (id: number, b: DioCorpo) => request<SezMagia>("PATCH", `${C}/dei/${id}`, b),
  archiviaDio: (id: number, a: boolean) => request<SezMagia>("POST", `${C}/dei/${id}/${stato(a)}`),

  status: () => request<SezStatus>("GET", "/status"),
  creaStatus: (b: StatusCorpo & { nome: string }) => request<SezStatus>("POST", "/status", b),
  modificaStatus: (id: number, b: StatusCorpo) => request<SezStatus>("PATCH", `/status/${id}`, b),
  archiviaStatus: (id: number, a: boolean) => request<SezStatus>("POST", `/status/${id}/${stato(a)}`),
  creaCombinazione: (a: number, b: number, risultato: number | null) =>
    request<SezStatus>("POST", "/status/combinazioni", { status_a: a, status_b: b, risultato }),
  eliminaCombinazione: (id: number) => request<SezStatus>("DELETE", `/status/combinazioni/${id}`),

  creature: () => request<SezBestiario>("GET", `${C}/creature`),
  creaCreatura: (b: CreaturaCorpo & { nome: string; abbozzo?: boolean }) => request<SezBestiario>("POST", `${C}/creature`, b),
  modificaCreatura: (id: number, b: CreaturaCorpo) => request<SezBestiario>("PATCH", `${C}/creature/${id}`, b),
  archiviaCreatura: (id: number, a: boolean) => request<SezBestiario>("POST", `${C}/creature/${id}/${stato(a)}`),
  crescita: (rarita: string, valore: number) => request<SezBestiario>("PUT", `${C}/creature/crescita/${encodeURIComponent(rarita)}`, { valore }),
};

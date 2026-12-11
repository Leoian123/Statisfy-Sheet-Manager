// Editor del catalogo (Mondo → Catalogo, solo Master): statistiche, risorse con formule e rigenerazioni, contesti,
// sfere, domini divini, dei, status e bestiario. Tutto si indica per id: nessun nome sta al posto di una voce.
// Nulla si cancella: si archivia. Ogni risposta è la sezione intera, con `id` = la voce appena creata o modificata.
import type { TipoPossessore } from "../lib/portatori";
import type { RigaDaCompletare } from "../lib/daCompletare";
import { request } from "./client";
import type { Modificatore, RigaMod } from "./modificatori";
import type {
  BonusCorpo, Concedibili, Concessione, RigaConcessione, RigaStatistica, StatisticaFonte, StatisticaScelta,
} from "./titoli";

interface Voce { id: number; nome: string; alias: string[]; archiviata: boolean }
const stato = (archiviata: boolean) => (archiviata ? "archivia" : "ripristina");

// ---------------------------------------------------------------- statistiche
export interface StatisticaDef extends Voce {
  codice: string; descrizione: string; di_sistema: boolean;
  /** fra `fede`, `fortuna` e `autorita` (D364) */
  flags: string[];
  /** quante schede la hanno */
  portatori: number;
}
export interface FlagDef { key: string; testo: string }
export interface SezStatistiche { id?: number; statistiche: StatisticaDef[]; flags: FlagDef[] }
export interface StatisticaCorpo { codice?: string; nome?: string; descrizione?: string | null; flags?: string[]; alias?: string[] }

// ---------------------------------------------------------------- etichette (D368)
/** Un'etichetta del catalogo («Proiettile», «Arma»): una meccanica la indica per id. `abbozzo` = nata al volo. */
export interface EtichettaDef extends Voce { descrizione: string; stato: string; abbozzo: boolean }
export interface SezEtichette { id?: number; etichette: EtichettaDef[] }
export interface EtichettaCorpo { nome?: string; descrizione?: string | null; alias?: string[] }

// ---------------------------------------------------------------- dotazioni (D527)
/** Una dotazione: ciò che ogni PG ha dalla nascita. Le concessioni si scrivono con `ConcessioniFonte`. */
export interface DotazioneDef extends Omit<Voce, "alias"> { descrizione: string; stato: string; abbozzo: boolean }
export interface SezDotazioni { id?: number; dotazioni: DotazioneDef[]; note?: string[] }
export interface DotazioneCorpo { nome?: string; descrizione?: string | null }

// ---------------------------------------------------------------- risorse, formule, contesti
/** Un termine: una statistica **oppure** il massimo di una risorsa, per id. */
export interface TermineDef { stat_id: number | null; risorsa_id: number | null; ref: string; molt: number; div: number }
export interface FormulaDef { base: number; fonte: string; termini: TermineDef[]; testo: string }
export interface TermineCorpo { statistica_id?: number; risorsa_max_id?: number; moltiplicatore: number; divisore: number }
export interface FormulaCorpo { base: number; termini: TermineCorpo[]; fonte?: string }
export interface RigenerazioneDef {
  contesto_id: number; ogni_secondi: number; mostra: boolean; chiave: string | null; etichetta: string; unita: string;
  formula: FormulaDef;
}
export interface RigenerazioneCorpo extends FormulaCorpo { ogni_secondi: number; mostra: boolean; etichetta?: string; unita?: string }
export type Aspetto = "barra" | "tacche";
export interface RisorsaDef extends Voce {
  codice: string; descrizione: string; colore: string; aspetto: Aspetto; di_sistema: boolean; segue_statistica: boolean;
  max: FormulaDef; rigenerazioni: RigenerazioneDef[];
  /** quante schede ne hanno la riga */
  righe: number;
}
export interface ContestoDef extends Voce {
  descrizione: string; turno_scontro: boolean; riposo: boolean; riposo_secondi: number | null;
  /** quante risorse hanno una regola in questo contesto */
  regole: number;
}
export interface SezRisorse {
  id?: number;
  risorse: RisorsaDef[];
  contesti: ContestoDef[];
  statistiche: { id: number; codice: string; nome: string; di_sistema: boolean; archiviata: boolean }[];
  /** per ogni PG, gli id delle risorse del catalogo (non di sistema) che possiede */
  personaggi: { id: number; nome: string; risorse: number[] }[];
  aspetti: Aspetto[];
  turno_secondi: number;
}
export interface RisorsaCorpo {
  nome?: string; descrizione?: string | null; colore?: string | null; aspetto?: Aspetto; segue_statistica?: boolean;
  alias?: string[]; max?: FormulaCorpo;
}
export interface ContestoCorpo { nome?: string; descrizione?: string | null; alias?: string[]; turno_scontro?: boolean; riposo_secondi?: number | null }

// ---------------------------------------------------------------- sfere, domini, dei
export type Giudizio = "S" | "N" | "W" | "D";
export interface SferaDef extends Voce {
  codice: string; elemento: string; campo: string; pura: boolean; compat_predefinita: Giudizio;
  /** {id dell'altra sfera: giudizio}; per le altre vale `compat_predefinita` */
  giudizi: Record<string, Giudizio>;
  nota_compat: string; metamagia_nome: string; metamagia_testo: string; note_gradi: string;
}
/** D152: i domini sono un albero (`genitore_id` = il dominio da cui deriva; vuoto = da nessuno) e ognuno è di un dio
 *  solo (`dio_id`, `dio`). D340: avere un dio è un pezzo che può mancare (il Maleficium): `dio_id` e `dio` vuoti. */
export interface DominioDef extends Voce {
  descrizione: string; genitore_id: number | null; genitore: string; dio_id: number | null; dio: string;
  /** D475: il dio a cui il dominio risponde per miracoli e devozione: il suo, o quello del dominio padre */
  risponde_a?: { id: number; nome: string } | null;
}
export interface DioDef extends Voce {
  chiave: string; dominio_id: number | null; dominio: string; epiteto: string; tono: string; ambito: string;
  voti: string[]; affini: string[];
  /** D137: il dio è una fonte, come una classe. Ciò che dà (le statistiche e le concessioni, vincolate o no) e chi gli
   *  è devoto. */
  statistiche: StatisticaFonte[]; concessioni: Concessione[]; devoti: { tipo: TipoPossessore; id: number; nome: string }[];
}
export interface SezMagia {
  id?: number;
  /** ciò che una modifica di un dio ha fatto ai suoi devoti (ciò che è stato consegnato) */
  note?: string[];
  sfere: SferaDef[]; domini: DominioDef[]; dei: DioDef[];
  /** D157: da quale dominio deriva un dio nuovo se il Master non lo cambia («Luce», se c'è e non è archiviata;
   *  altrimenti un'altra radice non archiviata; `null` = da nessuno). */
  dominio_di_partenza: number | null;
  /** D137: ciò che l'editor di un dio può concedere e le statistiche fra cui sceglie */
  concedibili: Concedibili; statistiche_catalogo: StatisticaScelta[];
  giudizi: { key: Giudizio; nome: string; tono: string }[];
  nature: { key: string; nome: string; testo: string }[];
}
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
export type Polarita = "buono" | "cattivo" | "neutro"; // D466: neutro = né beneficio né danno (il predefinito)
/** D113 §6: quando un'istanza scade per durata, chi la portava riceve questo status per questi secondi. */
/** **L'applicazione di uno status** (D4, D131): la stessa forma in ogni veicolo. La durata ha tre tipi: `durata_s`
 *  in secondi, `perenne`, `finche_origine` (D124); nessuno = la durata suggerita dello status che arriva. Vuoti: uno
 *  stack, intensità 0, probabilità 100%. */
export interface Applicazione {
  status_id: number; durata_s: number | null; perenne: boolean; finche_origine: boolean; stack: number; valore: number;
  probabilita: number;
}
/** D113 §6, D131: «alla scadenza applica» come lo legge l'editor, con il nome dello status che arriva. */
export interface AllaScadenza extends Applicazione { nome: string | null }
/** Ciò che lo status dice di suo: vuoto = ereditato dal genitore (o non definito). */
export interface StatusPropri {
  durata_suggerita_s: number | null; stack_max: number | null; soglia: number | null;
  /** D124: il suggerimento è «finché l'origine lo mantiene» (null = non dichiarato: si eredita) */
  durata_suggerita_origine?: boolean | null;
  diventa_id: number | null; tipo_danno: string | null; alla_scadenza: AllaScadenza | null;
  /** D122: la regola di ramo come lo status la dichiara (null = non dichiarata: si eredita) */
  unibile: boolean | null; priorita: number | null; eccezione_priorita: number | null;
}
export interface StatusCat extends Voce {
  descrizione: string | null; parent_id: number | null; polarita: Polarita; dispellabile: boolean;
  /** valori effettivi, eredità compresa */
  durata_suggerita_s: number | null; stack_max: number | null; soglia: number | null;
  /** D124: il suggerimento è «finché l'origine lo mantiene» (null = non dichiarato: si eredita) */
  durata_suggerita_origine?: boolean | null;
  diventa_id: number | null; tipo_danno: string | null;
  /** D113 §6, D131: «alla scadenza applica», eredità compresa (l'applicazione si eredita intera) */
  alla_scadenza: AllaScadenza | null;
  /** D122: i genitori diretti (il primo è `parent_id`) e la regola di ramo come vale (ereditata) */
  genitori_ids: number[]; unibile: boolean; priorita: number; eccezione_priorita: number | null;
  /** D113: tutti i flag dello status, comportamenti compresi, propri ed ereditati. Quelli propri sono quelli che il
   *  genitore non ha (`lib/catalogo.ts::flagPropri`). */
  flags: string[];
  propri: StatusPropri;
  /** D113: ciò che lo status cambia ai numeri di chi lo ha addosso: le sue righe (l'editor le scrive) e quelle dei
   *  genitori (`da_id`, in sola lettura). */
  modificatori: Modificatore[];
  modificatori_ereditati: (Modificatore & { da_id?: number })[];
  /** D81, D113 §1: ciò che lo status concede a chi lo ha addosso (abilità e status del catalogo): le sue, e quelle
   *  degli status da cui deriva (`da_id`), che chi lo porta riceve allo stesso modo. Ciò che lo status fa da sé sta
   *  nei suoi flag e nei suoi modificatori. */
  concessioni: Concessione[];
  concessioni_ereditate: (Concessione & { da_id: number })[];
}
/** D122: `risultato` null = i due status si tolgono e non nasce nulla. */
export interface Combinazione { id: number; a: number; b: number; risultato: number | null; a_nome: string | null; b_nome: string | null; risultato_nome: string | null }
export interface SezStatus {
  id?: number;
  /** ciò che è successo a chi ha addosso lo status dopo aver cambiato le sue concessioni (D81) */
  note?: string[];
  /** le abilità e gli status fra cui scegliere che cosa lo status concede */
  concedibili: Concedibili;
  status: StatusCat[];
  combinazioni: Combinazione[];
  turno_secondi: number;
  flags: { key: string; testo: string; modificatore: boolean }[];
  tipi_danno: { rif: string; nome: string; origine: string; archiviata: boolean }[];
  /** {flag: id dello status che il motore usa quando applica da solo quell'effetto} */
  basi: Record<string, number>;
  /** D122: la priorità della regola di ramo (1), con cui si confronta un'eccezione «si unisce comunque» */
  priorita_regola: number;
}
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
}

// ---------------------------------------------------------------- bestiario
export interface CreaturaDef extends Voce {
  /** `rarita` = la chiave della scala chiusa (passo 9); `rarita_nome` = come si mostra */
  descrizione: string; livello_base: number | null; rarita: string | null; rarita_id?: number | null; rarita_nome: string; stato: string;
  /** nata da un nome scritto in un incontro, non ancora curata */
  abbozzo: boolean;
  esemplari: number;
  /** D345 (revisione 0074): le statistiche al livello di riferimento (il livello di base; vuoto = 1) e la crescita per livello */
  statistiche: StatisticaSpecie[];
  /** D344: se si può cavalcare */
  cavalcabile: boolean;
  /** D346: le abilità (e il resto) che la specie dà ai suoi esemplari, come per ogni fonte */
  concessioni: Concessione[];
  /** D427: i numeri che un esemplare riceve dalla scala entrando in uno scontro; `dalla_regola` = ciò che la specie
   *  non scrive e vale come lo legge lo scontro (livello 0, prima rarità, taglia normale) */
  scala?: ScalaSpecie;
}
export interface ScalaSpecie {
  livello: number; rarita: string; taglia: string; vita: number; danno: number; arma: [number, number];
  dalla_regola: ("livello" | "rarita" | "taglia")[];
}
export interface StatisticaSpecie { statistica_id: number; codice: string; nome: string; base: number; crescita: number }
/** Un livello della scala chiusa delle rarità (passo 9, D18): chiave stabile, nome mostrato, posizione. */
export interface RaritaDef { chiave: string; nome: string; grado: number }
export interface SezBestiario {
  id?: number; note?: string[]; creature: CreaturaDef[]; rarita: RaritaDef[];
  /** D345: quanto ogni rarità moltiplica la crescita per livello (una regola del Master) */
  crescita: { chiave: string; valore: number }[];
  /** le statistiche del catalogo fra cui scegliere */
  statistiche: { id: number; codice: string; nome: string; archiviata: boolean }[];
  concedibili: Concedibili;
}
export interface CreaturaCorpo {
  nome?: string; descrizione?: string | null; livello_base?: number | null; rarita?: string | null; alias?: string[];
  statistiche?: { statistica_id: number; base: number; crescita: number }[]; cavalcabile?: boolean; concessioni?: RigaConcessione[];
}

const C = "/catalogo";
export const catalogoApi = {
  /** D495: archivia (o riporta) più voci insieme, con le regole di ogni tipo; tutto o niente. */
  inBlocco: (ids: number[], campi: { archiviata: boolean }) => request<{ cambiati: number; nomi: string[]; testo: string }>("PATCH", `${C}/in-blocco`, { ids, campi }),
  /** D360: l'elenco unico «Da completare»: gli abbozzi di ogni tipo e le descrizioni che aspettano i loro pezzi */
  daCompletare: () => request<{ righe: RigaDaCompletare[] }>("GET", `${C}/da-completare`),
  statistiche: () => request<SezStatistiche>("GET", `${C}/statistiche`),
  creaStatistica: (b: StatisticaCorpo & { codice: string; nome: string }) => request<SezStatistiche>("POST", `${C}/statistiche`, b),
  modificaStatistica: (id: number, b: StatisticaCorpo) => request<SezStatistiche>("PATCH", `${C}/statistiche/${id}`, b),
  archiviaStatistica: (id: number, a: boolean) => request<SezStatistiche>("POST", `${C}/statistiche/${id}/${stato(a)}`),
  /** D368: le etichette delle meccaniche. `abbozzo` (solo alla creazione) = nata al volo dall'editor delle meccaniche */
  etichette: () => request<SezEtichette>("GET", `${C}/etichette`),
  creaEtichetta: (b: EtichettaCorpo & { nome: string; abbozzo?: boolean }) => request<SezEtichette>("POST", `${C}/etichette`, b),
  modificaEtichetta: (id: number, b: EtichettaCorpo) => request<SezEtichette>("PATCH", `${C}/etichette/${id}`, b),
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
  creaDominio: (b: DominioCorpo & { nome: string }) => request<SezMagia & { id: number }>("POST", `${C}/domini`, b),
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

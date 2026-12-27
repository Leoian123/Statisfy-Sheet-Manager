// Il lavoro dell'artigiano (D643–D670): i moduli dei pezzi, dei progetti e della conferma, e le frasi del banco. Funzioni
// pure: che cosa sia valido lo decide il server, qui si leggono i campi scritti a mano. Ogni riferimento è un id.
import { esitoScelta, type SceltaOpere } from "./alPosto.ts";
import type { CompatibilitaAbilita, LavoroEsito, LavoroIntero, PezzoAlBanco, PezzoDef, ProgettoDef, ScelteProposta, SezVersioni, StimaLavoro } from "../api/lavoro.ts";
import { numero, testoNumero } from "./catalogo.ts";
import { n as nn } from "./format.ts";
import { regola, romano, voc } from "./vocabolari.ts";

/** D696: a che punto è chi lavora in una promessa. Il grado lo alza il Master: quante opere l'hanno fatta glielo dice qui. */
export const testoMaestria = (p: { maestria: number; opere?: number }) =>
  [`Maestria ${romano(p.maestria)}`, p.maestria > 1 ? `tempo e fatica divisi per ${p.maestria}` : "",
    p.maestria > 1 && regola("lavoro_maestria_forza") > 0 ? `rende il ${nn((p.maestria - 1) * regola("lavoro_maestria_forza"))}% in più` : "", p.opere ? `${p.opere} ${p.opere === 1 ? "opera fatta" : "opere fatte"}` : ""].filter(Boolean).join(" · ");

export type CosaPezzo = PezzoDef["effetti"][number]["cosa"];
export interface RigaMateriale { oggetto_id: string; quantita: string }
export interface RigaEffetto { cosa: CosaPezzo; rif: string; valore: string }
export interface BozzaPezzo {
  nome: string; descrizione: string; abilita: string; statistica: string; ausiliarie: string[]; difficolta: string; difetto: string;
  deriva: string; effetti: RigaEffetto[]; materiali: RigaMateriale[];
}
export interface BozzaProgetto {
  nome: string; descrizione: string; rielabora: boolean; oggetto: string; categoria: string; livello: string; quanti: string; deriva: string;
  pezzi: string[]; requisiti: { statistica_id: string; valore: string }[]; materiali: RigaMateriale[];
  qualita: string; opera: string; grado: string; classe: string;
}

interface Materiale { oggetto_id: number; quantita: number }
type PezzoParziale = Omit<CorpoPezzo, "abilita_id" | "statistica_id"> & { abilita_id: number | null; statistica_id: number | null };
export interface CorpoPezzo {
  nome: string; descrizione: string | null; abilita_id: number; statistica_id: number; ausiliarie: number[]; difficolta: number | null;
  difetto_id: number | null; deriva_da_id: number | null;
  effetti: { cosa: CosaPezzo; statistica_id: number | null; abilita_id: number | null; status_id: number | null; valore: number | null }[]; materiali: Materiale[];
}
export interface CorpoProgetto {
  nome: string; descrizione: string | null; oggetto_id: number | null; categoria_id: number | null; livello_richiesto: number | null; quanti: number;
  deriva_da_id: number | null; pezzi: number[]; requisiti: { statistica_id: number; valore: number }[]; materiali: Materiale[];
  qualita_id: number | null; opera_id?: number | null; grado_richiesto: number | null; classe_id: number | null;
}

const idDi = (v: string) => (v ? Number(v) : null);
const testoId = (v: number | null | undefined) => (v == null ? "" : String(v));
const righeMateriali = (m: { oggetto_id: number; quantita: number }[]) => m.map((x) => ({ oggetto_id: String(x.oggetto_id), quantita: testoNumero(x.quantita) }));
export const conStatistica = (c: CosaPezzo) => c === "statistica" || c === "requisito" || c === "alleggerisce";
/** Un pezzo che dà un'abilità, toglie uno status o smonta l'oggetto non ha un numero (D716, D718). */
export const senzaValore = (c: CosaPezzo) => c === "abilita" || c === "toglie" || c === "smonta";
/** Chi smonta non dice altro: né che cosa cambia, né quanto. */
const conRif = (c: CosaPezzo) => conStatistica(c) || c === "abilita" || c === "toglie";

export const bozzaPezzo = (p: PezzoDef | null): BozzaPezzo => ({
  nome: p?.nome ?? "", descrizione: p?.descrizione ?? "", abilita: testoId(p?.abilita_id), statistica: testoId(p?.statistica_id),
  ausiliarie: (p?.ausiliarie ?? []).map((a) => String(a.id)), difficolta: testoNumero(p?.difficolta), difetto: testoId(p?.difetto_id),
  deriva: testoId(p?.deriva_da_id), effetti: (p?.effetti ?? []).map((e) => ({ cosa: e.cosa, rif: testoId(e.statistica_id ?? e.abilita_id ?? e.status_id), valore: testoNumero(e.valore) })),
  materiali: righeMateriali(p?.materiali ?? []),
});

export const bozzaProgetto = (p: ProgettoDef | null): BozzaProgetto => ({
  nome: p?.nome ?? "", descrizione: p?.descrizione ?? "", rielabora: !!p && p.oggetto_id == null, oggetto: testoId(p?.oggetto_id), categoria: testoId(p?.categoria_id),
  livello: testoNumero(p?.livello_richiesto), quanti: testoNumero(p?.quanti ?? 1), deriva: testoId(p?.deriva_da_id),
  pezzi: (p?.pezzi ?? []).map((x) => String(x.id)),
  requisiti: (p?.requisiti ?? []).map((r) => ({ statistica_id: String(r.statistica_id), valore: testoNumero(r.valore) })),
  materiali: righeMateriali(p?.materiali ?? []),
  qualita: testoId(p?.qualita_id), opera: testoId(p?.opera_id), grado: testoNumero(p?.grado_richiesto), classe: testoId(p?.classe_id),
});

/** Ciò che riguarda la ricetta: si cambia anche dopo il primo lavoro. Con una qualità diversa l'opera di prima non vale più, e la
    toglie il server: non si rimanda. */
export const campiRicetta = (c: CorpoProgetto, prima: ProgettoDef) => ({
  qualita_id: c.qualita_id, grado_richiesto: c.grado_richiesto, classe_id: c.classe_id,
  ...(c.qualita_id === prima.qualita_id && c.opera_id !== prima.opera_id ? { opera_id: c.opera_id } : {}),
});

const intero = (v: string) => { const n = numero(v); return n != null && Number.isInteger(n) && n >= 1 ? n : null; };

/** I materiali scritti a mano; un testo = che cosa non va. */
function materiali(righe: RigaMateriale[]): Materiale[] | string {
  if (righe.some((r) => !r.oggetto_id || intero(r.quantita) == null)) return "Ogni materiale ha un oggetto e una quantità, da 1 in su.";
  if (new Set(righe.map((r) => r.oggetto_id)).size !== righe.length) return "Lo stesso materiale c'è due volte.";
  return righe.map((r) => ({ oggetto_id: Number(r.oggetto_id), quantita: intero(r.quantita) ?? 1 }));
}

export function corpoPezzo(m: BozzaPezzo): CorpoPezzo | string {
  if (!m.nome.trim()) return "Scrivi che cosa promette il pezzo.";
  if (!m.abilita) return "Scegli l'abilità con cui si fa.";
  if (!m.statistica) return "Scegli la statistica con cui si fa.";
  const c = leggiPezzo(m);
  return typeof c === "string" ? c : { ...c, abilita_id: Number(m.abilita), statistica_id: Number(m.statistica) };
}

/** Il pezzo com'è scritto: abilità e statistica possono mancare ancora (in una proposta le dice il Master). */
function leggiPezzo(m: BozzaPezzo): PezzoParziale | string {
  if (!m.nome.trim()) return "Scrivi che cosa promette il pezzo.";
  if (m.ausiliarie.some((a) => !a) || new Set([m.abilita, ...m.ausiliarie]).size !== m.ausiliarie.length + 1) return "Le abilità che aiutano sono tutte diverse, e diverse da quella principale.";
  const d = numero(m.difficolta);
  if (d != null && !(d >= 0)) return "La difficoltà è un numero da 0 in su, oppure vuota.";
  for (const e of m.effetti) {
    const v = numero(e.valore);
    if (conRif(e.cosa) && !e.rif) return "Scegli che cosa cambia in ogni riga, o toglila.";
    if (!senzaValore(e.cosa) && v != null && !(v > 0)) return "Il valore è un numero maggiore di 0, oppure vuoto.";
    if (e.cosa === "requisito" && v == null) return "Scrivi il valore del requisito.";
    if (e.cosa === "alleggerisce" && !(v != null && v < 100)) return "Scrivi di quanto scende il requisito, da 1 a 99 su cento.";
  }
  const mat = materiali(m.materiali);
  if (typeof mat === "string") return mat;
  return {
    nome: m.nome.trim(), descrizione: m.descrizione.trim() || null, abilita_id: idDi(m.abilita), statistica_id: idDi(m.statistica),
    ausiliarie: m.ausiliarie.map(Number), difficolta: d, difetto_id: idDi(m.difetto), deriva_da_id: idDi(m.deriva),
    effetti: m.effetti.map((e) => ({ cosa: e.cosa, statistica_id: conStatistica(e.cosa) ? idDi(e.rif) : null,
      abilita_id: e.cosa === "abilita" ? idDi(e.rif) : null, status_id: e.cosa === "toglie" ? idDi(e.rif) : null, valore: senzaValore(e.cosa) ? null : numero(e.valore) })),
    materiali: mat,
  };
}

export function corpoProgetto(m: BozzaProgetto): CorpoProgetto | string {
  if (!m.nome.trim()) return "Dai un nome al progetto.";
  if (!m.rielabora && !m.oggetto) return "Scegli l'oggetto di base.";
  const c = leggiProgetto(m);
  if (typeof c === "string") return c;
  if (!m.pezzi.length || m.pezzi.some((p) => !p)) return "Un progetto ha almeno un pezzo.";
  if (new Set(m.pezzi).size !== m.pezzi.length) return "Lo stesso pezzo c'è due volte.";
  return { ...c, pezzi: m.pezzi.map(Number) };
}

/** Il progetto com'è scritto, senza guardare i pezzi: l'oggetto di base può mancare ancora (in una proposta lo dice il Master). */
function leggiProgetto(m: BozzaProgetto): Omit<CorpoProgetto, "pezzi"> | string {
  if (!m.nome.trim()) return "Dai un nome al progetto.";
  const livello = m.livello.trim() ? intero(m.livello) : null;
  if (m.livello.trim() && livello == null) return "Il livello richiesto è un intero da 1 in su, oppure vuoto.";
  const quanti = m.rielabora ? 1 : intero(m.quanti);
  if (quanti == null) return "Quanti ne escono: un intero da 1 in su.";
  if (m.requisiti.some((r) => !r.statistica_id || !((numero(r.valore) ?? 0) > 0))) return "Ogni requisito ha una statistica e un valore maggiore di 0.";
  if (new Set(m.requisiti.map((r) => r.statistica_id)).size !== m.requisiti.length) return "Una statistica compare due volte fra i requisiti.";
  const grado = m.grado.trim() ? intero(m.grado) : null;
  if (m.grado.trim() && grado == null) return "Il grado richiesto è un intero da 1 in su, oppure vuoto.";
  const mat = materiali(m.materiali);
  if (typeof mat === "string") return mat;
  return {
    nome: m.nome.trim(), descrizione: m.descrizione.trim() || null, oggetto_id: m.rielabora ? null : idDi(m.oggetto), categoria_id: m.rielabora ? idDi(m.categoria) : null,
    livello_richiesto: livello, quanti, deriva_da_id: idDi(m.deriva),
    requisiti: m.requisiti.map((r) => ({ statistica_id: Number(r.statistica_id), valore: numero(r.valore) ?? 0 })), materiali: mat,
    qualita_id: idDi(m.qualita), opera_id: idDi(m.opera), grado_richiesto: grado, classe_id: idDi(m.classe),
  };
}

/* ---------------------------------------------------------------- la proposta di un giocatore (D644, D645) */

/** Una promessa della proposta: un pezzo che c'è già (`pezzoId`), oppure uno nuovo con i suoi campi. */
export interface BozzaPromessa extends BozzaPezzo { pezzoId: string }
export interface BozzaProposta extends BozzaProgetto { promesse: BozzaPromessa[]; nuove: BozzaNuova[] }

/** Una voce che il catalogo non ha ancora (D692): si nomina qui e nasce quando il Master accetta. `id` è provvisorio, negativo,
    e vale solo dentro la proposta. */
export type TipoNuova = "skill" | "passiva" | "attiva" | "oggetto";
type Legame = CompatibilitaAbilita["legame"];
export interface BozzaNuova { id: string; tipo: TipoNuova; nome: string; descrizione: string; somiglia: { abilita_id: string; legame: Legame }[] }
export interface VoceNuova { id: number; tipo: TipoNuova; nome: string; descrizione: string; somiglia: { abilita_id: number; legame: Legame }[] }

export const voceNuova = (nuove: BozzaNuova[], tipo: TipoNuova, nome: string): BozzaNuova => {
  const c = nuove.find((v) => v.tipo === tipo && v.nome.trim().toLowerCase() === nome.trim().toLowerCase());
  return c ?? { id: String(Math.min(0, ...nuove.map((v) => Number(v.id))) - 1), tipo, nome: nome.trim(), descrizione: "", somiglia: [] };
};

/** Le voci nuove che la proposta usa davvero: scelta un'altra voce al loro posto, non servono più. */
export function nuoveUsate(m: BozzaProposta): BozzaNuova[] {
  const nuovi = m.promesse.filter((p) => !p.pezzoId);
  const usati = new Set([m.rielabora ? "" : m.oggetto, ...m.materiali.map((x) => x.oggetto_id),
    ...nuovi.flatMap((p) => [p.abilita, p.difetto, ...p.ausiliarie, ...p.materiali.map((x) => x.oggetto_id), ...p.effetti.filter((e) => e.cosa === "abilita").map((e) => e.rif)])]);
  return m.nuove.filter((v) => usati.has(v.id));
}

function leggiNuove(m: BozzaProposta): VoceNuova[] | string {
  const nuove = nuoveUsate(m);
  for (const v of nuove) {
    if (!v.nome.trim()) return "Ogni voce nuova ha un nome.";
    if (v.somiglia.some((s) => !s.abilita_id)) return `«${v.nome.trim()}»: scegli a quale mestiere somiglia.`;
    if (new Set(v.somiglia.map((s) => s.abilita_id)).size !== v.somiglia.length) return `«${v.nome.trim()}» somiglia due volte allo stesso mestiere.`;
  }
  return nuove.map((v) => ({ id: Number(v.id), tipo: v.tipo, nome: v.nome.trim(), descrizione: v.descrizione.trim(),
    somiglia: v.somiglia.map((s) => ({ abilita_id: Number(s.abilita_id), legame: s.legame })) }));
}
export type PromessaProposta = { pezzo_id: number } | (Omit<PezzoParziale, "descrizione"> & { descrizione: string });
/** Il contenuto di una richiesta «lavoro» (app/richieste_lavoro.py, ContenutoLavoro). */
export interface ContenutoLavoro {
  pg_id: number; nome: string; descrizione: string; rielabora: boolean; oggetto_id: number | null; categoria_id: number | null; livello_richiesto: number | null;
  quanti: number; grado_richiesto: number | null; deriva_da_id: number | null; pezzi: PromessaProposta[];
  requisiti: { statistica_id: number; valore: number }[]; materiali: Materiale[]; nuove?: VoceNuova[];
}

export const promessaNuova = (): BozzaPromessa => ({ ...bozzaPezzo(null), pezzoId: "" });
export const promessaDa = (pezzoId: string): BozzaPromessa => ({ ...bozzaPezzo(null), pezzoId });

/** Il modulo vuoto, oppure già riempito con la proposta che il Master sta per ritoccare. */
export function bozzaProposta(c: ContenutoLavoro | null): BozzaProposta {
  const p = c && ({ ...c, pezzi: [] } as unknown as ProgettoDef);
  return {
    ...bozzaProgetto(p), rielabora: !!c?.rielabora,
    nuove: (c?.nuove ?? []).map((v) => ({ ...v, id: String(v.id), somiglia: v.somiglia.map((s) => ({ ...s, abilita_id: String(s.abilita_id) })) })),
    promesse: (c?.pezzi ?? []).map((x) => ("pezzo_id" in x && x.pezzo_id != null ? promessaDa(String(x.pezzo_id))
      : { ...bozzaPezzo({ ...x, ausiliarie: (x as PezzoParziale).ausiliarie.map((id) => ({ id })) } as unknown as PezzoDef), pezzoId: "" })),
  };
}

/** «Parti da»: un progetto che il personaggio conosce, con i suoi pezzi; il nome lo dà il giocatore. */
export const propostaDa = (p: ScelteProposta["progetti"][number], prima: BozzaProposta): BozzaProposta => ({
  ...bozzaProgetto(p as unknown as ProgettoDef), nome: prima.nome, descrizione: prima.descrizione, deriva: String(p.id), pezzi: [], nuove: [],
  promesse: p.pezzi.map((x) => promessaDa(String(x.id))),
});

/** La proposta scritta a mano; un testo = che cosa non va. Al giocatore si chiede il minimo: ciò che lascia vuoto lo sceglie il
    Master (`master`), a cui invece serve tutto per accettare. */
export function corpoProposta(m: BozzaProposta, pg_id: number, master = false): ContenutoLavoro | string {
  if (master && !m.rielabora && !m.oggetto) return "Scegli l'oggetto di base.";
  const c = leggiProgetto(m);
  if (typeof c === "string") return c;
  if (!m.promesse.length) return "Scrivi almeno una promessa.";
  const pezzi: PromessaProposta[] = [];
  for (const p of m.promesse) {
    if (p.pezzoId) { pezzi.push({ pezzo_id: Number(p.pezzoId) }); continue; }
    const x = master ? corpoPezzo(p) : leggiPezzo(p);
    if (typeof x === "string") return p.nome.trim() ? `«${p.nome.trim()}»: ${x}` : x;
    pezzi.push({ ...x, descrizione: x.descrizione ?? "" });
  }
  const nuove = leggiNuove(m);
  if (typeof nuove === "string") return nuove;
  const chiavi = m.promesse.map((p) => p.pezzoId || p.nome.trim().toLowerCase());
  if (new Set(chiavi).size !== chiavi.length) return "La stessa promessa c'è due volte.";
  return {
    pg_id, nome: c.nome, descrizione: c.descrizione ?? "", rielabora: m.rielabora, oggetto_id: c.oggetto_id, categoria_id: c.categoria_id,
    livello_richiesto: c.livello_richiesto, quanti: c.quanti, grado_richiesto: c.grado_richiesto, deriva_da_id: c.deriva_da_id, pezzi,
    requisiti: c.requisiti, materiali: c.materiali, nuove,
  };
}

/** Ciò che si sta componendo, per la stima (D708): i nomi possono mancare ancora. Un testo = che cosa non va. */
export const corpoStima = (m: BozzaProposta, pg_id: number) => corpoProposta({ ...m, nome: m.nome.trim() || "Bozza",
  promesse: m.promesse.map((p, i) => (p.pezzoId || p.nome.trim() ? p : { ...p, nome: `Promessa ${i + 1}` })) }, pg_id);

/** «Raro · riescono tutte 72 volte su 100»: dove si arriverebbe, in una riga. */
export function testoStima(s: StimaLavoro): string {
  const una = s.promesse.length === 1;
  return [s.semplice ? "" : s.rarita ?? "nessuna rarità", s.riesce == null ? "" : `${una ? "riesce" : "riescono tutte"} ${s.riesce} volte su 100`].filter(Boolean).join(" · ");
}
/** Il resto, per il tooltip: ogni promessa, e che cosa portano i materiali che si conoscono. */
export const dettaglioStima = (s: StimaLavoro): string => [
  ...s.promesse.map((p) => (p.manca ? `${p.nome}: non si sa ancora come si fa` : `${p.nome}: ${p.riesce} su 100${p.rende != null ? `, forza ${nn(p.rende)}` : ""}`)),
  ...s.materiali.map((x) => `${x.nome} × ${nn(x.quantita)} porta ${x.righe.join(", ")}`)].join("\n");

/** La forza scritta a mano per una promessa: vuota, o tutta quella che sa dare, = nessun freno; `undefined` = non si legge. */
export function forzaScritta(v: string, massima: number | null): number | null | undefined {
  if (!v.trim()) return null;
  const x = numero(v);
  if (x == null || !(x > 0)) return undefined;
  return massima != null && x >= massima ? null : x;
}

/** Il contenuto di una richiesta «ricetta»: che cosa serve per usarla, e che cosa ne esce. */
export interface ContenutoRicetta { pg_id: number; progetto_id: number; grado_richiesto: number | null; classe_id: number | null; qualita_id: number | null; opera_id: number | null }
export type BozzaRicetta = Pick<BozzaProgetto, "grado" | "classe" | "qualita" | "opera">;
export const bozzaRicetta = (c: ContenutoRicetta): BozzaRicetta => ({
  grado: testoNumero(c.grado_richiesto), classe: testoId(c.classe_id), qualita: testoId(c.qualita_id), opera: testoId(c.opera_id) });
export function corpoRicetta(m: BozzaRicetta, c: ContenutoRicetta): ContenutoRicetta | string {
  const grado = m.grado.trim() ? intero(m.grado) : null;
  if (m.grado.trim() && grado == null) return "Il grado richiesto è un intero da 1 in su, oppure vuoto.";
  return { pg_id: c.pg_id, progetto_id: c.progetto_id, grado_richiesto: grado, classe_id: idDi(m.classe), qualita_id: idDi(m.qualita), opera_id: idDi(m.opera) };
}

/** Che cosa è successo accettando la richiesta di un artigiano. */
export function testoAccettata(tipo: string | null, risultato: unknown): string {
  const r = (risultato ?? {}) as { nome?: string; pg?: string; nate?: { nome: string }[] };
  return tipo === "ricetta" ? `${r.pg} sa la ricetta «${r.nome}»: la rifà col bottone e la può insegnare con un'offerta.`
    : `«${r.nome}» è nel catalogo e ${r.pg} ne ha il preset: ci lavora quando vuole.${r.nate?.length ? ` Con lui ${r.nate.length > 1 ? "sono nate" : "è nata"} ${r.nate.map((v) => `«${v.nome}»`).join(", ")}.` : ""}`;
}

/* ---------------------------------------------------------------- al banco */

export const nomeCome = (v: string) => voc().lavoro.come.find((x) => x.v === v)?.nome ?? v;
export const nomeStato = (s: string) => voc().lavoro.stati.find((x) => x.v === s)?.nome ?? s;

type SceltaVersione = SezVersioni["voci"][number];
/** Che cosa si può mettere in quel verso (D671): prima ciò che si può, poi il resto con il perché. */
export const vociVersione = (voci: SceltaVersione[], verso: "migliora" | "peggiora", altra: string) =>
  voci.map((v) => {
    const cambia = verso === "migliora" ? v.migliora : v.peggiora, perche = verso === "migliora" ? v.non_migliora : v.non_peggiora;
    return { voce: v.voce, ferma: cambia == null || v.voce === altra, testo: `${v.nome}: ${cambia ?? perche ?? "non si può"}` };
  });
/** Che cosa manca per cominciare; vuoto = si può. */
export const mancaVersione = (migliora: string, peggiora: string) => (!migliora ? "Scegli che cosa migliorare." : !peggiora ? "Scegli che cosa peggiorare." : "");
/** «Tornano 4 Barra di ferro», o niente. */
export const testoTornano = (m: { nome: string; quantita: number }[]) => (m.length ? `Tornano ${m.map((x) => `${x.quantita} ${x.nome}`).join(", ")}` : "Non torna nessun materiale");

/** Perché ci si è fermati, detto a chi lavora. Sotto zero avvisa del rischio, non dice di quale difetto (D663). */
export function testoPerche(perche: LavoroEsito["perche"], p: Pick<PezzoAlBanco, "nome" | "punti">, rielabora = false, smonta = false): string {
  switch (perche) {
    case "avviso": if (smonta) return `«${p.nome}» è sotto zero: se ti fermi qui dei materiali non torna niente. Vuoi insistere?`;
      return `«${p.nome}» è sotto zero: se ti fermi qui ${rielabora ? "l'oggetto" : "il pezzo"} può rompersi, e se lo recuperi può restarci un difetto. Vuoi insistere?`;
    case "perso": return `«${p.nome}» si è rotto: il materiale è perso. Gli altri pezzi restano.`;
    case "rotto": return smonta ? "L'oggetto è andato in pezzi: dei materiali non resta niente." : "L'oggetto si è rotto.";
    case "stanco": return "Per oggi è abbastanza: da qui in poi si lavora da stanchi.";
    case "stop": return `«${p.nome}» è a ${p.punti} punti, come volevi.`;
    case "troppi": return `Tanti passaggi, e «${p.nome}» è fermo a ${p.punti} punti.`;
    default: return `«${p.nome}» è a ${p.punti} punti.`;
  }
}

/** Quanto dura un passaggio: «1 ora e 17 min», «40 min» (al minuto). */
/** Prima ciò che aspetta qualcuno: da confermare, sul banco, poi i chiusi. Dentro ogni gruppo resta l'ordine del server. */
export function primaGliAperti<T extends { stato: LavoroIntero["stato"] }>(xx: T[]): T[] {
  const peso = (s: LavoroIntero["stato"]) => (s === "da_confermare" ? 0 : s === "in_corso" ? 1 : 2);
  return [...xx].sort((a, b) => peso(a.stato) - peso(b.stato));
}

export function durataLavoro(secondi: number): string {
  const min = Math.max(1, Math.round(secondi / 60)), h = Math.floor(min / 60), m = min % 60;
  return [h ? `${h} ${h === 1 ? "ora" : "ore"}` : "", m ? `${m} min` : ""].filter(Boolean).join(" e ");
}

/** Quanto dura una ricetta: in giorni se passa la giornata, altrimenti come un passaggio. */
export function tempoRicetta(secondi: number): string {
  const giorni = Math.ceil(secondi / 86400);
  return secondi > 86400 ? `${giorni} giorni` : durataLavoro(secondi);
}

export type MaterialeDaAvere = PezzoAlBanco["materiali"][number];
/** Per ogni materiale (l'id dell'oggetto), le opere scelte al suo posto (D683). */
export type SceltaMateriali = Record<number, SceltaOpere>;

/** I materiali che non bastano, nemmeno contando le opere che si potrebbero dare al loro posto. */
export const mancano = (p: { materiali: MaterialeDaAvere[] }) => p.materiali.filter((m) => m.ha + m.opere.reduce((a, o) => a + o.quantita, 0) < m.quantita).map((m) => `${m.nome} ${m.ha}/${m.quantita}`);

/** Che cosa manca con le opere scelte finora; vuoto = si può cominciare. */
export const mancanoAncora = (righe: MaterialeDaAvere[], s: SceltaMateriali): string =>
  righe.map((m) => ({ nome: m.nome, e: esitoScelta(m.quantita, m.ha, s[m.oggetto_id] ?? {}) })).filter((x) => x.e.manca).map((x) => `${x.nome}: ${x.e.testo}`).join(" ");

export const copieMateriali = (s: SceltaMateriali) =>
  Object.values(s).flatMap((x) => Object.entries(x).map(([i, q]) => ({ istanza_id: Number(i), quantita: q })));

/** Com'è andato un pezzo: la promessa c'è, non c'è, o il pezzo si è rotto (D687). */
export type EsitoPezzo = "riuscito" | "mancato" | "rotto";
export interface RigaConferma { pezzo_id: number; nome: string; esito: EsitoPezzo; qualita: string; potenza: string; difetto: boolean; difettoId: string }
export interface BozzaConcludi { nome: string; descrizione: string; rarita: string; valore: string; righe: RigaConferma[]; togli: number[]; /** D723: le passive degli influssi che valgono */ influssi: number[] }
export interface CorpoConcludi {
  nome?: string; descrizione?: string; rarita_id?: number | null; valore?: number; togli_difetti: number[]; influssi: number[];
  pezzi: { pezzo_id: number; riuscito: boolean; rotto: boolean; qualita_id: number | null; potenza: number | null; difetto_id: number | null }[];
}
/** La rarità che calcola il server, con i difetti confermati. */
export const RARITA_PROPOSTA = "proposta";

export const bozzaConcludi = (l: LavoroIntero): BozzaConcludi => ({
  nome: "", descrizione: "", rarita: RARITA_PROPOSTA, valore: "", togli: [], influssi: (l.proposta?.influssi ?? []).filter((x) => x.vale).map((x) => x.passiva_id),
  righe: (l.proposta?.pezzi ?? []).map((p) => ({ pezzo_id: p.pezzo_id, nome: p.nome, esito: p.rotto ? "rotto" : p.riuscito ? "riuscito" : "mancato", qualita: testoId(p.qualita_id),
    potenza: testoNumero(p.potenza), difetto: p.difetto && !p.rotto, difettoId: testoId(p.difetto_id) })),
});

/** `scala` = le qualità dalla peggiore: con un difetto, la più bassa si rompe (D687). */
export function corpoConcludi(m: BozzaConcludi, scala: { id: number; nome: string; archiviata: boolean }[] = []): CorpoConcludi | string {
  const ultima = scala.find((q) => !q.archiviata);
  const valore = numero(m.valore);
  if (valore != null && !(valore >= 0)) return "Il valore è un numero da 0 in su.";
  for (const r of m.righe) {
    if (r.esito !== "riuscito") continue;
    if (!r.qualita) return `«${r.nome}»: scegli la qualità.`;
    if (!((numero(r.potenza) ?? 0) >= 0)) return `«${r.nome}»: la potenza è un numero da 0 in su, oppure vuota.`;
    if (r.difetto && ultima && r.qualita === String(ultima.id)) return `«${r.nome}»: ${ultima.nome} con un difetto si rompe. Segnalo rotto, o togli il difetto.`;
    if (r.difetto && !r.difettoId) return `«${r.nome}» è uscito con un difetto: scegli quale.`;
  }
  return {
    ...(m.nome.trim() ? { nome: m.nome.trim() } : {}), ...(m.descrizione.trim() ? { descrizione: m.descrizione.trim() } : {}),
    ...(m.rarita !== RARITA_PROPOSTA ? { rarita_id: idDi(m.rarita) } : {}), ...(valore != null ? { valore } : {}), togli_difetti: m.togli, influssi: m.influssi,
    pezzi: m.righe.map((r) => ({ pezzo_id: r.pezzo_id, riuscito: r.esito === "riuscito", rotto: r.esito === "rotto",
      qualita_id: r.esito === "riuscito" ? idDi(r.qualita) : null, potenza: r.esito === "riuscito" ? numero(r.potenza) : null,
      difetto_id: r.esito === "riuscito" && r.difetto ? idDi(r.difettoId) : null })),
  };
}

/** Quanto pesano insieme le promesse che si stanno confermando (D667); `prima` = quelle che l'oggetto aveva già. */
export const sommaPotenze = (m: BozzaConcludi, prima: number) =>
  prima + m.righe.reduce((s, r) => s + (r.esito === "riuscito" ? numero(r.potenza) ?? 0 : 0), 0);
/** Le promesse già presenti sull'oggetto occupano la differenza fra la somma proposta e i pezzi nuovi. */
export const potenzaDiPrima = (l: LavoroIntero) =>
  Math.max(0, (l.proposta?.somma ?? 0) - (l.proposta?.pezzi ?? []).reduce((s, p) => s + (p.riuscito ? p.potenza ?? 0 : 0), 0));

/** Le paghe date finora a chi ha aiutato (D720), una per persona: «Marta 30, fuori dal gioco 5». */
export function testoPaghe(pp: LavoroIntero["pagamenti"]): string {
  const per = new Map<string, { nome: string; quanto: number }>();
  for (const p of pp) {
    const k = p.a ? `${p.a.tipo}:${p.a.id}` : "";
    per.set(k, { nome: p.a?.nome ?? "fuori dal gioco", quanto: (per.get(k)?.quanto ?? 0) + p.quanto });
  }
  return [...per.values()].map((x) => `${x.nome} ${nn(x.quanto)}`).join(", ");
}

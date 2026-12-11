// D121: il dato di un comportamento sta sull'abilità, è una lista ed è obbligatorio. «Resistenza al Fuoco» e
// «Resistenza al Gelo» sono due abilità distinte: il comportamento e il suo dato si scelgono insieme, in un gesto.
// D120, D122: ciò che un'abilità passiva dà agli status che applica chi la possiede (effetti aggiunti, eccezioni).
// Solo funzioni pure: le regole vere le controlla il server.
import type { AggiuntaRiga, CatalogoAbilita, Dati, ElementoDato, EccezioneRiga, TipoDatoAbilita } from "../api/abilita.ts";
import { voc } from "./vocabolari.ts";

/** Il dato che ogni comportamento chiede (`app/dati_comportamento.py::RICHIESTI`, dal server, D524). null = solo
 *  l'istanza di uno status lo sa (chi l'ha applicato): un'abilità passiva non lo porta. */
export const datiRichiesti = (): Record<string, TipoDatoAbilita | null> => voc().comportamenti.dati_richiesti as Record<string, TipoDatoAbilita | null>;
/** D127, D128: i comportamenti che infliggono danno chiedono **un tipo di danno solo** (`UN_SOLO` del server). */
export const unSolo = (): string[] => voc().comportamenti.un_solo;
/** «Ogni tipo di danno»: il valore esplicito di una resistenza a tutto, e i comportamenti che lo ammettono. Si sceglie
 *  apposta, mai predefinito. */
export const ogniTipo = (): string => voc().comportamenti.ogni_tipo.rif;
export const conOgniTipo = (): string[] => voc().comportamenti.ogni_tipo.per;

type Richiesti = Record<string, TipoDatoAbilita | null>;

/** I comportamenti scelti che chiedono un dato. */
export const conDato = (flags: readonly string[], richiesti: Richiesti = datiRichiesti()): string[] =>
  flags.filter((f) => f in richiesti);

/** Il dato da mandare: solo quello dei comportamenti scelti (un comportamento tolto perde il suo dato). */
export function datiDi(flags: readonly string[], dati: Dati, richiesti: Richiesti = datiRichiesti()): Dati {
  const out: Dati = {};
  for (const f of conDato(flags, richiesti)) if (richiesti[f] && (dati[f] ?? []).length) out[f] = (dati[f] ?? []).map(senzaNome);
  return out;
}

const senzaNome = (e: ElementoDato): ElementoDato => {
  const resto = { ...e };
  delete resto.nome;
  return resto;
};

/** Il primo problema del dato; "" se si può salvare. Un comportamento che chiede un dato non si salva senza (D121). */
export function erroreDati(flags: readonly string[], dati: Dati, richiesti: Richiesti = datiRichiesti(),
                           nomi: Record<string, string> = {}, unSolo_: readonly string[] = unSolo()): string {
  for (const f of conDato(flags, richiesti)) {
    const nome = nomi[f] ?? f;
    if (richiesti[f] == null) return `«${nome}» chiede chi ha applicato l'effetto: lo sa solo uno status applicato da un'azione. Toglilo da qui e descrivilo con uno status.`;
    const lista = dati[f] ?? [];
    if (unSolo_.includes(f) && !lista.length) return `«${nome}»: scegli il tipo del danno che infligge.`;
    if (unSolo_.includes(f) && lista.length > 1) return `«${nome}»: un danno ha un tipo solo, tienine uno.`;
    if (!lista.length) return richiesti[f] === "tipo_danno" ? `«${nome}»: scegli uno o più tipi di danno.`
      : richiesti[f] === "status" ? `«${nome}»: scegli uno o più status.`
      : richiesti[f] === "abilita" ? `«${nome}»: scegli una o più abilità.`
      : richiesti[f] === "visione" ? `«${nome}»: scegli uno o più campi, ognuno con il suo grado.`
      : `«${nome}»: scegli una o più statistiche.`;
    if (lista.length > 1 && lista.some((e) => e.tipo_danno === ogniTipo())) return "«Ogni tipo di danno» comprende già tutti i tipi: toglie gli altri.";
  }
  return "";
}

/** Chiave stabile di un elemento (per confrontarli e per React). */
export const chiaveDato = (e: ElementoDato): string =>
  e.tipo_danno != null ? `t:${e.tipo_danno}` : e.statistica_id != null ? `s:${e.statistica_id}`
    : e.status_id != null ? `st:${e.status_id}` : e.abilita_id != null ? `a:${e.abilita_id}`
    : e.campo != null ? `v:${e.campo}` : `d:${e.derivata ?? ""}`;

/** Aggiunge un elemento alla lista di un comportamento (senza doppioni). «Ogni tipo» sostituisce gli altri, e un tipo
 *  scelto dopo sostituisce «ogni tipo». */
export function aggiungiDato(dati: Dati, f: string, e: ElementoDato, unSolo_: readonly string[] = unSolo()): Dati {
  const prima = dati[f] ?? [];
  // D372: un campo della visione una volta sola; il grado scelto dopo sostituisce il precedente
  if (e.campo != null) return { ...dati, [f]: [...prima.filter((x) => x.campo !== e.campo), e] };
  if (prima.some((x) => chiaveDato(x) === chiaveDato(e))) return dati;
  if (unSolo_.includes(f)) return { ...dati, [f]: [e] };  // D127: un tipo solo, quello scelto per ultimo
  const lista = e.tipo_danno === ogniTipo() ? [e] : [...prima.filter((x) => x.tipo_danno !== ogniTipo()), e];
  return { ...dati, [f]: lista };
}

export const togliDato = (dati: Dati, f: string, e: ElementoDato): Dati =>
  ({ ...dati, [f]: (dati[f] ?? []).filter((x) => chiaveDato(x) !== chiaveDato(e)) });

/** «Crea una simile» (D121: l'abilità si crea anche derivandola da una esistente): stessi comportamenti, stesso dato,
 *  stessi effetti sugli status; il nome si cambia. */
export function simile<T extends { nome: string }>(m: T): T {
  return { ...m, nome: `${m.nome} (nuova)` };
}

/** D132: un effetto aggiunto porta solo ciò che lo status fa da sé, mai ciò che concede. Per ogni riga che aggiunge uno
 *  status che concede qualcosa, l'avviso (il testo del server). Non blocca nulla: si salva lo stesso. */
export const AVVISO_AGGIUNTA = "le abilità concesse da questo status non verranno trasmesse";
export function avvisiAggiunte(cat: Pick<CatalogoAbilita, "status" | "avviso_aggiunta">, aggiunte: AggiuntaRiga[]): string[] {
  const per = new Map((cat.status ?? []).map((s) => [s.id, s]));
  const nomi = [...new Set(aggiunte.map((r) => (r.aggiunge_status_id == null ? undefined : per.get(r.aggiunge_status_id)))
    .filter((s) => s?.concede).map((s) => s!.nome))];
  return nomi.map((n) => `«${n}»: ${cat.avviso_aggiunta ?? AVVISO_AGGIUNTA}.`);
}

/** Le righe degli effetti aggiunti e delle eccezioni: il primo problema, "" se vanno bene. */
export function erroreSuStatus(aggiunte: AggiuntaRiga[], eccezioni: EccezioneRiga[]): string {
  for (const r of aggiunte) {
    if (r.status_id == null || r.aggiunge_status_id == null) return "Effetto aggiunto: scegli i due status.";
    if (r.status_id === r.aggiunge_status_id) return "Effetto aggiunto: uno status non si aggiunge a se stesso.";
    if (r.valore != null && Number.isNaN(r.valore)) return "Effetto aggiunto: l'intensità è un numero, oppure vuota.";
  }
  if (new Set(aggiunte.map((r) => `${r.status_id}-${r.aggiunge_status_id}`)).size < aggiunte.length) return "Lo stesso effetto aggiunto è indicato due volte.";
  for (const r of eccezioni) {
    if (r.status_id == null) return "Eccezione: scegli lo status.";
    if (!Number.isInteger(r.priorita)) return "Eccezione: la priorità è un numero intero (più basso = precedenza più alta).";
  }
  if (new Set(eccezioni.map((r) => r.status_id)).size < eccezioni.length) return "Lo stesso status ha due eccezioni: tienine una.";
  return "";
}

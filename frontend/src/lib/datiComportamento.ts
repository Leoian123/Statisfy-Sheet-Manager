// D121: il dato di un comportamento sta sull'abilità, è una lista ed è obbligatorio. «Resistenza al Fuoco» e
// «Resistenza al Gelo» sono due abilità distinte: il comportamento e il suo dato si scelgono insieme, in un gesto.
// D120, D122: ciò che un'abilità passiva dà agli status che applica chi la possiede (effetti aggiunti, eccezioni).
// Solo funzioni pure: le regole vere le controlla il server.
import type { AggiuntaRiga, Catalogo, Dati, ElementoDato, EccezioneRiga, TipoDato } from "../api/abilita.ts";

/** Il dato che ogni comportamento chiede (come `app/dati_comportamento.py::RICHIESTI`). null = solo l'istanza di uno
 *  status lo sa (chi l'ha applicato): un'abilità passiva non lo porta. Il server manda lo stesso elenco nel catalogo
 *  (`dati_richiesti`), che vince se c'è. */
export const DATI_RICHIESTI: Record<string, TipoDato | null> = {
  resistenza: "tipo_danno", vulnerabilita: "tipo_danno", stat_mod: "statistica", tick_danno: "tipo_danno",
  riflesso: "tipo_danno", immunita: "status", portata: "abilita", percepire: "visione", celare: "visione",
  provocazione: null, legame: null,
};
/** D127, D128: i comportamenti che infliggono danno chiedono **un tipo di danno solo** (un danno ha sempre un tipo
 *  solo; come `app/dati_comportamento.py::UN_SOLO`, che il server manda come `un_solo`). */
export const UN_SOLO = ["tick_danno", "riflesso"];
/** «Ogni tipo di danno»: il valore esplicito di una resistenza a tutto. Si sceglie apposta, mai predefinito. */
export const OGNI_TIPO = "*";
export const CON_OGNI_TIPO = ["resistenza"];

type Richiesti = Record<string, TipoDato | null>;

/** I comportamenti scelti che chiedono un dato. */
export const conDato = (flags: readonly string[], richiesti: Richiesti = DATI_RICHIESTI): string[] =>
  flags.filter((f) => f in richiesti);

/** Il dato da mandare: solo quello dei comportamenti scelti (un comportamento tolto perde il suo dato). */
export function datiDi(flags: readonly string[], dati: Dati, richiesti: Richiesti = DATI_RICHIESTI): Dati {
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
export function erroreDati(flags: readonly string[], dati: Dati, richiesti: Richiesti = DATI_RICHIESTI,
                           nomi: Record<string, string> = {}, unSolo: readonly string[] = UN_SOLO): string {
  for (const f of conDato(flags, richiesti)) {
    const nome = nomi[f] ?? f;
    if (richiesti[f] == null) return `«${nome}» chiede chi ha applicato l'effetto: lo sa solo uno status applicato da un'azione. Toglilo da qui e descrivilo con uno status.`;
    const lista = dati[f] ?? [];
    if (unSolo.includes(f) && !lista.length) return `«${nome}»: scegli il tipo del danno che infligge.`;
    if (unSolo.includes(f) && lista.length > 1) return `«${nome}»: un danno ha un tipo solo, tienine uno.`;
    if (!lista.length) return richiesti[f] === "tipo_danno" ? `«${nome}»: scegli uno o più tipi di danno.`
      : richiesti[f] === "status" ? `«${nome}»: scegli uno o più status.`
      : richiesti[f] === "abilita" ? `«${nome}»: scegli una o più abilità.`
      : richiesti[f] === "visione" ? `«${nome}»: scegli uno o più campi, ognuno con il suo grado.`
      : `«${nome}»: scegli una o più statistiche.`;
    if (lista.length > 1 && lista.some((e) => e.tipo_danno === OGNI_TIPO)) return "«Ogni tipo di danno» comprende già tutti i tipi: toglie gli altri.";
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
export function aggiungiDato(dati: Dati, f: string, e: ElementoDato, unSolo: readonly string[] = UN_SOLO): Dati {
  const prima = dati[f] ?? [];
  // D372: un campo della visione una volta sola; il grado scelto dopo sostituisce il precedente
  if (e.campo != null) return { ...dati, [f]: [...prima.filter((x) => x.campo !== e.campo), e] };
  if (prima.some((x) => chiaveDato(x) === chiaveDato(e))) return dati;
  if (unSolo.includes(f)) return { ...dati, [f]: [e] };  // D127: un tipo solo, quello scelto per ultimo
  const lista = e.tipo_danno === OGNI_TIPO ? [e] : [...prima.filter((x) => x.tipo_danno !== OGNI_TIPO), e];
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
export function avvisiAggiunte(cat: Pick<Catalogo, "status" | "avviso_aggiunta">, aggiunte: AggiuntaRiga[]): string[] {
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

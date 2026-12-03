// D113 §3, anatomia di una fonte (titolo, classe, razza, talento): funzioni pure dell'editor «Statistiche che dà» e
// dell'ordine in cui l'editor mostra ciò che una fonte concede. Nessuna regola di gioco: che cosa una riga fa ai numeri
// lo calcola il server. Testate in tests/titoli.test.ts.
import type { Concedibili, RigaStatistica, StatisticaFonte, StatisticaScelta, ValeSe } from "../api/titoli.ts";
import { oggettoDi, type BozzaConc } from "./titoli.ts";

/** Una riga mentre la si scrive: la statistica per id (testo vuoto = non scelta), il valore come testo. */
export interface BozzaStat {
  statistica: string; valore: string; vincolata: boolean;
  /** D164: quando vale, per una fonte che ha stati (un oggetto); assente per le altre */
  vale_se?: ValeSe;
}

/** L'aiuto accanto al gesto «bonus»: un bonus fisso a una statistica è una riga della fonte, non un'abilità. */
export const AIUTO_BONUS = "Per un bonus fisso a una statistica usa «Statistiche che dà».";

export function bozzaStatDa(r: StatisticaFonte): BozzaStat {
  return { statistica: String(r.statistica_id), valore: String(r.valore).replace(".", ","), vincolata: r.vincolata,
           ...(r.vale_se ? { vale_se: r.vale_se } : {}) };
}

/** Una riga nuova: predefinito «non vincolata», come ogni concessione (D80). `stati` = quelli della fonte (un
 *  oggetto): la riga vale nel primo, quello proposto (D164: «indossato»). */
export function bozzaStatVuota(stati?: ValeSe[]): BozzaStat {
  return { statistica: "", valore: "", vincolata: false, ...(stati?.length ? { vale_se: stati[0] } : {}) };
}

function numero(s: string): number {
  const t = s.trim().replace("−", "-").replace(",", ".");
  return /^[-+]?\d+(\.\d+)?$/.test(t) ? Number(t) : NaN;
}

/** Che cosa manca alle righe per poterle mandare; "" se sono pronte. */
export function erroreStatistiche(righe: BozzaStat[], cat: StatisticaScelta[]): string {
  const viste = new Set<string>();
  for (const [i, b] of righe.entries()) {
    const s = cat.find((x) => String(x.id) === b.statistica);
    if (!s) return `Statistica ${i + 1}: scegli quale statistica dà.`;
    const v = numero(b.valore);
    if (!Number.isFinite(v)) return `${s.codice}: il valore è un numero.`;
    if (v === 0) return `${s.codice}: il valore non può essere 0 (per toglierla, togli la riga).`;
    if (viste.has(b.statistica)) return `${s.codice} compare due volte: tienine una sola riga.`;
    viste.add(b.statistica);
  }
  return "";
}

/** Le righe come si mandano (l'elenco intero: sostituisce quello di prima). */
export function righeStatDa(righe: BozzaStat[]): RigaStatistica[] {
  return righe.map((b) => ({ statistica_id: Number(b.statistica), valore: numero(b.valore), vincolata: b.vincolata,
                             ...(b.vale_se ? { vale_se: b.vale_se } : {}) }));
}

/** Le righe salvate da leggere in una frase: «STR +5 · VIT −2 (resta)». */
export function testiStatistiche(righe: StatisticaFonte[] | undefined | null): string[] {
  return (righe ?? []).map((r) => `${r.codice || r.nome} ${r.valore >= 0 ? "+" : "−"}${String(Math.abs(r.valore)).replace(".", ",")}${r.vincolata ? "" : " (resta)"}`);
}

/** I gruppi in cui l'editor di una fonte mostra ciò che concede, nell'ordine di D113 §3: abilità passive, abilità
 *  attive, e tutto il resto (status, skill, incantesimi, miracoli). */
export type GruppoConc = "passive" | "attive" | "altro";
export const GRUPPI_CONC: { chiave: GruppoConc; titolo: string; aiuto: string }[] = [
  { chiave: "passive", titolo: "Abilità passive concesse", aiuto: "Capacità sempre attive, con le loro condizioni e i loro inneschi: tutto ciò che non è un bonus fisso a una statistica" },
  { chiave: "attive", titolo: "Abilità attive concesse", aiuto: "Capacità che il personaggio sceglie di usare, con costo e ricarica propri" },
  { chiave: "altro", titolo: "Altro che concede", aiuto: "Status, skill, incantesimi, miracoli del catalogo" },
];

/** Il gruppo di una concessione: dal tipo dell'abilità scelta (una riga ancora vuota resta dove è nata). */
export function gruppoDi(b: BozzaConc, cat: Concedibili): GruppoConc | null {
  const o = oggettoDi(b);
  if (!o) return null;
  if (o.tipo === "status" || o.tipo === "oggetto") return "altro";
  const tipo = cat.abilita.find((a) => a.id === o.id)?.tipo;
  return tipo === "passiva" ? "passive" : tipo === "attiva" ? "attive" : "altro";
}

/** Le concessioni divise per gruppo, ognuna nel suo ordine. */
export function perGruppo(righe: BozzaConc[], cat: Concedibili): Record<GruppoConc, BozzaConc[]> {
  const out: Record<GruppoConc, BozzaConc[]> = { passive: [], attive: [], altro: [] };
  for (const b of righe) out[gruppoDi(b, cat) ?? "altro"].push(b);
  return out;
}

/** Ciò che l'editor di un gruppo propone di concedere: le abilità passive, le attive, oppure tutto il resto. */
export function concedibiliDi(g: GruppoConc, cat: Concedibili): Concedibili {
  if (g === "passive") return { abilita: cat.abilita.filter((a) => a.tipo === "passiva"), status: [] };
  if (g === "attive") return { abilita: cat.abilita.filter((a) => a.tipo === "attiva"), status: [] };
  return { abilita: cat.abilita.filter((a) => a.tipo !== "passiva" && a.tipo !== "attiva"), status: cat.status,
           ...(cat.oggetti ? { oggetti: cat.oggetti } : {}) };  // D170: gli oggetti, fra «altro che concede»
}

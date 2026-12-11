// I regni sullo schermo del Master (D289–D326): solo come si dicono le cose al tavolo e come si controllano i moduli
// prima di mandarli. Le regole (quote, successione, dovuto, dominio) le applica il server; qui si leggono i suoi campi.
import { nomePortatore } from "./portatori.ts";
import type { AvvisoRegno, EntitaRegno, Evento, ModificatoreRegno } from "../api/regni";
import { testoOrologio } from "./missioni.ts";
import { secondiAnno, secondiGiorno, secondiUnita } from "./vocabolari.ts";

/** D315: l'anno di gioco ha 360 giorni (dal server, D524). */
const UNITA = (): Record<string, number> => ({ h: secondiUnita("ore"), g: secondiGiorno(), a: secondiAnno() });
export const NOMI_UNITA: { k: string; nome: string }[] = [{ k: "h", nome: "ore" }, { k: "g", nome: "giorni" }, { k: "a", nome: "anni" }];

/** In quale unità dire una durata lunga (un mandato, una ricorrenza): la più grande che la dice intera. */
export function unitaLunga(secondi: number): { quanto: string; unita: string } {
  const U = UNITA();
  for (const u of ["a", "g", "h"]) if (secondi >= U[u] && secondi % U[u] === 0) return { quanto: String(secondi / U[u]), unita: u };
  return { quanto: String(Math.round((secondi / 3600) * 100) / 100), unita: "h" };
}
/** I secondi di quanto e unità; null se vuoto, undefined se non valido (deve essere più di zero). */
export function secondiLunghi(quanto: string, unita: string): number | null | undefined {
  if (!quanto.trim()) return null;
  const s = Math.round(Number(quanto.replace(",", ".")) * (UNITA()[unita] ?? NaN));
  return Number.isFinite(s) && s > 0 ? s : undefined;
}
/** «7 anni», «30 giorni», «a vita» (senza mandato). */
export function testoDurata(secondi: number | null | undefined, vuota = "a vita"): string {
  if (!secondi) return vuota;
  const { quanto, unita } = unitaLunga(secondi);
  const uno = quanto === "1";
  return `${quanto} ${unita === "a" ? (uno ? "anno" : "anni") : unita === "g" ? (uno ? "giorno" : "giorni") : (uno ? "ora" : "ore")}`;
}

/** «Giorno 100 · 08:05» o un trattino. */
export const quando = (ora: number | null | undefined): string => (ora == null ? "—" : testoOrologio(ora));

/** Che cosa non va in un elenco di quote (popoli, culti: D289, D314); vuoto = si può mandare. */
export function erroreQuote(righe: { id: number | null; quota: string }[], cosa: string): string {
  const viste = new Set<number>();
  let somma = 0;
  for (const [i, r] of righe.entries()) {
    if (r.id == null) return `${cosa} ${i + 1}: scegli chi.`;
    if (viste.has(r.id)) return `${cosa} ${i + 1}: compare già nell'elenco.`;
    viste.add(r.id);
    const q = Number(r.quota);
    if (!r.quota.trim() || !Number.isInteger(q) || q < 1 || q > 100) return `${cosa} ${i + 1}: la quota è un intero da 1 a 100.`;
    somma += q;
  }
  return somma > 100 ? `Le quote sommano ${somma}: al più 100.` : "";
}

/** Il nome di un'entità o un testo per il vuoto. */
export const nomeChi = (e: Pick<EntitaRegno, "nome"> | null | undefined, vuoto = "nessuno"): string => e?.nome || vuoto;
const TIPI: Record<string, string> = { regno: "regno", seggio: "seggio" };
/** «Aldric (PNG)». */
export const chiConTipo = (e: Pick<EntitaRegno, "nome" | "tipo"> | null | undefined, vuoto = "nessuno"): string =>
  e ? `${e.nome} (${TIPI[e.tipo] ?? nomePortatore(e.tipo)})` : vuoto;

/** Un modificatore come si legge: «+5 Ricchezza», «−10% Ordine». */
export function testoModificatore(m: Pick<ModificatoreRegno, "misura" | "tipo" | "valore">): string {
  const segno = m.valore < 0 ? "−" : "+";
  return `${segno}${Math.abs(m.valore)}${m.tipo === "aumenta" ? "%" : ""} ${m.misura}`;
}

/** Una riga di storia (D296, D301): passaggio di mano, insediamento, registrazione di un innesco. */
export function testoEvento(e: Pick<Evento, "genere" | "da" | "a" | "dati" | "nota">): string {
  const d = (e.dati ?? {}) as Record<string, unknown>;
  const nota = e.nota ? ` — ${e.nota}` : "";
  if (e.genere === "passaggio") {
    const cosa = typeof d.possedimento === "string" ? d.possedimento : "Il possedimento";
    return `${cosa}: ${e.da || "nessuno"} → ${e.a || "terra di nessuno"}${nota}`;
  }
  if (e.genere === "insediamento") {
    const seggio = typeof d.seggio === "string" ? `«${d.seggio}»` : "il seggio";
    if (d.rinnovo) return `${seggio}: mandato rinnovato a ${e.a}${nota}`;
    return e.a ? `${seggio}: siede ${e.a}${e.da ? ` (prima ${e.da})` : ""}${nota}` : `${seggio} resta vuoto${e.da ? ` (prima ${e.da})` : ""}${nota}`;
  }
  if (e.genere === "registrazione") {
    if (d.in_blocco && typeof d.testo === "string") return `${d.testo}${nota}`;  // D495
    const n = typeof d.scatti === "number" && d.scatti > 1 ? ` (${d.scatti} volte)` : "";
    const testo = typeof d.testo === "string" && d.testo ? d.testo : "innesco";
    const dov = d.dovuto && typeof d.dovuto === "object" ? (d.dovuto as { totale?: number; misura?: string }) : null;
    return `Registrato: ${testo}${n}${dov ? ` · ${e.da} deve a ${e.a} ${dov.totale ?? 0} ${dov.misura ?? ""}`.trimEnd() : ""}${nota}`;
  }
  return `${e.genere}${e.da || e.a ? `: ${e.da} → ${e.a}` : ""}${nota}`;
}

/** Prima ciò che chiede una decisione (successioni), poi gli inneschi, poi le relazioni da vedere. */
const PESO: Record<AvvisoRegno["tipo"], number> = { occupante_morto: 0, mandato_scaduto: 1, seggio_vacante: 2, innesco: 3, relazione: 4 };
export function ordinaAvvisiRegni(avvisi: AvvisoRegno[]): AvvisoRegno[] {
  return [...avvisi].sort((a, b) => PESO[a.tipo] - PESO[b.tipo]);
}

/** Un numero scritto nel modulo («1,1»): null se vuoto, undefined se non valido. */
export function numero(s: string): number | null | undefined {
  if (!s.trim()) return null;
  const n = Number(s.trim().replace(",", "."));
  return Number.isFinite(n) ? n : undefined;
}

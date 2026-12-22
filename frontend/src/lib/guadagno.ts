// Il guadagno (D610, D632): leggere le voci e scriverle dal catalogo. Funzioni pure; i conti li fa il server.
import type { FattoGuadagno, Guadagno, VoceGuadagnoCorpo, VoceGuadagnoDef, VoceGuadagnoLetta } from "../api/economia.ts";
import { importo, numeroScritto } from "./economia.ts";
import { secondiLunghi, testoDurata, unitaLunga } from "./regniMaster.ts";

export const testoPeriodo = (s: number | null | undefined): string => (s == null ? "da sempre" : `ultimi ${testoDurata(s)}`);

/** Il valore di una voce, col segno; vuoto = la voce non ha una formula (D6), mai zero. */
export const testoValoreVoce = (v: number | null | undefined): string => (v == null ? "non definita" : importo(v).replace(/^-/, "−"));

/** «Incassato vendendo 40 · Costo di ciò che ha venduto 30» */
export const testoGrandezze = (g: { nome: string; valore: number }[]): string => g.map((x) => `${x.nome} ${importo(x.valore)}`).join(" · ");

/** Le copie vendute che non contano, e perché (D6). */
export function testoFuori(n: number): string | null {
  if (!n) return null;
  return n === 1 ? "1 copia venduta non conta: non ha un valore di mercato o un costo definito"
    : `${n} copie vendute non contano: non hanno un valore di mercato o un costo definito`;
}

/** Gli scambi da cui viene una voce; nessuna scelta = tutti. */
export const fattiDi = (d: Pick<Guadagno, "fatti">, voce: number | null): FattoGuadagno[] =>
  (voce == null ? d.fatti : d.fatti.filter((f) => f.voci.includes(voce)));

/** Che cosa si è mosso, una volta per oggetto: «ricevuto 1 × Spada · dato 12 × Corona» */
export function testoCose(f: Pick<FattoGuadagno, "cose">): string {
  const lista = (ricevuto: boolean) => {
    const copie = new Map<number, { nome: string; n: number }>();
    for (const c of f.cose) if (c.ricevuto === ricevuto) copie.set(c.oggetto_id, { nome: c.nome, n: (copie.get(c.oggetto_id)?.n ?? 0) + c.quantita });
    return [...copie.values()].map((c) => `${c.n} × ${c.nome}`).join(", ");
  };
  return [["ricevuto", lista(true)], ["dato", lista(false)]].filter(([, t]) => t).map(([n, t]) => `${n} ${t}`).join(" · ");
}

export const testoVoceLetta = (v: Pick<VoceGuadagnoLetta, "formula_testo" | "periodo_s">): string =>
  [v.formula_testo || "senza formula", testoPeriodo(v.periodo_s)].join(" · ");

// ── la scheda del catalogo ───────────────────────────────────────────────────────────────────────────────────────────
export interface ModuloVoce { nome: string; descrizione: string; pesi: Record<string, string>; quanto: string; unita: string }

const cifra = (x: number): string => String(x).replace(".", ",");

export function moduloVoce(v: VoceGuadagnoDef | null): ModuloVoce {
  const d = v?.periodo_s ? unitaLunga(v.periodo_s) : { quanto: "", unita: "g" };
  return { nome: v?.nome ?? "", descrizione: v?.descrizione ?? "", quanto: d.quanto.replace(".", ","), unita: d.unita,
    pesi: Object.fromEntries(Object.entries(v?.pesi ?? {}).map(([k, x]) => [k, cifra(x)])) };
}

/** Il corpo da mandare, o che cosa non va. `composta` = la formula non è una somma di pesi: resta com'è. */
export function corpoVoce(m: ModuloVoce, composta: boolean): VoceGuadagnoCorpo | string {
  if (!m.nome.trim()) return "Scrivi il nome della voce.";
  const pesi: Record<string, number> = {};
  for (const [k, t] of Object.entries(m.pesi)) {
    if (!t.trim()) continue;
    const n = numeroScritto(t);
    if (n == null) return `«${t}» non è un numero.`;
    if (n !== 0) pesi[k] = n;
  }
  const periodo_s = secondiLunghi(m.quanto, m.unita);
  if (periodo_s === undefined) return "Il periodo è un numero maggiore di zero; vuoto = da sempre.";
  return { nome: m.nome.trim(), descrizione: m.descrizione.trim() || null, periodo_s, ...(composta ? {} : { pesi: Object.keys(pesi).length ? pesi : null }) };
}

/** A011: «Fiuto per gli affari: 3 (Guadagno 340, prossimo punto a 400)». Al tetto non c'è un punto dopo. */
export function testoPunto(p: { abilita: string; status: string | null; voce: { nome: string }; valore: number; forza: number; prossimo: number | null }): string {
  const n = (x: number) => String(Math.round(x * 100) / 100).replace(".", ",");
  return `${p.status ?? p.abilita}: ${n(p.forza)} (${p.voce.nome} ${n(p.valore)}, ${p.prossimo != null ? `prossimo punto a ${n(p.prossimo)}` : "al massimo"})`;
}

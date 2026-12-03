// «Riposo del gruppo» (D56): il riposo fa passare il tempo nel contesto del riposo, per la durata che indica il
// Master. Qui solo ciò che serve al modulo e al messaggio: i numeri li calcola il server.
import { nRes } from "./format.ts";

export const UNITA_RIPOSO: { key: string; label: string; secondi: number }[] = [
  { key: "min", label: "minuti", secondi: 60 },
  { key: "h", label: "ore", secondi: 3600 },
  { key: "g", label: "giorni", secondi: 86400 },
];

/** La durata proposta dal catalogo (in secondi) come valori del modulo, nell'unità più grande che la dice intera. */
export function durataRiposo(secondi: number): { quanto: string; unita: string } {
  for (const u of [UNITA_RIPOSO[2], UNITA_RIPOSO[1]]) if (secondi >= u.secondi && secondi % u.secondi === 0) return { quanto: String(secondi / u.secondi), unita: u.key };
  return { quanto: String(Math.max(1, Math.round(secondi / 60))), unita: "min" };
}

/** I secondi scelti nel modulo; null = non valido. */
export function secondiRiposo(quanto: string, unita: string): number | null {
  const s = Math.round(Number(quanto) * (UNITA_RIPOSO.find((u) => u.key === unita)?.secondi ?? 0));
  return Number.isFinite(s) && s > 0 ? s : null;
}

/** «8 ore», «1 ora», «30 minuti», «2 giorni»: come si dice al tavolo. */
export function testoDurata(secondi: number): string {
  const d = durataRiposo(secondi);
  const q = Number(d.quanto);
  const nome = d.unita === "g" ? (q === 1 ? "giorno" : "giorni") : d.unita === "h" ? (q === 1 ? "ora" : "ore") : (q === 1 ? "minuto" : "minuti");
  return `${d.quanto} ${nome}`;
}

export interface RiposoPg {
  name: string; resources: Record<string, number>; maxes: Record<string, number>;
  scaduti: string[]; tolti: string[]; a_terra?: boolean;
  /** le righe che gli inneschi delle passive hanno scritto mentre il tempo passava (D214) */
  registro?: string[];
}

/** Le righe del messaggio dopo un riposo: chi ha riposato e per quanto, chi non è tornato al massimo (il riposo non
 *  riempie più le risorse da solo: le rigenera il tempo), gli status terminati, quelli tolti dal riposo, chi è a zero,
 *  ciò che hanno fatto gli inneschi delle passive. */
export function righeRiposo(secondi: number, personaggi: RiposoPg[]): string[] {
  const out = [`Riposo di ${testoDurata(secondi)}: ${personaggi.map((p) => p.name).join(", ") || "nessuno"}.`];
  if (!personaggi.length) return out;
  const sotto = personaggi
    .map((p) => ({ p, k: Object.keys(p.maxes).filter((k) => Math.floor((p.resources[k] ?? 0) + 1e-6) < Math.floor(p.maxes[k] + 1e-6)) }))
    .filter((x) => x.k.length);
  out.push(sotto.length
    ? `Non al massimo: ${sotto.map(({ p, k }) => `${p.name} (${k.map((c) => `${c.toUpperCase()} ${nRes(p.resources[c])}`).join(", ")})`).join("; ")}.`
    : "Tutte le risorse sono al massimo.");
  const elenco = (campo: "scaduti" | "tolti") => personaggi.filter((p) => p[campo].length).map((p) => `${p.name} (${p[campo].join(", ")})`).join("; ");
  if (elenco("scaduti")) out.push(`Status terminati: ${elenco("scaduti")}.`);
  if (elenco("tolti")) out.push(`Tolti dal riposo: ${elenco("tolti")}.`);
  const a_terra = personaggi.filter((p) => p.a_terra).map((p) => p.name);
  if (a_terra.length) out.push(`HP a zero: ${a_terra.join(", ")}.`);
  for (const p of personaggi) out.push(...righeInneschi(p.name, p.registro));
  return out;
}

/** Ciò che gli inneschi delle passive di un portatore hanno fatto mentre il tempo passava (D214), una riga per
 *  ognuna, preceduta dal nome: «Kelvin — Carne viva di Kelvin si attiva.». */
export function righeInneschi(nome: string, registro: string[] | undefined): string[] {
  return (registro ?? []).map((t) => `${nome} — ${t}`);
}

/** Un portatore dopo che il tempo è passato (come lo dà «Il tempo passa»), per `righeTurno`. */
export interface TurnoPg {
  name: string; scaduti: string[]; pronte?: string[]; a_terra?: boolean; registro?: string[];
  scatti?: { nome: string; scatti: number; hp: number; nascosto: boolean }[];
}

/** Le righe del «Turno successivo» dell'incontro (D237): per chi i 6 secondi hanno cambiato qualcosa, i danni e le
 *  cure a turno, gli status finiti, le ricariche tornate pronte, chi è a zero; poi ciò che hanno fatto gli inneschi. */
export function righeTurno(personaggi: TurnoPg[] | undefined): string[] {
  return (personaggi ?? []).flatMap((p) => {
    const parti = [...(p.scatti ?? []).map((t) => `${t.nome} ${t.hp > 0 ? "+" : "−"}${nRes(Math.abs(t.hp))} HP`),
      ...p.scaduti.map((n) => `${n} finito`), ...((p.pronte ?? []).length ? [`di nuovo pronte: ${(p.pronte ?? []).join(", ")}`] : []),
      ...(p.a_terra ? ["HP a zero"] : [])];
    return [...(parti.length ? [`${p.name}: ${parti.join(", ")}.`] : []), ...righeInneschi(p.name, p.registro)];
  });
}

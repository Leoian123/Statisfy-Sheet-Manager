// Solo formattazione di valori ricevuti dal server: nessuna regola di gioco qui.
import type { DerivedFmt, RulesConfig } from "../api/types";
import { regola, regolaTesto, turnoSecondi, voc } from "./vocabolari.ts";

export function n(v: number | null | undefined): string {
  return Math.round(Number(v) || 0).toLocaleString("it-IT");
}

/** Il valore attuale di una risorsa (HP, MP, KI…): per difetto, 99,6 → «99». I valori sono esatti, con i decimali;
 *  ciò che si legge deve essere sempre ciò che si può spendere (un costo di 100 con 99,6 non si paga). I massimi e
 *  le variazioni restano arrotondati con `n` e `nDelta`. */
export function nRes(v: number | null | undefined): string {
  return Math.floor((Number(v) || 0) + 1e-9).toLocaleString("it-IT");
}

/** Una variazione con il segno, arrotondata come ogni numero mostrato: «+17», «−3». Una variazione che c'è ma non
 *  arriva a 1 si scrive «+<1»: i valori delle risorse sono esatti, l'arrotondamento è solo a schermo. */
export function nDelta(v: number | null | undefined): string {
  const x = Number(v) || 0;
  const a = Math.abs(x);
  return `${x < 0 ? "−" : "+"}${a > 0 && a < 0.5 ? "<1" : n(a)}`;
}

/** Quanto manca a una ricarica, con l'unità più grande che ci sta e per eccesso: «1 giorno», «3 mesi», «2 turni»
 *  (D73, D315: le unità del server, D524). Sotto il minuto si contano i turni di scontro (la regola `turno_secondi`). */
export function durataCirca(secondi: number | null | undefined): string {
  const s = Math.max(0, Number(secondi) || 0);
  for (const u of ["anni", "mesi", "giorni", "ore", "minuti"]) {
    const x = voc().unita_tempo.find((y) => y.chiave === u);
    if (x && s >= x.secondi) { const q = Math.ceil(s / x.secondi); return `${n(q)} ${q === 1 ? x.uno : x.tanti}`; }
  }
  const t = Math.ceil(s / Math.max(1, turnoSecondi()));
  return `${n(t)} ${t === 1 ? "turno" : "turni"}`;
}

function round1(x: number): string {
  return (Math.round(x * 10) / 10).toLocaleString("it-IT");
}

export function fmt(value: number, kind: DerivedFmt): string {
  const x = Number(value) || 0;
  switch (kind) {
    case "int": return Math.round(x).toLocaleString("it-IT");
    case "kg": return `${round1(x)} kg`;
    case "int1": return round1(x);
    case "pct": return `${round1(x)}%`;
    case "permin": return `${round1(x)}/min`;
    case "mult": return `×${(Math.round(x * 100) / 100).toLocaleString("it-IT")}`;
    case "dec": return (Math.round(x * 100) / 100).toLocaleString("it-IT");
    default: return String(value);
  }
}

/** Differenza formattata (es. "+12", "−0,5%") o stringa vuota se nulla. */
export function fmtDiff(diff: number, kind: DerivedFmt | "int"): string {
  if (Math.abs(diff) < 1e-9) return "";
  const digits = kind === "int" ? 0 : kind === "mult" ? 2 : 1;
  const v = Math.abs(diff).toLocaleString("it-IT", { maximumFractionDigits: digits, minimumFractionDigits: 0 });
  const unit = kind === "pct" ? "%" : kind === "kg" ? " kg" : "";
  return `${diff > 0 ? "+" : "−"}${v}${unit}`;
}

export function rarityKey(r: string | null | undefined): string {
  return String(r || "").toLowerCase().replace(/\s+/g, "").trim();
}

/** Rango di potere per un livello qualsiasi (lookup sulla tabella di configurazione del server). */
export function powerRankFor(rules: RulesConfig | null, level: number): string {
  if (!rules) return "";
  const r = [...rules.power_ranks].sort((a, b) => b.min - a.min).find((x) => level >= x.min);
  return r ? r.name : "";
}

export function plural(k: number, one: string, many: string): string {
  return k === 1 ? one : many;
}

/** D528: come si calcola l'EXP di un nemico, con i numeri delle regole `exp_…` del Master. */
export function testoExp(): string {
  const r = (k: string) => regolaTesto(`exp_${k}`);
  return `${r("pari_livello")}% a pari livello, ±${r("per_livello")} per livello di differenza (${r("minimo")}–${r("massimo")}%); `
    + `dal lv ${r("scalino1_livello")} ×${r("scalino1_fattore")}, dal ${r("scalino2_livello")} ×${r("scalino2_fattore")}; ${perRarita()}`;
}
/** «× grado³ della rarità»: l'esponente è la regola `esponente_rarita` (D506). */
export function perRarita(): string {
  return `× ${gradoRarita()} della rarità`;
}
export function gradoRarita(): string {
  const e = regola("esponente_rarita");
  return `grado${e === 2 ? "²" : e === 3 ? "³" : `^${regolaTesto("esponente_rarita")}`}`;
}

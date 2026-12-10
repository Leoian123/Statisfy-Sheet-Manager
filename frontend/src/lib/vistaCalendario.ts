// La vista del calendario (D379, D382, D383; studio del calendario, passo 4): come si dispongono sullo schermo le voci
// della lettura unica (`/api/calendario`) in un mese, una settimana o un'agenda. Solo disposizione: le date le legge
// lib/calendario.ts (gemella del server), chi vede che cosa lo decide il server. Funzioni pure, provate in
// tests/vistaCalendario.test.ts.
//
// Un giorno è {anno, mese (ordine da 0), giorno (da 1)} del calendario mostrato; i suoi limiti sono secondi
// dell'orologio, [da, a). Un giorno che viene tutto prima dell'apertura dell'MMO non ha limiti (null).
// La settimana (scelta del passo 4): quella del calendario, se ne ha una; senza, 7 giorni contati dal primo del mese
// (1–7, 8–14…, l'ultima più corta).
import type { GenereVoce, VoceCalendario } from "../api/calendario";
import { secondi, data, type Calendario } from "./calendario.ts";
import { voc } from "./vocabolari.ts";

export interface Giorno { anno: number; mese: number; giorno: number }
export type Modo = "mese" | "settimana" | "agenda";

/** Senza settimana del calendario, quanti giorni fa una «settimana» (e quante colonne ha il mese). */
export const SETTIMANA_SENZA = 7;
/** Quanti giorni mostra l'agenda. */
export const AGENDA_GIORNI = 30;

export const NOMI_GENERE: Record<GenereVoce, string> = {
  missione: "Missione", scadenza: "Scadenza", obiettivo: "Obiettivo fatto", innesco: "Innesco", evento: "Evento", mandato: "Fine di un mandato",
  vassallaggio: "Vassallaggio", relazione: "Relazione", storia: "Storia dei regni", reputazione: "Reputazione",
  posizione: "Posizione", sessione: "Sessione", routine: "Routine",
};

export const chiaveGiorno = (g: Giorno): string => `${g.anno}-${g.mese}-${g.giorno}`;
export const stessoGiorno = (a: Giorno, b: Giorno): boolean =>
  a.anno === b.anno && a.mese === b.mese && a.giorno === b.giorno;

/** Il giorno del calendario in cui cade un'ora dell'orologio. */
export function giornoDi(c: Calendario, ora: number): Giorno {
  const d = data(c, ora);
  return { anno: d.anno, mese: d.mese.ordine, giorno: d.giorno };
}

export function dopo(c: Calendario, g: Giorno, n = 1): Giorno {
  let { anno, mese, giorno } = g;
  giorno += n;
  while (giorno > c.mesi[mese].giorni) {
    giorno -= c.mesi[mese].giorni;
    mese += 1;
    if (mese >= c.mesi.length) { mese = 0; anno += 1; }
  }
  while (giorno < 1) {
    mese -= 1;
    if (mese < 0) { mese = c.mesi.length - 1; anno -= 1; }
    giorno += c.mesi[mese].giorni;
  }
  return { anno, mese, giorno };
}

/** Il numero del giorno dall'inizio del calendario (come lo conta lib/calendario per la settimana). */
function numero(c: Calendario, g: Giorno): number {
  const anno = c.mesi.reduce((s, m) => s + m.giorni, 0);
  const prima = c.mesi.slice(0, g.mese).reduce((s, m) => s + m.giorni, 0);
  return g.anno * anno + prima + g.giorno - 1;
}

/** Il posto del giorno nella settimana del calendario (da 0), null se il calendario non ne ha una. */
export function nellaSettimana(c: Calendario, g: Giorno): number | null {
  const n = c.settimana.length;
  if (!n) return null;
  return (((numero(c, g) + c.settimana_scarto) % n) + n) % n;
}

/** I limiti del giorno sull'orologio, [da, a); null se è tutto prima dell'apertura. Il giorno dell'apertura comincia
 *  all'apertura (0). */
export function limiti(c: Calendario, g: Giorno): { da: number; a: number } | null {
  const a = secondi(c, ...arg(dopo(c, g)));
  if (a == null || a <= 0) return null;
  return { da: secondi(c, ...arg(g)) ?? 0, a };
}
const arg = (g: Giorno): [number, number, number] => [g.anno, g.mese, g.giorno];

/** Una cella della griglia del mese: un giorno, o vuota (prima del primo giorno, per allinearlo alla settimana). */
export type Cella = Giorno | null;

/** La griglia di un mese: righe di tante colonne quanti i giorni della settimana del calendario (senza: 7). Con la
 *  settimana, il primo giorno sta nella sua colonna. */
export function griglia(c: Calendario, anno: number, mese: number): Cella[][] {
  const colonne = c.settimana.length || SETTIMANA_SENZA;
  const vuote = nellaSettimana(c, { anno, mese, giorno: 1 }) ?? 0;
  const celle: Cella[] = Array.from({ length: vuote }, () => null);
  for (let g = 1; g <= c.mesi[mese].giorni; g++) celle.push({ anno, mese, giorno: g });
  while (celle.length % colonne) celle.push(null);
  const righe: Cella[][] = [];
  for (let i = 0; i < celle.length; i += colonne) righe.push(celle.slice(i, i + colonne));
  return righe;
}

/** I giorni della settimana di `g` (vedi il modulo). */
export function settimana(c: Calendario, g: Giorno): Giorno[] {
  const pos = nellaSettimana(c, g);
  if (pos != null) {
    const primo = dopo(c, g, -pos);
    return Array.from({ length: c.settimana.length }, (_, i) => dopo(c, primo, i));
  }
  const primo = Math.floor((g.giorno - 1) / SETTIMANA_SENZA) * SETTIMANA_SENZA + 1;
  const n = Math.min(SETTIMANA_SENZA, c.mesi[g.mese].giorni - primo + 1);
  return Array.from({ length: n }, (_, i) => ({ anno: g.anno, mese: g.mese, giorno: primo + i }));
}

/** Il giorno a cui si sposta il cursore con ‹ e › in ogni modo. */
export function sposta(c: Calendario, modo: Modo, g: Giorno, verso: 1 | -1): Giorno {
  if (modo === "mese") {
    let { anno, mese } = g;
    mese += verso;
    if (mese < 0) { mese = c.mesi.length - 1; anno -= 1; }
    if (mese >= c.mesi.length) { mese = 0; anno += 1; }
    return { anno, mese, giorno: Math.min(g.giorno, c.mesi[mese].giorni) };
  }
  if (modo === "agenda") return dopo(c, g, verso * AGENDA_GIORNI);
  const giorni = settimana(c, g);
  return verso > 0 ? dopo(c, giorni[giorni.length - 1]) : dopo(c, giorni[0], -1);
}

/** I giorni che un modo mostra attorno al cursore (il mese intero, la settimana, i giorni dell'agenda). */
export function giorniDi(c: Calendario, modo: Modo, g: Giorno): Giorno[] {
  if (modo === "mese") return griglia(c, g.anno, g.mese).flat().filter((x): x is Giorno => x != null);
  if (modo === "settimana") return settimana(c, g);
  return Array.from({ length: AGENDA_GIORNI }, (_, i) => dopo(c, g, i));
}

/** La finestra da chiedere al server per dei giorni: dal primo che ha limiti alla fine dell'ultimo. */
export function finestra(c: Calendario, giorni: Giorno[]): { da: number; a: number } | null {
  const ls = giorni.map((g) => limiti(c, g)).filter((x): x is { da: number; a: number } => x != null);
  if (!ls.length) return null;
  return { da: ls[0].da, a: ls[ls.length - 1].a - 1 };
}

/** Una voce dura (ha una fine, o è in corso senza fine). */
export const dura = (v: Pick<VoceCalendario, "fine" | "quando">): boolean => v.fine != null || v.quando === "in_corso";

/** Che cosa mostra un giorno: le voci che cadono in quel giorno, quelle che cominciano e quelle che finiscono lì. */
export interface NelGiorno { voce: VoceCalendario; come: "qui" | "inizia" | "finisce" }

/** **La disposizione**: per ogni giorno (chiave) le sue voci in ordine di ora; `in_corso` le voci che durano e sono
 *  cominciate prima del primo giorno (stanno sopra la griglia, non su ogni giorno). Un giorno senza limiti non ha
 *  voci. */
export function disponi(c: Calendario, giorni: Giorno[], voci: VoceCalendario[]): {
  perGiorno: Map<string, NelGiorno[]>; in_corso: VoceCalendario[];
} {
  const perGiorno = new Map<string, NelGiorno[]>();
  const ls = giorni.map((g) => ({ g, l: limiti(c, g) })).filter((x) => x.l != null) as { g: Giorno; l: { da: number; a: number } }[];
  const primo = ls.length ? ls[0].l.da : Infinity;
  const in_corso: VoceCalendario[] = [];
  const metti = (ora: number, x: NelGiorno) => {
    const d = ls.find(({ l }) => l.da <= ora && ora < l.a);
    if (!d) return false;
    const k = chiaveGiorno(d.g);
    perGiorno.set(k, [...(perGiorno.get(k) ?? []), x]);
    return true;
  };
  for (const v of voci) {
    if (!dura(v)) { metti(v.ora, { voce: v, come: "qui" }); continue; }
    if (v.ora < primo) in_corso.push(v);
    else metti(v.ora, { voce: v, come: v.fine != null && limitiStessoGiorno(ls, v.ora, v.fine) ? "qui" : "inizia" });
    if (v.fine != null && !limitiStessoGiorno(ls, v.ora, v.fine)) metti(v.fine, { voce: v, come: "finisce" });
  }
  for (const xs of perGiorno.values()) xs.sort((a, b) => oraDi(a) - oraDi(b) || a.voce.chiave.localeCompare(b.voce.chiave));
  return { perGiorno, in_corso };
}
const oraDi = (x: NelGiorno): number => (x.come === "finisce" ? x.voce.fine ?? x.voce.ora : x.voce.ora);
function limitiStessoGiorno(ls: { l: { da: number; a: number } }[], ora: number, fine: number): boolean {
  const d = ls.find(({ l }) => l.da <= ora && ora < l.a);
  return d != null && fine <= d.l.a;
}

/** Il giorno dell'adesso è dentro i giorni mostrati? */
export const contiene = (giorni: Giorno[], g: Giorno): boolean => giorni.some((x) => stessoGiorno(x, g));

/** Le unità del conto alla rovescia, dalla più grande, dal server (D524). */
const UNITA = (): [number, string, string][] => voc().unita_tempo
  .filter((u) => ["anni", "giorni", "ore", "minuti"].includes(u.chiave))
  .sort((a, b) => b.secondi - a.secondi).map((u) => [u.secondi, u.uno, u.tanti]);

/** **Il conto alla rovescia in tempo di gioco** (C5): «fra 3 giorni e 4 ore», «2 anni fa», «adesso». Le due unità più
 *  grandi che ci stanno (un anno = 360 giorni, D315). */
export function fraQuanto(ora: number, adesso: number): string {
  const d = Math.trunc(ora - adesso);
  let s = Math.abs(d);
  if (s < 60) return "adesso";
  const parti: string[] = [];
  for (const [q, uno, tanti] of UNITA()) {
    if (parti.length === 2) break;
    const n = Math.floor(s / q);
    if (n > 0) { parti.push(`${n} ${n === 1 ? uno : tanti}`); s -= n * q; }
    else if (parti.length) break;
  }
  const t = parti.join(" e ");
  return d > 0 ? `fra ${t}` : `${t} fa`;
}

/** «08:05» di un'ora dell'orologio nel calendario mostrato. */
export function hhmm(c: Calendario, ora: number): string {
  const d = data(c, ora);
  return `${String(d.ora).padStart(2, "0")}:${String(d.minuto).padStart(2, "0")}`;
}

/** Il titolo del periodo mostrato: «Quarto mese 1844», «11–17 Quarto mese 1844», «11 Quarto mese – 10 Quinto mese 1844». */
export function titolo(c: Calendario, modo: Modo, g: Giorno): string {
  if (modo === "mese") return `${c.mesi[g.mese].nome} ${g.anno}`;
  const gs = giorniDi(c, modo, g);
  const a = gs[0], b = gs[gs.length - 1];
  if (a.anno === b.anno && a.mese === b.mese) return `${a.giorno}–${b.giorno} ${c.mesi[a.mese].nome} ${a.anno}`;
  const sx = `${a.giorno} ${c.mesi[a.mese].nome}${a.anno !== b.anno ? ` ${a.anno}` : ""}`;
  return `${sx} – ${b.giorno} ${c.mesi[b.mese].nome} ${b.anno}`;
}

/** Il nome breve di un giorno nella testata (il giorno della settimana, se il calendario ne ha una). */
export function nomeGiorno(c: Calendario, g: Giorno): string {
  const pos = nellaSettimana(c, g);
  return pos != null ? c.settimana[pos].nome : "";
}

/** D504: gli stati di una voce che la chiudono già. Una scadenza di un finale raggiunto (o già scaduto) non è più
 *  «in vista», anche se la sua ora viene dopo l'adesso. */
const CHIUSE = new Set(["raggiunto", "scaduto"]);

/** **Le voci di «Prossimamente»** (D504): quelle non ancora passate e non chiuse dalla loro fonte, al più `quante`. */
export function inVista(voci: VoceCalendario[], quante: number): VoceCalendario[] {
  return voci.filter((v) => v.quando !== "passato" && !(v.genere === "scadenza" && CHIUSE.has(v.stato))).slice(0, quante);
}

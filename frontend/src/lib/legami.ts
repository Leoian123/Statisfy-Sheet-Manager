/* Mappa dei legami: funzioni pure (disposizione dei nodi, archi multipli, frasi, filtri). Nessuna chiamata al server. */
import type { Legame, Mappa, Nodo, TipoLegame, Tono, Visibilita } from "../api/legami";

export interface Punto { x: number; y: number }

/** Persone senza legami mostrate nella mappa; le altre si trovano nell'elenco. */
export const SOLI_MAX = 12;

function hash(s: string): number {
  let h = 2166136261;
  for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619);
  return (h >>> 0) / 4294967295;
}

/**
 * Disposizione a molle (deterministica: stessi dati → stessa mappa). Il nodo `centro` (il PG di chi guarda) sta
 * nel mezzo; `fissi` sono i nodi spostati a mano, che restano dove sono; `semi` le posizioni della mappa di prima
 * (un legame nuovo non rimescola tutto). Coordinate attorno a (0, 0).
 */
export function disponi(keys: string[], archi: [string, string][], centro: string | null = null,
                        fissi: Record<string, Punto> = {}, semi: Record<string, Punto> = {},
                        forma: "largo" | "alto" = "largo"): Record<string, Punto> {
  const n = keys.length;
  const pos: Record<string, Punto> = {};
  if (!n) return pos;
  const k = 110;   // distanza ideale fra due nodi
  const r0 = k * Math.max(1, Math.sqrt(n)) * 0.7;
  keys.forEach((key, i) => {
    if (fissi[key]) pos[key] = { ...fissi[key] };
    else if (semi[key]) pos[key] = { ...semi[key] };
    else if (key === centro) pos[key] = { x: 0, y: 0 };
    else {
      const a = (i / n) * Math.PI * 2 + hash(key) * 0.6;
      const r = r0 * (0.6 + hash(key + "r") * 0.5);
      pos[key] = { x: Math.cos(a) * r, y: Math.sin(a) * r };
    }
  });
  // chi non ha legami non entra nelle molle: va in fila sotto la mappa (altrimenti la spinge ai bordi e la rimpicciolisce)
  const grado: Record<string, number> = {};
  for (const [x, y] of archi) if (x !== y && pos[x] && pos[y]) { grado[x] = (grado[x] ?? 0) + 1; grado[y] = (grado[y] ?? 0) + 1; }
  const soli = keys.filter((q) => !grado[q] && q !== centro && !fissi[q]);
  // troppi isolati riempirebbero la mappa: oltre SOLI_MAX restano solo nell'elenco (senza posizione)
  if (soli.length > SOLI_MAX && soli.length < n) {
    const tieni = new Set(soli.slice(SOLI_MAX));
    return disponi(keys.filter((q) => !tieni.has(q)), archi, centro, fissi, semi, forma);
  }
  if (soli.length && soli.length < n) {
    const altri = keys.filter((q) => !soli.includes(q));
    const res = disponi(altri, archi, centro, fissi, semi, forma);
    const xs = altri.map((q) => res[q].x), ys = altri.map((q) => res[q].y);
    const x0 = Math.min(...xs), x1 = Math.max(...xs, x0 + k * 3), y1 = Math.max(...ys);
    const perRiga = Math.max(1, Math.floor((x1 - x0) / (k * 0.95)) + 1);
    soli.forEach((q, i) => {
      res[q] = semi[q] ? { ...semi[q] } : { x: x0 + (i % perRiga) * k * 0.95, y: y1 + k * 1.1 + Math.floor(i / perRiga) * k * 0.8 };
    });
    return res;
  }
  const fermi = (key: string) => !!fissi[key] || key === centro;
  const E = archi.filter(([a, b]) => pos[a] && pos[b] && a !== b);
  // ripartendo dalla mappa di prima (semi) i nodi si muovono poco: chi guarda ritrova le persone dov'erano
  const giaNoti = keys.filter((q) => semi[q]).length;
  let t = giaNoti >= n / 2 ? k * 0.25 : k * 0.9;
  const giri = n > 80 ? 160 : 260;
  for (let it = 0; it < giri; it++) {
    const d: Record<string, Punto> = {};
    for (const key of keys) d[key] = { x: 0, y: 0 };
    for (let i = 0; i < n; i++) {
      const a = keys[i], pa = pos[a];
      for (let j = i + 1; j < n; j++) {
        const b = keys[j], pb = pos[b];
        let dx = pa.x - pb.x, dy = pa.y - pb.y;
        let dist = Math.hypot(dx, dy);
        if (dist < 0.01) { dx = hash(a + b) - 0.5; dy = hash(b + a) - 0.5; dist = 0.5; }
        const f = (k * k) / dist;
        const fx = (dx / dist) * f, fy = (dy / dist) * f;
        d[a].x += fx; d[a].y += fy; d[b].x -= fx; d[b].y -= fy;
      }
    }
    for (const [a, b] of E) {
      const dx = pos[a].x - pos[b].x, dy = pos[a].y - pos[b].y;
      const dist = Math.max(0.01, Math.hypot(dx, dy));
      const f = (dist * dist) / k;
      const fx = (dx / dist) * f, fy = (dy / dist) * f;
      d[a].x -= fx; d[a].y -= fy; d[b].x += fx; d[b].y += fy;
    }
    for (const key of keys) {
      if (fermi(key)) continue;
      const p = pos[key];
      d[key].x -= p.x * 0.04 * k / 10; d[key].y -= p.y * 0.04 * k / 10;   // gravità verso il centro
      const len = Math.max(0.01, Math.hypot(d[key].x, d[key].y));
      p.x += (d[key].x / len) * Math.min(len, t);
      p.y += (d[key].y / len) * Math.min(len, t);
    }
    t = Math.max(1, t * 0.975);
  }
  // La mappa prende la forma dello schermo: di lato sul computer, in piedi sul telefono (se nessuno l'ha sistemata a mano)
  if (!Object.keys(fissi).length && !giaNoti) {
    const xs = keys.map((q) => pos[q].x), ys = keys.map((q) => pos[q].y);
    const w = Math.max(...xs) - Math.min(...xs), h = Math.max(...ys) - Math.min(...ys);
    if (forma === "largo" ? h > w * 1.1 : w > h * 1.1) {
      for (const q of keys) pos[q] = { x: pos[q].y, y: pos[q].x };
    }
  }
  return pos;
}

/** Riquadro che contiene tutti i punti, con margine (per il viewBox dell'SVG). */
export function riquadro(pos: Record<string, Punto>, margine = 70): { x: number; y: number; w: number; h: number } {
  const ps = Object.values(pos);
  if (!ps.length) return { x: -200, y: -150, w: 400, h: 300 };
  const xs = ps.map((p) => p.x), ys = ps.map((p) => p.y);
  let x = Math.min(...xs) - margine, y = Math.min(...ys) - margine;
  let w = Math.max(...xs) + margine - x, h = Math.max(...ys) + margine - y;
  // mai troppo stretta: pochi nodi non devono diventare enormi
  if (w < 420) { x -= (420 - w) / 2; w = 420; }
  if (h < 300) { y -= (300 - h) / 2; h = 300; }
  return { x, y, w, h };
}

/** Più legami fra gli stessi due nodi: curvature diverse (…, -1, 0, +1, …) per non sovrapporsi. Il segno è riferito
 *  al verso da → a, così due frecce opposte fra gli stessi nodi non finiscono una sull'altra. */
export function curvature(legami: Pick<Legame, "id" | "da" | "a">[]): Record<number, number> {
  const per: Record<string, Pick<Legame, "id" | "da" | "a">[]> = {};
  for (const l of legami) (per[[l.da, l.a].sort().join("|")] ??= []).push(l);
  const out: Record<number, number> = {};
  for (const ls of Object.values(per)) {
    ls.forEach((l, i) => {
      const c = (i - (ls.length - 1) / 2) * (ls.length === 2 ? 2 : 1);   // due archi: ±1, così le etichette non si toccano
      out[l.id] = (l.da <= l.a ? c : -c) + 0;   // + 0: niente -0
    });
  }
  return out;
}

/** Percorso SVG fra due punti, curvo di `c` passi, accorciato di `r` alle estremità (per non entrare nei cerchi). */
export function percorso(p: Punto, q: Punto, c: number, r = 26): { d: string; mezzo: Punto } {
  const dx = q.x - p.x, dy = q.y - p.y;
  const len = Math.max(1, Math.hypot(dx, dy));
  const nx = -dy / len, ny = dx / len;
  const off = c * 64;
  const cx = (p.x + q.x) / 2 + nx * off, cy = (p.y + q.y) / 2 + ny * off;
  const accorcia = (from: Punto, to: Punto) => {
    const ddx = to.x - from.x, ddy = to.y - from.y;
    const l = Math.max(1, Math.hypot(ddx, ddy));
    const s = Math.min(r, l / 2 - 1);
    return { x: from.x + (ddx / l) * s, y: from.y + (ddy / l) * s };
  };
  const a = accorcia(p, { x: cx, y: cy });
  const b = accorcia(q, { x: cx, y: cy });
  const mezzo = { x: 0.25 * a.x + 0.5 * cx + 0.25 * b.x, y: 0.25 * a.y + 0.5 * cy + 0.25 * b.y };
  const f = (n: number) => n.toFixed(1);
  return { d: `M${f(a.x)},${f(a.y)} Q${f(cx)},${f(cy)} ${f(b.x)},${f(b.y)}`, mezzo };
}

/** Il colore della freccia per ogni tono del motore (presentazione: il vocabolario lo manda il server). */
export const TONO_VAR: Record<Tono, string> = {
  positivo: "var(--good)", neutro: "var(--mp)", teso: "var(--warn)", negativo: "var(--bad)",
};

/** D519: il tipo di legame per id; uno che la mappa non conosce si mostra come «?», neutro. */
export function tipoDi(m: Pick<Mappa, "tipi">, id: number | null | undefined): TipoLegame {
  return m.tipi.find((t) => t.id === id) ?? { id: id ?? 0, nome: "?", tono: "neutro", archiviata: false };
}

/** «Kelvin → Bram» oppure «Kelvin ↔ Bram». */
export function frase(l: Pick<Legame, "da" | "a" | "reciproco">, nomi: Record<string, string>): string {
  return `${nomi[l.da] ?? "?"} ${l.reciproco ? "↔" : "→"} ${nomi[l.a] ?? "?"}`;
}

export function visLabel(v: Visibilita, master: boolean, quanti = 0): string {
  if (v === "alcuni") return quanti === 1 ? "Visibile a 1 personaggio" : `Visibile a ${quanti} personaggi`;
  return master ? "Nascosto ai giocatori" : "Solo tu (e il Master)";
}

export type Filtro = "tutti" | "master" | "giocatori" | "nascosti" | "segreti";

export function filtra(legami: Legame[], f: Filtro, testo: string, nomi: Record<string, string>): Legame[] {
  const t = testo.trim().toLowerCase();
  return legami.filter((l) => {
    if (f === "master" && l.char_id != null) return false;
    if (f === "giocatori" && l.char_id == null) return false;
    if (f === "nascosti" && l.visibilita !== "nessuno") return false;
    if (f === "segreti" && !l.segreto) return false;
    if (!t) return true;
    return [nomi[l.da], nomi[l.a], l.nota, l.segreto?.nota, l.autore].some((s) => (s ?? "").toLowerCase().includes(t));
  });
}

/** Legami che toccano un nodo, e i suoi vicini (per evidenziarli). */
export function vicini(legami: Pick<Legame, "da" | "a">[], key: string): Set<string> {
  const s = new Set<string>([key]);
  for (const l of legami) {
    if (l.da === key) s.add(l.a);
    if (l.a === key) s.add(l.da);
  }
  return s;
}

export function iniziali(nome: string): string {
  const p = nome.replace(/[«»"'()]/g, " ").split(/\s+/).filter(Boolean);
  if (!p.length) return "?";
  return (p.length === 1 ? p[0].slice(0, 2) : p[0][0] + p[p.length - 1][0]).toUpperCase();
}

/** Iniziali diverse per ogni nodo: in caso di doppioni si allungano (CO, COR) o prendono un numero. */
export function inizialiUniche(nodi: { key: string; nome: string }[]): Record<string, string> {
  const out: Record<string, string> = {};
  const usate = new Map<string, number>();
  for (const n of nodi) usate.set(iniziali(n.nome), (usate.get(iniziali(n.nome)) ?? 0) + 1);
  const prese = new Set<string>();
  for (const n of nodi) {
    let v = iniziali(n.nome);
    if ((usate.get(v) ?? 0) > 1) {
      const parole = n.nome.replace(/[«»"'()]/g, " ").split(/\s+/).filter(Boolean);
      const alt = [v, (parole[0] ?? "").slice(0, 3).toUpperCase(), (parole[0]?.[0] ?? "") + (parole[parole.length - 1] ?? "").slice(0, 2).toUpperCase()];
      v = alt.find((x) => x && !prese.has(x)) ?? v;
      let i = 2;
      const base = v;
      while (prese.has(v)) v = `${base.slice(0, 2)}${i++}`;
    }
    prese.add(v);
    out[n.key] = v;
  }
  return out;
}

export function nomiDi(nodi: Nodo[]): Record<string, string> {
  return Object.fromEntries(nodi.map((n) => [n.key, n.nome]));
}

/** Testo breve per un nome lungo sotto il cerchio. */
export function corto(s: string, n = 20): string {
  return s.length <= n ? s : s.slice(0, n - 1) + "…";
}

/* ---------------- zoom e spostamento ---------------- */
/** Inquadratura: `s` = ingrandimento rispetto alla mappa intera (1 = tutta), `cx`/`cy` = centro inquadrato. */
export interface Inquadra { s: number; cx: number; cy: number }
export const ZOOM_MIN = 0.6;
export const ZOOM_MAX = 6;

export function inquadraTutto(box: { x: number; y: number; w: number; h: number }): Inquadra {
  return { s: 1, cx: box.x + box.w / 2, cy: box.y + box.h / 2 };
}

/** viewBox dell'SVG per un'inquadratura. */
export function viewBox(box: { w: number; h: number }, v: Inquadra): { x: number; y: number; w: number; h: number } {
  const w = box.w / v.s, h = box.h / v.s;
  return { x: v.cx - w / 2, y: v.cy - h / 2, w, h };
}

/** Ingrandisce (fattore > 1) o rimpicciolisce tenendo fermo il punto `p` (dove sta il mouse o il centro delle dita). */
export function zoomA(v: Inquadra, fattore: number, p: Punto): Inquadra {
  const s = Math.min(ZOOM_MAX, Math.max(ZOOM_MIN, v.s * fattore));
  const k = v.s / s;   // il punto sotto il cursore resta dov'è
  return { s, cx: p.x + (v.cx - p.x) * k, cy: p.y + (v.cy - p.y) * k };
}

const senzaAccenti = (s: string) => s.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();

/** Nodi che corrispondono alla ricerca: prima chi inizia con il testo, poi chi lo contiene (nome o descrizione). */
export function cercaNodi<T extends { nome: string; sotto?: string }>(nodi: T[], testo: string, max = 8): T[] {
  const t = senzaAccenti(testo.trim());
  if (!t) return [];
  const inizio: T[] = [], dentro: T[] = [];
  for (const n of nodi) {
    const nome = senzaAccenti(n.nome);
    if (nome.startsWith(t) || nome.split(/\s+/).some((w) => w.startsWith(t))) inizio.push(n);
    else if (nome.includes(t) || senzaAccenti(n.sotto ?? "").includes(t)) dentro.push(n);
  }
  return [...inizio, ...dentro].slice(0, max);
}

/* Allegati al tiro d100 della Plancia di gioco: cosa si può allegare (con i valori suggeriti) e come rifare
   gli allegati di un tiro già fatto ("Ripeti ultimo"). Solo funzioni pure: testate in tests/attach.test.ts. */
import type { Character, Roll, RollCall, RollModKind } from "../api/types";
import { ROMAN } from "./format.ts";

export interface AttachItem {
  key: string; kind: RollModKind; name: string; sub: string; rarity?: string; mod: number; text: string; raw?: string;
  /** Solo per un'abilità: l'istanza del catalogo che il PG conosce. È questo che va al server, non il nome. */
  istanza_id?: number;
  /** Solo per un titolo: il titolo del catalogo che il PG possiede (passo 9). È questo che va al server. */
  titolo_id?: number;
}
export interface AttachGroup { label: string; items: AttachItem[] }
export type Attached = Record<string, AttachItem>;

const nf = (x: number) => (Math.round(x * 100) / 100).toLocaleString("it-IT");
const roman = (n: unknown) => ROMAN[Math.max(1, Math.min(10, Number(n) || 1))];

/** Modificatore valido per il server: intero tra −999 e 999 (testo o NaN → 0). */
export const clampMod = (v: number) => Math.max(-999, Math.min(999, Math.trunc(Number(v) || 0)));

const TIPO: Record<string, string> = { incantesimo: "Incantesimo", miracolo: "Miracolo", skill: "Skill", passiva: "Passiva", attiva: "Attiva" };

/** Cosa si può allegare, con i valori suggeriti: le abilità del catalogo che il PG conosce +2 per Grado (ognuna è
 *  un nodo: un ramo sta sotto la sua skill); i titoli del catalogo che possiede (per id) e i talenti 0; Re dei Giochi =
 *  bonus Fortuna arrotondato; senza quel talento, una voce "Bonus Fortuna sui tiri". Le skill e i titoli scritti
 *  sulla scheda prima del catalogo non si allegano (D59). */
export function attachables(c: Pick<Character, "derived" | "abilita" | "titoli" | "talents" | "totals">): AttachGroup[] {
  const luckD = c.derived.find((d) => d.key === "bonusFortuna");
  const luck = luckD ? Number(luckD.value) : null;
  const groups: AttachGroup[] = [];
  const ab: AttachItem[] = (c.abilita || []).map((a) => ({ key: "ab:" + a.id, kind: "Abilità", istanza_id: a.id,
    name: a.nome, sub: `${a.profondita ? "↳ " : ""}Grado ${roman(a.grado)} · ${a.categoria || TIPO[a.tipo] || a.tipo}`,
    mod: 2 * (Number(a.grado) || 0), text: a.mech_testo || a.descrizione || `${TIPO[a.tipo] || "Abilità"} di Grado ${roman(a.grado)}` }));
  if (ab.length) groups.push({ label: "Abilità", items: ab });
  const ti: AttachItem[] = (c.titoli || []).map((t) => ({ key: "ti:" + t.titolo_id, kind: "Titolo", titolo_id: t.titolo_id, name: t.nome,
    sub: t.rarita_nome || "rarità da definire", ...(t.rarita_nome ? { rarity: t.rarita_nome } : {}),
    mod: 0, text: t.modificatori.map((m) => m.testo).join(", ") || t.descrizione || "Effetto narrativo" }));
  if (ti.length) groups.push({ label: "Titoli", items: ti });
  const lck = c.totals?.LCK;
  const ta: AttachItem[] = (c.talents || []).map((t) => {
    const isLuck = /re dei giochi/i.test(t.name) && luck != null;
    return { key: "ta:" + t.name, kind: "Talento", name: t.name, sub: t.rarity + (t.origin ? ` · ${t.origin}` : ""), rarity: t.rarity,
      mod: isLuck ? Math.round(luck!) : 0, text: (t.effect || "") + (isLuck ? ` · ora +${nf(luck!)} (LCK ${lck ?? "?"}/100)` : "") };
  });
  if (ta.length) groups.push({ label: "Talenti", items: ta });
  if (luck != null && !ta.some((x) => /re dei giochi/i.test(x.name))) {
    groups.push({ label: "Statistiche", items: [{ key: "der:fortuna", kind: "Fortuna", name: "Bonus Fortuna sui tiri", sub: "LCK / 100",
      mod: Math.round(luck), text: "Dalla Fortuna (LCK)" }] });
  }
  return groups;
}

/** Filtra i gruppi per testo (nome, sottotitolo, effetto), senza distinguere maiuscole; toglie i gruppi vuoti. */
export function filterGroups(groups: AttachGroup[], q: string): AttachGroup[] {
  const ql = q.trim().toLowerCase();
  if (!ql) return groups;
  return groups.map((g) => ({ ...g, items: g.items.filter((it) => `${it.name} ${it.sub} ${it.text}`.toLowerCase().includes(ql)) }))
    .filter((g) => g.items.length);
}

/** Rifà la preparazione di un tiro già fatto: stessi allegati con lo stesso valore, stesso motivo e dichiarazione.
 *  Un'abilità si ritrova con l'id dell'istanza, un titolo con il suo id, il resto con il nome. Un allegato che non c'è più nella scheda
 *  (abilità tolta, titolo evoluto, skill di prima del catalogo) viene saltato e contato in `missing`. */
export function fromRoll(r: Pick<Roll, "mods" | "reason" | "call">, groups: AttachGroup[]): { attached: Attached; reason: string; call: RollCall | null; missing: string[] } {
  const all = groups.flatMap((g) => g.items);
  const attached: Attached = {};
  const missing: string[] = [];
  for (const m of r.mods || []) {
    const it = m.kind === "Abilità" ? all.find((x) => x.kind === m.kind && x.istanza_id === m.istanza_id)
      : m.kind === "Titolo" ? all.find((x) => x.kind === m.kind && m.titolo_id != null && x.titolo_id === m.titolo_id)
      : all.find((x) => x.kind === m.kind && x.name === m.name);
    if (it) attached[it.key] = { ...it, mod: clampMod(m.mod) };
    else missing.push(m.name);
  }
  return { attached, reason: r.reason || "", call: r.call ?? null, missing };
}

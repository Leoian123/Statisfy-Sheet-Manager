/* Allegati al tiro d100 della Plancia di gioco: cosa si può allegare (con i valori suggeriti) e come rifare
   gli allegati di un tiro già fatto ("Ripeti ultimo"). Solo funzioni pure: testate in tests/attach.test.ts. */
import type { Character, Roll, RollCall, RollModKind } from "../api/types";
import { nomeTipoAbilita, romano } from "./vocabolari.ts";
import { bonusDi } from "./titoli.ts";

export interface AttachItem {
  key: string; kind: RollModKind; name: string; sub: string; rarity?: string; mod: number; text: string; raw?: string;
  /** Solo per un'abilità: l'istanza del catalogo che il PG conosce. È questo che va al server, non il nome. */
  istanza_id?: number;
  /** Solo per un titolo: il titolo del catalogo che il PG possiede (passo 9). È questo che va al server. */
  titolo_id?: number;
  /** Solo per un talento: il talento del catalogo che il PG possiede (passo 10). È questo che va al server. */
  talento_id?: number;
  /** D499: per un valore derivato della scheda, la sua chiave. È questa che va al server. */
  derivata?: string;
}
export interface AttachGroup { label: string; items: AttachItem[] }
export type Attached = Record<string, AttachItem>;

const nf = (x: number) => (Math.round(x * 100) / 100).toLocaleString("it-IT");
const roman = (n: unknown) => romano(Math.max(1, Math.min(10, Number(n) || 1)));

/** Modificatore valido per il server: intero tra −999 e 999 (testo o NaN → 0). */
export const clampMod = (v: number) => Math.max(-999, Math.min(999, Math.trunc(Number(v) || 0)));


/** Cosa si può allegare, con i valori suggeriti: le abilità del catalogo che il PG conosce +2 per Grado (ognuna è
 *  un nodo: un ramo sta sotto la sua skill); i titoli e i talenti del catalogo che possiede (per id) 0; il Bonus
 *  Fortuna della scheda, arrotondato, come voce a parte per chi lo ha. Nessuna voce è riconosciuta dal nome. Skill,
 *  titoli e talenti scritti sulla scheda prima del catalogo non si allegano (D59). */
export function attachables(c: Pick<Character, "derived" | "abilita" | "titoli" | "talenti"> & Partial<Pick<Character, "oggetti">>): AttachGroup[] {
  const luckD = c.derived.find((d) => d.key === "bonusFortuna");
  const luck = luckD ? Number(luckD.value) : null;
  const groups: AttachGroup[] = [];
  // D62: il grado di un'abilità con più istanze è uno solo (`grado_abilita`, che può superare X); ogni istanza resta
  // una voce, con il suo numero
  const grado = (a: Character["abilita"][number]) => Number(a.grado_abilita ?? a.grado) || 0;
  const scritto = (a: Character["abilita"][number]) => (grado(a) > 10 ? String(grado(a)) : roman(grado(a)));
  const ab: AttachItem[] = (c.abilita || []).map((a) => ({ key: "ab:" + a.id, kind: "Abilità", istanza_id: a.id,
    name: (a.istanze ?? 1) > 1 ? `${a.nome} (${a.istanza_n}ª)` : a.nome,
    sub: `${a.profondita ? "↳ " : ""}Grado ${scritto(a)} · ${a.categoria || nomeTipoAbilita(a.tipo)}`,
    mod: 2 * grado(a), text: a.mech_testo || a.descrizione || `${a.tipo ? nomeTipoAbilita(a.tipo) : "Abilità"} di Grado ${scritto(a)}` }));
  if (ab.length) groups.push({ label: "Abilità", items: ab });
  const ti: AttachItem[] = (c.titoli || []).map((t) => ({ key: "ti:" + t.titolo_id, kind: "Titolo", titolo_id: t.titolo_id, name: t.nome,
    sub: t.rarita_nome || "rarità da definire", ...(t.rarita_nome ? { rarity: t.rarita_nome } : {}),
    mod: 0, text: bonusDi(t.concessioni).map((m) => m.testo).join(", ") || t.descrizione || "Effetto narrativo" }));
  if (ti.length) groups.push({ label: "Titoli", items: ti });
  const ta: AttachItem[] = (c.talenti || []).map((t) => ({ key: "ta:" + t.talento_id, kind: "Talento", talento_id: t.talento_id, name: t.nome,
    sub: t.rarita_nome || "rarità da definire", ...(t.rarita_nome ? { rarity: t.rarita_nome } : {}),
    mod: 0, text: t.descrizione || bonusDi(t.concessioni).map((m) => m.testo).join(", ") || "Nessun effetto descritto" }));
  if (ta.length) groups.push({ label: "Talenti", items: ta });
  // D499: le copie che porta (per id), con il bonus 0 come titoli e talenti: lo propone il giocatore
  const og: AttachItem[] = (c.oggetti || []).map((o) => ({ key: "og:" + o.id, kind: "Oggetto", istanza_id: o.id, name: o.nome,
    // rilievo 20 del 16/12: di una pila si legge quanti ne ha (Aurum × 120), non solo dove sta
    sub: `${o.quantita > 1 ? `× ${o.quantita.toLocaleString("it-IT")} · ` : ""}${o.indossata.length ? "indossato" : "nella borsa"}`, mod: 0, text: o.descrizione || "Oggetto posseduto" }));
  if (og.length) groups.push({ label: "Oggetti", items: og });
  const st: AttachItem[] = [];
  if (luck != null) {
    // il valore è quello che la scheda calcola adesso (con ciò che lo modifica: un titolo, uno status)
    st.push({ key: "der:fortuna", kind: "Fortuna", name: "Bonus Fortuna sui tiri", sub: `ora +${nf(luck)}`,
      mod: Math.round(luck), text: "Il Bonus Fortuna della scheda" });
  }
  // D499: gli altri valori derivati della scheda (Furtività, Lettura…), per chiave. Il bonus parte da 0 come per
  // titoli e oggetti: il valore di adesso (Furtività 59) non è un bonus sul d100, lo propone il giocatore
  for (const d of c.derived) {
    if (d.key === "bonusFortuna" || !Number.isFinite(Number(d.value))) continue;
    st.push({ key: "dv:" + d.key, kind: "Derivata", derivata: d.key, name: d.label, sub: `ora ${nf(Number(d.value))}`,
      mod: 0, text: `${d.label} della scheda` });
  }
  if (st.length) groups.push({ label: "Statistiche", items: st });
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
 *  Un'abilità si ritrova con l'id dell'istanza, un titolo e un talento con il loro id; solo il Bonus Fortuna con il nome. Un allegato
 *  che non c'è più nella scheda (abilità tolta, titolo evoluto, skill o talento di prima del catalogo) viene saltato e contato in `missing`. */
export function fromRoll(r: Pick<Roll, "mods" | "reason" | "call">, groups: AttachGroup[]): { attached: Attached; reason: string; call: RollCall | null; missing: string[] } {
  const all = groups.flatMap((g) => g.items);
  const attached: Attached = {};
  const missing: string[] = [];
  for (const m of r.mods || []) {
    const it = m.kind === "Abilità" || m.kind === "Oggetto" ? all.find((x) => x.kind === m.kind && x.istanza_id === m.istanza_id)
      : m.kind === "Derivata" ? all.find((x) => x.kind === m.kind && m.key != null && x.derivata === m.key)
      : m.kind === "Titolo" ? all.find((x) => x.kind === m.kind && m.titolo_id != null && x.titolo_id === m.titolo_id)
      : m.kind === "Talento" ? all.find((x) => x.kind === m.kind && m.talento_id != null && x.talento_id === m.talento_id)
      : all.find((x) => x.kind === m.kind && x.name === m.name);
    if (it) attached[it.key] = { ...it, mod: clampMod(m.mod) };
    else missing.push(m.name);
  }
  return { attached, reason: r.reason || "", call: r.call ?? null, missing };
}

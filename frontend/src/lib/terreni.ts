// I terreni di caccia sullo schermo (D707): il modulo, che cosa si manda, come si legge una specie. Funzioni pure, testate
// in tests/terreni.test.ts. Quanto spesso, a che livello e chi lo conosce lo decide il server.
import type { CorpoTerreno, TerrenoCaccia } from "../api/terreni";
import { durataBreve } from "./missioni.ts";

type Specie = TerrenoCaccia["specie"][number];
/** Con chi si presenta una specie (D710): un'altra del terreno, o altri della stessa. */
export interface BozzaBranco { k: number; specie_id: number | null; da: string; a: string }
export interface BozzaSpecie { k: number; specie_id: number | null; da: string; a: string; ogni_s: number | null | undefined; branco: BozzaBranco[] }
export interface BozzaTerreno { nome: string; descrizione: string; piano_id: number | null; x: string; y: string; specie: BozzaSpecie[] }

let prossima = 1;
export const brancoNuovo = (b?: Specie["branco"][number]): BozzaBranco =>
  ({ k: prossima++, specie_id: b?.specie_id ?? null, da: b ? String(b.da) : "1", a: b ? String(b.a) : "" });
export const specieNuova = (s?: Specie): BozzaSpecie =>
  ({ k: prossima++, specie_id: s?.specie_id ?? null, da: s ? String(s.livello_da) : "", a: s ? String(s.livello_a) : "", ogni_s: s?.ogni_s ?? 3600, branco: (s?.branco ?? []).map(brancoNuovo) });
export const bozzaTerreno = (t?: TerrenoCaccia | null): BozzaTerreno => ({
  nome: t?.nome ?? "", descrizione: t?.descrizione ?? "", piano_id: t?.posizione?.piano.id ?? null,
  x: t?.posizione ? String(t.posizione.x) : "", y: t?.posizione ? String(t.posizione.y) : "", specie: (t?.specie ?? []).map(specieNuova),
});

const numero = (s: string): number => (s.trim() ? Number(s.trim().replace(",", ".")) : NaN);

/** Il corpo da mandare, oppure che cosa manca (un testo). Il livello più alto vuoto è uguale al più basso. */
export function corpoTerreno(b: BozzaTerreno): CorpoTerreno | string {
  const nome = b.nome.trim();
  if (!nome) return "Dai un nome al terreno.";
  let posizione: CorpoTerreno["posizione"] = null;
  if (b.piano_id != null || b.x.trim() || b.y.trim()) {
    const x = numero(b.x), y = numero(b.y);
    if (b.piano_id == null || !Number.isFinite(x) || !Number.isFinite(y)) return "La posizione è un piano con x e y, oppure tutta vuota.";
    posizione = { piano_id: b.piano_id, x, y };
  }
  const specie: CorpoTerreno["specie"] = [];
  for (const [i, s] of b.specie.entries()) {
    const da = numero(s.da), a = s.a.trim() ? numero(s.a) : da;
    if (s.specie_id == null) return `Specie ${i + 1}: sceglila dal bestiario, o togli la riga.`;
    if (specie.some((y) => y.specie_id === s.specie_id)) return `Specie ${i + 1}: c'è già.`;
    if (!Number.isInteger(da) || !Number.isInteger(a) || da < 1 || a < da) return `Specie ${i + 1}: i livelli vanno dal più basso al più alto, da 1 in su.`;
    if (!s.ogni_s) return `Specie ${i + 1}: scrivi ogni quanto se ne trova una.`;
    const branco: CorpoTerreno["specie"][number]["branco"] = [];
    for (const x of s.branco) {
      const min = numero(x.da), max = x.a.trim() ? numero(x.a) : min;
      if (x.specie_id == null || !b.specie.some((y) => y.specie_id === x.specie_id)) return `Specie ${i + 1}: scegli con chi si presenta fra quelle del terreno.`;
      if (branco.some((y) => y.specie_id === x.specie_id)) return `Specie ${i + 1}: si presenta due volte con la stessa specie.`;
      if (!Number.isInteger(min) || !Number.isInteger(max) || min < 0 || max < Math.max(1, min) || max > 20) return `Specie ${i + 1}: quanti si presentano con lei va dal più basso al più alto, fino a 20.`;
      branco.push({ specie_id: x.specie_id, da: min, a: max });
    }
    specie.push({ specie_id: s.specie_id, livello_da: da, livello_a: a, ogni_s: s.ogni_s, branco });
  }
  return { nome, descrizione: b.descrizione.trim(), posizione, specie };
}

/** «liv. 5–7, una ogni 1 h, con 2–4 Goblin». */
export const testoSpecie = (s: Pick<Specie, "livello_da" | "livello_a" | "ogni_s" | "branco">): string =>
  `liv. ${s.livello_da}${s.livello_a > s.livello_da ? `–${s.livello_a}` : ""}, una ogni ${durataBreve(s.ogni_s)}${s.branco.length ? `, con ${s.branco.map((b) => `${b.da}${b.a > b.da ? `–${b.a}` : ""} ${b.nome}`).join(" e ")}` : ""}`;

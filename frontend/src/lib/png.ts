// Sezione PNG: funzioni pure per l'interfaccia (etichette, strati, immagini). Le regole stanno nel backend (app/png).
import type { BozzaPng, CatalogoPng, Immagine, Scheda, Strati, StratoScelta } from "../api/png";
import { regola, voc } from "./vocabolari.ts";

/** D528: gli atteggiamenti e i loro nomi li manda il server (`vocabolari.atteggiamenti`); qui solo il colore. */
export const atteggiamenti = (): string[] => voc().atteggiamenti.map((a) => a.v);
export const attLabel = (a: string): string => voc().atteggiamenti.find((x) => x.v === a)?.nome ?? a;
/** «−10/+10»: la scala dell'affinità (la regola `png_affinita_scala`). */
export const scalaAffinita = (): string => `−${regola("png_affinita_scala")}/+${regola("png_affinita_scala")}`;
export const ATT_TONE: Record<string, string> = {
  ostile: "bad", diffidente: "warn", indifferente: "muted", interessato: "violet", ben_disposto: "good",
};
export const SETTE = ["vuole", "teme", "difetto", "forestieri", "prezzo", "vita", "contraddizione"] as const;
export const SETTE_LABEL: Record<string, string> = {
  vuole: "Vuole", teme: "Teme", difetto: "Difetto", forestieri: "Forestieri", prezzo: "Prezzo", vita: "In questi giorni",
  contraddizione: "Contraddizione", perche_qui: "Perché è qui", voce: "Voce",
};
export const SETTE_HELP: Record<string, string> = {
  vuole: "Che cosa gli serve oggi, di concreto (Taratura §2).",
  teme: "Che cosa ha paura di perdere.",
  difetto: "Deve costare qualcosa al forestiero almeno una volta.",
  forestieri: "Che cosa pensa dei forestieri, per esperienza diretta.",
  prezzo: "Che cosa chiede in cambio, detto o non detto.",
  vita: "Che cosa gli sta succedendo in questi giorni.",
  contraddizione: "Non si pesca: si scrive guardando difetto e tratti, e li smentisce.",
  perche_qui: "La sua razza è rara nel luogo: la scheda deve dire perché è lì.",
};

/** «mercante_ambulante» → «mercante ambulante» */
export const parola = (s: string | null | undefined) => String(s ?? "").replace(/_/g, " ");
export const maiuscola = (s: string) => (s ? s[0].toUpperCase() + s.slice(1) : s);

/** Colore del chip dello strato che ha deciso un valore. */
export function tonoStrato(da: string): string {
  const s = da.toLowerCase();
  if (s.startsWith("ritocco") || s.includes("scritto a mano")) return "gold";
  if (s.startsWith("ruolo") || s.includes("variante")) return "violet";
  if (s.startsWith("età")) return "good";
  if (s.startsWith("razza")) return "warn";
  if (s.startsWith("regno") || s.startsWith("zona") || s.startsWith("insediamento")) return "muted";
  return "muted";
}
/** «ruolo fabbro (villaggio)» → «ruolo» per il chip compatto */
export const nomeStrato = (da: string) => (da.includes("variante") ? "variante" : da.split(" ")[0] || da);

/** PROPOSTA o FONTE nel commento del preset. */
export function tipoNota(nota: string): "proposta" | "fonte" | null {
  if (/PROPOSTA/.test(nota)) return "proposta";
  if (/FONTE/.test(nota)) return "fonte";
  return null;
}

export function bozzaNuova(s: Partial<Strati> = {}, seme = nuovoSeme()): BozzaPng {
  return { ruolo: "cittadino", eta: "adulto", razza: "umano", zona: "alba-chiara", regno: "", insediamento: "", ritocchi: [],
           ...s, seme, nome: "", livello: "", genere: "", campi: {} };
}

/** D515 (P-6): l'id dello strato scelto. L'id scritto, se è fra le scelte; altrimenti quello della chiave (una bozza di
 *  prima, una comparsa aperta come scheda, la Forgia): le chiavi restano il segno con cui il motore legge. */
export function idStrato(lista: StratoScelta[], id: number | null | undefined, chiave: string | undefined): number | null {
  if (id != null && lista.some((x) => x.id === id)) return id;
  return lista.find((x) => x.chiave === chiave)?.id ?? null;
}

type CampoStrato = "ruolo" | "eta" | "razza" | "regno" | "insediamento" | "zona";
const LISTA: Record<CampoStrato, keyof Omit<CatalogoPng, "modello_numeri">> = {
  ruolo: "ruoli", eta: "eta", razza: "razze", regno: "regni", insediamento: "insediamenti", zona: "zone",
};

/** Lo strato `campo` scelto per id: scrive l'id e la chiave accanto (la legge chi conosce solo le chiavi, la Forgia).
 *  La zona porta regno e tipo di luogo: sceglierla li toglie; scegliere regno o tipo toglie la zona. Vuoto = nessuno. */
export function conStrato(s: Strati, cat: CatalogoPng, campo: CampoStrato, id: number | null): Strati {
  const x = id == null ? undefined : (cat[LISTA[campo]] as StratoScelta[]).find((o) => o.id === id);
  const out: Strati = { ...s, [campo]: x?.chiave ?? "", [`${campo}_id`]: x?.id ?? null };
  if (campo === "zona" && x) Object.assign(out, { regno: "", regno_id: null, insediamento: "", insediamento_id: null });
  if (campo === "zona" && !x) {
    // nessuna zona: regno e tipo di luogo tornano scelte, con quelli che c'erano (o i primi)
    const r = idStrato(cat.regni, s.regno_id, s.regno || "valeria") ?? cat.regni[0]?.id ?? null;
    const t = idStrato(cat.insediamenti, s.insediamento_id, s.insediamento || "villaggio") ?? cat.insediamenti[0]?.id ?? null;
    return conStrato(conStrato(out, cat, "regno", r), cat, "insediamento", t);
  }
  if ((campo === "regno" || campo === "insediamento") && x) Object.assign(out, { zona: "", zona_id: null });
  return out;
}

export function nuovoSeme(rnd: () => number = Math.random): number {
  return 1 + Math.floor(rnd() * 2_000_000_000);
}

/** Lato lungo massimo e qualità con cui il browser riduce un ritratto prima di salvarlo (≤ 300 kB sul server). */
export const RITRATTO_LATO = 512;
export const RITRATTO_QUALITA = 0.82;
export const RITRATTO_MAX = 6;

/** Misure ridotte mantenendo le proporzioni: il lato lungo diventa al più `lato`. */
export function misureRidotte(w: number, h: number, lato = RITRATTO_LATO): { w: number; h: number } {
  if (w <= 0 || h <= 0) return { w: 0, h: 0 };
  const k = Math.min(1, lato / Math.max(w, h));
  return { w: Math.max(1, Math.round(w * k)), h: Math.max(1, Math.round(h * k)) };
}

/** Immagini dopo un'aggiunta: al più RITRATTO_MAX, sempre una principale. */
export function aggiungiImmagine(imm: Immagine[], nuova: Immagine): Immagine[] {
  const out = [...imm, { ...nuova, principale: !imm.some((i) => i.principale) }].slice(-RITRATTO_MAX);
  return out.some((i) => i.principale) ? out : out.map((i, k) => ({ ...i, principale: k === 0 }));
}
export function principale(imm: Immagine[], id: string): Immagine[] {
  return imm.map((i) => ({ ...i, principale: i.id === id }));
}
export function togliImmagine(imm: Immagine[], id: string): Immagine[] {
  const out = imm.filter((i) => i.id !== id);
  return out.length && !out.some((i) => i.principale) ? out.map((i, k) => ({ ...i, principale: k === 0 })) : out;
}
export const ritrattoPrincipale = (s: Partial<Pick<Scheda, "ritratto">> | null | undefined) =>
  s?.ritratto?.immagini?.find((i) => i.principale) ?? s?.ritratto?.immagini?.[0] ?? null;

/** Iniziali per l'avatar provvisorio: «Mira Vacchetti» → «MV», «[nome da scegliere]» → «?» */
export function iniziali(nome: string): string {
  if (!nome || nome.startsWith("[")) return "?";
  const p = nome.trim().split(/\s+/).filter((x) => /^\p{L}/u.test(x));
  return ((p[0]?.[0] ?? "") + (p.length > 1 ? p[p.length - 1][0] : "")).toUpperCase() || "?";
}

/** Affinità in parole (Status Sociale §3): il numero resta quello che conta. */
export function affinitaLabel(v: number): string {
  if (v <= -10) return "odio mortale";
  if (v <= -8) return "ostilità";
  if (v <= -5) return "diffidenza";
  if (v <= -2) return "sospetto";
  if (v === -1) return "indifferenza";
  if (v === 0) return "neutralità";
  if (v === 1) return "simpatia";
  if (v <= 4) return "apprezzamento";
  if (v <= 7) return "rispetto";
  if (v <= 9) return "devozione";
  return "adorazione";
}

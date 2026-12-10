// L'editor dei preset dei PNG (D515, P-6): funzioni pure fra un preset del catalogo e il modulo che lo scrive. Il modulo
// dà un campo a ciò che ha una forma nota (fasce, scale, profilo, ricchezza, atteggiamento, testi, mestiere scritto,
// stile dei nomi, gruppi); ogni altro valore di `dati` resta com'è in «Altro» (JSON), così niente si perde. Le regole le
// controlla il server con il motore dei PNG. Testate in tests/preset.test.ts.
import type { Modo, PresetCorpo, PresetDef, RigaPezzo, Telaio } from "../api/preset";
import { voc } from "./vocabolari.ts";

/** I gradi da I a X, dal server (D524). */
export const gradi = (): string[] => voc().romani.slice(1);
export const MODI: { valore: Modo; segno: string; titolo: string }[] = [
  { valore: "aggiungi", segno: "+", titolo: "aggiunge la voce all'elenco che arriva dagli altri preset" },
  { valore: "solo", segno: "=", titolo: "l'elenco è solo questo: sostituisce ciò che arriva dagli altri preset" },
  { valore: "togli", segno: "−", titolo: "toglie la voce dall'elenco che arriva dagli altri preset" },
];

/** Una fascia [minimo, massimo] scritta nel modulo. */
export interface Fascia { da: string; a: string }
export interface RigaSpunto { voce_id: number | null; nome: string; elenco: string; modo: Modo }
export interface RigaAltroPezzo {
  voce_id: number | null; nome: string; tipo: string; elenco: string | null; modo: Modo; gruppo: string;
  peso: string; probabilita: string; grado_min: string; grado_max: string; quantita_min: string; quantita_max: string;
}
export interface Nomi { modo: "nessuno" | "testo" | "scritto"; testo: string; stile: string; m: string; f: string; cognomi: string; usati: string }

export interface ModuloPreset {
  nome: string; descrizione: string; aspetto_id: string; eredita_id: string; base: boolean;
  fasce: Record<FasciaCampo, Fascia>;
  /** «v:robusta» = un valore della scala; «s:-1» = un gradino in giù; "" = non lo dice */
  scale: Record<string, string>;
  profilo: Record<string, string>;
  ricchezza: string[]; ricchezzaLista: boolean;
  conta: string;
  atteggiamento: Record<string, string>;
  testi: Record<string, string>;
  mestiere: { nome: string; da: string; a: string } | null;
  nomi: Nomi;
  gruppi: { nome: string; righe: string }[];
  altro: string;
  fonti: { percorso: string; testo: string }[];
  spunti: RigaSpunto[];
  pezzi: RigaAltroPezzo[];
  /** «v:12» una voce, «r:3» un'organizzazione, «p:5» un possedimento */
  ambiti: string[];
}

export const FASCE = ["livello", "anni", "livello_da_anni", "livello_tetto"] as const;
export type FasciaCampo = (typeof FASCE)[number];
export const NOMI_FASCE: Record<FasciaCampo, string> = {
  livello: "Fascia di livello", anni: "Anni", livello_da_anni: "Livello dagli anni (× anni)", livello_tetto: "Tetto della gente comune",
};
const SCALE_SEMPLICI = ["corporatura", "addestramento"];
const TESTI = ["descrizione", "giornata", "voce", "compito", "note"];

const isNum = (x: unknown): x is number => typeof x === "number" && Number.isFinite(x);
const isFascia = (v: unknown) => Array.isArray(v) && v.length === 2 && v.every(isNum) && (v[0] as number) <= (v[1] as number);
const isSposta = (v: unknown) => !!v && typeof v === "object" && !Array.isArray(v) && Object.keys(v).length === 1
  && Number.isInteger((v as { sposta?: unknown }).sposta) && Math.abs((v as { sposta: number }).sposta) <= 3 && (v as { sposta: number }).sposta !== 0;
const scala = (v: unknown, ammessi: string[]) => (typeof v === "string" && ammessi.includes(v) ? `v:${v}` : isSposta(v) ? `s:${(v as { sposta: number }).sposta}` : null);
const daScala = (s: string): unknown => (s.startsWith("s:") ? { sposta: Number(s.slice(2)) } : s.slice(2));
const righe = (v: unknown) => (Array.isArray(v) ? v.map(String).join("\n") : "");
const elenco = (t: string) => t.split("\n").map((x) => x.trim()).filter(Boolean);
const num = (t: string): number | null => (t.trim() === "" || !Number.isFinite(Number(t)) ? null : Number(t));

/** Il modulo di un preset (o di uno nuovo). Ciò che non ha un campo resta in `altro`. */
export function moduloDa(p: PresetDef | null, telaio: Telaio): ModuloPreset {
  const d: Record<string, unknown> = { ...(p?.dati ?? {}) };
  const prendi = (k: string, ok: (v: unknown) => boolean) => { if (k in d && ok(d[k])) { const v = d[k]; delete d[k]; return v; } return undefined; };
  const fasce = Object.fromEntries(FASCE.map((k) => {
    const v = prendi(k, isFascia) as number[] | undefined;
    return [k, { da: v ? String(v[0]) : "", a: v ? String(v[1]) : "" }];
  })) as Record<FasciaCampo, Fascia>;
  const scale: Record<string, string> = {};
  for (const k of SCALE_SEMPLICI) {
    const v = prendi(k, (x) => scala(x, telaio.scale[k] ?? []) != null);
    scale[k] = v === undefined ? "" : scala(v, telaio.scale[k] ?? []) ?? "";
  }
  const profilo: Record<string, string> = Object.fromEntries(telaio.statistiche.map((s) => [s, ""]));
  const pr = prendi("profilo", (v) => !!v && typeof v === "object" && !Array.isArray(v)
    && Object.entries(v as object).every(([s, x]) => telaio.statistiche.includes(s) && scala(x, telaio.scale.profilo ?? []) != null)) as Record<string, unknown> | undefined;
  for (const [s, x] of Object.entries(pr ?? {})) profilo[s] = scala(x, telaio.scale.profilo ?? []) ?? "";
  const ric = telaio.scale.ricchezza ?? [];
  const r = prendi("ricchezza", (v) => (typeof v === "string" && ric.includes(v)) || (Array.isArray(v) && v.length > 0 && v.every((x) => ric.includes(String(x)))));
  const conta = prendi("conta", (v) => typeof v === "string" && telaio.conta.includes(v)) as string | undefined;
  const at = prendi("atteggiamento", (v) => !!v && typeof v === "object" && !Array.isArray(v)
    && Object.entries(v as object).every(([a, x]) => telaio.atteggiamenti.includes(a) && isNum(x))) as Record<string, number> | undefined;
  const testi = Object.fromEntries(TESTI.map((k) => [k, String(prendi(k, (v) => typeof v === "string") ?? "")]));
  const me = prendi("mestiere", (v) => !!v && typeof v === "object" && !Array.isArray(v) && typeof (v as { nome?: unknown }).nome === "string"
    && Object.keys(v as object).every((k) => k === "nome" || k === "grado")
    && ((v as { grado?: unknown }).grado === undefined || (Array.isArray((v as { grado: unknown[] }).grado) && (v as { grado: unknown[] }).grado.length === 2
      && (v as { grado: unknown[] }).grado.every((g) => gradi().includes(String(g)))))) as { nome: string; grado?: string[] } | undefined;
  const nv = prendi("nomi", (v) => v === null || typeof v === "string" || (!!v && typeof v === "object" && !Array.isArray(v)
    && Object.entries(v as object).every(([k, x]) => (k === "stile" ? typeof x === "string" : ["m", "f", "cognomi", "usati"].includes(k) && Array.isArray(x)))));
  const nomi: Nomi = { modo: "nessuno", testo: "", stile: "", m: "", f: "", cognomi: "", usati: "" };
  if (typeof nv === "string") Object.assign(nomi, { modo: "testo", testo: nv });
  else if (nv && typeof nv === "object") {
    const o = nv as Record<string, unknown>;
    Object.assign(nomi, { modo: "scritto", stile: String(o.stile ?? ""), m: righe(o.m), f: righe(o.f), cognomi: righe(o.cognomi), usati: righe(o.usati) });
  } else if (nv === null) d.nomi = null; // «i documenti tacciono»: resta com'è
  const gr = prendi("gruppi", (v) => !!v && typeof v === "object" && !Array.isArray(v)
    && Object.values(v as object).every((x) => x === null || Number.isInteger(x))) as Record<string, number | null> | undefined;
  const pezzi = p?.pezzi ?? [];
  return {
    nome: p?.nome ?? "", descrizione: p?.descrizione ?? "", aspetto_id: p?.aspetto_id != null ? String(p.aspetto_id) : "",
    eredita_id: p?.eredita_id != null ? String(p.eredita_id) : "", base: !!p?.base,
    fasce, scale, profilo, ricchezza: r === undefined ? [] : Array.isArray(r) ? r.map(String) : [String(r)], ricchezzaLista: Array.isArray(r),
    conta: conta ?? "",
    atteggiamento: Object.fromEntries(telaio.atteggiamenti.map((a) => [a, at && a in at ? String(at[a]) : ""])),
    testi, mestiere: me ? { nome: me.nome, da: me.grado?.[0] ?? "", a: me.grado?.[1] ?? "" } : null,
    nomi, gruppi: Object.entries(gr ?? {}).map(([nome, n]) => ({ nome, righe: n == null ? "" : String(n) })),
    altro: Object.keys(d).length ? JSON.stringify(d, null, 1) : "",
    fonti: Object.entries(p?.fonti ?? {}).map(([percorso, testo]) => ({ percorso, testo })),
    spunti: pezzi.filter((x) => x.tipo === "spunto" && !x.gruppo && x.elenco)
      .map((x) => ({ voce_id: x.voce_id, nome: x.nome ?? "", elenco: x.elenco!, modo: x.modo })),
    pezzi: pezzi.filter((x) => !(x.tipo === "spunto" && !x.gruppo && x.elenco)).map((x) => ({
      voce_id: x.voce_id, nome: x.nome ?? "", tipo: x.tipo ?? "", elenco: x.elenco, modo: x.modo, gruppo: x.gruppo ?? "",
      peso: x.peso == null ? "" : String(x.peso), probabilita: x.probabilita == null ? "" : String(x.probabilita),
      grado_min: x.grado_min == null ? "" : String(x.grado_min), grado_max: x.grado_max == null ? "" : String(x.grado_max),
      quantita_min: x.quantita_min == null ? "" : String(x.quantita_min), quantita_max: x.quantita_max == null ? "" : String(x.quantita_max),
    })),
    ambiti: (p?.ambiti ?? []).map((a) => (a.voce_id != null ? `v:${a.voce_id}` : a.regno_id != null ? `r:${a.regno_id}` : `p:${a.possedimento_id}`)),
  };
}

/** `altro` letto come oggetto, o il perché no. */
export function leggiAltro(t: string): Record<string, unknown> | string {
  if (!t.trim()) return {};
  try {
    const v = JSON.parse(t) as unknown;
    return v && typeof v === "object" && !Array.isArray(v) ? (v as Record<string, unknown>) : "«Altro» va scritto come un oggetto JSON {campo: valore}.";
  } catch {
    return "«Altro» non è JSON valido: controlla virgole, virgolette e parentesi.";
  }
}

/** I campi di `dati` dal modulo. */
export function datiDa(m: ModuloPreset): Record<string, unknown> {
  const altro = leggiAltro(m.altro);
  const d: Record<string, unknown> = typeof altro === "string" ? {} : { ...altro };
  for (const k of FASCE) {
    const a = num(m.fasce[k].da), b = num(m.fasce[k].a);
    if (a != null && b != null) d[k] = [a, b];
  }
  for (const [k, v] of Object.entries(m.scale)) if (v) d[k] = daScala(v);
  const pr = Object.fromEntries(Object.entries(m.profilo).filter(([, v]) => v).map(([s, v]) => [s, daScala(v)]));
  if (Object.keys(pr).length) d.profilo = pr;
  if (m.ricchezza.length) d.ricchezza = m.ricchezza.length === 1 && !m.ricchezzaLista ? m.ricchezza[0] : [...m.ricchezza];
  if (m.conta) d.conta = m.conta;
  const at = Object.fromEntries(Object.entries(m.atteggiamento).filter(([, v]) => num(v) != null).map(([a, v]) => [a, num(v)]));
  if (Object.keys(at).length) d.atteggiamento = at;
  for (const [k, v] of Object.entries(m.testi)) if (v.trim()) d[k] = v.trim();
  if (m.mestiere && m.mestiere.nome.trim()) {
    d.mestiere = { nome: m.mestiere.nome.trim(), ...(m.mestiere.da && m.mestiere.a ? { grado: [m.mestiere.da, m.mestiere.a] } : {}) };
  }
  if (m.nomi.modo === "testo" && m.nomi.testo.trim()) d.nomi = m.nomi.testo.trim();
  if (m.nomi.modo === "scritto") {
    const n: Record<string, unknown> = {};
    if (m.nomi.stile.trim()) n.stile = m.nomi.stile.trim();
    for (const k of ["m", "f", "cognomi", "usati"] as const) if (elenco(m.nomi[k]).length) n[k] = elenco(m.nomi[k]);
    d.nomi = n;
  }
  const gruppi = m.gruppi.filter((g) => g.nome.trim());
  if (gruppi.length) d.gruppi = Object.fromEntries(gruppi.map((g) => [g.nome.trim(), num(g.righe)]));
  return d;
}

/** La riga di un pezzo per il server. */
function rigaDa(x: RigaAltroPezzo | RigaSpunto, gruppo: string | null = null): RigaPezzo {
  const base = { ...(x.voce_id != null ? { voce_id: x.voce_id } : { nome: x.nome.trim() }), elenco: x.elenco || null, modo: x.modo };
  if (!("tipo" in x)) return { ...base, gruppo, peso: null, probabilita: null, grado_min: null, grado_max: null, quantita_min: null, quantita_max: null };
  return { ...base, gruppo: x.gruppo.trim() || null, peso: num(x.peso), probabilita: num(x.probabilita), grado_min: num(x.grado_min),
           grado_max: num(x.grado_max), quantita_min: num(x.quantita_min), quantita_max: num(x.quantita_max) };
}

/** Il corpo della richiesta: tutto il preset (pezzi e ambiti interi). */
export function corpoDa(m: ModuloPreset): PresetCorpo & { nome: string } {
  return {
    nome: m.nome.trim(), descrizione: m.descrizione.trim() || null,
    aspetto_id: m.aspetto_id ? Number(m.aspetto_id) : null, eredita_id: m.eredita_id ? Number(m.eredita_id) : null, base: m.base,
    dati: datiDa(m),
    fonti: Object.fromEntries(m.fonti.filter((f) => f.percorso.trim() && f.testo.trim()).map((f) => [f.percorso.trim(), f.testo.trim()])),
    pezzi: [...m.spunti.map((x) => rigaDa(x)), ...m.pezzi.map((x) => rigaDa(x))],
    ambiti: m.ambiti.filter(Boolean).map((a) => {
      const id = Number(a.slice(2));
      return a.startsWith("r:") ? { regno_id: id } : a.startsWith("p:") ? { possedimento_id: id } : { voce_id: id };
    }),
  };
}

/** Il primo problema del modulo, o "" (il resto lo dice il server). */
export function erroreModulo(m: ModuloPreset): string {
  if (!m.nome.trim()) return "Dai un nome al preset.";
  const altro = leggiAltro(m.altro);
  if (typeof altro === "string") return altro;
  for (const k of FASCE) {
    const { da, a } = m.fasce[k];
    if ((da.trim() === "") !== (a.trim() === "")) return `${NOMI_FASCE[k]}: scrivi minimo e massimo, o nessuno dei due.`;
    if (da.trim() && (num(da) == null || num(a) == null || num(da)! > num(a)!)) return `${NOMI_FASCE[k]}: il minimo non supera il massimo.`;
  }
  for (const [a, v] of Object.entries(m.atteggiamento)) if (v.trim() && num(v) == null) return `Atteggiamento «${a}»: un numero.`;
  if (m.mestiere && !!m.mestiere.da !== !!m.mestiere.a) return "Mestiere: scegli il grado minimo e il massimo, o nessuno dei due.";
  if (m.mestiere && m.mestiere.da && gradi().indexOf(m.mestiere.da) > gradi().indexOf(m.mestiere.a)) return "Mestiere: il grado minimo supera il massimo.";
  for (const g of m.gruppi) if (g.righe.trim() && (!Number.isInteger(Number(g.righe)) || Number(g.righe) < 0)) return `Gruppo «${g.nome}»: le righe da pescare sono un intero.`;
  for (const [i, x] of m.pezzi.entries()) {
    if (x.voce_id == null && !x.nome.trim()) return `Pezzo ${i + 1}: scegli la voce.`;
    const gm = num(x.grado_min), gx = num(x.grado_max);
    if (gm != null && gx != null && gm > gx) return `Pezzo ${i + 1} (${x.nome}): il grado minimo supera il massimo.`;
    const qm = num(x.quantita_min), qx = num(x.quantita_max);
    if (qm != null && qx != null && qm > qx) return `Pezzo ${i + 1} (${x.nome}): la quantità minima supera la massima.`;
    const p = num(x.probabilita);
    if (x.probabilita.trim() && (p == null || p < 0 || p > 100)) return `Pezzo ${i + 1} (${x.nome}): la probabilità va da 0 a 100.`;
    if (x.tipo === "spunto" && !x.gruppo.trim() && !x.elenco) return `Pezzo ${i + 1} (${x.nome}): uno spunto va in un elenco o in un gruppo.`;
  }
  return "";
}

/** FONTE o PROPOSTA scritta per un percorso, o per quello che lo contiene («livello.0» → «livello»). */
export function fonteDi(fonti: { percorso: string; testo: string }[], percorso: string): string {
  const per = new Map(fonti.map((f) => [f.percorso, f.testo]));
  const p = percorso.split(".");
  while (p.length) {
    const t = per.get(p.join("."));
    if (t) return t;
    p.pop();
  }
  return "";
}

/** «fonte» (verde), «proposta» (attenzione) o null, per il segno accanto al campo. */
export const tipoFonte = (t: string): "fonte" | "proposta" | null => (/PROPOSTA/.test(t) ? "proposta" : /FONTE/.test(t) ? "fonte" : null);

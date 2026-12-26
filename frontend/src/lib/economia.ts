// La logica pura della sezione Economia (D605, D609, D615, D616, D619–D623): comporre il corpo di uno scambio, leggere
// le righe del prezzo e il registro. Nessuna regola qui: i prezzi, i nomi dei passi e delle cause, e che cosa si può
// annullare arrivano dal server.
import type { MerceVoce, MovimentoRegistro, Ricchezza, ScambioContrario, ScambioRegistro } from "../api/economia.ts";
import type { AnteprimaScambio, OffertaCorpo, Parte, RigaPrezzo } from "../api/offerte.ts";
import { conQualita } from "./alPosto.ts";

/** Una riga di «Dai» o di «Ricevi»: un oggetto per id, quante copie, e quante ce ne sono (vuoto = dal catalogo o non si sa). */
export interface RigaScambio { oggetto_id: number; nome: string; quantita: number; max?: number; dal_catalogo?: boolean }
export interface Scelta { id: number; nome: string; max?: number; dal_catalogo?: boolean; moneta?: boolean }

export const chiaveParte = (p: { tipo: string; id: number }): string => `${p.tipo}:${p.id}`;
export function parteDaChiave(k: string): Parte | null {
  const [t, i] = k.split(":");
  return (t === "pg" || t === "npc") && Number(i) ? { tipo: t, id: Number(i) } : null;
}

/** Un importo nella moneta di conto: «52,25». Vuoto = non definito (D6), mai zero. */
export function importo(x: number | null | undefined): string {
  if (x == null) return "—";
  return (Math.round(x * 100) / 100).toLocaleString("it-IT", { minimumFractionDigits: Number.isInteger(Math.round(x * 100) / 100) ? 0 : 2, maximumFractionDigits: 2 });
}

/** Chi decide per una parte (D616, D620): il Master per tutti; il giocatore per i suoi PG. */
export function decidePer(utente: { id: number; role: string } | null | undefined, p: { tipo: string; id: number } | null | undefined,
  pg: { id: number; owner_id?: number | null }[]): boolean {
  if (!utente || !p) return false;
  if (utente.role === "master") return true;
  return p.tipo === "pg" && pg.some((c) => c.id === p.id && c.owner_id === utente.id);
}

/** Le scelte di un lato: ciò che la parte ha (con il massimo) e, se chi compone lo può scrivere, il catalogo. */
export function scelteLato(merce: MerceVoce[] | null, catalogo: Scelta[], dalCatalogo: boolean, gia: RigaScambio[]): Scelta[] {
  const presi = new Set(gia.map((r) => r.oggetto_id));
  const sue: Scelta[] = (merce ?? []).map((v) => ({ id: v.oggetto_id, nome: conQualita(v), max: v.quantita, moneta: v.moneta }));
  const ha = new Set(sue.map((s) => s.id));
  const altre = dalCatalogo ? catalogo.filter((c) => !ha.has(c.id)).map((c) => ({ ...c, dal_catalogo: true })) : [];
  return [...sue, ...altre].filter((s) => !presi.has(s.id));
}

export function aggiungiRiga(righe: RigaScambio[], s: Scelta): RigaScambio[] {
  if (righe.some((r) => r.oggetto_id === s.id)) return righe;
  return [...righe, { oggetto_id: s.id, nome: s.nome, quantita: 1, max: s.max, dal_catalogo: !!s.dal_catalogo }];
}

/** La quantità scritta, fra 1 e ciò che c'è. */
export function quantitaValida(testo: string, max?: number): number {
  const n = Math.trunc(Number(testo) || 1);
  return Math.max(1, Math.min(max ?? 99999, n));
}

export interface OpzioniScambio { luogo_id?: number | null; ritocco?: { valore: string; motivo: string }; prezzo_visto?: number | null; resto_mancante_accettato?: boolean }

/** Il ritocco del Master, se è scritto per intero: una percentuale diversa da zero e il suo motivo (D605). */
export function ritoccoValido(r: { valore: string; motivo: string } | undefined): { tipo: "aumenta"; valore: number; motivo: string } | null {
  if (!r) return null;
  const v = Number(String(r.valore).replace(",", "."));
  const m = r.motivo.trim();
  return Number.isFinite(v) && v !== 0 && m ? { tipo: "aumenta", valore: v, motivo: m } : null;
}

/** Il corpo di un'offerta al prezzo (D619): le monete non le scrive nessuno, salvo quelle con cui chi agisce sceglie di pagare. */
export function corpoScambio(da: Parte, a: Parte, dai: RigaScambio[], ricevi: RigaScambio[], o: OpzioniScambio = {}): OffertaCorpo {
  const rit = ritoccoValido(o.ritocco);
  return {
    da: { tipo: da.tipo, id: da.id }, a: { tipo: a.tipo, id: a.id }, al_prezzo: true,
    voci: [
      ...dai.map((r) => ({ lato: "dai" as const, oggetto_id: r.oggetto_id, quantita: r.quantita, dal_catalogo: !!r.dal_catalogo })),
      ...ricevi.map((r) => ({ lato: "chiedi" as const, oggetto_id: r.oggetto_id, quantita: r.quantita, dal_catalogo: !!r.dal_catalogo })),
    ],
    ...(o.luogo_id != null ? { luogo_id: o.luogo_id } : {}),
    ...(rit ? { ritocco: rit } : {}),
    ...(o.prezzo_visto != null ? { prezzo_visto: o.prezzo_visto } : {}),
    ...(o.resto_mancante_accettato ? { resto_mancante_accettato: true } : {}),
  };
}

/** Le righe del prezzo, raccolte per passo nell'ordine in cui arrivano (D605: valore, mercato, scarto, pagamento). */
export function gruppiRighe(righe: RigaPrezzo[]): { passo: string; nome: string; righe: RigaPrezzo[] }[] {
  const out: { passo: string; nome: string; righe: RigaPrezzo[] }[] = [];
  for (const r of righe) {
    const ultimo = out[out.length - 1];
    if (ultimo && ultimo.passo === r.passo) ultimo.righe.push(r);
    else out.push({ passo: r.passo, nome: r.passo_nome, righe: [r] });
  }
  return out;
}

/** La frase che riassume l'anteprima: chi paga quanto a chi; vuota se non c'è un prezzo. */
export function esitoAnteprima(an: AnteprimaScambio): string {
  if (an.prezzo == null) return "";
  if (!an.paga || !an.incassa) return "Alla pari: nessuno paga.";
  return `${an.paga.nome} paga ${importo(an.pagamento?.dovuto ?? Math.abs(an.prezzo))} a ${an.incassa.nome}`;
}

/** D615, D616: il resto che manca e chi lo deve confermare. `decide` = chi guarda decide per chi paga. */
export function avvisoResto(an: AnteprimaScambio, decide: boolean): { testo: string; puoConfermare: boolean } | null {
  const p = an.pagamento;
  if (!p || !p.serve_conferma || !an.paga || !an.incassa) return null;
  const base = `${an.incassa.nome} non ha le monete per tutto il resto: ${importo(p.resto_mancante)} resterebbero a ${an.incassa.nome}.`;
  return { testo: decide ? base : `${base} Lo conferma chi decide per ${an.paga.nome}.`, puoConfermare: decide };
}

const monete = (mm: { nome: string; quantita: number }[]): string => mm.map((m) => `${m.quantita} × ${m.nome}`).join(", ");
export const testoMonete = monete;

/** Chi è una parte di un movimento: vuoto = il mondo (D605). */
export const nomeParte = (p: { nome: string } | null | undefined): string => p?.nome ?? "il mondo";

export function testoMovimento(m: MovimentoRegistro): string {
  return `${m.quantita} × ${m.nome}: ${nomeParte(m.da)} → ${nomeParte(m.a)}`;
}

/** Che cos'è una riga del registro rispetto all'annullamento (D623). */
/** Che cos'è stato uno scambio, in una riga: la causa scritta dal server; per il pagamento di una scadenza (D627),
 *  anche di quale scadenza, che è il testo della sua riga del prezzo. */
export function causaScambio(s: Pick<ScambioRegistro, "causa_nome" | "innesco_id" | "righe">): string {
  if (s.innesco_id == null) return s.causa_nome;
  const testo = s.righe[0]?.testo;
  return testo ? `Pagamento a scadenza: ${testo}` : "Pagamento a scadenza";
}

export function statoScambio(s: Pick<ScambioRegistro, "annulla_scambio_id" | "annullato_da">): "annullato" | "annullamento" | null {
  if (s.annulla_scambio_id != null) return "annullamento";
  return s.annullato_da != null ? "annullato" : null;
}

export function titoloScambio(s: ScambioRegistro): string {
  const parti = `${nomeParte(s.agisce)} ⇄ ${nomeParte(s.controparte)}`;
  return s.luogo ? `${parti} · a ${s.luogo.nome}` : parti;
}

/** Il valore di ciò che si è mosso, dicendo quante copie non ne avevano uno (D6). */
export function testoValore(valore: number | null, senza: number): string {
  const v = valore == null ? "senza valore" : `vale ${importo(valore)}`;
  return senza > 0 && valore != null ? `${v} (${senza} ${senza === 1 ? "copia non ha" : "copie non hanno"} un valore)` : v;
}

/** Lo scambio contrario (D609) come righe da mettere nel compositore. */
export function daContrario(c: ScambioContrario): { da: string; a: string; dai: RigaScambio[]; ricevi: RigaScambio[]; luogo_id: number | null } {
  const riga = (v: ScambioContrario["voci"][number]): RigaScambio => ({ oggetto_id: v.oggetto_id, nome: v.nome, quantita: v.quantita });
  return { da: chiaveParte(c.da), a: chiaveParte(c.a), luogo_id: c.luogo_id,
    dai: c.voci.filter((v) => v.lato === "dai").map(riga), ricevi: c.voci.filter((v) => v.lato === "chiedi").map(riga) };
}

/** La ricchezza da leggere nella borsa (D610): il totale, le monete, e quante copie non contano perché senza valore. */
export function testoRicchezza(r: Ricchezza): { testo: string; dettaglio: string } {
  const moneta = r.moneta?.nome ?? "";
  const tot = r.totale == null ? "non definita" : `${importo(r.totale)}${moneta ? ` in ${moneta}` : ""}`;
  const parti: string[] = [];
  if (r.valute != null) parti.push(`in monete ${importo(r.valute)}`);
  if (r.senza_valore > 0) parti.push(`${r.senza_valore} ${r.senza_valore === 1 ? "copia non ha" : "copie non hanno"} un valore e non ${r.senza_valore === 1 ? "conta" : "contano"}`);
  return { testo: `Ricchezza: ${tot}`, dettaglio: parti.join(" · ") };
}

// ── Il mercato che si muove (D607): la vista Mondo del Master ────────────────────────────────────────────────────────
const cifre = (x: number, max = 2): string => x.toLocaleString("it-IT", { maximumFractionDigits: max });

/** Di quanto il prezzo è spostato, col segno: «+12,5%», «−3%», «0%». */
export function testoSpostamento(percento: number): string {
  const x = Math.round(percento * 100) / 100;
  if (x === 0) return "0%";
  return `${x > 0 ? "+" : "−"}${cifre(Math.abs(x))}%`;
}

/** La pressione in parole: il valore di ciò che si è comprato o venduto e il mercato non ha ancora riassorbito (D637). */
export function testoPressione(valore: number): string {
  const x = Math.round(valore * 100) / 100;
  if (x === 0) return "in pari";
  return `${cifre(Math.abs(x))} ${x > 0 ? "in acquisti" : "in vendite"}`;
}

/** Il mercato più grande che un luogo segue (D608): chi, quanto dista e di quanto i prezzi possono scostarsene. */
export function testoSegue(s: { luogo: { nome: string }; ore: number; ritorno: number; sopra: number; sotto: number }): string {
  const ore = s.ore === s.ritorno ? `${cifre(s.ore)} ore` : `${cifre(s.ore)} ore, ${cifre(s.ritorno)} al ritorno`;
  const quanto = s.sopra === s.sotto ? `±${cifre(s.sopra)}%` : `fra −${cifre(s.sotto)}% e +${cifre(s.sopra)}%`;
  return `segue ${s.luogo.nome} (${ore}): ${quanto}`;
}

/** Un numero del mercato (un valore, una regola): fino a due decimali, tre per i numeri sotto l'unità. */
export const testoNumero = (x: number): string => cifre(x, Math.abs(x) < 1 ? 3 : 2);

/** Un numero scritto a mano, con la virgola o col punto; vuoto o non valido = null. */
export function numeroScritto(testo: string): number | null {
  const t = testo.trim().replace(",", ".");
  if (!t) return null;
  const n = Number(t);
  return Number.isFinite(n) ? n : null;
}

/** Il peso di una misura o il giro di una categoria come li scrive il Master: vuoto = toglilo; altrimenti più di zero. */
export function valoreDiMercato(testo: string): { ok: true; valore: number | null } | { ok: false } {
  if (!testo.trim()) return { ok: true, valore: null };
  const n = numeroScritto(testo);
  return n != null && n > 0 ? { ok: true, valore: n } : { ok: false };
}

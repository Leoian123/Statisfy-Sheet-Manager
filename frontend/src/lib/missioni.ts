// Le missioni sullo schermo (D244–D275): solo come si dicono le cose al tavolo. Le regole (pronto, scaduto, chi
// incassa, cosa si consegna, chi conosce che cosa) le decide il server; qui si leggono i suoi campi.
import { secondiGiorno, secondiUnita } from "./vocabolari.ts";
import type {
  Avviso, CambioReputazione, ElencoMissioni, EntitaM, Finale, MembroMissione, Missione, Obiettivo, OffertaMissione, Partecipazione, Ricompensa,
  RicompensaIn,
} from "../api/missioni";
import { testoData } from "./calendario.ts";

/** Il giorno dell'orologio della campagna, contato dall'apertura dell'MMO (D269: oggi si è al giorno 100 circa). */
export const giornoDi = (secondi: number): number => Math.floor(Math.max(0, secondi) / secondiGiorno());

/** L'ora del giorno, «08:05». */
export function oraDi(secondi: number): string {
  const s = ((Math.floor(secondi) % secondiGiorno()) + secondiGiorno()) % secondiGiorno();
  const h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60);
  return `${String(h).padStart(2, "0")}:${String(m).padStart(2, "0")}`;
}

/** Un'ora dell'orologio della campagna scritta con il calendario principale (D380, lib/calendario.ts): «11 Quarto
 *  mese 1844 · 08:05»; senza calendari come prima, «Giorno 100 · 08:05». */
export const testoOrologio = (secondi: number): string => testoData(secondi);

/** I secondi dell'orologio da un giorno e un'ora scritti nel modulo («100», «08:30»); null = non valido. */
export function secondiOrologio(giorno: string, ora: string): number | null {
  const g = Number(giorno.trim());
  const m = /^(\d{1,2})(?:[:.](\d{1,2}))?$/.exec(ora.trim());
  if (!giorno.trim() || !Number.isInteger(g) || g < 0 || !m) return null;
  const h = Number(m[1]), min = Number(m[2] ?? 0);
  if (h > 23 || min > 59) return null;
  return g * secondiGiorno() + h * 3600 + min * 60;
}

/** Una durata in breve, le due unità più grandi: «2 g 3 h», «45 min», «30 s», «1 g». */
export function durataBreve(secondi: number): string {
  let s = Math.max(0, Math.round(secondi));
  if (s === 0) return "0 s";
  const parti: string[] = [];
  for (const [u, nome] of [[secondiGiorno(), "g"], [3600, "h"], [60, "min"], [1, "s"]] as const) {
    const q = Math.floor(s / u);
    if (q > 0) { parti.push(`${q} ${nome}`); s -= q * u; }
    if (parti.length === 2) break;
  }
  return parti.join(" ");
}

/** Come sta un finale per chi lo guarda: «pronto» è un finale aperto con le condizioni spuntate (D257). */
export type StatoVisto = "aperto" | "pronto" | "scaduto" | "raggiunto";
export function statoVisto(f: Pick<Finale, "stato" | "pronto">): StatoVisto {
  return f.stato === "aperto" && f.pronto ? "pronto" : f.stato;
}
export const CHIP_STATO: Record<StatoVisto, string> = { aperto: "muted", pronto: "good", scaduto: "bad", raggiunto: "gold" };

/** La scadenza di un finale detta rispetto all'orologio: «scade fra 2 g 3 h», «scaduto», «1 g dall'apertura» per
 *  un modello. Vuoto senza scadenza. */
export function testoScadenza(f: Pick<Finale, "stato" | "scadenza_s" | "scade_a" | "secondi_rimasti">): string {
  if (f.scade_a == null) return f.scadenza_s != null ? `${durataBreve(f.scadenza_s)} dall'apertura` : "";
  if (f.stato === "scaduto") return `scaduto (${testoOrologio(f.scade_a)})`;
  if (f.stato === "raggiunto") return "";
  const r = f.secondi_rimasti ?? 0;
  return r > 0 ? `scade fra ${durataBreve(r)}` : "scade adesso";
}

/** «2 di 3» per un obiettivo a conteggio; vuoto senza. */
export const testoConteggio = (o: Pick<Obiettivo, "conteggio" | "conteggio_totale">): string =>
  o.conteggio_totale != null ? `${o.conteggio} di ${o.conteggio_totale}` : "";

/** Quanti obiettivi sono spuntati: «1 di 3». */
export const fatti = (obs: Pick<Obiettivo, "spuntato">[]): string => `${obs.filter((o) => o.spuntato).length} di ${obs.length}`;

/** Un'entità per nome: il Mondo, nessuno, chi non c'è più. */
export function nomeEntita(e: EntitaM | null | undefined): string {
  if (!e) return "—";
  if (e.tipo === "mondo") return "il Mondo";
  if (e.tipo === "nessuno") return "nessuno";
  if (e.tipo === "assente") return `${e.nome || "?"} (non c'è più)`;
  return e.nome || "?";
}

/** Una ricompensa in una riga: «Uovo di Wyrm · Raro · una sola». */
export function testoRicompensa(r: Pick<Ricompensa, "testo" | "voce" | "rarita_nome" | "quantita" | "per_ciascuno" | "durata_s" | "toglie">): string {
  const cosa = (r.toglie ? "toglie " : "") + ([r.voce?.nome, r.testo && r.testo !== r.voce?.nome ? r.testo : ""].filter(Boolean).join(": ") || "—");
  return [`${cosa}${r.quantita && r.quantita > 1 ? ` ×${r.quantita}` : ""}`, r.rarita_nome,
    r.per_ciascuno ? "per ciascuno" : "una sola", r.durata_s ? `dura ${durataBreve(r.durata_s)}` : ""].filter(Boolean).join(" · ");
}

/** D509: l'EXP di un finale, «+15% EXP a ciascuno»; vuoto senza. */
export function testoExp(pct: number | null | undefined): string {
  return pct ? `+${String(pct).replace(".", ",")}% EXP a ciascuno` : "";
}

/** D509: il campo dell'EXP in % di un livello: vuoto = nessuna (null), un numero da 0 in su (la virgola vale come
 *  punto), altrimenti undefined (non valido). */
export function expDa(testo: string): number | null | undefined {
  const t = testo.trim().replace(",", ".");
  if (!t) return null;
  const n = Number(t);
  return Number.isFinite(n) && n >= 0 && n <= 100000 ? n : undefined;
}

/** N38, D509: chi ha dato la missione, per la riga: i committenti dei finali che si vedono, altrimenti l'origine se
 *  è una persona (un PNG o un PG). Vuoto se è il Mondo o nessuno. */
export function datore(m: Pick<Missione, "origine">, finali: Pick<Finale, "committente">[]): string {
  const c = committenti(finali);
  if (c) return c;
  return m.origine.tipo === "npc" || m.origine.tipo === "pg" ? nomeEntita(m.origine) : "";
}

/** Una riga di reputazione nel riquadro «Che cosa è arrivato» (scelta 4281). `cambiata` falso: non è cambiata, e
 *  `note` dice perché. */
export interface RigaReputazioneChiusura {
  pg: string; bersaglio: string; delta: string; valore: string; fascia: string; da: string; cambiata: boolean; note: string[];
}
const conSegno = (n: number) => `${n > 0 ? "+" : n < 0 ? "−" : ""}${Math.abs(Math.round(n)).toLocaleString("it-IT")}`;

/** I cambi di reputazione di una chiusura, uno per PG e bersaglio (D335): chi, verso chi, di quanto, il valore
 *  nuovo e la fascia. Un cambio che non è arrivato a nessuno resta come riga con le note. */
export function righeReputazioneChiusura(rep: CambioReputazione[] | null | undefined): RigaReputazioneChiusura[] {
  const out: RigaReputazioneChiusura[] = [];
  for (const e of rep ?? []) {
    for (const a of e.a) {
      out.push({ pg: a.pg.nome, bersaglio: a.bersaglio.nome || "—", delta: conSegno(e.valore), valore: conSegno(a.valore),
        fascia: a.fascia ?? "", da: e.da, cambiata: true, note: [] });
    }
    if (!e.a.length || e.note.length) {
      out.push({ pg: "", bersaglio: e.verso === "committente" ? "il committente" : "—", delta: conSegno(e.valore), valore: "",
        fascia: "", da: e.da, cambiata: false, note: e.note });
    }
  }
  return out;
}

/** Le ricompense probabili come proposta delle vere alla chiusura (D252: il Master parte da lì e cambia). */
export function ricompenseProposte(rs: Ricompensa[]): RicompensaIn[] {
  return rs.map((r) => ({ testo: r.testo, voce_id: r.voce?.id ?? null, rarita: r.rarita, quantita: r.quantita,
    per_ciascuno: r.per_ciascuno, durata_s: r.durata_s, ...(r.toglie ? { toglie: true } : {}) }));
}

/** Una ricompensa come la scrive il modulo: i numeri restano testo finché non si manda. La durata (D272) è quanto e
 *  unità (min, h, g); vuota = la durata suggerita dalla voce. */
export interface BozzaRicompensa {
  testo: string; voce_id: number | null; rarita: string; quantita: string; per_ciascuno: boolean; durataQ: string; durataU: string;
  /** D342: la voce si toglie invece di darla */
  toglie?: boolean;
}
const unitaTempo = (): Record<string, number> => ({ min: secondiUnita("minuti"), h: secondiUnita("ore"), g: secondiGiorno() });

/** In quale unità dire una durata: la più grande che la dice intera. */
export function unitaDi(secondi: number): { quanto: string; unita: string } {
  const U = unitaTempo();
  for (const u of ["g", "h"]) if (secondi >= U[u] && secondi % U[u] === 0) return { quanto: String(secondi / U[u]), unita: u };
  return { quanto: String(Math.max(1, Math.round(secondi / 60))), unita: "min" };
}
/** I secondi di quanto e unità; null se vuoto, undefined se non valido. */
export function secondiDi(quanto: string, unita: string): number | null | undefined {
  if (!quanto.trim()) return null;
  const unita_ = unitaTempo();
  const s = Math.round(Number(quanto.replace(",", ".")) * (unita_[unita] ?? NaN));
  return Number.isFinite(s) && s > 0 ? s : undefined;
}

export function bozzaRicompensa(r?: RicompensaIn): BozzaRicompensa {
  const d = r?.durata_s ? unitaDi(r.durata_s) : { quanto: "", unita: "h" };
  return { testo: r?.testo ?? "", voce_id: r?.voce_id ?? null, rarita: r?.rarita ?? "", quantita: r?.quantita ? String(r.quantita) : "",
    per_ciascuno: r?.per_ciascuno ?? true, durataQ: d.quanto, durataU: d.unita, ...(r?.toglie ? { toglie: true } : {}) };
}

/** Che cosa non va in una ricompensa del modulo; vuoto = si può mandare. */
export function erroreRicompensa(b: BozzaRicompensa, i: number): string {
  const n = `Ricompensa ${i + 1}`;
  if (!b.testo.trim() && b.voce_id == null) return `${n}: scrivi che cos'è o scegli una voce del catalogo.`;
  if (b.quantita.trim() && !(Number.isInteger(Number(b.quantita)) && Number(b.quantita) >= 1)) return `${n}: la quantità è un numero intero da 1 in su.`;
  if (secondiDi(b.durataQ, b.durataU) === undefined) return `${n}: la durata non è valida.`;
  return "";
}

/** D284: una voce che come ricompensa vuole la durata scritta (uno status «finché l'origine lo mantiene»): senza, che
 *  cosa manca; vuoto = va bene. */
export function erroreDurata(b: BozzaRicompensa, i: number, v: { nome: string; durata_necessaria?: boolean } | null | undefined): string {
  if (!v?.durata_necessaria || b.durataQ.trim() || b.toglie) return "";
  return `Ricompensa ${i + 1}: «${v.nome}» dura «finché l'origine lo mantiene», e qui nessuno lo mantiene: indica per quanto dura.`;
}

/** La ricompensa come si manda al server (la bozza deve essere senza errori). La durata solo se la voce dura. */
export function ricompensaDa(b: BozzaRicompensa, dura: boolean): RicompensaIn {
  // D342: una ricompensa che toglie non ha durata né quantità
  const d = dura && !b.toglie ? secondiDi(b.durataQ, b.durataU) : null;
  return { testo: b.testo.trim(), voce_id: b.voce_id, rarita: b.rarita || null,
    quantita: b.quantita.trim() && !b.toglie ? Number(b.quantita) : null, per_ciascuno: b.per_ciascuno, durata_s: d ?? null,
    ...(b.toglie && b.voce_id != null ? { toglie: true } : {}) };
}

/** «pg:3», «npc:7», «mondo»: il valore di una scelta di entità in un menu. */
export const chiave = (tipo: string, id?: number | null): string => (id == null ? tipo : `${tipo}:${id}`);
export function daChiave(k: string): { tipo: string; id: number | null } {
  const [tipo, id] = k.split(":");
  return { tipo, id: id != null && id !== "" ? Number(id) : null };
}

/** D254: la proposta di un giocatore come la ritocca il Master (titolo, descrizione, rarità, livello consigliato). */
export interface ModuloMissione { titolo: string; descrizione: string; rarita: string; livello: string }
export function moduloMissioneDa(c: Record<string, unknown> | null | undefined): ModuloMissione {
  const x = c ?? {};
  const s = (v: unknown) => (typeof v === "string" ? v : "");
  return { titolo: s(x.titolo), descrizione: s(x.descrizione), rarita: s(x.rarita),
    livello: typeof x.livello_consigliato === "number" ? String(x.livello_consigliato) : "" };
}

/** D251, D271: il party è cambiato dall'apertura? Contano solo gli immortali (i PG): un PNG che entra o esce no. */
export function partyCambiato(apertura: Pick<MembroMissione, "tipo" | "id">[], adesso: { tipo: string; id: number }[]): boolean {
  const chiavi = (xs: { tipo: string; id: number | null }[]) => new Set(xs.filter((x) => x.tipo === "pg" && x.id != null).map((x) => x.id));
  const a = chiavi(apertura), b = chiavi(adesso);
  return a.size !== b.size || [...a].some((x) => !b.has(x));
}

/** Gli avvisi in ordine: prima gli evidenti (nessun finale aperto dopo le scadenze), poi la missione successiva da
 *  decidere, poi gli altri. */
export function ordinaAvvisi(avvisi: Avviso[]): Avviso[] {
  const peso = (a: Avviso) => (a.evidente ? 0 : a.tipo === "missione_successiva" ? 1 : 2);
  return avvisi.slice().sort((a, b) => peso(a) - peso(b));
}

/* ---------------- il giocatore (passo 3): ciò che il suo PG conosce, come lo vede ---------------- */

/** Che parte ha il PG in una partecipazione che vede: la tiene (lui o il suo gruppo) o ne giudica un finale (D274).
 *  Il server manda al giocatore solo le partecipazioni a cui il PG ha accesso: se non è committente, la tiene. */
export function ruoloDi(p: Pick<Partecipazione, "titolare" | "finali">, pgId: number): "titolare" | "committente" {
  const suo = p.titolare.tipo === "pg" && p.titolare.id === pgId;
  const giudica = p.finali.some((f) => f.committente.tipo === "pg" && f.committente.id === pgId);
  return !suo && giudica ? "committente" : "titolare";
}

export interface RigaPg { m: Missione; p: Partecipazione }
/** Le missioni di un PG divise per come le vede: quelle che fa (aperte), quelle che giudica da committente (aperte,
 *  D274), quelle che conosce senza parteciparvi (una taglia affissa), la sua storia (le chiuse, anche di
 *  missioni eliminate: D263, scelta 3906), dalla più recente. */
export interface VistaPg {
  inCorso: RigaPg[]; giudica: RigaPg[]; conosciute: Missione[];
  storia: { m: Missione | null; p: Partecipazione }[];
}
export function vistaPg(e: Pick<ElencoMissioni, "missioni" | "storico" | "offerte_png">, pgId: number): VistaPg {
  const v: VistaPg = { inCorso: [], giudica: [], conosciute: [], storia: [] };
  // D509: una missione offerta da un PNG sta fra le Offerte, non fra le «Conosciute»
  const offerte = new Set((e.offerte_png ?? []).filter((o) => o.a.id === pgId && o.stato === "aperta").map((o) => o.missione.id));
  for (const m of e.missioni) {
    for (const p of m.partecipazioni) {
      if (p.stato === "chiusa") v.storia.push({ m, p });
      else (ruoloDi(p, pgId) === "committente" ? v.giudica : v.inCorso).push({ m, p });
    }
    if (m.partecipazioni.length === 0 && !offerte.has(m.id)) v.conosciute.push(m);
  }
  for (const p of e.storico ?? []) v.storia.push({ m: null, p });
  v.storia.sort((a, b) => (b.p.chiusa_ora ?? 0) - (a.p.chiusa_ora ?? 0) || b.p.id - a.p.id);
  return v;
}

/** I committenti dei finali che il PG vede, senza doppioni né «nessuno»: «Marta la Locandiera, il Mondo». */
export function committenti(finali: Pick<Finale, "committente">[]): string {
  const nomi: string[] = [];
  for (const f of finali) {
    if (f.committente.tipo === "nessuno") continue;
    const n = nomeEntita(f.committente);
    if (!nomi.includes(n)) nomi.push(n);
  }
  return nomi.join(", ");
}

/** D279: i PG committenti dei finali che il PG vede, a cui può mandare un report (lui escluso). */
export function committentiPg(finali: Pick<Finale, "committente">[], pgId: number): { id: number; nome: string }[] {
  const out: { id: number; nome: string }[] = [];
  for (const f of finali) {
    const c = f.committente;
    if (c.tipo === "pg" && c.id != null && c.id !== pgId && !out.some((x) => x.id === c.id)) out.push({ id: c.id, nome: c.nome });
  }
  return out;
}

/** D278: questo PG decide l'offerta? Per un gruppo con capogruppo la decide solo lui; altrimenti chi la riceve. */
export function decideIo(o: Pick<OffertaMissione, "decide">, pgId: number): boolean {
  return !o.decide || o.decide.id === pgId;
}

/** Le offerte di condivisione di un PG (D267, D274): da decidere, quelle che arrivano a lui o al suo gruppo; da
 *  ritirare, quelle aperte che ha fatto lui. Le decise restano fuori. */
export function offerteDi(offerte: OffertaMissione[], pgId: number): { arrivo: OffertaMissione[]; fatte: OffertaMissione[] } {
  const aperte = offerte.filter((o) => o.stato === "aperta");
  const sue = (o: OffertaMissione) => o.da.tipo === "pg" && o.da.id === pgId;
  return { arrivo: aperte.filter((o) => !sue(o)), fatte: aperte.filter(sue) };
}

/** Un'offerta in una riga: «Eric offre «Qadesh» da capo», «al gruppo I Lupi», ««Qadesh» offerta a Corax». */
export function testoOfferta(o: Pick<OffertaMissione, "missione" | "da" | "a" | "con_progresso">, arrivo: boolean): string {
  const titolo = o.missione ? `«${o.missione.titolo}»` : "una missione che non c'è più";
  const prog = o.con_progresso ? " con il suo progresso" : " da capo";
  return arrivo
    ? `${nomeEntita(o.da)} offre ${titolo}${o.a.tipo === "gruppo" ? ` al gruppo ${nomeEntita(o.a)}` : ""}${prog}`
    : `${titolo} offerta ${o.a.tipo === "gruppo" ? "al gruppo " : "a "}${nomeEntita(o.a)}${prog}`;
}

/** Quanto manca alla scadenza più vicina fra i finali ancora aperti (secondi di gioco), null se nessuno scade. */
export function prossimaScadenza(finali: Pick<Finale, "stato" | "secondi_rimasti">[]): number | null {
  const r = finali.filter((f) => f.stato === "aperto" && f.secondi_rimasti != null).map((f) => f.secondi_rimasti as number);
  return r.length ? Math.min(...r) : null;
}

/** D254, D275: che cosa manca alla proposta di una missione; vuoto = si può mandare. */
export function erroreProposta(x: { pg: string; titolo: string; rarita: string; livello: string }): string {
  if (!x.pg) return "Scegli per quale dei tuoi personaggi la proponi.";
  if (!x.titolo.trim()) return "Dai un titolo alla missione.";
  if (!x.rarita) return "Scegli la rarità: una missione nasce con la sua.";
  const lv = x.livello.trim();
  if (lv && !(Number.isInteger(Number(lv)) && Number(lv) >= 1)) return "Il livello consigliato è un intero da 1 in su, oppure vuoto.";
  return "";
}

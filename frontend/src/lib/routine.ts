// Le routine sullo schermo (D381, D390): la bozza del modulo, che cosa si manda, i testi delle righe. Funzioni pure,
// testate in tests/routine.test.ts. Le regole (approvazione, chi prevale) le applica il server.
import type { Risposte } from "../api/generated/tipi";
import { testoData } from "./calendario.ts";
import { durataBreve } from "./missioni.ts";
import { romano } from "./vocabolari.ts";

type Routine = Risposte["Routine"];

export interface PassoCorpo {
  abilita_id: number | null; terreno_id: number | null; specie_id: number | null; oggetto_id: number | null; durata_s: number | null;
  /** D714: quale delle sue copie studia; null = una non sua */
  copia_id: number | null;
  /** D716: la ricetta con cui raccoglie, e dove */
  progetto_id: number | null; possedimento_id: number | null;
  /** D711: i pet che porta a caccia, nell'ordine in cui li chiama */
  pet: number[];
}
export interface StopCorpo { risorsa_id: number; sotto_pct: number }
export interface CorpoRoutine { nome: string; contesto_id: number; passi: PassoCorpo[]; stop: StopCorpo[];
  /** D711: si ferma quando ne sono andati giù tanti, o quando la vita di uno scende sotto; null = mai */
  pet_giu: number | null; pet_sotto_pct: number | null;
  /** D711: chi va con lui, per portatore */
  compagni: number[] }
/** Il contenuto di una richiesta «routine» (app/routine.py, ContenutoRoutine). */
export interface ContenutoRoutine extends CorpoRoutine { routine_id: number }
export interface CorpoQuando { prossima_ora: number; ogni_s: number | null; durata_s: number; prevale?: "questa" | "altre" }

/** Un passo nel modulo. `k` lo distingue dagli altri mentre si aggiungono e si tolgono righe; `durata_s` undefined =
 *  scritta male. */
export interface BozzaPasso extends Omit<PassoCorpo, "durata_s"> { k: number; durata_s: number | null | undefined }
export interface BozzaStop { k: number; risorsa_id: number | null; pct: string }
export interface BozzaRoutine { nome: string; contesto_id: number | null; passi: BozzaPasso[]; stop: BozzaStop[]; petGiu: string; petPct: string; compagni: number[] }

let prossima = 1;
export const passoNuovo = (p: Partial<PassoCorpo> = {}): BozzaPasso =>
  ({ k: prossima++, abilita_id: null, terreno_id: null, specie_id: null, oggetto_id: null, copia_id: null, progetto_id: null, possedimento_id: null, durata_s: null, pet: [], ...p });
export const stopNuovo = (s?: StopCorpo): BozzaStop =>
  ({ k: prossima++, risorsa_id: s?.risorsa_id ?? null, pct: s ? String(s.sotto_pct) : "" });

const soloPasso = (p: PassoCorpo): PassoCorpo =>
  ({ abilita_id: p.abilita_id, terreno_id: p.terreno_id, specie_id: p.specie_id, oggetto_id: p.oggetto_id, copia_id: p.copia_id ?? null, progetto_id: p.progetto_id ?? null, possedimento_id: p.possedimento_id ?? null, durata_s: p.durata_s, pet: [...(p.pet ?? [])] });

/** Ciò che una routine salvata è, come si manda. */
export const corpoDi = (r: Routine): CorpoRoutine =>
  ({ nome: r.nome, contesto_id: r.contesto.id, passi: r.passi.map((p) => soloPasso({ ...p, pet: p.pet.map((x) => x.id) })), stop: r.stop.map((s) => ({ ...s })),
    pet_giu: r.pet_giu, pet_sotto_pct: r.pet_sotto_pct, compagni: r.compagni.map((c) => c.portatore_id).sort((a, b) => a - b) });

export const bozzaRoutine = (c?: CorpoRoutine | null): BozzaRoutine => ({
  nome: c?.nome ?? "", contesto_id: c?.contesto_id ?? null,
  passi: c?.passi.length ? c.passi.map((p) => passoNuovo(soloPasso(p))) : [passoNuovo()],
  stop: (c?.stop ?? []).map((s) => stopNuovo(s)),
  petGiu: c?.pet_giu == null ? "" : String(c.pet_giu), petPct: c?.pet_sotto_pct == null ? "" : String(c.pet_sotto_pct), compagni: [...(c?.compagni ?? [])],
});

/** Un numero intero fra 1 e `max`; null = vuoto, undefined = scritto male. */
const fino = (s: string, max: number): number | null | undefined => {
  if (!s.trim()) return null;
  const n = Number(s.trim());
  return Number.isInteger(n) && n >= 1 && n <= max ? n : undefined;
};

/** Il corpo da mandare, oppure che cosa manca (un testo). */
export function corpoRoutine(b: BozzaRoutine): CorpoRoutine | string {
  const nome = b.nome.trim();
  if (!nome) return "Dai un nome alla routine.";
  if (b.contesto_id == null) return "Scegli che cosa fa il personaggio in quel tempo.";
  if (!b.passi.length) return "Una routine ha almeno un passo.";
  const passi: PassoCorpo[] = [];
  for (const [i, p] of b.passi.entries()) {
    if (p.durata_s === undefined) return `Passo ${i + 1}: la durata non è scritta bene.`;
    if (p.terreno_id === 0) return `Passo ${i + 1}: scegli che cosa caccia.`;
    if (p.progetto_id === 0) return `Passo ${i + 1}: scegli che cosa raccoglie.`;
    if (p.progetto_id != null && p.possedimento_id == null) return `Passo ${i + 1}: scegli dove raccoglie.`;
    if (p.durata_s === null && p.specie_id == null) return `Passo ${i + 1}: scrivi quanto dura.`;
    passi.push(soloPasso({ ...p, durata_s: p.durata_s }));
  }
  const stop: StopCorpo[] = [];
  for (const s of b.stop) {
    const pct = Number(s.pct.trim());
    if (s.risorsa_id == null) return "Condizione di stop: scegli la risorsa.";
    if (!Number.isInteger(pct) || pct < 1 || pct > 99) return "Condizione di stop: la percentuale va da 1 a 99.";
    if (stop.some((x) => x.risorsa_id === s.risorsa_id)) return "Condizione di stop: una sola per risorsa.";
    stop.push({ risorsa_id: s.risorsa_id, sotto_pct: pct });
  }
  // senza una caccia non viene nessuno, e senza pet non c'è niente per cui fermarsi
  const conPet = passi.some((p) => p.pet.length), caccia = passi.some((p) => p.specie_id != null);
  const giu = conPet ? fino(b.petGiu, 20) : null, sotto = conPet ? fino(b.petPct, 99) : null;
  if (giu === undefined) return "Quanti pet a terra la fermano: un numero da 1 a 20, o vuoto.";
  if (sotto === undefined) return "La vita di un pet sotto cui si ferma va da 1 a 99, o vuota.";
  return { nome, contesto_id: b.contesto_id, passi, stop, pet_giu: giu, pet_sotto_pct: sotto, compagni: caccia ? [...b.compagni].sort((x, y) => x - y) : [] };
}

/** I soli campi cambiati (D390: il nome è libero, il resto rimette in approvazione). */
export function cambiati(prima: CorpoRoutine, dopo: CorpoRoutine): Partial<CorpoRoutine> {
  const out: Partial<CorpoRoutine> = {};
  if (prima.nome !== dopo.nome) out.nome = dopo.nome;
  if (prima.contesto_id !== dopo.contesto_id) out.contesto_id = dopo.contesto_id;
  if (JSON.stringify(prima.passi) !== JSON.stringify(dopo.passi)) out.passi = dopo.passi;
  if (JSON.stringify(prima.stop) !== JSON.stringify(dopo.stop)) out.stop = dopo.stop;
  if (prima.pet_giu !== dopo.pet_giu) out.pet_giu = dopo.pet_giu;
  if (prima.pet_sotto_pct !== dopo.pet_sotto_pct) out.pet_sotto_pct = dopo.pet_sotto_pct;
  if (JSON.stringify(prima.compagni) !== JSON.stringify(dopo.compagni)) out.compagni = dopo.compagni;
  return out;
}
export const rende = (c: Partial<CorpoRoutine>): boolean => Object.keys(c).some((k) => k !== "nome");

/** L'elemento `i` sale di un posto. */
export const sale = <T,>(l: T[], i: number): T[] => (i > 0 ? [...l.slice(0, i - 1), l[i], l[i - 1], ...l.slice(i + 1)] : l);

const RISPOSTA: Record<Routine["compagni"][number]["risposta"], string> = { invitato: "deve ancora rispondere", accettato: "", rifiutato: "ha detto di no" };
/** «A caccia con Bruna, Eric (deve ancora rispondere).»; vuoto se va da solo. */
export const testoCompagni = (l: Pick<Routine["compagni"][number], "nome" | "risposta">[]): string =>
  l.length ? `A caccia con ${l.map((c) => c.nome + (RISPOSTA[c.risposta] ? ` (${RISPOSTA[c.risposta]})` : "")).join(", ")}.` : "";
/** Quando si ferma per i pet, una riga per condizione. */
export const testoPetStop = (c: { pet_giu?: number | null; pet_sotto_pct?: number | null }): string[] => [
  ...(c.pet_giu ? [c.pet_giu === 1 ? "un pet va giù" : `${c.pet_giu} pet vanno giù`] : []),
  ...(c.pet_sotto_pct ? [`un pet scende sotto il ${c.pet_sotto_pct}% della vita`] : [])];

/** Un passo salvato: `cerca_s` = quanto ci vuole a trovare la sua preda (D706). */
type PassoSalvato = Pick<PassoCorpo, "specie_id" | "durata_s"> & { cerca_s?: number | null };
/** Quanto dura un giro dei passi: di una preda senza una durata, il tempo per trovarla. */
export const giro = (passi: PassoSalvato[]): number => passi.reduce((s, p) => s + (p.durata_s ?? p.cerca_s ?? 0), 0);

/** Che cosa succede in un blocco lungo `durata`: quanti giri ci stanno, o perché non ce ne sta uno intero. */
export function quantiGiri(passi: PassoSalvato[], durata: number): string {
  const g = giro(passi);
  if (!g) return "La preda lì non nasce più: nessun passo si può vivere.";
  const n = Math.floor(durata / g);
  return n ? `${n} ${n === 1 ? "giro" : "giri"} da ${durataBreve(g)}.` : `Un giro dura ${durataBreve(g)}: in questo blocco non ci sta intero.`;
}

/** Quando si fa, rispetto al presente del PG: di una ricorrente si dice la prossima volta, non la prima. */
export function testoQuando(q: Pick<NonNullable<Routine["quando"]>, "prossima_ora" | "ogni_s" | "durata_s"> | null, adesso: number): string {
  if (!q) return "Non è in programma";
  const dura = `per ${durataBreve(q.durata_s ?? 0)}`;
  if (q.ogni_s) {
    const salti = Math.max(0, Math.ceil((adesso - q.prossima_ora) / q.ogni_s));
    return `Ogni ${durataBreve(q.ogni_s)} ${dura}, la prossima ${testoData(q.prossima_ora + salti * q.ogni_s)}`;
  }
  return `Una volta ${dura}: ${testoData(q.prossima_ora)}${q.prossima_ora + (q.durata_s ?? 0) <= adesso ? " (passata)" : ""}`;
}

/** Il corpo di «quando si fa», oppure che cosa manca. */
export function corpoQuando(x: { ora: number | null; durata: number | null | undefined; ripete: boolean; ogni: number | null | undefined },
  adesso: number, erroreData: string): CorpoQuando | string {
  if (x.ora == null) return erroreData;
  if (!x.durata) return "Scrivi quanto dura il blocco.";
  if (x.ripete && !x.ogni) return "Scrivi ogni quanto si ripete.";
  if (x.ripete && x.ogni! < x.durata) return "Un blocco non può durare più di quanto passa fra una volta e l'altra.";
  if (!x.ripete && x.ora + x.durata <= adesso) return "Quel momento per il personaggio è già passato.";
  return { prossima_ora: x.ora, ogni_s: x.ripete ? x.ogni! : null, durata_s: x.durata };
}

export const STATO_ROUTINE: Record<Routine["stato"], { nome: string; chip: string; aiuto: string }> = {
  approvata: { nome: "approvata", chip: "good", aiuto: "Si ripete senza chiedere altro" },
  proposta: { nome: "aspetta il Master", chip: "warn", aiuto: "Finché il Master non la approva non si vive" },
  rifiutata: { nome: "rifiutata", chip: "bad", aiuto: "Resta ferma finché non la cambi: la risposta è nelle Richieste" },
};

/** «12», «12,5»: una quantità di risorsa. */
const quanta = (x: number): string => String(Math.round(x * 10) / 10).replace(".", ",");

const FINALE: Record<Risposte["EsitoRoutinePreda"]["finale"], [string, string]> = {
  vinta: ["vinta", "vinte"], fuggita: ["fuggita", "fuggite"], persa: ["lo ha battuto", "lo hanno battuto"], al_tavolo: ["al tavolo", "al tavolo"],
};
/** «Goblin minatore di livello 5: 11 vinte, +2,4% EXP.» */
export const testoPreda = (p: Risposte["EsitoRoutinePreda"]): string =>
  `${p.nome}${p.rarita ? ` (${p.rarita})` : ""} di livello ${p.livello}: ${p.quante} ${FINALE[p.finale][p.quante === 1 ? 0 : 1]}`
  + (p.finale === "vinta" ? (p.exp_pct ? `, +${(Math.round(p.exp_pct * 100) / 100).toLocaleString("it-IT")}% EXP` : ", niente EXP: è troppo debole per lui") : "") + ".";

/** D695: com'è andato un blocco vissuto, una riga per cosa. Le risorse spese e quelle cambiate col tempo. */
export function righeEsito(e: Omit<Risposte["EsitoRoutine"], "avvisi" | "progresso">): string[] {
  const righe = [`${e.contesto.nome}: ${e.giri} ${e.giri === 1 ? "giro intero" : "giri interi"}${e.vissuto_s ? `, ${durataBreve(e.vissuto_s)} di passi` : ""}.`];
  for (const u of e.usi) righe.push(`«${u.nome}»: ${u.volte} ${u.volte === 1 ? "volta" : "volte"}.`);
  for (const r of e.risorse) righe.push(`${r.nome}: ${r.spesa ? `spesi ${quanta(r.spesa)}, ` : ""}da ${quanta(r.prima)} a ${quanta(r.dopo)}.`);
  if (e.stop) righe.push(e.stop.grado != null ? `Si è fermata: «${e.stop.nome}» è finito, insegna fino al grado ${romano(e.stop.grado)}.`
    : `Si è fermata: ${e.stop.nome} sotto il ${e.stop.sotto_pct}%.`);
  for (const p of e.prede) righe.push(testoPreda(p));
  if (e.bottino.length) righe.push(`Bottino: ${e.bottino.map((b) => `${b.quantita} × ${b.nome}`).join(", ")}.`);
  if (e.scontro) righe.push(`«${e.scontro.nome}»: ${e.scontro.finito ? "si è giocato al tavolo" : "si gioca al tavolo"}.`);
  if (e.caduta) righe.push(`Resta a terra${e.caduta.contro ? ` contro ${e.caduta.contro}` : ""}${e.caduta.oggetto ? ` mentre studiava «${e.caduta.oggetto}»` : ""}${e.caduta.status ? `: «${e.caduta.status}»` : ""}.`);
  return righe;
}

/** Con che cosa la routine ha usato l'abilità, fino a che grado la insegna (D699) e quanta parte ne capisce il PG (D702). Vuoto se senza oggetti. */
export const testoFonti = (fonti: { nome: string; grado_max: number | null; capito?: number | null }[] | undefined): string => (fonti ?? [])
  .map((f) => `con «${f.nome}»${f.grado_max != null ? `, che insegna fino al grado ${romano(f.grado_max)}` : ""}${f.capito != null ? `, capito al ${f.capito}%` : ""}`).join("; ");

export const PROGRESSO_ROUTINE: Record<"in_attesa" | "dato" | "rifiutato", string> = {
  in_attesa: "Il progresso aspetta il Master.", dato: "Il Master ha dato il progresso.", rifiutato: "Il Master non ha dato progresso.",
};

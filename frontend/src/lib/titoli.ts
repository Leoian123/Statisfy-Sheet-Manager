// Titoli (passo 9): funzioni pure dell'editor delle concessioni (usato anche dai talenti, passo 10) e dei testi da leggere. Nessuna regola di gioco:
// che cosa un titolo fa ai numeri lo calcola il server. Testate in tests/titoli.test.ts.
import type { TipoPossessore } from "./portatori.ts";
import type { Modificatore, RigaMod } from "../api/modificatori.ts";
import type { BonusCorpo, Concedibili, Concessione, RigaConcessione, TitoloDef, TitoloPosseduto, ValeSe } from "../api/titoli.ts";
import { regola } from "./vocabolari.ts";
import { erroreBozze, righeDa, type BozzaModificatore } from "./modificatori.ts";

/** Una concessione mentre la si scrive. `oggetto` = "a:<id>" (un'abilità), "s:<id>" (uno status) o "o:<id>" (un
 *  oggetto del catalogo, D170); i numeri sono testo. */
export interface BozzaConc {
  id: number | null; oggetto: string; vincolata: boolean; grado: string; stack: string; valore: string; durata: string;
  /** D90: il numero massimo di consegne per personaggio; vuoto = senza limite */
  limite?: string;
  /** D170: quante copie di un oggetto concesso; vuoto = 1 */
  quantita?: string;
  /** D164: quando vale, per una fonte che ha stati (un oggetto); assente per le altre */
  vale_se?: ValeSe;
  /** D703: vale solo per chi in quell'abilità ha questo grado; assente = nessuna condizione */
  se?: BozzaCondizione;
  /** l'altro capo di una condizione che li ha tutti e due («dal grado II e sotto il V»): qui si conserva soltanto */
  se_da?: number;
}
/** `abilita` = "a:<id>"; `verso` = sotto il grado, oppure da quel grado in su. */
export interface BozzaCondizione { abilita: string; verso: "sotto" | "da"; grado: string }
export const condizioneVuota = (): BozzaCondizione => ({ abilita: "", verso: "sotto", grado: "" });

/** D164: come si dice in italiano quando vale ciò che un oggetto dà. */
export const NOMI_STATO: Record<ValeSe, string> = { indossato: "mentre è indossato", posseduto: "mentre è posseduto", vive: "a chi ci vive", si_trova: "a chi ci si trova", studiato: "mentre lo si studia" };
/** D714: la stessa cosa per uno status messo su una copia, e quando non vale da una copia. */
export const DALLA_COPIA = "Su un oggetto: ";
export const ADDOSSO = "a chi lo ha addosso";
/** D164: «posseduto» vale anche dalla borsa: l'editor lo segnala. */
export const AVVISO_POSSEDUTO = "Vale mentre è posseduto: anche se l'oggetto resta nella borsa, senza indossarlo.";

const testoNum = (n: number | undefined | null) => (n == null ? "" : String(n).replace(".", ","));

export function bozzaConcDa(c: Concessione): BozzaConc {
  const p = c.parametri ?? {};
  const lettera = c.oggetto_tipo === "status" ? "s" : c.oggetto_tipo === "oggetto" ? "o" : "a";
  return { id: c.id, oggetto: `${lettera}:${c.oggetto_id}`, vincolata: c.vincolata,
           grado: testoNum(p.grado), stack: testoNum(p.stack), valore: testoNum(p.valore), durata: testoNum(p.durata_s),
           limite: testoNum(c.limite_consegne),
           ...(c.oggetto_tipo === "oggetto" ? { quantita: testoNum(p.quantita) } : {}),
           ...(c.vale_se ? { vale_se: c.vale_se } : {}),
           // una condizione con tutti e due i gradi (la scrive solo un import) si conserva: vedi righeConcDa
           ...(c.se_abilita_id != null ? { se: { abilita: `a:${c.se_abilita_id}`, verso: c.se_grado_sotto != null ? "sotto" as const : "da" as const,
                                                 grado: testoNum(c.se_grado_sotto ?? c.se_grado_da) },
                                           ...(c.se_grado_sotto != null && c.se_grado_da != null ? { se_da: c.se_grado_da } : {}) } : {}) };
}

/** La stessa concessione per una voce nuova (piano B, «Duplica»): senza l'id della riga di partenza. */
export const senzaId = (b: BozzaConc): BozzaConc => ({ ...b, id: null });

/** `stati` = gli stati della fonte (un oggetto): la riga nuova vale nel primo, quello proposto (D164: «indossato»). */
/** Una concessione nuova. `vincolata` = come la propone la fonte: non vincolata per ogni fonte (D80), vincolata per
 *  un oggetto (D172: lo dice il server, `vincolata_proposta`). */
export function bozzaConcVuota(stati?: ValeSe[], vincolata = false): BozzaConc {
  return { id: null, oggetto: "", vincolata, grado: "", stack: "", valore: "", durata: "", limite: "",
           ...(stati?.length ? { vale_se: stati[0] } : {}) };
}

/** Il «vincolata» di una riga quando cambia ciò che concede (D170, D172): un oggetto concesso mai; passando da un
 *  oggetto a un'abilità o a uno status torna la proposta della fonte; altrimenti resta quello scelto. */
export function vincolataDopoScelta(b: BozzaConc, nuovo: string, proposta = false): boolean {
  if (nuovo.startsWith("o:")) return false;
  return b.oggetto.startsWith("o:") ? proposta : b.vincolata;
}

/** Il tipo e l'id dell'oggetto scelto; null se non è stato scelto. */
export function oggettoDi(b: BozzaConc): { tipo: "abilita" | "status" | "oggetto"; id: number } | null {
  const m = /^([aso]):(\d+)$/.exec(b.oggetto);
  return m ? { tipo: m[1] === "a" ? "abilita" : m[1] === "s" ? "status" : "oggetto", id: Number(m[2]) } : null;
}

function num(s: string): number | null {
  const t = s.trim().replace("−", "-").replace(",", ".");
  if (!t) return null;
  return /^-?\d+(\.\d+)?$/.test(t) ? Number(t) : NaN;
}

/** Che cosa manca alle concessioni per poterle mandare; "" se sono pronte. */
export function erroreConcessioni(righe: BozzaConc[], cat: Concedibili): string {
  const visti = new Set<string>();
  for (const [i, b] of righe.entries()) {
    const n = `Concessione ${i + 1}`;
    const o = oggettoDi(b);
    if (!o) return `${n}: scegli che cosa concede.`;
    if (visti.has(b.oggetto)) return `${n}: la stessa voce compare due volte. Tienine una sola.`;
    visti.add(b.oggetto);
    if (o.tipo === "abilita") {
      const g = num(b.grado);
      const x = cat.abilita.find((a) => a.id === o.id)?.x ?? regola("abilita_x_predefinito");
      if (g != null && (!Number.isInteger(g) || g < 1 || g > x)) return `${n}: il grado di partenza è un intero da 1 a ${x}, oppure vuoto (I).`;
      if (Number.isNaN(num(b.valore))) return `${n}: l'intensità è un numero, oppure vuota.`;
    } else if (o.tipo === "oggetto") {
      const q = num(b.quantita ?? "");
      if (q != null && (!Number.isInteger(q) || q < 1)) return `${n}: la quantità è un intero da 1 in su, oppure vuota (1).`;
      if (b.vincolata) return `${n}: un oggetto concesso si consegna una volta e resta: non può essere vincolato.`;
    } else {
      const s = num(b.stack), v = num(b.valore), d = num(b.durata);
      if (s != null && (!Number.isInteger(s) || s < 1 || s > 99)) return `${n}: gli stack sono un intero da 1 a 99, oppure vuoti (1).`;
      if (v != null && Number.isNaN(v)) return `${n}: l'intensità è un numero.`;
      if (d != null && b.vincolata) return `${n}: uno status vincolato non ha durata: resta finché si ha ciò che lo concede.`;
      if (d != null && (!Number.isInteger(d) || d < 1)) return `${n}: la durata è un numero intero di secondi, oppure vuota.`;
    }
    if (b.se) {
      const g = num(b.se.grado);
      if (!/^a:\d+$/.test(b.se.abilita)) return `${n}: scegli l'abilità della condizione, o togli la condizione.`;
      if (g == null || !Number.isInteger(g) || g < 1 || g > 99) return `${n}: il grado della condizione è un intero da 1 a 99.`;
      if (b.se_da != null && b.se.verso === "sotto" && g <= b.se_da) return `${n}: vale dal grado ${b.se_da}: il grado «sotto» è più alto.`;
    }
    const l = num(b.limite ?? "");
    if (l != null && (!Number.isInteger(l) || l < 1 || l > 999)) return `${n}: il limite di consegne è un intero da 1 a 999, oppure vuoto (senza limite).`;
  }
  return "";
}

/** D90: uno status che consegna un'abilità (non vincolata) senza un limite di consegne va segnalato a chi lo scrive:
 *  ogni riapplicazione la consegna di nuovo, e chi la ha già riceve un insight. Solo un avviso, non un errore. */
export function avvisoSenzaLimite(b: BozzaConc, fonteStatus: boolean): string {
  const o = oggettoDi(b);
  if (!fonteStatus || !o || o.tipo !== "abilita" || b.vincolata || (b.limite ?? "").trim()) return "";
  return "Senza un limite di consegne: ogni volta che lo status viene riapplicato a chi non lo ha, l'abilità viene consegnata di nuovo, e chi la ha già riceve un insight.";
}

/** Le concessioni come si mandano al server (le bozze devono essere senza errori). */
export function righeConcDa(righe: BozzaConc[]): RigaConcessione[] {
  return righe.flatMap((b) => {
    const o = oggettoDi(b);
    if (!o) return [];
    const p: Record<string, number> = {};
    const put = (k: string, s: string) => { const v = num(s); if (v != null && !Number.isNaN(v)) p[k] = v; };
    // D112: un'abilità passiva concessa prende l'intensità dalla concessione (`valore`, accanto a `grado`)
    if (o.tipo === "abilita") { put("grado", b.grado); put("valore", b.valore); }
    else if (o.tipo === "oggetto") put("quantita", b.quantita ?? "");  // D170: vuota = 1
    else { put("stack", b.stack); put("valore", b.valore); if (!b.vincolata) put("durata_s", b.durata); }
    const l = num(b.limite ?? "");  // vuoto = senza limite: il campo non si manda
    return [{ ...(b.id != null ? { id: b.id } : {}), oggetto_id: o.id, vincolata: o.tipo === "oggetto" ? false : b.vincolata,
              parametri: Object.keys(p).length ? p : null,
              ...(l != null && !Number.isNaN(l) ? { limite_consegne: l } : {}),
              ...(b.vale_se ? { vale_se: b.vale_se } : {}),
              ...(b.se ? { se_abilita_id: Number(b.se.abilita.slice(2)),
                           ...(b.se.verso === "sotto" ? { se_grado_sotto: num(b.se.grado)!, ...(b.se_da != null ? { se_grado_da: b.se_da } : {}) }
                             : { se_grado_da: num(b.se.grado)! }) } : {}) }];
  });
}

/** I bonus che una fonte dà ai numeri: le righe delle passive che concede (D82). */
export function bonusDi(concessioni: Concessione[]): Modificatore[] {
  return concessioni.flatMap((c) => c.modificatori ?? []);
}

/** Lo stesso, da leggere: «Amici dei Draghi: STR +5 · DEX +3». Dice il nome della passiva, com'è nella spiegazione dei numeri. */
export function bonusTesti(concessioni: Concessione[]): string[] {
  return concessioni.filter((c) => (c.modificatori ?? []).length > 0)
    .map((c) => `${c.oggetto ?? "passiva"}: ${c.modificatori.map((m) => m.testo).join(" · ")}${c.vincolata ? "" : " (resta)"}`);
}

/** Il bonus scritto nell'editor di una fonte, come si manda: nessuna riga = nessun bonus. */
export function bonusDa(righe: RigaMod[], nome: string, vincolata: boolean): BonusCorpo[] {
  if (!righe.length) return [];
  return [{ ...(nome.trim() ? { nome: nome.trim() } : {}), vincolata, modificatori: righe }];
}

/** Il dettaglio di un titolo, da leggere passandoci sopra. */
export function dettaglioTitolo(t: TitoloDef | TitoloPosseduto): string {
  const righe = [
    `${t.nome}${"archiviata" in t ? (t.archiviata ? " (archiviato)" : "") : t.archiviato ? " (archiviato)" : ""}`,
    t.descrizione,
    `Rarità: ${t.rarita_nome || "non definita"}${t.unico ? " · unico: un solo possessore" : ""}`,
    bonusDi(t.concessioni).length ? `Ai numeri: ${bonusTesti(t.concessioni).join(" · ")}` : "",
    t.concessioni.length ? `Concede: ${t.concessioni.map((c) => c.testo).join(" · ")}` : "",
    "possessori" in t && t.possessori.length ? `Lo possiede: ${t.possessori.map((p) => `${p.nome}${p.tipo === "png" ? " (PNG)" : ""}`).join(", ")}` : "",
  ];
  return righe.filter(Boolean).join("\n");
}

/** Perché un titolo non si può dare a quel personaggio (`tipo`: un PG o, D282, un PNG); "" = si può. Un titolo unico
 *  resta unico fra PG e PNG insieme. */
export function motivoNonDare(t: TitoloDef, charId: number, tipo: TipoPossessore = "pg"): string {
  if (t.archiviata) return "Archiviato: riportalo nel catalogo prima di darlo.";
  if (t.possessori.some((p) => p.id === charId && (p.tipo ?? "pg") === tipo)) return "Lo possiede già.";
  if (t.unico && t.possessori.length) return `Titolo unico: lo possiede già ${t.possessori[0].nome}.`;
  return "";
}

/* D548, D549: ciò che il Master aggiunge a una fonte (talento, razza, oggetto) dal pannello «Che cosa dà». Si salva
   sulla definizione, vincolato, così vale per chi la ha già. Una resistenza è un bonus con `resistenza`: il server fa
   nascere la passiva con il comportamento e il suo tipo, e la percentuale va sulla concessione. */
/** `nuove` = abilità o status del catalogo («a:id», «s:id»); `mods` = righe sui numeri; `res` = una resistenza. */
export interface Aggiunte { nuove: string[]; mods: BozzaModificatore[]; res: { tipo: string; valore: string } }
export const NESSUNA_AGGIUNTA: Aggiunte = { nuove: [], mods: [], res: { tipo: "", valore: "" } };

const conRes = (a: Aggiunte) => !!a.res.tipo || !!a.res.valore.trim();
export const vuote = (a: Aggiunte) => !a.nuove.length && !a.mods.length && !conRes(a);

export function erroreAggiunte(a: Aggiunte): string {
  const e = erroreBozze(a.mods);
  if (e || !conRes(a)) return e;
  const v = num(a.res.valore);
  if (!a.res.tipo) return "Resistenza: scegli il tipo di danno.";
  return v == null || Number.isNaN(v) || v <= 0 || v > 100 ? "Resistenza: una percentuale fra 0 e 100." : "";
}

/** Il corpo da mandare alla fonte: le sue concessioni di prima più le nuove, vincolate; l'effetto sui numeri e la
 *  resistenza come bonus vincolati (D548). Vale per talenti, razze e oggetti: hanno gli stessi campi. */
export function corpoAggiunte(concessioni: Concessione[], a: Aggiunte): { concessioni?: RigaConcessione[]; bonus?: BonusCorpo[] } {
  const nuove = a.nuove.map((oggetto) => ({ ...bozzaConcVuota(), oggetto, vincolata: true }));
  const bonus: BonusCorpo[] = [...bonusDa(righeDa(a.mods), "", true),
    ...(conRes(a) ? [{ vincolata: true, modificatori: [], resistenza: { tipi_danno: [a.res.tipo], valore: num(a.res.valore) ?? 0 } }] : [])];
  return {
    ...(nuove.length ? { concessioni: righeConcDa([...concessioni.map(bozzaConcDa), ...nuove]) } : {}),
    ...(bonus.length ? { bonus } : {}),
  };
}

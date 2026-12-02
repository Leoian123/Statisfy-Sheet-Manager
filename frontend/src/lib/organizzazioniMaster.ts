// Organizzazioni e reputazione sullo schermo del Master (D329–D336): come si dicono le cose al tavolo e come si
// controllano i moduli prima di mandarli. Le regole (esclusiva, numeri, requisiti, scala, fascia) le applica il
// server: qui si leggono i suoi campi e si fermano solo gli errori di battitura.
import type { FlagTipo, GenereRequisito, Membro, OrgBreve, Rango, TipoOrg } from "../api/organizzazioni";
import type { EventoReputazione, Fascia, TipoBersaglio } from "../api/reputazione";

/** I flag di un tipo come si leggono (D329). */
export const NOMI_FLAG: Record<FlagTipo, { nome: string; spiega: string }> = {
  esclusiva: { nome: "esclusiva", spiega: "Si sta in una sola organizzazione di questo tipo (D331)" },
  viaggiano_insieme: { nome: "viaggiano insieme", spiega: "Fuori dagli scontri i membri sono «alleati» e «insieme», come un party (D126, D332)" },
  cittadinanza: { nome: "cittadinanza", spiega: "Dà la cittadinanza: è un regno, si gestisce anche in Campagna → Regni (D298)" },
  incassa_chi_chiude: { nome: "incassa chi chiude", spiega: "La missione di cui è titolare la incassa chi la chiude (D332)" },
};
export const testoFlag = (flag: FlagTipo[]): string => (flag.length ? flag.map((f) => NOMI_FLAG[f]?.nome ?? f).join(" · ") : "nessun flag");

export const NOMI_GENERE: Record<GenereRequisito, string> = {
  cittadinanza: "Cittadinanza", razza: "Razza", livello: "Livello minimo", titolo: "Titolo", classe: "Classe",
};
/** Il tipo di voce del catalogo che ogni genere di requisito sceglie (la cittadinanza: un regno). */
export const VOCE_DEL_GENERE: Record<Exclude<GenereRequisito, "livello">, string> = {
  cittadinanza: "regno", razza: "razza", titolo: "titolo", classe: "classe",
};

/** Le organizzazioni divise per tipo, nell'ordine dei tipi; i tipi senza organizzazioni non compaiono. */
export function perTipo<O extends Pick<OrgBreve, "tipo">>(orgs: O[], tipi: Pick<TipoOrg, "id" | "nome">[]): { tipo: { id: number; nome: string }; org: O[] }[] {
  const out = tipi.map((t) => ({ tipo: { id: t.id, nome: t.nome }, org: orgs.filter((o) => o.tipo.id === t.id) }));
  const noti = new Set(tipi.map((t) => t.id));
  for (const o of orgs) {
    if (noti.has(o.tipo.id)) continue;
    noti.add(o.tipo.id);
    out.push({ tipo: { id: o.tipo.id, nome: o.tipo.nome ?? `tipo ${o.tipo.id}` }, org: orgs.filter((x) => x.tipo.id === o.tipo.id) });
  }
  return out.filter((g) => g.org.length > 0);
}

/** Un intero scritto nel modulo: null se vuoto, undefined se non è un intero. */
export function intero(s: string): number | null | undefined {
  const t = s.trim().replace(/^\+/, "").replace("−", "-");
  if (!t) return null;
  const n = Number(t);
  return Number.isInteger(n) ? n : undefined;
}

/** Un massimo di membri: vuoto = nessun limite; altrimenti un intero da 1 a 500. */
export function erroreMassimo(s: string): string {
  const n = intero(s);
  if (n === null) return "";
  return n === undefined || n < 1 || n > 500 ? "Il massimo dei membri è un intero da 1 a 500 (vuoto = nessun limite)." : "";
}

/** I requisiti d'ingresso come si scrivono nel modulo. */
export interface BozzaRequisito { genere: GenereRequisito; voce_id: number | null; livello: string }
export function erroreRequisiti(righe: BozzaRequisito[]): string {
  for (const [i, r] of righe.entries()) {
    if (r.genere === "livello") {
      const n = intero(r.livello);
      if (n == null || n < 1 || n > 1000) return `Requisito ${i + 1}: il livello minimo è un intero da 1 a 1000.`;
    } else if (r.voce_id == null) return `Requisito ${i + 1}: scegli ${NOMI_GENERE[r.genere].toLowerCase()}.`;
  }
  return "";
}
export const requisitiDa = (righe: BozzaRequisito[]) =>
  righe.map((r) => (r.genere === "livello" ? { genere: r.genere, livello: intero(r.livello) as number } : { genere: r.genere, voce_id: r.voce_id }));

/** I membri per rango (dal rango di ordine più alto; senza rango in fondo), poi per nome. */
export function ordinaMembri(membri: Membro[], ranghi: Pick<Rango, "id" | "ordine">[]): Membro[] {
  const ord = new Map(ranghi.map((r) => [r.id, r.ordine]));
  const peso = (m: Membro) => (m.rango ? (ord.get(m.rango.id) ?? 0) : -Infinity);
  return [...membri].sort((a, b) => peso(b) - peso(a) || a.nome.localeCompare(b.nome, "it"));
}
/** «Aldric (PNG)». */
const NOMI_MEMBRO: Record<string, string> = { pg: "PG", npc: "PNG", creatura: "creatura" };
export const membroConTipo = (m: Pick<Membro, "nome" | "tipo">): string => `${m.nome} (${NOMI_MEMBRO[m.tipo] ?? m.tipo})`;
/** «3/10» o «3» senza limite. */
export const testoPosti = (n: number, max: number | null | undefined): string => (max ? `${n}/${max}` : String(n));

/* ---------------- reputazione ---------------- */
export const NOMI_BERSAGLIO: Record<string, string> = { npc: "PNG", png: "PNG", dio: "dio", organizzazione: "organizzazione", committente: "committente" };

/** «+5», «−3», «0». */
export const conSegno = (n: number): string => (n > 0 ? `+${n}` : n < 0 ? `−${Math.abs(n)}` : "0");

/** La fascia di un valore su una scala (come il server: l'ultima il cui inizio è sotto il valore, la prima se sta
 *  sotto a tutte). Solo per l'anteprima nel modulo della scala. */
export function fasciaDi(fasce: Fascia[], valore: number): string {
  const fs = [...fasce].sort((a, b) => a.da - b.da);
  if (!fs.length) return "";
  return [...fs].reverse().find((f) => valore >= f.da)?.nome ?? fs[0].nome;
}

/** Le fasce come si scrivono nel modulo. */
export interface BozzaFascia { nome: string; da: string }
/** Che cosa non va in una scala (D334); vuoto = si può mandare. */
export function erroreScala(portata: string, righe: BozzaFascia[]): string {
  const p = intero(portata);
  if (p == null || p < 1 || p > 1_000_000) return "La portata è un intero da 1 in su.";
  if (!righe.length) return "Una scala ha almeno una fascia.";
  const nomi = new Set<string>();
  const inizi = new Set<number>();
  for (const [i, r] of righe.entries()) {
    const nome = r.nome.trim().toLocaleLowerCase("it");
    const da = intero(r.da);
    if (!nome) return `Fascia ${i + 1}: dalle un nome.`;
    if (da == null) return `Fascia ${i + 1}: da quale valore comincia? (un intero)`;
    if (Math.abs(da) > p) return `La fascia «${r.nome.trim()}» comincia fuori dalla scala (±${p}).`;
    if (nomi.has(nome) || inizi.has(da)) return "Due fasce con lo stesso nome o lo stesso inizio.";
    nomi.add(nome);
    inizi.add(da);
  }
  return "";
}
export const fasceDa = (righe: BozzaFascia[]): Fascia[] =>
  righe.map((r) => ({ nome: r.nome.trim(), da: intero(r.da) as number })).sort((a, b) => a.da - b.da);

/** La rettifica del Master (D335): di quanto (non zero) o a quale valore; vuoto = va bene. */
export function erroreRettifica(modo: "delta" | "valore", numero: string): string {
  const n = intero(numero);
  if (n === null) return modo === "delta" ? "Di quanto cambia?" : "Quale valore?";
  if (n === undefined) return "La reputazione è un numero intero.";
  if (modo === "delta" && n === 0) return "Un cambio di zero non cambia niente.";
  return "";
}

const ORIGINI: Record<string, string> = { master: "rettifica", missione: "missione", innesco: "innesco" };
/** Una riga di storia: «Valeria: +5 → 12 (missione) — motivo». */
export function testoEventoReputazione(e: Pick<EventoReputazione, "bersaglio" | "delta" | "valore" | "motivo" | "origine">): string {
  return `${e.bersaglio.nome || "?"}: ${conSegno(e.delta)} → ${e.valore} (${ORIGINI[e.origine] ?? e.origine})${e.motivo ? ` — ${e.motivo}` : ""}`;
}

/** La chiave di un bersaglio nei menu: «npc:3», «dio:12», «organizzazione:7». */
export const chiaveBersaglio = (tipo: string, id: number | null | undefined): string => (id == null ? "" : `${tipo}:${id}`);
export function bersaglioDa(k: string): { tipo: TipoBersaglio; id: number } | null {
  const [t, n] = k.split(":");
  const id = Number(n);
  return (t === "npc" || t === "dio" || t === "organizzazione") && Number.isInteger(id) && id > 0 ? { tipo: t, id } : null;
}

/* ---------------- la reputazione come ricompensa di una missione (D335) ---------------- */
export interface RepMissione { verso: "committente" | TipoBersaglio | "regno" | "gruppo" | ""; bersaglio?: { id: number | null; nome?: string } | null; valore: number }
/** Come si scrive nel modulo: «committente» o una chiave di bersaglio; il valore con il segno. */
export interface BozzaRepMissione { verso: string; valore: string }
export const bozzaRepMissione = (r?: RepMissione): BozzaRepMissione => ({
  verso: !r ? "committente" : r.verso === "committente" ? "committente" : chiaveBersaglio(r.verso === "regno" || r.verso === "gruppo" ? "organizzazione" : r.verso, r.bersaglio?.id),
  valore: r ? String(r.valore) : "",
});
export function erroreRepMissione(righe: BozzaRepMissione[]): string {
  for (const [i, r] of righe.entries()) {
    if (r.verso !== "committente" && !bersaglioDa(r.verso)) return `Reputazione ${i + 1}: verso chi?`;
    const n = intero(r.valore);
    if (n == null || n === undefined || n === 0) return `Reputazione ${i + 1}: un intero diverso da zero (negativo la toglie).`;
  }
  return "";
}
export function repMissioneDa(righe: BozzaRepMissione[]): { verso: string; id?: number; valore: number }[] {
  return righe.map((r) => {
    const valore = intero(r.valore) as number;
    if (r.verso === "committente") return { verso: "committente", valore };
    const b = bersaglioDa(r.verso) as { tipo: TipoBersaglio; id: number };
    return { verso: b.tipo, id: b.id, valore };
  });
}
/** «+5 verso il committente», «−3 verso Valeria». */
export const testoRepMissione = (r: RepMissione): string =>
  `${conSegno(r.valore)} reputazione verso ${r.verso === "committente" ? "il committente" : r.bersaglio?.nome || "?"}`;

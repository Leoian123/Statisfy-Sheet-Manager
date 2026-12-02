// Le organizzazioni e la reputazione del PG per il giocatore (passo 2): solo ordine e testi di ciò che manda il server
// (fascia, portata, fascia successiva, rango). Nessuna regola qui: le fasce emergono dal valore sul server (D334).
import type { MembroOrganizzazione, OrganizzazionePg, ReputazionePg, TipoBersaglio } from "../api/organizzazioniGiocatore";

const fold = (s: string) => s.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();
const perNome = (a: string, b: string) => fold(a).localeCompare(fold(b), "it");
const num = (v: number) => Math.round(Math.abs(Number(v) || 0)).toLocaleString("it-IT");

/** Il valore con il segno («+7», «−3», «0»). */
export function testoValore(v: number): string {
  const x = Math.round(Number(v) || 0);
  return x === 0 ? "0" : `${x < 0 ? "−" : "+"}${num(x)}`;
}

/* ---------------------------------------------------------------- reputazione */

/** I gruppi della tab, in quest'ordine: prima le organizzazioni (regni, gilde, casati), poi i PNG, poi i dei. */
export const GRUPPI_REPUTAZIONE: { tipo: TipoBersaglio; titolo: string }[] = [
  { tipo: "organizzazione", titolo: "Organizzazioni" },
  { tipo: "npc", titolo: "PNG" },
  { tipo: "dio", titolo: "Dei" },
];

/** Le reputazioni divise per tipo di bersaglio (gruppi vuoti esclusi), ognuno per nome; un bersaglio di tipo ignoto
 * finisce in «Altro» in fondo, per non perderlo. */
export function gruppiReputazione(list: ReputazionePg[]): { titolo: string; righe: ReputazionePg[] }[] {
  const ordina = (xs: ReputazionePg[]) => [...xs].sort((a, b) => perNome(a.bersaglio.nome, b.bersaglio.nome) || a.id.localeCompare(b.id));
  const noti = new Set<string>(GRUPPI_REPUTAZIONE.map((g) => g.tipo));
  const out = GRUPPI_REPUTAZIONE.map((g) => ({ titolo: g.titolo, righe: ordina(list.filter((r) => r.bersaglio.tipo === g.tipo)) }));
  out.push({ titolo: "Altro", righe: ordina(list.filter((r) => !noti.has(r.bersaglio.tipo))) });
  return out.filter((g) => g.righe.length > 0);
}

/** Dove sta il valore sulla barra centrata sullo zero (percentuali), `null` senza una scala. */
export function barraReputazione(valore: number, portata: number): { left: number; width: number; positiva: boolean } | null {
  if (!(portata > 0)) return null;
  const v = Math.max(-portata, Math.min(portata, Number(valore) || 0));
  const width = (Math.abs(v) / portata) * 50;
  return { left: v >= 0 ? 50 : 50 - width, width, positiva: v >= 0 };
}

/** Il dettaglio al passaggio del mouse: verso chi, fascia e valore, la portata della scala, la fascia successiva. */
export function dettaglioReputazione(r: ReputazionePg): string {
  const righe = [`${r.bersaglio.nome || "—"}${r.scope ? ` (${r.scope})` : ""}`];
  if (!(r.portata > 0)) {
    righe.push(`Valore ${testoValore(r.valore)}`, "Nessuna scala per questo bersaglio: il valore non ha fasce.");
    return righe.join("\n");
  }
  righe.push(`${r.fascia || "Senza fascia"} · ${testoValore(r.valore)}`, `Scala da −${num(r.portata)} a +${num(r.portata)}`);
  const p = r.prossima_fascia;
  if (p) {
    const manca = p.da - Math.round(r.valore);
    righe.push(`Prossima fascia: ${p.nome} da ${testoValore(p.da)} (manca${manca === 1 ? "" : "no"} ${num(manca)})`);
  } else {
    righe.push("È la fascia più alta della scala.");
  }
  return righe.join("\n");
}

/* ---------------------------------------------------------------- organizzazioni */

const FLAG_PARTY = "viaggiano_insieme";
const FLAG_REGNO = "cittadinanza";

/** L'ordine di un'organizzazione: il party prima (con chi viaggia), poi le altre, poi i regni; le archiviate in fondo. */
function peso(o: OrganizzazionePg): number {
  const f = o.tipo?.flag ?? [];
  return (o.archiviata ? 10 : 0) + (f.includes(FLAG_PARTY) ? 0 : f.includes(FLAG_REGNO) ? 2 : 1);
}

export function ordinaOrganizzazioni(list: OrganizzazionePg[]): OrganizzazionePg[] {
  return [...list].sort((a, b) => peso(a) - peso(b) || perNome(a.tipo?.nome ?? "", b.tipo?.nome ?? "") || perNome(a.nome, b.nome) || a.id - b.id);
}

const ETICHETTA_MEMBRO: Record<string, string> = { npc: "PNG", creatura: "creatura" };

/** Un membro in una riga: «Marta (Arcialchimista, PNG)»; un PG senza rango è solo il nome. */
export function testoMembro(m: MembroOrganizzazione): string {
  const dentro = [m.rango?.nome, ETICHETTA_MEMBRO[m.tipo]].filter(Boolean).join(", ");
  return dentro ? `${m.nome} (${dentro})` : m.nome;
}

/** Ha qualcosa da aprire al clic (scelta 4280)? La descrizione, il capo o gli altri membri. */
export function haDettagli(o: OrganizzazionePg): boolean {
  return Boolean(o.descrizione?.trim() || o.capo || o.membri?.length);
}

/** Il dettaglio al passaggio del mouse: nome, tipo, rango; poi il capo e quanti altri membri (scelta 4280). Il
 * giocatore non vede storia né inneschi (ipotesi 7). */
export function dettaglioOrganizzazione(o: OrganizzazionePg): string {
  const righe = [
    `${o.nome}${o.archiviata ? " (archiviata)" : ""}`,
    `Tipo: ${o.tipo?.nome || "—"}`,
    o.rango ? `Rango: ${o.rango.nome}` : "Senza rango",
  ];
  if (o.capo) righe.push(`Capo: ${testoMembro(o.capo)}`);
  if (o.membri) righe.push(o.membri.length ? `Altri membri: ${o.membri.length}` : "Nessun altro membro");
  return righe.join("\n");
}

/** La forma compatta per la finestra di stato: «Lanterne di Valeria (Diplomatico)», le prime `max`, poi «+N». */
export function testoOrganizzazioniCompatto(list: OrganizzazionePg[], max = 2): { testo: string; altre: number } {
  const xs = ordinaOrganizzazioni(list);
  const testo = xs.slice(0, max).map((o) => (o.rango ? `${o.nome} (${o.rango.nome})` : o.nome)).join(" · ");
  return { testo, altre: Math.max(0, xs.length - max) };
}

// I regni sullo schermo del giocatore (passo 2): solo come si dicono le cose. Che cosa il giocatore sa di un regno, del
// suo dominio e dei suoi vassalli lo decide il server (D308, scelta 4120).
import { nomePortatore } from "./portatori.ts";
import type {
  ChiPubblico, Posizione, PossedimentoPg, Quota, RegnoPubblico, RelazionePubblica, VassalloPg,
} from "../api/regniPubblici";

const fold = (s: string) => s.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();

/** I regni che corrispondono alla ricerca (senza accenti né maiuscole): nome, forma di governo, culto, moneta. */
export function filtraRegni(list: RegnoPubblico[], q: string): RegnoPubblico[] {
  const t = fold(q.trim());
  if (!t) return list;
  return list.filter((r) => fold([r.nome, r.forma_governo?.nome, r.culto?.nome, r.moneta?.nome].filter(Boolean).join(" ")).includes(t));
}

/** D311, D323: «Baratto», la moneta del regno, o la moneta di conto quando il regno non ne ha una sua. */
export function testoMoneta(r: Pick<RegnoPubblico, "moneta" | "baratto" | "moneta_definita">): string {
  if (r.baratto) return "Baratto";
  if (!r.moneta) return "—";
  return r.moneta_definita ? r.moneta.nome : `${r.moneta.nome} (moneta di conto)`;
}

/** «Umano 60 · Elfo 40»: popoli o culti con la loro quota su cento. */
export const testoQuote = (list: Quota[]): string => (list.length ? list.map((x) => `${x.nome} ${x.quota}`).join(" · ") : "—");

const TIPI: Partial<Record<ChiPubblico["tipo"], string>> = { regno: "Regno", seggio: "Seggio" };

/** «Eric (PG)», «Re di Valeria (Seggio)»; «—» se non c'è nessuno. */
export const testoChi = (c: ChiPubblico | null | undefined): string => (c ? `${c.nome} (${TIPI[c.tipo] ?? nomePortatore(c.tipo)})` : "—");

/** «Continente occidentale · 4, 7», o «Senza posizione». */
export function testoPosizione(p: Posizione | null | undefined): string {
  if (!p) return "Senza posizione";
  return `${p.piano?.nome ?? "Piano sconosciuto"} · ${fmtN(p.x)}, ${fmtN(p.y)}`;
}

const fmtN = (v: number) => (Number.isInteger(v) ? String(v) : v.toLocaleString("it-IT", { maximumFractionDigits: 2 }));

/** Il dettaglio di un possedimento per il tooltip della sua riga: una voce per riga. */
export function dettaglioPossedimento(p: PossedimentoPg): string {
  const righe = [
    `${p.nome}${p.capitale ? " · capitale" : ""}`,
    p.tipo ? `Tipo: ${p.tipo.nome}` : null,
    p.contenitore ? `Dentro: ${p.contenitore.nome}` : null,
    p.amministratore ? `Amministra: ${testoChi(p.amministratore)}` : null,
    `Posizione: ${testoPosizione(p.posizione)}`,
    p.portata != null ? `Portata: ${fmtN(p.portata)}` : null,
    ...p.misure.map((m) => `${m.nome}: ${fmtN(m.valore)}`),
    p.descrizione || null,
  ];
  return righe.filter((x): x is string => !!x).join("\n");
}

/** Quanti vassalli ci sono lungo la catena (anche i vassalli dei vassalli). */
export const contaVassalli = (v: VassalloPg[]): number => v.reduce((n, x) => n + 1 + contaVassalli(x.vassalli), 0);

/** I vassalli lungo la catena, in profondità: [vassallo, livello]. */
export function vassalliPiatti(v: VassalloPg[], livello = 0): [VassalloPg, number][] {
  return v.flatMap((x): [VassalloPg, number][] => [[x, livello], ...vassalliPiatti(x.vassalli, livello + 1)]);
}

/** «Alleanza con Mysteria», visto dal regno `rid`. */
export function testoRelazione(x: RelazionePubblica, rid: number | null): string {
  const altro = x.regno?.id === rid ? x.altro : x.regno;
  return `${x.tipo?.nome ?? "Relazione"} con ${altro?.nome ?? "—"}`;
}

/** D489: un regno nascosto che il PG non conosce: il server lo manda come «????» senza id; non si apre. */
export const regnoIgnoto = (r: { id?: number | null; nascosto?: boolean } | null | undefined): boolean =>
  !!r && (r.nascosto === true || r.id == null);

/** L'id di un regno che si può aprire (null per un «????»). */
export const idApribile = (r: { id?: number | null; nascosto?: boolean } | null | undefined): number | null =>
  r && !regnoIgnoto(r) && typeof r.id === "number" ? r.id : null;

/** La chiave di una riga dell'elenco dei regni: l'id, o la posizione per i posti «????» (che non hanno id). */
export const chiaveRegno = (r: { id?: number | null }, i: number): string => (r.id != null ? `r${r.id}` : `ignoto-${i}`);

/** Un id positivo dalla query («?pg=3»), o null. */
export function idDaQuery(v: string | null): number | null {
  if (!v || !/^\d{1,15}$/.test(v)) return null;
  const n = Number(v);
  return n > 0 ? n : null;
}

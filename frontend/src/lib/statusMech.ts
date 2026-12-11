// Gli status nelle meccaniche, per id (D1, D4, D356): funzioni pure dell'editor delle meccaniche. Nella meccanica uno
// status è `voce:<id>` (azione, condizione, scaling, costo in stack, combo) oppure l'id (l'applicazione); il nome
// serve solo a mostrarlo e a cercarlo. Testate in tests/d356.test.ts.
import type { StatusMech } from "../api/mech.ts";
import type { Opzione } from "./scelta.ts";

export const PREFISSO = "voce:";
/** Gli status che l'editor conosce: `vocab.status.status` (chiave = l'id scritto come testo). */
export type CatalogoStatus = Record<string, StatusMech>;

/** Il riferimento di uno status nei campi `status` della meccanica: `voce:<id>`. */
export const rifStatus = (id: number | string): string => `${PREFISSO}${id}`;

/** L'id dello status indicato da un campo della meccanica (`voce:<id>`, l'id, oppure l'id scritto come testo);
 *  null = vuoto oppure un nome (scritto prima, non è un riferimento). */
export function idStatus(v: string | number | null | undefined): number | null {
  if (typeof v === "number") return Number.isInteger(v) ? v : null;
  const t = String(v ?? "").trim();
  const m = /^(?:voce:)?(\d{1,12})$/.exec(t);
  return m ? Number(m[1]) : null;
}

/** Il valore di un campo è un nome che non indica nessuno status del catalogo (da sostituire)? Vuoto = no. */
export function ignoto(cat: CatalogoStatus, v: string | number | null | undefined): boolean {
  if (v == null || String(v).trim() === "") return false;
  const id = idStatus(v);
  return id == null || !cat[String(id)];
}

/** Il nome da mostrare per un campo della meccanica: quello dello status del catalogo, altrimenti il testo com'è. */
export function nomeStatus(cat: CatalogoStatus | null | undefined, v: string | number | null | undefined): string {
  const id = idStatus(v);
  return (id != null && cat?.[String(id)]?.nome) || (v == null ? "" : String(v));
}

/** Il gruppo di uno status nei menu, per polarità (D466, D479: anche i neutri). */
export function gruppoStatus(s: Pick<StatusMech, "polarita">): string {
  return s.polarita === "buono" ? "Positivi" : s.polarita === "cattivo" ? "Negativi" : "Neutri";
}

/** Le opzioni del menu con ricerca: valore = l'id come testo, nome e altri nomi per cercare, raggruppati per polarità. Un
 *  abbozzo (D356) lo dice nel dettaglio. */
export function opzioniStatus(cat: CatalogoStatus): Opzione[] {
  const gruppo = gruppoStatus;
  return Object.values(cat)
    .slice()
    .sort((a, b) => gruppo(a).localeCompare(gruppo(b), "it") || a.nome.localeCompare(b.nome, "it"))
    .map((s) => ({
      value: String(s.id), nome: s.nome, gruppo: gruppo(s), alias: s.alias,
      dettaglio: [s.abbozzo ? "Abbozzo: da completare nel catalogo" : "", s.desc].filter(Boolean).join(" · ") || undefined,
    }));
}

/** Lo status appena creato al volo (D356) entra fra quelli che l'editor conosce: abbozzo, con nome e polarità. */
export function aggiungiAbbozzo(cat: CatalogoStatus, id: number, nome: string, polarita: StatusMech["polarita"]): CatalogoStatus {
  cat[String(id)] = { id, nome, polarita, desc: "", abbozzo: true };
  return cat;
}

/** Gli status conosciuti dal riepilogo compatto (components/mech/summary.ts), che non riceve il vocabolario: li
 *  registra chi carica il vocabolario. */
let noti: CatalogoStatus = {};
export function registraStatus(cat: CatalogoStatus | null | undefined): void {
  if (cat) noti = cat;
}
export const statusNoti = (): CatalogoStatus => noti;

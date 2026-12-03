// D368: le voci delle meccaniche per id (tipi di danno, statistiche, sfere, risorse, abilità citate, specie,
// etichette). Funzioni pure dell'editor delle meccaniche: la meccanica scrive il riferimento (la chiave del
// vocabolario, `voce:<id>` o il codice del motore), il nome serve solo a mostrarla e a cercarla. Un nome scritto prima
// (una bozza vecchia, un modello della Forgia) si riconosce per nome o altro nome; uno che il catalogo non ha resta
// visibile, segnato. Testate in tests/d368.test.ts.
import type { CatalogoVoci, VoceMech, VociMech } from "../api/mech.ts";
import { norm } from "./abilita.ts";
import type { Opzione } from "./scelta.ts";

/** Il prefisso di un'etichetta citata («dopo un'abilità con #etichetta»): `#voce:<id>`. */
export const CANCELLETTO = "#";

/** La chiave del vocabolario indicata da un valore della meccanica: la chiave stessa, oppure la voce che si chiama così
 *  (nome o altro nome, maiuscole e accenti a parte). "" = vuoto o sconosciuto. */
export function chiaveDi(cat: CatalogoVoci, v: string | null | undefined): string {
  const t = String(v ?? "").trim();
  if (!t) return "";
  if (cat[t]) return t;
  const n = norm(t.replace(/^#/, ""));
  const cit = t.startsWith(CANCELLETTO);
  for (const [k, e] of Object.entries(cat)) {
    if (cit !== k.startsWith(CANCELLETTO)) continue;
    if ([e.nome, ...(e.alias ?? [])].some((x) => norm(x.replace(/^#/, "")) === n)) return k;
  }
  return "";
}

/** Il valore è scritto ma non indica nessuna voce del vocabolario (da sostituire, o da creare)? */
export const fuoriCatalogo = (cat: CatalogoVoci, v: string | null | undefined): boolean =>
  String(v ?? "").trim() !== "" && !chiaveDi(cat, v);

/** Il nome da mostrare: quello della voce, altrimenti il valore com'è. */
export function nomeVoce(cat: CatalogoVoci | null | undefined, v: string | null | undefined): string {
  const k = cat ? chiaveDi(cat, v) : "";
  return (k && cat?.[k]?.nome) || String(v ?? "");
}

/** Le opzioni del menu con ricerca, nell'ordine dei gruppi come arrivano (poi per nome). Un abbozzo lo dice. */
export function opzioniVoci(cat: CatalogoVoci): Opzione[] {
  const gruppi = new Map<string, number>();
  for (const e of Object.values(cat)) if (!gruppi.has(e.gruppo ?? "")) gruppi.set(e.gruppo ?? "", gruppi.size);
  return Object.entries(cat)
    .sort(([, a], [, b]) => (gruppi.get(a.gruppo ?? "")! - gruppi.get(b.gruppo ?? "")!) || a.nome.localeCompare(b.nome, "it"))
    .map(([value, e]) => ({
      value, nome: e.nome, gruppo: e.gruppo, alias: e.alias,
      dettaglio: [e.abbozzo ? "Abbozzo: da completare nel catalogo" : "", e.desc ?? ""].filter(Boolean).join(" · ") || undefined,
    }));
}

/** Più vocabolari in uno, con il gruppo di chi lo dà (la statistica di «Modifica statistica»: di combattimento, del
 *  catalogo, un tipo di danno). */
export function unisci(...parti: [CatalogoVoci, string | undefined][]): CatalogoVoci {
  const out: CatalogoVoci = {};
  for (const [cat, gruppo] of parti) for (const [k, e] of Object.entries(cat)) out[k] ??= gruppo ? { ...e, gruppo } : e;
  return out;
}

/** Le abilità che una meccanica cita (dopo quale abilità, combo, fusione): quelle del catalogo, l'attacco base
 *  (`attacco`) e, con `#`, le etichette (`#voce:<id>`). */
export function citabili(voci: VociMech): CatalogoVoci {
  const out: CatalogoVoci = { ...voci.abilita };
  for (const [k, e] of Object.entries(voci.etichette)) out[CANCELLETTO + k] = { ...e, nome: CANCELLETTO + e.nome, gruppo: "Con l'etichetta" };
  return out;
}

/** La voce appena creata al volo (abbozzo) entra nel vocabolario già caricato. */
export function aggiungiVoce(cat: CatalogoVoci, rif: string, nome: string, gruppo?: string): CatalogoVoci {
  cat[rif] = { nome, abbozzo: true, ...(gruppo ? { gruppo } : {}) };
  return cat;
}

/** Il riferimento di una voce del catalogo per id. */
export const rifVoce = (id: number): string => `voce:${id}`;

/** Le voci note al riepilogo compatto (components/mech/summary.ts), che non riceve il vocabolario: le registra chi lo
 *  carica (l'editor, `MechField.loadVocab`). Prima che arrivino il riepilogo mostra il riferimento. */
let note: Partial<VociMech> = {};
export function registraVoci(voci: VociMech | null | undefined): void {
  if (voci) note = voci;
}
export const vociNote = (): Partial<VociMech> => note;
/** Il nome di una voce registrata, del tipo indicato (`#` per un'etichetta citata). */
export function nomeNoto(tipo: keyof VociMech, v: string | null | undefined): string {
  const t = String(v ?? "");
  if (t.startsWith(CANCELLETTO)) return CANCELLETTO + nomeVoce(note.etichette, t.slice(1));
  return nomeVoce(note[tipo] as CatalogoVoci | undefined, t);
}
export type { VoceMech };

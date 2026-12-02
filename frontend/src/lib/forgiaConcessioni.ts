// D357: ciò che i wizard Classe, Razza e Titolo della Forgia concedono si sceglie dal catalogo, per id (abilità,
// lingue, oggetti), con la ricerca e «+ Crea» al volo. Funzioni pure: le opzioni di ogni campo e i nomi da mostrare.
// Le voci create al volo restano nella bozza (`_nuove`) finché la Forgia non rilegge il catalogo. Nessuna regola di
// gioco: che cosa diventa una concessione lo decide il server (app/classi, razze, titoli `da_forgia`).
// Testate in tests/forgia_d357.test.ts.
import type { Opzione } from "./scelta.ts";

/** Che cosa sceglie un campo: un'abilità (creata al volo come passiva o attiva), una lingua (una skill della
 *  categoria «Lingua»), un oggetto. */
export type CosaConcessa = "passiva" | "attiva" | "lingua" | "oggetto";

export interface ConcedibiliForgia {
  abilita: { id: number; nome: string; tipo: string; archiviata: boolean; lingua: boolean }[];
  oggetti: { id: number; nome: string; archiviata: boolean }[];
  lingua: number | null;
}

/** Una voce creata al volo in questa bozza: il nome serve finché la Forgia non rilegge il catalogo. */
export interface VoceNuova { id: number; nome: string; cosa: CosaConcessa }

const GRUPPO_TIPO: Record<string, string> = { passiva: "Passive", attiva: "Attive", skill: "Skill", incantesimo: "Incantesimi", miracolo: "Miracoli" };
const eOggetto = (c: CosaConcessa) => c === "oggetto";

/** Le opzioni di un campo, per id (`value` = l'id come testo). Le archiviate no, salvo `scelte` (gli id già nella
 *  bozza, che si mostrano comunque). Le voci create al volo che il catalogo non porta ancora stanno in testa. */
export function opzioniConcesse(cat: ConcedibiliForgia | undefined, cosa: CosaConcessa, nuove: VoceNuova[] = [],
                                scelte: number[] = []): Opzione[] {
  const tiene = (x: { id: number; archiviata: boolean }) => !x.archiviata || scelte.includes(x.id);
  const base: Opzione[] = !cat ? []
    : eOggetto(cosa)
      ? cat.oggetti.filter(tiene).map((o) => ({ value: String(o.id), nome: o.nome }))
      : cat.abilita.filter((a) => tiene(a) && (cosa !== "lingua" || a.lingua))
        .map((a) => ({ value: String(a.id), nome: a.nome, gruppo: cosa === "lingua" ? undefined : GRUPPO_TIPO[a.tipo] ?? a.tipo }));
  const viste = new Set(base.map((o) => o.value));
  const extra = nuove.filter((n) => eOggetto(n.cosa) === eOggetto(cosa) && (cosa !== "lingua" || n.cosa === "lingua") && !viste.has(String(n.id)))
    .map((n) => ({ value: String(n.id), nome: n.nome, gruppo: eOggetto(cosa) || cosa === "lingua" ? undefined : "Nuove" }));
  return [...extra, ...base];
}

/** Il nome di una voce indicata per id: dal catalogo o fra quelle create al volo; "" se non si trova. */
export function nomeConcesso(cat: ConcedibiliForgia | undefined, id: unknown, nuove: VoceNuova[] = []): string {
  const n = Number(id);
  if (!Number.isInteger(n) || n <= 0) return "";
  return cat?.abilita.find((a) => a.id === n)?.nome ?? cat?.oggetti.find((o) => o.id === n)?.nome
    ?? nuove.find((x) => x.id === n)?.nome ?? "";
}

/** Gli id di un elenco della bozza (interi positivi, senza doppioni). */
export function idsDi(v: unknown): number[] {
  const out: number[] = [];
  for (const x of Array.isArray(v) ? v : []) {
    const n = Number(x);
    if (Number.isInteger(n) && n > 0 && !out.includes(n)) out.push(n);
  }
  return out;
}

/** Che cosa crea «+ Crea» in quel campo, come lo dice il menu. */
export function etichettaCrea(cosa: CosaConcessa, testo: string): string {
  return cosa === "oggetto" ? `+ Crea l'oggetto «${testo}»` : cosa === "lingua" ? `+ Crea la lingua «${testo}»` : `+ Crea l'abilità ${cosa} «${testo}»`;
}

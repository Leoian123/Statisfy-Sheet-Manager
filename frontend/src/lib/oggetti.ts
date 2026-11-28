// Gli oggetti nell'editor del catalogo: funzioni pure (testi delle righe, slot ↔ testo, percorsi delle categorie).
// Nessuna regola di gioco: ciò che è valido lo decide il server. Ogni riferimento è un id.
import type { CategoriaOggetto, DefinizioneOggetto } from "../api/oggetti.ts";
import type { SlotDef, SlotKey } from "../api/types.ts";

/** Le alternative di slot come testo: «manoPrincipale+manoSecondaria» oppure «anello1 | anello2». */
export function slotTesto(alt: SlotKey[][], defs: SlotDef[] = []): string {
  const nome = (k: SlotKey) => defs.find((d) => d.key === k)?.label ?? k;
  return alt.map((a) => a.map(nome).join(" + ")).join(" oppure ");
}

/** Le alternative scelte nell'editor, una riga per alternativa con gli slot spuntati; le righe vuote non contano. */
export function alternativeDa(righe: SlotKey[][]): SlotKey[][] {
  return righe.filter((r) => r.length > 0);
}

/** Tutte le categorie sopra `id`, per ogni via (D160): un antenato comune si conta una volta. */
export function antenati(id: number, categorie: CategoriaOggetto[]): Set<number> {
  const per = new Map(categorie.map((c) => [c.id, c]));
  const visti = new Set<number>();
  const coda = [...(per.get(id)?.genitori ?? [])];
  while (coda.length) {
    const g = coda.pop()!;
    if (visti.has(g)) continue;
    visti.add(g);
    coda.push(...(per.get(g)?.genitori ?? []));
  }
  return visti;
}

/** Le categorie che si possono scegliere come genitori di `id`: non sé stessa né una sua discendente (niente cicli). */
export function genitoriPossibili(id: number | null, categorie: CategoriaOggetto[]): CategoriaOggetto[] {
  if (id == null) return categorie.filter((c) => !c.archiviata);
  return categorie.filter((c) => !c.archiviata && c.id !== id && !antenati(c.id, categorie).has(id));
}

/** «Armi › Armi magiche»: il nome con il primo percorso verso una radice, per distinguere nomi simili. */
export function percorso(id: number, categorie: CategoriaOggetto[]): string {
  const per = new Map(categorie.map((c) => [c.id, c]));
  const nomi: string[] = [];
  let cur = per.get(id);
  const visti = new Set<number>();
  while (cur && !visti.has(cur.id)) {
    visti.add(cur.id);
    nomi.unshift(cur.nome);
    cur = cur.genitori.length ? per.get(cur.genitori[0]) : undefined;
  }
  return nomi.join(" › ");
}

const nf = (v: number) => (Math.round(v * 100) / 100).toLocaleString("it-IT");

/** «Livello 70 · DEX 300», vuoto se l'oggetto non chiede nulla. */
export function requisitiTesto(o: DefinizioneOggetto): string {
  return [o.livello_richiesto != null ? `Livello ${o.livello_richiesto}` : "", ...o.requisiti.map((r) => `${r.codice} ${nf(r.valore)}`)]
    .filter(Boolean).join(" · ");
}

export function dettaglioOggetto(o: DefinizioneOggetto, categorie: CategoriaOggetto[], slot: SlotDef[] = []): string {
  const req = requisitiTesto(o);
  return [
    o.nome + (o.archiviata ? " (archiviato)" : ""), o.descrizione,
    o.categorie.length ? `Categorie: ${o.categorie.map((c) => percorso(c, categorie)).join(", ")}` : "",
    o.slot.length ? `Si indossa: ${slotTesto(o.slot, slot)}` : "",
    req ? `Requisiti: ${req}` : "",
    [o.valore != null ? `Valore ${nf(o.valore)} corone` : "", o.peso != null ? `${nf(o.peso)} kg` : "",
      o.durabilita_max != null ? `Durabilità ${o.durabilita_max}` : "", o.impilabile ? "si impila" : ""].filter(Boolean).join(" · "),
    `${o.copie} ${o.copie === 1 ? "copia" : "copie"}`,
  ].filter(Boolean).join("\n");
}

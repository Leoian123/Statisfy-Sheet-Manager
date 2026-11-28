// Gli oggetti nell'editor del catalogo: funzioni pure (testi delle righe, slot ↔ testo, percorsi delle categorie).
// Nessuna regola di gioco: ciò che è valido lo decide il server. Ogni riferimento è un id.
import type { CategoriaOggetto, DefinizioneOggetto } from "../api/oggetti.ts";
import type { IstanzaOggetto, SlotDef, SlotKey } from "../api/types.ts";

// ---------------------------------------------------------------- le copie di un portatore (pacchetto B)

/** Gli slot occupati dalle copie indossate, con l'istanza che li occupa (uno slot, un'istanza: D163). */
export function slotOccupati(oggetti: IstanzaOggetto[]): Map<SlotKey, IstanzaOggetto> {
  const out = new Map<SlotKey, IstanzaOggetto>();
  for (const x of oggetti) for (const s of x.indossata) out.set(s, x);
  return out;
}

/** L'alternativa (da 1) in cui indossarla senza togliere nulla: la prima con tutti gli slot liberi; altrimenti la
 *  prima (quello che toglie lo dice il server). null se l'oggetto non si indossa. */
export function alternativaLibera(x: IstanzaOggetto, oggetti: IstanzaOggetto[]): number | null {
  const alt = x.slot ?? [];
  if (!alt.length) return null;
  const occ = slotOccupati(oggetti.filter((o) => o.id !== x.id));
  const i = alt.findIndex((a) => a.every((s) => !occ.has(s)));
  return i >= 0 ? i + 1 : 1;
}

/** Le copie che indossarla in quell'alternativa toglierebbe di dosso (per dirlo prima del gesto). */
export function tolteIndossando(x: IstanzaOggetto, alternativa: number, oggetti: IstanzaOggetto[]): IstanzaOggetto[] {
  const voluti = new Set(x.slot?.[alternativa - 1] ?? []);
  return oggetti.filter((o) => o.id !== x.id && o.indossata.some((s) => voluti.has(s)));
}

/** D10, D30: i requisiti non raggiunti da leggere, «Livello 3 / 5 · STR 12 / 15»; "" se li raggiunge tutti. Non
 *  vietano nulla: si mostrano soltanto. */
export function requisitiMancantiTesto(x: IstanzaOggetto): string {
  return (x.requisiti_mancanti ?? []).map((r) => `${r.codice} ${nf(r.attuale)} / ${nf(r.richiesto)}`).join(" · ");
}

/** Il dettaglio di una copia, da leggere passandoci sopra. */
export function dettaglioIstanza(x: IstanzaOggetto, slot: SlotDef[] = []): string {
  const req = requisitiMancantiTesto(x);
  return [
    x.descrizione,
    x.slot?.length ? `Si indossa: ${slotTesto(x.slot, slot)}` : "",
    x.indossata.length ? `Indossato: ${slotTesto([x.indossata], slot)}` : "",
    req ? `Requisiti non raggiunti (non vietano nulla): ${req}` : "",
    ...(x.concede ?? []).map((t) => `Dà: ${t}`),
    x.uso ? `Uso: ${x.uso.nome}${x.uso.consuma ? " · consuma 1" : ""} · ${x.uso.vale_se === "indossato" ? "da indossato" : "anche dalla borsa"}` : "",
    x.peso != null ? `Peso ${nf(x.peso)} kg` : "",
    x.valore != null ? `Valore ${nf(x.valore)} corone` : "",
    x.durabilita != null ? `Durabilità ${x.durabilita}${x.durabilita_max != null ? ` / ${x.durabilita_max}` : ""}` : "",
    x.archiviato ? "Archiviato nel catalogo" : "",
  ].filter(Boolean).join("\n");
}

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

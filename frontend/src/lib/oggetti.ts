// Gli oggetti nell'editor del catalogo: funzioni pure (testi delle righe, slot ↔ testo, percorsi delle categorie).
// Nessuna regola di gioco: ciò che è valido lo decide il server. Ogni riferimento è un id.
import { TIPI_PORTATORE, type Portatore, type TipoPortatore } from "./portatori.ts";
import type { CategoriaOggetto as CategoriaPiena, ComportamentiCorpo, DefinizioneOggetto } from "../api/oggetti.ts";
import { bozzaConcDa, righeConcDa, senzaId } from "./titoli.ts";
import type { IstanzaOggetto, SlotDef, SlotKey } from "../api/types.ts";

/** Ciò che queste funzioni leggono di una categoria: basta anche quella della Forgia (`ForgeOggetti`). */
type CategoriaOggetto = Pick<CategoriaPiena, "id" | "nome" | "genitori" | "archiviata">;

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
  return i >= 0 ? i + 1 : null;
}

/** Le copie che indossarla in quell'alternativa toglierebbe di dosso (per dirlo prima del gesto). */
export function tolteIndossando(x: IstanzaOggetto, alternativa: number, oggetti: IstanzaOggetto[]): IstanzaOggetto[] {
  const voluti = new Set(x.slot?.[alternativa - 1] ?? []);
  return oggetti.filter((o) => o.id !== x.id && o.indossata.some((s) => voluti.has(s)));
}

/** D649: i requisiti non raggiunti da leggere, «Livello 3 / 5 · STR 12 / 15»; "" se li raggiunge tutti. Finché ne manca
 *  uno l'oggetto non si indossa. */
export function requisitiMancantiTesto(x: IstanzaOggetto): string {
  return (x.requisiti_mancanti ?? []).map((r) => `${r.codice} ${nf(r.attuale)} / ${nf(r.richiesto)}`).join(" · ");
}

/** D649: quanto contano i requisiti per chi porta la copia e perché, «Esente dai requisiti: Dono = 0»; "" se contano per intero. */
export function quotaRequisitiTesto(x: IstanzaOggetto): string {
  const q = x.requisiti_quota;
  if (!q) return "";
  return `${q.valore === 0 ? "Esente dai requisiti" : `Quota dei requisiti ${nf(q.valore)}%`}${q.perche.length ? `: ${q.perche.join(", ")}` : ""}`;
}

/** Il dettaglio di una copia, da leggere passandoci sopra (pacchetti B e C). */
/** «Mangiare · fa 175 · consuma 1 · anche dalla borsa»: `fa` è il numero fisso dell'uso (D506), che la bravura di chi lo ha fatto cambia (D694). */
export function testoUso(u: { nome: string; grado?: number | null; valore?: number | null; consuma: boolean; vale_se: string | null }): string {
  return [u.nome, u.grado != null ? `grado ${u.grado}` : "", u.valore != null ? `fa ${nf(u.valore)}` : "", u.consuma ? "consuma 1" : "",
    u.vale_se === "indossato" ? "da indossato" : "anche dalla borsa"].filter(Boolean).join(" · ");
}

export function occultaDa(modo: "tutti" | "lettura" | "nessuno", n: string): number | null | undefined {
  if (modo === "tutti") return 0;
  if (modo === "nessuno") return null;
  const v = Number(n.trim());
  return n.trim() && Number.isInteger(v) && v >= 1 ? v : undefined;
}
/** D714: chi si accorge di uno status messo su una copia, come lo legge il Master. */
export const testoOcculta = (s: { occulta?: number | null; vista?: boolean }): string =>
  s.occulta === 0 ? "lo vedono tutti" : `${s.occulta == null ? "non lo vede nessuno" : `se ne accorge chi ha Lettura ${s.occulta}`}${s.vista ? " · chi ce l'ha lo vede" : " · chi ce l'ha non lo sa"}`;

/** «Veleno × 3»: quanti accumuli, se più d'uno. */
export const nomeStatus = (s: { nome: string; stack: number }): string => (s.stack > 1 ? `${s.nome} × ${s.stack}` : s.nome);
/** «18 / 30», «Rotto»: quanto regge ancora (D716); vuoto se non si consuma. */
export const testoDurabilita = (x: Pick<IstanzaOggetto, "rotta" | "durabilita" | "durabilita_max">): string =>
  x.rotta ? "Rotto: finché non lo si aggiusta non si usa e non dà niente" : x.durabilita == null ? "" : `${x.durabilita} / ${x.durabilita_max}`;

export function dettaglioIstanza(x: IstanzaOggetto, slot: SlotDef[] = []): string {
  const req = requisitiMancantiTesto(x);
  return [
    x.nome + (x.quantita > 1 ? ` ×${x.quantita}` : ""), x.descrizione,
    x.opera?.qualita ? `Qualità: ${x.opera.qualita.nome}` : "",
    x.slot?.length ? `Si indossa: ${slotTesto(x.slot, slot)}` : "",
    x.indossata.length ? `Indossato: ${slotTesto([x.indossata], slot)}` : "",
    req ? `Non si può equipaggiare: ${req}` : "",
    quotaRequisitiTesto(x),
    ...(x.concede ?? []).map((t) => `Dà: ${t}`),
    ...(x.status ?? []).filter((s) => !s.usura).map((s) => `Ha sopra: ${nomeStatus(s)}`),
    x.uso ? `Uso: ${testoUso(x.uso)}` : "",
    x.peso != null ? `Peso ${nf(x.peso)} kg` : "",
    x.valore != null ? `Valore ${nf(x.valore)} corone` : "",
    testoDurabilita(x) ? `Durabilità: ${testoDurabilita(x)}` : "",
    x.archiviato ? "Archiviato nel catalogo" : "",
    `Copia n. ${x.id}`,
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
export function genitoriPossibili<C extends CategoriaOggetto>(id: number | null, categorie: C[]): C[] {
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
    o.uso ? `Uso: ${testoUso(o.uso)}` : "",
    `${o.copie} ${o.copie === 1 ? "copia" : "copie"}`,
  ].filter(Boolean).join("\n");
}

// ---------------------------------------------------------------- pacchetto C: albero, filtri, istanze

/** La categoria e tutte quelle sotto di lei, per ogni via (D160). */
export function discendenti(id: number, categorie: CategoriaOggetto[]): Set<number> {
  const figli = new Map<number, number[]>();
  for (const c of categorie) for (const g of c.genitori) figli.set(g, [...(figli.get(g) ?? []), c.id]);
  const visti = new Set<number>();
  const coda = [id];
  while (coda.length) {
    const x = coda.pop()!;
    if (visti.has(x)) continue;
    visti.add(x);
    coda.push(...(figli.get(x) ?? []));
  }
  return visti;
}

/** Una riga dell'albero delle categorie: `chiave` è unica (la via), `anche` = gli altri genitori. */
export interface RigaAlbero<C extends CategoriaOggetto = CategoriaOggetto> { cat: C; livello: number; chiave: string; figli: number; anche: string[] }

/** L'albero delle categorie da mostrare: una categoria con più genitori compare sotto ciascuno, alla pari (D160,
 *  scelta 3001 degli oggetti). Senza `archiviate` le archiviate non ci sono, e chi stava solo sotto di loro sale fra le radici.
 *  Ordine alfabetico a ogni livello. Un ciclo (che il server non ammette) non fa girare all'infinito. */
export function albero<C extends CategoriaOggetto>(categorie: C[], archiviate = false): RigaAlbero<C>[] {
  const visibili = categorie.filter((c) => archiviate || !c.archiviata);
  const per = new Map(visibili.map((c) => [c.id, c]));
  const nome = (a: CategoriaOggetto, b: CategoriaOggetto) => a.nome.localeCompare(b.nome, "it");
  const figli = new Map<number, C[]>();
  for (const c of visibili) for (const g of c.genitori) if (per.has(g)) figli.set(g, [...(figli.get(g) ?? []), c]);
  const out: RigaAlbero<C>[] = [];
  const giu = (c: C, livello: number, via: number[], da: number | null) => {
    const sotto = (figli.get(c.id) ?? []).slice().sort(nome);
    const anche = c.genitori.filter((g) => g !== da && per.has(g)).map((g) => per.get(g)!.nome);
    out.push({ cat: c, livello, chiave: [...via, c.id].join("/"), figli: sotto.length, anche });
    for (const f of sotto) if (!via.includes(f.id) && f.id !== c.id) giu(f, livello + 1, [...via, c.id], c.id);
  };
  for (const r of visibili.filter((c) => !c.genitori.some((g) => per.has(g))).sort(nome)) giu(r, 0, [], null);
  return out;
}

/** Le categorie per una tendina, rientrate come nell'albero, ciascuna una volta sola (alla sua prima via). */
export function opzioniCategorie(categorie: CategoriaOggetto[], archiviate = false): { id: number; label: string }[] {
  const viste = new Set<number>();
  const out: { id: number; label: string }[] = [];
  for (const r of albero(categorie, archiviate)) {
    if (viste.has(r.cat.id)) continue;
    viste.add(r.cat.id);
    out.push({ id: r.cat.id, label: `${"  ".repeat(r.livello)}${r.cat.nome}` });
  }
  return out;
}

/** Le definizioni in `categoria` o in una sua sotto categoria (null = tutte). Classifica soltanto (D159). */
export function inCategoria<T extends Pick<DefinizioneOggetto, "categorie">>(oggetti: T[], categoria: number | null, categorie: CategoriaOggetto[]): T[] {
  if (categoria == null) return oggetti;
  const sotto = discendenti(categoria, categorie);
  return oggetti.filter((o) => o.categorie.some((c) => sotto.has(c)));
}

/** D174: il grado più alto a cui un oggetto esegue il suo uso (app/oggetti.GRADO_USO_MAX). */
export const GRADO_USO_MAX = 99;

/** Il grado dell'uso scritto nell'editor (D174): vuoto → null (vale 1); un intero da 1 a GRADO_USO_MAX → quello;
 *  altrimenti undefined (non valido). */
export function gradoUso(testo: string): number | null | undefined {
  const t = testo.trim();
  if (!t) return null;
  return quantita(t, GRADO_USO_MAX) ?? undefined;
}

/** Una quantità scritta: intero da 1 a `max`, altrimenti null. */
export function quantita(testo: string, max: number): number | null {
  const t = testo.trim();
  if (!/^\d+$/.test(t)) return null;
  const n = Number(t);
  return n >= 1 && n <= max ? n : null;
}

/** I portatori fra cui scegliere, in ordine di tipo, senza quello da cui l'oggetto parte. */
export function altriPortatori(tutti: Partial<Record<TipoPortatore, { id: number; nome: string }[]>>,
                               escluso?: { tipo: TipoPortatore; id: number }): Portatore[] {
  return TIPI_PORTATORE.flatMap((tipo) => (tutti[tipo] ?? [])
    .filter((p) => !(escluso && escluso.tipo === tipo && escluso.id === p.id)).map((p) => ({ tipo, id: p.id, nome: p.nome })));
}

export const chiavePortatore = (p: { tipo: TipoPortatore; id: number }) => `${p.tipo}:${p.id}`;
export function daChiave(k: string): { tipo: TipoPortatore; id: number } | null {
  const m = /^(pg|npc|creatura):(\d+)$/.exec(k);
  return m ? { tipo: m[1] as TipoPortatore, id: Number(m[2]) } : null;
}

/** D166: cariche e ricarica dal modulo; un testo = perché non vanno. Ricarica in ore (anche decimali), mandata in secondi. */
export function caricheUso(cariche: string, ricaricaOre: string): { cariche: number | null; ricarica_s: number | null } | string {
  const c = cariche.trim(), r = ricaricaOre.trim().replace(",", ".");
  if (!c) return r ? "Uso: la ricarica vale solo con le cariche." : { cariche: null, ricarica_s: null };
  if (!/^\d+$/.test(c) || Number(c) < 1) return "Uso: le cariche sono un intero da 1 in su, oppure vuote.";
  if (!r) return { cariche: Number(c), ricarica_s: null };
  const ore = Number(r);
  if (!Number.isFinite(ore) || ore * 3600 < 1) return "Uso: la ricarica è un numero di ore maggiore di zero, oppure vuota.";
  return { cariche: Number(c), ricarica_s: Math.round(ore * 3600) };
}

/** Ciò che un oggetto fa (statistiche, concessioni, uso) come lo si manda per un'altra definizione: è la seconda
 *  chiamata di «Duplica» (piano B), dopo la creazione della copia. Le righe di partenza non portano il loro id. */
export function comportamentiDi(o: DefinizioneOggetto): ComportamentiCorpo {
  const u = o.uso;
  return {
    statistiche: (o.statistiche ?? []).map((r) => ({ statistica_id: r.statistica_id, valore: r.valore, vincolata: r.vincolata, ...(r.vale_se ? { vale_se: r.vale_se } : {}) })),
    concessioni: righeConcDa((o.concessioni ?? []).map(bozzaConcDa).map(senzaId)),
    uso: u ? { abilita_id: u.abilita_id, grado: u.grado ?? null, consuma: u.consuma, vale_se: u.vale_se, cariche: u.cariche ?? null, ricarica_s: u.ricarica_s ?? null,
      valore: u.valore ?? null, costo: !!u.costo } : null,
  };
}

// ---------------------------------------------------------------- dalla rarità (D456, D457)

/** Il segnaposto di un campo che, non scritto, vale ciò che dice la rarità (D427): «dalla rarità: 15–30»; senza
 *  rarità (o se la rarità non lo dice) il testo di sempre. */
export function dallaRarita(o: Pick<DefinizioneOggetto, "effettivi" | "dalla_regola"> | null | undefined,
                            campo: "valore" | "arma", vuoto: string): string {
  if (!o?.dalla_regola?.includes(campo) || !o.effettivi) return vuoto;
  const v = o.effettivi[campo];
  if (v == null) return vuoto;
  const n = (x: number) => String(x).replace(".", ",");
  return "dalla rarità: " + (Array.isArray(v) ? (v[0] === v[1] ? n(v[0]) : `${n(v[0])}–${n(v[1])}`) : n(v));
}

// Il paradigma scelto all'uso (D10): con quale nodo dell'albero il personaggio esegue un'abilità.
// Qui c'è solo ciò che serve a scegliere e a mostrare: le regole le verifica il server (app/uso.py) e i gradi
// arrivano già calcolati. Più nodi dello stesso albero si combinano solo se ciascuno è padroneggiato.
import type { ParadigmNode, ParadigmTree } from "../api/scontri";

/** La chiave con cui il combattente conta ricarica e usi di un'abilità (D86): è dell'abilità, non dell'istanza, e
 *  arriva dal server (`uso`). Ciò che non viene dal catalogo non la porta: vale la sua chiave di sempre. */
export const chiaveUso = (a: { id: string; uso?: string }): string => a.uso ?? a.id;

/** Il nome dell'abilità che ha quella chiave d'uso, senza ciò che distingue l'istanza («Dardo Arcano», non «Dardo
 *  Arcano (2ª istanza)»: la ricarica è di tutte). La chiave stessa se il combattente non ha un'abilità così. */
export function nomeDiUso(abilita: { id: string; uso?: string; nome: string; tipo?: string }[], chiave: string): string {
  const a = abilita.find((x) => chiaveUso(x) === chiave && x.tipo !== "passiva");
  return a ? a.nome.replace(/ \((\d+ª istanza|personale(, \d+ª istanza)?)\)$/, "") : chiave;
}

/** I nodi che valgono se il giocatore non sceglie: per ogni albero il suo predefinito. */
export function nodiPredefiniti(alberi: ParadigmTree[] | undefined): number[] {
  return (alberi ?? []).flatMap((t) => t.predefinito);
}

/** I nodi scelti che appartengono a quell'albero; se non ce ne sono, il suo predefinito. */
export function nodiDi(albero: ParadigmTree, scelti: number[]): number[] {
  const miei = scelti.filter((id) => albero.nodi.some((n) => n.id === id));
  return miei.length ? miei : albero.predefinito;
}

/** Le abilità distinte fra i nodi scelti: più istanze della stessa abilità (D62) contano una volta sola, perché il
 *  loro grado è già uno solo. */
function abilitaScelte(albero: ParadigmTree, scelti: number[]): ParadigmNode[] {
  const miei = nodiDi(albero, scelti);
  const viste = new Map<number, ParadigmNode>();
  for (const n of albero.nodi) if (miei.includes(n.id) && !viste.has(n.abilita_id)) viste.set(n.abilita_id, n);
  return [...viste.values()];
}

/** Il grado con cui si usa quell'albero: quello dell'abilità del nodo scelto, o la somma delle abilità combinate. */
export function gradoDi(albero: ParadigmTree, scelti: number[]): number {
  return abilitaScelte(albero, scelti).reduce((s, n) => s + n.grado, 0);
}

/** Quel nodo si può aggiungere a quelli già scelti nel suo albero? Solo se lui e gli altri sono padroneggiati.
 *  Un'altra istanza di un'abilità già scelta non è una combinazione: si può sempre affiancare (D62). */
export function combinabile(albero: ParadigmTree, scelti: number[], nodo: ParadigmNode): boolean {
  const scelte = abilitaScelte(albero, scelti);
  if (scelte.some((n) => n.abilita_id === nodo.abilita_id)) return scelte.length > 0;
  return nodo.padroneggiato && scelte.length > 0 && scelte.every((n) => n.padroneggiato);
}

/** Come si chiama un nodo quando il personaggio ha più istanze della stessa abilità: «Spada (2ª)». */
export function nomeNodo(n: ParadigmNode): string {
  if (n.concessa) return `${n.nome} (concessa)`;  // D81: il livello concesso da una fonte, accanto alle istanze sue
  return (n.istanze ?? 1) > 1 ? `${n.nome} (${n.istanza_n}ª)` : n.nome;
}

/** Tocca un nodo: se si può combinare con quelli già scelti si aggiunge, altrimenti li sostituisce. Toccando un nodo
 *  già scelto lo si toglie (e se non ne resta nessuno torna il predefinito). Gli altri alberi non cambiano. */
export function toccaNodo(alberi: ParadigmTree[], scelti: number[], id: number): number[] {
  const albero = alberi.find((t) => t.nodi.some((n) => n.id === id));
  if (!albero) return scelti;
  const nodo = albero.nodi.find((n) => n.id === id)!;
  const altrove = scelti.filter((x) => !albero.nodi.some((n) => n.id === x));
  const miei = nodiDi(albero, scelti);
  let nuovi: number[];
  if (miei.includes(id)) nuovi = miei.filter((x) => x !== id);
  else if (combinabile(albero, scelti, nodo)) nuovi = [...miei, id];
  else nuovi = [id];
  if (!nuovi.length) nuovi = albero.predefinito;
  return [...altrove, ...nuovi];
}

/** C'è qualcosa da scegliere o da leggere? Un albero di una sfera si mostra sempre (c'è il confronto con il livello
 *  di lancio); quello di una skill solo se ha più di un nodo. */
export function paradigmaDaMostrare(alberi: ParadigmTree[] | undefined): boolean {
  return (alberi ?? []).some((t) => t.sfera_id != null || t.nodi.length > 1);
}

/** Una riga per albero: «Vis: Vis + Vis: Fisica quantica (grado 20)», «Aqua: non studiata (grado 0)». */
export function paradigmaTesto(alberi: ParadigmTree[] | undefined, scelti: number[]): string[] {
  return (alberi ?? []).filter((t) => t.sfera_id != null || t.nodi.length > 1).map((t) => {
    const miei = nodiDi(t, scelti);
    const nomi = [...new Set(t.nodi.filter((n) => miei.includes(n.id)).map((n) => n.nome))];
    const chi = nomi.length ? nomi.join(" + ") : "non studiata";
    return `${t.sfera ? `${t.sfera}: ` : ""}${chi} (grado ${gradoDi(t, scelti)})`;
  });
}

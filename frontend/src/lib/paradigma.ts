// Il paradigma scelto all'uso (D10): con quale nodo dell'albero il personaggio esegue un'abilità.
// Qui c'è solo ciò che serve a scegliere e a mostrare: le regole le verifica il server (app/uso.py) e i gradi
// arrivano già calcolati. Più nodi dello stesso albero si combinano solo se ciascuno è padroneggiato.
import type { ParadigmNode, ParadigmTree } from "../api/scontri";

/** I nodi che valgono se il giocatore non sceglie: per ogni albero il suo predefinito. */
export function nodiPredefiniti(alberi: ParadigmTree[] | undefined): number[] {
  return (alberi ?? []).flatMap((t) => t.predefinito);
}

/** I nodi scelti che appartengono a quell'albero; se non ce ne sono, il suo predefinito. */
export function nodiDi(albero: ParadigmTree, scelti: number[]): number[] {
  const miei = scelti.filter((id) => albero.nodi.some((n) => n.id === id));
  return miei.length ? miei : albero.predefinito;
}

/** Il grado con cui si usa quell'albero: quello del nodo scelto, o la somma dei nodi combinati. */
export function gradoDi(albero: ParadigmTree, scelti: number[]): number {
  const miei = nodiDi(albero, scelti);
  return albero.nodi.filter((n) => miei.includes(n.id)).reduce((s, n) => s + n.grado, 0);
}

/** Quel nodo si può aggiungere a quelli già scelti nel suo albero? Solo se lui e gli altri sono padroneggiati. */
export function combinabile(albero: ParadigmTree, scelti: number[], nodo: ParadigmNode): boolean {
  const miei = nodiDi(albero, scelti);
  return nodo.padroneggiato && miei.length > 0
    && albero.nodi.filter((n) => miei.includes(n.id)).every((n) => n.padroneggiato);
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
    const nomi = t.nodi.filter((n) => miei.includes(n.id)).map((n) => n.nome);
    const chi = nomi.length ? nomi.join(" + ") : "non studiata";
    return `${t.sfera ? `${t.sfera}: ` : ""}${chi} (grado ${gradoDi(t, scelti)})`;
  });
}

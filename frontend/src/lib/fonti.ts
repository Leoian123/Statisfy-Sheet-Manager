// D515 (blocco 2): le funzioni pure dell'editor delle concessioni di una fonte del mondo e di «Proponi un ramo».
import type { ContenutoRamo } from "../api/fonti";
import type { Concedibili } from "../api/titoli";

/** Le skill da cui un ramo può derivare (D20), in ordine di nome; senza le archiviate. */
export function madriDelRamo(cat: Concedibili): { id: number; nome: string }[] {
  return cat.abilita.filter((a) => a.tipo === "skill" && !a.archiviata)
    .map((a) => ({ id: a.id, nome: a.nome }))
    .sort((a, b) => a.nome.localeCompare(b.nome, "it"));
}

/** Che cosa manca al ramo prima di proporlo; vuoto = si propone. */
export function erroreRamo(r: ContenutoRamo): string {
  const nome = r.nome.trim();
  if (nome.length < 2) return "Dai un nome al ramo (almeno due lettere).";
  if (nome.length > 120) return "Il nome del ramo è al più di 120 lettere.";
  if (r.concessione.grado != null && !(Number.isInteger(r.concessione.grado) && r.concessione.grado >= 1))
    return "Il grado di partenza è un intero da 1 in su, oppure vuoto (I).";
  return "";
}

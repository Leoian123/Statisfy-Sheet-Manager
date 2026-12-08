// D515 (blocco 2): le funzioni pure dell'editor delle concessioni di una fonte del mondo e di «Proponi un ramo».
import type { ContenutoRamo, VocabolarioRami } from "../api/fonti";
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

const GRADI_ROMANI = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"];

/** Una richiesta `ramo` (D515, blocco 3) come si legge in Richieste: la skill madre, il nome, la descrizione, la
 *  categoria, la fonte e la concessione, con i nomi accanto agli id (dal vocabolario dei rami). */
export function righeRamo(c: ContenutoRamo, voc: VocabolarioRami | null): [string, string][] {
  const madre = voc?.skill.find((s) => s.deriva_da_id === c.deriva_da_id);
  const cat = c.categoria_id == null ? null : voc?.categorie.find((k) => k.categoria_id === c.categoria_id);
  const tipo = voc?.tipi_fonte.find((t) => t.tipo === c.fonte?.tipo);
  const fonte = voc?.fonti.find((f) => f.tipo === c.fonte?.tipo && f.id === c.fonte?.id);
  const k = c.concessione ?? { vincolata: null, grado: null, vale_se: null, limite_consegne: null };
  const vincolata = k.vincolata ?? tipo?.vincolata_proposta ?? null;
  const stato = k.vale_se ? tipo?.stati.find((x) => x.vale_se === k.vale_se)?.nome ?? k.vale_se : tipo?.stati[0]?.nome;
  const grado = k.grado ? GRADI_ROMANI[k.grado - 1] ?? String(k.grado) : "I";
  return [
    ["Skill madre", madre ? madre.nome : `abilità ${c.deriva_da_id}`],
    ["Ramo", c.nome],
    ["Descrizione", c.descrizione?.trim() || "— (nasce come abbozzo)"],
    ["Categoria", c.categoria_id == null ? "quella della madre" : cat?.nome ?? `categoria ${c.categoria_id}`],
    ["Fonte", `${tipo?.nome ?? c.fonte?.tipo ?? "?"} · ${fonte?.nome ?? `id ${c.fonte?.id}`}`],
    ["Concessione", [`al grado ${grado}`, stato ?? "",
                     vincolata == null ? "" : vincolata ? "finché ha la fonte" : "una volta, e resta",
                     k.limite_consegne ? `al massimo ${k.limite_consegne} volte per personaggio` : ""].filter(Boolean).join(", ")],
  ];
}

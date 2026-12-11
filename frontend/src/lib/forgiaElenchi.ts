// D535: le categorie delle skill e gli elenchi del mondo nei wizard della Forgia: voci del catalogo, indicate per id.
// Funzioni pure, testate in tests/forgiaElenchi.test.ts.
import type { Draft, ForgeKind, ForgeMeta } from "../api/forge";
import { norm } from "./abilita.ts";

type Voce = { id: number; nome: string; descrizione: string; archiviata: boolean };
type Elenchi = Pick<ForgeMeta, "elenchi" | "categorie_skill">;

/** Le opzioni di un elenco: le voci non archiviate, più quella già scelta; «—» finché non si è scelto. Di una voce
 *  si legge il testo esteso (la descrizione), se c'è. */
export function opzioniElenco(voci: Voce[], scelto: unknown): { v: string; l: string }[] {
  const s = String(scelto ?? "");
  const out = voci.filter((x) => !x.archiviata || String(x.id) === s).map((x) => ({ v: String(x.id), l: x.descrizione || x.nome }));
  return out.some((o) => o.v === s) ? out : [{ v: s, l: "—" }, ...out];
}

/** L'id della prima voce di un elenco, per una bozza nuova; "" se l'elenco è vuoto. */
export const primaVoce = (voci: Voce[]): number | "" => voci.find((x) => !x.archiviata)?.id ?? "";

export const nomeVoce = (voci: Voce[], id: unknown): string => voci.find((x) => String(x.id) === String(id ?? ""))?.nome ?? "";

const perNome = (voci: Voce[], nome: unknown) => {
  const n = norm(String(nome ?? ""));
  return n ? voci.find((x) => norm(x.nome) === n)?.id : undefined;
};
const manca = (v: unknown) => v === undefined || v === null || v === "";

/** Una bozza scritta prima di D535 (il tipo di skill, il metodo, l'ambiente e il rapporto fra razze come testo) con gli
 *  id delle voci che hanno quel nome; ciò che non è nessuna voce resta da scegliere. La bozza già a posto torna uguale. */
export function aggiornaBozza(kind: ForgeKind, d: Draft, meta: Elenchi): Draft {
  const e = meta.elenchi;
  if (kind === "skills") {
    const cat = manca(d.categoria_id) && !manca(d.type) ? meta.categorie_skill.find((c) => c.nomi.includes(norm(String(d.type))))?.id : undefined;
    const met = manca(d.metodo_id) ? perNome(e.modo_acquisizione, d.method) : undefined;
    return cat === undefined && met === undefined ? d
      : { ...d, ...(cat !== undefined ? { categoria_id: cat } : {}), ...(met !== undefined ? { metodo_id: met } : {}) };
  }
  if (kind === "encounters") {
    const amb = manca(d.ambiente_id) ? perNome(e.ambiente, d.env) : undefined;
    return amb === undefined ? d : { ...d, ambiente_id: amb };
  }
  if (kind === "races" && Array.isArray(d.rel)) {
    const rel = (d.rel as Draft[]).map((r) => {
      const id = manca(r.rapporto_id) ? perNome(e.rapporto_razze, r.rel) : undefined;
      return id === undefined ? r : { ...r, rapporto_id: id };
    });
    return rel.some((r, i) => r !== d.rel[i]) ? { ...d, rel } : d;
  }
  return d;
}

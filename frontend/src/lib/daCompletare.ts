// D360: l'elenco unico «Da completare» del Master (Mondo → Catalogo → Da completare). Funzioni pure: dove si apre
// ogni riga (l'editor del suo tipo, con `?voce=<id>` dove l'editor sa aprire una voce dall'indirizzo) e il filtro.
// Le righe le dà il server (GET /api/catalogo/da-completare, app/da_completare.py). Testate in tests/forgia_d357.test.ts.
import type { Risposte } from "../api/generated/tipi";
import { norm } from "./abilita.ts";

export type RigaDaCompletare = Risposte["RigaDaCompletare"];

/** La sezione del catalogo che apre ogni tipo di voce (Mondo → Catalogo → <sezione>). */
const SEZIONE: Record<string, string> = {
  statistica: "statistiche", risorsa: "risorse", contesto: "risorse", sfera: "magia", dio: "magia", dominio: "magia",
  status: "status", titolo: "titoli", talento: "talenti", classe: "classi", razza: "razze", oggetto: "oggetti",
  categoria_oggetto: "categorie-oggetti", creatura: "bestiario", etichetta: "etichette", dotazione: "dotazioni",
  ambiente: "elenchi", categoria_bottino: "elenchi", modo_acquisizione: "elenchi", rapporto_razze: "elenchi",
  voce_guadagno: "guadagno", qualita: "qualita", pezzo: "pezzi", progetto: "progetti",
};
/** I tipi che hanno una pagina loro, fuori dal catalogo. */
const PAGINA: Record<string, string> = {
  categoria_skill: "/master/abilita", regno: "/master/regni", forma_governo: "/master/regni", tipo_possedimento: "/master/regni",
  tipo_relazione: "/master/regni", legge_successione: "/master/regni", misura: "/master/regni", piano: "/master/regni",
  tipo_organizzazione: "/master/organizzazioni", tipo_legame: "/legami",
};

/** Dove si apre la riga; null se il tipo non ha un editor (la riga resta da leggere). */
export function indirizzoRiga(r: RigaDaCompletare): string | null {
  if (r.tipo === "esemplare") return r.pg_id != null ? `/personaggi/${r.pg_id}?tab=pet` : null;
  if (r.tipo === "abilita") return `/master/abilita?voce=${r.id}`;
  const s = SEZIONE[r.tipo];
  if (s) return `/master/catalogo/${s}?voce=${r.id}${r.tipo === "dio" || r.tipo === "dominio" ? "&vista=dei" : ""}`;
  return PAGINA[r.tipo] ?? null;
}

/** Le righe che corrispondono al testo (nome, tipo, motivo) e al tipo scelto ("" = tutti). */
export function filtraRighe(righe: RigaDaCompletare[], testo: string, tipo: string): RigaDaCompletare[] {
  const t = norm(testo);
  return righe.filter((r) => (!tipo || r.tipo_nome === tipo) && (!t || [r.nome, r.tipo_nome, r.motivo].some((x) => norm(x).includes(t))));
}

/** I tipi presenti, con quante righe, nell'ordine in cui compaiono. */
export function tipiPresenti(righe: RigaDaCompletare[]): { tipo: string; n: number }[] {
  const out = new Map<string, number>();
  for (const r of righe) out.set(r.tipo_nome, (out.get(r.tipo_nome) ?? 0) + 1);
  return [...out].map(([tipo, n]) => ({ tipo, n }));
}

/** L'id della voce da aprire scritto nell'indirizzo (`?voce=12`), o null. */
export function voceDaRicerca(search: string): number | null {
  const v = Number(new URLSearchParams(search).get("voce"));
  return Number.isInteger(v) && v > 0 ? v : null;
}

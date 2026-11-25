// Classi e razze (passo 11): funzioni pure degli editor, della scheda e della richiesta `voce_catalogo`. Nessuna
// regola di gioco: che cosa una classe o una razza fa ai numeri lo calcola il server. Testate in tests/classi.test.ts.
import type { ClasseDef, ClassePosseduta, ContenutoVoce, ContestoVoce, RazzaDef, TipoVoce } from "../api/classi.ts";
import { bonusDi, bonusTesti } from "./titoli.ts";

const norm = (s: string) => s.normalize("NFKD").replace(/[̀-ͯ]/g, "").replace(/\s+/g, " ").trim().toLowerCase();

/** Le classi che possono essere la madre di `id`: tutte tranne lei e le sue specializzazioni (niente cicli). Le
 *  archiviate non si propongono, tranne quella che è già la madre. */
export function possibiliMadri(lista: ClasseDef[], id: number | null, attuale: number | null = null): ClasseDef[] {
  const perId = new Map(lista.map((k) => [k.id, k]));
  const discende = (k: ClasseDef): boolean => {
    const visti = new Set<number>();
    for (let cur: ClasseDef | undefined = k; cur && !visti.has(cur.id); cur = cur.parent_id != null ? perId.get(cur.parent_id) : undefined) {
      if (cur.id === id) return true;
      visti.add(cur.id);
    }
    return false;
  };
  return lista.filter((k) => (id == null || !discende(k)) && (!k.archiviata || k.id === attuale));
}

/** Il dettaglio di una classe del catalogo, da leggere passandoci sopra. */
export function dettaglioClasse(k: ClasseDef, nomiFlag: Record<string, string> = {}): string {
  const flag = (xs: string[]) => xs.map((f) => nomiFlag[f] ?? f).join(" · ");
  return [
    `${k.nome}${k.archiviata ? " (archiviata)" : k.abbozzo ? " (abbozzo: da completare)" : ""}`,
    k.descrizione,
    k.madre ? `Specializzazione di ${k.madre}: ne eredita le concessioni vincolate` : "",
    `Rarità: ${k.rarita_nome || "non definita"}`,
    k.flags.length ? flag(k.flags) : "",
    k.equip_iniziale.length ? `Equipaggiamento iniziale: ${k.equip_iniziale.map((e) => e.name).join(", ")}` : "",
    bonusDi(k.concessioni).length ? `Ai numeri: ${bonusTesti(k.concessioni).join(" · ")}` : "",
    k.concessioni.length ? `Concede: ${k.concessioni.map((c) => c.testo).join(" · ")}` : "",
    ereditatiTesto(k, nomiFlag),
    k.possessori.length ? `La hanno: ${k.possessori.map((p) => p.nome).join(", ")}` : "",
  ].filter(Boolean).join("\n");
}

/** Ciò che una classe ha perché lo hanno le sue madri; "" se non eredita nulla. */
export function ereditatiTesto(k: ClasseDef, nomiFlag: Record<string, string> = {}): string {
  const e = k.ereditati;
  const pezzi = [
    ...e.flags.map((f) => nomiFlag[f] ?? f),
    ...e.concessioni.map((c) => c.testo),
  ];
  return pezzi.length ? `Dalle classi madri: ${pezzi.join(" · ")}` : "";
}

export function dettaglioRazza(r: RazzaDef): string {
  return [
    `${r.nome}${r.archiviata ? " (archiviata)" : r.abbozzo ? " (abbozzo: da completare)" : ""}`,
    r.descrizione,
    r.alias.length ? `Altri nomi: ${r.alias.join(", ")}` : "",
    bonusDi(r.concessioni).length ? `Ai numeri: ${bonusTesti(r.concessioni).join(" · ")}` : "",
    r.concessioni.length ? `Concede: ${r.concessioni.map((c) => c.testo).join(" · ")}` : "",
    r.possessori.length ? `Sono di questa razza: ${r.possessori.map((p) => p.nome).join(", ")}` : "",
  ].filter(Boolean).join("\n");
}

/** Una voce fra cui scegliere, con i suoi altri nomi. */
export interface Scelta { id: number; nome: string; alias?: string[]; archiviata?: boolean }

/** Che cosa indica un testo scritto nel campo «scegli o crea»: una voce che c'è già (per nome o altro nome, senza
 *  badare a maiuscole e accenti) oppure una voce nuova con quel nome. Vuoto = niente. È solo ciò che la schermata
 *  mostra prima di mandare: il nome diventa una voce sul server. */
export function riconosci(testo: string, scelte: Scelta[]): { id: number; nome: string } | { nuovo: string } | null {
  const t = testo.replace(/\s+/g, " ").trim();
  if (!t) return null;
  const n = norm(t);
  const c = scelte.find((s) => norm(s.nome) === n || (s.alias ?? []).some((a) => norm(a) === n));
  return c ? { id: c.id, nome: c.nome } : { nuovo: t };
}

/** Perché una classe non si può dare a quel personaggio; "" = si può. */
export function motivoNonDareClasse(k: { id: number; archiviata?: boolean }, possedute: Pick<ClassePosseduta, "classe_id">[]): string {
  if (k.archiviata) return "Archiviata: riportala nel catalogo prima di darla.";
  if (possedute.some((p) => p.classe_id === k.id)) return "La ha già.";
  return "";
}

/** La riga di una classe acquisita: «Guerriero · dal livello 1 · attuale». */
export function rigaClasse(k: ClassePosseduta): string {
  return [k.madre ? `specializzazione di ${k.madre}` : "", `ottenuta al livello ${k.livello_ottenuta}`, k.rarita_nome,
          k.attuale ? "classe attuale" : ""].filter(Boolean).join(" · ");
}

/* ---------- La richiesta `voce_catalogo` ---------- */
export const NOME_TIPO: Record<TipoVoce, string> = { classe: "Classe", razza: "Razza" };

/** Il modulo con cui il Master ritocca una richiesta prima di accettarla: la collega a una voce che c'è già oppure
 *  cambia nome, descrizione e classe madre della voce da creare. */
export interface ModuloVoce { via: "nuova" | "esistente"; voceId: number | null; nome: string; descrizione: string; parentId: number | null }

export function moduloVoceDa(c: ContenutoVoce): ModuloVoce {
  return { via: c.voce_id != null ? "esistente" : "nuova", voceId: c.voce_id ?? null, nome: c.nome ?? "",
           descrizione: c.descrizione ?? "", parentId: c.parent_id ?? null };
}

export function erroreModuloVoce(m: ModuloVoce, c: ContenutoVoce, ctx: ContestoVoce | null): string {
  if (m.via === "esistente") {
    if (m.voceId == null) return "Scegli la voce del catalogo a cui collegarla.";
    if (c.pg_id == null) return "Senza un personaggio non c'è nulla da collegare: rifiuta la richiesta, la voce c'è già.";
    return "";
  }
  if (!m.nome.trim()) return "Dai un nome alla voce.";
  if (ctx && riconosci(m.nome, ctx.voci) && "id" in (riconosci(m.nome, ctx.voci) as object))
    return "Una voce con questo nome c'è già: collegala, invece di crearla di nuovo.";
  return "";
}

/** Il contenuto finale di «accetta con modifiche»: lo stesso tipo e lo stesso personaggio, la voce come nel modulo. */
export function contenutoVoceFinale(c: ContenutoVoce, m: ModuloVoce): ContenutoVoce {
  const base = { tipo: c.tipo, pg_id: c.pg_id ?? null, ...(c.tipo === "classe" ? { livello: c.livello ?? null } : {}) };
  if (m.via === "esistente") return { ...base, voce_id: m.voceId };
  return { ...base, nome: m.nome.replace(/\s+/g, " ").trim(), descrizione: m.descrizione.trim(),
           ...(c.tipo === "classe" ? { parent_id: m.parentId } : {}) };
}

/** Che cosa è successo accettando la richiesta, da leggere. */
export function testoRisultatoVoce(r: unknown): string {
  const x = (r ?? {}) as { tipo?: TipoVoce; nome?: string; creata?: boolean; pg?: string | null; note?: string[] };
  if (!x.nome) return "";
  const cosa = x.tipo ? NOME_TIPO[x.tipo].toLowerCase() : "voce";
  return [`${x.creata ? "Nasce nel catalogo la" : "Vale la"} ${cosa} «${x.nome}»${x.pg ? `: ${x.pg} la riceve` : ""}.`, ...(x.note ?? [])].join(" ");
}

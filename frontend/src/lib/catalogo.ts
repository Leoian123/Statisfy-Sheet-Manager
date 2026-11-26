// Editor del catalogo: funzioni pure (filtri, testi delle righe, moduli ↔ richieste). Nessuna regola di gioco qui:
// ciò che è valido lo decide il server. Ogni riferimento a una voce è il suo id.
import type {
  ContestoDef, CreaturaDef, DioDef, FormulaCorpo, FormulaDef, Giudizio, RisorsaDef, SferaDef, StatisticaDef, StatusCat,
  SezStatus, TermineCorpo,
} from "../api/catalogo.ts";
import type { AbilitaDef } from "../api/abilita.ts";
import type { Modificatore } from "../api/modificatori.ts";
import { elencoAlias, norm, numero } from "./abilita.ts";

export { elencoAlias, norm, numero };

interface Voce { id: number; nome: string; alias: string[]; archiviata: boolean }

/** Le voci che passano la ricerca, in ordine alfabetico. `altro` = gli altri testi in cui cercare (codice, descrizione…). */
export function cerca<V extends Voce>(lista: V[], testo: string, archiviate: boolean, altro: (v: V) => (string | null | undefined)[] = () => []): V[] {
  const t = norm(testo);
  return lista
    .filter((v) => (archiviate || !v.archiviata) && (!t || [v.nome, ...v.alias, ...altro(v)].some((x) => norm(x ?? "").includes(t))))
    .sort((a, b) => norm(a.nome).localeCompare(norm(b.nome), "it"));
}

const num = (n: number) => n.toLocaleString("it-IT", { maximumFractionDigits: 4, useGrouping: false });
export const testoNumero = (n: number | null | undefined) => (n == null ? "" : num(n));

// ---------------------------------------------------------------- durate

export type Unita = "turni" | "secondi" | "minuti" | "ore" | "giorni";
const SECONDI: Record<Exclude<Unita, "turni">, number> = { secondi: 1, minuti: 60, ore: 3600, giorni: 86400 };
export const UNITA: Unita[] = ["turni", "secondi", "minuti", "ore", "giorni"];

/** Quanti secondi sono «3 turni», «2 ore»… null se il valore non è un intero positivo di secondi. */
export function secondiDi(valore: number | null, unita: Unita, turno = 6): number | null {
  if (valore == null || !Number.isFinite(valore) || valore <= 0) return null;
  const s = valore * (unita === "turni" ? turno : SECONDI[unita]);
  return Number.isInteger(s) ? s : null;
}

/** L'unità più grande che divide esattamente la durata: 18 s → 3 turni, 3600 s → 1 ora. `conTurni` falso per le
    durate che non si contano in turni (rigenerazioni, riposo). */
export function durataParti(secondi: number | null, turno = 6, conTurni = true): { valore: string; unita: Unita } {
  if (secondi == null) return { valore: "", unita: conTurni ? "turni" : "secondi" };
  for (const u of ["giorni", "ore", "minuti"] as const) {
    if (secondi % SECONDI[u] === 0) return { valore: String(secondi / SECONDI[u]), unita: u };
  }
  if (conTurni && secondi % turno === 0) return { valore: String(secondi / turno), unita: "turni" };
  return { valore: String(secondi), unita: "secondi" };
}

export function durataTesto(secondi: number | null, turno = 6, conTurni = true): string {
  if (secondi == null) return "finché non viene rimosso";
  const { valore, unita } = durataParti(secondi, turno, conTurni);
  const uno: Record<Unita, string> = { turni: "turno", secondi: "secondo", minuti: "minuto", ore: "ora", giorni: "giorno" };
  return `${valore} ${valore === "1" ? uno[unita] : unita}`;
}

// ---------------------------------------------------------------- formule (D9, D28)

/** Un termine nel modulo: `ref` = "s:<id statistica>" oppure "r:<id risorsa>" (il suo massimo). */
export interface TermineModulo { ref: string; molt: string; div: string }
export interface FormulaModulo { base: string; termini: TermineModulo[]; fonte: string }

export const formulaVuota = (base = "0"): FormulaModulo => ({ base, termini: [], fonte: "" });

export function formulaModulo(f: FormulaDef): FormulaModulo {
  return {
    base: testoNumero(f.base), fonte: f.fonte ?? "",
    termini: f.termini.map((t) => ({
      ref: t.risorsa_id != null ? `r:${t.risorsa_id}` : `s:${t.stat_id}`, molt: testoNumero(t.molt), div: testoNumero(t.div),
    })),
  };
}

/** Il primo problema della formula; "" se si può mandare. */
export function problemaFormula(m: FormulaModulo): string {
  const base = numero(m.base);
  if (base != null && !Number.isFinite(base)) return "La base della formula è un numero.";
  for (const t of m.termini) {
    if (!/^[sr]:\d+$/.test(t.ref)) return "Scegli la statistica o la risorsa di ogni termine.";
    const molt = numero(t.molt), div = numero(t.div);
    if (molt != null && !Number.isFinite(molt)) return "Il moltiplicatore di un termine è un numero.";
    if (div != null && (!Number.isFinite(div) || div === 0)) return "Il divisore di un termine è un numero diverso da zero.";
  }
  return "";
}

export function formulaCorpo(m: FormulaModulo): FormulaCorpo {
  const termini: TermineCorpo[] = m.termini.map((t) => {
    const id = Number(t.ref.slice(2));
    return { ...(t.ref.startsWith("r:") ? { risorsa_max_id: id } : { statistica_id: id }), moltiplicatore: numero(t.molt) ?? 1, divisore: numero(t.div) ?? 1 };
  });
  return { base: numero(m.base) ?? 0, termini, ...(m.fonte.trim() ? { fonte: m.fonte.trim() } : {}) };
}

/** «100 + VIT×15 + MP max / 4»: l'anteprima della formula mentre la si scrive. `nomi` = {ref: codice}. */
export function formulaTesto(m: FormulaModulo, nomi: Record<string, string>): string {
  const base = numero(m.base) ?? 0;
  const parti = base || !m.termini.length ? [num(Number.isFinite(base) ? base : 0)] : [];
  for (const t of m.termini) {
    const molt = numero(t.molt) ?? 1, div = numero(t.div) ?? 1;
    let s = nomi[t.ref] ? (t.ref.startsWith("r:") ? `${nomi[t.ref]} max` : nomi[t.ref]) : "?";
    if (molt !== 1) s += `×${num(molt)}`;
    if (div !== 1) s += ` / ${num(div)}`;
    parti.push(s);
  }
  return parti.join(" + ").replace(/\+ -/g, "− ").replace(/^-/, "−");
}

// ---------------------------------------------------------------- testi delle righe

const righe = (...r: (string | false | null | undefined)[]) => r.filter(Boolean).join("\n");
const altriNomi = (v: Voce) => v.alias.length > 0 && `Altri nomi: ${v.alias.join(", ")}`;
const archiviata = (v: Voce) => (v.archiviata ? " (archiviata)" : "");

export function dettaglioStatistica(s: StatisticaDef, flag: Record<string, string>): string {
  return righe(
    `${s.codice} — ${s.nome}${archiviata(s)}`, s.descrizione,
    s.di_sistema ? "Statistica di sistema: ogni scheda la ha, il codice non cambia." : "Statistica emergente.",
    ...s.flags.map((f) => flag[f] ?? f), altriNomi(s),
    `${s.portatori} ${s.portatori === 1 ? "scheda la ha" : "schede la hanno"}`,
  );
}

export function dettaglioRisorsa(r: RisorsaDef, contesti: ContestoDef[], turno = 6): string {
  const nome = (id: number) => contesti.find((c) => c.id === id)?.nome ?? "contesto";
  return righe(
    `${r.codice} — ${r.nome}${archiviata(r)}`, r.descrizione, `Massimo: ${r.max.testo}`,
    ...r.rigenerazioni.map((g) => `${nome(g.contesto_id)}: ${g.formula.testo} ogni ${durataTesto(g.ogni_secondi, turno, false)}`),
    r.rigenerazioni.length === 0 && "Non si rigenera in nessun contesto.",
    r.di_sistema ? "Risorsa di sistema: ogni PG la ha." : r.segue_statistica ? "La possiede chi ha la statistica della sua formula." : "La possiede chi la riceve dal Master.",
    r.aspetto === "tacche" && "Si mostra a tacche.", altriNomi(r),
  );
}

export function sottoContesto(c: ContestoDef, turno = 6): string {
  return [c.turno_scontro && "turno di scontro", c.riposo && `riposo (${durataTesto(c.riposo_secondi, turno, false)})`,
          `${c.regole} ${c.regole === 1 ? "regola" : "regole"}`].filter(Boolean).join(" · ");
}

/** Il giudizio che `s` dà della combinazione con la sfera `altra`: quello scritto, altrimenti il predefinito. */
export const giudizioDi = (s: SferaDef, altra: number): Giudizio => s.giudizi[String(altra)] ?? s.compat_predefinita;

export function dettaglioSfera(s: SferaDef, tutte: SferaDef[], nomiGiudizi: Record<string, string>): string {
  const per = (g: Giudizio) => tutte.filter((x) => x.id !== s.id && !x.archiviata && s.giudizi[String(x.id)] === g).map((x) => x.codice).join(", ");
  return righe(
    `${s.codice} — ${s.nome}${s.elemento ? ` (${s.elemento})` : ""}${archiviata(s)}`, s.campo, s.pura && "Sfera pura: +2 alla gravità del backlash.",
    `Con le altre: ${nomiGiudizi[s.compat_predefinita] ?? s.compat_predefinita}`,
    ...(["S", "W", "D", "N"] as Giudizio[]).filter((g) => g !== s.compat_predefinita && per(g)).map((g) => `${nomiGiudizi[g] ?? g} con ${per(g)}`),
    s.nota_compat, s.metamagia_nome && `Metamagia: ${s.metamagia_nome} — ${s.metamagia_testo}`, s.note_gradi && `Gradi: ${s.note_gradi}`,
    altriNomi(s),
  );
}

export function dettaglioDio(g: DioDef, nature: Record<string, string>): string {
  return righe(
    `${g.nome}${g.epiteto ? ` — ${g.epiteto}` : ""}${archiviata(g)}`, g.dominio ? `Dominio: ${g.dominio}${g.originario ? " (originario)" : ""}` : "Senza dominio",
    g.ambito, g.tono && `Tono: ${g.tono}`, g.affini.length > 0 && `Nature affini: ${g.affini.map((a) => nature[a] ?? a).join(", ")}`,
    ...g.voti.map((v) => `Voto: ${v}`), altriNomi(g),
  );
}

export function dettaglioCreatura(c: CreaturaDef): string {
  return righe(
    `${c.nome}${archiviata(c)}`, c.descrizione, c.abbozzo && "Abbozzo: è nata da un nome scritto in un incontro.",
    `Livello di base: ${c.livello_base ?? "non definito"} · Rarità: ${c.rarita_nome || "non definita"}`, altriNomi(c),
    `${c.esemplari} ${c.esemplari === 1 ? "esemplare" : "esemplari"}`,
  );
}

// ---------------------------------------------------------------- status

/** Gli status da cui `id` può derivare: tutti tranne lui e i suoi derivati (niente giri). Archiviati esclusi, salvo il genitore di adesso. */
export function possibiliGenitori(lista: StatusCat[], id: number | null, attuale: number | null = null): StatusCat[] {
  const figli = new Set<number>();
  if (id != null) {
    figli.add(id);
    for (let cambiato = true; cambiato;) {
      cambiato = false;
      for (const s of lista) {
        if (s.parent_id != null && figli.has(s.parent_id) && !figli.has(s.id)) { figli.add(s.id); cambiato = true; }
      }
    }
  }
  return lista.filter((s) => !figli.has(s.id) && (!s.archiviata || s.id === attuale))
    .sort((a, b) => norm(a.nome).localeCompare(norm(b.nome), "it"));
}

/** I flag che uno status riceve dal genitore indicato (e dai suoi antenati): l'editor li mostra, non li toglie. */
export function flagEreditati(lista: StatusCat[], parentId: number | null): string[] {
  const genitore = parentId == null ? null : lista.find((s) => s.id === parentId);
  return genitore ? genitore.flags : [];
}

export function sottoStatus(s: StatusCat, cat: SezStatus): string {
  const nome = (id: number | null) => cat.status.find((x) => x.id === id)?.nome ?? "?";
  return [
    s.parent_id != null && `deriva da ${nome(s.parent_id)}`,
    s.durata_suggerita_s != null ? durataTesto(s.durata_suggerita_s, cat.turno_secondi) : "perenne",
    s.stack_max != null && `max ${s.stack_max}`,
    s.soglia != null && s.diventa_id != null && `a ${s.soglia} → ${nome(s.diventa_id)}`,
  ].filter(Boolean).join(" · ");
}

/** D112: i comportamenti che lo status dà a chi lo porta, da leggere. Li ricompone il server dalle abilità passive
 *  che lo status concede (`comportamenti`); se il server non li manda si leggono dai flag di comportamento dello
 *  status, com'era prima. Sola lettura: un comportamento si aggiunge concedendo l'abilità passiva che lo porta. */
export function comportamentiStatus(s: Pick<StatusCat, "comportamenti" | "flags">, cat: Pick<SezStatus, "flags">): string[] {
  const testo = Object.fromEntries(cat.flags.map((f) => [f.key, f.testo]));
  if (s.comportamenti) {
    return s.comportamenti.map((c) => {
      if (typeof c === "string") return testo[c] ?? c;
      const chiave = c.v ?? c.key ?? "";
      return `${c.nome ?? c.testo ?? testo[chiave] ?? chiave}${c.abilita ? ` («${c.abilita}»)` : ""}`;
    }).filter(Boolean);
  }
  const di = new Set(cat.flags.filter((f) => f.modificatore).map((f) => f.key));
  return s.flags.filter((f) => di.has(f)).map((f) => testo[f] ?? f);
}

/** D112: ciò che lo status cambia ai numeri di chi lo porta, ricomposto dal server: le righe delle abilità passive
 *  che concede, sue e dei genitori. Sola lettura. */
export const numeriStatus = (s: Pick<StatusCat, "modificatori" | "modificatori_ereditati">): Modificatore[] =>
  [...(s.modificatori_ereditati ?? []), ...(s.modificatori ?? [])];

/** D112, il gesto «aggiungi un comportamento»: le abilità passive del catalogo che portano un comportamento, da
 *  concedere allo status. `nomi` = {chiave del comportamento: nome}; `gia` = le abilità che lo status concede già. */
export function passiveConComportamento(abilita: AbilitaDef[], nomi: Record<string, string>, gia: number[] = []): { id: number; nome: string; comportamenti: string }[] {
  return abilita.filter((a) => a.tipo === "passiva" && !a.archiviata && a.flags.length > 0 && !gia.includes(a.id))
    .map((a) => ({ id: a.id, nome: a.nome, comportamenti: a.flags.map((f) => nomi[f] ?? f).join(", ") }))
    .sort((a, b) => norm(a.comportamenti).localeCompare(norm(b.comportamenti), "it"));
}

export function dettaglioStatus(s: StatusCat, cat: SezStatus): string {
  const testo = Object.fromEntries(cat.flags.map((f) => [f.key, f.testo]));
  const tipo = cat.tipi_danno.find((t) => t.rif === s.tipo_danno);
  const basi = Object.entries(cat.basi).filter(([, id]) => id === s.id).map(([f]) => f);
  const di = new Set(cat.flags.filter((f) => f.modificatore).map((f) => f.key));
  const concede = [...(s.concessioni_ereditate ?? []), ...(s.concessioni ?? [])].map((c) => c.oggetto).filter(Boolean);
  const numeri = numeriStatus(s).map((m) => m.testo);
  return righe(
    `${s.nome} — ${s.polarita === "buono" ? "positivo" : "negativo"}${archiviata(s)}`, s.descrizione, sottoStatus(s, cat),
    s.categoria && `Categoria: ${s.categoria}`, !s.dispellabile && "Non si può dissolvere.",
    tipo && (tipo.rif === `voce:${s.id}` ? "È un tipo di danno: infligge un danno suo." : `Tipo di danno: ${tipo.nome}`),
    concede.length > 0 && `Concede: ${concede.join(", ")}`,
    // i comportamenti ricomposti dal server; se non li manda, i flag dello status li dicono già (riga sotto)
    ...(s.comportamenti ? comportamentiStatus(s, cat).map((c) => `• ${c}`) : []),
    numeri.length > 0 && `Ai numeri: ${numeri.join(" · ")}`,
    ...s.flags.filter((f) => !s.comportamenti || !di.has(f)).map((f) => `• ${testo[f] ?? f}${s.flags_propri.includes(f) ? "" : " (ereditato)"}`),
    basi.length > 0 && `È lo status che il motore usa per: ${basi.join(", ")}.`,
    cat.forma === s.id && "È lo status delle trasformazioni («Forma: …»).", altriNomi(s),
  );
}

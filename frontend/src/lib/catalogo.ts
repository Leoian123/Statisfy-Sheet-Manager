// Editor del catalogo: funzioni pure (filtri, testi delle righe, moduli ↔ richieste). Nessuna regola di gioco qui:
// ciò che è valido lo decide il server. Ogni riferimento a una voce è il suo id.
import { secondiUnita, turnoSecondi } from "./vocabolari.ts";
import { testoMostra } from "./visione.ts";
import type {
  Applicazione, ContestoDef, CreaturaDef, DioDef, ScalaSpecie, DominioDef, FormulaCorpo, FormulaDef, Giudizio, RisorsaDef, SferaDef, StatisticaDef, StatusCat,
  SezStatus, TermineCorpo,
} from "../api/catalogo.ts";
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
const SECONDI = (u: Exclude<Unita, "turni">): number => (u === "secondi" ? 1 : secondiUnita(u));
export const UNITA: Unita[] = ["turni", "secondi", "minuti", "ore", "giorni"];

/** Quanti secondi sono «3 turni», «2 ore»… null se il valore non è un intero positivo di secondi. */
export function secondiDi(valore: number | null, unita: Unita, turno = turnoSecondi()): number | null {
  if (valore == null || !Number.isFinite(valore) || valore <= 0) return null;
  const s = valore * (unita === "turni" ? turno : SECONDI(unita));
  return Number.isInteger(s) ? s : null;
}

/** L'unità più grande che divide esattamente la durata: 18 s → 3 turni, 3600 s → 1 ora. `conTurni` falso per le
    durate che non si contano in turni (rigenerazioni, riposo). */
export function durataParti(secondi: number | null, turno = turnoSecondi(), conTurni = true): { valore: string; unita: Unita } {
  if (secondi == null) return { valore: "", unita: conTurni ? "turni" : "secondi" };
  for (const u of ["giorni", "ore", "minuti"] as const) {
    if (secondi % SECONDI(u) === 0) return { valore: String(secondi / SECONDI(u)), unita: u };
  }
  if (conTurni && turno > 0 && secondi % turno === 0) return { valore: String(secondi / turno), unita: "turni" };
  return { valore: String(secondi), unita: "secondi" };
}

export function durataTesto(secondi: number | null, turno = turnoSecondi(), conTurni = true): string {
  if (secondi == null) return "finché non viene rimosso";
  const { valore, unita } = durataParti(secondi, turno, conTurni);
  const uno: Record<Unita, string> = { turni: "turno", secondi: "secondo", minuti: "minuto", ore: "ora", giorni: "giorno" };
  return `${valore} ${valore === "1" ? uno[unita] : unita}`;
}

// ---------------------------------------------------------------- l'applicazione di uno status (D4, D131)

/** I tipi di durata di un'applicazione nel modulo: a tempo, perenne, finché l'origine lo mantiene (D124), oppure la
    durata suggerita dello status che arriva (nessuna durata indicata). */
export type TipoDurata = "tempo" | "perenne" | "origine" | "suggerita";
export const TIPI_DURATA: { key: TipoDurata; label: string; title: string }[] = [
  { key: "tempo", label: "per…", title: "Per un tempo: scrivi quanto e in che unità" },
  { key: "perenne", label: "perenne", title: "Resta finché qualcuno non lo toglie" },
  { key: "origine", label: "finché l'origine lo mantiene", title: "Lo mantiene chi ha causato lo status che lo precede: il tempo non lo fa scadere" },
  { key: "suggerita", label: "durata suggerita", title: "La durata suggerita dallo status che arriva; se non ne ha, perenne" },
];
/** Una bozza dell'applicazione nel modulo: i numeri come li scrive il Master. */
export interface BozzaApplicazione {
  status_id: number | null; tipo: TipoDurata; durata: string; unita: Unita; stack: string; valore: string; probabilita: string;
}

/** Un'applicazione salvata (o nessuna) come bozza del modulo. */
export function bozzaApplicazione(a: Applicazione | null | undefined, turno = turnoSecondi()): BozzaApplicazione {
  const p = durataParti(a?.durata_s ?? null, turno);
  const tipo: TipoDurata = !a ? "tempo" : a.finche_origine ? "origine" : a.perenne ? "perenne" : a.durata_s == null ? "suggerita" : "tempo";
  return {
    status_id: a?.status_id ?? null, tipo, durata: p.valore, unita: p.unita, stack: a && a.stack !== 1 ? String(a.stack) : "",
    valore: a?.valore ? testoNumero(a.valore) : "", probabilita: a && a.probabilita !== 100 ? testoNumero(a.probabilita) : "",
  };
}

/** **D131: l'applicazione di uno status** dal modulo, la stessa forma di ogni veicolo (D4): lo status per id, la
    durata dei tre tipi (o la suggerita), stack, intensità, probabilità. I campi vuoti valgono come in ogni
    applicazione: uno stack, intensità 0, probabilità 100%. Nessuno status = null (niente, o ereditato dal genitore). */
export function applicazioneDa(b: BozzaApplicazione, turno = turnoSecondi(), cosa = "Alla scadenza applica"):
  { valore: Applicazione | null; errore: string | null } {
  if (b.status_id == null) return { valore: null, errore: null };
  const secondi = b.tipo === "tempo" ? secondiDi(numero(b.durata), b.unita, turno) : null;
  const stack = b.stack.trim() ? numero(b.stack) : 1;
  const valore = b.valore.trim() ? numero(b.valore) : 0;
  const probabilita = b.probabilita.trim() ? numero(b.probabilita) : 100;
  const errore = b.tipo === "tempo" && secondi == null ? `${cosa}: scrivi per quanto tempo (un numero maggiore di zero).`
    : stack == null || !Number.isInteger(stack) || stack < 1 || stack > 99 ? `${cosa}: gli stack sono un intero da 1 a 99, oppure vuoti.`
    : valore == null || !Number.isFinite(valore) || Math.abs(valore) > 1e9 ? `${cosa}: l'intensità è un numero, oppure vuota (0).`
    : probabilita == null || !Number.isFinite(probabilita) || probabilita <= 0 || probabilita > 100 ? `${cosa}: la probabilità è una percentuale maggiore di 0 e al più 100, oppure vuota (100%).`
    : null;
  if (errore) return { valore: null, errore };
  return {
    valore: { status_id: b.status_id, durata_s: secondi, perenne: b.tipo === "perenne", finche_origine: b.tipo === "origine",
              stack: stack!, valore: valore!, probabilita: probabilita! },
    errore: null,
  };
}

/** Un'applicazione detta a parole: «Sfortuna per 1 giorno», «Debolezza ×2 per 1 ora, intensità 20, 50% di probabilità». */
export function testoApplicazione(a: Applicazione & { nome?: string | null }, turno = turnoSecondi()): string {
  const durata = a.finche_origine ? "finché l'origine lo mantiene" : a.perenne ? "perenne"
    : a.durata_s == null ? "per la sua durata suggerita" : `per ${durataTesto(a.durata_s, turno)}`;
  return [`${a.nome ?? "?"}${a.stack > 1 ? ` ×${a.stack}` : ""} ${durata}`, a.valore ? `intensità ${testoNumero(a.valore)}` : "",
          a.probabilita < 100 ? `${testoNumero(a.probabilita)}% di probabilità` : ""].filter(Boolean).join(", ");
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

export function dettaglioRisorsa(r: RisorsaDef, contesti: ContestoDef[], turno = turnoSecondi()): string {
  const nome = (id: number) => contesti.find((c) => c.id === id)?.nome ?? "contesto";
  return righe(
    `${r.codice} — ${r.nome}${archiviata(r)}`, r.descrizione, `Massimo: ${r.max.testo}`,
    ...r.rigenerazioni.map((g) => `${nome(g.contesto_id)}: ${g.formula.testo} ogni ${durataTesto(g.ogni_secondi, turno, false)}`),
    r.rigenerazioni.length === 0 && "Non si rigenera in nessun contesto.",
    r.di_sistema ? "Risorsa di sistema: ogni PG la ha." : r.segue_statistica ? "La possiede chi ha la statistica della sua formula." : "La possiede chi la riceve dal Master.",
    r.aspetto === "tacche" && "Si mostra a tacche.", altriNomi(r),
  );
}

export function sottoContesto(c: ContestoDef, turno = turnoSecondi()): string {
  return [c.turno_scontro && "turno di scontro", c.riposo && `riposo (${durataTesto(c.riposo_secondi, turno, false)})`,
          `${c.regole} ${c.regole === 1 ? "regola" : "regole"}`].filter(Boolean).join(" · ");
}

/** Il giudizio che `s` dà della combinazione con la sfera `altra`: quello scritto, altrimenti il predefinito. */
export const giudizioDi = (s: SferaDef, altra: number): Giudizio => s.giudizi[String(altra)] ?? s.compat_predefinita;

export function dettaglioSfera(s: SferaDef, tutte: SferaDef[], nomiGiudizi: Record<string, string>): string {
  const per = (g: Giudizio) => tutte.filter((x) => x.id !== s.id && !x.archiviata && s.giudizi[String(x.id)] === g).map((x) => x.codice).join(", ");
  return righe(
    `${s.codice} — ${s.nome}${s.elemento ? ` (${s.elemento})` : ""}${archiviata(s)}`, s.campo, s.pura && "Sfera pura: un incantesimo che la usa ha più rischio di backlash (il peso è una regola della campagna).",
    `Con le altre: ${nomiGiudizi[s.compat_predefinita] ?? s.compat_predefinita}`,
    ...(["S", "W", "D", "N"] as Giudizio[]).filter((g) => g !== s.compat_predefinita && per(g)).map((g) => `${nomiGiudizi[g] ?? g} con ${per(g)}`),
    s.nota_compat, s.metamagia_nome && `Metamagia: ${s.metamagia_nome} — ${s.metamagia_testo}`, s.note_gradi && `Gradi: ${s.note_gradi}`,
    altriNomi(s),
  );
}

/** D155: è originario il dio il cui dominio non deriva da nessuno. Lo dice l'albero dei domini, non un campo del dio. */
export function originario(g: DioDef, domini: DominioDef[]): boolean {
  const d = domini.find((x) => x.id === g.dominio_id);
  return !!d && d.genitore_id == null;
}

/** D156: dio e dominio si archiviano separati. Archiviando (o ripristinando) l'uno, la domanda che propone al Master di
 *  fare lo stesso con l'altro; `null` quando l'altro è già com'è voluto (o il dominio non ha dio). */
export function propostaArchivio(cosa: "dio" | "dominio", id: number, archivia: boolean, dei: DioDef[], domini: DominioDef[]):
  { id: number; testo: string } | null {
  const dio = cosa === "dio" ? dei.find((g) => g.id === id) : dei.find((g) => g.dominio_id === id);
  const dom = dio ? domini.find((d) => d.id === dio.dominio_id) : undefined;
  if (!dio || !dom) return null;
  const altro = cosa === "dio" ? dom : dio;
  if (altro.archiviata === archivia) return null;
  const fatto = cosa === "dio" ? `il dio «${dio.nome}»` : `il dominio «${dom.nome}»`;
  const proposta = cosa === "dio" ? `il suo dominio «${dom.nome}»` : `il suo dio «${dio.nome}»`;
  const verbo = archivia ? "Archivi" : "Riporti nel catalogo";
  return {
    id: altro.id,
    testo: `${verbo} ${fatto}. ${archivia ? "Archiviare" : "Riportare nel catalogo"} anche ${proposta}?
`
      + `OK = anche ${cosa === "dio" ? "il dominio" : "il dio"}; Annulla = solo ${cosa === "dio" ? "il dio" : "il dominio"}.`,
  };
}

export function dettaglioDio(g: DioDef, nature: Record<string, string>, domini: DominioDef[]): string {
  return righe(
    `${g.nome}${g.epiteto ? ` — ${g.epiteto}` : ""}${archiviata(g)}`, g.dominio ? `Dominio: ${g.dominio}${originario(g, domini) ? " (originario)" : ""}` : "Senza dominio",
    g.ambito, g.tono && `Tono: ${g.tono}`, g.affini.length > 0 && `Nature affini: ${g.affini.map((a) => nature[a] ?? a).join(", ")}`,
    ...g.voti.map((v) => `Voto: ${v}`), altriNomi(g),
  );
}

export function dettaglioCreatura(c: CreaturaDef): string {
  return righe(
    `${c.nome}${archiviata(c)}`, c.descrizione, c.abbozzo && "Abbozzo: è nata da un nome scritto in un incontro.",
    `Livello di base: ${c.livello_base ?? "non definito"} · Rarità: ${c.rarita_nome || "non definita"}`, altriNomi(c),
    `${c.esemplari} ${c.esemplari === 1 ? "esemplare" : "esemplari"}`, c.scala && testoScala(c.scala),
  );
}

/** D427: i numeri della scala di una specie, come una riga di testo («Dalla scala: Vita 100 · Danno 22 (arma 18–26)»). */
export function testoScala(s: ScalaSpecie): string {
  const come = s.dalla_regola.length
    ? ` · non scritti: ${s.dalla_regola.map((k) => ({ livello: `livello ${s.livello}`, rarita: `rarità ${s.rarita}`, taglia: s.taglia.toLowerCase() })[k]).join(", ")}`
    : "";
  return `Dalla scala: Vita ${s.vita} · Danno ${s.danno} (arma ${s.arma[0]}–${s.arma[1]})${come}`;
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
        // D122: con più genitori, discende da lui chi ha fra i suoi genitori uno dei suoi discendenti
        const madri = [...(s.parent_id != null ? [s.parent_id] : []), ...(s.genitori_ids ?? [])];
        if (madri.some((g) => figli.has(g)) && !figli.has(s.id)) { figli.add(s.id); cambiato = true; }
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

/** D113: ciò che lo status cambia ai numeri di chi lo porta: le sue righe, e quelle che eredita dai genitori. */
export const numeriStatus = (s: Partial<Pick<StatusCat, "modificatori" | "modificatori_ereditati">>): Modificatore[] =>
  [...(s.modificatori_ereditati ?? []), ...(s.modificatori ?? [])];

/** I flag che uno status scrive di suo: tutti i suoi tranne quelli che eredita dal genitore. */
export function flagPropri(lista: StatusCat[], s: Pick<StatusCat, "flags" | "parent_id">): string[] {
  const ereditati = flagEreditati(lista, s.parent_id);
  return s.flags.filter((f) => !ereditati.includes(f));
}

/** D122: la regola di ramo di uno status, in chiaro: se ciò che ne discende si unisce, la priorità, l'eccezione. Ciò
 *  che lo status non dichiara è ereditato (un capostipite che non dichiara nulla vale «no», priorità 1). */
export function testoRamo(s: Pick<StatusCat, "unibile" | "priorita" | "eccezione_priorita" | "propri">): string {
  const ered = (proprio: unknown) => (proprio == null ? " (ereditato)" : "");
  return [`Ciò che ne deriva ${s.unibile ? "si unisce" : "non si unisce"}${ered(s.propri.unibile)}`,
          `priorità ${s.priorita}${ered(s.propri.priorita)}`,
          s.eccezione_priorita != null && `si unisce comunque, priorità ${s.eccezione_priorita}${ered(s.propri.eccezione_priorita)}`]
    .filter(Boolean).join(" · ");
}

/** D122: i genitori in più di uno status (oltre il primo): quelli fra cui scegliere, senza lui, i suoi discendenti e
 *  il primo genitore. */
export function possibiliAltriGenitori(lista: StatusCat[], id: number | null, primo: number | null): StatusCat[] {
  return possibiliGenitori(lista, id, primo).filter((s) => s.id !== primo);
}

export function dettaglioStatus(s: StatusCat, cat: SezStatus): string {
  const testo = Object.fromEntries(cat.flags.map((f) => [f.key, f.testo]));
  const tipo = cat.tipi_danno.find((t) => t.rif === s.tipo_danno);
  const basi = Object.entries(cat.basi).filter(([, id]) => id === s.id).map(([f]) => f);
  const ereditati = flagEreditati(cat.status, s.parent_id);
  const concede = [...(s.concessioni_ereditate ?? []), ...(s.concessioni ?? [])].map((c) => c.oggetto).filter(Boolean);
  const numeri = numeriStatus(s).map((m) => m.testo);
  return righe(
    `${s.nome} — ${s.polarita === "buono" ? "positivo" : "negativo"}${archiviata(s)}`, s.descrizione, sottoStatus(s, cat),
    testoRamo(s), !s.dispellabile && "Non si può dissolvere.",
    tipo && (tipo.rif === `voce:${s.id}` ? "È un tipo di danno: infligge un danno suo." : `Tipo di danno: ${tipo.nome}`),
    numeri.length > 0 && `Ai numeri: ${numeri.join(" · ")}`,
    s.alla_scadenza && `Alla scadenza applica: ${testoApplicazione(s.alla_scadenza, cat.turno_secondi)}`,
    s.mostra.length > 0 && `Mostra a chi l'ha messo: ${testoMostra(s.mostra)}`,
    ...s.flags.map((f) => `• ${testo[f] ?? f}${ereditati.includes(f) ? " (ereditato)" : ""}`),
    concede.length > 0 && `Concede: ${concede.join(", ")}`,
    basi.length > 0 && `È lo status che il motore usa per: ${basi.join(", ")}.`,
    altriNomi(s),
  );
}

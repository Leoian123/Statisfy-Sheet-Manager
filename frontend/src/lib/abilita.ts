// Catalogo delle abilità: funzioni pure dell'editor del Master (filtro, testi delle righe, modulo ↔ richiesta).
// Nessuna regola di gioco qui: ciò che è valido lo decide il server.
import type { AbilitaCorpo, AbilitaDef, AbilitaNuova, AggiuntaRiga, CatalogoAbilita, Dati, EccezioneRiga, TipoAbilita } from "../api/abilita.ts";
import type { Mech, MechEffect } from "../api/mech.ts";
import type { RigaMod } from "../api/modificatori.ts";
import { datiDi } from "./datiComportamento.ts";
import { nomeTipoAbilita, regola, voc } from "./vocabolari.ts";

/** Il nome di un tipo di abilità, dal server (D524). */
export const tipoBreve = (t: string): string => nomeTipoAbilita(t);
export const TIPO_CHIP: Record<TipoAbilita, string> = {
  incantesimo: "violet", miracolo: "gold", skill: "good", passiva: "muted", attiva: "muted",
};

/** Forma di confronto, come sul server: minuscole, senza accenti né spazi doppi. */
export function norm(testo: string): string {
  return (testo || "").normalize("NFKD").replace(/[̀-ͯ]/g, "").replace(/\s+/g, " ").trim().toLowerCase();
}

export interface Filtro { testo: string; tipo: TipoAbilita | ""; categoria: number | "" | "senza"; archiviate: boolean }
export const FILTRO_VUOTO: Filtro = { testo: "", tipo: "", categoria: "", archiviate: false };

/** Le abilità che passano il filtro, in ordine alfabetico. Il testo si cerca nel nome, negli alias e nella descrizione. */
export function filtra(lista: AbilitaDef[], f: Filtro): AbilitaDef[] {
  const t = norm(f.testo);
  return lista.filter((a) => {
    if (a.archiviata && !f.archiviate) return false;
    if (f.tipo && a.tipo !== f.tipo) return false;
    if (f.categoria === "senza" ? a.tipo !== "skill" || a.categoria_id != null : f.categoria !== "" && a.categoria_id !== f.categoria) return false;
    return !t || [a.nome, ...a.alias, a.descrizione].some((x) => norm(x).includes(t));
  }).sort((a, b) => norm(a.nome).localeCompare(norm(b.nome), "it"));
}

/** La seconda riga compatta: ciò che distingue l'abilità dentro il suo tipo. */
export function sotto(a: AbilitaDef): string {
  if (a.tipo === "incantesimo") return a.sfere.map((s) => s.codice).filter(Boolean).join(" + ") || "nessuna sfera";
  if (a.tipo === "miracolo") return a.dio ?? "—";
  if (a.tipo === "skill") {
    if (a.sfera) return `conoscenza di ${a.sfera}`;
    return [a.deriva_da ? `ramo di ${a.deriva_da}` : "", a.categoria ?? ""].filter(Boolean).join(" · ") || "senza categoria";
  }
  if (a.vale_usando) return `vale usando ${a.vale_usando.nome}`;
  // «vale sempre» solo se il server lo dice (`null`); se il campo manca non si afferma nulla
  return a.tipo === "passiva" ? `abilità passiva${a.vale_usando === null ? ": vale sempre" : ""}` : "abilità attiva";
}

/** D112: la condizione d'uso di un'abilità passiva, da leggere. "" se vale sempre. */
export function testoCondizione(a: Pick<AbilitaDef, "vale_usando">): string {
  return a.vale_usando ? `Vale solo usando «${a.vale_usando.nome}» o un suo discendente` : "";
}

/** Un'abilità del catalogo in una riga, con il suo testo: ciò che fa, ciò che cambia ai numeri e quando vale. È ciò
 *  che si legge scegliendo l'abilità che una specializzazione concede, e nella richiesta che la propone (D112). */
export function testoAbilita(a: AbilitaDef): string {
  const cosa = [a.mech_testo, (a.modificatori ?? []).map((m) => m.testo).join(" · "), testoCondizione(a)].filter(Boolean).join(" · ");
  return `${a.nome} (${tipoBreve(a.tipo).toLowerCase()})${cosa ? `: ${cosa}` : a.descrizione ? `: ${a.descrizione}` : ""}`;
}

const num = (n: number) => n.toLocaleString("it-IT", { maximumFractionDigits: 2, useGrouping: false });

/** Ciò che l'editor propone per `c` (D67): la regola `miracolo_potenza_grado` (D528; con 1, grado I → ×1, grado X → ×10). */
export const potenzaC = (): number => regola("miracolo_potenza_grado");
/** Potenza di un miracolo: `(1 + c × (grado − 1)) × (a + b × Fede)` (D16, D67). Senza Fede e al grado I vale `a`;
 *  con `c = 0` il grado non conta; `c` vuoto vale la regola (`potenzaC`). Nessun tetto. Solo per l'anteprima: i numeri veri li calcola il server. */
export function potenza(a: number | null, b: number | null, fede: number, c: number | null = null, grado = 1): number {
  return (1 + Math.max(0, c ?? potenzaC()) * Math.max(0, (grado || 1) - 1)) * ((a ?? 0) + (b ?? 0) * Math.max(0, fede || 0));
}
/** L'anteprima anche per grado (D67): una riga per grado, «Grado X: Fede 0 → 500 · Fede 100 → 600 …». */
export function anteprimaPotenzaGradi(a: number | null, b: number | null, c: number | null): string[] {
  if (a == null && b == null) return [];
  const { gradi, fedi } = voc().anteprima_potenza;
  return gradi.map((g) => `Grado ${g}: ${fedi.map((f) => `Fede ${num(f)} → ${num(potenza(a, b, f, c, g))}`).join(" · ")}`);
}

/** Il dettaglio che compare passando sopra a una riga dell'elenco. */
export function dettaglio(a: AbilitaDef, xPredefinito = regola("abilita_x_predefinito"), nomiFlag: Record<string, string> = {}): string {
  const righe = [`${a.nome} — ${tipoBreve(a.tipo)}${a.archiviata ? " (archiviata)" : ""}`];
  if (a.descrizione) righe.push(a.descrizione);
  if (a.flags.length) righe.push(a.flags.map((f) => nomiFlag[f] ?? f).join(" · "));
  if (a.tipo === "passiva" && a.vale_usando !== undefined) righe.push(testoCondizione(a) || "Vale sempre");
  if (a.modificatori?.length) righe.push(`Ai numeri: ${a.modificatori.map((m) => m.testo).join(" · ")}`);
  if (a.tipo === "incantesimo") {
    righe.push(`Sfere: ${a.sfere.map((s) => s.codice).join(", ") || "nessuna"}`);
    righe.push(a.livello_lancio != null ? `Livello di lancio: ${a.livello_lancio}` : "Livello di lancio non stimato: nessun overcast");
  }
  if (a.efficacia != null) righe.push(`Efficacia: ${a.efficacia}`);
  if (a.tipo === "miracolo") {
    righe.push(`Dio: ${a.dio ?? "—"}`);
    const p = anteprimaPotenzaGradi(a.potenza_a, a.potenza_b, a.potenza_c);
    righe.push(p.length ? `Potenza (c = ${num(a.potenza_c ?? potenzaC())}):\n  ${p.join("\n  ")}` : "Potenza non ancora definita");
  }
  if (a.sfera) righe.push(`È la conoscenza della sfera ${a.sfera}`);
  if (a.deriva_da) righe.push(`Ramo di ${a.deriva_da}`);
  if (a.rami) righe.push(`${a.rami} ${a.rami === 1 ? "ramo deriva" : "rami derivano"} da questa`);
  if (a.categoria) righe.push(`Categoria: ${a.categoria}`);
  if (a.tipi_danno.length) righe.push(`Tipi di danno: ${a.tipi_danno.join(", ")}`);
  if (a.alias.length) righe.push(`Altri nomi: ${a.alias.join(", ")}`);
  righe.push(`Grado X: ${a.x_ciclo ?? xPredefinito}`);
  righe.push(a.mech ? `Meccanica: ${a.mech_testo || "definita"}` : "Meccanica non ancora definita");
  return righe.join("\n");
}

/** Lo stato del modulo dell'editor: testi dove si digita, id dove si sceglie. */
export interface Modulo {
  tipo: TipoAbilita; nome: string; descrizione: string; mech: Mech | null; dio_id: number | null;
  potenza_a: string; potenza_b: string; potenza_c: string; sfere: number[]; sfera_id: number | null; deriva_da_id: number | null;
  /** D99, solo una skill che è un ramo: le altre skill da cui deriva */
  altri_genitori: number[];
  categoria_id: number | null; x_ciclo: string; alias: string; livello_lancio: string; efficacia: string;
  /** D112, solo una passiva: «Vale usando», l'abilità della condizione d'uso per id; vuoto = sempre */
  vale_usando_id: number | null;
  /** D697: a quale rarità vale in un'opera. D698, solo una passiva: che cosa dà agli oggetti che si creano */
  rarita_id: number | null; dona_id: number | null;
  /** D723: quando il dono non arriva sempre: la possibilità, quante volte va usata l'abilità di «Vale usando», la statistica di chi lavora */
  dono_possibilita: string; dono_volte: string; dono_statistica_id: number | null; dono_minimo: string;
  /** D121, solo una passiva: il dato dei comportamenti che lo chiedono. D120, D122: effetti aggiunti ed eccezioni. */
  dati: Dati; aggiunte: AggiuntaRiga[]; eccezioni: EccezioneRiga[];
}

/** Il modulo di un'abilità nuova. Da Mondo → Abilità «Vale usando» parte vuoto. */
export function moduloVuoto(tipo: TipoAbilita = "skill"): Modulo {
  return { tipo, nome: "", descrizione: "", mech: null, dio_id: null, potenza_a: "", potenza_b: "", potenza_c: "", sfere: [], sfera_id: null,
           deriva_da_id: null, altri_genitori: [], categoria_id: null, x_ciclo: "", alias: "", livello_lancio: "", efficacia: "", vale_usando_id: null, rarita_id: null, dona_id: null,
           dono_possibilita: "", dono_volte: "", dono_statistica_id: null, dono_minimo: "", dati: {}, aggiunte: [], eccezioni: [] };
}

/** D112: il modulo dell'abilità che si crea chiudendo un ciclo, per concederla con la specializzazione. Nasce passiva
 *  e con «Vale usando» già impostato sull'abilità del ciclo che si chiude. È solo un aiuto dell'interfaccia: si può
 *  cambiare e si può togliere, e il server accetta qualsiasi valore, anche vuoto. */
export function moduloDaChiusura(abilitaDelCiclo: number | null): Modulo {
  return { ...moduloVuoto("passiva"), vale_usando_id: abilitaDelCiclo };
}

/** D112: le abilità fra cui scegliere «Vale usando»: quelle che si usano (una passiva non si usa), tranne lei stessa.
 *  Le archiviate non si propongono, salvo quella scelta adesso. */
export function possibiliCondizioni(lista: AbilitaDef[], id: number | null, attuale: number | null = null): AbilitaDef[] {
  return lista.filter((a) => a.tipo !== "passiva" && a.id !== id && (!a.archiviata || a.id === attuale))
    .sort((a, b) => norm(a.nome).localeCompare(norm(b.nome), "it"));
}

/** D698: ciò che una passiva può dare agli oggetti: un'altra abilità, passiva o attiva. */
export function possibiliDoni(lista: AbilitaDef[], id: number | null, attuale: number | null = null): AbilitaDef[] {
  return lista.filter((a) => (a.tipo === "passiva" || a.tipo === "attiva") && a.id !== id && (!a.archiviata || a.id === attuale))
    .sort((a, b) => norm(a.nome).localeCompare(norm(b.nome), "it"));
}

/** D112 (piano §6.3): un effetto «quando vieni colpito» su un'abilità con una condizione d'uso scatta solo se si
 *  viene colpiti durante una propria azione con quell'abilità: è raro, e chi scrive lo deve sapere. Non è un errore. */
export function avvisoColpito(mech: Mech | null, valeUsando: string | null | undefined): string {
  if (!valeUsando) return "";
  const colpito = (e: MechEffect): boolean => e.trigger?.evento === "quando_colpito" || (e.figli ?? []).some(colpito);
  return (mech?.effetti ?? []).some(colpito)
    ? `Un effetto «quando vieni colpito» con «Vale usando ${valeUsando}» scatta solo se vieni colpito durante una tua azione con quell'abilità: è raro. Per un contrattacco che scatta sempre togli la condizione d'uso.`
    : "";
}

/** D115: un effetto «al lancio» su un'abilità passiva **senza** «Vale usando» si aggiunge a ogni azione di chi la
 *  possiede, attacco base compreso. È voluto (senza condizione una passiva vale sempre), ma chi scrive lo deve sapere.
 *  Avviso, non blocco: si salva lo stesso. Un effetto senza innesco scritto è «al lancio» (come per il server). */
export const AVVISO_AL_LANCIO = "Questo effetto si aggiungerà a ogni azione del personaggio.";

export function avvisoAlLancio(mech: Mech | null, valeUsando: string | null | undefined): string {
  if (valeUsando) return "";
  return (mech?.effetti ?? []).some((e) => (e.trigger?.evento ?? "al_lancio") === "al_lancio") ? AVVISO_AL_LANCIO : "";
}

/* D119 (piano di D113 §13.1): i comportamenti che un uso **consuma** (lo scudo quando si esaurisce, il salvavita
   quando salva) sono parole del motore, `engine.SI_CONSUMANO`, che il server manda (D524, `comportamenti.si_consumano`):
   consumarne uno è un uso della passiva, che si ricarica come dice la sua meccanica. */
export const AVVISO_SENZA_RICARICA = "Senza una ricarica questo comportamento torna intero subito dopo ogni uso.";

/** §13.1: una passiva con uno scudo o un salvavita e senza una ricarica nella meccanica. Avviso, non blocco. */
export function avvisoSenzaRicarica(mech: Mech | null, flags: readonly string[] | null | undefined): string {
  const consuma = (flags ?? []).some((f) => voc().comportamenti.si_consumano.includes(f));
  return consuma && !((mech?.cooldown?.valore ?? 0) > 0) ? AVVISO_SENZA_RICARICA : "";
}

const testo = (n: number | null) => (n == null ? "" : String(n).replace(".", ","));

export function moduloDi(a: AbilitaDef): Modulo {
  return { tipo: a.tipo, nome: a.nome, descrizione: a.descrizione, mech: a.mech, dio_id: a.dio_id,
           potenza_a: testo(a.potenza_a), potenza_b: testo(a.potenza_b), potenza_c: testo(a.potenza_c), sfere: a.sfere.map((s) => s.id), sfera_id: a.sfera_id,
           deriva_da_id: a.deriva_da_id, altri_genitori: (a.genitori_ids ?? []).filter((g) => g !== a.deriva_da_id), categoria_id: a.categoria_id, x_ciclo: testo(a.x_ciclo), alias: a.alias.join(", "),
           livello_lancio: testo(a.livello_lancio), efficacia: testo(a.efficacia), vale_usando_id: a.vale_usando_id ?? null, rarita_id: a.rarita_id ?? null, dona_id: a.dona_id ?? null,
           ...influssoDi(a),
           dati: a.dati ?? {}, aggiunte: a.aggiunte ?? [], eccezioni: a.eccezioni ?? [] };
}

/** Numero digitato («0,1»); null se vuoto, NaN se non è un numero. */
export function numero(s: string): number | null {
  const t = s.trim().replace(",", ".");
  return t === "" ? null : Number(t);
}
export const elencoAlias = (s: string) => [...new Set(s.split(",").map((x) => x.trim()).filter(Boolean))];

/** Il primo problema del modulo che si vede senza chiedere al server; "" se si può salvare. */
export function problema(m: Modulo): string {
  if (m.nome.trim().length < 1) return "Dai un nome all'abilità.";
  if (m.tipo === "miracolo" && m.dio_id == null) return "Scegli il dio che concede il miracolo.";
  for (const [campo, v] of [["Potenza senza Fede", m.potenza_a], ["Potenza per punto di Fede", m.potenza_b], ["Potenza per grado", m.potenza_c]] as const) {
    if (Number.isNaN(numero(v))) return `${campo}: scrivi un numero, oppure lascia vuoto.`;
  }
  if ((numero(m.potenza_c) ?? 0) < 0) return "Potenza per grado (c): da 0 in su. 0 = il grado non conta.";
  const x = numero(m.x_ciclo);
  if (x != null && (!Number.isInteger(x) || x < 1 || x > 99)) return "Il grado X va da 1 a 99, oppure vuoto.";
  const l = numero(m.livello_lancio);
  if (l != null && (!Number.isInteger(l) || l < 1 || l > regola("magia_livello_massimo"))) return `Il livello di lancio va da 1 a ${regola("magia_livello_massimo")}, oppure vuoto.`;
  const e = numero(m.efficacia);
  if (e != null && (!Number.isInteger(e) || e < 1 || e > 999)) return "L'efficacia è un numero intero da 1 in su, oppure vuota.";
  return guastoInflusso(m);
}

/** I campi dell'influsso nel modulo (D723), da un'abilità o da quella che una richiesta vuole creare. */
export function influssoDi(a: { dono_possibilita?: number | null; dono_volte?: number | null; dono_statistica_id?: number | null; dono_minimo?: number | null }) {
  return { dono_possibilita: testo(a.dono_possibilita ?? null), dono_volte: testo(a.dono_volte ?? null), dono_statistica_id: a.dono_statistica_id ?? null, dono_minimo: testo(a.dono_minimo ?? null) };
}
/** Che cosa non torna in un influsso; vuoto se va bene. */
export function guastoInflusso(m: Modulo): string {
  if (m.tipo !== "passiva" || m.dona_id == null) return "";
  const p = numero(m.dono_possibilita), v = numero(m.dono_volte), s = numero(m.dono_minimo);
  if (p != null && !(p > 0 && p <= 100)) return "La possibilità va da sopra 0 a 100, oppure vuota.";
  if (v != null && !(Number.isInteger(v) && v >= 1)) return "Quante volte va usata è un numero intero da 1 in su, oppure vuoto.";
  if (v != null && m.vale_usando_id == null) return "Quante volte va usata: scegli quale abilità in «Vale usando».";
  if (s != null && !(s > 0)) return "Quanto deve avere chi lavora è un numero sopra 0.";
  if ((m.dono_statistica_id == null) !== (s == null)) return "Chi lavora deve avere almeno: servono la statistica e quanto.";
  return "";
}
const corpoInflusso = (m: Modulo) => (m.dona_id == null ? { dono_possibilita: null, dono_volte: null, dono_statistica_id: null, dono_minimo: null }
  : { dono_possibilita: numero(m.dono_possibilita), dono_volte: numero(m.dono_volte), dono_statistica_id: m.dono_statistica_id, dono_minimo: numero(m.dono_minimo) });

/** I gruppi di campi della scheda di un'abilità che il suo tipo mostra da sé. Gli altri valgono lo stesso (D526): si
 *  aprono con «Tutti i campi», o si vedono se hanno già un valore. */
export type GruppoCampi = "potenza" | "livello" | "sfere" | "categoria" | "condizione";
const DI_TIPO: Record<GruppoCampi, TipoAbilita> = { potenza: "miracolo", livello: "incantesimo", sfere: "incantesimo", categoria: "skill", condizione: "passiva" };
export const GRUPPI_CAMPI = Object.keys(DI_TIPO) as GruppoCampi[];
export function mostra(m: Modulo, g: GruppoCampi): boolean {
  return m.tipo === DI_TIPO[g] || (g === "potenza" ? !!(m.potenza_a || m.potenza_b || m.potenza_c) : g === "livello" ? !!m.livello_lancio
    : g === "sfere" ? m.sfere.length > 0 : g === "categoria" ? m.categoria_id != null || m.sfera_id != null : m.vale_usando_id != null);
}

/** La richiesta al server. I campi valgono per ogni tipo (D526); il dio è di un miracolo, la derivazione di una skill.
 *  `tutti` = la scheda mostra ogni campo, e uno svuotato si toglie. */
export function corpo(m: Modulo, tutti = false): AbilitaCorpo {
  const c: AbilitaCorpo = { nome: m.nome.trim(), descrizione: m.descrizione.trim() || null, mech: m.mech,
                            x_ciclo: numero(m.x_ciclo), alias: elencoAlias(m.alias), efficacia: numero(m.efficacia), rarita_id: m.rarita_id,
                            ...(m.tipo === "passiva" ? { dona_id: m.dona_id, ...corpoInflusso(m) } : {}) };
  if (tutti || mostra(m, "potenza")) {
    // `c` vuoto con la potenza definita = ciò che l'editor propone (D67); senza potenza resta vuoto
    const a = numero(m.potenza_a), b = numero(m.potenza_b);
    Object.assign(c, { potenza_a: a, potenza_b: b, potenza_c: numero(m.potenza_c) ?? (a != null || b != null ? potenzaC() : null) });
  }
  if (m.tipo === "miracolo") c.dio_id = m.dio_id;
  if (tutti || mostra(m, "livello")) c.livello_lancio = numero(m.livello_lancio);
  if (tutti || mostra(m, "sfere")) c.sfere = m.sfere;
  if (tutti || mostra(m, "categoria")) Object.assign(c, { sfera_id: m.sfera_id, categoria_id: m.categoria_id });
  if (m.tipo === "skill") c.deriva_da_id = m.sfera_id != null ? null : m.deriva_da_id;
  // D112: la condizione d'uso; `null` la toglie (vale sempre)
  if (tutti || mostra(m, "condizione")) c.vale_usando_id = m.vale_usando_id;
  return c;
}

/** D99: i genitori in più di una skill, come li vuole il catalogo (non chi chiude un ciclo): nessuno se non è un ramo. */
export function corpoGenitori(m: Modulo): Pick<AbilitaCorpo, "genitori_ids"> {
  if (m.tipo !== "skill") return {};
  return { genitori_ids: m.sfera_id != null || m.deriva_da_id == null ? [] : m.altri_genitori.filter((g) => g !== m.deriva_da_id) };
}

/** Ciò che solo una passiva porta, oltre a righe e flag: il dato dei comportamenti scelti (D121), gli effetti aggiunti
 *  (D120) e le eccezioni (D122) sugli status che applica chi la possiede. */
export function corpoPassiva(m: Modulo, flags: string[]): Pick<AbilitaCorpo, "dati" | "aggiunte" | "eccezioni"> {
  return { dati: datiDi(flags, m.dati ?? {}), aggiunte: m.aggiunte ?? [], eccezioni: m.eccezioni ?? [] };
}

/** Il corpo di un'abilità da creare: quello di `POST /abilita`. Solo una passiva porta righe di modificatore e flag. */
export function corpoNuova(m: Modulo, modificatori: RigaMod[] = [], flags: string[] = []): AbilitaNuova {
  // il modulo compatto mostra la condizione d'uso solo a una passiva
  return { ...corpo(m.tipo === "passiva" ? m : { ...m, vale_usando_id: null }), ...(m.tipo === "passiva" ? { modificatori, flags, ...corpoPassiva(m, flags) } : {}),
           tipo: m.tipo, nome: m.nome.trim() };
}

/** Le skill da cui `a` può derivare: tutte le skill non archiviate tranne lei e i suoi rami (niente giri). */
export function possibiliMadri(cat: CatalogoAbilita, id: number | null): AbilitaDef[] {
  const figli = new Set<number>();
  if (id != null) {
    figli.add(id);
    for (let cambiato = true; cambiato;) {
      cambiato = false;
      for (const a of cat.abilita) {
        if (!figli.has(a.id) && [a.deriva_da_id, ...(a.genitori_ids ?? [])].some((g) => g != null && figli.has(g))) { figli.add(a.id); cambiato = true; }
      }
    }
  }
  return cat.abilita.filter((a) => a.tipo === "skill" && !figli.has(a.id) && (!a.archiviata || a.id === id));
}

/** Quante abilità per tipo, senza le archiviate: per il riepilogo in testa all'elenco. */
export function conteggi(lista: AbilitaDef[]): Record<TipoAbilita, number> {
  const out: Record<TipoAbilita, number> = { incantesimo: 0, miracolo: 0, skill: 0, passiva: 0, attiva: 0 };
  for (const a of lista) if (!a.archiviata) out[a.tipo] += 1;
  return out;
}

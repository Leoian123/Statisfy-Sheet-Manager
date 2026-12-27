// Richieste sulle abilità: funzioni pure dei moduli (che cosa si manda accettando «con modifiche», i testi dell'esito).
// Nessuna regola di gioco qui: ciò che è valido lo decide il server. Testate in tests/richiesteAbilita.test.ts.
import type { Mech } from "../api/mech.ts";
import type { Aggiunta } from "../api/pgAbilita.ts";
import type {
  ContenutoEvoluzione, ContenutoIncantesimo, ContenutoMiracolo, ContenutoSpecializzazione, ContenutoVariante, ContestoRichiesta,
  TipoRichiestaAbilita,
} from "../api/richiesteAbilita.ts";
import { corpoNuova, influssoDi, moduloDaChiusura, problema, type Modulo as ModuloAbilita } from "./abilita.ts";
import { bozzaDa, erroreBozze, righeDa, type BozzaModificatore } from "./modificatori.ts";
import { erroreDati, erroreSuStatus } from "./datiComportamento.ts";
import { aggiungeQualcosa, soloAggiunta } from "./pgAbilita.ts";
import { voc } from "./vocabolari.ts";

/** I tipi delle richieste di abilità vengono dal server (`richieste_abilita.TIPI`, D524). */
export const eRichiestaAbilita = (tipo: string | null | undefined): tipo is TipoRichiestaAbilita => !!tipo && voc().tipi_richiesta_abilita.includes(tipo);

/** Lo stato del modulo con cui il Master ritocca una richiesta prima di accettarla. */
export interface Modulo {
  /** evoluzione: "ramo" = un ramo che il catalogo ha già, "nuova" = una skill da creare. Specializzazione (D112):
   *  "ramo" = un'abilità che il catalogo ha già, "nuova" = un'abilità da creare e concedere */
  via: "ramo" | "nuova";
  abilita_id: number | null;
  nome: string; descrizione: string; categoria_id: number | null;
  /** la meccanica con i nomi (skill nuova, miracolo) oppure ciò che la variante aggiunge */
  mech: Mech | null;
  contesto_dio: string;
  dio_id: number | null; potenza_a: string; potenza_b: string; potenza_c: string; pg_id: number | null;
  /** specializzazione, via "nuova" (D112): l'abilità da creare (come in Mondo → Abilità), i suoi modificatori e i
   *  suoi comportamenti */
  nuova: ModuloAbilita; modificatori: BozzaModificatore[]; flags: string[];
  /** D447, un incantesimo dal grimorio: il Master scrive le sfere (per id) e il livello richiesto */
  grimorio: boolean; sfere: number[]; livello: string;
}

const testo = (n: unknown) => (typeof n === "number" && Number.isFinite(n) ? String(n).replace(".", ",") : "");
/** Numero scritto all'italiana («0,1»); null se vuoto, NaN se non è un numero. */
export function numero(s: string): number | null {
  const t = s.trim().replace(",", ".");
  if (!t) return null;
  return /^-?\d+(\.\d+)?$/.test(t) ? Number(t) : NaN;
}

/** Il modulo di partenza: il contenuto della richiesta, con la meccanica scritta con i nomi (dal contesto). */
export function moduloDa(tipo: TipoRichiestaAbilita, contenuto: Record<string, unknown>, ctx: ContestoRichiesta | null): Modulo {
  const c = contenuto as Partial<ContenutoEvoluzione & ContenutoVariante & ContenutoMiracolo>;
  // il miracolo e l'incantesimo (D6, D13) hanno nome e descrizione nel contenuto; la variante (D113) il nome
  // dell'abilità che concede
  const proprio = tipo === "miracolo" || tipo === "incantesimo";
  const nuova = c.nuova ?? null;
  const mech = (ctx?.mech as Mech | null | undefined) ?? null;
  // D112: l'abilità che la specializzazione crea e concede. Se la richiesta non ne porta una, il modulo è pronto per
  // crearla: passiva, con «Vale usando» già sull'abilità del ciclo che si chiude (si cambia e si toglie)
  const sua = tipo === "specializzazione" ? (contenuto as Partial<ContenutoSpecializzazione>).nuova ?? null : null;
  const daCreare: ModuloAbilita = sua
    ? { ...moduloDaChiusura(null), tipo: sua.tipo, nome: sua.nome ?? "", descrizione: sua.descrizione ?? "", mech: mech ?? sua.mech ?? null,
        vale_usando_id: sua.vale_usando_id ?? null, rarita_id: sua.rarita_id ?? null, dona_id: sua.dona_id ?? null, ...influssoDi(sua), dati: sua.dati ?? {}, aggiunte: sua.aggiunte ?? [], eccezioni: sua.eccezioni ?? [] }
    : moduloDaChiusura(tipo === "specializzazione" ? ctx?.nodo_abilita_id ?? null : null);
  return {
    via: nuova ? "nuova" : "ramo", abilita_id: c.abilita_id ?? null,
    nome: proprio || tipo === "variante" ? c.nome ?? "" : nuova?.nome ?? "",
    descrizione: proprio ? c.descrizione ?? "" : nuova?.descrizione ?? "",
    categoria_id: nuova?.categoria_id ?? null,
    mech: tipo === "variante" ? { v: 1, tipo: "passiva", effetti: [], ...(mech ?? {}) } as Mech : mech,
    contesto_dio: c.contesto_dio ?? "", dio_id: c.dio_id ?? null, potenza_a: testo(c.potenza_a), potenza_b: testo(c.potenza_b),
    potenza_c: testo(c.potenza_c), pg_id: c.pg_id ?? null,
    nuova: daCreare, modificatori: (sua?.modificatori ?? []).map(bozzaDa), flags: sua?.flags ?? [],
    ...grimorioDa(tipo, contenuto),
  };
}

/** D447: la parte del modulo di un incantesimo che nasce dal grimorio (le sfere e il livello si scrivono qui). */
function grimorioDa(tipo: TipoRichiestaAbilita, contenuto: Record<string, unknown>): Pick<Modulo, "grimorio" | "sfere" | "livello"> {
  const c = contenuto as Partial<ContenutoIncantesimo>;
  return {
    grimorio: tipo === "incantesimo" && c.oggetto_istanza_id != null,
    sfere: (c.sfere ?? []).map((s) => s.sfera_id),
    livello: c.livello_lancio != null ? String(c.livello_lancio) : "",
  };
}

/** Che cosa manca al modulo per poterlo mandare; "" se è pronto. */
export function erroreModulo(tipo: TipoRichiestaAbilita, m: Modulo): string {
  if (tipo === "evoluzione") {
    if (m.via === "ramo") return m.abilita_id == null ? "Scegli il ramo dal catalogo, oppure crea una skill nuova." : "";
    return m.nome.trim().length < 2 ? "Dai un nome alla skill nuova (almeno 2 caratteri)." : "";
  }
  if (tipo === "miracolo") {
    if (m.nome.trim().length < 2) return "Dai un nome al miracolo (almeno 2 caratteri).";
    if (m.dio_id == null) return "Scegli il dio che lo concede.";
    const a = numero(m.potenza_a), b = numero(m.potenza_b);
    if (Number.isNaN(a) || Number.isNaN(b)) return "La potenza: due numeri, oppure vuoti.";
    if ((a == null) !== (b == null)) return "La potenza ha due numeri: indica sia a sia b, oppure nessuno.";
    const c = numero(m.potenza_c);
    if (Number.isNaN(c) || (c ?? 0) < 0) return "Potenza per grado (c): un numero da 0 in su, oppure vuoto (vale 1).";
    return "";
  }
  if (tipo === "incantesimo") {
    if (m.nome.trim().length < 2) return "Dai un nome all'incantesimo (almeno 2 caratteri).";
    if (!m.grimorio) return "";
    // D447: dal grimorio la definizione la scrive il Master
    if (!m.sfere.length) return "Scegli almeno una sfera.";
    const l = Number(m.livello);
    if (!Number.isInteger(l) || l < 1) return "Il livello richiesto è un intero da 1 in su.";
    return m.mech?.effetti?.length ? "" : "Scrivi la meccanica: almeno un effetto.";
  }
  if (tipo === "specializzazione") {
    // D112: serve solo l'abilità che la specializzazione concede. Che cosa quell'abilità fa non si controlla qui
    if (m.via === "ramo") return m.abilita_id == null ? "Scegli l'abilità che la specializzazione concede, oppure creane una nuova." : "";
    if (m.nuova.nome.trim().length < 2) return "Dai un nome all'abilità nuova (almeno 2 caratteri).";
    return problema(m.nuova) || (m.nuova.tipo === "passiva"
      ? erroreBozze(m.modificatori) || erroreDati(m.flags, m.nuova.dati ?? {}) || erroreSuStatus(m.nuova.aggiunte ?? [], m.nuova.eccezioni ?? []) : "");
  }
  return aggiungeQualcosa(soloAggiunta(m.mech)) ? "" : "Scrivi che cosa aggiunge: almeno un effetto.";
}

/** Il contenuto finale da mandare accettando «con modifiche»: stessi id dell'originale, più ciò che il modulo cambia. */
export function contenutoFinale(tipo: TipoRichiestaAbilita, originale: Record<string, unknown>, m: Modulo): Record<string, unknown> {
  const o = originale as Partial<ContenutoEvoluzione & ContenutoVariante & ContenutoSpecializzazione & ContenutoMiracolo>;
  if (tipo === "evoluzione") {
    if (m.via === "ramo") return { istanza_id: o.istanza_id, abilita_id: m.abilita_id, nuova: null };
    return { istanza_id: o.istanza_id, abilita_id: null,
             nuova: { nome: m.nome.trim(), descrizione: m.descrizione.trim(), categoria_id: m.categoria_id, mech: m.mech ?? null,
                      x_ciclo: o.nuova?.x_ciclo ?? null } };
  }
  if (tipo === "miracolo") {
    return { ...o, nome: m.nome.trim(), descrizione: m.descrizione.trim(), dio_id: m.dio_id, potenza_a: numero(m.potenza_a),
             potenza_b: numero(m.potenza_b), potenza_c: numero(m.potenza_c), mech: m.mech ?? null, pg_id: m.pg_id };
  }
  if (tipo === "incantesimo") {
    const base = { ...o, nome: m.nome.trim(), descrizione: m.descrizione.trim(), mech: m.mech ?? null, pg_id: m.pg_id };
    // D447: dal grimorio anche le sfere e il livello sono del Master
    return m.grimorio ? { ...base, sfere: m.sfere.map((sfera_id) => ({ sfera_id })), livello_lancio: Number(m.livello) || null } : base;
  }
  if (tipo === "specializzazione") {
    // D112: l'abilità concessa per id, oppure i dati di quella da creare; mai tutti e due
    const dio = m.contesto_dio.trim() || null;
    const proposta = o.proposta ?? null;  // D448: le parole del giocatore restano nella richiesta
    if (m.via === "ramo") return { istanza_id: o.istanza_id, abilita_id: m.abilita_id, nuova: null, contesto_dio: dio, proposta };
    return { istanza_id: o.istanza_id, abilita_id: null, nuova: corpoNuova(m.nuova, righeDa(m.modificatori), m.flags), contesto_dio: dio, proposta };
  }
  const aggiunta: Aggiunta = soloAggiunta(m.mech);
  // D113: ciò che la variante aggiunge diventa l'abilità passiva che concede, con il nome scelto (vuoto: quello di partenza)
  return { istanza_id: o.istanza_id, mech: aggiunta, nome: m.nome.trim() || null, contesto_dio: m.contesto_dio.trim() || null };
}

/** «Accettata con modifiche da Sara · 25 nov» ecc. */
export function testoEsito(esito: string, chi: string | null | undefined): string {
  const come = esito === "accettata" ? "Accettata" : esito === "accettata_modificata" ? "Accettata con modifiche" : "Rifiutata";
  return chi ? `${come} da ${chi}` : come;
}

/** Ciò che l'accettazione ha fatto, da leggere: dal `risultato` dell'esecutore. */
export function testoRisultato(tipo: string | null | undefined, risultato: unknown): string {
  const r = (risultato ?? {}) as Record<string, unknown>;
  if (tipo === "evoluzione") return r.definizione_creata ? "Il ramo è nato nel catalogo e il personaggio lo conosce dal grado I." : "Il personaggio conosce il ramo dal grado I.";
  if (tipo === "variante") return r.abilita_id != null
    ? `La variante concede al personaggio un'abilità del catalogo${r.definizione_creata ? ", nata adesso" : ""}: vale usando questa abilità.`
    : "La variante è stata aggiunta a come il personaggio usa l'abilità.";
  if (tipo === "incantesimo") return `${r.definizione_creata === false ? "Vale l'incantesimo che il catalogo aveva già" : "L'incantesimo è nel catalogo"}${r.istanza_id != null ? " e il personaggio lo conosce dal grado I" : ""}${r.grimorio != null ? ", scritto in uno slot del grimorio" : ""}.`;
  if (tipo === "specializzazione") return `La specializzazione del ciclo ${r.ciclo ?? ""} è assegnata${r.definizione_creata ? ": l'abilità che concede è nata nel catalogo" : ""}. Il personaggio ha l'abilità che concede, il ciclo è chiuso e l'abilità del ciclo resta al grado X, padroneggiata. Per un nuovo ciclo si torna ai fondamentali.`.replace("  ", " ");
  if (tipo === "miracolo") return r.istanza_id != null ? "Il miracolo è nel catalogo e il personaggio lo conosce dal grado I." : "Il miracolo è nel catalogo.";
  // D543: l'improvvisato è partito nello scontro; il registro dice che cosa è successo
  if (tipo === "improvvisato") return [r.scontro_id != null ? "Lanciato nello scontro." : "Lanciato fuori dagli scontri.", ...(Array.isArray(r.eventi) ? (r.eventi as string[]) : [])].join(" ");
  return "";
}

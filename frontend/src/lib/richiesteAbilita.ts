// Richieste sulle abilità: funzioni pure dei moduli (che cosa si manda accettando «con modifiche», i testi dell'esito).
// Nessuna regola di gioco qui: ciò che è valido lo decide il server. Testate in tests/richiesteAbilita.test.ts.
import type { Mech } from "../api/mech.ts";
import type { Aggiunta } from "../api/pgAbilita.ts";
import type {
  ContenutoEvoluzione, ContenutoMiracolo, ContenutoSpecializzazione, ContenutoVariante, ContestoRichiesta, TipoRichiestaAbilita,
} from "../api/richiesteAbilita.ts";
import { bozzaDa, erroreBozze, righeDa, type Bozza, type Limiti } from "./modificatori.ts";
import { aggiungeQualcosa, soloAggiunta } from "./pgAbilita.ts";

export const TIPI_ABILITA: readonly string[] = ["evoluzione", "variante", "specializzazione", "miracolo"];
export const eRichiestaAbilita = (tipo: string | null | undefined): tipo is TipoRichiestaAbilita => !!tipo && TIPI_ABILITA.includes(tipo);

/** Lo stato del modulo con cui il Master ritocca una richiesta prima di accettarla. */
export interface Modulo {
  /** evoluzione: "ramo" = un ramo che il catalogo ha già, "nuova" = una skill da creare */
  via: "ramo" | "nuova";
  abilita_id: number | null;
  nome: string; descrizione: string; categoria_id: number | null;
  /** la meccanica con i nomi (skill nuova, miracolo) oppure ciò che la particolarità aggiunge */
  mech: Mech | null;
  contesto_dio: string;
  dio_id: number | null; potenza_a: string; potenza_b: string; potenza_c: string; pg_id: number | null;
  /** specializzazione: ciò che cambia ai numeri del personaggio (D33) */
  modificatori: Bozza[];
}

/** Una specializzazione non prende il valore da un'istanza; sulla potenza agisce solo quella di un miracolo. Può
 *  dichiarare gli usi per ricarica del suo nodo o di un suo ramo (D98). Modifica solo ciò che un'azione legge per chi
 *  agisce con il suo nodo (D105): `nodo` = la definizione dell'abilità di cui è la passiva, se chi chiama la conosce. */
export const limitiSpecializzazione = (miracolo: boolean, nodo: number | null = null): Limiti =>
  ({ valoreIstanza: false, potenza: miracolo ? "proprio" : "no", specializzazione: { nodo } });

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
  const nuova = c.nuova ?? null;
  const mech = (ctx?.mech_nomi as Mech | null | undefined) ?? null;
  const particolarita = tipo === "variante" || tipo === "specializzazione";
  return {
    via: nuova ? "nuova" : "ramo", abilita_id: c.abilita_id ?? null,
    nome: tipo === "miracolo" ? c.nome ?? "" : nuova?.nome ?? "", descrizione: tipo === "miracolo" ? c.descrizione ?? "" : nuova?.descrizione ?? "",
    categoria_id: nuova?.categoria_id ?? null,
    mech: particolarita ? { v: 1, tipo: "passiva", effetti: [], ...(mech ?? {}) } as Mech : mech,
    contesto_dio: c.contesto_dio ?? "", dio_id: c.dio_id ?? null, potenza_a: testo(c.potenza_a), potenza_b: testo(c.potenza_b),
    potenza_c: testo(c.potenza_c), pg_id: c.pg_id ?? null,
    modificatori: tipo === "specializzazione"
      ? (ctx?.modificatori ?? (contenuto as Partial<ContenutoSpecializzazione>).modificatori ?? []).map(bozzaDa) : [],
  };
}

/** Che cosa manca al modulo per poterlo mandare; "" se è pronto. */
export function erroreModulo(tipo: TipoRichiestaAbilita, m: Modulo, miracolo = false): string {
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
  if (tipo === "specializzazione") {
    const guasto = erroreBozze(m.modificatori, limitiSpecializzazione(miracolo));
    if (guasto) return guasto;
    return aggiungeQualcosa(soloAggiunta(m.mech)) || m.modificatori.length > 0 ? "" : "Scrivi che cosa aggiunge: almeno un effetto o un modificatore.";
  }
  return aggiungeQualcosa(soloAggiunta(m.mech)) ? "" : "Scrivi che cosa aggiunge: almeno un effetto.";
}

/** Il contenuto finale da mandare accettando «con modifiche»: stessi id dell'originale, più ciò che il modulo cambia. */
export function contenutoFinale(tipo: TipoRichiestaAbilita, originale: Record<string, unknown>, m: Modulo, miracolo = false): Record<string, unknown> {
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
  const aggiunta: Aggiunta = soloAggiunta(m.mech);
  if (tipo === "specializzazione") {
    // una specializzazione fatta solo di modificatori non manda una meccanica vuota: il server la rifiuterebbe
    return { istanza_id: o.istanza_id, mech: aggiungeQualcosa(aggiunta) ? aggiunta : null, contesto_dio: m.contesto_dio.trim() || null,
             modificatori: righeDa(m.modificatori, limitiSpecializzazione(miracolo)) };
  }
  return { istanza_id: o.istanza_id, mech: aggiunta, contesto_dio: m.contesto_dio.trim() || null };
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
  if (tipo === "variante") return "La variante è stata aggiunta a come il personaggio usa l'abilità.";
  if (tipo === "specializzazione") return `La specializzazione del ciclo ${r.ciclo ?? ""} è assegnata: il ciclo è chiuso e l'abilità resta al grado X, padroneggiata. Per un nuovo ciclo si torna ai fondamentali.`.replace("  ", " ");
  if (tipo === "miracolo") return r.istanza_id != null ? "Il miracolo è nel catalogo e il personaggio lo conosce dal grado I." : "Il miracolo è nel catalogo.";
  return "";
}

// Le opere (D682, D647, D665): il modulo con cui il Master le crea, le cambia e le rielabora. Funzioni pure: che cosa
// sia valido lo decide il server, qui si leggono i campi scritti a mano. Ogni riferimento è un id.
import type { DefinizioneOggetto, OperaDi, QualitaDef } from "../api/oggetti.ts";
import { numero, testoNumero } from "./catalogo.ts";
import { chiavePortatore, daChiave } from "./oggetti.ts";
import type { TipoPortatore } from "./portatori.ts";

export interface BozzaPromessa { promessa: string; qualita: string; potenza: string; difetto: string }
export interface BozzaOpera {
  nome: string; descrizione: string; danno: string; durabilita: string; livello: string; valore: string;
  requisiti: { statistica_id: string; valore: string }[]; promesse: BozzaPromessa[];
  /** chi l'ha fatta, «pg:3»; vuoto = non detto */
  fattaDa: string;
}

export interface CorpoPromessa { promessa: string; qualita_id: number; potenza: number | null; difetto_id: number | null }
export interface CorpoOpera {
  nome: string; descrizione: string | null; danno_base: number | null; durabilita_max: number | null; livello_richiesto: number | null;
  valore: number | null; requisiti: { statistica_id: number; valore: number }[]; promesse: CorpoPromessa[];
  fatta_da: { tipo: TipoPortatore; id: number } | null;
}

export const promessaVuota = (scala: QualitaDef[]): BozzaPromessa =>
  ({ promessa: "", qualita: String(scala.find((q) => !q.archiviata && q.moltiplicatore === 1)?.id ?? ""), potenza: "", difetto: "" });

/** Il modulo pieno con ciò che l'oggetto è adesso: la base di un'opera nuova, o l'opera da cambiare. */
export function bozzaOpera(o: DefinizioneOggetto | null): BozzaOpera {
  const chi = o?.opera?.fatta_da;
  return {
    nome: o?.nome ?? "", descrizione: o?.descrizione ?? "", danno: testoNumero(o?.danno_base), durabilita: testoNumero(o?.durabilita_max),
    livello: testoNumero(o?.livello_richiesto), valore: testoNumero(o?.valore),
    requisiti: (o?.requisiti ?? []).map((r) => ({ statistica_id: String(r.statistica_id), valore: testoNumero(r.valore) })),
    promesse: (o?.opera?.promesse ?? []).map((p) => ({ promessa: p.promessa, qualita: String(p.qualita_senza_difetto.id),
      potenza: testoNumero(p.potenza), difetto: p.difetto ? String(p.difetto.id) : "" })),
    fattaDa: chi ? chiavePortatore({ tipo: chi.tipo as TipoPortatore, id: chi.id }) : "",
  };
}

const buono = (n: number | null) => n == null || (Number.isFinite(n) && n >= 0);
const intero = (n: number | null) => n == null || (Number.isInteger(n) && n >= 1);

/** Ciò che si manda al server; un testo = che cosa manca ancora. */
export function corpoOpera(m: BozzaOpera): CorpoOpera | string {
  const nome = m.nome.trim();
  if (!nome) return "Dai un nome all'opera.";
  const [danno, valore, durabilita, livello] = [m.danno, m.valore, m.durabilita, m.livello].map(numero);
  if (!buono(danno) || !buono(valore)) return "Danno base e valore sono numeri da 0 in su, oppure vuoti.";
  if (!intero(durabilita) || !intero(livello)) return "Durabilità massima e livello richiesto sono interi da 1 in su, oppure vuoti.";
  if (m.requisiti.some((r) => !r.statistica_id || !((numero(r.valore) ?? 0) > 0))) return "Ogni requisito ha una statistica e un valore maggiore di 0.";
  if (new Set(m.requisiti.map((r) => r.statistica_id)).size !== m.requisiti.length) return "Una statistica compare due volte fra i requisiti.";
  if (m.promesse.some((p) => !p.promessa.trim())) return "Scrivi che cosa promette ogni riga, o toglila.";
  if (m.promesse.some((p) => !p.qualita)) return "Scegli la qualità di ogni promessa.";
  if (m.promesse.some((p) => !buono(numero(p.potenza)))) return "La potenza è un numero da 0 in su, oppure vuota.";
  const difetti = m.promesse.map((p) => p.difetto).filter(Boolean);
  if (new Set(difetti).size !== difetti.length) return "Lo stesso difetto è su due promesse: tienilo su una sola.";
  return {
    nome, descrizione: m.descrizione.trim() || null, danno_base: danno, durabilita_max: durabilita, livello_richiesto: livello, valore,
    requisiti: m.requisiti.map((r) => ({ statistica_id: Number(r.statistica_id), valore: numero(r.valore) ?? 0 })),
    promesse: m.promesse.map((p) => ({ promessa: p.promessa.trim(), qualita_id: Number(p.qualita), potenza: numero(p.potenza),
      difetto_id: p.difetto ? Number(p.difetto) : null })),
    fatta_da: daChiave(m.fattaDa),
  };
}

/** «Affilata: Buona, con «Lama scheggiata» (senza sarebbe Eccellente)» */
export function testoPromessa(p: OperaDi["promesse"][number]): string {
  return `${p.promessa}: ${p.qualita.nome}` + (p.difetto ? `, con «${p.difetto.nome}»`
    + (p.qualita.id !== p.qualita_senza_difetto.id ? ` (senza sarebbe ${p.qualita_senza_difetto.nome})` : "") : "");
}

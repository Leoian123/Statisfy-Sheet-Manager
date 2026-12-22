// La logica pura della vista Scadenze (D612, D624–D627): leggere una scadenza e comporre il corpo di una nuova.
// Nessuna regola qui: che cosa si deve, lo stato, gli arretrati e il tesoriere di una cassa arrivano dal server.
import type { ParteScadenza, ParteScadenzaCorpo, Scadenza, ScadenzaCorpo, ScadenzaRegistrata } from "../api/economia.ts";
import { importo } from "./economia.ts";
import { secondiLunghi, testoDurata } from "./regniMaster.ts";

export const MONDO = "mondo";

/** La chiave di una parte in un menu: «pg:1», «luogo:4», «mondo». */
export const chiaveParteScadenza = (p: { tipo: string; id: number | null }): string => (p.id == null ? MONDO : `${p.tipo}:${p.id}`);

/** La parte scritta da una chiave: null = il mondo (D605), undefined = non scelta. */
export function parteScadenzaDaChiave(k: string): ParteScadenzaCorpo | null | undefined {
  if (k === MONDO) return null;
  const [t, i] = k.split(":");
  return (t === "pg" || t === "npc" || t === "creatura" || t === "luogo") && Number(i) ? { tipo: t, id: Number(i) } : undefined;
}

/** Chi paga o chi incassa: di un luogo la cassa, con il tesoriere di adesso (D626). */
export function nomeParteScadenza(p: ParteScadenza): string {
  if (p.tipo !== "luogo") return p.nome;
  return `la cassa di ${p.nome} (${p.tesoriere ? p.tesoriere.nome : "nessun tesoriere"})`;
}

/** «30 Corona», «2 × Spada». */
export function quantoScadenza(s: Pick<Scadenza, "oggetto" | "moneta">, n: number): string {
  return s.oggetto ? `${importo(n)} × ${s.oggetto.nome}` : `${importo(n)}${s.moneta ? ` ${s.moneta.nome}` : ""}`;
}

export const ritmoScadenza = (s: Pick<Scadenza, "ogni_s">): string => (s.ogni_s ? `ogni ${testoDurata(s.ogni_s)}` : "una volta");

/** La riga che riassume una scadenza: chi, a chi, quanto, ogni quanto. */
export function rigaScadenza(s: Scadenza): string {
  return `${nomeParteScadenza(s.da)} → ${nomeParteScadenza(s.a)} · ${quantoScadenza(s, s.quantita)} ${ritmoScadenza(s)}`;
}

/** Ciò che resta e ciò che è passato, se la scadenza lo dice. */
export function contoScadenza(s: Scadenza): string {
  const parti: string[] = [];
  if (s.residuo != null) parti.push(`restano ${quantoScadenza(s, s.residuo)}`);
  if (s.pagato != null && s.pagato > 0) parti.push(`pagati ${quantoScadenza(s, s.pagato)}`);
  return parti.join(" · ");
}

/** D624: l'arretrato è la somma delle richieste aperte. */
export function testoArretrato(s: Scadenza): string {
  const n = s.arretrati.length;
  return n ? `Arretrato: ${quantoScadenza(s, s.arretrato)} (${n} ${n === 1 ? "richiesta aperta" : "richieste aperte"})` : "";
}

/** Che cosa è successo registrando: le righe del messaggio. */
export function esitoRegistrazione(r: ScadenzaRegistrata): string[] {
  const s = r.scadenza, p = r.pagamento;
  const righe = [p.pagato > 0 ? `Pagati ${quantoScadenza(s, p.pagato)}: ${nomeParteScadenza(s.da)} → ${nomeParteScadenza(s.a)}.` : "Nulla è passato."];
  if (p.manca > 0) righe.push(`Mancano ${quantoScadenza(s, p.manca)}: è una richiesta da decidere.`, p.motivo ?? "");
  if (s.stato === "finita") righe.push("La scadenza è finita: non resta nulla da pagare.");
  return righe.filter(Boolean);
}

export interface ModuloScadenza {
  testo: string; da: string; a: string; oggetto: string; quanto: string; residuo: string;
  ogniQuanto: string; ogniUnita: string; traQuanto: string; traUnita: string;
}
export const MODULO_VUOTO: ModuloScadenza = { testo: "", da: "", a: "", oggetto: "", quanto: "", residuo: "", ogniQuanto: "", ogniUnita: "g", traQuanto: "", traUnita: "g" };

const numero = (t: string): number => Number(t.trim().replace(",", "."));

/** Il corpo di una scadenza nuova, oppure che cosa manca (una frase). */
export function corpoScadenza(m: ModuloScadenza): ScadenzaCorpo | string {
  const da = parteScadenzaDaChiave(m.da), a = parteScadenzaDaChiave(m.a);
  if (da === undefined || a === undefined) return "Scegli chi paga e chi incassa (anche «Il mondo»).";
  if (da === null && a === null) return "Almeno una parte non è il mondo.";
  if (m.da === m.a) return "Chi paga e chi incassa sono due parti diverse.";
  const q = numero(m.quanto);
  if (!(Number.isFinite(q) && q > 0)) return "Scrivi quanto per volta: un numero maggiore di zero.";
  const oggetto = m.oggetto ? Number(m.oggetto) : null;
  if (oggetto != null && !Number.isInteger(q)) return "Le copie di un oggetto si contano con numeri interi.";
  const ogni = secondiLunghi(m.ogniQuanto, m.ogniUnita), tra = secondiLunghi(m.traQuanto, m.traUnita);
  if (ogni === undefined) return "Ogni quanto: un numero maggiore di zero, oppure vuoto per una volta sola.";
  if (tra === undefined) return "La prima volta: fra quanto, un numero maggiore di zero.";
  if (ogni === null && tra === null) return "Un pagamento che non ricorre dice fra quanto scatta.";
  let residuo: number | null = null;
  if (m.residuo.trim()) {
    residuo = numero(m.residuo);
    if (!(Number.isFinite(residuo) && residuo > 0)) return "Il totale da pagare è un numero maggiore di zero, oppure vuoto.";
  }
  return { testo: m.testo.trim(), da, a, oggetto_id: oggetto, quantita: q, residuo, ogni_s: ogni, ...(tra != null ? { tra_s: tra } : {}) };
}

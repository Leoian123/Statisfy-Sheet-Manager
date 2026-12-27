// D524: i vocabolari chiusi del motore e i loro nomi arrivano dal server (`GET /api/rules`, `vocabolari`, da
// `app/vocabolari.py`): il frontend non ne tiene copie. AppData li imposta all'avvio (come i calendari, D380); le
// funzioni pure li leggono da qui. Prima che arrivino gli elenchi sono vuoti.
import type { Risposte } from "../api/generated/tipi";

export type Opzione = Risposte["Opzione"];
export type UnitaTempo = Risposte["UnitaTempo"];
export type Vocabolari = Risposte["Vocabolari"];

const VUOTI: Vocabolari = {
  romani: [], posizioni: [], distanze: [], unita_tempo: [], turno_secondi: 0, regole: {}, atteggiamenti: [], portatori: [], anteprima_potenza: { gradi: [], fedi: [] },
  visione: { gradi: [], campi: [], osservatori: [], dati: [], narrativo: [], portatori: [], luogo: [] },
  tipi_voce: {}, tipi_abilita: [], tipi_richiesta_abilita: [],
  organizzazioni: { flag: [], generi_requisito: [] },
  comportamenti: { dati_richiesti: {}, un_solo: [], ogni_tipo: { rif: "*", per: [] }, flag_danno: [], si_consumano: [] },
  fonti_punti: [], diario: { title: 0, body: 0, tags: 0, tag: 0, attachments: 0 }, lavoro: { effetti: [], righe_materiale: [], legami: [], stati: [], come: [], modi: [], nuove: [] }, rarita_del_grado: [],
};

let attuali: Vocabolari = VUOTI;

/** Li imposta AppData quando arrivano le regole (e i test con la copia di `tests/vocabolari.json`). */
export function impostaVocabolari(v: Vocabolari | null | undefined): void {
  attuali = v ?? VUOTI;
}

export const voc = (): Vocabolari => attuali;

const ROMANI_OLTRE: [number, string][] = [[1000, "M"], [900, "CM"], [500, "D"], [400, "CD"], [100, "C"], [90, "XC"], [50, "L"],
                                         [40, "XL"], [10, "X"], [9, "IX"], [5, "V"], [4, "IV"], [1, "I"]];
/** Il numero romano di un grado: quelli del server da «—» (0) a X; oltre (X può valere fino a 99) la stessa scrittura. */
export function romano(n: number | null | undefined): string {
  const x = Math.max(0, Math.floor(Number(n) || 0));
  const dal = attuali.romani[x];
  if (dal !== undefined) return dal;
  let resto = x, out = "";
  for (const [v, s] of ROMANI_OLTRE) while (resto >= v) { out += s; resto -= v; }
  return out || "—";
}

/** I secondi di un'unità del tempo di gioco («giorni», «anni»…); i turni dalla regola. 0 se non c'è. */
export function secondiUnita(chiave: string): number {
  if (chiave === "turni") return attuali.turno_secondi;
  return attuali.unita_tempo.find((u) => u.chiave === chiave)?.secondi ?? 0;
}
/** D528: il valore di una regola del Master che il server manda (`REGOLE_PER_IL_CLIENT` di app/vocabolari.py); 0 prima
 *  che arrivi. I testi che citano un numero di regola lo leggono da qui, mai da una copia. */
export const regola = (chiave: string): number => attuali.regole[chiave] ?? 0;
/** Lo stesso, scritto all'italiana («1,5»). */
export const regolaTesto = (chiave: string): string => regola(chiave).toLocaleString("it-IT");
export const turnoSecondi = (): number => attuali.turno_secondi;
/** I secondi di un giorno e di un anno di gioco (un anno = 360 giorni, D315), dal server. */
export const secondiGiorno = (): number => secondiUnita("giorni");
export const secondiAnno = (): number => secondiUnita("anni");

/** Il nome di un tipo di voce del catalogo; un tipo che il server non nomina si mostra com'è. */
export const nomeTipoVoce = (tipo: string): string => attuali.tipi_voce[tipo] ?? tipo;
/** Il nome di un tipo di abilità («Passiva»), o il plurale («Passive»). */
export function nomeTipoAbilita(tipo: string, plurale = false): string {
  const t = attuali.tipi_abilita.find((x) => x.v === tipo);
  return t ? (plurale ? t.plurale : t.nome) : tipo;
}

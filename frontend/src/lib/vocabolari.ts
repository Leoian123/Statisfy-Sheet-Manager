// D524: i vocabolari chiusi del motore e i loro nomi arrivano dal server (`GET /api/rules`, `vocabolari`, da
// `app/vocabolari.py`): il frontend non ne tiene copie. AppData li imposta all'avvio (come i calendari, D380); le
// funzioni pure li leggono da qui. Prima che arrivino gli elenchi sono vuoti.

export interface Opzione { v: string; nome: string }
export interface UnitaTempo { chiave: string; uno: string; tanti: string; secondi: number }

export interface Vocabolari {
  romani: string[];
  posizioni: string[];
  /** le posizioni sull'asse della distanza, in ordine (quelle che «sposta» muove) */
  distanze: string[];
  /** le unità del tempo di gioco (app/mech.py `CD_SECONDI`): minuti, ore, giorni, settimana, mesi (30 g), anni (360 g, D315) */
  unita_tempo: UnitaTempo[];
  /** la regola `turno_secondi` (D461) */
  turno_secondi: number;
  /** D528: i numeri delle regole che i testi del client citano, per chiave (`regola`) */
  regole: Record<string, number>;
  /** D528: gli atteggiamenti di un PNG, in ordine, con il nome mostrato */
  atteggiamenti: Opzione[];
  /** D522: i tipi di portatore (PG, PNG, esemplare) con il nome mostrato */
  portatori: { v: string; nome: string; plurale: string }[];
  /** i gradi e i valori di Fede dell'anteprima della potenza di un miracolo (D16, D67) */
  anteprima_potenza: { gradi: number[]; fedi: number[] };
  visione: {
    gradi: string[]; campi: Opzione[]; osservatori: Opzione[]; dati: Opzione[];
    /** i dati che si sanno o no (D373): grado 0 o 3, senza campo */
    narrativo: string[];
    /** i dati che hanno campi */
    portatori: string[];
  };
  /** tipo di voce → nome mostrato */
  tipi_voce: Record<string, string>;
  tipi_abilita: { v: string; nome: string; plurale: string }[];
  tipi_richiesta_abilita: string[];
  fiducia: string[];
  organizzazioni: {
    flag: { v: string; nome: string; spiega: string }[];
    generi_requisito: { v: string; nome: string; tipo_voce: string | null }[];
  };
  comportamenti: {
    dati_richiesti: Record<string, string | null>;
    un_solo: string[];
    ogni_tipo: { rif: string; per: string[] };
    flag_danno: string[];
    si_consumano: string[];
  };
  /** le origini dei punti di una statistica, in ordine (i nomi in `RulesConfig.sources`) */
  fonti_punti: string[];
  slot: string[];
  diario: { title: number; body: number; tags: number; tag: number; attachments: number };
  /** per ogni grado di maestria da 0 a 10, la chiave della rarità del suo colore */
  rarita_del_grado: string[];
}

const VUOTI: Vocabolari = {
  romani: [], posizioni: [], distanze: [], unita_tempo: [], turno_secondi: 0, regole: {}, atteggiamenti: [], portatori: [], anteprima_potenza: { gradi: [], fedi: [] },
  visione: { gradi: [], campi: [], osservatori: [], dati: [], narrativo: [], portatori: [] },
  tipi_voce: {}, tipi_abilita: [], tipi_richiesta_abilita: [], fiducia: [],
  organizzazioni: { flag: [], generi_requisito: [] },
  comportamenti: { dati_richiesti: {}, un_solo: [], ogni_tipo: { rif: "*", per: [] }, flag_danno: [], si_consumano: [] },
  fonti_punti: [], slot: [], diario: { title: 0, body: 0, tags: 0, tag: 0, attachments: 0 }, rarita_del_grado: [],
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

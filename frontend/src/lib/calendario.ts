import { secondiGiorno } from "./vocabolari.ts";
// I calendari sullo schermo (D380): la lettura dell'orologio della campagna, **gemella** di app/calendari.py
// (`data`, `secondi`, `testo`). I casi di prova comuni (tests/calendario.casi.json) tengono identiche le due copie:
// cambiarne una vuol dire cambiare l'altra. Nessun altro punto dello schermo calcola una data.


export interface Calendario {
  id: number; nome: string;
  /** secondi del calendario per secondo di gioco (Aethermoor 1/1, il mondo reale 1/3) */
  rapporto: { num: number; den: number };
  /** la data all'apertura dell'MMO: l'anno, il giorno dell'anno (da 0), i secondi del giorno */
  inizio: { anno: number; giorno: number; secondi: number };
  settimana_scarto: number;
  mesi: { id: number; nome: string; giorni: number }[];
  settimana: { id: number; nome: string }[];
  /** `all_anno` escluso: l'anno in cui comincia l'era dopo (null = ancora aperta) */
  ere: { id: number; nome: string; dall_anno: number; all_anno: number | null }[];
  principale?: boolean;
}

export interface DataCalendario {
  calendario_id: number; anno: number; mese: { id: number; nome: string; ordine: number };
  giorno: number; giorno_anno: number; settimana: { id: number; nome: string } | null;
  era: { id: number; nome: string } | null; ora: number; minuto: number; secondo: number; testo: string;
}

const div = (a: number, b: number): number => Math.floor(a / b);

export const annoS = (d: Calendario): number => d.mesi.reduce((s, m) => s + m.giorni, 0) * secondiGiorno();

const inizioS = (d: Calendario): number => d.inizio.anno * annoS(d) + d.inizio.giorno * secondiGiorno() + d.inizio.secondi;

const delCalendario = (d: Calendario, ora: number): number =>
  inizioS(d) + div(Math.trunc(ora) * d.rapporto.num, d.rapporto.den);

const due = (n: number): string => String(n).padStart(2, "0");

/** «domenica 1 gennaio 2045 · 08:05», «1 Primo mese 1844 · 00:00». */
export function testo(x: Omit<DataCalendario, "testo">): string {
  return `${x.settimana ? `${x.settimana.nome} ` : ""}${x.giorno} ${x.mese.nome} ${x.anno} · ${due(x.ora)}:${due(x.minuto)}`;
}

/** Che giorno è nel calendario `d` all'ora `ora` dell'orologio. Prima dell'apertura (ora < 0) vale l'apertura. */
export function data(d: Calendario, ora: number): DataCalendario {
  const cs = delCalendario(d, Math.max(0, Math.trunc(ora)));
  const aS = annoS(d);
  const anno = div(cs, aS), resto = cs - anno * aS;
  const giornoAnno = div(resto, secondiGiorno()), nelGiorno = resto - giornoAnno * secondiGiorno();
  let r = giornoAnno, ordine = 0;
  for (; ordine < d.mesi.length - 1; ordine++) {
    if (r < d.mesi[ordine].giorni) break;
    r -= d.mesi[ordine].giorni;
  }
  const mese = d.mesi[ordine];
  const g = d.settimana.length ? d.settimana[(div(cs, secondiGiorno()) + d.settimana_scarto) % d.settimana.length] : null;
  const e = d.ere.find((x) => x.dall_anno <= anno && (x.all_anno == null || anno < x.all_anno));
  const h = div(nelGiorno, 3600), s = nelGiorno - h * 3600, mi = div(s, 60);
  const out: Omit<DataCalendario, "testo"> = {
    calendario_id: d.id, anno, mese: { id: mese.id, nome: mese.nome, ordine }, giorno: r + 1,
    giorno_anno: giornoAnno + 1, settimana: g ? { id: g.id, nome: g.nome } : null,
    era: e ? { id: e.id, nome: e.nome } : null, ora: h, minuto: mi, secondo: s - mi * 60,
  };
  return { ...out, testo: testo(out) };
}

/** L'ora dell'orologio a cui il calendario legge quella data (`mese` = l'ordine, da 0; `giorno` da 1); null se la
 *  data non c'è o viene prima dell'apertura dell'MMO. */
export function secondi(d: Calendario, anno: number, mese: number, giorno: number, ora = 0, minuto = 0): number | null {
  if (![anno, mese, giorno, ora, minuto].every(Number.isInteger)) return null;
  if (anno < 0 || mese < 0 || mese >= d.mesi.length || giorno < 1 || giorno > d.mesi[mese].giorni
    || ora < 0 || ora > 23 || minuto < 0 || minuto > 59) return null;
  const prima = d.mesi.slice(0, mese).reduce((s, m) => s + m.giorni, 0);
  const cs = anno * annoS(d) + (prima + giorno - 1) * secondiGiorno() + ora * 3600 + minuto * 60;
  const delta = cs - inizioS(d);
  if (delta < 0) return null;
  return -div(-(delta * d.rapporto.den), d.rapporto.num);
}

// ---------------------------------------------------------------- i calendari della campagna, scaricati una volta

let caricati: Calendario[] = [];

/** I calendari della campagna (dal server, il principale per primo): li imposta chi li scarica (App). */
export function impostaCalendari(c: Calendario[]): void { caricati = [...c]; }
export const calendari = (): Calendario[] => caricati;
export const principale = (): Calendario | null => caricati[0] ?? null;

/** Il giorno dell'orologio dall'apertura, come si leggeva prima dei calendari («Giorno 100 · 08:05»). */
function senzaCalendari(ora: number): string {
  const s = Math.max(0, Math.trunc(ora));
  const g = div(s, secondiGiorno()), r = s - g * secondiGiorno();
  return `Giorno ${g} · ${due(div(r, 3600))}:${due(div(r % 3600, 60))}`;
}

/** Un'ora dell'orologio scritta con il calendario principale. */
export const testoData = (ora: number): string => {
  const p = principale();
  return p ? data(p, ora).testo : senzaCalendari(ora);
};

/** La stessa ora in tutti i calendari, una riga ciascuno (per il dettaglio al passaggio), con l'era. */
export const righeDate = (ora: number): string[] => caricati.map((c) => {
  const x = data(c, ora);
  return `${c.nome}: ${x.testo}${x.era ? ` (${x.era.nome})` : ""}`;
});

/** D504: un'ora dell'orologio in breve, senza anno né giorno della settimana: «25 Quarto mese · 12:02» (senza
 *  calendari «Giorno 100 · 12:02»). Per le righe strette: novità e registri. */
export const testoBreve = (ora: number): string => {
  const p = principale();
  if (!p) return senzaCalendari(ora);
  const x = data(p, ora);
  return `${x.giorno} ${x.mese.nome} · ${due(x.ora)}:${due(x.minuto)}`;
};

/** L'ora vera (ISO) scritta per il passaggio del mouse: «08/12/26, 10:15». Vuota se non si legge. */
export const testoOraVera = (iso: string): string => {
  const d = new Date(iso);
  return Number.isNaN(d.getTime()) ? "" : d.toLocaleString("it-IT", { dateStyle: "short", timeStyle: "short" });
};

/** **D504: l'ora mostrata da novità e registri** (risposta dell'8 dicembre): l'ora del mondo, e l'ora vera al passaggio
 *  del mouse. Una riga di prima, senza ora del mondo, mostra l'ora vera (`vera` dice come scriverla). */
export function oraMostrata(oraGioco: number | null | undefined, iso: string,
  vera: (iso: string) => string = testoOraVera, soloOra = false): { testo: string; title: string } {
  const reale = testoOraVera(iso);
  const dettaglio = reale ? `Ora vera: ${reale}` : "";
  if (oraGioco == null) return { testo: vera(iso), title: dettaglio };
  if (!soloOra) return { testo: testoBreve(oraGioco), title: dettaglio };
  // una colonna stretta: solo l'ora del mondo; la data del mondo e l'ora vera al passaggio
  return { testo: oraDelMondo(oraGioco), title: [testoBreve(oraGioco), dettaglio].filter(Boolean).join(" · ") };
}

/** «12:02»: l'ora del giorno nel calendario principale (senza calendari, del giorno dall'apertura). */
export const oraDelMondo = (ora: number): string => {
  const p = principale();
  if (!p) { const r = Math.max(0, Math.trunc(ora)) % secondiGiorno(); return `${due(div(r, 3600))}:${due(div(r % 3600, 60))}`; }
  const x = data(p, ora);
  return `${due(x.ora)}:${due(x.minuto)}`;
};

/* D513: la conferma nella pagina al posto di window.confirm (D503 l'aveva fatto solo nello scontro).
   `conferma(testo)` apre la domanda e risolve vero con «Sì», falso con «No» o Esc; `chiediTesto(testo, iniziale)` fa lo
   stesso al posto di window.prompt: risolve il testo scritto con «Ok» o Invio, null con «Annulla» o Esc. La mostra
   components/Conferme.tsx, montato una volta in App. Una domanda nuova mentre un'altra è aperta chiude la prima con
   «No» (null per un testo). */

/** `iniziale` c'è solo se la domanda vuole un testo: è ciò che il campo mostra all'inizio. */
export interface Domanda { id: number; testo: string; iniziale?: string }

/** La risposta: vero o falso («Sì», «No»), oppure il testo scritto. */
type Risposta = boolean | string;

let aperta: { domanda: Domanda; risolvi: (r: Risposta) => void } | null = null;
let prossimo = 1;
const ascoltatori = new Set<() => void>();
const avvisa = () => ascoltatori.forEach((f) => f());

function apri(testo: string, risolvi: (r: Risposta) => void, iniziale?: string): void {
  if (aperta) aperta.risolvi(false);
  aperta = { domanda: { id: prossimo++, testo, ...(iniziale !== undefined ? { iniziale } : {}) }, risolvi };
  avvisa();
}

/** Chiede conferma nella pagina: vero se si risponde «Sì». */
export const conferma = (testo: string): Promise<boolean> =>
  new Promise((risolvi) => apri(testo, (r) => risolvi(r === true)));

/** Chiede un testo nella pagina: quello scritto (anche vuoto), null se si annulla. */
export const chiediTesto = (testo: string, iniziale = ""): Promise<string | null> =>
  new Promise((risolvi) => apri(testo, (r) => risolvi(typeof r === "string" ? r : null), iniziale));

/** Risponde alla domanda aperta (se c'è) e la chiude: vero o falso, oppure il testo scritto. */
export function rispondi(r: Risposta): void {
  const a = aperta;
  if (!a) return;
  aperta = null;
  a.risolvi(r);
  avvisa();
}

/** Un tasto premuto mentre la domanda è aperta: Esc vale «No». Vero se il tasto è stato usato. */
export function tasto(key: string): boolean {
  if (!aperta || key !== "Escape") return false;
  rispondi(false);
  return true;
}

export const domandaAperta = (): Domanda | null => aperta?.domanda ?? null;

export function ascolta(f: () => void): () => void {
  ascoltatori.add(f);
  return () => { ascoltatori.delete(f); };
}

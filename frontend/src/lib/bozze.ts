// Bozze durature degli editor del catalogo (studio sull'inserimento, piano E). Il modulo aperto si copia nel
// localStorage del browser a ogni modifica; riaprendo la stessa voce (o «nuova») la bozza si propone. Il localStorage
// può mancare o rifiutare (finestra privata, spazio pieno): ogni accesso è protetto e, se fallisce, l'editor funziona
// come prima, senza bozza. Le bozze restano in questo browser: non vanno al server né agli altri.
// Testate in tests/scelta.test.ts.

/** Ciò che serve del localStorage (lo si sostituisce nei test). */
export interface Deposito { getItem(k: string): string | null; setItem(k: string, v: string): void; removeItem(k: string): void }

export interface BozzaSalvata<T> { quando: string; dati: T }

const PREFISSO = "statisfy:bozza:";
/** Oltre questo tempo una bozza non si propone più (e si toglie). */
export const VITA_MS = 30 * 24 * 3600 * 1000;

export const chiaveBozza = (sezione: string, voce: number | "nuova") => `${PREFISSO}${sezione}:${voce}`;

export function deposito(): Deposito | null {
  try { return typeof localStorage === "undefined" ? null : localStorage; } catch { return null; }
}

export function leggiBozza<T>(d: Deposito | null, chiave: string, ora = Date.now()): BozzaSalvata<T> | null {
  if (!d) return null;
  try {
    const s = d.getItem(chiave);
    if (!s) return null;
    const b = JSON.parse(s) as BozzaSalvata<T>;
    if (!b || typeof b !== "object" || !("dati" in b) || typeof b.quando !== "string") return null;
    const t = Date.parse(b.quando);
    if (!Number.isFinite(t) || ora - t > VITA_MS) { togliBozza(d, chiave); return null; }
    return b;
  } catch {
    return null;
  }
}

export function scriviBozza<T>(d: Deposito | null, chiave: string, dati: T, ora = new Date()): boolean {
  if (!d) return false;
  try { d.setItem(chiave, JSON.stringify({ quando: ora.toISOString(), dati })); return true; } catch { return false; }
}

export function togliBozza(d: Deposito | null, chiave: string): void {
  if (!d) return;
  try { d.removeItem(chiave); } catch { /* niente da fare: la bozza resta */ }
}

/** Due moduli sono uguali se lo sono le loro forme JSON (i moduli sono dati semplici). */
export function uguali(a: unknown, b: unknown): boolean {
  try { return JSON.stringify(a) === JSON.stringify(b); } catch { return false; }
}

// ---------------------------------------------------------------- modifiche non salvate

/** I moduli aperti con modifiche non salvate (una chiave per modulo). */
const sporchi = new Set<string>();

export function segnaModifiche(chiave: string, sporco: boolean): void {
  if (sporco) sporchi.add(chiave); else sporchi.delete(chiave);
}
export const ciSonoModifiche = () => sporchi.size > 0;

/** Prima di cambiare voce: vero se si può andare (nessuna modifica, oppure chi usa conferma). La bozza resta. */
export async function puoiLasciare(conferma: (testo: string) => boolean | Promise<boolean>): Promise<boolean> {
  if (!ciSonoModifiche()) return true;
  const ok = await conferma("Ci sono modifiche non salvate. Lasciarle? Restano come bozza in questo browser: riaprendo la voce si ripropongono.");
  if (ok) sporchi.clear();
  return ok;
}

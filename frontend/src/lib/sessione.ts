// La sessione che resta aperta (D505): regole lato client. Il limite vero lo tiene il server: un token vale 7 giorni
// dall'ultimo rinnovo (POST /api/auth/rinnova) e un token scaduto non si rinnova. Il client chiede il rinnovo solo
// se l'utente ha fatto qualcosa (clic, tasti, tocchi) dopo l'ultimo token: il polling delle pagine non conta.
import { passwordError } from "./admin.ts";

/** Dopo quanto un token si rinnova, se l'utente è attivo (secondi): un rinnovo all'ora al più. */
export const RINNOVO_DOPO_S = 60 * 60;
/** Quanto prima della scadenza compare l'avviso «Resta dentro» (secondi). */
export const AVVISO_PRIMA_S = 10 * 60;

export interface ClaimSessione { sub: string; iat: number; exp: number; sid: string }

/** I claim del token che servono qui, letti senza verificarne la firma (la verifica è del server); null se non si leggono. */
export function claimDi(token: string | null | undefined): ClaimSessione | null {
  if (!token) return null;
  const parti = token.split(".");
  if (parti.length !== 3) return null;
  try {
    const b64 = parti[1].replace(/-/g, "+").replace(/_/g, "/");
    const json = JSON.parse(atob(b64 + "=".repeat((4 - (b64.length % 4)) % 4))) as Record<string, unknown>;
    const iat = Number(json.iat), exp = Number(json.exp);
    if (!Number.isFinite(exp)) return null;
    return { sub: String(json.sub ?? ""), iat: Number.isFinite(iat) ? iat : exp, exp, sid: String(json.sid ?? json.jti ?? "") };
  } catch {
    return null;
  }
}

/** Il token va rinnovato adesso? Solo se non è scaduto, ha almeno un'ora e l'utente ha fatto qualcosa dopo che è
 *  stato emesso. Tempi in secondi. */
export function daRinnovare(c: ClaimSessione | null, adesso: number, ultimaAttivita: number): boolean {
  if (!c || c.exp <= adesso) return false;
  return adesso - c.iat >= RINNOVO_DOPO_S && ultimaAttivita > c.iat;
}

/** Minuti interi che restano se la scadenza è entro l'avviso (almeno 1), altrimenti null. */
export function minutiAllaScadenza(c: ClaimSessione | null, adesso: number): number | null {
  if (!c) return null;
  const s = c.exp - adesso;
  if (s <= 0 || s > AVVISO_PRIMA_S) return null;
  return Math.max(1, Math.ceil(s / 60));
}

/** Un altro token nello stesso spazio del browser è dello stesso utente? (un rinnovo in un'altra scheda non ricarica) */
export function stessoUtente(a: string | null, b: string | null): boolean {
  const ca = claimDi(a), cb = claimDi(b);
  return !!ca && !!cb && ca.sub !== "" && ca.sub === cb.sub;
}

/** Il primo errore del modulo di rientro, o null: la password nuova con le regole degli account, scritta due volte. */
export function erroreModuloRientro(username: string, password: string, password2: string): string | null {
  const p = passwordError(password, username);
  if (p) return `Password: ${p}`;
  if (password !== password2) return "Le due password non coincidono.";
  return null;
}

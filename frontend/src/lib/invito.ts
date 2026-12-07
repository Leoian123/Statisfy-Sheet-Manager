// Link d'invito (D487): regole lato client. Il server applica comunque le stesse (app/inviti.py, app/accounts.py):
// qui servono solo ad avvisare prima di inviare.
import { passwordError, usernameError } from "./admin.ts";

export const GIORNI_PREDEFINITI = 7;
export const GIORNI_MIN = 1;
export const GIORNI_MAX = 30;

/** Il link intero da dare al giocatore: l'indirizzo del sito più il percorso che il server dà una volta sola. */
export function linkInvito(origin: string, percorso: string): string {
  return `${origin.replace(/\/+$/, "")}${percorso.startsWith("/") ? "" : "/"}${percorso}`;
}

/** Giorni di validità accettati dal server (interi da 1 a 30); null se il valore non va. */
export function giorniValidi(testo: string): number | null {
  const t = testo.trim();
  if (!/^\d+$/.test(t)) return null;
  const n = Number(t);
  return n >= GIORNI_MIN && n <= GIORNI_MAX ? n : null;
}

export interface ModuloInvito { username: string; password: string; password2: string }

/** Il primo errore del modulo di chi apre il link, o null. Nome utente e password con le regole degli account. */
export function erroreModuloInvito(m: ModuloInvito): string | null {
  const u = usernameError(m.username);
  if (u) return `Nome utente: ${u}`;
  const p = passwordError(m.password, m.username);
  if (p) return `Password: ${p}`;
  if (m.password !== m.password2) return "Le due password non coincidono.";
  return null;
}

/** «scade tra 6 g», «scade tra 5 h», «scade tra pochi minuti», «scaduto». */
export function scadenza(iso: string, now = Date.now()): string {
  const t = Date.parse(iso);
  if (!Number.isFinite(t)) return "";
  const s = Math.round((t - now) / 1000);
  if (s <= 0) return "scaduto";
  if (s < 3600) return "scade tra pochi minuti";
  if (s < 86400) return `scade tra ${Math.floor(s / 3600)} h`;
  return `scade tra ${Math.floor(s / 86400)} g`;
}

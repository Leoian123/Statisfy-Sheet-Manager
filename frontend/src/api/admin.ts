// API dell'amministrazione (/api/admin, solo Master): account, ruoli, password provvisorie, assegnazione dei PG.
import { request } from "./client";
import type { Role } from "./types";

export interface AdminChar { id: number; name: string; classe: string; level: number }
export interface AdminUser {
  id: number;
  username: string;
  display_name: string;
  role: Role;
  active: boolean;
  must_change_password: boolean;
  /** ISO, "" se l'account è precedente all'amministrazione */
  created_at: string;
  /** ISO, "" se non è mai entrato */
  last_login_at: string;
  is_self: boolean;
  characters: AdminChar[];
  /** D487: l'invito da cui l'account è nato (null se l'ha creato il Master) */
  invito: { id: number; creato_at: string } | null;
  /** D505: il link di rientro ancora aperto (null se non c'è); mai il segreto */
  rientro: { id: number; creato_at: string; scade_at: string } | null;
}
export interface NewUser { username: string; display_name?: string; role: Role; password?: string }
export interface UserPatch { username?: string; display_name?: string; role?: Role; active?: boolean }
/** La password provvisoria arriva una sola volta: il server conserva solo l'hash. */
export interface WithTemp { user: AdminUser; temporary_password?: string }
export interface AdminLogEntry { id: number; at: string; actor: string; action: string; target: string; detail: string }
export type StatoInvito = "aperto" | "usato" | "ritirato" | "scaduto";
export interface InvitoAccount { id: number; username: string; display_name: string }
/** Un invito come lo vede il Master: mai il segreto. Date ISO; "" = non ancora. */
export interface Invito {
  id: number;
  stato: StatoInvito;
  nome_suggerito: string;
  creato_da: InvitoAccount | null;
  creato_at: string;
  scade_at: string;
  usato_at: string;
  ritirato_at: string;
  /** l'account nato dall'invito */
  account: InvitoAccount | null;
}
export interface NuovoInvito { giorni?: number; nome_suggerito?: string }
/** Il segreto e il percorso del link arrivano una sola volta: il server conserva solo l'impronta. */
export interface InvitoCreato { invito: Invito; segreto: string; percorso: string }
/** D505: il link di rientro appena creato. Il segreto e il percorso arrivano una sola volta. */
export interface RientroCreato {
  user: AdminUser; rientro: { id: number; creato_at: string; scade_at: string }; segreto: string; percorso: string;
}
export interface Assigned { id: number; name: string; owner_id: number; owner_name: string }

const enc = encodeURIComponent;

export const adminApi = {
  users: () => request<AdminUser[]>("GET", "/admin/users"),
  create: (u: NewUser) => request<WithTemp>("POST", "/admin/users", u),
  patch: (id: number, p: UserPatch) => request<AdminUser>("PATCH", `/admin/users/${enc(id)}`, p),
  resetPassword: (id: number) => request<WithTemp>("POST", `/admin/users/${enc(id)}/reset-password`),
  rientro: (id: number) => request<RientroCreato>("POST", `/admin/users/${enc(id)}/rientro`),
  logoutAll: (id: number) => request<void>("POST", `/admin/users/${enc(id)}/logout-all`),
  remove: (id: number) => request<void>("DELETE", `/admin/users/${enc(id)}`),
  assign: (charId: number, ownerId: number) =>
    request<Assigned>("PATCH", `/admin/characters/${enc(charId)}/owner`, { owner_id: ownerId }),
  inviti: (tutti = false) => request<Invito[]>("GET", `/admin/inviti${tutti ? "?tutti=true" : ""}`),
  invita: (i: NuovoInvito) => request<InvitoCreato>("POST", "/admin/inviti", i),
  ritiraInvito: (id: number) => request<Invito>("POST", `/admin/inviti/${enc(id)}/ritira`),
  log: (limit = 50) => request<AdminLogEntry[]>("GET", `/admin/log?limit=${enc(limit)}`),
};

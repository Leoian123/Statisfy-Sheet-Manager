// API dell'amministrazione (/api/admin, solo Master): account, ruoli, password provvisorie, assegnazione dei PG.
import type { Risposte } from "./generated/tipi";
import { request } from "./client";
import type { Role } from "./types";

export type AdminChar = Risposte["AdminChar"];
export type AdminUser = Risposte["AdminUser"];
export interface NewUser { username: string; display_name?: string; role: Role; password?: string }
export interface UserPatch { username?: string; display_name?: string; role?: Role; active?: boolean }
export type WithTemp = Risposte["WithTemp"];
export type AdminLogEntry = Risposte["AdminLogEntry"];
export type StatoInvito = Risposte["StatoInvito"];
export type InvitoAccount = Risposte["InvitoAccount"];
export type Invito = Risposte["Invito"];
export interface NuovoInvito { giorni?: number; nome_suggerito?: string }
export type InvitoCreato = Risposte["InvitoCreato"];
export type RientroCreato = Risposte["RientroCreato"];
export type Assigned = Risposte["Assigned"];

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

// Rotte pubbliche del link di rientro (D505): chi non riesce più a entrare apre il link del Master e sceglie una
// password nuova; le altre sessioni del suo account si chiudono.
import type { Risposte } from "./generated/tipi";
import { request } from "./client";
import type { LoginResponse } from "./types";

export type RientroInfo = Risposte["RientroInfo"];

const enc = encodeURIComponent;

export const rientroApi = {
  info: (segreto: string) => request<RientroInfo>("GET", `/auth/rientro/${enc(segreto)}`),
  usa: (segreto: string, password: string) => request<LoginResponse>("POST", `/auth/rientro/${enc(segreto)}`, { password }),
};

// Studiare al tavolo (D719; `/api/characters/{id}/studio`): che cosa un PG ha aperto, aprire e chiudere fuori da uno
// scontro. Dentro uno scontro si fa con `battleApi.apriStudio` e `battleApi.chiudiStudio`.
import type { Risposte } from "./generated/tipi";
import { request } from "./client";

export type StudioAperto = Risposte["StudioAperto"];
export type StudioScelte = Risposte["StudioScelte"];
/** Una copia sua, oppure un oggetto non suo (solo il Master); `abilita_id` vuota = legge e basta. */
export interface ApreCorpo { copia_id?: number; oggetto_id?: number; abilita_id?: number }

const url = (pgId: number) => `/characters/${encodeURIComponent(pgId)}/studio`;

export const studioApi = {
  leggi: (pgId: number) => request<StudioScelte>("GET", url(pgId)),
  apri: (pgId: number, corpo: ApreCorpo) => request<Risposte["StudioEsito"]>("POST", url(pgId), corpo),
  chiudi: (pgId: number) => request<Risposte["StudioEsito"]>("DELETE", url(pgId)),
};

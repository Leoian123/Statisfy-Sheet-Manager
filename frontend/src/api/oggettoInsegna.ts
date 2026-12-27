// Che cosa insegna un oggetto e fino a che grado (D699, revisione 0167), solo Master. Le regole stanno nel server.
import type { Risposte } from "./generated/tipi";
import { request } from "./client";

export type InsegnaRiga = Risposte["InsegnaRiga"];
export type InsegnaDi = Risposte["InsegnaDi"];

export const insegnaApi = {
  di: (oggettoId: number) => request<InsegnaDi>("GET", `/catalogo/oggetti/${oggettoId}/insegna`),
  /** Le scrive tutte. */
  imposta: (oggettoId: number, insegna: { abilita_id: number; grado_max: number }[]) =>
    request<InsegnaDi>("PUT", `/catalogo/oggetti/${oggettoId}/insegna`, { insegna }),
};

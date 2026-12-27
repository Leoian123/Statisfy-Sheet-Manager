// Che cosa insegna un oggetto, fino a che grado (D699) e quanto è difficile (D702), solo Master. Le regole stanno nel server.
import type { Risposte } from "./generated/tipi";
import { request } from "./client";

export type InsegnaRiga = Risposte["InsegnaRiga"];
export type InsegnaDi = Risposte["InsegnaDi"];

export const insegnaApi = {
  di: (oggettoId: number) => request<InsegnaDi>("GET", `/catalogo/oggetti/${oggettoId}/insegna`),
  /** Le scrive tutte. */
  imposta: (oggettoId: number, insegna: { abilita_id: number; grado_max: number; difficolta: number | null }[]) =>
    request<InsegnaDi>("PUT", `/catalogo/oggetti/${oggettoId}/insegna`, { insegna }),
};

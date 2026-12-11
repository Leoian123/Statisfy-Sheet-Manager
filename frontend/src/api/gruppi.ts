// Il gruppo (D125, /api/gruppi, solo Master): chi viaggia insieme. Fuori dagli scontri «alleati» sono i membri del
// proprio gruppo, e due portatori dello stesso gruppo sono «insieme» (D126): uno status «finché l'origine lo mantiene»
// (D124) resta finché chi lo mantiene e chi lo porta sono insieme. Le regole le applica solo il server.
import { request } from "./client";
import type { TipoPortatore } from "../lib/portatori";

export interface Membro { tipo: TipoPortatore; id: number; nome: string }
/** `capogruppo` (D251): il membro che riceve le ricompense «una sola» di una missione e poi le divide */
export interface Gruppo { id: number; nome: string; creato_at: string; membri: Membro[]; capogruppo?: { tipo: TipoPortatore; id: number; nome: string } | null }
export interface Gruppi {
  gruppi: Gruppo[];
  /** fra chi si scelgono i membri: PG, PNG, esemplari di creature vivi */
  portatori: Record<TipoPortatore, { id: number; nome: string }[]>;
  /** chi era in un altro gruppo ed è passato a questo (un portatore sta in un gruppo solo) */
  spostati?: { nome: string; da: string }[];
  /** D480: chi è entrato a un presente diverso da quello del gruppo (avanti: resta dov'è e decide il Master) */
  tempo?: { pg: { id: number; nome: string }; presente: number; presente_gruppo: number | null; testo: string }[];
  /** ciò che le passive «sempre» hanno portato sui compagni */
  arrivati?: { portatore: string; nome: string }[];
  id?: number;
}
type MembroIn = { tipo: TipoPortatore; id: number };

export const gruppiApi = {
  elenco: () => request<Gruppi>("GET", "/gruppi"),
  crea: (nome: string, membri: MembroIn[]) => request<Gruppi>("POST", "/gruppi", { nome, membri }),
  modifica: (id: number, body: { nome?: string; membri?: MembroIn[]; capogruppo?: MembroIn | null }) => request<Gruppi>("PATCH", `/gruppi/${id}`, body),
  /** D359: sciogliere un gruppo lo archivia (la storia e i membri di allora restano) */
  sciogli: (id: number) => request<Gruppi>("POST", `/gruppi/${id}/sciogli`),
  allinea: (id: number) => request<Gruppi>("POST", `/gruppi/${id}/allinea`),
  /** chi mantiene degli status smette di mantenerli (D124), fuori dagli scontri */
  smetti: (tipo: TipoPortatore, id: number, abilitaId?: number) =>
    request<{ tolti: { id: number; nome?: string; portatore: string }[] }>("POST", "/gruppi/mantenuti/smetti",
      { tipo, id, ...(abilitaId != null ? { abilita_id: abilitaId } : {}) }),
};

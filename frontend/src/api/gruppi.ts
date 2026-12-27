// Il gruppo (D125, /api/gruppi, solo Master): chi viaggia insieme. Fuori dagli scontri «alleati» sono i membri del
// proprio gruppo, e due portatori dello stesso gruppo sono «insieme» (D126): uno status «finché l'origine lo mantiene»
// (D124) resta finché chi lo mantiene e chi lo porta sono insieme. Le regole le applica solo il server.
import type { Risposte } from "./generated/tipi";
import { request } from "./client";
import type { TipoPortatore } from "../lib/portatori";

export type MembroGruppo = Risposte["MembroGruppo"];
export type Gruppo = Risposte["Gruppo"];
export type Gruppi = Risposte["Gruppi"];
type MembroIn = { tipo: TipoPortatore; id: number };

export const gruppiApi = {
  elenco: () => request<Gruppi>("GET", "/gruppi"),
  crea: (nome: string, membri: MembroIn[]) => request<Gruppi>("POST", "/gruppi", { nome, membri }),
  modifica: (id: number, body: { nome?: string; membri?: MembroIn[]; capogruppo?: MembroIn | null; exp_modo?: Gruppo["exp_modo"] }) => request<Gruppi>("PATCH", `/gruppi/${id}`, body),
  /** D359: sciogliere un gruppo lo archivia (la storia e i membri di allora restano) */
  sciogli: (id: number) => request<Gruppi>("POST", `/gruppi/${id}/sciogli`),
  allinea: (id: number) => request<Gruppi>("POST", `/gruppi/${id}/allinea`),
  /** chi mantiene degli status smette di mantenerli (D124), fuori dagli scontri */
  smetti: (tipo: TipoPortatore, id: number, abilitaId?: number) =>
    request<Risposte["GruppiMantenutiSmettiNuovoEsito"]>("POST", "/gruppi/mantenuti/smetti",
      { tipo, id, ...(abilitaId != null ? { abilita_id: abilitaId } : {}) }),
};

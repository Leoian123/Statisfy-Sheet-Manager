/* D554: le voci del catalogo che un'offerta del Master dà a un PG oltre agli oggetti (una razza, un titolo, un
   talento, uno status…). Si sceglie fra le voci che l'editor delle missioni già riceve dal server, con ciò che il loro
   tipo dichiara: si danno, non sono a quantità (gli oggetti vanno fra le voci con la quantità), e non chiedono una
   durata scritta (D284). Funzioni pure. */
import type { Opzione } from "./scelta";

export interface VoceDono { id: number; nome: string; tipo: string; tipo_nome: string; si_da: boolean; quantita: boolean; durata_necessaria?: boolean; sapere?: boolean }
export interface DonoScelto { voce_id: number; nome: string; tipo_nome: string; sapere?: boolean }

/** Le voci che si possono aggiungere, raggruppate per tipo; non quelle già scelte. */
export function opzioniDoni(voci: VoceDono[], scelti: DonoScelto[]): Opzione[] {
  const presi = new Set(scelti.map((d) => d.voce_id));
  return voci.filter((v) => v.si_da && !v.quantita && !v.durata_necessaria && !presi.has(v.id))
    .map((v) => ({ value: String(v.id), nome: v.nome, gruppo: v.tipo_nome }));
}

export function aggiungiDono(scelti: DonoScelto[], voci: VoceDono[], value: string): DonoScelto[] {
  const v = voci.find((x) => String(x.id) === value);
  if (!v || scelti.some((d) => d.voce_id === v.id)) return scelti;
  return [...scelti, { voce_id: v.id, nome: v.nome, tipo_nome: v.tipo_nome, ...(v.sapere ? { sapere: true } : {}) }];
}

/** Ciò che chi offre può insegnare: le ricette che sa, non i preset (D691), e ciò che legge dei materiali (D724). */
export function saperiDaDare(s: { progetti: { id: number; nome: string; come: string }[]; materiali: { id: number; nome: string }[] }): VoceDono[] {
  return [
    ...s.progetti.filter((p) => p.come === "ricetta").map((p) => ({ id: p.id, nome: p.nome, tipo: "progetto", tipo_nome: "Ricetta", si_da: true, quantita: false })),
    ...s.materiali.map((m) => ({ id: m.id, nome: m.nome, tipo: "oggetto", tipo_nome: "Che cosa porta", si_da: true, quantita: false, sapere: true })),
  ];
}

export function togliDono(scelti: DonoScelto[], voceId: number): DonoScelto[] {
  return scelti.filter((d) => d.voce_id !== voceId);
}

/** «Elfo (razza), Cavaliere (titolo)»: il tipo come lo manda il server */
export function doniTesto(doni: { nome: string; tipo_nome: string }[]): string {
  return doni.map((d) => `${d.nome} (${d.tipo_nome.toLowerCase()})`).join(", ");
}

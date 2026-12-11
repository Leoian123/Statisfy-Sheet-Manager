// Il regno di partenza nella creazione guidata (D489) e gli avvisi per le combinazioni (D490): logica pura. Il server
// applica comunque le sue regole (app/regni.sceglibile_alla_creazione, app/avvisi_combinazione.py): qui servono a
// mostrare le carte e a non proporre ciò che verrebbe rifiutato.

export type AccessoRegno = "aperto" | "consigliato" | "chiuso" | "nascosto";

/** I quattro stati d'accesso, nell'ordine in cui il Master li sceglie, con le parole per l'editor. */
export const ACCESSI: { valore: AccessoRegno; etichetta: string; aiuto: string }[] = [
  { valore: "aperto", etichetta: "Aperto", aiuto: "Si sceglie creando un personaggio (il predefinito)" },
  { valore: "consigliato", etichetta: "Consigliato", aiuto: "Si sceglie ed è messo in evidenza" },
  { valore: "chiuso", etichetta: "Chiuso", aiuto: "Si vede, con il motivo, ma non si sceglie" },
  { valore: "nascosto", etichetta: "Nascosto", aiuto: "Un posto «????» senza nome né carta: non si sceglie" },
];

export interface RegnoCarta {
  id: number | null; nome: string | null; accesso: AccessoRegno; motivo: string;
}

/** Si può partire da questo regno? Aperto o consigliato, e con un id (un posto nascosto non ne ha). */
export function sceglibile(r: Pick<RegnoCarta, "id" | "accesso">): boolean {
  return r.id != null && (r.accesso === "aperto" || r.accesso === "consigliato");
}

const ORDINE: Record<AccessoRegno, number> = { consigliato: 0, aperto: 1, chiuso: 2, nascosto: 3 };

/** Le carte nell'ordine della creazione: prima i consigliati, poi gli aperti, i chiusi e i posti «????»; dentro
 *  ogni gruppo l'ordine del server (per nome). */
export function ordinaPartenza<T extends Pick<RegnoCarta, "accesso">>(regni: T[]): T[] {
  return regni.map((r, i) => ({ r, i })).sort((a, b) => ORDINE[a.r.accesso] - ORDINE[b.r.accesso] || a.i - b.i).map((x) => x.r);
}

/** Il nome sulla carta: un regno nascosto resta «????» (al Master il nome, con il segno che è nascosto). */
export function nomeCarta(r: Pick<RegnoCarta, "nome" | "accesso">): string {
  if (r.nome == null) return "????";
  return r.accesso === "nascosto" ? `${r.nome} (nascosto)` : r.nome;
}

/** Perché una carta non si sceglie, o null se si sceglie (il testo del suggerimento). */
export function motivoNonSceglibile(r: RegnoCarta): string | null {
  if (sceglibile(r)) return null;
  if (r.accesso === "chiuso") return r.motivo ? `Chiuso: ${r.motivo}` : "Chiuso dal Master";
  return "Ancora sconosciuto";
}

/** Il regno scelto vale ancora? Se il Master l'ha chiuso o nascosto nel frattempo, la scelta si perde. */
export function sceltaValida(regni: RegnoCarta[] | null, id: number | null): number | null {
  if (id == null || !regni) return id;
  const r = regni.find((x) => x.id === id);
  return r && sceglibile(r) ? id : null;
}

export interface VoceBreve { id: number; nome: string }
export interface AvvisoCombinazione { id: number; voci: (VoceBreve & { tipo: string })[]; testo: string }

/** A che cosa si riferisce un avviso, in parole: «Chierico a Valheim», «Chierico, in ogni regno», «Ogni classe a
 *  Valheim»; due altre voci (D526): «Elfo e Mago». */
export function combinazione(a: Pick<AvvisoCombinazione, "voci">): string {
  const classe = a.voci.find((v) => v.tipo === "classe"), regno = a.voci.find((v) => v.tipo === "regno");
  if (classe && regno) return `${classe.nome} a ${regno.nome}`;
  if (classe && a.voci.length === 1) return `${classe.nome}, in ogni regno`;
  if (regno && a.voci.length === 1) return `Ogni classe a ${regno.nome}`;
  return a.voci.map((v) => v.nome).join(" e ") || "—";
}

/** Il modulo dell'avviso del Master: che cosa manca prima di salvare (null = si salva). */
export function erroreAvviso(m: { voce: string; altra: string; testo: string }, max = 1000): string | null {
  if (!m.voce && !m.altra) return "Indica almeno una voce.";
  if (m.voce === m.altra) return "Le due voci sono la stessa.";
  if (!m.testo.trim()) return "Scrivi il testo dell'avviso.";
  if (m.testo.trim().length > max) return `Il testo è lungo al massimo ${max} caratteri.`;
  return null;
}

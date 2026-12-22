/* D68: il Bestiario propone livello e rarità a una riga di creature di un incontro (scontro al volo, scontro in
   corso, incontro della Forgia). Qui c'è solo ciò che serve a riempire i campi mentre il Master scrive: il server
   rifà lo stesso lavoro quando i campi mancano (app/creature.py, `riga_incontro`) ed è lui che decide. */
import type { Risposte } from "../api/generated/tipi";

export type SpecieProposta = Risposte["SpecieProposta"];

/** I campi di una riga che il Bestiario tocca. `creatura_id` = la specie; `rarity` = la chiave della rarità. */
export interface RigaCreatura { name: string; level: number; rarity: string; creatura_id?: number | null }

const forma = (s: string) => s.trim().replace(/\s+/g, " ").toLowerCase();

/** La specie che ha quel nome, o quell'altro nome; il nome vince sugli altri nomi. */
export function specieDiNome(nome: string, specie: SpecieProposta[]): SpecieProposta | undefined {
  const n = forma(nome);
  if (!n) return undefined;
  return specie.find((s) => forma(s.nome) === n) ?? specie.find((s) => s.alias.some((a) => forma(a) === n));
}

/** La riga dopo che il Master ha scritto (o scelto dall'elenco) quel nome.
    - Il nome è di una specie che la riga non aveva già: la riga la indica per id e ne prende livello di base e
      rarità, quelli che la specie ha. Poi il Master li cambia come vuole: valgono per quell'esemplare.
    - È la specie che la riga aveva già: cambia solo il nome, ciò che il Master ha scritto resta.
    - Non è di nessuna specie: è il nome proprio di questo esemplare. La riga tiene la specie che aveva (chi scrive la
      vede accanto e la può staccare), livello e rarità restano com'erano. */
export function conNome<T extends RigaCreatura>(riga: T, nome: string, specie: SpecieProposta[]): T {
  const s = specieDiNome(nome, specie);
  if (!s) return { ...riga, name: nome, creatura_id: riga.creatura_id ?? null };
  if (riga.creatura_id === s.id) return { ...riga, name: nome };
  return { ...riga, name: nome, creatura_id: s.id, level: s.livello_base ?? riga.level, rarity: s.rarita ?? riga.rarity };
}

/** La specie che la riga indica; niente se il nome scritto è già il suo (o un suo altro nome): non c'è altro da dire. */
export function specieDiProprio(riga: RigaCreatura, specie: SpecieProposta[]): SpecieProposta | undefined {
  const s = riga.creatura_id == null ? undefined : specie.find((x) => x.id === riga.creatura_id);
  return s && specieDiNome(riga.name, [s]) ? undefined : s;
}

/** Che cosa propone una specie, per la voce dell'elenco: «Lv 3 · Raro»; vuoto se non propone nulla. */
export function propostaTesto(s: SpecieProposta): string {
  return [s.livello_base == null ? "" : `Lv ${s.livello_base}`, s.rarita_nome].filter(Boolean).join(" · ");
}

/** La chiave di una rarità scritta con il nome di prima («Non Comune») in una bozza nata prima di D68. */
export function chiaveRarita(v: string, scala: { chiave: string; nome: string }[]): string {
  const n = forma(v).replace(/[\s_]+/g, "");
  return scala.find((r) => r.chiave.replace(/_/g, "") === n || forma(r.nome).replace(/\s+/g, "") === n)?.chiave ?? v;
}

/** D546: che cosa sa fare un esemplare della specie, oltre ad «Attacca» e «Passa»: le abilità e gli status che la
    specie gli concede, «Abilità: Soffio · Status: Pelle di brace»; vuoto se non concede nulla. */
export function concedeTesto(s: SpecieProposta): string {
  const di = (tipo: string) => (s.concede ?? []).filter((c) => c.tipo === tipo).map((c) => c.nome);
  const ab = di("abilita");
  const st = di("status");
  return [ab.length ? `Abilità: ${ab.join(", ")}` : "", st.length ? `Status: ${st.join(", ")}` : ""].filter(Boolean).join(" · ");
}

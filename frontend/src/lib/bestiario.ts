/* D68: il Bestiario propone livello e rarità a una riga di creature di un incontro (scontro al volo, scontro in
   corso, incontro della Forgia). Qui c'è solo ciò che serve a riempire i campi mentre il Master scrive: il server
   rifà lo stesso lavoro quando i campi mancano (app/creature.py, `riga_incontro`) ed è lui che decide. */

/** Ciò che una specie propone: `rarita` è la chiave della scala. Vuoto = la specie non propone nulla per quel campo. */
export interface SpecieProposta {
  id: number; nome: string; alias: string[]; livello_base: number | null; rarita: string | null; rarita_nome: string;
}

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
    - Non è di nessuna specie: la riga non indica più una specie e livello e rarità restano com'erano. */
export function conNome<T extends RigaCreatura>(riga: T, nome: string, specie: SpecieProposta[]): T {
  const s = specieDiNome(nome, specie);
  if (!s) return { ...riga, name: nome, creatura_id: null };
  if (riga.creatura_id === s.id) return { ...riga, name: nome };
  return { ...riga, name: nome, creatura_id: s.id, level: s.livello_base ?? riga.level, rarity: s.rarita ?? riga.rarity };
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

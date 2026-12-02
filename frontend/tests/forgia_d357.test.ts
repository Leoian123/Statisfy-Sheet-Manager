// D357 (la Forgia sceglie dal catalogo ciò che concede, per id) e D360 (l'elenco «Da completare»).
// Regola: docs/migrazione/REGOLE/fonti_e_concessioni.md («La Forgia», «Da completare»).
import { test } from "node:test";
import assert from "node:assert/strict";
import { etichettaCrea, idsDi, nomeConcesso, opzioniConcesse, type ConcedibiliForgia } from "../src/lib/forgiaConcessioni.ts";
import { filtraRighe, indirizzoRiga, tipiPresenti, voceDaRicerca, type RigaDaCompletare } from "../src/lib/daCompletare.ts";

const CAT: ConcedibiliForgia = {
  abilita: [
    { id: 1, nome: "Scurovisione", tipo: "passiva", archiviata: false, lingua: false },
    { id: 2, nome: "Giuramento", tipo: "attiva", archiviata: false, lingua: false },
    { id: 3, nome: "Nanico", tipo: "skill", archiviata: false, lingua: true },
    { id: 4, nome: "Vecchia", tipo: "passiva", archiviata: true, lingua: false },
  ],
  oggetti: [{ id: 10, nome: "Spada", archiviata: false }],
  lingua: 99,
};

test("D357: un campo propone le abilità del catalogo per id, le lingue solo le lingue, gli oggetti gli oggetti", () => {
  assert.deepEqual(opzioniConcesse(CAT, "attiva").map((o) => o.value), ["1", "2", "3"]);
  assert.deepEqual(opzioniConcesse(CAT, "lingua").map((o) => o.nome), ["Nanico"]);
  assert.deepEqual(opzioniConcesse(CAT, "oggetto").map((o) => o.value), ["10"]);
  // un'archiviata non si propone, salvo che sia già scelta
  assert.ok(!opzioniConcesse(CAT, "passiva").some((o) => o.value === "4"));
  assert.ok(opzioniConcesse(CAT, "passiva", [], [4]).some((o) => o.value === "4"));
  assert.deepEqual(opzioniConcesse(undefined, "passiva"), []);
});

test("D357: una voce creata al volo resta nella bozza finché il catalogo non la porta", () => {
  const nuove = [{ id: 20, nome: "Pelle di fango", cosa: "passiva" as const }, { id: 21, nome: "Lanterna", cosa: "oggetto" as const },
    { id: 22, nome: "Gnomico", cosa: "lingua" as const }];
  assert.equal(opzioniConcesse(CAT, "passiva", nuove)[0].nome, "Pelle di fango");
  assert.ok(!opzioniConcesse(CAT, "passiva", nuove).some((o) => o.nome === "Lanterna"));
  assert.deepEqual(opzioniConcesse(CAT, "lingua", nuove).map((o) => o.nome), ["Gnomico", "Nanico"]);
  assert.deepEqual(opzioniConcesse(CAT, "oggetto", nuove).map((o) => o.nome), ["Lanterna", "Spada"]);
  assert.equal(nomeConcesso(CAT, 10), "Spada");
  assert.equal(nomeConcesso(CAT, "21", nuove), "Lanterna");
  assert.equal(nomeConcesso(CAT, ""), "");
  assert.deepEqual(idsDi([3, "3", "x", 0, 5]), [3, 5]);
  assert.equal(etichettaCrea("lingua", "Elfico"), "+ Crea la lingua «Elfico»");
});

const R = (tipo: string, extra: Partial<RigaDaCompletare> = {}): RigaDaCompletare =>
  ({ tipo, tipo_nome: tipo, sottotipo: null, id: 7, nome: "Voce", motivo: "Abbozzo", pg_id: null, ...extra });

test("D360: ogni riga apre la voce nel suo editor", () => {
  assert.equal(indirizzoRiga(R("classe")), "/master/catalogo/classi?voce=7");
  assert.equal(indirizzoRiga(R("creatura")), "/master/catalogo/bestiario?voce=7");
  assert.equal(indirizzoRiga(R("abilita")), "/master/abilita?voce=7");
  assert.equal(indirizzoRiga(R("dio")), "/master/catalogo/magia?voce=7&vista=dei");
  assert.equal(indirizzoRiga(R("tipo_organizzazione")), "/master/organizzazioni");
  assert.equal(indirizzoRiga(R("esemplare", { pg_id: 3 })), "/personaggi/3?tab=pet");
  assert.equal(indirizzoRiga(R("esemplare")), null);
  assert.equal(indirizzoRiga(R("scala_reputazione")), null);
  assert.equal(voceDaRicerca("?voce=12&vista=dei"), 12);
  assert.equal(voceDaRicerca("?voce=abc"), null);
});

test("D360: il filtro guarda nome, tipo e motivo; i tipi si contano", () => {
  const righe = [R("classe", { tipo_nome: "Classe", nome: "Monaco" }), R("status", { tipo_nome: "Maledizione", nome: "Peste", motivo: "Malus: −5 DEX" }),
    R("classe", { tipo_nome: "Classe", nome: "Bardo", id: 8 })];
  assert.deepEqual(filtraRighe(righe, "dex", "").map((r) => r.nome), ["Peste"]);
  assert.deepEqual(filtraRighe(righe, "", "Classe").map((r) => r.nome), ["Monaco", "Bardo"]);
  assert.deepEqual(tipiPresenti(righe), [{ tipo: "Classe", n: 2 }, { tipo: "Maledizione", n: 1 }]);
});

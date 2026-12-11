// D535: gli elenchi del mondo nei wizard della Forgia, per id.
import assert from "node:assert/strict";
import { test } from "node:test";
import { aggiornaBozza, nomeVoce, opzioniElenco, primaVoce } from "../src/lib/forgiaElenchi.ts";

const v = (id: number, nome: string, archiviata = false, descrizione = "") => ({ id, tipo: "ambiente" as const, nome, descrizione, abbozzo: false, archiviata });
const meta = {
  categorie_skill: [{ id: 73, nome: "Combattimento", primo_grado: "", nomi: ["combattimento", "combat"] }],
  elenchi: { ambiente: [v(1, "Foresta"), v(2, "Città")], categoria_bottino: [],
    modo_acquisizione: [v(5, "Libro", false, "Libro (tomi rari)")], rapporto_razze: [v(8, "Ostili")] },
};

test("una bozza di prima prende gli id delle voci con quel nome o altro nome", () => {
  const s = aggiornaBozza("skills", { name: "x", type: "Combat", method: "Libro" }, meta);
  assert.equal(s.categoria_id, 73);
  assert.equal(s.metodo_id, 5);
  assert.equal(aggiornaBozza("encounters", { env: "citta" }, meta).ambiente_id, 2);
  assert.deepEqual(aggiornaBozza("races", { rel: [{ race: "Umani", rel: "Ostili" }, { race: "Elfi", rel: "Boh" }] }, meta).rel,
    [{ race: "Umani", rel: "Ostili", rapporto_id: 8 }, { race: "Elfi", rel: "Boh" }]);
});

test("una bozza già a posto, o con un testo che non è nessuna voce, resta com'è", () => {
  for (const [k, d] of [["skills", { categoria_id: 73, metodo_id: 5 }], ["encounters", { env: "Luna" }], ["races", { rel: [] }], ["titles", {}]] as const) {
    assert.equal(aggiornaBozza(k, d, meta), d);
  }
});

test("le opzioni: le non archiviate più quella scelta, «—» se non si è scelto", () => {
  const voci = [v(1, "Foresta"), v(2, "Palude", true), v(3, "Libro", false, "Libro (tomi rari)")];
  assert.deepEqual(opzioniElenco(voci, 1).map((o) => o.l), ["Foresta", "Libro (tomi rari)"]);
  assert.deepEqual(opzioniElenco(voci, "2").map((o) => o.v), ["1", "2", "3"]);
  assert.deepEqual(opzioniElenco(voci, "").map((o) => o.l), ["—", "Foresta", "Libro (tomi rari)"]);
  assert.equal(primaVoce(voci), 1);
  assert.equal(primaVoce([]), "");
  assert.equal(nomeVoce(voci, "2"), "Palude");
});

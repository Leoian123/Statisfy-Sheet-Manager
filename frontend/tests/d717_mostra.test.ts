// D717: ciò che uno status mostra di chi lo porta a chi glielo ha messo, a parole e come elenco.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { conMostra, testoMostra } from "../src/lib/visione.ts";
import { impostaVocabolari } from "../src/lib/vocabolari.ts";

impostaVocabolari(JSON.parse(readFileSync(new URL("./vocabolari.json", import.meta.url), "utf8")));

test("D717: il testo usa i nomi dei campi e dei gradi che manda il server", () => {
  assert.equal(testoMostra([{ campo: "vita", grado: 2 }, { campo: "routine", grado: 3 }]), "vita · minimo, routine · esatto");
  assert.equal(testoMostra([{ campo: "", grado: 4 }]), "tutto · intero");
  assert.equal(testoMostra([]), "");
});

test("D717: ogni campo una volta sola, e il grado scelto dopo prende il posto di quello di prima", () => {
  const uno = conMostra([], { campo: "routine", grado: 3 });
  assert.deepEqual(conMostra(uno, { campo: "vita", grado: 2 }), [{ campo: "routine", grado: 3 }, { campo: "vita", grado: 2 }]);
  assert.deepEqual(conMostra(uno, { campo: "routine", grado: 4 }), [{ campo: "routine", grado: 4 }]);
});

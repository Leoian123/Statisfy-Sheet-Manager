// D719: come si scrive ciò che un PG sta studiando, e che cosa manda «Apri».
import { test } from "node:test";
import assert from "node:assert/strict";
import { corpoApri, dettaglioAperto, testoAperto } from "../src/lib/studio.ts";

test("la riga dice l'oggetto, che cosa studia e da quanto", () => {
  assert.equal(testoAperto({ oggetto: "Tomo", abilita: "Criomanzia", letto_s: 7200 }), "Tomo · studia Criomanzia · letto per 2 ore");
  assert.equal(testoAperto({ oggetto: "Tomo", abilita: null, letto_s: 0 }), "Tomo · legge e basta · appena aperto");
  assert.match(testoAperto({ oggetto: "Tomo", abilita: null, letto_s: 6 }), /letto per 1 turno$/);
});

test("il dettaglio dice quanto capisce e che è trattenuto solo se lo è", () => {
  const d = dettaglioAperto({ capito: 50, finito: null, trattenuto: false });
  assert.match(d, /capisce il 50%/); assert.doesNotMatch(d, /chiudere/);
  assert.match(dettaglioAperto({ capito: null, finito: null, trattenuto: true }), /chiudere/);
});

test("si apre una copia sua o un oggetto non suo, mai niente", () => {
  assert.equal(corpoApri("", "", "4"), null);
  assert.deepEqual(corpoApri("7", "", "4"), { copia_id: 7, abilita_id: 4 });
  assert.deepEqual(corpoApri("7", "9", ""), { oggetto_id: 9 });
});

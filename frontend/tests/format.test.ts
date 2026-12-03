import { test } from "node:test";
import assert from "node:assert/strict";
import { durataCirca, n, nDelta, nRes } from "../src/lib/format.ts";

test("il valore di una risorsa si mostra per difetto: ciò che si legge è ciò che si può spendere", () => {
  assert.equal(nRes(99.6), "99");
  assert.equal(nRes(99.999999), "99");
  assert.equal(nRes(100), "100");
  assert.equal(nRes(0.4), "0");
  assert.equal(nRes(0), "0");
  assert.equal(nRes(null), "0");
  assert.equal(nRes(undefined), "0");
  // un valore esatto che i decimali del calcolo hanno portato appena sotto l'intero resta quell'intero
  assert.equal(nRes(29.999999999999996), "30");
  assert.equal(nRes(0.1 + 0.2 + 99.7), "100");
  // migliaia all'italiana, come ogni altro numero
  assert.match(nRes(2410.9), /^2\.?410$/);
});

test("massimi, quantità e variazioni restano arrotondati come prima", () => {
  assert.equal(n(99.6), "100");
  assert.equal(n(99.4), "99");
  assert.equal(nDelta(16.83), "+17");
  assert.equal(nDelta(0.4), "+<1");
  assert.equal(nDelta(-3), "−3");
});

test("D73: quanto manca a una ricarica lunga, con l'unità più grande che ci sta e per eccesso", () => {
  assert.deepEqual([86400, 86394, 12, 3 * 30 * 86400, 2 * 360 * 86400, 90, 0].map(durataCirca),
    ["1 giorno", "24 ore", "2 turni", "3 mesi", "2 anni", "2 minuti", "0 turni"]);
});
